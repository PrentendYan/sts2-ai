# -*- coding: utf-8 -*-
"""A1 sim side: infer.Scorer.state fields of scorer-arm decision records; UNK rates."""
import collections, glob, json, sys
sys.path.insert(0, "../../../code/gen_scorer")
from sts2ai.scorer.infer import Scorer
D = "diag_data"
S = D + "/sc/scorer_v0d"
sc = Scorer(S + "/best.pt", S + "/vocab.json", S + "/engine_table.json", changed_path=S + "/changed_cards.json")
unk = collections.Counter(); tot = collections.Counter(); ex = collections.Counter()
rows = []
for m in ("mA", "mB"):
    for arm in ("scorer_value", "scorer_imit", "policy"):
        for p in sorted(glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm))):
            for line in open(p):
                r = json.loads(line)
                s, miss = sc.state(r)
                v = r["visible"]
                tot["card"] += len(s["deck"]); unk["card"] += sum(1 for t in s["deck"] if t == 1)
                tot["relic"] += len(s["rel"]); unk["relic"] += sum(1 for t in s["rel"] if t == 2)
                tot["potion"] += len(s["pot"]); unk["potion"] += sum(1 for t in s["pot"] if t == 3)
                for x in miss:
                    ex[(arm, x)] += 1
                for pn in v.get("potions") or []:
                    if sc.name_id("potions", pn) is None or sc.tok(sc.name_id("potions", pn)) is None:
                        ex[(arm, "potion unknown: %s" % pn)] += 1
                rows.append({"m": m, "arm": arm, "char": r["char"], "kind": r["kind"], "src": r["source"],
                             "act": s["act"], "af": s["af"], "f": s["f"], "vfloor": v.get("floor"), "plen": len(r.get("path") or []),
                             "hp": s["hp"], "mhp": s["mhp"], "g": s["g"], "nd": len(s["deck"]), "nr": len(s["rel"]),
                             "np": len(s["pot"]), "chosen": r["chosen"], "draft_by": r.get("draft_by"),
                             "run": r["run_id"], "step": r["step"]})
json.dump(rows, open(D + "/a1_sim_rows.json", "w"))
print("UNK rate:", {k: "%d/%d=%.4f" % (unk[k], tot[k], unk[k] / max(tot[k], 1)) for k in tot})
for k, n in ex.most_common(30):
    print(n, k)
