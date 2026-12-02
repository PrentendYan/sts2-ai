# -*- coding: utf-8 -*-
"""Full runs where the CombatSolver teacher plays every combat decision.

combat_play -> teacher_action (fallback: rule_policy when the teacher returns null / its action errors)
card_select inside a combat room -> teacher_action (planned in-combat choice), same fallback
everything else -> rule_policy
Guardrails as bench_random.play_one: banned-action fallback, repeat-loop guard, max steps.
A run stops at game_over or when act > --act_cap (counted as a clear).
"""

import argparse
import json
import multiprocessing as mp
import os
import random
import time

from sts2ai.actions import legal_actions
from sts2ai.env import EngineError
from sts2ai.obs import depth_of
from sts2ai.rulebot import rule_policy
from sts2ai.teacher_env import TeacherEnv

COMBAT_ROOMS = {"Monster", "Elite", "Boss"}


def _act_of(state):
    return int((state.get("context") or {}).get("act") or 1)


def _err_class(msg):
    msg = str(msg or "")
    return msg.split(":")[0][:60] if msg else "unknown"


def play_one(env, seed, budget_ms=3000, act_cap=1, max_steps=5000, dump=None):
    rng = random.Random("agent-%s" % seed)
    res = {
        "seed": seed,
        "status": "ok",
        "clear": False,
        "victory": False,
        "act": None,
        "floor": None,
        "depth": 0,
        "steps": 0,
        "combat_decisions": 0,
        "teacher_calls": 0,
        "teacher_fallbacks": 0,
        "teacher_exec_errors": 0,
        "card_select_calls": 0,
        "card_select_fallbacks": 0,
        "searches": 0,
        "search_ms_total": 0,
        "search_ms_all": [],
        "teacher_errors": {},
        "final_hp": None,
    }
    t0 = time.time()
    state = {}
    try:
        state = env.reset(seed)
        banned = []
        last_key, repeat = None, 0
        force_reset = False
        while res["steps"] < max_steps:
            if state.get("type") == "error":
                res["status"] = "engine_error:" + str(state.get("message"))[:80]
                break
            d = state.get("decision", "")
            if d == "game_over":
                res["victory"] = bool(state.get("victory"))
                res["clear"] = res["victory"] or _act_of(state) > act_cap
                break
            if _act_of(state) > act_cap:
                res["clear"] = True
                break
            acts = [a for a in legal_actions(state, rng) if a not in banned]
            if not acts:
                res["status"] = "no_legal:" + d
                break
            room = (state.get("context") or {}).get("room_type")
            ask = not banned and (
                d == "combat_play" or (d == "card_select" and room in COMBAT_ROOMS)
            )
            a, src, teach = None, "rule", None
            if d == "combat_play":
                res["combat_decisions"] += 1
            if ask:
                teach = env.teacher_action(budget_ms, reset=force_reset)
                force_reset = False
                if d == "combat_play":
                    res["teacher_calls"] += 1
                else:
                    res["card_select_calls"] += 1
                if teach.get("searched"):
                    res["searches"] += 1
                    res["search_ms_total"] += int(teach.get("search_ms") or 0)
                    res["search_ms_all"].append(int(teach.get("search_ms") or 0))
                if teach.get("type") == "teacher" and teach.get("action"):
                    a = {"action": teach["action"]}
                    if teach.get("args"):
                        a["args"] = teach["args"]
                    src = "teacher"
                else:
                    k = _err_class(
                        teach.get("error")
                        if teach.get("type") == "teacher"
                        else teach.get("message")
                    )
                    res["teacher_errors"][k] = res["teacher_errors"].get(k, 0) + 1
                    if d == "combat_play":
                        res["teacher_fallbacks"] += 1
                    else:
                        res["card_select_fallbacks"] += 1
            if a is None:
                a = rule_policy(state, rng, acts) if not banned else rng.choice(acts)
                if d in ("combat_play", "card_select") and room in COMBAT_ROOMS:
                    force_reset = True  # live game left the solver's route
            nxt = env.step(a)
            res["steps"] += 1
            if nxt.get("type") == "error":
                if src == "teacher":
                    res["teacher_exec_errors"] += 1
                    k = "exec:" + str(nxt.get("message"))[:50]
                    res["teacher_errors"][k] = res["teacher_errors"].get(k, 0) + 1
                    if d == "combat_play":
                        res["teacher_fallbacks"] += 1
                    else:
                        res["card_select_fallbacks"] += 1
                force_reset = True
                banned.append(a)
                if len(banned) > 30:
                    res["status"] = "error_loop:" + d
                    break
                continue
            if src == "teacher" and d == "combat_play" and dump is not None:
                dump.write(
                    json.dumps(
                        {
                            "seed": seed,
                            "step": res["steps"],
                            "state": state,
                            "action": a,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
            banned = []
            pl = nxt.get("player") or {}
            key = (
                d,
                json.dumps(a, sort_keys=True),
                nxt.get("decision"),
                pl.get("gold"),
                pl.get("deck_size"),
                pl.get("hp"),
                nxt.get("energy"),
                len(nxt.get("hand") or []),
                sum(e.get("hp", 0) for e in nxt.get("enemies") or []),
                nxt.get("round"),
            )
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
    ctx = state.get("context") or {}
    res["act"] = ctx.get("act", state.get("act"))
    res["floor"] = ctx.get("floor", state.get("floor"))
    res["depth"] = (
        depth_of(state)
        if ctx
        else (int(res["act"] or 1) - 1) * 17 + int(res["floor"] or 0)
    )
    res["final_hp"] = (state.get("player") or {}).get("hp")
    res["secs"] = round(time.time() - t0, 2)
    return res


def worker(wid, seeds, outq, args):
    env = TeacherEnv(
        reuse_runs=args.reuse,
        timeout=max(120.0, args.budget_ms / 1000.0 * 6 + 90),
        stderr_path=os.path.join(args.stderr_dir, "w%02d.err" % wid) if args.stderr_dir else None,
    )
    dump = open("%s.w%02d" % (args.dump, wid), "w") if args.dump else None
    for s in seeds:
        r = play_one(env, s, args.budget_ms, args.act_cap, args.max_steps, dump)
        if r["status"] != "ok":
            env.close()
        outq.put(r)
    env.close()
    if dump:
        dump.close()
    outq.put(None)


def _pct(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=1)
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--prefix", default="teach_")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--budget_ms", type=int, default=3000)
    ap.add_argument("--act_cap", type=int, default=1)
    ap.add_argument("--max_steps", type=int, default=5000)
    ap.add_argument("--reuse", type=int, default=1)
    ap.add_argument("--out", default="")
    ap.add_argument("--dump", default="")
    ap.add_argument("--stderr_dir", default="")
    a = ap.parse_args()
    if not a.prefix.startswith("teach_"):
        raise SystemExit("seed prefix must start with teach_")
    seeds = ["%s%05d" % (a.prefix, i) for i in range(a.start, a.start + a.runs)]
    if a.stderr_dir:
        os.makedirs(a.stderr_dir, exist_ok=True)
    outq = mp.Queue()
    ps = [
        mp.Process(target=worker, args=(w, seeds[w :: a.procs], outq, a))
        for w in range(a.procs)
    ]
    t0 = time.time()
    for p in ps:
        p.start()
    done, results = 0, []
    out_f = open(a.out, "w") if a.out else None
    while done < len(ps):
        r = outq.get()
        if r is None:
            done += 1
            continue
        results.append(r)
        if out_f:
            out_f.write(json.dumps(r, ensure_ascii=False) + "\n")
            out_f.flush()
        print(
            "RUN",
            r["seed"],
            r["status"],
            "clear=%s" % r["clear"],
            "depth=%s" % r["depth"],
            "fb=%d/%d" % (r["teacher_fallbacks"], r["teacher_calls"]),
            "searches=%d" % r["searches"],
            "secs=%s" % r["secs"],
            flush=True,
        )
    for p in ps:
        p.join()
    if out_f:
        out_f.close()
    if a.dump:
        with open(a.dump, "w") as f:
            for w in range(a.procs):
                part = "%s.w%02d" % (a.dump, w)
                if os.path.exists(part):
                    with open(part) as g:
                        f.write(g.read())
                    os.remove(part)
    n = max(len(results), 1)
    sm = [x for r in results for x in r["search_ms_all"]]
    calls = sum(r["teacher_calls"] for r in results)
    errs = {}
    for r in results:
        for k, v in r["teacher_errors"].items():
            errs[k] = errs.get(k, 0) + v
    status = {}
    for r in results:
        k = r["status"].split(":")[0]
        status[k] = status.get(k, 0) + 1
    summary = {
        "runs": len(results),
        "status": status,
        "clear_rate": round(sum(r["clear"] for r in results) / n, 4),
        "depth_mean": round(sum(r["depth"] for r in results) / n, 2),
        "teacher_calls": calls,
        "teacher_fallback_rate": round(
            sum(r["teacher_fallbacks"] for r in results) / max(calls, 1), 4
        ),
        "card_select_calls": sum(r["card_select_calls"] for r in results),
        "card_select_fallbacks": sum(r["card_select_fallbacks"] for r in results),
        "searches_per_run": round(sum(r["searches"] for r in results) / n, 2),
        "search_ms_mean": round(sum(sm) / max(len(sm), 1), 1),
        "search_ms_p90": _pct(sm, 0.9),
        "secs_per_run_mean": round(sum(r["secs"] for r in results) / n, 1),
        "wall_s": round(time.time() - t0, 1),
        "teacher_errors": errs,
    }
    print("SUMMARY", json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
