# -*- coding: utf-8 -*-
"""Infer start states (deck ids, relics, hp, max hp, gold) per character|ascension from the run records by
undoing every floor's recorded changes from the final deck / relics. Used for characters missing from the
engine table (Fool); for the others the result is compared with the table (check of the method).

python -m sts2ai.scorer.starts --runs a.jsonl.gz,b.jsonl.gz --table engine_table.json --out starts.json
"""

import argparse
import collections
import json

from sts2ai import rundata as R


def infer_one(r):
    p0 = r["players"][0]
    ids = collections.Counter(c.get("id") for c in p0.get("deck") or [])
    rel = collections.Counter(x.get("id") for x in p0.get("relics") or [])
    first = None
    for act in r["map_point_history"]:
        for fl in act:
            for s in fl.get("player_stats") or []:
                if first is None:
                    first = s
                for c in s.get("cards_gained") or []:
                    ids[c.get("id")] -= 1
                for c in s.get("cards_removed") or []:
                    ids[c.get("id")] += 1
                for t in s.get("cards_transformed") or []:
                    ids[(t.get("final_card") or {}).get("id")] -= 1
                    ids[(t.get("original_card") or {}).get("id")] += 1
                for rc in s.get("relic_choices") or []:
                    if rc.get("was_picked"):
                        rel[rc.get("choice")] -= 1
                for rid in s.get("relics_removed") or []:
                    rel[rid] += 1
    if first is None:
        return None
    deck = tuple(sorted((k, v) for k, v in ids.items() if v))
    relics = tuple(sorted((k, v) for k, v in rel.items() if v))
    hp = (
        first.get("current_hp", 0)
        + first.get("damage_taken", 0)
        - first.get("hp_healed", 0)
    )
    mhp = (
        first.get("max_hp", 0)
        - first.get("max_hp_gained", 0)
        + first.get("max_hp_lost", 0)
    )
    gold = (
        first.get("current_gold", 0)
        - first.get("gold_gained", 0)
        + first.get("gold_spent", 0)
        + first.get("gold_lost", 0)
    )
    return deck, relics, mhp, gold, hp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    table = json.load(open(a.table))
    votes = collections.defaultdict(lambda: [collections.Counter() for _ in range(5)])
    n = collections.Counter()
    for path in a.runs.split(","):
        for r in R.iter_runs(path):
            if R.filter_reason(r, None):
                continue
            key = "%s|%d" % (
                r["players"][0]["character"].split(".", 1)[-1].title(),
                int(r.get("ascension") or 0),
            )
            x = infer_one(r)
            if x is None:
                continue
            n[key] += 1
            for i in range(5):
                votes[key][i][x[i]] += 1
    out, check = {}, {}
    for key, vs in sorted(votes.items()):
        tops = [v.most_common(1)[0] for v in vs]
        deck = [[cid, False] for cid, k in tops[0][0] for _ in range(k) if k > 0]
        relics = [rid for rid, k in tops[1][0] for _ in range(k) if k > 0]
        st = {
            "deck": deck,
            "relics": relics,
            "max_hp": tops[2][0],
            # Neow floor records hp healed from 0, so hp is not recoverable; engine table rule: 80% at A2+
            "hp": int(tops[2][0] * 0.8) if int(key.split("|")[1]) >= 2 else tops[2][0],
            "gold": tops[3][0],
            "player_name": key.split("|")[0],
            "inferred": True,
            "n_runs": n[key],
            "share": [round(t[1] / n[key], 3) for t in tops],
        }
        out[key] = st
        ref = table["starts"].get(key)
        if ref:
            check[key] = {
                "deck_same": sorted(c for c, _ in ref["deck"])
                == sorted(c for c, _ in deck),
                "relics_same": sorted(ref["relics"]) == sorted(relics),
                "max_hp_same": ref["max_hp"] == st["max_hp"],
                "hp_same": ref["hp"] == st["hp"],
                "gold_same": ref["gold"] == st["gold"],
                "n": n[key],
                "share": st["share"],
            }
    json.dump({"starts": out, "check": check}, open(a.out, "w"), indent=1)
    for k, v in check.items():
        print(k, v)
    for k, v in out.items():
        if k.startswith("Fool"):
            print(
                k,
                v["n_runs"],
                v["share"],
                v["max_hp"],
                v["gold"],
                v["relics"],
                len(v["deck"]),
            )


if __name__ == "__main__":
    main()
