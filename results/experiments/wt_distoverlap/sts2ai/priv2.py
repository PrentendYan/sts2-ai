# -*- coding: utf-8 -*-
"""TRAINING-ONLY privileged critic (asymmetric actor-critic), off by default.

The engine (sts2-cli-v2p, STS2_PRIVILEGED=1) puts hidden information under state["privileged"]:
true draw order and enemies' chosen / follow-up move ids. Only encode_priv reads that key, and its
tensors only enter Critic, a separate module (own embeddings and layers, no parameters shared with
model2.Net2), whose value is used for GAE / the value loss. The policy (Net2 logits) never sees them,
and greedy evaluation does not use the critic at all.
"""

import numpy as np
import torch
import torch.nn as nn

from sts2ai.model2 import Block
from sts2ai.obs import N_BUCKET
from sts2ai.obs2 import F_TOK2, G2, N_BUCKET2, N_GLOB2, hid2

K_DRAW = 16  # top of the draw pile, in true order
K_ENEMY = 6
K_P = K_DRAW + 2 * K_ENEMY
PG = 3  # privileged token kinds: 0 draw card, 1 enemy move, 2 enemy follow-up; PG = padding
F_P = 4
PRIV_SPEC = {
    "pg": ((K_P,), np.int64),
    "pi": ((K_P,), np.int64),
    "pf": ((K_P, F_P), np.float32),
}
PRIV_KEYS = list(PRIV_SPEC)


def encode_priv(state):
    pg = np.full(K_P, PG, dtype=np.int64)
    pi = np.zeros(K_P, dtype=np.int64)
    pf = np.zeros((K_P, F_P), dtype=np.float32)
    pv = state.get("privileged") or {}
    k = 0
    for pos, c in enumerate((pv.get("draw_order") or [])[:K_DRAW]):
        pg[k], pi[k] = 0, hid2("pcard", c.get("id") or "?")
        pf[k, 0] = pos / 10.0
        pf[k, 1] = 1.0 if c.get("upgraded") else 0.0
        k += 1
    for e in (pv.get("enemy_next_moves") or [])[:K_ENEMY]:
        for kind, key in ((1, "move"), (2, "follow_up")):
            pg[k], pi[k] = kind, hid2("pmove", e.get(key) or "?")
            pf[k, 2] = float(e.get("index") or 0) / 10.0
            pf[k, 3] = 1.0
            k += 1
    return {"pg": pg, "pi": pi, "pf": pf}


class Critic(nn.Module):
    """Value from the visible tokens + privileged tokens; fully separate from the policy net."""

    def __init__(self, d=128, layers=3, heads=4, ff=512):
        super().__init__()
        self.id_emb = nn.Embedding(N_BUCKET, d)
        self.id_emb2 = nn.Embedding(N_BUCKET2, d)
        self.g_emb = nn.Embedding(G2 + 1, d)
        self.f_lin = nn.Linear(F_TOK2, d)
        self.gl_lin = nn.Linear(N_GLOB2, d)
        self.p_emb = nn.Embedding(PG + 1, d)
        self.pf_lin = nn.Linear(F_P, d)
        self.blocks = nn.ModuleList([Block(d, heads, ff) for _ in range(layers)])
        self.ln_f = nn.LayerNorm(d)
        self.head = nn.Sequential(
            nn.Linear(d + N_GLOB2, 256), nn.ReLU(), nn.Linear(256, 1)
        )

    def forward(self, tg, ti, tf, gl, pg, pi, pf):
        B = tg.shape[0]
        x = (
            self.id_emb(ti // N_BUCKET2)
            + self.id_emb2(ti % N_BUCKET2)
            + self.g_emb(tg)
            + self.f_lin(tf)
        )
        p = (
            self.id_emb(pi // N_BUCKET2)
            + self.id_emb2(pi % N_BUCKET2)
            + self.p_emb(pg)
            + self.pf_lin(pf)
        )
        x = torch.cat([self.gl_lin(gl).unsqueeze(1), x, p], dim=1)
        keep = torch.cat(
            [torch.ones(B, 1, dtype=torch.bool, device=tg.device), tg < G2, pg < PG],
            dim=1,
        )
        km = keep[:, None, None, :]
        for blk in self.blocks:
            x = blk(x, km)
        return self.head(torch.cat([self.ln_f(x[:, 0]), gl], dim=1)).squeeze(-1)
