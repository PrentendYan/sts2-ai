## 1. Data statistics

### 1a. Games (complete, normal games)

| Machine | Dataset | Games | Rows |
|---|---|---|---|
| Train machine A | r0 | 3358 | 72696 |
| Train machine A | t3abl_i_all_fix | 250 | 3794 |
| Train machine A | t3abl_i_card | 250 | 4524 |
| Train machine A | t3abl_i_relic | 250 | 5827 |
| Train machine A | t3abl_i_remove | 250 | 6253 |
| Train machine A | t3abl_i_shop | 250 | 5247 |
| Train machine A | t3abl_i_shop_old | 250 | 5142 |
| Train machine A | t3abl_v_all_fix | 250 | 3420 |
| Train machine A | t3abl_v_card | 250 | 4087 |
| Train machine A | t3abl_v_event | 250 | 5357 |
| Train machine A | t3abl_v_relic | 250 | 5914 |
| Train machine A | t3abl_v_remove | 250 | 6322 |
| Train machine A | t3abl_v_shop | 250 | 5473 |
| Train machine A | t3abl_v_shop_old | 249 | 5107 |
| Train machine A | t3arm_policy | 300 | 7677 |
| Train machine A | t3arm_scorer_imit | 300 | 4787 |
| Train machine A | t3arm_scorer_value | 300 | 4235 |
| Train machine B | r0 | 3073 | 69422 |
| Train machine B | t3abl_i_all_fix | 250 | 4045 |
| Train machine B | t3abl_i_card | 250 | 4502 |
| Train machine B | t3abl_i_relic | 250 | 5848 |
| Train machine B | t3abl_i_remove | 250 | 6505 |
| Train machine B | t3abl_i_shop | 250 | 5144 |
| Train machine B | t3abl_i_shop_old | 250 | 5235 |
| Train machine B | t3abl_v_all_fix | 250 | 3627 |
| Train machine B | t3abl_v_card | 250 | 4004 |
| Train machine B | t3abl_v_event | 250 | 6167 |
| Train machine B | t3abl_v_relic | 250 | 5792 |
| Train machine B | t3abl_v_remove | 250 | 6509 |
| Train machine B | t3abl_v_shop | 250 | 5378 |
| Train machine B | t3abl_v_shop_old | 250 | 5372 |
| Train machine B | t3arm_policy | 300 | 7922 |
| Train machine B | t3arm_scorer_imit | 300 | 5051 |
| Train machine B | t3arm_scorer_value | 300 | 4390 |

### 1b. r0 games per character per Ascension

| Machine | Character | A0 | A5 | A10 | Total |
|---|---|---|---|---|---|
| Train machine A | Ironclad | 43 | 75 | 330 | 448 |
| Train machine A | Silent | 41 | 105 | 345 | 491 |
| Train machine A | Defect | 52 | 90 | 355 | 497 |
| Train machine A | Regent | 46 | 98 | 342 | 486 |
| Train machine A | Necrobinder | 44 | 103 | 318 | 465 |
| Train machine A | Fool | 97 | 184 | 690 | 971 |
| Train machine B | Ironclad | 44 | 74 | 319 | 437 |
| Train machine B | Silent | 56 | 97 | 326 | 479 |
| Train machine B | Defect | 41 | 99 | 290 | 430 |
| Train machine B | Regent | 38 | 89 | 297 | 424 |
| Train machine B | Necrobinder | 52 | 90 | 282 | 424 |
| Train machine B | Fool | 88 | 158 | 633 | 879 |

### 1c. r0 rows per decision type / uniform-random exploration rows (usable by the gate)

| Machine | Type | Rows | Uniform-random exploration | Forced card-removal service (shop, excluded from gate) | Uniform exploration fraction |
|---|---|---|---|---|---|
| Train machine A | card_reward | 37645 | 11220 | 0 | 0.298 |
| Train machine A | shop | 11446 | 2734 | 3133 | 0.239 |
| Train machine A | relic | 5182 | 1602 | 0 | 0.309 |
| Train machine A | remove | 3310 | 1904 | 57 | 0.575 |
| Train machine A | event | 15113 | 7583 | 0 | 0.502 |
| Train machine B | card_reward | 35543 | 10548 | 0 | 0.297 |
| Train machine B | shop | 11288 | 2978 | 3054 | 0.264 |
| Train machine B | relic | 4914 | 1560 | 0 | 0.317 |
| Train machine B | remove | 3226 | 1864 | 63 | 0.578 |
| Train machine B | event | 14451 | 7215 | 0 | 0.499 |

### 1d. r0 outcome rates (%)

| Machine | Ascension | Games | Beat Act 1 boss | Act 2 boss | Act 3 first boss | Win | Mean floor reached |
|---|---|---|---|---|---|---|---|
| Train machine A | 0 | 323 | 61.6 | 21.4 | 2.5 | 2.5 | 29.7 |
| Train machine A | 5 | 655 | 58.3 | 18.9 | 2.4 | 2.4 | 28.3 |
| Train machine A | 10 | 2380 | 38.4 | 5.7 | 0.6 | 0.0 | 22.2 |
| Train machine A | all | 3358 | 44.6 | 9.8 | 1.2 | 0.7 | 24.1 |
| Train machine B | 0 | 319 | 69.0 | 26.3 | 3.1 | 3.1 | 31.6 |
| Train machine B | 5 | 607 | 68.2 | 21.9 | 3.0 | 3.0 | 30.3 |
| Train machine B | 10 | 2147 | 40.0 | 6.1 | 0.3 | 0.0 | 22.5 |
| Train machine B | all | 3073 | 48.6 | 11.4 | 1.1 | 0.9 | 25.0 |

### 1e. r0 distribution of times each (event, option) was chosen (both machines, event_choice only)

- (event, option) pairs: 170; times chosen: median 79, p10 13, p90 332, max 916; pairs with >= 200: 45, pairs with 0: 2.
- Buckets (min times chosen: pairs): 0+: 28, 25+: 27, 50+: 26, 75+: 16, 100+: 12, 125+: 10, 150+: 5, 175+: 1, 200+: 45
- Top 5 pairs: This or That? / ORNATE 916; Brain Leech / RIP 779; Self-Help Book / READ_THE_BACK 738; Room Full of Cheese / SEARCH 660; Slippery Bridge / OVERCOME 642

## 2. Model

- Parameters 173061; vocab 1275; training rows 310775 (r0 142118, t3 168657).
- Architecture: element set = each deck card (card id + upgrade) / relics / potions / candidate effect elements (add / remove / event option token); each element = token embedding + type embedding + flag embedding (in state / candidate add / candidate remove / candidate named); context element = scalars (post-choice deck count per card type, deck size, upgrades, mean cost, attack fraction, HP, post-choice gold, Act / floor / path length, Ascension) + character + decision type + current Act boss; 2-layer self-attention (d 64, 4 heads, FFN 128); readout = context element output + mean pooling -> 5 heads (four milestone logits + floor reached/50). Candidate effect elements attend to each deck card, so 'what the deck lacks' interacts structurally with the candidate (not additively).
- Training: AdamW lr 2e-3 OneCycle, batch 512, max 14 epochs, inner validation (10% of training-fold games) with early stopping patience 3; device cuda.
- Cross-fitted holdout (all r0 rows, 5 folds pooled, post-choice state of chosen option): b1 AUC 0.880, b2 AUC 0.848, b3a AUC 0.820, win AUC 0.845; floor reached MAE 7.02
- Epochs / best inner validation loss per fold: fold0 5 ep 1.0139; fold1 4 ep 1.0698; fold2 5 ep 0.9621; fold3 5 ep 1.0759; fold4 5 ep 1.0066

## 3. Offline gate (uniform-random exploration rows only, 5-fold cross-fitting; diff = match - mismatch, in percentage points / floors; game-level bootstrap 2000)

### 3a. Gate (model top-scored option), both machines

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 21768 (6092) | 5461 / 16307 | 67.2 / 64.6 | +2.64 | [+1.23, +4.10] | pass | +2.14 [+0.82, +3.42] | +0.79 [+0.44, +1.15] | +2.10 [+0.18, +3.98] |
| shop | 5712 (3235) | 1014 / 4698 | 73.4 / 72.9 | +0.43 | [-2.63, +3.54] | report only | +0.28 [-2.77, +3.33] | -0.08 [-0.91, +0.74] | +6.55 [+0.86, +13.39] |
| relic | 3162 (2777) | 1063 / 2099 | 64.5 / 64.7 | -0.21 | [-3.95, +3.23] | report only | +0.32 [-2.60, +3.27] | +0.20 [-0.70, +1.06] | +0.41 [-3.60, +4.42] |
| remove | 3768 (3054) | 234 / 3534 | 64.5 / 69.2 | -4.66 | [-10.83, +1.87] | report only | -2.95 [-7.84, +2.26] | -1.13 [-2.66, +0.43] | -0.74 [-11.61, +10.57] |
| event | 14798 (5612) | 6028 / 8770 | 64.9 / 63.4 | +1.49 | [-0.03, +3.04] | report only | +0.19 [-1.08, +1.46] | +0.36 [-0.01, +0.71] | -0.86 [-2.84, +1.14] |

### 3a-Train machine A. Same as above, Train machine A only (report only)

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 11220 (3185) | 2821 / 8399 | 65.8 / 62.3 | +3.49 | [+1.43, +5.49] | report only | +1.58 [-0.10, +3.32] | +0.86 [+0.37, +1.35] | +2.85 [+0.36, +5.52] |
| shop | 2734 (1598) | 487 / 2247 | 72.1 / 72.5 | -0.38 | [-4.96, +3.89] | report only | -0.99 [-5.01, +3.05] | -0.29 [-1.43, +0.85] | +6.33 [-3.16, +15.55] |
| relic | 1602 (1415) | 536 / 1066 | 62.5 / 62.3 | +0.21 | [-5.02, +5.34] | report only | +2.15 [-1.96, +6.38] | +0.66 [-0.59, +1.95] | +0.37 [-5.18, +5.96] |
| remove | 1904 (1565) | 120 / 1784 | 60.0 / 67.2 | -7.21 | [-16.51, +2.20] | report only | -8.19 [-14.06, -1.12] | -2.38 [-4.39, -0.30] | -2.15 [-16.81, +13.39] |
| event | 7583 (2908) | 3097 / 4486 | 62.6 / 61.0 | +1.57 | [-0.63, +3.76] | report only | -0.31 [-2.07, +1.54] | +0.33 [-0.22, +0.91] | -0.17 [-3.00, +2.63] |

### 3a-Train machine B. Same as above, Train machine B only (report only)

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 10548 (2907) | 2640 / 7908 | 68.7 / 67.0 | +1.74 | [-0.19, +3.80] | report only | +2.75 [+0.79, +4.65] | +0.71 [+0.20, +1.24] | +1.30 [-1.33, +4.04] |
| shop | 2978 (1637) | 527 / 2451 | 74.6 / 73.4 | +1.17 | [-3.13, +5.28] | report only | +1.46 [-2.84, +5.99] | +0.11 [-0.99, +1.21] | +6.75 [-2.24, +16.04] |
| relic | 1560 (1362) | 527 / 1033 | 66.6 / 67.3 | -0.68 | [-5.67, +4.20] | report only | -1.57 [-5.69, +2.33] | -0.28 [-1.46, +0.92] | +0.45 [-5.20, +6.21] |
| remove | 1864 (1489) | 114 / 1750 | 69.3 / 71.2 | -1.90 | [-10.41, +6.60] | report only | +2.60 [-5.25, +10.66] | +0.21 [-1.94, +2.43] | +0.70 [-14.20, +17.21] |
| event | 7215 (2704) | 2931 / 4284 | 67.2 / 65.8 | +1.42 | [-0.82, +3.58] | report only | +0.72 [-1.12, +2.54] | +0.39 [-0.13, +0.92] | -1.59 [-4.35, +1.33] |

### 3b. Control (a): policy network top choice (argmax probs) as top-scored option, both machines

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 21768 (6092) | 5370 / 16398 | 66.5 / 64.8 | +1.61 | [+0.14, +3.06] | report only | -0.09 [-1.35, +1.16] | +0.26 [-0.10, +0.62] | +0.17 [-1.66, +2.01] |
| shop | 5712 (3235) | 822 / 4890 | 69.8 / 73.6 | -3.73 | [-7.21, -0.35] | report only | +1.76 [-1.52, +4.94] | -0.12 [-0.97, +0.77] | -15.49 [-20.75, -9.76] |
| relic | 3162 (2777) | 1024 / 2138 | 66.1 / 64.0 | +2.13 | [-1.47, +5.66] | report only | +5.44 [+2.51, +8.46] | +1.65 [+0.76, +2.54] | -0.44 [-4.29, +3.68] |
| remove | 3768 (3054) | 234 / 3534 | 60.3 / 69.5 | -9.21 | [-15.53, -3.05] | report only | -8.87 [-13.43, -3.94] | -3.49 [-4.97, -1.92] | -5.60 [-16.09, +5.30] |
| event | 14798 (5612) | 6178 / 8620 | 65.0 / 63.2 | +1.78 | [+0.23, +3.38] | report only | -0.15 [-1.40, +1.18] | +0.29 [-0.08, +0.67] | +1.31 [-0.83, +3.40] |

### 3c. Control (b): option with highest global pick rate (pick rate = times chosen / times offered over all r0 rows in training folds), both machines

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 21768 (6092) | 5457 / 16311 | 66.0 / 65.0 | +1.01 | [-0.46, +2.46] | report only | +0.37 [-0.85, +1.64] | +0.25 [-0.11, +0.61] | +0.79 [-0.98, +2.67] |
| shop | 5712 (3235) | 1056 / 4656 | 74.2 / 72.7 | +1.50 | [-1.67, +4.38] | report only | +1.95 [-1.02, +4.96] | +0.77 [-0.03, +1.58] | +12.85 [+6.10, +19.85] |
| relic | 3162 (2777) | 1049 / 2113 | 66.7 / 63.7 | +3.08 | [-0.34, +6.58] | report only | +6.55 [+3.54, +9.49] | +1.94 [+1.05, +2.78] | +1.74 [-2.07, +5.71] |
| remove | 3768 (3054) | 214 / 3554 | 61.2 / 69.4 | -8.14 | [-14.97, -1.39] | report only | -6.93 [-11.79, -1.79] | -2.85 [-4.45, -1.24] | -10.30 [-20.25, +0.21] |
| event | 14798 (5612) | 6184 / 8614 | 65.0 / 63.3 | +1.73 | [+0.22, +3.36] | report only | +0.26 [-1.05, +1.55] | +0.31 [-0.08, +0.71] | +2.30 [+0.09, +4.51] |

### 3d. Supplementary (no verdict): Act 1 rows only (from Act 2 on, 'beat Act 1 boss' is always 1)

Model:

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 14937 (5932) | 3771 / 11166 | 52.5 / 48.3 | +4.25 | [+2.49, +6.17] | report only | +1.10 [-0.11, +2.25] | +0.92 [+0.51, +1.33] | +3.62 [+1.65, +5.65] |
| shop | 2977 (2220) | 567 / 2410 | 52.4 / 47.3 | +5.12 | [+0.58, +9.62] | report only | +1.38 [-1.65, +4.56] | +0.67 [-0.28, +1.67] | +7.83 [+1.01, +14.64] |
| relic | 2036 (2036) | 669 / 1367 | 43.6 / 45.9 | -2.22 | [-6.80, +2.33] | report only | -1.34 [-3.99, +1.52] | -0.52 [-1.48, +0.48] | -2.11 [-6.14, +2.01] |
| remove | 2385 (2270) | 166 / 2219 | 50.0 / 50.9 | -0.92 | [-9.13, +7.48] | report only | -0.57 [-5.35, +4.75] | -0.04 [-1.71, +1.78] | -3.35 [-13.23, +7.98] |
| event | 9871 (5116) | 4031 / 5840 | 47.5 / 45.0 | +2.46 | [+0.47, +4.44] | report only | -0.73 [-1.88, +0.47] | +0.39 [-0.05, +0.83] | +0.10 [-1.89, +2.08] |

Policy network:

| Type | Rows (games) | Match / mismatch | Beat Act 1 boss: match % / mismatch % | Diff (pp) | 95% CI | Verdict | Act 2 boss diff (pp) [CI] | Floor reached diff [CI] | IPS lift Act 1 boss (pp) [CI] (supplementary) |
|---|---|---|---|---|---|---|---|---|---|
| card_reward | 14937 (5932) | 3738 / 11199 | 51.8 / 48.5 | +3.29 | [+1.48, +5.14] | report only | +0.03 [-1.12, +1.09] | +0.59 [+0.22, +0.97] | +2.37 [+0.40, +4.32] |
| shop | 2977 (2220) | 502 / 2475 | 50.6 / 47.8 | +2.84 | [-1.79, +7.67] | report only | +4.18 [+0.83, +7.76] | +1.33 [+0.22, +2.43] | -2.45 [-9.14, +4.23] |
| relic | 2036 (2036) | 639 / 1397 | 45.7 / 44.9 | +0.81 | [-3.78, +5.52] | report only | +2.52 [-0.27, +5.44] | +1.00 [-0.03, +2.05] | -2.11 [-6.19, +1.92] |
| remove | 2385 (2270) | 160 / 2225 | 41.9 / 51.5 | -9.63 | [-17.87, -1.85] | report only | -4.10 [-8.46, +0.58] | -2.92 [-4.70, -1.19] | -13.08 [-22.07, -3.77] |
| event | 9871 (5116) | 4083 / 5788 | 47.1 / 45.2 | +1.82 | [-0.21, +3.85] | report only | -0.21 [-1.37, +1.03] | +0.27 [-0.17, +0.72] | -0.10 [-2.00, +1.82] |

## 4. Deck sensitivity (report only, full model)

### 4a. Score delta for the same card type in low- vs high-attack decks

score = mean probability over the four milestones; delta = score(take this card) - score(skip); grouped by within-Act attack-card fraction tertiles, low = bottom third, high = top third; all r0 card reward rows, full model.

| Act | Candidate card type | Low attack fraction: rows, mean delta | High attack fraction: rows, mean delta | High - low |
|---|---|---|---|---|
| 1 | Attack | 23355, +0.0110 | 25480, +0.0097 | -0.0013 |
| 1 | Skill | 24049, -0.0108 | 20469, -0.0102 | +0.0006 |
| 1 | Power | 5840, -0.0053 | 6515, -0.0001 | +0.0053 |
| 2 | Attack | 10528, -0.0011 | 9594, -0.0022 | -0.0010 |
| 2 | Skill | 10320, -0.0058 | 7632, -0.0066 | -0.0008 |
| 2 | Power | 2675, -0.0030 | 2289, -0.0045 | -0.0015 |
| 3 | Attack | 1760, -0.0026 | 1822, -0.0031 | -0.0005 |
| 3 | Skill | 1619, -0.0028 | 1396, -0.0033 | -0.0005 |
| 3 | Power | 446, -0.0019 | 385, -0.0028 | -0.0009 |

Act 1, 10 most frequent attack cards (same card, low / high attack-fraction decks):

| Card | Low: rows, mean delta | High: rows, mean delta | High - low |
|---|---|---|---|
| CARD.QUICK_SHOT | 116, +0.0057 | 778, +0.0052 | -0.0005 |
| CARD.WAH_SWEEP | 105, -0.0031 | 784, -0.0084 | -0.0053 |
| CARD.ARROW_STAB | 111, +0.0042 | 775, +0.0016 | -0.0026 |
| CARD.HEAVY_SHOT | 117, +0.0093 | 745, +0.0106 | +0.0013 |
| CARD.BOW_SMACK | 94, -0.0083 | 753, -0.0087 | -0.0004 |
| CARD.KI_WHIP | 100, +0.0035 | 747, +0.0028 | -0.0007 |
| CARD.MOURNING_BLOW | 95, +0.0015 | 748, -0.0014 | -0.0029 |
| CARD.KI_HOP | 95, +0.0046 | 747, +0.0047 | +0.0001 |
| CARD.WAH_TOUCH | 76, +0.0282 | 763, +0.0244 | -0.0038 |
| CARD.SORROWFUL_STRIKE | 108, -0.0059 | 709, -0.0092 | -0.0033 |

### 4b. Skip option by Act (all r0 card reward rows)

| Act | Rows | Model top = skip % | Mean [score(skip) - best card score] | Policy top = skip % | Actual skip % |
|---|---|---|---|---|---|
| 1 | 50008 | 10.7 | -0.0217 | 15.8 | 18.4 |
| 2 | 19286 | 21.8 | -0.0035 | 17.1 | 20.1 |
| 3 | 3599 | 58.6 | +0.0001 | 11.4 | 16.1 |

### 4c. Per character, Act 1 first 5 floors: model top-10 cards and skip rate vs policy network top choice (r0 card reward rows; parentheses = times as top choice)

- Ironclad (2276 rows): model skip 10.0%, policy skip 9.5%
  - Model top 10: PERFECTED_STRIKE (198), SETUP_STRIKE (159), TWIN_STRIKE (135), POMMEL_STRIKE (95), IRON_WAVE (92), ANGER (92), SWORD_BOOMERANG (77), BLOOD_WALL (70), MOLTEN_FIST (66), RAMPAGE (65)
  - Policy top 10: PERFECTED_STRIKE (208), ANGER (179), POMMEL_STRIKE (162), TWIN_STRIKE (148), TAUNT (123), SETUP_STRIKE (118), MOLTEN_FIST (81), IRON_WAVE (74), SHRUG_IT_OFF (71), FIGHT_ME (54)
- Silent (2410 rows): model skip 7.6%, policy skip 16.2%
  - Model top 10: DEADLY_POISON (195), SNAKEBITE (162), POISONED_STAB (156), FLICK_FLACK (126), UNTOUCHABLE (115), SUCKER_PUNCH (110), DODGE_AND_ROLL (95), BOUNCING_FLASK (77), FINISHER (76), NOXIOUS_FUMES (66)
  - Policy top 10: POISONED_STAB (192), SLICE (192), CLOAK_AND_DAGGER (168), LEADING_STRIKE (128), SUCKER_PUNCH (123), PREDATOR (111), SNAKEBITE (106), BACKSTAB (91), DAGGER_SPRAY (90), ECHOING_SLASH (63)
- Defect (2312 rows): model skip 12.1%, policy skip 9.3%
  - Model top 10: LIGHTNING_ROD (177), BALL_LIGHTNING (175), UPROAR (173), BARRAGE (149), GUNK_UP (133), MOMENTUM_STRIKE (124), FOCUSED_STRIKE (111), COLD_SNAP (109), SWEEPING_BEAM (95), BEAM_CELL (85)
  - Policy top 10: UPROAR (172), BALL_LIGHTNING (163), BEAM_CELL (158), GO_FOR_THE_EYES (155), LIGHTNING_ROD (151), COLD_SNAP (149), GUNK_UP (113), MOMENTUM_STRIKE (87), CHARGE_BATTERY (55), SUNDER (53)
- Regent (2265 rows): model skip 17.1%, policy skip 14.4%
  - Model top 10: SOLAR_STRIKE (169), CELESTIAL_MIGHT (166), WROUGHT_IN_WAR (135), PHOTON_CUT (120), GUIDING_STAR (111), CRUSH_UNDER (75), KINGLY_KICK (72), ASTRAL_PULSE (70), BULWARK (70), PATTER (65)
  - Policy top 10: KNOW_THY_PLACE (178), CELESTIAL_MIGHT (152), COLLISION_COURSE (142), SOLAR_STRIKE (135), WROUGHT_IN_WAR (106), GATHER_LIGHT (105), CRUSH_UNDER (94), GUIDING_STAR (93), PATTER (86), PHOTON_CUT (79)
- Necrobinder (2220 rows): model skip 7.7%, policy skip 9.3%
  - Model top 10: DRAIN_POWER (175), DEFILE (169), REAP (160), BLIGHT_STRIKE (155), POKE (119), FEAR (78), BURY (69), PUTREFY (69), LETHALITY (64), FLATTEN (64)
  - Policy top 10: DEFILE (187), DEFY (156), FEAR (150), REAP (150), POKE (148), REAVE (103), DRAIN_POWER (100), INVOKE (78), PUTREFY (69), LETHALITY (65)
- Fool (4596 rows): model skip 10.1%, policy skip 12.8%
  - Model top 10: WAH_TOUCH (355), WAH_HAMMER (354), HEAVY_SHOT (218), QUICK_SHOT (194), RAIN_SHOT (190), BLOSSOM_SHOT (141), BRACE (136), BLOT_OUT_THE_SKY (127), KI_HOP (122), ARROW_STAB (120)
  - Policy top 10: WAH_TOUCH (417), KI_WHIP (352), WAH_HAMMER (347), CHO_BARBS (315), MOURNING_BLOW (282), ARROW_STAB (201), WAH_SWEEP (189), QUICK_SHOT (163), CHO_FIRM (153), WAH_KI (127)

## 5. Learning curve (holdout = fold-0 r0 games; train = 25% / 50% / 100% of r0 games in the other four folds + all t3 games)

| r0 train fraction | r0 train games | Holdout Act 1 boss AUC | Act 2 boss AUC | Act 1 boss logloss | Card reward gate diff (pp) [CI] | Card reward IPS (pp) [CI] |
|---|---|---|---|---|---|---|
| 0.25 | 1226 | 0.864 | 0.828 | 0.4398 | +0.25 [-3.00, +3.66] | -3.14 [-7.18, +1.01] |
| 0.50 | 2359 | 0.879 | 0.849 | 0.4075 | +4.85 [+1.56, +8.36] | +1.34 [-2.80, +5.72] |
| 1.00 | 4707 | 0.884 | 0.856 | 0.3873 | +2.37 [-0.90, +5.78] | -0.73 [-4.86, +3.23] |
