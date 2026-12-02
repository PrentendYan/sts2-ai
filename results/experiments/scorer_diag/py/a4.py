# -*- coding: utf-8 -*-
"""A4: where / how V and I runs die; paired with P (same machine + seed) at the same floor; solver health."""
import collections, glob, json
D = "diag_data"
ARMS = ("policy", "scorer_value", "scorer_imit")
HER = ("Ironclad", "Silent", "Defect", "Regent", "Necrobinder")
runs = {}
decks = {}
for m in ("mA", "mB"):
    for arm in ARMS:
        for p in glob.glob("%s/%s/%s/w*_runs_0*.jsonl" % (D, m, arm)):
            for line in open(p):
                r = json.loads(line)
                if r["char"] in HER:
                    runs[(m, arm, r["seed"])] = r
        for p in glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm)):
            for line in open(p):
                r = json.loads(line)
                if r["char"] in HER:
                    decks.setdefault((m, arm, r["seed"]), []).append((r["act"], r["floor"], r["visible"]["deck_size"], r["visible"]["hp"], r["visible"]["max_hp"], r["visible"]["gold"]))
def gidx(act, fl):
    return (act - 1) * 20 + fl
def deck_at(key, act, fl):
    best = None
    for a, f, n, hp, mhp, g in decks.get(key, []):
        if gidx(a, f) <= gidx(act, fl):
            best = n
    return best
print("## death location (5 heroes, normal runs)")
print("| arm | runs | died act1 | act1 floor 1-6 | act1 floor 7-9 | act1 10-16 | act1 boss | act2 | act3+ | won |")
print("|---|---|---|---|---|---|---|---|---|---|")
loc = {}
for arm in ARMS:
    c = collections.Counter(); n = 0
    for (m, a, s), r in runs.items():
        if a != arm:
            continue
        n += 1
        if r["victory"]:
            c["won"] += 1; continue
        ea, ef, room = r["end_act"], r["end_floor"], r["end_room"]
        if ea == 1:
            c["a1"] += 1
            if room == "boss":
                c["a1boss"] += 1
            elif ef <= 6:
                c["a1_1_6"] += 1
            elif ef <= 9:
                c["a1_7_9"] += 1
            else:
                c["a1_10_16"] += 1
        elif ea == 2:
            c["a2"] += 1
        else:
            c["a3"] += 1
    loc[arm] = c
    print("| %s | %d | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f |" % (arm, n, *[100 * c[k] / n for k in ("a1", "a1_1_6", "a1_7_9", "a1_10_16", "a1boss", "a2", "a3", "won")]))
print("\n## act-1 deaths: room type and encounter (top)")
for arm in ARMS:
    rc = collections.Counter(); ec = collections.Counter(); ek = collections.Counter()
    for (m, a, s), r in runs.items():
        if a == arm and not r["victory"] and r["end_act"] == 1:
            rc[r["end_room"]] += 1; ec[r.get("lc_encounter")] += 1; ek[r.get("end_kind")] += 1
    print(arm, dict(rc), dict(ek), "|", "; ".join("%s %d" % kv for kv in ec.most_common(8)))
print("\n## paired with P at the floor where the scorer arm died (5 heroes, scorer run died in act 1)")
print("| arm | deaths a1 | arm hp_in / max (death fight) | P hp_in / max same floor (P fought there) | arm deck size | P deck size same floor | P survived that floor % |")
print("|---|---|---|---|---|---|---|")
for arm in ("scorer_value", "scorer_imit"):
    acc = collections.Counter(); n = 0
    for (m, a, s), r in runs.items():
        if a != arm or r["victory"] or r["end_act"] != 1:
            continue
        pr = runs.get((m, "policy", s))
        if pr is None or not r["fights"]:
            continue
        f = r["fights"][-1]
        n += 1
        acc["hp"] += f["hp_in"]; acc["mhp"] += f["max_hp"]
        dz = deck_at((m, arm, s), f["act"], f["floor"]); acc["deck"] += dz or 0; acc["deck_n"] += dz is not None
        pf = [x for x in pr["fights"] if x["act"] == f["act"] and x["floor"] == f["floor"]]
        if pf:
            acc["pn"] += 1; acc["php"] += pf[0]["hp_in"]; acc["pmhp"] += pf[0]["max_hp"]
        pz = deck_at((m, "policy", s), f["act"], f["floor"])
        if pz is not None:
            acc["pdeck"] += pz; acc["pdeck_n"] += 1
        acc["psurv"] += pr["victory"] or gidx(pr["end_act"], pr["end_floor"]) > gidx(f["act"], f["floor"])
    print("| %s | %d | %.1f / %.1f | %.1f / %.1f (n=%d) | %.1f | %.1f | %.1f |" % (arm, n, acc["hp"] / n, acc["mhp"] / n, acc["php"] / max(acc["pn"], 1), acc["pmhp"] / max(acc["pn"], 1), acc["pn"], acc["deck"] / max(acc["deck_n"], 1), acc["pdeck"] / max(acc["pdeck_n"], 1), 100 * acc["psurv"] / n))
print("\n## state entering act-1 floors 7-9 fights (all runs that fought there), mean")
print("| arm | fights | hp_in | max_hp | deck size | elite share | fight win % |")
print("|---|---|---|---|---|---|---|")
for arm in ARMS:
    acc = collections.Counter()
    for (m, a, s), r in runs.items():
        if a != arm:
            continue
        for f in r["fights"]:
            if f["act"] == 1 and 7 <= f["floor"] <= 9:
                acc["n"] += 1; acc["hp"] += f["hp_in"]; acc["mhp"] += f["max_hp"]; acc["el"] += f["room"] == "Elite"
                acc["win"] += bool(f.get("win"))
                dz = deck_at((m, arm, s), 1, f["floor"]); acc["d"] += dz or 0
    n = max(acc["n"], 1)
    print("| %s | %d | %.1f | %.1f | %.1f | %.1f | %.1f |" % (arm, acc["n"], acc["hp"] / n, acc["mhp"] / n, acc["d"] / n, 100 * acc["el"] / n, 100 * acc["win"] / n))
print("\n## solver health per arm (all fights, 5 heroes)")
print("| arm | solver decisions | fail | no_plan | unmappable | exec_err | fallback | time_limited/searches |")
print("|---|---|---|---|---|---|---|---|")
for arm in ARMS:
    acc = collections.Counter()
    for (m, a, s), r in runs.items():
        if a == arm:
            for k, v in (r.get("solver") or {}).items():
                acc[k] += v
    d = max(acc["decisions"], 1)
    print("| %s | %d | %d | %d | %d | %d | %d (%.3f%%) | %d/%d |" % (arm, acc["decisions"], acc["fail"], acc["no_plan"], acc["unmappable"], acc["exec_err"], acc["fallback"], 100 * acc["fallback"] / d, acc["time_limited"], acc["searches"]))
print("\n## act-1 elite count before death / per run reaching floor 10 (path choice is the policy's in all arms)")
for arm in ARMS:
    acc = collections.Counter()
    for (m, a, s), r in runs.items():
        if a == arm:
            acc["runs"] += 1
            acc["el_a1"] += sum(1 for f in r["fights"] if f["act"] == 1 and f["room"] == "Elite")
            acc["fights_a1"] += sum(1 for f in r["fights"] if f["act"] == 1)
    print(arm, "act-1 elites/run %.2f, act-1 fights/run %.2f" % (acc["el_a1"] / acc["runs"], acc["fights_a1"] / acc["runs"]))
