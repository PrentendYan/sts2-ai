# 03 Course Experiment: Offline Reinforcement Learning (BC / AWR / IQL / CQL)

Date: 12-01. All training and evaluation on the dual-GPU eval machine. The evaluation criteria were pre-registered. CSVs: results/course_rl/; code: code/course_rl/; models: weights/course/; data: data/course_rl/.

## 1. Problem setting

- Data comes from our run generator: non-combat decisions are made by the "behavior policy" (our PPO policy network + uniform random exploration) and combat by the omniscient solver. Each row is one non-combat decision: visible state, candidates, actual choice, behavior-policy probability, whether it was exploration, and decision source; each run has outcomes (beat Act 1 / Act 2 / Act 3 first boss, win).
- The data is not expert demonstrations, so this is a standard offline RL setting: using only the behavior policy's logs and outcomes, can BC / AWR / IQL / CQL beat the behavior policy itself?
- Three research questions: Q1 expert (solver) thinking time vs. win rate (already available, see docs/02 section 4); Q2 can offline RL beat the behavior policy; Q3 do offline metrics and online results diverge.

## 2. Data and split

- Source: read-only copy of scorer data_v3 (r0, r1, r1h, r1h2 from both machines + machine B's r1new / r1hnew / r1h2new). Excluded: acc_ seeds, runs where combat was not played by the solver, runs that skipped the Ancient at the start of an act.
- Behavior-policy data = rows whose draft_by is policy (PPO choice), explore (exploration step) or missing (older generator); rows from the scorer / hybrid are excluded from training. In a smoke sample policy was 59% and explore 41%, so explore rows must be kept (the contrast signal for AWR/IQL and the offline gate both depend on them).
- Split by run: crc32("crs_split|" + run key) % 10 == 0 is test (10%); of the rest, crc32("v" + run key) % 10 == 0 is internal validation (early stopping); the remainder is training. Test: 9,648 runs / 315,353 rows (candidates > 1). About 2.54 million training rows.

## 3. Methods (same inputs, same network)

- Input: scorer v2 feature pipeline, encoding the "post-choice state" of each candidate, visible information only. Seven decision kinds (rest / map / event / shop / card reward / relic / card removal).
- Network: scorer v2 network SimValue (d 64, 2 self-attention layers), output 0; same parameter count for all methods.
- BC: softmax over all post-choice states within a decision, cross-entropy on the actual choice.
- AWR: V(s) fit to the return with BCE; weight min(exp((return - V(s)) / 0.5), 20) (inverse temperature 2), weighted cross-entropy.
- IQL: Q(s,a) = post-choice state, V(s) = pre-decision state; Q target = end-of-run outcome or V(next decision state), gamma 1; V uses expectile tau 0.7; policy weight min(exp(10 (Q_target - V)), 20).
- CQL (added later): discrete CQL style, Q scores all candidates, loss = BCE + 0.5 x (logsumexp - logit of the chosen option), policy = argmax Q.
- Two returns: boss = beat the boss of the act where the decision occurs (main return), win = win the run (offline only).
- Hyperparameters: AdamW lr 1e-3 OneCycle, batch 512 decisions, up to 8 policy epochs, early stopping patience 2; random seed 0.
- In game: argmax over the post-choice-state scores of the candidates; the model decides all seven kinds (including rest sites), plugged in through the --scorer_dir hook via a minimal sim_infer change (code/course_rl/sim_infer_course.diff).

## 4. Offline results (R1, test runs)

### 4.1 Agreement with the behavior policy's top choice (%, candidates > 1)

| Kind | Rows | bc | awr_boss | awr_win | iql_boss | iql_win | iql_boss_b100 |
|---|---|---|---|---|---|---|---|
| card_reward | 111700 | 81.2 | 80.9 | 81.1 | 79.7 | 81.3 | 66.5 |
| shop | 32498 | 63.2 | 63.1 | 63.5 | 62.6 | 63.6 | 51.8 |
| relic | 15121 | 86.5 | 86.3 | 86.6 | 85.7 | 86.4 | 73.9 |
| remove | 9365 | 71.0 | 70.8 | 71.0 | 68.6 | 71.1 | 9.2 |
| event | 42915 | 88.8 | 88.3 | 88.6 | 88.1 | 88.9 | 79.8 |
| map | 59529 | 80.0 | 79.7 | 80.2 | 79.8 | 80.1 | 76.9 |
| rest | 44225 | 80.8 | 81.6 | 81.2 | 83.1 | 81.9 | 76.7 |
| all | 315353 | 80.1 | 79.9 | 80.1 | 79.5 | 80.3 | 68.8 |

### 4.2 Offline gate: difference in beating the current act's boss (percentage points, [95% run-level bootstrap CI])

Definition: only uniformly random exploration rows in the test runs; difference = boss-clear rate when the random pick equals the method's top choice minus the rate when it does not.

| Kind | Rows | behavior | bc | awr_boss | awr_win | iql_boss | iql_win | iql_boss_b100 | scorer_v2_crossfit |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 33678 | +3.13 [+1.90, +4.31] | +3.08 [+1.87, +4.31] | +3.13 [+1.93, +4.37] | +2.91 [+1.70, +4.15] | +3.74 [+2.52, +4.99] | +3.22 [+1.99, +4.42] | +4.87 [+3.66, +6.09] | +5.71 [+3.75, +7.78] |
| shop | 8251 | +7.10 [+4.07, +10.04] | +5.37 [+2.68, +7.98] | +5.45 [+2.74, +8.01] | +5.99 [+3.32, +8.53] | +5.24 [+2.44, +7.85] | +5.39 [+2.77, +7.96] | +5.03 [+2.32, +7.77] | +3.93 [-0.57, +8.34] |
| relic | 4536 | +3.96 [+1.12, +7.06] | +3.47 [+0.56, +6.41] | +2.95 [+0.09, +5.87] | +3.00 [+0.02, +6.00] | +4.51 [+1.65, +7.50] | +3.38 [+0.50, +6.34] | +4.84 [+1.91, +7.86] | +6.76 [+1.81, +11.68] |
| remove | 5376 | -5.03 [-10.43, +0.50] | -8.71 [-13.76, -3.39] | -7.93 [-13.17, -2.53] | -6.74 [-12.29, -1.14] | -7.32 [-12.64, -1.81] | -7.06 [-12.21, -1.87] | +4.09 [-1.13, +9.19] | +9.82 [-0.06, +19.12] |
| event | 21495 | +1.57 [+0.23, +2.87] | +1.44 [+0.06, +2.73] | +1.21 [-0.18, +2.49] | +1.57 [+0.16, +2.87] | +0.92 [-0.44, +2.16] | +1.20 [-0.21, +2.49] | +1.64 [+0.37, +2.96] | +0.32 [-1.80, +2.50] |
| map | 17817 | +1.92 [+0.51, +3.39] | +2.23 [+0.74, +3.68] | +2.85 [+1.43, +4.31] | +1.82 [+0.40, +3.31] | +2.11 [+0.68, +3.58] | +1.69 [+0.20, +3.15] | +2.26 [+0.83, +3.75] | +2.71 [-0.32, +5.84] |
| rest | 26106 | +4.90 [+3.61, +6.13] | +4.40 [+3.10, +5.69] | +4.61 [+3.31, +5.82] | +4.39 [+3.11, +5.64] | +4.79 [+3.51, +6.08] | +4.55 [+3.30, +5.84] | +4.73 [+3.39, +5.96] | +5.27 [+2.81, +8.05] |
| all | 117259 | +2.75 [+2.17, +3.36] | +2.50 [+1.90, +3.08] | +2.61 [+2.03, +3.22] | +2.44 [+1.85, +3.02] | +2.67 [+2.08, +3.26] | +2.44 [+1.84, +3.04] | +3.26 [+2.69, +3.86] | +3.46 [+2.37, +4.56] |

- scorer_v2_crossfit has only 36,742 rows (v2 had less training data than data_v3), so its sample differs from the other columns.
- Win differences for all methods are between -0.1 and +0.2 points, with CIs mostly containing 0 (win_* columns in results/course_rl/offline_gate.csv).

## 5. Online results: in game (R2, A10, 30 s solver tier, seeds crs_0000000-0299, 300 runs per arm, 0 / 1,500 anomalies)

| Arm | Win % | Act 2 boss % | Act 3 first boss % | Act 1 boss % | Fallback-to-policy steps (shop loop guard) |
|---|---|---|---|---|---|
| beh (behavior policy top choice) | 8.00 | 70.67 | 29.33 | 93.67 | 0 |
| bc | 4.67 | 57.67 | 19.00 | 93.00 | 0 |
| awr_boss | 6.00 | 69.00 | 22.67 | 92.33 | 0 |
| iql_boss | 3.67 | 64.67 | 17.33 | 91.67 | 2 |
| scorer_v3 | 6.00 | 54.67 | 19.33 | 89.67 | 9 |

Paired exact sign test vs. beh (discordant pairs: arm wins / beh wins, two-sided p):

| Arm | Win | Act 2 boss | Act 3 first boss |
|---|---|---|---|
| bc | 8 / 18, p 0.076 | 32 / 71, p 0.0002 significant | 22 / 53, p 0.0004 significant |
| awr_boss | 14 / 20, p 0.39 | 43 / 48, p 0.68 | 27 / 47, p 0.027 significant |
| iql_boss | 3 / 16, p 0.0044 significant | 38 / 56, p 0.079 | 21 / 57, p 0.0001 significant |
| scorer_v3 | 14 / 20, p 0.39 | 43 / 91, p < 0.0001 significant | 27 / 57, p 0.0014 significant |

No method arm is significantly better than the behavior policy on any metric; 6 comparisons are significantly worse.

## 6. Additional experiments

### 6.1 Offline temperature sweep + CQL (R3)

| Model | Agreement with behavior top choice % | Gate, all kinds [95%] | Gate, card removal [95%] |
|---|---|---|---|
| Behavior top choice | - | +2.75 [+2.17, +3.36] | -5.03 [-10.43, +0.50] |
| bc | 80.1 | +2.50 [+1.90, +3.08] | -8.71 [-13.76, -3.39] |
| awr_boss (inverse temperature 2) | 79.9 | +2.61 [+2.03, +3.22] | -7.93 [-13.17, -2.53] |
| awr inverse temperature 1 | 80.1 | +2.54 [+1.97, +3.13] | -8.30 [-13.47, -2.89] |
| awr inverse temperature 3 | 79.7 | +2.79 [+2.21, +3.38] | -8.22 [-13.37, -2.89] |
| awr inverse temperature 30 | 79.7 | +2.79 [+2.19, +3.38] | -7.17 [-12.27, -1.95] |
| awr inverse temperature 100 | 79.7 | +2.67 [+2.06, +3.26] | -6.29 [-11.44, -0.93] |
| awr inverse temperature 300 | 79.6 | +2.67 [+2.09, +3.26] | -6.74 [-11.88, -1.30] |
| iql beta 1 | 80.1 | +2.46 [+1.88, +3.06] | -8.62 [-13.83, -3.08] |
| iql beta 3 | 80.3 | +2.52 [+1.92, +3.10] | -8.20 [-13.61, -2.58] |
| iql beta 10 (iql_boss) | 79.5 | +2.67 [+2.08, +3.26] | -7.32 [-12.64, -1.81] |
| iql beta 30 | 75.1 | +3.28 [+2.69, +3.87] | +0.35 [-5.16, +5.56] |
| iql beta 100 | 68.8 | +3.26 [+2.69, +3.86] | +4.09 [-1.13, +9.19] |
| iql beta 300 | 66.5 | +3.40 [+2.83, +4.01] | +3.27 [-2.18, +8.50] |
| cql_boss (alpha 0.5) | 79.7 | +2.63 [+2.06, +3.24] | -7.43 [-12.65, -1.84] |

### 6.2 Disagreement rate and advantage signal (R4)

Share of decisions that disagree with the behavior top choice (%, test rows with candidates > 1):

| Method | Card reward | Shop | Relic | Card removal | Event | Map | Rest | All |
|---|---|---|---|---|---|---|---|---|
| bc | 18.8 | 36.8 | 13.5 | 28.9 | 11.2 | 20.0 | 19.2 | 19.9 |
| awr_boss (inverse temperature 2) | 19.1 | 36.9 | 13.7 | 29.2 | 11.7 | 20.3 | 18.4 | 20.1 |
| awr inverse temperature 3 / 30 / 300 | 19.5 | 37.6-37.7 | 14.0-14.1 | 29.9-30.6 | 11.8-11.9 | 20.5 | 17.9-18.1 | 20.3-20.4 |
| iql beta 1 / 3 | 18.6-18.8 | 37.2-37.8 | 13.3-13.4 | 28.4-28.8 | 11.2-11.3 | 19.9-20.0 | 17.5-18.9 | 19.7-19.9 |
| iql beta 10 | 20.3 | 37.4 | 14.3 | 31.4 | 11.9 | 20.2 | 16.9 | 20.5 |
| iql beta 30 | 25.3 | 43.5 | 17.1 | 60.0 | 15.0 | 21.9 | 18.9 | 24.9 |
| iql beta 100 | 33.5 | 48.2 | 26.1 | 90.8 | 20.2 | 23.1 | 23.3 | 31.2 |
| iql beta 300 | 37.3 | 48.3 | 32.8 | 88.9 | 23.7 | 23.5 | 24.6 | 33.5 |
| cql_boss | 19.6 | 38.0 | 13.8 | 30.1 | 11.8 | 20.1 | 18.1 | 20.3 |

Advantage signal and weights (2.54 million training rows):

| Method | Inverse temperature | Advantage definition | A std | A 1% / 99% quantile | Mean weight | Clipped at 20 % | Effective sample ratio % | log weight range |
|---|---|---|---|---|---|---|---|---|
| awr | 1 / 2 / 3 | y - V(s) | 0.386 | -0.81 / +0.91 | 1.10 / 1.42 / 2.13 | 0 / 0 / 0 | 85.3 / 55.0 / 32.3 | 1.7 / 3.5 / 5.2 |
| awr | 30 / 100 / 300 | y - V(s) | 0.386 | same as above | 7.28 / 7.81 / 7.95 | 33.9 / 38.2 / 39.4 | 37.9 / 39.6 / 40.0 | 52 / 173 / 518 |
| iql | 1 / 3 / 10 | Q_target - V | 0.038 | -0.13 / +0.09 | 0.99 / 0.98 / 0.97 | 0 / 0 / 0.02 | 99.9 / 98.7 / 76.4 | 0.2 / 0.7 / 2.2 |
| iql | 30 / 100 / 300 | Q_target - V | 0.038 | same as above | 1.26 / 2.77 / 4.54 | 0.8 / 7.6 / 18.3 | 24.1 / 19.7 / 25.6 | 6.6 / 22 / 66 |
| awr_win / iql_win | 2 / 10 | return = win | 0.096 / 0.008 | - | 1.03 / 0.99 | 0 / 0 | 83.8 / 98.8 | 1.2 / 0.5 |

### 6.3 Additional online arms (R5, same seeds, 300 runs per arm, 0 / 1,200 anomalies)

| Arm | Win % | Act 2 boss % | Act 3 first boss % | Act 1 boss % | Shop loop guard |
|---|---|---|---|---|---|
| beh2 (behavior policy, same-batch control) | 7.67 | 72.00 | 30.00 | 93.67 | 0 |
| iql_b100 | 4.33 | 61.67 | 21.00 | 94.33 | 10 |
| awr_boss_inv3 | 4.67 | 64.00 | 21.67 | 93.00 | 1 |
| hybrid_remove | 8.67 | 72.33 | 30.33 | 93.67 | 0 |

Paired exact sign test vs. beh2 (arm wins / beh2 wins, two-sided p):

| Arm | Win | Act 2 boss | Act 3 first boss |
|---|---|---|---|
| iql_b100 | 10 / 20, p 0.099 | 38 / 69, p 0.0035 significantly worse | 32 / 59, p 0.0061 significantly worse |
| awr_boss_inv3 | 10 / 19, p 0.136 | 38 / 62, p 0.021 significantly worse | 27 / 52, p 0.0066 significantly worse |
| hybrid_remove | 5 / 2, p 0.45 | 1 / 0, p 1.0 | 4 / 3, p 1.0 |
| beh (earlier batch) | 6 / 5, p 1.0 | 2 / 6, p 0.29 | 6 / 8, p 0.79 |

- hybrid_remove is effectively unchanged: the greedy behavior policy hit only 1 card-removal decision in 300 runs because it never buys the shop removal service; the model arms each had 101-256 card-removal decisions.

## 7. Interpretation: distribution shift

1. Offline, all methods look similar to the behavior policy (gate across all kinds +2.4 to +3.4 points; behavior policy +2.75). IQL beta 100 and AWR inverse temperature 3 are best offline.
2. In game, no method is significantly better than the behavior policy, and the two best offline models (iql beta 100, awr inverse temperature 3) are significantly worse on the Act 2 / Act 3 boss metrics. Offline ranking does not match online results (Q3).
3. Causes (facts): BC itself disagrees with the behavior top choice 19.9% of the time, which is the floor set by fitting error; IQL with beta <= 10 and all AWR variants are at 19.7-20.5%, indistinguishable from BC. The std of IQL's Q - V is only 0.038 (a single decision barely changes the probability of beating the boss), so at beta 10 the weights are nearly constant and IQL degenerates to BC. Clear deviation only starts at beta 30, and the largest deviation is in card removal (90.8% disagreement at beta 100).
4. Causes (inferred): AWR's advantage A = run outcome - V(s) has std 0.39, mostly from combat luck, and has the same sign for all decisions in a run, so the weighting acts more like "selecting runs by outcome" than selecting actions; at inverse temperature 30 and above, 34-39% of rows are clipped at 20, which amounts to BC on winning runs. The more a policy departs from the behavior policy (e.g. frequent card removal), the more it enters states that the data barely covers; the offline gate only measures on the behavior policy's distribution and cannot capture this compounding error -> distribution shift.
5. Limits of the offline gate (fact, from docs/02 section 5): the scorer passed the offline gate twice and was worse in game both times; this study reproduces the same phenomenon.

## 8. File map

| Content | Location |
|---|---|
| Training / offline eval / online summary code | code/course_rl/course/{build,train,offline_eval,ingame_summary}.py |
| Pipeline scripts | code/course_rl/{pipeline,sweep}.sh (online game launch scripts are machine-specific and not included) |
| Training logs | results/course_rl/logs/*.log |
| Offline CSVs | results/course_rl/offline_*.csv, e1_*.csv, e3_*.csv; results/course_rl/offline/, offline_e1/ |
| Online CSVs | results/course_rl/main5_ingame_*.csv, e2_vs_beh*_ingame_*.csv; results/course_rl/ingame/summary*/ |
| Models | weights/course/<method>/model/best.pt (see weights/WEIGHTS.md) |
| Data | data/course_rl/ (git-lfs) |
