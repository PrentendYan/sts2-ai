# -*- coding: utf-8 -*-
"""Paired analysis of search_e.py output (raw greedy vs policy + search on the same fight starts)."""
import glob, json, math, random, sys
from math import comb

rows = []
for p in sys.argv[1:]:
    for f in glob.glob(p):
        rows += [json.loads(l) for l in open(f) if l.strip()]
rows = [r for r in rows if not r["raw"].get("unfinished") and not r["search"].get("unfinished")]

def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 3
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h

def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)

def boot_mean(xs, B=4000, seed=0):
    if not xs: return (float("nan"),) * 3
    rng = random.Random(seed); n = len(xs); m = sum(xs) / n
    bs = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return m, bs[int(0.025 * B)], bs[int(0.975 * B)]

def signtest(d):
    pos = sum(1 for x in d if x > 0); neg = sum(1 for x in d if x < 0)
    return mcnemar(pos, neg), pos, neg

def report(rs, name):
    n = len(rs)
    if n == 0: return
    hl = lambda r, a: r[a]["hp_start"] - r[a]["hp_end"]
    w_raw = sum(r["raw"]["win"] for r in rs); w_s = sum(r["search"]["win"] for r in rs)
    b = sum(1 for r in rs if r["search"]["win"] and not r["raw"]["win"]); c = sum(1 for r in rs if r["raw"]["win"] and not r["search"]["win"])
    d = [hl(r, "search") - hl(r, "raw") for r in rs]
    print("== %s  n=%d" % (name, n))
    print("  win raw    %.3f [%.3f, %.3f]" % wilson(w_raw, n))
    print("  win search %.3f [%.3f, %.3f]" % wilson(w_s, n))
    print("  discordant search-only-win=%d raw-only-win=%d  McNemar exact p=%.4f" % (b, c, mcnemar(b, c)))
    print("  HP lost raw    %.2f [%.2f, %.2f]" % boot_mean([hl(r, "raw") for r in rs]))
    print("  HP lost search %.2f [%.2f, %.2f]" % boot_mean([hl(r, "search") for r in rs]))
    p, pos, neg = signtest(d)
    print("  paired diff (search - raw) HP lost %.2f [%.2f, %.2f]  sign test p=%.4f (search worse %d / better %d)" % (boot_mean(d) + (p, pos, neg)))
    wins_both = [r for r in rs if r["raw"]["win"] and r["search"]["win"]]
    if wins_both:
        d2 = [hl(r, "search") - hl(r, "raw") for r in wins_both]
        print("  HP lost diff among fights both won (n=%d): %.2f [%.2f, %.2f]" % ((len(d2),) + boot_mean(d2)))

report(rows, "all")
for room in ("Elite", "Boss"):
    report([r for r in rows if r["room"] == room], room)
for asc in sorted({r["asc"] for r in rows}):
    report([r for r in rows if r["asc"] == asc], "A%d" % asc)
S = [r["search"] for r in rows]
dec = sum(s["search_decisions"] for s in S)
print("== search cost")
print("  fights %d, search decisions %d, differ from argmax %d (%.3f)" % (len(S), dec, sum(s["differ"] for s in S), sum(s["differ"] for s in S) / max(dec, 1)))
print("  sims/decision %.1f, sim steps/sim %.2f, fork_fail %d, sim_timeouts %d, fallback %d" % (
    sum(s["sims"] for s in S) / max(dec, 1), sum(s["sim_steps"] for s in S) / max(sum(s["sims"] for s in S), 1),
    sum(s["fork_fail"] for s in S), sum(s["sim_timeouts"] for s in S), sum(s["fallback"] for s in S)))
med = sorted(s["secs_med"] for s in S if s["secs_med"] is not None); p90 = sorted(s["secs_p90"] for s in S if s["secs_p90"] is not None)
print("  per-fight median search secs/decision: median %.3f; per-fight p90: median %.3f" % (med[len(med) // 2], p90[len(p90) // 2]))
print("  wall per decision overall: %.3f s (search arm total secs / decisions)" % (sum(s["secs_total"] for s in S) / max(dec, 1)))
dh = [s["div_hand_mean"] for s in S if s["div_hand_mean"]]; di = [s["div_int_mean"] for s in S if s["div_int_mean"]]
print("  info-set diversity per candidate (K sims): distinct leaf hands %.2f, distinct leaf enemy intents %.2f" % (sum(dh) / len(dh), sum(di) / len(di)))
print("  raw decisions/fight %.1f, search decisions/fight %.1f" % (sum(r["raw"]["decisions"] for r in rows) / len(rows), dec / len(rows)))
