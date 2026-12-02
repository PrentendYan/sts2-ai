# -*- coding: utf-8 -*-
"""Search study phase 2: several search configurations ("arms") on the SAME paired act-1 Elite/Boss fights.

One process: a driver thread plays each srch_ seed with the raw greedy policy (study engine). At the first
decision of a selected Elite/Boss fight, every search arm forks an exact copy of the engine and plays the
fight with its search (A arm threads at a time); when all arms have forked, the parent plays the same fight
with the raw policy (arm "raw") and the run goes on. All simulations run on reseeded forks (information
set samples: draw pile reshuffled, every run rng stream + Chaotic reinitialised); the K reseeds of one
decision are shared by its candidates and derived from (seed, fight, decision index, j), so all arms share
them at the first decision of a fight. Policy calls from every thread are batched on the GPU (one process).

Arms (name: k candidates, K samples, horizon, leaf score, deviation gate):
  v1turn_gate    : 4, 4, one turn, value net, gate
  k3K12          : 3, 12, one turn, value net
  hp1turn        : 4, 4, one turn, HP score
  roll           : 4, 4, combat end (cap 6 turns), win / HP
  roll_k3K8_gate : 3, 8, combat end (cap 6 turns), win / HP, gate
Gate: keep the policy argmax unless a candidate's mean paired score difference (common samples) exceeds
2 standard errors.
Writes one JSON line per (fight, arm), arm "raw" included.
"""

import argparse
import hashlib
import json
import queue
import os
import random
import select
import sys
import threading
import time

import numpy as np
import torch

try:
    import sts2ai.search_proto as SP
except ImportError:  # study copy outside the package
    import search_proto as SP
from sts2ai.actions import legal_actions
from sts2ai.model2 import Net2, load2
from sts2ai.obs2 import OBS_KEYS2, encode2

BIG = ("Elite", "Boss")
ARMS = {
    "v1turn_gate": dict(k=4, K=4, horizon="turn", score="v", gate=True),
    "k3K12": dict(k=3, K=12, horizon="turn", score="v", gate=False),
    "hp1turn": dict(k=4, K=4, horizon="turn", score="hp", gate=False),
    "roll": dict(k=4, K=4, horizon="combat", score="win", gate=False),
    "roll_k3K8_gate": dict(k=3, K=8, horizon="combat", score="win", gate=True),
    # turn-level: up to M whole-turn sequences (1 greedy + sampled from the policy on reseeded forks), each
    # evaluated on the K common samples by full-combat rollouts; first action of the best sequence, gated
    "turnseq": dict(k=0, K=4, M=12, horizon="combat", score="win", gate=True, seq=True),
}
CAP_TURNS = 6


class BatchPolicy:
    """Greedy v2 policy on the GPU; calls from all threads are merged into one forward."""

    def __init__(self, ckpt, mem_frac=0.035):
        ck = torch.load(ckpt, map_location="cpu", weights_only=False)
        torch.cuda.set_per_process_memory_fraction(mem_frac)
        self.net = Net2(**ck["cfg"]) if "cfg" in ck else Net2()
        load2(self.net, ck["net"])
        self.net = self.net.cuda()
        self.net.train(False)
        self.iter = ck.get("iter")
        del ck
        self._capture()
        self.q = queue.Queue()
        self.rows = self.calls = 0
        self.gpu_secs = 0.0
        threading.Thread(target=self._loop, daemon=True).start()

    BUCKETS = (4, 8, 16, 32, 64)

    @torch.no_grad()
    def _capture(self):
        """One CUDA graph per batch-size bucket (fixed shapes, full token length): one launch per call."""
        spec = encode2({"decision": "map_select", "choices": []}, [{"action": "proceed"}], 0)
        self.graphs, pool = {}, None
        for R in sorted(self.BUCKETS, reverse=True):  # largest first; all graphs share its memory pool
            xs = [torch.zeros((R,) + spec[k].shape, dtype=torch.from_numpy(spec[k]).dtype, device="cuda")
                  for k in OBS_KEYS2]
            st = torch.cuda.Stream()
            st.wait_stream(torch.cuda.current_stream())
            with torch.cuda.stream(st):
                for _ in range(2):
                    self.net(*xs)
            torch.cuda.current_stream().wait_stream(st)
            g = torch.cuda.CUDAGraph()
            with torch.cuda.graph(g, pool=pool):
                lg, v = self.net(*xs)
            pool = g.pool() if pool is None else pool
            hs = [torch.zeros_like(t, device="cpu").pin_memory() for t in xs]
            self.graphs[R] = (g, xs, lg, v, hs, [h.numpy() for h in hs])

    def _forward(self, allobs):
        if len(allobs) > self.BUCKETS[-1]:
            parts = [self._forward(allobs[i:i + self.BUCKETS[-1]]) for i in range(0, len(allobs), self.BUCKETS[-1])]
            return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])
        n = len(allobs)
        R = next(b for b in self.BUCKETS if b >= n)
        g, xs, lg, v, hs, hn = self.graphs[R]
        for t, h, a, k in zip(xs, hs, hn, OBS_KEYS2):
            a[:n] = np.stack([o[k] for o in allobs])
            if n < R:
                a[n:] = 0
            t.copy_(h, non_blocking=True)
        g.replay()
        return lg[:n].float().cpu().numpy(), v[:n].float().cpu().numpy()

    def __call__(self, items, asc):
        obs = [encode2(st, acts, asc) for st, acts in items]
        ev, slot = threading.Event(), {}
        self.q.put((obs, [len(a) for _, a in items], ev, slot))
        ev.wait()
        if "err" in slot:
            raise slot["err"]
        return slot["out"]

    @torch.no_grad()
    def _loop(self):
        while True:
            reqs = [self.q.get()]
            n = len(reqs[0][0])
            while n < 64:
                try:
                    r = self.q.get_nowait()
                except queue.Empty:
                    break
                reqs.append(r)
                n += len(r[0])
            try:
                t0 = time.perf_counter()
                allobs = [o for r in reqs for o in r[0]]
                lg, v = self._forward(allobs)
                self.gpu_secs += time.perf_counter() - t0
                self.rows += len(allobs)
                self.calls += 1
                i = 0
                for obs, lens, ev, slot in reqs:
                    slot["out"] = [
                        (lg[i + j, :L], float(v[i + j])) for j, L in enumerate(lens)
                    ]
                    i += len(obs)
                    ev.set()
            except Exception as e:  # pass the error to every waiting caller
                for _, _, ev, slot in reqs:
                    slot["err"] = e
                    ev.set()


def hp_frac(st):
    p = st.get("player") or {}
    return float(p.get("hp") or 0) / max(float(p.get("max_hp") or 1), 1.0)


def smaps(pid):
    out = {}
    try:
        with open("/proc/%d/smaps_rollup" % pid) as f:
            for line in f:
                k, _, rest = line.partition(":")
                if k in (
                    "Rss",
                    "Pss",
                    "Private_Dirty",
                    "Private_Clean",
                    "Shared_Clean",
                    "Shared_Dirty",
                ):
                    out[k] = int(rest.split()[0])
    except OSError:
        pass
    return out


def sub_seed(*parts):
    h = hashlib.blake2b("/".join(map(str, parts)).encode(), digest_size=8).digest()
    return int.from_bytes(h, "little") >> 2


def eng_pid(eng):
    return eng.pid if isinstance(eng, SP.Child) else eng.proc.pid


class Searcher2:
    def __init__(self, pol, asc, cfg, P, tag, mem_samples):
        self.pol, self.asc, self.cfg, self.P, self.tag = pol, asc, cfg, P, tag
        self.rng = random.Random(str(tag))
        self.mem = mem_samples
        self.st = {
            "decisions": 0,
            "differ": 0,
            "sims": 0,
            "sim_steps": 0,
            "fork_fail": 0,
            "sim_err": 0,
            "fallback": 0,
            "secs": [],
            "child_cpu": 0.0,
            "eng_cpu": 0.0,
            "rows": 0,
            "truncated": 0,
        }

    def _score(self, s, root):
        sc = self.cfg["score"]
        dead = s.get("decision") == "game_over" and not s.get("victory")
        won = (not dead) and not SP.in_combat(s)
        if sc == "v":  # live leaves get the value net (batched in choose)
            return 0.1 * (0.0 - root["hpf"]) if dead else None
        if sc == "hp":
            if dead:
                return -100.0
            return (
                (SP.hp(s) - root["hp"])
                + 0.5 * (root["ehp"] - SP.enemy_hp(s))
                + (50.0 if won else 0.0)
            )
        # "win": combat-end rollouts scored by win and remaining HP fraction (no value net)
        if dead:
            return 0.0
        if won:
            return 1.0 + hp_frac(s)
        self.st["truncated"] += (
            1  # cap reached: in [0, 0.5], below any win, above death
        )
        return 0.25 * (1.0 - SP.enemy_hp(s) / max(root["ehp"], 1)) + 0.25 * hp_frac(s)

    def _next(self, sp):
        """Action for a simulation that waits for one: an action, "POL" (needs the policy) or None (stop)."""
        if sp["first"] is not None:
            a, sp["first"] = sp["first"], None
            return a
        a2 = sp["d"].acts(sp["s"])
        sp["acts"] = a2
        if not a2:
            return None
        if sp["turn"] and sp["follow"] and sp["script"] is not None and len(sp["taken"]) < len(sp["script"]):
            want = sp["script"][len(sp["taken"])]
            if want in a2:
                return want
            sp["follow"] = False
        return a2[0] if len(a2) == 1 else "POL"

    def _finish(self, sp, done):
        pid = sp["ch"].pid
        if len(self.mem) < 400 and self.rng.random() < 0.02:
            m = smaps(pid)
            if m:
                m["steps"] = sp["n"]
                self.mem.append(m)
        self.st["child_cpu"] += SP.cpu_secs(pid) or 0.0
        sp["ch"].close()
        if not sp.get("bad"):
            done.append(sp)

    def _run(self, eng, specs, root, in_turn_pick=None):
        """Play every spec (seed, first, script, gen) on its own reseeded fork, up to P at a time, each
        simulation advancing as soon as its own reply arrives (no lockstep). Returns the finished specs."""
        cfg = self.cfg
        pending, live, done = list(specs), [], []

        def start():
            while pending and len(live) < self.P:
                sp = pending.pop(0)
                ch = None
                for _ in range(2):
                    try:
                        ch, s0 = eng.fork(sp["seed"], timeout=20, wait_first=False)
                        break
                    except SP.E.EngineError:
                        self.st["fork_fail"] += 1
                if ch is None:
                    continue
                sp.update(ch=ch, d=SP.Driver(ch, self.pol, self.asc), s=None, n=0, taken=[], follow=True,
                          turn=True, ready=False, init=True, deadline=time.time() + 20.0)
                sp.setdefault("first", None)
                sp.setdefault("script", None)
                live.append(sp)
                self.st["sims"] += 1

        start()
        while live:
            ready = [sp for sp in live if sp["ready"]]
            if ready:
                need = []
                for sp in ready:
                    sp["a"] = self._next(sp)
                    if sp["a"] == "POL":
                        need.append(sp)
                if need:
                    outs = self.pol([(sp["s"], sp["acts"]) for sp in need], self.asc)
                    self.st["rows"] += len(need)
                    for sp, (lg, _) in zip(need, outs):
                        if in_turn_pick is not None and sp["turn"] and sp["s"].get("decision") == "combat_play":
                            sp["a"] = sp["acts"][in_turn_pick(sp, sp["acts"], lg)]
                        else:
                            sp["a"] = sp["acts"][int(np.argmax(lg))]
                for sp in ready:
                    sp["ready"] = False
                    if sp["a"] is None:
                        sp["fin"] = True
                        continue
                    try:
                        sp["ch"].post(sp["a"])
                        sp["deadline"] = time.time() + 20.0
                    except OSError:
                        sp["fin"], sp["bad"] = True, True
            else:
                rr, _, _ = select.select([sp["ch"].rfd for sp in live], [], [], 0.05)
                rset = set(rr)
                now = time.time()
                for sp in live:
                    ch = sp["ch"]
                    if ch.rfd in rset:
                        try:
                            chunk = os.read(ch.rfd, 1 << 20)
                        except BlockingIOError:
                            chunk = None
                        if chunk:
                            ch.seen = True
                            ch.buf += chunk
                        elif chunk == b"" and ch.seen:
                            self.st["sim_err"] += 1
                            sp["fin"], sp["bad"] = True, True
                            continue
                        elif chunk == b"":  # child has not opened its output yet
                            time.sleep(0.0003)
                    nxt = None
                    while True:
                        k = ch.buf.find(b"\n")
                        if k < 0:
                            break
                        line, ch.buf = ch.buf[:k], ch.buf[k + 1:]
                        if line.startswith(b"{"):
                            nxt = json.loads(line)
                            break
                    if nxt is None:
                        if now > sp["deadline"]:
                            self.st["sim_err"] += 1
                            sp["fin"], sp["bad"] = True, True
                        continue
                    if sp.get("init"):  # the child's first reply: its (resampled) decision state
                        sp["s"], sp["init"], sp["ready"] = nxt, False, True
                        continue
                    prev = sp["s"]
                    if sp["turn"] and prev.get("decision") == "combat_play" and nxt.get("type") != "error":
                        sp["taken"].append(sp["a"])
                    s, _ = sp["d"].absorb(prev, sp["a"], nxt)
                    sp["s"] = s
                    sp["n"] += 1
                    self.st["sim_steps"] += 1
                    rnd = s.get("round") or 0
                    if rnd > root["round"] or not SP.in_combat(s):
                        sp["turn"] = False
                    if (s.get("decision") == "game_over" or not SP.in_combat(s) or sp["n"] >= 400
                            or len(sp["d"].banned) > 30 or sp["d"].repeat >= 20):
                        sp["fin"] = True
                    elif sp.get("gen") and not sp["turn"]:
                        sp["fin"] = True
                    elif cfg["horizon"] == "turn" and s.get("decision") == "combat_play" and rnd > root["round"]:
                        sp["fin"] = True
                    elif (cfg["horizon"] == "combat" and s.get("decision") == "combat_play"
                          and rnd > root["round"] + CAP_TURNS):
                        sp["fin"] = True
                    else:
                        sp["ready"] = True
            for sp in [x for x in live if x.get("fin")]:
                live.remove(sp)
                self._finish(sp, done)
            start()
        return done

    def choose(self, eng, st, acts, logits, dec_idx):
        t0 = time.perf_counter()
        cfg = self.cfg
        k, K = cfg["k"], cfg["K"]
        order = list(np.argsort(-logits, kind="stable"))
        cands = order[:k]
        root = {"hpf": hp_frac(st), "hp": SP.hp(st), "ehp": SP.enemy_hp(st), "round": st.get("round") or 0}
        cpu_eng0 = SP.cpu_secs(eng_pid(eng)) or 0.0
        specs = [{"c": c, "j": j, "seed": sub_seed(self.tag, dec_idx, j), "first": acts[c]}
                 for c in cands for j in range(K)]
        done = self._run(eng, specs, root)
        scores, live = {}, []
        for sm in done:
            sc = self._score(sm["s"], root)
            if sc is None:
                live.append(sm)
            else:
                scores[(sm["c"], sm["j"])] = sc
        if live:
            items = [(sm["s"], legal_actions(sm["s"], self.rng) or [{"action": "proceed"}]) for sm in live]
            outs = self.pol(items, self.asc)
            self.st["rows"] += len(items)
            for sm, (_, v) in zip(live, outs):
                scores[(sm["c"], sm["j"])] = v + 0.1 * (hp_frac(sm["s"]) - root["hpf"])
        best = cands[0]
        if cfg["gate"]:
            base = {j: scores[(cands[0], j)] for j in range(K) if (cands[0], j) in scores}
            best_gain = 0.0
            for c in cands[1:]:
                d = [scores[(c, j)] - base[j] for j in base if (c, j) in scores]
                if len(d) < 2:
                    continue
                m, se = float(np.mean(d)), float(np.std(d, ddof=1)) / np.sqrt(len(d))
                if m > 2.0 * se and m > 1e-9 and m > best_gain:
                    best, best_gain = c, m
        else:
            best_v = None
            for c in cands:
                v = [scores[(c, j)] for j in range(K) if (c, j) in scores]
                if v and (best_v is None or np.mean(v) > best_v + 1e-9):
                    best, best_v = c, float(np.mean(v))
            if best_v is None:
                self.st["fallback"] += 1
        self.st["eng_cpu"] += (SP.cpu_secs(eng_pid(eng)) or 0.0) - cpu_eng0
        self.st["decisions"] += 1
        self.st["differ"] += int(best != order[0])
        self.st["secs"].append(time.perf_counter() - t0)
        return int(best)


class SeqSearcher(Searcher2):
    """Turn-level search (arm turnseq). Sequence generation and evaluation both run on reseeded forks."""

    def choose(self, eng, st, acts, logits, dec_idx):
        t0 = time.perf_counter()
        cfg = self.cfg
        K, M = cfg["K"], cfg["M"]
        root = {"hpf": hp_frac(st), "hp": SP.hp(st), "ehp": SP.enemy_hp(st), "round": st.get("round") or 0}
        cpu_eng0 = SP.cpu_secs(eng_pid(eng)) or 0.0
        greedy0 = int(np.argmax(logits))
        rng = random.Random("%s/%d/gen" % (self.tag, dec_idx))

        def gen_pick(sp, a2, lg):
            if sp["m"] == 0:
                return int(np.argmax(lg))
            p = np.exp(lg - lg.max())
            p /= p.sum()
            return int(rng.choices(range(len(a2)), weights=p)[0])

        gens = [{"seed": sub_seed(self.tag, dec_idx, "g", m), "m": m, "gen": True} for m in range(M)]
        seqs, seen = [], set()
        for g in sorted(self._run(eng, gens, root, gen_pick), key=lambda x: x["m"]):
            key = json.dumps(g["taken"], sort_keys=True)
            if g["taken"] and key not in seen and g["taken"][0] in acts:
                seen.add(key)
                seqs.append(g["taken"])
        if not seqs or seqs[0][0] != acts[greedy0]:
            seqs.insert(0, [acts[greedy0]])  # the greedy first action is always the gate's baseline
        evals = [{"seed": sub_seed(self.tag, dec_idx, j), "script": q, "q": qi, "j": j}
                 for qi, q in enumerate(seqs) for j in range(K)]
        scores = {}
        for sp in self._run(eng, evals, root):
            scores[(sp["q"], sp["j"])] = self._score(sp["s"], root)
        best_q, best_gain = 0, 0.0
        base = {j: scores[(0, j)] for j in range(K) if (0, j) in scores}
        for qi in range(1, len(seqs)):
            d = [scores[(qi, j)] - base[j] for j in base if (qi, j) in scores]
            if len(d) < 2:
                continue
            m, se = float(np.mean(d)), float(np.std(d, ddof=1)) / np.sqrt(len(d))
            if m > 2.0 * se and m > 1e-9 and m > best_gain:
                best_q, best_gain = qi, m
        best = acts.index(seqs[best_q][0])
        self.st["eng_cpu"] += (SP.cpu_secs(eng_pid(eng)) or 0.0) - cpu_eng0
        self.st["decisions"] += 1
        self.st["differ"] += int(best != greedy0)
        self.st["secs"].append(time.perf_counter() - t0)
        return int(best)


def play_combat(eng, drv, st, searcher=None, max_steps=600):
    hp0, n_dec, rounds = SP.hp(st), 0, st.get("round") or 1
    for _ in range(max_steps):
        if st.get("decision") == "game_over" or not SP.in_combat(st):
            break
        rounds = st.get("round") or rounds
        acts = drv.acts(st)
        if not acts or len(drv.banned) > 30 or drv.repeat >= 20:
            break
        if len(acts) == 1:
            a = acts[0]
        else:
            lg, _ = drv.pol([(st, acts)], drv.asc)[0]
            if searcher is not None and st.get("decision") == "combat_play":
                a = acts[searcher.choose(eng, st, acts, lg, n_dec)]
            else:
                a = acts[int(np.argmax(lg))]
            n_dec += 1
        st, _ = drv.apply(st, a)
    dead = st.get("decision") == "game_over" and not st.get("victory")
    still = SP.in_combat(st)
    return st, {
        "win": (not dead) and not still,
        "dead": dead,
        "unfinished": still,
        "hp_start": hp0,
        "hp_end": 0 if dead else SP.hp(st),
        "decisions": n_dec,
        "rounds": rounds,
    }


class Fight:
    def __init__(self, fid, seed, asc, parent, drv_state, info, n_arms):
        self.fid, self.seed, self.asc, self.parent, self.info = (
            fid,
            seed,
            asc,
            parent,
            info,
        )
        self.drv_state = drv_state
        self.cv = threading.Condition()
        self.forked = 0
        self.n_arms = n_arms


class Study:
    def __init__(self, a):
        self.a = a
        self.pol = BatchPolicy(a.ckpt)
        self.arms = [x for x in a.arms.split(",") if x]
        self.out = open(a.out, "a")
        self.olock = threading.Lock()
        self.tasks = queue.Queue()
        self.mem = []
        self.n_err = 0

    def write(self, rec):
        with self.olock:
            self.out.write(json.dumps(rec) + "\n")
            self.out.flush()

    def arm_worker(self):
        while True:
            t = self.tasks.get()
            if t is None:
                return
            fight, arm = t
            ch = None
            try:
                with fight.cv:
                    try:
                        ch, cst = fight.parent.fork(None, timeout=30)
                    finally:
                        fight.forked += 1
                        fight.cv.notify_all()
                d = SP.Driver(ch, self.pol, fight.asc)
                bn, nb, lk, rp = fight.drv_state
                d.banned, d.noop_ban, d.last_key, d.repeat = list(bn), list(nb), lk, rp
                srch = (SeqSearcher if ARMS[arm].get("seq") else Searcher2)(
                    self.pol,
                    fight.asc,
                    ARMS[arm],
                    self.a.P,
                    "%s/%d" % (fight.seed, fight.fid),
                    self.mem,
                )
                t0 = time.perf_counter()
                _, r = play_combat(ch, d, cst, srch)
                s = srch.st
                r.update(
                    {
                        "search_decisions": s["decisions"],
                        "differ": s["differ"],
                        "sims": s["sims"],
                        "sim_steps": s["sim_steps"],
                        "fork_fail": s["fork_fail"],
                        "sim_err": s["sim_err"],
                        "fallback": s["fallback"],
                        "rows": s["rows"],
                        "truncated": s["truncated"],
                        "child_cpu": round(s["child_cpu"], 3),
                        "eng_cpu": round(s["eng_cpu"], 3),
                        "secs_total": round(time.perf_counter() - t0, 2),
                        "secs_med": round(float(np.median(s["secs"])), 3)
                        if s["secs"]
                        else None,
                    }
                )
                self.write(dict(fight.info, arm=arm, **r))
            except Exception as e:
                self.n_err += 1
                print("ARM_ERR", fight.seed, fight.fid, arm, repr(e)[:300], flush=True)
            finally:
                if ch is not None:
                    ch.close()

    def run_seed(self, i):
        a = self.a
        seed = "srch_%05d" % i
        assert not seed.startswith("eval_")
        asc = (9, 10)[i % 2]
        elite_ok = (i % a.elite_every) == 0
        env = SP.SrchEnv(ascension=asc, timeout=60)
        drv = SP.Driver(env, self.pol, asc)
        st = env.reset(seed)
        nf = 0
        try:
            while (
                st.get("decision") != "game_over"
                and int((st.get("context") or {}).get("act") or 1) == 1
                and drv.steps < 3000
            ):
                ctx = st.get("context") or {}
                rt = ctx.get("room_type")
                if (
                    st.get("decision") == "combat_play"
                    and rt in BIG
                    and (rt == "Boss" or elite_ok)
                ):
                    info = {
                        "seed": seed,
                        "asc": asc,
                        "fid": nf,
                        "floor": ctx.get("floor"),
                        "room": rt,
                        "enemies": [e.get("name") for e in st.get("enemies") or []],
                        "hp_start": SP.hp(st),
                        "max_hp": (st.get("player") or {}).get("max_hp"),
                    }
                    fight = Fight(
                        nf,
                        seed,
                        asc,
                        env,
                        (
                            list(drv.banned),
                            list(drv.noop_ban),
                            drv.last_key,
                            drv.repeat,
                        ),
                        info,
                        len(self.arms),
                    )
                    for arm in self.arms:
                        self.tasks.put((fight, arm))
                    with fight.cv:
                        while fight.forked < fight.n_arms:
                            fight.cv.wait()
                    t0 = time.perf_counter()
                    st, r = play_combat(env, drv, st, None)
                    r["secs_total"] = round(time.perf_counter() - t0, 2)
                    self.write(dict(info, arm="raw", **r))
                    nf += 1
                    continue
                acts = drv.acts(st)
                if not acts or len(drv.banned) > 30 or drv.repeat >= 20:
                    break
                act = (
                    acts[0]
                    if len(acts) == 1
                    else acts[int(np.argmax(self.pol([(st, acts)], asc)[0][0]))]
                )
                st, _ = drv.apply(st, act)
        finally:
            env.close()  # every arm of the last fight has forked already (the driver waited for it)
        return nf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--start", type=int, default=1000)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument(
        "--A",
        type=int,
        default=2,
        help="concurrent arm threads (each: 1 arm engine + P sims)",
    )
    ap.add_argument(
        "--P", type=int, default=4, help="concurrent simulation children per arm"
    )
    ap.add_argument(
        "--elite_every",
        type=int,
        default=3,
        help="search arms on Elite fights of seeds i %% this == 0",
    )
    ap.add_argument("--out", required=True)
    ap.add_argument("--mem_out", default=None)
    a = ap.parse_args()
    sys.setswitchinterval(0.0002)  # the GPU server thread must get the GIL quickly (default 5 ms)
    S = Study(a)
    print("ckpt iter", S.pol.iter, "arms", S.arms, flush=True)
    ws = [threading.Thread(target=S.arm_worker, daemon=True) for _ in range(a.A)]
    for w in ws:
        w.start()
    t0, c0 = time.time(), time.process_time()
    for i in range(a.start, a.start + a.n):
        try:
            nf = S.run_seed(i)
        except Exception as e:
            print("SEED_ERR", i, repr(e)[:300], flush=True)
            continue
        print(
            "SEED",
            i,
            "fights",
            nf,
            "elapsed %.0f" % (time.time() - t0),
            "py_cpu %.0f" % (time.process_time() - c0),
            "rows",
            S.pol.rows,
            "gpu_calls",
            S.pol.calls,
            "gpu_s %.0f" % S.pol.gpu_secs,
            "qsize",
            S.tasks.qsize(),
            "arm_err",
            S.n_err,
            flush=True,
        )
        if a.mem_out and S.mem:
            with open(a.mem_out, "w") as f:
                json.dump(S.mem, f)
    for _ in ws:
        S.tasks.put(None)
    for w in ws:
        w.join()
    print(
        "DONE elapsed %.0f py_cpu %.0f rows %d"
        % (time.time() - t0, time.process_time() - c0, S.pol.rows),
        flush=True,
    )


if __name__ == "__main__":
    sys.exit(main())
