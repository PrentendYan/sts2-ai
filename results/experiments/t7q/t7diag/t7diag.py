# -*- coding: utf-8 -*-
"""t7q diagnosis aggregates (read-only). python t7diag.py ROOT MACHINE > out.json"""

import collections
import glob
import json
import os
import sys

root, mach = sys.argv[1], sys.argv[2]
ARMS = ("P", "Q2", "Q2r")
C = collections.defaultdict(collections.Counter)  # name -> key -> value


def add(name, key, v=1):
    C[name][key] += v


def mean_add(name, key, v):
    if v is None:
        return
    C[name + "_s"][key] += v
    C[name + "_n"][key] += 1


def sig(c):
    return json.dumps(
        {k: v for k, v in c.items() if k not in ("k", "args")}, sort_keys=True
    )


runs = {}  # (arm, run_id) -> run rec
for arm in ARMS:
    for p in sorted(glob.glob(os.path.join(root, arm, "w*_runs_*.jsonl"))):
        if "abnormal" in p:
            continue
        for line in open(p):
            if line.endswith("}\n"):
                r = json.loads(line)
                runs[(arm, r["run_id"])] = r

# per-run state from decisions
st = collections.defaultdict(dict)
ncd_detail = []
for arm in ARMS:
    for p in sorted(glob.glob(os.path.join(root, arm, "w*_decisions_*.jsonl"))):
        if "abnormal" in p:
            continue
        for line in open(p):
            if not line.endswith("}\n"):
                continue
            d = json.loads(line)
            rid = d["run_id"]
            s = st[(arm, rid)]
            v = d["visible"]
            ch = d["char"]
            act = d["act"]
            kind, src = d["kind"], d.get("source")
            cs = d["candidates"]
            c = cs[d["chosen"]]
            s["last"] = d
            s["last_path"] = d.get("path")
            if v.get("room_type") != "Boss":
                s.setdefault("pre", {})[act] = v
            # keep last 6 decisions for death analysis
            s.setdefault("tail", []).append(d)
            if len(s["tail"]) > 8:
                s["tail"].pop(0)
            for g in ("ALL", ch):
                # card reward
                if kind == "card_reward" and src in ("reward", "event"):
                    hs = any(x.get("opt") == "skip" for x in cs)
                    if hs:
                        sk = c.get("opt") == "skip"
                        add("cr_n", "%s|%s|%s" % (arm, g, act))
                        add("cr_skip", "%s|%s|%s" % (arm, g, act), sk)
                        add("cr_n", "%s|%s|all" % (arm, g))
                        add("cr_skip", "%s|%s|all" % (arm, g), sk)
                    if c.get("opt") == "card":
                        add("cr_type", "%s|%s|%s" % (arm, g, c.get("type")))
                        add("cr_rar", "%s|%s|%s" % (arm, g, c.get("rarity")))
                        add("cr_cost", "%s|%s|%s" % (arm, g, c.get("cost")))
                # shop
                if kind == "shop":
                    add("shop_dec", "%s|%s" % (arm, g))
                    add("shop_opt", "%s|%s|%s" % (arm, g, c.get("opt")))
                    if c.get("price") is not None:
                        add(
                            "shop_spend",
                            "%s|%s|%s" % (arm, g, c.get("opt")),
                            c["price"],
                        )
                        add("shop_spend", "%s|%s|all" % (arm, g), c["price"])
                    add(
                        "shop_gold_at_leave_s" if c.get("opt") == "leave" else "_",
                        "%s|%s" % (arm, g),
                        v.get("gold") or 0,
                    )
                    add(
                        "shop_gold_at_leave_n" if c.get("opt") == "leave" else "_",
                        "%s|%s" % (arm, g),
                    )
                if kind == "remove":
                    add("remove", "%s|%s|%s" % (arm, g, src))
                    cc = (c.get("cards") or [{}])[0]
                    add(
                        "remove_what",
                        "%s|%s|%s"
                        % (
                            arm,
                            g,
                            cc.get("rarity")
                            if cc.get("rarity") in ("Basic", "Curse")
                            else ("Status" if cc.get("type") == "Status" else "other"),
                        ),
                    )
                if kind == "map":
                    types = set(x.get("type") for x in cs)
                    add("map_chosen", "%s|%s|%s" % (arm, g, c.get("type")))
                    for t in types:
                        add("map_avail", "%s|%s|%s" % (arm, g, t))
                        add(
                            "map_pick_when_avail",
                            "%s|%s|%s" % (arm, g, t),
                            c.get("type") == t,
                        )
                if kind == "event" and src == "event":
                    en = d.get("event_name")
                    add("ev_n", "%s|%s|%s" % (arm, g, en))
                    if d.get("screen_step") == 0:
                        add("ev_visit", "%s|%s|%s" % (arm, g, en))
                    add("ev_opt", "%s|%s|%s|%s" % (arm, g, en, c.get("title")))
                    vs = c.get("vars") or {}
                    hl = (vs.get("HpLoss") or 0) + (vs.get("Damage") or 0)
                    if any(((x.get("vars") or {}).get("HpLoss") or 0) > 0 for x in cs):
                        pass
                    add("ev_hpcost_chosen", "%s|%s" % (arm, g), hl > 0)
                    add("ev_dec", "%s|%s" % (arm, g))
                if kind == "rest" and src == "rest_site":
                    add("rest_opt", "%s|%s|%s" % (arm, g, c.get("option_id")))
                    full = (
                        v.get("hp") is not None
                        and v.get("max_hp")
                        and v["hp"] >= v["max_hp"]
                    )
                    hpb = (
                        "full"
                        if full
                        else ("lt50" if v["hp"] < 0.5 * v["max_hp"] else "50to99")
                    )
                    add(
                        "rest_opt_hp", "%s|%s|%s|%s" % (arm, g, hpb, c.get("option_id"))
                    )
                if kind == "relic":
                    add("relic_dec", "%s|%s|%s" % (arm, g, src))
            # scorer resolution
            sc = d.get("scorer")
            if d.get("draft_by") == "scorer" and sc and len(sc) >= 2:
                kk = kind + ("/" + src if kind == "rest" else "")
                best = {}
                for e in sc:
                    sg = sig(cs[e["k"]])
                    if sg not in best or e["score"] > best[sg][0]:
                        best[sg] = (e["score"], e["k"])
                vals = sorted(best.values(), reverse=True)
                if len(vals) >= 2:
                    gap = vals[0][0] - vals[1][0]
                    add("gap_hist", "%s|%s|%.4f" % (arm, kk, round(gap, 4)))
                    add("gap_hist", "%s|ALL|%.4f" % (arm, round(gap, 4)))
                    pp = d.get("policy_pick")
                    agree = pp is not None and sig(cs[pp]) == sig(c)
                    gb = (
                        "<0.001"
                        if gap < 0.001
                        else "<0.002"
                        if gap < 0.002
                        else "<0.005"
                        if gap < 0.005
                        else "<0.01"
                        if gap < 0.01
                        else "<0.02"
                        if gap < 0.02
                        else "<0.05"
                        if gap < 0.05
                        else ">=0.05"
                    )
                    add("gap_bin_n", "%s|%s|%s" % (arm, kk, gb))
                    add("gap_bin_agree", "%s|%s|%s" % (arm, kk, gb), agree)
                    add("gap_bin_n", "%s|ALL|%s" % (arm, gb))
                    add("gap_bin_agree", "%s|ALL|%s" % (arm, gb), agree)
                    pr = d.get("probs") or []
                    if not agree and pr:
                        pc = pr[d["chosen"]]
                        pb = (
                            "<0.01"
                            if pc < 0.01
                            else "<0.1"
                            if pc < 0.1
                            else "<0.5"
                            if pc < 0.5
                            else ">=0.5"
                        )
                        add("disagree_pprob", "%s|%s|%s" % (arm, kk, pb))

# per-run aggregates
DT = ("Attack", "Skill", "Power", "Curse", "Status")
NODE = ("Monster", "Elite", "RestSite", "Shop", "Event", "Treasure", "Unknown")
by_seed = collections.defaultdict(dict)
for (arm, rid), r in runs.items():
    by_seed[(r["seed"], r["char"])][arm] = r
snap_rows = {}
for (arm, rid), r in runs.items():
    s = st.get((arm, rid), {})
    ch = r["char"]
    path = s.get("last_path") or []
    bossf = {
        f["act"]: f
        for f in r.get("fights") or []
        if f.get("room") == "Boss" and f.get("boss_idx") in (1,)
    }
    row = {}
    for A in (1, 2, 3):
        pv = (s.get("pre") or {}).get(A)
        if not pv:
            continue
        deck = pv.get("deck") or []
        tc = collections.Counter(x.get("type") for x in deck)
        f = bossf.get(A)
        x = {
            "deck": len(deck),
            "up": sum(1 for y in deck if y.get("upgraded")),
            "relics": len(pv.get("relics") or []),
            "gold": pv.get("gold"),
            "pots": len(pv.get("potions") or []),
            "maxhp": pv.get("max_hp"),
            "hp_boss": f.get("hp_in") if f else None,
            "hpfrac_boss": (f["hp_in"] / f["max_hp"])
            if f and f.get("max_hp")
            else None,
            "elites": sum(
                1
                for g in r.get("fights") or []
                if g.get("act") == A and g.get("room") == "Elite"
            ),
        }
        for t in DT:
            x["t_" + t] = tc.get(t, 0)
        nc = collections.Counter(p[2] for p in path if p[0] == A)
        for t in NODE:
            x["n_" + t] = nc.get(t, 0)
        x["reached_boss"] = f is not None
        row[A] = x
    snap_rows[(arm, rid)] = row
    for g in ("ALL", ch):
        for A, x in row.items():
            for grp in ["entered"] + (["boss"] if x["reached_boss"] else []):
                for k, val in x.items():
                    if k != "reached_boss":
                        mean_add("snap", "%s|%s|%d|%s|%s" % (arm, g, A, grp, k), val)
        add("runs", "%s|%s" % (arm, g))
        add("end", "%s|%s|%s|%s" % (arm, g, r.get("end_kind"), r.get("end_act")))
        for k in ("beat_act1_boss", "beat_act2_boss", "beat_act3_boss1", "victory"):
            add("prog", "%s|%s|%s" % (arm, g, k), bool(r.get(k)))
        # run-level counts
        mean_add(
            "runlvl",
            "%s|%s|removes" % (arm, g),
            (r.get("n_decisions") or {}).get("remove", 0),
        )
        fn = r.get("final") or {}
        mean_add("runlvl", "%s|%s|final_relics" % (arm, g), fn.get("n_relics"))

# discordant pairs: P beat act2 boss, X did not
for (seed, ch), d in by_seed.items():
    if "P" not in d:
        continue
    for X in ("Q2", "Q2r"):
        if X not in d:
            continue
        for bk, A0 in (("beat_act1_boss", 1), ("beat_act2_boss", 2)):
            if d["P"].get(bk) and not d[X].get(bk):
                tag = "%s_b%d" % (X, A0)
                for g in ("ALL", ch):
                    add("disc_n", "%s|%s" % (tag, g))
                    rx = d[X]
                    add(
                        "disc_xend",
                        "%s|%s|%s|a%s"
                        % (tag, g, rx.get("end_kind"), rx.get("end_act")),
                    )
                    for arm in ("P", X):
                        row = snap_rows.get((arm, d[arm]["run_id"]), {})
                        for A in (1, 2):
                            x = row.get(A)
                            if not x:
                                continue
                            for k, val in x.items():
                                if k != "reached_boss":
                                    mean_add(
                                        "disc_snap",
                                        "%s|%s|%s|%d|%s" % (tag, g, arm, A, k),
                                        val,
                                    )
                            add(
                                "disc_reached",
                                "%s|%s|%s|%d" % (tag, g, arm, A),
                                x["reached_boss"],
                            )

# noncombat deaths
for (arm, rid), r in runs.items():
    if r.get("end_kind") != "death_noncombat":
        continue
    s = st.get((arm, rid), {})
    tail = s.get("tail") or []
    td = []
    for d in tail[-6:]:
        cs = d["candidates"]
        td.append(
            {
                "act": d["act"],
                "fl": d["floor"],
                "kind": d["kind"],
                "src": d.get("source"),
                "ev": d.get("event_name"),
                "hp": d["visible"].get("hp"),
                "mhp": d["visible"].get("max_hp"),
                "ch": d["chosen"],
                "pp": d.get("policy_pick"),
                "by": d.get("draft_by"),
                "opts": [
                    (
                        c.get("title")
                        or c.get("name")
                        or c.get("option_id")
                        or c.get("type")
                        or c.get("opt"),
                        c.get("vars"),
                    )
                    for c in cs
                ][:8],
                "probs": (d.get("probs") or [])[:8],
                "sc": [e["score"] for e in (d.get("scorer") or [])][:8],
            }
        )
    # P same seed: what did P choose at same event
    pr = by_seed.get((r["seed"], r["char"]), {}).get("P")
    ncd_detail.append(
        {
            "m": mach,
            "arm": arm,
            "rid": rid,
            "char": r["char"],
            "end_act": r.get("end_act"),
            "end_floor": r.get("end_floor"),
            "room": r.get("end_room_raw"),
            "lc": r.get("lc_encounter"),
            "tail": td,
            "P_b2": pr.get("beat_act2_boss") if pr else None,
            "P_end": [pr.get("end_kind"), pr.get("end_act"), pr.get("end_floor")]
            if pr
            else None,
        }
    )

# event-level loops: consecutive picks of same event per visit (e.g. Abyssal Baths)
print(json.dumps({"m": mach, "C": C, "ncd": ncd_detail}))
