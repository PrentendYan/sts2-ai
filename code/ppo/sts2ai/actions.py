# -*- coding: utf-8 -*-
"""Legal action enumeration from a decision state (player-visible fields only)."""


# Options whose only effect is abandoning the run through a UI popup (no headless path).
BLOCKED_EVENT_OPTIONS = frozenset({"TRIAL.pages.REJECT.options.DOUBLE_DOWN"})


def _act(name, **args):
    return {"action": name, "args": args} if args else {"action": name}


def legal_actions(state, rng):
    d = state.get("decision", "")
    player = state.get("player") or {}
    gold = player.get("gold", 0)
    out = []
    if d == "map_select":
        for c in state.get("choices") or []:
            out.append(_act("select_map_node", col=c["col"], row=c["row"]))
    elif d == "combat_play":
        energy = state.get("energy", 0)
        alive = [e["index"] for e in (state.get("enemies") or []) if e.get("hp", 0) > 0]
        for c in state.get("hand") or []:
            if not c.get("can_play") or c.get("cost", 0) > energy:
                continue
            if c.get("target_type") == "AnyEnemy":
                for t in alive:
                    out.append(_act("play_card", card_index=c["index"], target_index=t))
            else:
                out.append(_act("play_card", card_index=c["index"]))
        for p in player.get("potions") or []:
            if p.get("target_type") == "AnyEnemy":
                for t in alive:
                    out.append(_act("use_potion", potion_index=p["index"], target_index=t))
            else:
                out.append(_act("use_potion", potion_index=p["index"]))
        out.append(_act("end_turn"))
    elif d == "event_choice":
        for o in state.get("options") or []:
            if not o.get("is_locked") and o.get("text_key") not in BLOCKED_EVENT_OPTIONS:
                out.append(_act("choose_option", option_index=o["index"]))
        if not out:
            out.append(_act("leave_room"))
    elif d == "rest_site":
        for o in state.get("options") or []:
            if o.get("is_enabled", True):
                out.append(_act("choose_option", option_index=o["index"]))
        if not out:
            out.append(_act("leave_room"))
    elif d == "card_reward":
        for c in state.get("cards") or []:
            out.append(_act("select_card_reward", card_index=c["index"]))
        if state.get("can_skip", True) or not out:
            out.append(_act("skip_card_reward"))
    elif d == "bundle_select":
        n = len(state.get("bundles") or []) or 1
        for i in range(n):
            out.append(_act("select_bundle", bundle_index=i))
    elif d == "card_select":
        cards = state.get("cards") or []
        lo = state.get("min_select", 1) or 0
        hi = min(state.get("max_select", 1) or 1, len(cards))
        if cards and hi >= 1:
            if hi == 1:
                for c in cards:
                    out.append(_act("select_cards", indices=str(c["index"])))
            else:
                k = rng.randint(max(lo, 1), hi)
                pick = sorted(rng.sample([c["index"] for c in cards], k))
                out.append(_act("select_cards", indices=",".join(str(i) for i in pick)))
        if lo == 0 or not out:
            out.append(_act("skip_select"))
    elif d == "shop":
        for c in state.get("cards") or []:
            if c.get("is_stocked") and c.get("cost", 10 ** 9) <= gold:
                out.append(_act("buy_card", card_index=c["index"]))
        for r in state.get("relics") or []:
            if r.get("is_stocked") and r.get("cost", 10 ** 9) <= gold:
                out.append(_act("buy_relic", relic_index=r["index"]))
        for p in state.get("potions") or []:
            if p.get("is_stocked") and p.get("cost", 10 ** 9) <= gold:
                out.append(_act("buy_potion", potion_index=p["index"]))
        rc = state.get("card_removal_cost")
        if rc is not None and rc <= gold and state.get("card_removal_available", False):
            out.append(_act("remove_card"))
        out.append(_act("leave_room"))
    elif d == "crystal_sphere":
        # The big tool reveals a superset of the small one for the same cost, and an interior centre
        # reveals a superset of the adjacent border centre, so only those are offered.
        grid = state.get("grid") or []
        n = len(grid)
        hidden = [(x, y) for x in range(n) for y in range(len(grid[x])) if grid[x][y] == "hidden"]
        inner = [(x, y) for x, y in hidden if 0 < x < n - 1 and 0 < y < len(grid[x]) - 1]
        for x, y in (inner or hidden):
            out.append(_act("crystal_click", x=x, y=y, tool="big"))
        if not out:
            out.append(_act("proceed"))
    else:
        out.append(_act("proceed"))
    return out
