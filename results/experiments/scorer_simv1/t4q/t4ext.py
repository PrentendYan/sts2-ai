# -*- coding: utf-8 -*-
"""Compact per-run lines + card_reward behaviour counts of out/t4q: python t4ext.py OUT_ROOT MACHINE > lines.jsonl"""
import collections, glob, json, os, sys
root, mach = sys.argv[1], sys.argv[2]
for arm in ("P", "Qc", "Qall"):
    for p in sorted(glob.glob(os.path.join(root, arm, "w*_runs_*.jsonl"))):
        for line in open(p):
            if not line.endswith("}\n"):
                continue
            r = json.loads(line)
            print(json.dumps({
                "t": "run", "m": mach, "arm": arm, "idx": r["idx"], "seed": r.get("seed"), "char": r["char"],
                "asc": r["asc"], "status": r["status"], "abn": bool(r["abnormal"]) or "abnormal" in p,
                "win": r["victory"], "end_act": r.get("end_act"), "end_floor": r.get("end_floor"),
                "b1": r.get("beat_act1_boss"), "b2": r.get("beat_act2_boss"), "b3a": r.get("beat_act3_boss1"),
                "floors": r.get("floors_reached"), "draft": r.get("draft"),
                "deck_size": (r.get("final") or {}).get("deck_size"),
                "settings": {k: (r.get("settings") or {}).get(k) for k in ("draft", "draft_kinds", "skip_chars", "greedy", "explore_eps", "explore_eps_remove", "explore_eps_event", "solver_profile", "solver_budget_ms", "solver_dop", "asc", "scorer_dir")},
                "gen_commit": (r.get("versions") or {}).get("gen_commit")}))
    c = collections.Counter()
    for p in sorted(glob.glob(os.path.join(root, arm, "w*_decisions_*.jsonl"))):
        for line in open(p):
            if not line.endswith("}\n"):
                continue
            d = json.loads(line)
            if d.get("draft_fallback"):
                c["fb|" + d["kind"] + "|" + str(d["draft_fallback"])[:60]] += 1
            if d["kind"] != "card_reward" or d.get("char") == "Fool":
                continue
            cs = d["candidates"]; ch = cs[d["chosen"]]
            has_skip = any(x.get("opt") == "skip" for x in cs)
            if d["act"] == 1 and d["floor"] <= 5 and has_skip:
                c["a1f5_n"] += 1; c["a1f5_skip"] += ch.get("opt") == "skip"
            if has_skip:
                c["all_n"] += 1; c["all_skip"] += ch.get("opt") == "skip"
            if ch.get("opt") != "skip":
                c["picks"] += 1; c["atk"] += ch.get("type") == "Attack"
            c["by|" + str(d.get("draft_by"))] += 1
    print(json.dumps({"t": "agg", "m": mach, "arm": arm, "c": c}))
