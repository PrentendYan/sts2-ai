# -*- coding: utf-8 -*-
"""Rescore recorded shop decisions: original infer vs gold-not-double-subtracted infer; also pe=1 variant."""
import collections, glob, json, sys
sys.path.insert(0, "../../../code/gen_scorer")
import sts2ai.decision_log  # noqa
from sts2ai.scorer import infer as I
D = "diag_data"
S = D + "/sc/scorer_v0d"
sc = I.Scorer(S + "/best.pt", S + "/vocab.json", S + "/engine_table.json")
orig_after = I.Scorer.after

def fixed_after(self, rec, s, c):
    outs, why = orig_after(self, rec, s, c)
    if outs:
        outs = [dict(o, g=s["g"]) if o.get("price") else o for o in outs]
    return outs, why

def pick(res, key):
    vals = [c[key] for c in res["candidates"]]
    if any(v is None for v in vals):
        return None
    return max(range(len(vals)), key=lambda j: vals[j]), res
stat = collections.Counter(); typ = collections.Counter()
for m in ("mA", "mB"):
    for arm, key in (("scorer_value", "score"), ("scorer_imit", "imitation"), ("policy", "score"), ("policy", "imitation")):
        for p in sorted(glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm))):
            for line in open(p):
                r = json.loads(line)
                if r["kind"] != "shop":
                    continue
                I.Scorer.after = orig_after
                a = pick(sc.score(r), key)
                I.Scorer.after = fixed_after
                b = pick(sc.score(r), key)
                if a is None or b is None:
                    continue
                ca, cb = r["candidates"][a[0]], r["candidates"][b[0]]
                tag = (arm, key)
                stat[tag + ("n",)] += 1
                stat[tag + ("changed",)] += a[0] != b[0]
                typ[tag + ("orig", ca["action"] if ca.get("opt") != "leave" else "leave")] += 1
                typ[tag + ("fixed", cb["action"] if cb.get("opt") != "leave" else "leave")] += 1
for k in sorted(stat):
    print(k, stat[k])
for k in sorted(typ):
    print(k, typ[k])
