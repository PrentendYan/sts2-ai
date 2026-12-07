# -*- coding: utf-8 -*-
"""Merge diag_mA.json + diag_mB.json -> markdown tables."""

import collections
import json
import statistics
import sys

C = collections.defaultdict(collections.Counter)
N = []
for m in ("mA", "mB"):
    j = json.load(open("diag_%s.json" % m))
    for k, v in j["C"].items():
        C[k].update(v)
    N += j["ncd"]
ARMS = ("P", "Q2", "Q2r")
CH = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder", "Fool")
out = []
P = out.append


def pct(a, b):
    return "-" if not b else "%.1f" % (100.0 * a / b)


def mean(name, key):
    n = C[name + "_n"].get(key, 0)
    return (C[name + "_s"][key] / n) if n else None


def f1(x, nd=1):
    return "-" if x is None else ("%.*f" % (nd, x))


def table(h, rows):
    P("| " + " | ".join(h) + " |")
    P("|" + "---|" * len(h))
    for r in rows:
        P("| " + " | ".join(str(x) for x in r) + " |")
    P("")


# ---------------- 1. noncombat deaths
P("## 1. Non-combat deaths (end_kind = death_noncombat)\n")
cnt = collections.Counter()
for n in N:
    t = n["tail"][-1]
    o = t["opts"][t["ch"]][0] if t["ch"] < len(t["opts"]) else "?"
    cnt[(n["arm"], t["kind"], t["src"], t["ev"], o)] += 1
P("### 1a Last decision at death (arm / kind / event / chosen option)\n")
table(
    ["Arm", "Kind", "Source", "Event", "Chosen option", "Runs"],
    [[k[0], k[1], k[2], k[3], k[4], v] for k, v in cnt.most_common()],
)

# Abyssal Baths details
rows = []
loops = collections.defaultdict(list)
for n in N:
    t = n["tail"][-1]
    if t["ev"] != "Abyssal Baths":
        continue
    nl = sum(1 for x in n["tail"] if x["ev"] == "Abyssal Baths")
    loops[n["arm"]].append(n)
P("### 1b Abyssal Baths death run details (before death = HP before the last Linger choice)\n")
for arm in ("Q2", "Q2r"):
    L = loops[arm]
    hp = [n["tail"][-1]["hp"] for n in L]
    dmg = [(n["tail"][-1]["opts"][0][1] or {}).get("Damage") for n in L]
    gaps = [
        n["tail"][-1]["sc"][0] - n["tail"][-1]["sc"][1]
        for n in L
        if len(n["tail"][-1]["sc"]) >= 2
    ]
    pexit = [n["tail"][-1]["probs"][1] for n in L if len(n["tail"][-1]["probs"]) >= 2]
    acts = collections.Counter(n["end_act"] for n in L)
    fl = collections.Counter(n["end_floor"] for n in L)
    chars = collections.Counter(n["char"] for n in L)
    nlin = [sum(1 for x in n["tail"] if x["ev"] == "Abyssal Baths") for n in L]
    P(
        "- %s: %d runs; act %s; floor %s; hero %s"
        % (arm, len(L), dict(acts), dict(sorted(fl.items())), dict(chars))
    )
    P(
        "  - HP before last Linger: median %s, range %s-%s; that Linger's damage (Damage) median %s; runs with HP <= damage %d/%d"
        % (
            statistics.median(hp),
            min(hp),
            max(hp),
            statistics.median([d for d in dmg if d is not None]),
            sum(1 for h, d in zip(hp, dmg) if d is not None and h <= d),
            len(L),
        )
    )
    P(
        "  - Scorer score Linger - Exit at the step before death: median %+.4f, range %+.4f..%+.4f (runs with all > 0 %d/%d)"
        % (
            statistics.median(gaps),
            min(gaps),
            max(gaps),
            sum(1 for g in gaps if g > 0),
            len(gaps),
        )
    )
    P(
        "  - Policy net probability of Exit at the same step: median %.4f, min %.4f; runs where policy net top pick is Exit %d/%d"
        % (
            statistics.median(pexit),
            min(pexit),
            sum(1 for n in L if n["tail"][-1]["pp"] == 1),
            len(L),
        )
    )
    P(
        "  - Distribution of consecutive Abyssal Baths decisions in the log tail (up to 6): %s (6 = tail is all Baths, may be more)"
        % dict(collections.Counter(nlin))
    )
    pb2 = collections.Counter(str(n["P_b2"]) for n in L)
    P(
        "  - Same-seed P arm: beat Act 2 Boss %s; P outcome %s"
        % (
            dict(pb2),
            dict(
                collections.Counter(
                    "%s/a%s" % (n["P_end"][0], n["P_end"][1]) for n in L if n["P_end"]
                )
            ),
        )
    )
P("")
ex = loops["Q2"][0]
P("Example (%s %s): " % (ex["arm"], ex["rid"]))
for t in ex["tail"]:
    P(
        "- act %s floor %s %s/%s %s hp %s/%s chose %s (policy top %s) candidates %s policy probs %s scores %s"
        % (
            t["act"],
            t["fl"],
            t["kind"],
            t["src"],
            t["ev"],
            t["hp"],
            t["mhp"],
            t["ch"],
            t["pp"],
            [o[0] + (" " + json.dumps(o[1]) if o[1] else "") for o in t["opts"]],
            t["probs"],
            t["sc"],
        )
    )
P("")
# other deaths
for n in N:
    t = n["tail"][-1]
    if t["ev"] == "Abyssal Baths":
        continue
    P(
        "other: %s %s %s act%s floor%s room=%s lc=%s"
        % (
            n["arm"],
            n["rid"],
            n["char"],
            n["end_act"],
            n["end_floor"],
            n["room"],
            n["lc"],
        )
    )
    for t in n["tail"][-3:]:
        P(
            "  - act %s floor %s %s/%s %s hp %s/%s chose %s (policy top %s) candidates %s policy probs %s scores %s"
            % (
                t["act"],
                t["fl"],
                t["kind"],
                t["src"],
                t["ev"],
                t["hp"],
                t["mhp"],
                t["ch"],
                t["pp"],
                [o[0] + (" " + json.dumps(o[1]) if o[1] else "") for o in t["opts"]],
                t["probs"],
                t["sc"],
            )
        )
P("")
P("### 1c Choices of the three arms at Abyssal Baths (all decisions, not only death runs)\n")
rows = []
for arm in ARMS:
    nv = C["ev_visit"].get("%s|ALL|Abyssal Baths" % arm, 0)
    nd = C["ev_n"].get("%s|ALL|Abyssal Baths" % arm, 0)
    li = C["ev_opt"].get("%s|ALL|Abyssal Baths|Linger" % arm, 0)
    exn = C["ev_opt"].get("%s|ALL|Abyssal Baths|Exit Baths" % arm, 0)
    other = {
        k.split("|")[3]: v
        for k, v in C["ev_opt"].items()
        if k.startswith(arm + "|ALL|Abyssal Baths|")
        and k.split("|")[3] not in ("Linger", "Exit Baths")
    }
    dead = sum(
        1 for n in N if n["arm"] == arm and n["tail"][-1]["ev"] == "Abyssal Baths"
    )
    rows.append(
        [
            arm,
            nv,
            nd,
            li,
            exn,
            other or "-",
            "%.2f" % (li / nv) if nv else "-",
            dead,
            pct(dead, nv),
        ]
    )
table(
    [
        "Arm",
        "Entries (screen_step 0)",
        "Decisions",
        "Chose Linger",
        "Chose Exit Baths",
        "Other options",
        "Mean Linger per entry",
        "Died in Baths",
        "Death after entry %",
    ],
    rows,
)

# ---------------- progress / end
P("## 0. Outcome distribution (all 600 runs)\n")
rows = []
for arm in ARMS:
    e = {
        k.split("|", 2)[2]: v
        for k, v in C["end"].items()
        if k.startswith(arm + "|ALL|")
    }
    rows.append(
        [arm]
        + [
            e.get("%s|%d" % (kd, a), 0)
            for kd in ("death_combat", "death_noncombat")
            for a in (1, 2, 3)
        ]
        + [e.get("victory|3", 0) + e.get("victory|4", 0)]
    )
table(
    [
        "Arm",
        "Combat death Act 1",
        "Combat death Act 2",
        "Combat death Act 3",
        "Non-combat death Act 1",
        "Non-combat death Act 2",
        "Non-combat death Act 3",
        "Win",
    ],
    rows,
)

# ---------------- 2. snapshots
SK = [
    ("deck", "Deck size"),
    ("t_Attack", "Attack"),
    ("t_Skill", "Skill"),
    ("t_Power", "Power"),
    ("t_Curse", "Curse"),
    ("t_Status", "Status"),
    ("up", "Upgraded"),
    ("relics", "Relics"),
    ("gold", "Gold"),
    ("hp_boss", "HP entering Boss"),
    ("hpfrac_boss", "HP entering Boss / max"),
    ("maxhp", "Max HP"),
    ("pots", "Potions"),
    ("elites", "Elite fights this act"),
    ("n_Monster", "Monster fights this act"),
    ("n_Elite", "Elite nodes this act"),
    ("n_RestSite", "Rest sites this act"),
    ("n_Shop", "Shops this act"),
    ("n_Event", "Events this act"),
    
]


def snap_table(g, grp, acts=(1, 2, 3)):
    h = ["Metric"] + ["Act%d %s" % (A, arm) for A in acts for arm in ARMS]
    rows = [
        ["Runs"]
        + [
            C["snap_n"].get("%s|%s|%d|%s|deck" % (arm, g, A, grp), 0)
            for A in acts
            for arm in ARMS
        ]
    ]
    for k, lab in SK:
        rows.append(
            [lab]
            + [
                f1(
                    mean("snap", "%s|%s|%d|%s|%s" % (arm, g, A, grp, k)),
                    2 if k == "hpfrac_boss" else 1,
                )
                for A in acts
                for arm in ARMS
            ]
        )
    table(h, rows)


P("## 2. State before each act's Boss (mean)\n")
P(
    "Source: visible of the act's last non-Boss room decision (deck / relics / gold / potions / max HP, state before that decision; rest site smithing or the last purchase may not be included); HP entering Boss from hp_in of that act's Boss fight in the run record fights; node counts from that act's room types in the path of the run's last decision (unknown rooms counted by actual outcome: Event / Monster / Treasure / Shop).\n"
)
P("### 2a Only runs that reached that act's Boss\n")
snap_table("ALL", "boss")
P("### 2b All runs that entered that act (runs that did not reach the Boss use their last state before death, reference only)\n")
snap_table("ALL", "entered")
P("### 2c Divergent pairs: P beat that act's Boss but the scorer arm did not (same seed)\n")
for X in ("Q2r", "Q2"):
    for A0 in (2, 1):
        tag = "%s_b%d" % (X, A0)
        n = C["disc_n"].get(tag + "|ALL", 0)
        xe = {
            k.split("|", 2)[2]: v
            for k, v in C["disc_xend"].items()
            if k.startswith(tag + "|ALL|")
        }
        P(
            "**%s: P beat Act %d Boss but %s did not, %d pairs**; %s outcomes: %s\n"
            % (tag, A0, X, n, X, dict(sorted(xe.items(), key=lambda z: -z[1])))
        )
        h = ["Metric"] + [
            "Act%d %s" % (A, arm) for A in range(1, A0 + 1) for arm in ("P", X)
        ]
        rows = [
            ["Runs reaching that act's Boss"]
            + [
                C["disc_reached"].get("%s|ALL|%s|%d" % (tag, arm, A), 0)
                for A in range(1, A0 + 1)
                for arm in ("P", X)
            ]
        ]
        for k, lab in SK:
            rows.append(
                [lab]
                + [
                    f1(
                        mean("disc_snap", "%s|ALL|%s|%d|%s" % (tag, arm, A, k)),
                        2 if k == "hpfrac_boss" else 1,
                    )
                    for A in range(1, A0 + 1)
                    for arm in ("P", X)
                ]
            )
        table(h, rows)
P("Note: in 2c per-act means are over runs that 'entered that act' (runs not reaching the Boss use pre-death state); reach counts in the first row.\n")

# ---------------- 3. behaviour


def behaviour(g, title):
    P("### %s Card reward skip rate (screens with a skip option, reward + event sources; skips / screens)\n" % title)
    rows = []
    for arm in ARMS:
        r = [arm]
        for a in ("1", "2", "3", "all"):
            k = "%s|%s|%s" % (arm, g, a)
            r.append(
                "%s%% (%d/%d)"
                % (pct(C["cr_skip"][k], C["cr_n"][k]), C["cr_skip"][k], C["cr_n"][k])
            )
        rows.append(r)
    table(["Arm", "Act 1", "Act 2", "Act 3", "Whole run"], rows)
    P("### %s Type / rarity of chosen cards (%% of chosen cards)\n" % title)
    types = ("Attack", "Skill", "Power")
    rars = ("Common", "Uncommon", "Rare")
    rows = []
    for arm in ARMS:
        tt = sum(
            v for k, v in C["cr_type"].items() if k.startswith("%s|%s|" % (arm, g))
        )
        tr = sum(v for k, v in C["cr_rar"].items() if k.startswith("%s|%s|" % (arm, g)))
        rows.append(
            [arm, tt]
            + [pct(C["cr_type"]["%s|%s|%s" % (arm, g, t)], tt) for t in types]
            + [pct(C["cr_rar"]["%s|%s|%s" % (arm, g, t)], tr) for t in rars]
        )
    table(["Arm", "Cards chosen", "Attack", "Skill", "Power", "Common", "Uncommon", "Rare"], rows)
    P("### %s Shop (all runs combined; per-run mean = total / runs in group)\n" % title)
    rows = []
    for arm in ARMS:
        nr = C["runs"]["%s|%s" % (arm, g)]
        opts = {
            k.split("|")[2]: v
            for k, v in C["shop_opt"].items()
            if k.startswith("%s|%s|" % (arm, g))
        }
        sp = C["shop_spend"]["%s|%s|all" % (arm, g)]
        gl = C["shop_gold_at_leave_s"]["%s|%s" % (arm, g)]
        gn = C["shop_gold_at_leave_n"]["%s|%s" % (arm, g)]
        rows.append(
            [
                arm,
                nr,
                C["shop_dec"]["%s|%s" % (arm, g)],
                "%.0f" % (sp / nr),
                opts.get("card", 0),
                opts.get("relic", 0),
                opts.get("potion", 0),
                sum(
                    v
                    for k, v in opts.items()
                    if k not in ("card", "relic", "potion", "leave")
                ),
                opts.get("leave", 0),
                "%.0f" % (gl / gn) if gn else "-",
                "; ".join(
                    "%s %d" % (k, v)
                    for k, v in opts.items()
                    if k not in ("card", "relic", "potion", "leave")
                ),
            ]
        )
    table(
        [
            "Arm",
            "Runs",
            "Shop decisions",
            "Gold spent per run",
            "Cards bought",
            "Relics bought",
            "Potions bought",
            "Other purchases",
            "Leave shop",
            "Mean gold on leaving",
            "Other details",
        ],
        rows,
    )
    P("### %s Card removal (remove decisions, source) and removed cards\n" % title)
    rows = []
    for arm in ARMS:
        nr = C["runs"]["%s|%s" % (arm, g)]
        src = {
            k.split("|")[2]: v
            for k, v in C["remove"].items()
            if k.startswith("%s|%s|" % (arm, g))
        }
        wh = {
            k.split("|")[2]: v
            for k, v in C["remove_what"].items()
            if k.startswith("%s|%s|" % (arm, g))
        }
        tot = sum(src.values())
        rows.append([arm, tot, "%.2f" % (tot / nr), src, wh])
    table(
        ["Arm", "Removals", "Per run", "Source", "Removed cards (Basic / Curse / Status / other)"],
        rows,
    )
    P("### %s Map path (map decisions with multiple candidates)\n" % title)
    rows = []
    NT = ("Monster", "Elite", "RestSite", "Shop", "Unknown", "Treasure")
    for arm in ARMS:
        tot = sum(
            v for k, v in C["map_chosen"].items() if k.startswith("%s|%s|" % (arm, g))
        )
        r = [arm, tot] + [
            pct(C["map_chosen"]["%s|%s|%s" % (arm, g, t)], tot) for t in NT
        ]
        r += [
            pct(
                C["map_pick_when_avail"]["%s|%s|%s" % (arm, g, t)],
                C["map_avail"]["%s|%s|%s" % (arm, g, t)],
            )
            for t in NT
        ]
        rows.append(r)
    table(
        ["Arm", "Decisions"]
        + ["Chose %s %%" % t for t in NT]
        + ["Chose %s when available %%" % t for t in NT],
        rows,
    )
    P("### %s Nodes visited per run (path, whole-run total, per-run mean)\n" % title)
    rows = []
    for arm in ARMS:
        r = [arm]
        for k in (
            "n_Monster",
            "n_Elite",
            "n_RestSite",
            "n_Shop",
            "n_Event",
            "n_Treasure",
            "elites",
        ):
            tot = sum(
                C["snap_s"]["%s|%s|%d|entered|%s" % (arm, g, A, k)] for A in (1, 2, 3)
            )
            r.append("%.2f" % (tot / C["runs"]["%s|%s" % (arm, g)]))
        rows.append(r)
    table(
        ["Arm", "Monster", "Elite node", "Rest site", "Shop", "Event", "Treasure (no such type in path, UNKNOWN)", "Elite fights (fights)"],
        rows,
    )
    P("### %s Events: share of choices with HP cost (HpLoss or Damage > 0)\n" % title)
    table(
        ["Arm", "Event decisions", "Chose HP-cost option", "%"],
        [
            [
                arm,
                C["ev_dec"]["%s|%s" % (arm, g)],
                C["ev_hpcost_chosen"]["%s|%s" % (arm, g)],
                pct(
                    C["ev_hpcost_chosen"]["%s|%s" % (arm, g)],
                    C["ev_dec"]["%s|%s" % (arm, g)],
                ),
            ]
            for arm in ARMS
        ],
    )
    P("### %s Rest site options (by HP band)\n" % title)
    rows = []
    for arm in ARMS:
        for hb in ("full", "50to99", "lt50"):
            o = {
                k.split("|")[3]: v
                for k, v in C["rest_opt_hp"].items()
                if k.startswith("%s|%s|%s|" % (arm, g, hb))
            }
            t = sum(o.values())
            rows.append(
                [
                    arm,
                    hb,
                    t,
                    pct(o.get("HEAL", 0), t),
                    pct(o.get("SMITH", 0), t),
                    {k: v for k, v in o.items() if k not in ("HEAL", "SMITH")} or "-",
                ]
            )
    table(["Arm", "HP band", "Decisions", "Rest %", "Smith %", "Other"], rows)


P("## 3. Behaviour per decision kind (all heroes)\n")
behaviour("ALL", "3")
P("### 3 Skip rate per hero (whole run)\n")
table(
    ["Arm"] + list(CH),
    [
        [arm]
        + [
            "%s%%"
            % pct(
                C["cr_skip"]["%s|%s|all" % (arm, c)], C["cr_n"]["%s|%s|all" % (arm, c)]
            )
            for c in CH
        ]
        for arm in ARMS
    ],
)

# events top 10
P("### 3 Option distribution of the 10 most common events (Neow / Ancient relic types excluded; counts)\n")
evtot = collections.Counter()
for k, v in C["ev_visit"].items():
    a, g, en = k.split("|", 2)
    if g == "ALL":
        evtot[en] += v
for en, _ in evtot.most_common(10):
    titles = sorted(
        set(
            k.split("|")[3]
            for k in C["ev_opt"]
            if k.split("|")[1] == "ALL" and k.split("|")[2] == en
        )
    )
    rows = []
    for arm in ARMS:
        tot = C["ev_n"]["%s|ALL|%s" % (arm, en)]
        rows.append(
            [arm, C["ev_visit"]["%s|ALL|%s" % (arm, en)], tot]
            + [
                "%d (%s%%)"
                % (
                    C["ev_opt"]["%s|ALL|%s|%s" % (arm, en, t)],
                    pct(C["ev_opt"]["%s|ALL|%s|%s" % (arm, en, t)], tot),
                )
                for t in titles
            ]
        )
    P("**%s**\n" % en)
    table(["Arm", "Entries", "Decisions"] + titles, rows)

# ---------------- 4. Ironclad
P("## 4. Ironclad only\n")
rows = []
for arm in ARMS:
    pr = {
        k.split("|")[2]: v
        for k, v in C["prog"].items()
        if k.startswith(arm + "|Ironclad|")
    }
    e = {
        k.split("|", 2)[2]: v
        for k, v in C["end"].items()
        if k.startswith(arm + "|Ironclad|")
    }
    rows.append(
        [
            arm,
            C["runs"][arm + "|Ironclad"],
            pr.get("beat_act1_boss"),
            pr.get("beat_act2_boss"),
            pr.get("beat_act3_boss1"),
            pr.get("victory"),
            sum(v for k, v in e.items() if k.startswith("death_noncombat")),
        ]
    )
table(
    ["Arm", "Runs", "Beat Act 1 Boss", "Beat Act 2 Boss", "Beat Act 3 first Boss", "Win", "Non-combat death"],
    rows,
)
ab = collections.Counter((n["arm"], n["end_act"]) for n in N if n["char"] == "Ironclad")
P("Ironclad non-combat deaths (arm, act): %s\n" % dict(ab))
for X in ("Q2r", "Q2"):
    tag = "%s_b2" % X
    P(
        "Ironclad %s: %d pairs; %s outcomes %s\n"
        % (
            tag,
            C["disc_n"].get(tag + "|Ironclad", 0),
            X,
            {
                k.split("|", 2)[2]: v
                for k, v in C["disc_xend"].items()
                if k.startswith(tag + "|Ironclad|")
            },
        )
    )
P("### 4a Ironclad state in runs reaching that act's Boss\n")
snap_table("Ironclad", "boss")
behaviour("Ironclad", "4")

# ---------------- 5. score resolution
P(
    "## 5. Scorer discrimination (draft_by = scorer and candidates >= 2; identical candidates (same card etc.) merged first keeping the highest score, those with < 2 left after merging excluded)\n"
)


def qs(hist):
    items = sorted((float(k), v) for k, v in hist.items())
    tot = sum(v for _, v in items)
    res = []
    for q in (0.1, 0.25, 0.5, 0.75, 0.9):
        acc = 0
        for x, v in items:
            acc += v
            if acc >= q * tot:
                res.append(x)
                break
    return tot, res


KK = (
    "card_reward",
    "shop",
    "relic",
    "remove",
    "event",
    "map",
    "rest/rest_site",
    "rest/rest_card_select",
    "ALL",
)
BINS = ("<0.001", "<0.002", "<0.005", "<0.01", "<0.02", "<0.05", ">=0.05")
for arm in ("Q2", "Q2r"):
    P("### 5 %s Top pick - second pick score gap\n" % arm)
    rows = []
    for kk in KK:
        h = {
            k.split("|")[2]: v
            for k, v in C["gap_hist"].items()
            if k.split("|")[0] == arm and k.split("|")[1] == kk
        }
        if not h:
            continue
        tot, q = qs(h)
        lt = sum(v for k, v in h.items() if float(k) < 0.005)
        lt2 = sum(v for k, v in h.items() if float(k) < 0.001)
        rows.append([kk, tot] + ["%.4f" % x for x in q] + [pct(lt2, tot), pct(lt, tot)])
    table(
        [
            "Kind",
            "Decisions",
            "P10",
            "P25",
            "Median",
            "P75",
            "P90",
            "Gap < 0.001 %",
            "Gap < 0.005 %",
        ],
        rows,
    )
    P("### 5 %s By gap band: agreement between scorer pick and policy net top pick (decisions / agree %%)\n" % arm)
    rows = []
    for kk in KK:
        if not any(C["gap_bin_n"].get("%s|%s|%s" % (arm, kk, b)) for b in BINS):
            continue
        rows.append(
            [kk]
            + [
                "%d / %s"
                % (
                    C["gap_bin_n"]["%s|%s|%s" % (arm, kk, b)],
                    pct(
                        C["gap_bin_agree"]["%s|%s|%s" % (arm, kk, b)],
                        C["gap_bin_n"]["%s|%s|%s" % (arm, kk, b)],
                    ),
                )
                for b in BINS
            ]
        )
    table(["Kind"] + list(BINS), rows)
    P("### 5 %s When disagreeing with the policy net, policy net probability for the scorer's pick\n" % arm)
    rows = []
    for kk in KK[:-1]:
        o = {
            k.split("|")[2]: v
            for k, v in C["disagree_pprob"].items()
            if k.split("|")[0] == arm and k.split("|")[1] == kk
        }
        t = sum(o.values())
        if t:
            rows.append(
                [kk, t]
                + [pct(o.get(b, 0), t) for b in ("<0.01", "<0.1", "<0.5", ">=0.5")]
            )
    table(
        ["Kind", "Disagreements", "p < 0.01 %", "0.01-0.1 %", "0.1-0.5 %", ">= 0.5 %"],
        rows,
    )

open(sys.argv[1], "w").write("\n".join(out))
