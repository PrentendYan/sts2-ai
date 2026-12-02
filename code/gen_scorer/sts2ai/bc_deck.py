# -*- coding: utf-8 -*-
"""Supervised deck-building decision examples from community run records (auxiliary BC data).

Each example = a decision state in the JSON shape our engine emits (STS2_V2_STATE=1, STS2_COMPACT_STATE=1),
the legal action list (actions.legal_actions), the index of the option the player took, and metadata.
Only what the player could see at that moment enters the state; the run outcome is metadata only.

Decision types produced:
  card_reward  combat-room card rewards (pick or skip); exact option list from the record.
  ancient      Neow / act ancients, emitted as decision "event_choice"; exact option list (ancient_choice).
  rest_site    rest-site option; HEAL / SMITH plus relic-granted options inferred from the records
               (flag options_inferred).
  event        first choice in an event room; alternatives are NOT in the record, the option list is the
               engine localization's option set for that page (flag approx_options; excluded by default).
Not produced: shops (no prices / purchase order recorded), map (no alternatives recorded), relic picks
outside ancients (single-relic rewards are not choices), later event pages (intermediate state unknown).

Build:  python -m sts2ai.bc_deck --runs <file.jsonl.gz> --table <engine_table.json> --out <dir>
Load:   from sts2ai.bc_deck import load_examples, encode_examples
"""

import argparse
import collections
import glob
import gzip
import json
import os
import random

import numpy as np

from sts2ai import rundata as R
from sts2ai.actions import legal_actions
from sts2ai.obs2 import L_MAX2, OBS_KEYS2, encode2

BASE_REST = ("HEAL", "SMITH")
SUBJECT_ACTIONS = ("select_card_reward", "choose_option")


class Builder:
    def __init__(self, table):
        self.t = table
        self.loc = table["loc"]

    # ---- entities ------------------------------------------------------------------------------------
    def _deck_card(self, c, unk):
        e = self.t["cards"].get(c["id"])
        if e is None:
            unk.add(c["id"])
            return {"id": c["id"], "upgraded": c["lvl"] > 0}
        d = {
            "id": e["id"],
            "name": e["name"],
            "cost": e["cost"],
            "type": e["type"],
            "upgraded": c["lvl"] > 0,
            "stats": e.get("stats"),
            "keywords": e.get("keywords"),
        }
        if c["lvl"] > 0:
            self._upgrade(d, e)
        d["after_upgrade"] = None
        if c["ench"]:
            ent = c["ench"].split(".", 1)[-1]
            d["enchantment"] = self.loc["enchantment_titles"].get(ent, ent + ".title")
        return d

    @staticmethod
    def _upgrade(d, e):
        au = e.get("after_upgrade")
        if not au:
            return
        d["cost"] = au.get("cost", d["cost"])
        d["stats"] = au.get("stats")
        kws = [
            k
            for k in d.get("keywords") or []
            if k not in (au.get("removed_keywords") or [])
        ]
        kws += [k for k in au.get("added_keywords") or [] if k not in kws]
        d["keywords"] = kws or None

    def _reward_card(self, i, card, unk):
        cid = card.get("id")
        e = self.t["cards"].get(cid)
        if e is None:
            unk.add(cid)
            return {"index": i, "id": cid}
        d = {
            "index": i,
            "id": e["id"],
            "name": e["name"],
            "cost": e["cost"],
            "type": e["type"],
            "rarity": e.get("rarity"),
            "stats": e.get("stats"),
            "keywords": e.get("keywords"),
        }
        if int(card.get("current_upgrade_level") or 0) > 0:
            self._upgrade(d, e)
        d["after_upgrade"] = None
        return d

    def _relic(self, rid, unk, flags):
        e = self.t["relics"].get(rid)
        if e is None:
            unk.add(rid)
            return {"name": rid}
        if e.get("counter") is not None:
            flags.add("relic_counter_unknown")
        return {"name": e["name"], "vars": e.get("vars"), "counter": None}

    def _potion(self, i, pid, unk):
        e = self.t["potions"].get(pid)
        if e is None:
            unk.add(pid)
            return {"index": i, "name": pid}
        return {
            "index": i,
            "name": e["name"],
            "vars": e.get("vars"),
            "target_type": e.get("target_type"),
        }

    def _boss(self, entry):
        key = entry[:-5] if entry.endswith("_BOSS") else entry
        if key == "THE_KIN":
            key = "KIN_PRIEST"
        names = self.loc["monster_names"]
        name = names.get(key)
        if name is None and "_" in key:
            name = names.get(key[: key.rfind("_")])
        return {"id": entry, "name": name or key + ".name"}

    # ---- state ---------------------------------------------------------------------------------------
    def player(self, ps, start_name, unk, flags):
        deck = [self._deck_card(c, unk) for c in ps["deck"]]
        return {
            "name": start_name,
            "hp": ps["hp"],
            "max_hp": ps["max_hp"],
            "block": 0,
            "gold": ps["gold"],
            "relics": [self._relic(rid, unk, flags) for rid, _ in ps["relics"]],
            "potions": [self._potion(i, p, unk) for i, p in enumerate(ps["potions"])],
            "deck_size": len(deck),
            "deck": deck,
        }

    def context(self, run, fl, bosses, flags):
        acts = run.get("acts") or []
        act_entry = (
            acts[fl["act"] - 1].split(".", 1)[-1] if len(acts) >= fl["act"] else ""
        )
        ctx = {
            "act": fl["act"],
            "act_name": self.loc["act_titles"].get(act_entry, act_entry + ".title"),
            "floor": fl["act_floor"],
            "room_type": fl["room_type"],
        }
        b = bosses.get(fl["act"])
        if b:
            ctx["boss"] = self._boss(b)
        else:
            flags.add("boss_unknown")
        return ctx


def act_bosses(run):
    """Boss encounter of each act (shown on the map from the act's start, so visible information)."""
    out = {}
    for ai, act in enumerate(run["map_point_history"]):
        for fl in act:
            for rm in fl.get("rooms") or []:
                mid = rm.get("model_id") or ""
                if (
                    rm.get("room_type") == "boss"
                    and mid.startswith("ENCOUNTER.")
                    and ai + 1 not in out
                ):
                    out[ai + 1] = mid.split(".", 1)[1]
    return out


def rest_accumulate(rec, inter, seen):
    """Relic -> extra rest-site option, inferred from the records: intersection of the relics held every time
    a non-HEAL/SMITH option was chosen (accumulated run by run into `inter` / `seen`)."""
    for fl in rec["floors"]:
        for o in fl["stats"].get("rest_site_choices") or []:
            if o in BASE_REST:
                continue
            held = {rid for rid, _ in fl["before"]["relics"]}
            inter[o] = inter[o] & held if o in inter else held
            seen[o] += 1


def rest_resolve(inter):
    return {o: (next(iter(x)) if len(x) == 1 else None) for o, x in inter.items()}


def split_screens(cc):
    """card_choices of one floor -> list of reward screens (3 cards each when several were offered)."""
    n = len(cc)
    if n in (2, 3, 4, 5):
        return [cc]
    if n % 3 == 0:
        scr = [cc[i : i + 3] for i in range(0, n, 3)]
        if all(sum(1 for c in s if c.get("was_picked")) <= 1 for s in scr):
            return scr
    return None


def _ids_of(ps):
    """Card / relic / potion ids of a reconstructed player state (for exclusion lists)."""
    return {c["id"] for c in ps["deck"]} | {rid for rid, _ in ps["relics"]} | set(ps["potions"])


def make_examples(run, rec, b, rest_map, character_name, char_id, changed=frozenset()):
    """All decision examples of one validated run. Returns (examples, skip_counter).
    `changed`: card ids whose definition differs from the engine's build in this run's version: card rewards
    offering one are dropped, other examples whose deck holds one get flag deck_has_changed_card."""
    out, skips = [], collections.Counter()
    bosses = act_bosses(run)
    start_name = b.t["starts"][
        "%s|%d" % (character_name, int(run.get("ascension") or 0))
    ]["player_name"]
    meta0 = {
        "version": run.get("build_id"),
        "character": char_id,
        "ascension": int(run.get("ascension") or 0),
        "win": bool(run.get("win")),
        "run_id": R.run_id(run),
        "game_mode": run.get("game_mode"),
        "potions_verified": bool(rec.get("potions_ok")),
    }

    def emit(kind, state, label, fl, unk, flags, option_ids, ids):
        if changed and kind == "card_reward" and changed & set(option_ids):
            skips["card_reward_offers_changed_card"] += 1
            return
        if changed & {c["id"] for c in state["player"]["deck"]}:
            flags.add("deck_has_changed_card")
        acts = legal_actions(state, random.Random(0))
        meta = dict(
            meta0,
            decision=kind,
            act=fl["act"],
            floor=fl["floor"],
            act_floor=fl["act_floor"],
            unknown=bool(unk),
            unknown_ids=sorted(x for x in unk if x),
            flags=sorted(flags),
            option_ids=option_ids,
            ids=sorted(x for x in ids if x),
        )
        out.append({"state": state, "acts": acts, "label": label, "meta": meta})

    for fl in rec["floors"]:
        s = fl["stats"]
        # card rewards (combat rooms only; event / shop card lists are other decision kinds)
        if s.get("card_choices") and fl["room_type"] in ("Monster", "Elite", "Boss"):
            screens = split_screens(s["card_choices"])
            if screens is None:
                skips["card_reward_ambiguous_screens"] += 1
            else:
                for k, scr in enumerate(screens):
                    unk, flags = set(), set()
                    ps = dict(fl["after"])
                    deck = [dict(c) for c in ps["deck"]]
                    issues = []
                    for later in screens[k:]:
                        for c in later:
                            if c.get("was_picked"):
                                R._take(deck, R._card(c["card"]), issues, "pick")
                    if issues:
                        flags.add("pick_not_in_deck")
                    ps["deck"] = deck
                    if len(screens) > 1:
                        flags.add("multi_screen")
                    cards = [
                        b._reward_card(i, c["card"], unk) for i, c in enumerate(scr)
                    ]
                    state = {
                        "type": "decision",
                        "decision": "card_reward",
                        "context": b.context(run, fl, bosses, flags),
                        "cards": cards,
                        "can_skip": True,
                        "gold_earned": s.get("gold_gained", 0),
                        "player": b.player(ps, start_name, unk, flags),
                    }
                    pick = [i for i, c in enumerate(scr) if c.get("was_picked")]
                    label = pick[0] if pick else len(cards)
                    oids = [c["card"].get("id") for c in scr]
                    emit(
                        "card_reward",
                        state,
                        label,
                        fl,
                        unk,
                        flags,
                        oids,
                        _ids_of(ps) | set(oids),
                    )
        # ancients (Neow and act-start ancients): full option list is recorded
        anc = s.get("ancient_choice") or []
        if fl["type"] == "ancient" and len(anc) >= 2:
            unk, flags = set(), set()
            ev = ((fl["rooms"] or [{}])[0].get("model_id") or "").split(".", 1)[-1]
            ps = dict(fl["before"])
            if fl["floor"] > 1:
                ps["hp"] = min(ps["max_hp"], ps["hp"] + int(s.get("hp_healed") or 0))
                flags.add("act_heal_applied")
            if ev != "NEOW":
                flags.add("ancient_text_key_pattern_unverified")
            opts, oids = [], []
            for i, o in enumerate(anc):
                rid = "RELIC." + str(o.get("TextKey"))
                rel = b.t["relics"].get(rid)
                if rel is None:
                    unk.add(rid)
                opts.append(
                    {
                        "index": i,
                        "title": rel["name"] if rel else rid,
                        "text_key": "%s.pages.INITIAL.options.%s"
                        % (ev, o.get("TextKey")),
                        "is_locked": False,
                        "vars": rel.get("vars") if rel else None,
                    }
                )
                oids.append(rid)
            chosen = [i for i, o in enumerate(anc) if o.get("was_chosen")]
            if len(chosen) != 1:
                skips["ancient_no_single_choice"] += 1
            else:
                fl_ctx = dict(fl, room_type="Event")
                state = {
                    "type": "decision",
                    "decision": "event_choice",
                    "context": b.context(run, fl_ctx, bosses, flags),
                    "event_name": event_name(b, ev),
                    "options": opts,
                    "player": b.player(ps, start_name, unk, flags),
                }
                emit(
                    "ancient",
                    state,
                    chosen[0],
                    fl,
                    unk,
                    flags,
                    oids,
                    _ids_of(ps) | set(oids),
                )
        # rest site
        rsc = s.get("rest_site_choices") or []
        if rsc:
            unk, flags = set(), {"options_inferred"}
            ps = fl["before"]
            held = {rid for rid, _ in ps["relics"]}
            can_smith = any(
                c["lvl"] == 0 and (b.t["cards"].get(c["id"]) or {}).get("after_upgrade")
                for c in ps["deck"]
            )
            ids_opt = ["HEAL", "SMITH"] + sorted(
                o for o, rid in rest_map.items() if rid and rid in held
            )
            if rsc[0] not in ids_opt:
                ids_opt.append(rsc[0])
                flags.add("chosen_option_added")
            if len(rsc) > 1:
                flags.add("multiple_rest_actions")
            opts = [
                {
                    "index": i,
                    "option_id": o,
                    "name": o.title().replace("_", "") + "RestSiteOption",
                    "is_enabled": (can_smith or o == rsc[0]) if o == "SMITH" else True,
                }
                for i, o in enumerate(ids_opt)
            ]
            state = {
                "type": "decision",
                "decision": "rest_site",
                "context": b.context(
                    run, dict(fl, room_type="RestSite"), bosses, flags
                ),
                "options": opts,
                "player": b.player(ps, start_name, unk, flags),
            }
            emit(
                "rest_site",
                state,
                ids_opt.index(rsc[0]),
                fl,
                unk,
                flags,
                ids_opt,
                _ids_of(ps),
            )
        # events: first choice only, option set from the engine localization (approximate)
        evc = s.get("event_choices") or []
        room0 = (fl["rooms"] or [{}])[0]
        if (
            evc
            and fl["type"] != "ancient"
            and room0.get("room_type") == "event"
            and len(fl["rooms"]) == 1
        ):
            t0 = evc[0].get("title") or {}
            key = t0.get("key") or ""
            ev = (room0.get("model_id") or "").split(".", 1)[-1]
            if (
                t0.get("table") != "events"
                or ".pages." not in key
                or not key.endswith(".title")
            ):
                skips["event_unparsed"] += 1
            else:
                tk = key[:-6]
                page = tk.split(".pages.", 1)[1].split(".options.", 1)[0]
                opt_names = b.loc["event_pages"].get("%s|%s" % (ev, page))
                chosen = tk.rsplit(".options.", 1)[1]
                if not opt_names or chosen not in opt_names:
                    skips["event_not_in_engine_loc"] += 1
                else:
                    unk, flags = set(), {"approx_options"}
                    ps = fl["before"]
                    opts = [
                        {
                            "index": i,
                            "title": None,
                            "text_key": "%s.pages.%s.options.%s" % (ev, page, o),
                            "is_locked": False,
                        }
                        for i, o in enumerate(opt_names)
                    ]
                    state = {
                        "type": "decision",
                        "decision": "event_choice",
                        "context": b.context(
                            run, dict(fl, room_type="Event"), bosses, flags
                        ),
                        "event_name": event_name(b, ev),
                        "options": opts,
                        "player": b.player(ps, start_name, unk, flags),
                    }
                    emit(
                        "event",
                        state,
                        opt_names.index(chosen),
                        fl,
                        unk,
                        flags,
                        [o["text_key"] for o in opts],
                        _ids_of(ps),
                    )
        if s.get("relic_choices") and fl["type"] not in ("ancient",):
            if len(s["relic_choices"]) > 1 and fl["room_type"] not in (
                "Shop",
                "Treasure",
                "Elite",
            ):
                skips["event_relic_choice"] += 1
        if fl["room_type"] == "Shop":
            skips["shop_floor"] += 1
    return out, skips


def event_name(b, ev):
    loc = b.loc
    return loc["ancient_titles"].get(ev) or loc["event_titles"].get(ev) or ev + ".title"


def check_example(ex):
    """Encodability: legal actions recomputed, label legal, obs2.encode2 runs, subject token resolved."""
    acts = legal_actions(ex["state"], random.Random(0))
    if acts != ex["acts"] or not 0 <= ex["label"] < len(acts):
        return "label_not_legal"
    o = encode2(ex["state"], acts, ex["meta"]["ascension"])
    a = acts[ex["label"]]
    if not o["am"][ex["label"]]:
        return "label_masked"
    if a["action"] in SUBJECT_ACTIONS and o["asub"][ex["label"]] == L_MAX2:
        return "subject_unresolved"
    return None


# ---- loader --------------------------------------------------------------------------------------------
def load_exclusions(path, version):
    """JSON: {"exclude": [ids], "downweight": {id: w}} or {version: {...}, ...}."""
    if not path:
        return set(), {}
    with open(path) as f:
        d = json.load(f)
    if version in d and isinstance(d[version], dict):
        d = d[version]
    return set(d.get("exclude") or []), dict(d.get("downweight") or {})


def load_examples(
    pattern,
    decisions=("card_reward", "ancient", "rest_site"),
    include_unknown=False,
    include_approx=False,
    exclusions=None,
    min_ascension=0,
    wins_only=False,
):
    """Yield (example, weight). `exclusions`: path of an exclusion/down-weight JSON (per version)."""
    cache = {}
    for path in sorted(glob.glob(pattern)):
        with gzip.open(path, "rt") as f:
            for line in f:
                ex = json.loads(line)
                m = ex["meta"]
                if decisions and m["decision"] not in decisions:
                    continue
                if (m["unknown"] and not include_unknown) or m[
                    "ascension"
                ] < min_ascension:
                    continue
                if "approx_options" in m["flags"] and not include_approx:
                    continue
                if wins_only and not m["win"]:
                    continue
                if m["version"] not in cache:
                    cache[m["version"]] = load_exclusions(exclusions, m["version"])
                excl, down = cache[m["version"]]
                if excl and excl & set(m["ids"]):
                    continue
                w = min([down.get(i, 1.0) for i in m["option_ids"]] or [1.0])
                yield ex, w


def encode_examples(pairs):
    """[(example, weight)] -> dict of stacked obs2 arrays + 'label' + 'weight'."""
    obs = {k: [] for k in OBS_KEYS2}
    lab, wt = [], []
    for ex, w in pairs:
        o = encode2(ex["state"], ex["acts"], ex["meta"]["ascension"])
        for k in OBS_KEYS2:
            obs[k].append(o[k])
        lab.append(ex["label"])
        wt.append(w)
    out = {k: np.stack(v) for k, v in obs.items()} if lab else {}
    out["label"] = np.array(lab, dtype=np.int64)
    out["weight"] = np.array(wt, dtype=np.float32)
    return out


# ---- CLI -----------------------------------------------------------------------------------------------
SUBSETS = {
    "all": lambda m: True,
    "win": lambda m: m["win"],
    "win_a10": lambda m: m["win"] and m["ascension"] == 10,
}


def unknown_ids(run, table):
    """CARD./RELIC./POTION. ids anywhere in the run that the engine table does not know."""
    from sts2ai.bc_engine_table import ID_RE

    kinds = {"CARD": table["cards"], "RELIC": table["relics"], "POTION": table["potions"]}
    out, stack = set(), [run]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)
        elif isinstance(x, str) and ID_RE.match(x) and x not in kinds[x.split(".", 1)[0]]:
            out.add(x)
    return out


def changed_for(changed, version):
    keys = [k for k in changed if (version or "").startswith(k)]
    return frozenset(changed[max(keys, key=len)]) if keys else frozenset()


class SubStats:
    def __init__(self):
        self.ex, self.pick, self.passed = collections.Counter(), collections.Counter(), collections.Counter()
        self.unknown = self.cr = self.cr_skip = 0

    def add(self, ex):
        m = ex["meta"]
        self.ex[m["decision"]] += 1
        self.unknown += m["unknown"]
        if m["decision"] == "card_reward":
            self.cr += 1
            self.cr_skip += ex["label"] == len(ex["state"]["cards"])
            for i, cid in enumerate(m["option_ids"]):
                (self.pick if i == ex["label"] else self.passed)[cid] += 1

    def summary(self):
        n = sum(self.ex.values())
        return {"examples": dict(self.ex), "n": n, "unknown_share": round(self.unknown / max(n, 1), 4),
                "card_reward_skip_share": round(self.cr_skip / max(self.cr, 1), 4),
                "most_picked": self.pick.most_common(12), "most_passed_over": self.passed.most_common(12)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True, help="comma-separated run files (jsonl.gz) of one version family")
    ap.add_argument("--tag", required=True, help="version tag for the output, e.g. v0.111.0")
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True, help="output directory (subdirs per subset)")
    ap.add_argument("--character", default="IRONCLAD")
    ap.add_argument("--asc_min", type=int, default=0)
    ap.add_argument("--asc_max", type=int, default=20)
    ap.add_argument("--allow_abandoned", action="store_true")
    ap.add_argument("--game_modes", default="standard")
    ap.add_argument("--allow_modded", action="store_true")
    ap.add_argument("--keep_unknown_runs", action="store_true")
    ap.add_argument("--changed", default="", help='JSON {"v0.111": [card ids], ...} (prefix of build_id)')
    a = ap.parse_args()
    with open(a.table) as f:
        table = json.load(f)
    changed = {}
    if a.changed:
        with open(a.changed) as f:
            changed = json.load(f)
    b = Builder(table)
    cn, cid = a.character.title(), "CHARACTER." + a.character
    modes = tuple(a.game_modes.split(","))
    os.makedirs(a.out, exist_ok=True)
    tmp_runs = os.path.join(a.out, "_kept_runs.tmp.jsonl.gz")
    filt, recon, mism, unk_c = (collections.Counter() for _ in range(4))
    rar, offered, offered_unk = collections.Counter(), 0, 0
    inter, seen = {}, collections.Counter()
    with gzip.open(tmp_runs, "wt") as ftmp:
        for path in a.runs.split(","):
            for run in R.iter_runs(path):
                why = R.filter_reason(run, cid, a.allow_abandoned, modes, a.allow_modded)
                asc = int(run.get("ascension") or 0)
                if not why and not a.asc_min <= asc <= a.asc_max:
                    why = "ascension"
                if not why and asc == 10:  # offered-card statistics for the distribution-shift check
                    for ai, act in enumerate(run["map_point_history"]):
                        for fl in act:
                            rt = R.ROOM_TYPES.get(((fl.get("rooms") or [{}])[0]).get("room_type"))
                            if rt not in ("Monster", "Elite", "Boss"):
                                continue
                            for s in fl.get("player_stats") or []:
                                for c in s.get("card_choices") or []:
                                    e = table["cards"].get(c["card"].get("id"))
                                    offered += 1
                                    offered_unk += e is None
                                    rar["%d|%s|%s" % (ai + 1, rt, e.get("rarity") if e else "UNKNOWN")] += 1
                if not why and not a.keep_unknown_runs:
                    u = unknown_ids(run, table)
                    if u:
                        unk_c.update(u)
                        why = "unknown_ids"
                filt[why or "kept"] += 1
                if why:
                    continue
                rec = R.reconstruct(run, table, cn)
                recon["deck%d_relics%d_potions%d" % (rec.get("deck_ok", 0), rec.get("relics_ok", 0),
                                                    rec.get("potions_ok", 0))] += 1
                if not rec["ok"]:
                    for k, v in rec.get("diff", {}).items():
                        for x in v:
                            mism["%s:%s" % (k, x[0] if isinstance(x, list) else x)] += 1
                    continue
                rest_accumulate(rec, inter, seen)
                ftmp.write(json.dumps(run) + "\n")
    rest_map = rest_resolve(inter)
    skips, check = collections.Counter(), collections.Counter()
    subs = {k: SubStats() for k in SUBSETS}
    files = {}
    for k in SUBSETS:
        os.makedirs(os.path.join(a.out, k), exist_ok=True)
        files[k] = gzip.open(os.path.join(a.out, k, "examples.jsonl.gz.tmp"), "wt")
    for run in R.iter_runs(tmp_runs):
        rec = R.reconstruct(run, table, cn)
        exs, sk = make_examples(run, rec, b, rest_map, cn, cid, changed_for(changed, run.get("build_id")))
        skips.update(sk)
        for ex in exs:
            err = check_example(ex)
            check[err or "ok"] += 1
            if err:
                continue
            line = json.dumps(ex, separators=(",", ":")) + "\n"
            for k, pred in SUBSETS.items():
                if pred(ex["meta"]):
                    files[k].write(line)
                    subs[k].add(ex)
    for k, f in files.items():
        f.close()
        os.replace(os.path.join(a.out, k, "examples.jsonl.gz.tmp"), os.path.join(a.out, k, "examples.jsonl.gz"))
    os.remove(tmp_runs)
    n_rec = sum(recon.values())
    stats = {
        "tag": a.tag, "inputs": [os.path.basename(p) for p in a.runs.split(",")], "engine": table["engine"],
        "ascension": [a.asc_min, a.asc_max], "changed_cards": {k: sorted(v) for k, v in changed.items()},
        "filter": dict(filt), "recon": dict(recon),
        "recon_deck_relic_match": round(sum(v for k, v in recon.items() if k.startswith("deck1_relics1"))
                                        / max(n_rec, 1), 4),
        "mismatch_causes": mism.most_common(15), "unknown_ids_top": unk_c.most_common(30),
        "n_distinct_unknown_ids": len(unk_c), "rest_option_relics": {o: [rest_map[o], seen[o]] for o in rest_map},
        "skips": dict(skips), "check": dict(check),
        "a10_offered_cards": offered, "a10_offered_unknown_share": round(offered_unk / max(offered, 1), 4),
        "a10_offered_rarity": dict(rar), "subsets": {k: s.summary() for k, s in subs.items()},
    }
    with open(os.path.join(a.out, "stats.json"), "w") as f:
        json.dump(stats, f, indent=1)
    print(json.dumps({k: stats[k] for k in ("tag", "filter", "recon_deck_relic_match", "check")}), flush=True)


if __name__ == "__main__":
    main()
