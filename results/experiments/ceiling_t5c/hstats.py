# -*- coding: utf-8 -*-
import json, collections, sys
D = json.load(open(sys.argv[1]))
HER = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")
tot = collections.Counter(); allasc = collections.Counter(); shapes = collections.Counter()
for p, d in D.items():
    for k, v in d["c"].items():
        if k.startswith("all|"):
            allasc[k] += v
        else:
            tot[k] += v
    shapes.update(d["shapes"])
def table(vf, title):
    print("### %s\n" % title)
    print("| Hero | Runs | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | Win % |")
    print("|---|---|---|---|---|---|")
    agg = collections.Counter()
    for ch in HER:
        c = collections.Counter()
        for k, v in tot.items():
            ver, cc, m = k.split("|")
            if cc == ch and vf(ver):
                c[m] += v
        n = c["n"]
        if ch != "FOOL":
            agg.update(c)
        print("| %s | %d | %s |" % (ch, n, " | ".join("%.1f" % (100.0 * c[m] / n) if n else "-" for m in ("B1", "B2", "B3a", "WIN"))))
    n = agg["n"]
    print("| Five heroes total | %d | %s |\n" % (n, " | ".join("%.1f" % (100.0 * agg[m] / n) for m in ("B1", "B2", "B3a", "WIN"))))
table(lambda v: True, "all versions")
table(lambda v: v.startswith("v0.111.0"), "v0.111.0 only")
print("A10 win shapes:", shapes.most_common(8))
print("versions with A10:", sorted({k.split('|')[0] for k in tot}))
print("check A10 n (all asc counter):", {ch: allasc["all|%s|10|n" % ch] for ch in HER})
