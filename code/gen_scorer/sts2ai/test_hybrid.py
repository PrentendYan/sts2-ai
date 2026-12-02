# -*- coding: utf-8 -*-
"""Unit checks of sts2ai.hybrid (no engine, no torch): python -m sts2ai.test_hybrid (or pytest)."""

from sts2ai.hybrid import hyb_kind_ok, hybrid_pick


def test_override_inside_c():
    r = hybrid_pick([0.6, 0.3, 0.1], [0.20, 0.30, 0.25], 0, 0.10, 0.0)
    assert r["a_s"] == 1 and r["override"] and r["choice"] == 1
    assert abs(r["diff"] - 0.10) < 1e-9 and r["p_as"] == 0.3 and r["n_c"] == 3


def test_pmin_excludes_low_prob():
    # candidate 2 has the best score but policy probability 0.05 < p_min: not in C
    r = hybrid_pick([0.7, 0.25, 0.05], [0.20, 0.22, 0.90], 0, 0.10, 0.0)
    assert r["a_s"] == 1 and r["choice"] == 1 and r["n_c"] == 2
    r = hybrid_pick([0.7, 0.25, 0.05], [0.20, 0.10, 0.90], 0, 0.10, 0.0)
    assert r["a_s"] == 0 and not r["override"] and r["choice"] == 0


def test_pmin_boundary_inclusive():
    r = hybrid_pick([0.9, 0.10], [0.1, 0.2], 0, 0.10, 0.0)
    assert r["override"] and r["choice"] == 1


def test_tau():
    probs = [0.5, 0.5]
    assert not hybrid_pick(probs, [0.300, 0.305], 0, 0.10, 0.01)["override"]
    r = hybrid_pick(probs, [0.300, 0.310], 0, 0.10, 0.01)
    assert r["override"] and r["choice"] == 1
    r = hybrid_pick(probs, [0.300, 0.3101], 0, 0.10, 0.01)
    assert r["override"]


def test_tie_keeps_policy():
    r = hybrid_pick([0.5, 0.5], [0.3, 0.3], 1, 0.10, 0.0)
    assert r["a_s"] == 1 and not r["override"] and r["choice"] == 1 and r["diff"] == 0.0


def test_ap_always_in_c():
    # the policy pick itself is below p_min (flat distribution): it stays in C and wins when best
    probs = [0.06] * 10 + [0.4]
    scores = [0.1] * 11
    scores[3] = 0.5
    r = hybrid_pick(probs, scores, 3, 0.10, 0.0)
    assert r["n_c"] == 2 and r["a_s"] == 3 and not r["override"] and r["choice"] == 3
    # every other candidate below p_min: C = {a_p}, never overrides
    r = hybrid_pick([0.05, 0.05, 0.05], [0.9, 0.1, 0.8], 1, 0.10, 0.0)
    assert r["n_c"] == 1 and r["a_s"] == 1 and not r["override"]


def test_choice_is_ap_or_as():
    import random

    rng = random.Random(7)
    for _ in range(2000):
        n = rng.randint(1, 8)
        w = [rng.random() for _ in range(n)]
        probs = [x / sum(w) for x in w]
        scores = [rng.random() for _ in range(n)]
        a_p = max(range(n), key=lambda j: probs[j])
        pmin, tau = rng.choice([0.0, 0.1, 0.3]), rng.choice([0.0, 0.01, 0.05])
        r = hybrid_pick(probs, scores, a_p, pmin, tau)
        assert r["choice"] in (r["a_p"], r["a_s"])
        if r["override"]:
            assert probs[r["a_s"]] >= pmin and scores[r["a_s"]] - scores[a_p] >= tau and r["a_s"] != a_p
        else:
            assert r["choice"] == a_p
        best = max(scores[j] for j in range(n) if probs[j] >= pmin or j == a_p)
        assert scores[r["a_s"]] == best


def test_bad_input():
    for args in (([0.5], [0.1, 0.2], 0), ([0.5, 0.5], [0.1, 0.2], 2)):
        try:
            hybrid_pick(*args, 0.1, 0.0)
        except ValueError:
            continue
        raise AssertionError("no ValueError for %r" % (args,))


def test_rest_never_hybrid():
    k6 = {"card_reward", "shop", "relic", "remove", "event", "map"}
    assert not hyb_kind_ok("rest", None)
    assert not hyb_kind_ok("rest", k6 | {"rest"})
    for k in k6:
        assert hyb_kind_ok(k, k6) and hyb_kind_ok(k, None)
    kc = {"card_reward", "shop", "relic"}
    for k in ("event", "map", "remove", "rest"):
        assert not hyb_kind_ok(k, kc)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
