# -*- coding: utf-8 -*-
"""In-client replay plan of a recorded trace: the command list plus, for every command, the visible state the
game must show right before it (built from the full engine states that replay_trace --dump_states writes).

  python -m sts2ai.replay_plan OUT.json TRACE.jsonl STATES.jsonl

Plan JSON: {"header": trace header, "steps": [{"i", "cmd": {"action", "args"}, "say": player words,
"expect": {...}}]}. Steps the engine rejected in the original run ("err") are left out: they changed nothing.
expect holds language-independent fields only (ids, numbers): decision, act, floor, room, hp, max_hp, gold, relic
count, potion count and
per decision: combat round / energy / block / hand card ids ("+" = upgraded) / enemies (hp, max_hp, block, in
the game's order of living enemies); card reward / selection card ids; event option text keys; rest option ids;
map choices (col,row); shop item counts. The replay mod compares these with the live game before each command.
"""

import json
import sys


def _cid(c):
    return str(c.get("id") or c.get("name") or "?") + ("+" if c.get("upgraded") else "")


def expect_of(st):
    ctx = st.get("context") or {}
    pl = st.get("player") or {}
    d = st.get("decision")
    e = {
        "decision": d,
        "act": ctx.get("act"),
        "floor": ctx.get("floor"),
        "room": ctx.get("room_type"),
        "hp": pl.get("hp"),
        "max_hp": pl.get("max_hp"),
        "gold": pl.get("gold"),
        "relics": len(pl.get("relics") or []),
        "potions": len(pl.get("potions") or []),
    }
    if d == "combat_play":
        e.update(
            {
                "round": st.get("round"),
                "energy": st.get("energy"),
                "block": pl.get("block"),
                "hand": [_cid(c) for c in st.get("hand") or []],
                "enemies": [
                    {
                        "hp": x.get("hp"),
                        "max_hp": x.get("max_hp"),
                        "block": x.get("block"),
                    }
                    for x in st.get("enemies") or []
                ],
            }
        )
    elif d in ("card_reward", "card_select"):
        e["cards"] = [_cid(c) for c in st.get("cards") or []]
        if d == "card_select":
            e["min"], e["max"] = st.get("min_select"), st.get("max_select")
    elif d == "event_choice":
        e["options"] = [o.get("text_key") for o in st.get("options") or []]
    elif d == "rest_site":
        e["options"] = [o.get("option_id") for o in st.get("options") or []]
    elif d == "map_select":
        e["choices"] = [[c.get("col"), c.get("row")] for c in st.get("choices") or []]
    elif d == "shop":
        e["shop"] = [
            len(st.get("cards") or []),
            len(st.get("relics") or []),
            len(st.get("potions") or []),
        ]
    elif d == "bundle_select":
        e["bundles"] = len(st.get("bundles") or [])
    return e


def build(trace_path, states_path):
    lines = [json.loads(l) for l in open(trace_path)]
    hdr, rows = lines[0]["header"], [l for l in lines[1:] if "cmd" in l]
    states = [json.loads(l) for l in open(states_path)]
    assert len(states) == len(rows), (len(states), len(rows))
    steps = []
    last_ok = states[0]  # visible state before the next command: rejected commands leave it unchanged
    for k in range(1, len(rows)):
        r = rows[k]
        if not r.get("err"):
            c = r["cmd"]
            steps.append({"i": k, "cmd": {"action": c["action"], "args": c.get("args") or {}},
                          "say": r.get("a"), "expect": expect_of(last_ok)})
        if states[k].get("type") != "error":
            last_ok = states[k]
    fin = states[-1]
    return {
        "format": "sts2-replay-plan/1",
        "header": hdr,
        "steps": steps,
        "final": {"decision": fin.get("decision"), "victory": bool(fin.get("victory"))},
    }


def main():
    out, trace_path, states_path = sys.argv[1:4]
    plan = build(trace_path, states_path)
    with open(out, "w") as f:
        json.dump(plan, f, separators=(",", ":"))
    print(out, len(plan["steps"]), plan["final"])


if __name__ == "__main__":
    main()
