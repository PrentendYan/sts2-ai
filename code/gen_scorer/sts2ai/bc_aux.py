# -*- coding: utf-8 -*-
"""Auxiliary imitation data for ppo_fast2 (--bc_shards): human deck-building decisions (bc_shards layout).

Learner-side only: rows are held on the CPU in their stored compact dtypes and moved to the GPU per batch.
A 5% (by default) share of RUNS is held out for validation. Training rows are sampled without replacement
within an epoch over the training split. Character is Ironclad; the ascension feature is already in gl.
Nothing here touches inference, evaluation or the engine.
"""

import json
import os

import numpy as np
import torch
import torch.nn.functional as Fn

from sts2ai.bc_shards import STORE
import sts2ai.obs2 as O2
from sts2ai.obs2 import CHARS, G2, OBS_KEYS2, RULES_SPEC

IRONCLAD = CHARS.index("ironclad") + 1
# stored shard fields: the plain obs2 layout (shards predate obs_rules)
POLICY_KEYS = [k for k in OBS_KEYS2 if k != "ch" and k not in RULES_SPEC]


class BCData:
    def __init__(self, path, dev, holdout=0.05, seed=0, drop=()):
        with open(os.path.join(path, "index.json")) as f:
            self.index = json.load(f)
        keys = POLICY_KEYS + ["label", "weight", "decision", "run", "ascension"]
        parts = [
            {k: np.load(os.path.join(path, s, k + ".npy")) for k in keys}
            for s in self.index["shards"]
        ]
        self.d = {k: np.concatenate([p[k] for p in parts]) for k in keys}
        self.n = len(self.d["label"])
        self.lens = (self.d["tg"].astype(np.int64) < G2).sum(1)
        self.decisions = self.index["decisions"]
        rng = np.random.default_rng(seed)
        runs = np.unique(self.d["run"])
        held = set(
            rng.choice(
                runs, max(1, int(round(holdout * len(runs)))), replace=False
            ).tolist()
        )
        is_val = np.array([r in held for r in self.d["run"].tolist()])
        self.val = np.flatnonzero(is_val)
        # --bc_drop: decision kinds left out of the training split (validation still reports them)
        bad = [n for n in drop if n not in self.decisions]
        if bad:
            raise ValueError("--bc_drop: unknown decision %s, have %s" % (bad, self.decisions))
        dropped = np.isin(self.d["decision"], [self.decisions.index(n) for n in drop])
        self.train = np.flatnonzero(~is_val & ~dropped)
        self.rng = np.random.default_rng(seed + 1)
        self.perm, self.pos, self.epochs = self.rng.permutation(self.train), 0, 0
        self.dev = dev

    def info(self):
        return {
            "rows": self.n,
            "train_rows": len(self.train),
            "val_rows": len(self.val),
            "val_runs": len(np.unique(self.d["run"][self.val])),
            "decisions": self.decisions,
        }

    def next_idx(self, k):
        """k training rows, without replacement within an epoch over the training split."""
        out = []
        while k > 0:
            take = self.perm[self.pos : self.pos + k]
            out.append(take)
            self.pos += len(take)
            k -= len(take)
            if self.pos >= len(self.perm):
                self.perm, self.pos, self.epochs = (
                    self.rng.permutation(self.train),
                    0,
                    self.epochs + 1,
                )
        return np.concatenate(out)

    def batch(self, idx):
        """GPU tensors in model2 dtypes (+ ch = Ironclad), labels, weights, decision ids, Lb (host value)."""
        idx = np.sort(idx)
        x = [
            torch.from_numpy(
                np.ascontiguousarray(self.d[k][idx]).astype(STORE[k][2], copy=False)
            ).to(self.dev)
            for k in POLICY_KEYS
        ]
        x.append(torch.full((len(idx),), IRONCLAD, dtype=torch.long, device=self.dev))
        if O2.RULES:  # obs_rules inputs are zero outside combat_play, and these rows are deck decisions: exact zeros
            x += [torch.zeros((len(idx),) + s, dtype=torch.float32, device=self.dev) for s, _ in RULES_SPEC.values()]
        lab = torch.from_numpy(self.d["label"][idx].astype(np.int64)).to(self.dev)
        w = torch.from_numpy(self.d["weight"][idx].astype(np.float32)).to(self.dev)
        dec = self.d["decision"][idx].astype(np.int64)
        return x, lab, w, dec, max(int(self.lens[idx].max()), 1)


def bc_loss(logits, lab, w):
    """Weighted cross-entropy over the legal actions (illegal logits are already -1e9) and top-1 hits."""
    ce = Fn.cross_entropy(logits.float(), lab, reduction="none")
    loss = (ce * w).sum() / w.sum().clamp(min=1e-8)
    return loss, (logits.argmax(1) == lab).float()


@torch.no_grad()
def bc_validate(net, bc, split="val", bs=1024, amp=None):
    """Top-1 agreement and weighted CE of the policy on a split, overall and per decision type."""
    idx_all = bc.val if split == "val" else bc.train
    was = net.training
    net.train(
        True
    )  # trimmed forward (same outputs as the full-length forward; model2 has no dropout)
    hits, ces, ws, decs = [], [], [], []
    for i in range(0, len(idx_all), bs):
        x, lab, w, dec, Lb = bc.batch(idx_all[i : i + bs])
        if amp is not None:
            with amp():
                logits, _ = net(*x, Lb=Lb)
        else:
            logits, _ = net(*x, Lb=Lb)
        logits = logits.float()
        hits.append((logits.argmax(1) == lab).cpu().numpy())
        ces.append(Fn.cross_entropy(logits, lab, reduction="none").cpu().numpy())
        ws.append(w.cpu().numpy())
        decs.append(dec)
    net.train(was)
    h, c, w, d = map(np.concatenate, (hits, ces, ws, decs))
    out = {
        "split": split,
        "n": int(len(h)),
        "top1": round(float(h.mean()), 4),
        "loss": round(float((c * w).sum() / max(w.sum(), 1e-8)), 4),
    }
    for k, name in enumerate(bc.decisions):
        m = d == k
        if m.any():
            out[name] = {
                "n": int(m.sum()),
                "top1": round(float(h[m].mean()), 4),
                "loss": round(float((c[m] * w[m]).sum() / max(w[m].sum(), 1e-8)), 4),
            }
    return out


def add_args(ap):
    ap.add_argument("--bc_shards", default="", help="dir of human deck-decision shards (bc_shards): auxiliary BC loss")
    ap.add_argument("--bc_coef", type=float, default=0.5)
    ap.add_argument("--bc_floor", type=float, default=0.05)
    ap.add_argument("--bc_steps", type=float, default=20e6, help="coef decays linearly to --bc_floor over these env steps")
    ap.add_argument("--bc_drop", default="", help="comma list of decision kinds excluded from the imitation loss")
    ap.add_argument("--bc_batch", type=int, default=512, help="human examples per PPO minibatch")
    ap.add_argument("--bc_holdout", type=float, default=0.05, help="share of runs held out for validation")
    ap.add_argument("--bc_eval_every", type=int, default=10, help="iterations between held-out validations")


class BCRun:
    """The BC term inside ppo_fast2's update: one human batch per PPO minibatch, same optimizer step.
    Policy logits only (the value output of these rows is unused, so no value-head gradient).
    Schedule: coef = floor + (coef0 - floor) * max(0, 1 - (steps - start) / bc_steps); start = env step at
    which BC first ran in this run, kept in the checkpoint ("bc_start") so a resume continues the schedule."""

    def __init__(self, a, ck, total, dev, log, net, it0, amp):
        self.a, self.log, self.amp = a, log, amp
        self.data = BCData(a.bc_shards, dev, a.bc_holdout, drop=[n for n in a.bc_drop.split(",") if n])
        fresh = ck is None or ck.get("bc_start") is None
        self.start = total if fresh else ck["bc_start"]
        self.coef, self.pend = a.bc_coef, []
        log.write(json.dumps({"kind": "bc_info", "iter": it0, "steps": total, "bc_start": self.start, **self.data.info()}) + "\n")
        if fresh:  # agreement of the starting checkpoint with the humans, before any BC update
            log.write(json.dumps({"kind": "bc_eval", "tag": "baseline", "iter": it0, "steps": total,
                                  **bc_validate(net, self.data, "val", amp=amp)}) + "\n")
        log.flush()

    def at(self, total):
        a = self.a
        self.coef = a.bc_floor + (a.bc_coef - a.bc_floor) * max(0.0, 1.0 - (total - self.start) / a.bc_steps)
        return self

    def minibatch(self, net):
        """Forward/backward of one human batch; call once per PPO minibatch before the optimizer step."""
        x, lab, w, dec, Lb = self.data.batch(self.data.next_idx(self.a.bc_batch))
        with self.amp():
            logits, _ = net(*x, Lb=Lb)
        loss, hits = bc_loss(logits, lab, w)
        (self.coef * loss).backward()
        self.pend.append(torch.stack([loss.detach(), hits.mean()]))

    def drop_last(self):
        """The minibatch's gradient was discarded (approx-KL stop): its BC stats do not count either."""
        if self.pend:
            self.pend.pop()

    def row(self, it, net):
        vals = torch.stack(self.pend).mean(0).tolist() if self.pend else [float("nan")] * 2
        out = {"bc": {"coef": round(self.coef, 4), "loss": round(vals[0], 4), "top1": round(vals[1], 4),
                      "batches": len(self.pend), "data_epochs": self.data.epochs}}
        self.pend = []
        if it % self.a.bc_eval_every == 0:
            self.log.write(json.dumps({"kind": "bc_eval", "tag": "val", "iter": it,
                                       **bc_validate(net, self.data, "val", amp=self.amp)}) + "\n")
        return out

    def ckpt(self):
        return {"bc_start": self.start}
