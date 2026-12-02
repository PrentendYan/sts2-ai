# -*- coding: utf-8 -*-
"""Policy/value net: set-pooled entity tokens -> trunk; each legal action scored against the trunk."""

import torch
import torch.nn as nn
import torch.nn.functional as Fn

from sts2ai.obs import F_TOK, G, L_MAX, N_ACT, N_BUCKET, N_GLOB


class Net(nn.Module):
    def __init__(self, d=128, hdim=256):
        super().__init__()
        self.d = d
        self.id_emb = nn.Embedding(N_BUCKET, d)
        self.g_emb = nn.Embedding(G + 1, d)
        self.f_lin = nn.Linear(F_TOK, d)
        self.tok = nn.Sequential(nn.ReLU(), nn.Linear(d, d), nn.ReLU())
        self.trunk = nn.Sequential(
            nn.Linear(2 * G * d + N_GLOB, 512),
            nn.ReLU(),
            nn.Linear(512, hdim),
            nn.ReLU(),
        )
        self.v = nn.Linear(hdim, 1)
        self.a_emb = nn.Embedding(N_ACT, 32)
        self.pi = nn.Sequential(
            nn.Linear(hdim + 32 + 2 * d, 256), nn.ReLU(), nn.Linear(256, 1)
        )

    def forward(self, tg, ti, tf, gl, at, asub, atar, am):
        B, L = tg.shape
        d = self.d
        e = self.tok(self.id_emb(ti) + self.g_emb(tg) + self.f_lin(tf))
        e = e * (tg < G).unsqueeze(-1).to(e.dtype)
        oh = Fn.one_hot(tg, G + 1)[..., :G].to(e.dtype)
        cnt = oh.sum(1).clamp(min=1.0)
        mean = torch.einsum("blg,bld->bgd", oh, e) / cnt.unsqueeze(-1)
        idx = tg.unsqueeze(-1).expand(-1, -1, d)
        mx = torch.zeros(B, G + 1, d, dtype=e.dtype, device=e.device).scatter_reduce(
            1, idx, e, "amax", include_self=True
        )[:, :G]
        h = self.trunk(torch.cat([mean.flatten(1), mx.flatten(1), gl], dim=1))
        ep = torch.cat([e, torch.zeros(B, 1, d, dtype=e.dtype, device=e.device)], dim=1)
        A = at.shape[1]
        subj = torch.gather(ep, 1, asub.unsqueeze(-1).expand(-1, -1, d))
        targ = torch.gather(ep, 1, atar.unsqueeze(-1).expand(-1, -1, d))
        x = torch.cat(
            [h.unsqueeze(1).expand(-1, A, -1), self.a_emb(at), subj, targ], dim=-1
        )
        logits = self.pi(x).squeeze(-1).masked_fill(~am, -1e9)
        return logits, self.v(h).squeeze(-1)


assert L_MAX > 0


def load_compat(net, sd):
    """Load a state dict saved before a global feature was appended: zero-pad new trunk input columns."""
    sd = {k: (v.float() if v.is_floating_point() else v) for k, v in sd.items()}
    w = sd["trunk.0.weight"]
    want = net.trunk[0].weight.shape[1]
    if w.shape[1] < want:
        sd["trunk.0.weight"] = torch.cat([w, torch.zeros(w.shape[0], want - w.shape[1], dtype=w.dtype, device=w.device)], dim=1)
    e = sd["a_emb.weight"]
    rows = net.a_emb.weight.shape[0]
    if e.shape[0] < rows:
        sd["a_emb.weight"] = torch.cat([e, torch.zeros(rows - e.shape[0], e.shape[1], dtype=e.dtype, device=e.device)], dim=0)
    net.load_state_dict(sd)


def same_shapes(net, sd):
    """True when a saved state dict has exactly the net's parameter shapes (optimizer state is then reusable)."""
    cur = net.state_dict()
    return all(k in sd and tuple(sd[k].shape) == tuple(v.shape) for k, v in cur.items())
