# -*- coding: utf-8 -*-
"""M1 learner side for ppo_fast2 (--search_workers > 0): flags, shared memory, helper processes, the GPU server for
search policy rows, and the auxiliary imitation loss toward search targets.

Loss: on target rows whose gate fired (rollout: a candidate beat the policy argmax by > --search_gate standard errors;
csd: the majority action differs from the argmax with >= --search_votes votes), cross-entropy toward the target
action over the legal actions, weight --search_coef ramped linearly from 0 over --search_ramp_steps env steps (start =
env step at which the feature first ran, kept in the checkpoint as "search_start", so a resume continues the ramp).
Rows whose gate did not fire are not trained on (logged only): "not significantly better" is not evidence that the
argmax is best, and pulling toward the argmax would only sharpen the policy where PPO's entropy term keeps it open.
A row stops contributing once the policy gives its target probability >= --search_pmax (no push toward a one-hot on
rows that are replayed many times). Gated rows are few (a few per iteration), so they go into a FIFO replay buffer
of --search_buf rows; every PPO minibatch draws --search_batch rows from it (without replacement within the draw)
once it holds at least --search_min rows. The buffer is not checkpointed.
"""

import collections
import json

import numpy as np
import torch

from sts2ai.obs2 import G2, OBS_KEYS2, OBS_SPEC2
from sts2ai import search_train as ST


def add_args(ap):
    g = ap.add_argument_group("M1 search (training only; default off)")
    g.add_argument(
        "--search_workers",
        type=int,
        default=0,
        help="the first N workers are search workers (0: off)",
    )
    g.add_argument("--search_rooms", default="Elite,Boss")
    g.add_argument("--search_acts", default="1")
    g.add_argument("--search_asc", default="8-10")
    g.add_argument("--search_chars", default="Ironclad")
    g.add_argument(
        "--search_frac",
        type=float,
        default=1.0,
        help="probability of searching an eligible decision",
    )
    g.add_argument(
        "--search_backend",
        default="roll",
        help="roll | csd | per room, e.g. Boss:csd,Elite:roll",
    )
    g.add_argument("--search_k", type=int, default=3)
    g.add_argument("--search_K", type=int, default=8)
    g.add_argument(
        "--search_cap",
        type=int,
        default=6,
        help="rollout turns after the decision's round",
    )
    g.add_argument(
        "--search_gate",
        type=float,
        default=2.0,
        help="standard errors a candidate must beat the argmax by",
    )
    g.add_argument(
        "--search_par",
        type=int,
        default=4,
        help="concurrent simulation children per helper",
    )
    g.add_argument(
        "--search_csd_k", type=int, default=8, help="csd: determinizations per vote"
    )
    g.add_argument(
        "--search_csd_budget",
        type=int,
        default=3000,
        help="csd: solver budget per determinization (ms)",
    )
    g.add_argument(
        "--search_votes",
        type=int,
        default=5,
        help="csd: minimum votes of the majority action",
    )
    g.add_argument(
        "--search_slots",
        type=int,
        default=2,
        help="snapshots per search worker in flight (queued + running)",
    )
    g.add_argument(
        "--search_child_timeout",
        type=float,
        default=5.0,
        help="s before a silent child is killed (stuck)",
    )
    g.add_argument(
        "--search_max_secs",
        type=float,
        default=120.0,
        help="s wall cap of one rollout search",
    )
    g.add_argument("--search_coef", type=float, default=0.1)
    g.add_argument(
        "--search_ramp_steps",
        type=float,
        default=20e6,
        help="env steps over which the coef ramps 0 -> coef",
    )
    g.add_argument(
        "--search_pmax",
        type=float,
        default=0.9,
        help="rows with target probability >= this give no loss",
    )
    g.add_argument("--search_buf", type=int, default=4096)
    g.add_argument(
        "--search_batch", type=int, default=64, help="buffer rows per PPO minibatch"
    )
    g.add_argument(
        "--search_min",
        type=int,
        default=32,
        help="buffer rows needed before the loss is applied",
    )


def clean_stale_fifos():
    """FIFO directories of trainers that were killed (stop_run.sh / watchdog SIGKILL) before cleaning up."""
    import glob
    import os
    import shutil
    for d in glob.glob("/tmp/m1fifo_*"):
        try:
            os.kill(int(d.rsplit("_", 1)[1]), 0)
        except ProcessLookupError:
            shutil.rmtree(d, ignore_errors=True)
        except (ValueError, OSError):
            pass


def setup_shm(shm, cfg, shared):
    """Search request rows / results / snapshot slots, allocated before workers and helpers fork."""
    clean_stale_fifos()
    n = cfg.n_workers * cfg.rows
    shm.sreq = {k: shared((n,) + s, dt) for k, (s, dt) in OBS_SPEC2.items()}
    shm.sres = shared((n, cfg.ktop), np.int64)
    shm.ssent = shared((cfg.n_workers,), np.int64)  # jobs sent (written by the worker only)
    shm.sdone = shared((cfg.n_workers,), np.int64)  # jobs finished (written by the helper only)


class SearchServer:
    """Greedy top-k for helper rows: gathered into pinned staging rows, one CUDA graph per (rows, token bucket)."""

    def __init__(self, net, dev, shm, cfg, amp_ctx, buckets):
        self.net, self.dev, self.shm, self.cfg, self.amp_ctx, self.buckets = (
            net,
            dev,
            shm,
            cfg,
            amp_ctx,
            buckets,
        )
        n = cfg.n_workers * cfg.rows
        self.src = [shm.sreq[k] for k in OBS_KEYS2]
        self.rows = tuple(
            sorted({min(n, r) for r in (4, 8, 16, 32, 64, 128) if r <= max(n, 4)} | {n})
        )
        R = self.rows[-1]
        self.stage = [
            torch.zeros(
                (R,) + tuple(s), dtype=torch.from_numpy(np.zeros(0, dt)).dtype
            ).pin_memory()
            for k, (s, dt) in ((k, OBS_SPEC2[k]) for k in OBS_KEYS2)
        ]
        self.stage_np = [t.numpy() for t in self.stage]
        self.x = [t.to(dev) for t in self.stage]
        self.graphs, pool = {}, None
        # largest shapes first, one memory pool for all of them (as search_e2.BatchPolicy); capturing the 16-row
        # graphs with private pools after Server2's hung in testing
        for r in sorted(self.rows, reverse=True):
            for Lb in sorted(buckets, reverse=True):
                s = torch.cuda.Stream()
                s.wait_stream(torch.cuda.current_stream())
                with torch.cuda.stream(s), torch.no_grad():
                    for _ in range(3):
                        self._compute(Lb, r)
                torch.cuda.current_stream().wait_stream(s)
                g = torch.cuda.CUDAGraph()
                with torch.cuda.graph(g, pool=pool), torch.no_grad():
                    out = self._compute(Lb, r)
                pool = g.pool() if pool is None else pool
                self.graphs[(Lb, r)] = (g, out)
        self.n_serve = self.n_rows = 0
        self.secs = 0.0

    def _compute(self, Lb, R):
        tg, ti, tf, gl, at, asub, atar, am, ch = [t[:R] for t in self.x[:9]]
        rx = [t[:R] for t in self.x[9:]]  # obs_rules inputs (ra, re, rg) when on
        with self.amp_ctx():
            logits, _ = self.net(
                tg[:, :Lb], ti[:, :Lb], tf[:, :Lb], gl, at, asub, atar, am, ch, *rx
            )
        return torch.topk(logits.float(), self.cfg.ktop, dim=1).indices

    @torch.no_grad()
    def serve(self, reqs):
        """reqs: [(slot, conn, n rows)]; rows of slot s are shm.sreq[k][s*R : s*R + n]."""
        idx = np.concatenate(
            [np.arange(s * self.cfg.rows, s * self.cfg.rows + n) for s, _, n in reqs]
        )
        R_max = self.rows[-1]
        res = []
        for i in range(0, len(idx), R_max):
            part = idx[i : i + R_max]
            r = len(part)
            R = next(b for b in self.rows if b >= r)
            for dst, src in zip(self.stage_np, self.src):
                np.take(src, part, axis=0, out=dst[:r])
                if R > r:
                    dst[r:R] = 0
            n_tok = int((self.stage_np[0][:r] < G2).sum(1).max())
            Lb = next(b for b in self.buckets if b >= n_tok)
            for dst, src in zip(self.x, self.stage):
                dst[:R].copy_(src[:R], non_blocking=True)
            g, out = self.graphs[(Lb, R)]
            g.replay()
            res.append(out[:r].cpu().numpy())
        top = np.concatenate(res)
        self.shm.sres[idx] = top
        for _, c, _ in reqs:
            c.send_bytes(b".")
        self.n_serve += 1
        self.n_rows += len(idx)


class SearchRun:
    """Target rows -> replay buffer -> auxiliary CE inside ppo_update (one buffer batch per PPO minibatch)."""

    def __init__(self, a, ck, total, dev, log, it0, amp):
        self.a, self.dev, self.log, self.amp = a, dev, log, amp
        fresh = ck is None or ck.get("search_start") is None
        self.start = total if fresh else ck["search_start"]
        self.buf = collections.deque(maxlen=a.search_buf)
        self.rng = np.random.default_rng(12345)
        self.coef = 0.0
        self.pend = []
        self.it_rows, self.it_stats, self.it_aborts = [], collections.Counter(), []
        self.cum = collections.Counter()
        log.write(
            json.dumps(
                {
                    "kind": "search_info",
                    "iter": it0,
                    "steps": total,
                    "search_start": self.start,
                    "fresh": fresh,
                }
            )
            + "\n"
        )
        log.flush()

    def add(self, msgs):
        """Helper messages of one rollout: {"stats": {...}, "row": {...}?}."""
        for m in msgs:
            self.it_stats.update(m["stats"])
            if m.get("abort"):
                self.it_aborts.append(m["abort"])
            r = m.get("row")
            if r is not None:  # one helper message per job: its stats are this row's costs
                st = m["stats"]
                r["cpu"] = sum(st.get(k, 0.0) for k in ("cpu_children", "cpu_sidecar", "cpu_helper"))
                r["replay_s"], r["gpu_wait_s"] = st.get("replay_s", 0.0), st.get("gpu_wait_s", 0.0)
                self.it_rows.append(r)
                if r["gate"]:
                    self.buf.append(r)

    def at(self, total):
        a = self.a
        self.coef = a.search_coef * min(
            1.0, max(0.0, (total - self.start) / max(a.search_ramp_steps, 1.0))
        )
        return self

    def _batch(self, rows):
        x = [
            torch.from_numpy(np.stack([r["obs"][k] for r in rows])).to(self.dev)
            for k in OBS_KEYS2
        ]
        Lb = max(int((x[0] < G2).sum(1).max()), 1)
        x = [t[:, :Lb] if k in ("tg", "ti", "tf") else t for k, t in zip(OBS_KEYS2, x)]
        tgt = torch.tensor(
            [r["target"] for r in rows], dtype=torch.long, device=self.dev
        )
        return x, tgt, Lb

    def minibatch(self, net):
        """Forward/backward of one buffer batch; call once per PPO minibatch before the optimizer step."""
        a = self.a
        if len(self.buf) < a.search_min:
            return
        n = min(a.search_batch, len(self.buf))
        idx = self.rng.choice(len(self.buf), size=n, replace=False)
        x, tgt, Lb = self._batch([self.buf[i] for i in idx])
        with self.amp():
            logits, _ = net(*x, Lb=Lb)
        lp = torch.log_softmax(logits.float(), 1)
        lpt = lp.gather(1, tgt[:, None]).squeeze(1)
        act = (lpt.exp() < a.search_pmax).float()
        loss = -(lpt * act).sum() / n
        if self.coef > 0.0:
            (self.coef * loss).backward()
        with torch.no_grad():
            self.pend.append(
                torch.stack(
                    [
                        loss.detach(),
                        (logits.argmax(1) == tgt).float().mean(),
                        act.mean(),
                        lpt.exp().mean(),
                    ]
                )
            )

    def drop_last(self):
        if self.pend:
            self.pend.pop()

    def row(self, trans_normal, trans_search, n_normal_w, n_search_w):
        """Per-iteration log entry (and reset of the iteration accumulators)."""
        rows, s = self.it_rows, self.it_stats
        self.cum.update(s)
        vals = torch.stack(self.pend).mean(0).tolist() if self.pend else [float("nan")] * 4
        gated = [r for r in rows if r["gate"]]
        voted = [r for r in rows if r["backend"] == "csd" and r.get("votes") is not None]
        gains = [r["gain"] for r in gated if "gain" in r]

        def rnd(x, k=4):
            return None if x is None else round(float(x), k)

        out = {"coef": rnd(self.coef, 5), "searched": len(rows),
               "searched_roll": sum(r["backend"] == "roll" for r in rows),
               "searched_csd": sum(r["backend"] == "csd" for r in rows), "csd_voted": len(voted),
               "gated": len(gated), "gate_rate": rnd(len(gated) / max(len(rows), 1)),
               "gain_gated_mean": rnd(np.mean(gains)) if gains else None,
               "vote_share_mean": rnd(np.mean([r["votes"] / max(r["k_ok"] or 1, 1) for r in voted])) if voted else None,
               "target_is_argmax": rnd(np.mean([r["target"] == r["argmax"] for r in rows])) if rows else None,
               "row_wall_med": rnd(np.median([r["wall"] for r in rows]), 2) if rows else None,
               "buf": len(self.buf), "imit_loss": rnd(vals[0]), "imit_agree": rnd(vals[1]),
               "imit_active": rnd(vals[2]), "imit_p_target": rnd(vals[3]), "imit_batches": len(self.pend),
               "trans_normal_per_w": rnd(trans_normal / max(n_normal_w, 1), 1),
               "trans_search_per_w": rnd(trans_search / max(n_search_w, 1), 1),
               "searched_cum": self.cum["rows"], "gated_cum": self.cum["gated"], "stuck_cum": self.cum["stuck"]}
        for b in ("roll", "csd"):
            rb = [r for r in rows if r["backend"] == b]
            out["cpu_per_row_" + b] = rnd(np.mean([r["cpu"] for r in rb]), 2) if rb else None
            out["wall_per_row_" + b] = rnd(np.mean([r["wall"] for r in rb]), 2) if rb else None
            out["gated_" + b] = sum(bool(r["gate"]) for r in rb)
        for k in ("cpu_children", "cpu_sidecar", "cpu_helper", "wall", "replay_s", "gpu_wait_s"):
            out[k + ("" if k.endswith("_s") else "_s")] = rnd(s[k], 1)
        for k in ("jobs", "done", "aborted", "timeouts", "replay_mismatch", "replay_full", "replay_steps", "eng_fail",
                  "forks", "stuck", "sims", "sim_steps", "sim_err", "sim_fork_fail", "truncated", "csd_calls",
                  "csd_err", "csd_votes", "csd_plan_served", "unmappable"):
            out[k] = s[k]
        acts = collections.Counter("a%s_%s_%s" % (r.get("act"), r.get("room"), r["backend"]) for r in rows)
        out["by_act_room"] = dict(acts)
        out["gated_by_act_room"] = dict(collections.Counter(
            "a%s_%s" % (r.get("act"), r.get("room")) for r in rows if r["gate"]))
        out["abort_reasons"] = dict(collections.Counter(
            "a%s_%s_%s" % (x.get("act"), x.get("room"), x["why"]) for x in self.it_aborts))
        bosses = [r for r in rows if r.get("room") == "Boss" and r.get("enemies")]
        out["boss_fights"] = sorted({"a%s_f%s:%s" % (r.get("act"), r.get("floor"), "+".join(map(str, r["enemies"])))
                                     for r in bosses})
        out["replay_s_max"] = rnd(max((r.get("replay_s", 0.0) for r in rows), default=0.0), 2)
        self.pend, self.it_rows, self.it_stats, self.it_aborts = [], [], collections.Counter(), []
        return out

    def ckpt(self):
        return {"search_start": self.start}


def worker_stats(outs, n_search):
    """Sum of the search workers' hook counters of one rollout (ride along as small['srch'])."""
    tot = collections.Counter()
    for w, o in outs:
        if w < n_search and "srch" in o[0]:
            tot.update(o[0]["srch"])
    return {k: (round(v, 2) if isinstance(v, float) else v) for k, v in tot.items()}


__all__ = ["add_args", "setup_shm", "SearchServer", "SearchRun", "worker_stats", "ST"]
