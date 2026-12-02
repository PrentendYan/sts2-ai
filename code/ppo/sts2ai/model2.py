# -*- coding: utf-8 -*-
"""Policy/value net v2: Transformer encoder over entity tokens (+ one global token), then the v1 head
design: trunk summary, each legal action scored from trunk + action type + subject token + target token.

Fixed shapes, no data-dependent control flow (CUDA-graph safe). Padding tokens (group == G2) are masked
as attention keys; the global token is always visible so no row is fully masked.
"""

import torch
import torch.nn as nn
import torch.nn.functional as Fn

from sts2ai.obs import N_ACT, N_BUCKET
from sts2ai.obs2 import F_TOK2, G2, N_BUCKET2, N_CHAR, N_GLOB2
from sts2ai.obs_rules import F_RA, F_RE, N_RG


class Block(nn.Module):
    def __init__(self, d, heads, ff):
        super().__init__()
        self.h = heads
        self.ln1 = nn.LayerNorm(d)
        self.qkv = nn.Linear(d, 3 * d)
        self.proj = nn.Linear(d, d)
        self.ln2 = nn.LayerNorm(d)
        self.ff = nn.Sequential(nn.Linear(d, ff), nn.GELU(), nn.Linear(ff, d))

    def forward(self, x, keep):
        B, L, d = x.shape
        q, k, v = (
            self.qkv(self.ln1(x))
            .view(B, L, 3, self.h, d // self.h)
            .permute(2, 0, 3, 1, 4)
        )
        a = Fn.scaled_dot_product_attention(q, k, v, attn_mask=keep)
        x = x + self.proj(a.transpose(1, 2).reshape(B, L, d))
        return x + self.ff(self.ln2(x))


class Net2(nn.Module):
    def __init__(self, d=256, layers=4, heads=8, ff=1024, hdim=256, rules=0, mem=0):
        super().__init__()
        self.d = d
        self.id_emb = nn.Embedding(N_BUCKET, d)
        self.id_emb2 = nn.Embedding(N_BUCKET2, d)
        self.g_emb = nn.Embedding(G2 + 1, d)
        self.f_lin = nn.Linear(F_TOK2, d)
        self.gl_lin = nn.Linear(N_GLOB2, d)
        # character embedding on the global token; zero-initialised so checkpoints without it behave identically
        self.char_emb = nn.Embedding(N_CHAR, d)
        nn.init.zeros_(self.char_emb.weight)
        self.blocks = nn.ModuleList([Block(d, heads, ff) for _ in range(layers)])
        self.ln_f = nn.LayerNorm(d)
        self.trunk = nn.Sequential(
            nn.Linear(3 * d + N_GLOB2, 512), nn.ReLU(), nn.Linear(512, hdim), nn.ReLU()
        )
        self.v = nn.Linear(hdim, 1)
        self.a_emb = nn.Embedding(N_ACT, 32)
        self.pi = nn.Sequential(
            nn.Linear(hdim + 32 + 2 * d, 256), nn.ReLU(), nn.Linear(256, 1)
        )
        # obs_rules: rule-aware inputs (obs_rules.py), zero-initialised so a widened net starts as the plain one.
        # Registered last: the plain net's parameters keep their order (optimizer state remap in ppo_fast2).
        self.rules = int(rules)
        if self.rules:
            self.re_lin = nn.Linear(F_RE, d, bias=False)
            self.rg_lin = nn.Linear(N_RG, d, bias=False)
            self.ra_lin = nn.Linear(F_RA, self.pi[0].out_features, bias=False)
            for m in (self.re_lin, self.rg_lin, self.ra_lin):
                nn.init.zeros_(m.weight)
        # mem > 0: learned memory tokens after the global token (attended by all, not pooled; new nets only)
        self.n_mem = int(mem)
        if self.n_mem:
            self.mem = nn.Parameter(torch.randn(self.n_mem, d) * 0.02)

    def forward(self, tg, ti, tf, gl, at, asub, atar, am, ch=None, *rx, Lb=None, aux=False):
        """rx: (ra, re, rg) from obs_rules when the net was built with rules=1; must be absent otherwise.
        aux=True: also return the trunk features h (input of ppo_fast2's auxiliary heads); logits / value unchanged.
        aux=2: also return h and the encoder summary z."""
        if len(rx) != (3 if self.rules else 0):
            raise RuntimeError(
                "Net2(rules=%d) got %d rule inputs: obs_rules checkpoints need --obs_rules 1 / STS2_OBS_RULES=1"
                % (self.rules, len(rx))
            )
        if self.training:
            # tokens are packed at the front (obs2 builder), so cut the all-padding tail of the minibatch;
            # padded keys are masked anyway, so outputs equal the full-length forward.
            # Lb: optional precomputed max(1, longest row) from the caller (saves a device sync); same value
            if Lb is None:
                Lb = max(int((tg < G2).sum(1).max()), 1)
            tg, ti, tf = tg[:, :Lb], ti[:, :Lb], tf[:, :Lb]
        B, L = tg.shape
        asub, atar = (
            asub.clamp(max=L),
            atar.clamp(max=L),
        )  # "none" index (L_MAX2) -> zero row
        d = self.d
        valid = tg < G2  # (B, L)
        x = (
            self.id_emb(ti // N_BUCKET2)
            + self.id_emb2(ti % N_BUCKET2)
            + self.g_emb(tg)
            + self.f_lin(tf)
        )
        if self.rules:
            ra, re, rg = rx
            x = x + self.re_lin(re[:, :L])
        g0 = self.gl_lin(gl)
        if self.rules:
            g0 = g0 + self.rg_lin(rg)
        if ch is not None:
            g0 = g0 + self.char_emb(ch)
        M = self.n_mem
        if M:
            x = torch.cat([g0.unsqueeze(1), self.mem.to(x.dtype).unsqueeze(0).expand(B, -1, -1), x], dim=1)
        else:
            x = torch.cat([g0.unsqueeze(1), x], dim=1)  # (B, L+1, d)
        keep = torch.cat(
            [torch.ones(B, 1 + M, dtype=torch.bool, device=tg.device), valid], dim=1
        )
        km = keep[:, None, None, :]  # key mask, broadcast over heads and queries
        for blk in self.blocks:
            x = blk(x, km)
        x = self.ln_f(x)
        g, e = x[:, 0], x[:, 1 + M:]
        vf = valid.unsqueeze(-1).to(e.dtype)
        e = e * vf
        mean = e.sum(1) / vf.sum(1).clamp(min=1.0)
        mx = e.masked_fill(~valid.unsqueeze(-1), -1e4).amax(1) * (vf.sum(1) > 0).to(
            e.dtype
        )
        z = torch.cat([g, mean, mx, gl], dim=1)
        h = self.trunk(z)
        ep = torch.cat([e, torch.zeros(B, 1, d, dtype=e.dtype, device=e.device)], dim=1)
        A = at.shape[1]
        subj = torch.gather(ep, 1, asub.unsqueeze(-1).expand(-1, -1, d))
        targ = torch.gather(ep, 1, atar.unsqueeze(-1).expand(-1, -1, d))
        xa = torch.cat(
            [h.unsqueeze(1).expand(-1, A, -1), self.a_emb(at), subj, targ], dim=-1
        )
        if self.rules:
            logits = self.pi[2](self.pi[1](self.pi[0](xa) + self.ra_lin(ra)))
        else:
            logits = self.pi(xa)
        logits = logits.squeeze(-1).masked_fill(~am, -1e9)
        if aux == 2:  # + the encoder summary z (input of ppo_fast2's value trunk --vtrunk)
            return logits, self.v(h).squeeze(-1), h, z
        if aux:
            return logits, self.v(h).squeeze(-1), h
        return logits, self.v(h).squeeze(-1)


RULE_PARAMS = ("re_lin.weight", "rg_lin.weight", "ra_lin.weight")


def load2(net, sd):
    """Strict load, except that checkpoints from before the character embedding keep it at zero, and checkpoints
    without rule inputs load into a rules=1 net with those weights at zero (same outputs as before)."""
    sd = {k: (v.float() if v.is_floating_point() else v) for k, v in sd.items()}
    if "char_emb.weight" not in sd and hasattr(net, "char_emb"):
        sd["char_emb.weight"] = torch.zeros_like(net.char_emb.weight)
    if getattr(net, "rules", 0):
        cur = net.state_dict()
        for k in RULE_PARAMS:
            if k not in sd:
                sd[k] = torch.zeros_like(cur[k])
    net.load_state_dict(sd)


def plain_shapes(net, sd):
    """True when sd matches every non-rule parameter shape of net and has no rule parameters (a checkpoint trained
    without obs_rules, loaded into a rules=1 net)."""
    cur = net.state_dict()
    return not any(k in sd for k in RULE_PARAMS) and all(
        k in sd and tuple(sd[k].shape) == tuple(v.shape) for k, v in cur.items() if k not in RULE_PARAMS
    )


def opt_state_add_rules(opt_sd, net, n_tail):
    """Adam state saved for [plain net params] + n_tail trailing params (the critic) -> state for
    [net params with rules] + the same trailing params. Existing params keep their moments and step counts; the
    zero-initialised rule weights get no state (fresh Adam moments, own step 0)."""
    names = [n for n, _ in net.named_parameters()]
    keep = [i for i, n in enumerate(names) if n not in RULE_PARAMS]
    (grp,) = opt_sd["param_groups"]
    old_ids = grp["params"]
    if len(old_ids) != len(keep) + n_tail:
        raise ValueError("optimizer state has %d params, plain net + tail has %d" % (len(old_ids), len(keep) + n_tail))
    pos = keep + list(range(len(names), len(names) + n_tail))
    state = {pos[j]: opt_sd["state"][pid] for j, pid in enumerate(old_ids) if pid in opt_sd["state"]}
    return {"state": state, "param_groups": [dict(grp, params=list(range(len(names) + n_tail)))]}


def grow_blocks(sd, cfg, layers):
    """Function-preserving depth growth (as the paper's grow.py): blocks are appended after the existing ones and
    start as identity maps (attention output projection and second feed-forward layer at zero, so each new block
    adds nothing to the residual stream); their other weights are a fresh init. Returns (state dict, cfg)."""
    old = cfg["layers"]
    if layers <= old:
        return sd, cfg
    torch.manual_seed(0)
    tmpl = Block(cfg["d"], cfg["heads"], cfg["ff"])
    sd = dict(sd)
    for i in range(old, layers):
        for k, v in tmpl.state_dict().items():
            v = v.clone()
            if k.startswith("proj.") or k.startswith("ff.2."):
                v.zero_()
            sd["blocks.%d.%s" % (i, k)] = v
    return sd, dict(cfg, layers=layers)

