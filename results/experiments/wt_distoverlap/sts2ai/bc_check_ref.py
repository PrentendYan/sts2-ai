# -*- coding: utf-8 -*-
"""Check reconstructed decision states against REAL engine states of the same composition.

Reference states come from rule-bot runs on the training engine config (STS2_V2_STATE=1, STS2_COMPACT_STATE=1),
one JSON per line {"state", "acts"}. For each reference card_reward state the same decision is rebuilt the
way bc_deck builds it from a run record (from ids only: deck ids + upgrade flags, relic / potion ids, hp, gold,
act, floor, boss, offered card ids) and both are encoded with obs2.encode2; arrays are compared exactly.

    python -m sts2ai.bc_check_ref --ref '/sts2_ai/data/bc/ref/*.jsonl.gz' --table <engine_table.json>
"""

import argparse
import collections
import glob
import gzip
import json
import random

import numpy as np

from sts2ai.actions import legal_actions
from sts2ai.bc_deck import Builder
from sts2ai.obs2 import OBS_KEYS2, encode2

# Fields encode2 reads, per object level (from obs2.py).
READ = {
    "state": {
        "decision",
        "hand",
        "enemies",
        "cards",
        "relics",
        "potions",
        "choices",
        "options",
        "grid",
        "bundles",
        "event_name",
        "player_powers",
        "draw_pile",
        "discard_pile",
        "exhaust_pile",
        "energy",
        "max_energy",
        "round",
        "draw_pile_count",
        "discard_pile_count",
        "min_select",
        "max_select",
        "card_removal_cost",
        "exhaust_pile_count",
        "divinations_left",
        "context",
        "player",
    },
    "context": {"act", "floor", "room_type", "boss"},
    "player": {
        "gold",
        "hp",
        "max_hp",
        "block",
        "deck_size",
        "potions",
        "relics",
        "deck",
        "potion_slots",
    },
    "card": {
        "name",
        "id",
        "card_cost",
        "cost",
        "upgraded",
        "type",
        "rarity",
        "stats",
        "can_play",
        "index",
        "keywords",
        "enchantment",
        "affliction",
    },
    "relic": {"name", "counter", "melted"},
    "potion": {"name", "index"},
}


def keysets(states):
    ks = collections.defaultdict(set)
    for s in states:
        ks["state"] |= set(s)
        ks["context"] |= set(s.get("context") or {})
        p = s.get("player") or {}
        ks["player"] |= set(p)
        for c in p.get("deck") or []:
            ks["deck_card"] |= set(c)
        for c in s.get("cards") or []:
            ks["reward_card"] |= set(c)
        for r in p.get("relics") or []:
            ks["relic"] |= set(r)
        for r in p.get("potions") or []:
            ks["potion"] |= set(r)
    return ks


def rebuild(ref, b, relic_id, potion_id):
    """Rebuild a card_reward state from ids only, through the same Builder used for run records."""
    p = ref["player"]
    unk, flags = set(), set()
    ench_id = {v: k for k, v in b.loc["enchantment_titles"].items()}
    ps = {
        "deck": [
            {"id": c["id"], "lvl": 1 if c.get("upgraded") else 0,
             "ench": ench_id.get(c.get("enchantment"), c.get("enchantment"))}
            for c in p["deck"]
        ],
        "relics": [(relic_id.get(r["name"], "?"), 0) for r in p["relics"]],
        "potions": [potion_id.get(x["name"], "?") for x in p.get("potions") or []],
        "hp": p["hp"],
        "max_hp": p["max_hp"],
        "gold": p["gold"],
    }
    ctx = ref["context"]
    fl = {"act": ctx["act"], "act_floor": ctx["floor"], "room_type": ctx["room_type"]}
    bosses = {ctx["act"]: ctx["boss"]["id"]} if ctx.get("boss") else {}
    run = {"acts": []}
    cards = []
    for c in ref["cards"]:
        base = b.t["cards"].get(c["id"]) or {}
        lvl = (
            1
            if base
            and (
                c.get("stats") != base.get("stats") or c.get("cost") != base.get("cost")
            )
            else 0
        )
        cards.append(
            b._reward_card(
                c["index"], {"id": c["id"], "current_upgrade_level": lvl}, unk
            )
        )
    st = {
        "type": "decision",
        "decision": "card_reward",
        "context": b.context(run, fl, bosses, flags),
        "cards": cards,
        "can_skip": ref.get("can_skip", True),
        "gold_earned": ref.get("gold_earned"),
        "player": b.player(ps, p["name"], unk, flags),
    }
    return st, unk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument(
        "--examples", default="", help="bc_deck examples.jsonl.gz (key-set comparison)"
    )
    ap.add_argument("--max", type=int, default=600)
    a = ap.parse_args()
    with open(a.table) as f:
        table = json.load(f)
    b = Builder(table)
    relic_id = {r["name"]: rid for rid, r in table["relics"].items()}
    potion_id = {x["name"]: pid for pid, x in table["potions"].items()}
    refs = []
    for path in sorted(glob.glob(a.ref)):
        with gzip.open(path, "rt") as f:
            for line in f:
                try:
                    x = json.loads(line)
                except ValueError:
                    continue
                if x["state"].get("decision") == "card_reward":
                    refs.append(x["state"])
    refs = refs[: a.max]
    res = collections.Counter()
    diff_keys = collections.Counter()
    for ref in refs:
        st, unk = rebuild(ref, b, relic_id, potion_id)
        if unk:
            res["unknown_entity"] += 1
            continue
        acts_r = legal_actions(ref, random.Random(0))
        acts_m = legal_actions(st, random.Random(0))
        if acts_r != acts_m:
            res["acts_differ"] += 1
        o_r, o_m = encode2(ref, acts_r, 0), encode2(st, acts_m, 0)
        same = True
        for k in OBS_KEYS2:
            if not np.array_equal(o_r[k], o_m[k]):
                same = False
                if k in ("tf", "gl"):
                    for j in np.argwhere(
                        np.any(o_r[k] != o_m[k], axis=0)
                        if k == "tf"
                        else o_r[k] != o_m[k]
                    ):
                        diff_keys["%s[%d]" % (k, int(j[0]))] += 1
                else:
                    diff_keys[k] += 1
        res["encoding_identical" if same else "encoding_differs"] += 1
        if not same and not np.array_equal(o_r["ti"], o_m["ti"]) and res["shown"] < 3:
            res["shown"] += 1
            dr = {(c["id"], c.get("upgraded"), json.dumps(c.get("stats")), c.get("cost"), c.get("enchantment"))
                  for c in ref["player"]["deck"]}
            dm = {(c["id"], c.get("upgraded"), json.dumps(c.get("stats")), c.get("cost"), c.get("enchantment"))
                  for c in st["player"]["deck"]}
            print("DIFF engine-only", sorted(dr - dm)[:6], "rebuilt-only", sorted(dm - dr)[:6])
    out = {
        "ref_card_reward_states": len(refs),
        "result": dict(res),
        "differing_features": diff_keys.most_common(20),
    }
    ks_ref = keysets(refs)
    if a.examples:
        exs = []
        with gzip.open(a.examples, "rt") as f:
            for line in f:
                ex = json.loads(line)
                if ex["meta"]["decision"] == "card_reward":
                    exs.append(ex["state"])
        ks_ex = keysets(exs)
        lvl_read = {"deck_card": "card", "reward_card": "card"}
        out["fields_engine_only"] = {
            lvl: [
                (k, k in READ.get(lvl_read.get(lvl, lvl), set()))
                for k in sorted(ks_ref[lvl] - ks_ex[lvl])
            ]
            for lvl in ks_ref
        }
        out["fields_examples_only"] = {
            lvl: sorted(ks_ex[lvl] - ks_ref[lvl]) for lvl in ks_ex
        }
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
