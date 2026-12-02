# -*- coding: utf-8 -*-
"""t5c tables: python3 t5stats.py lines_mA.jsonl lines_mB.jsonl"""
import json, math, sys
from collections import defaultdict
R = [json.loads(l) for p in sys.argv[1:] for l in open(p)]
HER = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder")
R = [r for r in R if r["char"] in HER]
ARMS = [("a10_S0", "A10 S0"), ("a10_S1", "A10 S1"), ("a10_CP", "A10 CP"), ("a0_S0", "A0 S0"), ("a0_CP", "A0 CP")]


def met(r):
    ea = r["end_act"] or 0
    return {"B1": bool(r["b1"] or r["win"] or ea >= 2), "B2": bool(r["b2"] or r["win"] or ea >= 3),
            "B3a": bool(r["b3a"] or r["win"]), "WIN": bool(r["win"])}


def mcn(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def pct(x, n):
    return "%.1f" % (100.0 * x / n) if n else "-"


def sel(arm, ch=None, ok=True):
    return [r for r in R if r["arm"] == arm and (ch is None or r["char"] == ch) and (not ok or not r["abn"])]


def mean(xs):
    xs = [x for x in xs if x is not None]
    return (sum(xs) / len(xs), len(xs)) if xs else (None, 0)


for asc, title in ((10, "表 1 A10"), (0, "表 2 A0")):
    print("## %s (五英雄, 异常局不进分母)\n" % title)
    print("| 臂 | 局数 | 异常局 | 一幕 Boss % | 二幕 Boss % | 三幕首个 Boss % | 通关 % | 平均层数 | 每局引擎 CPU 秒 | 每局墙钟秒 |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    for a, nm in ARMS:
        if not a.startswith("a%d_" % asc):
            continue
        allr = sel(a, ok=False); ok = sel(a); n = len(ok); m = [met(r) for r in ok]
        print("| %s | %d | %d | %s | %s | %s | %s | %.1f | %.1f | %.1f |" % (nm, n, len(allr) - n,
              *(pct(sum(x[k] for x in m), n) for k in ("B1", "B2", "B3a", "WIN")),
              mean([r["floors"] for r in ok])[0] or 0, mean([r["cpu_s"] for r in ok])[0] or 0, mean([r["wall_s"] for r in ok])[0] or 0))
    print()

print("## 表 3 Boss 战 (进入局数 / 该战胜率; 战斗记录 fights, 正常局)\n")
print("| 臂 | 一幕 Boss 进入 | 一幕 Boss 胜率 | 二幕 Boss 进入 | 二幕 Boss 胜率 | 终局 Boss 1 进入 | 终局 Boss 1 胜率 | 终局 Boss 2 进入 | 终局 Boss 2 胜率 |")
print("|---|---|---|---|---|---|---|---|---|")
for a, nm in ARMS:
    cells = []
    for act, bi in ((1, 1), (2, 1), (3, 1), (3, 2)):
        fs = [f for r in sel(a) for f in r["fights"] if f[0] == act and f[1] == "Boss" and f[2] == bi]
        w = sum(1 for f in fs if f[6]); cells += ["%d" % len(fs), pct(w, len(fs))]
    print("| %s | %s |" % (nm, " | ".join(cells)))
print()

print("## 表 4 每场战斗平均掉血 (hp_in - hp_out; 输掉的战斗 hp_out = 0; 括号 = 场数)\n")
print("| 臂 | 幕 | 普通 | 精英 | Boss |")
print("|---|---|---|---|---|")
for a, nm in ARMS:
    for act in (1, 2, 3, "全部"):
        cells = []
        for room in ("Monster", "Elite", "Boss"):
            xs = [f[3] - f[4] for r in sel(a) for f in r["fights"] if f[1] == room and (act == "全部" or f[0] == act)
                  and f[3] is not None and f[4] is not None]
            mu, k = mean(xs); cells.append("%.1f (%d)" % (mu, k) if k else "- (0)")
        print("| %s | %s | %s |" % (nm, act, " | ".join(cells)))
print()

by = {(r["m"], r["idx"], r["arm"]): r for r in R}
print("## McNemar (同机同种子成对, 两局都正常; 精确双侧; b = 比较臂过 S0 没过, c = S0 过比较臂没过)\n")
print("| 对比 | 指标 | 对数 | 比较臂 % | S0 % | 差 (点) | b | c | p |")
print("|---|---|---|---|---|---|---|---|---|")
for x, base, ks in (("a10_S1", "a10_S0", ("B2", "WIN", "B3a")), ("a10_CP", "a10_S0", ("B2", "WIN")), ("a0_CP", "a0_S0", ("B2", "WIN"))):
    for k in ks:
        prs = []
        for (m, idx, arm), r in by.items():
            if arm != base:
                continue
            q = by.get((m, idx, x))
            if q is None or q["abn"] or r["abn"]:
                continue
            prs.append((met(q)[k], met(r)[k]))
        n = len(prs); b = sum(p and not s for p, s in prs); c = sum(s and not p for p, s in prs)
        xa = sum(p for p, _ in prs); xs = sum(s for _, s in prs)
        print("| %s vs %s | %s | %d | %s | %s | %+.1f | %d | %d | %.4f |" % (x, base, k, n, pct(xa, n), pct(xs, n), 100.0 * (xa - xs) / max(n, 1), b, c, mcn(b, c)))
print()
# terminal boss fight win rate, paired is not possible (different entry sets): two-proportion z test (unpaired, info only)
print("## 终局 Boss 战胜率差 (S1 vs S0, A10; 两样本比例 z 检验, 不成对)\n")
print("| 战 | S1 胜/进入 | S0 胜/进入 | 差 (点) | z | p |")
print("|---|---|---|---|---|---|")
for act, bi, nm in ((3, 1, "终局 Boss 1"), (3, 2, "终局 Boss 2")):
    st = []
    for a in ("a10_S1", "a10_S0"):
        fs = [f for r in sel(a) for f in r["fights"] if f[0] == act and f[1] == "Boss" and f[2] == bi]
        st.append((sum(1 for f in fs if f[6]), len(fs)))
    (w1, n1), (w0, n0) = st
    if n1 and n0:
        pp = (w1 + w0) / (n1 + n0); se = math.sqrt(pp * (1 - pp) * (1 / n1 + 1 / n0)) if 0 < pp < 1 else 0
        z = ((w1 / n1) - (w0 / n0)) / se if se else 0.0
        p = math.erfc(abs(z) / math.sqrt(2))
        print("| %s | %d/%d (%s%%) | %d/%d (%s%%) | %+.1f | %.2f | %.4f |" % (nm, w1, n1, pct(w1, n1), w0, n0, pct(w0, n0), 100 * (w1 / n1 - w0 / n0), z, p))
    else:
        print("| %s | %d/%d | %d/%d | - | - | - |" % (nm, w1, n1, w0, n0))
print()
print("## 分英雄 通关 % / 二幕 Boss % (正常局数)\n")
print("| 英雄 | " + " | ".join(nm for _, nm in ARMS) + " |")
print("|---|" + "---|" * len(ARMS))
for ch in HER:
    cells = []
    for a, _ in ARMS:
        ok = sel(a, ch); m = [met(r) for r in ok]
        cells.append("%s / %s (%d)" % (pct(sum(x["WIN"] for x in m), len(ok)), pct(sum(x["B2"] for x in m), len(ok)), len(ok)))
    print("| %s | %s |" % (ch, " | ".join(cells)))
print()
print("## 分机器 通关 % / 二幕 Boss %\n")
for mach in ("mA", "mB"):
    cells = []
    for a, _ in ARMS:
        ok = [r for r in sel(a) if r["m"] == mach]; m = [met(r) for r in ok]
        cells.append("%s / %s (%d)" % (pct(sum(x["WIN"] for x in m), len(ok)), pct(sum(x["B2"] for x in m), len(ok)), len(ok)))
    print("| %s | %s |" % (mach, " | ".join(cells)))
print()
print("## 求解器统计 (每局均值, 正常局)\n")
print("| 臂 | 搜索次数 | 每次搜索 ms | 触及时间上限的搜索占比 | 失败 | 退回策略 | solver_errors |")
print("|---|---|---|---|---|---|---|")
for a, nm in ARMS:
    ok = sel(a); sv = [r["solver"] or {} for r in ok]; n = max(len(ok), 1)
    se = sum(s.get("searches", 0) for s in sv); ms = sum(s.get("search_ms", 0) for s in sv); tl = sum(s.get("time_limited", 0) for s in sv)
    print("| %s | %.1f | %s | %s | %d | %d | %d |" % (nm, se / n, "%.0f" % (ms / se) if se else "-", pct(tl, se),
          sum(s.get("fail", 0) for s in sv), sum(s.get("fallback", 0) for s in sv), sum(len(r.get("solver_errors") or []) if isinstance(r.get("solver_errors"), list) else (r.get("solver_errors") or 0) for r in ok)))
print()
from collections import Counter
print("status:", dict(Counter((r["arm"], r["status"]) for r in R)))
print("settings:", {a: sel(a, ok=False)[0]["set"] for a, _ in ARMS if sel(a, ok=False)})
print("combat:", dict(Counter((r["arm"], r["combat"]) for r in R)), "gen_commit:", dict(Counter(r["gen_commit"] for r in R)))
print("asc:", dict(Counter((r["arm"], r["asc"]) for r in R)))
print("abnormal:", [(r["arm"], r["m"], r["seed"], r["char"], r["status"]) for r in R if r["abn"]])
