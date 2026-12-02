# -*- coding: utf-8 -*-
"""Offline evaluation of the course policies on the held-out test runs (build.py split 2, 10% of runs).

Top choice of a model = argmax over candidates of the candidate score (max over its after-states of output 0), the
rule ScorerSim / gen_decisions use in game. Tables:
  A. agreement with the behavior policy's top choice (argmax of the logged probs), test rows with > 1 candidate.
  B. offline gate (scorer gate method, sim_train.cluster_boot): test rows of the exploration sets (r0 r1 r1h r1h2)
     whose pick was a uniform random exploration, > 1 candidate. diff = mean outcome when the random pick equals the
     selector's top minus when it does not; 95% run-bootstrap CI (2000). Outcome ya = beat the boss of the row's act;
     win also reported. Selectors: behavior top, each model, scorer v2 (its 5-fold cross-fitted gate_rows.json
     restricted to the same test runs; optional).

python -m sts2ai.course.offline_eval --ds DS --models bc=runs/bc/model,... --out DIR [--v2_gate gate_rows.json]
"""

import argparse
import csv
import json
import os

import numpy as np
import torch

from sts2ai.course.train import DS, fwd, net
from sts2ai.scorer import sim_train as ST
from sts2ai.scorer.sim_feat import KINDS7


@torch.no_grad()
def tops(model, ds, rows, dev, bs=4000):
    model.train(False)
    out = np.full(len(rows), -1, np.int64)
    for s in range(0, len(rows), bs):
        rr = rows[s : s + bs]
        st, en = ds.m["st_start"][rr], ds.m["st_end"][rr]
        idx = np.concatenate([np.arange(a, b) for a, b in zip(st, en)])
        seg = np.repeat(np.arange(len(rr)), en - st)
        lg = (
            fwd(model, ds.Ec[idx], ds.Sc[idx], ds.Cr[rr][seg], dev)
            .float()
            .cpu()
            .numpy()
        )
        cand = ds.st_cand[idx]
        off = np.concatenate([[0], np.cumsum(en - st)])
        for i in range(len(rr)):
            n = int(ds.m["ncand"][rr[i]])
            sc = np.full(n, -np.inf)
            np.maximum.at(sc, cand[off[i] : off[i + 1]], lg[off[i] : off[i + 1]])
            out[s + i] = int(np.argmax(sc))
    return out


def load_model(md, dev):
    ck = torch.load(os.path.join(md, "best.pt"), map_location=dev, weights_only=False)
    m = net(ck["cfg"]["n_vocab"], dev)
    m.load_state_dict(ck["net"])
    return m


def boot(run, match, y, n_c):
    return ST.cluster_boot(
        np.asarray(run),
        np.asarray(match, bool),
        np.asarray(y, float),
        np.asarray(n_c, float),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ds", required=True)
    ap.add_argument("--models", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--v2_gate", default="")
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    ds = DS(a.ds)
    M = ds.m
    test = np.where((M["split"] == 2) & (M["ncand"] > 1))[0]
    sels = {"behavior": M["pr_top"][test]}
    for kv in a.models.split(","):
        name, md = kv.split("=")
        sels[name] = tops(load_model(md, a.device), ds, test, a.device)
        print("scored", name, flush=True)
    kinds = M["k"][test]
    # A. agreement with the behavior top
    rowsA = []
    okb = sels["behavior"] >= 0
    for name, t in sels.items():
        if name == "behavior":
            continue
        for ki, kn in list(enumerate(KINDS7)) + [(-1, "all")]:
            sel = okb & ((kinds == ki) if ki >= 0 else True)
            nonex = sel & ~M["ex"][test]
            rowsA.append(
                dict(
                    method=name,
                    kind=kn,
                    rows=int(sel.sum()),
                    agree_behavior_top=round(
                        float((t[sel] == sels["behavior"][sel]).mean()), 4
                    )
                    if sel.any()
                    else None,
                    agree_chosen_nonexplore=round(
                        float((t[nonex] == M["ci"][test][nonex]).mean()), 4
                    )
                    if nonex.any()
                    else None,
                )
            )
    # B. gate
    gmask = np.isin(M["set"][test], ST.GATE_SETS) & M["uni"][test]
    gi = test[gmask]
    run, ci, nc = M["r"][gi], M["ci"][gi], M["ncand"][gi]
    test_runs = set(M["r"][M["split"] == 2].tolist())
    v2 = None
    if a.v2_gate and os.path.exists(a.v2_gate):
        v2 = [x for x in json.load(open(a.v2_gate)) if x["r"] in test_runs]
    rowsB = []
    for ki, kn in list(enumerate(KINDS7)) + [(-1, "all")]:
        km = (M["k"][gi] == ki) if ki >= 0 else np.ones(len(gi), bool)
        for name, t in sels.items():
            tt = t[gmask]
            m = km & (tt >= 0)
            if m.sum() < 20:
                continue
            r = {"method": name, "kind": kn}
            for yk in ("ya", "win"):
                b = boot(run[m], tt[m] == ci[m], M[yk][gi][m], nc[m])
                r.update(
                    {
                        yk + "_diff": round(100 * b["diff"], 2),
                        yk + "_lo": round(100 * b["lo"], 2),
                        yk + "_hi": round(100 * b["hi"], 2),
                    }
                )
                if yk == "ya":
                    r.update(
                        rows=b["n"],
                        runs=b["runs"],
                        n_match=b["n_match"],
                        ya_match=round(100 * b["y_match"], 2),
                        ya_nomatch=round(100 * b["y_nomatch"], 2),
                    )
            rowsB.append(r)
        if v2 is not None:
            g = [x for x in v2 if ki < 0 or x["k"] == kn]
            if len(g) >= 20:
                r = {"method": "scorer_v2_crossfit", "kind": kn}
                rid = [x["r"] for x in g]
                mt = [x["model"] for x in g]
                ncs = [x["n"] for x in g]
                b = boot(rid, mt, [x["ya"] for x in g], ncs)
                r.update(
                    ya_diff=round(100 * b["diff"], 2),
                    ya_lo=round(100 * b["lo"], 2),
                    ya_hi=round(100 * b["hi"], 2),
                    rows=b["n"],
                    runs=b["runs"],
                    n_match=b["n_match"],
                    ya_match=round(100 * b["y_match"], 2),
                    ya_nomatch=round(100 * b["y_nomatch"], 2),
                )
                rowsB.append(r)
    for fn, rows in (("offline_agreement.csv", rowsA), ("offline_gate.csv", rowsB)):
        keys = []
        for r in rows:
            for k in r:
                if k not in keys:
                    keys.append(k)
        with open(os.path.join(a.out, fn), "w", newline="") as f:
            w = csv.DictWriter(f, keys)
            w.writeheader()
            w.writerows(rows)
    info = dict(
        test_rows=int(len(test)),
        test_runs=len(test_runs),
        gate_rows=int(len(gi)),
        gate_runs=int(len(set(run.tolist()))),
        v2_gate_rows=None if v2 is None else len(v2),
    )
    json.dump(info, open(os.path.join(a.out, "offline_info.json"), "w"), indent=1)
    print(json.dumps(info), flush=True)


if __name__ == "__main__":
    main()
