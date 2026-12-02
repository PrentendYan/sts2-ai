# -*- coding: utf-8 -*-
"""Stage 2: decision rows from the community run records (wins and losses, player-visible state only).

Row = one decision (or one random relic gain) at a reconstructed state ("base") plus candidates, each an
edit of the base state (the after-state the scorer values):
  ["card", tok]    add card tok to the deck          ["relic", rid]   add a relic
  ["potion", pid]  add a potion                      ["remove", tok]  remove card tok from the deck
  ["event", key]   event option taken (no state edit known; kept as a pending-option token)
  ["none", None]   no edit (skip / leave / nothing bought)
Card token = "CARD.X" or "CARD.X+" (upgraded). Kinds (k):
  card_reward  combat or event card reward, full option list + skip        (chosen: 1)
  shop         shop shelf: unsold + bought cards, 3 relics, 3 potions, leave (chosen: bought set or leave)
  relic        ancient options (full list)                                  (chosen: 1)
  relic_rand   relic handed out by an elite / treasure room (no choice; only the gained relic)
  remove       card removal at a shop or event: every distinct deck card    (chosen: removed card(s))
  event        first event option taken; the other options are NOT recorded (only the chosen one)
Runs kept = rundata.filter_reason (single player, finished, standard, no modifiers / mods) and a
reconstruction whose final deck and relics match the record (rundata.reconstruct).

python -m sts2ai.scorer.build --runs f.jsonl.gz --table engine_table.json --starts starts.json \
    --changed changed_cards.json --out rows_x.jsonl.gz --stats stats_x.json [--part i --nparts n]
"""

import argparse
import collections
import gzip
import json

from sts2ai import rundata as R

CHARS = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")
COMBAT = ("Monster", "Elite", "Boss")


def card_tok(c):
    return c["id"] + ("+" if c["lvl"] > 0 else "")


def offered_tok(card):
    return str(card.get("id")) + (
        "+" if int(card.get("current_upgrade_level") or 0) > 0 else ""
    )


def split_screens(cc):
    n = len(cc)
    if 2 <= n <= 5:
        return [cc]
    if n % 3 == 0:
        scr = [cc[i : i + 3] for i in range(0, n, 3)]
        if all(sum(1 for c in s if c.get("was_picked")) <= 1 for s in scr):
            return scr
    return None


def act_bosses(run):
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


def state(ps, fl, boss, room=None):
    return {
        "act": fl["act"],
        "af": fl["act_floor"],
        "f": fl["floor"],
        "room": room or fl["room_type"],
        "boss": boss,
        "hp": ps["hp"],
        "mhp": ps["max_hp"],
        "g": ps["gold"],
        "deck": [card_tok(c) for c in ps["deck"]],
        "rel": [rid for rid, _ in ps["relics"]],
        "pot": list(ps["potions"]),
    }


def make_rows(run, rec, head, changed, stats):
    rows = []
    bosses = act_bosses(run)

    def emit(kind, src, st, cands, chosen, fl, base_real=True, flags=()):
        fl_ = list(flags)
        if changed and changed & {t.rstrip("+") for _, t in cands if t}:
            fl_.append("cand_changed")
        if changed and changed & {t.rstrip("+") for t in st["deck"]}:
            fl_.append("deck_changed")
        r = dict(head)
        r.update(st)
        r.update(
            {
                "k": kind,
                "src": src,
                "c": cands,
                "ci": chosen,
                "base_real": base_real,
                "fl": fl_,
            }
        )
        rows.append(r)
        stats["rows|%s|%s" % (kind, head["w"])] += 1

    for fl in rec["floors"]:
        s = fl["stats"]
        boss = bosses.get(fl["act"])
        rt = fl["room_type"]
        rooms = fl["rooms"] or [{}]
        # --- card rewards (combat rooms and events)
        if s.get("card_choices") and (rt in COMBAT or rt == "Event"):
            screens = split_screens(s["card_choices"])
            if screens is None:
                stats["skip|card_reward_screens"] += 1
            else:
                for k, scr in enumerate(screens):
                    ps = dict(fl["after"])
                    deck = [dict(c) for c in ps["deck"]]
                    iss = []
                    for later in screens[k:]:
                        for c in later:
                            if c.get("was_picked"):
                                R._take(deck, R._card(c["card"]), iss, "pick")
                    ps["deck"] = deck
                    cands = [["card", offered_tok(c["card"])] for c in scr] + [
                        ["none", None]
                    ]
                    pick = [i for i, c in enumerate(scr) if c.get("was_picked")]
                    emit(
                        "card_reward",
                        "reward" if rt in COMBAT else "event",
                        state(ps, fl, boss),
                        cands,
                        [pick[0] if pick else len(scr)],
                        fl,
                        flags=["pick_not_in_deck"] if iss else [],
                    )
        # --- random relics (elite / treasure rooms)
        if rt in ("Elite", "Treasure"):
            got = [
                rc.get("choice")
                for rc in s.get("relic_choices") or []
                if rc.get("was_picked")
            ]
            for rid in got:
                ps = dict(fl["after"])
                rel = list(ps["relics"])
                for i, (x, _) in enumerate(rel):
                    if x == rid:
                        rel.pop(i)
                        break
                ps["relics"] = rel
                emit(
                    "relic_rand",
                    rt.lower(),
                    state(ps, fl, boss),
                    [["relic", rid]],
                    [0],
                    fl,
                    base_real=False,
                )
        # --- ancients
        anc = s.get("ancient_choice") or []
        if fl["type"] == "ancient" and len(anc) >= 2:
            chosen = [i for i, o in enumerate(anc) if o.get("was_chosen")]
            if len(chosen) != 1:
                stats["skip|ancient_choice"] += 1
            else:
                ps = dict(fl["before"])
                if fl["floor"] > 1:
                    ps["hp"] = min(
                        ps["max_hp"], ps["hp"] + int(s.get("hp_healed") or 0)
                    )
                ev = (rooms[0].get("model_id") or "").split(".", 1)[-1]
                cands = [["relic", "RELIC." + str(o.get("TextKey"))] for o in anc]
                emit(
                    "relic",
                    "ancient:" + ev,
                    state(ps, fl, boss, "Event"),
                    cands,
                    chosen,
                    fl,
                )
        # --- shop
        if rt == "Shop":
            ps = fl["before"]
            cands, chosen = [], []
            picked_in_cc = any(c.get("was_picked") for c in s.get("card_choices") or [])
            for c in s.get("card_choices") or []:
                if c.get("was_picked"):
                    chosen.append(len(cands))
                cands.append(["card", offered_tok(c.get("card") or {})])
            if not picked_in_cc:  # shelf list = unsold cards; bought cards are the shop floor's gains
                for g in s.get("cards_gained") or []:
                    chosen.append(len(cands))
                    cands.append(["card", offered_tok(g)])
            for rc in s.get("relic_choices") or []:
                if rc.get("was_picked"):
                    chosen.append(len(cands))
                cands.append(["relic", rc.get("choice")])
            for pc in s.get("potion_choices") or []:
                if pc.get("was_picked"):
                    chosen.append(len(cands))
                cands.append(["potion", pc.get("choice")])
            if not chosen:
                chosen = [len(cands)]
            cands.append(["none", None])
            fl_ = ["removed_here"] if s.get("cards_removed") else []
            emit("shop", "shop", state(ps, fl, boss), cands, chosen, fl, flags=fl_)
            bought = [cands[i] for i in chosen if cands[i][0] != "none"]
            spent = int(s.get("gold_spent") or 0)
            if len(bought) == 1 and not s.get("cards_removed"):
                stats["price|%s|%s|%d" % (bought[0][0], bought[0][1].rstrip("+"), spent)] += 1
            elif not bought and s.get("cards_removed"):
                stats["price|remove|%d" % spent] += 1
        # --- removals (shop service or event)
        if (
            s.get("cards_removed")
            and rt in ("Shop", "Event")
            and fl["type"] != "ancient"
        ):
            ps = fl["before"]
            toks = []
            for c in ps["deck"]:
                t = card_tok(c)
                if t not in toks:
                    toks.append(t)
            chosen = []
            for c in s["cards_removed"]:
                t = card_tok(R._card(c))
                if t not in toks:
                    t2 = t.rstrip("+") if t.endswith("+") else t + "+"
                    if t2 in toks:
                        t = t2
                    else:
                        toks.append(t)
                        stats["remove_card_not_in_before_deck"] += 1
                if toks.index(t) not in chosen:
                    chosen.append(toks.index(t))
            emit(
                "remove",
                rt.lower(),
                state(ps, fl, boss),
                [["remove", t] for t in toks],
                chosen,
                fl,
                flags=["also_transform"] if s.get("cards_transformed") else [],
            )
        # --- events: first option only
        evc = s.get("event_choices") or []
        if evc and fl["type"] != "ancient" and rooms[0].get("room_type") == "event":
            t0 = evc[0].get("title") or {}
            key = t0.get("key") or ""
            if (
                t0.get("table") == "events"
                and ".pages." in key
                and key.endswith(".title")
            ):
                emit(
                    "event",
                    "event",
                    state(fl["before"], fl, boss, "Event"),
                    [["event", key[:-6]]],
                    [0],
                    fl,
                    flags=["multi_step"] if len(evc) > 1 else [],
                )
            else:
                stats["skip|event_unparsed"] += 1
    return rows


def changed_for(changed, version):
    keys = [k for k in changed if (version or "").startswith(k)]
    return frozenset(changed[max(keys, key=len)]) if keys else frozenset()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument(
        "--starts",
        required=True,
        help="starts.py output (used for characters missing in table)",
    )
    ap.add_argument("--changed", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--part", type=int, default=0)
    ap.add_argument("--nparts", type=int, default=1)
    a = ap.parse_args()
    table = json.load(open(a.table))
    for k, v in json.load(open(a.starts))["starts"].items():
        table["starts"].setdefault(k, v)
    changed = json.load(open(a.changed)) if a.changed else {}
    stats = collections.Counter()
    with gzip.open(a.out, "wt") as fo:
        for path in a.runs.split(","):
            with gzip.open(path, "rt") as f:
                for i, line in enumerate(f):
                    if i % a.nparts != a.part:
                        continue
                    try:
                        run = json.loads(line)
                    except ValueError:
                        stats["bad_json"] += 1
                        continue
                    why = R.filter_reason(run, None)
                    ch = ((run.get("players") or [{}])[0].get("character") or "").split(
                        ".", 1
                    )[-1]
                    if not why and ch not in CHARS:
                        why = "character"
                    if why:
                        stats["filter|" + why] += 1
                        continue
                    asc = int(run.get("ascension") or 0)
                    win = int(bool(run.get("win")))
                    rec = R.reconstruct(run, table, ch.title())
                    key = "%s|%d|%d" % (ch, asc, win)
                    stats["recon_n|" + key] += 1
                    stats["recon_deck_ok|" + key] += int(bool(rec.get("deck_ok")))
                    stats["recon_relics_ok|" + key] += int(bool(rec.get("relics_ok")))
                    stats["recon_potions_ok|" + key] += int(bool(rec.get("potions_ok")))
                    if not rec["ok"]:
                        continue
                    head = {
                        "r": R.run_id(run),
                        "v": run.get("build_id"),
                        "ch": ch,
                        "a": asc,
                        "w": win,
                    }
                    rows = make_rows(
                        run, rec, head, changed_for(changed, run.get("build_id")), stats
                    )
                    stats["runs_kept|" + key] += 1
                    for r in rows:
                        fo.write(json.dumps(r, separators=(",", ":")) + "\n")
    json.dump(dict(stats), open(a.stats, "w"), indent=0)


if __name__ == "__main__":
    main()
