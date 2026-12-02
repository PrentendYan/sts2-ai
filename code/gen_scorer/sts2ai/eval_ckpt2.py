# -*- coding: utf-8 -*-
"""Greedy pure-policy run of a v2 checkpoint on the fixed eval seeds, with death-cause records.

Plays eval_00000.. like ppo_fast2's evaluation (ppo.Actor._evaluate through ppo_fast2.RemoteActor2: obs2
encoding, same guards, act_cap, forced single actions without a policy call, greedy argmax), but the policy
runs on the CPU in this process: workers send their observation rows through shared memory and every
pending row is forwarded in one batch. Seeds are handed out one at a time to idle workers, results are
appended to --out as they arrive (one JSON line per run, existing fields + sts2ai.death_rec fields).
Each worker's engine process is recycled after at most --reuse runs (and after every non-ok run).
Needs STS2_CLI_ROOT pointing at a v2 engine (STS2_V2_STATE=1 is set by importing ppo_fast2).
"""

import argparse
import hashlib
import json
import os
import time
import multiprocessing as mp
from multiprocessing.connection import wait

import torch

import sts2ai.ppo as P
import sts2ai.ppo_fast as PF
import sts2ai.ppo_fast2 as F2  # patches ppo / ppo_fast for obs2 (encode2, OBS_SPEC2) on import
from sts2ai.death_rec import DeathRec, _rest_kind
from sts2ai.trace_rec import TraceRec
from sts2ai.model2 import Net2, load2
from sts2ai.obs2 import OBS_KEYS2

PF.OBS_KEYS = OBS_KEYS2  # workers must send every key the server reads (ch and the rules inputs were left at zero)


class EvalActor(F2.RemoteActor2):
    """RemoteActor2 with the --force_smith diagnostic (off when force_smith is None): at a rest site with an
    enabled upgrade option and HP / max HP >= force_smith, the upgrade option is taken instead of the policy's
    choice (the policy is still queried, to count real overrides); the card to upgrade stays the policy's."""

    force_smith = None
    n_forced = n_overrode = 0
    _cur = None
    trace = None  # TraceRec of the run in progress (--trace_dir), else None
    trace_dir, trace_all = None, False

    def enable_trace(self, header, trace_dir, trace_all):
        """Record every engine command of each run and its visible state (see sts2ai.trace_rec)."""
        self.trace = TraceRec(header)
        self.trace_dir, self.trace_all = trace_dir, trace_all
        env_step = self.env.step

        def step(action):
            st = self.state  # state the command answers (self.state is updated only after env.step returns)
            nxt = env_step(action)
            self.trace.step(st, dict(self.env.last_cmd), nxt)
            return nxt

        self.env.step = step

    def _start(self, seed):
        super()._start(seed)
        if self.trace is not None:
            self.trace.header = dict(self.trace.header, seed=seed, character=self.env.character, ascension=self.asc)
            self.trace.start(dict(self.env.last_cmd), self.state)

    def _evaluate(self, seeds):
        """ppo.Actor._evaluate without its eval_-prefix check (--seeds_file seeds), plus the trace file."""
        res = []
        for s in seeds:
            self.asc = self.eval_asc
            try:
                self._start(s)
            except RuntimeError:
                res.append({"seed": s, "status": "crash:start", "depth": 0, "clear": False, "steps": 0,
                            "end_kind": "abnormal", "abn": self._abn(None)})
                continue
            self.rec = DeathRec(self.state)
            while True:
                rec, r, done, info = self._step(True)
                if done:
                    info["seed"] = s
                    info["act"] = P._act_of(self.state) if self.state else 1
                    info["steps"] = self.ep_steps
                    info.update(self.rec.finish(info, self.state))
                    res.append(info)
                    break
            if self.trace is not None and (self.trace_all or info.get("victory")):
                info["trace"] = os.path.join(self.trace_dir, "%s.jsonl" % s)
                end = {k: v for k, v in info.items() if k != "abn"}
                with open(info["trace"], "w") as f:
                    for line in self.trace.lines(end, self.state):
                        f.write(json.dumps(line) + "\n")
            if info["status"] != "ok":
                self.env.close()
        self.state = None
        return res

    def _step(self, greedy):
        self._cur = self.state
        return super()._step(greedy)

    def _policy(self, obs, greedy):
        res = super()._policy(obs, greedy)
        st = self._cur
        if self.force_smith is None or st is None or st.get("decision") != "rest_site":
            return res
        pl = st.get("player") or {}
        if (pl.get("hp") or 0) / max(pl.get("max_hp") or 1, 1) < self.force_smith:
            return res
        acts = [a for a in P.legal_actions(st, self.rng) if a not in self.banned]  # as ppo.Actor._step
        if len(acts) > 1 and self.noop_ban:
            acts = [a for a in acts if a not in self.noop_ban] or acts
        smith = {o.get("index") for o in st.get("options") or []
                 if o.get("is_enabled", True) and _rest_kind(o.get("option_id") or o.get("name") or "") == "upgrade"}
        for k, a in enumerate(acts):
            if a["action"] == "choose_option" and (a.get("args") or {}).get("option_index") in smith:
                self.n_forced += 1
                self.n_overrode += int(k != res[0])
                return k, res[1], res[2]
        return res


def worker(wid, conn, iconn, shm, act_cap, reuse, asc, char, timeout, force_smith=None, trace=None):
    torch.set_num_threads(1)
    os.nice(19)
    actor = EvalActor(wid, act_cap, reuse, (asc,), asc, shm, iconn)
    actor.force_smith = force_smith
    if trace is not None:
        actor.enable_trace(*trace)
    actor.env.reuse_runs = (
        reuse  # no per-worker stagger: never more than --reuse runs per engine
    )
    actor.env.character = char
    actor.env.timeout = timeout
    while True:
        msg = conn.recv()
        if msg[0] == "stop":
            actor.env.close()
            return
        try:
            actor.n_forced = actor.n_overrode = 0
            out = actor.evaluate(msg[1])
            if len(out) == 1:  # seeds are dispatched one at a time
                out[0]["smith_forced"], out[0]["smith_overrode"] = actor.n_forced, actor.n_overrode
            conn.send(("ok", out))
        except Exception as e:
            actor.env.close()
            actor.state = None
            conn.send(("err", repr(e)[:300]))


@torch.no_grad()
def serve(net, shm, reqs):
    ws = [w for w, _ in reqs]
    x = [torch.from_numpy(shm.req[k][ws]) for k in OBS_KEYS2]
    logits, v = net(*x)
    a = torch.argmax(logits.float(), dim=1)
    for i, (w, c) in enumerate(reqs):
        shm.res_a[w] = int(a[i])
        shm.res_lp[w] = 0.0
        shm.res_v[w] = float(v[i])
        c.send_bytes(b".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--char", default="Ironclad")
    ap.add_argument("--asc", type=int, default=0)
    ap.add_argument("--n", type=int, default=500)
    ap.add_argument(
        "--start", type=int, default=0, help="first seed index (eval_%%05d)"
    )
    ap.add_argument("--procs", type=int, default=8)
    ap.add_argument(
        "--act_cap", type=int, default=3, help="as the v2 trainers (--act_cap 3)"
    )
    ap.add_argument(
        "--reuse",
        type=int,
        default=60,
        help="runs per engine process before it is recycled",
    )
    ap.add_argument(
        "--timeout", type=float, default=60.0, help="seconds per engine call"
    )
    ap.add_argument(
        "--threads", type=int, default=2, help="torch CPU threads for inference"
    )
    ap.add_argument("--force_smith", type=float, default=None,
                    help="diagnostic: take the rest-site upgrade when enabled and HP / max HP >= this (default off)")
    ap.add_argument("--seeds_file", default=None,
                    help="play these seeds (one per line; --start / --n select a slice) instead of eval_%%05d")
    ap.add_argument("--trace_dir", default=None,
                    help="write a per-run action trace <trace_dir>/<seed>.jsonl (sts2ai.trace_rec) of every won run")
    ap.add_argument("--trace_all", type=int, default=0, help="with --trace_dir: keep the traces of all runs")
    ap.add_argument("--game_version", default="v0.113.0", help="game version of the engine's sts2.dll (trace header)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.seeds_file:
        allseeds = [l.strip() for l in open(a.seeds_file) if l.strip()]
        seeds = allseeds[a.start:a.start + a.n]
    else:
        seeds = ["eval_%05d" % i for i in range(a.start, a.start + a.n)]
    trace = None
    if a.trace_dir:
        os.makedirs(a.trace_dir, exist_ok=True)

        def md5(path):
            return hashlib.md5(open(path, "rb").read()).hexdigest() if os.path.exists(path) else None

        from sts2ai.env import CLI_ROOT, HEADLESS_DLL
        header = {"character": a.char, "ascension": a.asc, "game_version": a.game_version, "engine_root": CLI_ROOT,
                  "engine_md5": {"Sts2Headless.dll": md5(HEADLESS_DLL),
                                 "sts2.dll": md5(os.path.join(CLI_ROOT, "lib", "sts2.dll")),
                                 "sts2.dll.original": md5(os.path.join(CLI_ROOT, "lib", "sts2.dll.original"))},
                  "compact_state": os.environ.get("STS2_COMPACT_STATE"), "v2_state": os.environ.get("STS2_V2_STATE"), "checkpoint": a.ckpt, "checkpoint_md5": md5(a.ckpt),
                  "policy": "greedy argmax, pure policy, act_cap %d" % a.act_cap}
        trace = (header, a.trace_dir, bool(a.trace_all))
    shm = PF.Shm(a.procs, 1)
    ctx = mp.get_context("fork")
    conns, iconns = [], []
    for w in range(a.procs):
        pc, cc = ctx.Pipe()
        ip, ic = ctx.Pipe()
        ctx.Process(
            target=worker,
            args=(w, cc, ic, shm, a.act_cap, a.reuse, a.asc, a.char, a.timeout, a.force_smith, trace),
            daemon=True,
        ).start()
        conns.append(pc)
        iconns.append(ip)
    torch.set_num_threads(a.threads)
    ck = torch.load(a.ckpt, map_location="cpu")
    net = Net2(**ck["cfg"]) if "cfg" in ck else Net2()
    load2(net, ck["net"])
    net.train(False)
    it = ck.get("iter")
    del ck
    iwid = {c: w for w, c in enumerate(iconns)}
    cwid = {c: w for w, c in enumerate(conns)}
    todo = list(reversed(seeds))
    busy = {}
    res, errs = [], 0
    t0 = time.time()
    f = open(a.out, "w")

    def dispatch(c):
        if todo:
            s = todo.pop()
            busy[c] = s
            c.send(("evaluate", [s]))

    for c in conns:
        dispatch(c)
    while busy:
        ready = wait(iconns + list(busy))
        reqs = []
        for c in ready:
            if c in iwid:
                if c.recv_bytes() != PF.REQ_GREEDY:
                    raise RuntimeError("evaluation must request greedy actions only")
                reqs.append((iwid[c], c))
        if reqs:
            serve(net, shm, reqs)
        for c in ready:
            if c in busy:
                s = busy.pop(c)
                st, val = c.recv()
                if st != "ok":
                    errs += 1
                    print("WORKER_ERR", cwid[c], s, val, flush=True)
                    val = [
                        {
                            "seed": s,
                            "status": "crash:worker",
                            "depth": 0,
                            "clear": False,
                            "steps": 0,
                            "end_kind": "abnormal",
                            "asc": a.asc,
                            "char": a.char,
                        }
                    ]
                for r in val:
                    f.write(json.dumps(r) + "\n")
                f.flush()
                res.extend(val)
                if len(res) % 50 == 0:
                    print(
                        "PROGRESS %d/%d %.0fs"
                        % (len(res), len(seeds), time.time() - t0),
                        flush=True,
                    )
                dispatch(c)
    f.close()
    for c in conns:
        c.send(("stop",))
    s = P.summarize(res)
    s.update(
        {
            "ckpt": a.ckpt,
            "iter": it,
            "asc": a.asc,
            "char": a.char,
            "act_cap": a.act_cap,
            "force_smith": a.force_smith,
            "worker_errs": errs,
            "secs": round(time.time() - t0, 1),
        }
    )
    print("EVAL", json.dumps(s), flush=True)


if __name__ == "__main__":
    main()
