# -*- coding: utf-8 -*-
"""Generator output (sts2ai/gen_decisions.py out_dir) -> compact decision rows + run outcomes (stdlib only).

Only complete normal runs are read: a run counts when its run record is in a w*_runs_<part>.jsonl (not abnormal)
at snapshot time; decision lines whose run has no run record (interrupted / still being written) are dropped.
Lines without a trailing newline (being written) are skipped. Nothing in out_dir is modified.
All seven kinds of decision_log.ALL_KINDS are extracted (v2: map / rest too; older generators have no map / rest
records). Map candidates keep the node type and the route features the generator computed from the visible act map
(c["t"], c["rt"] = [rows, paths, min x6, max x6, first x6, reach x6] over decision_log.ROUTE_TYPES); rest-site options
keep the option id (c["oid"]); the rest-site Smith card selection keeps the cards (select_cards).

Row (one decision record): r run_id, m machine, set data set, ch char, a asc, act, fl floor, pl path length,
k kind, src source, ed engine_decision, hp mhp g ps, boss, deck [[id, upg, type, cost]], rel [names],
pot [names], c candidates (compact), ci chosen, pr probs, ex explore, es explore_src, ev event_name,
ptk text_key of the option chosen just before (event card_select context), nx (shop remove_card: removed card).
Run: r, m, set, ch, a, b1 b2 b3a win, fr floors reached (floors_reached, else floors_of), idx, ea ef,
prof solver profile (settings.profile; Medium when the record has none), bud solver budget ms (settings.budget_ms;
3000 when absent), cb combat side (combat), abb ancient_bypass_blocked (act-start bypass steps the generator removed).

python -m sts2ai.scorer.sim_extract --out_dir ./pool_work/gen_solver/out/r0 --set r0 --machine mA \
    --dest data/mA_r0
"""

import argparse
import glob
import gzip
import json
import os

KINDS = ("card_reward", "shop", "relic", "remove", "event", "map", "rest")  # = decision_log.ALL_KINDS (stdlib only)


def complete_lines(path):
    with open(path) as f:
        for line in f:
            if line.endswith("\n"):
                yield line


def floors_of(r):
    """Floors reached when the run record has no floors_reached (generator before 88daed5): (end_act - 1) * 17
    + end_floor (approximation: an act counted as 17 floors)."""
    ea, ef = r.get("end_act"), r.get("end_floor")
    if ea is None or ef is None:
        return None
    return (int(ea) - 1) * 17 + int(ef)


def card_c(c):
    return [
        c.get("id") or ("NAME:" + str(c.get("name"))),
        int(bool(c.get("upgraded"))),
        c.get("type"),
        c.get("cost", c.get("card_cost")),
    ]


def cand_c(c):
    a = c["action"]
    o = {"a": a}
    if a in ("select_card_reward", "buy_card"):
        o["card"] = card_c(c)
    elif a in ("buy_relic", "buy_potion"):
        o["n"] = c.get("name")
    elif a == "choose_option" and c.get("opt") == "rest_option":
        o["oid"] = c.get("option_id")
    elif a == "choose_option":
        o["tk"], o["ti"] = c.get("text_key"), c.get("title")
    elif a == "select_map_node":
        o["t"] = c.get("type")
        rt = c.get("route")
        if rt:
            o["rt"] = [rt.get("rows"), rt.get("paths")] + [
                x for f in ("min", "max", "first", "reach") for x in (rt.get(f) or [None] * 6)
            ]
    elif a in ("select_cards", "select_bundle"):
        o["cards"] = [card_c(x) for x in c.get("cards") or []]
    if c.get("price") is not None:
        o["p"] = c["price"]
    return o


def row_of(rec, machine, dset, ptk):
    v = rec["visible"]
    return {
        "r": rec.get("run_id"),
        "m": machine,
        "set": dset,
        "ch": rec["char"],
        "a": rec["asc"],
        "act": rec.get("act") or v.get("act"),
        "fl": rec.get("floor") or v.get("floor"),
        "pl": len(rec.get("path") or []),
        "k": rec["kind"],
        "src": rec.get("source"),
        "ed": rec.get("engine_decision"),
        "hp": v.get("hp"),
        "mhp": v.get("max_hp"),
        "g": v.get("gold"),
        "ps": v.get("potion_slots"),
        "boss": (v.get("boss") or {}).get("id"),
        "deck": [card_c(c) for c in v.get("deck") or []],
        "rel": [r.get("name") for r in v.get("relics") or []],
        "pot": list(v.get("potions") or []),
        "c": [cand_c(c) for c in rec["candidates"]],
        "ci": rec.get("chosen", -1),
        "pr": rec.get("probs"),
        "ex": bool(rec.get("explore")),
        "es": rec.get("explore_src"),
        "ev": rec.get("event_name"),
        "ptk": ptk,
        "db": rec.get("draft_by"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--set", required=True)
    ap.add_argument("--machine", required=True)
    ap.add_argument(
        "--dest", required=True, help="prefix: <dest>_rows.jsonl.gz, <dest>_runs.jsonl"
    )
    a = ap.parse_args()
    runs = {}
    for p in sorted(glob.glob(os.path.join(a.out_dir, "w*_runs_*.jsonl"))):
        if "abnormal" in p:
            continue
        for line in complete_lines(p):
            r = json.loads(line)
            if r.get("abnormal"):
                continue
            runs[r["run_id"]] = {
                "r": r["run_id"],
                "m": a.machine,
                "set": a.set,
                "ch": r["char"],
                "a": r["asc"],
                "b1": int(bool(r.get("beat_act1_boss"))),
                "b2": int(bool(r.get("beat_act2_boss"))),
                "b3a": int(bool(r.get("beat_act3_boss1"))),
                "win": int(bool(r.get("victory"))),
                "fr": r.get("floors_reached") if r.get("floors_reached") is not None else floors_of(r),
                "ef": r.get("end_floor"),
                "idx": r.get("idx"),
                "ea": r.get("end_act"),
                "prof": (r.get("settings") or {}).get("profile") or "Medium",
                "bud": (r.get("settings") or {}).get("budget_ms") or 3000,
                "cb": r.get("combat"),
                "abb": r.get("ancient_bypass_blocked"),
            }
    n_rows = n_drop = n_new = 0
    n_kind = {}
    names = {}
    with gzip.open(a.dest + "_rows.jsonl.gz", "wt") as out:
        for p in sorted(glob.glob(os.path.join(a.out_dir, "w*_decisions_*.jsonl"))):
            if "abnormal" in p:
                continue
            last_run, ptk, pend = None, None, None
            for line in complete_lines(p):
                rec = json.loads(line)
                if rec.get("kind") not in KINDS:
                    n_new += 1
                    continue
                rid = rec["run_id"]
                if rid not in runs:
                    n_drop += 1
                    continue
                if rid != last_run:
                    if pend is not None:
                        out.write(json.dumps(pend, separators=(",", ":")) + "\n")
                        n_rows += 1
                    last_run, ptk, pend = rid, None, None
                for c in rec["visible"].get("deck") or []:
                    if c.get("id") and c.get("name"):
                        names[c["name"]] = c["id"]
                row = row_of(rec, a.machine, a.set, ptk)
                n_kind[rec["kind"]] = n_kind.get(rec["kind"], 0) + 1
                if (
                    pend is not None
                ):  # previous row = shop remove_card: this removal record names the card
                    if rec["kind"] == "remove" and rec["source"] == "shop":
                        cc = rec["candidates"][rec["chosen"]]
                        pend["nx"] = [card_c(x) for x in cc.get("cards") or []]
                    out.write(json.dumps(pend, separators=(",", ":")) + "\n")
                    n_rows += 1
                    pend = None
                chosen = rec["candidates"][rec["chosen"]]
                if chosen.get("action") == "choose_option":
                    ptk = chosen.get("text_key")
                if chosen.get("action") == "remove_card":
                    pend = row
                    continue
                out.write(json.dumps(row, separators=(",", ":")) + "\n")
                n_rows += 1
            if pend is not None:
                out.write(json.dumps(pend, separators=(",", ":")) + "\n")
                n_rows += 1
    with open(a.dest + "_runs.jsonl", "w") as f:
        for r in runs.values():
            f.write(json.dumps(r, separators=(",", ":")) + "\n")
    with open(a.dest + "_names.json", "w") as f:
        json.dump(names, f)
    print(
        json.dumps(
            {"set": a.set, "runs": len(runs), "rows": n_rows, "dropped_lines": n_drop,
             "skipped_unknown_kinds": n_new, "records_by_kind": n_kind}
        )
    )


if __name__ == "__main__":
    main()
