# -*- coding: utf-8 -*-
"""Unit checks of the M1 learner side on synthetic rows (CPU, small Net2): python -m sts2ai.test_search_aux"""

import argparse
import contextlib
import math

import numpy as np
import torch

from sts2ai import search_aux, search_train as ST
from sts2ai.model2 import Net2
from sts2ai.obs2 import G2, OBS_SPEC2


def fake_row(rng, n_act, target, gate=True):
    obs = {k: np.zeros(s, dt) for k, (s, dt) in OBS_SPEC2.items()}
    n_tok = int(rng.integers(3, 20))
    obs["tg"][:] = G2
    obs["tg"][:n_tok] = rng.integers(0, G2, n_tok)
    obs["ti"][:n_tok] = rng.integers(0, 50, n_tok)
    obs["tf"][:n_tok] = rng.normal(size=(n_tok, obs["tf"].shape[1])).astype(np.float32)
    obs["gl"][:] = rng.normal(size=obs["gl"].shape).astype(np.float32)
    obs["at"][:n_act] = rng.integers(1, 5, n_act)
    obs["am"][:n_act] = True
    obs["ch"] = np.int64(1)
    return {
        "obs": obs,
        "n_act": n_act,
        "argmax": 0,
        "target": target,
        "gate": gate,
        "backend": "roll",
        "gain": 0.1,
        "wall": 1.0,
    }


def args(**k):
    ap = argparse.ArgumentParser()
    search_aux.add_args(ap)
    a = ap.parse_args([])
    for key, v in k.items():
        setattr(a, key, v)
    return a


class Log:
    def write(self, s):
        pass

    def flush(self):
        pass


def main():
    torch.manual_seed(0)
    rng = np.random.default_rng(0)
    dev = torch.device("cpu")
    net = Net2(d=32, layers=1, heads=2, ff=64)
    amp = contextlib.nullcontext
    res = {}

    # 1. ramp from 0, resume keeps the start
    a = args(
        search_coef=0.2,
        search_ramp_steps=1000.0,
        search_min=4,
        search_batch=8,
        search_pmax=0.9,
    )
    sr = search_aux.SearchRun(a, None, 5000, dev, Log(), 0, amp)
    res["ramp"] = [round(sr.at(t).coef, 4) for t in (5000, 5500, 6000, 9000)]
    assert res["ramp"] == [0.0, 0.1, 0.2, 0.2], res["ramp"]
    sr2 = search_aux.SearchRun(a, {"search_start": 5000}, 5800, dev, Log(), 0, amp)
    assert abs(sr2.at(5800).coef - 0.16) < 1e-9
    assert sr.ckpt() == {"search_start": 5000}

    # 2. tiny buffer: no loss below search_min, gated rows only enter the buffer
    sr.add([{"stats": {"rows": 1}, "row": fake_row(rng, 5, 2)} for _ in range(3)])
    sr.add(
        [
            {"stats": {"rows": 1}, "row": fake_row(rng, 5, 0, gate=False)}
            for _ in range(5)
        ]
    )
    assert len(sr.buf) == 3
    net.train(True)
    sr.at(6000).minibatch(net)
    assert sr.pend == [], "loss applied below search_min"
    sr.add(
        [
            {"stats": {"rows": 1}, "row": fake_row(rng, int(rng.integers(2, 9)), 1)}
            for _ in range(13)
        ]
    )
    assert len(sr.buf) == 16

    # 3. loss equals the masked CE computed by hand; gradient only from rows with p_target < pmax
    net.zero_grad()
    sr.rng = np.random.default_rng(1)
    sr.minibatch(net)
    loss_logged = float(sr.pend[-1][0])
    sr.rng = np.random.default_rng(1)
    idx = sr.rng.choice(len(sr.buf), size=8, replace=False)
    x, tgt, Lb = sr._batch([sr.buf[i] for i in idx])
    with torch.no_grad():
        lg, _ = net(*x, Lb=Lb)
        lp = torch.log_softmax(lg.float(), 1).gather(1, tgt[:, None]).squeeze(1)
        manual = float(-(lp * (lp.exp() < 0.9).float()).sum() / 8)
    res["loss_logged"], res["loss_manual"] = round(loss_logged, 6), round(manual, 6)
    assert math.isfinite(loss_logged) and abs(loss_logged - manual) < 1e-5
    gn = sum(float(p.grad.abs().sum()) for p in net.parameters() if p.grad is not None)
    assert gn > 0
    # pmax tiny: every row already above it -> zero loss, zero gradient
    net.zero_grad()
    sr.a.search_pmax = 1e-9
    sr.minibatch(net)
    assert float(sr.pend[-1][0]) == 0.0
    assert (
        sum(float(p.grad.abs().sum()) for p in net.parameters() if p.grad is not None)
        == 0.0
    )
    sr.a.search_pmax = 0.9
    # coef 0 (ramp start): stats only, no backward
    net.zero_grad()
    sr.at(5000).minibatch(net)
    assert all(
        p.grad is None or float(p.grad.abs().sum()) == 0.0 for p in net.parameters()
    )

    # 4. optimisation raises p(target) on the buffer rows; drop_last pops the stats of a dropped step
    opt = torch.optim.Adam(net.parameters(), lr=3e-3)
    sr.a.search_batch = 16
    sr.at(10**9)

    def p_target():
        x, tgt, Lb = sr._batch(list(sr.buf))
        with torch.no_grad():
            lg, _ = net(*x, Lb=Lb)
        return float(torch.softmax(lg.float(), 1).gather(1, tgt[:, None]).mean())

    p0 = p_target()
    for _ in range(60):
        opt.zero_grad()
        sr.minibatch(net)
        opt.step()
    p1 = p_target()
    res["p_target_before_after"] = [round(p0, 3), round(p1, 3)]
    assert p1 > p0 + 0.2, res["p_target_before_after"]
    n0 = len(sr.pend)
    sr.drop_last()
    assert len(sr.pend) == n0 - 1
    row = sr.row(100, 20, 10, 2)
    res["log_row_keys"] = len(row)
    assert row["imit_batches"] == n0 - 1 and math.isfinite(row["imit_loss"])
    assert sr.pend == [] and sr.it_rows == []

    # 5. gate on paired samples, backend parsing
    sc = {
        0: {j: 1.0 for j in range(8)},
        1: {j: 1.0 + 0.1 for j in range(8)},
        2: {j: 1.0 + (0.5 if j % 2 else -0.4) for j in range(8)},
    }
    sc[1][3] = 1.05  # not constant: finite SE, clear gain
    t, g, tab = ST.gate_pick(sc, [0, 1, 2], 2.0)
    assert t == 1 and g > 0, (t, g, tab)
    t, g, _ = ST.gate_pick({0: sc[0], 2: sc[2]}, [0, 2], 2.0)
    assert t == 0, "noisy candidate must not pass the gate"
    t, g, _ = ST.gate_pick({0: {0: 1.0}, 1: {0: 2.0}}, [0, 1], 2.0)
    assert t == 0, "one paired sample never passes"
    assert ST.parse_backend("roll")["Boss"] == "roll"
    assert ST.parse_backend("Boss:csd,Elite:roll") == {"Boss": "csd", "Elite": "roll"}
    print("OK", res)


if __name__ == "__main__":
    main()
