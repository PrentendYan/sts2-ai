# -*- coding: utf-8 -*-
"""Death-cause record of one evaluation run, built only from the states the policy observes.

DeathRec follows the visible state stream of one run (start state, then every accepted step) and, when
the run ends, returns extra fields for the per-run eval record:
  end_kind        death_combat / death_noncombat / victory / abnormal (status not ok, or a clear without victory)
  end_act, end_floor, end_room (monster / elite / boss / event / other), end_room_raw (engine room_type)
  lc_*            last combat: act, floor, room, encounter (sorted distinct enemy names present at its start),
                  enemies (all enemy names seen in it), hp / max_hp / gold at its start, deck (card ids, "+" =
                  upgraded), relics, potions at its start, turn (last round number seen)
  death_turn      lc_turn when end_kind is death_combat, else None
  end_deck_size, end_upgraded   deck at the final state
  n_elites, n_rest, rest_heal, rest_upgrade, rest_other, rest_choices (chosen option ids), rest_offered (enabled
                  option ids at each choice), rest_hp (HP fraction at each choice), smith_picks (cards chosen right after an upgrade
                  choice), a1boss_* (HP / max HP / deck size / upgraded cards entering the act-1 boss), cards_added, cards_removed, n_shops
Cards added / removed are counted from the visible deck between consecutive states, per card id ignoring
upgrades (a transform counts as one removed + one added).
"""

from collections import Counter

ROOM_KIND = {"Monster": "monster", "Elite": "elite", "Boss": "boss", "Event": "event"}
IN_COMBAT = frozenset(
    {"combat_play", "card_select"}
)  # card choices made inside a fight


def _cid(c):
    cid = str(c.get("id") or c.get("name") or "?")
    return cid[5:] if cid.startswith("CARD.") else cid


def _tag(c):
    return _cid(c) + ("+" if c.get("upgraded") else "")


def _rest_kind(oid):
    u = str(oid).upper()
    if "HEAL" in u or "REST" in u:
        return "heal"
    if "SMITH" in u or "UPGRADE" in u:
        return "upgrade"
    return "other"


class DeathRec:
    def __init__(self, state):
        self.c = Counter()
        self.rest_choices, self.rest_offered, self.rest_hp = [], [], []
        self.rooms = set()
        self.combat = None
        self.prev_dec = None
        self.last_live_dec = None
        self.deck = None
        self.end_deck = []
        self.a1boss = None
        self.smith_pending, self.smith_picks = False, []
        self.observe(state)

    def observe(self, st):
        d = st.get("decision")
        ctx = st.get("context") or {}
        key = (ctx.get("act"), ctx.get("floor"))
        player = st.get("player") or {}
        if d in ("shop", "rest_site") and (d, key) not in self.rooms:
            self.rooms.add((d, key))
            self.c["n_shops" if d == "shop" else "n_rest"] += 1
        if d == "combat_play":
            names = [str(e.get("name") or "?") for e in st.get("enemies") or []]
            cb = self.combat
            if cb is None or cb["key"] != key or self.prev_dec not in IN_COMBAT:
                rt = ctx.get("room_type")
                if rt == "Elite":
                    self.c["n_elites"] += 1
                if rt == "Boss" and ctx.get("act") == 1 and self.a1boss is None:
                    dk = player.get("deck") or []
                    self.a1boss = {"a1boss_hp": player.get("hp"), "a1boss_max_hp": player.get("max_hp"),
                                   "a1boss_deck_size": len(dk),
                                   "a1boss_upgraded": sum(1 for x in dk if x.get("upgraded"))}
                alive = [
                    str(e.get("name") or "?")
                    for e in st.get("enemies") or []
                    if (e.get("hp") or 0) > 0
                ]
                cb = self.combat = {
                    "key": key,
                    "lc_act": ctx.get("act"),
                    "lc_floor": ctx.get("floor"),
                    "lc_room": ROOM_KIND.get(rt, "other"),
                    "lc_encounter": "+".join(sorted(set(alive or names))),
                    "lc_hp": player.get("hp"),
                    "lc_max_hp": player.get("max_hp"),
                    "lc_gold": player.get("gold"),
                    "lc_deck": [_tag(x) for x in player.get("deck") or []],
                    "lc_relics": [
                        str(r.get("name") or "?") for r in player.get("relics") or []
                    ],
                    "lc_potions": [
                        str(p.get("name") or "?") for p in player.get("potions") or []
                    ],
                    "seen": set(),
                }
            cb["seen"].update(names)
            cb["lc_turn"] = st.get("round")
        deck = player.get("deck")
        if deck is not None:
            cur = Counter(_cid(x) for x in deck)
            if self.deck is not None:
                diff = cur.copy()
                diff.subtract(self.deck)
                self.c["cards_added"] += sum(v for v in diff.values() if v > 0)
                self.c["cards_removed"] -= sum(v for v in diff.values() if v < 0)
            self.deck = cur
            self.end_deck = deck
        self.prev_dec = d
        if d != "game_over":
            self.last_live_dec = d

    def step(self, st, a, nxt):
        """One accepted engine step st --a--> nxt."""
        if st.get("decision") == "card_select" and self.smith_pending and a.get("action") == "select_cards":
            ind = {int(i) for i in str((a.get("args") or {}).get("indices", "")).split(",") if i.strip().isdigit()}
            self.smith_picks += [_tag(c) for c in st.get("cards") or [] if c.get("index") in ind]
        self.smith_pending = False
        if st.get("decision") == "rest_site" and a.get("action") == "choose_option":
            idx = (a.get("args") or {}).get("option_index")
            o = next((o for o in st.get("options") or [] if o.get("index") == idx), {})
            oid = o.get("option_id") or o.get("name") or o.get("title") or "?"
            self.rest_choices.append(str(oid))
            self.rest_offered.append(",".join(str(x.get("option_id") or x.get("name") or "?")
                                              for x in st.get("options") or [] if x.get("is_enabled", True)))
            pl = st.get("player") or {}
            self.rest_hp.append(round((pl.get("hp") or 0) / max(pl.get("max_hp") or 1, 1), 3))
            self.c["rest_" + _rest_kind(oid)] += 1
            self.smith_pending = _rest_kind(oid) == "upgrade"
        self.observe(nxt)

    def finish(self, info, st):
        st = st or {}
        ctx = st.get("context") or {}
        if info.get("status") != "ok":
            kind = "abnormal"
        elif info.get("victory"):
            kind = "victory"
        elif st.get("decision") == "game_over":
            in_fight = self.last_live_dec in IN_COMBAT and self.combat is not None
            kind = "death_combat" if in_fight else "death_noncombat"
        else:
            kind = "abnormal"  # run cut by act_cap without a victory (not reachable with act_cap 3)
        out = {
            "end_kind": kind,
            "end_act": ctx.get("act"),
            "end_floor": ctx.get("floor"),
            "end_room": ROOM_KIND.get(ctx.get("room_type"), "other"),
            "end_room_raw": ctx.get("room_type"),
            "end_deck_size": len(self.end_deck),
            "end_upgraded": sum(
                1 for x in self.end_deck if x.get("upgraded")
            ),
            "rest_choices": self.rest_choices,
            "rest_offered": self.rest_offered,
            "rest_hp": self.rest_hp,
            "smith_picks": self.smith_picks,
        }
        for k in (
            "n_elites",
            "n_rest",
            "rest_heal",
            "rest_upgrade",
            "rest_other",
            "cards_added",
            "cards_removed",
            "n_shops",
        ):
            out[k] = self.c[k]
        out.update(self.a1boss or {"a1boss_hp": None, "a1boss_max_hp": None, "a1boss_deck_size": None,
                                   "a1boss_upgraded": None})
        cb = self.combat
        if cb is not None:
            out.update({k: v for k, v in cb.items() if k.startswith("lc_")})
            out["lc_enemies"] = sorted(cb["seen"])
        out["death_turn"] = (
            cb.get("lc_turn") if (cb is not None and kind == "death_combat") else None
        )
        return out
