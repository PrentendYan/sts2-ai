# -*- coding: utf-8 -*-
"""Train the after-state scorer on encode.py arrays (GPU if available).

Losses per batch of decision rows:
  win   BCE(V(after-state of each chosen candidate), run won) + BCE(V(base state), run won) when the base is
        a real state (not for relic_rand, whose base = state without the relic). Shop: each bought item is
        valued as its own after-state (gold - estimated price), an approximation of the whole visit.
  imit  rows of winning runs with a complete candidate list (card_reward, relic, remove: softmax CE over
        candidates; shop: per-item BCE bought / not). Events have no imitation loss (only the chosen
        option is recorded).

python -m sts2ai.scorer.train --enc enc/ --out model/ [--epochs 4]
"""

import argparse
import json
import os
import time

import numpy as np
import torch
import torch.nn.functional as F

from sts2ai.scorer.model import Scorer

KIND = {
    "card_reward": 0,
    "shop": 1,
    "relic": 2,
    "relic_rand": 3,
    "remove": 4,
    "event": 5,
}


class Data:
    """All arrays on one device; gathers CSR segments for a set of row indices."""

    def __init__(self, path, device):
        z = np.load(path)
        self.n = len(z["win"])
        self.dev = device

        def t(a, dt=torch.long):
            return torch.from_numpy(np.ascontiguousarray(a)).to(device=device, dtype=dt)

        self.row = {
            k: t(z[k])
            for k in (
                "char",
                "asc",
                "act",
                "boss",
                "kind",
                "win",
                "base_real",
                "split",
                "src",
                "ver",
                "flags",
                "run",
            )
        }
        for k in ("af", "f", "hp", "mhp", "g"):
            self.row[k] = t(z[k], torch.float32)
        for k in ("source", "vgroup"):  # absent in older encodings -> human / v0.109
            self.row[k] = t(z[k]) if k in z.files else torch.zeros_like(self.row["win"])
        # act boss is NOT used: the records only name it when the boss room was reached, so its presence
        # leaks the outcome (found in v0 evaluation: V = 0 for every row without a boss)
        self.row["boss"].zero_()
        self.seq = {k: (t(z[k]), t(z["off_" + k])) for k in ("deck", "rel", "pot")}
        self.cand = {
            "ctype": t(z["ctype"]),
            "ctok": t(z["ctok"]),
            "chosen": t(z["cchosen"], torch.bool),
            "price": t(z["cprice"], torch.float32),
            "pe": t(z["cpe"]) if "cpe" in z.files else torch.zeros_like(t(z["ctype"])),
        }
        self.cand_off = t(z["off_cand"])
        if os.environ.get("SCORER_NO_POTIONS") == "1":  # sensitivity check: reconstructed potions are unreliable
            self.seq["pot"] = (self.seq["pot"][0][:0], torch.zeros_like(self.seq["pot"][1]))
            self.cand["ctok"] = torch.where(self.cand["ctype"] == 3, 0, self.cand["ctok"])

    def gather(self, flat, off, rows):
        a, b = off[rows], off[rows + 1]
        ln = b - a
        tot = int(ln.sum())
        seg = torch.repeat_interleave(torch.arange(len(rows), device=self.dev), ln)
        start = torch.cumsum(ln, 0) - ln
        idx = (
            torch.repeat_interleave(a, ln)
            + torch.arange(tot, device=self.dev)
            - start[seg]
        )
        return flat[idx], start, seg, ln

    def base(self, model, rows):
        """Per-row base-state tensors (embedding sums)."""
        S = {k: self.row[k][rows] for k in ("char", "asc", "act", "boss", "af", "f", "hp", "mhp", "g", "vgroup",
                                            "source")}
        parts = [self.gather(*self.seq[k], rows) for k in ("deck", "rel", "pot")]
        S["deck_sum"], S["rel_sum"], S["pot_sum"] = model.bags(
            parts[0][0], parts[0][1], parts[1][0], parts[1][1], parts[2][0], parts[2][1]
        )
        S["deck_n"], S["rel_n"], S["pot_n"] = (p[3].float() for p in parts)
        return S

    def cands(self, rows):
        _, _, seg, ln = self.gather(self.cand["ctype"], self.cand_off, rows)
        a = self.cand_off[rows]
        start = torch.cumsum(ln, 0) - ln
        idx = (
            torch.repeat_interleave(a, ln)
            + torch.arange(int(ln.sum()), device=self.dev)
            - start[seg]
        )
        return {k: v[idx] for k, v in self.cand.items()}, seg, idx

    def score(self, model, rows):
        """Logits for every candidate of `rows` and for the base state: (cands, seg, cand_idx, lc, lb)."""
        S = self.base(model, rows)
        C, seg, idx = self.cands(rows)
        SC = {k: v[seg] for k, v in S.items()}
        lc = model(SC, C["ctype"], C["ctok"], C["price"], C["pe"])
        z = torch.zeros(len(rows), dtype=torch.long, device=self.dev)
        lb = model(S, z, z, torch.zeros(len(rows), device=self.dev))
        return C, seg, idx, lc, lb


def seg_logsoftmax(x, seg, n):
    mx = torch.full((n,), -1e9, device=x.device).scatter_reduce(
        0, seg, x, "amax", include_self=True
    )
    ex = torch.exp(x - mx[seg])
    den = torch.zeros(n, device=x.device).index_add_(0, seg, ex)
    return x - mx[seg] - torch.log(den[seg])


def losses(D, model, rows):
    C, seg, _, lc, lb = D.score(model, rows)
    n = len(rows)
    win = D.row["win"][rows].float()
    kind = D.row["kind"][rows]
    ch = C["chosen"]
    lw = F.binary_cross_entropy_with_logits(lc[ch, 0], win[seg][ch], reduction="sum")
    br = D.row["base_real"][rows].bool()
    lw = lw + F.binary_cross_entropy_with_logits(lb[br, 0], win[br], reduction="sum")
    nw = int(ch.sum()) + int(br.sum())
    wr = ((win > 0) & (D.row["source"][rows] == 0))[seg]  # imitation = human winners only
    k = kind[seg]
    sm = wr & ((k == 0) | (k == 2) | (k == 4))
    ls = seg_logsoftmax(lc[:, 1].masked_fill(~sm, -1e9), seg, n)
    chs = (ch & sm).float()
    nch = torch.zeros(n, device=D.dev).index_add_(0, seg, chs)
    li = -(ls * chs / nch.clamp(min=1)[seg]).sum()
    ni = int((nch > 0).sum())
    shop = wr & (k == 1)
    li = (
        li
        + F.binary_cross_entropy_with_logits(
            lc[shop, 1], ch[shop].float(), reduction="sum"
        )
        / 8.0
    )
    ni += int(shop.sum()) // 8
    return lw / max(nw, 1), li / max(ni, 1)


def load_model(path, device):
    ck = torch.load(path, map_location=device, weights_only=False)  # own checkpoint (val dict has numpy floats)
    m = Scorer(ck["n_vocab"], d=ck.get("d", 64), h=ck.get("h", 256)).to(device)
    m.load_state_dict(ck["model"])
    m.train(False)
    return m


def validate(D, model, va, a, ep, step, t0, best, n_vocab, log):
    model.train(False)
    vl, nb = np.zeros(2), 0
    with torch.no_grad():
        for i in range(0, len(va), 8192):
            lw, li = losses(D, model, va[i:i + 8192])
            vl += [lw.item(), li.item()]
            nb += 1
    rec = {"ep": ep, "step": step, "val_lw": float(vl[0] / nb), "val_li": float(vl[1] / nb),
           "min": round((time.time() - t0) / 60, 1)}
    print(json.dumps(rec), flush=True)
    log.write(json.dumps(rec) + "\n")
    log.flush()
    if rec["val_lw"] < best:
        best = rec["val_lw"]
        torch.save({"model": model.state_dict(), "n_vocab": n_vocab, "d": a.d, "h": a.h, "ep": ep, "val": rec},
                   os.path.join(a.out, "best.pt"))
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--enc", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--bs", type=int, default=2048)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--imit_coef", type=float, default=0.5)
    ap.add_argument("--max_steps", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--drop", type=float, default=0.2)
    ap.add_argument("--wd", type=float, default=0.05)
    ap.add_argument("--d", type=int, default=64)
    ap.add_argument("--h", type=int, default=256)
    ap.add_argument("--eval_every", type=int, default=250)
    ap.add_argument("--init", default="", help="continue from this checkpoint (e.g. human model -> sim data)")
    ap.add_argument("--train_vgroups", default="", help="comma list of version groups to train/validate on "
                                                        "(0 v0.109, 1 v0.110, 2 v0.111, 3 v0.113); default all")
    a = ap.parse_args()
    torch.manual_seed(a.seed)
    torch.set_num_threads(4)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cuda":
        torch.cuda.set_per_process_memory_fraction(6.0 / 24.0)
    os.makedirs(a.out, exist_ok=True)
    vocab = json.load(open(os.path.join(a.enc, "vocab.json")))
    D = Data(os.path.join(a.enc, "data.npz"), dev)
    split = D.row["split"]
    keep = torch.ones_like(split, dtype=torch.bool)
    if a.train_vgroups:
        keep = torch.zeros_like(keep)
        for g in a.train_vgroups.split(","):
            keep |= D.row["vgroup"] == int(g)
    tr = torch.nonzero((split == 0) & keep).squeeze(1)
    va = torch.nonzero((split == 1) & keep).squeeze(1)
    model = Scorer(len(vocab), d=a.d, h=a.h, drop=a.drop).to(dev)
    if a.init:
        model.load_state_dict(torch.load(a.init, map_location=dev, weights_only=False)["model"])
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd)
    va = va[torch.randperm(len(va), device=dev)[:150000]]  # fixed validation subset
    steps_ep = max(1, len(tr) // a.bs)
    total = a.max_steps or a.epochs * steps_ep
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, a.lr, total_steps=total, pct_start=0.05
    )
    log = open(os.path.join(a.out, "train_log.jsonl"), "a")
    t0, step, best = time.time(), 0, 1e9
    for ep in range(a.epochs):
        perm = tr[torch.randperm(len(tr), device=dev)]
        model.train(True)
        acc = np.zeros(2)
        for i in range(steps_ep):
            rows = perm[i * a.bs : (i + 1) * a.bs]
            lw, li = losses(D, model, rows)
            loss = lw + a.imit_coef * li
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            step += 1
            acc += [lw.item(), li.item()]
            if step % 500 == 0:
                print(json.dumps({"ep": ep, "step": step, "lw": acc[0] / 500, "li": acc[1] / 500,
                                  "min": round((time.time() - t0) / 60, 1)}), flush=True)
                acc[:] = 0
            if step % a.eval_every == 0 or step == total:
                best = validate(D, model, va, a, ep, step, t0, best, len(vocab), log)
                model.train(True)
            if step >= total:
                break
        if step >= total:
            break


if __name__ == "__main__":
    main()
