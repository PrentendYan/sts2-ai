# -*- coding: utf-8 -*-
"""Play whole runs and record the non-combat decisions (sts2ai.decision_log) plus a per-fight table.

Every run starts from start_run and plays to the end (no reload, no rewind, no fork); only start_run, action and
(--combat solver) teacher_action are sent to the engine.

Combat (--combat):
  policy  every combat move from the policy (sampled, or argmax with --greedy 1).
  solver  every multi-option combat move (combat_play and in-combat card_select) is asked of the engine's
          true-information CombatSolver (teacher_action; profile / budget / DOP via --solver_profile /
          --solver_budget_ms / --solver_dop). A failed / unmappable / engine-rejected solver move falls back to the
          policy for that step and is counted; the next solver call then re-searches (reset).
Non-combat moves come from the policy; at the recorded decision kinds the move is replaced with probability
--explore_eps by a uniform pick among the legal options. Removal is explored harder: at a shop where remove_card is
legal it is picked with probability --explore_eps_remove, and at a removal card_select (shop or event) the card is a
uniform pick with that probability; event choices use --explore_eps_event. Event records list every shown option
(options_all, with text_key). The solver uses hidden information inside the engine; the records only carry
the whitelisted visible view (decision_log.visible_view).

Map and rest site (kinds map / rest, decision_log.NEW_KINDS):
  map   every map_select with more than one next node is recorded; the act map is read with the engine's
        read-only get_map (TeacherEnv.get_map; --combat solver only, otherwise no route features) and every
        candidate carries its node type and route features (decision_log.route_features); the compact act map is
        stored in the first record of a run that sees it (map, map_id). Exploration: uniform over the next nodes
        with probability --explore_eps_map.
  rest  every rest_site with more than one enabled option, and the card_select right after a rest option
        (Smith: the card to upgrade), are recorded. Exploration is two-level: at the rest site, with probability
        --explore_eps_rest a uniform pick among the options; when that exploration step picked an option that
        opens a card selection, the card is a uniform pick among the select_cards candidates (eps 1, explore_src
        rest_chain); otherwise the card selection explores on its own with probability --explore_eps_rest
        (uniform over the select_cards candidates; skip is never an exploration pick).
  Both kinds' records carry sample = {eps, support (candidate indices of the uniform pick), follow (who picks
  otherwise: policy_sample / policy_greedy / scorer)} and mu_chosen, the probability of the chosen candidate under
  the generator's behaviour at that step: eps * [chosen in support] / |support| + (1 - eps) * f(chosen), f = policy
  probability (policy_sample), argmax indicator (policy_greedy / scorer); null when unknown (scorer on an
  exploration step). A Smith upgrade's joint probability is the product of the two steps' mu_chosen.
Act-start Ancient: when a map_select offers the act's Ancient start node, the engine also offers its children
(skipping the Ancient), which the real game does not allow; those nodes are removed from the legal actions of every
step (decision_log.drop_ancient_bypass), so the Ancient is always entered (the step is then a forced move and is not
recorded). Run records count such steps (ancient_bypass_blocked; repeated tries of one step after an engine error
count again).
Run records carry noncombat_inv: per "<engine decision>|<room_type>|<kind or ->" [steps, steps with more than one
legal action] for every non-combat_play state answered, and map_read {ok, fail}.

Drafting (--draft): policy (default) as above. scorer_value / scorer_imit: at the recorded kinds, a step that is
not an exploration step takes the candidate with the highest score of the human-data scorer (sts2ai.scorer.infer,
files in --scorer_dir: best.pt vocab.json prices.json engine_table.json [changed_cards.json]); scorer_value uses the
value score (win probability after the option), scorer_imit the imitation score (value score for events, which have
no imitation head). A decision with any candidate the scorer cannot score (event card_select, unseen event option,
unknown card / relic, scorer error) falls back to the policy; so does a shop screen after SHOP_CAP scorer purchases
(loop guard). Records carry draft_by (scorer / policy / explore), the scorer's per-candidate scores and the fallback
reason; run records carry per-kind counts (draft.by_kind). The scorer runs on the worker's CPU (torch 1 thread).
scorer_sim uses the simulation-data scorer (sts2ai.scorer.sim_infer, --scorer_dir with best.pt vocab.json names.json;
score = mean predicted milestone probability of the after-state; it scores every candidate, so it never falls back
except on a scorer error or the shop cap; --scorer_head picks the scored output: mean (default) / win_act3 (P(win) in
act >= 3) / win_all (P(win); records carry scorer_head = mean / win). A kind the scorer does not support (scorer attribute kinds, default the
five of decision_log.KINDS; i.e. map / rest with the current scorers) falls back to the policy with reason
unsupported_kind. --draft_kinds limits the scorer to the listed kinds (the others stay with the policy); --skip_chars skips the
run indices of the listed characters (same seeds / index layout as a run without it).
hybrid (route c) uses the scorer_sim scorer under the policy: C = candidates with policy probability >= --hyb_pmin
plus the policy pick a_p; the scorer's best a_s in C replaces a_p only when score(a_s) - score(a_p) >= --hyb_tau
(sts2ai.hybrid.hybrid_pick). Rest sites always stay with the policy. Records carry hybrid {a_p a_s override diff
p_as n_c} and draft_by scorer (override) / policy; draft.by_kind counts hyb (rule steps), scorer (overrides),
fallback (scorer error / unscored / shop cap; the policy decides).

Runs: index i in [--start, --start + --n); seed "<seed_prefix>_<i:07d>"; character = chars[i % len(chars)];
or drawn from --char_weights; ascension drawn from --asc_mix (e.g. 10:0.7,5:0.2,0:0.1) with a per-index rng (or fixed --asc). Seeds with prefix
acc_ are reserved for acceptance tests and refused unless --allow_acc_seeds 1.

Workers: --procs P forks P workers (worker k takes the indices with i % P == k), or run one worker with
--worker_id k --n_workers P (what launch scripts use). Each worker writes its own files into --out_dir:
  w<k>_decisions_<part>.jsonl / w<k>_runs_<part>.jsonl   normal runs, a new part every --roll_runs runs and on restart
  w<k>_decisions_abnormal.jsonl / w<k>_runs_abnormal.jsonl  runs that ended abnormally
A run is complete when its run record is written (decisions first, then the run record): a restart in the same
out_dir skips every index that has a run record in any w*_runs_*.jsonl; decision lines whose run_id has no run
record belong to an interrupted run and must be dropped by the reader. A run whose engine cannot even start is not
written (the index stays open); after 3 such runs in a row the worker exits with status 3. A file named STOP in out_dir makes workers
exit after their current run. CombatSolver's own diagnostic log is off unless --solver_log 1; engine stderr is off
unless --engine_log 1. Run records carry versions (engine / game identification, generator commit).
"""

import argparse
import glob
import hashlib
import json
import multiprocessing as mp
import os
import random
import re
import time

import numpy as np
import torch

import sts2ai.decision_log as DL
from sts2ai.actions import legal_actions
from sts2ai.fight_log import COMBAT_ROOMS, FightTracker
from sts2ai.hybrid import hyb_kind_ok, hybrid_pick

_W = {}  # per-worker globals (actor, args)
ANCIENT_BLOCK = {"steps": 0}  # act-start map steps where the Ancient bypass nodes were removed (this run)
SHOP_CAP = 12  # scorer-driven purchases on one shop screen before the policy takes over (loop guard)


def parse_asc_mix(s):
    """ "10:0.7,5:0.2,0:0.1" -> [(10, 0.7), (5, 0.2), (0, 0.1)] (weights renormalised)."""
    out = []
    for part in [p for p in s.split(",") if p.strip()]:
        a, w = part.split(":")
        out.append((int(a), float(w)))
    tot = sum(w for _, w in out)
    if not out or tot <= 0:
        raise ValueError("bad --asc_mix %r" % s)
    return [(a, w / tot) for a, w in out]


def check_seed_prefix(prefix, allow_acc):
    if ("%s_" % prefix).lower().startswith("acc_") and not allow_acc:
        raise SystemExit(
            "seed prefix %r is in the reserved acc_* range (acceptance only); "
            "pass --allow_acc_seeds 1 to use it" % prefix
        )


def parse_char_weights(s):
    """"Ironclad:1,Fool:2" -> [("Ironclad", 1/3), ("Fool", 2/3)]."""
    out = [(n.strip(), float(w)) for n, w in (p.split(":") for p in s.split(",") if p.strip())]
    tot = sum(w for _, w in out)
    if not out or tot <= 0:
        raise ValueError("bad --char_weights %r" % s)
    return [(n, w / tot) for n, w in out]


def _draw(mix, r):
    acc = 0.0
    for v, w in mix:
        acc += w
        if r < acc:
            return v
    return mix[-1][0]


def task_for(i, prefix, chars, mix, asc_fixed, char_mix=None):
    """(char, seed, asc, run_id, idx) of run index i: character drawn from char_mix (per-index rng) or rotated."""
    if char_mix:
        char = _draw(char_mix, random.Random("char|%s|%d" % (prefix, i)).random())
    else:
        char = chars[i % len(chars)]
    if mix:
        asc = _draw(mix, random.Random("asc|%s|%d" % (prefix, i)).random())
    else:
        asc = asc_fixed
    seed = "%s_%07d" % (prefix, i)
    return char, seed, asc, "%s_%s_A%d" % (seed, char, asc), i


_IDX_RE = re.compile(r'"idx": (\d+)')


def done_indices(out_dir):
    """Run indices that already have a run record (normal or abnormal) in out_dir."""
    done = set()
    for p in glob.glob(os.path.join(out_dir, "w*_runs_*.jsonl")):
        with open(p) as f:
            for line in f:
                m = _IDX_RE.search(line)
                if m and line.endswith("}\n"):  # a torn last line of an interrupted write does not count
                    done.add(int(m.group(1)))
    return done


class ShardWriter:
    """Per-worker output files; normal runs roll to a new part every `roll` runs and on every restart."""

    def __init__(self, out_dir, wid, roll):
        self.out_dir, self.wid, self.roll = out_dir, wid, roll
        parts = [
            int(m.group(1))
            for p in glob.glob(os.path.join(out_dir, "w%03d_runs_*.jsonl" % wid))
            for m in [re.search(r"_runs_(\d+)\.jsonl$", p)]
            if m
        ]
        self.part = max(parts) + 1 if parts else 0
        self.n_in_part, self.files = 0, None
        self.abn = {
            k: open(os.path.join(out_dir, "w%03d_%s_abnormal.jsonl" % (wid, k)), "a")
            for k in ("decisions", "runs")
        }

    def _open(self):
        self.files = {
            k: open(
                os.path.join(
                    self.out_dir, "w%03d_%s_%04d.jsonl" % (self.wid, k, self.part)
                ),
                "a",
            )
            for k in ("decisions", "runs")
        }

    def write(self, rr, recs):
        if rr["abnormal"]:
            files = self.abn
        else:
            if self.files is None:
                self._open()
            files = self.files
        files["decisions"].write(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in recs)
        )
        files["decisions"].flush()
        files["runs"].write(json.dumps(rr, ensure_ascii=False) + "\n")
        files["runs"].flush()
        if not rr["abnormal"]:
            self.n_in_part += 1
            if self.n_in_part >= self.roll:
                self.close_part()
                self.part += 1

    def close_part(self):
        if self.files is not None:
            for f in self.files.values():
                f.close()
        self.files, self.n_in_part = None, 0

    def close(self):
        self.close_part()
        for f in self.abn.values():
            f.close()


def engine_cpu(env):
    """CPU seconds (user + sys) used so far by the env's engine process (0 when there is none)."""
    try:
        with open("/proc/%d/stat" % env.proc.pid) as f:
            x = f.read().rsplit(")", 1)[1].split()
        return (int(x[11]) + int(x[12])) / os.sysconf("SC_CLK_TCK")
    except Exception:
        return 0.0


def _make_actor_cls():
    import sts2ai.ppo as P
    import sts2ai.ppo_fast2 as F2  # noqa: F401  (sets P.encode = encode2, STS2_V2_STATE=1)
    from sts2ai.obs2 import OBS_KEYS2, encode2

    last = {}

    def enc(state, acts, ascension=0):
        last["state"], last["acts"] = state, acts
        return encode2(state, acts, ascension)

    P.encode = enc
    base_legal = P.legal_actions

    def legal(state, rng):  # every action list of the run (policy, exploration, scorer) goes through this
        acts = base_legal(state, rng)
        out = DL.drop_ancient_bypass(state, acts)
        if len(out) < len(acts):
            ANCIENT_BLOCK["steps"] += 1
        return out

    P.legal_actions = legal

    class LogActor(P.Actor):
        """ppo.Actor with a local Net2, full action probabilities, exploration, decision logging and the solver."""

        def setup(self, net, greedy, eps, eps_remove, eps_event, solver, eps_map=0.3, eps_rest=0.5):
            self.net, self.greedy_pol, self.eps, self.eps_remove = (
                net,
                greedy,
                eps,
                eps_remove,
            )
            self.eps_event, self.eps_map, self.eps_rest = eps_event, eps_map, eps_rest
            self.cur_map, self.rest_chain, self.map_read = None, False, {"ok": 0, "fail": 0}
            self.solver = solver  # None or {"budget_ms": int}
            self.prev, self.pending, self.log, self.rr, self.fl = (
                None,
                None,
                None,
                None,
                None,
            )
            self.last_src, self.need_reset, self.solver_errs = None, True, []
            self.draft, self.scorer, self.draft_kinds = "policy", None, None
            self.hyb_pmin, self.hyb_tau = 0.10, 0.0
            self.dcount, self.dwhy, self.shop_key, self.shop_n, self.extra = {}, {}, None, 0, None
            self.head_step = None

        def _scorer_pick(self, st, kind, src, acts):
            """(index, per-candidate scores, None) or (None, scores or None, fallback reason)."""
            rec = {"char": self.log.head["char"], "asc": self.log.head["asc"], "kind": kind, "source": src,
                   "visible": DL.visible_view(st), "path": [list(x) for x in self.log.path],
                   "candidates": DL.candidates(st, acts, self.cur_map if kind == "map" else None),
                   "ptk": (self.prev or {}).get("text_key")}
            try:
                res = self.scorer.score(rec)
                self.head_step = res.get("head")
            except Exception as e:  # scorer bug / unexpected record: policy decides, reason is counted
                return None, None, "scorer_error %s" % type(e).__name__
            cs = [{"k": c["k"], "score": c["score"], "imitation": c.get("imitation"),
                   **({"reason": c["reason"]} if c.get("reason") else {})} for c in res["candidates"]]
            if res.get("state_unknown"):
                cs.append({"state_unknown": res["state_unknown"][:4]})
            miss = [c for c in res["candidates"] if c["score"] is None]
            if miss or not res["candidates"]:
                return None, cs, "unscored: %s" % (miss[0]["reason"] or "").split(":")[0] if miss else "empty"
            key = "imitation" if self.draft == "scorer_imit" and kind != "event" else "score"
            vals = [c[key] for c in res["candidates"]]
            return int(max(range(len(vals)), key=lambda j: vals[j])), cs, None

        def _read_map(self):
            """The act map from the engine's read-only get_map, or None (env without it / engine error)."""
            if not hasattr(self.env, "get_map"):
                return None
            m = self.env.get_map()
            if m.get("type") != "map":
                self.map_read["fail"] += 1
                return None
            self.map_read["ok"] += 1
            return m

        def _explore_new(self, kind, src, acts, n):
            """Exploration at map / rest: (index or None, eps, support)."""
            if kind == "map":
                eps, sup = self.eps_map, list(range(n))
            else:
                sel = [j for j in range(n) if acts[j]["action"] == "select_cards"]
                sup = sel if src == "rest_card_select" and sel else list(range(n))
                eps = 1.0 if src == "rest_card_select" and self.rest_chain else self.eps_rest
            if eps >= 1.0 and sup:  # chained step: always a uniform pick
                return sup[self.rr.randrange(len(sup))], 1.0, sup
            if len(sup) < 2:  # nothing to explore: the step follows the policy (eps 0)
                return None, 0.0, sup
            if self.rr.random() < eps:
                return sup[self.rr.randrange(len(sup))], eps, sup
            return None, eps, sup

        def _solver_pick(self, st, acts):
            """Index of the solver's move in acts (appending a select_cards pick the action list lacks), or None."""
            fl = self.fl
            fl.bump("calls")
            r = self.env.teacher_action(self.solver["budget_ms"], reset=self.need_reset)
            self.need_reset = False
            if r.get("searched"):
                fl.bump("searches")
                fl.bump("search_ms", int(r.get("search_ms") or 0))
                fl.bump("time_limited", int(r.get("boundary") == "TimeLimit"))
            if not r.get("action"):
                err = str(r.get("error") or "")
                fl.bump("no_plan" if err.startswith("no planned choice") else "fail")
                if len(self.solver_errs) < 6 and err[:160] not in self.solver_errs:
                    self.solver_errs.append(err[:160])
                return None
            cand = {"action": r["action"]}
            if r.get("args"):
                cand["args"] = r["args"]
            if cand in acts:
                return acts.index(cand)
            if cand["action"] == "select_cards" and st.get("decision") == "card_select":
                acts.append(
                    cand
                )  # legal_actions samples subsets; the engine checks the solver's pick itself
                return len(acts) - 1
            fl.bump("unmappable")
            return None

        @torch.no_grad()
        def _policy(self, obs, greedy):
            st, acts = last["state"], last["acts"]
            ctx = st.get("context") or {}
            d = st.get("decision")
            kind, src = DL.classify(st, self.prev)
            combat = (
                kind is None
                and d in ("combat_play", "card_select")
                and ctx.get("room_type") in COMBAT_ROOMS
            )
            self.last_src = None
            if combat:
                self.fl.bump("decisions")
                if self.solver is not None:
                    k = self._solver_pick(st, acts)
                    if k is not None:
                        self.last_src = "solver"
                        return k, 0.0, 0.0
                    self.need_reset = True
                    self.fl.bump("fallback")
                self.last_src = "policy"
            x = [torch.from_numpy(obs[k]).unsqueeze(0) for k in OBS_KEYS2]
            n_tok = max(int((obs["tg"] < self.g2).sum()), 1)
            for i, k in enumerate(
                OBS_KEYS2
            ):  # trim the padding tail (masked anyway: same outputs)
                if k in ("tg", "ti", "tf"):
                    x[i] = x[i][:, :n_tok]
            logits, v = self.net(*x)
            n = min(len(acts), logits.shape[1])
            p = torch.softmax(logits[0, :n].float(), 0).numpy().astype(np.float64)
            p /= p.sum()
            if self.greedy_pol:
                pol = int(np.argmax(p))
            else:
                pol = int(self.rr.choices(range(n), weights=p.tolist())[0])
            a, expl, esrc = pol, False, None
            if kind is not None:
                rm = [j for j in range(n) if acts[j]["action"] == "remove_card"]
                fmap, samp = None, None
                if kind == "map":
                    fmap = self.cur_map = self._read_map()
                if kind in DL.NEW_KINDS:
                    e, eps_u, sup = self._explore_new(kind, src, acts, n)
                    if e is not None:
                        a, expl = e, True
                        esrc = "rest_chain" if kind == "rest" and eps_u >= 1.0 else kind
                    samp = {"eps": eps_u, "support": sup}
                elif kind == "shop" and rm and self.rr.random() < self.eps_remove:
                    a, expl, esrc = rm[0], True, "remove"
                elif kind == "remove":
                    e = DL.explore_pick(self.rr, n, self.eps_remove)
                    if e is not None:
                        a, expl, esrc = e, True, "remove"
                elif kind == "event":
                    e = DL.explore_pick(self.rr, n, self.eps_event)
                    if e is not None:
                        a, expl, esrc = e, True, "event"
                else:
                    e = DL.explore_pick(self.rr, n, self.eps)
                    if e is not None:
                        a, expl, esrc = e, True, "eps"
                dby, scs, why = ("explore" if expl else "policy"), None, None
                drafted = self.scorer is not None and (self.draft_kinds is None or kind in self.draft_kinds)
                hyb = self.draft == "hybrid"
                if hyb and not hyb_kind_ok(kind, self.draft_kinds):  # rest (option + Smith pick): policy
                    drafted = False
                hres = None
                self.head_step = None
                if drafted and not expl:
                    sk = (ctx.get("act"), ctx.get("floor"))
                    if kind == "shop" and sk != self.shop_key:
                        self.shop_key, self.shop_n = sk, 0
                    if kind not in getattr(self.scorer, "kinds", DL.KINDS):
                        why = "unsupported_kind"
                    elif kind == "shop" and self.shop_n >= SHOP_CAP:
                        why = "shop_cap"
                    else:
                        j, scs, why = self._scorer_pick(st, kind, src, acts[:n])
                        if j is not None and hyb:
                            hres = hybrid_pick(p.tolist(), [c["score"] for c in scs[:n]], pol,
                                               self.hyb_pmin, self.hyb_tau)
                            if hres["override"]:
                                a, dby = hres["choice"], "scorer"
                                if kind == "shop":
                                    self.shop_n += 1
                        elif j is not None:
                            a, dby = j, "scorer"
                            if kind == "shop":
                                self.shop_n += 1
                c = self.dcount.setdefault(kind, {"scorer": 0, "fallback": 0, "explore": 0, "policy": 0})
                c["fallback" if why else dby] += 1
                if hres is not None:
                    c["hyb"] = c.get("hyb", 0) + 1
                if why:
                    self.dwhy[why] = self.dwhy.get(why, 0) + 1
                self.extra = {"draft_by": dby}
                if scs is not None:
                    self.extra["scorer"] = scs
                    if self.head_step is not None:
                        self.extra["scorer_head"] = self.head_step
                if why:
                    self.extra["draft_fallback"] = why
                if hres is not None:
                    self.extra["hybrid"] = {k: hres[k] for k in ("a_p", "a_s", "override", "diff", "p_as", "n_c")}
                if samp is not None:
                    eps_u, sup = samp["eps"], samp["support"]
                    if hres is not None:
                        follow, f = "hybrid", 1.0
                    elif dby == "scorer":
                        follow, f = "scorer", 1.0
                    elif drafted and why is None and kind in getattr(self.scorer, "kinds", DL.KINDS):
                        follow, f = "scorer", None  # exploration step of a scorer-driven kind: scorer pick unknown
                    elif self.greedy_pol:
                        follow, f = "policy_greedy", 1.0 if a == pol else 0.0
                    else:
                        follow, f = "policy_sample", float(p[a])
                    samp["follow"] = follow
                    self.extra["sample"] = samp
                    u = (1.0 / len(sup)) if a in sup and sup else 0.0
                    self.extra["mu_chosen"] = None if f is None else round(eps_u * u + (1.0 - eps_u) * f, 6)
                    if kind == "rest" and src == "rest_card_select":
                        self.extra["parent_option"] = (self.prev or {}).get("option_id")
                        self.extra["parent_explore"] = bool(self.rest_chain)
                self.pending = (st, kind, src, acts[:n], p, a, pol, expl, esrc, fmap)
            return a, 0.0, float(v[0])

        def play(self, seed, char, asc, run_id):
            from sts2ai.death_rec import DeathRec

            t0, p0 = time.monotonic(), time.process_time()
            self.env.character, self.asc, self.in_eval = char, asc, True
            self.rr = DL.run_rng(seed, char)
            self.log = DL.RunLogger(run_id, seed, char, asc)
            self.fl = FightTracker()
            self.solver_errs = []
            self.prev, self.pending, self.need_reset = None, None, True
            self.dcount, self.dwhy, self.shop_key, self.shop_n, self.extra = {}, {}, None, 0, None
            self.cur_map, self.rest_chain, self.map_read, self.inv = None, False, {"ok": 0, "fail": 0}, {}
            ANCIENT_BLOCK["steps"] = 0
            pid0 = self.env.proc.pid if self.env.proc is not None else None
            c0 = engine_cpu(self.env)
            meter = {}

            def cpu_now():
                pid = self.env.proc.pid if self.env.proc is not None else None
                return (
                    (engine_cpu(self.env) - (c0 if pid == pid0 else 0.0))
                    + time.process_time()
                    - p0
                )

            try:
                self._start(seed)
            except RuntimeError:
                meter.update(cpu=cpu_now(), wall=time.monotonic() - t0)
                return self.log, {"status": "crash:start"}, {}, meter, None
            self.log.on_state(self.state)
            self.fl.on_state(self.state)
            self.rec = DeathRec(self.state)
            deadline = t0 + _W["args"].run_secs
            while True:
                st, n0 = self.state, self.ep_steps
                self.pending = None
                rec, r, done, info = self._step(self.greedy_pol)
                if self.ep_steps > n0:  # accepted step
                    kind, src = DL.classify(st, self.prev)
                    d0 = st.get("decision")
                    if d0 != "combat_play":
                        ik = "%s|%s|%s" % (d0, (st.get("context") or {}).get("room_type"), kind or "-")
                        iv = self.inv.setdefault(ik, [0, 0])
                        iv[0] += 1
                        iv[1] += int(len(DL.drop_ancient_bypass(st, legal_actions(st, random.Random(0)))) > 1)
                    chain = False
                    if self.pending is not None:
                        ps, pk, psrc, pacts, pp, pa, ppol, pexpl, pesrc, pmap = self.pending
                        chain = pk == "rest" and psrc == "rest_site" and pexpl
                        drec = self.log.decision(
                            ps, pk, psrc, pacts, pp, pa, ppol, pexpl, n0, full_map=pmap
                        )
                        if pesrc:
                            drec["explore_src"] = pesrc
                        if self.extra:
                            drec.update(self.extra)
                        self.log.after(drec, self.state)
                    elif kind is not None:
                        self.log.forced[kind] += 1
                    self.rest_chain = chain  # an explored rest option: its card selection is a uniform pick
                    lc = self.env.last_cmd or {}
                    tk = oid = None
                    if lc.get("action") == "choose_option":
                        oi = (lc.get("args") or {}).get("option_index")
                        o = next((o for o in st.get("options") or [] if o.get("index") == oi), {})
                        tk, oid = o.get("text_key"), o.get("option_id")
                    self.prev = {
                        "dec": st.get("decision"),
                        "action": lc.get("action"),
                        "text_key": tk,
                        "kind": kind,
                        "option_id": oid,
                    }
                    if not done:
                        self.log.on_state(self.state)
                        self.fl.on_state(self.state)
                elif (
                    self.last_src == "solver" and not done
                ):  # the engine rejected the solver's move
                    self.fl.bump("exec_err")
                    self.need_reset = True
                if not done and time.monotonic() > deadline:
                    done, info = True, {"status": "run_timeout", "clear": False}
                if done:
                    ok = info.get("status") == "ok"
                    death = self.rec.finish(info, self.state) if ok else {}
                    self.fl.finish(self.state or st, ok, info.get("victory"))
                    meter.update(cpu=cpu_now(), wall=time.monotonic() - t0)
                    if not ok:
                        self.env.close()
                    self.rec = None
                    return self.log, info, death, meter, self.state

    return LogActor


def init_worker(wid, a):
    torch.set_num_threads(1)
    if a.nice:
        os.nice(a.nice)
    from sts2ai.model2 import Net2, load2
    from sts2ai.obs2 import G2

    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    net = Net2(**ck["cfg"]) if "cfg" in ck else Net2()
    load2(net, ck["net"])
    net.train(False)
    del ck
    actor = _make_actor_cls()(wid, 3, a.reuse)  # act_cap 3 as the v2 trainers / eval
    solver = None
    if a.combat == "solver":
        from sts2ai.teacher_env import TeacherEnv

        timeout = max(a.timeout, a.solver_budget_ms / 1000.0 * 8 + 120)
        actor.env = TeacherEnv(
            reuse_runs=a.reuse,
            timeout=timeout,
            stderr_path=os.path.join(a.out_dir, "logs", "engine_w%03d.err" % wid) if a.engine_log else None,
        )
        solver = {"budget_ms": a.solver_budget_ms}
    else:
        actor.env.reuse_runs, actor.env.timeout = a.reuse, a.timeout
    actor.g2 = G2
    actor.setup(net, bool(a.greedy), a.explore_eps, a.explore_eps_remove, a.explore_eps_event, solver,
                a.explore_eps_map, a.explore_eps_rest)
    if a.draft in ("scorer_sim", "hybrid"):
        from sts2ai.scorer.sim_infer import ScorerSim

        actor.draft = a.draft
        actor.hyb_pmin, actor.hyb_tau = a.hyb_pmin, a.hyb_tau
        actor.draft_kinds = set(a.draft_kinds.split(",")) if a.draft_kinds else None
        actor.scorer = ScorerSim(a.scorer_dir, head=a.scorer_head)
    elif a.draft != "policy":
        from sts2ai.scorer.infer import Scorer

        d = a.scorer_dir
        ch = os.path.join(d, "changed_cards.json")
        actor.draft = a.draft
        actor.draft_kinds = set(a.draft_kinds.split(",")) if a.draft_kinds else None
        actor.scorer = Scorer(os.path.join(d, "best.pt"), os.path.join(d, "vocab.json"),
                              os.path.join(d, "engine_table.json"), changed_path=ch if os.path.exists(ch) else "")
    _W.update(actor=actor, args=a)
    return actor


_MD5 = {}


def _md5(path):
    if path not in _MD5:
        try:
            with open(path, "rb") as f:
                _MD5[path] = hashlib.md5(f.read()).hexdigest()
        except OSError:
            _MD5[path] = "UNKNOWN"
    return _MD5[path]


def gen_commit(a):
    """--gen_commit, else the GEN_COMMIT file next to the sts2ai package (written at deploy time), else UNKNOWN."""
    if a.gen_commit:
        return a.gen_commit
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "GEN_COMMIT")
    try:
        with open(p) as f:
            return f.read().strip() or "UNKNOWN"
    except OSError:
        return "UNKNOWN"


def versions(a, env):
    """Engine / game identification for the run record. The headless engine has no game release string of its own:
    game_* are sts2.dll assembly metadata reported in the engine's ready line (UNKNOWN when absent)."""
    root = os.environ.get("STS2_TEACHER_CLI_ROOT" if a.combat == "solver" else "STS2_CLI_ROOT", "")
    ready = getattr(env, "ready_info", None) or {}
    return {
        "engine_root": root,
        "engine_cli_version": ready.get("version", "UNKNOWN"),
        "game_assembly_version": ready.get("game_assembly_version", "UNKNOWN"),
        "game_informational_version": ready.get("game_informational_version", "UNKNOWN"),
        "engine_dll_md5": _md5(os.path.join(root, "src", "Sts2Headless", "bin", "Release", "net9.0",
                                            "Sts2Headless.dll")),
        "sts2_dll_md5": _md5(os.path.join(root, "lib", "sts2.dll")),
        "gen_commit": gen_commit(a),
    }


def final_view(last):
    """Deck / relic summary of the last state reached (empty when there is none)."""
    if not last or not (last.get("player") or {}).get("deck"):
        return {}
    v = DL.visible_view(last)
    types = {}
    for c in v["deck"]:
        types[c.get("type", "UNKNOWN")] = types.get(c.get("type", "UNKNOWN"), 0) + 1
    return {"deck_size": len(v["deck"]), "deck_types": types, "n_relics": len(v["relics"]),
            "deck": [c.get("id") or c.get("name") for c in v["deck"]]}


def play_task(task, a):
    char, seed, asc, run_id, idx = task
    actor = _W["actor"]
    try:
        log, info, death, meter, last = actor.play(seed, char, asc, run_id)
    except Exception as e:  # worker-side failure: abnormal run, fresh engine next time
        actor.env.close()
        actor.state = None
        log = actor.log or DL.RunLogger(run_id, seed, char, asc)
        info, death, meter, last = {"status": "crash:worker %r" % (e,)}, {}, {}, None
        if actor.fl is not None:
            actor.fl.finish({}, False, False)
    rr = DL.run_record(log, info, death, meter.get("wall", 0.0), actor.ep_steps, last)
    fl = actor.fl or FightTracker()
    rr.update(fl.summary())
    rr.update(
        idx=idx,
        worker=actor.wid,
        combat=a.combat,
        cpu_s=round(meter.get("cpu", 0.0), 2),
        wall_s=round(meter.get("wall", 0.0), 2),
        fights=fl.fights,
        solver_errors=actor.solver_errs,
        draft={"mode": a.draft, "by_kind": actor.dcount, "fallback_reasons": actor.dwhy},
        noncombat_inv=getattr(actor, "inv", {}),
        map_read=actor.map_read,
        ancient_bypass_blocked=ANCIENT_BLOCK["steps"],
        final=final_view(last),
        floors_reached=len(log.path),
        versions=versions(a, actor.env),
        settings={
            "profile": a.solver_profile,
            "budget_ms": a.solver_budget_ms,
            "dop": a.solver_dop,
            "explore_eps": a.explore_eps,
            "explore_eps_remove": a.explore_eps_remove,
            "explore_eps_event": a.explore_eps_event,
            "explore_eps_map": a.explore_eps_map,
            "explore_eps_rest": a.explore_eps_rest,
            "char_weights": a.char_weights,
            "asc_mix": a.asc_mix,
            "greedy": a.greedy,
            "ckpt": a.ckpt,
            "draft": a.draft,
            "scorer_dir": a.scorer_dir,
            "draft_kinds": a.draft_kinds,
            **({"hyb_pmin": a.hyb_pmin, "hyb_tau": a.hyb_tau} if a.draft == "hybrid" else {}),
            **({"scorer_head": a.scorer_head} if a.draft in ("scorer_sim", "hybrid") else {}),
            "skip_chars": a.skip_chars,
        },
    )
    return rr, log.records


def worker_main(a, wid, n_workers):
    actor = init_worker(wid, a)
    chars = [c for c in a.chars.split(",") if c]
    mix = parse_asc_mix(a.asc_mix) if a.asc_mix else None
    char_mix = parse_char_weights(a.char_weights) if a.char_weights else None
    done = done_indices(a.out_dir)
    first = a.start + (wid - a.start) % n_workers
    skip = set(c for c in a.skip_chars.split(",") if c)
    if skip:  # the kept indices are dealt to the workers in turn (balanced; seeds / indices unchanged)
        kept = (i for i in range(a.start, a.start + a.n)
                if task_for(i, a.seed_prefix, chars, mix, a.asc, char_mix)[0] not in skip)
        todo = (i for j, i in enumerate(kept) if j % n_workers == wid % n_workers and i not in done)
    else:
        todo = (i for i in range(first, a.start + a.n, n_workers) if i not in done)  # lazy: --n may be huge
    w = ShardWriter(a.out_dir, wid, a.roll_runs)
    t0 = time.monotonic()
    print(
        "W%d start (%d already done in out_dir)" % (wid, len(done)),
        flush=True,
    )
    n, stopped, start_fail = 0, False, 0
    for i in todo:
        if os.path.exists(os.path.join(a.out_dir, "STOP")) or (
            a.max_secs and time.monotonic() - t0 > a.max_secs
        ):
            stopped = True
            break
        rr, recs = play_task(task_for(i, a.seed_prefix, chars, mix, a.asc, char_mix), a)
        if rr["status"] == "crash:start":  # engine cannot start a run: do not burn the index, give up after 3
            start_fail += 1
            print("W%d engine cannot start %s (%d in a row)" % (wid, rr["run_id"], start_fail), flush=True)
            if start_fail >= 3:
                stopped = True
                break
            continue
        start_fail = 0
        w.write(rr, recs)
        n += 1
        s = rr["solver"]
        print(
            "W%d RUN %d %s %s %s act=%s floor=%s fights=%d calls=%d fail=%d fb=%d cpu=%.0fs wall=%.0fs"
            % (
                wid,
                n,
                rr["run_id"],
                rr["status"],
                "WIN" if rr["victory"] else rr["end_kind"],
                rr["end_act"],
                rr["end_floor"],
                rr["n_fights"],
                s["calls"],
                s["fail"],
                s["fallback"],
                rr["cpu_s"],
                rr["wall_s"],
            ),
            flush=True,
        )
    w.close()
    actor.env.close()
    if not stopped:  # every index of this worker has a run record: launch watchdogs do not restart it
        open(os.path.join(a.out_dir, "logs", "w%03d.finished" % wid), "w").close()
    print("W%d DONE %d runs %.0fs" % (wid, n, time.monotonic() - t0), flush=True)
    if start_fail >= 3:
        raise SystemExit(3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument(
        "--chars",
        default="Ironclad",
        help="comma list, e.g. Ironclad,Silent,Defect,Regent,Necrobinder,Fool (rotated by run index)",
    )
    ap.add_argument(
        "--asc", type=int, default=0, help="ascension when --asc_mix is empty"
    )
    ap.add_argument(
        "--asc_mix", default="", help="e.g. 10:0.7,5:0.2,0:0.1 (per-run draw)"
    )
    ap.add_argument(
        "--n",
        type=int,
        default=20,
        help="number of run indices (total, all characters)",
    )
    ap.add_argument(
        "--start",
        type=int,
        default=0,
        help="first run index (seed = <seed_prefix>_<index>)",
    )
    ap.add_argument("--seed_prefix", default="gen")
    ap.add_argument("--allow_acc_seeds", type=int, default=0)
    ap.add_argument(
        "--procs",
        type=int,
        default=4,
        help="workers forked here (ignored with --worker_id)",
    )
    ap.add_argument(
        "--worker_id",
        type=int,
        default=-1,
        help="run only this worker (with --n_workers)",
    )
    ap.add_argument("--n_workers", type=int, default=0)
    ap.add_argument("--combat", choices=("solver", "policy"), default="solver")
    ap.add_argument(
        "--engine",
        default="",
        help="engine root (STS2_TEACHER_CLI_ROOT / STS2_CLI_ROOT)",
    )
    ap.add_argument(
        "--solver_profile",
        default="Medium",
        choices=("Low", "Medium", "High", "VeryHigh"),
    )
    ap.add_argument("--solver_budget_ms", type=int, default=3000)
    ap.add_argument("--solver_dop", type=int, default=1)
    ap.add_argument(
        "--greedy",
        type=int,
        default=0,
        help="1: argmax policy, 0: sample from the policy",
    )
    ap.add_argument("--explore_eps", type=float, default=0.3)
    ap.add_argument("--explore_eps_remove", type=float, default=0.6)
    ap.add_argument("--explore_eps_event", type=float, default=0.5, help="exploration at event choices")
    ap.add_argument("--explore_eps_map", type=float, default=0.3, help="exploration at map node choices")
    ap.add_argument("--explore_eps_rest", type=float, default=0.5, help="exploration at rest sites (and at "
                    "their card selection when the rest option was not an exploration pick)")
    ap.add_argument("--char_weights", default="", help="e.g. Ironclad:1,Silent:1,Fool:2 (per-run draw; "
                    "overrides the --chars rotation)")
    ap.add_argument("--solver_log", type=int, default=0, help="1: keep CombatSolver's own diagnostic log "
                    "(out_dir/teacher_logs, up to 4 MB per engine process)")
    ap.add_argument("--gen_commit", default="", help="generator commit for the run record (default: GEN_COMMIT file)")
    ap.add_argument(
        "--reuse",
        type=int,
        default=20,
        help="runs per engine process before it is recycled",
    )
    ap.add_argument(
        "--timeout",
        type=float,
        default=60.0,
        help="seconds per engine call (solver: at least budget*8+120 s)",
    )
    ap.add_argument(
        "--run_secs",
        type=float,
        default=1800.0,
        help="wall-clock cap per run (then abnormal)",
    )
    ap.add_argument(
        "--max_secs",
        type=float,
        default=0,
        help="stop starting new runs after this many seconds",
    )
    ap.add_argument(
        "--roll_runs", type=int, default=500, help="normal runs per output part file"
    )
    ap.add_argument(
        "--nice",
        type=int,
        default=19,
        help="niceness increment of the workers (engines inherit)",
    )
    ap.add_argument("--engine_log", type=int, default=0, help="1: engine stderr to out_dir/logs (verbose)")
    ap.add_argument("--draft", choices=("policy", "scorer_value", "scorer_imit", "scorer_sim", "hybrid"),
                    default="policy",
                    help="who picks at the recorded kinds on non-exploration steps")
    ap.add_argument("--scorer_dir", default="", help="best.pt vocab.json prices.json engine_table.json "
                    "[changed_cards.json] (with --draft scorer_*)")
    ap.add_argument("--draft_kinds", default="", help="comma list of kinds (card_reward,shop,relic,remove,event,"
                    "map,rest) the scorer picks at; the other kinds stay with the policy (default: all; a kind the "
                    "scorer does not support falls back to the policy, counted as unsupported_kind)")
    ap.add_argument("--hyb_pmin", type=float, default=0.10, help="--draft hybrid: the scorer may only pick among "
                    "candidates with policy probability >= this (plus the policy pick)")
    ap.add_argument("--hyb_tau", type=float, default=0.0, help="--draft hybrid: override the policy pick only when "
                    "score(scorer pick) - score(policy pick) >= this")
    ap.add_argument("--scorer_head", choices=("mean", "win_act3", "win_all"), default="mean",
                    help="--draft scorer_sim / hybrid: score = mean of the 4 milestone probabilities (mean), P(win) "
                    "for act >= 3 decisions and the mean in acts 1-2 (win_act3), P(win) everywhere (win_all)")
    ap.add_argument("--skip_chars", default="", help="comma list of characters whose run indices are skipped")
    ap.add_argument("--out_dir", required=True)
    a = ap.parse_args()
    need = ("best.pt", "vocab.json", "names.json") if a.draft in ("scorer_sim", "hybrid") else \
        ("best.pt", "vocab.json", "prices.json", "engine_table.json")
    if a.draft != "policy" and not all(os.path.exists(os.path.join(a.scorer_dir, f)) for f in need):
        raise SystemExit("--draft %s needs --scorer_dir with %s" % (a.draft, " ".join(need)))
    if a.scorer_head != "mean" and a.draft not in ("scorer_sim", "hybrid"):
        raise SystemExit("--scorer_head %s needs --draft scorer_sim or hybrid" % a.scorer_head)
    check_seed_prefix(a.seed_prefix, a.allow_acc_seeds)
    bad = [k for k in a.draft_kinds.split(",") if k and k not in DL.ALL_KINDS]
    if bad:
        raise SystemExit("--draft_kinds: unknown kind(s) %s (known: %s)" % (",".join(bad), ",".join(DL.ALL_KINDS)))
    if a.asc_mix:
        parse_asc_mix(a.asc_mix)
    if a.char_weights:
        parse_char_weights(a.char_weights)
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    if (ck.get("cfg") or {}).get("rules"):
        os.environ["STS2_OBS_RULES"] = (
            "1"  # read by obs2 at import (workers import it after fork)
        )
    del ck
    os.makedirs(os.path.join(a.out_dir, "logs"), exist_ok=True)
    if a.engine:
        os.environ["STS2_TEACHER_CLI_ROOT"] = a.engine
        os.environ["STS2_CLI_ROOT"] = a.engine
    os.environ["STS2_TEACHER_PROFILE"] = a.solver_profile
    os.environ["STS2_TEACHER_DOP"] = str(a.solver_dop)
    os.environ["STS2_TEACHER_LOG_DIR"] = os.path.join(a.out_dir, "teacher_logs")
    os.environ["STS2_TEACHER_SOLVER_LOG"] = "1" if a.solver_log else "0"
    os.environ["STS2_TEACHER_NICE"] = (
        "0"  # engines inherit the worker's niceness (--nice)
    )
    os.environ.setdefault("STS2_COMPACT_STATE", "1")
    if a.worker_id >= 0:
        worker_main(a, a.worker_id, max(a.n_workers, a.worker_id + 1))
        return
    ctx = mp.get_context("fork")
    ps = [ctx.Process(target=worker_main, args=(a, k, a.procs)) for k in range(a.procs)]
    for p in ps:
        p.start()
    for p in ps:
        p.join()


if __name__ == "__main__":
    main()
