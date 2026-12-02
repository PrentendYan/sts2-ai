# -*- coding: utf-8 -*-
"""In-game arm summary: per arm rates (win / beat act-2 boss / beat act-3 boss 1 / act-1 boss), abnormal runs,
draft fallbacks; per method arm vs the behavior arm on the shared seeds: exact two-sided sign test on discordant pairs.

python -m sts2ai.course.ingame_summary --dir ./course_rl/ingame/main --arms beh,bc,awr_boss,iql_boss,scorer_v3 \
    --out ./course_rl/ingame/summary
"""

import argparse
import csv
import glob
import json
import math
import os

MS = (
    ("win", "victory"),
    ("b2", "beat_act2_boss"),
    ("b3a", "beat_act3_boss1"),
    ("b1", "beat_act1_boss"),
)


def sign_p(a, b):
    """Exact two-sided binomial p for a wins vs b wins out of a + b discordant pairs (p 0.5)."""
    n = a + b
    if n == 0:
        return 1.0
    k = min(a, b)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2.0**n
    return min(1.0, 2 * p)


def load(d):
    runs, abn = {}, 0
    fb = shopcap = steps = 0
    for p in glob.glob(os.path.join(d, "w*_runs_*.jsonl")):
        for line in open(p):
            if not line.endswith("\n"):
                continue
            r = json.loads(line)
            if "abnormal" in p or r.get("abnormal"):
                abn += 1
                continue
            seed = r["run_id"]
            runs[seed] = {k: int(bool(r.get(f))) for k, f in MS}
            dr = r.get("draft") or {}
            for kd, c in (dr.get("by_kind") or {}).items():
                fb += c.get("fallback", 0)
                steps += sum(c.values())
            for why, c in (dr.get("fallback_reasons") or {}).items():
                if "cap" in why:
                    shopcap += c
    return runs, abn, fb, shopcap, steps


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--arms", required=True)
    ap.add_argument("--base", default="beh")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    arms = a.arms.split(",")
    D = {x: load(os.path.join(a.dir, x)) for x in arms}
    rows_rate, rows_pair = [], []
    for x in arms:
        runs, abn, fb, cap, steps = D[x]
        n = len(runs)
        r = {
            "arm": x,
            "runs": n,
            "abnormal": abn,
            "draft_steps": steps,
            "fallback_steps": fb,
            "shop_cap": cap,
        }
        for k, _ in MS:
            r[k + "_pct"] = (
                round(100.0 * sum(v[k] for v in runs.values()) / n, 2) if n else None
            )
        rows_rate.append(r)
    base = D[a.base][0]
    for x in arms:
        if x == a.base:
            continue
        runs = D[x][0]
        common = sorted(set(runs) & set(base))
        r = {"arm": x, "vs": a.base, "pairs": len(common)}
        for k, _ in MS:
            up = sum(1 for s in common if runs[s][k] and not base[s][k])
            dn = sum(1 for s in common if base[s][k] and not runs[s][k])
            r.update(
                {
                    k + "_arm_pct": round(
                        100.0 * sum(runs[s][k] for s in common) / max(len(common), 1), 2
                    ),
                    k + "_base_pct": round(
                        100.0 * sum(base[s][k] for s in common) / max(len(common), 1), 2
                    ),
                    k + "_arm_only": up,
                    k + "_base_only": dn,
                    k + "_sign_p": round(sign_p(up, dn), 4),
                }
            )
        rows_pair.append(r)
    for fn, rows in (("ingame_rates.csv", rows_rate), ("ingame_paired.csv", rows_pair)):
        if not rows:
            continue
        with open(os.path.join(a.out, fn), "w", newline="") as f:
            w = csv.DictWriter(f, list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print(json.dumps(rows_rate))
    print(json.dumps(rows_pair))


if __name__ == "__main__":
    main()
