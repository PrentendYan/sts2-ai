# -*- coding: utf-8 -*-
"""Extract act-3 boss fight rows (+ pre-boss state) from snapshot dirs. python b2ext.py SNAP MACHINE > rows.jsonl"""
import glob, json, os, sys
snap, mach = sys.argv[1], sys.argv[2]


def jl(p):
    with open(p) as f:
        for line in f:
            if line.endswith("}\n"):
                try:
                    yield json.loads(line)
                except Exception:
                    pass


for gdir in sorted(glob.glob(os.path.join(snap, "*"))):
    grp = os.path.basename(gdir)
    runs = {}
    for p in sorted(glob.glob(os.path.join(gdir, "w*_runs_*.jsonl"))):
        if "abnormal" in p:
            continue
        for r in jl(p):
            if r.get("abnormal") or r.get("status") != "ok":
                continue
            b = [f for f in (r.get("fights") or []) if f.get("act") == 3 and f.get("room") == "Boss"]
            if not b:
                continue
            runs[r["run_id"]] = (r, b)
    pre = {}
    for p in sorted(glob.glob(os.path.join(gdir, "w*_decisions_*.jsonl"))):
        if "abnormal" in p:
            continue
        for d in jl(p):
            rid = d.get("run_id")
            if rid not in runs or d.get("act") != 3:
                continue
            bf = runs[rid][1][0]["floor"]
            if d.get("floor") is None or d["floor"] >= bf:
                continue
            o = pre.get(rid)
            if o is None or (d["floor"], d.get("step", 0)) >= (o["floor"], o.get("step", 0)):
                pre[rid] = d
    for rid, (r, b) in runs.items():
        d = pre.get(rid)
        st = None
        if d:
            v = d["visible"]
            dk = v.get("deck") or []
            st = {"fl": d["floor"], "kind": d["kind"], "hp": v.get("hp"), "mhp": v.get("max_hp"), "gold": v.get("gold"),
                  "pot": len(v.get("potions") or []), "pots": v.get("potions"), "rel": len(v.get("relics") or []),
                  "deck": len(dk), "atk": sum(c.get("type") == "Attack" for c in dk),
                  "skl": sum(c.get("type") == "Skill" for c in dk), "pow": sum(c.get("type") == "Power" for c in dk),
                  "bad": sum(c.get("type") in ("Curse", "Status") for c in dk), "upg": sum(bool(c.get("upgraded")) for c in dk),
                  "boss": (v.get("boss") or {}).get("id"), "path": d.get("path", [])[-6:], "explore_any": None}
        a3f = [[f.get("floor"), f.get("room"), f.get("hp_in"), f.get("hp_out"), f.get("win")] for f in r["fights"] if f.get("act") == 3]
        fin = r.get("final") or {}
        s = r.get("settings") or {}
        print(json.dumps({
            "m": mach, "g": grp, "rid": rid, "char": r["char"], "asc": r["asc"], "win": r["victory"], "end_kind": r.get("end_kind"),
            "end_floor": r.get("end_floor"), "lc": r.get("lc_encounter"), "serr": r.get("solver_errors"), "solver": r.get("solver"),
            "set": {k: s.get(k) for k in ("profile", "budget_ms", "dop", "explore_eps", "explore_eps_map", "explore_eps_rest", "greedy", "draft")},
            "fin": {"deck": fin.get("deck_size"), "types": fin.get("deck_types"), "rel": fin.get("n_relics")},
            "boss": [{k: f.get(k) for k in ("floor", "boss_idx", "enemies", "hp_in", "hp_out", "max_hp", "win", "decisions", "searches",
                                                "search_ms", "time_limited", "fail", "no_plan", "fallback", "exec_err", "unmappable")} for f in b],
            "a3f": a3f, "pre": st}))
    sys.stderr.write("%s %s runs_with_a3boss=%d pre=%d\n" % (mach, grp, len(runs), len(pre)))
