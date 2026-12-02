# -*- coding: utf-8 -*-
"""After-state value model.

V(state) -> P(win). A candidate is an edit of the visible state (add card / relic / potion, remove card,
pay gold, pending event option); its score is V(state after the edit), so any card / relic / potion in the
vocabulary can be valued in any state, whether or not it was ever offered as a choice there.
Second output = imitation logit (which after-state a human winner moves to), softmax within a decision.

State encoding: sums of token embeddings (deck, relics, potions) so a candidate edit is one embedding added /
subtracted; plus character, ascension, act, floors, hp, max hp, gold, act boss, pending event option.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F

N_CHARS, N_ASC, N_ACT = 6, 11, 5  # act 4 exists in the records
N_VGROUP, N_SOURCE = 4, 2  # game version group (v0.109/110/111/113), data source (human / sim)
CT_NONE, CT_CARD, CT_RELIC, CT_POTION, CT_REMOVE, CT_EVENT = range(6)


class Scorer(nn.Module):
    def __init__(self, n_vocab, d=64, h=256, drop=0.0):
        super().__init__()
        self.emb = nn.Embedding(n_vocab, d, padding_idx=0)
        self.char = nn.Embedding(N_CHARS, 16)
        n_in = 8 * d + 16 + N_ASC + N_ACT + N_VGROUP + N_SOURCE + 11
        self.mlp = nn.Sequential(
            nn.Linear(n_in, h), nn.ReLU(), nn.Dropout(drop), nn.Linear(h, h), nn.ReLU(), nn.Dropout(drop),
            nn.Linear(h, h), nn.ReLU(),
        )
        self.drop_emb = nn.Dropout(drop)
        self.out = nn.Linear(h, 2)  # [win logit, imitation logit]

    def bags(self, deck, deck_off, rel, rel_off, pot, pot_off):
        f = lambda x, o: F.embedding_bag(x, self.emb.weight, o, mode="sum")  # noqa: E731
        return f(deck, deck_off), f(rel, rel_off), f(pot, pot_off)

    def forward(self, S, ctype, ctok, price, pe=None):
        """S: dict of per-candidate base-state tensors (already expanded to candidates):
        deck_sum, rel_sum, pot_sum [N, d]; deck_n, rel_n, pot_n, hp, mhp, g, af, f [N]; char, asc, act, boss [N].
        ctype, ctok, price [N]: the edit. Returns logits [N, 2]."""
        e = self.drop_emb(self.emb(ctok))
        isc = lambda t: (ctype == t).float().unsqueeze(1)  # noqa: E731
        deck = S["deck_sum"] + isc(CT_CARD) * e - isc(CT_REMOVE) * e
        dn = S["deck_n"] + (ctype == CT_CARD).float() - (ctype == CT_REMOVE).float()
        rel = S["rel_sum"] + isc(CT_RELIC) * e
        rn = S["rel_n"] + (ctype == CT_RELIC).float()
        pot = S["pot_sum"] + isc(CT_POTION) * e
        pn = S["pot_n"] + (ctype == CT_POTION).float()
        pend = isc(CT_EVENT) * e
        g = S["g"] - price
        dm = deck / dn.clamp(min=1).unsqueeze(1)
        rm = rel / rn.clamp(min=1).unsqueeze(1)
        pm = pot / pn.clamp(min=1).unsqueeze(1)
        x = torch.cat(
            [
                deck / 20.0,
                dm,
                rel / 10.0,
                rm,
                pot / 3.0,
                pm,
                pend,
                self.emb(S["boss"]),
                self.char(S["char"]),
                F.one_hot(S["asc"], N_ASC).float(),
                F.one_hot(S["act"], N_ACT).float(),
                F.one_hot(S["vgroup"], N_VGROUP).float(),
                F.one_hot(S["source"], N_SOURCE).float(),
                torch.stack(
                    [
                        dn / 30.0,
                        rn / 15.0,
                        pn / 3.0,
                        S["hp"] / S["mhp"].clamp(min=1),
                        S["hp"] / 100.0,
                        S["mhp"] / 100.0,
                        g / 300.0,
                        S["af"] / 17.0,
                        S["f"] / 50.0,
                        price / 300.0,  # gold paid for the option (shop), optional
                        pe.float() if pe is not None else torch.zeros_like(price),  # 1 = price estimated
                    ],
                    1,
                ),
            ],
            1,
        )
        return self.out(self.mlp(x))
