# -*- coding: utf-8 -*-
"""Hand-written greedy rule bot. Uses only player-visible state; no lookahead, no engine access."""

RARITY = {"Rare": 3, "Uncommon": 2, "Common": 1, "Basic": 0}
MAP_BASE = {"Monster": 2.0, "Unknown": 2.5, "Event": 2.5, "Treasure": 4.0, "Shop": 2.0,
            "RestSite": 3.0, "Elite": 1.0, "Boss": 0.0, "Ancient": 4.0}


def _incoming(state):
    tot = 0
    for e in state.get("enemies") or []:
        if e.get("hp", 0) <= 0:
            continue
        for it in e.get("intents") or []:
            if it.get("type") == "Attack":
                tot += it.get("total_damage") or it.get("damage") or 0
    return tot


def _card_damage(card, target):
    for d in card.get("damage_by_target") or []:
        if d.get("target_index") == target:
            return d.get("damage") or 0
    st = card.get("stats") or {}
    return (st.get("damage") or st.get("calculateddamage") or 0) * (st.get("hitcount") or 1)


def _combat(state, acts):
    player = state.get("player") or {}
    hand = {c["index"]: c for c in state.get("hand") or []}
    enemies = {e["index"]: e for e in state.get("enemies") or [] if e.get("hp", 0) > 0}
    plays = [a for a in acts if a["action"] == "play_card"]
    need_block = _incoming(state) - (player.get("block") or 0)
    hp_frac = (player.get("hp") or 0) / max(player.get("max_hp") or 1, 1)
    room = (state.get("context") or {}).get("room_type")
    pots = [a for a in acts if a["action"] == "use_potion"]
    if pots and (room in ("Elite", "Boss") or hp_frac < 0.4):
        return pots[0]
    best, best_score = None, -1e9
    for a in plays:
        c = hand.get(a["args"]["card_index"])
        if c is None:
            continue
        st = c.get("stats") or {}
        cost = max(c.get("cost") or 0, 0.5)
        t = a["args"].get("target_index")
        score = 0.0
        if c.get("type") == "Attack":
            dmg = _card_damage(c, t) if t is not None else (st.get("damage") or 0) * (st.get("hitcount") or 1)
            e = enemies.get(t)
            if e is not None and dmg >= e.get("hp", 0) + (e.get("block") or 0):
                score = 1000 + dmg
            else:
                score = dmg / cost
                if e is not None:
                    score += 3.0 * (1.0 - e.get("hp", 0) / max(e.get("max_hp") or 1, 1))
        elif c.get("type") == "Power":
            score = 50.0 / cost
        elif c.get("type") == "Skill":
            blk = st.get("block") or 0
            if blk and need_block > 0:
                score = 100 + min(blk, need_block) / cost
            elif blk:
                score = 0.5
            else:
                score = 4.0 / cost
        else:
            score = -5.0
        if score > best_score:
            best, best_score = a, score
    if best is not None and best_score > 0:
        return best
    for a in acts:
        if a["action"] == "end_turn":
            return a
    return acts[0]


def rule_policy(state, rng, acts):
    d = state.get("decision", "")
    player = state.get("player") or {}
    hp_frac = (player.get("hp") or 0) / max(player.get("max_hp") or 1, 1)
    if d == "combat_play":
        return _combat(state, acts)
    if d == "map_select":
        types = {(c["col"], c["row"]): c.get("type") for c in state.get("choices") or []}
        def score(a):
            t = types.get((a["args"]["col"], a["args"]["row"]))
            s = MAP_BASE.get(t, 2.0)
            if t == "RestSite" and hp_frac < 0.6:
                s += 3.0
            if t == "Elite":
                s += 2.5 if hp_frac > 0.75 else -2.0
            return s + rng.random() * 0.1
        return max(acts, key=score)
    if d == "card_reward":
        cards = {c["index"]: c for c in state.get("cards") or []}
        picks = [a for a in acts if a["action"] == "select_card_reward"]
        if picks and (player.get("deck_size") or 0) < 24:
            return max(picks, key=lambda a: RARITY.get(cards[a["args"]["card_index"]].get("rarity"), 1))
        skips = [a for a in acts if a["action"] == "skip_card_reward"]
        return skips[0] if skips else acts[0]
    if d == "rest_site":
        opts = {o["index"]: o.get("option_id") for o in state.get("options") or []}
        want = "HEAL" if hp_frac < 0.6 else "SMITH"
        for a in acts:
            if a["action"] == "choose_option" and opts.get(a["args"]["option_index"]) == want:
                return a
        return acts[0]
    if d == "card_select":
        cards = {str(c["index"]): c for c in state.get("cards") or []}
        picks = [a for a in acts if a["action"] == "select_cards"]
        if picks:
            return max(picks, key=lambda a: RARITY.get((cards.get(a["args"]["indices"]) or {}).get("rarity"), 1))
        return acts[0]
    if d == "shop":
        for name in ("leave_room",):
            for a in acts:
                if a["action"] == name:
                    return a
    return acts[0]
