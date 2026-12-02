# -*- coding: utf-8 -*-
"""Inference for the simulation-data scorer v1 (sim_train output dir: best.pt vocab.json names.json).

score(visible, candidates, ...) -> one score per candidate (in candidate order). Inputs are decision_log
formats: visible = decision_log.visible_view(state), candidates = decision_log.candidates(state, acts).
Score = mean of the predicted probabilities of beating the act-1 boss / act-2 boss / first act-3 boss / winning,
for the after-state of the candidate (shop remove_card: the best single-card removal). Every candidate gets a
score (unknown ids map to per-type unknown tokens and are listed in unknown_tokens).

v1c models (cfg n_cross > 0) also take the run's solver profile as input: ScorerSim(dir, profile=...) or, when not
given, the STS2_TEACHER_PROFILE environment variable (gen_decisions sets it from --solver_profile), else Medium.

v2 models (cfg n_kinds 7) score all seven kinds (attribute kinds, read by gen_decisions) and take the solver tier
as input; it defaults to the 30-second tier (VeryHigh / 30000 ms) whatever the generator's solver setting:
ScorerSim(dir, profile=..., budget_ms=...) overrides it.

ScorerSim(dir).score(rec) takes a record with char asc kind source visible path candidates [ptk] and returns the
dict gen_decisions expects: {"candidates": [{"k", "score", "b1", "b2", "b3a", "win", "floors"}], "head", ...}.

head (ScorerSim(dir, head=...), one of HEADS): which output is the score. mean (default) = the mean above; win_act3 =
P(win) for decisions in act >= 3, the mean in acts 1-2; win_all = P(win) everywhere. The result's "head" names the
output used for that decision (mean / win). The model, features and the other outputs are unchanged.

python -m sts2ai.scorer.sim_infer --model_dir out/model --records decisions.jsonl --n 20
"""

import argparse
import json
import os

import numpy as np
import torch

from sts2ai.scorer.sim_extract import row_of
from sts2ai.scorer.sim_feat import KINDS, KINDS7, Featurizer, Vocab, pack, tokens_of_row
from sts2ai.scorer.sim_model import SimValue, score_from_out

HEADS = ("mean", "win_act3", "win_all")


def head_used(head, act):
    """Output scoring a decision in act `act` under option `head`: "mean" or "win"."""
    if head not in HEADS:
        raise ValueError("unknown scorer head %r" % (head,))
    if head == "win_all" or (head == "win_act3" and (act or 0) >= 3):
        return "win"
    return "mean"


class ScorerSim:
    def __init__(
        self, model_dir, device="cpu", profile=None, budget_ms=None, head="mean"
    ):
        head_used(head, None)
        self.head = head
        ck = torch.load(
            os.path.join(model_dir, "best.pt"), map_location=device, weights_only=False
        )
        self.m = SimValue(**ck["cfg"]).to(device)
        self.m.load_state_dict(ck["net"])
        self.policy = bool(ck.get("policy"))
        self.m.train(False)
        self.dev = device
        self.voc = Vocab(json.load(open(os.path.join(model_dir, "vocab.json"))))
        self.names = json.load(open(os.path.join(model_dir, "names.json")))
        self.v2 = ck["cfg"].get("n_kinds") == len(KINDS7)
        self.kinds = KINDS7 if self.v2 else KINDS
        self.fz = Featurizer(
            self.voc, self.names, cross=bool(ck["cfg"].get("n_cross")), v2=self.v2
        )
        if self.v2:
            self.profile, self.budget_ms = profile or "VeryHigh", budget_ms or 30000
        else:
            self.profile = profile or os.environ.get("STS2_TEACHER_PROFILE") or "Medium"
            self.budget_ms = budget_ms or 3000

    @torch.no_grad()
    def score_row(self, row):
        states, owner = [], []
        for ci in range(len(row["c"])):
            for st in self.fz.after(row, ci):
                states.append(st)
                owner.append(ci)
        if not states:
            return []
        E, S, C = pack(states, [self.fz.cats(row)] * len(states))
        o = self.m(
            torch.from_numpy(E.astype(np.int64)).to(self.dev),
            torch.from_numpy(S).to(self.dev),
            torch.from_numpy(C.astype(np.int64)).to(self.dev),
        )
        pr = torch.sigmoid(o[:, :4]).cpu().numpy()
        fl = (o[:, 4] * 50.0).cpu().numpy()
        if (
            self.policy
        ):  # course_rl policy model (BC / AWR / IQL): score = candidate logit, output 0
            sc = o[:, 0].cpu().numpy()
        elif head_used(self.head, row.get("act")) == "win":
            sc = pr[:, 3]
        else:
            sc = score_from_out(o).cpu().numpy()
        best = {}
        for i, ci in enumerate(owner):
            if ci not in best or sc[i] > sc[best[ci]]:
                best[ci] = i
        out = []
        for ci in range(len(row["c"])):
            i = best[ci]
            out.append(
                {
                    "score": round(float(sc[i]), 5),
                    "b1": round(float(pr[i, 0]), 4),
                    "b2": round(float(pr[i, 1]), 4),
                    "b3a": round(float(pr[i, 2]), 4),
                    "win": round(float(pr[i, 3]), 4),
                    "floors": round(float(fl[i]), 2),
                }
            )
        return out

    def unknown_tokens(self, row):
        return sorted(
            {
                t
                for t in tokens_of_row(row, self.names)
                if not self.voc.has(t) and not t.startswith("O:#")
            }
        )

    def score(self, rec):
        row = row_of(rec, "", "live", rec.get("ptk"))
        row["prof"] = self.profile
        row["bud"] = self.budget_ms
        res = self.score_row(row)
        cands = [
            dict(k=c["k"], action=c["action"], **r)
            for c, r in zip(rec["candidates"], res)
        ]
        return {
            "candidates": cands,
            "unknown_tokens": self.unknown_tokens(row)[:8],
            "head": head_used(self.head, row.get("act")),
        }


def score(scorer, visible, candidates, char, asc, kind, source="", path=None, ptk=None):
    """Scores (list of floats, candidate order) for one decision; scorer = ScorerSim(model_dir)."""
    rec = {
        "char": char,
        "asc": asc,
        "kind": kind,
        "source": source,
        "visible": visible,
        "path": path or [],
        "candidates": candidates,
        "ptk": ptk,
    }
    return [c["score"] for c in scorer.score(rec)["candidates"]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model_dir", required=True)
    ap.add_argument("--records", required=True)
    ap.add_argument("--n", type=int, default=20)
    a = ap.parse_args()
    sc = ScorerSim(a.model_dir)
    with open(a.records) as f:
        for i, line in enumerate(f):
            if i >= a.n:
                break
            rec = json.loads(line)
            res = sc.score(rec)
            print(
                json.dumps(
                    {
                        "kind": rec["kind"],
                        "chosen": rec.get("chosen"),
                        "scores": [c["score"] for c in res["candidates"]],
                        "unk": res["unknown_tokens"],
                    }
                )
            )


if __name__ == "__main__":
    main()
