# -*- coding: utf-8 -*-
"""Stage 5: score the candidates of decision_log records (sts2ai/decision_log.py format).

Each candidate becomes an explicit after-state of the record's visible state (add card / relic / potion,
remove card, pay the shown price, pending event option, several cards for a bundle); score = V(after-state)
= predicted win probability; also the imitation probability (softmax over the record's scorable candidates).
Shop "remove_card" = best single removal (max over the deck) at the shown removal price.
Not scorable (score None + reason): ids / names / event options unseen in training, card_select at events
(purpose not visible), unknown actions.

python -m sts2ai.scorer.infer --model best.pt --vocab vocab.json --table engine_table.json \
    --records decisions.jsonl --n 200 --out scored.jsonl
"""

import argparse
import collections
import json
import os
import random

import torch

from sts2ai.scorer.train import load_model

CHARS = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")
ANC_PREFIX = (
    "NEOW",
    "PAEL",
    "TEZCATARA",
    "OROBAS",
    "NONUPEIPE",
    "TANX",
    "VAKUU",
    "DARV",
)


class Scorer:
    def __init__(self, model_path, vocab_path, table_path, device="cpu", changed_path="", source=0,
                 vgroup=3):
        """vgroup 3 = v0.113 (current game); source 0 = human (scores mean human-play win probability)."""
        self.dev = device
        self.source, self.vgroup = source, vgroup
        self.prices = json.load(open(os.path.join(os.path.dirname(vocab_path), "prices.json")))
        self.changed = set()
        if changed_path:
            for v in json.load(open(changed_path)).values():
                self.changed.update(v)
        self.m = load_model(model_path, device)
        self.itos = json.load(open(vocab_path))
        self.stoi = {t: i for i, t in enumerate(self.itos)}
        t = json.load(open(table_path))
        self.table = t
        self.by_name = {}
        for sec in ("cards", "relics", "potions"):
            d = collections.defaultdict(list)
            for k, v in t[sec].items():
                d[v.get("name")].append(k)
            self.by_name[sec] = d

    # ---- ids ----------------------------------------------------------------------------------------
    def name_id(self, sec, name):
        ids = self.by_name[sec].get(name) or []
        return ids[0] if len(ids) == 1 else None

    def tok(self, s):
        if s is None:
            return None
        if s in self.stoi:
            return self.stoi[s]
        if s.endswith("+") and s[:-1] in self.stoi:
            return self.stoi[s[:-1]]
        return None

    def card_tok(self, c):
        cid = c.get("id") or self.name_id("cards", c.get("name"))
        if not cid:
            return None, "card name unknown/ambiguous: %s" % c.get("name")
        t = self.tok(cid + ("+" if c.get("upgraded") else ""))
        return (
            (t, None) if t is not None else (None, "card unseen in training: %s" % cid)
        )

    # ---- state ----------------------------------------------------------------------------------------
    def state(self, rec):
        v = rec["visible"]
        miss = []
        deck = []
        for c in v.get("deck") or []:
            t, why = self.card_tok(c)
            if t is None:
                miss.append(why)
                t = 1
            deck.append(t)
        rel = []
        for r in v.get("relics") or []:
            rid = self.name_id("relics", r.get("name"))
            t = self.tok(rid) if rid else None
            if t is None:
                miss.append("relic unknown: %s" % r.get("name"))
                t = 2
            rel.append(t)
        pot = []
        for p in v.get("potions") or []:
            pid = self.name_id("potions", p)
            t = self.tok(pid) if pid else None
            pot.append(3 if t is None else t)
        boss = 0  # not used by the model (see train.Data: the boss leaks the outcome in the human records)
        path = rec.get("path") or []
        f = len(path) if path else (v.get("act", 1) - 1) * 17 + v.get("floor", 1)
        return {
            "char": CHARS.index(str(rec["char"]).upper()),
            "asc": int(rec["asc"]),
            "act": v.get("act", 1),
            "boss": boss,
            "af": float(v.get("floor", 1)),
            "f": float(f),
            "hp": float(v.get("hp", 0)),
            "mhp": float(v.get("max_hp", 1)),
            "g": float(v.get("gold", 0)),
            "deck": deck,
            "rel": rel,
            "pot": pot,
            "pend": 0,
        }, miss

    def cand_id(self, c):
        a = c["action"]
        if a in ("select_card_reward", "buy_card"):
            return "card", c.get("id") or self.name_id("cards", c.get("name"))
        if a == "buy_relic":
            return "relic", self.name_id("relics", c.get("name"))
        if a == "buy_potion":
            return "potion", self.name_id("potions", c.get("name"))
        return None, None

    def price_info(self, rec, c):
        """(gold paid, estimated flag). Real price from the record when present, else the human-data estimate."""
        if c.get("price") is not None:
            return float(c["price"]), 0
        a = c["action"]
        if a == "remove_card":
            return float(self.prices["id"].get("remove", 0.0)), 1
        typ, iid = self.cand_id(c)
        if rec["kind"] != "shop" or not typ or not iid:
            return 0.0, 0
        if iid in self.prices["id"]:
            return float(self.prices["id"][iid]), 1
        ent = self.table.get({"card": "cards", "relic": "relics", "potion": "potions"}[typ], {}).get(iid) or {}
        return float(self.prices["rarity"].get("%s|%s" % (typ, ent.get("rarity")),
                                               self.prices["type"].get(typ, 0.0))), 1

    def after(self, rec, s, c):
        """List of after-states for candidate c (several for shop remove_card), or (None, reason).
        A paid option keeps the base gold and carries price: the model subtracts price itself (as in training)."""
        a, kind = c["action"], rec["kind"]
        if c.get("opt") in ("skip", "leave"):
            return [s], None
        if a in ("select_card_reward", "buy_card"):
            t, why = self.card_tok(c)
            if t is None:
                return None, why
            pr, pe = self.price_info(rec, c)
            return [dict(s, deck=s["deck"] + [t], price=pr, pe=pe)], None
        if a == "buy_relic":
            rid = self.name_id("relics", c.get("name"))
            t = self.tok(rid) if rid else None
            if t is None:
                return None, "shop relic unseen/unknown: %s" % c.get("name")
            pr, pe = self.price_info(rec, c)
            return [dict(s, rel=s["rel"] + [t], price=pr, pe=pe)], None
        if a == "buy_potion":
            pid = self.name_id("potions", c.get("name"))
            t = self.tok(pid) if pid else None
            if t is None:
                return None, "potion unseen/unknown: %s" % c.get("name")
            pr, pe = self.price_info(rec, c)
            return [dict(s, pot=s["pot"] + [t], price=pr, pe=pe)], None
        if a == "remove_card":
            pr, pe = self.price_info(rec, c)
            outs = []
            for i in range(len(s["deck"])):
                outs.append(dict(s, deck=s["deck"][:i] + s["deck"][i + 1:], price=pr, pe=pe))
            return outs, None
        if a == "select_bundle":
            ts = []
            for x in c.get("cards") or []:
                t, why = self.card_tok(x)
                if t is None:
                    return None, why
                ts.append(t)
            return [dict(s, deck=s["deck"] + ts)], None
        if a == "select_cards":
            if kind != "remove":
                return None, "card_select at an event (purpose not visible)"
            deck = list(s["deck"])
            for x in c.get("cards") or []:
                t, why = self.card_tok(x)
                if t is None or t not in deck:
                    return None, why or "removed card not in deck"
                deck.remove(t)
            return [dict(s, deck=deck)], None
        if a == "choose_option":
            key = c.get("text_key") or ""
            if kind == "relic" or key.split(".", 1)[0] in ANC_PREFIX:
                t = self.tok("RELIC." + key.rsplit(".", 1)[-1])
                if t is not None:
                    return [dict(s, rel=s["rel"] + [t])], None
            t = self.tok(key)
            if t is None:
                return None, "option unseen in training: %s" % key
            return [dict(s, pend=t)], None
        return None, "action not handled: %s" % a

    # ---- model ----------------------------------------------------------------------------------------
    @torch.no_grad()
    def values(self, states):
        dev = self.dev

        def flat(key):
            x, off = [], [0]
            for st in states:
                x += st[key]
                off.append(len(x))
            return (
                torch.tensor(x, dtype=torch.long, device=dev),
                torch.tensor(off[:-1], dtype=torch.long, device=dev),
                torch.tensor(
                    [len(st[key]) for st in states], dtype=torch.float32, device=dev
                ),
            )

        d, r, p = flat("deck"), flat("rel"), flat("pot")
        S = {
            k: torch.tensor([st[k] for st in states], dtype=torch.long, device=dev)
            for k in ("char", "asc", "act", "boss")
        }
        S["vgroup"] = torch.full((len(states),), self.vgroup, dtype=torch.long, device=dev)
        S["source"] = torch.full((len(states),), self.source, dtype=torch.long, device=dev)
        for k in ("af", "f", "hp", "mhp", "g"):
            S[k] = torch.tensor(
                [st[k] for st in states], dtype=torch.float32, device=dev
            )
        S["deck_sum"], S["rel_sum"], S["pot_sum"] = self.m.bags(
            d[0], d[1], r[0], r[1], p[0], p[1]
        )
        S["deck_n"], S["rel_n"], S["pot_n"] = d[2], r[2], p[2]
        ct = torch.tensor(
            [5 if st["pend"] else 0 for st in states], dtype=torch.long, device=dev
        )
        tk = torch.tensor([st["pend"] for st in states], dtype=torch.long, device=dev)
        pr = torch.tensor([float(st.get("price", 0.0)) for st in states], dtype=torch.float32, device=dev)
        pe = torch.tensor([int(st.get("pe", 0)) for st in states], dtype=torch.long, device=dev)
        lo = self.m(S, ct, tk, pr, pe)
        return torch.sigmoid(lo[:, 0]).tolist(), lo[:, 1].tolist()

    def score(self, rec):
        s, miss = self.state(rec)
        out, allst, owner = [], [s], [-1]
        for i, c in enumerate(rec["candidates"]):
            sts, why = self.after(rec, s, c)
            o = {"k": c["k"], "action": c["action"], "score": None, "reason": why}
            pr, pe = self.price_info(rec, c)
            if pr > 0:
                o.update(price=pr, price_estimated=pe, unaffordable=pr > s["g"])
            ids = [self.cand_id(c)[1]] + [x.get("id") for x in c.get("cards") or []]
            if self.changed & {x for x in ids if x}:
                o["unreliable_version"] = True
            out.append(o)
            if sts:
                allst += sts
                owner += [i] * len(sts)
        pw, im = self.values(allst)
        best = {}
        for o, p, m in zip(owner[1:], pw[1:], im[1:]):
            if o not in best or p > best[o][0]:
                best[o] = (p, m)
        exps = {
            o: pow(2.718281828, m - max(x[1] for x in best.values()))
            for o, (_, m) in best.items()
        }
        z = sum(exps.values()) or 1.0
        for o, (p, m) in best.items():
            out[o].update(
                score=round(p, 4),
                delta=round(p - pw[0], 4),
                imitation=round(exps[o] / z, 4),
            )
        deck_ids = {x.get("id") for x in rec["visible"].get("deck") or []}
        return {"v_now": round(pw[0], 4), "state_unknown": miss, "candidates": out,
                "deck_unreliable_version": bool(self.changed & deck_ids)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--vocab", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--records", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--changed", default="", help="changed_cards.json: candidates with these ids get "
                                                  "unreliable_version")
    a = ap.parse_args()
    sc = Scorer(a.model, a.vocab, a.table, changed_path=a.changed)
    recs = [json.loads(x) for x in open(a.records)]
    random.Random(a.seed).shuffle(recs)
    recs = recs[: a.n]
    cov = collections.Counter()
    why = collections.Counter()
    st_miss = collections.Counter()
    flags = collections.Counter()
    with open(a.out, "w") as f:
        for rec in recs:
            res = sc.score(rec)
            res.update(
                {
                    "run_id": rec.get("run_id"),
                    "step": rec.get("step"),
                    "kind": rec["kind"],
                }
            )
            f.write(json.dumps(res) + "\n")
            for m in res["state_unknown"]:
                st_miss[m.split(":")[0]] += 1
            for c in res["candidates"]:
                for fl in ("unaffordable", "unreliable_version", "price_estimated"):
                    flags[fl] += bool(c.get(fl))
                key = (rec["kind"], rec["source"])
                cov[key + ("all",)] += 1
                if c["score"] is not None:
                    cov[key + ("scored",)] += 1
                else:
                    why[
                        (
                            rec["kind"],
                            c["reason"].split(":")[0],
                            c["reason"].split(": ")[-1][:40],
                        )
                    ] += 1
    print("| kind | source | candidates | scored | % |")
    print("|---|---|---|---|---|")
    keys = sorted({k[:2] for k in cov})
    for k in keys:
        n, s = cov[k + ("all",)], cov[k + ("scored",)]
        print("| %s | %s | %d | %d | %.1f |" % (k[0], k[1], n, s, 100 * s / max(n, 1)))
    n, s = (
        sum(v for k, v in cov.items() if k[2] == "all"),
        sum(v for k, v in cov.items() if k[2] == "scored"),
    )
    print("| all | | %d | %d | %.1f |" % (n, s, 100 * s / max(n, 1)))
    print("\nnot scored (kind, reason, example): ")
    for k, v in why.most_common(25):
        print("- %s | %s | %s: %d" % (k[0], k[1], k[2], v))
    print("\ncandidate flags: %s" % dict(flags))
    print("\nstate tokens unknown (counted per record x token): %s" % dict(st_miss))


if __name__ == "__main__":
    main()
