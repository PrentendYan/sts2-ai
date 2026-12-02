# -*- coding: utf-8 -*-
"""Play whole runs with a v2 checkpoint's policy and record the non-combat decisions (sts2ai.decision_log).

Every run starts from start_run and plays to the end (no reload, no rewind). Combat and non-combat moves come
from the policy (sampled, or argmax with --greedy 1); at the five recorded decision kinds the move is replaced
with probability --explore_eps by a uniform pick among the legal options (combat is never explored).
Guards as evaluation (ppo.Actor._step: banned / no-op actions, repeat loop, max steps, act_cap 3).
Each worker process has its own CPU copy of the net and one engine.

Output (--out_dir): decisions.jsonl + runs.jsonl for normal runs, decisions_abnormal.jsonl + runs_abnormal.jsonl
for runs that ended abnormally. Needs STS2_CLI_ROOT pointing at a v2 engine (STS2_V2_STATE=1 is set by
importing ppo_fast2); STS2_OBS_RULES is set from the checkpoint config.
"""

import argparse
import json
import multiprocessing as mp
import multiprocessing.util
import os
import time

import numpy as np
import torch

import sts2ai.decision_log as DL

_W = {}  # per-worker globals (actor, net, args)


def _make_actor_cls():
    import sts2ai.ppo as P
    import sts2ai.ppo_fast2 as F2  # noqa: F401  (sets P.encode = encode2, STS2_V2_STATE=1)
    from sts2ai.obs2 import OBS_KEYS2, encode2

    last = {}

    def enc(state, acts, ascension=0):
        last["state"], last["acts"] = state, acts
        return encode2(state, acts, ascension)

    P.encode = enc

    class LogActor(P.Actor):
        """ppo.Actor with a local Net2, full action probabilities, exploration and decision logging."""

        def setup(self, net, greedy, eps):
            self.net, self.greedy_pol, self.eps = net, greedy, eps
            self.prev, self.pending, self.log, self.rr = None, None, None, None

        @torch.no_grad()
        def _policy(self, obs, greedy):
            x = [torch.from_numpy(obs[k]).unsqueeze(0) for k in OBS_KEYS2]
            n_tok = max(int((obs["tg"] < self.g2).sum()), 1)
            for i, k in enumerate(
                OBS_KEYS2
            ):  # trim the padding tail (masked anyway: same outputs)
                if k in ("tg", "ti", "tf"):
                    x[i] = x[i][:, :n_tok]
            logits, v = self.net(*x)
            st, acts = last["state"], last["acts"]
            n = min(len(acts), logits.shape[1])
            p = torch.softmax(logits[0, :n].float(), 0).numpy().astype(np.float64)
            p /= p.sum()
            if self.greedy_pol:
                pol = int(np.argmax(p))
            else:
                pol = int(self.rr.choices(range(n), weights=p.tolist())[0])
            kind, src = DL.classify(st, self.prev)
            a, expl = pol, False
            if kind is not None:
                e = DL.explore_pick(self.rr, n, self.eps)
                if e is not None:
                    a, expl = e, True
                self.pending = (st, kind, src, acts[:n], p, a, pol, expl)
            return a, 0.0, float(v[0])

        def play(self, seed, char, asc, run_id):
            from sts2ai.death_rec import DeathRec

            t0 = time.monotonic()
            self.env.character, self.asc, self.in_eval = char, asc, True
            self.rr = DL.run_rng(seed, char)
            self.log = DL.RunLogger(run_id, seed, char, asc)
            self.prev, self.pending = None, None
            try:
                self._start(seed)
            except RuntimeError:
                return self.log, {"status": "crash:start"}, {}, time.monotonic() - t0, None
            self.log.on_state(self.state)
            self.rec = DeathRec(self.state)
            deadline = t0 + _W["args"].run_secs
            while True:
                st, n0 = self.state, self.ep_steps
                self.pending = None
                rec, r, done, info = self._step(self.greedy_pol)
                if self.ep_steps > n0:  # accepted step
                    kind, src = DL.classify(st, self.prev)
                    if self.pending is not None:
                        ps, pk, psrc, pacts, pp, pa, ppol, pexpl = self.pending
                        drec = self.log.decision(ps, pk, psrc, pacts, pp, pa, ppol, pexpl, n0)
                        self.log.after(drec, self.state)
                    elif kind is not None:
                        self.log.forced[kind] += 1
                    lc = self.env.last_cmd or {}
                    tk = None
                    if lc.get("action") == "choose_option":
                        oi = (lc.get("args") or {}).get("option_index")
                        tk = next(
                            (
                                o.get("text_key")
                                for o in st.get("options") or []
                                if o.get("index") == oi
                            ),
                            None,
                        )
                    self.prev = {
                        "dec": st.get("decision"),
                        "action": lc.get("action"),
                        "text_key": tk,
                        "kind": kind,
                    }
                    if not done:
                        self.log.on_state(self.state)
                if not done and time.monotonic() > deadline:
                    done, info = True, {"status": "run_timeout", "clear": False}
                if done:
                    death = (
                        self.rec.finish(info, self.state)
                        if info.get("status") == "ok"
                        else {}
                    )
                    if info.get("status") != "ok":
                        self.env.close()
                    self.rec = None
                    return self.log, info, death, time.monotonic() - t0, self.state

    return LogActor


def init_worker(ckpt, greedy, eps, reuse, timeout, args):
    torch.set_num_threads(1)
    os.nice(19)
    from sts2ai.model2 import Net2, load2
    from sts2ai.obs2 import G2

    ck = torch.load(ckpt, map_location="cpu")
    net = Net2(**ck["cfg"]) if "cfg" in ck else Net2()
    load2(net, ck["net"])
    net.train(False)
    del ck
    wid = (mp.current_process()._identity or (0,))[0]
    actor = _make_actor_cls()(wid, 3, reuse)  # act_cap 3 as the v2 trainers / eval
    actor.env.reuse_runs, actor.env.timeout = reuse, timeout
    actor.g2 = G2
    actor.setup(net, greedy, eps)
    _W.update(actor=actor, args=args)
    mp.util.Finalize(actor, actor.env.close, exitpriority=10)


def play_task(task):
    char, seed, asc, run_id = task
    actor = _W["actor"]
    try:
        log, info, death, secs, last = actor.play(seed, char, asc, run_id)
    except Exception as e:  # worker-side failure: abnormal run, fresh engine next time
        actor.env.close()
        actor.state = None
        log = actor.log or DL.RunLogger(run_id, seed, char, asc)
        info, death, secs, last = {"status": "crash:worker %r" % (e,)}, {}, 0.0, None
    rr = DL.run_record(log, info, death, secs, actor.ep_steps, last)
    rr["worker"] = actor.wid
    return rr, log.records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument(
        "--chars",
        default="Ironclad",
        help="comma list, e.g. Ironclad,Silent,Defect,Regent,Necrobinder,Fool",
    )
    ap.add_argument("--asc", type=int, default=0)
    ap.add_argument("--n", type=int, default=20, help="runs per character")
    ap.add_argument(
        "--start",
        type=int,
        default=0,
        help="first run index (seed = <seed_prefix>_<index>)",
    )
    ap.add_argument("--seed_prefix", default="dlog")
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument(
        "--greedy",
        type=int,
        default=0,
        help="1: argmax policy, 0: sample from the policy",
    )
    ap.add_argument("--explore_eps", type=float, default=0.3)
    ap.add_argument(
        "--reuse",
        type=int,
        default=20,
        help="runs per engine process before it is recycled",
    )
    ap.add_argument(
        "--timeout", type=float, default=60.0, help="seconds per engine call"
    )
    ap.add_argument(
        "--run_secs",
        type=float,
        default=1800.0,
        help="wall-clock cap per run (then abnormal run_timeout)",
    )
    ap.add_argument(
        "--max_secs",
        type=float,
        default=0,
        help="stop handing out new runs after this many seconds (0 = off)",
    )
    ap.add_argument("--out_dir", required=True)
    a = ap.parse_args()
    ck = torch.load(a.ckpt, map_location="cpu")
    if (ck.get("cfg") or {}).get("rules"):
        os.environ["STS2_OBS_RULES"] = (
            "1"  # read by obs2 at import (workers import it after fork)
        )
    del ck
    os.makedirs(a.out_dir, exist_ok=True)
    chars = [c for c in a.chars.split(",") if c]
    tasks = [
        (
            c,
            "%s_%05d" % (a.seed_prefix, i),
            a.asc,
            "%s_%s_A%d_%05d" % (a.seed_prefix, c, a.asc, i),
        )
        for i in range(a.start, a.start + a.n)
        for c in chars
    ]
    files = {
        k: open(os.path.join(a.out_dir, k + ".jsonl"), "a")
        for k in ("decisions", "runs", "decisions_abnormal", "runs_abnormal")
    }
    t0 = time.monotonic()
    ctx = mp.get_context("fork")
    pool = ctx.Pool(
        a.procs,
        initializer=init_worker,
        initargs=(a.ckpt, bool(a.greedy), a.explore_eps, a.reuse, a.timeout, a),
        maxtasksperchild=None,
    )
    pending = list(reversed(tasks))
    inflight, done_n = [], 0
    while pending or inflight:
        while (
            pending
            and len(inflight) < a.procs
            and not (a.max_secs and time.monotonic() - t0 > a.max_secs)
        ):
            inflight.append(pool.apply_async(play_task, (pending.pop(),)))
        if not inflight:
            break
        time.sleep(0.5)
        for r in [r for r in inflight if r.ready()]:
            inflight.remove(r)
            rr, recs = r.get()
            sfx = "_abnormal" if rr["abnormal"] else ""
            for rec in recs:
                files["decisions" + sfx].write(
                    json.dumps(rec, ensure_ascii=False) + "\n"
                )
            files["runs" + sfx].write(json.dumps(rr, ensure_ascii=False) + "\n")
            for f in files.values():
                f.flush()
            done_n += 1
            print(
                "RUN %d/%d %s %s %s floor=%s/%s %.0fs"
                % (
                    done_n,
                    len(tasks),
                    rr["run_id"],
                    rr["status"],
                    "WIN" if rr["victory"] else rr["end_kind"],
                    rr["end_act"],
                    rr["end_floor"],
                    rr["secs"],
                ),
                flush=True,
            )
    pool.close()  # workers exit normally; their finalizers close the engines
    pool.join()
    for f in files.values():
        f.close()
    print(
        "DONE %d runs %.0fs (not started: %d)"
        % (done_n, time.monotonic() - t0, len(pending)),
        flush=True,
    )


if __name__ == "__main__":
    main()
