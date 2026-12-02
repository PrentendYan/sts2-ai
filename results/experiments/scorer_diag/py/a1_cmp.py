# -*- coding: utf-8 -*-
"""A1: encoded scalar fields at act-1 card rewards (floors 1-3 / 4-8), sim (via infer.state) vs human A10 rows."""
import collections, gzip, json, statistics as st
D = "diag_data"
R = json.load(open(D + "/a1_sim_rows.json"))
acc = collections.defaultdict(list)
def band(af):
    return "f1-3" if af <= 3 else ("f4-8" if af <= 8 else None)
for r in R:
    if r["kind"] != "card_reward" or r["act"] != 1 or r["char"] == "Fool" or not band(r["af"]):
        continue
    k = (r["arm"], band(r["af"]))
    for f in ("af", "f", "hp", "mhp", "g", "nd", "nr", "np"):
        acc[k + (f,)].append(r[f])
    acc[k + ("hpr",)].append(r["hp"] / max(r["mhp"], 1))
for line in gzip.open(D + "/human_a10.jsonl.gz", "rt"):
    if '"k":"card_reward"' not in line or '"act":1,' not in line:
        continue
    r = json.loads(line)
    if r["act"] != 1 or r["ch"] == "FOOL" or not band(r["af"]):
        continue
    for who in ("human_all",) + (("human_win",) if r["w"] else ()):
        k = (who, band(r["af"]))
        vals = {"af": r["af"], "f": r["f"], "hp": r["hp"], "mhp": r["mhp"], "g": r["g"], "nd": len(r["deck"]),
                "nr": len(r["rel"]), "np": len(r["pot"])}
        for f, v in vals.items():
            acc[k + (f,)].append(v)
        acc[k + ("hpr",)].append(r["hp"] / max(r["mhp"], 1))
print("| who | band | n | af | f | hp | max hp | hp/max | gold | deck | relics | potions |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for who in ("human_all", "human_win", "policy", "scorer_value", "scorer_imit"):
    for b in ("f1-3", "f4-8"):
        k = (who, b)
        n = len(acc[k + ("hp",)])
        print("| %s | %s | %d | %s |" % (who, b, n, " | ".join("%.2f" % st.mean(acc[k + (f,)]) if f == "hpr" else "%.1f" % st.mean(acc[k + (f,)]) for f in ("af", "f", "hp", "mhp", "hpr", "g", "nd", "nr", "np"))))
