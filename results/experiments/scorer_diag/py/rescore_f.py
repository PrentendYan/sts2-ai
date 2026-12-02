# -*- coding: utf-8 -*-
"""Effect of the sim global-floor offset (path length vs human floor numbering) and of pe=1 on scorer argmax."""
import collections, glob, json, sys
sys.path.insert(0, "../../../code/gen_scorer")
from sts2ai.scorer import infer as I
D = "diag_data"
S = D + "/sc/scorer_v0d"
sc = I.Scorer(S + "/best.pt", S + "/vocab.json", S + "/engine_table.json")
orig_state = I.Scorer.state
OFF = {1: 0, 2: 17, 3: 33, 4: 49}
def hstate(self, rec):
    s, miss = orig_state(self, rec)
    s["f"] = float(OFF.get(s["act"], 0) + s["af"])
    return s, miss
def am(res, key):
    vals = [c[key] for c in res["candidates"]]
    if any(v is None for v in vals) or not vals:
        return None
    return max(range(len(vals)), key=lambda j: vals[j])
st = collections.Counter()
for m in ("mA",):
    for arm, key in (("scorer_value", "score"), ("scorer_imit", "imitation")):
        for p in sorted(glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm))):
            for line in open(p):
                r = json.loads(line)
                if r["kind"] == "event" or r["act"] == 1:
                    continue
                I.Scorer.state = orig_state
                a = am(sc.score(r), key)
                I.Scorer.state = hstate
                b = am(sc.score(r), key)
                if a is None:
                    continue
                st[(arm, r["kind"], "n")] += 1
                st[(arm, r["kind"], "chg")] += a != b
for k in sorted(st):
    print(k, st[k])
