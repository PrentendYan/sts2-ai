# -*- coding: utf-8 -*-
"""Community run records (one JSON per line, gzip) -> per-floor reconstructed player state.

The files are untrusted third-party data: they are only ever parsed with json, nothing in them is executed,
and free text inside them is ignored.

Record facts (schema_version 11, checked on v0.113.0):
- per floor, player_stats gives AFTER-floor values only (current_hp, max_hp, current_gold) plus deltas;
- deck changes: cards_gained / cards_removed / cards_transformed / upgraded_cards / downgraded_cards /
  cards_enchanted (no order inside a floor); relic gains are relic_choices[was_picked]; relics_removed;
- potions: potion_choices[was_picked], bought_potions, potion_used, potion_discarded;
- no per-turn combat actions, no map coordinates / alternatives, no shop prices or purchase order,
  no event alternatives (only the chosen option's title key).

reconstruct(run, table) walks the floors and returns `floors`: for each floor the state at room entry
(`before`: end of the previous floor) and at floor end (`after`), with deck as a list of card dicts
{"id", "lvl", "ench"} and relics / potions as id lists. The final reconstructed deck / relics are compared
with players[0] (the run is rejected on mismatch).
"""

import gzip
import hashlib
import json

ROOM_TYPES = {
    "monster": "Monster",
    "elite": "Elite",
    "boss": "Boss",
    "event": "Event",
    "rest_site": "RestSite",
    "shop": "Shop",
    "treasure": "Treasure",
}


def iter_runs(path):
    with gzip.open(path, "rt") as f:
        for line in f:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict):
                yield r


def run_id(r):
    h = r.get("run_hash")
    if isinstance(h, str) and h:
        return h
    return hashlib.sha1(
        json.dumps(
            [r.get("seed"), r.get("start_time"), r.get("players")], sort_keys=True
        ).encode()
    ).hexdigest()[:16]


def is_modded(r):
    """Mod-framework save data (BaseLib) or non-vanilla ids anywhere in the player's final deck."""
    for p in r.get("players") or []:
        for c in p.get("deck") or []:
            if any(k.startswith("save_dict_") or k == "props" for k in c):
                return True
    return False


def filter_reason(
    r,
    character="CHARACTER.IRONCLAD",
    allow_abandoned=False,
    game_modes=("standard",),
    allow_modded=False,
):
    """None if the run is kept, else a short reason string."""
    ps = r.get("players") or []
    if len(ps) != 1:
        return "multiplayer"
    if character and ps[0].get("character") != character:
        return "character"
    if r.get("was_abandoned") and not allow_abandoned:
        return "abandoned"
    if r.get("is_custom_game"):
        return "custom"
    if r.get("modifiers"):
        return "modifiers"
    if game_modes and r.get("game_mode") not in game_modes:
        return "game_mode"
    if not allow_modded and is_modded(r):
        return "modded"
    if not isinstance(r.get("map_point_history"), list):
        return "no_history"
    return None


def _card(d):
    e = d.get("enchantment")
    return {
        "id": d.get("id"),
        "lvl": int(d.get("current_upgrade_level") or 0),
        "ench": e.get("id") if isinstance(e, dict) else e,
    }


def _key(c):
    return (c["id"] or "", c["lvl"], c["ench"] or "")


def _take(deck, want, issues, what):
    """Remove and return the deck card best matching `want` (exact id/level/enchantment first)."""
    for pred in (
        lambda c: _key(c) == _key(want),
        lambda c: c["id"] == want["id"] and c["lvl"] == want["lvl"],
        lambda c: c["id"] == want["id"],
    ):
        for i, c in enumerate(deck):
            if pred(c):
                return deck.pop(i)
    issues.append("%s_missing:%s" % (what, want["id"]))
    return None


def apply_floor_deck(deck, s, issues):
    """Apply one floor's deck changes in place (the record gives no order inside a floor)."""
    for c in s.get("cards_gained") or []:
        deck.append(_card(c))
    for t in s.get("cards_transformed") or []:
        _take(deck, _card(t.get("original_card") or {}), issues, "transform")
        deck.append(_card(t.get("final_card") or {}))
    for cid in s.get("upgraded_cards") or []:
        cand = [c for c in deck if c["id"] == cid]
        if not cand:
            issues.append("upgrade_missing:%s" % cid)
            continue
        min(cand, key=lambda c: c["lvl"])["lvl"] += 1
    for cid in s.get("downgraded_cards") or []:
        cand = [c for c in deck if c["id"] == cid and c["lvl"] > 0]
        if cand:
            cand[0]["lvl"] -= 1
        else:
            issues.append("downgrade_missing:%s" % cid)
    for e in s.get("cards_enchanted") or []:
        want = _card(e.get("card") or {})
        cand = [c for c in deck if c["id"] == want["id"] and not c["ench"]]
        if cand:
            cand[0]["ench"] = e.get("enchantment") or want["ench"]
        else:
            issues.append("enchant_missing:%s" % want["id"])
    for c in s.get("cards_removed") or []:
        _take(deck, _card(c), issues, "remove")


def picked_reward_cards(s):
    return [c["card"]["id"] for c in s.get("card_choices") or [] if c.get("was_picked")]


def reconstruct(r, table, character_name):
    """Returns dict(floors=[...], ok, issues, final_deck_ok, final_relics_ok, final_potions_ok)."""
    asc = int(r.get("ascension") or 0)
    st = table["starts"].get("%s|%d" % (character_name, asc))
    if st is None:
        return {"ok": False, "issues": ["no_start_for_ascension"], "floors": []}
    deck = [{"id": cid, "lvl": 1 if up else 0, "ench": None} for cid, up in st["deck"]]
    relics = [(rid, 0) for rid in st["relics"]]
    potions = []
    hp, mhp, gold = st["hp"], st["max_hp"], st["gold"]
    issues, floors = [], []
    hist = r["map_point_history"]
    for ai, act in enumerate(hist):
        for fi, fl in enumerate(act):
            pss = fl.get("player_stats") or []
            if len(pss) != 1:
                return {"ok": False, "issues": ["player_stats_len"], "floors": []}
            s = pss[0]
            before = {
                "deck": [dict(c) for c in deck],
                "relics": list(relics),
                "potions": list(potions),
                "hp": hp,
                "max_hp": mhp,
                "gold": gold,
            }
            apply_floor_deck(deck, s, issues)
            gfloor = sum(len(a) for a in hist[:ai]) + fi + 1
            for rc in s.get("relic_choices") or []:
                if rc.get("was_picked"):
                    relics.append((rc.get("choice"), gfloor))
            for rid in s.get("relics_removed") or []:
                for i, (x, _) in enumerate(relics):
                    if x == rid:
                        relics.pop(i)
                        break
                else:
                    issues.append("relic_remove_missing:%s" % rid)
            for pc in s.get("potion_choices") or []:
                if pc.get("was_picked"):
                    potions.append(pc.get("choice"))
            potions.extend(s.get("bought_potions") or [])
            for pid in (s.get("potion_used") or []) + (s.get("potion_discarded") or []):
                if pid in potions:
                    potions.remove(pid)
            hp, mhp, gold = (
                s.get("current_hp", hp),
                s.get("max_hp", mhp),
                s.get("current_gold", gold),
            )
            rooms = fl.get("rooms") or []
            floors.append(
                {
                    "act": ai + 1,
                    "act_floor": fi + 1,
                    "floor": gfloor,
                    "type": fl.get("map_point_type"),
                    "rooms": rooms,
                    "room_type": ROOM_TYPES.get(
                        (rooms[0] if rooms else {}).get("room_type")
                    ),
                    "stats": s,
                    "before": before,
                    "after": {
                        "deck": [dict(c) for c in deck],
                        "relics": list(relics),
                        "potions": list(potions),
                        "hp": hp,
                        "max_hp": mhp,
                        "gold": gold,
                    },
                }
            )
    p0 = r["players"][0]
    fin_deck = sorted(_key(_card(c)) for c in p0.get("deck") or [])
    rec_deck = sorted(_key(c) for c in deck)
    deck_ok = fin_deck == rec_deck
    fin_rel = sorted(x.get("id") or "" for x in p0.get("relics") or [])
    rec_rel = sorted(x or "" for x, _ in relics)
    relics_ok = fin_rel == rec_rel
    pot_ok = sorted(x.get("id") or "" for x in p0.get("potions") or []) == sorted(x or "" for x in potions)
    diff = {}
    if not deck_ok:
        from collections import Counter

        a, b = Counter(fin_deck), Counter(rec_deck)
        diff["deck_missing"] = sorted(map(list, (a - b).elements()))
        diff["deck_extra"] = sorted(map(list, (b - a).elements()))
    if not relics_ok:
        from collections import Counter

        a, b = Counter(fin_rel), Counter(rec_rel)
        diff["relic_missing"] = sorted((a - b).elements())
        diff["relic_extra"] = sorted((b - a).elements())
    return {
        "ok": deck_ok and relics_ok,
        "deck_ok": deck_ok,
        "relics_ok": relics_ok,
        "potions_ok": pot_ok,
        "issues": issues,
        "diff": diff,
        "floors": floors,
    }
