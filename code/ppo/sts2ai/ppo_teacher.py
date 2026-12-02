# -*- coding: utf-8 -*-
"""Teacher-in-the-loop PPO.

Every combat decision (decision == "combat_play", and card_select inside a combat room) is
played by the CombatSolver teacher (TeacherEnv.teacher_action) and is NOT a learning
transition. The policy chooses and learns every non-combat decision.

Reward credit: rewards produced by teacher-played (or fallback) steps are added to the most
recent learner transition of the same episode, so GAE sees the outcome of the preceding
map / card / event choice. A rollout always continues past its T-th transition until the
next learner decision (or episode end), so no teacher reward is lost at a rollout boundary.

Teacher failure (null action / error / its action rejected): the policy's own action is used
for that step (not recorded), and reset:true is sent on the next teacher call.

The teacher sees hidden RNG: it is only allowed on seeds that do not start with "eval_".
Training seeds are "tteach_*", periodic check seeds are "tval_*".
"""

import argparse
import json
import multiprocessing as mp
import os
import time

import numpy as np
import torch

from sts2ai.actions import legal_actions
from sts2ai.env import EngineError
from sts2ai.model import Net, load_compat
from sts2ai.model import same_shapes
from sts2ai.obs import OBS_KEYS, depth_of, encode
from sts2ai.ppo import (
    GAMMA,
    LAM,
    MAX_EP_STEPS,
    Actor,
    _act_of,
    _hp_frac,
    _loop_key,
    summarize,
)
from sts2ai.teacher_env import TeacherEnv

COMBAT_ROOMS = {"Monster", "Elite", "Boss"}
TSTAT_KEYS = (
    "teacher_calls",
    "teacher_fallbacks",
    "teacher_exec_errors",
    "cs_calls",
    "cs_fallbacks",
)


def _is_combat(st):
    d = st.get("decision", "")
    room = (st.get("context") or {}).get("room_type")
    return d == "combat_play" or (d == "card_select" and room in COMBAT_ROOMS)


class TeacherActor(Actor):
    def __init__(self, wid, act_cap, reuse, budget_ms, asc_levels=(0,), eval_asc=0):
        super().__init__(wid, act_cap, reuse, asc_levels, eval_asc)
        self.env = TeacherEnv(
            reuse_runs=reuse, timeout=max(120.0, budget_ms / 1000.0 * 6 + 90)
        )
        self.budget_ms = budget_ms
        self.force_reset = False
        self.tstats = {k: 0 for k in TSTAT_KEYS}

    def _start(self, seed):
        assert not seed.startswith("eval_"), "teacher never runs on eval_ seeds"
        self.force_reset = False
        super()._start(seed)

    def _new_train_episode(self):
        self.n_ep += 1
        seed = "tteach_w%d_%d_%d" % (self.wid, os.getpid(), self.n_ep)
        self.asc = self.rng.choice(self.asc_levels)
        self._start(seed)

    def evaluate(self, seeds):
        raise RuntimeError(
            "pure-policy eval_ seeds are evaluated with eval_ckpt.py, not here"
        )

    def _teacher_choice(self, st, d):
        """Returns the teacher's action or None (fallback)."""
        teach = self.env.teacher_action(self.budget_ms, reset=self.force_reset)
        self.force_reset = False
        cs = d != "combat_play"
        self.tstats["cs_calls" if cs else "teacher_calls"] += 1
        if teach.get("type") == "teacher" and teach.get("action"):
            a = {"action": teach["action"]}
            if teach.get("args"):
                a["args"] = teach["args"]
            return a
        self.tstats["cs_fallbacks" if cs else "teacher_fallbacks"] += 1
        return None

    def _step(self, greedy):
        """One decision. Returns (rec, reward, done, info); rec is None for teacher/fallback/error steps."""
        st = self.state
        d = st.get("decision", "")
        acts = [a for a in legal_actions(st, self.rng) if a not in self.banned]
        combat = _is_combat(st)
        if not combat and len(acts) > 1 and self.noop_ban:
            acts = [a for a in acts if a not in self.noop_ban] or acts
        if not acts:
            return (
                None,
                0.0,
                True,
                {"status": "no_legal:" + d, "depth": depth_of(st), "clear": False},
            )
        src, a, obs = "policy", None, None
        try:
            if combat and not self.banned:
                a = self._teacher_choice(st, d)
                if a is not None:
                    src = "teacher"
            if a is None:
                obs = encode(st, acts, self.asc)
                a_idx, logp, v = self._policy(obs, greedy)
                a = acts[a_idx]
                if combat:
                    src = "fallback"
                    self.force_reset = True  # live game left the solver's route
            nxt = self.env.step(a)
        except EngineError as e:
            self.env.close()
            return (
                None,
                0.0,
                True,
                {"status": "crash:" + str(e), "depth": depth_of(st), "clear": False},
            )
        if nxt.get("type") == "error":
            if src == "teacher":
                self.tstats["teacher_exec_errors"] += 1
                self.tstats[
                    "teacher_fallbacks" if d == "combat_play" else "cs_fallbacks"
                ] += 1
            if combat:
                self.force_reset = True
            self.banned.append(a)
            if len(self.banned) > 30:
                return (
                    None,
                    0.0,
                    True,
                    {
                        "status": "error_loop:" + d,
                        "depth": depth_of(st),
                        "clear": False,
                    },
                )
            return None, 0.0, False, None
        self.banned = []
        self.ep_steps += 1
        key = _loop_key(d, a, nxt)
        self.repeat = self.repeat + 1 if key == self.last_key else 0
        self.last_key = key
        self.noop_ban = self.noop_ban + [a] if self.repeat >= 2 else []
        r = (depth_of(nxt) - depth_of(st)) / 17.0 + 0.1 * (_hp_frac(nxt) - _hp_frac(st))
        r = max(min(r, 2.0), -2.0)
        done, info = False, None
        if nxt.get("decision") == "game_over":
            done = True
            win = bool(nxt.get("victory"))
            if win:
                r += 1.0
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
                },
            )
        elif self.ep_steps >= MAX_EP_STEPS:
            done, info = (
                True,
                {"status": "max_steps", "depth": depth_of(nxt), "clear": False},
            )
        self.state = nxt
        rec = (obs, a_idx, logp, v) if src == "policy" else None
        return rec, r, done, info

    def rollout(self, T):
        buf = {k: [] for k in OBS_KEYS}
        acts, logps, vals, rews, dones, eps = [], [], [], [], [], []
        self.tstats = {k: 0 for k in TSTAT_KEYS}
        steps = 0
        ep_has = False  # current episode already has a transition in this buffer
        if self.state is None:
            self._new_train_episode()
        while True:
            if len(acts) >= T and not _is_combat(self.state):
                break
            rec, r, done, info = self._step(False)
            steps += 1
            if rec is not None:
                obs, a_idx, logp, v = rec
                for k in OBS_KEYS:
                    buf[k].append(obs[k])
                acts.append(a_idx)
                logps.append(logp)
                vals.append(v)
                rews.append(r)
                dones.append(done)
                ep_has = True
            elif ep_has:
                rews[-1] += (
                    r  # teacher/fallback reward goes to the preceding learner transition
                )
                if done:
                    dones[-1] = True
            if done:
                info["steps"] = self.ep_steps
                eps.append(info)
                self._new_train_episode()
                ep_has = False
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
        st = dict(self.tstats)
        st["env_steps"] = steps
        return out, eps, st

    def tval(self, seeds):
        """Teacher combat + greedy policy for everything else on fixed tval_ seeds."""
        res = []
        for s in seeds:
            assert s.startswith("tval_")
            self.asc = self.eval_asc
            self.tstats = {k: 0 for k in TSTAT_KEYS}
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
                    }
                )
                continue
            while True:
                rec, r, done, info = self._step(True)
                if done:
                    info["seed"] = s
                    info["steps"] = self.ep_steps
                    info.update(self.tstats)
                    res.append(info)
                    break
            if info["status"] != "ok":
                self.env.close()
        self.state = None
        return res


def worker_main(wid, conn, act_cap, reuse, budget_ms, asc_levels=(0,), eval_asc=0):
    torch.set_num_threads(1)
    os.nice(19)
    actor = TeacherActor(wid, act_cap, reuse, budget_ms, asc_levels, eval_asc)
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
                conn.send(("ok", actor.tval(msg[2])))
        except Exception as e:
            actor.env.close()
            actor.state = None
            conn.send(("err", repr(e)[:300]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--procs", type=int, default=24)
    ap.add_argument("--T", type=int, default=64)
    ap.add_argument("--iters", type=int, default=100000)
    ap.add_argument("--act_cap", type=int, default=3)
    ap.add_argument("--ascensions", default="0")
    ap.add_argument("--eval_asc", type=int, default=0)
    ap.add_argument("--reuse", type=int, default=1)
    ap.add_argument("--budget_ms", type=int, default=3000)
    ap.add_argument("--eval_every", type=int, default=50)
    ap.add_argument("--tval_n", type=int, default=240)
    ap.add_argument("--out", default="runs/ppo_teacher_v1")
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--ent", type=float, default=0.01)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--mb", type=int, default=512)
    ap.add_argument("--resume", default="")
    a = ap.parse_args()
    asc_levels = tuple(int(x) for x in a.ascensions.split(","))
    os.makedirs(a.out, exist_ok=True)
    ctx = mp.get_context("fork")
    conns = []
    for w in range(a.procs):
        pc, cc = ctx.Pipe()
        ctx.Process(
            target=worker_main,
            args=(w, cc, a.act_cap, a.reuse, a.budget_ms, asc_levels, a.eval_asc),
            daemon=True,
        ).start()
        conns.append(pc)
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = Net().to(dev)
    opt = torch.optim.Adam(net.parameters(), lr=a.lr, eps=1e-5)
    it0, total = 0, 0
    if a.resume:
        ck = torch.load(a.resume, map_location=dev)
        load_compat(net, ck["net"])
        if ck.get(
            "teacher"
        ):  # continuing a teacher run: restore optimizer and counters
            if "opt" in ck and same_shapes(net, ck["net"]):
                opt.load_state_dict(ck["opt"])
            it0, total = ck["iter"], ck["steps"]
        print("RESUME", a.resume, "it0", it0, flush=True)
    tval_seeds = ["tval_%05d" % i for i in range(a.tval_n)]
    log = open(os.path.join(a.out, "log.jsonl"), "a")
    recent = []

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

    def run_tval(it):
        t0 = time.time()
        outs, errs = gather("tval", [tval_seeds[w :: a.procs] for w in range(a.procs)])
        res = [r for o in outs for r in o]
        s = summarize(res)
        calls = sum(r.get("teacher_calls", 0) for r in res)
        s.update(
            {
                "kind": "tval",
                "iter": it,
                "steps": total,
                "secs": round(time.time() - t0, 1),
                "worker_errs": errs,
                "teacher_calls": calls,
                "fallback_rate": round(
                    sum(r.get("teacher_fallbacks", 0) for r in res) / max(calls, 1), 4
                ),
            }
        )
        with open(os.path.join(a.out, "tval_it%05d.jsonl" % it), "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
        log.write(json.dumps(s) + "\n")
        log.flush()
        print("TVAL", json.dumps(s), flush=True)

    for it in range(it0 + 1, a.iters + 1):
        t0 = time.time()
        outs, errs = gather("rollout", [a.T] * a.procs)
        t_roll = time.time() - t0
        eps = [e for o in outs for e in o[1]]
        ts = {k: sum(o[2][k] for o in outs) for k in TSTAT_KEYS + ("env_steps",)}
        recent = (recent + eps)[-500:]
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
                stats["kl"] += float((data["logp"][ix] - lp).mean().detach())
                stats["nb"] += 1
        net.train(False)
        nb = max(stats.pop("nb"), 1)
        calls = ts["teacher_calls"]
        row = {
            "kind": "train",
            "iter": it,
            "steps": total,
            "n": n,
            "env_steps": ts["env_steps"],
            "lps": round(n / max(t_roll, 1e-6), 2),
            "secs": round(time.time() - t0, 1),
            "t_roll": round(t_roll, 1),
            "worker_errs": errs,
            "eps_iter": summarize(eps),
            "train_recent": summarize(recent),
            "teacher_calls": calls,
            "fallback_rate": round(ts["teacher_fallbacks"] / max(calls, 1), 4),
            "exec_errors": ts["teacher_exec_errors"],
            "cs_calls": ts["cs_calls"],
            "cs_fallbacks": ts["cs_fallbacks"],
        }
        row.update({k: round(v / nb, 4) for k, v in stats.items()})
        log.write(json.dumps(row) + "\n")
        log.flush()
        print("TRAIN", json.dumps(row), flush=True)
        if it % a.eval_every == 0:
            torch.save(
                {
                    "net": net.state_dict(),
                    "opt": opt.state_dict(),
                    "iter": it,
                    "steps": total,
                    "teacher": True,
                },
                os.path.join(a.out, "ckpt_it%05d.pt" % it),
            )
            run_tval(it)
    for c in conns:
        c.send(("stop",))


if __name__ == "__main__":
    main()
