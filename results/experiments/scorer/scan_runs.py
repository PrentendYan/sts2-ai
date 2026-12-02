# -*- coding: utf-8 -*-
"""Stage 1 inventory of the community run exports (untrusted data: parsed with json only).

Per file: run counts by filter reason, kept runs / wins by character x ascension, and what the floor records
hold for the five non-combat decision kinds (shop shelves, event options, ancient options, removals).
Filter = sts2ai.rundata.filter_reason (single player, not abandoned, not custom, no modifiers, game_mode
standard, no mod save data, map history present) with the six playable characters.

python -m sts2ai.scorer.scan_runs <runs.jsonl.gz> <out.json>
"""

import collections
import json
import sys

from sts2ai import rundata as R

CHARS = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")


def scan(path):
    reason = collections.Counter()
    kept = collections.Counter()  # "char|asc|win"
    aband = (
        collections.Counter()
    )  # "char|asc" abandoned (otherwise clean single player)
    chars = collections.Counter()
    builds = collections.Counter()
    fld = collections.Counter()
    for r in R.iter_runs(path):
        ps = r.get("players") or []
        ch = (ps[0].get("character") or "") if ps else ""
        chars[ch] += 1
        builds[str(r.get("build_id"))] += 1
        why = R.filter_reason(r, None, allow_abandoned=True)
        cname = ch.split(".", 1)[-1]
        if not why and cname not in CHARS:
            why = "character"
        asc = int(r.get("ascension") or 0)
        if not why and r.get("was_abandoned"):
            aband["%s|%d" % (cname, asc)] += 1
            why = "abandoned"
        reason[why or "kept"] += 1
        if why:
            continue
        kept["%s|%d|%d" % (cname, asc, int(bool(r.get("win"))))] += 1
        for act in r["map_point_history"]:
            for fl in act:
                rooms = fl.get("rooms") or [{}]
                rt = rooms[0].get("room_type")
                for s in fl.get("player_stats") or []:
                    if rt == "shop":
                        cc = s.get("card_choices") or []
                        cc_ids = [c.get("card", {}).get("id") for c in cc]
                        gained = [c.get("id") for c in s.get("cards_gained") or []]
                        col = s.get("bought_colorless") or []
                        fld["shop"] += 1
                        fld["shop_cc_len+gained=%d" % (len(cc) + len(gained))] += 1
                        fld["shop_cc_picked_any"] += any(
                            c.get("was_picked") for c in cc
                        )
                        fld["shop_gained_in_cc"] += sum(
                            1 for g in gained if g in cc_ids
                        )
                        fld["shop_gained"] += len(gained)
                        fld["shop_bought_colorless"] += len(col)
                        rc = s.get("relic_choices") or []
                        fld["shop_rc_len=%d" % len(rc)] += 1
                        fld["shop_rc_picked"] += sum(
                            1 for c in rc if c.get("was_picked")
                        )
                        fld["shop_bought_relics"] += len(s.get("bought_relics") or [])
                        pc = s.get("potion_choices") or []
                        fld["shop_pc_len=%d" % len(pc)] += 1
                        fld["shop_pc_picked"] += sum(
                            1 for c in pc if c.get("was_picked")
                        )
                        fld["shop_bought_potions"] += len(s.get("bought_potions") or [])
                        fld["shop_removed=%d" % len(s.get("cards_removed") or [])] += 1
                        fld["shop_price_field"] += any(
                            "price" in json.dumps(x) or "cost" in json.dumps(x)
                            for x in (cc, rc, pc)
                        )
                    elif rt == "event" and fl.get("map_point_type") != "ancient":
                        ec = s.get("event_choices") or []
                        fld["event"] += 1
                        fld["event_choices_len=%s" % min(len(ec), 4)] += 1
                        fld["event_removed"] += bool(s.get("cards_removed"))
                        fld["event_card_choices"] += bool(s.get("card_choices"))
                    elif fl.get("map_point_type") == "ancient":
                        anc = s.get("ancient_choice") or []
                        fld["ancient"] += 1
                        fld["ancient_len=%d" % len(anc)] += 1
                        fld[
                            "ancient_chosen=%d"
                            % sum(1 for o in anc if o.get("was_chosen"))
                        ] += 1
                    if s.get("card_choices") and rt in ("monster", "elite", "boss"):
                        fld["combat_card_reward_floors"] += 1
                        fld["combat_cc_len=%d" % len(s["card_choices"])] += 1
                    if s.get("cards_removed") and rt not in ("shop", "event"):
                        fld["removed_other_room_%s" % rt] += 1
    return {
        "file": path,
        "reason": dict(reason),
        "kept": dict(kept),
        "abandoned": dict(aband),
        "chars": dict(chars),
        "builds": dict(builds),
        "fields": dict(fld),
    }


if __name__ == "__main__":
    out = scan(sys.argv[1])
    with open(sys.argv[2], "w") as f:
        json.dump(out, f)
