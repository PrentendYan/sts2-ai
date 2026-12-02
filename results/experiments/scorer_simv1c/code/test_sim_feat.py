# -*- coding: utf-8 -*-
"""python -m pytest sts2ai/scorer/test_sim_feat.py"""

from sts2ai.scorer.sim_feat import Featurizer, Vocab, tokens_of_row
import collections


def _row(kind, cands, ci=0, **kw):
    r = {
        "r": "x",
        "ch": "Ironclad",
        "a": 10,
        "act": 1,
        "fl": 3,
        "pl": 3,
        "k": kind,
        "src": "",
        "ed": "",
        "hp": 50,
        "mhp": 80,
        "g": 200,
        "boss": "B",
        "deck": [["CARD.STRIKE", 0, "Attack", 1], ["CARD.DEFEND", 0, "Skill", 1]],
        "rel": ["Burning Blood"],
        "pot": [],
        "c": cands,
        "ci": ci,
        "ptk": None,
    }
    r.update(kw)
    return r


def _fz(rows):
    cnt = collections.Counter()
    for r in rows:
        cnt.update(tokens_of_row(r, {"Prolong": "CARD.PROLONG"}))
    return Featurizer(Vocab.build(cnt, 1), {"Prolong": "CARD.PROLONG"})


def test_card_added_and_skip_marker():
    r = _row(
        "card_reward",
        [
            {"a": "select_card_reward", "card": ["CARD.BASH", 1, "Attack", 2]},
            {"a": "skip_card_reward"},
        ],
    )
    fz = _fz([r])
    ((els, sc),) = fz.after(r, 0)
    assert (
        els[0][2] == 3 and sc[9] * 15 == 2
    )  # added + upgraded flag; 2 attacks in the after deck
    ((els2, sc2),) = fz.after(r, 1)
    assert els2[0][1] == 4 and sc2[9] * 15 == 1


def test_shop_price_and_name_mapping():
    r = _row(
        "shop",
        [
            {"a": "buy_card", "card": ["NAME:Prolong", 0, "Skill", 0], "p": 80},
            {"a": "leave_room"},
        ],
    )
    fz = _fz([r])
    ((els, sc),) = fz.after(r, 0)
    assert fz.v.itos[els[0][0]] == "C:CARD.PROLONG"
    assert abs(sc[7] * 300 - 120) < 1e-6


def test_remove_service_expands_and_removal_row():
    r = _row("shop", [{"a": "remove_card", "p": 75}])
    fz = _fz([r])
    assert len(fz.after(r, 0)) == 2
    assert len(fz.after(r, 0, removal=[["CARD.STRIKE", 0, "Attack", 1]])) == 1
    rm = _row(
        "remove", [{"a": "select_cards", "cards": [["CARD.STRIKE", 0, "Attack", 1]]}]
    )
    ((els, sc),) = _fz([rm]).after(rm, 0)
    assert sc[8] * 30 == 1 and els[0][2] == 4


def test_ancient_option_maps_to_relic():
    r = _row(
        "relic",
        [{"a": "choose_option", "tk": "NEOW.x.ARCANE_SCROLL", "ti": "Arcane Scroll"}],
        rel=["Burning Blood", "Arcane Scroll"],
    )
    fz = _fz([r])
    ((els, sc),) = fz.after(r, 0)
    assert fz.v.itos[els[0][0]] == "R:Arcane Scroll"


def test_v1c_cross_features():
    from sts2ai.scorer.sim_feat import N_CROSS, N_SCAL

    r = _row(
        "card_reward",
        [
            {"a": "select_card_reward", "card": ["CARD.BASH", 0, "Attack", 2]},
            {"a": "skip_card_reward"},
        ],
        deck=[
            ["CARD.STRIKE_IRONCLAD", 0, "Attack", 1],
            ["CARD.DEFEND_IRONCLAD", 0, "Skill", 1],
            ["CARD.BASH", 0, "Attack", 2],
        ],
        prof="VeryHigh",
    )
    cnt = collections.Counter(tokens_of_row(r, {}))
    fz = Featurizer(Vocab.build(cnt, 1), {}, cross=True)
    ((els, sc),) = fz.after(r, 0)
    x = sc[N_SCAL:]
    assert len(sc) == N_SCAL + N_CROSS
    assert abs(x[0] - 3 / 4) < 1e-9 and abs(x[1] - 1 / 4) < 1e-9  # after-deck attack / skill share
    assert abs(x[3] - 2 / 4) < 1e-9 and x[4] == 1 / 5 and x[5] == 1 / 5  # basics
    assert x[6:10] == [1.0, 0.0, 0.0, 0.0] and x[10:14] == [0.0] * 4  # added Attack, nothing removed
    assert abs(x[14] - 2 / 15) < 1e-9 and abs(x[15] - 2 / 3) < 1e-9 and abs(x[16] - 1 / 3) < 1e-9
    assert abs(x[18] - 2 / 3) < 1e-9 and x[19] == 1 / 3 and x[21:27] == [0.0] * 6  # attack x deck shares
    assert abs(x[27] - 2 / 3) < 1e-9 and x[28] == 0.0 and x[29] == 1.0
    ((_, sk),) = fz.after(r, 1)
    assert sk[N_SCAL + 28] == 1.0 and sk[N_SCAL + 6 : N_SCAL + 10] == [0.0] * 4
    assert Featurizer(fz.v, {}).after(r, 0)[0][1] == sc[:N_SCAL]  # v1b scalars unchanged


def test_v1c_remove_cross_and_model_shapes():
    import numpy as np
    import torch

    from sts2ai.scorer.sim_feat import N_CROSS, N_SCAL, pack
    from sts2ai.scorer.sim_model import SimValue

    rm = _row(
        "remove",
        [{"a": "select_cards", "cards": [["CARD.STRIKE_IRONCLAD", 0, "Attack", 1]]}],
        deck=[["CARD.STRIKE_IRONCLAD", 0, "Attack", 1], ["CARD.DEFEND_IRONCLAD", 0, "Skill", 1]],
    )
    cnt = collections.Counter(tokens_of_row(rm, {}))
    fz = Featurizer(Vocab.build(cnt, 1), {}, cross=True)
    ((els, sc),) = fz.after(rm, 0)
    x = sc[N_SCAL:]
    assert x[10:14] == [1.0, 0.0, 0.0, 0.0] and x[17] == 1.0 and abs(x[29] - 1 / 3) < 1e-9
    E, S, C = pack([(els, sc)], [fz.cats(rm)])
    Et, St = torch.from_numpy(E.astype(np.int64)), torch.from_numpy(S)
    Ct = torch.from_numpy(C.astype(np.int64))
    m = SimValue(len(fz.v.itos), n_cross=N_CROSS)
    m.train(False)
    assert m(Et, St, Ct).shape == (1, 5)
    d = m._emb_dots(Et)
    assert d.shape == (1, 4) and float(d[0, 0]) == 0.0 and float(d[0, 2]) != 0.0  # removed only
    mb = SimValue(len(fz.v.itos))
    mb.train(False)
    assert mb(Et, St[:, :N_SCAL], Ct).shape == (1, 5) and "n_cross" not in mb.cfg
