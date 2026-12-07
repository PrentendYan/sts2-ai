## 1. Data statistics

- Games dropped at load time: ancient skipped: g1u4_0003073_Fool_A10 1

### 1a. Game counts (complete normal games, after load-time filtering)

| Machine | Dataset | Games | Rows |
|---|---|---|---|
| Machine A | r0 | 7657 | 166128 |
| Machine A | r1 | 8927 | 306513 |
| Machine A | r1h | 161 | 5894 |
| Machine A | r1h2 | 334 | 13832 |
| Machine A | t3abl_i_all_fix | 250 | 3794 |
| Machine A | t3abl_i_card | 250 | 4524 |
| Machine A | t3abl_i_relic | 250 | 5827 |
| Machine A | t3abl_i_remove | 250 | 6253 |
| Machine A | t3abl_i_shop | 250 | 5247 |
| Machine A | t3abl_i_shop_old | 250 | 5142 |
| Machine A | t3abl_v_all_fix | 250 | 3420 |
| Machine A | t3abl_v_card | 250 | 4087 |
| Machine A | t3abl_v_event | 250 | 5357 |
| Machine A | t3abl_v_relic | 250 | 5914 |
| Machine A | t3abl_v_remove | 250 | 6322 |
| Machine A | t3abl_v_shop | 250 | 5473 |
| Machine A | t3abl_v_shop_old | 249 | 5107 |
| Machine A | t3arm_policy | 300 | 7677 |
| Machine A | t3arm_scorer_imit | 300 | 4787 |
| Machine A | t3arm_scorer_value | 300 | 4235 |
| Machine A | t4q_P | 250 | 6349 |
| Machine A | t4q_Qall | 250 | 5751 |
| Machine A | t4q_Qc | 250 | 6317 |
| Machine A | t5c_a0_S0 | 150 | 5193 |
| Machine A | t5c_a10_S0 | 250 | 7090 |
| Machine A | t5c_a10_S1 | 250 | 7744 |
| Machine A | t6q_P | 500 | 21654 |
| Machine A | t6q_Qb1 | 500 | 21921 |
| Machine A | t6q_Qc1 | 500 | 19958 |
| Machine A | t6q_S1 | 100 | 4778 |
| Machine A | t6q_S2 | 100 | 5836 |
| Machine B | r0 | 7806 | 176928 |
| Machine B | r1 | 9067 | 315147 |
| Machine B | r1h | 169 | 6142 |
| Machine B | r1h2 | 363 | 14526 |
| Machine B | t3abl_i_all_fix | 250 | 4045 |
| Machine B | t3abl_i_card | 250 | 4502 |
| Machine B | t3abl_i_relic | 250 | 5848 |
| Machine B | t3abl_i_remove | 250 | 6505 |
| Machine B | t3abl_i_shop | 250 | 5144 |
| Machine B | t3abl_i_shop_old | 250 | 5235 |
| Machine B | t3abl_v_all_fix | 250 | 3627 |
| Machine B | t3abl_v_card | 250 | 4004 |
| Machine B | t3abl_v_event | 250 | 6167 |
| Machine B | t3abl_v_relic | 250 | 5792 |
| Machine B | t3abl_v_remove | 250 | 6509 |
| Machine B | t3abl_v_shop | 250 | 5378 |
| Machine B | t3abl_v_shop_old | 250 | 5372 |
| Machine B | t3arm_policy | 300 | 7922 |
| Machine B | t3arm_scorer_imit | 300 | 5051 |
| Machine B | t3arm_scorer_value | 300 | 4390 |
| Machine B | t4q_P | 250 | 6138 |
| Machine B | t4q_Qall | 250 | 5883 |
| Machine B | t4q_Qc | 250 | 6330 |
| Machine B | t5c_a0_S0 | 150 | 5219 |
| Machine B | t5c_a10_S0 | 250 | 7097 |
| Machine B | t5c_a10_S1 | 250 | 7350 |
| Machine B | t6q_P | 500 | 21246 |
| Machine B | t6q_Qb1 | 500 | 21552 |
| Machine B | t6q_Qc1 | 500 | 19464 |
| Machine B | t6q_S1 | 100 | 4333 |
| Machine B | t6q_S2 | 100 | 5267 |

### 1b. Rows per decision type / uniform-random exploration rows / rows per Act (by dataset group, both machines combined; only r0/r1/r1h/r1h2 enter the gate)

| Dataset group | Games | Type | Rows | Uniform-random exploration rows | Act 1 rows | Act 2 rows | Act 3 rows |
|---|---|---|---|---|---|---|---|
| r0 | 15463 | card_reward | 176282 | 52467 | 120292 | 47097 | 8893 |
| r0 | 15463 | shop | 55107 | 13807 | 32045 | 18933 | 4129 |
| r0 | 15463 | relic | 24410 | 7581 | 15463 | 7266 | 1681 |
| r0 | 15463 | remove | 15754 | 9127 | 10162 | 4665 | 927 |
| r0 | 15463 | event | 71503 | 35804 | 47733 | 19476 | 4294 |
| r0 | 15463 | total | 343056 | 118786 | 225695 | 97437 | 19924 |
| r1 | 17994 | card_reward | 208349 | 62587 | 144250 | 54192 | 9907 |
| r1 | 17994 | shop | 60123 | 15152 | 34974 | 20456 | 4693 |
| r1 | 17994 | relic | 28003 | 8312 | 17994 | 8188 | 1821 |
| r1 | 17994 | remove | 17060 | 9687 | 11168 | 4879 | 1013 |
| r1 | 17994 | event | 78632 | 39238 | 53090 | 21102 | 4440 |
| r1 | 17994 | map | 132039 | 39950 | 89540 | 34916 | 7583 |
| r1 | 17994 | rest | 97454 | 57305 | 66726 | 25812 | 4916 |
| r1 | 17994 | total | 621660 | 232231 | 417742 | 169545 | 34373 |
| r1h | 330 | card_reward | 4029 | 1202 | 2673 | 1121 | 235 |
| r1h | 330 | shop | 1093 | 287 | 592 | 408 | 93 |
| r1h | 330 | relic | 544 | 171 | 330 | 169 | 45 |
| r1h | 330 | remove | 283 | 157 | 184 | 82 | 17 |
| r1h | 330 | event | 1548 | 750 | 994 | 449 | 105 |
| r1h | 330 | map | 2628 | 750 | 1692 | 769 | 167 |
| r1h | 330 | rest | 1911 | 1120 | 1268 | 540 | 103 |
| r1h | 330 | total | 12036 | 4437 | 7733 | 3538 | 765 |
| r1h2 | 697 | card_reward | 9664 | 2897 | 5767 | 2978 | 919 |
| r1h2 | 697 | shop | 2645 | 708 | 1245 | 1019 | 381 |
| r1h2 | 697 | relic | 1300 | 401 | 697 | 437 | 166 |
| r1h2 | 697 | remove | 718 | 389 | 419 | 227 | 72 |
| r1h2 | 697 | event | 3616 | 1792 | 2062 | 1120 | 434 |
| r1h2 | 697 | map | 6047 | 1827 | 3443 | 1921 | 683 |
| r1h2 | 697 | rest | 4368 | 2633 | 2577 | 1373 | 418 |
| r1h2 | 697 | total | 28358 | 10647 | 16210 | 9075 | 3073 |
| t3abl | 6499 | card_reward | 71620 | 0 | 49212 | 18256 | 4152 |
| t3abl | 6499 | shop | 21019 | 0 | 12706 | 6510 | 1803 |
| t3abl | 6499 | relic | 10083 | 0 | 6499 | 2829 | 755 |
| t3abl | 6499 | remove | 2125 | 0 | 1582 | 476 | 67 |
| t3abl | 6499 | event | 29748 | 0 | 20599 | 7224 | 1925 |
| t3abl | 6499 | total | 134595 | 0 | 90598 | 35295 | 8702 |
| t3arm | 1800 | card_reward | 17894 | 0 | 12908 | 3978 | 1008 |
| t3arm | 1800 | shop | 5176 | 0 | 3313 | 1426 | 437 |
| t3arm | 1800 | relic | 2605 | 0 | 1800 | 632 | 173 |
| t3arm | 1800 | remove | 641 | 0 | 523 | 110 | 8 |
| t3arm | 1800 | event | 7746 | 0 | 5672 | 1643 | 431 |
| t3arm | 1800 | total | 34062 | 0 | 24216 | 7789 | 2057 |
| t4q | 1500 | card_reward | 19868 | 0 | 12214 | 6207 | 1447 |
| t4q | 1500 | shop | 5861 | 0 | 3105 | 2078 | 678 |
| t4q | 1500 | relic | 2727 | 0 | 1500 | 951 | 276 |
| t4q | 1500 | remove | 207 | 0 | 84 | 91 | 32 |
| t4q | 1500 | event | 8105 | 0 | 4759 | 2610 | 736 |
| t4q | 1500 | total | 36768 | 0 | 21662 | 11937 | 3169 |
| t5c | 1300 | card_reward | 21591 | 0 | 10987 | 7469 | 3135 |
| t5c | 1300 | shop | 7057 | 0 | 2935 | 2645 | 1477 |
| t5c | 1300 | relic | 2864 | 0 | 1300 | 1026 | 538 |
| t5c | 1300 | remove | 4 | 0 | 4 | 0 | 0 |
| t5c | 1300 | event | 8177 | 0 | 3814 | 2925 | 1438 |
| t5c | 1300 | total | 39693 | 0 | 19040 | 14065 | 6588 |
| t6q | 3400 | card_reward | 50187 | 0 | 28367 | 16701 | 5119 |
| t6q | 3400 | shop | 15195 | 0 | 6989 | 5955 | 2251 |
| t6q | 3400 | relic | 6782 | 0 | 3400 | 2467 | 915 |
| t6q | 3400 | remove | 3 | 0 | 3 | 0 | 0 |
| t6q | 3400 | event | 19497 | 0 | 10275 | 6776 | 2446 |
| t6q | 3400 | map | 31178 | 0 | 16595 | 10736 | 3847 |
| t6q | 3400 | rest | 23167 | 0 | 13233 | 7499 | 2435 |
| t6q | 3400 | total | 146009 | 0 | 78862 | 50134 | 17013 |

### 1c. Gate-eligible rows (exploration datasets, uniform-random exploration with > 1 candidate) per Act / of which rows from 30 s tier games

| Type | Act 1 | Act 2 | Act 3 | Total | 30 s tier games |
|---|---|---|---|---|---|
| card_reward | 81596 | 31604 | 5953 | 119153 | 2897 |
| shop | 15290 | 11706 | 2958 | 29954 | 708 |
| relic | 10493 | 4829 | 1143 | 16465 | 401 |
| remove | 12342 | 5755 | 1263 | 19360 | 389 |
| event | 51826 | 21154 | 4604 | 77584 | 1792 |
| map | 28565 | 11370 | 2592 | 42527 | 1827 |
| rest | 41506 | 16358 | 3194 | 61058 | 2633 |

### 1d. Outcome rates (%%, exploration datasets)

| Dataset group | Ascension | Games | Beat Act 1 boss | Act 2 boss | Act 3 first boss | Win | Mean floor reached |
|---|---|---|---|---|---|---|---|
| r0 | 0 | 1521 | 65.8 | 21.4 | 3.2 | 3.2 | 30.3 |
| r0 | 5 | 3054 | 64.0 | 22.2 | 2.9 | 2.9 | 29.7 |
| r0 | 10 | 10888 | 39.6 | 6.2 | 0.4 | 0.0 | 22.5 |
| r0 | all | 15463 | 47.0 | 10.9 | 1.2 | 0.9 | 24.7 |
| r1 | 0 | 1765 | 68.7 | 23.5 | 2.7 | 2.7 | 31.7 |
| r1 | 5 | 3549 | 63.4 | 20.9 | 2.7 | 2.7 | 29.9 |
| r1 | 10 | 12680 | 37.3 | 5.2 | 0.3 | 0.0 | 22.1 |
| r1 | all | 17994 | 45.5 | 10.1 | 1.0 | 0.8 | 24.6 |
| r1h | 10 | 330 | 51.2 | 13.6 | 0.9 | 0.0 | 26.2 |
| r1h | all | 330 | 51.2 | 13.6 | 0.9 | 0.0 | 26.2 |
| r1h2 | 10 | 697 | 62.7 | 23.8 | 3.0 | 0.6 | 29.3 |
| r1h2 | all | 697 | 62.7 | 23.8 | 3.0 | 0.6 | 29.3 |

### 1e. Solver tier (games)

| Dataset group | Tier | Budget ms | Games |
|---|---|---|---|
| r0 | Medium | 3000 | 15463 |
| r1 | Medium | 3000 | 17994 |
| r1h | VeryHigh | 9000 | 330 |
| r1h2 | VeryHigh | 30000 | 697 |
| t3abl | Medium | 3000 | 6499 |
| t3arm | Medium | 3000 | 1800 |
| t4q | Medium | 3000 | 1500 |
| t5c | Medium | 3000 | 800 |
| t5c | VeryHigh | 9000 | 500 |
| t6q | Medium | 3000 | 3000 |
| t6q | VeryHigh | 9000 | 200 |
| t6q | VeryHigh | 30000 | 200 |

- Act-start ancient-bypass steps blocked by the generator (ancient_bypass_blocked, not skips; recorded only by generators after 747a89f): r1 10009, r1h 214, r1h2 603, t6q 3382

## 2. Model

- Architecture: v1b architecture (element set + 2 self-attention layers, no cross features, no Act weighting), embeddings for seven decision types; 49 scalars = 21 from v1b + 2 solver tier (profile value Low 0 / Medium 1/3 / High 2/3 / VeryHigh 1, budget ms / 30000) + 26 map path features (0 for non-map decisions). Parameters 176389; vocabulary 1297; training rows 1396237 (exploration datasets 1005110, small tests 391127).
- Training: AdamW lr 2e-3 OneCycle, batch 512, at most 14 epochs, internal validation (10% of games within the training fold) with early stopping patience 3; device cuda; unweighted.
- Cross-fit held-out (all exploration dataset rows, five folds pooled, post-choice state of the chosen option): b1 AUC 0.897, b2 AUC 0.873, b3a AUC 0.842, win AUC 0.865; floor reached MAE 6.80; current-Act boss AUC by Act: Act 1 0.794, Act 2 0.830, Act 3 0.746
- Epochs / best internal validation loss per fold: fold0 5 epochs 1.0389; fold1 4 epochs 1.0225; fold2 4 epochs 1.0036; fold3 5 epochs 1.0394; fold4 5 epochs 1.0572

## 3. Offline gate (only uniform-random exploration rows with > 1 candidate from exploration datasets r0/r1/r1h/r1h2, five-fold cross-fit by game; diff = (random pick equals the method's top choice) - (not equal), in percentage points; game-level bootstrap 2000 resamples; metric = beat the boss of the decision's Act; per type: diff > 0 and CI excludes 0 -> pass)

### 3a. Seven types x scorer v2 / two baselines, all games, all Acts

| Type | Rows (games) | Scorer v2 diff (pts) [95% CI] | Verdict | Policy top choice diff [CI] (rows) | Global highest pick-rate option diff [CI] | v2 - policy (pts) |
|---|---|---|---|---|---|---|
| card_reward | 119153 (32767) | +4.61 [+3.96, +5.25] | pass | +3.34 [+2.69, +3.99] (119153) | +3.26 [+2.61, +3.91] | +1.27 |
| shop | 29954 (16970) | +4.12 [+2.70, +5.58] | pass | +4.57 [+2.98, +6.05] (29954) | +0.19 [-1.16, +1.50] | -0.45 |
| relic | 16465 (14476) | +3.51 [+2.04, +5.12] | pass | +3.91 [+2.42, +5.51] (16465) | +3.84 [+2.33, +5.43] | -0.40 |
| remove | 19360 (15956) | +3.39 [+0.42, +6.30] | pass | -5.30 [-8.13, -2.44] (19360) | -5.32 [-8.12, -2.56] | +8.69 |
| event | 77584 (29810) | +1.57 [+0.87, +2.25] | pass | +2.13 [+1.40, +2.78] (77584) | +1.79 [+1.10, +2.43] | -0.55 |
| map | 42527 (16352) | +2.57 [+1.62, +3.45] | pass | +1.40 [+0.47, +2.33] (42527) | +1.09 [+0.15, +2.00] | +1.17 |
| rest | 61058 (16428) | +3.55 [+2.66, +4.41] | pass | +4.89 [+4.08, +5.71] (61058) | +3.80 [+2.88, +4.70] | -1.35 |

### 3b. Same as above, 30 s tier games only (VeryHigh / 30000 ms, r1h2; same cross-fit scores, small sample, report only)

| Type | Rows (games) | Scorer v2 diff (pts) [95% CI] | Verdict | Policy top choice diff [CI] (rows) | Global highest pick-rate option diff [CI] | v2 - policy (pts) |
|---|---|---|---|---|---|---|
| card_reward | 2897 (670) | +5.15 [+1.11, +9.33] | report only | +4.77 [+0.67, +8.94] (2897) | +2.87 [-1.26, +6.99] | +0.38 |
| shop | 708 (370) | +1.59 [-7.12, +10.60] | report only | +5.48 [-6.22, +16.75] (708) | -5.30 [-15.88, +4.44] | -3.89 |
| relic | 401 (341) | -0.84 [-11.31, +10.17] | report only | +7.12 [-3.14, +17.32] (401) | +12.72 [+2.66, +23.18] | -7.96 |
| remove | 389 (328) | +21.24 [-3.60, +42.75] | report only | -3.77 [-26.91, +17.54] (389) | -27.89 [-46.61, -8.56] | +25.00 |
| event | 1792 (627) | +1.98 [-2.61, +6.86] | report only | +5.11 [+0.64, +9.88] (1792) | +5.50 [+0.94, +9.95] | -3.14 |
| map | 1827 (618) | +7.36 [+2.78, +12.01] | report only | +5.33 [+0.53, +9.99] (1827) | +4.42 [-0.23, +8.86] | +2.04 |
| rest | 2633 (621) | +7.00 [+2.42, +11.40] | report only | +8.15 [+3.79, +12.49] (2633) | +7.63 [+3.11, +12.18] | -1.15 |

### 3c-Act 1. Same as 3a, Act 1 rows only (report only)

| Type | Rows (games) | Scorer v2 diff (pts) [95% CI] | Verdict | Policy top choice diff [CI] (rows) | Global highest pick-rate option diff [CI] | v2 - policy (pts) |
|---|---|---|---|---|---|---|
| card_reward | 81596 (31902) | +5.70 [+4.93, +6.45] | report only | +3.95 [+3.15, +4.77] (81596) | +3.83 [+3.01, +4.65] | +1.75 |
| shop | 15290 (11395) | +4.13 [+2.16, +6.17] | report only | +1.29 [-0.81, +3.32] (15290) | -0.25 [-2.21, +1.76] | +2.83 |
| relic | 10493 (10493) | +1.92 [-0.04, +3.91] | report only | +2.86 [+0.78, +4.83] (10493) | +2.74 [+0.71, +4.66] | -0.94 |
| remove | 12342 (11786) | -0.32 [-3.69, +2.94] | report only | -9.73 [-13.20, -6.44] (12342) | -9.22 [-12.55, -5.98] | +9.41 |
| event | 51826 (27203) | +1.90 [+1.01, +2.70] | report only | +2.73 [+1.80, +3.63] (51826) | +2.18 [+1.25, +3.04] | -0.83 |
| map | 28565 (15031) | +2.35 [+1.16, +3.50] | report only | +1.38 [+0.22, +2.53] (28565) | +1.60 [+0.43, +2.74] | +0.97 |
| rest | 41506 (15690) | +3.67 [+2.58, +4.85] | report only | +5.30 [+4.30, +6.34] (41506) | +4.03 [+2.94, +5.21] | -1.63 |

### 3c-Act 2+. Same as 3a, Act 2 and later rows only (report only)

| Type | Rows (games) | Scorer v2 diff (pts) [95% CI] | Verdict | Policy top choice diff [CI] (rows) | Global highest pick-rate option diff [CI] | v2 - policy (pts) |
|---|---|---|---|---|---|---|
| card_reward | 37557 (14275) | +2.38 [+1.37, +3.37] | report only | +1.50 [+0.51, +2.54] (37557) | +1.87 [+0.83, +2.90] | +0.87 |
| shop | 14664 (8288) | +1.21 [-0.62, +3.02] | report only | +1.84 [-0.33, +3.90] (14664) | -1.37 [-3.17, +0.41] | -0.63 |
| relic | 5972 (5666) | +6.62 [+4.51, +8.68] | report only | +5.41 [+3.24, +7.70] (5972) | +6.04 [+3.84, +8.17] | +1.21 |
| remove | 7018 (6242) | +4.86 [-0.12, +9.79] | report only | -2.97 [-7.61, +1.92] (7018) | -3.78 [-8.20, +0.71] | +7.83 |
| event | 25758 (12438) | +1.31 [+0.29, +2.32] | report only | +1.47 [+0.39, +2.51] (25758) | +1.65 [+0.58, +2.68] | -0.16 |
| map | 13962 (6738) | +2.77 [+1.35, +4.14] | report only | +1.35 [+0.04, +2.77] (13962) | -0.05 [-1.41, +1.33] | +1.42 |
| rest | 19552 (6707) | +2.75 [+1.36, +4.17] | report only | +2.87 [+1.56, +4.24] (19552) | +2.85 [+1.38, +4.30] | -0.13 |

### 3d. Scorer v2 details (all games, all Acts)

| Type | Rows (games) | Equal / not equal | Beat current-Act boss: equal % / not equal % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 119153 (32767) | 29929 / 89224 | 45.2 / 40.6 | +4.61 [+3.96, +5.25] | pass | +3.57 [+2.93, +4.21] | +3.98 [+3.35, +4.60] | +1.03 [+0.88, +1.19] |
| shop | 29954 (16970) | 5265 / 24689 | 39.5 / 35.4 | +4.12 [+2.70, +5.58] | pass | +4.95 [+2.84, +7.14] | -0.43 [-1.72, +0.90] | -0.26 [-0.61, +0.10] |
| relic | 16465 (14476) | 5483 / 10982 | 37.6 / 34.1 | +3.51 [+2.04, +5.12] | pass | +2.30 [+1.00, +3.65] | +1.48 [-0.09, +3.03] | +0.87 [+0.49, +1.27] |
| remove | 19360 (15956) | 1273 / 18087 | 45.2 / 41.9 | +3.39 [+0.42, +6.30] | pass | +2.64 [-1.11, +6.56] | -4.55 [-7.13, -1.81] | -1.21 [-1.88, -0.51] |
| event | 77584 (29810) | 32138 / 45446 | 39.8 / 38.2 | +1.57 [+0.87, +2.25] | pass | +0.72 [+0.01, +1.39] | +1.54 [+0.86, +2.22] | +0.43 [+0.26, +0.61] |
| map | 42527 (16352) | 19421 / 23106 | 41.1 / 38.5 | +2.57 [+1.62, +3.45] | pass | +1.22 [+0.54, +1.86] | +1.40 [+0.50, +2.32] | +0.62 [+0.39, +0.85] |
| rest | 61058 (16428) | 19622 / 41436 | 44.7 / 41.2 | +3.55 [+2.66, +4.41] | pass | +2.26 [+0.91, +3.51] | +2.17 [+1.29, +3.04] | +0.44 [+0.22, +0.65] |

### 3e-Machine A. Scorer v2, Machine A only (report only)

| Type | Rows (games) | Equal / not equal | Beat current-Act boss: equal % / not equal % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 58377 (16235) | 14516 / 43861 | 44.4 / 39.3 | +5.09 [+4.15, +5.97] | report only | +3.48 [+2.54, +4.38] | +4.26 [+3.34, +5.16] | +1.10 [+0.86, +1.33] |
| shop | 13897 (8061) | 2442 / 11455 | 38.7 / 33.8 | +4.86 [+2.85, +7.14] | report only | +5.17 [+2.22, +8.17] | -0.80 [-2.76, +1.24] | -0.18 [-0.70, +0.32] |
| relic | 8076 (7119) | 2694 / 5382 | 37.0 / 33.0 | +3.99 [+1.67, +6.19] | report only | +2.69 [+0.77, +4.52] | +2.71 [+0.46, +4.99] | +1.07 [+0.50, +1.66] |
| remove | 9355 (7768) | 640 / 8715 | 43.3 / 40.1 | +3.14 [-0.73, +7.30] | report only | +4.18 [-0.82, +9.82] | -3.69 [-7.39, +0.34] | -0.85 [-1.85, +0.17] |
| event | 37783 (14698) | 15675 / 22108 | 38.3 / 37.2 | +1.09 [+0.07, +2.06] | report only | +0.61 [-0.38, +1.66] | +1.46 [+0.49, +2.45] | +0.38 [+0.15, +0.61] |
| map | 20978 (8117) | 9678 / 11300 | 40.5 / 38.1 | +2.40 [+1.09, +3.76] | report only | +1.41 [+0.42, +2.43] | +1.41 [+0.01, +2.70] | +0.60 [+0.27, +0.92] |
| rest | 30490 (8150) | 9658 / 20832 | 44.0 / 40.9 | +3.17 [+1.90, +4.47] | report only | +2.46 [+0.64, +4.31] | +1.75 [+0.49, +2.96] | +0.25 [-0.06, +0.56] |

### 3e-Machine B. Scorer v2, Machine B only (report only)

| Type | Rows (games) | Equal / not equal | Beat current-Act boss: equal % / not equal % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 60776 (16532) | 15413 / 45363 | 46.0 / 41.8 | +4.13 [+3.20, +4.98] | report only | +3.65 [+2.71, +4.56] | +3.68 [+2.72, +4.53] | +0.96 [+0.72, +1.17] |
| shop | 16057 (8909) | 2823 / 13234 | 40.2 / 36.8 | +3.48 [+1.35, +5.46] | report only | +4.76 [+1.95, +7.62] | -0.10 [-1.97, +1.58] | -0.32 [-0.79, +0.14] |
| relic | 8389 (7357) | 2789 / 5600 | 38.1 / 35.1 | +3.04 [+0.92, +5.23] | report only | +1.93 [+0.20, +3.72] | +0.30 [-1.80, +2.50] | +0.68 [+0.15, +1.23] |
| remove | 10005 (8188) | 633 / 9372 | 47.2 / 43.5 | +3.78 [-0.16, +7.81] | report only | +1.21 [-3.75, +6.41] | -5.27 [-9.11, -1.29] | -1.54 [-2.51, -0.52] |
| event | 39801 (15112) | 16463 / 23338 | 41.2 / 39.1 | +2.04 [+1.03, +2.99] | report only | +0.82 [-0.16, +1.71] | +1.61 [+0.69, +2.54] | +0.49 [+0.25, +0.73] |
| map | 21549 (8235) | 9743 / 11806 | 41.7 / 39.0 | +2.77 [+1.48, +4.04] | report only | +1.03 [+0.12, +1.98] | +1.45 [+0.27, +2.68] | +0.66 [+0.35, +0.99] |
| rest | 30568 (8278) | 9964 / 20604 | 45.4 / 41.5 | +3.90 [+2.60, +5.17] | report only | +2.06 [+0.25, +3.87] | +2.54 [+1.31, +3.69] | +0.61 [+0.30, +0.90] |

## 4. Full-data model

- out/model: parameters 176389, epochs 4, internal validation games (used only for early stopping, optimistic) exploration dataset row AUC {"b1": 0.9051, "b2": 0.8781, "b3a": 0.8496, "win": 0.8778, "floors_mae": 7.564, "rows": 99435}

## 5. Deck sensitivity and behavior (report only, v2 full-data model, r0 card reward rows)

### 4a. Score delta of same-type cards in low / high attack-count decks

Score = mean probability over four milestones; delta = score(take this card) - score(skip); grouped by tercile of attack-card share within the Act, low = bottom third, high = top third; all r0 card reward rows, full-data model.

| Act | Candidate card type | Low attack share: rows, mean delta | High attack share: rows, mean delta | High - low |
|---|---|---|---|---|
| 1 | Attack | 55436, +0.0076 | 61812, +0.0071 | -0.0005 |
| 1 | Skill | 56642, -0.0087 | 50025, -0.0099 | -0.0011 |
| 1 | Power | 13922, -0.0059 | 16032, -0.0003 | +0.0056 |
| 2 | Attack | 25058, -0.0001 | 23398, -0.0005 | -0.0004 |
| 2 | Skill | 24404, -0.0059 | 18756, -0.0063 | -0.0004 |
| 2 | Power | 6476, -0.0037 | 5657, -0.0028 | +0.0009 |
| 3 | Attack | 4345, -0.0004 | 4523, -0.0004 | -0.0000 |
| 3 | Skill | 3967, -0.0020 | 3485, -0.0019 | +0.0000 |
| 3 | Power | 1051, -0.0016 | 920, -0.0014 | +0.0002 |

Act 1, 10 most frequent attack cards (same card, low / high attack-share decks):

| Card | Low: rows, mean delta | High: rows, mean delta | High - low |
|---|---|---|---|
| CARD.BOW_SMACK | 233, -0.0028 | 1888, -0.0037 | -0.0009 |
| CARD.ARROW_STAB | 244, -0.0031 | 1877, -0.0040 | -0.0008 |
| CARD.QUICK_SHOT | 260, +0.0017 | 1833, +0.0017 | -0.0001 |
| CARD.SORROWFUL_STRIKE | 243, -0.0010 | 1840, -0.0025 | -0.0015 |
| CARD.WAH_TOUCH | 239, +0.0343 | 1842, +0.0324 | -0.0019 |
| CARD.KI_HOP | 233, +0.0001 | 1838, -0.0009 | -0.0010 |
| CARD.MOURNING_BLOW | 247, -0.0032 | 1822, -0.0047 | -0.0015 |
| CARD.KI_WHIP | 255, -0.0087 | 1805, -0.0105 | -0.0018 |
| CARD.HEAVY_SHOT | 268, +0.0069 | 1789, +0.0079 | +0.0010 |
| CARD.WAH_HAMMER | 263, +0.0317 | 1783, +0.0298 | -0.0019 |

### 4b. Skip option by Act (all r0 card reward rows)

| Act | Rows | Model top choice = skip % | Mean [score(skip) - best card score] | Policy top choice = skip % | Actual skip % |
|---|---|---|---|---|---|
| 1 | 119890 | 15.3 | -0.0208 | 15.6 | 18.2 |
| 2 | 46798 | 29.1 | -0.0042 | 17.2 | 19.6 |
| 3 | 8887 | 29.6 | -0.0012 | 11.3 | 15.6 |

### 4c. Per character, Act 1 first 5 floors: model top-10 first-choice cards and skip rate vs policy top choice (r0 card reward rows, count as top choice in parentheses)

- Ironclad (5403 rows): model skip 18.4%, policy skip 9.7%
  - Model top 10: PERFECTED_STRIKE (484), SWORD_BOOMERANG (363), TWIN_STRIKE (356), POMMEL_STRIKE (331), MOLTEN_FIST (297), SETUP_STRIKE (212), THUNDERCLAP (183), TAUNT (171), UPPERCUT (144), RAMPAGE (140)
  - Policy top 10: PERFECTED_STRIKE (487), ANGER (443), TWIN_STRIKE (370), POMMEL_STRIKE (356), SETUP_STRIKE (285), TAUNT (270), IRON_WAVE (196), SHRUG_IT_OFF (183), MOLTEN_FIST (183), FIGHT_ME (127)
- Silent (5467 rows): model skip 12.2%, policy skip 16.2%
  - Model top 10: DEADLY_POISON (498), POISONED_STAB (403), SNAKEBITE (384), FLICK_FLACK (364), DAGGER_THROW (256), SUCKER_PUNCH (236), BOUNCING_FLASK (167), SLICE (160), NOXIOUS_FUMES (151), FINISHER (132)
  - Policy top 10: SLICE (433), POISONED_STAB (429), CLOAK_AND_DAGGER (384), SUCKER_PUNCH (282), LEADING_STRIKE (280), SNAKEBITE (250), PREDATOR (240), DAGGER_SPRAY (218), BACKSTAB (179), ECHOING_SLASH (157)
- Defect (5481 rows): model skip 24.0%, policy skip 9.3%
  - Model top 10: BALL_LIGHTNING (470), LIGHTNING_ROD (408), UPROAR (389), BEAM_CELL (328), COLD_SNAP (288), LEAP (234), GO_FOR_THE_EYES (197), SHADOW_SHIELD (167), NULL (160), BARRAGE (156)
  - Policy top 10: UPROAR (430), BEAM_CELL (381), BALL_LIGHTNING (375), LIGHTNING_ROD (374), GO_FOR_THE_EYES (373), COLD_SNAP (351), GUNK_UP (285), MOMENTUM_STRIKE (200), FOCUSED_STRIKE (155), BOOT_SEQUENCE (122)
- Regent (5475 rows): model skip 20.6%, policy skip 13.8%
  - Model top 10: SOLAR_STRIKE (416), WROUGHT_IN_WAR (416), CELESTIAL_MIGHT (383), COLLISION_COURSE (275), GUIDING_STAR (226), CRUSH_UNDER (216), KINGLY_KICK (169), FURNACE (164), GAMMA_BLAST (160), BULWARK (158)
  - Policy top 10: KNOW_THY_PLACE (445), COLLISION_COURSE (400), CELESTIAL_MIGHT (360), SOLAR_STRIKE (315), WROUGHT_IN_WAR (261), CRUSH_UNDER (252), GUIDING_STAR (247), GATHER_LIGHT (237), PATTER (183), PHOTON_CUT (180)
- Necrobinder (5482 rows): model skip 8.9%, policy skip 9.1%
  - Model top 10: REAP (447), DRAIN_POWER (414), DEFY (332), FEAR (312), DEFILE (295), BLIGHT_STRIKE (279), POKE (173), HIGH_FIVE (163), MELANCHOLY (161), LETHALITY (160)
  - Policy top 10: DEFILE (443), FEAR (402), DEFY (394), POKE (362), REAP (345), REAVE (251), DRAIN_POWER (245), INVOKE (186), LETHALITY (164), PUTREFY (154)
- Fool (11139 rows): model skip 12.7%, policy skip 12.5%
  - Model top 10: WAH_TOUCH (936), WAH_HAMMER (903), CHO_READY (638), CHO_BARBS (599), HEAVY_SHOT (573), CHO_FIRM (469), QUICK_SHOT (348), BLOSSOM_SHOT (329), HOBBLING_SHOT (314), BRACE (299)
  - Policy top 10: WAH_TOUCH (1007), WAH_HAMMER (842), KI_WHIP (841), CHO_BARBS (779), MOURNING_BLOW (671), ARROW_STAB (512), QUICK_SHOT (424), WAH_SWEEP (422), CHO_FIRM (389), WAH_KI (292)

### 4d. Per character, Act 2: model top-10 first-choice cards and skip rate vs policy top choice (r0 card reward rows, count as top choice in parentheses)

- Ironclad (9674 rows): model skip 25.1%, policy skip 14.7%
  - Model top 10: PERFECTED_STRIKE (683), SWORD_BOOMERANG (654), POMMEL_STRIKE (529), TWIN_STRIKE (492), MOLTEN_FIST (462), STAMPEDE (274), FIGHT_ME (255), UPPERCUT (249), BLUDGEON (243), STOMP (205)
  - Policy top 10: PERFECTED_STRIKE (738), ANGER (642), TAUNT (567), TWIN_STRIKE (507), POMMEL_STRIKE (495), SHRUG_IT_OFF (382), SETUP_STRIKE (358), IRON_WAVE (280), MOLTEN_FIST (259), FIGHT_ME (240)
- Silent (3528 rows): model skip 24.7%, policy skip 17.5%
  - Model top 10: DEADLY_POISON (281), SNAKEBITE (247), POISONED_STAB (237), FLICK_FLACK (205), SUCKER_PUNCH (137), NOXIOUS_FUMES (109), BOUNCING_FLASK (104), BUBBLE_BUBBLE (91), LEG_SWEEP (82), MEMENTO_MORI (79)
  - Policy top 10: POISONED_STAB (232), CLOAK_AND_DAGGER (229), SLICE (215), LEADING_STRIKE (176), SUCKER_PUNCH (175), SNAKEBITE (173), DODGE_AND_ROLL (151), DAGGER_SPRAY (129), PREDATOR (103), ECHOING_SLASH (90)
- Defect (10228 rows): model skip 33.2%, policy skip 13.7%
  - Model top 10: UPROAR (720), BEAM_CELL (619), BALL_LIGHTNING (612), GO_FOR_THE_EYES (457), LEAP (338), REFRACT (312), COLD_SNAP (300), SHADOW_SHIELD (278), LIGHTNING_ROD (273), GLACIER (253)
  - Policy top 10: UPROAR (669), BEAM_CELL (663), COLD_SNAP (648), GO_FOR_THE_EYES (643), LIGHTNING_ROD (596), BALL_LIGHTNING (430), GUNK_UP (382), MOMENTUM_STRIKE (347), CHARGE_BATTERY (300), BULK_UP (247)
- Regent (6775 rows): model skip 27.1%, policy skip 16.4%
  - Model top 10: SOLAR_STRIKE (470), CELESTIAL_MIGHT (452), WROUGHT_IN_WAR (386), COLLISION_COURSE (333), CRUSH_UNDER (246), GATHER_LIGHT (236), GUIDING_STAR (216), KNOCKOUT_BLOW (193), GAMMA_BLAST (186), KINGLY_KICK (182)
  - Policy top 10: KNOW_THY_PLACE (517), SOLAR_STRIKE (407), COLLISION_COURSE (399), GATHER_LIGHT (378), GUIDING_STAR (336), CELESTIAL_MIGHT (309), WROUGHT_IN_WAR (307), PATTER (247), CRUSH_UNDER (222), GLITTERSTREAM (207)
- Necrobinder (4479 rows): model skip 26.6%, policy skip 16.5%
  - Model top 10: REAP (355), DEFY (249), DEFILE (237), BLIGHT_STRIKE (187), DRAIN_POWER (171), FEAR (163), HIGH_FIVE (126), LETHALITY (120), SLEIGHT_OF_FLESH (118), MELANCHOLY (117)
  - Policy top 10: DEFY (298), DEFILE (273), FEAR (273), REAP (261), POKE (224), INVOKE (169), DRAIN_POWER (154), LETHALITY (126), REAVE (111), AFTERLIFE (110)
- Fool (12114 rows): model skip 32.2%, policy skip 22.9%
  - Model top 10: WAH_TOUCH (828), WAH_HAMMER (818), HEAVY_SHOT (413), CHO_FIRM (407), CHO_READY (355), WAH_BLAST (343), HOBBLING_SHOT (335), BRACE (319), BLOSSOM_SHOT (318), RAPID_SHOT (298)
  - Policy top 10: WAH_TOUCH (898), KI_WHIP (809), WAH_HAMMER (765), CHO_BARBS (710), MOURNING_BLOW (661), ARROW_STAB (567), WAH_CHO (322), WAH_KI (307), WAH_SWEEP (267), CHO_FIRM (262)
