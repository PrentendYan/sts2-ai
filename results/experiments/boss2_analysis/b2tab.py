# -*- coding: utf-8 -*-
"""Tables for act-3 double boss analysis. python3 b2tab.py ROWS_DIR > tables.md"""
import collections, json, math, os, statistics as stt, sys

D = sys.argv[1]
R = [json.loads(l) for m in ("mA", "mB") for l in open(os.path.join(D, "rows_%s.jsonl" % m))]
GROUPS = [
    ("TEST30 (t6q_S2, VeryHigh/30000/DOP2, no exploration)", ("t6q_S2",)),
    ("TEST9 (t6q_S1 + t5c_a10_S1, VeryHigh/9000/DOP2, no exploration)", ("t6q_S1", "t5c_a10_S1")),
    ("TEST3 (t5c_a10_S0, solver default tier, no exploration)", ("t5c_a10_S0",)),
    ("TESTCP (t5c_a10_CP, combat = policy net, no exploration)", ("t5c_a10_CP",)),
    ("GEN30 (r1h2, VeryHigh/30000/DOP2, with exploration)", ("r1h2",)),
    ("GEN9 (r1h, VeryHigh/9000/DOP2, with exploration)", ("r1h",)),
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
P("# Second final Boss analysis (A10 Act 3 double Boss)\n")
P("Data: snapshots from both machines /pool_work/boss2_analysis/snap (r1h / r1h2 are snapshots at extraction time, still growing); only status ok non-abnormal runs; per-run fields come from runs record fights[] (act=3, room=Boss, boss_idx 1/2) + the visible of the last Act 3 decision before boss1 in the decision log.\n")

P("## Table 0 Final Boss entries / win rate per group (wins/entries = % [Wilson 95%])\n")
P("| Group | Final Boss1 | Final Boss2 |\n|---|---|---|")
for gn, gs in GROUPS:
    P("| %s | %s | %s |" % (gn, rate([e["win"] for e in fights(gs, 1)]), rate([e["win"] for e in fights(gs, 2)])))

P("\n## Table 1 Between the two fights: floor gap and HP change (all groups combined, runs that entered Boss2)\n")
allf2 = [e for gn, gs in GROUPS for e in fights(gs, 2)]
c = collections.Counter((e.get("gap_fl"), e.get("gap_heal")) for e in allf2)
P("| Boss2 floor - Boss1 floor | Boss2 entry HP - Boss1 exit HP | Runs |\n|---|---|---|")
for (fl, h), n in c.most_common():
    P("| %s | %s | %d |" % (fl, h, n))
P("\nNo non-combat decision records between the two fights (decisions stop one floor before Boss1) -> no rest site / no card reward / no shop; deck and potions unchanged between fights, only consumed during the Boss1 fight.")

for idx in (2, 1):
    P("\n## Table %s State on entering final Boss%d, won vs lost (mean; median in parentheses)\n" % ("2" if idx == 2 else "6", idx))
    P("| Group | Result | Runs | Entry HP | Max HP | Entry HP% | Boss1 entry HP% | Boss1 HP loss (of max HP) | Potions before Boss1 | Deck size | Attack | Skill | Power | Curse/Status | Upgraded | Relics |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        for lab, sel in (("won", True), ("lost", False)):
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

    P("\n## Table %s Final Boss%d win rate by entry HP%% bucket\n" % ("3" if idx == 2 else "7", idx))
    P("| Group | " + " | ".join(BK) + " |\n|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        P("| %s | %s |" % (gn.split(" ")[0], " | ".join(rate([e["win"] for e in F if bucket(e["hpf"]) == b]) for b in BK)))

    P("\n## Table %s Final Boss%d win rate by Boss identity / hero\n" % ("4" if idx == 2 else "8", idx))
    names = ["Test Subject", "Aeonglass", "Queen+Torch Head"]
    P("| Group | " + " | ".join(names) + " |\n|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        P("| %s | %s |" % (gn.split(" ")[0], " | ".join(rate([e["win"] for e in F if e["bname"] == b]) for b in names)))
    chars = ["Ironclad", "Silent", "Defect", "Regent", "Necrobinder", "Fool"]
    P("\n| Group | " + " | ".join(chars) + " |\n|---|" + "---|" * len(chars))
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        P("| %s | %s |" % (gn.split(" ")[0], " | ".join(rate([e["win"] for e in F if e["r"]["char"] == ch]) for ch in chars)))

    P("\n## Table %s Final Boss%d solver stats, won vs lost (mean per fight)\n" % ("5" if idx == 2 else "9", idx))
    P("Turn count is not recorded (fights[] has no turn field) -> death turn UNKNOWN; decisions (actions executed by the solver in that fight) used as a proxy for fight length. time_limited = searches in that fight that hit the time limit.")
    P("\n| Group | Result | Fights | Actions (median) | Searches | ms per search | Share of searches hitting limit | fail | no_plan | fallback | exec_err | Share of runs with solver_errors |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for gn, gs in GROUPS:
        F = fights(gs, idx)
        for lab, sel in (("won", True), ("lost", False)):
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

P("\n## Table 10 HP-normalised comparison: same-group Boss1 bucket win rates weighted by Boss2 entry HP distribution = expected win rate 'if Boss2 were as hard as Boss1'\n")
P("| Group | Boss2 actual win rate | Expected win rate (Boss1 bucket rate x Boss2 entry distribution) | Boss2 entry distribution <30 / 30-60 / >=60 | Boss1 bucket win rate <30 / 30-60 / >=60 |\n|---|---|---|---|---|")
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

P("\n## Table 11 Boss2 by identity x entry HP bucket (no-exploration test groups merged: TEST30 + TEST9 + TEST3)\n")
TF = [e for gs in (("t6q_S2",), ("t6q_S1", "t5c_a10_S1"), ("t5c_a10_S0",)) for e in fights(gs, 2)]
TF1 = [e for gs in (("t6q_S2",), ("t6q_S1", "t5c_a10_S1"), ("t5c_a10_S0",)) for e in fights(gs, 1)]
P("| Boss | Fight | " + " | ".join(BK) + " | Total |\n|---|---|---|---|---|---|")
for b in ["Test Subject", "Aeonglass", "Queen+Torch Head"]:
    for lab, FF in (("Boss2", TF), ("Boss1", TF1)):
        S = [e for e in FF if e["bname"] == b]
        P("| %s | %s | %s | %s |" % (b, lab, " | ".join(rate([e["win"] for e in S if bucket(e["hpf"]) == k]) for k in BK), rate([e["win"] for e in S])))

P("\n## Table 12 Choice at the last rest site before Boss1 (runs where the floor before Boss1 is a RestSite; no-exploration test groups merged + generation groups)\n")
P("Pre-decision visible HP% vs Boss1 entry HP%: if entry HP ~= pre-decision HP -> no heal (chose upgrade etc.).")
P("| Group | Runs with rest site on prior floor | Entry HP > pre-decision HP (healed) | Mean pre-decision HP% | Mean Boss1 entry HP% |\n|---|---|---|---|---|")
for gn, gs in (("TEST merged", ("t6q_S2", "t6q_S1", "t5c_a10_S1", "t5c_a10_S0")), ("GEN merged", ("r1h2", "r1h"))):
    S = [e for e in fights(gs, 1) if e["pre"].get("kind") == "rest" and e["pre"].get("fl") == e["floor"] - 1]
    heal = [e for e in S if e["hp_in"] > (e["pre"].get("hp") or 0)]
    P("| %s | %d | %d (%.0f%%) | %s | %s |" % (gn, len(S), len(heal), 100 * len(heal) / max(len(S), 1),
        mean([100 * e["pre"]["hp"] / e["pre"]["mhp"] for e in S if e["pre"].get("mhp")]), mean([100 * e["hpf"] for e in S])))

P("\n## Table 10b Counterfactual (inference): same-group Boss2's own bucket win rates weighted by Boss1 entry HP distribution = win rate 'if Boss2 were also entered near full HP like Boss1'\n")
P("Note: runs that entered Boss2 all beat Boss1 (stronger decks, selection bias), bucket samples are small; order-of-magnitude reference only.")
P("| Group | Boss2 actual win rate | Counterfactual win rate | Boss1 entry distribution <30 / 30-60 / >=60 | Boss2 bucket win rate <30 / 30-60 / >=60 |\n|---|---|---|---|---|")
for gn, gs in GROUPS[:3] + GROUPS[4:5]:
    F1, F2 = fights(gs, 1), fights(gs, 2)
    r2 = {b: [e["win"] for e in F2 if bucket(e["hpf"]) == b] for b in BK}
    n1 = {b: sum(bucket(e["hpf"]) == b for e in F1) for b in BK}
    ok = all(r2[b] for b in BK if n1[b])
    exp = sum(n1[b] * (sum(r2[b]) / len(r2[b])) for b in BK if n1[b]) / len(F1) if ok else None
    P("| %s | %.1f%% (%d) | %s | %s | %s |" % (gn.split(" ")[0], 100 * sum(e["win"] for e in F2) / len(F2), len(F2),
        ("%.1f%%" % (100 * exp)) if exp is not None else "-", " / ".join(str(n1[b]) for b in BK),
        " / ".join(("%.0f%% (%d)" % (100 * sum(r2[b]) / len(r2[b]), len(r2[b]))) if r2[b] else "-" for b in BK)))

P("\n## Table 13 HP loss in final Boss1 wins (Boss1 entry HP% - exit HP%, of max HP) by group x Boss1 identity\n")
P("| Group | Test Subject | Aeonglass | Queen+Torch Head | All | Mean exit HP% |\n|---|---|---|---|---|---|")
for gn, gs in GROUPS[:3] + GROUPS[4:5]:
    W = [e for e in fights(gs, 1) if e["win"]]
    cell = lambda S: ("%.1f (%d)" % (stt.mean([100 * (e["hp_in"] - e["hp_out"]) / e["max_hp"] for e in S]), len(S))) if S else "-"
    P("| %s | %s | %s | %s | %s | %s |" % (gn.split(" ")[0], cell([e for e in W if e["bname"] == "Test Subject"]),
        cell([e for e in W if e["bname"] == "Aeonglass"]), cell([e for e in W if e["bname"] == "Queen+Torch Head"]), cell(W),
        mean([100 * e["hp_out"] / e["max_hp"] for e in W])))

P("\n## Table 14 Runs with Boss2 entry HP - Boss1 exit HP != 0 (source of healing between fights UNKNOWN, no decision records)\n")
P("| HP healed | Runs | Boss2 won |\n|---|---|---|")
cc = collections.defaultdict(list)
for e in allf2:
    if e.get("gap_heal"):
        cc[e["gap_heal"]].append(e["win"])
for h in sorted(cc):
    P("| %d | %d | %d |" % (h, len(cc[h]), sum(cc[h])))
