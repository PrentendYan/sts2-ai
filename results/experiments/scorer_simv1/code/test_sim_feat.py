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
