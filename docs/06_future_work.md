# 06 Future Work and Designs (none of these were trained)

This page lists plans that were designed but not executed, and work that was left unfinished.

## 1. spirenet normal-A10 fine-tuning design (11-30, not trained)

Status: design only; no training, and spirenet code was not run, compiled or imported for this.

- Assumption: 3-5 days on the dual-GPU eval machine (2 x 4090), continuing from spirenet's released EMA weights.
- Conclusion (inferred): within 3-5 days only The Fool and Regent have a reasonable chance of a measurable improvement (estimated probability: The Fool 35-50%, Regent 30-45%, Necrobinder 20-30%); Defect / Silent / Ironclad below 15%, not worth this budget.
- Proposed approach: The Fool gets the whole machine (learner cuda:0, actors cuda:1); continued PPO at A10 only, lr lowered to a constant 2e-5 + warmup 300; hard-seed replay (seed_replay, p_hard 0.3); a short-lived KL anchor (released weights as a kickstart teacher, pi_coef 0.3, removed within 1000 updates); on day 2.5 decide whether to continue with The Fool or switch to Regent.
- Acceptance (pre-registered): a fresh 2,000-run blind test panel, paired with the released weights on the same seeds, one-sided exact McNemar, alpha 0.01. Detecting +3pp needs about 1,100-1,700 runs; +5pp about 400-600 runs.
- Rollback point: released files untouched (sha256 checked).
- Headroom: The Fool 72.6% in our test / 75.00% on the author's main line; Regent 83.4% is a "young line" (only 0.66 billion samples); Silent 89.4% has 10.4 billion samples, little headroom.

## 2. spirenet Dread mode adaptation design v2 (11-30, not trained)

Constraint: normal A10 performance must not drop.

| Rank | Option | Nature of the "A10 does not drop" guarantee | Code changes | Effort |
|---|---|---|---|---|
| 1 | (a) Two weight files: keep the released weights unchanged for normal mode, train a separate copy for Dread mode only, select weights by mode | Guaranteed by construction: the normal weights file is byte-identical (sha256 = manifest) | Only an approx. 40-line EMA -> full checkpoint conversion script | 0.5 day setup + training |
| 2 | (b) Frozen shared trunk + zero-initialized adapters gated by mode | Guaranteed by construction; requires a bitwise logit-equality test | About 300-500 lines | About 1 week, medium-high risk |
| 3 | (c) One network for both modes, joint training + anti-forgetting anchor + monitoring | No guarantee; only a statistical bound on degradation | About 150-250 lines | 2-3 days development + ongoing monitoring |

- Recommended: (a). v2 corrects v1's claim that the observation has no Dread mode flag.
- Non-inferiority test design (supporting evidence for (b), primary criterion for (c)): margin 2pp, one-sided alpha 0.05, N = 2,000 blind-test runs per character.
- An implementation checklist for option (a) was prepared (conversion script pseudocode, config diff, eval panel, pre-registered criteria, time estimate); training was not started.
- Starting point (measured, docs/04): the unchanged spirenet weights playing Dread mode A10 reach 23.3% across six characters.

## 3. Unfinished items in this project's own system

| Item | Status |
|---|---|
| Mixed A10 training (50% of training runs at A10) | Trained 750 iterations (32650-33400), then stopped; not tested with the solver |
| t15q (hybrid decision tau 0 / 0.01 / 0.02) | Machine B reached 601 runs (target 900), machine A 183 runs; stopped, not summarized |
| Including rest sites in the hybrid decision; per-character p_min | Listed as options only, not done |
| "Save potions for the first final boss" probe | Not done |
| Deploying overlapped sampling and updates (--overlap 1 --kl_ref pre) | Tested at small scale, not deployed |
| Human card-pick imitation for the other characters; character mix adjustment | Code ready (commit b131306), not deployed |
| AlphaDefect rollout (search) mode test | Not tested (docs/04) |
| In-game display of scorer outputs for human players | Draft in results/experiments/display/, not installed in the client |
| A10 acceptance-setting test of the latest PPO checkpoint (iteration 33400) | Not done |

## 4. Known open questions (UNKNOWN)

- In t14q / acc, machine A wins clearly more than machine B: mostly explained by the two machines using different networks (inferred); the part due to different seeds was not separated.
- At the first eval checkpoint of equal-weight training (only 184 iterations), Silent jumped from 5.9 to 13.7; cause UNKNOWN.
- Our A10 results are on v0.113.0 and the open-source results on v0.114.0; the effect of the version difference is UNKNOWN.
