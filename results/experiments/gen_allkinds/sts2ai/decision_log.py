# -*- coding: utf-8 -*-
"""Non-combat decision records (for a later per-option scorer). Pure helpers, no engine / torch.

Seven decision kinds are recorded (ALL_KINDS = KINDS + NEW_KINDS); KINDS keeps the original five:
  card_reward  engine "card_reward" (combat reward or event card reward) and "bundle_select" (pick 1 of N packs)
  shop         engine "shop": buy_card / buy_relic / buy_potion / remove_card / leave_room, one record per purchase
  relic        engine "event_choice" of an Ancient (Neow and act-start ancients: options are relics)
  remove       engine "card_select" right after shop remove_card, or after an event option whose text_key has REMOVE
  event        other engine "event_choice", and "card_select" that follows an event option (multi-level event)
  map          engine "map_select" (next map node); candidates carry the node type and route features computed
               from the full act map (route_features; the map screen shows every node type, its links and the boss)
  rest         engine "rest_site" (rest-site options) and the "card_select" right after a rest-site option
               (Smith: which card to upgrade), source rest_site / rest_card_select
Not recordable as choices: combat reward relics / potions / gold and treasure relics are taken by the engine
automatically (no decision is offered); combat is not recorded.

Only player-visible fields go into a record: visible_view() is a whitelist; find_hidden() lists keys of the raw
state that are known hidden (the engine's "privileged" block with STS2_PRIVILEGED=1) so the report can show them.
One "screen" = consecutive recorded decisions on the same act / floor / family (shop, event, reward) without a
map or combat state in between; records carry screen (per-run counter) and screen_step (0, 1, ...).
"""

import json
import random

KINDS = ("card_reward", "shop", "relic", "remove", "event")
NEW_KINDS = ("map", "rest")
ALL_KINDS = KINDS + NEW_KINDS
FAMILY = {"card_reward": "reward", "shop": "shop", "relic": "event", "event": "event", "map": "map", "rest": "rest"}
# map node types counted by route_features (engine MapPointType names), in this order
ROUTE_TYPES = ("Monster", "Elite", "RestSite", "Shop", "Unknown", "Treasure")
HIDDEN_KEYS = frozenset({"privileged", "rng", "rng_state", "seed", "draw_order"})
# Ancient event ids (text_key prefix "<ID>.pages..."); a room_type of "Ancient" also counts (see is_ancient)
ANCIENT_IDS = frozenset(
    {"NEOW", "PAEL", "TEZCATARA", "OROBAS", "NONUPEIPE", "TANX", "VAKUU", "DARV"}
)

CTX_KEYS = ("act", "act_name", "floor", "room_type")
CARD_KEYS = (
    "id",
    "name",
    "upgraded",
    "cost",
    "type",
    "rarity",
    "enchantment",
    "enchantment_amount",
    "affliction",
    "affliction_amount",
)
RELIC_KEYS = ("name", "counter", "melted", "vars")


def _pick(d, keys):
    return {k: d[k] for k in keys if d.get(k) is not None}


def find_hidden(obj, path=""):
    """Paths of known-hidden keys anywhere in a raw engine state (e.g. "privileged")."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = path + "/" + str(k)
            if k in HIDDEN_KEYS:
                out.append(p)
            else:
                out.extend(find_hidden(v, p))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(find_hidden(v, path + "[]"))
    return sorted(set(out))


def visible_view(state):
    """Player-visible run state from a raw engine state (whitelist; nothing else is copied)."""
    ctx = state.get("context") or {}
    pl = state.get("player") or {}
    v = _pick(ctx, CTX_KEYS)
    boss = ctx.get("boss") or {}
    if boss:
        v["boss"] = _pick(boss, ("id", "name"))  # the act boss is shown on the map
    v.update(_pick(pl, ("hp", "max_hp", "gold", "deck_size", "potion_slots")))
    v["deck"] = [_pick(c, CARD_KEYS) for c in pl.get("deck") or []]
    v["relics"] = [_pick(r, RELIC_KEYS) for r in pl.get("relics") or []]
    v["potions"] = [p.get("name") for p in pl.get("potions") or []]
    return v


def _card_info(c):
    return _pick(
        c, ("id", "name", "upgraded", "cost", "card_cost", "type", "rarity", "on_sale")
    )


def candidates(state, acts, full_map=None):
    """One entry per legal action (same order as the policy's action list). full_map: the engine's get_map
    answer at a map_select (adds route features per map node), else None."""
    d = state.get("decision")
    cards = {c.get("index"): c for c in state.get("cards") or []}
    relics = {r.get("index"): r for r in state.get("relics") or []}
    pots = {p.get("index"): p for p in state.get("potions") or []}
    opts = {o.get("index"): o for o in state.get("options") or []}
    out = []
    for k, a in enumerate(acts):
        name, args = a["action"], a.get("args") or {}
        c = {"k": k, "action": name}
        if args:
            c["args"] = args
        if name in ("select_card_reward", "buy_card"):
            card = cards.get(args.get("card_index")) or {}
            c.update(opt="card", **_card_info(card))
            if name == "buy_card":
                c["price"] = card.get(
                    "cost"
                )  # shop "cost" is the gold price, "card_cost" the energy cost
                c.pop("cost", None)
        elif name == "buy_relic":
            r = relics.get(args.get("relic_index")) or {}
            c.update(opt="relic", name=r.get("name"), price=r.get("cost"))
        elif name == "buy_potion":
            p = pots.get(args.get("potion_index")) or {}
            c.update(opt="potion", name=p.get("name"), price=p.get("cost"))
        elif name == "remove_card":
            c.update(opt="card_removal", price=state.get("card_removal_cost"))
        elif name in ("skip_card_reward", "skip_select"):
            c["opt"] = "skip"
        elif name == "leave_room":
            c["opt"] = "leave"
        elif name == "select_cards":
            idx = [
                int(x)
                for x in str(args.get("indices", "")).split(",")
                if x.strip().isdigit()
            ]
            c.update(opt="cards", cards=[_card_info(cards.get(i) or {}) for i in idx])
        elif name == "select_bundle":
            b = (state.get("bundles") or [{}] * (args.get("bundle_index", 0) + 1))[
                args.get("bundle_index", 0)
            ]
            c.update(
                opt="bundle",
                cards=[_card_info(x) for x in (b or {}).get("cards") or []],
            )
        elif name == "select_map_node":
            node = next((x for x in state.get("choices") or []
                         if x.get("col") == args.get("col") and x.get("row") == args.get("row")), {})
            c.update(opt="map_node", type=node.get("type"), col=args.get("col"), row=args.get("row"))
            if full_map is not None:
                c["route"] = route_features(full_map, args.get("col"), args.get("row"))
        elif name == "choose_option" and d == "rest_site":
            o = opts.get(args.get("option_index")) or {}
            c.update(opt="rest_option", option_id=o.get("option_id"), name=o.get("name"))
        elif name == "choose_option" and d == "event_choice":
            o = opts.get(args.get("option_index")) or {}
            c.update(opt="option", text_key=o.get("text_key"), title=o.get("title"))
            if o.get("vars"):
                c["vars"] = o.get("vars")
        else:
            c["opt"] = "other"
        out.append(c)
    return out


def event_options(state):
    """Every option shown on an event screen (also locked / not offered ones), with its text_key even when the
    title still carries unresolved placeholders; offered = it is a legal choose_option (see actions.py)."""
    from sts2ai.actions import BLOCKED_EVENT_OPTIONS

    out = []
    for o in state.get("options") or []:
        e = _pick(o, ("index", "text_key", "title", "vars", "is_locked"))
        e["offered"] = not o.get("is_locked") and o.get("text_key") not in BLOCKED_EVENT_OPTIONS
        out.append(e)
    return out


def rest_options(state):
    """Every option shown at a rest site (also disabled ones, which the game shows greyed out)."""
    return [_pick(o, ("index", "option_id", "name", "is_enabled")) for o in state.get("options") or []]


def map_nodes(full_map):
    """{(col, row): (type, [(col, row) children])} of an engine get_map answer (rows + boss)."""
    nodes = {}
    for row in (full_map or {}).get("rows") or []:
        for n in row:
            nodes[(n.get("col"), n.get("row"))] = (
                n.get("type"), [(ch.get("col"), ch.get("row")) for ch in n.get("children") or []])
    b = (full_map or {}).get("boss") or {}
    if b.get("col") is not None and (b.get("col"), b.get("row")) not in nodes:
        nodes[(b.get("col"), b.get("row"))] = (b.get("type") or "Boss", [])
    return nodes


def map_compact(full_map):
    """Compact player-visible act map: nodes [[col, row, type, [[ccol, crow], ...]], ...] (rows in order, boss
    last), current [col, row] or None. Only node types / links / the current node: what the map screen shows."""
    nodes = [[k[0], k[1], t, [list(c) for c in ch]] for k, (t, ch) in map_nodes(full_map).items()]
    cur = (full_map or {}).get("current_coord")
    return {"nodes": nodes, "current": [cur.get("col"), cur.get("row")] if cur else None}


def route_features(full_map, col, row):
    """Route summary from map node (col, row) to the end of the act map, over every path (node itself included):
    rows = nodes on the longest path, paths = number of distinct paths (capped 10**6), and per ROUTE_TYPES type
    min / max = fewest / most nodes of that type on one path, first = fewest steps to the first node of that type
    (0 = this node, None = unreachable), reach = distinct reachable nodes of that type. None when the node is not
    on the map."""
    nodes = map_nodes(full_map)
    if (col, row) not in nodes:
        return None
    T = len(ROUTE_TYPES)
    memo, reach_memo = {}, {}

    def go(k):
        if k in memo:
            return memo[k]
        t, ch = nodes.get(k, (None, []))
        ch = [c for c in ch if c in nodes]
        own = [1 if t == x else 0 for x in ROUTE_TYPES]
        if not ch:
            r = {"rows": 1, "paths": 1, "min": own, "max": own,
                 "first": [0 if o else None for o in own]}
        else:
            sub = [go(c) for c in ch]
            first = []
            for i in range(T):
                if own[i]:
                    first.append(0)
                else:
                    f = [s["first"][i] for s in sub if s["first"][i] is not None]
                    first.append(min(f) + 1 if f else None)
            r = {"rows": 1 + max(s["rows"] for s in sub),
                 "paths": min(sum(s["paths"] for s in sub), 10 ** 6),
                 "min": [own[i] + min(s["min"][i] for s in sub) for i in range(T)],
                 "max": [own[i] + max(s["max"][i] for s in sub) for i in range(T)],
                 "first": first}
        memo[k] = r
        return r

    def reach(k):
        if k not in reach_memo:
            s = {k}
            for c in nodes.get(k, (None, []))[1]:
                if c in nodes:
                    s |= reach(c)
            reach_memo[k] = frozenset(s)
        return reach_memo[k]

    r = dict(go((col, row)))
    rs = reach((col, row))
    r["reach"] = [sum(1 for k in rs if nodes[k][0] == x) for x in ROUTE_TYPES]
    return r


def drop_ancient_bypass(state, acts):
    """At an act-start map_select that offers the act's Ancient start node, only that node is legal: the engine also
    offers the start node's children (skipping the Ancient), which the real game does not allow. Other states and
    action lists are returned unchanged."""
    if state.get("decision") != "map_select":
        return acts
    anc = {(c.get("col"), c.get("row")) for c in state.get("choices") or [] if c.get("type") == "Ancient"}
    if not anc:
        return acts
    keep = [a for a in acts if a.get("action") != "select_map_node"
            or ((a.get("args") or {}).get("col"), (a.get("args") or {}).get("row")) in anc]
    return keep or acts


def is_ancient(state):
    ctx = state.get("context") or {}
    if str(ctx.get("room_type") or "").lower() == "ancient":
        return True
    if ctx.get("floor") == 1 and state.get("decision") == "event_choice":
        return True  # act floor 1 is the act's ancient (Neow in act 1)
    for o in state.get("options") or []:
        if str(o.get("text_key") or "").split(".", 1)[0] in ANCIENT_IDS:
            return True
    return False


def classify(state, prev):
    """(kind, source) for a decision state, or (None, None) when it is not one of the seven kinds.
    prev: {"dec", "action", "text_key", "kind"} of the last accepted step (None at run start)."""
    d = state.get("decision")
    prev = prev or {}
    if d == "card_reward":
        return "card_reward", "event" if state.get("from_event") else "reward"
    if d == "bundle_select":
        return "card_reward", "bundle"
    if d == "shop":
        return "shop", "shop"
    if d == "event_choice":
        return ("relic", "ancient") if is_ancient(state) else ("event", "event")
    if d == "map_select":
        return "map", "map"
    if d == "rest_site":
        return "rest", "rest_site"
    if d == "card_select":
        if prev.get("dec") == "rest_site":
            return "rest", "rest_card_select"
        if prev.get("action") == "remove_card":
            return "remove", "shop"
        if prev.get("dec") in ("event_choice", "card_select") and prev.get("kind") in (
            "event",
            "relic",
            "remove",
        ):
            if (
                "REMOVE" in str(prev.get("text_key") or "").upper()
                or prev.get("kind") == "remove"
            ):
                return "remove", "event"
            return "event", "event_card_select"
    return None, None


def family(kind, source):
    if kind == "remove":
        return "shop" if source == "shop" else "event"  # event / event_deck_shrink
    return FAMILY[kind]


def explore_pick(rng, n, eps):
    """Uniform random index in [0, n) with probability eps (n > 1), else None (follow the policy)."""
    if n > 1 and rng.random() < eps:
        return rng.randrange(n)
    return None


class RunLogger:
    """Builds the decision records and the visible path of one run."""

    def __init__(self, run_id, seed, char, asc):
        self.head = {"run_id": run_id, "seed": seed, "char": char, "asc": asc}
        self.path = []  # visited (act, floor, room_type), player-visible history
        self.screen, self.screen_step, self.screen_key = -1, 0, None
        self.records = []
        self.hidden_seen = set()
        self.map_key, self.map_id = None, -1
        self.counts = {k: 0 for k in ALL_KINDS}
        self.forced = {k: 0 for k in ALL_KINDS}

    def on_state(self, state):
        """Every state reached (start state and after every accepted step)."""
        self.hidden_seen.update(find_hidden(state))
        ctx = state.get("context") or {}
        key = (ctx.get("act"), ctx.get("floor"))
        if key[0] is not None and (not self.path or tuple(self.path[-1][:2]) != key):
            self.path.append([key[0], key[1], ctx.get("room_type")])
        if state.get("decision") in ("combat_play", "map_select", "rest_site"):
            self.screen_key = None

    def decision(
        self, state, kind, source, acts, probs, chosen, policy_pick, explore, step, full_map=None
    ):
        ctx = state.get("context") or {}
        key = (ctx.get("act"), ctx.get("floor"), family(kind, source))
        if key != self.screen_key:
            self.screen, self.screen_step, self.screen_key = self.screen + 1, 0, key
        else:
            self.screen_step += 1
        rec = dict(self.head)
        rec.update(
            {
                "act": ctx.get("act"),
                "floor": ctx.get("floor"),
                "kind": kind,
                "source": source,
                "engine_decision": state.get("decision"),
                "screen": self.screen,
                "screen_step": self.screen_step,
                "step": step,
                "visible": visible_view(state),
                "path": [list(p) for p in self.path],
                "candidates": candidates(state, acts, full_map),
                "probs": [round(float(p), 5) for p in probs],
                "chosen": int(chosen),
                "policy_pick": int(policy_pick),
                "explore": bool(explore),
            }
        )
        if state.get("decision") == "event_choice":
            rec["event_name"] = state.get("event_name")
            rec["options_all"] = event_options(state)
        if state.get("decision") == "rest_site":
            rec["options_all"] = rest_options(state)
        if full_map is not None:  # the act map is stored once per run until it changes; records point to it
            mc = map_compact(full_map)
            rec["map_pos"] = mc["current"]
            h = json.dumps(mc["nodes"], separators=(",", ":"))
            if h != self.map_key:
                self.map_key, self.map_id = h, self.map_id + 1
                rec["map"] = mc["nodes"]
            rec["map_id"] = self.map_id
        if state.get("gold_earned") is not None:
            rec["gold_earned"] = state.get("gold_earned")  # shown on the reward screen
        if state.get("decision") == "card_select":
            rec["min_select"], rec["max_select"] = (
                state.get("min_select"),
                state.get("max_select"),
            )
        self.records.append(rec)
        self.counts[kind] += 1
        return rec

    def after(self, rec, nxt):
        """Visible outcome of a recorded card_select (the state right after it): deck_delta = deck size change.
        An event card selection that shrank the deck is relabelled remove (event removals carry no flag)."""
        if rec["engine_decision"] != "card_select":
            return
        n1 = (nxt.get("player") or {}).get("deck_size")
        n0 = rec["visible"].get("deck_size")
        rec["deck_delta"] = n1 - n0 if n1 is not None and n0 is not None else None
        if rec["source"] == "event_card_select" and (rec["deck_delta"] or 0) < 0:
            self.counts[rec["kind"]] -= 1
            rec["kind"], rec["source"] = "remove", "event_deck_shrink"
            self.counts["remove"] += 1


def run_record(logger, info, death, secs, steps, last_state):
    """End-of-run record. abnormal = any status other than ok (engine crash / timeout / error loop / repeat loop /
    max steps / worker exception); such runs are written to separate files by the runner."""
    st = last_state or {}
    status = info.get("status", "crash:unknown")
    rec = dict(logger.head)
    rec.update(
        {
            "status": status,
            "abnormal": status != "ok",
            "victory": bool(info.get("victory")),
            "end_kind": death.get("end_kind", "abnormal")
            if status == "ok"
            else "abnormal",
            "end_act": death.get("end_act"),
            "end_floor": death.get("end_floor"),
            "end_room": death.get("end_room"),
            "end_room_raw": death.get("end_room_raw"),
            "lc_encounter": death.get("lc_encounter"),
            "steps": steps,
            "secs": round(secs, 1),
            "n_decisions": dict(logger.counts),
            "n_forced": dict(logger.forced),
            "hidden_keys_seen": sorted(logger.hidden_seen),
            "final_hp": (st.get("player") or {}).get("hp"),
        }
    )
    return rec


def run_rng(seed, char, salt=0):
    return random.Random("%s|%s|%d" % (seed, char, salt))
