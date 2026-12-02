# -*- coding: utf-8 -*-
"""Per-run action trace of a standalone evaluation run (eval_ckpt2.py --trace_dir).

A trace file is JSON lines:
  line 1   {"header": {...}}  character, ascension, seed, game version, engine build md5s, checkpoint
  line 2.. one line per engine command, in the order sent: step 0 is start_run, every later line is one
           "action" command (also the rare commands the engine rejected, "err": true, which the eval protocol
           then bans and replaces; they are kept so a replay sends exactly the same command stream).
           Fields: s (index), act, floor, room (engine room_type), dec (decision type of the state the command
           answers), cmd (exact command object sent), h (sha1 of the engine response, canonical JSON),
           p (player summary of the state the command answers), deck (card list, only when it changed),
           st (compact human-readable state), a (human-readable action)
  last     {"end": {...}}     the run's eval record (status, victory, depth, ...)
Only fields shown to the player are described. The description is derived from the same state the policy saw.
"""

import hashlib
import json


def state_hash(resp):
    return hashlib.sha1(
        json.dumps(resp, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:20]


def card_name(c):
    if not c:
        return "?"
    n = c.get("name") or c.get("id") or "?"
    return n + ("+" if c.get("upgraded") else "")


def intent_str(it):
    t = it.get("type") or "?"
    dmg = it.get("damage")
    hits = it.get("hits") or it.get("repeat") or it.get("hit_count")
    s = t
    if dmg is not None:
        s += " %s" % dmg + ("x%s" % hits if hits and hits != 1 else "")
    extra = {
        k: v
        for k, v in it.items()
        if k not in ("type", "damage", "hits", "repeat", "hit_count")
        and v not in (None, False)
    }
    if extra:
        s += " " + ",".join("%s=%s" % kv for kv in sorted(extra.items()))
    return s


def power_str(ps):
    out = []
    for p in ps or []:
        n = p.get("name") or p.get("id") or "?"
        a = p.get("amount")
        out.append(n + ("" if a in (None, 0) else " %s" % a))
    return out


def player_summary(st):
    pl = st.get("player") or {}
    return {
        "hp": pl.get("hp"),
        "max_hp": pl.get("max_hp"),
        "gold": pl.get("gold"),
        "block": pl.get("block"),
        "relics": [r.get("name") for r in pl.get("relics") or []],
        "potions": [p.get("name") for p in pl.get("potions") or []],
    }


def deck_list(st):
    return [card_name(c) for c in ((st.get("player") or {}).get("deck") or [])]


def _enemy(st, idx):
    for e in st.get("enemies") or []:
        if e.get("index") == idx:
            return e
    return None


def _enemy_name(st, idx):
    """Enemy name for a target; '(n-th)' added when several enemies share the name (n counts left to right)."""
    e = _enemy(st, idx)
    if e is None:
        return "enemy %s" % idx
    same = [x.get("index") for x in st.get("enemies") or [] if x.get("name") == e.get("name")]
    return e.get("name") + (" (%d of %d)" % (same.index(idx) + 1, len(same)) if len(same) > 1 else "")


def _by_index(items, idx):
    for x in items or []:
        if x.get("index") == idx:
            return x
    return None


def describe_state(st):
    d = st.get("decision", "")
    out = {}
    if d == "combat_play":
        out["turn"] = st.get("round")
        out["energy"] = "%s/%s" % (st.get("energy"), st.get("max_energy"))
        out["hand"] = [card_name(c) for c in st.get("hand") or []]
        out["enemies"] = [
            {
                "i": e.get("index"),
                "name": e.get("name"),
                "hp": e.get("hp"),
                "max_hp": e.get("max_hp"),
                "block": e.get("block"),
                "intent": [intent_str(i) for i in e.get("intents") or []],
                "powers": power_str(e.get("powers")),
            }
            for e in st.get("enemies") or []
        ]
        out["powers"] = power_str(st.get("player_powers"))
        out["piles"] = {
            "draw": st.get("draw_pile_count"),
            "discard": st.get("discard_pile_count"),
            "exhaust": st.get("exhaust_pile_count"),
        }
    elif d == "map_select":
        out["options"] = [
            "(%s,%s) %s" % (c.get("col"), c.get("row"), c.get("type"))
            for c in st.get("choices") or []
        ]
    elif d == "card_reward":
        out["options"] = [card_name(c) for c in st.get("cards") or []]
    elif d == "card_select":
        out["options"] = [card_name(c) for c in st.get("cards") or []]
        out["select"] = "%s-%s" % (st.get("min_select"), st.get("max_select"))
        if st.get("prompt"):
            out["prompt"] = st.get("prompt")
    elif d == "event_choice":
        out["event"] = st.get("event_name")
        out["options"] = [
            (o.get("title") or o.get("text_key") or "?")
            + (" [locked]" if o.get("is_locked") else "")
            for o in st.get("options") or []
        ]
    elif d == "rest_site":
        out["options"] = [
            (o.get("option_id") or o.get("name") or "?")
            + ("" if o.get("is_enabled", True) else " [disabled]")
            for o in st.get("options") or []
        ]
    elif d == "shop":
        out["cards"] = [
            "%s %sg%s"
            % (c.get("name"), c.get("cost"), "" if c.get("is_stocked") else " [sold]")
            for c in st.get("cards") or []
        ]
        out["relics"] = [
            "%s %sg%s"
            % (r.get("name"), r.get("cost"), "" if r.get("is_stocked") else " [sold]")
            for r in st.get("relics") or []
        ]
        out["potions"] = [
            "%s %sg%s"
            % (p.get("name"), p.get("cost"), "" if p.get("is_stocked") else " [sold]")
            for p in st.get("potions") or []
        ]
        if st.get("card_removal_available"):
            out["removal"] = st.get("card_removal_cost")
    elif d == "bundle_select":
        out["options"] = [
            [card_name(c) for c in (b.get("cards") if isinstance(b, dict) else b) or []]
            for b in st.get("bundles") or []
        ]
    elif d == "game_over":
        out["victory"] = bool(st.get("victory"))
    return out


def describe_action(st, cmd):
    """Player-language description of command `cmd` sent in state `st`."""
    a = cmd.get("action")
    g = cmd.get("args") or {}
    pl = st.get("player") or {}
    if a == "play_card":
        c = _by_index(st.get("hand"), g.get("card_index"))
        s = "play %s" % card_name(c)
        if "target_index" in g:
            s += " on %s" % _enemy_name(st, g["target_index"])
        return s
    if a == "end_turn":
        return "end turn"
    if a == "use_potion":
        p = _by_index(pl.get("potions"), g.get("potion_index"))
        s = "use potion %s" % ((p or {}).get("name") or g.get("potion_index"))
        if "target_index" in g:
            s += " on %s" % _enemy_name(st, g["target_index"])
        return s
    if a == "discard_potion":
        p = _by_index(pl.get("potions"), g.get("potion_index"))
        return "discard potion %s" % ((p or {}).get("name") or g.get("potion_index"))
    if a == "select_map_node":
        t = "?"
        for c in st.get("choices") or []:
            if c.get("col") == g.get("col") and c.get("row") == g.get("row"):
                t = c.get("type")
        return "go to %s at column %s, row %s" % (t, g.get("col"), g.get("row"))
    if a == "select_card_reward":
        return "take card %s" % card_name(
            _by_index(st.get("cards"), g.get("card_index"))
        )
    if a == "skip_card_reward":
        return "skip the card reward"
    if a == "choose_option":
        o = _by_index(st.get("options"), g.get("option_index"))
        if st.get("decision") == "rest_site":
            return "rest site: %s" % (
                (o or {}).get("option_id")
                or (o or {}).get("name")
                or g.get("option_index")
            )
        return "choose option '%s'" % (
            (o or {}).get("title") or (o or {}).get("text_key") or g.get("option_index")
        )
    if a == "select_cards":
        idx = [int(x) for x in str(g.get("indices", "")).split(",") if x != ""]
        return "select %s" % ", ".join(
            card_name(_by_index(st.get("cards"), i)) for i in idx
        )
    if a == "skip_select":
        return "skip the card selection"
    if a == "select_bundle":
        return "choose bundle %s" % (int(g.get("bundle_index", 0)) + 1)
    if a == "buy_card":
        c = _by_index(st.get("cards"), g.get("card_index")) or {}
        return "buy card %s (%sg)" % (c.get("name"), c.get("cost"))
    if a == "buy_relic":
        r = _by_index(st.get("relics"), g.get("relic_index")) or {}
        return "buy relic %s (%sg)" % (r.get("name"), r.get("cost"))
    if a == "buy_potion":
        p = _by_index(st.get("potions"), g.get("potion_index")) or {}
        return "buy potion %s (%sg)" % (p.get("name"), p.get("cost"))
    if a == "remove_card":
        return "pay for card removal (%sg)" % st.get("card_removal_cost")
    if a == "leave_room":
        return "leave"
    if a == "proceed":
        return "proceed"
    if a == "crystal_click":
        return "crystal sphere: reveal cell (%s,%s) with the %s tool" % (
            g.get("x"),
            g.get("y"),
            g.get("tool"),
        )
    return json.dumps(cmd)


class TraceRec:
    """Collects the trace lines of one run in memory; `lines()` returns them for writing."""

    def __init__(self, header):
        self.header = header
        self.rows = []
        self.last_deck = None

    def _row(self, st, cmd, resp):
        ctx = st.get("context") or {} if st else {}
        r = {
            "s": len(self.rows),
            "act": ctx.get("act"),
            "floor": ctx.get("floor"),
            "room": ctx.get("room_type"),
            "dec": (st or {}).get("decision"),
            "cmd": cmd,
            "h": state_hash(resp),
        }
        if resp.get("type") == "error":
            r["err"] = True
            r["err_msg"] = str(resp.get("message") or resp.get("error") or "")[:200]
        if st:
            r["p"] = player_summary(st)
            dk = deck_list(st)
            if dk != self.last_deck:
                r["deck"] = dk
                self.last_deck = dk
            r["st"] = describe_state(st)
            r["a"] = describe_action(st, cmd)
        return r

    def start(self, cmd, resp):
        self.rows = []
        self.last_deck = None
        self.rows.append(self._row(None, cmd, resp))
        self.rows[-1]["a"] = "start run"

    def step(self, st, cmd, resp):
        self.rows.append(self._row(st, cmd, resp))

    def lines(self, end, final_state=None):
        out = [{"header": self.header}] + self.rows
        fin = {"end": end}
        if final_state is not None:
            ctx = final_state.get("context") or {}
            fin["final"] = {
                "act": ctx.get("act"),
                "floor": ctx.get("floor"),
                "room": ctx.get("room_type"),
                "dec": final_state.get("decision"),
                "victory": bool(final_state.get("victory")),
                "p": player_summary(final_state),
                "deck": deck_list(final_state),
            }
        out.append(fin)
        return out
