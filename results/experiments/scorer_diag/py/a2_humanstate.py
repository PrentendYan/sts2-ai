# -*- coding: utf-8 -*-
"""Scorer argmax (V and I) on HUMAN A10 states (act 1 floors 1-5 card rewards): per-card first-choice rates and skip
rate, to separate 'model ranks this way anyway' from 'sim states are out of distribution'."""
import collections, gzip, json, random, sys
sys.path.insert(0, "../../../code/gen_scorer")
from sts2ai.scorer.infer import Scorer, CHARS
D = "diag_data"
S = D + "/sc/scorer_v0d"
sc = Scorer(S + "/best.pt", S + "/vocab.json", S + "/engine_table.json")
def tk(t, unk):
    x = sc.tok(t)
    return unk if x is None else x
rng = random.Random(0)
off = collections.Counter(); pk = collections.Counter(); sk = collections.Counter()
N = 0
for line in gzip.open(D + "/human_a10.jsonl.gz", "rt"):
    if '"k":"card_reward"' not in line or '"act":1,' not in line:
        continue
    r = json.loads(line)
    if r["act"] != 1 or r["af"] > 5 or r["ch"] not in ("IRONCLAD", "NECROBINDER") or not r["v"].startswith("v0.11"):
        continue
    if rng.random() > 0.25:
        continue
    s = {"char": CHARS.index(r["ch"]), "asc": 10, "act": 1, "boss": 0, "af": float(r["af"]), "f": float(r["f"]),
         "hp": float(r["hp"]), "mhp": float(r["mhp"]), "g": float(r["g"]), "deck": [tk(t, 1) for t in r["deck"]],
         "rel": [tk(t, 2) for t in r["rel"]], "pot": [tk(t, 3) for t in r["pot"]], "pend": 0}
    sts = []
    for c in r["c"]:
        sts.append(dict(s, deck=s["deck"] + [tk(c[1], 1)]) if c[0] == "card" else s)
    pw, im = sc.values(sts)
    hasskip = any(c[0] == "none" for c in r["c"])
    for head, vals in (("V", pw), ("I", im)):
        j = max(range(len(vals)), key=lambda i: vals[i])
        if hasskip:
            sk[(r["ch"], head, "n")] += 1; sk[(r["ch"], head, "skip")] += r["c"][j][0] == "none"
        for i, c in enumerate(r["c"]):
            if c[0] == "card":
                off[(r["ch"], head, c[1].rstrip("+"))] += 1
                pk[(r["ch"], head, c[1].rstrip("+"))] += i == j
    N += 1
print("rows", N)
for h in ("IRONCLAD", "NECROBINDER"):
    for head in ("V", "I"):
        print(h, head, "skip %.1f%% of %d" % (100 * sk[(h, head, "skip")] / max(sk[(h, head, "n")], 1), sk[(h, head, "n")]))
json.dump({"off": [[list(k), v] for k, v in off.items()], "pk": [[list(k), v] for k, v in pk.items()]},
          open(D + "/a2_humanstate.json", "w"))
for c in ("POMMEL_STRIKE", "MOLTEN_FIST", "TREMBLE", "ANGER", "TRUE_GRIT", "BREAKTHROUGH", "SETUP_STRIKE", "ARMAMENTS",
          "SHRUG_IT_OFF", "TWIN_STRIKE", "PERFECTED_STRIKE", "HEADBUTT", "IRON_WAVE"):
    k = "CARD." + c
    print(c, " ".join("%s %.0f%%(%d)" % (hd, 100 * pk[("IRONCLAD", hd, k)] / max(off[("IRONCLAD", hd, k)], 1), off[("IRONCLAD", hd, k)]) for hd in ("V", "I")))
