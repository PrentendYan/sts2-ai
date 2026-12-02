# -*- coding: utf-8 -*-
"""Unit checks of sts2ai.decision_log (no engine, no torch): python -m sts2ai.test_decision_log (or pytest)."""

import json
import random

from sts2ai import decision_log as DL
from sts2ai.actions import legal_actions


def _player(**k):
    p = {
        "name": "Ironclad",
        "hp": 50,
        "max_hp": 80,
        "block": 0,
        "gold": 120,
        "deck_size": 2,
        "potion_slots": 3,
        "deck": [
            {
                "id": "CARD.STRIKE_R",
                "name": "Strike",
                "upgraded": False,
                "cost": 1,
                "type": "Attack",
                "description": "Deal 6",
                "stats": {"damage": 6},
            },
            {
                "id": "CARD.BASH",
                "name": "Bash",
                "upgraded": True,
                "cost": 2,
                "type": "Attack",
            },
        ],
        "relics": [{"name": "Burning Blood", "description": "x", "counter": None}],
        "potions": [{"index": 0, "name": "Fire Potion", "target_type": "AnyEnemy"}],
    }
    p.update(k)
    return p


CTX = {
    "act": 1,
    "act_name": "Overgrowth",
    "floor": 6,
    "room_type": "Merchant",
    "boss": {"id": "B", "name": "Boss"},
}


def shop_state(priv=True):
    s = {
        "type": "decision",
        "decision": "shop",
        "context": dict(CTX),
        "player": _player(),
        "cards": [
            {
                "index": 0,
                "name": "Anger",
                "card_cost": 0,
                "cost": 50,
                "is_stocked": True,
                "on_sale": False,
                "rarity": "Common",
                "type": "Attack",
            },
            {
                "index": 1,
                "name": "Offering",
                "card_cost": 0,
                "cost": 300,
                "is_stocked": True,
            },
        ],
        "relics": [{"index": 0, "name": "Anchor", "cost": 100, "is_stocked": True}],
        "potions": [
            {"index": 0, "name": "Block Potion", "cost": 200, "is_stocked": True}
        ],
        "card_removal_cost": 75,
        "card_removal_available": True,
    }
    if priv:
        s["privileged"] = {"draw_order": ["x"], "next_rooms": ["Elite"]}
        s["player"]["privileged"] = {"rng": 7}
    return s


def test_hidden_found_and_not_in_view():
    s = shop_state()
    assert DL.find_hidden(s) == ["/player/privileged", "/privileged"]
    v = DL.visible_view(s)
    txt = json.dumps(v)
    assert "privileged" not in txt and "draw_order" not in txt and "Elite" not in txt
    assert "description" not in txt and "stats" not in txt  # whitelist only
    assert (
        v["hp"] == 50
        and v["gold"] == 120
        and v["floor"] == 6
        and v["boss"]["name"] == "Boss"
    )
    assert v["deck"][1] == {
        "id": "CARD.BASH",
        "name": "Bash",
        "upgraded": True,
        "cost": 2,
        "type": "Attack",
    }
    assert v["potions"] == ["Fire Potion"] and v["relics"] == [
        {"name": "Burning Blood"}
    ]


def test_shop_candidates_and_record_format():
    s = shop_state()
    acts = legal_actions(s, random.Random(0))
    cands = DL.candidates(s, acts)
    kinds = [(c["action"], c["opt"]) for c in cands]
    assert kinds == [
        ("buy_card", "card"),
        ("buy_relic", "relic"),
        ("remove_card", "card_removal"),
        ("leave_room", "leave"),
    ]
    assert (
        cands[0]["price"] == 50
        and cands[0]["card_cost"] == 0
        and "cost" not in cands[0]
    )
    assert cands[1]["price"] == 100 and cands[2]["price"] == 75
    lg = DL.RunLogger("r1", "dlog_00001", "Ironclad", 0)
    lg.on_state(s)
    probs = [0.1, 0.2, 0.3, 0.4]
    r = lg.decision(s, "shop", "shop", acts, probs, 3, 2, True, 17)
    for k in (
        "run_id",
        "seed",
        "char",
        "asc",
        "act",
        "floor",
        "kind",
        "visible",
        "candidates",
        "probs",
        "chosen",
        "policy_pick",
        "explore",
        "screen",
        "screen_step",
        "step",
        "path",
    ):
        assert k in r, k
    assert r["chosen"] == 3 and r["policy_pick"] == 2 and r["explore"] is True
    assert len(r["probs"]) == len(r["candidates"])
    assert "privileged" not in json.dumps(r)
    json.dumps(r)  # serialisable
    # second purchase in the same shop: same screen, next step; after a map state: new screen
    r2 = lg.decision(s, "shop", "shop", acts, probs, 0, 0, False, 18)
    assert (r2["screen"], r2["screen_step"]) == (0, 1)
    sel = {
        "decision": "card_select",
        "context": dict(CTX),
        "player": _player(),
        "min_select": 1,
        "max_select": 1,
        "cards": [{"index": 0, "name": "Strike"}, {"index": 1, "name": "Bash"}],
    }
    k, src = DL.classify(sel, {"dec": "shop", "action": "remove_card", "kind": "shop"})
    assert (k, src) == ("remove", "shop")
    r3 = lg.decision(
        sel, k, src, legal_actions(sel, random.Random(0)), [0.5, 0.5], 1, 1, False, 19
    )
    assert (r3["screen"], r3["screen_step"]) == (
        0,
        2,
    )  # removal belongs to the shop screen
    lg.on_state({"decision": "map_select", "context": dict(CTX, floor=7)})
    r4 = lg.decision(
        dict(s, context=dict(CTX, floor=7)),
        "shop",
        "shop",
        acts,
        probs,
        0,
        0,
        False,
        20,
    )
    assert (r4["screen"], r4["screen_step"]) == (1, 0)
    assert lg.counts["shop"] == 3 and lg.counts["remove"] == 1
    assert [p[:2] for p in r4["path"]] == [[1, 6], [1, 7]]


def test_classify():
    ev = {
        "decision": "event_choice",
        "context": dict(CTX, room_type="Event"),
        "options": [{"index": 0, "text_key": "BIG_FISH.pages.INITIAL.options.BANANA"}],
    }
    assert DL.classify(ev, None) == ("event", "event")
    anc = {
        "decision": "event_choice",
        "context": dict(CTX, floor=1),
        "options": [{"index": 0, "text_key": "NEOW.pages.INITIAL.options.LOST_COFFER"}],
    }
    assert DL.classify(anc, None) == ("relic", "ancient")
    assert DL.classify({"decision": "card_reward", "cards": []}, None) == (
        "card_reward",
        "reward",
    )
    assert DL.classify({"decision": "card_reward", "from_event": True}, None) == (
        "card_reward",
        "event",
    )
    sel = {"decision": "card_select"}
    assert DL.classify(sel, {"dec": "combat_play", "action": "play_card"}) == (
        None,
        None,
    )
    assert DL.classify(sel, {"dec": "rest_site", "action": "choose_option"}) == (
        None,
        None,
    )
    assert DL.classify(
        sel,
        {
            "dec": "event_choice",
            "action": "choose_option",
            "kind": "event",
            "text_key": "X.pages.INITIAL.options.REMOVE_CARD",
        },
    ) == ("remove", "event")
    assert DL.classify(
        sel,
        {
            "dec": "event_choice",
            "action": "choose_option",
            "kind": "event",
            "text_key": "X.pages.INITIAL.options.UPGRADE",
        },
    ) == ("event", "event_card_select")
    assert DL.classify({"decision": "combat_play"}, None) == (None, None)
    assert DL.classify({"decision": "map_select"}, None) == (None, None)


def test_event_removal_relabel():
    lg = DL.RunLogger("r3", "s", "Ironclad", 0)
    sel = {"decision": "card_select", "context": dict(CTX, room_type="Event"), "player": _player(), "min_select": 1,
           "max_select": 1, "cards": [{"index": 0, "name": "Strike"}, {"index": 1, "name": "Bash"}]}
    acts = legal_actions(sel, random.Random(0))
    r = lg.decision(sel, "event", "event_card_select", acts, [0.5, 0.5], 0, 0, False, 5)
    lg.after(r, {"player": _player(deck_size=1)})
    assert (r["kind"], r["source"], r["deck_delta"]) == ("remove", "event_deck_shrink", -1)
    assert lg.counts["remove"] == 1 and lg.counts["event"] == 0
    r = lg.decision(sel, "event", "event_card_select", acts, [0.5, 0.5], 0, 0, False, 6)
    lg.after(r, {"player": _player(deck_size=2)})  # upgrade / transform: unchanged size
    assert (r["kind"], r["deck_delta"]) == ("event", 0)


def test_explore_probability():
    rng = random.Random(123)
    n, hits, picks = 20000, 0, [0, 0, 0, 0]
    for _ in range(n):
        e = DL.explore_pick(rng, 4, 0.3)
        if e is not None:
            hits += 1
            picks[e] += 1
    assert abs(hits / n - 0.3) < 0.015, hits / n
    for c in picks:  # uniform among options
        assert abs(c / hits - 0.25) < 0.02, picks
    assert all(
        DL.explore_pick(rng, 1, 1.0) is None for _ in range(100)
    )  # single option: never explored
    assert all(DL.explore_pick(rng, 5, 0.0) is None for _ in range(100))


def test_run_record():
    lg = DL.RunLogger("r2", "s", "Silent", 0)
    lg.on_state({"decision": "combat_play", "context": CTX, "privileged": {"draw": []}})
    rr = DL.run_record(
        lg,
        {"status": "ok", "victory": False},
        {
            "end_kind": "death_combat",
            "end_act": 1,
            "end_floor": 6,
            "end_room": "monster",
        },
        12.3,
        400,
        {"player": {"hp": 0}},
    )
    assert (
        rr["abnormal"] is False
        and rr["end_kind"] == "death_combat"
        and rr["hidden_keys_seen"] == ["/privileged"]
    )
    rr = DL.run_record(lg, {"status": "crash:timeout"}, {}, 5.0, 10, None)
    assert (
        rr["abnormal"] is True
        and rr["end_kind"] == "abnormal"
        and rr["victory"] is False
    )


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
