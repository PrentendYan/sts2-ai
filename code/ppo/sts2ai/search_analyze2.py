# -*- coding: utf-8 -*-
"""Per-arm paired analysis of search_e2.py output versus the raw arm on the same fights."""
import glob, json, math, random, re, sys
from math import comb

files = [f for p in sys.argv[1:] if not p.endswith(".log") for f in glob.glob(p)]
logs = [f for p in sys.argv[1:] if p.endswith(".log") for f in glob.glob(p)]
rows = [json.loads(l) for f in files for l in open(f) if l.strip()]
by = {}
for r in rows:
    by.setdefault((r["seed"], r["fid"]), {})[r["arm"]] = r
arms = sorted({r["arm"] for r in rows} - {"raw"})

def wilson(k, n, z=1.96):
    if n == 0: return float("nan"), float("nan"), float("nan")
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, c - h, c + h

def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)

def boot(xs, B=4000):
    if not xs: return float("nan"), float("nan"), float("nan")
    rng = random.Random(0); n = len(xs)
    bs = sorted(sum(xs[rng.randrange(n)] for _ in range(n)) / n for _ in range(B))
    return sum(xs) / n, bs[int(.025 * B)], bs[int(.975 * B)]

py_per_row = gpu_per_row = None
for f in logs:
    last = [l for l in open(f) if l.startswith("SEED")]
    if last:
        m = re.search(r"py_cpu (\d+) rows (\d+) gpu_calls \d+ gpu_s (\d+)", last[-1])
        if m:
            py_per_row = int(m.group(1)) / max(int(m.group(2)), 1); gpu_per_row = int(m.group(3)) / max(int(m.group(2)), 1)

hl = lambda r: r["hp_start"] - r["hp_end"]
print("python CPU s/row %s, GPU s/row %s" % (py_per_row, gpu_per_row))
summary = []
for arm in arms:
    pairs = [(v["raw"], v[arm]) for v in by.values() if "raw" in v and arm in v
             and not v["raw"].get("unfinished") and not v[arm].get("unfinished")]
    print("=" * 8, arm, "paired fights", len(pairs))
    for room in ("Boss", "Elite", "all"):
        P = [p for p in pairs if room == "all" or p[0]["room"] == room]
        n = len(P)
        if not n: continue
        wr = sum(a["win"] for a, _ in P); ws = sum(b["win"] for _, b in P)
        b = sum(1 for a, s in P if s["win"] and not a["win"]); c = sum(1 for a, s in P if a["win"] and not s["win"])
        d = [hl(s) - hl(a) for a, s in P]
        m, lo, hi = boot(d)
        p = mcnemar(b, c)
        print("  %-5s n=%3d win raw %.3f [%.3f,%.3f] search %.3f [%.3f,%.3f] diff %+.3f | disc %d:%d McNemar p=%.4f | HP lost diff %+.2f [%+.2f,%+.2f]"
              % ((room, n) + wilson(wr, n) + wilson(ws, n) + ((ws - wr) / n, b, c, p, m, lo, hi)))
        if room == "all" or room == "Boss":
            meets = ((ws - wr) / n >= 0.05 and p < 0.05 and ws > wr) or (m <= -3 and hi < 0)
            summary.append((arm, room, n, round((ws - wr) / n, 3), round(p, 4), round(m, 2), round(lo, 2), round(hi, 2), meets))
    S = [s for _, s in pairs]
    dec = sum(s["search_decisions"] for s in S)
    if dec:
        eng = sum(s["child_cpu"] + s["eng_cpu"] for s in S) / dec
        rows_d = sum(s["rows"] for s in S) / dec
        print("  deviates %.3f of %d decisions | sims/dec %.1f steps/sim %.1f | engine CPU s/dec %.3f | policy rows/dec %.0f -> python CPU s/dec %s | truncated sims %d | fork_fail %d sim_err %d"
              % (sum(s["differ"] for s in S) / dec, dec, sum(s["sims"] for s in S) / dec, sum(s["sim_steps"] for s in S) / max(sum(s["sims"] for s in S), 1),
                 eng, rows_d, None if py_per_row is None else round(rows_d * py_per_row, 3), sum(s["truncated"] for s in S),
                 sum(s["fork_fail"] for s in S), sum(s["sim_err"] for s in S)))
print("CRITERION (win >= +5pp with p<0.05, or HP lost <= -3 with CI excluding 0):")
for t in summary:
    print("  ", t)
