# -*- coding: utf-8 -*-
"""A2: card reward behaviour, sim arms vs human A10 (all / winners)."""
import collections, glob, gzip, json
D = "diag_data"
ARMS = ("policy", "scorer_value", "scorer_imit")
HEROES = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")

def phase(act, af):
    if act == 1:
        return "a1_early(1-8)" if af <= 8 else "a1_late(9+)"
    return "a%d" % act

# offered/picked counters: key (src, hero, card) ; src in arms + human_all + human_win
off = collections.Counter(); pick = collections.Counter()
skip = collections.Counter(); scr = collections.Counter()
srcs = collections.Counter()
for m in ("mA", "mB"):
    for arm in ARMS:
        for p in glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm)):
            for line in open(p):
                r = json.loads(line)
                if r["kind"] != "card_reward":
                    continue
                h = r["char"].upper(); act = r["act"]; af = r["floor"]
                cs = r["candidates"]
                ch = cs[r["chosen"]]
                has_skip = any(c.get("opt") == "skip" for c in cs)
                srcs[(arm, r["source"])] += 1
                if has_skip:
                    skip[(arm, phase(act, af), "n")] += 1
                    skip[(arm, phase(act, af), "skip")] += ch.get("opt") == "skip"
                    skip[(arm, "all", "n")] += 1
                    skip[(arm, "all", "skip")] += ch.get("opt") == "skip"
                if act == 1 and af <= 5:
                    for c in cs:
                        if c.get("id"):
                            off[(arm, h, c["id"])] += 1
                    if ch.get("id"):
                        pick[(arm, h, ch["id"])] += 1
                    skip[(arm, "a1_f1-5", "n")] += has_skip
                    skip[(arm, "a1_f1-5", "skip")] += has_skip and ch.get("opt") == "skip"
for line in gzip.open(D + "/human_a10.jsonl.gz", "rt"):
    if '"k":"card_reward"' not in line:
        continue
    r = json.loads(line)
    h = r["ch"]; act = r["act"]; af = r["af"]
    cs = r["c"]; chosen = set(r["ci"])
    has_skip = any(c[0] == "none" for c in cs)
    for who in (("human_all",) + (("human_win",) if r["w"] else ())):
        srcs[(who, r["src"])] += 1
        if has_skip:
            ps = phase(act, af)
            skip[(who, ps, "n")] += 1
            skip[(who, ps, "skip")] += any(cs[j][0] == "none" for j in chosen)
            skip[(who, "all", "n")] += 1
            skip[(who, "all", "skip")] += any(cs[j][0] == "none" for j in chosen)
        if act == 1 and af <= 5:
            skip[(who, "a1_f1-5", "n")] += has_skip
            skip[(who, "a1_f1-5", "skip")] += has_skip and any(cs[j][0] == "none" for j in chosen)
            for j, c in enumerate(cs):
                if c[0] == "card":
                    cid = c[1].rstrip("+")
                    off[(who, h, cid)] += 1
                    if j in chosen:
                        pick[(who, h, cid)] += 1
out = {"off": [[list(k), v] for k, v in off.items()], "pick": [[list(k), v] for k, v in pick.items()],
       "skip": [[list(k), v] for k, v in skip.items()], "srcs": [[list(k), v] for k, v in srcs.items()]}
json.dump(out, open(D + "/a2_counts.json", "w"))
WHO = ("human_all", "human_win") + ARMS
print("## skip rate (card_reward screens with a skip option)")
print("| phase | " + " | ".join(WHO) + " |"); print("|---" * (len(WHO) + 1) + "|")
for ph in ("a1_f1-5", "a1_early(1-8)", "a1_late(9+)", "a2", "a3", "all"):
    row = []
    for w in WHO:
        n = skip[(w, ph, "n")]; s = skip[(w, ph, "skip")]
        row.append("%.1f%% (%d)" % (100 * s / n, n) if n else "-")
    print("| %s | %s |" % (ph, " | ".join(row)))
print("\nsources:", sorted(srcs.items()))
