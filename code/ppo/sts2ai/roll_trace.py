# -*- coding: utf-8 -*-
"""Opt-in rollout tracing for ppo_fast2 (STS2_ROLL_TRACE=1). Diagnostics only, no effect on training.

Worker side: per rollout, wall time split into engine calls / inference waits / replay restarts / engine
spawns, plus every engine call slower than STS2_ROLL_TRACE_SLOW seconds (default 0.5) with the decision
it was sent from and the reply. Learner side: per iteration, each worker's finish time; the slowest
workers' traces go to <out>/roll_trace.jsonl.
"""
import json
import os
import time

ON = os.environ.get("STS2_ROLL_TRACE") == "1"
SLOW = float(os.environ.get("STS2_ROLL_TRACE_SLOW") or 0.5)
DUMP = os.environ.get("STS2_ROLL_TRACE_DUMP") or ""  # dir: seed + engine command history of each slow call


def _blank():
    return {"t0": time.time(), "eng": 0.0, "n_eng": 0, "pol": 0.0, "n_pol": 0, "rs": 0.0, "n_rs": 0,
            "spawn": 0.0, "n_spawn": 0, "reset": 0.0, "n_reset": 0, "slow": []}


def install(actor):
    """Wrap the actor's engine / policy / restart calls with timers (instance attributes only)."""
    tr = actor._trace = _blank()
    env = actor.env
    step0, reset0, spawn0, pol0 = env.step, env.reset, env._spawn, actor._policy
    hist = {"seed": None, "acts": []}

    def dump(dt, a, kind):
        if not DUMP:
            return
        rec = {"w": actor.wid, "dt": round(dt, 2), "kind": kind, "seed": hist["seed"], "char": env.character,
               "asc": env.ascension, "acts": hist["acts"], "last": a, "time": time.time()}
        with open(os.path.join(DUMP, "slow_w%03d_%d.json" % (actor.wid, int(time.time() * 1000))), "w") as f:
            json.dump(rec, f)

    def step(a):
        hist["acts"].append(a)
        t = time.time()
        d = (actor.state or {}).get("decision")
        nxt = None
        try:
            nxt = step0(a)
            return nxt
        finally:
            dt = time.time() - t
            tr["eng"] += dt
            tr["n_eng"] += 1
            if dt > SLOW:
                r = nxt or {}
                tr["slow"].append([round(dt, 2), "step", d, a.get("action"), r.get("decision") or r.get("type"),
                                   r.get("error_code")])
                dump(dt, a, "step")

    def reset(seed):
        hist["seed"], hist["acts"] = seed, []
        t = time.time()
        try:
            return reset0(seed)
        finally:
            dt = time.time() - t
            tr["reset"] += dt
            tr["n_reset"] += 1
            if dt > SLOW:
                tr["slow"].append([round(dt, 2), "reset", str(seed)[:24]])

    def spawn():
        t = time.time()
        try:
            return spawn0()
        finally:
            tr["spawn"] += time.time() - t
            tr["n_spawn"] += 1

    def policy(obs, greedy):
        t = time.time()
        try:
            return pol0(obs, greedy)
        finally:
            tr["pol"] += time.time() - t
            tr["n_pol"] += 1

    env.step, env.reset, env._spawn, actor._policy = step, reset, spawn, policy
    if actor.rs is not None:
        mr0 = actor.rs.maybe_restart

        def maybe_restart(act):
            t = time.time()
            try:
                return mr0(act)
            finally:
                dt = time.time() - t
                tr["rs"] += dt
                tr["n_rs"] += 1
                if dt > SLOW:
                    tr["slow"].append([round(dt, 2), "restart"])

        actor.rs.maybe_restart = maybe_restart


def pop(actor):
    """This rollout's trace (rounded); starts the next one."""
    tr = actor._trace
    out = {k: (round(v, 3) if isinstance(v, float) else v) for k, v in tr.items() if k != "t0"}
    out["wall"] = round(time.time() - tr["t0"], 3)
    actor._trace.update(_blank())
    return out


def write(out_dir, it, t0, fin, outs):
    """fin: worker -> finish time. Logs finish-time quantiles and the 4 slowest workers' traces."""
    ts = sorted((t - t0, w) for w, t in fin.items())
    tr = {w: o[0].get("trace") for w, o in outs}
    n = len(ts)
    row = {"iter": it, "t_roll": round(ts[-1][0], 2) if ts else 0.0,
           "fin_q": [round(ts[int(q * (n - 1))][0], 2) for q in (0.1, 0.5, 0.9, 0.97)] if ts else [],
           "slowest": [dict(w=w, fin=round(t, 2), **(tr.get(w) or {})) for t, w in ts[-4:][::-1]],
           "n_slow_calls": sum(len((x or {}).get("slow", [])) for x in tr.values())}
    with open(os.path.join(out_dir, "roll_trace.jsonl"), "a") as f:
        f.write(json.dumps(row) + "\n")
