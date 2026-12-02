# -*- coding: utf-8 -*-
"""Greedy pure-policy run of a checkpoint on the fixed eval seeds (no teacher, no search)."""

import argparse
import json
import multiprocessing as mp

import torch

from sts2ai.model import Net, load_compat
from sts2ai.ppo import summarize, worker_main


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ckpt", required=True)
    ap.add_argument("--procs", type=int, default=24)
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--act_cap", type=int, default=2)
    ap.add_argument("--reuse", type=int, default=200)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    ck = torch.load(a.ckpt, map_location="cpu")
    net = Net()
    load_compat(net, ck["net"])
    sd = {k: v.numpy() for k, v in net.state_dict().items()}
    seeds = ["eval_%05d" % i for i in range(a.n)]
    ctx = mp.get_context("fork")
    conns = []
    for w in range(a.procs):
        pc, cc = ctx.Pipe()
        ctx.Process(
            target=worker_main, args=(w, cc, a.act_cap, a.reuse), daemon=True
        ).start()
        conns.append(pc)
    for w, c in enumerate(conns):
        c.send(("evaluate", sd, seeds[w :: a.procs]))
    res = []
    for c in conns:
        st, val = c.recv()
        if st == "ok":
            res.extend(val)
        else:
            print("WORKER_ERR", val, flush=True)
    for c in conns:
        c.send(("stop",))
    s = summarize(res)
    s["ckpt"] = a.ckpt
    s["act_cap"] = a.act_cap
    print("EVAL", json.dumps(s), flush=True)
    if a.out:
        with open(a.out, "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
