# -*- coding: utf-8 -*-
"""Auxiliary imitation data for ppo_fast2 (--bc_shards): human deck-building decisions (bc_shards layout).

Learner-side only: rows are held on the CPU in their stored compact dtypes and moved to the GPU per batch.
A 5% (by default) share of RUNS is held out for validation. Training rows are sampled without replacement
within an epoch over the training split. The ascension feature is already in gl.
Nothing here touches inference, evaluation or the engine.

Several shard sets (comma-separated --bc_shards) can be combined, e.g. one per character. The character of a
row is the shard's "ch" column (obs2 character id); sets built before that column existed are Ironclad.
Only the rows that are used are loaded (held-out rows of every kind + training rows not dropped), read from
memory-mapped shard files. With one character the sampling is exactly the original single-set sampler.
With several characters --bc_balance char (default) gives every character the same share of each human batch;
--bc_balance rows samples proportionally to the rows each character has.
"""

import json
import os

import numpy as np
import torch
import torch.nn.functional as Fn

from sts2ai.bc_shards import STORE
import sts2ai.obs2 as O2
from sts2ai.obs2 import CHARS, G2, N_CHAR, OBS_KEYS2, RULES_SPEC

IRONCLAD = CHARS.index("ironclad") + 1
POLICY_KEYS = [k for k in OBS_KEYS2 if k != "ch" and k not in RULES_SPEC]


def char_of(name):
    n = name.strip().lower()
    if n not in CHARS:
        raise ValueError("unknown character %r, have %s" % (name, CHARS))
    return CHARS.index(n) + 1


def char_name(cid):
    return CHARS[cid - 1] if 1 <= cid <= len(CHARS) else "unknown"


def parse_char_coef(s):
    """'silent=1,defect=0.5' -> {char id: coef}."""
    out = {}
    for item in [x for x in (s or "").split(",") if x]:
        k, v = item.split("=")
        out[char_of(k)] = float(v)
    return out


def parse_drop(s):
    """'card_reward,silent:event' (or a list of such items) -> [(None, 'card_reward'), (silent id, 'event')]."""
    items = [x for x in s.split(",") if x] if isinstance(s, str) else list(s)
    out = []
    for item in items:
        if ":" in item:
            c, k = item.split(":", 1)
            out.append((char_of(c), k))
        else:
            out.append((None, item))
    return out


class _Sampler:
    """Rows of one pool, without replacement within an epoch (the original BCData sampler)."""

    def __init__(self, rows, rng):
        self.rows, self.rng = rows, rng
        self.perm, self.pos, self.epochs = self.rng.permutation(self.rows), 0, 0

    def take(self, k):
        out = []
        while k > 0:
            take = self.perm[self.pos : self.pos + k]
            out.append(take)
            self.pos += len(take)
            k -= len(take)
            if self.pos >= len(self.perm):
                self.perm, self.pos, self.epochs = (
                    self.rng.permutation(self.rows),
                    0,
                    self.epochs + 1,
                )
        return np.concatenate(out)


class BCData:
    """Row indices handed out (train / val / next_idx) are positions in the concatenation of all sets ("full"
    coordinates, as in the single-set version); batch() maps them to the loaded subset."""

    def __init__(
        self,
        path,
        dev,
        holdout=0.05,
        seed=0,
        drop=(),
        chars="",
        char_coef="",
        balance="char",
    ):
        paths = [p for p in path.split(",") if p]
        meta = {"decision": [], "run": [], "ch": []}
        self.decisions, self.sets, shard_dirs, n_set = [], [], [], []
        run_off = 0
        for p in paths:
            with open(os.path.join(p, "index.json")) as f:
                idx = json.load(f)
            for d in idx["decisions"]:
                if d not in self.decisions:
                    self.decisions.append(d)
            remap = np.array(
                [self.decisions.index(d) for d in idx["decisions"]], dtype=np.int64
            )
            n0 = sum(n_set)
            for s in idx["shards"]:
                sd = os.path.join(p, s)
                dec = np.load(os.path.join(sd, "decision.npy")).astype(np.int64)
                meta["decision"].append(remap[dec])
                meta["run"].append(
                    np.load(os.path.join(sd, "run.npy")).astype(np.int64) + run_off
                )
                chp = os.path.join(sd, "ch.npy")
                meta["ch"].append(
                    np.load(chp).astype(np.int64)
                    if os.path.exists(chp)
                    else np.full(len(dec), IRONCLAD, np.int64)
                )
                shard_dirs.append(sd)
                n_set.append(len(dec))
            run_off += len(idx["runs"])
            self.sets.append({"path": p, "rows": sum(n_set) - n0})
        d = {k: np.concatenate(v) for k, v in meta.items()}
        self.n = len(d["decision"])
        rng = np.random.default_rng(seed)
        runs = np.unique(d["run"])
        held = set(
            rng.choice(
                runs, max(1, int(round(holdout * len(runs)))), replace=False
            ).tolist()
        )
        is_val = np.array([r in held for r in d["run"].tolist()])
        drop = parse_drop(drop)
        bad = [k for _, k in drop if k not in self.decisions]
        if bad:
            raise ValueError(
                "--bc_drop: unknown decision %s, have %s" % (bad, self.decisions)
            )
        dropped = np.zeros(self.n, dtype=bool)
        for c, k in drop:
            m = d["decision"] == self.decisions.index(k)
            dropped |= m if c is None else m & (d["ch"] == c)
        use_ch = np.ones(self.n, dtype=bool)
        if chars:
            use_ch = np.isin(d["ch"], [char_of(c) for c in chars.split(",") if c])
        self.val = np.flatnonzero(is_val & use_ch)
        self.train = np.flatnonzero(~is_val & ~dropped & use_ch)
        keep = np.zeros(self.n, dtype=bool)
        keep[self.val] = True
        keep[self.train] = True
        self.full2c = (
            np.cumsum(keep) - 1
        )  # full row -> position in the loaded arrays (valid where keep)
        self.d = {k: d[k][keep] for k in ("decision", "run", "ch")}
        keys = POLICY_KEYS + ["label", "weight", "ascension"]
        parts = {k: [] for k in keys}
        off = 0
        for sd, ns in zip(shard_dirs, n_set):
            sel = np.flatnonzero(keep[off : off + ns])
            off += ns
            for k in keys:
                parts[k].append(
                    np.asarray(
                        np.load(os.path.join(sd, k + ".npy"), mmap_mode="r")[sel]
                    )
                )
        self.d.update({k: np.concatenate(v) for k, v in parts.items()})
        self.lens = (self.d["tg"].astype(np.int64) < G2).sum(1)
        self.ch_full = d["ch"]
        self.chars = sorted(
            set(d["ch"][self.train].tolist()) | set(d["ch"][self.val].tolist())
        )
        cc = parse_char_coef(char_coef)
        self.coef_tab = np.ones(N_CHAR + 1, dtype=np.float32)
        for c, v in cc.items():
            self.coef_tab[c] = v
        self.scaled = bool(cc)
        rng1 = np.random.default_rng(seed + 1)
        train_ch = sorted(set(d["ch"][self.train].tolist()))
        if balance == "char" and len(train_ch) > 1:
            self.samplers = {
                c: _Sampler(self.train[d["ch"][self.train] == c], rng1)
                for c in train_ch
            }
        else:
            self.samplers = {0: _Sampler(self.train, rng1)}
        self.rot = 0
        self.dev = dev

    @property
    def epochs(self):
        return min(s.epochs for s in self.samplers.values())

    def info(self):
        out = {
            "rows": self.n,
            "train_rows": len(self.train),
            "val_rows": len(self.val),
            "val_runs": len(np.unique(self.d["run"][self.full2c[self.val]])),
            "decisions": self.decisions,
        }
        if len(self.sets) > 1 or len(self.chars) > 1:
            out["sets"] = self.sets
            out["loaded_rows"] = len(self.d["label"])
            out["balance"] = "char" if len(self.samplers) > 1 else "rows"
            out["per_char"] = {
                char_name(c): {
                    "train_rows": int((self.ch_full[self.train] == c).sum()),
                    "val_rows": int((self.ch_full[self.val] == c).sum()),
                    "coef": float(self.coef_tab[c]),
                }
                for c in self.chars
            }
        return out

    def next_idx(self, k):
        """k training rows; one pool: without replacement within an epoch over the training split;
        several characters (balance char): k split evenly over them (the remainder rotates), each its own epochs."""
        if len(self.samplers) == 1:
            return next(iter(self.samplers.values())).take(k)
        cs = list(self.samplers)
        base, rem = divmod(k, len(cs))
        out = []
        for j, c in enumerate(cs):
            kc = base + (1 if (j - self.rot) % len(cs) < rem else 0)
            if kc:
                out.append(self.samplers[c].take(kc))
        self.rot = (self.rot + rem) % len(cs)
        return np.concatenate(out)

    def batch(self, idx):
        """GPU tensors in model2 dtypes (+ ch), labels, weights, decision ids, Lb (host value), character ids,
        per-row character coefficients (None unless --bc_char_coef is set)."""
        idx = self.full2c[np.sort(idx)]
        x = [
            torch.from_numpy(
                np.ascontiguousarray(self.d[k][idx]).astype(STORE[k][2], copy=False)
            ).to(self.dev)
            for k in POLICY_KEYS
        ]
        ch = self.d["ch"][idx]
        x.append(torch.from_numpy(ch.astype(np.int64)).to(self.dev))
        if O2.RULES:  # obs_rules inputs are zero outside combat_play, and these rows are deck decisions: exact zeros
            x += [
                torch.zeros((len(idx),) + s, dtype=torch.float32, device=self.dev)
                for s, _ in RULES_SPEC.values()
            ]
        lab = torch.from_numpy(self.d["label"][idx].astype(np.int64)).to(self.dev)
        w = torch.from_numpy(self.d["weight"][idx].astype(np.float32)).to(self.dev)
        cw = torch.from_numpy(self.coef_tab[ch]).to(self.dev) if self.scaled else None
        dec = self.d["decision"][idx].astype(np.int64)
        return x, lab, w, dec, max(int(self.lens[idx].max()), 1), ch, cw


def bc_loss(logits, lab, w, cw=None):
    """Weighted cross-entropy over the legal actions (illegal logits are already -1e9), top-1 hits, per-row CE.
    cw: per-row character coefficient (multiplies each row's term; the normaliser stays sum(w))."""
    ce = Fn.cross_entropy(logits.float(), lab, reduction="none")
    num = ce * w if cw is None else ce * w * cw
    loss = num.sum() / w.sum().clamp(min=1e-8)
    return loss, (logits.argmax(1) == lab).float(), ce


def _summ(h, c, w):
    return {
        "n": int(len(h)),
        "top1": round(float(h.mean()), 4),
        "loss": round(float((c * w).sum() / max(w.sum(), 1e-8)), 4),
    }


@torch.no_grad()
def bc_validate(net, bc, split="val", bs=1024, amp=None):
    """Top-1 agreement and weighted CE of the policy on a split, overall and per decision type
    (and per character x decision type when there are several characters)."""
    idx_all = bc.val if split == "val" else bc.train
    was = net.training
    net.train(
        True
    )  # trimmed forward (same outputs as the full-length forward; model2 has no dropout)
    hits, ces, ws, decs, chs = [], [], [], [], []
    for i in range(0, len(idx_all), bs):
        x, lab, w, dec, Lb, ch, _ = bc.batch(idx_all[i : i + bs])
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
        chs.append(ch)
    net.train(was)
    h, c, w, d, chv = map(np.concatenate, (hits, ces, ws, decs, chs))
    out = {"split": split, **_summ(h, c, w)}
    for k, name in enumerate(bc.decisions):
        m = d == k
        if m.any():
            out[name] = _summ(h[m], c[m], w[m])
    if len(bc.chars) > 1:
        for cid in bc.chars:
            mc = chv == cid
            if not mc.any():
                continue
            e = _summ(h[mc], c[mc], w[mc])
            for k, name in enumerate(bc.decisions):
                m = mc & (d == k)
                if m.any():
                    e[name] = _summ(h[m], c[m], w[m])
            out[char_name(cid)] = e
    return out


def add_args(ap):
    ap.add_argument(
        "--bc_shards",
        default="",
        help="dir(s) of human deck-decision shards (bc_shards), comma-separated: auxiliary BC loss",
    )
    ap.add_argument("--bc_coef", type=float, default=0.5)
    ap.add_argument("--bc_floor", type=float, default=0.05)
    ap.add_argument(
        "--bc_steps",
        type=float,
        default=20e6,
        help="coef decays linearly to --bc_floor over these env steps",
    )
    ap.add_argument(
        "--bc_warm",
        type=float,
        default=0.0,
        help="env steps over which the coef ramps up linearly from 0 at the start of BC (0 = no ramp)",
    )
    ap.add_argument(
        "--bc_drop",
        default="",
        help="comma list of decision kinds excluded from the imitation loss; 'char:kind' drops one character's",
    )
    ap.add_argument(
        "--bc_chars",
        default="",
        help="comma list of characters to use from the shards (default all)",
    )
    ap.add_argument(
        "--bc_char_coef",
        default="",
        help="per-character coefficient multiplier, e.g. silent=1,defect=0.5",
    )
    ap.add_argument(
        "--bc_balance",
        default="char",
        choices=["char", "rows"],
        help="several characters: equal share of each human batch per character, or proportional to rows",
    )
    ap.add_argument(
        "--bc_batch", type=int, default=512, help="human examples per PPO minibatch"
    )
    ap.add_argument(
        "--bc_holdout",
        type=float,
        default=0.05,
        help="share of runs held out for validation",
    )
    ap.add_argument(
        "--bc_eval_every",
        type=int,
        default=10,
        help="iterations between held-out validations",
    )


class BCRun:
    """The BC term inside ppo_fast2's update: one human batch per PPO minibatch, same optimizer step.
    Policy logits only (the value output of these rows is unused, so no value-head gradient).
    Schedule: coef = (floor + (coef0 - floor) * max(0, 1 - (steps - start) / bc_steps)) * ramp, ramp =
    min(1, (steps - start) / bc_warm) (1 without --bc_warm); start = env step at which BC first ran in this run,
    kept in the checkpoint ("bc_start") so a resume continues the schedule."""

    def __init__(self, a, ck, total, dev, log, net, it0, amp):
        self.a, self.log, self.amp = a, log, amp
        self.data = BCData(
            a.bc_shards,
            dev,
            a.bc_holdout,
            drop=a.bc_drop,
            chars=getattr(a, "bc_chars", ""),
            char_coef=getattr(a, "bc_char_coef", ""),
            balance=getattr(a, "bc_balance", "char"),
        )
        self.multi = len(self.data.chars) > 1
        fresh = ck is None or ck.get("bc_start") is None
        self.start = total if fresh else ck["bc_start"]
        self.coef, self.pend, self.pend_c = a.bc_coef, [], []
        log.write(
            json.dumps(
                {
                    "kind": "bc_info",
                    "iter": it0,
                    "steps": total,
                    "bc_start": self.start,
                    **self.data.info(),
                }
            )
            + "\n"
        )
        if (
            fresh
        ):  # agreement of the starting checkpoint with the humans, before any BC update
            log.write(
                json.dumps(
                    {
                        "kind": "bc_eval",
                        "tag": "baseline",
                        "iter": it0,
                        "steps": total,
                        **bc_validate(net, self.data, "val", amp=amp),
                    }
                )
                + "\n"
            )
        log.flush()

    def at(self, total):
        a = self.a
        self.coef = a.bc_floor + (a.bc_coef - a.bc_floor) * max(
            0.0, 1.0 - (total - self.start) / a.bc_steps
        )
        warm = getattr(a, "bc_warm", 0.0)
        if warm > 0:
            self.coef *= min(1.0, max(0.0, (total - self.start) / warm))
        return self

    def minibatch(self, net):
        """Forward/backward of one human batch; call once per PPO minibatch before the optimizer step."""
        x, lab, w, dec, Lb, ch, cw = self.data.batch(
            self.data.next_idx(self.a.bc_batch)
        )
        with self.amp():
            logits, _ = net(*x, Lb=Lb)
        loss, hits, ce = bc_loss(logits, lab, w, cw)
        (self.coef * loss).backward()
        self.pend.append(torch.stack([loss.detach(), hits.mean()]))
        if self.multi:  # per-character sums [ce * w, w, hits, rows] by character id
            chi = torch.from_numpy(ch.astype(np.int64)).to(ce.device)
            acc = torch.zeros(4, N_CHAR + 1, device=ce.device)
            for r, v in enumerate((ce.detach() * w, w, hits, torch.ones_like(w))):
                acc[r].index_add_(0, chi, v)
            self.pend_c.append(acc)

    def drop_last(self):
        """The minibatch's gradient was discarded (approx-KL stop): its BC stats do not count either."""
        if self.pend:
            self.pend.pop()
        if self.pend_c:
            self.pend_c.pop()

    def row(self, it, net):
        vals = (
            torch.stack(self.pend).mean(0).tolist() if self.pend else [float("nan")] * 2
        )
        out = {
            "bc": {
                "coef": round(self.coef, 4),
                "loss": round(vals[0], 4),
                "top1": round(vals[1], 4),
                "batches": len(self.pend),
                "data_epochs": self.data.epochs,
            }
        }
        if self.multi and self.pend_c:
            s = torch.stack(self.pend_c).sum(0).tolist()
            out["bc"]["per_char"] = {
                char_name(c): {
                    "loss": round(s[0][c] / max(s[1][c], 1e-8), 4),
                    "top1": round(s[2][c] / max(s[3][c], 1.0), 4),
                }
                for c in self.data.chars
                if s[3][c] > 0
            }
        self.pend, self.pend_c = [], []
        if it % self.a.bc_eval_every == 0:
            self.log.write(
                json.dumps(
                    {
                        "kind": "bc_eval",
                        "tag": "val",
                        "iter": it,
                        **bc_validate(net, self.data, "val", amp=self.amp),
                    }
                )
                + "\n"
            )
        return out

    def ckpt(self):
        return {"bc_start": self.start}
