# -*- coding: utf-8 -*-
import collections, gzip, json
D = "diag_data"
T = json.load(open(D + "/sc/scorer_v0d/engine_table.json"))["cards"]
acc = collections.Counter()
for line in gzip.open(D + "/human_a10.jsonl.gz", "rt"):
    if '"k":"card_reward"' not in line:
        continue
    r = json.loads(line)
    if r["ch"] == "FOOL":
        continue
    a = min(r["act"], 3)
    for who in ("all",) + (("win",) if r["w"] else ()):
        for j in r["ci"]:
            c = r["c"][j]
            if c[0] == "card":
                acc[(who, a, "n")] += 1
                acc[(who, a, "atk")] += (T.get(c[1].rstrip("+")) or {}).get("type") == "Attack"
        for c in r["c"]:
            if c[0] == "card":
                acc[(who, a, "off")] += 1
                acc[(who, a, "offatk")] += (T.get(c[1].rstrip("+")) or {}).get("type") == "Attack"
for who in ("all", "win"):
    for a in (1, 2, 3):
        print(who, a, "attack share of picks %.1f%%, of offers %.1f%%" % (100 * acc[(who, a, "atk")] / acc[(who, a, "n")], 100 * acc[(who, a, "offatk")] / acc[(who, a, "off")]))
