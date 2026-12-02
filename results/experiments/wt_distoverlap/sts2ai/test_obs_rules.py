# -*- coding: utf-8 -*-
"""Unit tests of obs_rules on hand-built combat states. Run: python -m sts2ai.test_obs_rules"""

import numpy as np

from sts2ai.obs_rules import X_COST, encode_rules


def card(i, cid, cost, typ="Attack", tt="AnyEnemy", dbt=None, can=True, **stats):
    c = {
        "index": i,
        "id": "CARD." + cid,
        "name": cid,
        "cost": cost,
        "type": typ,
        "target_type": tt,
        "can_play": can,
        "stats": stats or None,
    }
    if dbt is not None:
        c["damage_by_target"] = [
            dict({"target_index": t}, **(d if isinstance(d, dict) else {"damage": d}))
            for t, d in enumerate(dbt)
        ]
    return c


def enemy(i, hp, block=0, atk=0, hits=1, vuln=0):
    it = [{"type": "Attack", "damage": atk}] if atk else [{"type": "Buff"}]
    if atk and hits > 1:
        it = [
            {"type": "Attack", "damage": atk, "hits": hits, "total_damage": atk * hits}
        ]
    pw = [{"name": "Vulnerable", "amount": vuln}] if vuln else None
    return {
        "index": i,
        "name": "E%d" % i,
        "hp": hp,
        "max_hp": hp,
        "block": block,
        "intents": it,
        "powers": pw,
    }


def state(hand, enemies, energy=3, block=0):
    return {
        "decision": "combat_play",
        "energy": energy,
        "hand": hand,
        "enemies": enemies,
        "player": {"hp": 50, "max_hp": 80, "block": block},
    }


def acts_for(st):
    out = []
    alive = [e["index"] for e in st["enemies"] if e["hp"] > 0]
    for c in st["hand"]:
        if not c["can_play"] or c["cost"] > st["energy"]:
            continue
        if c["target_type"] == "AnyEnemy":
            out += [
                {
                    "action": "play_card",
                    "args": {"card_index": c["index"], "target_index": t},
                }
                for t in alive
            ]
        else:
            out.append({"action": "play_card", "args": {"card_index": c["index"]}})
    return out + [{"action": "end_turn"}]


def run(st):
    acts = acts_for(st)
    ref, k = {}, 0
    for c in st["hand"]:
        ref[("hand", c["index"])] = k
        k += 1
    for e in st["enemies"]:
        ref[("enemy", e["index"])] = k
        k += 1
    o = encode_rules(st, acts, ref, 32, 16)
    return o, acts, ref


def act_row(o, acts, card_index, target=None, end=False):
    for j, a in enumerate(acts):
        if end and a["action"] == "end_turn":
            return o["ra"][j]
        args = a.get("args") or {}
        if args.get("card_index") == card_index and args.get("target_index") == target:
            return o["ra"][j]
    raise KeyError(card_index)


def close(a, b):
    return abs(float(a) - float(b)) < 1e-6


def test_lethal_needs_vuln_first():
    # hp 16: Bash 8 + Strike 6 = 14 (no kill); Bash first then Strike floor(6 * 1.5) = 9 -> 17 (kill)
    st = state(
        [
            card(0, "BASH", 2, dbt=[8], damage=8, vulnerablepower=2),
            card(1, "STRIKE_IRONCLAD", 1, dbt=[6], damage=6),
            card(2, "DEFEND_IRONCLAD", 1, "Skill", "Self", block=5),
        ],
        [enemy(0, 16, atk=10)],
    )
    o, acts, ref = run(st)
    e = o["re"][ref[("enemy", 0)]]
    assert close(e[0], 0.16) and close(e[1], 0.14) and close(e[2], 0.17)
    assert e[3] == 0.0 and e[4] == 1.0
    assert close(o["rg"][4], 1 / 3) and o["rg"][7] == 1.0
    bash, strike = act_row(o, acts, 0, 0), act_row(o, acts, 1, 0)
    defend, end = act_row(o, acts, 2), act_row(o, acts, None, end=True)
    assert close(bash[4], 1 / 3) and close(bash[5], 0.0), (
        bash
    )  # Bash first keeps the kill
    assert close(strike[5], -1 / 3), (
        strike
    )  # Strike first loses it (Bash alone 8 < 10 left)
    assert close(defend[5], -1 / 3), defend  # Defend loses it (2 energy: Bash 8 < 16)
    assert close(end[5], -1 / 3)
    assert close(bash[6], 2 / 3) and bash[3] == 1.0
    assert close(o["re"][ref[("hand", 0)]][8], 2 / 3)


def test_lethal_without_vuln():
    st = state(
        [
            card(0, "STRIKE_IRONCLAD", 1, dbt=[6], damage=6),
            card(1, "STRIKE_IRONCLAD", 1, dbt=[6], damage=6),
        ],
        [enemy(0, 10, block=2, atk=5)],
    )
    o, acts, ref = run(st)
    e = o["re"][ref[("enemy", 0)]]
    assert e[3] == 1.0 and e[4] == 1.0 and close(e[0], 0.12)
    s0 = act_row(o, acts, 0, 0)
    assert s0[1] == 0.0 and close(s0[2], 6 / 50) and close(s0[5], 0.0)


def test_already_vulnerable_no_double_boost():
    # target already Vulnerable: dbt (9) includes the boost; Bash must not boost again
    st = state(
        [
            card(0, "BASH", 2, dbt=[12], damage=8, vulnerablepower=2),
            card(1, "STRIKE_IRONCLAD", 1, dbt=[9], damage=6),
        ],
        [enemy(0, 22, vuln=1)],
    )
    o, acts, ref = run(st)
    e = o["re"][ref[("enemy", 0)]]
    assert close(e[1], 0.21) and close(e[2], 0.21) and e[4] == 0.0 and e[6] == 1.0
    assert act_row(o, acts, 0, 0)[6] == 0.0


def test_multi_enemy_and_aoe():
    st = state(
        [
            card(0, "STRIKE_IRONCLAD", 1, dbt=[6, 6], damage=6),
            card(
                1,
                "THUNDERCLAP",
                1,
                tt="AllEnemies",
                dbt=[4, 4],
                damage=4,
                vulnerablepower=1,
            ),
        ],
        [enemy(0, 6, atk=7), enemy(1, 30, atk=8)],
        energy=2,
    )
    o, acts, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and o["re"][ref[("enemy", 1)]][4] == 0.0
    assert close(o["rg"][4], 1 / 3) and close(o["rg"][5], 0.5) and o["rg"][7] == 0.0
    assert close(o["rg"][6], 7 / 30)
    # Thunderclap first (4 to both, Vulnerable) then Strike floor(9) on enemy 1: 13 < 30; enemy 0 dies to 4 + 9
    tc = act_row(o, acts, 1)
    assert close(tc[0], 4 / 30) and close(tc[4], 1 / 3) and close(tc[6], 1 / 3)
    s1 = act_row(
        o, acts, 0, 1
    )  # Strike on the big one: enemy 0 then needs Thunderclap 4 < 6
    assert close(s1[5], -1 / 3)
    # Thunderclap gives a Vulnerable-first route to enemy 1: 4 + floor(6 * 1.5) = 13
    assert close(o["re"][ref[("enemy", 1)]][2], 0.13)


def test_multi_hit():
    st = state(
        [
            card(0, "TWIN_STRIKE", 1, dbt=[5], damage=5, hitcount=2),
            card(1, "DISMANTLE", 1, dbt=[8], damage=8, hitcount=2),
            card(2, "BASH", 2, dbt=[8], damage=8, vulnerablepower=2),
        ],
        [enemy(0, 10)],
    )
    o, acts, ref = run(st)
    tw = act_row(o, acts, 0, 0)
    assert close(tw[0], 10 / 30) and tw[1] == 1.0
    dm = act_row(o, acts, 1, 0)
    assert close(dm[0], 8 / 30) and dm[1] == 0.0  # one hit on a non-Vulnerable target
    # vuln first (Bash 8) + Dismantle on the now-Vulnerable target: 2 hits x 12 -> 32 within 3 energy
    assert close(o["re"][ref[("enemy", 0)]][2], 0.32)
    st2 = state(
        [
            card(
                0,
                "DISMANTLE",
                1,
                dbt=[{"damage": 12, "repeat": 2, "total_damage": 24}],
                damage=8,
                hitcount=2,
            )
        ],
        [enemy(0, 30, vuln=2)],
    )
    o2, acts2, _ = run(st2)
    assert close(act_row(o2, acts2, 0, 0)[0], 24 / 30)


def test_block_needed():
    st = state(
        [
            card(0, "DEFEND_IRONCLAD", 1, "Skill", "Self", block=5),
            card(1, "DEFEND_IRONCLAD", 1, "Skill", "Self", block=5),
            card(2, "SHRUG", 1, "Skill", "Self", block=8, cards=1),
        ],
        [enemy(0, 40, atk=6, hits=2)],
        block=2,
    )
    o, acts, ref = run(st)
    rg = o["rg"]
    assert close(rg[0], 10 / 30)  # 12 incoming - 2 block
    assert (
        close(rg[1], 2 / 3) and rg[2] == 1.0
    )  # Shrug + Defend (13) is the cheapest cover: 2 energy
    assert close(rg[3], 18 / 30)
    assert close(act_row(o, acts, 2)[7], 8 / 30) and close(
        o["re"][ref[("hand", 2)]][11], 1 / 3
    )
    st["energy"] = 1
    st["hand"] = st["hand"][:1]
    o, acts, ref = run(st)
    assert o["rg"][2] == 0.0 and close(o["rg"][1], 2 / 3)  # not coverable: cap + 1 = 2


def test_unaffordable_and_unplayable():
    st = state(
        [
            card(0, "BASH", 2, dbt=[8], damage=8, vulnerablepower=2),
            card(1, "STRIKE_IRONCLAD", 1, dbt=[6], can=False, damage=6),
        ],
        [enemy(0, 8)],
        energy=1,
    )
    o, acts, ref = run(st)
    e = o["re"][ref[("enemy", 0)]]
    assert e[1] == 0.0 and e[4] == 0.0


def test_non_combat_zero():
    st = {"decision": "card_reward", "cards": [], "player": {}}
    o = encode_rules(st, [{"action": "skip_card_reward"}], {}, 32, 16)
    assert not any(v.any() for v in o.values())


def test_encode2_flag():
    import sts2ai.obs2 as O2

    st = state(
        [
            card(0, "BASH", 2, dbt=[8], damage=8, vulnerablepower=2),
            card(1, "STRIKE_IRONCLAD", 1, dbt=[6], damage=6),
        ],
        [enemy(0, 16, atk=10)],
    )
    st.update(
        {"draw_pile": [], "discard_pile": [], "exhaust_pile": [], "context": {"act": 1}}
    )
    acts = acts_for(st)
    was = O2.RULES
    if not was:
        base = O2.encode2(st, acts, 0)
        assert set(base) == {"tg", "ti", "tf", "gl", "at", "asub", "atar", "am", "ch"}
        O2.enable_rules()
    o = O2.encode2(st, acts, 0)
    assert list(O2.OBS_KEYS2[-3:]) == ["ra", "re", "rg"] and all(
        k in o for k in O2.OBS_KEYS2
    )
    for k, (shape, dt) in O2.OBS_SPEC2.items():
        assert o[k].shape == shape and o[k].dtype == dt, k
    if not was:
        for k in base:
            assert np.array_equal(base[k], o[k]), k
    tok = int(o["atar"][0])
    assert o["re"][tok][4] == 1.0  # enemy token carries "killable (Vulnerable first)"


def test_joint_kill():
    # each rat is killable alone (Mind Blast 10 + 2 Strikes), but not all three within 3 energy
    hand = [card(0, "MIND_BLAST", 1, dbt=[10, 10, 10], damage=10)] + [
        card(i, "STRIKE_IRONCLAD", 1, dbt=[6, 6, 6], damage=6) for i in (1, 2, 3)]
    o, _, _ = run(state(hand, [enemy(0, 20), enemy(1, 19), enemy(2, 18)]))
    assert close(o["rg"][4], 1.0) and o["rg"][7] == 0.0
    # two small enemies, one Strike each
    hand = [card(i, "STRIKE_IRONCLAD", 1, dbt=[6, 6], damage=6) for i in (0, 1)]
    o, _, _ = run(state(hand, [enemy(0, 6), enemy(1, 5, block=1)], energy=2))
    assert o["rg"][7] == 1.0
    # needs Thunderclap first: 4 to both + Vulnerable, then Strike floor(9) on each: 13 vs 12 / 13
    hand = [card(0, "THUNDERCLAP", 1, tt="AllEnemies", dbt=[4, 4], damage=4, vulnerablepower=1)] + [
        card(i, "STRIKE_IRONCLAD", 1, dbt=[6, 6], damage=6) for i in (1, 2)]
    o, _, _ = run(state(hand, [enemy(0, 12), enemy(1, 13)], energy=3))
    assert o["rg"][7] == 1.0
    o, _, _ = run(state(hand, [enemy(0, 12), enemy(1, 14)], energy=3))
    assert o["rg"][7] == 0.0


def test_fool_shot_needs_arrow():
    # Foolish Shot shows 21 damage; with no arrow ready it deals nothing, so only the Strike counts
    hand = [card(0, "FOOLISH_SHOT", 1, dbt=[21], damage=21), card(1, "STRIKE_FOOL", 1, dbt=[6], damage=6)]
    hand[0]["fool_tags"] = ["Shoot"]
    st = state(hand, [enemy(0, 20)], energy=2)
    st["fool"] = {"arrows_ready": 1}
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][3] == 1.0
    st["fool"] = {"arrows_ready": 0}
    o, _, ref = run(st)
    e = o["re"][ref[("enemy", 0)]]
    assert e[3] == 0.0 and close(e[1], 0.06)


def poisoned(e, amount):
    e["powers"] = (e.get("powers") or []) + [{"name": "Poison", "amount": amount}]
    return e


def test_poison_tick_counts_toward_kill():
    # hp 14 + block 4, Poison 5: the tick (ignores block) leaves 13 for cards; Strike 6 + Strike 6 = 12 is short
    hand = [card(i, "STRIKE_SILENT", 1, dbt=[6], damage=6) for i in (0, 1)]
    st = state(hand, [poisoned(enemy(0, 14, block=4, atk=9), 5)], energy=2)
    o, _, ref = run(st)
    e = o["re"][ref[("enemy", 0)]]
    assert e[4] == 0.0 and close(e[0], 0.18) and close(e[7], 1 / 50) and close(o["rg"][0], 9 / 30)
    st["enemies"][0]["powers"][0]["amount"] = 6  # threshold 12: two Strikes kill before it acts
    o, acts, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and close(act_row(o, acts, 0, 0)[3], 1.0)
    assert act_row(o, acts, 0, 0)[1] == 0.0  # the Strike itself does not kill now (18 effective HP)
    # Poison >= HP: dies at the start of its turn whatever is played; its attack is not incoming
    st = state([], [poisoned(enemy(0, 5, block=10, atk=9), 5), enemy(1, 30, atk=4)])
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and o["re"][ref[("enemy", 1)]][4] == 0.0
    assert close(o["rg"][0], 4 / 30)


def test_poison_applied_by_card():
    # Deadly Poison 5 + Strike 6 = 11 toward the threshold of an 11-HP enemy; the per-card damage stays 6
    hand = [card(0, "DEADLY_POISON", 1, "Skill", "AnyEnemy", poisonpower=5),
            card(1, "STRIKE_SILENT", 1, dbt=[6], damage=6)]
    o, acts, ref = run(state(hand, [enemy(0, 11)], energy=2))
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and close(o["re"][ref[("hand", 1)]][15], 6 / 30)
    assert act_row(o, acts, 0, 0)[0] == 0.0
    o, _, ref = run(state(hand, [enemy(0, 12)], energy=2))
    assert o["re"][ref[("enemy", 0)]][4] == 0.0


def orbs(st, slots, *specs):
    st["orbs"] = [{"index": i, "type": t, "passive": p, "evoke": ev} for i, (t, p, ev) in enumerate(specs)]
    st["orb_slots"] = slots
    return st


def test_orb_end_of_turn():
    hand = [card(0, "STRIKE_DEFECT", 1, dbt=[6], damage=6)]
    # one enemy: Lightning passive 3 at end of turn -> 6 + 3 kills a 9-HP enemy
    st = orbs(state(hand, [enemy(0, 9, atk=7)], energy=1), 3, ("Lightning", 3, 8))
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and close(o["re"][ref[("enemy", 0)]][2], 0.06)
    # two enemies: the Lightning target is random -> not counted
    st = orbs(state(hand, [enemy(0, 9), enemy(1, 30)], energy=1), 3, ("Lightning", 3, 8))
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 0.0
    # Glass passive hits every enemy
    st = orbs(state(hand, [enemy(0, 9), enemy(1, 30)], energy=1), 3, ("Glass", 3, 6))
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and o["re"][ref[("enemy", 1)]][4] == 0.0
    # Frost passive block lowers the block needed: 12 incoming - 2 block - 2 x 2 Frost = 6
    st = orbs(state([], [enemy(0, 40, atk=12)], block=2), 3, ("Frost", 2, 5), ("Frost", 2, 5))
    o, _, _ = run(st)
    assert close(o["rg"][0], 6 / 30)


def test_orb_evoke_cards():
    dual = card(0, "DUALCAST", 1, "Skill", "Self")
    st = orbs(state([dual], [enemy(0, 16)], energy=1), 3, ("Lightning", 3, 8), ("Frost", 2, 5))
    o, acts, ref = run(st)
    assert close(o["re"][ref[("hand", 0)]][15], 16 / 30) and o["re"][ref[("enemy", 0)]][4] == 1.0
    st = orbs(state([dual], [enemy(0, 16), enemy(1, 16)], energy=1), 3, ("Lightning", 3, 8))
    o, _, ref = run(st)
    assert o["re"][ref[("hand", 0)]][15] == 0.0  # random target with two enemies
    # Dark evoke hits the enemy with the lowest HP
    st = orbs(state([dual], [enemy(0, 30), enemy(1, 12)], energy=1), 3, ("Dark", 6, 6))
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 1)]][4] == 1.0 and o["re"][ref[("enemy", 0)]][4] == 0.0
    # Frost evoke = block of the card
    st = orbs(state([dual], [enemy(0, 40, atk=20)], energy=1), 3, ("Frost", 2, 5))
    o, acts, _ = run(st)
    assert close(act_row(o, acts, 0)[7], 10 / 30) and close(o["rg"][3], 10 / 30)
    # Zap channels: with full slots it evokes the rightmost orb (Lightning 8), with a free slot nothing
    zap = card(0, "ZAP", 1, "Skill", "Self")
    st = orbs(state([zap], [enemy(0, 30)], energy=1), 2, ("Lightning", 3, 8), ("Frost", 2, 5))
    o, _, ref = run(st)
    assert close(o["re"][ref[("hand", 0)]][15], 8 / 30)
    st = orbs(state([zap], [enemy(0, 30)], energy=1), 3, ("Lightning", 3, 8), ("Frost", 2, 5))
    o, _, ref = run(st)
    assert o["re"][ref[("hand", 0)]][15] == 0.0


def test_star_budget():
    # two 0-energy star cards (2 stars each, 10 damage): 2 stars pay for one of them only
    hand = [card(i, "FALLING_STAR", 0, dbt=[10], damage=10) for i in (0, 1)]
    for c in hand:
        c["star_cost"] = 2
    st = state(hand, [enemy(0, 20)])
    st["stars"] = 2
    o, acts, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 0.0 and close(o["re"][ref[("enemy", 0)]][1], 0.10)
    assert close(act_row(o, acts, 0, 0)[4], 0.0)
    st["stars"] = 4
    o, acts, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 1.0 and close(act_row(o, acts, 0, 0)[4], 1 / 3)
    # Stardust is X on stars
    sd = card(0, "STARDUST", 0, dbt=[5], damage=5)
    st = state([sd, card(1, "FALLING_STAR", 0, dbt=[10], damage=10)], [enemy(0, 15)])
    st["hand"][1]["star_cost"] = 2
    st["stars"] = 3
    o, _, ref = run(st)
    assert o["re"][ref[("enemy", 0)]][4] == 0.0  # both need all 3 stars / 2 of them


def test_x_cost_all_characters():
    # Skewer (X) shows cost 0; it spends all energy, so it cannot be added to a Strike
    hand = [card(0, "SKEWER", 0, dbt=[{"damage": 7, "repeat": 3}], damage=7),
            card(1, "STRIKE_SILENT", 1, dbt=[6], damage=6)]
    o, _, ref = run(state(hand, [enemy(0, 27)], energy=3))
    e = o["re"][ref[("enemy", 0)]]
    assert e[4] == 0.0 and close(e[1], 0.21)
    # an X card showing a cost above the energy is not in the action space (legal_actions), so not playable
    ww = card(0, "WHIRLWIND", 3, "Attack", "AllEnemies", dbt=[{"damage": 5, "repeat": 2}], damage=5)
    o, _, ref = run(state([ww], [enemy(0, 10)], energy=2))
    assert o["re"][ref[("enemy", 0)]][1] == 0.0
    ww["cost"] = 0
    o, _, ref = run(state([ww], [enemy(0, 10)], energy=2))
    assert close(o["re"][ref[("enemy", 0)]][1], 0.10)
    for cid in ("TEMPEST", "MULTI_CAST", "ERADICATE", "HEAVENLY_DRILL", "DIRGE", "BRACE", "CASCADE", "MALAISE"):
        assert cid in X_COST


def test_osty_absorbs_unblocked():
    st = state([], [enemy(0, 40, atk=12)], block=3)
    st["osty"] = {"hp": 5, "max_hp": 5, "block": 0, "alive": True, "powers": [{"name": "Die for You", "amount": 1}]}
    o, _, _ = run(st)
    assert close(o["rg"][0], 4 / 30)  # 12 - 3 block - 5 Osty
    st["osty"]["alive"] = False
    o, _, _ = run(st)
    assert close(o["rg"][0], 9 / 30)


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", name)
    print("all %d passed" % n)
