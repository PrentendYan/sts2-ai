# -*- coding: utf-8 -*-
"""After-state value model: set encoder over (deck cards, relics, potions, candidate effect elements) + a context
token (scalars, character, decision kind, act boss). Two self-attention layers let every deck card and the
candidate's elements attend to each other (deck composition x candidate interaction). Heads: logits of
beat act-1 boss / act-2 boss / first act-3 boss / win, and floors reached / 50.

v1c (n_cross > 0): S carries N_SCAL scalars + n_cross cross features (sim_feat._cross). The cross features plus 4
embedding summaries (mean / max cosine between the candidate-added card embeddings and the deck card embeddings, same
for candidate-removed cards) go through their own MLP straight into the readout, next to the context token output and
the mean pool (the context token also sees them through the scalar MLP).

v2: n_scal = N_SCAL2 scalars (solver tier + map route features) and n_kinds = 7; otherwise the v1b structure."""

import torch
import torch.nn as nn

from sts2ai.scorer.sim_feat import CHARS, KINDS, N_SCAL


class SimValue(nn.Module):
    def __init__(
        self, n_vocab, d=64, layers=2, heads=4, ff=128, dropout=0.1, n_cross=0, n_scal=N_SCAL,
        n_kinds=len(KINDS)
    ):
        super().__init__()
        self.cfg = dict(
            n_vocab=n_vocab, d=d, layers=layers, heads=heads, ff=ff, dropout=dropout
        )
        if n_cross:
            self.cfg["n_cross"] = n_cross
        if n_scal != N_SCAL:
            self.cfg["n_scal"] = n_scal
        if n_kinds != len(KINDS):
            self.cfg["n_kinds"] = n_kinds
        self.n_cross = n_cross
        self.n_scal = n_scal
        self.tok = nn.Embedding(n_vocab, d, padding_idx=0)
        self.typ = nn.Embedding(5, d)
        self.flag = nn.Embedding(8, d)
        self.char = nn.Embedding(len(CHARS), d)
        self.kind = nn.Embedding(n_kinds, d)
        self.scal = nn.Sequential(
            nn.Linear(n_scal + n_cross, d), nn.GELU(), nn.Linear(d, d)
        )
        layer = nn.TransformerEncoderLayer(
            d, heads, ff, dropout, batch_first=True, norm_first=True
        )
        self.enc = nn.TransformerEncoder(layer, layers, enable_nested_tensor=False)
        n_read = 2 * d
        if n_cross:
            self.xmlp = nn.Sequential(
                nn.Linear(n_cross + 4, d), nn.GELU(), nn.Linear(d, d)
            )
            n_read = 3 * d
        self.head = nn.Sequential(
            nn.LayerNorm(n_read), nn.Linear(n_read, 128), nn.GELU(), nn.Linear(128, 5)
        )

    def _emb_dots(self, E):
        """(B, 4): mean / max cosine of added-card vs deck-card token embeddings, same for removed cards (0 if none)."""
        card = E[:, :, 1] == 1
        fl = E[:, :, 2] // 2
        deck = card & (fl == 0)
        e = nn.functional.normalize(self.tok(E[:, :, 0]), dim=-1)
        sim = torch.einsum("bid,bjd->bij", e, e)  # (B, L, L)
        dk = deck.unsqueeze(1).float()
        n_dk = dk.sum(-1).clamp(min=1.0)
        outs = []
        for sel in (card & ((fl == 1) | (fl == 3)), card & (fl == 2)):
            s = sel.float()
            mean_i = (sim * dk).sum(-1) / n_dk  # (B, L) per element i: mean over deck j
            max_i = sim.masked_fill(~deck.unsqueeze(1), -2.0).amax(-1).clamp(min=-1.0)
            n_s = s.sum(-1)
            has = (n_s > 0).float() * (deck.sum(-1) > 0).float()
            outs.append(has * (mean_i * s).sum(-1) / n_s.clamp(min=1.0))
            outs.append(has * (max_i * s).sum(-1) / n_s.clamp(min=1.0))
        return torch.stack(outs, 1)

    def forward(self, E, S, C):
        """E (B, L, 3) long [tok, typ, flag], S (B, n_scal [+ n_cross]) float, C (B, 3) long [char, kind, boss tok]."""
        pad = E[:, :, 0] == 0
        x = self.tok(E[:, :, 0]) + self.typ(E[:, :, 1]) + self.flag(E[:, :, 2])
        ctx = self.scal(S) + self.char(C[:, 0]) + self.kind(C[:, 1]) + self.tok(C[:, 2])
        x = torch.cat([ctx.unsqueeze(1), x], 1)
        mask = torch.cat([torch.zeros_like(pad[:, :1]), pad], 1)
        h = self.enc(x, src_key_padding_mask=mask)
        keep = (~mask).unsqueeze(-1).float()
        mean = (h * keep).sum(1) / keep.sum(1).clamp(min=1.0)
        parts = [h[:, 0], mean]
        if self.n_cross:
            xc = torch.cat([S[:, self.n_scal:], self._emb_dots(E)], 1)
            parts.append(self.xmlp(xc))
        return self.head(torch.cat(parts, 1))


def score_from_out(out):
    """Scorer value = mean of the four milestone probabilities (expected milestones / 4)."""
    return torch.sigmoid(out[:, :4]).mean(1)
