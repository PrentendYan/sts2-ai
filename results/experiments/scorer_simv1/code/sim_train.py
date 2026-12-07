# -*- coding: utf-8 -*-
"""Simulation-data scorer v1: data statistics, 5-fold cross-fitted training, offline gate, controls, deck
sensitivity, learning curve, full model for inference.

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
CHARS6 = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder", "Fool")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- data
def load(data_dir):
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
    return runs, rows, names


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
    return b


def to_t(E, S, C, dev):
    return (
        torch.from_numpy(E.astype(np.int64)).to(dev),
        torch.from_numpy(S).to(dev),
        torch.from_numpy(C.astype(np.int64)).to(dev),
    )


def loss_fn(out, y):
    return (
        F.binary_cross_entropy_with_logits(out[:, :4], y[:, :4], reduction="sum")
        / len(y)
        + F.mse_loss(out[:, 4], y[:, 4]) * 4.0
    )


def train_model(b, idx_tr, idx_va, n_vocab, dev, seed=0, max_ep=14, bs=512, lr=2e-3):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    m = SimValue(n_vocab).to(dev)
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.01)
    Et, St, Ct = to_t(b.E, b.S, b.C, dev)
    Yt = torch.from_numpy(b.Y).to(dev)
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
            loss = loss_fn(out, Yt[j])
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
            opt.step()
            sched.step()
            tl += float(loss.detach()) * len(j)
        vl = val_loss(m, Et, St, Ct, Yt, idx_va)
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
    return m, hist


@torch.no_grad()
def val_loss(m, Et, St, Ct, Yt, idx, bs=4096):
    m.train(False)
    tot = 0.0
    for s in range(0, len(idx), bs):
        j = torch.from_numpy(idx[s : s + bs]).to(Et.device)
        tot += float(loss_fn(m(Et[j], St[j], Ct[j]), Yt[j])) * len(j)
    return tot / max(len(idx), 1)


@torch.no_grad()
def predict(m, E, S, C, dev, bs=4096):
    m.train(False)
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


def gate_tables(G, sel_name, kinds=KINDS, machine=None):
    out = {}
    for k in kinds:
        g = [x for x in G if x["k"] == k and (machine is None or x["m"] == machine)]
        if len(g) < 20:
            out[k] = None
            continue
        rid = np.array([x["r"] for x in g])
        match = np.array([x[sel_name] for x in g], bool)
        nc = np.array([x["n"] for x in g], float)
        out[k] = {
            t: cluster_boot(rid, match, np.array([x[t] for x in g], float), nc)
            for t in ("b1", "b2", "fr")
        }
    return out


def fmt_gate(tab, title, gate_kind="card_reward"):
    L = [
        "| Kind | Rows (runs) | Equal / not equal | Beat Act 1 Boss: equal % / not equal % | Diff (pts) | 95% CI | Verdict | Act 2 Boss diff (pts) [CI] | "
        "Floors reached diff [CI] | IPS lift Act 1 Boss (pts) [CI] (supplementary) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for k in KINDS:
        t = tab.get(k)
        if t is None:
            L.append("| %s | <20 rows | | | | | | | | |" % k)
            continue
        b1, b2, fr = t["b1"], t["b2"], t["fr"]
        if k == gate_kind and title == "gate":
            verdict = "pass" if (b1["diff"] > 0 and b1["lo"] > 0) else "fail"
        else:
            verdict = "report only"
        L.append(
            "| %s | %d (%d) | %d / %d | %.1f / %.1f | %+.2f | [%+.2f, %+.2f] | %s | %+.2f [%+.2f, %+.2f] | "
            "%+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] |"
            % (
                k,
                b1["n"],
                b1["runs"],
                b1["n_match"],
                b1["n"] - b1["n_match"],
                100 * b1["y_match"],
                100 * b1["y_nomatch"],
                100 * b1["diff"],
                100 * b1["lo"],
                100 * b1["hi"],
                verdict,
                100 * b2["diff"],
                100 * b2["lo"],
                100 * b2["hi"],
                fr["diff"],
                fr["lo"],
                fr["hi"],
                100 * b1["ips"],
                100 * b1["ips_lo"],
                100 * b1["ips_hi"],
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
    L.append(
        "\n### 4c. Per hero, Act 1 first 5 floors: model top-10 cards and skip rate vs policy net top pick (r0 card reward rows, parentheses = times as top pick)\n"
    )
    for ch in CHARS6:
        idx = [
            i
            for i, r in enumerate(cr)
            if r["ch"] == ch and r["act"] == 1 and (r["fl"] or 99) <= 5
        ]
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
    ap.add_argument("--skip_lc", type=int, default=0)
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    dev = a.device if (a.device != "cuda" or torch.cuda.is_available()) else "cpu"
    os.makedirs(a.out, exist_ok=True)
    rep = []
    runs, rows, names = load(a.data)
    log("loaded runs %d rows %d" % (len(runs), len(rows)))
    rep.append("## 1. Data statistics\n\n" + stats_md(runs, rows))
    cnt = collections.Counter()
    for r in rows:
        cnt.update(tokens_of_row(r, names))
    voc = Vocab.build(cnt, a.min_count)
    fz = Featurizer(voc, names)
    b = build_train(rows, runs, fz)
    log("train rows %d vocab %d" % (len(b.rows), len(voc.itos)))
    n_par = sum(p.numel() for p in SimValue(len(voc.itos)).parameters())
    rep.append(
        "\n## 2. Model\n\n- Params %d; vocab %d; training rows %d (r0 %d, t3 %d)."
        % (
            n_par,
            len(voc.itos),
            len(b.rows),
            int((b.fold >= 0).sum()),
            int((b.fold < 0).sum()),
        )
    )
    inner = np.array([zlib.crc32(("v" + x).encode()) % 10 == 0 for x in b.run])
    rows_r0_by_fold = collections.defaultdict(list)
    for r in rows:
        if r["set"] == "r0":
            rows_r0_by_fold[fold_of(r["r"])].append(r)
    G, held, hist_all, fold_models = [], {"y": [], "p": []}, {}, {}
    for f in range(5):
        tr = np.where((b.fold != f) & ~inner)[0]
        va = np.where((b.fold != f) & inner)[0]
        m, hist = train_model(b, tr, va, len(voc.itos), dev, seed=f)
        fold_models[f] = m
        hist_all[f] = hist
        log(
            "fold %d trained, epochs %d, best val %.4f"
            % (f, len(hist), min(h[2] for h in hist))
        )
        te = np.where(b.fold == f)[0]
        held["y"].append(b.Y[te])
        held["p"].append(predict(m, b.E[te], b.S[te], b.C[te], dev))
        rates = pick_rates(
            [r for g, rs in rows_r0_by_fold.items() if g != f for r in rs], names
        )
        ev = [r for r in rows_r0_by_fold[f] if is_uniform(r) and len(r["c"]) > 1]
        P = score_rows(m, fz, ev, dev)
        for r, ps in zip(ev, P):
            sc = np.array([x[5] for x in ps])
            top = int(np.argmax(sc))
            pol = (
                int(np.argmax(r["pr"]))
                if r.get("pr") and len(r["pr"]) == len(r["c"])
                else -1
            )
            rt = [rates.get(r["k"] + "|" + item_key(r, c, names), 0.0) for c in r["c"]]
            gtop = int(np.argmax(rt))
            o = runs[r["r"]]
            G.append(
                {
                    "r": r["r"],
                    "m": r["m"],
                    "k": r["k"],
                    "act": r["act"],
                    "n": len(r["c"]),
                    "ci": r["ci"],
                    "top": top,
                    "pol": pol,
                    "gtop": gtop,
                    "model": top == r["ci"],
                    "policy": pol == r["ci"],
                    "global": gtop == r["ci"],
                    "pol_ok": pol >= 0,
                    "b1": o["b1"],
                    "b2": o["b2"],
                    "fr": o["fr"] or 0,
                    "ch": r["ch"],
                    "a": r["a"],
                    "fold": f,
                }
            )
    Yh, Ph = np.concatenate(held["y"]), np.concatenate(held["p"])
    rep.append(
        "- Architecture: element set = each deck card (card id + upgrade) / relics / potions / candidate effect elements (add / remove / event option marker), "
        "each element = token embedding + type embedding + flag embedding (in state / candidate add / candidate remove / candidate target); context element = scalars (post-choice deck counts per type, "
        "deck size, upgrades, mean cost, attack share, HP, post-choice gold, act / floor / path length, difficulty) + hero + decision kind + this act's Boss; "
        "2-layer self-attention (d 64, 4 heads, FFN 128), readout = context element output + mean pooling -> 5 heads (four milestone logits + floors reached/50)."
        "Candidate effect elements attend to each deck card, so 'what the deck lacks' interacts structurally with the candidate rather than additively."
    )
    rep.append(
        "- Training: AdamW lr 2e-3 OneCycle, batch 512, up to 14 epochs, internal validation (10%% of training fold by run) early stop 3 epochs; device %s."
        % dev
    )
    rep.append(
        "- Cross-fit held-out (all r0 rows, five folds merged, post-choice state of chosen option): "
        + ", ".join(
            "%s AUC %.3f" % (k, auc(Yh[:, i], Ph[:, i])) for i, k in enumerate(MS)
        )
        + "; floors reached MAE %.2f" % float(np.mean(np.abs(Yh[:, 4] * 50 - Ph[:, 4])))
    )
    rep.append(
        "- Epochs / best internal validation loss per fold: "
        + "; ".join(
            "fold%d %dep %.4f" % (f, len(h), min(x[2] for x in h))
            for f, h in hist_all.items()
        )
    )
    rep.append(
        "\n## 3. Offline gate (uniform-random exploration rows only, five-fold cross-fit; diff = equal - not equal, in percentage points / floors; 2000 run-level bootstrap resamples)\n"
    )
    rep.append(
        "### 3a. Gate (model highest-score option), both machines combined\n\n"
        + fmt_gate(gate_tables(G, "model"), "gate")
    )
    for mach in sorted({x["m"] for x in G}):
        rep.append(
            "\n### 3a-%s. Same, only %s (report only)\n\n" % (mach, mach)
            + fmt_gate(gate_tables(G, "model", machine=mach), "m")
        )
    Gp = [x for x in G if x["pol_ok"]]
    rep.append(
        "\n### 3b. Baseline (a): policy net top pick (argmax probs) as highest-score option, both machines combined\n\n"
        + fmt_gate(gate_tables(Gp, "policy"), "a")
    )
    rep.append(
        "\n### 3c. Baseline (b): global highest pick-rate option (pick rate = times chosen / times shown over all r0 rows in training folds), both machines combined\n\n"
        + fmt_gate(gate_tables(G, "global"), "b")
    )
    G1 = [x for x in G if x["act"] == 1]
    rep.append(
        "\n### 3d. Supplementary (no verdict): Act 1 rows only (from Act 2 on 'beat Act 1 Boss' is always 1)\n\nModel:\n\n"
        + fmt_gate(gate_tables(G1, "model"), "s")
        + "\n\nPolicy net:\n\n"
        + fmt_gate(gate_tables([x for x in G1 if x["pol_ok"]], "policy"), "s")
    )
    json.dump(G, open(os.path.join(a.out, "gate_rows.json"), "w"))
    tr = np.where(~inner)[0]
    va = np.where(inner)[0]
    full, hist = train_model(b, tr, va, len(voc.itos), dev, seed=11)
    log("full model trained, epochs %d" % len(hist))
    md = os.path.join(a.out, "model")
    os.makedirs(md, exist_ok=True)
    torch.save({"cfg": full.cfg, "net": full.state_dict()}, os.path.join(md, "best.pt"))
    json.dump(voc.itos, open(os.path.join(md, "vocab.json"), "w"))
    json.dump(names, open(os.path.join(md, "names.json"), "w"))
    json.dump(
        {
            "score": "mean(P(b1), P(b2), P(b3a), P(win))",
            "n_params": n_par,
            "train_rows": len(b.rows),
            "runs": len(runs),
            "epochs": len(hist),
        },
        open(os.path.join(md, "meta.json"), "w"),
        indent=1,
    )
    rep.append(
        "\n## 4. Deck sensitivity (report only, full model)\n\n"
        + sensitivity_md(full, fz, rows, names, dev)
    )
    if not a.skip_lc:
        rep.append(
            "\n## 5. Learning curve (held-out = fold 0 r0 runs; training = 25% / 50% / 100% of r0 runs in the other four folds + all t3 runs)\n"
        )
        rep.append(
            "| r0 training share | r0 training runs | Held-out Act 1 Boss AUC | Act 2 Boss AUC | Act 1 Boss logloss | Card reward gate diff (pts) [CI] | "
            "Card reward IPS (pts) [CI] |\n|---|---|---|---|---|---|---|"
        )
        te = np.where(b.fold == 0)[0]
        ev0 = [
            r
            for r in rows_r0_by_fold[0]
            if is_uniform(r) and len(r["c"]) > 1 and r["k"] == "card_reward"
        ]
        for frac in (0.25, 0.5, 1.0):
            sub = np.array(
                [(zlib.crc32(("lc" + x).encode()) % 1000) < frac * 1000 for x in b.run]
            )
            trs = np.where((b.fold != 0) & ~inner & ((b.fold < 0) | sub))[0]
            if frac == 1.0:
                m = fold_models[0]
            else:
                m, _ = train_model(
                    b,
                    trs,
                    np.where((b.fold != 0) & inner)[0],
                    len(voc.itos),
                    dev,
                    seed=100,
                )
            p = predict(m, b.E[te], b.S[te], b.C[te], dev)
            y = b.Y[te]
            ll = float(
                -np.mean(
                    y[:, 0] * np.log(np.clip(p[:, 0], 1e-6, 1))
                    + (1 - y[:, 0]) * np.log(np.clip(1 - p[:, 0], 1e-6, 1))
                )
            )
            P0 = score_rows(m, fz, ev0, dev)
            gg = [
                {
                    "r": r["r"],
                    "k": "card_reward",
                    "m": r["m"],
                    "n": len(r["c"]),
                    "model": int(np.argmax([x[5] for x in ps])) == r["ci"],
                    "b1": runs[r["r"]]["b1"],
                    "b2": runs[r["r"]]["b2"],
                    "fr": runs[r["r"]]["fr"] or 0,
                }
                for r, ps in zip(ev0, P0)
            ]
            t = gate_tables(gg, "model", kinds=("card_reward",))["card_reward"]
            n_r0 = len(set(b.run[trs][b.fold[trs] >= 0]))
            rep.append(
                "| %.2f | %d | %.3f | %.3f | %.4f | %+.2f [%+.2f, %+.2f] | %+.2f [%+.2f, %+.2f] |"
                % (
                    frac,
                    n_r0,
                    auc(y[:, 0], p[:, 0]),
                    auc(y[:, 1], p[:, 1]),
                    ll,
                    100 * t["b1"]["diff"],
                    100 * t["b1"]["lo"],
                    100 * t["b1"]["hi"],
                    100 * t["b1"]["ips"],
                    100 * t["b1"]["ips_lo"],
                    100 * t["b1"]["ips_hi"],
                )
            )
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(rep) + "\n")
    log("done")


if __name__ == "__main__":
    main()
