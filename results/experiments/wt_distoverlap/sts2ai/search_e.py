# -*- coding: utf-8 -*-
"""Question E of the search study: does visible-information search beat the raw greedy policy?

For each seed srch_NNNNN the greedy policy plays act 1 from the start (study engine, search_proto). At the
first decision of every act-1 Elite / Boss combat the engine is forked without reseed (an exact copy):
  arm ii (child): plays the combat with policy + search;
  arm i (parent): continues with the raw greedy policy (same trajectory as a raw-policy child would play;
                  fork exactness checked in smoke_fork), then the run goes on with the raw policy.
Search at each combat_play decision with > 1 legal action: candidates = top-k actions by policy logit;
for each candidate and each of K information-set samples (child of the arm-ii engine forked WITH reseed:
draw pile reshuffled, all run rng streams + Chaotic reinitialised; the K reseeds are shared by all
candidates = common random numbers), apply the candidate, then greedy policy until the next player turn
starts (end of this turn + one enemy turn) or the combat ends. Leaf score = V(leaf) + 0.1 * (HP fraction
change), death = 0.1 * (-root HP fraction): the trainer's own reward and value scale. Pick the best mean.
Never uses the real future: every simulation runs on a reseeded fork.
Writes one JSON line per fight.
"""

import argparse
import json
import random
import sys
import time

import numpy as np

try:
    import sts2ai.search_proto as SP
except ImportError:  # study copy outside the package
    import search_proto as SP
from sts2ai.actions import legal_actions

BIG = ("Elite", "Boss")


def room(st):
    return (st.get("context") or {}).get("room_type")


def act_of(st):
    return int((st.get("context") or {}).get("act") or 1)


def hp_frac(st):
    p = st.get("player") or {}
    return float(p.get("hp") or 0) / max(float(p.get("max_hp") or 1), 1.0)


def leaf_sig(st):
    hand = tuple(sorted(c.get("id") or "" for c in st.get("hand") or []))
    ints = tuple(
        tuple(
            (i.get("type"), i.get("damage"), i.get("hits"))
            for i in (e.get("intents") or [])
        )
        for e in st.get("enemies") or []
    )
    return hand, ints


class Searcher:
    def __init__(self, pol, asc, k, K, P, rng):
        self.pol, self.asc, self.k, self.K, self.P, self.rng = pol, asc, k, K, P, rng
        self.st = {
            "decisions": 0,
            "differ": 0,
            "sims": 0,
            "sim_steps": 0,
            "fork_fail": 0,
            "secs": [],
            "sim_timeouts": 0,
            "div_hand": [],
            "div_int": [],
            "fallback": 0,
        }

    def choose(self, eng, st, acts, logits):
        """Index into acts chosen by search (logits: policy logits over acts)."""
        t0 = time.perf_counter()
        order = list(np.argsort(-logits, kind="stable"))
        cands = order[: self.k]
        seeds = [self.rng.getrandbits(62) for _ in range(self.K)]
        root_hp, root_round = hp_frac(st), st.get("round")
        scores = {c: [] for c in cands}
        leaves = {c: [] for c in cands}
        pending = [(c, j) for c in cands for j in range(self.K)]
        active, done = [], []
        while pending or active:
            while pending and len(active) < self.P:
                c, j = pending.pop(0)
                ch = None
                for _ in range(2):
                    try:
                        ch, s0 = eng.fork(seeds[j], timeout=15)
                        break
                    except SP.E.EngineError:
                        self.st["fork_fail"] += 1
                if ch is None:
                    continue
                d = SP.Driver(ch, self.pol, self.asc)
                active.append(
                    {"c": c, "ch": ch, "d": d, "s": s0, "first": acts[c], "n": 0}
                )
                self.st["sims"] += 1
            if not active:
                break
            # choose an action for every active simulation (first: the candidate; then greedy)
            need = []
            for sm in active:
                s = sm["s"]
                if sm["first"] is not None:
                    sm["a"] = sm["first"]
                    sm["first"] = None
                    continue
                a2 = sm["d"].acts(s)
                if not a2:
                    sm["a"] = None
                elif len(a2) == 1:
                    sm["a"] = a2[0]
                else:
                    sm["a"] = a2
                    need.append(sm)
            if need:
                outs = self.pol([(sm["s"], sm["a"]) for sm in need], self.asc)
                for sm, (lg, _) in zip(need, outs):
                    sm["a"] = sm["a"][int(np.argmax(lg))]
            for sm in active:
                if sm["a"] is not None:
                    sm["ch"].post(sm["a"])
            still = []
            for sm in active:
                fin = sm["a"] is None
                if not fin:
                    try:
                        nxt = sm["ch"]._read()
                    except SP.E.EngineError:
                        self.st["sim_timeouts"] += 1
                        fin = True
                        sm["bad"] = True
                    else:
                        s2, _ = sm["d"].absorb(sm["s"], sm["a"], nxt)
                        sm["s"] = s2
                        sm["n"] += 1
                        self.st["sim_steps"] += 1
                        s = s2
                        if (
                            s.get("decision") == "game_over"
                            or not SP.in_combat(s)
                            or (
                                s.get("decision") == "combat_play"
                                and (s.get("round") or 0) > (root_round or 0)
                            )
                            or sm["n"] >= 40
                            or len(sm["d"].banned) > 30
                            or sm["d"].repeat >= 20
                        ):
                            fin = True
                if fin:
                    sm["ch"].close()
                    if not sm.get("bad"):
                        done.append(sm)
                else:
                    still.append(sm)
            active = still
        # leaf values in one batch
        vals = []
        live = [sm for sm in done if sm["s"].get("decision") != "game_over"]
        if live:
            items = []
            for sm in live:
                la = legal_actions(sm["s"], self.rng) or [{"action": "proceed"}]
                items.append((sm["s"], la))
            vals = [v for _, v in self.pol(items, self.asc)]
        vmap = {id(sm): v for sm, v in zip(live, vals)}
        for sm in done:
            s = sm["s"]
            if s.get("decision") == "game_over":
                sc = 0.1 * (0.0 - root_hp)
            else:
                sc = vmap[id(sm)] + 0.1 * (hp_frac(s) - root_hp)
            scores[sm["c"]].append(sc)
            leaves[sm["c"]].append(leaf_sig(s))
        best, best_v = cands[0], None
        for c in cands:
            if scores[c]:
                m = float(np.mean(scores[c]))
                if best_v is None or m > best_v + 1e-9:
                    best, best_v = c, m
        if best_v is None:
            self.st["fallback"] += 1
        for c in cands:
            if len(leaves[c]) >= 2:
                self.st["div_hand"].append(len({x[0] for x in leaves[c]}))
                self.st["div_int"].append(len({x[1] for x in leaves[c]}))
        self.st["decisions"] += 1
        self.st["differ"] += int(best != order[0])
        self.st["secs"].append(time.perf_counter() - t0)
        return int(best)


def play_combat(eng, drv, st, searcher=None, max_steps=500):
    """Play the current combat to its end. Returns (final state, combat stats)."""
    hp0, n_dec, rounds0 = SP.hp(st), 0, st.get("round") or 1
    for _ in range(max_steps):
        if st.get("decision") == "game_over" or not SP.in_combat(st):
            break
        rounds0 = st.get("round") or rounds0
        acts = drv.acts(st)
        if not acts or len(drv.banned) > 30 or drv.repeat >= 20:
            break
        if len(acts) == 1:
            a = acts[0]
        else:
            lg, _ = drv.pol([(st, acts)], drv.asc)[0]
            if searcher is not None and st.get("decision") == "combat_play":
                a = acts[searcher.choose(eng, st, acts, lg)]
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
        "rounds": (st.get("round") or rounds0),
    }


def run_seed(seed, asc, pol, a, out):
    env = SP.SrchEnv(ascension=asc, timeout=60)
    drv = SP.Driver(env, pol, asc)
    st = env.reset(seed)
    nf = 0
    try:
        while (
            st.get("decision") != "game_over" and act_of(st) == 1 and drv.steps < 3000
        ):
            if st.get("decision") == "combat_play" and room(st) in BIG:
                ctx = st.get("context") or {}
                rec = {
                    "seed": seed,
                    "asc": asc,
                    "floor": ctx.get("floor"),
                    "room": room(st),
                    "enemies": [e.get("name") for e in st.get("enemies") or []],
                    "hp_start": SP.hp(st),
                    "max_hp": (st.get("player") or {}).get("max_hp"),
                }
                # arm ii: exact copy, policy + search
                t0 = time.perf_counter()
                ch, cst = env.fork(None, timeout=30)
                sdrv = SP.Driver(ch, pol, asc)
                sdrv.banned, sdrv.noop_ban, sdrv.last_key, sdrv.repeat = (
                    list(drv.banned),
                    list(drv.noop_ban),
                    drv.last_key,
                    drv.repeat,
                )
                srch = Searcher(
                    pol, asc, a.k, a.K, a.P, random.Random("%s/%d" % (seed, nf))
                )
                _, r2 = play_combat(ch, sdrv, cst, srch)
                ch.close()
                s = srch.st
                r2.update(
                    {
                        "search_decisions": s["decisions"],
                        "differ": s["differ"],
                        "sims": s["sims"],
                        "sim_steps": s["sim_steps"],
                        "fork_fail": s["fork_fail"],
                        "sim_timeouts": s["sim_timeouts"],
                        "fallback": s["fallback"],
                        "secs_total": round(time.perf_counter() - t0, 2),
                        "secs_med": round(float(np.median(s["secs"])), 3)
                        if s["secs"]
                        else None,
                        "secs_p90": round(float(np.percentile(s["secs"], 90)), 3)
                        if s["secs"]
                        else None,
                        "div_hand_mean": round(float(np.mean(s["div_hand"])), 3)
                        if s["div_hand"]
                        else None,
                        "div_int_mean": round(float(np.mean(s["div_int"])), 3)
                        if s["div_int"]
                        else None,
                    }
                )
                # arm i: the parent continues with the raw greedy policy
                t1 = time.perf_counter()
                st, r1 = play_combat(env, drv, st, None)
                r1["secs_total"] = round(time.perf_counter() - t1, 2)
                rec["raw"], rec["search"] = r1, r2
                out.write(json.dumps(rec) + "\n")
                out.flush()
                nf += 1
                continue
            acts = drv.acts(st)
            if not acts or len(drv.banned) > 30 or drv.repeat >= 20:
                break
            if len(acts) == 1:
                act = acts[0]
            else:
                lg, _ = pol([(st, acts)], asc)[0]
                act = acts[int(np.argmax(lg))]
            st, _ = drv.apply(st, act)
    finally:
        env.close()
    return nf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", default="/sts2_ai/runs/ppo_v2mc/ckpt_it02340.pt")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument(
        "--stride",
        type=int,
        default=1,
        help="worker count; this worker plays start, start+stride, ...",
    )
    ap.add_argument("--asc", default="9,10", help="ascension by seed index (cycled)")
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--K", type=int, default=4)
    ap.add_argument("--P", type=int, default=3, help="concurrent simulation children")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ascs = [int(x) for x in a.asc.split(",")]
    pol = SP.Policy(a.ckpt, threads=1)
    t0 = time.time()
    with open(a.out, "a") as out:
        for i in range(a.start, a.start + a.n * a.stride, a.stride):
            seed = "srch_%05d" % i
            assert not seed.startswith("eval_")
            try:
                nf = run_seed(seed, ascs[i % len(ascs)], pol, a, out)
            except Exception as e:  # one bad seed must not stop the study; logged
                print("SEED_ERR", seed, repr(e)[:300], flush=True)
                continue
            print(
                "SEED",
                seed,
                "fights",
                nf,
                "elapsed %.0fs" % (time.time() - t0),
                "pol_rows",
                pol.n_rows,
                "pol_secs %.0f" % pol.secs,
                flush=True,
            )


if __name__ == "__main__":
    sys.exit(main())
