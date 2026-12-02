# -*- coding: utf-8 -*-
"""PPO v2: obs2 (pile contents, double-hash ids) + model2 (Transformer encoder), batched GPU inference.

Rollout side is ppo_fast's (workers run ppo.Actor with encode swapped for obs2.encode2, inside this
process tree only; existing modules are not modified on disk). The learner loop follows ppo_fast.main
with: lr warmup (linear over --warmup updates, then constant), approx-KL early stop of the epoch loop
(--target_kl), extra per-iteration stats (approx_kl, clipfrac, explained variance, grad norm, lr).
Inference serves through CUDA graphs captured for several token-length buckets; the smallest bucket
holding every pending row's tokens is replayed (padded keys are masked, so outputs equal full length).
Engine: STS2_CLI_ROOT must point at sts2-cli-v2; STS2_V2_STATE=1 is set here for the engine processes.
"""

import argparse
import contextlib
import json
import multiprocessing as mp
import os
import random
import shutil
import threading
import time
from multiprocessing.connection import wait

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

import sts2ai.ppo as P
import sts2ai.roll_trace as RT
import sts2ai.ppo_fast as PF
from sts2ai import bc_aux, search_aux, stop_signal
from sts2ai.model import Net, load_compat, same_shapes
import sts2ai.obs2 as O2
from sts2ai.model2 import Net2, grow_blocks, load2, opt_state_add_rules, plain_shapes
from sts2ai.obs import F_TOK, L_MAX, N_GLOB, depth_of, encode
from sts2ai.obs2 import CHARS, G2, L_MAX2, OBS_KEYS2, OBS_SPEC2, encode2
from sts2ai.priv2 import PRIV_KEYS, PRIV_SPEC, Critic, encode_priv

os.environ["STS2_V2_STATE"] = (
    "1"  # engine children inherit it (env.Sts2Env copies os.environ)
)
P.encode = encode2  # used by Actor._step / Actor.rollout
P.Net = nn.Identity  # workers' CPU net is unused (policy runs in the learner)
PF.OBS_SPEC = OBS_SPEC2  # shared-memory shapes (PF.Shm)
OBS_KEYS = OBS_KEYS2
# kickstarting: v1 encoding of the same state / legal-action list (at, am are identical to v2's)
KICK_SPEC = {"k_tg": ((L_MAX,), np.int64), "k_ti": ((L_MAX,), np.int64), "k_tf": ((L_MAX, F_TOK), np.float32),
             "k_gl": ((N_GLOB,), np.float32), "k_asub": ((OBS_SPEC2["asub"][0][0],), np.int64),
             "k_atar": ((OBS_SPEC2["atar"][0][0],), np.int64)}
KICK_KEYS = list(KICK_SPEC)


def setup_extras(priv, kick):
    """Extra per-transition arrays for the privileged critic / kickstart teacher (set before workers fork).
    The policy encoding (encode2) is unchanged; extras ride along in shared memory only."""
    spec = {}
    if priv:
        spec.update(PRIV_SPEC)
        os.environ["STS2_PRIVILEGED"] = "1"
    if kick:
        spec.update(KICK_SPEC)

    def enc(state, acts, ascension=0):
        o = encode2(state, acts, ascension)
        if priv:
            if state.get("decision") == "combat_play" and "privileged" not in state:
                raise RuntimeError("--priv needs sts2-cli-v2p with STS2_PRIVILEGED=1")
            o.update(encode_priv(state))
        if kick:
            o1 = encode(state, acts, ascension)
            o.update({k: o1[k[2:]] for k in KICK_KEYS})
        return o

    keys = OBS_KEYS2 + list(spec)
    P.encode = enc
    P.OBS_KEYS = keys  # Actor.rollout buffers
    PF.OBS_KEYS = keys  # RemoteActor._policy request rows, worker_main rollout rows
    PF.OBS_SPEC = dict(OBS_SPEC2, **spec)
    return keys
BUCKETS = (32, 64, 96, L_MAX2) if L_MAX2 <= 128 else (32, 64, 96, 128, L_MAX2)
KICK_CHAR_ID = CHARS.index("ironclad") + 1  # the v1 teacher plays Ironclad only
DEBUG = os.environ.get("STS2_FAST_DEBUG") == "1"


def amp_ctx(amp):
    """bf16 autocast (weight-cast cache off: required inside CUDA graph capture), or nothing."""
    if amp == "bf16":
        return torch.autocast("cuda", dtype=torch.bfloat16, cache_enabled=False)
    return contextlib.nullcontext()


class Curriculum:
    """Ascension curriculum (training only). Shared weights, written by the learner and read by workers.

    Rule (per iteration, from the last --asc_window from-scratch training episodes of each level):
      top level gets --asc_top_frac of the episodes; the rest is split over lower levels with weight
      (level + 1) * (1 if win rate < --asc_win_ok else --asc_easy_w), plus a floor of --asc_floor of the rest
      per level so every level's statistics stay current. Levels with fewer than --asc_min_eps episodes
      count as unsolved (win 0).
    """

    def __init__(self, levels, top_frac, win_ok, easy_w, floor, window, min_eps, gate=None, a0=0.0):
        """gate: (win, min_steps, (s_work, s_low, s_top)) = promotion-gated mode (--asc_gate 1), else None.
        Gated rule: the working level is the lowest level whose win rate over the last `window` scratch episodes
        is below `win` (it only moves up, at most once per `min_steps` env steps, never down). Shares: s_work at the
        working level, s_low spread evenly over the levels below it (none: added to the working level), s_top at
        the top level. Initial placement (no gate state in the checkpoint): start at the lowest level and promote
        as soon as a full window meets the bar, without min_steps, until the first level whose full window fails."""
        self.levels = list(levels)
        self.top_frac, self.win_ok, self.easy_w, self.floor = top_frac, win_ok, easy_w, floor
        self.window, self.min_eps = window, min_eps
        self.cdf = torch.zeros(len(self.levels), dtype=torch.float64).share_memory_().numpy()
        self.hist = {lv: [] for lv in self.levels}
        self.gate, self.work, self.since, self.placing, self.total = gate, self.levels[0], 0, True, 0
        self.a0 = a0  # gated mode: share kept at the lowest level, the shares split the rest (paper code: 0.25 at A0)
        self.final = False  # --final_at_steps reached: every episode at the top level
        self.update([])

    def gate_state(self):
        return {"work": self.work, "since": self.since, "placing": self.placing,
                "hist": {lv: [[int(bool(e.get("victory"))), int(e.get("act", 1))] for e in h] for lv, h in self.hist.items()}}

    def load_gate_state(self, s, total):
        self.work, self.since, self.placing = s["work"], s["since"], s["placing"]
        for lv, h in s["hist"].items():
            if lv in self.hist:
                self.hist[lv] = [{"victory": bool(v), "act": a} for v, a in h][-self.window:]
        self.update([], total)

    def _gate_weights(self):
        g_win, g_steps, (s_work, s_low, s_top) = self.gate
        top = self.levels[-1]

        def full_win(lv):
            h = self.hist[lv]
            return sum(1 for e in h if e.get("victory")) / len(h) if len(h) >= self.window else None

        while self.work != top and (full_win(self.work) or 0.0) >= g_win and (
                self.placing or self.total - self.since >= g_steps):
            self.work = self.levels[self.levels.index(self.work) + 1]
            self.since = self.total
        if self.placing and (self.work == top or (full_win(self.work) is not None and full_win(self.work) < g_win)):
            self.placing = False  # initial placement done
        k = self.levels.index(self.work)
        w = np.zeros(len(self.levels))
        w[k] += s_work
        if k > 0:
            w[:k] += s_low / k
        else:
            w[k] += s_low
        w[-1] += s_top
        if self.a0 > 0:
            w = w * (1.0 - self.a0) / w.sum()
            w[0] += self.a0
        return w

    def update(self, eps, total=None):
        for e in eps:
            if not e.get("restart") and e.get("asc") in self.hist:
                h = self.hist[e["asc"]]
                h.append(e)
                del h[: max(len(h) - self.window, 0)]
        if total is not None:
            self.total = total
        top = self.levels[-1]
        low = self.levels[:-1]
        w = np.zeros(len(self.levels))
        if self.final:
            if self.gate is not None:
                self._gate_weights()  # promotion bookkeeping continues (logged), sampling is top only
            w[-1] = 1.0
        elif self.gate is not None:
            w = self._gate_weights()
        elif low:
            raw = np.array([(lv + 1) * (1.0 if self.win(lv) < self.win_ok else self.easy_w) for lv in low])
            raw = raw / raw.sum()
            raw = (1 - self.floor * len(low)) * raw + self.floor
            w[:-1] = (1 - self.top_frac) * raw
            w[-1] = self.top_frac
        else:
            w[-1] = 1.0
        self.weights = dict(zip(self.levels, np.round(w, 4).tolist()))
        self.cdf[:] = np.cumsum(w / w.sum())
        assert top == self.levels[-1]

    def win(self, lv):
        h = self.hist[lv]
        return sum(1 for e in h if e.get("victory")) / len(h) if len(h) >= self.min_eps else 0.0

    def stats(self):
        out = {}
        for lv, h in self.hist.items():
            n = max(len(h), 1)
            out[lv] = {"n": len(h), "to_act2": round(sum(e.get("act", 1) >= 2 for e in h) / n, 3),
                       "to_act3": round(sum(e.get("act", 1) >= 3 for e in h) / n, 3),
                       "win": round(sum(bool(e.get("victory")) for e in h) / n, 3), "w": self.weights[lv]}
        return out


class SharedLevels:
    """Sequence view of the shared curriculum CDF for ppo.Actor's rng.choice(self.asc_levels)."""

    N = 10000

    def __init__(self, levels, cdf):
        self.levels, self.cdf = levels, cdf

    def __len__(self):
        return self.N

    def __getitem__(self, i):
        k = int(np.searchsorted(self.cdf, (i + 0.5) / self.N))
        return self.levels[min(k, len(self.levels) - 1)]


class RemoteActor2(PF.RemoteActor):
    """ppo_fast's RemoteActor; episode infos also carry the episode's ascension and character.

    Character sampling (when configured): each new training episode draws a character from the shared
    character weights and an ascension from that character's curriculum. The character of every scratch
    seed is remembered, so a replay restart (ppo.Restarts re-sends the stored seed + actions) restarts the
    engine with the same character; the stored run already carries its ascension.
    """

    chars = None
    aux = False  # --aux_coef: rollouts also build the auxiliary-head targets (AuxTrack)
    aux_v = (0.0, 0.0)  # aux predictions (P(win), floors left) of the last policy call

    def _policy(self, obs, greedy):
        r = super()._policy(obs, greedy)
        if self.aux:
            self.aux_v = tuple(float(x) for x in self.shm.res_aux[self.wid])
        return r

    def setup_chars(self, names, char_cdf, levels, cdfs):
        self.chars, self.char_cdf, self.char_levels, self.char_lcdf = names, char_cdf, levels, cdfs
        self.char_rng = random.Random(5000 + self.wid)
        self.seed_char, self.next_char, self.eval_char = {}, names[0], names[0]
        self.asc_levels = SharedLevels(levels[0], cdfs[0])
        if self.rs is not None:  # per-character restart attempt / mismatch counters (ride along in rs_stats)
            orig = self.rs.maybe_restart

            def counted(actor):
                a0, m0 = self.rs.st["attempt"], self.rs.st["mismatch"]
                r = orig(actor)
                if self.rs.st["attempt"] > a0:
                    self.rs.st["attempt_" + actor.env.character] += 1
                if self.rs.st["mismatch"] > m0:
                    self.rs.st["mismatch_" + actor.env.character] += 1
                return r

            self.rs.maybe_restart = counted

    def _new_train_episode(self):
        if self.chars is not None:
            k = min(int(np.searchsorted(self.char_cdf, self.char_rng.random())), len(self.chars) - 1)
            self.next_char = self.chars[k]
            self.asc_levels = SharedLevels(self.char_levels[k], self.char_lcdf[k])
        super()._new_train_episode()

    def _start(self, seed):
        if self.chars is not None:
            if seed.startswith("eval_"):
                self.env.character = self.eval_char
            else:
                if seed not in self.seed_char and len(self.seed_char) > 20000:
                    for old in list(self.seed_char)[:10000]:
                        del self.seed_char[old]
                self.env.character = self.seed_char.setdefault(seed, self.next_char)
        super()._start(seed)

    def _step(self, greedy):
        rec, r, done, info = super()._step(greedy)
        if done and info is not None:
            info["asc"] = self.asc
            info["char"] = self.env.character
        return rec, r, done, info

    flex = None  # --roll_total: shared stop flag (int64 array [1]) set by the learner; None = fixed T per worker

    def rollout(self, T):
        """ppo.Actor.rollout; with --roll_total the length is variable: the worker stops at its next decision once
        the learner has raised the stop flag (batch total reached), keeping at least one transition, and an
        episode that ends after the flag is not followed by a new one inside this rollout (its start / replay
        restart happens at the beginning of the next). GAE and the bootstrap value are computed as before."""
        if self.flex is None:
            return super().rollout(T)
        stop = self.flex
        buf = {k: [] for k in P.OBS_KEYS}
        acts, logps, vals, rews, dones, eps = [], [], [], [], [], []
        n_rs = 0
        ax = AuxTrack() if self.aux else None
        if self.state is None:
            self._new_train_episode()
        while len(acts) < T and not (acts and stop[0]):
            st, attach = self.state, bool(dones) and not dones[-1]
            rec, r, done, info = self._step(False)
            if ax is not None:
                if rec is not None:
                    ax.row(st, self.aux_v)
                ax.step(st, self.state, done, info, rec is not None or attach)
            if rec is not None:
                obs, a_idx, logp, v = rec
                for k in P.OBS_KEYS:
                    buf[k].append(obs[k])
                acts.append(a_idx)
                logps.append(logp)
                vals.append(v)
                rews.append(r)
                dones.append(done)
                if self.rs is not None and self.rs.ep is not None:
                    n_rs += 1
            elif dones and not dones[-1]:
                rews[-1] += r
                if done:
                    dones[-1] = True
            if done:
                self._end_episode(info, eps)
                if acts and stop[0]:
                    break
                self._new_train_episode()
        while not dones[-1]:  # forced moves after the last decision (as ppo.Actor.rollout)
            la = [a for a in P.legal_actions(self.state, self.rng) if a not in self.banned]
            if len(la) != 1:
                break
            st = self.state
            rec, r, done, info = self._step(False)
            if rec is not None:
                break
            if ax is not None:
                ax.step(st, self.state, done, info, True)
            rews[-1] += r
            if done:
                dones[-1] = True
                self._end_episode(info, eps)
        last_v = 0.0
        if not dones[-1]:
            st = self.state
            la = [a for a in P.legal_actions(st, self.rng) if a not in self.banned] or [{"action": "proceed"}]
            last_v = self._policy(P.encode(st, la, self.asc), True)[2]
        n = len(acts)
        adv = np.zeros(n, dtype=np.float32)
        g, nv = 0.0, last_v
        for t in range(n - 1, -1, -1):
            nd = 0.0 if dones[t] else 1.0
            delta = rews[t] + P.GAMMA * nv * nd - vals[t]
            g = delta + P.GAMMA * P.LAM * nd * g
            adv[t] = g
            nv = vals[t]
        out = {k: np.stack(buf[k]) for k in P.OBS_KEYS}
        out["act"] = np.array(acts, dtype=np.int64)
        out["logp"] = np.array(logps, dtype=np.float32)
        out["adv"] = adv
        out["ret"] = adv + np.array(vals, dtype=np.float32)
        if ax is not None:
            out.update(ax.targets(dones, self.aux_v if not dones[-1] else (0.0, 0.0)))
        if self.rs is not None:
            eps.append(self.rs.pop_stats(n, n_rs))
        return out, eps

    def _end_episode(self, info, eps):
        """Episode bookkeeping of ppo.Actor.rollout; the next episode starts lazily (state None)."""
        info["steps"] = self.ep_steps
        info["act"] = P._act_of(self.state) if self.state else 1
        if self.rs is not None:
            self.rs.end_episode(self, info)
        eps.append(info)
        self.state = None


AUX_T = ("t_win", "t_flr", "t_hp")  # auxiliary-head targets riding along with act / logp / adv / ret
AUX_KEYS = ("aux_win", "aux_flr", "aux_hp")  # their losses (log rows)
AUX_LAM = 0.95  # TD(lambda) for the P(win) / floors-left targets (gamma 1), as in the paper's code
FLOOR_SCALE = 50.0  # floors-left target unit


class AuxTrack:
    """Auxiliary targets of one rollout (--aux_coef), recorded next to rews / dones in RemoteActor2.rollout.
    Per recorded row: win indicator and floor gain of its step (forced moves after it are credited to it, as
    rewards are), the heads' predictions at its state (bootstrap values), and for combat_play rows the HP
    fraction at the end of that combat (first later state that is neither combat_play nor card_select; death 0;
    NaN = unknown: the rollout or episode ended otherwise)."""

    def __init__(self):
        self.win, self.flr, self.vw, self.vf, self.hp, self.pend = [], [], [], [], [], []

    def row(self, st, v):
        self.win.append(0.0)
        self.flr.append(0.0)
        self.vw.append(v[0])
        self.vf.append(v[1])
        self.hp.append(np.nan)
        if st.get("decision") == "combat_play":
            self.pend.append(len(self.hp) - 1)

    def step(self, st, nxt, done, info, attach):
        if attach and self.flr:
            self.flr[-1] += max(depth_of(nxt) - depth_of(st), 0) / FLOOR_SCALE
            if done and info is not None and info.get("victory"):
                self.win[-1] = 1.0
        if done:
            ok = info is not None and info.get("status") == "ok"
            self._close((P._hp_frac(nxt) if info.get("victory") else 0.0) if ok else np.nan)
        elif nxt.get("decision") not in ("combat_play", "card_select"):
            self._close(P._hp_frac(nxt))

    def _close(self, hp):
        for i in self.pend:
            self.hp[i] = hp
        self.pend = []

    def targets(self, dones, last):
        n = len(self.win)
        tw, tf = np.zeros(n, dtype=np.float32), np.zeros(n, dtype=np.float32)
        gw = gf = 0.0
        nw, nf = last
        for t in range(n - 1, -1, -1):
            nd = 0.0 if dones[t] else 1.0
            gw = self.win[t] + nw * nd - self.vw[t] + AUX_LAM * nd * gw
            gf = self.flr[t] + nf * nd - self.vf[t] + AUX_LAM * nd * gf
            tw[t], tf[t] = gw + self.vw[t], gf + self.vf[t]
            nw, nf = self.vw[t], self.vf[t]
        return {"t_win": np.clip(tw, 0.0, 1.0), "t_flr": tf, "t_hp": np.array(self.hp, dtype=np.float32)}


class AuxHeads(nn.Module):
    """--aux_coef: P(run won) logit, floors left until the run ends (/FLOOR_SCALE), HP fraction at the end of the
    current combat, from the policy trunk features. A separate module with its own optimizer: the policy net's
    state dict and Adam state keep their layout, so old checkpoints load with the flag on (heads start at zero
    output) and a checkpoint with heads loads with the flag off (heads ignored). Logits / value never depend on it."""

    def __init__(self, hdim):
        super().__init__()
        self.f = nn.Sequential(nn.Linear(hdim, 128), nn.ReLU(), nn.Linear(128, 3))
        nn.init.zeros_(self.f[2].weight)
        nn.init.zeros_(self.f[2].bias)

    def forward(self, h):
        return self.f(h)


class VTrunk(nn.Module):
    """--vtrunk: value from its own MLP on the encoder summary z (the paper's value trunk on the shared encoder)
    instead of the linear head on the policy trunk. Separate module + optimizer (ckpt "vtrunk", "vtrunk_opt"), so
    the policy net and its optimizer state keep their layout."""

    def __init__(self, zdim):
        super().__init__()
        self.f = nn.Sequential(nn.Linear(zdim, 256), nn.GELU(), nn.Linear(256, 1))

    def forward(self, z):
        return self.f(z).squeeze(-1)


class Ema:
    """--ema: Polyak average of the policy weights, updated after every optimizer step; evaluation swaps it in."""

    def __init__(self, net, decay, sd=None):
        self.decay = decay
        self.names = [k for k, _ in net.named_parameters()]
        self.live = [p for _, p in net.named_parameters()]
        sd = sd or {}
        self.w = [sd[k].to(p.device).float().clone() if k in sd else p.detach().clone()
                  for k, p in zip(self.names, self.live)]

    @torch.no_grad()
    def update(self):
        torch._foreach_mul_(self.w, self.decay)
        torch._foreach_add_(self.w, [p.detach() for p in self.live], alpha=1.0 - self.decay)

    @torch.no_grad()
    def swap(self):
        for p, e in zip(self.live, self.w):
            t = p.detach().clone()
            p.copy_(e)
            e.copy_(t)

    def state(self):
        return {k: e.detach().cpu().clone() for k, e in zip(self.names, self.w)}


def worker_main2(wid, conn, iconn, shm, act_cap, reuse, asc_levels, eval_asc, chars=None, srch=None):
    """PF.worker_main with RemoteActor2, character / curriculum sampling and per-call eval ascension + character.
    srch = (search Cfg, job pipe to the helper): this worker is a search worker (search_train.SearchActor)."""
    torch.set_num_threads(1)
    os.nice(19)
    if srch is None:
        actor = RemoteActor2(wid, act_cap, reuse, asc_levels, eval_asc, shm, iconn)
    else:
        actor = search_aux.ST.search_actor_class(RemoteActor2)(wid, act_cap, reuse, asc_levels, eval_asc, shm, iconn)
        actor.setup_search(srch[0], wid, shm, srch[1])
    if chars is not None:
        actor.setup_chars(*chars)
    actor.flex = getattr(shm, "stop", None)
    actor.aux = getattr(shm, "res_aux", None) is not None
    if getattr(shm, "eng_timeout", 0):
        actor.env.timeout = shm.eng_timeout
    if RT.ON:
        RT.install(actor)
    while True:
        msg = conn.recv()
        if msg[0] == "stop":
            if srch is not None:
                actor.stop_search()
            actor.env.close()
            return
        try:
            if msg[0] == "rollout":
                out, eps = actor.rollout(msg[1])
                n = len(out["act"])
                for k in PF.OBS_KEYS:
                    shm.roll[k][wid, :n] = out[k]
                small = {k: out[k] for k in ("act", "logp", "adv", "ret") + AUX_T if k in out}
                if srch is not None:
                    small["srch"] = actor.pop_search_stats()
                if RT.ON:
                    small["trace"] = RT.pop(actor)
                conn.send(("ok", (small, eps)))
            elif isinstance(msg[1], tuple) and msg[1][0] == "multi":  # --eval_merge: several eval sets in one call
                res = []
                for seeds, asc, ch in msg[1][1]:
                    actor.eval_asc = asc
                    if ch is not None:
                        actor.eval_char = ch
                    res.append(actor.evaluate(seeds))
                conn.send(("ok", res))
            else:
                seeds, asc, ch = msg[1] if isinstance(msg[1], tuple) else (msg[1], eval_asc, None)
                actor.eval_asc = asc
                if ch is not None:
                    actor.eval_char = ch
                conn.send(("ok", actor.evaluate(seeds)))
        except Exception as e:
            actor.env.close()
            actor.state = None
            conn.send(("err", repr(e)[:300]))


class Server2:
    """Batched inference for all worker rows, one CUDA graph per token-length bucket."""

    def __init__(self, net, dev, shm, amp="", critic=None, compact=0, auxm=None, vtm=None, blocking=0):
        """blocking=1 (--serve_blocking): wait for the forward by sleep-polling a CUDA event (STS2_SERVE_POLL_US, default
        100 us) instead of the spin-wait inside .cpu(); same bytes come back (async copy into a pinned buffer, then the wait).
        compact=1: forward only the requesting rows, gathered into the smallest of a few fixed row counts
        (procs/8, /4, /2, all), at the token bucket of those rows only. Rows are computed independently, so a
        row's result does not depend on the other rows; it may differ from the full-batch forward in the last
        bits (different kernel shapes), like the bucket choice already does."""
        self.amp, self.critic, self.compact, self.auxm, self.vtm = amp, critic, compact, auxm, vtm
        self.blocking, self.pin = blocking, {}
        self.ev = torch.cuda.Event() if blocking else None
        self.net, self.dev, self.shm = net, dev, shm
        self.keys = OBS_KEYS + (PRIV_KEYS if critic is not None else [])
        self.host = [torch.from_numpy(shm.req[k]) for k in self.keys]
        self.host_tg = shm.req["tg"]
        for t in self.host:  # pin the shared request rows in place for fast async H2D
            r = torch.cuda.cudart().cudaHostRegister(
                t.data_ptr(), t.numel() * t.element_size(), 0
            )
            if int(r) != 0:
                print(
                    "WARN cudaHostRegister failed (%r); using pageable copies" % (r,),
                    flush=True,
                )
                break
        self.x = [t.to(dev) for t in self.host]
        P = self.host[0].shape[0]
        self.rows = tuple(sorted({max(1, P >> k) for k in (3, 2, 1, 0)})) if compact else (P,)
        if compact:  # pinned staging rows for the gathered requests
            self.req_np = [shm.req[k] for k in self.keys]
            self.stage = [torch.zeros_like(t).pin_memory() for t in self.host]  # spare rows: valid zeros
            self.stage_np = [t.numpy() for t in self.stage]
        self.graphs = {}
        for R in self.rows:
            for Lb in BUCKETS:
                s = torch.cuda.Stream()
                s.wait_stream(torch.cuda.current_stream())
                with torch.cuda.stream(s), torch.no_grad():
                    for _ in range(3):
                        self._compute(Lb, R)
                torch.cuda.current_stream().wait_stream(s)
                g = torch.cuda.CUDAGraph()
                with torch.cuda.graph(g), torch.no_grad():
                    out = self._compute(Lb, R)
                self.graphs[(Lb, R) if compact else Lb] = (g, out)
        self.hist = {Lb: 0 for Lb in BUCKETS}

    def _compute(self, Lb, R=None):
        nb = len(OBS_KEYS)  # 9 policy inputs, + obs_rules inputs (ra, re, rg) when on; critic extras after
        tg, ti, tf, gl, at, asub, atar, am, ch = [t[:R] for t in self.x[:9]]
        rx = [t[:R] for t in self.x[9:nb]]
        with amp_ctx(self.amp):
            if self.auxm is None and self.vtm is None:
                logits, v = self.net(tg[:, :Lb], ti[:, :Lb], tf[:, :Lb], gl, at, asub, atar, am, ch, *rx)
            elif self.vtm is None:
                logits, v, h = self.net(tg[:, :Lb], ti[:, :Lb], tf[:, :Lb], gl, at, asub, atar, am, ch, *rx, aux=True)
                ao = self.auxm(h).float()
            else:
                logits, v, h, z = self.net(tg[:, :Lb], ti[:, :Lb], tf[:, :Lb], gl, at, asub, atar, am, ch, *rx, aux=2)
                v = self.vtm(z)
                if self.auxm is not None:
                    ao = self.auxm(h).float()
        if self.critic is not None:
            with amp_ctx(self.amp):
                v = self.critic(tg[:, :Lb], ti[:, :Lb], tf[:, :Lb], gl, *[t[:R] for t in self.x[nb:]])
        logits, v = logits.float(), v.float()
        lsm = torch.log_softmax(logits, dim=1)
        u = torch.rand_like(logits)
        a_s = torch.argmax(logits - torch.log(-torch.log(u)), dim=1)
        lp = lsm.gather(1, a_s.unsqueeze(1)).squeeze(1)
        a_g = torch.argmax(logits, dim=1)
        if self.auxm is not None:  # rows 4, 5: P(win), floors left (bootstrap values of the aux targets)
            return torch.stack([a_s.float(), lp, a_g.float(), v, torch.sigmoid(ao[:, 0]), ao[:, 1]])
        return torch.stack([a_s.float(), lp, a_g.float(), v])

    def _fetch(self, key, out_t):
        """Graph output on the host. Default: .cpu() (spin-waits); --serve_blocking: pinned copy + blocking event."""
        if not self.blocking:
            return out_t.cpu().numpy()
        h = self.pin.get(key)
        if h is None:
            h = self.pin[key] = torch.empty(out_t.shape, dtype=out_t.dtype).pin_memory()
        h.copy_(out_t, non_blocking=True)
        self.ev.record()
        while not self.ev.query():  # sleep-poll: a blocking-sync event still spins under some virtualized GPU drivers
            time.sleep(SERVE_POLL_S)
        return h.numpy()

    @torch.no_grad()
    def serve_compact(self, reqs):
        ws = np.array([w for w, _, _ in reqs])
        r = len(ws)
        R = next(b for b in self.rows if b >= r)
        for dst, src in zip(self.stage_np, self.req_np):
            np.take(src, ws, axis=0, out=dst[:r])
        n = int((self.stage_np[0][:r] < G2).sum(1).max())  # keys[0] is "tg"
        Lb = next(b for b in BUCKETS if b >= n)
        self.hist[Lb] += 1
        for dst, src in zip(self.x, self.stage):
            dst[:R].copy_(src[:R], non_blocking=True)
        g, out_t = self.graphs[(Lb, R)]
        g.replay()
        out = self._fetch((Lb, R), out_t)
        sh = self.shm
        for i, (w, c, greedy) in enumerate(reqs):
            if greedy:
                sh.res_a[w] = int(out[2, i])
                sh.res_lp[w] = 0.0
            else:
                sh.res_a[w] = int(out[0, i])
                sh.res_lp[w] = out[1, i]
            sh.res_v[w] = out[3, i]
            if self.auxm is not None:
                sh.res_aux[w] = out[4:6, i]
            c.send_bytes(b".")

    @torch.no_grad()
    def serve(self, reqs):
        if self.compact:
            return self.serve_compact(reqs)
        n = int((self.host_tg < G2).sum(1).max())
        Lb = next(b for b in BUCKETS if b >= n)
        self.hist[Lb] += 1
        for dst, src in zip(self.x, self.host):
            dst.copy_(src, non_blocking=True)
        g, out_t = self.graphs[Lb]
        g.replay()
        out = self._fetch(Lb, out_t)
        sh = self.shm
        for w, c, greedy in reqs:
            if greedy:
                sh.res_a[w] = int(out[2, w])
                sh.res_lp[w] = 0.0
            else:
                sh.res_a[w] = int(out[0, w])
                sh.res_lp[w] = out[1, w]
            sh.res_v[w] = out[3, w]
            if self.auxm is not None:
                sh.res_aux[w] = out[4:6, w]
            c.send_bytes(b".")


STAGE_CHECK = os.environ.get("STS2_STAGE_CHECK") == "1"
SERVE_POLL_S = float(os.environ.get("STS2_SERVE_POLL_US") or 100) * 1e-6


class Overlap:
    """--overlap 1: the next rollout is collected (in a thread, on its own CUDA stream) while the update of the previous
    one runs. Inference uses a separate SERVING copy of the policy / critic / aux / value-trunk modules, refreshed from the
    trained ones only between rollouts (sync), so every rollout is generated by one fixed set of weights and its stored
    log-probabilities and values are those of the weights that generated it. Rollout k+1 is generated by the weights
    before update k: the data of each update is one update old (policy lag 1)."""

    def __init__(self, pairs):
        self.dst, self.src = [d for d, _ in pairs], [s for _, s in pairs]
        self.stream = torch.cuda.Stream()
        self.th, self.res, self.secs = None, None, 0.0

    @torch.no_grad()
    def sync(self):
        assert self.th is None, "weights may change only between rollouts"
        for d, s in zip(self.dst, self.src):
            d.copy_(s)

    def busy(self):
        return self.th is not None

    def start(self, fn):
        self.stream.wait_stream(torch.cuda.current_stream())  # the serving weights copied by sync() first

        def run():
            t0 = time.time()
            try:
                with torch.cuda.stream(self.stream):
                    self.res = ("ok", fn())
            except BaseException as e:  # re-raised in the main thread by join()
                self.res = ("err", e)
            self.secs = time.time() - t0

        self.th = threading.Thread(target=run, daemon=True)
        self.th.start()

    def join(self):
        self.th.join()
        self.th = None
        torch.cuda.current_stream().wait_stream(self.stream)
        st, v = self.res
        self.res = None
        if st == "err":
            raise v
        return v


def serving_pairs(mods):
    """(serving tensor, trained tensor) for every parameter and buffer of the given (serving, trained) module pairs."""
    out = []
    for ms, m in mods:
        if m is not None:
            out += list(zip([t.data for t in ms.parameters()], [t.data for t in m.parameters()]))
            out += list(zip(list(ms.buffers()), list(m.buffers())))
    return out


class RollStage:
    """--stage_gpu: the shared rollout rows (shm.roll, page-locked in place) are copied to a GPU mirror on a side stream
    while the other workers are still finishing; batch() gathers the filled rows in worker order on the GPU. Same values
    and dtypes as torch.cat of the host slices (pure copies). GPU memory: one full shm.roll mirror."""

    def __init__(self, shm, keys, dev):
        self.keys, self.dev, self.shm = keys, dev, shm
        self.host = {k: torch.from_numpy(shm.roll[k]) for k in keys}
        for t in self.host.values():
            r = torch.cuda.cudart().cudaHostRegister(t.data_ptr(), t.numel() * t.element_size(), 0)
            if int(r) != 0:
                print("WARN stage_gpu: cudaHostRegister failed (%r); copies are synchronous" % (r,), flush=True)
                break
        self.gpu = {k: torch.empty_like(t, device=dev) for k, t in self.host.items()}
        self.cap = next(iter(self.host.values())).shape[1]
        self.stream = torch.cuda.Stream()

    def copy(self, w, val):
        n = len(val[0]["act"])
        with torch.cuda.stream(self.stream):
            for k in self.keys:
                self.gpu[k][w, :n].copy_(self.host[k][w, :n], non_blocking=True)

    def batch(self, wn):
        torch.cuda.current_stream().wait_stream(self.stream)
        idx = torch.cat([torch.arange(n) + w * self.cap for w, n in wn]).to(self.dev)
        out = {k: g.flatten(0, 1).index_select(0, idx) for k, g in self.gpu.items()}
        self.stream.synchronize()  # host rows may be rewritten by the next rollout only after the copies are done
        return out


ACC_KEYS = ("pl", "vl", "ent", "approx_kl", "clipfrac", "kick_kl", "kick_rows", "kick_off_rows_kl")


def epoch_plan(perm, lens, a, sort):
    """Minibatches of one epoch: [(rows m, [(chunk row indices, Lb), ...]), ...]. Lb = max(1, longest row of
    the chunk), fetched in one host sync per epoch. sort: order each minibatch's rows by token count first,
    so a chunk is padded only to the length of similar rows (same minibatch, same gradient up to rounding)."""
    mbs, maxes = [], []
    for i in range(0, perm.shape[0], a.mb):
        ix = perm[i : i + a.mb]
        if sort:
            ix = ix[torch.argsort(lens[ix], stable=True)]
        cs = [ix[c : c + a.chunk] for c in range(0, ix.shape[0], a.chunk)]
        maxes += [lens[cx].max() for cx in cs]
        mbs.append((ix.shape[0], cs))
    it = iter(torch.stack(maxes).clamp(min=1).tolist())
    return [(m, [(cx, next(it)) for cx in cs]) for m, cs in mbs]


@torch.no_grad()
def kl_ref_logp(net, data, a, lens, keys=None):
    """--kl_ref pre: log-probabilities of the stored actions under the current (pre-update) policy, computed before the
    first minibatch on the update forward path (--amp_update autocast, rows sorted by token count, chunks of --chunk rows
    cut at their longest row). Eager module (the uncompiled one behind a --compile_update wrapper: no extra compiled
    graph for no-grad mode). GPU memory: one chunk's no-grad activations plus one float per row."""
    m = getattr(net, "_orig_mod", net)
    keys = OBS_KEYS if keys is None else keys
    n = data["act"].shape[0]
    out = torch.empty(n, device=data["act"].device)
    order = torch.argsort(lens, stable=True)
    cs = [order[c : c + a.chunk] for c in range(0, n, a.chunk)]
    if not cs:
        return out
    for cx, Lb in zip(cs, torch.stack([lens[cx].max() for cx in cs]).clamp(min=1).tolist()):
        x = [data[k][cx, :Lb] if k in ("tg", "ti", "tf") else data[k][cx] for k in keys]
        with amp_ctx(a.amp_update or a.amp):
            logits = m(*x, Lb=Lb)[0]
        out[cx] = torch.log_softmax(logits.float(), 1).gather(1, data["act"][cx].unsqueeze(1)).squeeze(1)
    return out


def ppo_update(net, critic, teacher, opt, params, data, adv, ret, a, upd, kick, kick_asc, dev, bc=None, pol_w=1.0,
               srch=None, aux=None, ema=None, vf_only=False, lr_mult=1.0, upd0=0, vt=None):
    """PPO epochs over one rollout batch. Returns (summed stats, optimizer steps, kl-stopped, updates).
    aux = (AuxHeads, its optimizer) for --aux_coef; ema = Ema for --ema (updated after each optimizer step).
    net may be a torch.compile wrapper of the policy (--compile_update); parameters are shared.
    Host syncs: one per epoch (chunk lengths) and one per minibatch (approx-KL early stop); per-chunk
    statistics stay on the GPU until then and are summed on the host in the same order as before.
    vf_only (--vf_warm): value re-fit with the policy frozen - the loss holds only the value (and auxiliary) terms
    on detached trunk features, so no policy parameter gets a gradient and the optimizer skips them (no moment
    drift, no weight decay). lr = a.lr * lr_mult * warmup over the updates since upd0."""
    st = {"pl": 0.0, "vl": 0.0, "ent": 0.0, "approx_kl": 0.0, "clipfrac": 0.0, "grad_norm": 0.0, "kick_kl": 0.0,
          "kick_rows": 0.0, "kick_off_rows_kl": 0.0}
    acc_keys = ACC_KEYS
    if aux is not None:
        acc_keys = ACC_KEYS + AUX_KEYS
        st.update(dict.fromkeys(AUX_KEYS, 0.0))
    split_ent = a.ent_noncombat is not None and a.ent_noncombat != a.ent
    gns = []
    nb, stopped = 0, False
    n = data["act"].shape[0]
    lens = (data["tg"] < G2).sum(1)
    sort = bool(a.sort_chunks) and kick == 0.0  # kick KL is normalised per chunk: keep random chunks there
    lp_ref = None
    if getattr(a, "kl_ref", "behav") == "pre" and pol_w > 0.0 and not vf_only:
        # --kl_ref pre: the early stop measures this update's own movement (vs the policy before it), not the movement
        # since the generating policy (with --overlap that includes the previous update); ratio / clipping unchanged
        torch.cuda.synchronize()
        t0 = time.time()
        lp_ref = kl_ref_logp(net, data, a, lens)
        torch.cuda.synchronize()
        st["t_klref"] = time.time() - t0
        acc_keys = acc_keys + ("kl_behav",)
        st["kl_behav"] = 0.0
    for ep in range(a.epochs):
        perm = torch.randperm(n, device=dev)
        for m, chunks in epoch_plan(perm, lens, a, sort):
            opt.zero_grad()
            if aux is not None:
                aux[1].zero_grad()
            if vt is not None:
                vt[1].zero_grad()
            acc = dict.fromkeys(acc_keys, 0.0)
            pend = []
            for cx, Lb in chunks:
                # minibatch processed in chunks with gradient accumulation (same gradient, bounded GPU memory)
                w = cx.shape[0] / m
                x = [data[k][cx, :Lb] if k in ("tg", "ti", "tf") else data[k][cx] for k in OBS_KEYS]
                with amp_ctx(a.amp_update or a.amp):  # update path; inference uses --amp only
                    if vt is not None:  # --vtrunk: value from the value trunk on the encoder summary
                        logits, v, h, z = net(*x, Lb=Lb, aux=2)
                        if vf_only:
                            h, z = h.detach(), z.detach()
                        v = vt[0](z)
                        if aux is not None:
                            ao = aux[0](h)
                    elif aux is None and not vf_only:
                        logits, v = net(*x, Lb=Lb)
                    else:
                        logits, v, h = net(*x, Lb=Lb, aux=True)
                        if vf_only:
                            h = h.detach()
                            v = net.v(h).squeeze(-1)
                        if aux is not None:
                            ao = aux[0](h)
                    if critic is not None:  # value from the separate privileged critic
                        v = critic(*[data[k][cx] for k in ("tg", "ti", "tf", "gl")], *[data[k][cx] for k in PRIV_KEYS])
                logits, v = logits.float(), v.float()
                dist = torch.distributions.Categorical(logits=logits, validate_args=False)
                lp = dist.log_prob(data["act"][cx])
                logr = lp - data["logp"][cx]
                ratio = torch.exp(logr)
                ad = adv[cx]
                pl = -torch.min(ratio * ad, torch.clamp(ratio, 1.0 - a.clip, 1.0 + a.clip) * ad).mean()
                if a.vclip > 0:  # clipped value loss (paper: max of plain and clipped error, clip 0.2)
                    vo = data["v_old"][cx]
                    vc = vo + (v - vo).clamp(-a.vclip, a.vclip)
                    vl = 0.5 * torch.max((v - ret[cx]).pow(2), (vc - ret[cx]).pow(2)).mean()
                else:
                    vl = 0.5 * (v - ret[cx]).pow(2).mean()
                ent_r = dist.entropy()
                ent = ent_r.mean()
                # pol_w 0: critic warm-up after a fresh privileged critic was attached (policy untouched)
                if vf_only:
                    loss = a.vcoef * vl
                elif split_ent:  # --ent_noncombat: combat_play rows (gl[0], obs.DI) keep --ent
                    ec = a.ent_noncombat + (a.ent - a.ent_noncombat) * (data["gl"][cx][:, 0] > 0.5).float()
                    loss = pol_w * (pl - (ec * ent_r).mean()) + a.vcoef * vl
                else:
                    loss = pol_w * (pl - a.ent * ent) + a.vcoef * vl
                if aux is not None:
                    ao = ao.float()
                    l_win = Fn.binary_cross_entropy_with_logits(ao[:, 0], data["t_win"][cx])
                    l_flr = (ao[:, 1] - data["t_flr"][cx]).pow(2).mean()
                    th = data["t_hp"][cx]
                    hm = (~torch.isnan(th)).float()  # labelled combat rows only; no host sync
                    l_hp = ((ao[:, 2] - torch.nan_to_num(th)).pow(2) * hm).sum() / hm.sum().clamp(min=1)
                    loss = loss + (1.0 if vf_only else pol_w) * a.aux_coef * (l_win + l_flr + l_hp)
                kkl = torch.zeros((), device=dev)
                if kick > 0.0:  # KL(v1 teacher || v2 policy) over the same legal actions
                    am_c = data["am"][cx]
                    with torch.no_grad():
                        tl = teacher(*[data[k][cx] for k in ("k_tg", "k_ti", "k_tf", "k_gl")], data["at"][cx],
                                     data["k_asub"][cx], data["k_atar"][cx], am_c)[0]
                        tlp = torch.log_softmax(tl, 1)
                    slp = torch.log_softmax(logits, 1)
                    row_kl = torch.where(am_c, tlp.exp() * (tlp - slp), torch.zeros_like(slp)).sum(1)
                    # teacher valid only for its character (Ironclad) and the --kick_asc levels
                    kmask = data["ch"][cx] == KICK_CHAR_ID
                    if kick_asc is not None:
                        lv = torch.round(data["gl"][cx][:, 32] * 10.0).long()
                        kmask = kmask & torch.isin(lv, kick_asc)
                    masked = torch.where(kmask, row_kl, torch.zeros_like(row_kl))
                    kkl = masked.sum() / kmask.sum().clamp(min=1)
                    loss = loss + kick * kkl
                (loss * w).backward()
                with torch.no_grad():
                    kl_b = ((ratio - 1.0) - logr).mean()
                    if lp_ref is not None:  # approx_kl (drives --target_kl) vs the pre-update policy
                        lr_p = lp - lp_ref[cx]
                        kl_s = ((torch.exp(lr_p) - 1.0) - lr_p).mean()
                    else:
                        kl_s = kl_b
                    vals = [pl, vl, ent, kl_s, ((ratio - 1.0).abs() > a.clip).float().mean(), kkl]
                    if kick > 0.0:
                        vals += [kmask.float().mean(), masked[~kmask].abs().sum()]  # the last must stay 0
                    if aux is not None:
                        if kick == 0.0:
                            vals += [kkl, kkl]  # kick_rows / kick_off_rows_kl slots (zeros)
                        vals += [l_win, l_flr, l_hp]
                    if lp_ref is not None:  # kl_behav: last slot (zero-pad the kick slots the zip would otherwise take)
                        vals += [kkl] * (len(acc_keys) - 1 - len(vals)) + [kl_b]
                    pend.append((w, torch.stack([t.detach() for t in vals])))
            for (w, _), vals in zip(pend, torch.stack([t for _, t in pend]).tolist()):
                for k, val in zip(acc_keys, vals):
                    acc[k] += val * w
            if bc is not None and not vf_only:  # auxiliary human deck-decision batch (bc_aux), same optimizer step
                bc.minibatch(net)
            if srch is not None and pol_w > 0.0 and not vf_only:  # auxiliary search-target batch (search_aux), same optimizer step
                srch.minibatch(net)
            if pol_w > 0.0 and acc["approx_kl"] > a.target_kl:
                # policy already moved too far from the rollout policy: drop this step, end the epochs
                if bc is not None and not vf_only:
                    bc.drop_last()
                if srch is not None and not vf_only:
                    srch.drop_last()
                opt.zero_grad()
                if aux is not None:
                    aux[1].zero_grad()
                if vt is not None:
                    vt[1].zero_grad()
                stopped = True
                break
            for g in opt.param_groups:
                g["lr"] = a.lr * lr_mult * min(1.0, (upd - upd0 + 1) / max(a.warmup, 1))
            gns.append(torch.nn.utils.clip_grad_norm_(params, a.grad_clip))
            opt.step()
            if aux is not None:
                for g in aux[1].param_groups:
                    g["lr"] = opt.param_groups[0]["lr"]
                torch.nn.utils.clip_grad_norm_(aux[0].parameters(), a.grad_clip)
                aux[1].step()
            if vt is not None:
                for g in vt[1].param_groups:
                    g["lr"] = opt.param_groups[0]["lr"]
                torch.nn.utils.clip_grad_norm_(vt[0].parameters(), a.grad_clip)
                vt[1].step()
            if ema is not None:
                ema.update()
            upd += 1
            nb += 1
            for k, val in acc.items():
                st[k] += val
        if stopped:
            break
    for g in torch.stack(gns).tolist() if gns else []:
        st["grad_norm"] += g
    return st, nb, stopped, upd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=128)
    ap.add_argument("--T", type=int, default=256)
    ap.add_argument("--iters", type=int, default=100000)
    ap.add_argument("--act_cap", type=int, default=1)
    ap.add_argument("--ascensions", default="0")
    ap.add_argument("--eval_asc", type=int, default=0)
    ap.add_argument("--reuse", type=int, default=200)
    ap.add_argument("--eval_every", type=int, default=50)
    ap.add_argument("--ckpt_every", type=int, default=25)
    ap.add_argument("--eval_n", type=int, default=1000)
    ap.add_argument("--out", default="runs/ppo_v2arch")
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument(
        "--warmup",
        type=int,
        default=1000,
        help="linear lr warmup, in optimizer updates",
    )
    ap.add_argument(
        "--target_kl",
        type=float,
        default=0.03,
        help="stop the epoch loop when a minibatch's approx-KL exceeds it",
    )
    ap.add_argument("--ent", type=float, default=0.01)
    ap.add_argument("--vcoef", type=float, default=0.5)
    ap.add_argument("--clip", type=float, default=0.2)
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--mb", type=int, default=4096)
    ap.add_argument("--priv", type=int, default=0, help="1: training-only privileged critic (engine sts2-cli-v2p)")
    ap.add_argument("--priv_warm", type=int, default=0,
                    help="iterations a freshly attached privileged critic trains alone before the policy loss is switched on")
    ap.add_argument("--kick_ckpt", default="", help="v1 checkpoint: kickstart teacher (KL(v1 || v2) auxiliary loss)")
    ap.add_argument("--kick_coef", type=float, default=1.0)
    ap.add_argument("--kick_steps", type=float, default=15e6, help="kick coefficient decays linearly to 0 over these env steps")
    ap.add_argument("--chars", default="", help="e.g. Ironclad:0.6:0-10,Silent:0.1:0-0 (name:weight[:asc range])")
    ap.add_argument("--asc_curriculum", default="", help="e.g. 0-10: train over these ascension levels (top = last)")
    ap.add_argument("--asc_top_frac", type=float, default=0.5, help="share of training episodes at the top level")
    ap.add_argument("--asc_win_ok", type=float, default=0.6, help="lower levels at/above this win rate get --asc_easy_w")
    ap.add_argument("--asc_easy_w", type=float, default=0.1)
    ap.add_argument("--asc_floor", type=float, default=0.02, help="minimum share of the lower-level budget per level")
    ap.add_argument("--asc_window", type=int, default=500, help="scratch episodes per level kept for statistics")
    ap.add_argument("--asc_min_eps", type=int, default=50)
    ap.add_argument("--asc_gate", type=int, default=0,
                    help="1: promotion-gated curriculum (Curriculum gate) instead of --asc_top_frac weighting")
    ap.add_argument("--asc_gate_win", type=float, default=0.65, help="win rate a level needs to promote past it")
    ap.add_argument("--asc_gate_window", type=int, default=400, help="scratch episodes per level for the win rate")
    ap.add_argument("--asc_gate_min_steps", type=float, default=20e6, help="env steps at a level before promotion")
    ap.add_argument("--asc_gate_shares", default="0.7,0.2,0.1", help="working level, levels below it, top level")
    ap.add_argument("--aux_coef", type=float, default=0.0,
                    help=">0: auxiliary heads P(win) / floors left / end-of-combat HP on the policy trunk (needs --roll_total 1)")
    ap.add_argument("--ema", type=float, default=0.0, help=">0: EMA decay of the policy weights; evaluation uses the EMA")
    ap.add_argument("--ent_noncombat", type=float, default=None,
                    help="entropy coefficient of non-combat decisions (default: --ent)")
    ap.add_argument("--asc_gate_a0", type=float, default=0.0,
                    help="gated curriculum: share of episodes kept at the lowest level, shares split the rest (paper 0.25)")
    ap.add_argument("--final_at_steps", type=float, default=0.0,
                    help=">0: from this many env steps on, every episode at the top level and lr x --final_lr_mult")
    ap.add_argument("--final_lr_mult", type=float, default=0.5)
    ap.add_argument("--adv_split", type=int, default=0,
                    help="1: normalise advantages separately for combat_play and other decisions (paper)")
    ap.add_argument("--wd", type=float, default=0.0, help=">0: AdamW with this decoupled weight decay (paper 0.01)")
    ap.add_argument("--adam_b2", type=float, default=0.999, help="Adam beta2 (paper 0.99)")
    ap.add_argument("--adam_eps", type=float, default=1e-5, help="Adam eps (paper 1e-6)")
    ap.add_argument("--grad_clip", type=float, default=0.5, help="gradient-norm clip (paper 1.0)")
    ap.add_argument("--vclip", type=float, default=0.0, help=">0: clipped value loss around the rollout value (paper 0.2)")
    ap.add_argument("--vf_warm", type=int, default=0,
                    help="iterations of value re-fit with the policy frozen (value head + aux heads on detached trunk "
                         "features), counted across resumes (ckpt vf_warm_done); then lr warmup restarts for all")
    ap.add_argument("--vf_reset", type=int, default=0,
                    help="1: zero the value head when the --vf_warm re-fit starts (vf_warm_done 0): a head trained "
                         "under another reward / discount (or idle under a privileged critic) predicts a wrong scale")
    ap.add_argument("--vtrunk", type=int, default=0,
                    help="1: value from a separate MLP on the encoder summary (paper's value trunk), not net.v; "
                         "not with --priv")
    ap.add_argument("--grow_layers", type=int, default=0,
                    help="resume: append identity-initialised blocks up to this many layers (function-preserving)")
    ap.add_argument("--mem_tokens", type=int, default=0, help="learned memory tokens (new nets only; paper 8)")
    ap.add_argument("--eval_sets", default="", help="e.g. 10:1000,0:500 (ascension:seeds); empty: --eval_asc/--eval_n")
    ap.add_argument("--kick_asc", default="", help="ascension levels where the kickstart KL applies, e.g. 0,1,2 (empty: all)")
    ap.add_argument("--amp_update", default="", choices=["", "bf16"], help="autocast only in the PPO update (inference stays per --amp)")
    ap.add_argument("--amp", default="", choices=["", "bf16"], help="autocast for inference and learner forward")
    ap.add_argument("--chunk", type=int, default=512, help="rows per forward/backward inside a minibatch")
    ap.add_argument("--roll_total", type=int, default=0,
                    help="1: a rollout ends when procs*T decisions are collected in total (variable length per worker, "
                         "at most 2T), instead of every worker collecting exactly T")
    ap.add_argument("--engine_timeout", type=float, default=0.0,
                    help="seconds before an engine call counts as hung (episode ends as a crash); 0: env default (60)")
    ap.add_argument("--compile_update", type=int, default=0,
                    help="1: torch.compile the policy for the update forward/backward only (inference unchanged)")
    ap.add_argument("--serve_compact", type=int, default=0,
                    help="1: inference forwards only the requesting rows (row buckets procs/8../1, their own token bucket)")
    ap.add_argument("--kl_ref", default="behav", choices=["behav", "pre"],
                    help="pre: the --target_kl early stop measures approx-KL vs the policy before this update (one extra "
                         "no-grad pass over the batch; logged t_klref); kl_behav = vs the generating policy. Ratio / "
                         "clipping keep the stored log-probs. behav: as before")
    ap.add_argument("--overlap", type=int, default=0,
                    help="1: collect the next rollout while the update runs (policy lag 1; serving weight copy)")
    ap.add_argument("--stage_gpu", type=int, default=0,
                    help="1 (with --roll_total): copy each worker's rollout rows to the GPU as soon as it reports (overlaps "
                         "the straggler tail), then gather them on the GPU; same batch bytes")
    ap.add_argument("--eval_merge", type=int, default=0,
                    help="1: all --eval_sets of an eval point in one gather (per-set seeds / files / log rows unchanged)")
    ap.add_argument("--serve_blocking", type=int, default=0,
                    help="1: inference waits on a blocking CUDA event instead of spinning a CPU core (same outputs)")
    ap.add_argument("--sort_chunks", type=int, default=0,
                    help="1: order each minibatch's rows by token count before chunking (less padding; not with kick)")
    ap.add_argument("--d", type=int, default=256)
    ap.add_argument("--layers", type=int, default=4)
    ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--ff", type=int, default=1024)
    ap.add_argument("--resume", default="")
    ap.add_argument("--obs_rules", type=int, default=0,
                    help="1: rule-aware combat features (obs_rules.py) as extra policy inputs; a checkpoint without "
                         "them loads with the new input weights at zero (identical outputs)")
    ap.add_argument(
        "--eval_only",
        type=int,
        default=0,
        help="1: one eval point of --resume, then exit",
    )
    ap.add_argument("--eval_out", default="", help="eval_only: per-seed jsonl path")
    bc_aux.add_args(ap)
    search_aux.add_args(ap)
    a = ap.parse_args()
    if a.aux_coef > 0 and (not a.roll_total or a.search_workers):
        raise SystemExit("--aux_coef needs --roll_total 1 and no search workers")
    if a.obs_rules:
        O2.enable_rules()  # before setup_extras / shared memory / forks
    asc_levels = tuple(int(x) for x in a.ascensions.split(","))
    os.makedirs(a.out, exist_ok=True)
    dev = torch.device("cuda")
    cfg = {"d": a.d, "layers": a.layers, "heads": a.heads, "ff": a.ff}
    if a.mem_tokens:
        cfg["mem"] = a.mem_tokens
    ck = torch.load(a.resume, map_location=dev) if a.resume else None
    if ck is not None and "cfg" in ck:
        cfg = ck["cfg"]  # architecture comes from the checkpoint on resume
    if a.mem_tokens and cfg.get("mem", 0) != a.mem_tokens:
        raise SystemExit("--mem_tokens only for new nets (checkpoint has mem=%d; adding tokens is not function-preserving)"
                         % cfg.get("mem", 0))
    grown = False
    if ck is not None and a.grow_layers > cfg.get("layers", 4):
        n0 = cfg["layers"]
        ck["net"], cfg = grow_blocks(ck["net"], cfg, a.grow_layers)
        if ck.get("ema") is not None:
            ck["ema"], _ = grow_blocks(ck["ema"], dict(cfg, layers=n0), a.grow_layers)
        grown = True
        print("GROW layers %d -> %d (identity blocks appended; optimizer state not carried over)" % (n0, cfg["layers"]),
              flush=True)
    if cfg.get("rules") and not O2.RULES:
        raise SystemExit("checkpoint was trained with obs_rules: add --obs_rules 1")
    if O2.RULES:
        cfg = dict(cfg, rules=1)
    all_keys = setup_extras(a.priv, bool(a.kick_ckpt))
    kick_asc = torch.tensor([int(x) for x in a.kick_asc.split(",")], device="cuda") if a.kick_asc else None
    # characters: "Name:weight[:lo-hi]" (ascension range per character; default --asc_curriculum or 0-0)
    curs, chars_arg = {}, None
    if a.chars or a.asc_curriculum:
        spec = a.chars or "Ironclad:1"
        names, wts = [], []
        for item in spec.split(","):
            f = item.split(":")
            rng_s = f[2] if len(f) > 2 else (a.asc_curriculum or "0-0")
            lo, hi = (int(x) for x in rng_s.split("-"))
            names.append(f[0])
            wts.append(float(f[1]))
            gate = (a.asc_gate_win, a.asc_gate_min_steps, tuple(float(x) for x in a.asc_gate_shares.split(","))
                    ) if a.asc_gate else None
            curs[f[0]] = Curriculum(range(lo, hi + 1), a.asc_top_frac, a.asc_win_ok, a.asc_easy_w, a.asc_floor,
                                    a.asc_gate_window if a.asc_gate else a.asc_window, a.asc_min_eps, gate,
                                    a.asc_gate_a0)
            curs[f[0]].final = a.final_at_steps > 0 and ck is not None and ck["steps"] >= a.final_at_steps
            if gate is not None and ck is not None and f[0] in (ck.get("asc_gate") or {}):
                curs[f[0]].load_gate_state(ck["asc_gate"][f[0]], ck["steps"])
            elif gate is not None and ck is not None:  # fresh placement: min_steps at its final level counts from here
                curs[f[0]].since = curs[f[0]].total = ck["steps"]
        cdf = torch.zeros(len(names), dtype=torch.float64).share_memory_().numpy()
        cdf[:] = np.cumsum(np.array(wts) / sum(wts))
        chars_arg = (names, cdf, [curs[n].levels for n in names], [curs[n].cdf for n in names])
    eval_sets = None
    if a.eval_sets:  # "Char:asc:n" or "asc:n" (first configured character)
        default_char = chars_arg[0][0] if chars_arg else "Ironclad"
        eval_sets = []
        for item in a.eval_sets.split(","):
            f = item.split(":")
            ch, asc_s, n_s = (f if len(f) == 3 else [default_char] + f)
            eval_sets.append((ch, int(asc_s), int(n_s)))
    shm = PF.Shm(a.procs, a.T * (2 if a.roll_total else 1))  # --roll_total: per-worker rows up to 2T
    shm.stop = PF._shared((1,), np.int64) if a.roll_total else None
    shm.eng_timeout = a.engine_timeout
    if a.aux_coef > 0:
        shm.res_aux = PF._shared((a.procs, 2), np.float32)  # aux-head predictions per worker (AuxTrack bootstrap)
    scfg = search_aux.ST.Cfg(a, a.out) if a.search_workers else None
    if scfg is not None:
        search_aux.setup_shm(shm, scfg, PF._shared)
    ctx = mp.get_context("fork")
    conns, iconns = [], []
    hconns, rconns, hprocs = [], [], []  # search helpers: policy-request pipes, row pipes, processes
    for w in range(a.procs):
        pc, cc = ctx.Pipe()
        ip, ic = ctx.Pipe()
        srch = None
        if scfg is not None and w < scfg.n_workers:
            jr, jw = ctx.Pipe(duplex=False)
            hp, hc = ctx.Pipe()
            rr, rw = ctx.Pipe(duplex=False)
            hprocs.append(ctx.Process(target=search_aux.ST.helper_main, args=(scfg, w, shm, jr, hc, rw), daemon=True))
            hprocs[-1].start()
            hconns.append(hp)
            rconns.append(rr)
            srch = (scfg, jw)
        ctx.Process(
            target=worker_main2,
            args=(w, cc, ic, shm, a.act_cap, a.reuse, asc_levels, a.eval_asc, chars_arg, srch),
            daemon=True,
        ).start()
        conns.append(pc)
        iconns.append(ip)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    net = Net2(**cfg).to(dev)
    critic = Critic().to(dev) if a.priv else None
    teacher = None
    if a.kick_ckpt:
        teacher = Net().to(dev)
        load_compat(teacher, torch.load(a.kick_ckpt, map_location=dev)["net"])
        teacher.train(False)
        for q in teacher.parameters():
            q.requires_grad_(False)
    params = list(net.parameters()) + (list(critic.parameters()) if critic is not None else [])
    def make_opt(ps):
        if a.wd > 0:
            return torch.optim.AdamW(ps, lr=a.lr, betas=(0.9, a.adam_b2), eps=a.adam_eps, weight_decay=a.wd)
        return torch.optim.Adam(ps, lr=a.lr, betas=(0.9, a.adam_b2), eps=a.adam_eps)

    def set_hyper(o):  # a loaded state brings the saved hyperparameters back: the flags win
        for g in o.param_groups:
            g.update(betas=(0.9, a.adam_b2), eps=a.adam_eps, weight_decay=a.wd)
            if "decoupled_weight_decay" in g:
                g["decoupled_weight_decay"] = a.wd > 0

    opt = make_opt(params)
    opt_loaded = False
    it0, total, upd = 0, 0, 0
    critic_age = 0  # updates the privileged critic has had (drives --priv_warm)
    if ck is not None:
        load2(net, ck["net"])
        if critic is not None and ck.get("critic") is not None:
            critic.load_state_dict(ck["critic"])
            critic_age = ck.get("critic_age", 10 ** 9)
        if grown:
            pass  # new blocks: fresh optimizer (as the paper's grow.py)
        elif "opt" in ck and same_shapes(net, ck["net"]) and (critic is None) == (ck.get("critic") is None):
            opt.load_state_dict(ck["opt"])
            opt_loaded = True
        elif ("opt" in ck and net.rules and plain_shapes(net, ck["net"])
              and (critic is None) == (ck.get("critic") is None)):
            # checkpoint without obs_rules: keep the moments of every existing parameter, fresh ones for the new
            opt.load_state_dict(opt_state_add_rules(ck["opt"], net, len(params) - len(list(net.parameters()))))
            opt_loaded = True
        set_hyper(opt)
        it0, total, upd = ck["iter"], ck["steps"], ck.get("updates", 0)
    # --vf_warm bookkeeping (saved): value re-fit iterations done, and the update count the lr warmup counts from
    vf_done = ck.get("vf_warm_done", 0) if ck is not None else 0
    upd0 = ck.get("lr_warm_from", 0) if ck is not None else 0
    if a.vf_warm > vf_done and not opt_loaded:
        upd0 = upd  # fresh optimizer for the re-fit: the value head warms up too
    if a.vf_reset and a.vf_warm > 0 and vf_done == 0:
        with torch.no_grad():
            net.v.weight.zero_()
            net.v.bias.zero_()
    auxm = aux = ema = None
    if a.aux_coef > 0:
        auxm = AuxHeads(net.v.in_features).to(dev)
        aux = (auxm, make_opt(auxm.parameters()))
        if ck is not None and ck.get("aux") is not None:
            auxm.load_state_dict(ck["aux"])
            aux[1].load_state_dict(ck["aux_opt"])
            set_hyper(aux[1])
    vtm = vt = None
    if a.vtrunk:
        if critic is not None:
            raise SystemExit("--vtrunk and --priv are exclusive")
        vtm = VTrunk(net.trunk[0].in_features).to(dev)
        vt = (vtm, make_opt(vtm.parameters()))
        if ck is not None and ck.get("vtrunk") is not None:
            vtm.load_state_dict(ck["vtrunk"])
            vt[1].load_state_dict(ck["vtrunk_opt"])
            set_hyper(vt[1])
    if a.ema > 0:  # starts at the loaded weights when the checkpoint has no EMA
        ema = Ema(net, a.ema, ck.get("ema") if ck is not None else None)
    if ck is not None:
        ign = [k for k, on in (("aux", aux), ("ema", ema), ("vtrunk", vt)) if ck.get(k) is not None and on is None]
        if ign:
            print("NOTE checkpoint %s ignored (flag off)" % ign, flush=True)
    print(
        "NET2 cfg %s params %.2fM"
        % (cfg, sum(p.numel() for p in net.parameters()) / 1e6),
        flush=True,
    )
    net.train(False)
    if critic is not None:
        critic.train(False)
    overlap, snet, scrit, sauxm, svtm = None, net, critic, auxm, vtm
    if a.overlap:  # serving copies (inference) of the trained modules; refreshed between rollouts only
        if scfg is not None:
            raise SystemExit("--overlap does not support search workers")
        import copy
        snet, scrit, sauxm, svtm = (copy.deepcopy(m) if m is not None else None for m in (net, critic, auxm, vtm))
        overlap = Overlap(serving_pairs([(snet, net), (scrit, critic), (sauxm, auxm), (svtm, vtm)]))
    server = Server2(snet, dev, shm, a.amp, scrit, a.serve_compact, sauxm, svtm, a.serve_blocking)
    sserver = search_aux.SearchServer(net, dev, shm, scfg, lambda: amp_ctx(a.amp), BUCKETS) if scfg else None
    # update-path policy: optionally compiled (dynamic shapes: chunk rows and token length vary); shares net's weights
    unet = torch.compile(net, dynamic=True) if a.compile_update else net
    eval_seeds = ["eval_%05d" % i for i in range(a.eval_n)]
    log = open(os.path.join(a.out, "log.jsonl"), "a")
    recent = []
    iwid = {c: w for w, c in enumerate(iconns)}
    rslog = P.RestartLog()  # replay restarts (ppo.Actor, STS2_RESTART_FRAC); same reporting as ppo_fast
    bcx = bc_aux.BCRun(a, ck, total, dev, log, unet, it0, lambda: amp_ctx(a.amp_update or a.amp)) if a.bc_shards else None
    srun = search_aux.SearchRun(a, ck, total, dev, log, it0, lambda: amp_ctx(a.amp_update or a.amp)) if scfg else None
    hwid = {c: s for s, c in enumerate(hconns)}

    def save(path, it):
        tmp = path + ".tmp"
        torch.save(
            {
                "net": net.state_dict(),
                "opt": opt.state_dict(),
                "iter": it,
                "steps": total,
                "updates": upd,
                "cfg": cfg,
                "arch": "v2",
                "critic": critic.state_dict() if critic is not None else None,
                "critic_age": critic_age,
                **(bcx.ckpt() if bcx is not None else {}),
                **(srun.ckpt() if srun is not None else {}),
                **({"aux": auxm.state_dict(), "aux_opt": aux[1].state_dict()} if aux is not None else {}),
                **({"ema": ema.state()} if ema is not None else {}),
                **({"vtrunk": vtm.state_dict(), "vtrunk_opt": vt[1].state_dict()} if vt is not None else {}),
                **({"asc_gate": {name: c.gate_state() for name, c in curs.items()}} if a.asc_gate else {}),
                **({"vf_warm_done": vf_done, "lr_warm_from": upd0} if a.vf_warm or upd0 else {}),
            },
            tmp,
        )
        os.replace(tmp, path)

    rfin = {}  # worker -> time its last gather result arrived (roll_trace)

    def gather(kind, payloads, on_ok=None):
        """on_ok(w, val): called as soon as worker w's ok result arrives (--stage_gpu copies its rows meanwhile)."""
        if shm.stop is not None:
            shm.stop[0] = 0
        for c, pl in zip(conns, payloads):
            c.send((kind, pl))
        outs = [None] * a.procs
        pending = {c: w for w, c in enumerate(conns)}
        rfin.clear()
        nserve, nreq, tserve = 0, 0, 0.0
        nsamp, flex = 0, kind == "rollout" and shm.stop is not None
        while pending:
            ready = wait(iconns + list(pending) + (hconns if kind == "rollout" else []))
            reqs = [
                (iwid[c], c, c.recv_bytes() == PF.REQ_GREEDY)
                for c in ready
                if c in iwid
            ]
            if hconns and kind == "rollout":  # search helpers' greedy policy rows (training rollouts only)
                sreqs = [(hwid[c], c, c.recv_bytes()[1]) for c in ready if c in hwid]
                if sreqs:
                    sserver.serve(sreqs)
            if reqs:
                t1 = time.time()
                server.serve(reqs)
                tserve += time.time() - t1
                nserve += 1
                nreq += len(reqs)
                if flex and not shm.stop[0]:  # --roll_total: count sampled decisions, stop at the batch total
                    nsamp += sum(1 for r in reqs if not r[2])
                    if nsamp >= a.procs * a.T:
                        shm.stop[0] = 1
            for c in ready:
                if c in pending:
                    rfin[pending[c]] = time.time()
                    w_done = pending.pop(c)
                    outs[w_done] = c.recv()
                    if on_ok is not None and outs[w_done][0] == "ok":
                        on_ok(w_done, outs[w_done][1])
        res, errs = [], 0
        for w, (st, val) in enumerate(outs):
            if st == "ok":
                res.append((w, val))
            else:
                errs += 1
                print("WORKER_ERR", val, flush=True)
        return (
            res,
            errs,
            {
                "serves": nserve,
                "mean_batch": round(nreq / max(nserve, 1), 1),
                "serve_s": round(tserve, 1),
            },
        )

    def run_eval_point(it, path):
        if ema is not None:  # --ema: evaluate the EMA weights (training rollouts keep the live ones)
            ema.swap()
        if overlap is not None:  # evaluation runs on the serving copy: give it the weights to evaluate
            overlap.sync()
        try:
            if eval_sets is None:
                return run_eval_one(it, path, eval_seeds, None)
            if a.eval_merge and len(eval_sets) > 1:  # one gather for all sets: one straggler tail instead of one per set
                t0 = time.time()
                jobs = [(["eval_%05d" % i for i in range(n)], asc, ch) for ch, asc, n in eval_sets]
                outs, errs, _ = gather("evaluate", [("multi", [(sd[w :: a.procs], asc, ch) for sd, asc, ch in jobs])
                                                    for w in range(a.procs)])
                secs = round(time.time() - t0, 1)
                for j, (ch, asc, n) in enumerate(eval_sets):
                    eval_finish(it, path.replace(".jsonl", "_%s_a%d.jsonl" % (ch, asc)), [r for _, o in outs for r in o[j]],
                                errs, secs, asc, ch, merged=len(eval_sets))
                return
            for ch, asc, n in eval_sets:  # one file and one log row per (character, ascension)
                run_eval_one(it, path.replace(".jsonl", "_%s_a%d.jsonl" % (ch, asc)), ["eval_%05d" % i for i in range(n)], asc, ch)
        finally:
            if ema is not None:
                ema.swap()
            if overlap is not None:
                overlap.sync()

    def run_eval_one(it, path, seeds, asc, ch=None):
        t0 = time.time()
        outs, errs, _ = gather(
            "evaluate", [seeds[w :: a.procs] if asc is None else (seeds[w :: a.procs], asc, ch) for w in range(a.procs)]
        )
        eval_finish(it, path, [r for _, o in outs for r in o], errs, round(time.time() - t0, 1), asc, ch)

    def eval_finish(it, path, res, errs, secs, asc, ch, merged=0):
        P.log_abnormal(a.out, res, it, "eval")
        s = P.summarize(res)
        s.update(
            {
                "kind": "eval",
                "iter": it,
                "steps": total,
                "secs": secs,
                "worker_errs": errs,
                "asc": a.eval_asc if asc is None else asc,
                "char": ch or "Ironclad",
            }
        )
        if merged:  # --eval_merge: secs is the wall time of the merged gather of all sets
            s["merged_sets"] = merged
        if ema is not None:
            s["weights"] = "ema"
        with open(path, "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        log.write(json.dumps(s) + "\n")
        log.flush()
        print("EVAL", json.dumps(s), flush=True)

    if a.eval_only:
        run_eval_point(
            it0, a.eval_out or os.path.join(a.out, "eval_it%05d.jsonl" % it0)
        )
        for c in conns:
            c.send(("stop",))
        return

    log.write(json.dumps({"kind": "config", "iter": it0, "steps": total, "gamma": P.GAMMA, "lam": P.LAM,
                          "args": vars(a)}) + "\n")
    log.flush()
    stop = stop_signal.install()  # SIGUSR1 / SIGTERM: finish this iteration, write ckpt_latest.pt, exit
    stage = RollStage(shm, all_keys, dev) if a.stage_gpu and a.roll_total else None
    roll_args = [a.T * (2 if a.roll_total else 1)] * a.procs
    for it in range(it0 + 1, a.iters + 1):
        t0 = time.time()
        lagged = overlap is not None and overlap.busy()
        if lagged:  # --overlap: collected during the previous update, by the weights before that update
            outs, errs, sv = overlap.join()
            t_roll = overlap.secs
        else:
            if overlap is not None:
                overlap.sync()
            outs, errs, sv = gather("rollout", roll_args, stage.copy if stage is not None else None)
            t_roll = time.time() - t0
        t_wait = time.time() - t0
        if RT.ON:
            RT.write(a.out, it, t0, rfin, outs)
        eps, rs_stats = P.split_restart([e for _, o in outs for e in o[1]])
        P.log_abnormal(a.out, eps, it, "train")
        recent = (recent + [e for e in eps if not e.get("restart")])[-2000:]
        if rs_stats:
            rslog.add(eps, rs_stats)
        final = a.final_at_steps > 0 and total >= a.final_at_steps
        for name, c in curs.items():
            c.final = final
            c.update([e for e in eps if e.get("char", "Ironclad") == name], total)
        data = {}
        whole = not a.roll_total and len(outs) == a.procs and all(len(o[0]["act"]) == a.T for _, o in outs)
        if stage is not None:
            data.update(stage.batch([(w, len(o[0]["act"])) for w, o in outs]))
        for k in all_keys:
            if stage is not None:
                if STAGE_CHECK:  # STS2_STAGE_CHECK=1: the staged batch must equal the host-concatenated one, byte for byte
                    ref = torch.cat([torch.from_numpy(shm.roll[k][w, : len(o[0]["act"])]) for w, o in outs]).to(dev)
                    assert ref.dtype == data[k].dtype and torch.equal(ref, data[k]), "stage_gpu mismatch: " + k
            elif whole:  # every worker filled its T rows: the shared array in worker order is the batch (no host cat)
                data[k] = torch.from_numpy(shm.roll[k]).flatten(0, 1).to(dev)
            else:
                data[k] = torch.cat(
                    [torch.from_numpy(shm.roll[k][w, : len(o[0]["act"])]) for w, o in outs]
                ).to(dev)
        for k in ["act", "logp", "adv", "ret"] + (list(AUX_T) if aux is not None else []):
            data[k] = torch.from_numpy(np.concatenate([o[0][k] for _, o in outs])).to(
                dev
            )
        n = data["act"].shape[0]
        total += n
        if srun is not None:  # target rows the helpers finished since the last rollout
            srun.add([c.recv() for c in rconns for _ in iter(c.poll, False)])
        ret = data["ret"]
        v_old = ret - data["adv"]
        ev = float(1.0 - (ret - v_old).var() / (ret.var() + 1e-8))
        adv = data["adv"]
        if a.vclip > 0:
            data["v_old"] = v_old
        if a.adv_split:  # combat_play rows (gl[0]) and the rest normalised apart (paper)
            cm = data["gl"][:, 0] > 0.5
            adv = adv.clone()
            for m in (cm, ~cm):
                if int(m.sum()) > 1:
                    adv[m] = (adv[m] - adv[m].mean()) / (adv[m].std() + 1e-8)
        else:
            adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        kick = a.kick_coef * max(0.0, 1.0 - total / a.kick_steps) if teacher is not None else 0.0
        if overlap is not None:  # shm rows of this batch are copied out: start the next rollout during the update
            overlap.sync()
            if not (it % a.ckpt_every == 0 or it % a.eval_every == 0 or stop.requested or it == a.iters):
                # (no rollout in flight across a checkpoint / eval point / stop: a resume neither loses nor repeats one)
                overlap.start(lambda: gather("rollout", roll_args, stage.copy if stage is not None else None))
        t1 = time.time()
        net.train(True)
        if critic is not None:
            critic.train(True)
        st, nb, stopped, upd = ppo_update(unet, critic, teacher, opt, params, data, adv, ret, a, upd, kick, kick_asc, dev,
                                          bc=bcx.at(total) if bcx is not None else None,
                                          pol_w=0.0 if critic is not None and critic_age < a.priv_warm else 1.0,
                                          srch=srun.at(total) if srun is not None else None, aux=aux, ema=ema,
                                          vf_only=vf_done < a.vf_warm, lr_mult=a.final_lr_mult if final else 1.0,
                                          upd0=upd0, vt=vt)
        critic_age += 1
        vf_row = vf_done < a.vf_warm
        if vf_row:
            vf_done += 1
            if vf_done == a.vf_warm:
                upd0 = upd  # policy unfrozen: lr warmup restarts (fresh moments for the policy parameters)
        net.train(False)
        if critic is not None:
            critic.train(False)
        data_gl36 = data["gl"][:, 36]
        del data
        torch.cuda.empty_cache()  # hand cached learner blocks back so VRAM never spills to host
        row = {
            "kind": "train",
            "iter": it,
            "steps": total,
            "sps": round(n / (time.time() - t0), 1),
            "t_roll": round(t_roll, 1),
            "t_learn": round(time.time() - t1, 1),
            **({"lag": int(lagged), "t_roll_wait": round(t_wait, 1)} if overlap is not None else {}),
            "worker_errs": errs,
            "train_recent": P.summarize(recent),
            "n": n,
            "mb_done": nb,
            "kl_stop": stopped,
            "explained_var": round(ev, 4),
            "lr": opt.param_groups[0]["lr"],
            "updates": upd,
            "kick_coef": round(kick, 4),
            "tok_full": round(float((data_gl36 >= L_MAX2 / 128.0 - 1e-6).float().mean()), 4),
            "gpu_peak_gb": round(torch.cuda.max_memory_reserved() / 1e9, 2),
            "roll_len": [int(np.min(L)), int(np.median(L)), int(np.max(L))] if (L := [len(o[0]["act"]) for _, o in outs]) else [],
        }
        if a.vf_warm:
            row["vf_warm"] = int(vf_row)
        if final:
            row["final_phase"] = 1
        if P.A3B_ON:  # act-3 boss bonus of this iteration's finished training episodes
            ab = [e["a3b"] for e in eps if "a3b" in e]
            row["a3_bonus"] = {"eps": len(ab), "b1": sum(x[0] for x in ab), "b2": sum(x[1] for x in ab),
                               "reward": round(sum(x[0] * P.A3B[0] + x[1] * P.A3B[1] for x in ab), 3)}
        if rs_stats:
            row["restart"] = rslog.summary(recent)
            rse = [e for e in rslog.recent if "asc" in e]
            row["restart"]["by_asc"] = {lv: sum(1 for e in rse if e["asc"] == lv) for lv in sorted({e["asc"] for e in rse})}
        if curs:
            row["char_stats"] = {name: c.stats() for name, c in curs.items()}
            if a.asc_gate:
                row["asc_gate"] = {name: {"work": c.work, "steps_at_work": total - c.since, "placing": c.placing}
                                   for name, c in curs.items()}
            rse = [e for e in rslog.recent if "char" in e]
            if rs_stats:
                row["restart"]["by_char"] = {
                    n: {"restarted_eps": sum(1 for e in rse if e["char"] == n), "attempts": rslog.cum["attempt_" + n],
                        "mismatch": rslog.cum["mismatch_" + n]} for n in curs}
        t_klref = st.pop("t_klref", None)
        if t_klref is not None:
            row["t_klref"] = round(t_klref, 3)
        row.update({k: round(v / max(nb, 1), 4) for k, v in st.items()})
        if bcx is not None:
            row.update(bcx.row(it, unet))
        if srun is not None:
            ns = sum(len(o[0]["act"]) for w, o in outs if w < scfg.n_workers)
            row["search"] = srun.row(n - ns, ns, a.procs - scfg.n_workers, scfg.n_workers)
            row["search"]["hook"] = search_aux.worker_stats(outs, scfg.n_workers)
            row["search"]["serve"] = {"calls": sserver.n_serve, "rows": sserver.n_rows}
        if DEBUG or it <= 3:
            row["serve"] = sv
            row["buckets"] = dict(server.hist)
        log.write(json.dumps(row) + "\n")
        log.flush()
        if it % 5 == 0 or it <= 3:
            print("TRAIN", json.dumps(row), flush=True)
        if it % a.ckpt_every == 0 and it % a.eval_every != 0:
            save(os.path.join(a.out, "ckpt_latest.pt"), it)
        if it % a.eval_every == 0:
            save(os.path.join(a.out, "ckpt_it%05d.pt" % it), it)
            run_eval_point(it, os.path.join(a.out, "eval_it%05d.jsonl" % it))
        if stop.requested and not (overlap is not None and overlap.busy()):  # --overlap: train the in-flight batch first
            save(os.path.join(a.out, "ckpt_latest.pt"), it)
            log.write(json.dumps({"kind": "stop", "iter": it, "steps": total, "signal": stop.sig}) + "\n")
            log.flush()
            print("STOP %s: ckpt_latest.pt written at iter %d (steps %d); exiting" % (stop.sig, it, total), flush=True)
            break
    for c in conns:
        c.send(("stop",))
    for c in hconns:  # a helper blocked on a policy request gets EOF instead of waiting for a server that is gone
        c.close()
    for p in hprocs:  # search helpers stop after their worker did (they kill their engines and simulations)
        p.join(timeout=30)
    if scfg is not None:  # FIFO pairs of helpers that did not get to clean up themselves
        shutil.rmtree(scfg.fifo_root, ignore_errors=True)


if __name__ == "__main__":
    main()
