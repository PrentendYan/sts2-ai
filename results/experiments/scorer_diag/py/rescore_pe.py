# -*- coding: utf-8 -*-
"""Fixed infer: shop argmax with real price + pe=0 (as deployed) vs real price + pe=1 vs human-estimated price + pe=1."""
import collections, glob, json, sys
sys.path.insert(0, "../../../code/gen_scorer")
from sts2ai.scorer import infer as I
D = "diag_data"
S = D + "/sc/scorer_v0d"
sc = I.Scorer(S + "/best.pt", S + "/vocab.json", S + "/engine_table.json")
orig_after = I.Scorer.after
def mk(mode):
    def f(self, rec, s, c):
        if mode == "est" and c.get("price") is not None and c["action"] != "leave_room":
            c = {k: v for k, v in c.items() if k != "price"}
        outs, why = orig_after(self, rec, s, c)
        if outs and mode in ("pe1", "est"):
            outs = [dict(o, pe=1) if o.get("price") else o for o in outs]
        return outs, why
    return f
def am(res, key):
    vals = [c[key] for c in res["candidates"]]
    return None if any(v is None for v in vals) else max(range(len(vals)), key=lambda j: vals[j])
st = collections.Counter(); typ = collections.Counter()
for m in ("mA",):
    for arm, key in (("scorer_value", "score"), ("scorer_imit", "imitation")):
        for p in sorted(glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm))):
            for line in open(p):
                r = json.loads(line)
                if r["kind"] != "shop":
                    continue
                res = {}
                for mode in ("pe0", "pe1", "est"):
                    I.Scorer.after = mk(mode)
                    res[mode] = am(sc.score(r), key)
                if res["pe0"] is None:
                    continue
                st[(arm, "n")] += 1
                for mode in ("pe1", "est"):
                    st[(arm, mode + "_chg")] += res[mode] != res["pe0"]
                for mode in ("pe0", "pe1", "est"):
                    c = r["candidates"][res[mode]]
                    typ[(arm, mode, c["action"])] += 1
for k in sorted(st): print(k, st[k])
for k in sorted(typ): print(k, typ[k])
