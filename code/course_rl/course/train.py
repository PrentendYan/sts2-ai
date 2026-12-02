# -*- coding: utf-8 -*-
"""Course offline RL: BC / AWR / IQL candidate-scoring policies on the build.py dataset.

All networks are the scorer v2 network (sim_model.SimValue, d 64, 2 layers, v2 scalars, 7 kinds); output 0 is used:
  policy pi: logit per candidate after-state; p(candidate) = sum over its after-states of softmax over all
             after-states of the decision (shop remove_card has one after-state per deck card); inference = argmax.
  V(s):      SimValue on the pre-decision state encoding, sigmoid(output 0) = value in [0, 1].
  Q(s, a):   SimValue on the chosen candidate's after-state, sigmoid(output 0).
Methods (same rows, same network size):
  bc:  weighted CE with weight 1.
  awr: V fitted by BCE to the return y; weight = min(exp((y - V(s)) / beta), w_max).
  iql: Q target = y at the episode end, else V(s_next) (gamma 1, reward only at the end); V by expectile tau on
       Q_target(s, a) - V(s) (probability space); Q_target = Polyak average of Q. Policy weight =
       min(exp(beta * (Q_target(s, a) - V(s))), w_max).
Return (--ret): boss = beat the boss of the decision's act (episode = the decisions of one act); win = run win
(episode = the whole run).
Training rows = split 0, early stopping on split 1 (inner validation, by run). Split 2 (test) is never touched here.
Export: OUT/model/{best.pt (cfg, net, policy=True), vocab.json, names.json, meta.json} = ScorerSim model dir.

python -m sts2ai.course.train --ds ./course_rl/ds --out ./course_rl/runs/bc --method bc --device cuda:0
"""

import argparse
import json
import math
import os
import shutil
import time

import numpy as np
import torch
import torch.nn.functional as F

from sts2ai.scorer.sim_feat import KINDS7, N_SCAL2
from sts2ai.scorer.sim_model import SimValue


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class DS:
    def __init__(self, d):
        self.Ec = np.load(os.path.join(d, "Ec.npy"))
        self.Sc = np.load(os.path.join(d, "Sc.npy"))
        self.Es = np.load(os.path.join(d, "Es.npy"))
        self.Ss = np.load(os.path.join(d, "Ss.npy"))
        self.Eh = np.load(os.path.join(d, "Eh.npy"))
        self.Sh = np.load(os.path.join(d, "Sh.npy"))
        self.Cr = np.load(os.path.join(d, "Cr.npy"))
        self.st_cand = np.load(os.path.join(d, "st_cand.npy"))
        z = np.load(os.path.join(d, "rows.npz"))
        self.m = {k: z[k] for k in z.files}
        self.d = d


def net(n_vocab, dev):
    return SimValue(n_vocab, n_scal=N_SCAL2, n_kinds=len(KINDS7)).to(dev)


def T(x, dev, long=False):
    t = torch.from_numpy(np.ascontiguousarray(x))
    return (t.long() if long else t).to(dev, non_blocking=True)


def fwd(model, E, S, C, dev):
    return model(T(E, dev, True), T(S, dev), T(C, dev, True))[:, 0]


def group_batch(ds, rows):
    """States of the rows (row-contiguous): E, S, C, seg (row position of each state), chosen mask."""
    st, en = ds.m["st_start"][rows], ds.m["st_end"][rows]
    idx = np.concatenate([np.arange(a, b) for a, b in zip(st, en)])
    seg = np.repeat(np.arange(len(rows)), en - st)
    chosen = ds.st_cand[idx] == ds.m["ci"][rows][seg]
    return ds.Ec[idx], ds.Sc[idx], ds.Cr[rows][seg], seg, chosen


def seg_logsumexp(x, seg, n):
    mx = torch.full((n,), -1e30, device=x.device).scatter_reduce(
        0, seg, x, "amax", include_self=True
    )
    s = torch.zeros(n, device=x.device).index_add_(0, seg, torch.exp(x - mx[seg]))
    return mx + torch.log(s)


def policy_logp(model, ds, rows, dev):
    E, S, C, seg, chosen = group_batch(ds, rows)
    lg = fwd(model, E, S, C, dev)
    segt = T(seg, dev, True)
    n = len(rows)
    lse_all = seg_logsumexp(lg, segt, n)
    ch = T(chosen, dev)
    lse_ch = seg_logsumexp(lg.masked_fill(~ch, -1e30), segt, n)
    return lse_ch - lse_all


def returns(ds, ret):
    return ds.m["ya"] if ret == "boss" else ds.m["win"]


def nxt(ds, ret):
    return ds.m["nxt_act"] if ret == "boss" else ds.m["nxt_run"]


@torch.no_grad()
def predict_state(model, E, S, C, dev, bs=8192):
    model.train(False)
    out = []
    for s in range(0, len(E), bs):
        out.append(
            torch.sigmoid(
                fwd(model, E[s : s + bs], S[s : s + bs], C[s : s + bs], dev)
            ).cpu()
        )
    return torch.cat(out).numpy() if out else np.zeros(0, np.float32)


def make_opt(model, lr, steps):
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    sch = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=lr, total_steps=steps, pct_start=0.1
    )
    return opt, sch


def step(opt, sch, model, loss):
    opt.zero_grad()
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
    opt.step()
    sch.step()


def train_value(ds, a, dev, tr, va):
    """AWR baseline: V(s) fitted by BCE to the return."""
    y = returns(ds, a.ret)
    V = net(a.n_vocab, dev)
    steps = a.v_ep * math.ceil(len(tr) / a.bs)
    opt, sch = make_opt(V, a.lr, steps)
    rng = np.random.default_rng(a.seed + 7)
    best, best_state, hist = 1e9, None, []
    for ep in range(a.v_ep):
        V.train()
        for s in range(0, len(tr), a.bs):
            b = tr[rng.integers(0, len(tr), a.bs)]
            lg = fwd(V, ds.Es[b], ds.Ss[b], ds.Cr[b], dev)
            step(opt, sch, V, F.binary_cross_entropy_with_logits(lg, T(y[b], dev)))
        p = predict_state(V, ds.Es[va], ds.Ss[va], ds.Cr[va], dev)
        vl = float(
            -np.mean(y[va] * np.log(p + 1e-7) + (1 - y[va]) * np.log(1 - p + 1e-7))
        )
        hist.append((ep, vl))
        log("V ep %d val bce %.4f" % (ep, vl))
        if vl < best - 1e-4:
            best, best_state = (
                vl,
                {k: v.detach().clone() for k, v in V.state_dict().items()},
            )
    V.load_state_dict(best_state)
    return V, hist


def train_iql(ds, a, dev, tr, va):
    y = returns(ds, a.ret)
    nx = nxt(ds, a.ret)
    ok = ds.m["ch_ok"]
    tr = tr[ok[tr]]
    va = va[ok[va]]
    Q, V = net(a.n_vocab, dev), net(a.n_vocab, dev)
    Qt = net(a.n_vocab, dev)
    Qt.load_state_dict(Q.state_dict())
    for p in Qt.parameters():
        p.requires_grad_(False)
    steps = a.q_ep * math.ceil(len(tr) / a.bs)
    oq, sq = make_opt(Q, a.lr, steps)
    ov, sv = make_opt(V, a.lr, steps)
    rng = np.random.default_rng(a.seed + 11)
    hist = []

    def losses(b, train):
        term = nx[b] < 0
        n2 = np.where(term, b, nx[b])
        with torch.no_grad():
            vn = torch.sigmoid(fwd(V, ds.Es[n2], ds.Ss[n2], ds.Cr[n2], dev))
            tgt = torch.where(T(term, dev), T(y[b], dev), vn)
            qt = torch.sigmoid(fwd(Qt, ds.Eh[b], ds.Sh[b], ds.Cr[b], dev))
        lq = F.binary_cross_entropy_with_logits(
            fwd(Q, ds.Eh[b], ds.Sh[b], ds.Cr[b], dev), tgt
        )
        u = qt - torch.sigmoid(fwd(V, ds.Es[b], ds.Ss[b], ds.Cr[b], dev))
        lv = (torch.abs(a.tau - (u < 0).float()) * u**2).mean()
        return lq, lv

    for ep in range(a.q_ep):
        Q.train()
        V.train()
        for s in range(0, len(tr), a.bs):
            b = tr[rng.integers(0, len(tr), a.bs)]
            lq, lv = losses(b, True)
            step(oq, sq, Q, lq)
            step(ov, sv, V, lv)
            with torch.no_grad():
                for p, pt in zip(Q.parameters(), Qt.parameters()):
                    pt.mul_(1 - a.polyak).add_(a.polyak * p)
        Q.train(False)
        V.train(False)
        with torch.no_grad():
            vq = vv = 0.0
            nb = 0
            for s in range(0, len(va), 4096):
                lq, lv = losses(va[s : s + 4096], False)
                vq += float(lq)
                vv += float(lv)
                nb += 1
        hist.append((ep, vq / nb, vv / nb))
        log("IQL ep %d val q-bce %.4f v-expectile %.5f" % (ep, vq / nb, vv / nb))
    return Qt, V, hist


def load_net(md, n_vocab, dev):
    ck = torch.load(os.path.join(md, "best.pt"), map_location=dev, weights_only=False)
    m = net(n_vocab, dev)
    m.load_state_dict(ck["net"])
    m.train(False)
    return m


def seg_max(x, seg, n):
    return torch.full((n,), -1e30, device=x.device).scatter_reduce(0, seg, x, "amax", include_self=True)


def train_cql(ds, a, dev, tr, va):
    """Discrete CQL-style Q over candidate after-states (logit l, Q = sigmoid(l)). Target: episode end -> y, else
    max over the next decision's candidate after-states of sigmoid(Q_target) (gamma 1). Loss = BCE(l(s, a_data),
    target) + alpha * (logsumexp over all after-states of the decision of l - l(s, a_data)). Policy = argmax Q.
    a_data's after-state = the chosen candidate's after-states (logsumexp over them; shop removal: all targets)."""
    y = returns(ds, a.ret)
    nx = nxt(ds, a.ret)
    Q = net(a.n_vocab, dev)
    Qt = net(a.n_vocab, dev)
    Qt.load_state_dict(Q.state_dict())
    for p in Qt.parameters():
        p.requires_grad_(False)
    steps = a.q_ep * math.ceil(len(tr) / a.bs)
    oq, sq = make_opt(Q, a.lr, steps)
    rng = np.random.default_rng(a.seed + 13)
    hist = []

    def losses(b):
        n = len(b)
        term = nx[b] < 0
        with torch.no_grad():
            tgt = T(y[b], dev).clone()
            nb_ = np.where(~term)[0]
            if len(nb_):
                E, S, C, seg, _ = group_batch(ds, nx[b][nb_])
                qn = torch.sigmoid(fwd(Qt, E, S, C, dev))
                mx = seg_max(qn, T(seg, dev, True), len(nb_))
                tgt[T(nb_, dev, True)] = mx
        E, S, C, seg, chosen = group_batch(ds, b)
        lg = fwd(Q, E, S, C, dev)
        segt = T(seg, dev, True)
        lse_all = seg_logsumexp(lg, segt, n)
        ch = T(chosen, dev)
        l_ch = seg_logsumexp(lg.masked_fill(~ch, -1e30), segt, n)
        l_ch = l_ch.clamp(-30, 30)
        lq = F.binary_cross_entropy_with_logits(l_ch, tgt)
        lc = (lse_all - l_ch).mean()
        return lq, lc

    for ep in range(a.q_ep):
        Q.train()
        for s in range(0, len(tr), a.bs):
            b = tr[rng.integers(0, len(tr), a.bs)]
            lq, lc = losses(b)
            step(oq, sq, Q, lq + a.alpha * lc)
            with torch.no_grad():
                for p, pt in zip(Q.parameters(), Qt.parameters()):
                    pt.mul_(1 - a.polyak).add_(a.polyak * p)
        Q.train(False)
        with torch.no_grad():
            vq = vc = 0.0
            nb = 0
            for s in range(0, len(va), 2048):
                lq, lc = losses(va[s : s + 2048])
                vq += float(lq)
                vc += float(lc)
                nb += 1
        hist.append((ep, vq / nb, vc / nb))
        log("CQL ep %d val q-bce %.4f conservative %.4f" % (ep, vq / nb, vc / nb))
    return Q, hist


def adv_weights(ds, a, dev, rows, V, Qt=None):
    """Policy weights for rows: AWR exp((y - V) / beta), IQL exp(beta (Qt - V)); clipped at w_max."""
    v = predict_state(V, ds.Es[rows], ds.Ss[rows], ds.Cr[rows], dev)
    if a.method == "awr":
        adv = returns(ds, a.ret)[rows] - v
        w = np.exp(adv * a.beta) if a.awr_inv else np.exp(adv / a.beta)
    else:
        q = predict_state(Qt, ds.Eh[rows], ds.Sh[rows], ds.Cr[rows], dev)
        adv = q - v
        w = np.exp(a.beta * adv)
        w[~ds.m["ch_ok"][rows]] = 1.0
    w = np.minimum(w, a.w_max).astype(np.float32)
    return w, adv


def train_policy(ds, a, dev, tr, va, w_tr, w_va):
    P = net(a.n_vocab, dev)
    steps = a.p_ep * math.ceil(len(tr) / a.bs)
    opt, sch = make_opt(P, a.lr, steps)
    rng = np.random.default_rng(a.seed)
    best, best_state, bad, hist = 1e9, None, 0, []
    for ep in range(a.p_ep):
        P.train()
        tl = 0.0
        nb = 0
        for s in range(0, len(tr), a.bs):
            j = rng.integers(0, len(tr), a.bs)
            b = tr[j]
            w = T(w_tr[j], dev)
            lp = policy_logp(P, ds, b, dev)
            loss = -(w * lp).sum() / w.sum()
            step(opt, sch, P, loss)
            tl += float(loss.detach())
            nb += 1
        P.train(False)
        with torch.no_grad():
            num = den = 0.0
            for s in range(0, len(va), 4096):
                b = va[s : s + 4096]
                w = T(w_va[s : s + 4096], dev)
                lp = policy_logp(P, ds, b, dev)
                num += float(-(w * lp).sum())
                den += float(w.sum())
        vl = num / den
        hist.append((ep, tl / nb, vl))
        log("policy ep %d train %.4f val weighted nll %.4f" % (ep, tl / nb, vl))
        if vl < best - 1e-4:
            best, bad = vl, 0
            best_state = {k: v.detach().clone() for k, v in P.state_dict().items()}
        else:
            bad += 1
            if bad >= a.patience:
                break
    P.load_state_dict(best_state)
    P.train(False)
    return P, hist


def save(model, out, ds, meta, name="model", policy=True):
    md = os.path.join(out, name)
    os.makedirs(md)
    torch.save(
        {"cfg": model.cfg, "net": model.state_dict(), "policy": policy},
        os.path.join(md, "best.pt"),
    )
    shutil.copy(os.path.join(ds.d, "vocab.json"), md)
    shutil.copy(os.path.join(ds.d, "names.json"), md)
    json.dump(meta, open(os.path.join(md, "meta.json"), "w"), indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ds", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--method", choices=("bc", "awr", "iql", "cql"), required=True)
    ap.add_argument("--ret", choices=("boss", "win"), default="boss")
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--bs", type=int, default=512)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--p_ep", type=int, default=8)
    ap.add_argument("--v_ep", type=int, default=4)
    ap.add_argument("--q_ep", type=int, default=6)
    ap.add_argument("--patience", type=int, default=2)
    ap.add_argument(
        "--beta",
        type=float,
        default=None,
        help="awr: temperature (default 0.5); iql: inverse temp (10)",
    )
    ap.add_argument("--tau", type=float, default=0.7)
    ap.add_argument("--awr_inv", type=int, default=0, help="awr: 1 = beta is an inverse temperature, w = exp(beta A)")
    ap.add_argument("--v_from", default="", help="awr: reuse OUT_DIR/value of an earlier run (skip V training)")
    ap.add_argument("--qv_from", default="", help="iql: reuse OUT_DIR/q and OUT_DIR/value of an earlier run")
    ap.add_argument("--alpha", type=float, default=0.5, help="cql: weight of the conservative logsumexp penalty")
    ap.add_argument("--polyak", type=float, default=0.005)
    ap.add_argument("--w_max", type=float, default=20.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=8)
    a = ap.parse_args()
    if a.beta is None:
        a.beta = 0.5 if a.method == "awr" else 10.0
    assert not os.path.exists(a.out), a.out + " exists"
    os.makedirs(a.out)
    torch.set_num_threads(a.threads)
    torch.manual_seed(a.seed)
    dev = a.device
    t0 = time.time()
    ds = DS(a.ds)
    a.n_vocab = len(json.load(open(os.path.join(a.ds, "vocab.json"))))
    sp = ds.m["split"]
    tr, va = np.where(sp == 0)[0], np.where(sp == 1)[0]
    log(
        "loaded ds rows %d states %d train %d val %d (%.0f s)"
        % (len(sp), len(ds.Ec), len(tr), len(va), time.time() - t0)
    )
    meta = {
        "method": a.method,
        "ret": a.ret,
        "args": {k: v for k, v in vars(a).items()},
    }
    if a.method == "bc":
        w_tr, w_va = np.ones(len(tr), np.float32), np.ones(len(va), np.float32)
    elif a.method == "awr" and a.v_from:
        V = load_net(os.path.join(a.v_from, "value"), a.n_vocab, dev)
        w_tr, adv_tr = adv_weights(ds, a, dev, tr, V)
        w_va, _ = adv_weights(ds, a, dev, va, V)
    elif a.method == "iql" and a.qv_from:
        Qt = load_net(os.path.join(a.qv_from, "q"), a.n_vocab, dev)
        V = load_net(os.path.join(a.qv_from, "value"), a.n_vocab, dev)
        w_tr, adv_tr = adv_weights(ds, a, dev, tr, V, Qt)
        w_va, _ = adv_weights(ds, a, dev, va, V, Qt)
    elif a.method == "cql":
        Q, qh = train_cql(ds, a, dev, tr, va)
        meta["q_hist"] = qh
        meta["minutes"] = round((time.time() - t0) / 60, 1)
        save(Q, a.out, ds, meta, "model", policy=True)
        log("done", a.out, "%.1f min" % meta["minutes"])
        return
    elif a.method == "awr":
        V, vh = train_value(ds, a, dev, tr, va)
        meta["v_hist"] = vh
        save(
            V,
            a.out,
            ds,
            {"role": "V(s) state value, AWR baseline"},
            "value",
            policy=False,
        )
        w_tr, adv_tr = adv_weights(ds, a, dev, tr, V)
        w_va, _ = adv_weights(ds, a, dev, va, V)
    else:
        Qt, V, qh = train_iql(ds, a, dev, tr, va)
        meta["q_hist"] = qh
        save(
            Qt,
            a.out,
            ds,
            {"role": "Q(s,a) after-state value (target net)"},
            "q",
            policy=False,
        )
        save(
            V, a.out, ds, {"role": "V(s) expectile state value"}, "value", policy=False
        )
        w_tr, adv_tr = adv_weights(ds, a, dev, tr, V, Qt)
        w_va, _ = adv_weights(ds, a, dev, va, V, Qt)
    if a.method != "bc":
        meta["adv_train"] = {
            "mean": float(adv_tr.mean()),
            "std": float(adv_tr.std()),
            "q01": float(np.quantile(adv_tr, 0.01)),
            "q99": float(np.quantile(adv_tr, 0.99)),
        }
        meta["w_train"] = {
            "mean": float(w_tr.mean()),
            "max": float(w_tr.max()),
            "clipped_share": float((w_tr >= a.w_max).mean()),
            "ess_share": float(w_tr.sum() ** 2 / (w_tr**2).sum() / len(w_tr)),
        }
        log("adv", meta["adv_train"], "w", meta["w_train"])
    P, ph = train_policy(ds, a, dev, tr, va, w_tr, w_va)
    meta["p_hist"] = ph
    meta["n_params"] = sum(p.numel() for p in P.parameters())
    meta["minutes"] = round((time.time() - t0) / 60, 1)
    save(P, a.out, ds, meta, "model", policy=True)
    log("done", a.out, "%.1f min" % meta["minutes"])


if __name__ == "__main__":
    main()
