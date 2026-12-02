# -*- coding: utf-8 -*-
"""Behaviour cloning of teacher combat decisions.

Input rows: {"seed", "step", "state" (full combat_play state as the player sees it), "action"}.
The observation is the same visible-information encoding PPO uses; the teacher's hidden knowledge
(RNG) is not an input, only its chosen action is the label.
"""

import argparse
import glob
import json
import multiprocessing as mp
import random
import time
import zlib

import numpy as np
import torch

from sts2ai.actions import legal_actions
from sts2ai.model import Net, load_compat
from sts2ai.obs import OBS_KEYS, encode


def load_part(arg):
    path, max_rows = arg
    rng = random.Random(0)
    obs = {k: [] for k in OBS_KEYS}
    label, val, skipped = [], [], 0
    with open(path) as f:
        for line in f:
            if not line.endswith("\n"):
                break
            try:
                r = json.loads(line)
            except ValueError:
                continue
            st = r["state"]
            if st.get("decision") != "combat_play":
                continue
            acts = legal_actions(st, rng)
            a = r["action"]
            a = (
                {"action": a["action"], "args": a["args"]}
                if a.get("args")
                else {"action": a["action"]}
            )
            if a not in acts:
                skipped += 1
                continue
            o = encode(st, acts)
            for k in OBS_KEYS:
                obs[k].append(o[k])
            label.append(acts.index(a))
            val.append(zlib.crc32(str(r["seed"]).encode()) % 20 == 0)
            if len(label) >= max_rows:
                break
    out = {k: np.stack(v) if v else None for k, v in obs.items()}
    return out, np.array(label, dtype=np.int64), np.array(val, dtype=bool), skipped


def evaluate(net, data, label, idx, dev, mb=4096):
    net.train(False)
    loss, hit, n = 0.0, 0, 0
    with torch.no_grad():
        for i in range(0, len(idx), mb):
            ix = idx[i : i + mb]
            logits, _ = net(*[torch.from_numpy(data[k][ix]).to(dev) for k in OBS_KEYS])
            y = torch.from_numpy(label[ix]).to(dev)
            loss += float(torch.nn.functional.cross_entropy(logits, y, reduction="sum"))
            hit += int((logits.argmax(1) == y).sum())
            n += len(ix)
    return loss / max(n, 1), hit / max(n, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="glob of dump jsonl files")
    ap.add_argument("--init", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--mb", type=int, default=2048)
    ap.add_argument("--lr", type=float, default=3e-4)
    ap.add_argument("--max_rows_per_file", type=int, default=12000)
    ap.add_argument("--procs", type=int, default=12)
    a = ap.parse_args()
    files = sorted(glob.glob(a.data))
    t0 = time.time()
    with mp.get_context("fork").Pool(a.procs) as p:
        parts = p.map(load_part, [(f, a.max_rows_per_file) for f in files])
    parts = [x for x in parts if len(x[1])]
    data = {k: np.concatenate([x[0][k] for x in parts]) for k in OBS_KEYS}
    label = np.concatenate([x[1] for x in parts])
    val = np.concatenate([x[2] for x in parts])
    skipped = sum(x[3] for x in parts)
    tr_idx, va_idx = np.where(~val)[0], np.where(val)[0]
    print(
        "DATA",
        json.dumps(
            {
                "files": len(files),
                "rows": int(len(label)),
                "train": int(len(tr_idx)),
                "val": int(len(va_idx)),
                "skipped_not_legal": int(skipped),
                "load_s": round(time.time() - t0, 1),
            }
        ),
        flush=True,
    )
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    net = Net().to(dev)
    if a.init:
        ck = torch.load(a.init, map_location=dev)
        load_compat(net, ck["net"])
    l0, acc0 = evaluate(net, data, label, va_idx, dev)
    print(
        "EPOCH",
        json.dumps({"epoch": 0, "val_loss": round(l0, 4), "val_top1": round(acc0, 4)}),
        flush=True,
    )
    opt = torch.optim.Adam(net.parameters(), lr=a.lr, eps=1e-5)
    for ep in range(1, a.epochs + 1):
        net.train(True)
        perm = np.random.permutation(tr_idx)
        tl, tn = 0.0, 0
        for i in range(0, len(perm), a.mb):
            ix = np.sort(perm[i : i + a.mb])
            logits, _ = net(*[torch.from_numpy(data[k][ix]).to(dev) for k in OBS_KEYS])
            y = torch.from_numpy(label[ix]).to(dev)
            loss = torch.nn.functional.cross_entropy(logits, y)
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            tl += loss.item() * len(ix)
            tn += len(ix)
        vl, va = evaluate(net, data, label, va_idx, dev)
        print(
            "EPOCH",
            json.dumps(
                {
                    "epoch": ep,
                    "train_loss": round(tl / max(tn, 1), 4),
                    "val_loss": round(vl, 4),
                    "val_top1": round(va, 4),
                }
            ),
            flush=True,
        )
    torch.save(
        {"net": net.state_dict(), "opt": opt.state_dict(), "iter": 0, "steps": 0}, a.out
    )
    print("SAVED", a.out, flush=True)


if __name__ == "__main__":
    main()
