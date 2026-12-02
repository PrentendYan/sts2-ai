# -*- coding: utf-8 -*-
"""Rows (build.py output) -> numpy arrays + vocabulary + price table for training / evaluation.

Split by run: crc32(run_id) % 100 < 80 train, < 90 val, else test (all rows of a run in one split).
Vocabulary from train rows only (min count); unseen tokens map to a per-type UNK.
Prices (gold) are not in the records: estimated from shop visits with exactly one purchase and no removal
(median gold_spent per item id with >= 5 such visits, else median per type+rarity, else per type).

python -m sts2ai.scorer.encode --rows 'rows/*.jsonl.gz' --stats 'rows/*.json' --table engine_table.json --out enc/
"""

import argparse
import collections
import glob
import gzip
import json
import os
import zlib

import numpy as np

CHARS = ("IRONCLAD", "SILENT", "DEFECT", "REGENT", "NECROBINDER", "FOOL")
KINDS = ("card_reward", "shop", "relic", "relic_rand", "remove", "event")
CTYPES = ("none", "card", "relic", "potion", "remove", "event")
SPECIAL = (
    "<pad>",
    "<unk_card>",
    "<unk_relic>",
    "<unk_potion>",
    "<unk_event>",
    "<unk_boss>",
)
UNK = {"card": 1, "remove": 1, "relic": 2, "potion": 3, "event": 4, "boss": 5}
VGROUPS = ("v0.109", "v0.110", "v0.111", "v0.113")  # game version group (input feature)
SOURCES = ("human", "sim")
FLAGS = (
    "cand_changed",
    "deck_changed",
    "multi_step",
    "removed_here",
    "pick_not_in_deck",
    "also_transform",
)


def vgroup_of(version):
    for i, g in enumerate(VGROUPS):
        if str(version or "").startswith(g):
            return i
    return len(VGROUPS) - 1  # unknown -> newest


def split_of(run_id):
    h = zlib.crc32(run_id.encode()) % 100
    return 0 if h < 80 else (1 if h < 90 else 2)


def iter_rows(pattern):
    for p in sorted(glob.glob(pattern)):
        with gzip.open(p, "rt") as f:
            for line in f:
                yield json.loads(line)


class Vocab:
    def __init__(self, toks=None):
        self.itos = list(SPECIAL) + sorted(toks or [])
        self.stoi = {t: i for i, t in enumerate(self.itos)}

    def get(self, tok, typ):
        if tok is None:
            return 0
        i = self.stoi.get(tok)
        if i is None and tok.endswith("+"):
            i = self.stoi.get(tok[:-1])  # unseen upgraded variant -> base card
        return UNK[typ] if i is None else i


def price_table(stats_glob, table):
    obs = collections.defaultdict(list)
    for p in glob.glob(stats_glob):
        for k, n in json.load(open(p)).items():
            if k.startswith("price|"):
                parts = k.split("|")
                if parts[1] == "remove":
                    obs[("remove", None)] += [int(parts[2])] * n
                else:
                    obs[(parts[1], parts[2])] += [int(parts[3])] * n
    by_id, by_rar, by_type = (
        {},
        collections.defaultdict(list),
        collections.defaultdict(list),
    )
    for (typ, i), v in obs.items():
        if typ == "remove":
            by_id["remove"] = float(np.median(v))
            continue
        ent = (
            table.get(
                {"card": "cards", "relic": "relics", "potion": "potions"}[typ], {}
            ).get(i)
            or {}
        )
        by_rar["%s|%s" % (typ, ent.get("rarity"))] += v
        by_type[typ] += v
        if len(v) >= 5:
            by_id[i] = float(np.median(v))
    return {
        "id": by_id,
        "rarity": {k: float(np.median(v)) for k, v in by_rar.items() if len(v) >= 5},
        "type": {k: float(np.median(v)) for k, v in by_type.items()},
    }


def price_of(pt, table, typ, tok):
    if typ not in ("card", "relic", "potion"):
        return 0.0
    i = tok.rstrip("+")
    if i in pt["id"]:
        return pt["id"][i]
    ent = (
        table.get(
            {"card": "cards", "relic": "relics", "potion": "potions"}[typ], {}
        ).get(i)
        or {}
    )
    return pt["rarity"].get(
        "%s|%s" % (typ, ent.get("rarity")), pt["type"].get(typ, 0.0)
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows", required=True)
    ap.add_argument("--stats", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min_count", type=int, default=20)
    ap.add_argument("--vocab", default="", help="reuse this vocab.json (and prices.json next to it), e.g. "
                                                "to encode sim rows for continued training")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    et = json.load(open(a.table))
    if a.vocab:
        pt = json.load(open(os.path.join(os.path.dirname(a.vocab), "prices.json")))
    else:
        pt = price_table(a.stats, et)
    json.dump(pt, open(os.path.join(a.out, "prices.json"), "w"), indent=0)
    # pass 1: vocabulary (train split only) and sizes
    cnt = collections.Counter()
    n_rows = n_deck = n_rel = n_pot = n_cand = 0
    runs = {}
    versions = collections.Counter()
    srcs = collections.Counter()
    for r in iter_rows(a.rows):
        n_rows += 1
        n_deck += len(r["deck"])
        n_rel += len(r["rel"])
        n_pot += len(r["pot"])
        n_cand += len(r["c"])
        versions[r["v"]] += 1
        srcs[r["src"]] += 1
        if r["r"] not in runs:
            runs[r["r"]] = len(runs)
        if split_of(r["r"]) == 0:
            cnt.update(r["deck"])
            cnt.update(r["rel"])
            cnt.update(r["pot"])
            cnt.update(c[1] for c in r["c"] if c[1])
            if r["boss"]:
                cnt["BOSS." + r["boss"]] += 1
    if a.vocab:
        voc = Vocab()
        voc.itos = json.load(open(a.vocab))
        voc.stoi = {t: i for i, t in enumerate(voc.itos)}
    else:
        voc = Vocab([t for t, n in cnt.items() if n >= a.min_count])
    json.dump(voc.itos, open(os.path.join(a.out, "vocab.json"), "w"))
    vlist = sorted(versions)
    slist = sorted(srcs)
    json.dump(
        {
            "versions": vlist,
            "srcs": slist,
            "chars": CHARS,
            "kinds": KINDS,
            "ctypes": CTYPES,
            "flags": FLAGS,
            "n_rows": n_rows,
            "n_runs": len(runs),
        },
        open(os.path.join(a.out, "meta.json"), "w"),
        indent=1,
    )
    # pass 2: arrays
    M = {
        k: np.zeros(n_rows, dt)
        for k, dt in (
            ("char", np.int8),
            ("asc", np.int8),
            ("act", np.int8),
            ("af", np.int8),
            ("f", np.int16),
            ("kind", np.int8),
            ("win", np.int8),
            ("split", np.int8),
            ("ver", np.int8),
            ("src", np.int16),
            ("base_real", np.int8),
            ("flags", np.int16),
            ("boss", np.int32),
            ("run", np.int32),
            ("hp", np.float32),
            ("mhp", np.float32),
            ("g", np.float32),
            ("source", np.int8),
            ("vgroup", np.int8),
        )
    }
    deck = np.zeros(n_deck, np.int32)
    rel = np.zeros(n_rel, np.int32)
    pot = np.zeros(n_pot, np.int32)
    ctype = np.zeros(n_cand, np.int8)
    ctok = np.zeros(n_cand, np.int32)
    cchosen = np.zeros(n_cand, np.int8)
    cprice = np.zeros(n_cand, np.float32)
    cpe = np.zeros(n_cand, np.int8)  # 1 = price estimated (human records carry no prices)
    offs = {k: np.zeros(n_rows + 1, np.int64) for k in ("deck", "rel", "pot", "cand")}
    pos = {"deck": 0, "rel": 0, "pot": 0, "cand": 0}
    vidx = {v: i for i, v in enumerate(vlist)}
    sidx = {s: i for i, s in enumerate(slist)}
    for i, r in enumerate(iter_rows(a.rows)):
        M["char"][i] = CHARS.index(r["ch"])
        M["asc"][i] = r["a"]
        M["act"][i] = r["act"]
        M["af"][i] = r["af"]
        M["f"][i] = r["f"]
        M["kind"][i] = KINDS.index(r["k"])
        M["win"][i] = r["w"]
        M["split"][i] = split_of(r["r"])
        M["ver"][i] = vidx[r["v"]]
        M["src"][i] = sidx[r["src"]]
        M["base_real"][i] = int(r["base_real"])
        M["flags"][i] = sum(1 << j for j, fl in enumerate(FLAGS) if fl in r["fl"])
        M["boss"][i] = voc.get("BOSS." + r["boss"], "boss") if r["boss"] else 0
        M["run"][i] = runs[r["r"]]
        M["hp"][i], M["mhp"][i], M["g"][i] = r["hp"], r["mhp"], r["g"]
        M["source"][i] = SOURCES.index(r.get("srcset", "human"))
        M["vgroup"][i] = vgroup_of(r["v"])
        for key, arr, toks, typ in (
            ("deck", deck, r["deck"], "card"),
            ("rel", rel, r["rel"], "relic"),
            ("pot", pot, r["pot"], "potion"),
        ):
            p = pos[key]
            arr[p : p + len(toks)] = [voc.get(t, typ) for t in toks]
            pos[key] = p + len(toks)
            offs[key][i + 1] = pos[key]
        p = pos["cand"]
        ch = set(r["ci"])
        for j, c in enumerate(r["c"]):
            typ, tok = c[0], c[1]
            ctype[p + j] = CTYPES.index(typ)
            ctok[p + j] = voc.get(tok, typ) if typ != "none" else 0
            cchosen[p + j] = j in ch
            if len(c) > 2 and c[2] is not None:  # real price (sim records)
                cprice[p + j] = float(c[2])
            elif r["k"] == "shop" and tok:
                cprice[p + j] = price_of(pt, et, typ, tok)
                cpe[p + j] = 1
        pos["cand"] = p + len(r["c"])
        offs["cand"][i + 1] = pos["cand"]
    np.savez(
        os.path.join(a.out, "data.npz"),
        deck=deck,
        rel=rel,
        pot=pot,
        ctype=ctype,
        ctok=ctok,
        cchosen=cchosen,
        cprice=cprice,
        cpe=cpe,
        **{"off_" + k: v for k, v in offs.items()},
        **M,
    )
    run_ids = [None] * len(runs)
    for k, v in runs.items():
        run_ids[v] = k
    json.dump(run_ids, open(os.path.join(a.out, "run_ids.json"), "w"))
    print(
        json.dumps(
            {"rows": n_rows, "runs": len(runs), "vocab": len(voc.itos), "cands": n_cand}
        )
    )


if __name__ == "__main__":
    main()
