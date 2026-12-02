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
P("## 1. 非战斗死亡 (end_kind = death_noncombat)\n")
cnt = collections.Counter()
for n in N:
    t = n["tail"][-1]
    o = t["opts"][t["ch"]][0] if t["ch"] < len(t["opts"]) else "?"
    cnt[(n["arm"], t["kind"], t["src"], t["ev"], o)] += 1
P("### 1a 死亡时最后一条决策 (臂 / 类别 / 事件 / 所选项)\n")
table(
    ["臂", "类别", "来源", "事件", "所选项", "局数"],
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
P("### 1b Abyssal Baths 死亡局明细 (死前 = 最后一次选 Linger 前的血量)\n")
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
        "- %s: %d 局; 幕 %s; 层 %s; 英雄 %s"
        % (arm, len(L), dict(acts), dict(sorted(fl.items())), dict(chars))
    )
    P(
        "  - 最后一次 Linger 前血量: 中位 %s, 范围 %s-%s; 该次 Linger 伤害 (Damage) 中位 %s; 即血量 <= 伤害的局 %d/%d"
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
        "  - 死前那一步打分器分数 Linger - Exit: 中位 %+.4f, 范围 %+.4f..%+.4f (全部 > 0 的局 %d/%d)"
        % (
            statistics.median(gaps),
            min(gaps),
            max(gaps),
            sum(1 for g in gaps if g > 0),
            len(gaps),
        )
    )
    P(
        "  - 同一步策略网络给 Exit 的概率: 中位 %.4f, 最小 %.4f; 策略网络首选 Exit 的局 %d/%d"
        % (
            statistics.median(pexit),
            min(pexit),
            sum(1 for n in L if n["tail"][-1]["pp"] == 1),
            len(L),
        )
    )
    P(
        "  - 记录尾部 (最多 6 条) 里连续 Abyssal Baths 决策条数分布: %s (6 = 尾部全是 Baths, 实际可能更多)"
        % dict(collections.Counter(nlin))
    )
    pb2 = collections.Counter(str(n["P_b2"]) for n in L)
    P(
        "  - 同种子 P 臂: 过二幕 Boss %s; P 结局 %s"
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
P("示例 (%s %s): " % (ex["arm"], ex["rid"]))
for t in ex["tail"]:
    P(
        "- 幕 %s 层 %s %s/%s %s hp %s/%s 选 %s (策略首选 %s) 候选 %s 策略概率 %s 分数 %s"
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
        "其他: %s %s %s 幕%s 层%s room=%s lc=%s"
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
            "  - 幕 %s 层 %s %s/%s %s hp %s/%s 选 %s (策略首选 %s) 候选 %s 策略概率 %s 分数 %s"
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
P("### 1c 三臂在 Abyssal Baths 的选择 (全部决策, 不只死亡局)\n")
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
        "臂",
        "进入次数 (screen_step 0)",
        "决策条数",
        "选 Linger",
        "选 Exit Baths",
        "其他选项",
        "每次进入平均 Linger",
        "死在 Baths",
        "进入后死亡 %",
    ],
    rows,
)

# ---------------- progress / end
P("## 0. 结局分布 (全部 600 局)\n")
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
        "臂",
        "战斗死 一幕",
        "战斗死 二幕",
        "战斗死 三幕",
        "非战斗死 一幕",
        "非战斗死 二幕",
        "非战斗死 三幕",
        "通关",
    ],
    rows,
)

# ---------------- 2. snapshots
SK = [
    ("deck", "牌组张数"),
    ("t_Attack", "攻击"),
    ("t_Skill", "技能"),
    ("t_Power", "能力"),
    ("t_Curse", "诅咒"),
    ("t_Status", "状态"),
    ("up", "已升级"),
    ("relics", "遗物"),
    ("gold", "金币"),
    ("hp_boss", "进 Boss 血量"),
    ("hpfrac_boss", "进 Boss 血量/上限"),
    ("maxhp", "血量上限"),
    ("pots", "药水"),
    ("elites", "本幕精英战"),
    ("n_Monster", "本幕普通战"),
    ("n_Elite", "本幕精英格"),
    ("n_RestSite", "本幕篝火"),
    ("n_Shop", "本幕商店"),
    ("n_Event", "本幕事件"),
    
]


def snap_table(g, grp, acts=(1, 2, 3)):
    h = ["指标"] + ["幕%d %s" % (A, arm) for A in acts for arm in ARMS]
    rows = [
        ["局数"]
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


P("## 2. 各幕打 Boss 前的状态 (均值)\n")
P(
    "取值: 该幕最后一条非 Boss 房间决策的 visible (牌组 / 遗物 / 金币 / 药水 / 上限, 是该决策做出前的状态, 篝火锻造或最后一次购买可能未计入); 进 Boss 血量取 run 记录 fights 里该幕 Boss 战 hp_in; 节点数取该局最后一条决策的 path 中该幕房间类型 (问号房按实际结果记: Event / Monster / Treasure / Shop)。\n"
)
P("### 2a 只看到达该幕 Boss 的局\n")
snap_table("ALL", "boss")
P("### 2b 进入该幕的全部局 (未到 Boss 的局取其死前最后状态, 只作参考)\n")
snap_table("ALL", "entered")
P("### 2c 分歧对: P 过该幕 Boss 而打分器臂没过 (同种子)\n")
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
            "**%s: P 过 %d 幕 Boss 而 %s 没过, %d 对**; %s 结局: %s\n"
            % (tag, A0, X, n, X, dict(sorted(xe.items(), key=lambda z: -z[1])))
        )
        h = ["指标"] + [
            "幕%d %s" % (A, arm) for A in range(1, A0 + 1) for arm in ("P", X)
        ]
        rows = [
            ["到达该幕 Boss 的局"]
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
P("注: 2c 中各幕均值按 '进入该幕' 的局算 (未到 Boss 的局取死前状态), 到达数见首行。\n")

# ---------------- 3. behaviour


def behaviour(g, title):
    P("### %s 选牌跳过率 (有跳过项的屏, reward + event 来源; 跳过 / 屏数)\n" % title)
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
    table(["臂", "一幕", "二幕", "三幕", "全程"], rows)
    P("### %s 所选牌的类型 / 稀有度 (占所选牌 %%)\n" % title)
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
    table(["臂", "选牌数", "攻击", "技能", "能力", "普通", "罕见", "稀有"], rows)
    P("### %s 商店 (全部局合计; 每局均值 = 合计 / 该组局数)\n" % title)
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
            "臂",
            "局数",
            "商店决策",
            "每局花费金币",
            "买牌",
            "买遗物",
            "买药水",
            "其他购买",
            "离店",
            "离店时金币均值",
            "其他明细",
        ],
        rows,
    )
    P("### %s 删牌 (remove 类决策次数, 来源) 与删掉的牌\n" % title)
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
        ["臂", "删牌次数", "每局", "来源", "删的牌 (Basic / Curse / Status / other)"],
        rows,
    )
    P("### %s 走图 (有多个候选的走图决策)\n" % title)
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
        ["臂", "决策数"]
        + ["选 %s %%" % t for t in NT]
        + ["%s 可选时选它 %%" % t for t in NT],
        rows,
    )
    P("### %s 每局走过的节点 (path, 全程合计每局均值)\n" % title)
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
        ["臂", "普通战", "精英格", "篝火", "商店", "事件", "宝箱 (path 无此类型, UNKNOWN)", "精英战 (fights)"],
        rows,
    )
    P("### %s 事件: 选了带扣血 (HpLoss 或 Damage > 0) 选项的占比\n" % title)
    table(
        ["臂", "事件决策", "选扣血项", "%"],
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
    P("### %s 篝火选项 (按血量段)\n" % title)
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
    table(["臂", "血量段", "决策", "回血 %", "锻造 %", "其他"], rows)


P("## 3. 各类决策行为 (全部英雄)\n")
behaviour("ALL", "3")
P("### 3 分英雄跳过率 (全程)\n")
table(
    ["臂"] + list(CH),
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
P("### 3 最常见 10 个事件的选项分布 (Neow / 先古 relic 类不在内; 次数)\n")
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
    table(["臂", "进入", "决策"] + titles, rows)

# ---------------- 4. Ironclad
P("## 4. 铁甲单独\n")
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
    ["臂", "局数", "过一幕 Boss", "过二幕 Boss", "过三幕首 Boss", "通关", "非战斗死"],
    rows,
)
ab = collections.Counter((n["arm"], n["end_act"]) for n in N if n["char"] == "Ironclad")
P("铁甲非战斗死 (臂, 幕): %s\n" % dict(ab))
for X in ("Q2r", "Q2"):
    tag = "%s_b2" % X
    P(
        "铁甲 %s: %d 对; %s 结局 %s\n"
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
P("### 4a 铁甲 到达该幕 Boss 的局 状态\n")
snap_table("Ironclad", "boss")
behaviour("Ironclad", "4")

# ---------------- 5. score resolution
P(
    "## 5. 打分器分辨力 (draft_by = scorer 且候选 >= 2; 相同候选 (同一张牌等) 先合并取最高分, 合并后不足 2 个的不计)\n"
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
    P("### 5 %s 首选 - 次选 分差\n" % arm)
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
            "类别",
            "决策数",
            "P10",
            "P25",
            "中位",
            "P75",
            "P90",
            "分差 < 0.001 %",
            "分差 < 0.005 %",
        ],
        rows,
    )
    P("### 5 %s 按分差段: 打分器所选与策略网络首选一致率 (决策数 / 一致 %%)\n" % arm)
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
    table(["类别"] + list(BINS), rows)
    P("### 5 %s 与策略网络不一致时, 策略网络给打分器所选项的概率\n" % arm)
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
        ["类别", "不一致决策", "p < 0.01 %", "0.01-0.1 %", "0.1-0.5 %", ">= 0.5 %"],
        rows,
    )

open(sys.argv[1], "w").write("\n".join(out))
