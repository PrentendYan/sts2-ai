# -*- coding: utf-8 -*-
"""Simulation-data scorer v1 / v1c: data statistics, 5-fold cross-fitted training, offline gate, controls, deck
sensitivity, full model for inference (v1c: no learning curve).

v1c (default): cross features (sim_feat._cross + embedding cosines in sim_model), act-2 / act-3 row weights
(w(act) = min(5, rows(act 1) / rows(act)), over all training rows), solver profile input. Every fold also trains the
v1b structure (no cross features / weights / profile; same rows) for the side-by-side gate. Gate metric = beat the
boss of the decision's act (act 1 b1, act 2 b2, act >= 3 b3a); the old metric (b1) is reported next to it.
Runs dropped at load: act-start Ancient skipped (reached act A without an act-A relic record), acc_ seeds,
combat not by the solver.

Data: sim_extract outputs in --data (<machine>_<set>_rows.jsonl.gz / _runs.jsonl / _names.json). r0 runs are
split into 5 folds by crc32(run_id) % 5; t3* runs (no exploration) are always training data, never evaluated.
Training rows: every decision row, chosen candidate's after-state -> the run's outcome (b1 b2 b3a win, floors).
Gate rows: r0 rows whose pick was a uniform random exploration (explore and explore_src in eps / event / remove,
except shop rows with explore_src remove = forced removal service). Model top = highest score
(mean of the 4 milestone probabilities) by the fold model that did not see the run.

python -m sts2ai.scorer.sim_train --data data --out out_v1 [--device cuda]
"""

import argparse
import collections
import glob
import gzip
import json
import math
import os
import time
import zlib

import numpy as np
import torch
import torch.nn.functional as F

from sts2ai.scorer.sim_feat import (
    KINDS,
    N_CROSS,
    N_SCAL,
    Featurizer,
    Vocab,
    card_id,
    item_key,
    pack,
    tokens_of_row,
)
from sts2ai.scorer.sim_model import SimValue, score_from_out

UNIFORM_SRC = {
    "card_reward": ("eps",),
    "shop": ("eps",),
    "relic": ("eps",),
    "remove": ("remove",),
    "event": ("event",),
}
MS = ("b1", "b2", "b3a", "win")
ACT_Y = {1: "b1", 2: "b2", 3: "b3a"}
CHARS6 = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder", "Fool")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- data
def act3(a):
    return min(max(int(a or 1), 1), 3)


def load(data_dir, debug_frac=1.0):
    runs, rows, names = {}, [], {}

    # t3arm / t3abl arms replay the same seeds (same run_id in every arm): key = machine|set|run_id except r0
    def key(x):
        return x["r"] if x["set"] == "r0" else "%s|%s|%s" % (x["m"], x["set"], x["r"])

    for p in sorted(glob.glob(os.path.join(data_dir, "*_runs.jsonl"))):
        for line in open(p):
            r = json.loads(line)
            r["r"] = key(r)
            runs[r["r"]] = r
    for p in sorted(glob.glob(os.path.join(data_dir, "*_names.json"))):
        names.update(json.load(open(p)))
    for p in sorted(glob.glob(os.path.join(data_dir, "*_rows.jsonl.gz"))):
        with gzip.open(p, "rt") as f:
            for line in f:
                r = json.loads(line)
                r["r"] = key(r)
                if r["r"] in runs:
                    rows.append(r)
    drop = collections.Counter()
    bad = set()
    relic_acts = collections.defaultdict(set)
    for r in rows:
        if r["k"] == "relic":
            relic_acts[r["r"]].add(r["act"])
    for k, v in runs.items():
        if str(v["r"]).split("|")[-1].startswith("acc_"):
            drop["acc_ seed"] += 1
            bad.add(k)
        elif v.get("cb") not in (None, "solver"):
            drop["combat not solver"] += 1
            bad.add(k)
        elif any(A not in relic_acts[k] for A in range(2, int(v.get("ea") or 1) + 1)):
            drop["ancient skipped: " + k] += 1
            bad.add(k)
        elif debug_frac < 1.0 and zlib.crc32(("dbg" + k).encode()) % 1000 >= debug_frac * 1000:
            drop["debug subsample"] += 1
            bad.add(k)
    for k in bad:
        del runs[k]
    rows = [r for r in rows if r["r"] in runs]
    for r in rows:
        r["prof"] = runs[r["r"]].get("prof") or "Medium"
    return runs, rows, names, drop


def fold_of(run_id):
    return zlib.crc32(run_id.encode()) % 5


def is_uniform(row):
    return bool(row["ex"]) and row.get("es") in UNIFORM_SRC.get(row["k"], ())


# ---------------------------------------------------------------- stats
def stats_md(runs, rows):
    L = []
    r0 = {k: v for k, v in runs.items() if v["set"] == "r0"}
    L.append(
        "### 1a. Runs (complete normal runs)\n\n| Machine | Dataset | Runs | Rows |\n|---|---|---|---|"
    )
    cnt_runs = collections.Counter((v["m"], v["set"]) for v in runs.values())
    cnt_rows = collections.Counter((r["m"], r["set"]) for r in rows)
    for (m, s), n in sorted(cnt_runs.items()):
        L.append("| %s | %s | %d | %d |" % (m, s, n, cnt_rows[(m, s)]))
    L.append(
        "\n### 1b. r0 runs per hero per difficulty\n\n| Machine | Hero | A0 | A5 | A10 | Total |\n|---|---|---|---|---|---|"
    )
    c = collections.Counter((v["m"], v["ch"], v["a"]) for v in r0.values())
    for m in sorted({v["m"] for v in r0.values()}):
        for ch in CHARS6:
            xs = [c[(m, ch, a)] for a in (0, 5, 10)]
            L.append(
                "| %s | %s | %d | %d | %d | %d |"
                % (m, ch, xs[0], xs[1], xs[2], sum(xs))
            )
    L.append(
        "\n### 1c. r0 rows per decision kind / uniform-random exploration rows (gate-usable)\n\n"
        "| Machine | Kind | Rows | Uniform-random exploration | Forced card removal service (shop, not in gate) | Uniform exploration share |\n|---|---|---|---|---|---|"
    )
    rr = [r for r in rows if r["set"] == "r0"]
    for m in sorted({r["m"] for r in rr}):
        for k in KINDS:
            xs = [r for r in rr if r["m"] == m and r["k"] == k]
            u = sum(is_uniform(r) for r in xs)
            fr = sum(1 for r in xs if r["ex"] and not is_uniform(r))
            L.append(
                "| %s | %s | %d | %d | %d | %.3f |"
                % (m, k, len(xs), u, fr, u / max(len(xs), 1))
            )
    L.append(
        "\n### 1d. r0 outcome rates (%)\n\n| Machine | Difficulty | Runs | Beat Act 1 Boss | Act 2 Boss | Act 3 first Boss | Win | Mean floor reached |\n"
        "|---|---|---|---|---|---|---|---|"
    )
    for m in sorted({v["m"] for v in r0.values()}):
        for a in (0, 5, 10, "all"):
            xs = [v for v in r0.values() if v["m"] == m and (a == "all" or v["a"] == a)]
            if not xs:
                continue
            n = len(xs)
            L.append(
                "| %s | %s | %d | %.1f | %.1f | %.1f | %.1f | %.1f |"
                % (
                    m,
                    a,
                    n,
                    *[100.0 * sum(v[k] for v in xs) / n for k in MS],
                    sum(v["fr"] or 0 for v in xs) / n,
                )
            )
    pick = collections.Counter()
    shown = collections.Counter()
    for r in rr:
        if r["k"] == "event" and r["ed"] == "event_choice":
            for j, cd in enumerate(r["c"]):
                key = (r.get("ev"), cd.get("tk"))
                shown[key] += 1
                if j == r["ci"]:
                    pick[key] += 1
    vals = np.array([pick[k] for k in shown])
    L.append("\n### 1e. r0 (event, option) pick count distribution (both machines combined, event_choice only)\n")
    if len(vals):
        L.append(
            "- (event, option) pairs %d; pick count median %d, p10 %d, p90 %d, max %d; pairs with >= 200 picks %d, pairs with 0 picks %d."
            % (
                len(vals),
                np.median(vals),
                np.percentile(vals, 10),
                np.percentile(vals, 90),
                vals.max(),
                (vals >= 200).sum(),
                (vals == 0).sum(),
            )
        )
        hist = collections.Counter(min(int(v // 25) * 25, 200) for v in vals)
        L.append(
            "- Buckets (min pick count: pairs): "
            + ", ".join("%d+: %d" % (k, hist[k]) for k in sorted(hist))
        )
        top = sorted(shown, key=lambda k: -pick[k])[:5]
        L.append(
            "- Top 5 pairs: "
            + "; ".join(
                "%s / %s %d" % (k[0], str(k[1]).split(".")[-1], pick[k]) for k in top
            )
        )

    grp = lambda st: st.split("_")[0]
    L.append(
        "\n### 1f. Rows per kind / uniform-random exploration rows / rows per act (by dataset group, both machines combined; only r0 has uniform exploration, only r0 enters the gate)\n\n"
        "| Dataset group | Runs | Kind | Rows | Uniform-random exploration rows | Act 1 rows | Act 2 rows | Act 3 rows |\n|---|---|---|---|---|---|---|---|"
    )
    nrun = collections.Counter(grp(v["set"]) for v in runs.values())
    c = collections.Counter()
    for r in rows:
        g = grp(r["set"])
        for kk in (r["k"], "total"):
            c[(g, kk, "n")] += 1
            c[(g, kk, "u")] += is_uniform(r)
            c[(g, kk, act3(r["act"]))] += 1
    for g in sorted(nrun):
        for kk in KINDS + ("total",):
            L.append(
                "| %s | %d | %s | %d | %d | %d | %d | %d |"
                % (g, nrun[g], kk, c[(g, kk, "n")], c[(g, kk, "u")], c[(g, kk, 1)], c[(g, kk, 2)], c[(g, kk, 3)])
            )
    L.append(
        "\n### 1g. r0 gate-usable rows (uniform-random exploration and candidates > 1) per act\n\n| Kind | Act 1 | Act 2 | Act 3 | Total |\n|---|---|---|---|---|"
    )
    c = collections.Counter(
        (r["k"], act3(r["act"])) for r in rr if is_uniform(r) and len(r["c"]) > 1
    )
    for kk in KINDS:
        xs = [c[(kk, a)] for a in (1, 2, 3)]
        L.append("| %s | %d | %d | %d | %d |" % (kk, *xs, sum(xs)))
    L.append(
        "\n### 1h. Solver tiers (runs)\n\n| Dataset group | Tier | Runs |\n|---|---|---|"
    )
    c = collections.Counter((grp(v["set"]), v.get("prof") or "Medium") for v in runs.values())
    for (g, pf), n in sorted(c.items()):
        L.append("| %s | %s | %d |" % (g, pf, n))
    return "\n".join(L)


# ---------------------------------------------------------------- arrays
class Built:
    pass


def build_train(rows, runs, fz):
    states, cats, keep = [], [], []
    for i, r in enumerate(rows):
        ci = r["ci"]
        if ci < 0 or ci >= len(r["c"]):
            continue
        c = r["c"][ci]
        if c["a"] == "remove_card":
            if not r.get("nx"):
                continue
            st = fz.after(r, ci, removal=r["nx"])
        else:
            st = fz.after(r, ci)
        states.append(st[0])
        cats.append(fz.cats(r))
        keep.append(i)
    E, S, C = pack(states, cats)
    b = Built()
    b.E, b.S, b.C = E, S, C
    b.rows = keep
    b.Y = np.array(
        [
            [runs[rows[i]["r"]][k] for k in MS]
            + [(runs[rows[i]["r"]]["fr"] or 0) / 50.0]
            for i in keep
        ],
        np.float32,
    )
    b.run = np.array([rows[i]["r"] for i in keep])
    b.set = np.array([rows[i]["set"] for i in keep])
    b.fold = np.array([fold_of(x) if s == "r0" else -1 for x, s in zip(b.run, b.set)])
    b.act = np.array([act3(rows[i]["act"]) for i in keep])
    n_act = collections.Counter(b.act.tolist())
    b.w_act = {a: min(5.0, n_act[1] / max(n_act[a], 1)) for a in (1, 2, 3)}
    b.W = np.array([b.w_act[a] for a in b.act], np.float32)
    return b


def s_in(m, S):
    """Scalars the model takes: v1b structure = the first N_SCAL columns."""
    return S if m.n_cross else S[:, :N_SCAL]


def to_t(E, S, C, dev):
    return (
        torch.from_numpy(E.astype(np.int64)).to(dev),
        torch.from_numpy(np.ascontiguousarray(S)).to(dev),
        torch.from_numpy(C.astype(np.int64)).to(dev),
    )


def loss_fn(out, y, w=None):
    """Per-row loss (4 BCE sums + 4 x floors MSE), mean over rows weighted by w (None = unweighted)."""
    per = F.binary_cross_entropy_with_logits(
        out[:, :4], y[:, :4], reduction="none"
    ).sum(1) + 4.0 * (out[:, 4] - y[:, 4]) ** 2
    if w is None:
        return per.mean()
    return (per * w).sum() / w.sum()


def train_model(
    b, idx_tr, idx_va, n_vocab, dev, seed=0, max_ep=14, bs=512, lr=2e-3, v1c=True
):
    """v1c=True: cross features + profile (all scalar columns) and act weights; False: v1b structure, unweighted."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    m = SimValue(n_vocab, n_cross=N_CROSS if v1c else 0).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.01)
    Et, St, Ct = to_t(b.E, s_in(m, b.S), b.C, dev)
    Yt = torch.from_numpy(b.Y).to(dev)
    Wt = torch.from_numpy(b.W).to(dev) if v1c else None
    best, best_state, bad, hist = 1e9, None, 0, []
    steps = max_ep * math.ceil(len(idx_tr) / bs)
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=lr, total_steps=steps, pct_start=0.1
    )
    for ep in range(max_ep):
        m.train()
        perm = rng.permutation(idx_tr)
        tl = 0.0
        for s in range(0, len(perm), bs):
            j = torch.from_numpy(perm[s : s + bs]).to(dev)
            out = m(Et[j], St[j], Ct[j])
            loss = loss_fn(out, Yt[j], None if Wt is None else Wt[j])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step()
            sched.step()
            tl += float(loss.detach()) * len(j)
        vl = val_loss(m, Et, St, Ct, Yt, Wt, idx_va)
        hist.append((ep, tl / len(perm), vl))
        if vl < best - 1e-4:
            best, bad = vl, 0
            best_state = {k: v.detach().clone() for k, v in m.state_dict().items()}
        else:
            bad += 1
            if bad >= 3:
                break
    m.load_state_dict(best_state)
    m.train(False)
    del Et, St, Ct, Yt, Wt
    if str(dev).startswith("cuda"):
        torch.cuda.empty_cache()
    return m, hist


@torch.no_grad()
def val_loss(m, Et, St, Ct, Yt, Wt, idx, bs=4096):
    m.train(False)
    tot = wsum = 0.0
    for s in range(0, len(idx), bs):
        j = torch.from_numpy(idx[s : s + bs]).to(Et.device)
        w = torch.ones(len(j), device=Et.device) if Wt is None else Wt[j]
        tot += float(loss_fn(m(Et[j], St[j], Ct[j]), Yt[j], w)) * float(w.sum())
        wsum += float(w.sum())
    return tot / max(wsum, 1e-9)


@torch.no_grad()
def predict(m, E, S, C, dev, bs=4096):
    m.train(False)
    S = s_in(m, S)
    outs = []
    for s in range(0, len(E), bs):
        o = m(*to_t(E[s : s + bs], S[s : s + bs], C[s : s + bs], dev))
        outs.append(
            torch.cat(
                [
                    torch.sigmoid(o[:, :4]),
                    o[:, 4:5] * 50.0,
                    score_from_out(o).unsqueeze(1),
                ],
                1,
            ).cpu()
        )
    return torch.cat(outs).numpy() if outs else np.zeros((0, 6), np.float32)


def auc(y, p):
    y = np.asarray(y).astype(int)
    p = np.asarray(p, float)
    n1 = int(y.sum())
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(p, kind="mergesort")
    ps = p[order]
    ranks = np.empty(len(p))
    i = 0
    while i < len(ps):
        j = i
        while j + 1 < len(ps) and ps[j + 1] == ps[i]:
            j += 1
        ranks[order[i : j + 1]] = (i + j + 2) / 2.0
        i = j + 1
    return float((ranks[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


# ---------------------------------------------------------------- candidate scoring
def score_rows(m, fz, rows, dev):
    """Per row: list of candidate prediction arrays (shop remove_card: the removal target with the best score)."""
    states, cats, owner = [], [], []
    for ri, r in enumerate(rows):
        for ci in range(len(r["c"])):
            for st in fz.after(r, ci):
                states.append(st)
                cats.append(fz.cats(r))
                owner.append((ri, ci))
    if not states:
        return [[] for _ in rows]
    P = []
    for s in range(0, len(states), 20000):
        E, S, C = pack(states[s : s + 20000], cats[s : s + 20000])
        P.append(predict(m, E, S, C, dev))
    P = np.concatenate(P)
    res = [[None] * len(r["c"]) for r in rows]
    for (ri, ci), p in zip(owner, P):
        cur = res[ri][ci]
        if cur is None or p[5] > cur[5]:
            res[ri][ci] = p
    return res


def pick_rates(rows, names):
    off, ch = collections.Counter(), collections.Counter()
    for r in rows:
        for j, c in enumerate(r["c"]):
            k = r["k"] + "|" + item_key(r, c, names)
            off[k] += 1
            ch[k] += j == r["ci"]
    return {k: ch[k] / off[k] for k in off}


# ---------------------------------------------------------------- gate statistics
def cluster_boot(run_ids, match, y, n_c, reps=2000, seed=1):
    """Diff of mean y (match - nomatch) and IPS uplift (mean n*match*y - mean y); 95% run-bootstrap CIs."""
    runs_u, inv = np.unique(run_ids, return_inverse=True)
    R = len(runs_u)
    m = match.astype(float)
    a1 = np.bincount(inv, m * y, R)
    c1 = np.bincount(inv, m, R)
    a0 = np.bincount(inv, (1 - m) * y, R)
    c0 = np.bincount(inv, 1 - m, R)
    ips = np.bincount(inv, n_c * m * y - y, R)
    cnt = np.bincount(inv, None, R)

    def stat(w):
        s1, k1, s0, k0 = (w * a1).sum(), (w * c1).sum(), (w * a0).sum(), (w * c0).sum()
        d = s1 / k1 - s0 / k0 if k1 > 0 and k0 > 0 else np.nan
        return d, (w * ips).sum() / (w * cnt).sum()

    d, u = stat(np.ones(R))
    rng = np.random.default_rng(seed)
    bd, bu = [], []
    for _ in range(reps):
        w = np.bincount(rng.integers(0, R, R), minlength=R).astype(float)
        x, z = stat(w)
        bd.append(x)
        bu.append(z)
    bd, bu = np.array(bd), np.array(bu)
    return {
        "diff": float(d),
        "lo": float(np.nanpercentile(bd, 2.5)),
        "hi": float(np.nanpercentile(bd, 97.5)),
        "ips": float(u),
        "ips_lo": float(np.percentile(bu, 2.5)),
        "ips_hi": float(np.percentile(bu, 97.5)),
        "n": int(len(y)),
        "n_match": int(m.sum()),
        "runs": int(R),
        "y_match": float(a1.sum() / max(c1.sum(), 1)),
        "y_nomatch": float(a0.sum() / max(c0.sum(), 1)),
    }


def gate_tables(G, sel_name, kinds=KINDS, machine=None, acts=None):
    """{kind: {metric: cluster_boot}} for metrics ya (beat the boss of the row's act), b1, b2, fr."""
    out = {}
    for k in kinds:
        g = [
            x
            for x in G
            if x["k"] == k
            and (machine is None or x["m"] == machine)
            and (acts is None or x["act"] in acts)
        ]
        if len(g) < 20:
            out[k] = None
            continue
        rid = np.array([x["r"] for x in g])
        match = np.array([x[sel_name] for x in g], bool)
        nc = np.array([x["n"] for x in g], float)
        out[k] = {
            t: cluster_boot(rid, match, np.array([x[t] for x in g], float), nc)
            for t in ("ya", "b1", "b2", "fr")
        }
    return out


def _ci(t, scale=100.0):
    return "%+.2f [%+.2f, %+.2f]" % (scale * t["diff"], scale * t["lo"], scale * t["hi"])


def _ips(t):
    return "%+.2f [%+.2f, %+.2f]" % (100 * t["ips"], 100 * t["ips_lo"], 100 * t["ips_hi"])


def _passes(t):
    return t["diff"] > 0 and t["lo"] > 0


def fmt_gate(tab, judge=False, gate_kind="card_reward"):
    L = [
        "| Kind | Rows (runs) | Equal / not equal | Beat current-act Boss: equal % / not equal % | Diff (pts) [95% CI] | Verdict | "
        "IPS lift current-act Boss (pts) [CI] (supplementary) | Old metric beat Act 1 Boss diff (pts) [CI] | Floors reached diff [CI] |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for k in KINDS:
        t = tab.get(k)
        if t is None:
            L.append("| %s | <20 rows | | | | | | | |" % k)
            continue
        ya = t["ya"]
        verdict = ("pass" if _passes(ya) else "fail") if (judge and k == gate_kind) else "report only"
        L.append(
            "| %s | %d (%d) | %d / %d | %.1f / %.1f | %s | %s | %s | %s | %s |"
            % (
                k,
                ya["n"],
                ya["runs"],
                ya["n_match"],
                ya["n"] - ya["n_match"],
                100 * ya["y_match"],
                100 * ya["y_nomatch"],
                _ci(ya),
                verdict,
                _ips(ya),
                _ci(t["b1"]),
                _ci(t["fr"], 1.0),
            )
        )
    return "\n".join(L)


ACT_SPLITS = (("all acts", None), ("Act 1", (1,)), ("Act 2+", (2, 3)))


def side_by_side(G, Gp, kind="card_reward"):
    """One kind: every selector x act split, new metric (ya) and old metric (b1)."""
    L = [
        "| Selector | Act | Rows (runs) | Equal rows | New metric beat current-act Boss diff (pts) [95% CI] | New metric IPS (pts) [CI] | "
        "Old metric beat Act 1 Boss diff (pts) [CI] | Old metric IPS (pts) [CI] |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, sel, rows in (
        ("v1c (this version)", "model", G),
        ("v1b architecture (retrained on same data)", "model_b", G),
        ("policy net top pick argmax probs", "policy", Gp),
        ("global highest pick-rate", "global", G),
    ):
        for an, acts in ACT_SPLITS:
            t = gate_tables(rows, sel, kinds=(kind,), acts=acts)[kind]
            if t is None:
                L.append("| %s | %s | <20 rows | | | | | |" % (name, an))
                continue
            L.append(
                "| %s | %s | %d (%d) | %d | %s | %s | %s | %s |"
                % (
                    name,
                    an,
                    t["ya"]["n"],
                    t["ya"]["runs"],
                    t["ya"]["n_match"],
                    _ci(t["ya"]),
                    _ips(t["ya"]),
                    _ci(t["b1"]),
                    _ips(t["b1"]),
                )
            )
    return "\n".join(L)


# ---------------------------------------------------------------- sensitivity
def _skip_j(r):
    return next(j for j, c in enumerate(r["c"]) if c["a"] == "skip_card_reward")


def _cname(c, names):
    return (
        "SKIP"
        if c["a"] == "skip_card_reward"
        else str(card_id(c["card"], names)).replace("CARD.", "")
    )


def sensitivity_md(m, fz, rows, names, dev):
    L = []
    cr = [
        r
        for r in rows
        if r["set"] == "r0"
        and r["k"] == "card_reward"
        and r["ed"] == "card_reward"
        and any(c["a"] == "skip_card_reward" for c in r["c"])
    ]
    P = score_rows(m, fz, cr, dev)
    recs = []
    for r, ps in zip(cr, P):
        deck = r["deck"]
        share = sum(1 for c in deck if c[2] == "Attack") / max(len(deck), 1)
        sk = _skip_j(r)
        for j, c in enumerate(r["c"]):
            if c["a"] == "select_card_reward":
                recs.append(
                    {
                        "act": r["act"],
                        "share": share,
                        "type": c["card"][2],
                        "id": card_id(c["card"], names),
                        "d": float(ps[j][5] - ps[sk][5]),
                        "ch": r["ch"],
                    }
                )
    L.append(
        "### 4a. Score difference for same-type cards under low / high attack-share decks\n\nscore = mean probability over the four milestones; delta = score(take this card) - score(skip); "
        "grouped by in-act attack-share tertiles, low = bottom third, high = top third; r0 all card reward rows, full model.\n"
    )
    L.append(
        "| Act | Candidate card type | Low attack share: rows, mean delta | High attack share: rows, mean delta | High - low |\n|---|---|---|---|---|"
    )
    for act in (1, 2, 3):
        xs = [x for x in recs if x["act"] == act]
        if len(xs) < 30:
            continue
        sh = np.array([x["share"] for x in xs])
        lo_c, hi_c = np.percentile(sh, 33.3), np.percentile(sh, 66.7)
        for typ in ("Attack", "Skill", "Power"):
            lo = [x["d"] for x in xs if x["type"] == typ and x["share"] <= lo_c]
            hi = [x["d"] for x in xs if x["type"] == typ and x["share"] >= hi_c]
            if lo and hi:
                L.append(
                    "| %d | %s | %d, %+.4f | %d, %+.4f | %+.4f |"
                    % (
                        act,
                        typ,
                        len(lo),
                        np.mean(lo),
                        len(hi),
                        np.mean(hi),
                        np.mean(hi) - np.mean(lo),
                    )
                )
    xs = [x for x in recs if x["act"] == 1 and x["type"] == "Attack"]
    if xs:
        sh = np.array([x["share"] for x in xs])
        lo_c, hi_c = np.percentile(sh, 33.3), np.percentile(sh, 66.7)
        byc = collections.defaultdict(lambda: ([], []))
        for x in xs:
            if x["share"] <= lo_c:
                byc[x["id"]][0].append(x["d"])
            elif x["share"] >= hi_c:
                byc[x["id"]][1].append(x["d"])
        top = sorted(byc, key=lambda k: -(len(byc[k][0]) + len(byc[k][1])))[:10]
        L.append(
            "\nAct 1, 10 most frequent attack cards (same card, low / high attack-share decks):\n\n"
            "| Card | Low: rows, mean delta | High: rows, mean delta | High - low |\n|---|---|---|---|"
        )
        for k in top:
            lo, hi = byc[k]
            if lo and hi:
                L.append(
                    "| %s | %d, %+.4f | %d, %+.4f | %+.4f |"
                    % (
                        k,
                        len(lo),
                        np.mean(lo),
                        len(hi),
                        np.mean(hi),
                        np.mean(hi) - np.mean(lo),
                    )
                )
    L.append(
        "\n### 4b. Skip option by act (r0 all card reward rows)\n\n| Act | Rows | Model top = skip % | Mean [score(skip) - best card score] | "
        "Policy net top = skip % | Actually chose skip % |\n|---|---|---|---|---|---|"
    )
    for act in (1, 2, 3):
        idx = [i for i, r in enumerate(cr) if r["act"] == act]
        if not idx:
            continue
        ms = ps_ = gap = act_s = 0.0
        for i in idx:
            r, ps = cr[i], P[i]
            sk = _skip_j(r)
            sc = np.array([p[5] for p in ps])
            ms += int(np.argmax(sc) == sk)
            ps_ += int(bool(r.get("pr")) and int(np.argmax(r["pr"])) == sk)
            gap += sc[sk] - max(sc[j] for j in range(len(sc)) if j != sk)
            act_s += int(r["ci"] == sk)
        n = len(idx)
        L.append(
            "| %d | %d | %.1f | %+.4f | %.1f | %.1f |"
            % (act, n, 100 * ms / n, gap / n, 100 * ps_ / n, 100 * act_s / n)
        )
    for title, cond in (
        ("4c. Per hero, Act 1 first 5 floors", lambda r: r["act"] == 1 and (r["fl"] or 99) <= 5),
        ("4d. Per hero, Act 2", lambda r: r["act"] == 2),
    ):
      L.append(
        "\n### %s: model top-10 cards and skip rate vs policy net top pick (r0 card reward rows, parentheses = times as top pick)\n" % title
      )
      for ch in CHARS6:
        idx = [i for i, r in enumerate(cr) if r["ch"] == ch and cond(r)]
        if not idx:
            continue
        mc, pc = collections.Counter(), collections.Counter()
        for i in idx:
            r, ps = cr[i], P[i]
            mc[_cname(r["c"][int(np.argmax([p[5] for p in ps]))], names)] += 1
            if r.get("pr"):
                pc[_cname(r["c"][int(np.argmax(r["pr"]))], names)] += 1
        n = len(idx)
        top_m = ", ".join(
            "%s (%d)" % (k, v) for k, v in mc.most_common(11) if k != "SKIP"
        )
        top_p = ", ".join(
            "%s (%d)" % (k, v) for k, v in pc.most_common(11) if k != "SKIP"
        )
        L.append(
            "- %s (%d rows): model skip %.1f%%, policy net skip %.1f%%\n  - model top 10: %s\n  - policy top 10: %s"
            % (
                ch,
                n,
                100 * mc["SKIP"] / n,
                100 * pc["SKIP"] / max(sum(pc.values()), 1),
                top_m,
                top_p,
            )
        )
    return "\n".join(L)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--min_count", type=int, default=3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--max_ep", type=int, default=14)
    ap.add_argument("--debug_frac", type=float, default=1.0, help="< 1: keep this share of runs (debug only)")
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    dev = a.device if (a.device != "cuda" or torch.cuda.is_available()) else "cpu"
    os.makedirs(a.out, exist_ok=True)
    rep = []
    runs, rows, names, drop = load(a.data, a.debug_frac)
    log("loaded runs %d rows %d dropped %s" % (len(runs), len(rows), dict(drop)))
    rep.append(
        "## 1. Data statistics\n\n- Runs dropped at load time: "
        + (", ".join("%s %d" % kv for kv in sorted(drop.items())) or "none")
        + "\n\n"
        + stats_md(runs, rows)
    )
    cnt = collections.Counter()
    for r in rows:
        cnt.update(tokens_of_row(r, names))
    voc = Vocab.build(cnt, a.min_count)
    fz = Featurizer(voc, names, cross=True)
    b = build_train(rows, runs, fz)
    log("train rows %d vocab %d w_act %s" % (len(b.rows), len(voc.itos), b.w_act))
    n_par = sum(p.numel() for p in SimValue(len(voc.itos), n_cross=N_CROSS).parameters())
    n_par_b = sum(p.numel() for p in SimValue(len(voc.itos)).parameters())
    rep.append(
        "\n## 2. Model\n\n- Params v1c %d / v1b architecture %d; vocab %d; training rows %d (r0 %d, small test %d)."
        % (
            n_par,
            n_par_b,
            len(voc.itos),
            len(b.rows),
            int((b.fold >= 0).sum()),
            int((b.fold < 0).sum()),
        )
    )
    na = collections.Counter(b.act.tolist())
    rep.append(
        "- Act weights (v1c, w = min(5, Act 1 rows / that act's rows), all training rows): "
        + "; ".join("act %d %d rows weight %.2f" % (x, na[x], b.w_act[x]) for x in (1, 2, 3))
    )
    inner = np.array([zlib.crc32(("v" + x).encode()) % 10 == 0 for x in b.run])
    rows_r0_by_fold = collections.defaultdict(list)
    for r in rows:
        if r["set"] == "r0":
            rows_r0_by_fold[fold_of(r["r"])].append(r)
    G = []
    held = {"y": [], "p": [], "pb": [], "act": []}
    hist_all = {}
    for f in range(5):
        tr = np.where((b.fold != f) & ~inner)[0]
        va = np.where((b.fold != f) & inner)[0]
        m, hist = train_model(b, tr, va, len(voc.itos), dev, seed=f, max_ep=a.max_ep, v1c=True)
        mb, hist_b = train_model(b, tr, va, len(voc.itos), dev, seed=f, max_ep=a.max_ep, v1c=False)
        hist_all[f] = (hist, hist_b)
        log(
            "fold %d trained, v1c epochs %d best val %.4f; v1b-struct epochs %d best val %.4f"
            % (f, len(hist), min(h[2] for h in hist), len(hist_b), min(h[2] for h in hist_b))
        )
        te = np.where(b.fold == f)[0]
        held["y"].append(b.Y[te])
        held["act"].append(b.act[te])
        held["p"].append(predict(m, b.E[te], b.S[te], b.C[te], dev))
        held["pb"].append(predict(mb, b.E[te], b.S[te], b.C[te], dev))
        rates = pick_rates(
            [r for g, rs in rows_r0_by_fold.items() if g != f for r in rs], names
        )
        ev = [r for r in rows_r0_by_fold[f] if is_uniform(r) and len(r["c"]) > 1]
        P = score_rows(m, fz, ev, dev)
        Pb = score_rows(mb, fz, ev, dev)
        for r, ps, psb in zip(ev, P, Pb):
            top = int(np.argmax(np.array([x[5] for x in ps])))
            top_b = int(np.argmax(np.array([x[5] for x in psb])))
            pol = (
                int(np.argmax(r["pr"]))
                if r.get("pr") and len(r["pr"]) == len(r["c"])
                else -1
            )
            rt = [rates.get(r["k"] + "|" + item_key(r, c, names), 0.0) for c in r["c"]]
            gtop = int(np.argmax(rt))
            o = runs[r["r"]]
            ac = act3(r["act"])
            G.append(
                {
                    "r": r["r"],
                    "m": r["m"],
                    "k": r["k"],
                    "act": ac,
                    "n": len(r["c"]),
                    "ci": r["ci"],
                    "top": top,
                    "top_b": top_b,
                    "pol": pol,
                    "gtop": gtop,
                    "model": top == r["ci"],
                    "model_b": top_b == r["ci"],
                    "policy": pol == r["ci"],
                    "global": gtop == r["ci"],
                    "pol_ok": pol >= 0,
                    "ya": o[ACT_Y[ac]],
                    "b1": o["b1"],
                    "b2": o["b2"],
                    "fr": o["fr"] or 0,
                    "ch": r["ch"],
                    "a": r["a"],
                    "fold": f,
                }
            )
        del m, mb
    Yh, Ph, Pbh = (np.concatenate(held[k]) for k in ("y", "p", "pb"))
    Ah = np.concatenate(held["act"])
    rep.append(
        "- v1c architecture: v1b element set + 2-layer self-attention unchanged; scalars followed by %d cross features (post-choice deck attack / skill / power share; "
        "post-choice basic Strike+Defend share, basic Strike count / 5, basic Defend count / 5; candidate added card type one-hot (attack / skill / power / other); "
        "candidate removed card type one-hot; pre-choice deck count of added card's type / 15 and share; pre-choice copies of same-name card / 3; whether removed card is basic Strike/Defend; "
        "added card type x pre-choice deck three-type shares (3x3); added card cost / 3; deck unchanged flag; solver tier (Low 0 / Medium 1/3 / "
        "High 2/3 / VeryHigh 1)). Cross features + 4 embedding cosine summaries (added card vs each deck card: mean / max; same for removed card) go through a separate MLP "
        "straight into the readout layer (concatenated with context element output and mean pooling); cross features also enter the context element scalar MLP." % N_CROSS
    )
    rep.append(
        "- Training: AdamW lr 2e-3 OneCycle, batch 512, up to %d epochs, internal validation (10%% of training fold by run) early stop 3 epochs "
        "(v1c validation loss also act-weighted); device %s. v1b architecture = same data, same folds, same seed, without cross features / act weights / tier."
        % (a.max_ep, dev)
    )
    for nm, PP in (("v1c", Ph), ("v1b architecture", Pbh)):
        rep.append(
            "- Cross-fit held-out %s (all r0 rows, five folds merged, post-choice state of chosen option): " % nm
            + ", ".join(
                "%s AUC %.3f" % (k, auc(Yh[:, i], PP[:, i])) for i, k in enumerate(MS)
            )
            + "; floors reached MAE %.2f" % float(np.mean(np.abs(Yh[:, 4] * 50 - PP[:, 4])))
            + "; current-act Boss AUC by act: "
            + ", ".join(
                "act %d %.3f" % (x, auc(Yh[Ah == x, x - 1], PP[Ah == x, x - 1]))
                for x in (1, 2, 3)
            )
        )
    rep.append(
        "- Epochs / best internal validation loss per fold (v1c | v1b architecture): "
        + "; ".join(
            "fold%d %dep %.4f | %dep %.4f"
            % (f, len(h), min(x[2] for x in h), len(hb), min(x[2] for x in hb))
            for f, (h, hb) in hist_all.items()
        )
    )
    Gp = [x for x in G if x["pol_ok"]]
    rep.append(
        "\n## 3. Offline gate (r0 uniform-random exploration rows with candidates > 1 only, five-fold cross-fit; diff = equal - not equal, in percentage points / floors; "
        "2000 run-level bootstrap resamples; new metric = beat the Boss of the decision's act)\n"
    )
    rep.append(
        "### 3a. Gate (v1c highest-score option), both machines combined, all acts\n\n" + fmt_gate(gate_tables(G, "model"), judge=True)
    )
    for an, acts in ACT_SPLITS[1:]:
        rep.append(
            "\n### 3a-%s. Same, only %s rows (report only)\n\n" % (an, an)
            + fmt_gate(gate_tables(G, "model", acts=acts))
        )
    for mach in sorted({x["m"] for x in G}):
        rep.append(
            "\n### 3a-%s. Same, only %s, all acts (report only)\n\n" % (mach, mach)
            + fmt_gate(gate_tables(G, "model", machine=mach))
        )
    rep.append(
        "\n### 3b. Card reward side-by-side (same gate rows; policy net rows = rows with probs)\n\n" + side_by_side(G, Gp)
    )
    rep.append(
        "\n### 3c. v1b architecture (retrained on same data), all acts, per kind\n\n" + fmt_gate(gate_tables(G, "model_b"))
    )
    rep.append(
        "\n### 3d. Baseline (a): policy net top pick (argmax probs), all acts, per kind\n\n" + fmt_gate(gate_tables(Gp, "policy"))
    )
    rep.append(
        "\n### 3e. Baseline (b): global highest pick-rate option (times chosen / times shown over all r0 rows in training folds), all acts, per kind\n\n"
        + fmt_gate(gate_tables(G, "global"))
    )
    json.dump(G, open(os.path.join(a.out, "gate_rows.json"), "w"))
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(rep) + "\n")
    log("gate written")
    tr = np.where(~inner)[0]
    va = np.where(inner)[0]
    full, hist = train_model(b, tr, va, len(voc.itos), dev, seed=11, max_ep=a.max_ep, v1c=True)
    log("full model trained, epochs %d" % len(hist))
    md = os.path.join(a.out, "model")
    os.makedirs(md, exist_ok=True)
    torch.save({"cfg": full.cfg, "net": full.state_dict()}, os.path.join(md, "best.pt"))
    json.dump(voc.itos, open(os.path.join(md, "vocab.json"), "w"))
    json.dump(names, open(os.path.join(md, "names.json"), "w"))
    json.dump(
        {
            "version": "v1c",
            "score": "mean(P(b1), P(b2), P(b3a), P(win))",
            "n_params": n_par,
            "n_cross": N_CROSS,
            "w_act": b.w_act,
            "train_rows": len(b.rows),
            "runs": len(runs),
            "epochs": len(hist),
        },
        open(os.path.join(md, "meta.json"), "w"),
        indent=1,
    )
    rep.append(
        "\n## 4. Deck sensitivity and behaviour (report only, v1c full model)\n\n"
        + sensitivity_md(full, fz, rows, names, dev)
    )
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(rep) + "\n")
    log("done")


if __name__ == "__main__":
    main()
