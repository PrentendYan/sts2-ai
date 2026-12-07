# -*- coding: utf-8 -*-
import collections, json, math
D = "diag_data"
z = json.load(open(D + "/a2_counts.json"))
off = {tuple(k): v for k, v in z["off"]}; pick = {tuple(k): v for k, v in z["pick"]}
WHO = ("human_all", "human_win", "policy", "scorer_value", "scorer_imit")
LAB = {"human_all": "H all", "human_win": "H win", "policy": "P", "scorer_value": "V", "scorer_imit": "I"}
def rate(w, h, c):
    n = off.get((w, h, c), 0)
    return (pick.get((w, h, c), 0) / n, n) if n else (None, 0)
def spear(a, b):
    def rk(x):
        o = sorted(range(len(x)), key=lambda i: x[i]); r = [0] * len(x)
        for j, i in enumerate(o): r[i] = j
        return r
    ra, rb = rk(a), rk(b); n = len(a)
    ma, mb = sum(ra) / n, sum(rb) / n
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = math.sqrt(sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb))
    return num / den if den else float("nan")
lines = []; summ = []
for h in ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL"):
    tot = collections.Counter()
    for (w, hh, c), n in off.items():
        if hh == h and w in ("policy", "scorer_value", "scorer_imit"):
            tot[c] += n
    top = [c for c, _ in tot.most_common(20)]
    lines.append("\n### %s (Act 1 floors 1-5 card reward, top pick rate = times chosen/times shown, parentheses = times shown)" % h)
    lines.append("| card | " + " | ".join(LAB[w] for w in WHO) + " |"); lines.append("|---" * 6 + "|")
    cols = {w: [] for w in WHO}
    for c in top:
        cells = []
        for w in WHO:
            r, n = rate(w, h, c)
            cells.append("%.0f%% (%d)" % (100 * r, n) if r is not None else "-")
            cols[w].append(r if r is not None else 0.0)
        lines.append("| %s | %s |" % (c.replace("CARD.", ""), " | ".join(cells)))
    summ.append((h, {w: sum(cols[w]) / len(top) for w in WHO},
                 {w: spear(cols[w], cols["human_win"]) for w in ("policy", "scorer_value", "scorer_imit", "human_all")}))
open(D + "/a2_cards.md", "w").write("\n".join(lines) + "\n")
print("| hero | mean pick% top20: H all / H win / P / V / I | Spearman vs H win: H all / P / V / I |")
print("|---|---|---|")
for h, m, s in summ:
    print("| %s | %s | %s |" % (h, " / ".join("%.0f" % (100 * m[w]) for w in WHO),
                               " / ".join("%.2f" % s[w] for w in ("human_all", "policy", "scorer_value", "scorer_imit"))))
