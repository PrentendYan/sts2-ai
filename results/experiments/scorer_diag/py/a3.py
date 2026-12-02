# -*- coding: utf-8 -*-
"""A3: shop / remove / ancient / event behaviour of the three t3arm arms (sim) vs human A10."""
import collections, glob, gzip, json
D = "diag_data"
T = json.load(open(D + "/sc/scorer_v0d/engine_table.json"))
P = json.load(open(D + "/sc/scorer_v0d/prices.json"))
ARMS = ("policy", "scorer_value", "scorer_imit")
def ctype_of(cid):
    return (T["cards"].get(cid.rstrip("+")) or {}).get("type")
def rm_class(cid, name=None, typ=None, rarity=None):
    c = cid or ""
    if "STRIKE_" in c or (name == "Strike" and rarity == "Basic"):
        return "strike"
    if "DEFEND_" in c or (name == "Defend" and rarity == "Basic"):
        return "defend"
    t = typ or ctype_of(c)
    if t == "Curse":
        return "curse"
    if t == "Status":
        return "status"
    r = rarity or (T["cards"].get(c.rstrip("+")) or {}).get("rarity")
    if r == "Basic":
        return "other_basic"
    return "other(%s)" % (t or "?")
shop = {a: collections.Counter() for a in ARMS + ("human_all", "human_win")}
rem = {a: collections.Counter() for a in ARMS + ("human_all", "human_win")}
anc = {a: collections.Counter() for a in ARMS + ("human_all", "human_win")}
ev = {a: collections.Counter() for a in ARMS}
evopt = {a: collections.Counter() for a in ARMS}
anc_off = collections.Counter(); anc_pick = collections.Counter()  # human_win option pick rate (for agreement)
anc_recs = {a: [] for a in ARMS}
for m in ("mA", "mB"):
    for arm in ARMS:
        for p in sorted(glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm))):
            runs = collections.defaultdict(list)
            for line in open(p):
                r = json.loads(line); runs[r["run_id"]].append(r)
            rr = {}
            for q in glob.glob(p.replace("_decisions_", "_runs_")):
                for line in open(q):
                    x = json.loads(line); rr[x["run_id"]] = x
            for rid, recs in runs.items():
                if rid not in rr:
                    continue
                fights = rr[rid]["fights"]
                # shop visits
                visits = collections.OrderedDict()
                for r in recs:
                    if r["kind"] == "shop":
                        visits.setdefault((r["act"], r["floor"]), []).append(r)
                for key, vs in visits.items():
                    S = shop[arm]; S["visits"] += 1
                    g0 = vs[0]["visible"]["gold"]; S["gold_in"] += g0
                    spent = 0; bought = 0
                    for r in vs:
                        c = r["candidates"][r["chosen"]]
                        if c["action"] == "leave_room":
                            continue
                        bought += 1
                        S[c["action"]] += 1
                        spent += c.get("price") or 0
                    S["spent"] += spent; S["gold_left"] += g0 - spent
                    S["nobuy"] += bought == 0
                    S["spent_frac_sum"] += spent / g0 if g0 else 0
                for i, r in enumerate(recs):
                    k = r["kind"]
                    if k == "remove":
                        for c in r["candidates"][r["chosen"]].get("cards") or []:
                            rem[arm][rm_class(c.get("id"), c.get("name"), c.get("type"), c.get("rarity"))] += 1
                        rem[arm]["n"] += 1
                    elif k == "relic":
                        c = r["candidates"][r["chosen"]]
                        key = (c.get("text_key") or "").rsplit(".", 1)[-1]
                        anc[arm][key] += 1; anc[arm]["n"] += 1
                        anc_recs[arm].append([(x.get("text_key") or "").rsplit(".", 1)[-1] for x in r["candidates"]] + [key])
                    elif k == "event" and r.get("source") == "event":
                        c = r["candidates"][r["chosen"]]
                        evopt[arm][(r.get("event_name"), c.get("title"))] += 1
                        v = r["visible"]
                        nxt = None
                        for r2 in recs[i + 1:]:
                            if (r2["act"], r2["floor"]) == (r["act"], r["floor"]):
                                nxt = (r2["visible"]["hp"], r2["visible"]["max_hp"], r2["visible"]["deck"]); break
                            if r2["act"] != r["act"] or r2["floor"] > r["floor"]:
                                break
                        if nxt is None:
                            f2 = [f for f in fights if f["act"] == r["act"] and f["floor"] == r["floor"] + 1]
                            if f2:
                                nxt = (f2[0]["hp_in"], f2[0]["max_hp"], None)
                        E = ev[arm]; E["n"] += 1
                        if nxt is None:
                            E["unobserved"] += 1; continue
                        E["obs"] += 1
                        E["hp_loss"] += nxt[0] < v["hp"] and nxt[1] >= v["max_hp"]
                        E["mhp_loss"] += nxt[1] < v["max_hp"]
                        E["hp_lost_sum"] += max(0, v["hp"] - nxt[0])
                        if nxt[2] is not None:
                            E["deck_obs"] += 1
                            c0 = sum(1 for x in v["deck"] if x.get("type") == "Curse")
                            c1 = sum(1 for x in nxt[2] if x.get("type") == "Curse")
                            E["curse_gain"] += c1 > c0
for line in gzip.open(D + "/human_a10.jsonl.gz", "rt"):
    if '"k":"shop"' not in line and '"k":"remove"' not in line and '"k":"relic"' not in line:
        continue
    r = json.loads(line)
    whos = ("human_all",) + (("human_win",) if r["w"] else ())
    k = r["k"]
    for who in whos:
        if k == "shop":
            S = shop[who]; S["visits"] += 1; S["gold_in"] += r["g"]
            spent = 0
            for j in r["ci"]:
                typ, tok = r["c"][j][0], r["c"][j][1]
                if typ == "none":
                    continue
                S["buy_" + typ] += 1
                i = tok.rstrip("+")
                pr = P["id"].get(i) or P["rarity"].get("%s|%s" % (typ, ((T.get(typ + "s") or {}).get(i) or {}).get("rarity")), P["type"].get(typ, 0))
                spent += pr
            S["nobuy"] += all(r["c"][j][0] == "none" for j in r["ci"])
            S["spent_est"] += spent; S["spent_frac_sum"] += min(spent / r["g"], 1.0) if r["g"] else 0
        elif k == "remove":
            rem[who]["n"] += 1; rem[who]["src_" + r["src"]] += 1
            for j in r["ci"]:
                rem[who][rm_class(r["c"][j][1])] += 1
        elif k == "relic":
            j = r["ci"][0]
            key = r["c"][j][1].split(".", 1)[-1]
            anc[who][key] += 1; anc[who]["n"] += 1
            if who == "human_win":
                for c in r["c"]:
                    anc_off[c[1].split(".", 1)[-1]] += 1
                anc_pick[key] += 1
out = {}
print("## shop per visit")
print("| who | visits | buy card | buy relic | buy potion | buy removal | no-buy % | gold in | spent frac |")
print("|---|---|---|---|---|---|---|---|---|")
for w, S in shop.items():
    n = max(S["visits"], 1)
    if w.startswith("human"):
        print("| %s | %d | %.2f | %.2f | %.2f | (remove rows) | %.1f | %.0f | %.2f (est. prices) |" % (w, S["visits"], S["buy_card"] / n, S["buy_relic"] / n, S["buy_potion"] / n, 100 * S["nobuy"] / n, S["gold_in"] / n, S["spent_frac_sum"] / n))
    else:
        print("| %s | %d | %.2f | %.2f | %.2f | %.2f | %.1f | %.0f | %.2f (left %.0f) |" % (w, S["visits"], S["buy_card"] / n, S["buy_relic"] / n, S["buy_potion"] / n, S["remove_card"] / n, 100 * S["nobuy"] / n, S["gold_in"] / n, S["spent_frac_sum"] / n, S["gold_left"] / n))
print("\n## removed card class (share of removed cards)")
cls = sorted({k for R in rem.values() for k in R if k != "n" and not k.startswith("src_")})
print("| who | n | " + " | ".join(cls) + " |"); print("|---" * (len(cls) + 2) + "|")
for w, R in rem.items():
    tot = sum(R[k] for k in cls) or 1
    print("| %s | %d | %s |" % (w, R["n"], " | ".join("%.1f" % (100 * R[k] / tot) for k in cls)))
print({w: {k: v for k, v in R.items() if k.startswith("src_")} for w, R in rem.items() if w.startswith("human")})
print("\n## ancient (relic kind) choice: agreement with human A10 winners' most-picked option among those offered")
for w in ARMS:
    agree = n = 0
    for rec in anc_recs[w]:
        opts, ch = rec[:-1], rec[-1]
        rates = [(anc_pick[o] / anc_off[o]) if anc_off[o] >= 30 else None for o in opts]
        if any(x is None for x in rates):
            continue
        n += 1; agree += opts[max(range(len(opts)), key=lambda i: rates[i])] == ch
    print(w, "agree %d/%d = %.1f%%" % (agree, n, 100 * agree / max(n, 1)))
for w in ARMS + ("human_win",):
    A = anc[w]; n = max(A["n"], 1)
    print(w, A["n"], ", ".join("%s %.1f" % (k, 100 * v / n) for k, v in A.most_common(13) if k != "n"))
print("\n## events (source=event, sim only): outcome seen at the next record on the same floor or the next floor's fight")
print("| arm | event decisions | observed | hp loss % | max hp loss % | mean hp lost | curse gain % (deck observed) |")
print("|---|---|---|---|---|---|---|")
for w in ARMS:
    E = ev[w]; o = max(E["obs"], 1)
    print("| %s | %d | %d | %.1f | %.1f | %.1f | %.1f (%d) |" % (w, E["n"], E["obs"], 100 * E["hp_loss"] / o, 100 * E["mhp_loss"] / o, E["hp_lost_sum"] / o, 100 * E["curse_gain"] / max(E["deck_obs"], 1), E["deck_obs"]))
for w in ARMS:
    print(w, "top options:", "; ".join("%s/%s %d" % (k[0], k[1], v) for k, v in evopt[w].most_common(12)))
