# -*- coding: utf-8 -*-
"""Course offline-RL dataset: sim_extract rows -> candidate after-state arrays + state arrays (numpy shards).

Reuses the scorer v2 feature pipeline (sim_feat.Featurizer(v2=True)) unchanged: every candidate of every kept
decision row is encoded as its after-state(s) (shop remove_card: one after-state per deck card); the pre-decision
state (for V(s)) is the same encoding with no candidate element (Featurizer._assemble with an empty front, price 0).

Rows kept: data sets in --sets (default r0 r1 r1h r1h2 and the machine-B *new continuations), run filters of
sim_train.load (acc_ seeds, non-solver combat, skipped act-start Ancient), draft_by in (policy, explore) (behavior policy rows;
exploration steps included, flagged), 0 <= ci < len(c).
Split by run: test = crc32("crs_split|" + run) % 10 == 0 (10%); inner validation (early stopping / selection) =
crc32("v" + run) % 10 == 0 among the rest; train = the remainder.
Per row: next row index in the same act (act-boss episodes) and in the same run (win episodes), -1 = terminal.

python -m sts2ai.course.build --data ./course_rl/data --out ./course_rl/ds --workers 32
"""

import argparse
import collections
import json
import multiprocessing as mp
import os
import time
import zlib

import numpy as np

from sts2ai.scorer.sim_feat import (
    KINDS7,
    L_MAX,
    N_SCAL2,
    Featurizer,
    Vocab,
    pack,
    tokens_of_row,
)
from sts2ai.scorer import sim_train as ST

BEHAVIOR_DB = ("policy", "explore", None)  # PPO pick, its exploration step, or no draft_by (old generator, policy only); scorer / hybrid rows excluded
DEF_SETS = ("r0", "r1", "r1h", "r1h2", "r1new", "r1hnew", "r1h2new")
G = {}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def split_of(run):
    if zlib.crc32(("crs_split|" + run).encode()) % 10 == 0:
        return 2
    if zlib.crc32(("v" + run).encode()) % 10 == 0:
        return 1
    return 0


def state_enc(fz, row):
    deck, rel, pot = row["deck"], list(row["rel"]), list(row["pot"])
    return (
        fz._assemble(row, deck, [], rel, pot),
        fz._sc(row, deck, len(rel), len(pot), 0.0),
    )


def _work(lo_hi):
    lo, hi = lo_hi
    fz, rows = G["fz"], G["rows"]
    cand_states, cand_owner, st_states, cats, ch_states, ch_ok = [], [], [], [], [], []
    for i in range(lo, hi):
        r = rows[i]
        st_states.append(state_enc(fz, r))
        c = r["c"][r["ci"]]
        if c["a"] == "remove_card":
            ok = bool(r.get("nx"))
            ch_states.append(
                fz.after(r, r["ci"], removal=r["nx"])[0]
                if ok
                else fz.after(r, r["ci"])[0]
            )
        else:
            ok = True
            ch_states.append(fz.after(r, r["ci"])[0])
        ch_ok.append(ok)
        cats.append(fz.cats(r))
        for ci in range(len(r["c"])):
            for s in fz.after(r, ci):
                cand_states.append(s)
                cand_owner.append((i, ci))
    Ec, Sc, _ = pack(cand_states, [[0, 0, 0]] * len(cand_states))
    Es, Ss, Cr = pack(st_states, cats)
    Eh, Sh, _ = pack(ch_states, cats)
    return (
        lo,
        hi,
        Ec,
        Sc,
        np.asarray(cand_owner, np.int64).reshape(-1, 2),
        Es,
        Ss,
        Cr,
        Eh,
        Sh,
        np.array(ch_ok),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sets", default=",".join(DEF_SETS))
    ap.add_argument("--workers", type=int, default=32)
    ap.add_argument("--min_count", type=int, default=3)
    a = ap.parse_args()
    assert not os.path.exists(a.out), a.out + " exists"
    os.makedirs(a.out)
    sets = set(a.sets.split(","))
    runs, rows, names, drop = ST.load(a.data)
    log(
        "loaded runs %d rows %d dropped %s"
        % (len(runs), len(rows), {k: v for k, v in drop.items() if ":" not in k})
    )
    n_anc = sum(v for k, v in drop.items() if k.startswith("ancient"))
    cnt_db = collections.Counter((r["set"], r.get("db")) for r in rows)
    rows = [r for r in rows if r["set"] in sets]
    vocab_cnt = collections.Counter()
    for r in rows:
        vocab_cnt.update(tokens_of_row(r, names))
    keep = [
        r
        for r in rows
        if r.get("db") in BEHAVIOR_DB and 0 <= r["ci"] < len(r["c"]) and r["k"] in KINDS7
    ]
    log("rows in sets %d, kept (db policy, valid ci) %d" % (len(rows), len(keep)))
    voc = Vocab.build(vocab_cnt, a.min_count)
    fz = Featurizer(voc, names, v2=True)
    # order: by run, then original file order (decision order within a run)
    for j, r in enumerate(keep):
        r["_o"] = j
    keep.sort(key=lambda r: (r["r"], r["_o"]))
    R = len(keep)
    nxt_act = np.full(R, -1, np.int64)
    nxt_run = np.full(R, -1, np.int64)
    for i in range(R - 1):
        if keep[i + 1]["r"] == keep[i]["r"]:
            nxt_run[i] = i + 1
            if ST.act3(keep[i + 1]["act"]) == ST.act3(keep[i]["act"]):
                nxt_act[i] = i + 1
    G["fz"], G["rows"] = fz, keep
    chunks = [(lo, min(lo + 4000, R)) for lo in range(0, R, 4000)]
    Ec_l, Sc_l, own_l, Es_l, Ss_l, Cr_l, Eh_l, Sh_l, ok_l = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    with mp.get_context("fork").Pool(a.workers) as pool:
        for k, res in enumerate(pool.imap(_work, chunks)):
            lo, hi, Ec, Sc, own, Es, Ss, Cr, Eh, Sh, ok = res
            Ec_l.append(Ec)
            Sc_l.append(Sc)
            own_l.append(own)
            Es_l.append(Es)
            Ss_l.append(Ss)
            Cr_l.append(Cr)
            Eh_l.append(Eh)
            Sh_l.append(Sh)
            ok_l.append(ok)
            if k % 100 == 0:
                log("chunk %d / %d" % (k, len(chunks)))
    own = np.concatenate(own_l)
    np.save(os.path.join(a.out, "Ec.npy"), np.concatenate(Ec_l))
    np.save(os.path.join(a.out, "Sc.npy"), np.concatenate(Sc_l))
    np.save(os.path.join(a.out, "Es.npy"), np.concatenate(Es_l))
    np.save(os.path.join(a.out, "Ss.npy"), np.concatenate(Ss_l))
    np.save(os.path.join(a.out, "Cr.npy"), np.concatenate(Cr_l))
    np.save(os.path.join(a.out, "Eh.npy"), np.concatenate(Eh_l))
    np.save(os.path.join(a.out, "Sh.npy"), np.concatenate(Sh_l))
    # candidate-state -> row / candidate; row -> [start, end) of its states (states are row-contiguous)
    np.save(os.path.join(a.out, "st_row.npy"), own[:, 0])
    np.save(os.path.join(a.out, "st_cand.npy"), own[:, 1])
    start = np.searchsorted(own[:, 0], np.arange(R), "left")
    end = np.searchsorted(own[:, 0], np.arange(R), "right")
    ncand = np.array([len(r["c"]) for r in keep], np.int64)
    pr_top = np.array(
        [
            int(np.argmax(r["pr"]))
            if r.get("pr") and len(r["pr"]) == len(r["c"])
            else -1
            for r in keep
        ],
        np.int64,
    )
    rr = [runs[r["r"]] for r in keep]
    act = np.array([ST.act3(r["act"]) for r in keep], np.int64)
    meta = dict(
        r=np.array([r["r"] for r in keep]),
        m=np.array([r["m"] for r in keep]),
        set=np.array([r["set"] for r in keep]),
        k=np.array([KINDS7.index(r["k"]) for r in keep], np.int64),
        act=act,
        a=np.array([int(r.get("a") or 0) for r in keep], np.int64),
        ci=np.array([r["ci"] for r in keep], np.int64),
        ncand=ncand,
        pr_top=pr_top,
        ex=np.array([bool(r["ex"]) for r in keep]),
        ch_ok=np.concatenate(ok_l),
        uni=np.array([ST.is_uniform(r) for r in keep]),
        st_start=start,
        st_end=end,
        nxt_act=nxt_act,
        nxt_run=nxt_run,
        ya=np.array([o[ST.ACT_Y[x]] for o, x in zip(rr, act)], np.float32),
        b1=np.array([o["b1"] for o in rr], np.float32),
        b2=np.array([o["b2"] for o in rr], np.float32),
        b3a=np.array([o["b3a"] for o in rr], np.float32),
        win=np.array([o["win"] for o in rr], np.float32),
        fr=np.array([o["fr"] or 0 for o in rr], np.float32),
        s30=np.array([ST.is_s30(o) for o in rr]),
        split=np.array([split_of(r["r"]) for r in keep], np.int64),
    )
    np.savez(os.path.join(a.out, "rows.npz"), **meta)
    json.dump(voc.itos, open(os.path.join(a.out, "vocab.json"), "w"))
    json.dump(names, open(os.path.join(a.out, "names.json"), "w"))
    runs_kept = {r["r"] for r in keep}
    sp = collections.Counter(split_of(x) for x in runs_kept)
    info = dict(
        runs_loaded=len(runs),
        ancient_skipped_runs=n_anc,
        drop={k: v for k, v in drop.items() if ":" not in k},
        db_by_set={"%s|%s" % k: v for k, v in sorted(cnt_db.items(), key=str)},
        rows_kept=R,
        cand_states=int(len(own)),
        runs_kept=len(runs_kept),
        runs_by_split={"train": sp[0], "inner_val": sp[1], "test": sp[2]},
        vocab=len(voc.itos),
        sets=sorted(sets),
        L_MAX=L_MAX,
        n_scal=N_SCAL2,
    )
    json.dump(info, open(os.path.join(a.out, "info.json"), "w"), indent=1)
    log("done", json.dumps(info)[:2000])


if __name__ == "__main__":
    main()
