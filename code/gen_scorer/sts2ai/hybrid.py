# -*- coding: utf-8 -*-
"""Hybrid decision rule (route (c)): the policy decides, the scorer may override inside a confident set.

C = {candidates whose policy probability >= p_min} plus the policy pick a_p. a_s = the highest-scoring candidate
in C. If a_s != a_p and score(a_s) - score(a_p) >= tau the scorer's a_s is chosen, else a_p.
Rest sites (option and Smith card selection) never reach this rule (gen_decisions keeps them with the policy).
"""

HYB_NEVER_KINDS = ("rest",)


def hyb_kind_ok(kind, draft_kinds):
    """True if the hybrid rule runs at this kind: listed in draft_kinds (None = all) and not a rest site."""
    return kind not in HYB_NEVER_KINDS and (draft_kinds is None or kind in draft_kinds)


def hybrid_pick(probs, scores, a_p, p_min, tau):
    """probs, scores: per-candidate lists (same order, same length); a_p: policy pick index.

    Returns dict(choice, a_p, a_s, override, diff, p_as, n_c): diff = score(a_s) - score(a_p) (rounded),
    p_as = policy probability of a_s, n_c = size of C. a_s starts at a_p and only a strictly higher score replaces
    it (ties keep a_p, then the lowest index), so with tau 0 a score tie with a_p never overrides.
    """
    n = len(scores)
    if len(probs) != n or not 0 <= a_p < n:
        raise ValueError(
            "hybrid_pick: %d probs, %d scores, a_p %d" % (len(probs), n, a_p)
        )
    cset = [j for j in range(n) if probs[j] >= p_min or j == a_p]
    a_s = a_p
    for j in cset:
        if scores[j] > scores[a_s]:
            a_s = j
    diff = scores[a_s] - scores[a_p]
    override = a_s != a_p and diff >= tau
    return {
        "choice": a_s if override else a_p,
        "a_p": int(a_p),
        "a_s": int(a_s),
        "override": bool(override),
        "diff": round(float(diff), 6),
        "p_as": round(float(probs[a_s]), 5),
        "n_c": len(cset),
    }
