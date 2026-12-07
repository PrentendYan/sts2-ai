## 1. Data statistics

- Games dropped at load time: ancient skipped: g1u4_0003073_Fool_A10 1

### 1a. Game counts (complete, normal games)

| Machine | Dataset | Games | Rows |
|---|---|---|---|
| Training machine A | r0 | 7253 | 157052 |
| Training machine A | t3abl_i_all_fix | 250 | 3794 |
| Training machine A | t3abl_i_card | 250 | 4524 |
| Training machine A | t3abl_i_relic | 250 | 5827 |
| Training machine A | t3abl_i_remove | 250 | 6253 |
| Training machine A | t3abl_i_shop | 250 | 5247 |
| Training machine A | t3abl_i_shop_old | 250 | 5142 |
| Training machine A | t3abl_v_all_fix | 250 | 3420 |
| Training machine A | t3abl_v_card | 250 | 4087 |
| Training machine A | t3abl_v_event | 250 | 5357 |
| Training machine A | t3abl_v_relic | 250 | 5914 |
| Training machine A | t3abl_v_remove | 250 | 6322 |
| Training machine A | t3abl_v_shop | 250 | 5473 |
| Training machine A | t3abl_v_shop_old | 249 | 5107 |
| Training machine A | t3arm_policy | 300 | 7677 |
| Training machine A | t3arm_scorer_imit | 300 | 4787 |
| Training machine A | t3arm_scorer_value | 300 | 4235 |
| Training machine A | t4q_P | 250 | 6349 |
| Training machine A | t4q_Qall | 250 | 5751 |
| Training machine A | t4q_Qc | 250 | 6317 |
| Training machine A | t5c_a0_S0 | 150 | 5193 |
| Training machine A | t5c_a10_S0 | 250 | 7090 |
| Training machine A | t5c_a10_S1 | 250 | 7744 |
| Training machine B | r0 | 7400 | 167737 |
| Training machine B | t3abl_i_all_fix | 250 | 4045 |
| Training machine B | t3abl_i_card | 250 | 4502 |
| Training machine B | t3abl_i_relic | 250 | 5848 |
| Training machine B | t3abl_i_remove | 250 | 6505 |
| Training machine B | t3abl_i_shop | 250 | 5144 |
| Training machine B | t3abl_i_shop_old | 250 | 5235 |
| Training machine B | t3abl_v_all_fix | 250 | 3627 |
| Training machine B | t3abl_v_card | 250 | 4004 |
| Training machine B | t3abl_v_event | 250 | 6167 |
| Training machine B | t3abl_v_relic | 250 | 5792 |
| Training machine B | t3abl_v_remove | 250 | 6509 |
| Training machine B | t3abl_v_shop | 250 | 5378 |
| Training machine B | t3abl_v_shop_old | 250 | 5372 |
| Training machine B | t3arm_policy | 300 | 7922 |
| Training machine B | t3arm_scorer_imit | 300 | 5051 |
| Training machine B | t3arm_scorer_value | 300 | 4390 |
| Training machine B | t4q_P | 250 | 6138 |
| Training machine B | t4q_Qall | 250 | 5883 |
| Training machine B | t4q_Qc | 250 | 6330 |
| Training machine B | t5c_a0_S0 | 150 | 5219 |
| Training machine B | t5c_a10_S0 | 250 | 7097 |
| Training machine B | t5c_a10_S1 | 250 | 7350 |

### 1b. r0 games per character per Ascension

| Machine | Character | A0 | A5 | A10 | Total |
|---|---|---|---|---|---|
| Training machine A | Ironclad | 95 | 175 | 704 | 974 |
| Training machine A | Silent | 104 | 209 | 709 | 1022 |
| Training machine A | Defect | 99 | 190 | 736 | 1025 |
| Training machine A | Regent | 106 | 214 | 751 | 1071 |
| Training machine A | Necrobinder | 98 | 223 | 735 | 1056 |
| Training machine A | Fool | 192 | 408 | 1505 | 2105 |
| Training machine B | Ironclad | 110 | 216 | 732 | 1058 |
| Training machine B | Silent | 110 | 208 | 741 | 1059 |
| Training machine B | Defect | 110 | 208 | 749 | 1067 |
| Training machine B | Regent | 80 | 223 | 729 | 1032 |
| Training machine B | Necrobinder | 107 | 218 | 707 | 1032 |
| Training machine B | Fool | 223 | 393 | 1536 | 2152 |

### 1c. r0 rows per decision type / uniform-random exploration rows (usable by the gate)

| Machine | Type | Rows | Uniform-random exploration | Forced card-removal service (shop, excluded from gate) | Uniform exploration share |
|---|---|---|---|---|---|
| Training machine A | card_reward | 81140 | 24201 | 0 | 0.298 |
| Training machine A | shop | 24836 | 5929 | 6793 | 0.239 |
| Training machine A | relic | 11208 | 3476 | 0 | 0.310 |
| Training machine A | remove | 7194 | 4162 | 142 | 0.579 |
| Training machine A | event | 32674 | 16337 | 0 | 0.500 |
| Training machine B | card_reward | 85865 | 25484 | 0 | 0.297 |
| Training machine B | shop | 27213 | 7098 | 7265 | 0.261 |
| Training machine B | relic | 11919 | 3743 | 0 | 0.314 |
| Training machine B | remove | 7690 | 4459 | 146 | 0.580 |
| Training machine B | event | 35050 | 17595 | 0 | 0.502 |

### 1d. r0 outcome rates (%)

| Machine | Ascension | Games | Beat Act 1 boss | Act 2 boss | First Act 3 boss | Win | Mean floor reached |
|---|---|---|---|---|---|---|---|
| Training machine A | 0 | 694 | 62.0 | 19.6 | 3.0 | 3.0 | 29.5 |
| Training machine A | 5 | 1419 | 60.5 | 20.7 | 2.6 | 2.6 | 28.8 |
| Training machine A | 10 | 5140 | 37.8 | 5.7 | 0.5 | 0.0 | 22.1 |
| Training machine A | all | 7253 | 44.5 | 10.0 | 1.1 | 0.8 | 24.1 |
| Training machine B | 0 | 740 | 68.9 | 23.2 | 3.2 | 3.2 | 31.0 |
| Training machine B | 5 | 1466 | 67.5 | 23.5 | 3.3 | 3.3 | 30.4 |
| Training machine B | 10 | 5194 | 41.5 | 6.7 | 0.3 | 0.0 | 22.8 |
| Training machine B | all | 7400 | 49.4 | 11.7 | 1.2 | 1.0 | 25.1 |

### 1e. r0 distribution of times each (event, option) was chosen (both machines combined, event_choice only)

- (event, option) pairs: 172; times chosen median 181, p10 31, p90 785, max 2094; 79 pairs with >= 200, 2 pairs with 0.
- Buckets (lower bound of times chosen: pairs): 0+: 14, 25+: 12, 50+: 14, 75+: 6, 100+: 18, 125+: 5, 150+: 10, 175+: 14, 200+: 79
- Top 5 pairs: This or That? / ORNATE 2094; Brain Leech / RIP 1689; Self-Help Book / READ_THE_BACK 1608; Room Full of Cheese / SEARCH 1535; Slippery Bridge / OVERCOME 1509

### 1f. Rows per type / uniform-random exploration rows / rows per Act (by dataset group, both machines combined; only r0 has uniform exploration, only r0 enters the gate)

| Dataset group | Games | Type | Rows | Uniform-random exploration rows | Act 1 rows | Act 2 rows | Act 3 rows |
|---|---|---|---|---|---|---|---|
| r0 | 14653 | card_reward | 167005 | 49685 | 113978 | 44610 | 8417 |
| r0 | 14653 | shop | 52049 | 13027 | 30313 | 17830 | 3906 |
| r0 | 14653 | relic | 23127 | 7219 | 14653 | 6884 | 1590 |
| r0 | 14653 | remove | 14884 | 8621 | 9607 | 4406 | 871 |
| r0 | 14653 | event | 67724 | 33932 | 45228 | 18437 | 4059 |
| r0 | 14653 | Total | 324789 | 112484 | 213779 | 92167 | 18843 |
| t3abl | 6499 | card_reward | 71620 | 0 | 49212 | 18256 | 4152 |
| t3abl | 6499 | shop | 21019 | 0 | 12706 | 6510 | 1803 |
| t3abl | 6499 | relic | 10083 | 0 | 6499 | 2829 | 755 |
| t3abl | 6499 | remove | 2125 | 0 | 1582 | 476 | 67 |
| t3abl | 6499 | event | 29748 | 0 | 20599 | 7224 | 1925 |
| t3abl | 6499 | Total | 134595 | 0 | 90598 | 35295 | 8702 |
| t3arm | 1800 | card_reward | 17894 | 0 | 12908 | 3978 | 1008 |
| t3arm | 1800 | shop | 5176 | 0 | 3313 | 1426 | 437 |
| t3arm | 1800 | relic | 2605 | 0 | 1800 | 632 | 173 |
| t3arm | 1800 | remove | 641 | 0 | 523 | 110 | 8 |
| t3arm | 1800 | event | 7746 | 0 | 5672 | 1643 | 431 |
| t3arm | 1800 | Total | 34062 | 0 | 24216 | 7789 | 2057 |
| t4q | 1500 | card_reward | 19868 | 0 | 12214 | 6207 | 1447 |
| t4q | 1500 | shop | 5861 | 0 | 3105 | 2078 | 678 |
| t4q | 1500 | relic | 2727 | 0 | 1500 | 951 | 276 |
| t4q | 1500 | remove | 207 | 0 | 84 | 91 | 32 |
| t4q | 1500 | event | 8105 | 0 | 4759 | 2610 | 736 |
| t4q | 1500 | Total | 36768 | 0 | 21662 | 11937 | 3169 |
| t5c | 1300 | card_reward | 21591 | 0 | 10987 | 7469 | 3135 |
| t5c | 1300 | shop | 7057 | 0 | 2935 | 2645 | 1477 |
| t5c | 1300 | relic | 2864 | 0 | 1300 | 1026 | 538 |
| t5c | 1300 | remove | 4 | 0 | 4 | 0 | 0 |
| t5c | 1300 | event | 8177 | 0 | 3814 | 2925 | 1438 |
| t5c | 1300 | Total | 39693 | 0 | 19040 | 14065 | 6588 |

### 1g. r0 gate-usable rows (uniform-random exploration and candidates > 1) per Act

| Type | Act 1 | Act 2 | Act 3 | Total |
|---|---|---|---|---|
| card_reward | 33944 | 13205 | 2536 | 49685 |
| shop | 6786 | 5022 | 1219 | 13027 |
| relic | 4610 | 2132 | 477 | 7219 |
| remove | 5467 | 2596 | 558 | 8621 |
| event | 22640 | 9263 | 2029 | 33932 |

### 1h. Solver tier (games)

| Dataset group | Tier | Games |
|---|---|---|
| r0 | Medium | 14653 |
| t3abl | Medium | 6499 |
| t3arm | Medium | 1800 |
| t4q | Medium | 1500 |
| t5c | Medium | 800 |
| t5c | VeryHigh | 500 |

## 2. Model

- Parameters: v1c 189893 / v1b architecture 173253; vocabulary 1278; training rows 569907 (r0 324789, small tests 245118).
- Act weights (v1c, w = min(5, Act 1 rows / rows in that Act), all training rows): Act 1 369295 rows weight 1.00; Act 2 161253 rows weight 2.29; Act 3 39359 rows weight 5.00
- v1c architecture: v1b element set + 2 self-attention layers unchanged; scalars followed by 30 cross features (post-choice deck Attack / Skill / Power share; post-choice basic Strike+Defend share, basic Strike count / 5, basic Defend count / 5; added-card type one-hot (Attack / Skill / Power / other); removed-card type one-hot; pre-choice count of deck cards with the same type as the added card / 15 and share; pre-choice count of same-name copies / 3; whether the removed card is a basic Strike/Defend; added-card type x pre-choice deck three-type shares (3x3); added-card cost / 3; deck-unchanged flag; solver tier (Low 0 / Medium 1/3 / High 2/3 / VeryHigh 1)). Cross features + 4 embedding-cosine summaries (added card vs each deck card: mean / max; same for removed card) go through a separate MLP directly into the readout layer (concatenated with context element outputs and mean pooling); cross features also feed the context elements' scalar MLP.
- Training: AdamW lr 2e-3 OneCycle, batch 512, at most 14 epochs, internal validation (10% of training-fold games) early stopping patience 3 (v1c validation loss is also Act-weighted); device cuda. v1b architecture = same data, same folds, same seed, without cross features / Act weights / tier.
- Cross-fit held-out v1c (all r0 rows, 5 folds pooled, post-choice state of the chosen option): b1 AUC 0.882, b2 AUC 0.861, b3a AUC 0.803, win AUC 0.831; floor-reached MAE 6.92; current-Act boss AUC by Act: Act 1 0.759, Act 2 0.818, Act 3 0.668
- Cross-fit held-out v1b architecture (all r0 rows, 5 folds pooled, post-choice state of the chosen option): b1 AUC 0.890, b2 AUC 0.863, b3a AUC 0.821, win AUC 0.862; floor-reached MAE 6.76; current-Act boss AUC by Act: Act 1 0.776, Act 2 0.822, Act 3 0.707
- Epochs per fold / best internal validation loss (v1c | v1b architecture): fold0 5 epochs 0.9856 | 5 epochs 1.0425; fold1 4 epochs 0.9681 | 5 epochs 1.0555; fold2 5 epochs 0.9838 | 5 epochs 1.0449; fold3 4 epochs 0.9841 | 5 epochs 1.0735; fold4 4 epochs 0.9676 | 5 epochs 1.0478

## 3. Offline gate (r0 uniform-random exploration rows with candidates > 1 only, 5-fold cross-fit; diff = match - no match, in percentage points / floors; game-level bootstrap 2000; new metric = beat the boss of the Act the decision is in)

### 3a. Gate (v1c top-scored option), both machines combined, all Acts

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 49685 (13892) | 12418 / 37267 | 44.4 / 40.7 | +3.73 [+2.80, +4.72] | pass | +2.67 [+1.68, +3.69] | +2.71 [+1.80, +3.61] | +0.67 [+0.44, +0.89] |
| shop | 13027 (7421) | 2439 / 10588 | 39.2 / 35.2 | +3.99 [+1.90, +6.14] | report only | +7.66 [+4.34, +10.87] | +2.04 [+0.09, +3.93] | +0.26 [-0.28, +0.77] |
| relic | 7219 (6322) | 2467 / 4752 | 37.1 / 35.0 | +2.09 [-0.19, +4.37] | report only | +2.31 [+0.43, +4.30] | +0.46 [-1.80, +2.81] | +0.62 [+0.03, +1.18] |
| remove | 8621 (7018) | 545 / 8076 | 46.2 / 41.3 | +4.94 [+0.49, +9.34] | report only | +0.42 [-4.40, +5.51] | -1.55 [-5.48, +2.30] | -0.76 [-1.75, +0.21] |
| event | 33932 (12787) | 14080 / 19852 | 39.5 / 38.3 | +1.20 [+0.11, +2.27] | report only | +0.52 [-0.54, +1.59] | +1.07 [-0.04, +2.06] | +0.24 [-0.02, +0.48] |

### 3a-Act1. Same as above, Act 1 rows only (report only)

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 33944 (13519) | 8543 / 25401 | 53.0 / 48.6 | +4.41 [+3.22, +5.63] | report only | +3.51 [+2.19, +4.88] | +4.41 [+3.22, +5.63] | +1.01 [+0.74, +1.27] |
| shop | 6786 (5056) | 1315 / 5471 | 53.2 / 47.2 | +5.98 [+2.89, +8.94] | report only | +10.61 [+5.83, +15.69] | +5.98 [+2.89, +8.94] | +1.15 [+0.50, +1.80] |
| relic | 4610 (4610) | 1567 / 3043 | 45.5 / 45.2 | +0.28 [-2.77, +3.41] | report only | +1.08 [-1.69, +3.82] | +0.28 [-2.77, +3.41] | +0.22 [-0.48, +0.90] |
| remove | 5467 (5222) | 391 / 5076 | 55.0 / 51.1 | +3.90 [-1.46, +8.95] | report only | +1.57 [-4.98, +8.44] | +3.90 [-1.46, +8.95] | +0.54 [-0.60, +1.68] |
| event | 22640 (11715) | 9343 / 13297 | 47.9 / 46.8 | +1.11 [-0.27, +2.40] | report only | +0.00 [-1.35, +1.45] | +1.11 [-0.27, +2.40] | +0.12 [-0.18, +0.40] |

### 3a-Act2+. Same as above, Act 2 and later rows only (report only)

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 15741 (6087) | 3875 / 11866 | 25.6 / 23.8 | +1.74 [+0.25, +3.29] | report only | +0.86 [-0.46, +2.12] | +0.00 [+0.00, +0.00] | +0.17 [-0.13, +0.47] |
| shop | 6241 (3600) | 1124 / 5117 | 22.7 / 22.2 | +0.45 [-2.18, +3.21] | report only | +4.45 [+1.03, +8.13] | +0.00 [+0.00, +0.00] | -0.14 [-0.63, +0.38] |
| relic | 2609 (2465) | 900 / 1709 | 22.6 / 16.9 | +5.65 [+2.52, +8.95] | report only | +4.48 [+2.15, +7.10] | +0.00 [+0.00, +0.00] | +1.14 [+0.49, +1.85] |
| remove | 3154 (2794) | 154 / 3000 | 24.0 / 24.7 | -0.71 [-7.62, +5.79] | report only | -1.59 [-8.90, +5.63] | +0.00 [+0.00, +0.00] | -0.18 [-1.43, +1.03] |
| event | 11292 (5380) | 4737 / 6555 | 23.0 / 21.1 | +1.85 [+0.29, +3.40] | report only | +1.55 [+0.00, +3.07] | +0.00 [+0.00, +0.00] | +0.23 [-0.07, +0.52] |

### 3a-machine A. Same as above, training machine A only, all Acts (report only)

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 24201 (6876) | 6048 / 18153 | 42.7 / 38.9 | +3.76 [+2.29, +5.24] | report only | +2.70 [+1.21, +4.25] | +2.90 [+1.50, +4.31] | +0.74 [+0.40, +1.11] |
| shop | 5929 (3496) | 1097 / 4832 | 36.6 / 33.5 | +3.05 [-0.09, +6.07] | report only | +6.16 [+1.77, +10.55] | +1.04 [-1.83, +4.08] | -0.15 [-0.89, +0.64] |
| relic | 3476 (3057) | 1174 / 2302 | 35.9 / 33.9 | +1.93 [-1.45, +5.25] | report only | +1.75 [-0.95, +4.61] | +0.05 [-3.36, +3.74] | +0.43 [-0.42, +1.28] |
| remove | 4162 (3411) | 270 / 3892 | 45.6 / 38.9 | +6.66 [+0.33, +13.13] | report only | +3.03 [-4.00, +10.74] | -1.12 [-6.85, +4.49] | -0.85 [-2.16, +0.54] |
| event | 16337 (6264) | 6861 / 9476 | 37.5 / 36.5 | +1.05 [-0.39, +2.56] | report only | +1.03 [-0.39, +2.54] | +0.55 [-0.95, +1.97] | +0.16 [-0.19, +0.50] |

### 3a-machine B. Same as above, training machine B only, all Acts (report only)

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 25484 (7016) | 6370 / 19114 | 46.1 / 42.4 | +3.71 [+2.32, +5.11] | report only | +2.64 [+1.27, +3.99] | +2.53 [+1.25, +3.77] | +0.60 [+0.28, +0.92] |
| shop | 7098 (3925) | 1342 / 5756 | 41.3 / 36.6 | +4.73 [+1.83, +7.60] | report only | +8.92 [+4.72, +13.09] | +2.85 [+0.31, +5.40] | +0.59 [-0.06, +1.26] |
| relic | 3743 (3265) | 1293 / 2450 | 38.3 / 36.1 | +2.20 [-1.05, +5.34] | report only | +2.83 [-0.08, +5.65] | +0.77 [-2.29, +4.01] | +0.77 [-0.01, +1.57] |
| remove | 4459 (3607) | 275 / 4184 | 46.9 / 43.5 | +3.39 [-2.67, +9.68] | report only | -2.02 [-9.13, +5.55] | -1.84 [-6.97, +3.57] | -0.64 [-2.00, +0.71] |
| event | 17595 (6523) | 7219 / 10376 | 41.4 / 40.0 | +1.41 [-0.05, +2.84] | report only | +0.04 [-1.40, +1.61] | +1.64 [+0.26, +3.05] | +0.33 [-0.02, +0.68] |

### 3b. Card reward side-by-side (same gate rows; policy network rows = rows with probs)

| Selection method | Act | Rows (games) | Match rows | New metric beat current-Act boss diff (pts) [95% CI] | New metric IPS (pts) [CI] | Old metric beat Act 1 boss diff (pts) [CI] | Old metric IPS (pts) [CI] |
|---|---|---|---|---|---|---|---|
| v1c (this version) | all Acts | 49685 (13892) | 12418 | +3.73 [+2.80, +4.72] | +2.67 [+1.68, +3.69] | +2.71 [+1.80, +3.61] | +1.85 [+0.58, +3.07] |
| v1c (this version) | Act 1 | 33944 (13519) | 8543 | +4.41 [+3.22, +5.63] | +3.51 [+2.19, +4.88] | +4.41 [+3.22, +5.63] | +3.51 [+2.19, +4.88] |
| v1c (this version) | Act 2+ | 15741 (6087) | 3875 | +1.74 [+0.25, +3.29] | +0.86 [-0.46, +2.12] | +0.00 [+0.00, +0.00] | -1.73 [-4.40, +0.87] |
| v1b architecture (retrained on same data) | all Acts | 49685 (13892) | 12510 | +4.05 [+3.08, +5.07] | +3.24 [+2.21, +4.28] | +3.03 [+2.08, +3.97] | +2.59 [+1.33, +3.91] |
| v1b architecture (retrained on same data) | Act 1 | 33944 (13519) | 8572 | +4.63 [+3.45, +5.88] | +3.85 [+2.56, +5.21] | +4.63 [+3.45, +5.88] | +3.85 [+2.56, +5.21] |
| v1b architecture (retrained on same data) | Act 2+ | 15741 (6087) | 3938 | +2.59 [+1.03, +4.08] | +1.91 [+0.55, +3.23] | +0.00 [+0.00, +0.00] | -0.13 [-2.80, +2.49] |
| Policy network top choice argmax probs | all Acts | 49685 (13892) | 12351 | +3.41 [+2.41, +4.42] | +2.22 [+1.18, +3.22] | +1.95 [+1.00, +2.92] | +0.93 [-0.33, +2.16] |
| Policy network top choice argmax probs | Act 1 | 33944 (13519) | 8533 | +3.58 [+2.37, +4.84] | +2.85 [+1.52, +4.18] | +3.58 [+2.37, +4.84] | +2.85 [+1.52, +4.18] |
| Policy network top choice argmax probs | Act 2+ | 15741 (6087) | 3818 | +2.20 [+0.56, +3.75] | +0.85 [-0.49, +2.14] | +0.00 [+0.00, +0.00] | -3.20 [-5.93, -0.55] |
| Highest global pick-rate option | all Acts | 49685 (13892) | 12470 | +3.49 [+2.50, +4.49] | +2.69 [+1.68, +3.68] | +2.06 [+1.08, +3.00] | +1.66 [+0.40, +2.90] |
| Highest global pick-rate option | Act 1 | 33944 (13519) | 8590 | +3.55 [+2.30, +4.78] | +3.16 [+1.83, +4.52] | +3.55 [+2.30, +4.78] | +3.16 [+1.83, +4.52] |
| Highest global pick-rate option | Act 2+ | 15741 (6087) | 3880 | +2.76 [+1.19, +4.41] | +1.67 [+0.33, +3.10] | +0.00 [+0.00, +0.00] | -1.59 [-4.35, +1.16] |

### 3c. v1b architecture (retrained on same data), all Acts, per type

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 49685 (13892) | 12510 / 37175 | 44.7 / 40.6 | +4.05 [+3.08, +5.07] | report only | +3.24 [+2.21, +4.28] | +3.03 [+2.08, +3.97] | +0.84 [+0.60, +1.08] |
| shop | 13027 (7421) | 2276 / 10751 | 40.8 / 34.9 | +5.95 [+3.71, +8.03] | report only | +6.77 [+3.88, +9.90] | +0.67 [-1.25, +2.64] | +0.18 [-0.35, +0.68] |
| relic | 7219 (6322) | 2408 / 4811 | 38.1 / 34.6 | +3.56 [+1.28, +5.87] | report only | +2.40 [+0.37, +4.40] | +1.43 [-0.86, +3.61] | +0.77 [+0.21, +1.34] |
| remove | 8621 (7018) | 564 / 8057 | 49.1 / 41.1 | +8.03 [+3.77, +12.09] | report only | +4.76 [-0.72, +10.08] | -0.20 [-4.19, +3.71] | -0.32 [-1.32, +0.66] |
| event | 33932 (12787) | 14119 / 19813 | 39.6 / 38.3 | +1.30 [+0.17, +2.39] | report only | +1.01 [-0.08, +2.10] | +1.67 [+0.61, +2.72] | +0.41 [+0.15, +0.67] |

### 3d. Control (a): policy network top choice (argmax probs), all Acts, per type

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 49685 (13892) | 12351 / 37334 | 44.2 / 40.8 | +3.41 [+2.41, +4.42] | report only | +2.22 [+1.18, +3.22] | +1.95 [+1.00, +2.92] | +0.59 [+0.35, +0.83] |
| shop | 13027 (7421) | 1860 / 11167 | 39.7 / 35.3 | +4.39 [+2.02, +6.74] | report only | -4.15 [-6.76, -1.43] | -4.90 [-7.14, -2.61] | -0.68 [-1.27, -0.08] |
| relic | 7219 (6322) | 2397 / 4822 | 38.3 / 34.5 | +3.81 [+1.33, +6.16] | report only | +2.40 [+0.35, +4.37] | +1.44 [-0.81, +3.74] | +1.03 [+0.47, +1.57] |
| remove | 8621 (7018) | 524 / 8097 | 36.1 / 42.0 | -5.90 [-10.25, -1.48] | report only | -9.08 [-13.64, -4.11] | -11.46 [-15.83, -7.19] | -3.51 [-4.55, -2.47] |
| event | 33932 (12787) | 14145 / 19787 | 39.7 / 38.1 | +1.63 [+0.62, +2.63] | report only | +0.85 [-0.15, +1.90] | +1.69 [+0.67, +2.75] | +0.41 [+0.16, +0.67] |

### 3e. Control (b): highest global pick-rate option (training-fold r0 all rows, times chosen / times offered), all Acts, per type

| Type | Rows (games) | Match / no match | Beat current-Act boss: match % / no match % | Diff (pts) [95% CI] | Verdict | IPS lift current-Act boss (pts) [CI] (supplementary) | Old metric beat Act 1 boss diff (pts) [CI] | Floor-reached diff [CI] |
|---|---|---|---|---|---|---|---|---|
| card_reward | 49685 (13892) | 12470 / 37215 | 44.3 / 40.8 | +3.49 [+2.50, +4.49] | report only | +2.69 [+1.68, +3.68] | +2.06 [+1.08, +3.00] | +0.63 [+0.39, +0.88] |
| shop | 13027 (7421) | 2442 / 10585 | 36.0 / 35.9 | +0.05 [-1.98, +2.13] | report only | +2.66 [-0.18, +5.61] | -0.14 [-2.01, +1.77] | +0.18 [-0.31, +0.69] |
| relic | 7219 (6322) | 2439 / 4780 | 38.3 / 34.5 | +3.78 [+1.29, +6.05] | report only | +3.02 [+0.94, +4.97] | +1.66 [-0.59, +3.98] | +1.10 [+0.55, +1.70] |
| remove | 8621 (7018) | 549 / 8072 | 36.1 / 42.0 | -5.92 [-10.00, -1.58] | report only | -6.90 [-11.73, -1.51] | -11.22 [-15.18, -7.06] | -3.54 [-4.49, -2.52] |
| event | 33932 (12787) | 14159 / 19773 | 39.5 / 38.3 | +1.14 [+0.14, +2.14] | report only | +1.27 [+0.16, +2.35] | +1.78 [+0.78, +2.78] | +0.35 [+0.10, +0.61] |

## 4. Deck sensitivity and behavior (report only, v1c full model)

### 4a. Score delta of same-type cards in low- / high-Attack decks

score = mean probability over four milestones; delta = score(take this card) - score(skip); grouped by within-Act Attack-share tertile, low = bottom third, high = top third; all r0 card reward rows, full model.

| Act | Candidate card type | Low Attack share: rows, mean delta | High Attack share: rows, mean delta | High - low |
|---|---|---|---|---|
| 1 | Attack | 52504, +0.0168 | 58467, +0.0164 | -0.0005 |
| 1 | Skill | 53608, -0.0070 | 47437, +0.0014 | +0.0084 |
| 1 | Power | 13198, +0.0290 | 15185, +0.0449 | +0.0159 |
| 2 | Attack | 23791, +0.0028 | 22082, +0.0040 | +0.0013 |
| 2 | Skill | 23175, -0.0030 | 17728, +0.0030 | +0.0060 |
| 2 | Power | 6116, +0.0198 | 5316, +0.0306 | +0.0108 |
| 3 | Attack | 4084, +0.0021 | 4350, +0.0039 | +0.0018 |
| 3 | Skill | 3725, +0.0005 | 3336, +0.0039 | +0.0034 |
| 3 | Power | 975, +0.0129 | 876, +0.0171 | +0.0042 |

Act 1, 10 most frequent Attack cards (same card, low / high Attack-share decks):

| Card | Low: rows, mean delta | High: rows, mean delta | High - low |
|---|---|---|---|
| CARD.ARROW_STAB | 231, +0.0001 | 1777, -0.0004 | -0.0005 |
| CARD.BOW_SMACK | 221, +0.0037 | 1780, +0.0042 | +0.0005 |
| CARD.SORROWFUL_STRIKE | 233, +0.0166 | 1740, +0.0198 | +0.0031 |
| CARD.QUICK_SHOT | 243, +0.0056 | 1727, +0.0075 | +0.0019 |
| CARD.WAH_TOUCH | 224, +0.0209 | 1746, +0.0261 | +0.0052 |
| CARD.KI_HOP | 219, +0.0124 | 1744, +0.0163 | +0.0039 |
| CARD.KI_WHIP | 244, +0.0097 | 1702, +0.0133 | +0.0036 |
| CARD.MOURNING_BLOW | 233, +0.0056 | 1710, +0.0069 | +0.0013 |
| CARD.WAH_SWEEP | 233, +0.0196 | 1708, +0.0229 | +0.0034 |
| CARD.HEAVY_SHOT | 248, +0.0207 | 1689, +0.0248 | +0.0041 |

### 4b. Skip option by Act (all r0 card reward rows)

| Act | Rows | Model top choice = skip % | Mean [score(skip) - best card score] | Policy network top choice = skip % | Actual skip % |
|---|---|---|---|---|---|
| 1 | 113597 | 3.5 | -0.0290 | 15.7 | 18.2 |
| 2 | 44328 | 6.2 | -0.0149 | 17.2 | 19.6 |
| 3 | 8412 | 3.1 | -0.0097 | 11.3 | 15.7 |

### 4c. Per character, Act 1 first 5 floors: model top-10 first-choice cards and skip rate vs policy network top choice (r0 card reward rows, parentheses = times as top choice)

- Ironclad (5100 rows): model skip 9.8%, policy network skip 9.7%
  - Model top 10: PERFECTED_STRIKE (476), SWORD_BOOMERANG (386), TWIN_STRIKE (298), POMMEL_STRIKE (232), TAUNT (207), SETUP_STRIKE (200), ANGER (197), MOLTEN_FIST (131), STAMPEDE (128), INFERNO (125)
  - Policy top 10: PERFECTED_STRIKE (463), ANGER (425), TWIN_STRIKE (347), POMMEL_STRIKE (335), SETUP_STRIKE (268), TAUNT (261), IRON_WAVE (180), MOLTEN_FIST (177), SHRUG_IT_OFF (167), BULLY (119)
- Silent (5209 rows): model skip 5.0%, policy network skip 16.2%
  - Model top 10: LEADING_STRIKE (354), RICOCHET (307), POISONED_STAB (301), FLICK_FLACK (266), SUCKER_PUNCH (210), DAGGER_THROW (193), SNAKEBITE (180), DEADLY_POISON (161), NOXIOUS_FUMES (156), SLICE (153)
  - Policy top 10: SLICE (417), POISONED_STAB (411), CLOAK_AND_DAGGER (367), SUCKER_PUNCH (266), LEADING_STRIKE (262), SNAKEBITE (235), PREDATOR (228), DAGGER_SPRAY (211), BACKSTAB (170), ECHOING_SLASH (151)
- Defect (5201 rows): model skip 2.7%, policy network skip 9.3%
  - Model top 10: UPROAR (466), BALL_LIGHTNING (345), COMPILE_DRIVER (296), LEAP (290), MOMENTUM_STRIKE (278), SWEEPING_BEAM (252), GO_FOR_THE_EYES (209), COLD_SNAP (201), BARRAGE (200), LIGHTNING_ROD (156), BULK_UP (150)
  - Policy top 10: UPROAR (411), BEAM_CELL (365), LIGHTNING_ROD (355), GO_FOR_THE_EYES (355), BALL_LIGHTNING (349), COLD_SNAP (330), GUNK_UP (272), MOMENTUM_STRIKE (190), FOCUSED_STRIKE (145), SUNDER (115)
- Regent (5192 rows): model skip 3.8%, policy network skip 14.0%
  - Model top 10: CELESTIAL_MIGHT (448), WROUGHT_IN_WAR (375), SOLAR_STRIKE (333), CRUSH_UNDER (277), ASTRAL_PULSE (258), PHOTON_CUT (197), GUIDING_STAR (174), FURNACE (165), GAMMA_BLAST (154), COLLISION_COURSE (143)
  - Policy top 10: KNOW_THY_PLACE (420), COLLISION_COURSE (373), CELESTIAL_MIGHT (338), SOLAR_STRIKE (304), CRUSH_UNDER (245), WROUGHT_IN_WAR (241), GATHER_LIGHT (231), GUIDING_STAR (230), PATTER (177), PHOTON_CUT (171)
- Necrobinder (5158 rows): model skip 3.1%, policy network skip 9.2%
  - Model top 10: REAP (456), DEFILE (360), BLIGHT_STRIKE (352), FEAR (264), REAVE (250), DRAIN_POWER (203), FLATTEN (187), LETHALITY (158), BURY (157), DEFY (149)
  - Policy top 10: DEFILE (407), FEAR (378), DEFY (371), POKE (344), REAP (328), DRAIN_POWER (239), REAVE (238), INVOKE (175), LETHALITY (157), PUTREFY (148)
- Fool (10551 rows): model skip 0.3%, policy network skip 12.4%
  - Model top 10: WAH_HAMMER (782), WAH_TOUCH (707), WAH_SWEEP (575), HEAVY_SHOT (520), SORROWFUL_STRIKE (483), RAIN_SHOT (345), KI_HOP (339), TUNE (325), JEST (315), HOBBLING_SHOT (295), SONG_PATH (293)
  - Policy top 10: WAH_TOUCH (962), WAH_HAMMER (796), KI_WHIP (795), CHO_BARBS (734), MOURNING_BLOW (624), ARROW_STAB (485), WAH_SWEEP (404), QUICK_SHOT (402), CHO_FIRM (366), WAH_KI (279)

### 4d. Per character, Act 2: model top-10 first-choice cards and skip rate vs policy network top choice (r0 card reward rows, parentheses = times as top choice)

- Ironclad (9096 rows): model skip 10.6%, policy network skip 14.6%
  - Model top 10: PERFECTED_STRIKE (639), SWORD_BOOMERANG (513), TAUNT (481), BLOOD_WALL (301), TWIN_STRIKE (299), POMMEL_STRIKE (279), TRUE_GRIT (275), STAMPEDE (266), INFLAME (228), FIGHT_ME (224)
  - Policy top 10: PERFECTED_STRIKE (683), ANGER (604), TAUNT (540), TWIN_STRIKE (486), POMMEL_STRIKE (462), SHRUG_IT_OFF (363), SETUP_STRIKE (335), IRON_WAVE (257), MOLTEN_FIST (245), FIGHT_ME (227)
- Silent (3362 rows): model skip 5.2%, policy network skip 17.3%
  - Model top 10: SNAKEBITE (217), LEADING_STRIKE (172), UNTOUCHABLE (139), DAGGER_THROW (137), RICOCHET (129), NOXIOUS_FUMES (107), DEADLY_POISON (103), SUCKER_PUNCH (98), FLICK_FLACK (90), MEMENTO_MORI (89)
  - Policy top 10: CLOAK_AND_DAGGER (223), POISONED_STAB (220), SLICE (206), LEADING_STRIKE (172), SUCKER_PUNCH (168), SNAKEBITE (164), DODGE_AND_ROLL (141), DAGGER_SPRAY (126), PREDATOR (98), ECHOING_SLASH (83)
- Defect (9756 rows): model skip 7.1%, policy network skip 13.8%
  - Model top 10: UPROAR (653), LEAP (527), BALL_LIGHTNING (413), COMPILE_DRIVER (355), BARRAGE (347), BULK_UP (293), SWEEPING_BEAM (276), LIGHTNING_ROD (262), REFRACT (248), FERAL (238)
  - Policy top 10: BEAM_CELL (638), UPROAR (637), COLD_SNAP (624), GO_FOR_THE_EYES (614), LIGHTNING_ROD (564), BALL_LIGHTNING (409), GUNK_UP (360), MOMENTUM_STRIKE (331), CHARGE_BATTERY (290), BULK_UP (239)
- Regent (6403 rows): model skip 8.3%, policy network skip 16.4%
  - Model top 10: CELESTIAL_MIGHT (358), WROUGHT_IN_WAR (357), GATHER_LIGHT (341), CRUSH_UNDER (300), SOLAR_STRIKE (282), GLITTERSTREAM (277), PARRY (179), FURNACE (178), ORBIT (172), GAMMA_BLAST (172)
  - Policy top 10: KNOW_THY_PLACE (490), COLLISION_COURSE (386), SOLAR_STRIKE (385), GATHER_LIGHT (356), GUIDING_STAR (318), WROUGHT_IN_WAR (292), CELESTIAL_MIGHT (283), PATTER (233), CRUSH_UNDER (206), GLITTERSTREAM (194)
- Necrobinder (4239 rows): model skip 5.6%, policy network skip 16.5%
  - Model top 10: REAP (296), DEFY (250), DEFILE (189), PULL_AGGRO (159), BLIGHT_STRIKE (138), REAVE (138), CALCIFY (125), SHROUD (123), FRIENDSHIP (118), SLEIGHT_OF_FLESH (115)
  - Policy top 10: DEFY (281), FEAR (259), DEFILE (257), REAP (249), POKE (210), INVOKE (158), DRAIN_POWER (143), LETHALITY (117), REAVE (108), AFTERLIFE (108)
- Fool (11472 rows): model skip 1.3%, policy network skip 22.8%
  - Model top 10: JEST (657), HEAVY_SHOT (593), WAH_SWEEP (525), CHO_FIRM (454), WAH_TOUCH (412), ARCHERY (329), TUNE (313), WAH_HAMMER (297), CHO_BARBS (291), VIOLENT_CHORD (290), SONG_PATH (281)
  - Policy top 10: WAH_TOUCH (852), KI_WHIP (771), WAH_HAMMER (724), CHO_BARBS (676), MOURNING_BLOW (631), ARROW_STAB (547), WAH_CHO (299), WAH_KI (291), WAH_SWEEP (254), CHO_FIRM (245)
