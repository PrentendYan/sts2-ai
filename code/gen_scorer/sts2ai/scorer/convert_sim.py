# -*- coding: utf-8 -*-
"""decision_log records (sts2ai/decision_log.py) + runs.jsonl -> training rows in build.py's format,
marked "srcset": "sim" (model input source = sim), version v0.113.0, real prices ([type, token, price]).

Per record (one decision, chosen = the record's "chosen"):
  card_reward  select_card_reward -> ["card", id(+)], skip -> ["none"]; bundles are skipped (multi-card edit)
  shop         buy_card / buy_relic / buy_potion -> item with its price, leave -> ["none"]; the remove_card
               service is not a shop candidate (the following "remove" record carries that choice); records
               whose chosen action is remove_card are skipped
  relic        ancient options -> ["relic", RELIC.X] when RELIC.X is an engine relic, else ["event", key]
  remove       select_cards -> ["remove", id(+)]
  event        event_choice options -> ["event", text_key] (all options are present in sim records);
               event card_select is skipped (purpose not visible)
Runs with an abnormal status (not in runs.jsonl) are dropped. Names (relics, potions, shop cards) are mapped to
engine ids through engine_table.json (unique names only; otherwise the record is skipped).

python -m sts2ai.scorer.convert_sim --decisions decisions.jsonl --runs runs.jsonl --table engine_table.json \
    --out rows_sim.jsonl.gz
then: python -m sts2ai.scorer.encode --rows rows_sim.jsonl.gz --stats none --table ... --vocab <human enc>/vocab.json
      python -m sts2ai.scorer.train --enc <sim enc> --init <human model>/best.pt --out ...
"""

import argparse
import collections
import gzip
import json


class Names:
    def __init__(self, table):
        self.t = table
        self.by = {}
        for sec in ("cards", "relics", "potions"):
            d = collections.defaultdict(list)
            for k, v in table[sec].items():
                d[v.get("name")].append(k)
            self.by[sec] = d

    def get(self, sec, name):
        ids = self.by[sec].get(name) or []
        return ids[0] if len(ids) == 1 else None

    def card(self, c):
        cid = c.get("id") or self.get("cards", c.get("name"))
        return cid + ("+" if c.get("upgraded") else "") if cid else None


def state(rec, nm):
    v = rec["visible"]
    deck = [nm.card(c) for c in v.get("deck") or []]
    rel = [nm.get("relics", r.get("name")) for r in v.get("relics") or []]
    pot = [nm.get("potions", p) for p in v.get("potions") or []]
    if None in deck or None in rel:
        return None
    path = rec.get("path") or []
    return {
        "act": v.get("act", 1),
        "af": v.get("floor", 1),
        "f": len(path) if path else (v.get("act", 1) - 1) * 17 + v.get("floor", 1),
        "room": v.get("room_type"),
        "boss": None,
        "hp": v.get("hp", 0),
        "mhp": v.get("max_hp", 1),
        "g": v.get("gold", 0),
        "deck": deck,
        "rel": rel,
        "pot": [p for p in pot if p],
    }


def candidates(rec, nm):
    """List of candidates (same order as rec["candidates"]) or None + reason."""
    kind, out = rec["kind"], []
    for c in rec["candidates"]:
        a = c["action"]
        if c.get("opt") in ("skip", "leave"):
            out.append(["none", None])
        elif a in ("select_card_reward", "buy_card"):
            t = nm.card(c)
            if t is None:
                return None, "card name unknown"
            out.append(["card", t, c.get("price")] if a == "buy_card" else ["card", t])
        elif a == "buy_relic":
            rid = nm.get("relics", c.get("name"))
            if rid is None:
                return None, "relic name unknown"
            out.append(["relic", rid, c.get("price")])
        elif a == "buy_potion":
            pid = nm.get("potions", c.get("name"))
            if pid is None:
                return None, "potion name unknown"
            out.append(["potion", pid, c.get("price")])
        elif a == "remove_card":
            out.append(None)  # not a shop candidate in the row format
        elif a == "select_cards" and kind == "remove":
            cards = c.get("cards") or []
            if len(cards) != 1 or nm.card(cards[0]) is None:
                return None, "multi-card or unknown removal"
            out.append(["remove", nm.card(cards[0])])
        elif a == "choose_option":
            key = c.get("text_key") or ""
            rid = "RELIC." + key.rsplit(".", 1)[-1]
            if kind == "relic" and rid in nm.t["relics"]:
                out.append(["relic", rid])
            else:
                out.append(["event", key])
        else:
            return None, "action not converted: %s" % a
    return out, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--decisions", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default="v0.113.0")
    a = ap.parse_args()
    nm = Names(json.load(open(a.table)))
    res = {}
    for line in open(a.runs):
        r = json.loads(line)
        if not r.get("abnormal"):
            res[r["run_id"]] = int(bool(r.get("victory")))
    st = collections.Counter()
    with gzip.open(a.out, "wt") as fo:
        for line in open(a.decisions):
            rec = json.loads(line)
            st["records"] += 1
            if rec["run_id"] not in res:
                st["skip|run not in runs.jsonl (abnormal)"] += 1
                continue
            if rec["kind"] not in ("card_reward", "shop", "relic", "remove", "event"):  # map / rest: newer kinds
                st["skip|kind " + rec["kind"]] += 1
                continue
            if rec["source"] in ("bundle", "event_card_select"):
                st["skip|" + rec["source"]] += 1
                continue
            s = state(rec, nm)
            if s is None:
                st["skip|state name unknown"] += 1
                continue
            cands, why = candidates(rec, nm)
            if cands is None:
                st["skip|" + why] += 1
                continue
            ch = rec["chosen"]
            if cands[ch] is None:
                st["skip|chosen remove_card service"] += 1
                continue
            keep = [i for i, c in enumerate(cands) if c is not None]
            row = {
                "r": rec["run_id"],
                "v": a.version,
                "ch": str(rec["char"]).upper(),
                "a": int(rec["asc"]),
                "w": res[rec["run_id"]],
                "srcset": "sim",
            }
            row.update(s)
            k = {
                "relic": "relic",
                "card_reward": "card_reward",
                "shop": "shop",
                "remove": "remove",
                "event": "event",
            }[rec["kind"]]
            row.update(
                {
                    "k": k,
                    "src": "sim:" + rec["source"],
                    "c": [cands[i] for i in keep],
                    "ci": [keep.index(ch)],
                    "base_real": True,
                    "fl": [],
                }
            )
            fo.write(json.dumps(row, separators=(",", ":")) + "\n")
            st["rows|" + k] += 1
    print(json.dumps(dict(st), indent=0))


if __name__ == "__main__":
    main()
