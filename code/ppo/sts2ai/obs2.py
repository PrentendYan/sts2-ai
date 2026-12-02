# -*- coding: utf-8 -*-
"""Observation v2: v1 tokens + the pile contents a player can open on screen (draw / discard / exhaust),
card keywords, multiplicity, relic counters. Needs an engine started with STS2_V2_STATE=1 (sts2-cli-v2).

Same keys and action indexing as obs.encode (subject / target token index, L_MAX2 = "none").
Pile and deck cards are merged into one token per distinct card with a count feature; the draw pile
arrives from the engine sorted by content (draw order hidden), and merging makes the encoding
independent of pile order anyway. Hand cards stay one token each (actions refer to them).
"""

import hashlib
import os

import numpy as np

from sts2ai.obs import AI, CARD_TYPES, DI, GROUPS, N_BUCKET, RARITY, _num, hid
from sts2ai.obs_rules import F_RA, F_RE, N_RG, RULE_KEYS, encode_rules

L_MAX2 = int(os.environ.get("STS2_LMAX2") or 128)  # token cap; STS2_LMAX2 (e.g. 192, as the paper) read at import
A_MAX2 = 96
F_TOK2 = 32
N_GLOB2 = 37
GROUPS2 = GROUPS + ["draw", "discard", "exhaust"]
G2 = len(GROUPS2)
GI2 = {g: i for i, g in enumerate(GROUPS2)}
KW = {"Exhaust": 23, "Ethereal": 24, "Innate": 25, "Retain": 26, "Unplayable": 27}
N_BUCKET2 = 4096  # second hash table size; ti = hid(kind, name) * N_BUCKET2 + hid_b(kind, name)
_hcache2 = {}


def hid_b(kind, name):
    """Second, independent id hash (md5; crc32 with a salt is affine in crc32 and would collide together)."""
    k = (kind, name)
    v = _hcache2.get(k)
    if v is None:
        dg = hashlib.md5(("v2b|%s:%s" % (kind, name)).encode("utf-8")).digest()
        v = int.from_bytes(dg[:4], "little") % N_BUCKET2
        _hcache2[k] = v
    return v


def hid2(kind, name):
    """Pair of hashes packed in one int64; the net sums one embedding per hash, so two names share an
    embedding only if both hashes collide. Deterministic across processes; unseen names just hash."""
    return hid(kind, name) * N_BUCKET2 + hid_b(kind, name)


assert N_BUCKET * N_BUCKET2 < 2**62
CHARS = ["ironclad", "silent", "defect", "regent", "necrobinder", "fool"]  # id = index + 1; 0 = unknown
N_CHAR = len(CHARS) + 1


def char_id(state):
    """Character of the run from the visible player name (e.g. "The Ironclad"); unknown -> 0."""
    name = str((state.get("player") or {}).get("name") or "").lower()
    return next((k + 1 for k, c in enumerate(CHARS) if c in name), 0)


OBS_KEYS2 = ["tg", "ti", "tf", "gl", "at", "asub", "atar", "am", "ch"]
OBS_SPEC2 = {
    "tg": ((L_MAX2,), np.int64),
    "ti": ((L_MAX2,), np.int64),
    "tf": ((L_MAX2, F_TOK2), np.float32),
    "gl": ((N_GLOB2,), np.float32),
    "at": ((A_MAX2,), np.int64),
    "asub": ((A_MAX2,), np.int64),
    "atar": ((A_MAX2,), np.int64),
    "am": ((A_MAX2,), np.bool_),
    "ch": ((), np.int64),
}
RULES_SPEC = {
    "ra": ((A_MAX2, F_RA), np.float32),
    "re": ((L_MAX2, F_RE), np.float32),
    "rg": ((N_RG,), np.float32),
}
RULES = False


def enable_rules():
    """Rule-aware features on (obs_rules): appended to OBS_KEYS2 / OBS_SPEC2 in place, so every module that imported
    them (shared-memory specs, search rows, eval) sees the widened layout. Call before any buffer is allocated or
    process forked; the env var carries it to processes that import obs2 afresh. Idempotent."""
    global RULES
    os.environ["STS2_OBS_RULES"] = "1"
    if RULES:
        return
    RULES = True
    OBS_KEYS2.extend(RULE_KEYS)
    OBS_SPEC2.update(RULES_SPEC)


if os.environ.get("STS2_OBS_RULES") == "1":
    enable_rules()


class _Builder2:
    def __init__(self):
        self.g = np.full(L_MAX2, G2, dtype=np.int64)
        self.i = np.zeros(L_MAX2, dtype=np.int64)
        self.f = np.zeros((L_MAX2, F_TOK2), dtype=np.float32)
        self.n = 0
        self.ref = {}

    def add(self, group, kind, name, key=None):
        if self.n >= L_MAX2:
            return None
        k = self.n
        self.n += 1
        self.g[k] = GI2[group]
        self.i[k] = hid2(kind, name)
        if key is not None:
            self.ref[key] = k
        return self.f[k]

    def card(self, group, c, key=None, price=None, gold=0.0, count=1):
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
        f[11] = _num(c.get("star_cost")) / 3.0
        f[21] = _num(st.get("hitcount")) / 5.0
        if price is not None:
            f[18] = _num(price) / 200.0
            f[19] = 1.0 if _num(price) <= gold else 0.0
        if "index" in c:
            f[20] = _num(c.get("index")) / 10.0
        f[22] = count / 4.0
        for kw in c.get("keywords") or []:
            f[KW.get(kw, 28)] = 1.0
        if c.get("enchantment") or c.get("affliction"):
            f[31] = 1.0

    def pile(self, group, cards):
        """One token per distinct card; order of `cards` does not matter."""
        cnt, first = {}, {}
        for c in cards or []:
            st = c.get("stats") or {}
            k = (
                c.get("name") or c.get("id"),
                bool(c.get("upgraded")),
                c.get("cost"),
                c.get("type"),
                _num(st.get("damage")),
                _num(st.get("block")),
                tuple(sorted(c.get("keywords") or [])),
                c.get("enchantment"),
                c.get("affliction"),
            )
            cnt[k] = cnt.get(k, 0) + 1
            first.setdefault(k, c)
        for k in sorted(cnt, key=repr):
            self.card(group, first[k], count=cnt[k])


def encode2(state, acts, ascension=0):
    """Returns dict of numpy arrays for one (state, legal action list); shapes per OBS_SPEC2."""
    b = _Builder2()
    d = state.get("decision", "unknown")
    player = state.get("player") or {}
    gold = _num(player.get("gold"))
    ctx = state.get("context") or {}
    incoming = 0.0
    if d == "combat_play" and "draw_pile" not in state:
        raise RuntimeError(
            "obs2 needs pile contents: run sts2-cli-v2 with STS2_V2_STATE=1"
        )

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
    if d in ("card_reward", "card_select"):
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
    # Character resources (engine fields present only for the character / with STS2_V2_STATE=1).
    for o in state.get("orbs") or []:
        f = b.add("ppower", "orb", o.get("type") or o.get("name") or "?")
        if f is not None:
            f[11] = _num(o.get("passive")) / 10.0
            f[15] = _num(o.get("evoke")) / 30.0
            f[20] = _num(o.get("index")) / 10.0
    if state.get("orb_slots") is not None:
        f = b.add("ppower", "res", "orb_slots")
        if f is not None:
            f[11] = _num(state.get("orb_slots")) / 10.0
            f[12] = max(_num(state.get("orb_slots")) - len(state.get("orbs") or []), 0.0) / 10.0
    if state.get("stars") is not None:
        f = b.add("ppower", "res", "stars")
        if f is not None:
            f[11] = _num(state.get("stars")) / 10.0
    # The Fool (engine "fool" block, v2ff-fool): new tokens only, so other characters encode exactly as before.
    fool = state.get("fool")
    if fool:
        arrows = fool.get("arrows") or []
        f = b.add("ppower", "res", "arrows")
        if f is not None:
            f[11] = _num(fool.get("arrows_ready")) / 5.0
            f[12] = sum(a.get("status") == "Away" for a in arrows) / 5.0
            f[13] = sum(a.get("status") == "Destroyed" for a in arrows) / 5.0
            f[14] = _num(fool.get("arrow_slots")) / 5.0
        for tag in fool.get("melody") or []:
            b.add("ppower", "melody", tag)
        f = b.add("ppower", "res", "melody_cards")
        if f is not None:
            f[11] = _num(fool.get("melody_cards_this_turn")) / 5.0
    for e in state.get("enemies") or []:
        imp = e.get("impaled")
        if imp and _num(e.get("hp")) > 0:
            f = b.add("epower", "res", "impaled_arrows")
            if f is not None:
                f[11] = _num(imp.get("arrows")) / 5.0
                f[12] = _num(imp.get("hits_to_dislodge")) / 3.0
                f[20] = _num(e.get("index")) / 10.0
    osty = state.get("osty")
    allies = ([("osty", osty)] if osty else []) + [("pet", p) for p in state.get("pets") or []]
    for kind, a in allies:
        alive = a.get("alive", True)
        f = b.add("ppower", kind, (a.get("name") or kind) if alive else kind + "_dead")
        if f is not None and alive:
            f[12] = _num(a.get("hp")) / 100.0
            f[13] = _num(a.get("hp")) / max(_num(a.get("max_hp")), 1.0)
            f[14] = _num(a.get("block")) / 30.0
        for pw in a.get("powers") or []:
            f = b.add("ppower", kind + "power", pw.get("name") or "?")
            if f is not None:
                f[11] = _num(pw.get("amount")) / 10.0
    for r in player.get("relics") or []:
        f = b.add("relic", "relic", r.get("name") or "?")
        if f is not None and r.get("counter") is not None:
            f[29] = _num(r.get("counter")) / 10.0
            f[30] = 1.0
        if f is not None and r.get("melted"):
            f[31] = 1.0
    b.pile("draw", state.get("draw_pile"))
    b.pile("discard", state.get("discard_pile"))
    b.pile("exhaust", state.get("exhaust_pile"))
    b.pile("deck", player.get("deck"))

    gl = np.zeros(N_GLOB2, dtype=np.float32)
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
    gl[33] = _num(state.get("exhaust_pile_count")) / 20.0
    slots = _num(player.get("potion_slots"))
    gl[34] = slots / 3.0
    gl[35] = max(slots - len(player.get("potions") or []), 0.0) / 3.0
    gl[36] = min(b.n, L_MAX2) / 128.0  # fixed scale: a larger STS2_LMAX2 leaves states that fit in 128 unchanged

    at = np.zeros(A_MAX2, dtype=np.int64)
    asub = np.full(A_MAX2, L_MAX2, dtype=np.int64)
    atar = np.full(A_MAX2, L_MAX2, dtype=np.int64)
    am = np.zeros(A_MAX2, dtype=bool)
    for k, a in enumerate(acts[:A_MAX2]):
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
    out = {
        "tg": b.g,
        "ti": b.i,
        "tf": b.f,
        "gl": gl,
        "at": at,
        "asub": asub,
        "atar": atar,
        "am": am,
        "ch": np.array(char_id(state), dtype=np.int64),
    }
    if RULES:
        for k, v in encode_rules(state, acts, b.ref, L_MAX2, A_MAX2).items():
            out[k] = np.clip(np.nan_to_num(v, copy=False), -5.0, 5.0, out=v)
    return out
