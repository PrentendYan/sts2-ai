# -*- coding: utf-8 -*-
"""Replay a recorded trace (sts2ai.trace_rec) in a fresh engine process, without any policy.

Sends the trace's start_run, then every recorded action command in order, and compares the sha1 of each engine
response with the recorded one. Prints one JSON line per trace: steps compared, first divergence (step index,
recorded and replayed command / hash, replayed state summary) and whether the replay reached victory.
Usage: python -m sts2ai.replay_trace [--dump_states DIR] TRACE.jsonl [TRACE.jsonl ...]
(needs STS2_CLI_ROOT etc. as for evaluation). --dump_states writes DIR/<seed>_states.jsonl: the full engine response
after every command (line k = response to trace step k), e.g. for building an in-client replay plan.
"""

import json
import os
import sys
import time

from sts2ai.env import Sts2Env
from sts2ai.trace_rec import state_hash


def json_diff(a, b, path=""):
    """Paths at which two JSON values differ."""
    if type(a) is not type(b):
        return [path or "/"]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append("%s/%s" % (path, k))
            else:
                out += json_diff(a[k], b[k], "%s/%s" % (path, k))
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return ["%s[len %d vs %d]" % (path, len(a), len(b))]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += json_diff(x, y, "%s[%d]" % (path, i))
        return out
    return [] if a == b else [path or "/"]


def replay(path, timeout=60.0, dump_dir=None, keep_going=False, rec_states=None):
    lines = [json.loads(l) for l in open(path)]
    hdr, rows = lines[0]["header"], [l for l in lines[1:] if "cmd" in l]
    # the engine's state format depends on these (engine children inherit os.environ)
    for key, var in (("compact_state", "STS2_COMPACT_STATE"), ("v2_state", "STS2_V2_STATE")):
        if hdr.get(key) is not None:
            os.environ[var] = hdr[key]
    env = Sts2Env(
        character=hdr["character"],
        ascension=hdr["ascension"],
        timeout=timeout,
        reuse_runs=1,
    )
    t0 = time.time()
    out = {
        "trace": path,
        "seed": hdr["seed"],
        "steps": len(rows),
        "compared": 0,
        "divergence": None,
        "divergences": [],
    }
    dump = open(os.path.join(dump_dir, "%s_states.jsonl" % hdr["seed"]), "w") if dump_dir else None
    try:
        env.close()  # never reuse: reset() spawns a new process
        resp = env.reset(hdr["seed"])
        pid = env.proc.pid
        for k, row in enumerate(rows):
            if k > 0:
                c = row["cmd"]
                resp = env.step(
                    {"action": c["action"], "args": c.get("args")}
                    if c.get("args")
                    else {"action": c["action"]}
                )
            h = state_hash(resp)
            if dump is not None:
                dump.write(json.dumps(resp) + "\n")
            out["compared"] = k + 1
            if h != row["h"]:
                ctx = resp.get("context") or {}
                div = {"step": k, "cmd": row["cmd"], "recorded_h": row["h"], "replayed_h": h,
                       "recorded_at": [row.get("act"), row.get("floor"), row.get("room"), row.get("dec")],
                       "replayed_state": [ctx.get("act"), ctx.get("floor"), ctx.get("room_type"),
                                          resp.get("decision"), resp.get("type")]}
                if rec_states is not None:
                    div["diff_paths"] = json_diff(rec_states[k], resp)[:10]
                out["divergences"].append(div)
                if out["divergence"] is None:
                    out["divergence"] = div
                if not keep_going:
                    break
        out["final_decision"] = resp.get("decision")
        out["victory"] = bool(resp.get("victory"))
        out["engine_pid"] = pid
    finally:
        env.close()
        if dump is not None:
            dump.close()
    out["secs"] = round(time.time() - t0, 1)
    return out


def main():
    """Options (in this order): --dump_states DIR, --keep_going (compare every step instead of stopping at
    the first divergence), --diff_states DIR (with --keep_going: list the JSON paths that differ from the states
    recorded in DIR/<seed>_states.jsonl)."""
    args, dump_dir, keep, diff_dir = sys.argv[1:], None, False, None
    if args[:1] == ["--dump_states"]:
        dump_dir, args = args[1], args[2:]
        os.makedirs(dump_dir, exist_ok=True)
    if args[:1] == ["--keep_going"]:
        keep, args = True, args[1:]
    if args[:1] == ["--diff_states"]:
        diff_dir, args = args[1], args[2:]
    for p in args:
        rec = None
        if diff_dir:
            seed = json.loads(open(p).readline())["header"]["seed"]
            rec = [json.loads(l) for l in open(os.path.join(diff_dir, "%s_states.jsonl" % seed))]
        r = replay(p, dump_dir=dump_dir, keep_going=keep, rec_states=rec)
        r["n_divergent_steps"] = len(r["divergences"])
        r["divergences"] = r["divergences"][:20]
        print(json.dumps(r), flush=True)


if __name__ == "__main__":
    main()
