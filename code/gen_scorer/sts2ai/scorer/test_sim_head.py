# -*- coding: utf-8 -*-
"""Unit checks of the scorer head option of sts2ai.scorer.sim_infer (stub model, no files):
python -m sts2ai.scorer.test_sim_head (no pytest needed) or pytest."""

import numpy as np
import torch

import sts2ai.scorer.sim_infer as SI

# 3 candidates; candidate 1 has two after-states (shop remove style: the best one counts)
OWNER = [0, 1, 1, 2]
LOGITS = torch.tensor(
    [
        [0.5, 0.2, -0.3, -2.0, 0.4],
        [2.0, 1.5, 1.0, -3.0, 0.5],  # high mean, low win
        [-1.0, -1.0, -1.0, 1.5, 0.3],  # low mean, high win
        [0.0, 0.0, 0.0, 0.0, 0.2],
    ]
)
P = torch.sigmoid(LOGITS[:, :4]).numpy()
MEAN = P.mean(1)
WIN = P[:, 3]


class _Fz:
    def after(self, row, ci):
        return [i for i, o in enumerate(OWNER) if o == ci]

    def cats(self, row):
        return None


def _pack(states, cats):
    n = len(states)
    return np.zeros((n, 1)), np.zeros((n, 1), np.float32), np.zeros((n, 1))


def _scorer(head):
    SI.pack = _pack
    s = SI.ScorerSim.__new__(SI.ScorerSim)
    s.head, s.dev, s.fz = head, "cpu", _Fz()
    s.m = lambda E, S, C: LOGITS
    s.profile, s.budget_ms = "VeryHigh", 30000
    s.unknown_tokens = lambda row: []
    return s


def _run(head, act):
    return _scorer(head).score_row({"c": [0, 1, 2], "act": act})


def _expect(vals):
    best = {0: 0, 1: 1 if vals[1] >= vals[2] else 2, 2: 3}
    return [round(float(vals[best[c]]), 5) for c in range(3)], best


def test_head_used():
    for act in (1, 2, 3, 4, None):
        assert SI.head_used("mean", act) == "mean"
        assert SI.head_used("win_all", act) == "win"
    assert [SI.head_used("win_act3", a) for a in (1, 2, 3, 4, None)] == [
        "mean",
        "mean",
        "win",
        "win",
        "mean",
    ]
    try:
        SI.head_used("act", 3)
        raise AssertionError("unknown head accepted")
    except ValueError:
        pass


def test_mean_default_matches_old_formula():
    old = SI.score_from_out(
        LOGITS
    ).numpy()  # the scorer value before the option existed
    for act in (1, 2, 3):
        out = _run("mean", act)
        exp, best = _expect(MEAN)
        assert best[1] == 1
        assert (
            [o["score"] for o in out]
            == exp
            == [round(float(old[best[c]]), 5) for c in range(3)]
        )
        assert out[1]["win"] == round(float(P[1, 3]), 4)


def test_win_all():
    for act in (1, 2, 3):
        out = _run("win_all", act)
        exp, best = _expect(WIN)
        assert best[1] == 2
        assert [o["score"] for o in out] == exp
        assert out[1]["win"] == round(float(P[2, 3]), 4)


def test_win_act3():
    for act in (1, 2):
        assert [o["score"] for o in _run("win_act3", act)] == _expect(MEAN)[0]
    for act in (3, 4):
        assert [o["score"] for o in _run("win_act3", act)] == _expect(WIN)[0]


def test_score_reports_head():
    SI.row_of = lambda rec, m, d, ptk: {"c": [0, 1, 2], "act": rec["visible"]["act"]}
    for head, act, used in (
        ("mean", 3, "mean"),
        ("win_act3", 2, "mean"),
        ("win_act3", 3, "win"),
        ("win_all", 1, "win"),
    ):
        rec = {
            "visible": {"act": act},
            "candidates": [{"k": i, "action": {}} for i in range(3)],
        }
        assert _scorer(head).score(rec)["head"] == used


if __name__ == "__main__":
    tests = [f for k, f in sorted(globals().items()) if k.startswith("test_")]
    for f in tests:
        f()
    print("%d passed" % len(tests))
