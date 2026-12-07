# Second Final Boss Analysis (A10 Act 3 double boss)

Data: snapshots from two machines [remote path omitted] (r1h / r1h2 are snapshots at extraction time, still growing); only status ok, non-anomalous runs; per-run fields come from the runs record fights[] (act=3, room=Boss, boss_idx 1/2) + the `visible` of the last Act 3 decision before boss1 in the decision log.

## Table 0 Final boss reach / win rate per group (wins/reached = % [Wilson 95%])

| Group | Final Boss1 | Final Boss2 |
|---|---|---|
| TEST30 (t6q_S2, VeryHigh/30000/DOP2, no exploration) | 61/113 = 54.0% [45-63] | 19/61 = 31.1% [21-44] |
| TEST9 (t6q_S1 + t5c_a10_S1, VeryHigh/9000/DOP2, no exploration) | 80/245 = 32.7% [27-39] | 22/80 = 27.5% [19-38] |
| TEST3 (t5c_a10_S0, solver default tier, no exploration) | 34/128 = 26.6% [20-35] | 7/34 = 20.6% [10-37] |
| TESTCP (t5c_a10_CP, combat = policy network, no exploration) | 11/31 = 35.5% [21-53] | 1/11 = 9.1% [2-38] |
| GEN30 (r1h2, VeryHigh/30000/DOP2, with exploration) | 21/106 = 19.8% [13-28] | 4/21 = 19.0% [8-40] |
| GEN9 (r1h, VeryHigh/9000/DOP2, with exploration) | 3/22 = 13.6% [5-33] | 0/3 = 0.0% [0-56] |

## Table 1 Between the two fights: floor gap and HP change (all groups pooled, runs that reached Boss2)

| Boss2 floor - Boss1 floor | Boss2 entry HP - Boss1 exit HP | Runs |
|---|---|---|
| 1 | 0 | 157 |
| 1 | 2 | 31 |
| 1 | 25 | 10 |
| 1 | 27 | 5 |
| 1 | -4 | 2 |
| 1 | -2 | 1 |
| 1 | 21 | 1 |
| 1 | 8 | 1 |
| 1 | 22 | 1 |
| 1 | 23 | 1 |

There are no non-combat decision records between the two fights (decisions stop at the floor before Boss1) -> no rest site / no card reward / no shop; deck and potions are unchanged between the fights, except for what is consumed during the Boss1 fight.

## Table 2 State on entering final Boss2, wins vs losses (mean; median in parentheses)

| Group | Result | Runs | Entry HP | Max HP | Entry HP% | Boss1 entry HP% | Boss1 HP loss (% of max HP) | Potions before Boss1 | Deck size | Attack | Skill | Power | Curse/Status | Upgraded | Relics |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TEST30 | Win | 19 | 63.11 (56.0) | 100.00 | 62.14 (57.0) | 95.46 | 34.87 | 2.68 | 35.84 | 19.58 | 10.89 | 3.47 | 1.89 | 8.37 | 18.47 |
| TEST30 | Loss | 42 | 35.93 (30.5) | 92.21 | 37.72 (37.6) | 97.84 | 61.63 | 1.95 | 34.88 | 18.29 | 11.90 | 2.76 | 1.93 | 6.86 | 17.00 |
| TEST9 | Win | 22 | 61.23 (59.5) | 96.14 | 64.36 (60.2) | 97.44 | 35.80 | 2.09 | 35.55 | 18.68 | 11.59 | 3.23 | 2.05 | 8.09 | 17.68 |
| TEST9 | Loss | 58 | 38.17 (31.0) | 92.66 | 41.29 (34.7) | 96.16 | 57.76 | 1.86 | 34.97 | 19.17 | 11.21 | 2.90 | 1.69 | 8.36 | 16.93 |
| TEST3 | Win | 7 | 76.86 (89.0) | 96.86 | 77.81 (80.2) | 100.00 | 29.08 | 1.71 | 33.71 | 18.14 | 11.57 | 2.29 | 1.71 | 10.00 | 18.29 |
| TEST3 | Loss | 27 | 28.74 (28.0) | 100.30 | 29.15 (24.1) | 93.40 | 65.60 | 1.30 | 34.81 | 19.19 | 11.11 | 2.85 | 1.67 | 6.11 | 16.67 |
| TESTCP | Win | 1 | 102.00 (102.0) | 109.00 | 93.58 (93.6) | 100.00 | 29.36 | 2.00 | 31.00 | 20.00 | 8.00 | 2.00 | 1.00 | 14.00 | 19.00 |
| TESTCP | Loss | 10 | 34.40 (34.5) | 88.50 | 38.56 (36.9) | 97.93 | 69.05 | 1.80 | 35.70 | 19.30 | 11.00 | 3.40 | 2.00 | 5.70 | 15.10 |
| GEN30 | Win | 4 | 72.25 (83.5) | 86.50 | 82.22 (93.3) | 98.91 | 17.00 | 1.75 | 38.50 | 16.50 | 16.25 | 4.25 | 1.50 | 8.50 | 16.25 |
| GEN30 | Loss | 17 | 30.65 (26.0) | 89.94 | 33.65 (29.7) | 92.29 | 60.44 | 1.59 | 33.29 | 18.35 | 10.88 | 2.18 | 1.88 | 9.47 | 16.88 |
| GEN9 | Loss | 3 | 14.33 (9.0) | 96.33 | 15.27 (11.2) | 99.31 | 83.92 | 1.00 | 36.33 | 18.00 | 13.00 | 2.67 | 2.67 | 7.67 | 17.33 |

## Table 3 Final Boss2 win rate by entry HP% bucket

| Group | <30% | 30-60% | >=60% |
|---|---|---|---|
| TEST30 | 0/15 = 0.0% [-0-20] | 10/30 = 33.3% [19-51] | 9/16 = 56.2% [33-77] |
| TEST9 | 1/26 = 3.8% [1-19] | 10/28 = 35.7% [21-54] | 11/26 = 42.3% [26-61] |
| TEST3 | 0/15 = 0.0% [-0-20] | 1/10 = 10.0% [2-40] | 6/9 = 66.7% [35-88] |
| TESTCP | 0/3 = 0.0% [0-56] | 0/5 = 0.0% [-0-43] | 1/3 = 33.3% [6-79] |
| GEN30 | 0/9 = 0.0% [0-30] | 1/5 = 20.0% [4-62] | 3/7 = 42.9% [16-75] |
| GEN9 | 0/2 = 0.0% [0-66] | 0/1 = 0.0% [0-79] | 0/0 = -% [-] |

## Table 4 Final Boss2 win rate by boss identity / character

| Group | Test Subject | Aeonglass | Queen+Torch Head |
|---|---|---|---|
| TEST30 | 7/22 = 31.8% [16-53] | 8/21 = 38.1% [21-59] | 4/18 = 22.2% [9-45] |
| TEST9 | 9/24 = 37.5% [21-57] | 11/29 = 37.9% [23-56] | 2/27 = 7.4% [2-23] |
| TEST3 | 2/16 = 12.5% [3-36] | 5/12 = 41.7% [19-68] | 0/6 = 0.0% [0-39] |
| TESTCP | 1/3 = 33.3% [6-79] | 0/5 = 0.0% [-0-43] | 0/3 = 0.0% [0-56] |
| GEN30 | 1/8 = 12.5% [2-47] | 1/6 = 16.7% [3-56] | 2/7 = 28.6% [8-64] |
| GEN9 | 0/2 = 0.0% [0-66] | 0/1 = 0.0% [0-79] | 0/0 = -% [-] |

| Group | Ironclad | Silent | Defect | Regent | Necrobinder | Fool |
|---|---|---|---|---|---|---|
| TEST30 | 11/23 = 47.8% [29-67] | 0/4 = 0.0% [0-49] | 5/15 = 33.3% [15-58] | 2/11 = 18.2% [5-48] | 1/8 = 12.5% [2-47] | 0/0 = -% [-] |
| TEST9 | 13/39 = 33.3% [21-49] | 0/0 = -% [-] | 7/23 = 30.4% [16-51] | 2/12 = 16.7% [5-45] | 0/6 = 0.0% [0-39] | 0/0 = -% [-] |
| TEST3 | 5/19 = 26.3% [12-49] | 0/0 = -% [-] | 0/9 = 0.0% [0-30] | 1/3 = 33.3% [6-79] | 1/3 = 33.3% [6-79] | 0/0 = -% [-] |
| TESTCP | 1/9 = 11.1% [2-44] | 0/0 = -% [-] | 0/0 = -% [-] | 0/2 = 0.0% [0-66] | 0/0 = -% [-] | 0/0 = -% [-] |
| GEN30 | 1/10 = 10.0% [2-40] | 0/0 = -% [-] | 2/5 = 40.0% [12-77] | 0/1 = 0.0% [0-79] | 0/2 = 0.0% [0-66] | 1/3 = 33.3% [6-79] |
| GEN9 | 0/1 = 0.0% [0-79] | 0/0 = -% [-] | 0/1 = 0.0% [0-79] | 0/1 = 0.0% [0-79] | 0/0 = -% [-] | 0/0 = -% [-] |

## Table 5 Final Boss2 solver stats, wins vs losses (mean per fight)

Turn count is not recorded (fights[] has no turn field) -> death turn UNKNOWN; decisions (number of actions the solver executed in the fight) is used as a proxy for fight length. time_limited = number of searches in the fight that hit the time limit.

| Group | Result | Fights | Actions (median) | Searches | ms per search | Share of searches hitting limit | fail | no_plan | fallback | exec_err | Share of runs with solver_errors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TEST30 | Win | 19 | 40.21 (39.0) | 1.11 | 14509 | 4.8% | 0 | 0 | 2 | 0 | 32% |
| TEST30 | Loss | 42 | 20.79 (21.0) | 0.98 | 6482 | 0.0% | 0 | 0 | 0 | 0 | 31% |
| TEST9 | Win | 22 | 37.55 (34.5) | 1.68 | 7027 | 48.6% | 0 | 0 | 0 | 0 | 59% |
| TEST9 | Loss | 58 | 20.57 (19.0) | 1.34 | 5922 | 32.1% | 0 | 0 | 0 | 0 | 50% |
| TEST3 | Win | 7 | 30.71 (29.0) | 1.43 | 2464 | 50.0% | 0 | 0 | 0 | 0 | 43% |
| TEST3 | Loss | 27 | 16.70 (17.0) | 1.22 | 1806 | 30.3% | 0 | 0 | 0 | 0 | 59% |
| TESTCP | Win | 1 | 26.00 (26.0) | 0.00 | - | - | 0 | 0 | 0 | 0 | 0% |
| TESTCP | Loss | 10 | 18.90 (18.0) | 0.00 | - | - | 0 | 0 | 0 | 0 | 0% |
| GEN30 | Win | 4 | 56.75 (61.5) | 1.75 | 20339 | 28.6% | 0 | 0 | 3 | 0 | 0% |
| GEN30 | Loss | 17 | 17.53 (17.0) | 0.94 | 8430 | 0.0% | 0 | 0 | 0 | 0 | 47% |
| GEN9 | Loss | 3 | 11.67 (7.0) | 1.00 | 3336 | 33.3% | 0 | 0 | 0 | 0 | 67% |

## Table 6 State on entering final Boss1, wins vs losses (mean; median in parentheses)

| Group | Result | Runs | Entry HP | Max HP | Entry HP% | Boss1 entry HP% | Boss1 HP loss (% of max HP) | Potions before Boss1 | Deck size | Attack | Skill | Power | Curse/Status | Upgraded | Relics |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| TEST30 | Win | 61 | 91.61 (87.0) | 94.33 | 97.10 (100.0) | 97.10 | - | 2.18 | 35.18 | 18.69 | 11.59 | 2.98 | 1.92 | 7.33 | 17.46 |
| TEST30 | Loss | 52 | 77.12 (75.5) | 85.75 | 90.05 (100.0) | 90.05 | - | 1.67 | 35.29 | 18.46 | 12.29 | 2.54 | 2.00 | 6.52 | 16.21 |
| TEST9 | Win | 80 | 90.26 (86.0) | 93.35 | 96.51 (100.0) | 96.51 | - | 1.93 | 35.12 | 19.04 | 11.31 | 2.99 | 1.79 | 8.29 | 17.14 |
| TEST9 | Loss | 165 | 80.63 (80.0) | 90.75 | 88.58 (98.2) | 88.58 | - | 1.51 | 34.45 | 18.41 | 11.88 | 2.30 | 1.87 | 6.68 | 16.56 |
| TEST3 | Win | 34 | 93.62 (90.0) | 99.32 | 94.76 (100.0) | 94.76 | - | 1.38 | 34.59 | 18.97 | 11.21 | 2.74 | 1.68 | 6.91 | 17.00 |
| TEST3 | Loss | 94 | 79.82 (80.0) | 91.48 | 87.35 (100.0) | 87.35 | - | 1.45 | 34.35 | 18.43 | 11.64 | 2.43 | 1.86 | 7.15 | 16.48 |
| TESTCP | Win | 11 | 88.45 (89.0) | 90.18 | 98.12 (100.0) | 98.12 | - | 1.82 | 35.27 | 19.36 | 10.73 | 3.27 | 1.91 | 6.45 | 15.45 |
| TESTCP | Loss | 20 | 71.80 (71.5) | 93.60 | 78.06 (95.8) | 78.06 | - | 1.40 | 33.10 | 18.10 | 11.15 | 2.00 | 1.85 | 5.90 | 16.15 |
| GEN30 | Win | 21 | 83.29 (83.0) | 89.10 | 93.55 (100.0) | 93.55 | - | 1.62 | 34.29 | 18.00 | 11.90 | 2.57 | 1.81 | 9.29 | 16.76 |
| GEN30 | Loss | 85 | 65.89 (66.0) | 88.89 | 73.35 (79.2) | 73.35 | - | 1.42 | 35.01 | 18.42 | 12.21 | 2.28 | 2.09 | 7.34 | 15.32 |
| GEN9 | Win | 3 | 95.33 (95.0) | 96.00 | 99.31 (100.0) | 99.31 | - | 1.00 | 36.33 | 18.00 | 13.00 | 2.67 | 2.67 | 7.67 | 17.33 |
| GEN9 | Loss | 19 | 63.58 (63.0) | 87.63 | 72.68 (78.7) | 72.68 | - | 1.63 | 33.79 | 18.11 | 11.58 | 2.42 | 1.68 | 6.95 | 15.84 |

## Table 7 Final Boss1 win rate by entry HP% bucket

| Group | <30% | 30-60% | >=60% |
|---|---|---|---|
| TEST30 | 0/0 = -% [-] | 1/7 = 14.3% [3-51] | 60/106 = 56.6% [47-66] |
| TEST9 | 0/0 = -% [-] | 0/14 = 0.0% [0-22] | 80/231 = 34.6% [29-41] |
| TEST3 | 0/0 = -% [-] | 1/12 = 8.3% [1-35] | 33/116 = 28.4% [21-37] |
| TESTCP | 0/0 = -% [-] | 0/7 = 0.0% [0-35] | 11/24 = 45.8% [28-65] |
| GEN30 | 0/8 = 0.0% [0-32] | 1/16 = 6.2% [1-28] | 20/82 = 24.4% [16-35] |
| GEN9 | 0/1 = 0.0% [0-79] | 0/4 = 0.0% [0-49] | 3/17 = 17.6% [6-41] |

## Table 8 Final Boss1 win rate by boss identity / character

| Group | Test Subject | Aeonglass | Queen+Torch Head |
|---|---|---|---|
| TEST30 | 19/38 = 50.0% [35-65] | 22/30 = 73.3% [56-86] | 20/45 = 44.4% [31-59] |
| TEST9 | 30/73 = 41.1% [31-53] | 26/81 = 32.1% [23-43] | 24/91 = 26.4% [18-36] |
| TEST3 | 10/32 = 31.2% [18-49] | 9/42 = 21.4% [12-36] | 15/54 = 27.8% [18-41] |
| TESTCP | 2/10 = 20.0% [6-51] | 4/7 = 57.1% [25-84] | 5/14 = 35.7% [16-61] |
| GEN30 | 7/39 = 17.9% [9-33] | 9/33 = 27.3% [15-44] | 5/34 = 14.7% [6-30] |
| GEN9 | 1/6 = 16.7% [3-56] | 2/8 = 25.0% [7-59] | 0/8 = 0.0% [0-32] |

| Group | Ironclad | Silent | Defect | Regent | Necrobinder | Fool |
|---|---|---|---|---|---|---|
| TEST30 | 23/29 = 79.3% [62-90] | 4/17 = 23.5% [10-47] | 15/31 = 48.4% [32-65] | 11/21 = 52.4% [32-72] | 8/15 = 53.3% [30-75] | 0/0 = -% [-] |
| TEST9 | 39/87 = 44.8% [35-55] | 0/8 = 0.0% [0-32] | 23/79 = 29.1% [20-40] | 12/44 = 27.3% [16-42] | 6/27 = 22.2% [11-41] | 0/0 = -% [-] |
| TEST3 | 19/48 = 39.6% [27-54] | 0/3 = 0.0% [0-56] | 9/42 = 21.4% [12-36] | 3/25 = 12.0% [4-30] | 3/10 = 30.0% [11-60] | 0/0 = -% [-] |
| TESTCP | 9/13 = 69.2% [42-87] | 0/0 = -% [-] | 0/9 = 0.0% [0-30] | 2/5 = 40.0% [12-77] | 0/4 = 0.0% [0-49] | 0/0 = -% [-] |
| GEN30 | 10/32 = 31.2% [18-49] | 0/4 = 0.0% [0-49] | 5/27 = 18.5% [8-37] | 1/10 = 10.0% [2-40] | 2/8 = 25.0% [7-59] | 3/25 = 12.0% [4-30] |
| GEN9 | 1/2 = 50.0% [9-91] | 0/0 = -% [-] | 1/8 = 12.5% [2-47] | 1/4 = 25.0% [5-70] | 0/1 = 0.0% [0-79] | 0/7 = 0.0% [0-35] |

## Table 9 Final Boss1 solver stats, wins vs losses (mean per fight)

Turn count is not recorded (fights[] has no turn field) -> death turn UNKNOWN; decisions (number of actions the solver executed in the fight) is used as a proxy for fight length. time_limited = number of searches in the fight that hit the time limit.

| Group | Result | Fights | Actions (median) | Searches | ms per search | Share of searches hitting limit | fail | no_plan | fallback | exec_err | Share of runs with solver_errors |
|---|---|---|---|---|---|---|---|---|---|---|---|
| TEST30 | Win | 61 | 45.38 (43.0) | 1.34 | 17874 | 26.8% | 0 | 9 | 16 | 0 | 31% |
| TEST30 | Loss | 52 | 35.69 (30.5) | 1.23 | 15007 | 18.8% | 0 | 0 | 0 | 0 | 40% |
| TEST9 | Win | 80 | 41.79 (40.0) | 1.96 | 8372 | 73.2% | 0 | 0 | 3 | 0 | 52% |
| TEST9 | Loss | 165 | 36.32 (36.0) | 2.16 | 6918 | 52.4% | 0 | 5 | 12 | 0 | 45% |
| TEST3 | Win | 34 | 41.47 (38.0) | 2.29 | 2775 | 74.4% | 0 | 0 | 2 | 0 | 56% |
| TEST3 | Loss | 94 | 34.07 (33.0) | 2.33 | 2516 | 58.9% | 0 | 0 | 0 | 0 | 51% |
| TESTCP | Win | 11 | 36.36 (37.0) | 0.00 | - | - | 0 | 0 | 0 | 0 | 0% |
| TESTCP | Loss | 20 | 31.35 (27.5) | 0.00 | - | - | 0 | 0 | 0 | 0 | 0% |
| GEN30 | Win | 21 | 42.62 (40.0) | 1.10 | 23466 | 26.1% | 0 | 0 | 0 | 0 | 38% |
| GEN30 | Loss | 85 | 28.31 (26.0) | 1.29 | 16582 | 17.3% | 0 | 3 | 12 | 0 | 49% |
| GEN9 | Win | 3 | 40.00 (38.0) | 1.67 | 7669 | 80.0% | 0 | 0 | 0 | 0 | 67% |
| GEN9 | Loss | 19 | 32.53 (25.0) | 2.11 | 6527 | 47.5% | 0 | 3 | 4 | 0 | 47% |

## Table 10 HP-normalized comparison: same-group Boss1 per-bucket win rate, weighted by the Boss2 entry HP distribution, gives the expected win rate 'if Boss2 were as hard as Boss1'

| Group | Boss2 actual win rate | Expected win rate (Boss1 bucket rate x Boss2 entry distribution) | Boss2 entry distribution <30 / 30-60 / >=60 | Boss1 bucket win rate <30 / 30-60 / >=60 |
|---|---|---|---|---|
| TEST30 | 31.1% (61) | - | 15 / 30 / 16 | - / 14% (7) / 57% (106) |
| TEST9 | 27.5% (80) | - | 26 / 28 / 26 | - / 0% (14) / 35% (231) |
| TEST3 | 20.6% (34) | - | 15 / 10 / 9 | - / 8% (12) / 28% (116) |
| TESTCP | 9.1% (11) | - | 3 / 5 / 3 | - / 0% (7) / 46% (24) |
| GEN30 | 19.0% (21) | 9.6% | 9 / 5 / 7 | 0% (8) / 6% (16) / 24% (82) |
| GEN9 | 0.0% (3) | 0.0% | 2 / 1 / 0 | 0% (1) / 0% (4) / 18% (17) |

## Table 11 Boss2 by identity x entry HP bucket (no-exploration test groups pooled: TEST30 + TEST9 + TEST3)

| Boss | Fight | <30% | 30-60% | >=60% | Total |
|---|---|---|---|---|---|
| Test Subject | Boss2 | 1/21 = 4.8% [1-23] | 5/20 = 25.0% [11-47] | 12/21 = 57.1% [37-76] | 18/62 = 29.0% [19-41] |
| Test Subject | Boss1 | 0/0 = -% [-] | 1/11 = 9.1% [2-38] | 58/132 = 43.9% [36-52] | 59/143 = 41.3% [34-49] |
| Aeonglass | Boss2 | 0/18 = 0.0% [0-18] | 13/25 = 52.0% [33-70] | 11/19 = 57.9% [36-77] | 24/62 = 38.7% [28-51] |
| Aeonglass | Boss1 | 0/0 = -% [-] | 1/11 = 9.1% [2-38] | 56/142 = 39.4% [32-48] | 57/153 = 37.3% [30-45] |
| Queen+Torch Head | Boss2 | 0/17 = 0.0% [0-18] | 3/23 = 13.0% [5-32] | 3/11 = 27.3% [10-57] | 6/51 = 11.8% [6-23] |
| Queen+Torch Head | Boss1 | 0/0 = -% [-] | 0/11 = 0.0% [0-26] | 59/179 = 33.0% [26-40] | 59/190 = 31.1% [25-38] |

## Table 12 Choice at the last rest site before Boss1 (runs where the floor before Boss1 is a RestSite; no-exploration test groups pooled + generation groups)

Pre-decision visible HP% vs Boss1 entry HP%: if entry HP ~= pre-decision HP -> no heal (chose upgrade etc.).
| Group | Runs with rest site on previous floor | Entry HP > pre-decision HP (healed) | Mean pre-decision HP% | Mean Boss1 entry HP% |
|---|---|---|---|---|
| TEST pooled | 174 | 126 (72%) | 74.23 | 93.44 |
| GEN pooled | 127 | 84 (66%) | 57.99 | 77.26 |

## Table 10b Counterfactual (inferred): same-group Boss2 per-bucket win rate, weighted by the Boss1 entry HP distribution = win rate 'if Boss2 were entered near full HP like Boss1'

Note: runs that reach Boss2 have all beaten Boss1 (stronger decks, selection bias); bucket samples are small, order-of-magnitude reference only.
| Group | Boss2 actual win rate | Counterfactual win rate | Boss1 entry distribution <30 / 30-60 / >=60 | Boss2 bucket win rate <30 / 30-60 / >=60 |
|---|---|---|---|---|
| TEST30 | 31.1% (61) | 54.8% | 0 / 7 / 106 | 0% (15) / 33% (30) / 56% (16) |
| TEST9 | 27.5% (80) | 41.9% | 0 / 14 / 231 | 4% (26) / 36% (28) / 42% (26) |
| TEST3 | 20.6% (34) | 61.4% | 0 / 12 / 116 | 0% (15) / 10% (10) / 67% (9) |
| GEN30 | 19.0% (21) | 36.2% | 8 / 16 / 82 | 0% (9) / 20% (5) / 43% (7) |

## Table 13 HP loss in final Boss1 wins (Boss1 entry HP% - exit HP%, % of max HP) by group x Boss1 identity

| Group | Test Subject | Aeonglass | Queen+Torch Head | All | Mean exit HP% |
|---|---|---|---|---|---|
| TEST30 | 46.1 (19) | 50.6 (22) | 63.0 (20) | 53.3 (61) | 43.80 |
| TEST9 | 55.4 (30) | 40.8 (26) | 59.0 (24) | 51.7 (80) | 44.80 |
| TEST3 | 52.5 (10) | 54.1 (9) | 64.2 (15) | 58.1 (34) | 36.67 |
| GEN30 | 50.8 (7) | 52.0 (9) | 54.4 (5) | 52.2 (21) | 41.39 |

## Table 14 Runs with Boss2 entry HP - Boss1 exit HP != 0 (source of healing between fights UNKNOWN, no decision records)

| HP gained | Runs | Boss2 wins |
|---|---|---|
| -4 | 2 | 0 |
| -2 | 1 | 0 |
| 2 | 31 | 8 |
| 8 | 1 | 0 |
| 21 | 1 | 0 |
| 22 | 1 | 0 |
| 23 | 1 | 0 |
| 25 | 10 | 5 |
| 27 | 5 | 1 |
