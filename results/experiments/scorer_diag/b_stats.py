# -*- coding: utf-8 -*-
"""B: ablation arms (out/t3abl/<arm>) paired with the t3arm P arm (same machine + seed), 5 heroes."""
import collections, glob, json, math, sys
D = "diag_data"
HER = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder")
def load(root, arm, m):
    out = {}; abn = 0
    for p in glob.glob("%s/%s/%s/w*_runs_*.jsonl" % (root, m, arm)):
        for line in open(p):
            if not line.endswith("}\n"):
                continue
            r = json.loads(line)
            if r["char"] not in HER:
                continue
            if r.get("abnormal") or "abnormal" in p:
                abn += 1; continue
            out[(m, r["seed"])] = r
    return out, abn
def binom_p(b, c):
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    s = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * s)
MET = (("B1", "beat_act1_boss"), ("B2", "beat_act2_boss"), ("B3a", "beat_act3_boss1"), ("WIN", "victory"))
P = {}; Pab = 0
for m in ("mA", "mB"):
    x, a = load(D, "policy", m); P.update(x); Pab += a
arms = sys.argv[1].split(",")
rows = []
print("| arm | runs | abnormal | beat B1 % | beat B2 % | beat B3a % | win % | mean floors | B2 vs P: b/c, p | B1 vs P: b/c, p | scorer steps / fallback (by kind) |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
def line(name, R, ab):
    n = len(R)
    if not n:
        print("| %s | 0 |" % name); return
    rate = {k: 100 * sum(bool(r.get(f)) for r in R.values()) / n for k, f in MET}
    fl = sum(r.get("floors_reached") or 0 for r in R.values()) / n
    pr = {}
    for k, f in (("B2", "beat_act2_boss"), ("B1", "beat_act1_boss")):
        b = c = 0
        for key, r in R.items():
            q = P.get(key)
            if q is None:
                continue
            a1, p1 = bool(r.get(f)), bool(q.get(f))
            b += a1 and not p1; c += p1 and not a1
        pr[k] = "%d/%d, %.4f" % (b, c, binom_p(b, c))
    use = collections.Counter()
    for r in R.values():
        for kind, cc in ((r.get("draft") or {}).get("by_kind") or {}).items():
            use[(kind, "s")] += cc.get("scorer", 0); use[(kind, "f")] += cc.get("fallback", 0)
    us = ", ".join("%s %d/%d" % (k, use[(k, "s")], use[(k, "f")]) for k in ("card_reward", "shop", "relic", "remove", "event") if use[(k, "s")] or use[(k, "f")])
    print("| %s | %d | %d | %.1f | %.1f | %.1f | %.1f | %.1f | %s | %s | %s |" % (name, n, ab, rate["B1"], rate["B2"], rate["B3a"], rate["WIN"], fl, pr["B2"], pr["B1"], us))
line("P (t3arm)", P, Pab)
for arm in ("scorer_value", "scorer_imit"):
    R = {}; ab = 0
    for m in ("mA", "mB"):
        x, a = load(D, arm, m); R.update(x); ab += a
    line({"scorer_value": "V all (t3arm, old infer)", "scorer_imit": "I all (t3arm, old infer)"}[arm], R, ab)
for arm in arms:
    R = {}; ab = 0
    for m in ("mA", "mB"):
        x, a = load(D + "/abl", arm, m); R.update(x); ab += a
    line(arm, R, ab)
