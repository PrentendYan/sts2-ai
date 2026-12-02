# -*- coding: utf-8 -*-
"""Compact per-run lines of out/t5c/<arm>: python t5ext.py ROOT MACHINE > lines.jsonl"""
import glob, json, os, sys
root, mach = sys.argv[1], sys.argv[2]
for d in sorted(glob.glob(os.path.join(root, "a*"))):
    arm = os.path.basename(d)
    for p in sorted(glob.glob(os.path.join(d, "w*_runs_*.jsonl"))):
        for line in open(p):
            if not line.endswith("}\n"):
                continue
            r = json.loads(line)
            s = r.get("settings") or {}
            print(json.dumps({
                "m": mach, "arm": arm, "idx": r["idx"], "seed": r.get("seed"), "char": r["char"], "asc": r["asc"],
                "status": r["status"], "abn": bool(r["abnormal"]) or "abnormal" in p, "win": r["victory"],
                "end_act": r.get("end_act"), "end_floor": r.get("end_floor"), "b1": r.get("beat_act1_boss"),
                "b2": r.get("beat_act2_boss"), "b3a": r.get("beat_act3_boss1"), "b3b": r.get("beat_act3_boss2"),
                "floors": r.get("floors_reached"), "cpu_s": r.get("cpu_s"), "wall_s": r.get("wall_s"),
                "combat": r.get("combat"), "solver": r.get("solver"), "solver_errors": r.get("solver_errors"),
                "set": {k: s.get(k) for k in ("profile", "budget_ms", "dop", "greedy", "explore_eps", "explore_eps_remove", "explore_eps_event", "draft", "ckpt")},
                "gen_commit": (r.get("versions") or {}).get("gen_commit"),
                "fights": [[f.get("act"), f.get("room"), f.get("boss_idx"), f.get("hp_in"), f.get("hp_out"), f.get("max_hp"),
                            f.get("win"), f.get("searches"), f.get("search_ms"), f.get("time_limited")] for f in r.get("fights") or []]}))
