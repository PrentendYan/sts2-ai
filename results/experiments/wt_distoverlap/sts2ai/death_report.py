# -*- coding: utf-8 -*-
"""Death tables from an eval jsonl with death-cause records (sts2ai/eval_ckpt2.py, sts2ai/death_rec.py).

usage: python -m sts2ai.death_report runs.jsonl [more.jsonl ...]   (tables per file)
"""

import collections
import json
import sys

ROOMS = ("monster", "elite", "boss", "event", "other")


def quart(xs):
    xs = sorted(xs)
    if not xs:
        return ["-"] * 3

    def q(p):
        k = (len(xs) - 1) * p
        lo = int(k)
        hi = min(lo + 1, len(xs) - 1)
        return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)

    return [q(0.25), q(0.5), q(0.75)]


def fmt(v, nd=2):
    return ("%%.%df" % nd) % v if isinstance(v, float) else str(v)


def table(head, rows):
    print("| " + " | ".join(head) + " |")
    print("|" + "---|" * len(head))
    for r in rows:
        print("| " + " | ".join(fmt(x) for x in r) + " |")
    print()


def pct(a, n):
    return "%.1f%%" % (100.0 * a / n) if n else "-"


def report(path):
    rs = [json.loads(line) for line in open(path) if line.startswith("{")]
    n = len(rs)
    kinds = collections.Counter(r.get("end_kind", "?") for r in rs)
    print("## %s\n" % path)
    print(
        "runs %d | to_act2 %s | to_act3 %s | victory %s | end kinds %s\n"
        % (
            n,
            pct(sum(r.get("act", 1) >= 2 for r in rs), n),
            pct(sum(r.get("act", 1) >= 3 for r in rs), n),
            pct(kinds["victory"], n),
            dict(kinds),
        )
    )

    print(
        "### Run end by act x room type (% of all runs; deaths in and out of combat)\n"
    )
    cell = collections.Counter()
    for r in rs:
        if r.get("end_kind") in ("death_combat", "death_noncombat"):
            cell[(r.get("end_act"), r.get("end_room"))] += 1
    acts = sorted({a for a, _ in cell} | {1, 2, 3}, key=lambda x: (x is None, x))
    rows = []
    for a in acts:
        row = ["act %s" % a] + [pct(cell[(a, rm)], n) for rm in ROOMS]
        row.append(pct(sum(cell[(a, rm)] for rm in ROOMS), n))
        rows.append(row)
    rows.append(["victory"] + [""] * len(ROOMS) + [pct(kinds["victory"], n)])
    rows.append(["abnormal"] + [""] * len(ROOMS) + [pct(kinds["abnormal"], n)])
    table(["end"] + list(ROOMS) + ["total"], rows)
    print(
        "deaths outside combat: %d (%s of runs)\n"
        % (kinds["death_noncombat"], pct(kinds["death_noncombat"], n))
    )

    dc = [r for r in rs if r.get("end_kind") == "death_combat"]
    print("### Top 15 fatal encounters (deaths in combat: %d)\n" % len(dc))
    enc = collections.defaultdict(list)
    for r in dc:
        enc[(r.get("lc_encounter"), r.get("lc_act"), r.get("lc_room"))].append(r)
    rows = []
    for (e, a, rm), lst in sorted(enc.items(), key=lambda kv: -len(kv[1]))[:15]:
        hpf = [
            x["lc_hp"] / max(x["lc_max_hp"] or 1, 1)
            for x in lst
            if x.get("lc_hp") is not None
        ]
        turns = [x["death_turn"] for x in lst if x.get("death_turn") is not None]
        rows.append(
            [
                e,
                a,
                rm,
                len(lst),
                pct(len(lst), len(dc)),
                sum(hpf) / max(len(hpf), 1),
                sum(turns) / max(len(turns), 1),
            ]
        )
    table(
        [
            "encounter",
            "act",
            "room",
            "deaths",
            "% of combat deaths",
            "mean start HP frac",
            "mean death turn",
        ],
        rows,
    )

    print("### HP fraction at the start of the fatal combat, by room type\n")
    rows = []
    for rm in ROOMS:
        hpf = [
            x["lc_hp"] / max(x["lc_max_hp"] or 1, 1)
            for x in dc
            if x.get("lc_room") == rm and x.get("lc_hp") is not None
        ]
        if hpf:
            rows.append([rm, len(hpf)] + quart(hpf) + [sum(hpf) / len(hpf)])
    table(["room", "deaths", "q25", "median", "q75", "mean"], rows)

    print("### Deck at death, by act (all deaths)\n")
    rows = []
    dead = [r for r in rs if r.get("end_kind") in ("death_combat", "death_noncombat")]
    for a in sorted({r.get("end_act") for r in dead}, key=lambda x: (x is None, x)):
        lst = [r for r in dead if r.get("end_act") == a]
        ds = [r["end_deck_size"] for r in lst]
        up = [r["end_upgraded"] for r in lst]
        rows.append(
            [
                "act %s" % a,
                len(lst),
                quart(ds)[1],
                sum(ds) / len(ds),
                quart(up)[1],
                sum(up) / len(up),
                sum(r.get("cards_added", 0) for r in lst) / len(lst),
                sum(r.get("cards_removed", 0) for r in lst) / len(lst),
            ]
        )
    table(
        [
            "end act",
            "deaths",
            "deck median",
            "deck mean",
            "upgraded median",
            "upgraded mean",
            "cards added mean",
            "cards removed mean",
        ],
        rows,
    )

    print("### Rest-site choices (all runs)\n")
    tot = collections.Counter()
    for r in rs:
        for k in ("rest_heal", "rest_upgrade", "rest_other"):
            tot[k] += r.get(k, 0)
    s = sum(tot.values())
    other = collections.Counter(c for r in rs for c in r.get("rest_choices", []))
    table(
        ["choices", "heal", "upgrade", "other"],
        [
            [
                s,
                pct(tot["rest_heal"], s),
                pct(tot["rest_upgrade"], s),
                pct(tot["rest_other"], s),
            ]
        ],
    )
    print("rest option ids chosen: %s\n" % dict(other.most_common(8)))
    offered = collections.Counter(o for r in rs for o in r.get("rest_offered", []))
    print("rest options offered (enabled): %s\n" % dict(offered.most_common(6)))
    hp = collections.defaultdict(list)
    for r in rs:
        for c, h in zip(r.get("rest_choices", []), r.get("rest_hp", [])):
            hp[c].append(h)
    print("HP fraction at the rest choice (q25 / median / q75): %s\n" % {
        c: [round(x, 2) for x in quart(v)] for c, v in hp.items()})
    print(
        "per run means: elites %.2f | rest sites %.2f | shops %.2f\n"
        % tuple(
            sum(r.get(k, 0) for r in rs) / max(n, 1)
            for k in ("n_elites", "n_rest", "n_shops")
        )
    )


def main():
    for p in sys.argv[1:]:
        report(p)


if __name__ == "__main__":
    main()
