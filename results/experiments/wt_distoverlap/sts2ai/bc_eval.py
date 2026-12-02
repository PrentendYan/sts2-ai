# -*- coding: utf-8 -*-
"""Held-out agreement of a checkpoint's policy with the human deck decisions (bc_aux validation split).

Same split as the trainer's --bc_shards run with the same --bc_holdout (run-grouped, seed 0), so the numbers equal
the trainer's "bc_eval baseline" row. obs_rules is switched on when the checkpoint's net has rule inputs.

    python -m sts2ai.bc_eval --ckpt ck.pt --bc_shards DIR[,DIR...] [--split val] [--out res.json]
"""

import argparse
import json
import os

import numpy as np
import torch

import sts2ai.obs2 as O2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--bc_shards", required=True)
    ap.add_argument("--bc_holdout", type=float, default=0.05)
    ap.add_argument("--split", default="val", choices=["val", "train"])
    ap.add_argument("--bs", type=int, default=1024)
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    ck = torch.load(a.ckpt, map_location="cpu", weights_only=False)
    cfg = ck.get("cfg") or {}
    if cfg.get("rules"):
        O2.enable_rules()  # before bc_aux reads RULES (batch appends zero rule inputs)
    from sts2ai.bc_aux import BCData, bc_validate, char_name
    from sts2ai.model2 import Net2, load2

    net = Net2(**cfg) if cfg else Net2()
    load2(net, ck["net"])
    net = net.to(a.device)
    kinds = set()
    for p in [x for x in a.bc_shards.split(",") if x]:
        with open(os.path.join(p, "index.json")) as f:
            kinds |= set(json.load(f)["decisions"])
    # validation only: every kind "dropped" from training, so only the held-out rows are loaded (same split)
    data = BCData(a.bc_shards, a.device, a.bc_holdout, drop=sorted(kinds) if a.split == "val" else ())
    res = {
        "ckpt": a.ckpt,
        "iter": ck.get("iter"),
        "rules": int(bool(cfg.get("rules"))),
        **data.info(),
        **bc_validate(net, data, a.split, bs=a.bs),
    }
    # chance agreement of a uniform pick among the legal actions, per character x decision kind
    vi = data.full2c[data.val]
    inv = 1.0 / np.maximum(data.d["am"][vi].sum(1), 1)
    res["chance"] = {
        "%s|%s" % (char_name(c), k): round(float(inv[(data.d["ch"][vi] == c) & (data.d["decision"][vi] == j)].mean()), 4)
        for c in data.chars for j, k in enumerate(data.decisions)
        if ((data.d["ch"][vi] == c) & (data.d["decision"][vi] == j)).any()
    }
    s = json.dumps(res)
    if a.out:
        with open(a.out, "w") as f:
            f.write(s + "\n")
    print(s, flush=True)


if __name__ == "__main__":
    main()
