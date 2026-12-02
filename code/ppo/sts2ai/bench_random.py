# -*- coding: utf-8 -*-
"""Random-legal agent benchmark: throughput, crash rate, run length, floor reached."""
import argparse
import json
import multiprocessing as mp
import random
import time

from sts2ai.actions import legal_actions
from sts2ai.env import EngineError, Sts2Env
from sts2ai.rulebot import rule_policy

POLICIES = {"random": lambda st, rng, acts: rng.choice(acts), "rule": rule_policy}


def play_one(env, seed, max_steps=5000, agent="random"):
    policy = POLICIES[agent]
    rng = random.Random("agent-%s" % seed)
    res = {"final_hp": None, "final_gold": None, "seed": seed, "steps": 0, "errors": 0, "status": "ok", "victory": False,
           "act": None, "floor": None, "decisions": {}}
    t0 = time.time()
    try:
        state = env.reset(seed)
        banned = []
        last_key, repeat = None, 0
        while res["steps"] < max_steps:
            if state.get("type") == "error":
                res["status"] = "engine_error:" + str(state.get("message"))[:80]
                break
            d = state.get("decision", "")
            if d == "game_over":
                res["victory"] = bool(state.get("victory"))
                res["act"] = state.get("act")
                res["floor"] = state.get("floor")
                pl = state.get("player") or {}
                res["final_hp"] = pl.get("max_hp")
                res["final_gold"] = pl.get("gold")
                break
            res["decisions"][d] = res["decisions"].get(d, 0) + 1
            acts = [a for a in legal_actions(state, rng) if a not in banned]
            if not acts:
                res["status"] = "no_legal:" + d
                break
            a = policy(state, rng, acts) if not banned else rng.choice(acts)
            nxt = env.step(a)
            res["steps"] += 1
            if nxt.get("type") == "error":
                res["errors"] += 1
                res.setdefault("error_samples", [])
                if len(res["error_samples"]) < 3:
                    res["error_samples"].append([d, a, str(nxt.get("message"))[:100]])
                banned.append(a)
                if len(banned) > 30:
                    res["status"] = "error_loop:" + d
                    break
                continue
            banned = []
            pl = nxt.get("player") or {}
            key = (d, json.dumps(a, sort_keys=True), nxt.get("decision"), pl.get("gold"), pl.get("deck_size"), pl.get("hp"), nxt.get("energy"), len(nxt.get("hand") or []), sum(e.get("hp", 0) for e in nxt.get("enemies") or []), nxt.get("round"))
            repeat = repeat + 1 if key == last_key else 0
            last_key = key
            if repeat >= 20:
                res["status"] = "repeat_loop:" + d + "/" + a["action"]
                break
            state = nxt
        else:
            res["status"] = "max_steps"
    except EngineError as e:
        res["status"] = "crash:" + str(e)
    res["secs"] = round(time.time() - t0, 3)
    return res


def worker(wid, seeds, outq, reuse=1, agent="random"):
    env = Sts2Env(reuse_runs=reuse)
    for s in seeds:
        r = play_one(env, s, agent=agent)
        if r["status"] != "ok":
            env.close()
        outq.put(r)
    env.close()
    outq.put(None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=1)
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--prefix", default="smoke")
    ap.add_argument("--out", default="")
    ap.add_argument("--reuse", type=int, default=1)
    ap.add_argument("--agent", default="random")
    a = ap.parse_args()
    seeds = ["%s_%05d" % (a.prefix, i) for i in range(a.runs)]
    outq = mp.Queue()
    ps = [mp.Process(target=worker, args=(w, seeds[w::a.procs], outq, a.reuse, a.agent)) for w in range(a.procs)]
    t0 = time.time()
    for p in ps:
        p.start()
    done, results = 0, []
    while done < len(ps):
        r = outq.get()
        if r is None:
            done += 1
        else:
            results.append(r)
    wall = time.time() - t0
    steps = sum(r["steps"] for r in results)
    ok = [r for r in results if r["status"] == "ok"]
    bad = {}
    for r in results:
        if r["status"] != "ok":
            k = r["status"].split(":")[0]
            bad[k] = bad.get(k, 0) + 1
    floors = sorted((r["act"] or 0, r["floor"] or 0) for r in ok)
    dec = {}
    for r in results:
        for k, v in r["decisions"].items():
            dec[k] = dec.get(k, 0) + v
    summary = {
        "procs": a.procs, "runs": len(results), "ok": len(ok), "not_ok": bad,
        "wins": sum(r["victory"] for r in ok), "steps": steps, "wall_s": round(wall, 1),
        "steps_per_s": round(steps / wall, 1), "runs_per_s": round(len(results) / wall, 2),
        "steps_per_run_mean": round(steps / max(len(results), 1), 1),
        "action_errors": sum(r["errors"] for r in results),
        "act_floor_median": floors[len(floors) // 2] if floors else None,
        "act_floor_max": floors[-1] if floors else None,
        "decisions": dec,
    }
    print(json.dumps(summary, ensure_ascii=False))
    samples = [r["error_samples"] for r in results if r.get("error_samples")][:5]
    if samples:
        print("ERR_SAMPLES", json.dumps(samples, ensure_ascii=False)[:1500])
    notok = [[r["seed"], r["status"]] for r in results if r["status"] != "ok"][:8]
    if notok:
        print("NOT_OK", json.dumps(notok, ensure_ascii=False))
    if a.out:
        with open(a.out, "w") as f:
            for r in results:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
