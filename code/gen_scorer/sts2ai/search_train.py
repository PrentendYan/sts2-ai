# -*- coding: utf-8 -*-
"""M1 training-time combat search for ppo_fast2 (--search_workers): search workers and their helpers.

Training only. Evaluation (the trainer's evaluate path, eval_ckpt2.py) never searches: the hook below acts only on
sampled training decisions (greedy False, not in evaluation), and eval_ckpt2 does not import this module.

Search worker w (< --search_workers): a normal ppo_fast2 worker. Its policy samples every action and its live engine
receives only start_run / action, like every other worker's (TeeEnv just records the episode's commands), so its
PPO transitions are the same kind of on-policy sample. At an eligible decision (combat_play in --search_rooms /
--search_acts / --search_asc / --search_chars, more than one legal action, probability --search_frac, fewer than
--search_slots jobs in flight) it sends a job to its helper: the episode's new commands since the last job, the
decision's visible state and legal actions. The live episode continues at once.
Helper w (own process, own "sidecar" engine) replays the commands to the decision (incrementally within an episode),
checks that the sidecar shows exactly the live visible state, and computes the target with the room's backend
(--search_backend):
  roll (arm 5): top-k policy actions; for each, K simulations on reseeded forks of the sidecar (common reseeds across
      candidates); a simulation plays the candidate, then the greedy policy (learner GPU server, batched rows) to the
      end of the fight or --search_cap turns; score = 1 + HP fraction for a win, 0 for a death, a partial score for a
      truncated fight (0.25 * share of enemy HP removed + 0.25 * HP fraction); target = the candidate whose mean
      paired gain over the policy argmax exceeds --search_gate standard errors (largest such gain), else the argmax.
  csd: determinized CombatSolver vote on the sidecar (csd_plan: k searches on reshuffled / reseeded copies, state
      restored; the solver never sees the real hidden state); the gate fires when the majority action differs from
      the policy argmax with at least --search_votes votes. Decisions served from the current plan (no vote) are
      recorded with votes None and never gate.
It sends one row per searched decision to the learner: the decision's observation (encode2 of the visible state; the
privileged block is stripped before anything is encoded, compared or scored), candidates and scores, the argmax,
gate, target.
"""

import hashlib
import json
import os
import queue
import random
import select
import threading
import time

import numpy as np

from sts2ai import env as E
from sts2ai.actions import legal_actions
from sts2ai.obs2 import OBS_KEYS2, encode2
from sts2ai.search_env import Hub, SearchEnv, TeeEnv, cpu_secs

COMBAT_ROOMS = ("Monster", "Elite", "Boss")
REQ_SEARCH = b"S"  # first byte of a helper's policy request (second byte: row count)


def sub_seed(*parts):
    h = hashlib.blake2b("/".join(map(str, parts)).encode(), digest_size=8).digest()
    return int.from_bytes(h, "little") >> 2


def visible(st):
    return {k: v for k, v in st.items() if k not in ("privileged", "forked_child")}


def vis_key(st):
    return json.dumps(visible(st), sort_keys=True)


def in_combat(st):
    d = st.get("decision")
    return d == "combat_play" or (
        d == "card_select"
        and (st.get("context") or {}).get("room_type") in COMBAT_ROOMS
    )


def hp(st):
    return int((st.get("player") or {}).get("hp") or 0)


def hp_frac(st):
    p = st.get("player") or {}
    return float(p.get("hp") or 0) / max(float(p.get("max_hp") or 1), 1.0)


def enemy_hp(st):
    return sum(max(int(e.get("hp") or 0), 0) for e in st.get("enemies") or [])


def parse_backend(spec):
    """'roll' | 'csd' | 'Boss:csd,Elite:roll' -> {room: backend}."""
    out = {}
    for item in spec.split(","):
        if ":" in item:
            room, b = item.split(":")
            out[room] = b
        else:
            out.update({r: item for r in COMBAT_ROOMS})
    assert out and all(b in ("roll", "csd") for b in out.values()), spec
    return out


class Cfg:
    """Search settings shared by the learner, workers and helpers (built from the trainer's args before forking)."""

    def __init__(self, a, out_dir):
        self.n_workers = a.search_workers
        self.rooms = set(a.search_rooms.split(","))
        self.acts = {int(x) for x in a.search_acts.split(",")}
        lo, hi = (int(x) for x in a.search_asc.split("-"))
        self.asc = (lo, hi)
        self.chars = set(a.search_chars.split(","))
        self.frac = a.search_frac
        self.backend = parse_backend(a.search_backend)
        self.k, self.K, self.cap, self.gate = (
            a.search_k,
            a.search_K,
            a.search_cap,
            a.search_gate,
        )
        self.par = a.search_par
        self.csd_k, self.csd_budget, self.votes = (
            a.search_csd_k,
            a.search_csd_budget,
            a.search_votes,
        )
        self.slots = a.search_slots
        self.child_timeout, self.max_secs, self.eng_timeout = (
            a.search_child_timeout,
            a.search_max_secs,
            30.0,
        )
        self.ktop = max(self.k, 1)
        self.rows = max(self.par, 1)  # GPU request rows per helper
        self.fifo_root = "/tmp/m1fifo_%d" % os.getpid()

    def fifo_dir(self, slot):
        return os.path.join(self.fifo_root, "w%d" % slot)


# ----------------------------------------------------------------------------------------------- worker side


def search_actor_class(Base):
    """Base (ppo_fast2.RemoteActor2) + search hook. Live play is Base's; the hook only sends jobs."""

    class SearchActor(Base):
        def setup_search(self, cfg, slot, shm, jconn):
            self.scfg, self.sslot, self.sshm, self.jconn = cfg, slot, shm, jconn
            old = self.env
            self.env = TeeEnv(
                character=old.character,
                ascension=old.ascension,
                timeout=old.timeout,
                reuse_runs=old.reuse_runs,
            )
            self.srng = random.Random(
                9000 + self.wid
            )  # own stream: the live rng is not touched
            self._sq = None
            self._sent = (None, 0)  # (episode id, commands already sent to the helper)
            self.wst = self._blank()

        @staticmethod
        def _blank():
            return {
                "dec": 0,
                "eligible": 0,
                "selected": 0,
                "no_slot": 0,
                "jobs": 0,
                "acts_mismatch": 0,
            }

        def _eligible(self, st):
            c = self.scfg
            if st.get("decision") != "combat_play":
                return False
            ctx = st.get("context") or {}
            return (
                ctx.get("room_type") in c.rooms
                and int(ctx.get("act") or 1) in c.acts
                and c.asc[0] <= self.asc <= c.asc[1]
                and self.env.character in c.chars
            )

        def _step(self, greedy):
            self._sq = None
            st = self.state
            if not greedy and not self.in_eval and st is not None:
                self.wst["dec"] += 1
                if self._eligible(st):
                    # the acts list Actor._step is about to build (cloned rng: the live rng stream is unchanged)
                    r2 = random.Random()
                    r2.setstate(self.rng.getstate())
                    acts = [a for a in legal_actions(st, r2) if a not in self.banned]
                    if len(acts) > 1 and self.noop_ban:
                        acts = [a for a in acts if a not in self.noop_ban] or acts
                    if len(acts) > 1:
                        self.wst["eligible"] += 1
                        if self.srng.random() < self.scfg.frac:
                            self._sq = (st, acts)
            return super()._step(greedy)

        def _policy(self, obs, greedy):
            out = super()._policy(obs, greedy)
            if self._sq is not None:
                st, acts = self._sq
                self._sq = None
                assert not greedy and not self.in_eval
                if int(obs["am"].sum()) != len(acts):
                    self.wst["acts_mismatch"] += 1
                else:
                    self._send_job(st, acts)
            return out

        def _send_job(self, st, acts):
            sh, s = self.sshm, self.sslot
            if sh.ssent[s] - sh.sdone[s] >= self.scfg.slots:
                self.wst["no_slot"] += 1
                return
            env = self.env
            ep, n0 = self._sent
            if ep != env.ep_id:
                ep, n0 = env.ep_id, 0
            log = env.ep_log
            room = (st.get("context") or {}).get("room_type")
            job = {
                "kind": "job",
                "ep": (self.wid, ep),
                "start": env.ep_start if n0 == 0 else None,
                "base": n0,
                "delta": log[n0:],
                "state": visible(st),
                "acts": acts,
                "asc": self.asc,
                "tag": "%d/%s/%d" % (self.wid, self.seed, len(log)),
                "backend": self.scfg.backend.get(room, "roll"),
                "room": room,
                "act": int((st.get("context") or {}).get("act") or 1),
                "floor": (st.get("context") or {}).get("floor"),
                "enemies": [e.get("name") for e in st.get("enemies") or []] if room == "Boss" else None,
            }
            self._sent = (ep, len(log))
            sh.ssent[s] += 1
            self.wst["selected"] += 1
            self.wst["jobs"] += 1
            self.jconn.send(job)

        def pop_search_stats(self):
            s, self.wst = self.wst, self._blank()
            return s

        def stop_search(self):
            try:
                self.jconn.send({"kind": "stop"})
            except (OSError, ValueError):
                pass

    return SearchActor


# ----------------------------------------------------------------------------------------------- helper side


class RowPolicy:
    """Greedy policy rows through the learner's GPU server: helper slot s owns request rows [s*R, s*R + R)."""

    def __init__(self, cfg, slot, shm, iconn):
        self.R, self.shm, self.iconn = cfg.rows, shm, iconn
        self.base = slot * cfg.rows
        self.rows = self.calls = 0
        self.wait_s = 0.0

    def top(self, items, asc):
        """items: [(state, acts)]. Returns top-k action indices per item (np.int64 [n, ktop])."""
        out = []
        for i in range(0, len(items), self.R):
            part = items[i : i + self.R]
            for j, (st, acts) in enumerate(part):
                o = encode2(st, acts, asc)
                for k in OBS_KEYS2:
                    self.shm.sreq[k][self.base + j] = o[k]
            t0 = time.perf_counter()
            self.iconn.send_bytes(REQ_SEARCH + bytes([len(part)]))
            self.iconn.recv_bytes()
            self.wait_s += time.perf_counter() - t0
            out.append(self.shm.sres[self.base : self.base + len(part)].copy())
            self.rows += len(part)
            self.calls += 1
        return np.concatenate(out)


class Guard:
    """Actor-style guards for one simulation (banned actions after engine rejections, no-op repeats)."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.banned, self.noop_ban, self.last_key, self.repeat = [], [], None, 0

    def acts(self, st):
        a = [x for x in legal_actions(st, self.rng) if x not in self.banned]
        if len(a) > 1 and self.noop_ban:
            a = [x for x in a if x not in self.noop_ban] or a
        return a

    def absorb(self, st, a, nxt):
        if nxt.get("type") == "error":
            self.banned.append(a)
            return st
        self.banned = []
        key = (
            st.get("decision"),
            nxt.get("decision"),
            hp(nxt),
            nxt.get("energy"),
            len(nxt.get("hand") or []),
            enemy_hp(nxt),
            nxt.get("round"),
            (nxt.get("player") or {}).get("block"),
            nxt.get("draw_pile_count"),
        )
        self.repeat = self.repeat + 1 if key == self.last_key else 0
        self.last_key = key
        self.noop_ban = self.noop_ban + [a] if self.repeat >= 1 else []
        return nxt


class Aborted(Exception):
    pass


def rollout_search(cfg, fork, st, acts, cands, tag, pol, asc, stats):
    """Arm 5. fork(seed) -> Child at the decision (reseeded). Returns {candidate: {sample j: score}}."""
    root = {"ehp": enemy_hp(st), "round": st.get("round") or 0}
    pending = [{"c": c, "j": j} for j in range(cfg.K) for c in cands]
    live, scores = [], {c: {} for c in cands}
    t_end = time.time() + cfg.max_secs

    def score(s):
        if s.get("decision") == "game_over" and not s.get("victory"):
            return 0.0
        if not in_combat(s):
            return 1.0 + hp_frac(s)
        stats["truncated"] += 1  # cap reached: in [0, 0.5], below any win, above death
        return 0.25 * (1.0 - enemy_hp(s) / max(root["ehp"], 1)) + 0.25 * hp_frac(s)

    def finish(sp):
        if sp in live:
            live.remove(sp)
        sp["ch"].close()
        if sp.get("s") is not None and not sp.get("bad") and not sp.get("init"):
            scores[sp["c"]][sp["j"]] = score(sp["s"])

    try:
        while pending or live:
            if time.time() > t_end:
                stats["timeouts"] += 1
                raise Aborted("roll_timeout")
            while pending and len(live) < cfg.par:
                sp = pending.pop(0)
                try:
                    ch = fork(sub_seed(tag, sp["j"]))
                except E.EngineError:
                    stats["sim_fork_fail"] += 1
                    continue
                sp.update(
                    ch=ch,
                    g=Guard(sub_seed(tag, sp["j"], "g")),
                    s=None,
                    n=0,
                    init=True,
                    wait=True,
                    a=None,
                )
                live.append(sp)
                stats["sims"] += 1
            select.select([sp["ch"].rfd for sp in live if sp["wait"]], [], [], 0.05)
            ready = []
            for sp in list(live):
                if not sp["wait"]:
                    continue
                try:
                    nxt = sp["ch"].poll()
                except E.EngineError:
                    sp["bad"] = True
                    stats["sim_err"] += 1
                    finish(sp)
                    continue
                if nxt is None:
                    continue
                nxt = visible(nxt)
                sp["wait"] = False
                if sp[
                    "init"
                ]:  # first reply: the child's resampled decision state; play the candidate
                    sp["s"], sp["init"], sp["a"] = nxt, False, acts[sp["c"]]
                    ready.append(sp)
                    continue
                s = sp["g"].absorb(sp["s"], sp["a"], nxt)
                sp["s"], sp["n"], sp["a"] = s, sp["n"] + 1, None
                stats["sim_steps"] += 1
                rnd = s.get("round") or 0
                if (
                    s.get("decision") == "game_over"
                    or not in_combat(s)
                    or sp["n"] >= 400
                    or len(sp["g"].banned) > 30
                    or sp["g"].repeat >= 20
                    or (
                        s.get("decision") == "combat_play"
                        and rnd > root["round"] + cfg.cap
                    )
                ):
                    finish(sp)
                else:
                    ready.append(sp)
            need = []
            for sp in ready:
                if sp["a"] is not None:
                    continue
                a2 = sp["g"].acts(sp["s"])
                if not a2:
                    finish(sp)
                elif len(a2) == 1:
                    sp["a"] = a2[0]
                else:
                    sp["acts"] = a2
                    need.append(sp)
            if need:  # policy rows batched over every simulation that waits for one
                top = pol.top([(sp["s"], sp["acts"]) for sp in need], asc)
                for sp, t in zip(need, top):
                    sp["a"] = (
                        sp["acts"][int(t[0])]
                        if int(t[0]) < len(sp["acts"])
                        else sp["acts"][0]
                    )
            for sp in ready:
                if sp in live and sp["a"] is not None:
                    try:
                        sp["ch"].post(sp["a"])
                        sp["wait"] = True
                    except OSError:
                        sp["bad"] = True
                        stats["sim_err"] += 1
                        finish(sp)
    finally:
        for sp in list(live):
            sp["ch"].close()
    return scores


def gate_pick(scores, cands, gate):
    """Paired gain of each candidate over cands[0] (the policy argmax) on common reseeds.
    Returns (target, gain of the target, per-candidate table)."""
    base = scores[cands[0]]
    table, best, best_gain = [], cands[0], 0.0
    for c in cands:
        v = list(scores[c].values())
        row = {
            "c": int(c),
            "n": len(v),
            "mean": round(float(np.mean(v)), 4) if v else None,
        }
        if c != cands[0]:
            d = [scores[c][j] - base[j] for j in base if j in scores[c]]
            if len(d) >= 2:
                m, se = float(np.mean(d)), float(np.std(d, ddof=1)) / np.sqrt(len(d))
                row.update(gain=round(m, 4), se=round(se, 4), n_pair=len(d))
                if m > gate * se and m > 1e-9 and m > best_gain:
                    best, best_gain = c, m
        table.append(row)
    return int(best), best_gain, table


def search_choose(backend, cfg, env, fork, state, acts, pol, asc, tag, st):
    """One visible-information search at a combat decision; reusable by a play / evaluation driver.

    env: engine at the decision (SearchEnv; csd_plan is sent to it), fork(seed): reseeded simulation child at the
    decision (roll), pol.top(items, asc): greedy policy top-k, st: counter dict. Returns a dict with "target" (index
    into acts, or None when the search failed), "argmax", "gate" (deviate from the argmax), backend details."""
    top = pol.top([(state, acts)], asc)[0]
    cands = [int(c) for c in top if int(c) < len(acts)][:cfg.k]
    argmax = cands[0]
    if backend == "roll":
        scores = rollout_search(cfg, fork, state, acts, cands, tag, pol, asc, st)
        target, gain, table = gate_pick(scores, cands, cfg.gate)
        return {"target": target, "argmax": argmax, "gate": target != argmax, "gain": round(gain, 4), "cands": table}
    st["csd_calls"] += 1
    try:
        r = env.csd_plan(cfg.csd_budget, cfg.csd_k, sub_seed(tag, "csd"))
    except E.EngineError:
        st["eng_fail"] += 1
        return {"target": None, "argmax": argmax, "eng_lost": True, "why": "csd_engine_lost"}
    if r.get("type") == "error" or not r.get("action"):
        st["csd_err"] += 1
        return {"target": None, "argmax": argmax, "why": "csd:" + str(r.get("message") or "no action")[:120]}
    a = {"action": r["action"]}
    if r.get("args"):
        a["args"] = r["args"]
    if a not in acts:
        st["unmappable"] += 1
        return {"target": None, "argmax": argmax, "why": "unmappable:" + json.dumps(a)[:120]}
    t = acts.index(a)
    voted = bool(r.get("searched"))
    st["csd_votes" if voted else "csd_plan_served"] += 1
    return {"target": t, "argmax": argmax, "searched": voted, "votes": r.get("votes") if voted else None,
            "k_ok": r.get("k_ok"), "no_action": r.get("no_action"), "tie": r.get("tie"), "distinct": r.get("distinct"),
            "csd_ms": r.get("search_ms"), "nodes": r.get("nodes"),
            "gate": bool(voted and t != argmax and (r.get("votes") or 0) >= cfg.votes)}


class Helper:
    def __init__(self, cfg, slot, shm, jconn, iconn, rconn):
        self.cfg, self.slot, self.shm, self.jconn, self.rconn = (
            cfg,
            slot,
            shm,
            jconn,
            rconn,
        )
        self.hub = Hub(cfg.fifo_dir(slot), cfg.child_timeout)
        self.pol = RowPolicy(cfg, slot, shm, iconn)
        self.env = None
        self.at = (None, -1)  # (episode key, commands applied) of the sidecar
        self.ep_key, self.ep_start, self.ep_log = None, None, []
        self.q = queue.Queue()
        self.st = self._blank()

    @staticmethod
    def _blank():
        keys = (
            "jobs",
            "done",
            "rows",
            "gated",
            "aborted",
            "timeouts",
            "replay_mismatch",
            "replay_full",
            "replay_steps",
            "eng_fail",
            "sims",
            "sim_steps",
            "sim_err",
            "sim_fork_fail",
            "truncated",
            "csd_calls",
            "csd_err",
            "csd_votes",
            "csd_plan_served",
            "unmappable",
            "stuck",
            "forks",
        )
        d = dict.fromkeys(keys, 0)
        d.update(
            cpu_children=0.0,
            cpu_sidecar=0.0,
            cpu_helper=0.0,
            wall=0.0,
            gain_sum=0.0,
            replay_s=0.0,
            gpu_wait_s=0.0,
        )
        return d

    def _recv(self):
        while True:
            try:
                msg = self.jconn.recv()
            except (EOFError, OSError):
                msg = {"kind": "stop"}
            if msg["kind"] == "stop":  # end the job in progress now: kill the sidecar and every simulation
                for pid in list(self.hub.live):
                    try:
                        os.kill(pid, 9)
                    except OSError:
                        pass
                env = self.env
                if env is not None and env.proc is not None:
                    try:
                        env.proc.kill()
                    except OSError:
                        pass
            self.q.put(msg)
            if msg["kind"] == "stop":
                return

    def run(self):
        threading.Thread(target=self._recv, daemon=True).start()
        try:
            while True:
                msg = self.q.get()
                if msg["kind"] == "stop":
                    break
                self._job(msg)
        except (EOFError, OSError):  # the learner closed the policy-request pipe: shutting down
            pass
        finally:
            self.hub.kill_all()
            if self.env is not None:
                self.env.close()
            for d in (self.hub.dir, self.cfg.fifo_root):  # the last helper out removes the shared root
                try:
                    os.rmdir(d)
                except OSError:
                    pass

    def _sidecar(self, char, asc):
        if self.env is None:
            self.env = SearchEnv(
                character=char,
                ascension=asc,
                timeout=self.cfg.eng_timeout,
                reuse_runs=10**9,
            )
        self.env.character, self.env.ascension = char, asc
        return self.env

    def _reach(self, job):
        """Bring the sidecar to the job's decision. Returns its state there (visible) or raises Aborted."""
        st = self.st
        if job["ep"] != self.ep_key:
            assert job["base"] == 0 and job["start"] is not None
            self.ep_key, self.ep_start, self.ep_log = job["ep"], job["start"], []
        assert job["base"] == len(self.ep_log), (job["base"], len(self.ep_log))
        self.ep_log.extend(job["delta"])
        char, asc, seed = self.ep_start
        t0 = time.perf_counter()
        try:
            if (
                self.at[0] == self.ep_key
                and 0 <= self.at[1] <= len(self.ep_log)
                and self.env is not None
            ):
                todo, s = self.ep_log[self.at[1] :], self.cur
            else:
                st["replay_full"] += 1
                env = self._sidecar(char, asc)
                s = env.reset(seed)
                todo = self.ep_log
            self.at = (None, -1)
            for a in todo:
                nxt = self.env.step(a)
                st["replay_steps"] += 1
                if nxt.get("type") != "error":
                    s = nxt
        except E.EngineError:
            st["eng_fail"] += 1
            if self.env is not None:
                self.env.close()
            raise Aborted("replay_engine_lost")
        finally:
            st["replay_s"] += time.perf_counter() - t0
        if vis_key(s) != vis_key(job["state"]):
            st["replay_mismatch"] += (
                1  # the sidecar must show exactly the live visible state
            )
            raise Aborted("replay_mismatch")
        self.at, self.cur = (self.ep_key, len(self.ep_log)), s
        return s

    def _fork(self, seed):
        return self.env.fork_into(self.hub.port(), seed)

    def _job(self, job):
        cfg, st = self.cfg, self.st
        st["jobs"] += 1
        t0, c0 = time.time(), time.process_time()
        e0 = (
            cpu_secs(self.env.proc.pid)
            if self.env is not None and self.env.proc is not None
            else None
        )
        acts, asc, tag = job["acts"], job["asc"], job["tag"]
        row, why = None, None
        try:
            self._reach(job)
            state = job["state"]
            w0 = self.pol.wait_s
            res = search_choose(job["backend"], cfg, self.env, self._fork, state, acts, self.pol, asc, tag, st)
            if res.get("eng_lost"):
                self.at = (None, -1)
            if res["target"] is None:
                raise Aborted(res.get("why", "no_target"))
            obs = encode2(state, acts, asc)
            row = {"obs": {k: obs[k] for k in OBS_KEYS2}, "n_act": len(acts), "backend": job["backend"],
                   "room": job["room"], "tag": tag, "act": job.get("act"), "floor": job.get("floor"),
                   "enemies": job.get("enemies")}
            row.update({k: v for k, v in res.items() if k != "eng_lost"})
            st["gpu_wait_s"] += self.pol.wait_s - w0
            st["done"] += 1
        except Aborted as e:
            st["aborted"] += 1
            row = None
            why = {"why": str(e) or "aborted", "act": job.get("act"), "room": job.get("room"),
                   "backend": job["backend"]}
        finally:
            self.hub.kill_all()
            st["cpu_children"] += self.hub.stats["child_cpu"]
            st["stuck"] += self.hub.stats["stuck"]
            st["forks"] += self.hub.stats["forks"]
            self.hub.stats.update(child_cpu=0.0, stuck=0, forks=0)
            if self.env is not None and self.env.proc is not None:
                e1 = cpu_secs(self.env.proc.pid)
                if e0 is not None and e1 is not None:
                    st["cpu_sidecar"] += e1 - e0
            st["wall"] += time.time() - t0
            st["cpu_helper"] += time.process_time() - c0
            self.shm.sdone[self.slot] += 1
        if row is not None:
            row["wall"] = round(time.time() - t0, 2)
            st["rows"] += 1
            if row["gate"]:
                st["gated"] += 1
                st["gain_sum"] += float(row.get("gain") or 0.0)
        try:
            self.rconn.send({"stats": self.st, "row": row, "abort": why})
        except (OSError, ValueError):
            pass
        self.st = self._blank()


def helper_main(cfg, slot, shm, jconn, iconn, rconn):
    os.nice(19)
    Helper(cfg, slot, shm, jconn, iconn, rconn).run()
