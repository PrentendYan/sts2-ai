# 02 Timeline and Results

Facts and original numbers only; where full tables exist they are under results/experiments/. Inferences are marked (inferred); unknowns are marked UNKNOWN. Dates are US Central time; machine logs use Beijing time (+14 hours).

## Phase overview

| Dates | Phase | One-line result |
|---|---|---|
| 11-13 to 11-14 | Headless engine setup, baselines | Random agent and rule bot both win 0 runs as Ironclad A0 |
| 11-14 to 11-16 | PPO v1/v2, curriculum up to three acts, multiple characters, engine fidelity fixes | After the engine fix, true A10 wins 0.0-0.4%; rule inputs add +4-5 points of A10 runs reaching Act 3 |
| 11-16 to 11-19 | Two-machine merged run (six characters), single-variable experiments | Merged run A0 rises steadily; paper config / learning rate / T / observation-gap experiments on the dual-GPU eval machine all fail |
| 11-19 to 11-22 | Solver for combat, non-combat scorer, hybrid decision, acceptance | Acceptance A10 win 9.6% (15.2% on a same-network basis) |
| 11-22 to 11-23 | PPO equal-weight extra training, mixed A10 training | Non-Ironclad A0 +4.9 points, but no transfer to the A10 acceptance setting; training stopped on 11-23 |
| 11-30 | Open-source agent evaluation, Mac mod, fine-tuning design | spirenet 84.4%, AlphaDefect 61.7% (network-only greedy) |
| 12-01 | Offline-RL study | No offline method beats the behavior policy in game (docs/03) |

## 1. Baselines (11-14, Ironclad A0, eval seeds eval_00000-00999)

| Agent | Runs | Completed normally | Wins | Died in Act 1 / Act 2 / Act 3 | Steps per run |
|---|---|---|---|---|---|
| naive (random legal action) | 1000 | 1000 | 0 | 1000 / 0 / 0 | 68.5 |
| Rule bot | 1000 | 979 | 0 | 900 / 75 / 4 | 172.4 |

PPO v1 (Act 1 only) clearing Act 1: it50 3.5% / it100 47.9% / it150 64.4% / it350 74.3%; the curriculum was then extended to Act 2 and Act 3.

## 2. Engine fidelity and metric correction (11-16)

- Replaying AI runs in the real client revealed two headless-engine bugs: an extra heal between acts, and the second A10 final boss being skipped. After the fix, all previous A10 "win 2.4-3.3%" figures are invalid.
- Fixed engine, policy only (1000 A10 runs and 500 A0 runs per checkpoint):

| Machine | Config | Iterations | A10 reach Act 2 | A10 reach Act 3 | A10 true wins | A0 win |
|---|---|---|---|---|---|---|
| Machine A | Control | 6660-7200, mean of 4 checkpoints | 59.3% | 21.3% | 8 / 4000 | 42-48% |
| Dual-GPU eval machine | Before rule inputs | 5940-6660, mean of 5 checkpoints | 62.3% | 18.4% | 0 / 5000 | 20.8% |
| Dual-GPU eval machine | After rule inputs | 8100-8640, mean of 4 checkpoints | 69.0% | 23.7% | 7 / 4000 | 22-28% |
| Machine B | Machine A checkpoint + rule inputs | 6300-6840, mean of 4 checkpoints | 64.6% | 24.5% | 5 / 4000 | 45-49% |

- Rule inputs (obs_rules) replicated successfully on the dual-GPU eval machine, machine B and machine A; kept.
- Visible-information search during training hit its pre-registered kill line (A0 win 9.6 points below control, threshold 8 points); disabled.

## 3. Two-machine merged run and single-variable experiments (11-16 to 11-18)

| Experiment | Result | Status |
|---|---|---|
| Paper-config reference run, dual-GPU eval machine (11-16) | Hit stop-loss, rolled back (A0 dropped from 53.0% to 29.6-34.4%) | Rejected |
| Two-machine merged run (from 11-17) | Kept after a 6-hour evaluation | Main line |
| Merged run T 64 -> 128 | Kept | Main line |
| Observation gap fill (obs gap), dual-GPU eval machine | 5-checkpoint A0 mean below 62.5% | FAIL |
| lr 2e-4 -> 5e-5, dual-GPU eval machine | A0 58.9% (threshold 63) | FAIL |
| T 128 -> 256, dual-GPU eval machine | A0 55.9% (threshold 62.0), 0.7x speed | FAIL |
| Act 3 cause-of-death diagnosis (Ironclad A0, 500 runs) | All 197 losses in combat; Act 3 boss accounts for 51.3% of losses | Finding |
| Six-character run, dual-GPU eval machine | First eval checkpoint Ironclad A0 60.6%, others 0-5.3%; machine reassigned | Stopped |
| A9 test (Ironclad, 500 runs, greedy) | Dual-GPU single-character: win 7.6%, reach Act 2 71.8%, reach Act 3 36.2%; merged run iteration 21850: 3.6% / 48.2% / 20.8% | Finding |
| Small-change bundle (serve_blocking, stage_gpu, eval_every 720) | Speed +2.2% (target +8%); kept | Main line |
| Overlapping sampling and updates (overlap) | No reliable speedup at 4+4 scale; plain overlap gets its updates cut by KL early stopping; restored with --kl_ref pre | Not deployed |

Merged-run A0 win rate (%, 300-500 runs per character per checkpoint, mean of 5 eval checkpoints):

| Character | Earliest 5 (it12600-14040) | 11-17 evening 5 (it16200-17640) | 11-18 morning 5 (it18000-19440) |
|---|---|---|---|
| Ironclad A0 | 43.6 | 47.6 | 49.9 |
| Ironclad A1 | 50.0 | 51.7 | 53.9 |
| Ironclad A5 | 26.4 | 29.0 | 32.9 |
| Ironclad A10 | 0.3 | 0.4 | 0.4 |
| Defect | 19.1 | 22.6 | 27.3 |
| The Fool | 10.1 | 14.8 | 17.7 |
| Necrobinder | 9.7 | 12.8 | 14.9 |
| Regent | 12.7 | 12.1 | 14.8 |
| Silent | 3.2 | 4.7 | 5.5 |

## 4. Solver ceiling tests (11-19 to 11-20)

Full tables: results/experiments/ceiling_t5c/t5c_tables.md, t6q/t6q_tables.md, t7q/t7q_tables.md. A10. Absolute numbers from different batches are not directly comparable; only same-batch, same-seed results are. t5c / t6q use five characters (no The Fool); t7q uses six characters with 100 runs each.

| Batch | Non-combat | Combat | Runs | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % |
|---|---|---|---|---|---|---|---|
| t5c | Policy | Policy (no solver) | 500 | 46.6 | 9.2 | 2.2 | 0.2 |
| t5c | Policy | Medium 3 s | 500 | 75.0 | 32.6 | 6.8 | 1.4 |
| t5c | Policy | 9 s tier | 500 | 77.6 | 42.2 | 11.6 | 3.0 |
| t6q main | Policy | Medium 3 s | 1,000 | 72.3 | 25.3 | 5.5 | 0.9 |
| t6q main | v1c card rewards only | Medium 3 s | 1,000 | 66.3 | 19.5 | 2.9 | 0.7 |
| t6q main | v1b card rewards only | Medium 3 s | 1,000 | 75.4 | 27.0 | 4.4 | 1.0 |
| t6q probe | Policy | 9 s tier | 200 | 73.0 | 34.5 | 11.0 | 3.5 |
| t6q probe | Policy | 30 s tier | 200 | 90.5 | 64.0 | 30.5 | 9.5 |
| t7q | Policy | 30 s tier | 600 | 86.8 | 60.5 | 23.3 | 6.7 |
| t7q | v2 on seven kinds | 30 s tier | 600 | 80.3 | 45.7 | 12.0 | 3.0 |
| t7q | v2 on six kinds (rest sites by policy) | 30 s tier | 600 | 84.2 | 55.5 | 17.8 | 4.2 |
| Reference: human A10, five characters | Human | Human | 293,761 | 61.2 | 32.4 | 22.7 | 16.9 |

- 30 s tier vs. 9 s tier: win +6.0 points, pairs 14 vs. 2, p 0.0042.
- The main cause of the low second-final-boss win rate is the damage taken in the first boss fight (on average 52% of max HP, no healing between the two); test runs entering the second boss below 30% HP won 1/56. More solver time does not help here.

## 5. Scorer as sole decision maker: all four versions lose to the policy network (11-19 to 11-20)

- v0d (human data), v1b, v1c and v2 all failed to beat the policy network in game; twice the offline gate was passed and in-game results were still worse, showing that the offline gate does not predict in-game results.
- v2 seven-kind offline gate (48,983 runs; metric: difference in "beat the boss of the act where the decision occurs", in points):

| Kind | v2 | Policy top choice | Most-picked option overall | Verdict |
|---|---|---|---|---|
| Card reward | +4.61 [+3.96, +5.25] | +3.34 | +3.26 | Pass |
| Shop | +4.12 [+2.70, +5.58] | +4.57 | +0.19 | Pass |
| Relic | +3.51 [+2.04, +5.12] | +3.91 | +3.84 | Pass |
| Card removal | +3.39 [+0.42, +6.30] | -5.30 | -5.32 | Pass |
| Event | +1.57 [+0.87, +2.25] | +2.13 | +1.79 | Pass |
| Map | +2.57 [+1.62, +3.45] | +1.40 | +1.09 | Pass |
| Rest site | +3.55 [+2.66, +4.41] | +4.89 | +3.80 | Pass |

- Why v2 failed (facts): 75 of the scorer arm's 76 non-combat deaths came from one event, Abyssal Baths (repeatedly choosing Linger until the HP loss was fatal); handing rest sites to the scorer was harmful (Act 2 boss 84 vs. 25, p < 0.0001); median gap between the scorer's top and second choice 0.005 (scores range 0.2-0.6).

## 6. Hybrid decision tuning (11-20 to 11-22; all A10, S2 tier, 100 seeds per character, 600 pairs)

Full tables: results/experiments/<batch>/<batch>_tables.md. P = policy network only; H* = hybrid (p_min is the override threshold).

| Batch | Arm | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % | Reading |
|---|---|---|---|---|---|---|
| t8q | P | 85.8 | 60.0 | 24.5 | 5.8 | |
| t8q | Ha (six kinds, p_min 0.10) | 90.5 | 69.3 | 29.7 | 8.0 | Candidate |
| t8q | Hc (three kinds, p_min 0.10) | 87.7 | 61.0 | 27.0 | 6.5 | |
| t9q | P | 89.5 | 63.8 | 26.2 | 7.0 | |
| t9q | Ha (p_min 0.10) | 94.0 | 72.5 | 29.0 | 9.0 | Ha vs. P, two batches pooled, 1,200 pairs: 62 vs. 37, p 0.0154 |
| t9q | Hd (p_min 0.05) | 94.2 | 70.2 | 29.8 | 10.8 | New candidate |
| t10q | Hd (p_min 0.05) | 91.8 | 68.8 | 30.3 | 8.2 | Keep |
| t10q | He (p_min 0.02) | 91.3 | 69.0 | 30.5 | 6.5 | |
| t10q | Hf (p_min 0.005) | 92.7 | 69.8 | 28.3 | 7.3 | |
| s3probe | Hd, S2 30 s | 91.8 | 68.8 | 30.3 | 8.2 | |
| s3probe | Hd, S3 90 s (599 runs) | 91.8 | 70.3 | 32.7 | 8.7 | Win +0.5 points < +2.0, keep S2 |
| t11q | Hd2 (scorer v2) | 92.8 | 70.0 | 30.3 | 7.2 | |
| t11q | Hd3 (scorer v3) | 93.2 | 72.7 | 32.8 | 8.8 | Adopt v3 (point estimate) |
| t11q | Hn2 (v2 without map) | 91.3 | 68.3 | 26.3 | 6.7 | Keep map |
| t13q | B (four-head mean) | 93.5 | 72.0 | 28.3 | 9.0 | Keep |
| t13q | W3 (win head in Act 3) | 93.3 | 71.8 | 29.3 | 8.8 | |
| t13q | WA (win head throughout) | 88.5 | 68.2 | 31.7 | 9.3 | Act 2 boss significantly worse, dropped |
| t14q | B (six kinds) | 92.3 | 70.0 | 31.7 | 10.0 | Acceptance config |
| t14q | Ne (without events) | 91.8 | 70.5 | 30.8 | 9.3 | |
| t14q | Nes (without events and shop) | 92.5 | 73.0 | 31.5 | 9.5 | |

## 7. Acceptance run (acc, 11-22)

Full table: results/experiments/acc/acc_tables.md. Configuration: docs/01 section 4.

| Runs | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % | Final boss 1 win rate | Final boss 2 win rate |
|---|---|---|---|---|---|---|
| 1,200 | 92.2 | 71.5 | 31.4 | 9.6 (115 runs; 95% CI about 8.0-11.4) | 48.8% (773 runs) | 30.6% (376 runs) |

- Win % by character (200 runs each): Ironclad 24.5, Defect 12.5, Necrobinder 7.5, Regent 5.0, The Fool 5.0, Silent 3.0. By machine: machine A 11.8 (600 runs), machine B 7.3 (600 runs).
- Validity: 0 / 1,200 anomalies; 0 / 65,370 scorer fallbacks. The scorer overrode 10,192 steps (15.3% of hybrid-kind decisions).
- Conclusion: 20% not reached.

### Post-hoc finding: the two machines used different policy networks (11-23)

- Machine A's gen_solver/ckpt.pt was iteration 27025 (md5 8444bc0e); machine B's was iteration 12252 (md5 f996b378). All two-machine tests from t3 to t15q, the acceptance run and all generated data are half from each network.
- Check 1 (machine B, same seeds as t14q 300-599, only the policy file swapped, 299 pairs):

| Metric | Old network (12252) % | 27025 % | Diff | New wins : old wins | p |
|---|---|---|---|---|---|
| B1 | 94.0 | 93.6 | -0.3 | 10:11 | 1.00 |
| B2 | 65.2 | 75.9 | +10.7 | 61:29 | 0.0010 |
| B3a | 22.1 | 39.5 | +17.4 | 67:15 | <0.0001 |
| WIN | 5.7 | 16.1 | +10.4 | 38:7 | <0.0001 |

- Same-network (27025) baseline on both machines: machine A t14q B 43/300 + machine B t17q O 48/299 = 91/599 = 15.2% (95% CI about 12.5-18.3%). Inferred: about 15% on a same-network basis, about 5 points short of 20%.
- Paired arm comparisons within each test are unaffected (same machine, same network).

## 8. Extra PPO training and stop (11-22 to 11-23)

Equal-weight extra training (character mix 5:1:1:1:1:1 -> 1:1:1:1:1:1), 5 eval checkpoints, A0 win %:

| Eval iteration | Ironclad | Defect | The Fool | Regent | Necrobinder | Silent | Non-Ironclad mean (5) | Ironclad A1 / A5 / A10 |
|---|---|---|---|---|---|---|---|---|
| Baseline (21960-26640, mean of 8) | 49.9 | 31.5 | 18.5 | 16.8 | 13.7 | 5.9 | 17.3 | 54.8 / 32.3 / 0.4 |
| 27360 | 56.8 | 35.0 | 20.7 | 23.7 | 18.3 | 13.7 | 22.3 | 53.3 / 35.7 / 0.2 |
| 28080 | 47.8 | 31.7 | 22.0 | 18.3 | 15.0 | 12.0 | 19.8 | 45.7 / 30.0 / 0.0 |
| 28800 | 47.2 | 33.0 | 21.3 | 15.0 | 18.3 | 13.3 | 20.2 | 48.3 / 24.0 / 0.5 |
| 29520 | 45.8 | 37.0 | 25.7 | 22.7 | 19.0 | 12.7 | 23.4 | 50.7 / 27.3 / 0.5 |
| 30240 | 50.0 | 40.0 | 30.3 | 23.3 | 18.0 | 15.3 | 25.4 | 52.3 / 29.0 / 0.5 |
| Mean of 5 | 49.5 | 35.3 | 24.0 | 20.6 | 17.7 | 13.4 | 22.2 | 50.1 / 29.2 / 0.3 |

- Verdict PASS (non-Ironclad mean 22.2 >= 19.3).
- t16q (machine A, A10 acceptance config, 300 pairs, only the policy swapped 27025 -> 30350): win 14.3 -> 12.3 (p 0.42), Act 3 first boss 41.3 -> 35.7 (p 0.12), neither significant -> insufficient evidence that the A0 gain transfers to A10.
- On 11-23 the mix was changed to 50% of training runs at A10 (asc_gate_shares 0.5,0.0,0.5); after 750 iterations (32650-33400) training was stopped. The latest checkpoint, machine A ckpt_latest.pt (iteration 33400, md5 687cc7e9b8e5fe6ed46985313662b533), was not tested with the solver and is not in this repository.

## 9. Open-source comparison (11-30) and offline-RL study (12-01)

See docs/04_open_source_comparison.md and docs/03_course_experiment.md.
