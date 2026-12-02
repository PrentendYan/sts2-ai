# -*- coding: utf-8 -*-
"""Scoring service for the in-game score display (one local process, no UI).

For one non-combat decision (card_reward / shop / relic / remove / event) it returns one score per candidate, the
source of the score (policy = the policy network's probability of the candidate; scorer = the simulation-data
scorer's after-state value, sts2ai.scorer.sim_infer) and reliability flags. The source is chosen per decision kind
in the config file (default: policy for all five kinds).

Protocol: TCP on 127.0.0.1:<port> (never another interface), UTF-8, one JSON object per line ("\\n"), exactly one
reply line per request line, in order. A client may keep the connection open for many requests.
  request  {"id": any,
            "state": <decision state in the headless engine's format (decision, context, player, cards / relics /
                      potions / options / bundles, card_removal_cost, ...); only whitelisted player-visible fields
                      are read, see policy_view>,
            "char": "Ironclad" | "Silent" | "Defect" | "Regent" | "Necrobinder" | "Fool",
            "asc": 10,
            "kind": optional, one of KINDS (default: decision_log.classify(state, prev)),
            "prev": optional {"dec", "action", "text_key", "kind"} of the previous step (classifies card_select),
            "actions": optional legal action list (default: sts2ai.actions.legal_actions(state)),
            "path": optional visited (act, floor, room_type) list or "path_len": int (scorer input only)}
  reply    {"id", "ok": true, "kind", "source", "ms",
            "items": [{"k", "action", "label", "score", "source", "flags": [...]}, ...]   (one per legal action),
            "shown": [{"label", "price", "flags": ["unaffordable"]}, ...]   (shop items shown but not buyable),
            "dropped": [top-level state keys not read]}
           {"id", "ok": false, "error": "..."}
  {"cmd": "ping"} -> {"ok": true, "config": {...}}

Flags: unaffordable (shop item price > gold: not a legal action, no score); fool_unreliable (scorer score for a
character listed in unreliable_chars_for_scorer, default Fool: plan rule "until the Fool thresholds are met, Fool
scores are shown as unreliable"); low_samples (scorer score of an event option chosen fewer than
min_event_samples times in the training data, when an event_counts table is configured); scorer_fallback (the
scorer failed on this decision, the policy score is shown instead).

python -m sts2ai.display.score_service --config display_config.json
"""

import argparse
import json
import os
import random
import socketserver
import threading
import time

import numpy as np
import torch

import sts2ai.decision_log as DL
from sts2ai.actions import legal_actions

KINDS = DL.KINDS
DEFAULT_CONFIG = {
    "port": 47821,
    "policy_ckpt": "",
    "scorer_dir": "",
    "sources": {k: "policy" for k in KINDS},
    "unreliable_chars_for_scorer": ["Fool"],
    "event_counts": "",
    "min_event_samples": 200,
    "torch_threads": 1,
}

# Player-visible fields the policy encoder (obs2.encode2) reads at the five kinds; nothing else is passed on.
_CARD = (
    "index",
    "id",
    "name",
    "cost",
    "card_cost",
    "type",
    "rarity",
    "upgraded",
    "stats",
    "keywords",
    "is_stocked",
    "on_sale",
    "star_cost",
    "enchantment",
    "enchantment_amount",
    "affliction",
    "affliction_amount",
)
_TOP = (
    "type",
    "decision",
    "can_skip",
    "from_event",
    "min_select",
    "max_select",
    "card_removal_cost",
    "card_removal_available",
    "event_name",
    "gold_earned",
)
_PLAYER = ("name", "hp", "max_hp", "block", "gold", "deck_size", "potion_slots")


def _pick(d, keys):
    return {k: d[k] for k in keys if isinstance(d, dict) and k in d}


def policy_view(state):
    """(whitelisted visible state, dropped top-level keys). Same fields at every kind; values are copied as is."""
    v = _pick(state, _TOP)
    ctx = state.get("context") or {}
    v["context"] = _pick(ctx, DL.CTX_KEYS)
    if ctx.get("boss"):
        v["context"]["boss"] = _pick(ctx["boss"], ("id", "name"))
    pl = state.get("player") or {}
    p = _pick(pl, _PLAYER)
    p["deck"] = [_pick(c, _CARD) for c in pl.get("deck") or []]
    p["relics"] = [
        _pick(r, ("name", "counter", "melted", "vars")) for r in pl.get("relics") or []
    ]
    p["potions"] = [
        _pick(x, ("index", "name", "target_type")) for x in pl.get("potions") or []
    ]
    v["player"] = p
    if "cards" in state:
        v["cards"] = [_pick(c, _CARD) for c in state["cards"] or []]
    for k in ("relics", "potions"):
        if k in state:
            v[k] = [
                _pick(x, ("index", "name", "cost", "is_stocked"))
                for x in state[k] or []
            ]
    if "options" in state:
        v["options"] = [
            _pick(o, ("index", "title", "text_key", "is_locked", "vars"))
            for o in state["options"] or []
        ]
    if "bundles" in state:
        v["bundles"] = [
            {
                "index": b.get("index"),
                "cards": [_pick(c, _CARD) for c in b.get("cards") or []],
            }
            for b in state["bundles"] or []
        ]
    dropped = sorted(k for k in state if k not in v)
    return v, dropped


def _label(c):
    o = c.get("opt")
    if o == "card":
        return (c.get("name") or c.get("id") or "?") + (
            "+" if c.get("upgraded") else ""
        )
    if o in ("relic", "potion"):
        return c.get("name") or "?"
    if o == "card_removal":
        return "REMOVE_SERVICE"
    if o == "skip":
        return "SKIP"
    if o == "leave":
        return "LEAVE"
    if o == "option":
        return c.get("title") or c.get("text_key") or "?"
    if o in ("cards", "bundle"):
        return " + ".join(
            (x.get("name") or "?") + ("+" if x.get("upgraded") else "")
            for x in c.get("cards") or []
        )
    return c.get("action") or "?"


def unaffordable(state):
    """Shop items shown in stock whose price is above the current gold (they are not legal actions)."""
    if state.get("decision") != "shop":
        return []
    gold = (state.get("player") or {}).get("gold", 0)
    out = []
    for k in ("cards", "relics", "potions"):
        for x in state.get(k) or []:
            if x.get("is_stocked") and x.get("cost", 0) > gold:
                out.append(
                    {
                        "label": x.get("name") or "?",
                        "price": x.get("cost"),
                        "flags": ["unaffordable"],
                    }
                )
    rc = state.get("card_removal_cost")
    if state.get("card_removal_available") and rc is not None and rc > gold:
        out.append({"label": "REMOVE_SERVICE", "price": rc, "flags": ["unaffordable"]})
    return out


class ScoreService:
    def __init__(self, cfg):
        self.cfg = {
            **DEFAULT_CONFIG,
            **cfg,
            "sources": {**DEFAULT_CONFIG["sources"], **(cfg.get("sources") or {})},
        }
        bad = {
            k: s
            for k, s in self.cfg["sources"].items()
            if k not in KINDS or s not in ("policy", "scorer")
        }
        if bad:
            raise ValueError("bad sources entries %r" % bad)
        torch.set_num_threads(int(self.cfg["torch_threads"]))
        ck = torch.load(self.cfg["policy_ckpt"], map_location="cpu", weights_only=False)
        if (ck.get("cfg") or {}).get("rules"):
            os.environ["STS2_OBS_RULES"] = (
                "1"  # read by obs2 at import (same rule as gen_decisions)
            )
        from sts2ai.model2 import Net2, load2
        from sts2ai.obs2 import G2, OBS_KEYS2, encode2

        self.encode2, self.keys, self.g2 = encode2, OBS_KEYS2, G2
        self.net = Net2(**ck["cfg"]) if "cfg" in ck else Net2()
        load2(self.net, ck["net"])
        self.net.train(False)
        del ck
        self.scorer = None
        if "scorer" in self.cfg["sources"].values():
            from sts2ai.scorer.sim_infer import ScorerSim

            self.scorer = ScorerSim(self.cfg["scorer_dir"])
        self.event_counts = {}
        if self.cfg["event_counts"]:
            with open(self.cfg["event_counts"]) as f:
                self.event_counts = json.load(f)
        self.lock = threading.Lock()

    @torch.no_grad()
    def policy_probs(self, view, acts, asc):
        """Policy probabilities over acts, computed exactly as gen_decisions' LogActor._policy (float64, sum 1)."""
        obs = self.encode2(view, acts, asc)
        x = [torch.from_numpy(obs[k]).unsqueeze(0) for k in self.keys]
        n_tok = max(int((obs["tg"] < self.g2).sum()), 1)
        for i, k in enumerate(self.keys):
            if k in ("tg", "ti", "tf"):
                x[i] = x[i][:, :n_tok]
        logits, _ = self.net(*x)
        n = min(len(acts), logits.shape[1])
        p = torch.softmax(logits[0, :n].float(), 0).numpy().astype(np.float64)
        p /= p.sum()
        return p

    def score(self, req):
        t0 = time.perf_counter()
        state = req["state"]
        view, dropped = policy_view(state)
        kind = req.get("kind")
        src = None
        if kind is None:
            kind, src = DL.classify(view, req.get("prev"))
        if kind not in KINDS:
            raise ValueError(
                "not one of the five decision kinds: %r (decision %r)"
                % (kind, view.get("decision"))
            )
        acts = req.get("actions") or legal_actions(view, random.Random(0))
        asc = int(req.get("asc", 0))
        char = req.get("char") or ""
        cands = DL.candidates(view, acts)
        source = self.cfg["sources"][kind]
        p = self.policy_probs(view, acts, asc)
        scores = [float(p[j]) if j < len(p) else None for j in range(len(acts))]
        flags = [[] for _ in acts]
        used = ["policy"] * len(acts)
        if source == "scorer":
            if src is None:
                src = DL.classify(view, req.get("prev"))[1] or kind
            path = req.get("path") or [[None, None, None]] * int(req.get("path_len", 0))
            rec = {
                "char": char,
                "asc": asc,
                "kind": kind,
                "source": src,
                "visible": DL.visible_view(view),
                "path": path,
                "candidates": cands,
                "ptk": (req.get("prev") or {}).get("text_key"),
            }
            try:
                res = self.scorer.score(rec)["candidates"]
                scores = [c["score"] for c in res]
                used = ["scorer"] * len(acts)
                for j, c in enumerate(cands):
                    if char in self.cfg["unreliable_chars_for_scorer"]:
                        flags[j].append("fool_unreliable")
                    if kind == "event" and self.event_counts and c.get("text_key"):
                        if self.event_counts.get(c["text_key"], 0) < int(
                            self.cfg["min_event_samples"]
                        ):
                            flags[j].append("low_samples")
            except Exception as e:  # the scorer cannot score this decision: show the policy score, flagged
                for f in flags:
                    f.append("scorer_fallback")
                req.setdefault("_err", "%s: %s" % (type(e).__name__, e))
        items = [
            {
                "k": c["k"],
                "action": c["action"],
                "label": _label(c),
                "score": scores[j],
                "source": used[j],
                "flags": flags[j],
            }
            for j, c in enumerate(cands)
        ]
        out = {
            "id": req.get("id"),
            "ok": True,
            "kind": kind,
            "source": source,
            "items": items,
            "shown": unaffordable(view),
            "dropped": dropped,
        }
        if req.get("_err"):
            out["scorer_error"] = req["_err"][:200]
        out["ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
        return out

    def handle_line(self, line):
        try:
            req = json.loads(line)
            if req.get("cmd") == "ping":
                return {"ok": True, "config": self.cfg}
            with self.lock:
                return self.score(req)
        except Exception as e:
            rid = req.get("id") if isinstance(locals().get("req"), dict) else None
            return {
                "id": rid,
                "ok": False,
                "error": "%s: %s" % (type(e).__name__, str(e)[:300]),
            }


def make_server(service, port):
    class Handler(socketserver.StreamRequestHandler):
        def handle(self):
            for raw in self.rfile:
                line = raw.decode("utf-8").strip()
                if not line:
                    continue
                out = service.handle_line(line)
                self.wfile.write(
                    (json.dumps(out, ensure_ascii=False) + "\n").encode("utf-8")
                )
                self.wfile.flush()

    class Server(socketserver.ThreadingTCPServer):
        allow_reuse_address = True
        daemon_threads = True

    return Server(("127.0.0.1", port), Handler)


class Client:
    """Line-JSON client (used by the demo and the timing test)."""

    def __init__(self, port, host="127.0.0.1", timeout=30.0):
        import socket

        self.s = socket.create_connection((host, port), timeout=timeout)
        self.f = self.s.makefile("rwb")

    def call(self, req):
        self.f.write((json.dumps(req, ensure_ascii=False) + "\n").encode("utf-8"))
        self.f.flush()
        return json.loads(self.f.readline().decode("utf-8"))

    def close(self):
        self.f.close()
        self.s.close()


def load_config(path):
    with open(path) as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--port", type=int, default=0, help="overrides the config port")
    a = ap.parse_args()
    cfg = load_config(a.config)
    svc = ScoreService(cfg)
    port = a.port or int(svc.cfg["port"])
    srv = make_server(svc, port)
    print(
        "score_service listening 127.0.0.1:%d sources=%s"
        % (port, json.dumps(svc.cfg["sources"])),
        flush=True,
    )
    srv.serve_forever()


if __name__ == "__main__":
    main()
