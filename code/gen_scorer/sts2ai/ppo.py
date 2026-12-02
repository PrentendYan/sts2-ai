# -*- coding: utf-8 -*-
"""PPO v1. Workers: one sts2-cli env + CPU policy copy each. Learner: GPU.

Curriculum: episode is cut when the run reaches act > act_cap (counted as a clear).
Training seeds are "train_*"; seeds starting with "eval_" are only used by Actor.evaluate.
"""

import argparse
import collections
import hashlib
import json
import multiprocessing as mp
import os
import random
import time

import numpy as np
import torch

from sts2ai.actions import legal_actions
from sts2ai.death_rec import DeathRec
from sts2ai.env import EngineError, Sts2Env
import sts2ai.env as _env
from sts2ai.model import Net, load_compat, same_shapes
from sts2ai.obs import OBS_KEYS, depth_of, encode

# discount / GAE lambda; STS2_GAMMA / STS2_LAM override them (read at import, so the learner and its forked
# workers - returns, restart episodes, privileged-critic targets - all use the same values)
GAMMA = float(os.environ.get("STS2_GAMMA") or 0.999)
LAM = float(os.environ.get("STS2_LAM") or 0.95)
# reward for winning the run (act-clear under a curriculum cap stays 1.0)
WIN_BONUS = float(os.environ.get("STS2_WIN_BONUS", "1.0"))
MAX_EP_STEPS = 3000
# Failure-driven replay restarts, training only (see Restarts). Off when STS2_RESTART_FRAC is unset or 0.
RESTART_FRAC = float(os.environ.get("STS2_RESTART_FRAC") or 0)
RESTART_STORE = int(os.environ.get("STS2_RESTART_STORE") or 64)  # stored scratch runs per worker
RESTART_HIST = int(os.environ.get("STS2_RESTART_HIST") or 300)  # lost scratch runs in the histogram
RESTART_MIN_HIST = int(os.environ.get("STS2_RESTART_MIN_HIST") or 10)
# restart point options, drawn uniformly. N: entry of the floor N floor-entries before the target floor
# (0 = the target floor itself, e.g. just before the boss fight); act: first floor of the target's act
# (act 1: 6 floors back)
RESTART_POINTS = (os.environ.get("STS2_RESTART_POINTS") or "0,3,act").split(",")
# Act-3 boss bonus "b1,b2" (training reward only; unset = off): b1 when an act-3 boss that is not the last one is
# beaten (A10's first, credited at the next floor entry) and on victory below A10; b2 on victory at A10+.
A3B = [float(x) for x in (os.environ.get("STS2_A3BOSS_BONUS") or "0,0").split(",")]
A3B_ON = any(A3B)
# STS2_REWARD=paper: arXiv 2611.12088 reward terms instead of depth/17 + 0.1 x HP change (training reward only):
# +0.01 per new floor, +0.02 per elite and +0.1 per boss left alive (every boss, incl. the last one on victory),
# STS2_WIN_BONUS on victory (set 1), -0.1 on any other real ending (death, repeat_loop, max_steps; engine errors
# truncate without it), plus the potential term 0.1 x (gamma x HP fraction after - HP fraction before), 0 after an end.
PAPER_R = os.environ.get("STS2_REWARD") == "paper"
# Restart weighting (unset = uniform over the failure histogram, as before). Region weight = histogram count
# x RESTART_A3_W (act-3 regions) x RESTART_BOSS_W (boss regions); inside a boss region the stored run is drawn
# with weight STS2_RESTART_BOSSES ("name:w,..." matched as a substring of the lower-case alphanumeric enemy names
# at the boss-floor entry, max over matches, else 1) x RESTART_BOSS2_W when the target is the 2nd act-3 boss.
RESTART_A3_W = float(os.environ.get("STS2_RESTART_A3_W") or 1)
RESTART_BOSS_W = float(os.environ.get("STS2_RESTART_BOSS_W") or 1)
RESTART_BOSS2_W = float(os.environ.get("STS2_RESTART_BOSS2_W") or 1)
RESTART_BOSSES = {k: float(v) for k, v in (x.split(":") for x in (os.environ.get("STS2_RESTART_BOSSES") or "").split(",") if x)}
RESTART_RW_ON = RESTART_A3_W != 1 or RESTART_BOSS_W != 1 or RESTART_BOSS2_W != 1 or bool(RESTART_BOSSES)


def _hp_frac(state):
    p = state.get("player") or {}
    return float(p.get("hp") or 0) / max(float(p.get("max_hp") or 1), 1.0)


def _act_of(state):
    return int((state.get("context") or {}).get("act") or 1)


def _loop_key(d, a, nxt):
    pl = nxt.get("player") or {}
    return (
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
        pl.get("block"),
        len(pl.get("potions") or []),
        nxt.get("draw_pile_count"),
        nxt.get("discard_pile_count"),
    )


def _sig(state):
    return hashlib.md5(json.dumps(state, sort_keys=True).encode()).hexdigest()


def _region(state):
    """Failure-histogram bucket: act + floor band, boss floors separate."""
    ctx = state.get("context") or {}
    floor = int(ctx.get("floor") or 0)
    if ctx.get("room_type") == "Boss":
        band = "boss"
    else:
        band = "f01-06" if floor <= 6 else "f07-12" if floor <= 12 else "f13+"
    return "a%d-%s" % (int(ctx.get("act") or 1), band)


def _boss_key(state):
    """Boss rooms: '+'-joined lower-case alphanumeric enemy names (player-visible); else None."""
    if (state.get("context") or {}).get("room_type") != "Boss":
        return None
    return "+".join(sorted("".join(c for c in str(e.get("name") or "?").lower() if c.isalnum())
                           for e in state.get("enemies") or [])) or "?"


def _floor_room(state):
    ctx = state.get("context") or {}
    return int(ctx.get("act") or 1), ctx.get("room_type")


def _rw_region(region):
    return (RESTART_A3_W if region.startswith("a3-") else 1.0) * (RESTART_BOSS_W if region.endswith("-boss") else 1.0)


def _rw_run(run, region):
    ms = [m for m in run["marks"] if m["region"] == region]
    w = max([v for k, v in RESTART_BOSSES.items() if k in (ms[-1].get("boss") or "")] or [1.0])
    return w * (RESTART_BOSS2_W if region == "a3-boss" and len({m["depth"] for m in ms}) > 1 else 1.0)


class Restarts:
    """Failure-driven replay restarts for one Actor (training only).

    Logs the worker's own from-scratch training runs: seed, ascension, every action sent to the engine
    (with whether the engine rejected it), and at each floor entry a marker (action index, act, floor,
    depth, region, state hash, guard state). Complete scratch runs that are lost feed a failure histogram
    (region of the final state); restarted episodes never do. With probability RESTART_FRAC a new training
    episode is a restart: region ~ histogram, a stored run that reached the region, a restart point at or
    before it; seed + action prefix are re-sent with start_run/action only (no policy, no transitions), the
    state hash is checked, and the episode continues from there under the current policy. A mismatch or
    engine error drops that stored run and the caller starts a normal from-scratch episode.
    """

    def __init__(self, wid):
        self.rng = random.Random(7000 + wid)
        self.store = collections.deque(maxlen=RESTART_STORE)
        self.hist = collections.deque(maxlen=RESTART_HIST)
        self.cur = None  # log of the scratch run in progress
        self.ep = None  # restart info of the restarted episode in progress
        self.st = collections.Counter()

    def begin_scratch(self, seed, asc):
        assert seed.startswith("train_")
        self.cur, self.ep = {"seed": seed, "asc": asc, "acts": [], "marks": []}, None

    def log(self, actor, st, a, nxt, err):
        run = self.cur
        if run is None:
            return
        run["acts"].append((a, err))
        if err or nxt.get("decision") == "game_over" or depth_of(nxt) <= depth_of(st):
            return
        ctx = nxt.get("context") or {}
        run["marks"].append(
            {
                "i": len(run["acts"]),
                "act": int(ctx.get("act") or 1),
                "depth": depth_of(nxt),
                "region": _region(nxt),
                "sig": _sig(nxt),
                "guard": (actor.ep_steps, actor.repeat, actor.last_key, list(actor.noop_ban)),
                "boss": _boss_key(nxt),
            }
        )

    def end_episode(self, actor, info):
        st = actor.state or {}
        if self.ep is not None:
            info.update(self.ep)
            info["restart"], info["rs_end"] = True, _region(st)
        else:
            info["restart"], info["region"] = False, _region(st)
            run = self.cur
            if run is not None and not info["status"].startswith("crash"):
                if not info["clear"]:
                    self.hist.append(info["region"])
                if run["marks"]:
                    run["regions"] = {m["region"] for m in run["marks"]}
                    self.store.append(run)
        self.cur, self.ep = None, None

    def _pick(self):
        if len(self.hist) < RESTART_MIN_HIST:
            return None
        if RESTART_RW_ON:
            h = list(self.hist)
            region = self.rng.choices(h, weights=[_rw_region(x) for x in h])[0]
        else:
            region = self.rng.choice(list(self.hist))  # proportional to where scratch runs are lost
        cands = [r for r in self.store if region in r["regions"]]
        if not cands:
            return None
        if RESTART_RW_ON and region.endswith("-boss"):
            run = self.rng.choices(cands, weights=[_rw_run(r, region) for r in cands])[0]
        else:
            run = self.rng.choice(cands)
        marks = run["marks"]
        t = max(k for k, m in enumerate(marks) if m["region"] == region)
        opt = self.rng.choice(RESTART_POINTS)
        if opt == "act" and marks[t]["act"] > 1:
            j = min(k for k, m in enumerate(marks) if m["act"] == marks[t]["act"])
        else:
            j = max(t - (6 if opt == "act" else int(opt)), 0)
        return run, marks[j], region, opt

    def maybe_restart(self, actor):
        assert not actor.in_eval, "evaluation never restarts"
        if self.rng.random() >= RESTART_FRAC:
            return False
        pick = self._pick()
        if pick is None:
            self.st["no_candidate"] += 1
            return False
        run, m, region, opt = pick
        assert run["seed"].startswith("train_")
        self.st["attempt"] += 1
        t0 = time.time()
        actor.asc = run["asc"]
        ok, st = True, None
        try:
            actor._start(run["seed"])
            st = actor.state
            pre = run["acts"][: m["i"]]
            if _env.FAST_REPLAY and pre:  # one round trip (engine replay_prefix); same checks as the loop below
                errs, last = actor.env.replay_prefix([x for x, _ in pre])
                if len(errs) != len(pre) or any(e != err for e, (_, err) in zip(errs, pre)):
                    ok = False
                elif last is not None:
                    st = last
            else:
                for a, err in pre:
                    nxt = actor.env.step(a)
                    if (nxt.get("type") == "error") != err:
                        ok = False
                        break
                    if not err:
                        st = nxt
        except (EngineError, RuntimeError):
            actor.env.close()
            ok = False
        ok = ok and _sig(st) == m["sig"]
        self.st["replay_steps"] += m["i"]
        self.st["replay_secs"] += time.time() - t0
        if not ok:
            self.st["mismatch"] += 1
            self.store = collections.deque((r for r in self.store if r is not run), maxlen=RESTART_STORE)
            actor.state = None
            return False
        actor.state, actor.banned = st, []
        actor.ep_steps, actor.repeat, actor.last_key, nb = m["guard"]
        actor.noop_ban = list(nb)
        actor.a3b_reset()
        self.cur = None
        self.ep = {"rs_region": region, "rs_point": opt, "rs_depth": m["depth"], "rs_replay": m["i"]}
        if RESTART_RW_ON and region.endswith("-boss"):
            ms = [x for x in run["marks"] if x["region"] == region]
            self.ep["rs_boss"] = (ms[-1].get("boss") or "?") + ("#2" if len({x["depth"] for x in ms}) > 1 and region == "a3-boss" else "")
        return True

    def pop_stats(self, n_trans, n_rs):
        s = dict(self.st)
        s.update(kind="rs_stats", trans=n_trans, trans_rs=n_rs)
        self.st = collections.Counter()
        return s


class Actor:
    def __init__(self, wid, act_cap, reuse, asc_levels=(0,), eval_asc=0):
        self.wid = wid
        self.act_cap = act_cap
        # stagger process recycling across workers so they do not all respawn in the same iteration
        self.env = Sts2Env(reuse_runs=reuse + (wid * 37) % max(reuse, 1))
        self.asc_levels, self.eval_asc, self.asc = list(asc_levels), eval_asc, 0
        self.noop_ban = []
        self.net = Net()
        self.net.train(False)
        self.rng = random.Random(1000 + wid)
        self.n_ep = 0
        self.state = None
        self.banned = []
        self.ep_steps = 0
        self.last_key, self.repeat = None, 0
        self.in_eval = False
        self.rec = None  # DeathRec of the eval run in progress (evaluation only)
        self.rs = Restarts(wid) if RESTART_FRAC > 0 else None
        self.seed = None
        self.room_at_entry, self.ep_a3b = None, [0, 0]  # act-3 boss bonus bookkeeping (A3B_ON only)

    def a3b_reset(self):
        """Episode (re)start: room of the current floor and per-episode act-3 boss bonus counts."""
        if A3B_ON or PAPER_R:
            self.room_at_entry, self.ep_a3b = _floor_room(self.state), [0, 0]

    def _abn(self, d, timeout=False):
        """Details of an abnormal ending (built only then); the learner writes them to abnormal.jsonl."""
        lc = self.env.last_cmd or {}
        last = lc.get("action") or lc.get("cmd")
        return {"t": time.time(), "wid": self.wid, "seed": self.seed, "char": self.env.character, "asc": self.asc,
                "decision": d, "last_action": last, "last_args": lc.get("args"),
                "engine_runs": self.env._runs_in_proc, "timeout_cmd": last if timeout else None}

    def load(self, sd):
        self.net.load_state_dict({k: torch.from_numpy(v) for k, v in sd.items()})

    def _start(self, seed):
        self.state = None
        self.banned, self.ep_steps, self.last_key, self.repeat = [], 0, None, 0
        self.noop_ban = []
        self.env.ascension = self.asc
        self.seed = seed
        for _ in range(3):
            try:
                st = self.env.reset(seed)
                if st.get("type") != "error":
                    self.state = st
                    self.a3b_reset()
                    return
            except EngineError:
                pass
            self.env.close()
        raise RuntimeError("cannot start run")

    def _new_train_episode(self):
        if self.rs is not None and self.rs.maybe_restart(self):
            return
        self.n_ep += 1
        seed = "train_w%d_%d" % (self.wid, self.n_ep)
        assert not seed.startswith("eval_")
        self.asc = self.rng.choice(self.asc_levels)
        self._start(seed)
        if self.rs is not None:
            self.rs.begin_scratch(seed, self.asc)

    def _policy(self, obs, greedy):
        with torch.no_grad():
            t = {k: torch.from_numpy(obs[k]).unsqueeze(0) for k in OBS_KEYS}
            logits, v = self.net(**t)
            logits = logits[0]
            if greedy:
                a = int(torch.argmax(logits))
                return a, 0.0, float(v[0])
            dist = torch.distributions.Categorical(logits=logits)
            a = dist.sample()
            return int(a), float(dist.log_prob(a)), float(v[0])

    def _step(self, greedy):
        """One decision. Returns (rec, reward, done, info); rec is None when no transition is recorded."""
        st = self.state
        d = st.get("decision", "")
        acts = [a for a in legal_actions(st, self.rng) if a not in self.banned]
        if len(acts) > 1 and self.noop_ban:
            acts = [a for a in acts if a not in self.noop_ban] or acts
        if not acts:
            return (
                None,
                0.0,
                True,
                {"status": "no_legal:" + d, "depth": depth_of(st), "clear": False, "abn": self._abn(d)},
            )
        single = len(acts) == 1  # forced move: no policy call, not a learning transition
        if single:
            obs, a_idx, logp, v = None, 0, 0.0, 0.0
        else:
            obs = encode(st, acts, self.asc)
            a_idx, logp, v = self._policy(obs, greedy)
        a = acts[a_idx]
        try:
            nxt = self.env.step(a)
        except EngineError as e:
            abn = self._abn(d, timeout=str(e) == "timeout")
            self.env.close()
            if self.rs is not None:
                self.rs.cur = None
            return (
                None,
                0.0,
                True,
                {"status": "crash:" + str(e), "depth": depth_of(st), "clear": False, "abn": abn},
            )
        if nxt.get("type") == "error":
            self.banned.append(a)
            if self.rs is not None:
                self.rs.log(self, st, a, nxt, True)
            if len(self.banned) > 30:
                return (
                    None,
                    0.0,
                    True,
                    {
                        "status": "error_loop:" + d,
                        "depth": depth_of(st),
                        "clear": False,
                        "abn": self._abn(d),
                    },
                )
            return None, 0.0, False, None
        self.banned = []
        if self.rec is not None:
            self.rec.step(st, a, nxt)
        self.ep_steps += 1
        key = _loop_key(d, a, nxt)
        skey = key[:1] + key[2:]  # state after the step, ignoring which action was taken
        self.repeat = self.repeat + 1 if skey == self.last_key else 0
        self.last_key = skey
        # an action that left the visible state unchanged is not offered again until the state changes
        self.noop_ban = self.noop_ban + [a] if self.repeat >= 1 else []
        if PAPER_R:
            r = 0.0
            if nxt.get("decision") != "game_over" and depth_of(nxt) > depth_of(st):
                rt = self.room_at_entry[1] if self.room_at_entry else None
                r = 0.01 + (0.02 if rt == "Elite" else 0.1 if rt == "Boss" else 0.0)
                if not A3B_ON:  # A3B_ON keeps room_at_entry current itself below
                    self.room_at_entry = _floor_room(nxt)
        else:
            r = (depth_of(nxt) - depth_of(st)) / 17.0 + 0.1 * (_hp_frac(nxt) - _hp_frac(st))
            r = max(min(r, 2.0), -2.0)
        done, info = False, None
        if A3B_ON and not self.in_eval:
            if nxt.get("decision") == "game_over":
                if nxt.get("victory"):  # the last act-3 boss
                    k = 1 if self.asc >= 10 else 0
                    r += A3B[k]
                    self.ep_a3b[k] += 1
            elif depth_of(nxt) > depth_of(st):
                if self.room_at_entry == (3, "Boss"):  # left an act-3 boss room alive: a non-last act-3 boss
                    r += A3B[0]
                    self.ep_a3b[0] += 1
                self.room_at_entry = _floor_room(nxt)
        if nxt.get("decision") == "game_over":
            done = True
            win = bool(nxt.get("victory"))
            if win:
                r += WIN_BONUS
            if PAPER_R:
                r += 0.1 if win else -0.1  # the last boss kill / death
            info = {
                "status": "ok",
                "depth": depth_of(nxt),
                "clear": win or _act_of(nxt) > self.act_cap,
                "victory": win,
            }
        elif _act_of(nxt) > self.act_cap:
            done = True
            r += 1.0
            info = {
                "status": "ok",
                "depth": depth_of(nxt),
                "clear": True,
                "victory": False,
            }
        elif self.repeat >= 20:
            done, info = (
                True,
                {
                    "status": "repeat_loop:" + d + "/" + a["action"],
                    "depth": depth_of(nxt),
                    "clear": False,
                    "abn": self._abn(d),
                },
            )
        elif self.ep_steps >= MAX_EP_STEPS:
            done, info = (
                True,
                {"status": "max_steps", "depth": depth_of(nxt), "clear": False, "abn": self._abn(d)},
            )
        if PAPER_R:
            if done and (info["status"] == "max_steps" or info["status"].startswith("repeat_loop")):
                r -= 0.1  # cut-offs end as losses
            r += 0.1 * (GAMMA * (0.0 if done else _hp_frac(nxt)) - _hp_frac(st))
        if self.rs is not None:
            self.rs.log(self, st, a, nxt, False)
        if done and A3B_ON and not self.in_eval:
            info["a3b"] = list(self.ep_a3b)
        self.state = nxt
        return (None if single else (obs, a_idx, logp, v)), r, done, info

    def rollout(self, T):
        buf = {k: [] for k in OBS_KEYS}
        acts, logps, vals, rews, dones, eps = [], [], [], [], [], []
        n_rs = 0  # learning transitions recorded inside restarted episodes
        if self.state is None:
            self._new_train_episode()
        while len(acts) < T:
            rec, r, done, info = self._step(False)
            if rec is not None:
                obs, a_idx, logp, v = rec
                for k in OBS_KEYS:
                    buf[k].append(obs[k])
                acts.append(a_idx)
                logps.append(logp)
                vals.append(v)
                rews.append(r)
                dones.append(done)
                if self.rs is not None and self.rs.ep is not None:
                    n_rs += 1
            elif dones and not dones[-1]:
                # forced or unrecorded step: its outcome belongs to the last decision of this episode
                rews[-1] += r
                if done:
                    dones[-1] = True
            if done:
                info["steps"] = self.ep_steps
                info["act"] = _act_of(self.state) if self.state else 1
                if self.rs is not None:
                    self.rs.end_episode(self, info)
                eps.append(info)
                self._new_train_episode()
        # play out forced moves that follow the last decision so their rewards are not lost
        while not dones[-1]:
            la = [a for a in legal_actions(self.state, self.rng) if a not in self.banned]
            if len(la) != 1:
                break
            rec, r, done, info = self._step(False)
            if rec is not None:
                break
            rews[-1] += r
            if done:
                dones[-1] = True
                info["steps"] = self.ep_steps
                info["act"] = _act_of(self.state) if self.state else 1
                if self.rs is not None:
                    self.rs.end_episode(self, info)
                eps.append(info)
                self._new_train_episode()
        last_v = 0.0
        if not dones[-1]:
            st = self.state
            la = [a for a in legal_actions(st, self.rng) if a not in self.banned] or [
                {"action": "proceed"}
            ]
            last_v = self._policy(encode(st, la, self.asc), True)[2]
        n = len(acts)
        adv = np.zeros(n, dtype=np.float32)
        g, nv = 0.0, last_v
        for t in range(n - 1, -1, -1):
            nd = 0.0 if dones[t] else 1.0
            delta = rews[t] + GAMMA * nv * nd - vals[t]
            g = delta + GAMMA * LAM * nd * g
            adv[t] = g
            nv = vals[t]
        out = {k: np.stack(buf[k]) for k in OBS_KEYS}
        out["act"] = np.array(acts, dtype=np.int64)
        out["logp"] = np.array(logps, dtype=np.float32)
        out["adv"] = adv
        out["ret"] = adv + np.array(vals, dtype=np.float32)
        if self.rs is not None:
            eps.append(self.rs.pop_stats(n, n_rs))
        return out, eps

    def evaluate(self, seeds):
        """Greedy evaluation from scratch. Never restarts, never logs runs for restarts."""
        if self.rs is not None:
            self.rs.cur = self.rs.ep = None  # the interrupted training run is incomplete: dropped
        self.in_eval = True
        try:
            return self._evaluate(seeds)
        finally:
            self.in_eval = False
            self.rec = None

    def _evaluate(self, seeds):
        res = []
        for s in seeds:
            assert s.startswith("eval_")
            self.asc = self.eval_asc
            try:
                self._start(s)
            except RuntimeError:
                res.append(
                    {
                        "seed": s,
                        "status": "crash:start",
                        "depth": 0,
                        "clear": False,
                        "steps": 0,
                        "end_kind": "abnormal",
                        "abn": self._abn(None),
                    }
                )
                continue
            self.rec = DeathRec(self.state)
            while True:
                rec, r, done, info = self._step(True)
                if done:
                    info["seed"] = s
                    info["act"] = _act_of(self.state) if self.state else 1
                    info["steps"] = self.ep_steps
                    info.update(self.rec.finish(info, self.state))
                    res.append(info)
                    break
            if info["status"] != "ok":
                self.env.close()
        self.state = None
        return res


def worker_main(wid, conn, act_cap, reuse, asc_levels=(0,), eval_asc=0):
    torch.set_num_threads(1)
    os.nice(19)
    actor = Actor(wid, act_cap, reuse, asc_levels, eval_asc)
    while True:
        msg = conn.recv()
        if msg[0] == "stop":
            actor.env.close()
            return
        try:
            actor.load(msg[1])
            if msg[0] == "rollout":
                conn.send(("ok", actor.rollout(msg[2])))
            else:
                conn.send(("ok", actor.evaluate(msg[2])))
        except Exception as e:
            actor.env.close()
            actor.state = None
            conn.send(("err", repr(e)[:300]))


def log_abnormal(out_dir, eps, it, phase):
    """Append one JSON line per abnormal episode (status != "ok") to <out_dir>/abnormal.jsonl and drop the
    per-episode "abn" details from eps. Only abnormal episodes cost anything; summarize() is unaffected."""
    rows = []
    for e in eps:
        ab = e.pop("abn", None) or {}
        if e.get("status", "ok") == "ok":
            continue
        t = ab.get("t") or time.time()
        rows.append({
            "time": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(t)), "ts": round(t, 3), "iter": it,
            "phase": phase, "wid": ab.get("wid"), "seed": ab.get("seed", e.get("seed")),
            "char": ab.get("char", e.get("char")), "asc": ab.get("asc", e.get("asc")), "status": e["status"],
            "decision": ab.get("decision"), "last_action": ab.get("last_action"), "last_args": ab.get("last_args"),
            "engine_runs": ab.get("engine_runs"), "timeout_cmd": ab.get("timeout_cmd"), "steps": e.get("steps"),
        })
    if rows:
        with open(os.path.join(out_dir, "abnormal.jsonl"), "a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
    return len(rows)


def summarize(eps):
    n = max(len(eps), 1)
    bad = {}
    for e in eps:
        if e["status"] != "ok":
            k = e["status"].split(":")[0]
            bad[k] = bad.get(k, 0) + 1
    return {
        "n": len(eps),
        "clear_cap": round(sum(1 for e in eps if e["clear"]) / n, 4),
        "to_act2": round(sum(1 for e in eps if e.get("act", 1) >= 2) / n, 4),
        "to_act3": round(sum(1 for e in eps if e.get("act", 1) >= 3) / n, 4),
        "victory": round(sum(1 for e in eps if e.get("victory")) / n, 4),
        "depth_mean": round(sum(e["depth"] for e in eps) / n, 2),
        "steps_mean": round(sum(e["steps"] for e in eps) / n, 1),
        "not_ok": bad,
    }


def split_restart(eps):
    """(episodes, per-worker restart stats rows). Without restarts: (eps, [])."""
    return [e for e in eps if e.get("kind") != "rs_stats"], [
        e for e in eps if e.get("kind") == "rs_stats"
    ]


class RestartLog:
    """Trainer-side restart report. Scratch statistics (train_recent) exclude restarted episodes."""

    def __init__(self):
        self.cum, self.it, self.recent = collections.Counter(), collections.Counter(), []

    def add(self, eps, stats):
        self.recent = (self.recent + [e for e in eps if e.get("restart")])[-2000:]
        self.it = collections.Counter()
        for s in stats:
            self.it.update({k: v for k, v in s.items() if k != "kind"})
        self.cum.update(self.it)

    def summary(self, recent_scratch):
        c, rs = self.cum, self.recent
        att = max(c["attempt"], 1)

        def dist(xs):
            cnt = collections.Counter(xs)
            return {k: round(v / max(len(xs), 1), 3) for k, v in sorted(cnt.items())}

        s = summarize(rs) if rs else {"n": 0}
        lost = [e for e in recent_scratch if "region" in e and not e["clear"] and e["status"] == "ok"]
        s.update(
            {
                "trans_share_iter": round(self.it["trans_rs"] / max(self.it["trans"], 1), 4),
                "attempts": c["attempt"],
                "mismatch": c["mismatch"],
                "mismatch_rate": round(c["mismatch"] / att, 4),
                "no_candidate": c["no_candidate"],
                "replay_steps_mean": round(c["replay_steps"] / att, 1),
                "replay_secs_mean": round(c["replay_secs"] / att, 3),
                "fail_hist": dist([e["region"] for e in lost]),
                "restart_regions": dist([e["rs_region"] for e in rs]),
                "restart_points": dist([e["rs_point"] for e in rs]),
                "restart_end": dist([e["rs_end"] for e in rs]),
            }
        )
        if any("rs_boss" in e for e in rs):
            s["restart_bosses"] = dist([e["rs_boss"] for e in rs if "rs_boss" in e])
        return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=24)
    ap.add_argument("--T", type=int, default=512)
    ap.add_argument("--iters", type=int, default=100000)
    ap.add_argument("--act_cap", type=int, default=1)
    ap.add_argument("--ascensions", default="0")
    ap.add_argument("--eval_asc", type=int, default=0)
    ap.add_argument("--reuse", type=int, default=200)
    ap.add_argument("--eval_every", type=int, default=50)
    ap.add_argument("--ckpt_every", type=int, default=25)
    ap.add_argument("--eval_n", type=int, default=1000)
    ap.add_argument("--out", default="runs/ppo_v1")
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--ent", type=float, default=0.01)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--mb", type=int, default=2048)
    ap.add_argument("--resume", default="")
    a = ap.parse_args()
    asc_levels = tuple(int(x) for x in a.ascensions.split(","))
    os.makedirs(a.out, exist_ok=True)
    ctx = mp.get_context("fork")
    conns, procs = [], []
    for w in range(a.procs):
        pc, cc = ctx.Pipe()
        p = ctx.Process(
            target=worker_main, args=(w, cc, a.act_cap, a.reuse, asc_levels, a.eval_asc), daemon=True
        )
        p.start()
        conns.append(pc)
        procs.append(p)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = Net().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=a.lr, eps=1e-5)
    it0, total = 0, 0
    if a.resume:
        ck = torch.load(a.resume, map_location=dev)
        load_compat(net, ck["net"])
        if "opt" in ck and same_shapes(net, ck["net"]):
            opt.load_state_dict(ck["opt"])
        it0, total = ck["iter"], ck["steps"]
    eval_seeds = ["eval_%05d" % i for i in range(a.eval_n)]
    log = open(os.path.join(a.out, "log.jsonl"), "a")
    recent = []
    rslog = RestartLog()

    def weights():
        return {k: v.detach().cpu().numpy() for k, v in net.state_dict().items()}

    def gather(kind, payloads):
        sd = weights()
        for c, pl in zip(conns, payloads):
            c.send((kind, sd, pl))
        outs, errs = [], 0
        for c in conns:
            st, val = c.recv()
            if st == "ok":
                outs.append(val)
            else:
                errs += 1
                print("WORKER_ERR", val, flush=True)
        return outs, errs

    def run_eval_point(it):
        t0 = time.time()
        outs, errs = gather(
            "evaluate", [eval_seeds[w :: a.procs] for w in range(a.procs)]
        )
        res = [r for o in outs for r in o]
        log_abnormal(a.out, res, it, "eval")
        s = summarize(res)
        s.update(
            {
                "kind": "eval",
                "iter": it,
                "steps": total,
                "secs": round(time.time() - t0, 1),
                "worker_errs": errs,
            }
        )
        with open(os.path.join(a.out, "eval_it%05d.jsonl" % it), "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        log.write(json.dumps(s) + "\n")
        log.flush()
        print("EVAL", json.dumps(s), flush=True)

    for it in range(it0 + 1, a.iters + 1):
        t0 = time.time()
        outs, errs = gather("rollout", [a.T] * a.procs)
        t_roll = time.time() - t0
        eps, rs_stats = split_restart([e for o in outs for e in o[1]])
        log_abnormal(a.out, eps, it, "train")
        recent = (recent + [e for e in eps if not e.get("restart")])[-2000:]
        if rs_stats:
            rslog.add(eps, rs_stats)
        data = {
            k: torch.from_numpy(np.concatenate([o[0][k] for o in outs])).to(dev)
            for k in OBS_KEYS + ["act", "logp", "adv", "ret"]
        }
        n = data["act"].shape[0]
        total += n
        adv = data["adv"]
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)
        stats = {"pl": 0.0, "vl": 0.0, "ent": 0.0, "kl": 0.0, "nb": 0}
        net.train(True)
        for _ in range(a.epochs):
            perm = torch.randperm(n, device=dev)
            for i in range(0, n, a.mb):
                ix = perm[i : i + a.mb]
                logits, v = net(*[data[k][ix] for k in OBS_KEYS])
                dist = torch.distributions.Categorical(logits=logits)
                lp = dist.log_prob(data["act"][ix])
                ratio = torch.exp(lp - data["logp"][ix])
                ad = adv[ix]
                pl = -torch.min(ratio * ad, torch.clamp(ratio, 0.8, 1.2) * ad).mean()
                vl = 0.5 * (v - data["ret"][ix]).pow(2).mean()
                ent = dist.entropy().mean()
                loss = pl + 0.5 * vl - a.ent * ent
                opt.zero_grad()
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 0.5)
                opt.step()
                stats["pl"] += pl.item()
                stats["vl"] += vl.item()
                stats["ent"] += ent.item()
                stats["kl"] += float((data["logp"][ix] - lp).mean())
                stats["nb"] += 1
        net.train(False)
        nb = max(stats.pop("nb"), 1)
        row = {
            "kind": "train",
            "iter": it,
            "steps": total,
            "sps": round(n / (time.time() - t0), 1),
            "t_roll": round(t_roll, 1),
            "worker_errs": errs,
            "train_recent": summarize(recent),
        }
        if rs_stats:
            row["restart"] = rslog.summary(recent)
        row.update({k: round(v / nb, 4) for k, v in stats.items()})
        log.write(json.dumps(row) + "\n")
        log.flush()
        if it % 5 == 0 or it <= 3:
            print("TRAIN", json.dumps(row), flush=True)
        if it % a.ckpt_every == 0 and it % a.eval_every != 0:
            # rolling checkpoint so a restart never loses more than ckpt_every iterations
            tmp = os.path.join(a.out, "ckpt_latest.tmp")
            torch.save({"net": net.state_dict(), "opt": opt.state_dict(), "iter": it, "steps": total}, tmp)
            os.replace(tmp, os.path.join(a.out, "ckpt_latest.pt"))
        if it % a.eval_every == 0:
            torch.save(
                {
                    "net": net.state_dict(),
                    "opt": opt.state_dict(),
                    "iter": it,
                    "steps": total,
                },
                os.path.join(a.out, "ckpt_it%05d.pt" % it),
            )
            run_eval_point(it)
    for c in conns:
        c.send(("stop",))


if __name__ == "__main__":
    main()
