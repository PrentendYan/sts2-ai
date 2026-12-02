# -*- coding: utf-8 -*-
"""After-state value model: set encoder over (deck cards, relics, potions, candidate effect elements) + a context
token (scalars, character, decision kind, act boss). Two self-attention layers let every deck card and the
candidate's elements attend to each other (deck composition x candidate interaction). Heads: logits of
beat act-1 boss / act-2 boss / first act-3 boss / win, and floors reached / 50."""

import torch
import torch.nn as nn

from sts2ai.scorer.sim_feat import CHARS, KINDS, N_SCAL


class SimValue(nn.Module):
    def __init__(self, n_vocab, d=64, layers=2, heads=4, ff=128, dropout=0.1):
        super().__init__()
        self.cfg = dict(
            n_vocab=n_vocab, d=d, layers=layers, heads=heads, ff=ff, dropout=dropout
        )
        self.tok = nn.Embedding(n_vocab, d, padding_idx=0)
        self.typ = nn.Embedding(5, d)
        self.flag = nn.Embedding(8, d)
        self.char = nn.Embedding(len(CHARS), d)
        self.kind = nn.Embedding(len(KINDS), d)
        self.scal = nn.Sequential(nn.Linear(N_SCAL, d), nn.GELU(), nn.Linear(d, d))
        layer = nn.TransformerEncoderLayer(
            d, heads, ff, dropout, batch_first=True, norm_first=True
        )
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        self.head = nn.Sequential(
            nn.LayerNorm(2 * d), nn.Linear(2 * d, 128), nn.GELU(), nn.Linear(128, 5)
        )

    def forward(self, E, S, C):
        """E (B, L, 3) long [tok, typ, flag], S (B, N_SCAL) float, C (B, 3) long [char, kind, boss tok]."""
        pad = E[:, :, 0] == 0
        x = self.tok(E[:, :, 0]) + self.typ(E[:, :, 1]) + self.flag(E[:, :, 2])
        ctx = self.scal(S) + self.char(C[:, 0]) + self.kind(C[:, 1]) + self.tok(C[:, 2])
        x = torch.cat([ctx.unsqueeze(1), x], 1)
        mask = torch.cat([torch.zeros_like(pad[:, :1]), pad], 1)
        h = self.enc(x, src_key_padding_mask=mask)
        keep = (~mask).unsqueeze(-1).float()
        mean = (h * keep).sum(1) / keep.sum(1).clamp(min=1.0)
        return self.head(torch.cat([h[:, 0], mean], 1))


def score_from_out(out):
    """Scorer value = mean of the four milestone probabilities (expected milestones / 4)."""
    return torch.sigmoid(out[:, :4]).mean(1)
