# -*- coding: utf-8 -*-
"""Observation / action featurization. Player-visible fields of the decision state only.

State -> a padded list of entity tokens (group id, hashed name id, float feats) + a global float vector.
Each legal action -> (action type, subject token index, target token index).
"""

import zlib

import numpy as np

L_MAX = 192  # tokens per state
A_MAX = 96  # candidate actions per state
F_TOK = 22  # float feats per token
N_GLOB = 33
N_BUCKET = 4096  # hashed id buckets
GROUPS = [
    "hand",
    "enemy",
    "intent",
    "ppower",
    "epower",
    "relic",
    "potion",
    "deck",
    "choice_card",
    "choice_other",
    "ctx",
]
G = len(GROUPS)
GI = {g: i for i, g in enumerate(GROUPS)}
ACTION_NAMES = [
    "select_map_node",
    "play_card",
    "end_turn",
    "choose_option",
    "select_card_reward",
    "skip_card_reward",
    "buy_card",
    "buy_relic",
    "buy_potion",
    "remove_card",
    "select_bundle",
    "select_cards",
    "skip_select",
    "use_potion",
    "discard_potion",
    "leave_room",
    "proceed",
    "crystal_click",
]
AI = {a: i for i, a in enumerate(ACTION_NAMES)}
N_ACT = len(ACTION_NAMES)
DECISIONS = [
    "combat_play",
    "card_reward",
    "card_select",
    "bundle_select",
    "map_select",
    "event_choice",
    "rest_site",
    "shop",
    "game_over",
    "unknown",
]
DI = {d: i for i, d in enumerate(DECISIONS)}
CARD_TYPES = {"Attack": 0, "Skill": 1, "Power": 2, "Status": 3, "Curse": 4}
RARITY = {"Basic": 0.0, "Common": 1.0, "Uncommon": 2.0, "Rare": 3.0}
_hcache = {}


def hid(kind, name):
    k = (kind, name)
    v = _hcache.get(k)
    if v is None:
        v = zlib.crc32(("%s:%s" % (kind, name)).encode("utf-8")) % N_BUCKET
        _hcache[k] = v
    return v


def _num(x):
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else 0.0


def depth_of(state):
    ctx = state.get("context") or {}
    return (int(ctx.get("act") or 1) - 1) * 17 + int(ctx.get("floor") or 0)


class _Builder:
    def __init__(self):
        self.g = np.full(L_MAX, G, dtype=np.int64)
        self.i = np.zeros(L_MAX, dtype=np.int64)
        self.f = np.zeros((L_MAX, F_TOK), dtype=np.float32)
        self.n = 0
        self.ref = {}

    def add(self, group, kind, name, key=None):
        if self.n >= L_MAX:
            return None
        k = self.n
        self.n += 1
        self.g[k] = GI[group]
        self.i[k] = hid(kind, name)
        if key is not None:
            self.ref[key] = k
        return self.f[k]

    def card(self, group, c, key=None, price=None, gold=0.0):
        f = self.add(group, "card", c.get("name") or c.get("id") or "?", key)
        if f is None:
            return
        cost = c.get("card_cost") if "card_cost" in c else c.get("cost")
        f[0] = min(max(_num(cost), -1.0), 5.0) / 3.0
        f[1] = 1.0 if c.get("upgraded") else 0.0
        t = CARD_TYPES.get(c.get("type"))
        if t is not None:
            f[2 + t] = 1.0
        f[7] = RARITY.get(c.get("rarity"), 1.0) / 3.0
        st = c.get("stats") or {}
        f[8] = (_num(st.get("damage")) or _num(st.get("calculateddamage"))) / 20.0
        f[9] = _num(st.get("block")) / 20.0
        f[10] = 1.0 if c.get("can_play") else 0.0
        f[21] = _num(st.get("hitcount")) / 5.0
        if price is not None:
            f[18] = _num(price) / 200.0
            f[19] = 1.0 if _num(price) <= gold else 0.0
        if "index" in c:
            f[20] = _num(c.get("index")) / 10.0


def encode(state, acts, ascension=0):
    """Returns dict of numpy arrays for one (state, legal action list)."""
    b = _Builder()
    d = state.get("decision", "unknown")
    player = state.get("player") or {}
    gold = _num(player.get("gold"))
    ctx = state.get("context") or {}
    incoming = 0.0

    for c in state.get("hand") or []:
        b.card("hand", c, key=("hand", c.get("index")))
    for e in state.get("enemies") or []:
        if _num(e.get("hp")) <= 0:
            continue
        atk, hits, att = 0.0, 0.0, 0.0
        for it in e.get("intents") or []:
            if it.get("type") == "Attack":
                atk += _num(it.get("total_damage")) or _num(it.get("damage")) * max(
                    _num(it.get("hits")), 1.0
                )
                hits += max(_num(it.get("hits")), 1.0)
                att = 1.0
        incoming += atk
        f = b.add("enemy", "enemy", e.get("name") or "?", key=("enemy", e.get("index")))
        if f is not None:
            f[12] = _num(e.get("hp")) / 100.0
            f[13] = _num(e.get("hp")) / max(_num(e.get("max_hp")), 1.0)
            f[14] = _num(e.get("block")) / 30.0
            f[15] = atk / 30.0
            f[16] = hits / 5.0
            f[17] = att
            f[20] = _num(e.get("index")) / 10.0
    if d == "card_reward":
        for c in state.get("cards") or []:
            b.card("choice_card", c, key=("card", c.get("index")))
    elif d == "card_select":
        for c in state.get("cards") or []:
            b.card("choice_card", c, key=("card", c.get("index")))
    elif d == "shop":
        for c in state.get("cards") or []:
            if c.get("is_stocked"):
                b.card(
                    "choice_card",
                    c,
                    key=("card", c.get("index")),
                    price=c.get("cost"),
                    gold=gold,
                )
        for kind, lst in (
            ("relic", state.get("relics")),
            ("potion", state.get("potions")),
        ):
            for r in lst or []:
                if not r.get("is_stocked"):
                    continue
                f = b.add(
                    "choice_other",
                    kind,
                    r.get("name") or "?",
                    key=("shop_" + kind, r.get("index")),
                )
                if f is not None:
                    f[18] = _num(r.get("cost")) / 200.0
                    f[19] = 1.0 if _num(r.get("cost")) <= gold else 0.0
    elif d == "map_select":
        for c in state.get("choices") or []:
            f = b.add(
                "choice_other",
                "map",
                c.get("type") or "?",
                key=("map", c.get("col"), c.get("row")),
            )
            if f is not None:
                f[20] = _num(c.get("col")) / 10.0
    elif d == "event_choice":
        for o in state.get("options") or []:
            f = b.add(
                "choice_other",
                "event",
                o.get("text_key") or o.get("title") or "?",
                key=("opt", o.get("index")),
            )
            if f is not None:
                f[10] = 0.0 if o.get("is_locked") else 1.0
    elif d == "rest_site":
        for o in state.get("options") or []:
            f = b.add(
                "choice_other",
                "rest",
                o.get("option_id") or o.get("name") or "?",
                key=("opt", o.get("index")),
            )
            if f is not None:
                f[10] = 1.0 if o.get("is_enabled", True) else 0.0
    elif d == "crystal_sphere":
        grid = state.get("grid") or []
        n = len(grid)
        for a in acts:
            if a["action"] != "crystal_click":
                continue
            x, y = a["args"]["x"], a["args"]["y"]
            hid_n, near = 0, {}
            for dx in (-2, -1, 0, 1, 2):
                for dy in (-2, -1, 0, 1, 2):
                    xx, yy = x + dx, y + dy
                    if 0 <= xx < n and 0 <= yy < len(grid[xx]):
                        c = grid[xx][yy]
                        if c == "hidden":
                            hid_n += 1 if abs(dx) <= 1 and abs(dy) <= 1 else 0
                        elif c != "empty":
                            near[c] = near.get(c, 0) + 1
            kind = max(near, key=near.get) if near else "none"
            f = b.add("choice_other", "crystal", kind, key=("crystal", x, y))
            if f is not None:
                f[8] = hid_n / 9.0
                f[9] = sum(near.values()) / 10.0
                f[11] = _num(state.get("divinations_left")) / 6.0
                f[20] = x / 10.0
                f[21] = y / 10.0
    elif d == "bundle_select":
        for k in range(len(state.get("bundles") or []) or 1):
            b.add("choice_other", "bundle", str(k), key=("bundle", k))

    b.add("ctx", "room", ctx.get("room_type") or "?")
    b.add("ctx", "boss", (ctx.get("boss") or {}).get("id") or "?")
    if d == "event_choice":
        b.add("ctx", "eventname", state.get("event_name") or "?")
    for p in player.get("potions") or []:
        b.add("potion", "potion", p.get("name") or "?", key=("potion", p.get("index")))
    for e in state.get("enemies") or []:
        if _num(e.get("hp")) <= 0:
            continue
        for it in e.get("intents") or []:
            f = b.add("intent", "intent", it.get("type") or "?")
            if f is not None:
                f[15] = (_num(it.get("total_damage")) or _num(it.get("damage"))) / 30.0
                f[16] = _num(it.get("hits")) / 5.0
                f[20] = _num(e.get("index")) / 10.0
        for pw in e.get("powers") or []:
            f = b.add("epower", "power", pw.get("name") or "?")
            if f is not None:
                f[11] = _num(pw.get("amount")) / 10.0
                f[20] = _num(e.get("index")) / 10.0
    for pw in state.get("player_powers") or []:
        f = b.add("ppower", "power", pw.get("name") or "?")
        if f is not None:
            f[11] = _num(pw.get("amount")) / 10.0
    for r in player.get("relics") or []:
        b.add("relic", "relic", r.get("name") or "?")
    for c in player.get("deck") or []:
        b.card("deck", c)

    gl = np.zeros(N_GLOB, dtype=np.float32)
    gl[DI.get(d, DI["unknown"])] = 1.0
    act = int(ctx.get("act") or 1)
    gl[10 + min(max(act, 1), 3) - 1] = 1.0
    hp, mhp, blk = (
        _num(player.get("hp")),
        max(_num(player.get("max_hp")), 1.0),
        _num(player.get("block")),
    )
    gl[13] = _num(ctx.get("floor")) / 17.0
    gl[14] = hp / 100.0
    gl[15] = mhp / 100.0
    gl[16] = hp / mhp
    gl[17] = blk / 30.0
    gl[18] = gold / 300.0
    gl[19] = _num(state.get("energy")) / 3.0
    gl[20] = _num(state.get("max_energy")) / 3.0
    gl[21] = _num(state.get("round")) / 10.0
    gl[22] = _num(player.get("deck_size")) / 30.0
    gl[23] = _num(state.get("draw_pile_count")) / 20.0
    gl[24] = _num(state.get("discard_pile_count")) / 20.0
    gl[25] = incoming / 30.0
    gl[26] = max(incoming - blk, 0.0) / 30.0
    gl[27] = 1.0 if incoming - blk >= hp and incoming > 0 else 0.0
    gl[28] = len(player.get("potions") or []) / 3.0
    gl[29] = _num(state.get("min_select")) / 3.0
    gl[30] = _num(state.get("max_select")) / 3.0
    gl[31] = _num(state.get("card_removal_cost")) / 200.0
    gl[32] = float(ascension) / 10.0

    at = np.zeros(A_MAX, dtype=np.int64)
    asub = np.full(A_MAX, L_MAX, dtype=np.int64)
    atar = np.full(A_MAX, L_MAX, dtype=np.int64)
    am = np.zeros(A_MAX, dtype=bool)
    for k, a in enumerate(acts[:A_MAX]):
        name = a["action"]
        args = a.get("args") or {}
        at[k] = AI[name]
        am[k] = True
        s = t = None
        if name == "play_card":
            s = b.ref.get(("hand", args.get("card_index")))
            t = b.ref.get(("enemy", args.get("target_index")))
        elif name == "use_potion":
            s = b.ref.get(("potion", args.get("potion_index")))
            t = b.ref.get(("enemy", args.get("target_index")))
        elif name == "select_map_node":
            s = b.ref.get(("map", args.get("col"), args.get("row")))
        elif name == "choose_option":
            s = b.ref.get(("opt", args.get("option_index")))
        elif name in ("select_card_reward", "buy_card"):
            s = b.ref.get(("card", args.get("card_index")))
        elif name == "select_cards":
            ind = str(args.get("indices", ""))
            if ind.isdigit():
                s = b.ref.get(("card", int(ind)))
        elif name == "buy_relic":
            s = b.ref.get(("shop_relic", args.get("relic_index")))
        elif name == "buy_potion":
            s = b.ref.get(("shop_potion", args.get("potion_index")))
        elif name == "select_bundle":
            s = b.ref.get(("bundle", args.get("bundle_index")))
        elif name == "crystal_click":
            s = b.ref.get(("crystal", args.get("x"), args.get("y")))
        if s is not None:
            asub[k] = s
        if t is not None:
            atar[k] = t
    np.clip(np.nan_to_num(b.f, copy=False), -5.0, 5.0, out=b.f)
    np.clip(np.nan_to_num(gl, copy=False), -5.0, 5.0, out=gl)
    return {
        "tg": b.g,
        "ti": b.i,
        "tf": b.f,
        "gl": gl,
        "at": at,
        "asub": asub,
        "atar": atar,
        "am": am,
    }


OBS_KEYS = ["tg", "ti", "tf", "gl", "at", "asub", "atar", "am"]
