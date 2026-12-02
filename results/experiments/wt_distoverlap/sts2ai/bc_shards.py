# -*- coding: utf-8 -*-
"""Merge bc_deck example files into shuffled, pre-encoded numpy shards (obs2.encode2 layout) for fast loading.

Each shard is a directory of .npy files (compact dtypes; load with load_shard(), which restores the dtypes
obs2 / model2 expect). Fields: OBS_KEYS2 arrays (incl. ch, the obs2 character id), label (index into the legal action list), weight (default 1,
times any down-weight from --exclusions), and per-row meta: version, decision, ascension, act, floor, win,
run (index into index.json["runs"], for run-grouped validation splits).

    python -m sts2ai.bc_shards --inputs '/sts2_ai/data/bc/v0.11*/ironclad_a8_10/win/examples.jsonl.gz' \
        --out /sts2_ai/data/bc/shards/win_a8_10
"""

import argparse
import glob
import json
import os
import shutil

import numpy as np

from sts2ai.bc_deck import load_examples
from sts2ai.obs2 import A_MAX2, F_TOK2, L_MAX2, N_GLOB2, OBS_KEYS2, encode2

STORE = {  # key: (row shape, stored dtype, dtype restored by load_shard)
    "tg": ((L_MAX2,), np.int8, np.int64),
    "ti": ((L_MAX2,), np.int32, np.int64),
    "tf": ((L_MAX2, F_TOK2), np.float16, np.float32),
    "gl": ((N_GLOB2,), np.float32, np.float32),
    "at": ((A_MAX2,), np.int8, np.int64),
    "asub": ((A_MAX2,), np.int16, np.int64),
    "atar": ((A_MAX2,), np.int16, np.int64),
    "am": ((A_MAX2,), np.bool_, np.bool_),
    "ch": ((), np.int8, np.int64),
    "label": ((), np.int16, np.int64),
    "weight": ((), np.float32, np.float32),
    "version": ((), np.int16, np.int64),
    "decision": ((), np.int8, np.int64),
    "ascension": ((), np.int8, np.int64),
    "act": ((), np.int8, np.int64),
    "floor": ((), np.int16, np.int64),
    "win": ((), np.bool_, np.bool_),
    "run": ((), np.int32, np.int64),
}


def load_shard(path):
    """One shard dir -> dict of arrays in the dtypes obs2.encode2 produces (shards built before the "ch" column
    existed have no ch.npy and come back without it)."""
    return {
        k: np.load(os.path.join(path, k + ".npy")).astype(STORE[k][2], copy=False)
        for k in STORE
        if os.path.exists(os.path.join(path, k + ".npy"))
    }


def load_all(out_dir):
    """All shards of a set (concatenated) + index metadata."""
    with open(os.path.join(out_dir, "index.json")) as f:
        idx = json.load(f)
    parts = [load_shard(os.path.join(out_dir, s)) for s in idx["shards"]]
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}, idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--inputs", required=True, help="comma-separated globs of examples.jsonl.gz"
    )
    ap.add_argument("--out", required=True)
    ap.add_argument("--decisions", default="card_reward,ancient,rest_site")
    ap.add_argument("--exclusions", default="")
    ap.add_argument("--shard_size", type=int, default=32768)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    paths = sorted({p for g in a.inputs.split(",") for p in glob.glob(g)})
    os.makedirs(a.out, exist_ok=True)
    raw_dir = os.path.join(a.out, "_raw.tmp")
    os.makedirs(raw_dir, exist_ok=True)
    raw = {k: open(os.path.join(raw_dir, k), "wb") for k in STORE}
    versions, decisions, runs = {}, {}, {}
    n = 0
    for path in paths:
        for ex, w in load_examples(
            path,
            decisions=tuple(a.decisions.split(",")),
            exclusions=a.exclusions or None,
        ):
            m = ex["meta"]
            o = encode2(ex["state"], ex["acts"], m["ascension"])
            row = dict(
                o,
                label=ex["label"],
                weight=w,
                version=versions.setdefault(m["version"], len(versions)),
                decision=decisions.setdefault(m["decision"], len(decisions)),
                ascension=m["ascension"],
                act=m["act"],
                floor=m["floor"],
                win=m["win"],
                run=runs.setdefault(m["run_id"], len(runs)),
            )
            for k, (shape, dt, _) in STORE.items():
                raw[k].write(np.asarray(row[k], dtype=dt).reshape(shape).tobytes())
            n += 1
    for f in raw.values():
        f.close()
    perm = np.random.default_rng(a.seed).permutation(n)
    mm = (
        {
            k: np.memmap(
                os.path.join(raw_dir, k), dtype=dt, mode="r", shape=(n,) + shape
            )
            for k, (shape, dt, _) in STORE.items()
        }
        if n
        else {}
    )
    shards = []
    for si, s in enumerate(range(0, n, a.shard_size)):
        sel = perm[s : s + a.shard_size]
        order = np.argsort(sel)
        inv = np.empty_like(order)
        inv[order] = np.arange(len(order))
        name = "shard_%03d" % si
        os.makedirs(os.path.join(a.out, name), exist_ok=True)
        for k in STORE:
            np.save(
                os.path.join(a.out, name, k + ".npy"),
                np.asarray(mm[k][sel[order]])[inv],
            )
        shards.append(name)
    del mm
    shutil.rmtree(raw_dir)
    idx = {
        "n": n,
        "shards": shards,
        "inputs": paths,
        "decisions_filter": a.decisions,
        "exclusions": a.exclusions,
        "seed": a.seed,
        "versions": sorted(versions, key=versions.get),
        "decisions": sorted(decisions, key=decisions.get),
        "runs": sorted(runs, key=runs.get),
        "obs_keys": OBS_KEYS2,
        "dtypes_stored": {k: np.dtype(v[1]).name for k, v in STORE.items()},
        "note": "tf stored as float16 (values clipped to [-5, 5] by encode2); load_shard() restores dtypes",
    }
    with open(os.path.join(a.out, "index.json"), "w") as f:
        json.dump(idx, f)
    print(
        json.dumps({k: idx[k] for k in ("n", "shards", "versions", "decisions")}),
        flush=True,
    )


if __name__ == "__main__":
    main()
