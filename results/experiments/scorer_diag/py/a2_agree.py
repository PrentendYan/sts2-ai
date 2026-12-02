# -*- coding: utf-8 -*-
"""Card reward: does each arm take the option with the highest human-A10-winner pick rate (per hero x act; skip
counted as an option with the winners' skip rate in that hero x act)? Also attack share of picks."""
import collections, glob, gzip, json
D = "diag_data"
off = collections.Counter(); pk = collections.Counter()
for line in gzip.open(D + "/human_a10.jsonl.gz", "rt"):
    if '"k":"card_reward"' not in line or '"w":1,' not in line:
        continue
    r = json.loads(line)
    h, a = r["ch"], min(r["act"], 3)
    for j, c in enumerate(r["c"]):
        t = "SKIP" if c[0] == "none" else c[1].rstrip("+")
        off[(h, a, t)] += 1; pk[(h, a, t)] += j in r["ci"]
acc = collections.Counter()
for m in ("mA", "mB"):
    for arm in ("policy", "scorer_value", "scorer_imit"):
        for p in glob.glob("%s/%s/%s/w*_decisions_0*.jsonl" % (D, m, arm)):
            for line in open(p):
                r = json.loads(line)
                if r["kind"] != "card_reward" or r["char"] == "Fool":
                    continue
                h, a = r["char"].upper(), min(r["act"], 3)
                toks = []
                for c in r["candidates"]:
                    toks.append("SKIP" if c.get("opt") == "skip" else (c.get("id") or "?"))
                if "?" in toks:
                    continue
                rates = [pk[(h, a, t)] / off[(h, a, t)] if off[(h, a, t)] >= 30 else None for t in toks]
                ch = r["candidates"][r["chosen"]]
                if ch.get("opt") != "skip":
                    acc[(arm, a, "picks")] += 1; acc[(arm, a, "atk")] += ch.get("type") == "Attack"
                if any(x is None for x in rates):
                    continue
                best = max(range(len(toks)), key=lambda i: rates[i])
                acc[(arm, a, "n")] += 1; acc[(arm, a, "agree")] += best == r["chosen"]
                acc[(arm, a, "hbest_skip")] += toks[best] == "SKIP"
print("| arm | act | screens | agree with H-win top option % | H-win top = skip % | attack share of picks % |")
print("|---|---|---|---|---|---|")
for arm in ("policy", "scorer_value", "scorer_imit"):
    for a in (1, 2, 3):
        n = acc[(arm, a, "n")]
        print("| %s | %d | %d | %.1f | %.1f | %.1f |" % (arm, a, n, 100 * acc[(arm, a, "agree")] / max(n, 1), 100 * acc[(arm, a, "hbest_skip")] / max(n, 1), 100 * acc[(arm, a, "atk")] / max(acc[(arm, a, "picks")], 1)))
