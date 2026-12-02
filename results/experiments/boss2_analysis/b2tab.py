# -*- coding: utf-8 -*-
"""Tables for act-3 double boss analysis. python3 b2tab.py ROWS_DIR > tables.md"""
import collections, json, math, os, statistics as stt, sys

D = sys.argv[1]
R = [json.loads(l) for m in ("mA", "mB") for l in open(os.path.join(D, "rows_%s.jsonl" % m))]
GROUPS = [
    ("TEST30 (t6q_S2, VeryHigh/30000/DOP2, 无探索)", ("t6q_S2",)),
    ("TEST9 (t6q_S1 + t5c_a10_S1, VeryHigh/9000/DOP2, 无探索)", ("t6q_S1", "t5c_a10_S1")),
    ("TEST3 (t5c_a10_S0, 求解器默认档, 无探索)", ("t5c_a10_S0",)),
    ("TESTCP (t5c_a10_CP, 战斗=策略网络, 无探索)", ("t5c_a10_CP",)),
    ("GEN30 (r1h2, VeryHigh/30000/DOP2, 带探索)", ("r1h2",)),
    ("GEN9 (r1h, VeryHigh/9000/DOP2, 带探索)", ("r1h",)),
]
BOSS = {("Test Subject #C{Count}",): "Test Subject", ("Aeonglass",): "Aeonglass", ("Torch Head Amalgam", "Queen"): "Queen+Torch Head"}


def wilson(k, n):
    if n == 0:
        return "-"
    p = k / n; z = 1.96; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return "%.0f-%.0f" % (100 * (c - h), 100 * (c + h))


def rate(xs):
    n = len(xs); k = sum(xs)
    return "%d/%d = %s%% [%s]" % (k, n, ("%.1f" % (100 * k / n)) if n else "-", wilson(k, n))


def mean(xs):
    xs = [x for x in xs if x is not None]
    return ("%.2f" % stt.mean(xs)) if xs else "-"


def med(xs):
    xs = [x for x in xs if x is not None]
    return ("%.1f" % stt.median(xs)) if xs else "-"


def fights(gs, idx):
    out = []
    for r in R:
        if r["g"] not in gs:
            continue
        bs = {b["boss_idx"]: b for b in r["boss"]}
        if idx not in bs:
            continue
        b = bs[idx]; p = r["pre"] or {}
        e = dict(b); e["r"] = r; e["pre"] = p
        e["hpf"] = b["hp_in"] / b["max_hp"] if b["max_hp"] else None
        if idx == 2 and 1 in bs:
            b1 = bs[1]
            e["b1_in"] = b1["hp_in"] / b1["max_hp"]; e["b1_out"] = b1["hp_out"] / b1["max_hp"]
            e["b1_loss"] = (b1["hp_in"] - b1["hp_out"]) / b1["max_hp"]; e["gap_heal"] = b["hp_in"] - b1["hp_out"]
            e["gap_fl"] = b["floor"] - b1["floor"]
        e["bname"] = BOSS.get(tuple(b["enemies"]), "/".join(b["enemies"]))
        out.append(e)
    return out


def bucket(f):
    return "<30%" if f < 0.3 else ("30-60%" if f < 0.6 else ">=60%")


BK = ["<30%", "30-60%", ">=60%"]
P = print
P("# 第二个终局 Boss 分析 (A10 第三幕双 Boss)\n")
P("数据: 两台机器快照 /pool_work/boss2_analysis/snap (r1h / r1h2 为抽取时刻快照, 持续增长); 只取 status ok 非异常局; 每局字段来自 runs 记录 fights[] (act=3, room=Boss, boss_idx 1/2) + 决策记录里 boss1 前最后一条第三幕决策的 visible。\n")

P("## 表 0 各组终局 Boss 进入 / 胜率 (胜/进入 = % [Wilson 95%])\n")
P("| 组 | 终局 Boss1 | 终局 Boss2 |\n|---|---|---|")
for gn, gs in GROUPS:
    P("| %s | %s | %s |" % (gn, rate([e["win"] for e in fights(gs, 1)]), rate([e["win"] for e in fights(gs, 2)])))

P("\n## 表 1 两场之间: 层数差与血量变化 (所有组合计, 进入 Boss2 的局)\n")
allf2 = [e for gn, gs in GROUPS for e in fights(gs, 2)]
c = collections.Counter((e.get("gap_fl"), e.get("gap_heal")) for e in allf2)
P("| Boss2 层 - Boss1 层 | Boss2 进场血 - Boss1 出场血 | 局数 |\n|---|---|---|")
for (fl, h), n in c.most_common():
    P("| %s | %s | %d |" % (fl, h, n))
P("\n两场之间没有任何非战斗决策记录 (决策只到 Boss1 前一层) -> 无篝火 / 无卡牌奖励 / 无商店; 牌组和药水在两场之间不变, 只有 Boss1 战中消耗。")

for idx in (2, 1):
    P("\n## 表 %s 进入终局 Boss%d 时的状态, 胜局 vs 败局 (均值; 中位数在括号)\n" % ("2" if idx == 2 else "6", idx))
    P("| 组 | 结果 | 局数 | 进场血 | 最大血 | 进场血% | Boss1 进场血% | Boss1 战损 (占最大血) | Boss1 前药水数 | 牌组张数 | 攻击 | 技能 | 能力 | 诅咒/状态 | 已升级 | 遗物数 |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        for lab, sel in (("胜", True), ("败", False)):
            S = [e for e in F if e["win"] == sel]
            if not S:
                continue
            P("| %s | %s | %d | %s (%s) | %s | %s (%s) | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                gn.split(" ")[0], lab, len(S), mean([e["hp_in"] for e in S]), med([e["hp_in"] for e in S]), mean([e["max_hp"] for e in S]),
                mean([100 * e["hpf"] for e in S]), med([100 * e["hpf"] for e in S]),
                mean([100 * e["b1_in"] for e in S if "b1_in" in e]) if idx == 2 else mean([100 * e["hpf"] for e in S]),
                mean([100 * e["b1_loss"] for e in S if "b1_loss" in e]) if idx == 2 else "-",
                mean([e["pre"].get("pot") for e in S]), mean([e["pre"].get("deck") for e in S]), mean([e["pre"].get("atk") for e in S]),
                mean([e["pre"].get("skl") for e in S]), mean([e["pre"].get("pow") for e in S]), mean([e["pre"].get("bad") for e in S]),
                mean([e["pre"].get("upg") for e in S]), mean([e["pre"].get("rel") for e in S])))

    P("\n## 表 %s 终局 Boss%d 按进场血%% 分档胜率\n" % ("3" if idx == 2 else "7", idx))
    P("| 组 | " + " | ".join(BK) + " |\n|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        P("| %s | %s |" % (gn.split(" ")[0], " | ".join(rate([e["win"] for e in F if bucket(e["hpf"]) == b]) for b in BK)))

    P("\n## 表 %s 终局 Boss%d 按 Boss 身份 / 英雄分胜率\n" % ("4" if idx == 2 else "8", idx))
    names = ["Test Subject", "Aeonglass", "Queen+Torch Head"]
    P("| 组 | " + " | ".join(names) + " |\n|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        P("| %s | %s |" % (gn.split(" ")[0], " | ".join(rate([e["win"] for e in F if e["bname"] == b]) for b in names)))
    chars = ["Ironclad", "Silent", "Defect", "Regent", "Necrobinder", "Fool"]
    P("\n| 组 | " + " | ".join(chars) + " |\n|---|" + "---|" * len(chars))
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        P("| %s | %s |" % (gn.split(" ")[0], " | ".join(rate([e["win"] for e in F if e["r"]["char"] == ch]) for ch in chars)))

    P("\n## 表 %s 终局 Boss%d 求解器统计, 胜 vs 败 (每场均值)\n" % ("5" if idx == 2 else "9", idx))
    P("回合数没有记录 (fights[] 无 turn 字段) -> 死亡回合 UNKNOWN; 用 decisions (该战求解器执行的动作数) 作战斗长度代理。time_limited = 该战触及时间上限的搜索次数。")
    P("\n| 组 | 结果 | 场数 | 动作数 (中位) | 搜索次数 | 每次搜索 ms | 触上限搜索占比 | fail | no_plan | fallback | exec_err | 局里有 solver_errors 占比 |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        for lab, sel in (("胜", True), ("败", False)):
            S = [e for e in F if e["win"] == sel]
            if not S:
                continue
            ns = sum(e["searches"] or 0 for e in S)
            P("| %s | %s | %d | %s (%s) | %s | %s | %s | %d | %d | %d | %d | %s |" % (
                gn.split(" ")[0], lab, len(S), mean([e["decisions"] for e in S]), med([e["decisions"] for e in S]),
                mean([e["searches"] for e in S]), ("%.0f" % (sum(e["search_ms"] or 0 for e in S) / ns)) if ns else "-",
                ("%.1f%%" % (100 * sum(e["time_limited"] or 0 for e in S) / ns)) if ns else "-",
                sum(e["fail"] or 0 for e in S), sum(e["no_plan"] or 0 for e in S), sum(e["fallback"] or 0 for e in S),
                sum(e["exec_err"] or 0 for e in S), "%.0f%%" % (100 * sum(bool(e["r"]["serr"]) for e in S) / len(S))))

P("\n## 表 10 血量标准化对比: 用同组 Boss1 的分档胜率, 按 Boss2 的进场血分布加权, 得到 '若 Boss2 和 Boss1 一样难' 的期望胜率\n")
P("| 组 | Boss2 实际胜率 | 期望胜率 (Boss1 分档率 x Boss2 进场分布) | Boss2 进场分布 <30 / 30-60 / >=60 | Boss1 分档胜率 <30 / 30-60 / >=60 |\n|---|---|---|---|---|")
for gn, gs in GROUPS:
    F1, F2 = fights(gs, 1), fights(gs, 2)
    if not F2:
        continue
    r1 = {b: [e["win"] for e in F1 if bucket(e["hpf"]) == b] for b in BK}
    n2 = {b: sum(bucket(e["hpf"]) == b for e in F2) for b in BK}
    ok = all(r1[b] for b in BK if n2[b])
    exp = sum(n2[b] * (sum(r1[b]) / len(r1[b])) for b in BK if n2[b]) / len(F2) if ok else None
    P("| %s | %.1f%% (%d) | %s | %s | %s |" % (gn.split(" ")[0], 100 * sum(e["win"] for e in F2) / len(F2), len(F2),
        ("%.1f%%" % (100 * exp)) if exp is not None else "-", " / ".join(str(n2[b]) for b in BK),
        " / ".join(("%.0f%% (%d)" % (100 * sum(r1[b]) / len(r1[b]), len(r1[b]))) if r1[b] else "-" for b in BK)))

P("\n## 表 11 Boss2 按身份 x 进场血分档 (无探索测试组合并: TEST30 + TEST9 + TEST3)\n")
TF = [e for gs in (("t6q_S2",), ("t6q_S1", "t5c_a10_S1"), ("t5c_a10_S0",)) for e in fights(gs, 2)]
TF1 = [e for gs in (("t6q_S2",), ("t6q_S1", "t5c_a10_S1"), ("t5c_a10_S0",)) for e in fights(gs, 1)]
P("| Boss | 战 | " + " | ".join(BK) + " | 合计 |\n|---|---|---|---|---|---|")
for b in ["Test Subject", "Aeonglass", "Queen+Torch Head"]:
    for lab, FF in (("Boss2", TF), ("Boss1", TF1)):
        S = [e for e in FF if e["bname"] == b]
        P("| %s | %s | %s | %s |" % (b, lab, " | ".join(rate([e["win"] for e in S if bucket(e["hpf"]) == k]) for k in BK), rate([e["win"] for e in S])))

P("\n## 表 12 Boss1 前最后一个篝火的选择 (Boss1 前一层是 RestSite 的局; 无探索测试组合并 + 生成组)\n")
P("决策前 visible 血% 与 Boss1 进场血% 对比: 若进场血 ~= 决策前血 -> 没回血 (选了升级等)。")
P("| 组 | 前一层篝火局数 | 进场血 > 决策前血 (回了血) | 决策前血% 均值 | Boss1 进场血% 均值 |\n|---|---|---|---|---|")
for gn, gs in (("TEST 合并", ("t6q_S2", "t6q_S1", "t5c_a10_S1", "t5c_a10_S0")), ("GEN 合并", ("r1h2", "r1h"))):
    S = [e for e in fights(gs, 1) if e["pre"].get("kind") == "rest" and e["pre"].get("fl") == e["floor"] - 1]
    heal = [e for e in S if e["hp_in"] > (e["pre"].get("hp") or 0)]
    P("| %s | %d | %d (%.0f%%) | %s | %s |" % (gn, len(S), len(heal), 100 * len(heal) / max(len(S), 1),
        mean([100 * e["pre"]["hp"] / e["pre"]["mhp"] for e in S if e["pre"].get("mhp")]), mean([100 * e["hpf"] for e in S])))

P("\n## 表 10b 反事实 (推断): 用同组 Boss2 自己的分档胜率, 按 Boss1 的进场血分布加权 = '若 Boss2 也像 Boss1 那样近满血进场' 的胜率\n")
P("注: 进入 Boss2 的局都赢过 Boss1 (牌组偏强, 选择偏差), 分档样本小, 只作量级参考。")
P("| 组 | Boss2 实际胜率 | 反事实胜率 | Boss1 进场分布 <30 / 30-60 / >=60 | Boss2 分档胜率 <30 / 30-60 / >=60 |\n|---|---|---|---|---|")
for gn, gs in GROUPS[:3] + GROUPS[4:5]:
    F1, F2 = fights(gs, 1), fights(gs, 2)
    r2 = {b: [e["win"] for e in F2 if bucket(e["hpf"]) == b] for b in BK}
    n1 = {b: sum(bucket(e["hpf"]) == b for e in F1) for b in BK}
    ok = all(r2[b] for b in BK if n1[b])
    exp = sum(n1[b] * (sum(r2[b]) / len(r2[b])) for b in BK if n1[b]) / len(F1) if ok else None
    P("| %s | %.1f%% (%d) | %s | %s | %s |" % (gn.split(" ")[0], 100 * sum(e["win"] for e in F2) / len(F2), len(F2),
        ("%.1f%%" % (100 * exp)) if exp is not None else "-", " / ".join(str(n1[b]) for b in BK),
        " / ".join(("%.0f%% (%d)" % (100 * sum(r2[b]) / len(r2[b]), len(r2[b]))) if r2[b] else "-" for b in BK)))

P("\n## 表 13 终局 Boss1 胜局的战损 (Boss1 进场血% - 出场血%, 占最大血) 按组 x Boss1 身份\n")
P("| 组 | Test Subject | Aeonglass | Queen+Torch Head | 全部 | 出场血% 均值 |\n|---|---|---|---|---|---|")
for gn, gs in GROUPS[:3] + GROUPS[4:5]:
    W = [e for e in fights(gs, 1) if e["win"]]
    cell = lambda S: ("%.1f (%d)" % (stt.mean([100 * (e["hp_in"] - e["hp_out"]) / e["max_hp"] for e in S]), len(S))) if S else "-"
    P("| %s | %s | %s | %s | %s | %s |" % (gn.split(" ")[0], cell([e for e in W if e["bname"] == "Test Subject"]),
        cell([e for e in W if e["bname"] == "Aeonglass"]), cell([e for e in W if e["bname"] == "Queen+Torch Head"]), cell(W),
        mean([100 * e["hp_out"] / e["max_hp"] for e in W])))

P("\n## 表 14 Boss2 进场血 - Boss1 出场血 != 0 的局 (两场之间回血来源 UNKNOWN, 无决策记录)\n")
P("| 回血量 | 局数 | Boss2 胜 |\n|---|---|---|")
cc = collections.defaultdict(list)
for e in allf2:
    if e.get("gap_heal"):
        cc[e["gap_heal"]].append(e["win"])
for h in sorted(cc):
    P("| %d | %d | %d |" % (h, len(cc[h]), sum(cc[h])))
