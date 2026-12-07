# -*- coding: utf-8 -*-
"""t4q tables: python3 t4stats.py lines_mA.jsonl lines_mB.jsonl"""
import json, math, sys
from collections import Counter, defaultdict
L = [json.loads(l) for p in sys.argv[1:] for l in open(p)]
R = [x for x in L if x["t"] == "run"]
AGG = [x for x in L if x["t"] == "agg"]
HER = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder")
ARMS = ("P", "Qc", "Qall")
R = [r for r in R if r["char"] in HER]

def met(r):
    ea = r["end_act"] or 0
    return {"B1": bool(r["b1"] or r["win"] or ea >= 2), "B2": bool(r["b2"] or r["win"] or ea >= 3),
            "B3a": bool(r["b3a"] or r["win"]), "WIN": bool(r["win"])}

def mcn(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)

def pct(x, n):
    return "%.1f" % (100.0 * x / n) if n else "-"

def sel(arm, m=None, ch=None):
    return [r for r in R if r["arm"] == arm and (m is None or r["m"] == m) and (ch is None or r["char"] == ch)]

print("## Per arm (five heroes, abnormal runs excluded from denominator)\n")
print("| Arm | Runs | Abnormal runs | Abnormal % | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | Win % | Mean floor reached |")
print("|---|---|---|---|---|---|---|---|---|")
for a in ARMS:
    rs = sel(a); ok = [r for r in rs if not r["abn"]]; n = len(ok); m = [met(r) for r in ok]
    fl = [r["floors"] for r in ok if r["floors"] is not None]
    print("| %s | %d | %d | %s | %s | %s | %s | %s | %.1f |" % (a, n, len(rs) - n, pct(len(rs) - n, len(rs)),
          *(pct(sum(x[k] for x in m), n) for k in ("B1", "B2", "B3a", "WIN")), sum(fl) / max(len(fl), 1)))
print()
by = {(r["m"], r["idx"], r["arm"]): r for r in R}
print("## McNemar (paired same machine same seed, both runs normal; exact two-sided; b = scorer arm passed and P did not, c = P passed and scorer arm did not)\n")
print("| Comparison | Scope | Metric | Pairs | Scorer arm % | P % | Diff (pts) | b | c | p |")
print("|---|---|---|---|---|---|---|---|---|---|")
for a in ("Qc", "Qall"):
    for mach in (None, "mA", "mB"):
        for k in ("B2", "B1"):
            prs = []
            for (m, idx, arm), r in by.items():
                if arm != "P" or (mach and m != mach):
                    continue
                q = by.get((m, idx, a))
                if q is None or q["abn"] or r["abn"]:
                    continue
                prs.append((met(q)[k], met(r)[k]))
            n = len(prs); b = sum(x and not y for x, y in prs); c = sum(y and not x for x, y in prs)
            xa = sum(x for x, _ in prs); xp = sum(y for _, y in prs)
            print("| %s vs P | %s | %s | %d | %s | %s | %+.1f | %d | %d | %.4f |" % (a, mach or "both", k, n, pct(xa, n), pct(xp, n), 100.0 * (xa - xp) / max(n, 1), b, c, mcn(b, c)))
print()
print("## Per hero / per machine Act 2 Boss % (normal runs)\n")
print("| Group | P | Qc | Qall |")
print("|---|---|---|---|")
for ch in HER:
    cells = []
    for a in ARMS:
        ok = [r for r in sel(a, ch=ch) if not r["abn"]]
        cells.append("%s (%d)" % (pct(sum(met(r)["B2"] for r in ok), len(ok)), len(ok)))
    print("| %s | %s |" % (ch, " | ".join(cells)))
for m in ("mA", "mB"):
    cells = []
    for a in ARMS:
        ok = [r for r in sel(a, m=m) if not r["abn"]]
        cells.append("%s (%d)" % (pct(sum(met(r)["B2"] for r in ok), len(ok)), len(ok)))
    print("| %s | %s |" % (m, " | ".join(cells)))
print()
print("## Scorer usage (scorer steps / fallback steps, five heroes normal runs)\n")
print("| Arm | card_reward | shop | relic | remove | event | Total fallbacks | scorer_error | Fallback reasons |")
print("|---|---|---|---|---|---|---|---|---|")
for a in ARMS:
    tot = defaultdict(lambda: [0, 0]); why = Counter()
    for r in sel(a):
        for k, c in ((r["draft"] or {}).get("by_kind") or {}).items():
            tot[k][0] += c.get("scorer", 0); tot[k][1] += c.get("fallback", 0)
        for k, v in ((r["draft"] or {}).get("fallback_reasons") or {}).items():
            why[k] += v
    se = sum(v for k, v in why.items() if "scorer_error" in k)
    print("| %s | %s | %d | %d | %s |" % (a, " | ".join("%d / %d" % tuple(tot[k]) for k in ("card_reward", "shop", "relic", "remove", "event")),
          sum(v[1] for v in tot.values()), se, "; ".join("%s: %d" % kv for kv in why.most_common(5)) or "-"))
print()
print("## Card reward behaviour (five heroes; decision records)\n")
print("| Arm | Act 1 first 5 floors skip rate (screens with a skip option) | Skip rate over all card reward screens | Attack share of chosen cards | Mean deck size (end of run, normal runs) |")
print("|---|---|---|---|---|")
for a in ARMS:
    c = Counter()
    for g in AGG:
        if g["arm"] == a:
            c.update(g["c"])
    ds = [r["deck_size"] for r in sel(a) if not r["abn"] and r["deck_size"] is not None]
    print("| %s | %s%% (%d/%d) | %s%% (%d/%d) | %s%% (%d/%d) | %.1f (n=%d) |" % (a, pct(c["a1f5_skip"], c["a1f5_n"]), c["a1f5_skip"], c["a1f5_n"],
          pct(c["all_skip"], c["all_n"]), c["all_skip"], c["all_n"], pct(c["atk"], c["picks"]), c["atk"], c["picks"], sum(ds) / max(len(ds), 1), len(ds)))
print()
fb = Counter()
for g in AGG:
    for k, v in g["c"].items():
        if k.startswith("fb|"):
            fb[(g["arm"], k)] += v
print("decision-level fallback (all heroes):", dict(fb) or "none")
st = Counter((r["arm"], r["status"]) for r in R)
print("status:", dict(st))
print("settings:", {a: sel(a)[0]["settings"] for a in ARMS if sel(a)}, "gen_commit:", Counter(r["gen_commit"] for r in R))
print("abnormal:", [(r["arm"], r["m"], r["seed"], r["char"], r["status"]) for r in R if r["abn"]])
