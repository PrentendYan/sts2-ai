# Table 1 Main table (A10, six characters, combat VeryHigh / 30000 ms / DOP 2, all exploration 0; abnormal runs excluded from denominator)

| Arm | Runs (normal) | Abnormal runs | Abnormal % | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % | Mean floor reached | CPU s per run | Wall s per run |
|---|---|---|---|---|---|---|---|---|---|---|
| Hd | 600 | 0 | 0.0 | 91.8 | 68.8 | 30.3 | 8.2 | 43.2 | 341.1 | 206.5 |
| He | 600 | 0 | 0.0 | 91.3 | 69.0 | 30.5 | 6.5 | 43.3 | 337.2 | 204.1 |
| Hf | 600 | 0 | 0.0 | 92.7 | 69.8 | 28.3 | 7.3 | 43.4 | 329.6 | 199.4 |

## Table 2 McNemar (paired by same machine and seed, both runs normal; exact two-sided; b = comparison arm passed and reference did not, c = reference passed and comparison arm did not)

| Comparison | Scope | Metric | Pairs | Comparison arm % | Reference arm % | Diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| He vs Hd | Both machines | WIN | 600 | 6.5 | 8.2 | -1.7 | 11 | 21 | 0.1102 |
| He vs Hd | Both machines | B2 | 600 | 69.0 | 68.8 | +0.2 | 40 | 39 | 1.0000 |
| He vs Hd | Both machines | B3a | 600 | 30.5 | 30.3 | +0.2 | 49 | 48 | 1.0000 |
| He vs Hd | Both machines | B1 | 600 | 91.3 | 91.8 | -0.5 | 9 | 12 | 0.6636 |
| He vs Hd | Machine A | WIN | 300 | 7.3 | 10.3 | -3.0 | 6 | 15 | 0.0784 |
| He vs Hd | Machine A | B2 | 300 | 71.7 | 69.0 | +2.7 | 21 | 13 | 0.2295 |
| He vs Hd | Machine A | B3a | 300 | 34.0 | 35.7 | -1.7 | 24 | 29 | 0.5831 |
| He vs Hd | Machine A | B1 | 300 | 91.7 | 91.0 | +0.7 | 7 | 5 | 0.7744 |
| He vs Hd | Machine B | WIN | 300 | 5.7 | 6.0 | -0.3 | 5 | 6 | 1.0000 |
| He vs Hd | Machine B | B2 | 300 | 66.3 | 68.7 | -2.3 | 19 | 26 | 0.3713 |
| He vs Hd | Machine B | B3a | 300 | 27.0 | 25.0 | +2.0 | 25 | 19 | 0.4514 |
| He vs Hd | Machine B | B1 | 300 | 91.0 | 92.7 | -1.7 | 2 | 7 | 0.1797 |
| Hf vs Hd | Both machines | WIN | 600 | 7.3 | 8.2 | -0.8 | 17 | 22 | 0.5224 |
| Hf vs Hd | Both machines | B2 | 600 | 69.8 | 68.8 | +1.0 | 61 | 55 | 0.6427 |
| Hf vs Hd | Both machines | B3a | 600 | 28.3 | 30.3 | -2.0 | 56 | 68 | 0.3232 |
| Hf vs Hd | Both machines | B1 | 600 | 92.7 | 91.8 | +0.8 | 21 | 16 | 0.5114 |
| Hf vs Hd | Machine A | WIN | 300 | 10.7 | 10.3 | +0.3 | 12 | 11 | 1.0000 |
| Hf vs Hd | Machine A | B2 | 300 | 72.3 | 69.0 | +3.3 | 33 | 23 | 0.2288 |
| Hf vs Hd | Machine A | B3a | 300 | 31.7 | 35.7 | -4.0 | 26 | 38 | 0.1686 |
| Hf vs Hd | Machine A | B1 | 300 | 92.3 | 91.0 | +1.3 | 12 | 8 | 0.5034 |
| Hf vs Hd | Machine B | WIN | 300 | 4.0 | 6.0 | -2.0 | 5 | 11 | 0.2101 |
| Hf vs Hd | Machine B | B2 | 300 | 67.3 | 68.7 | -1.3 | 28 | 32 | 0.6989 |
| Hf vs Hd | Machine B | B3a | 300 | 25.0 | 25.0 | +0.0 | 30 | 30 | 1.0000 |
| Hf vs Hd | Machine B | B1 | 300 | 93.0 | 92.7 | +0.3 | 9 | 8 | 1.0000 |
| Hf vs He | Both machines | WIN | 600 | 7.3 | 6.5 | +0.8 | 18 | 13 | 0.4731 |
| Hf vs He | Both machines | B2 | 600 | 69.8 | 69.0 | +0.8 | 48 | 43 | 0.6752 |
| Hf vs He | Both machines | B3a | 600 | 28.3 | 30.5 | -2.2 | 56 | 69 | 0.2831 |
| Hf vs He | Both machines | B1 | 600 | 92.7 | 91.3 | +1.3 | 24 | 16 | 0.2682 |
| Hf vs He | Machine A | WIN | 300 | 10.7 | 7.3 | +3.3 | 15 | 5 | 0.0414 |
| Hf vs He | Machine A | B2 | 300 | 72.3 | 71.7 | +0.7 | 22 | 20 | 0.8776 |
| Hf vs He | Machine A | B3a | 300 | 31.7 | 34.0 | -2.3 | 29 | 36 | 0.4570 |
| Hf vs He | Machine A | B1 | 300 | 92.3 | 91.7 | +0.7 | 10 | 8 | 0.8145 |
| Hf vs He | Machine B | WIN | 300 | 4.0 | 5.7 | -1.7 | 3 | 8 | 0.2266 |
| Hf vs He | Machine B | B2 | 300 | 67.3 | 66.3 | +1.0 | 26 | 23 | 0.7754 |
| Hf vs He | Machine B | B3a | 300 | 25.0 | 27.0 | -2.0 | 27 | 33 | 0.5190 |
| Hf vs He | Machine B | B1 | 300 | 93.0 | 91.0 | +2.0 | 14 | 8 | 0.2863 |

## Table 3 Boss fights (runs reaching / win rate of that fight; fights, normal runs)

| Arm | Act 1 boss reached | Win rate | Act 2 boss reached | Win rate | Final boss 1 reached | Win rate | Final boss 2 reached | Win rate |
|---|---|---|---|---|---|---|---|---|
| Hd | 587 | 93.9 | 514 | 80.4 | 378 | 48.1 | 182 | 26.9 |
| He | 585 | 93.7 | 515 | 80.4 | 387 | 47.3 | 183 | 21.3 |
| Hf | 587 | 94.7 | 517 | 81.0 | 376 | 45.2 | 170 | 25.9 |
boss_idx seen: {(1, 1): 1759, (2, 1): 1546, (3, 1): 1141, (3, 2): 535}

## Table 4 Win % by character / machine (Act 2 boss %; normal runs)

| Subgroup | Hd | He | Hf | He vs Hd b/c p | Hf vs Hd b/c p | Hf vs He b/c p |
|---|---|---|---|---|---|---|
| Ironclad | 20.0 (90.0; n=100) | 18.0 (92.0; n=100) | 22.0 (90.0; n=100) | 5/7 0.774 | 9/7 0.804 | 7/3 0.344 |
| Silent | 1.0 (39.0; n=100) | 0.0 (46.0; n=100) | 0.0 (52.0; n=100) | 0/1 1.000 | 0/1 1.000 | 0/0 1.000 |
| Defect | 10.0 (84.0; n=100) | 8.0 (79.0; n=100) | 6.0 (74.0; n=100) | 2/4 0.688 | 1/5 0.219 | 3/5 0.727 |
| Regent | 3.0 (81.0; n=100) | 2.0 (73.0; n=100) | 2.0 (76.0; n=100) | 0/1 1.000 | 0/1 1.000 | 0/0 1.000 |
| Necrobinder | 7.0 (53.0; n=100) | 3.0 (55.0; n=100) | 6.0 (61.0; n=100) | 1/5 0.219 | 2/3 1.000 | 5/2 0.453 |
| Fool | 8.0 (66.0; n=100) | 8.0 (69.0; n=100) | 8.0 (66.0; n=100) | 3/3 1.000 | 5/5 1.000 | 3/3 1.000 |
| Machine A | 10.3 (69.0; n=300) | 7.3 (71.7; n=300) | 10.7 (72.3; n=300) | 6/15 0.078 | 12/11 1.000 | 15/5 0.041 |
| Machine B | 6.0 (68.7; n=300) | 5.7 (66.3; n=300) | 4.0 (67.3; n=300) | 5/6 1.000 | 5/11 0.210 | 3/8 0.227 |

## Table 5 Decision attribution (override steps [draft_by scorer] / fallback steps / policy network steps; all runs, run record draft.by_kind)

| Arm | card_reward | shop | relic | remove | event | map | rest | Overrides total | Fallbacks total | Fallback / (hybrid steps + fallback) % | scorer_error | Fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hd | 1561 / 0 / 9294 | 1375 / 0 / 5184 | 161 / 0 / 1403 | 0 / 0 / 0 | 365 / 0 / 4553 | 1451 / 0 / 6269 | 0 / 0 / 6305 | 4913 | 0 | 0.0 | 0 | - |
| He | 2096 / 0 / 8755 | 1667 / 0 / 4877 | 197 / 0 / 1365 | 0 / 0 / 0 | 440 / 0 / 4445 | 1521 / 0 / 6243 | 0 / 0 / 6418 | 5921 | 0 | 0.0 | 0 | - |
| Hf | 2646 / 0 / 8169 | 1999 / 0 / 4288 | 251 / 0 / 1324 | 0 / 0 / 0 | 615 / 0 / 4320 | 1690 / 0 / 6066 | 0 / 0 / 6408 | 7201 | 0 | 0.0 | 0 | - |

## Table 6 Rest site behavior (rest site option decisions, normal-run decision files)

| Arm | Rest site decisions | Heal | Smith | Other | Heal % | Rest site decisions at full HP | Of which heal | Other options breakdown |
|---|---|---|---|---|---|---|---|---|
| Hd | 4912 | 3353 | 1393 | 166 | 68.3 | 919 | 282 | DIG 27; KINDLE 40; LIFT 3; RESTORE 96 |
| He | 4975 | 3379 | 1443 | 153 | 67.9 | 912 | 261 | DIG 31; KINDLE 33; LIFT 3; RESTORE 86 |
| Hf | 4989 | 3420 | 1419 | 150 | 68.6 | 904 | 288 | DIG 34; KINDLE 31; LIFT 3; RESTORE 82 |

## Table 7 Card reward skip rate / final deck

| Arm | Overall skip rate (screens with a skip option) | Final deck size (normal-run mean) | Deck size in won runs | Skip rate by character |
|---|---|---|---|---|
| Hd | 17.9% (1937/10824) | 30.2 (n=600) | 32.9 (n=49) | Iron 13.9; Sile 19.3; Defe 17.4; Rege 16.7; Necr 17.4; Fool 23.4 |
| He | 19.0% (2052/10818) | 30.1 (n=600) | 32.9 (n=39) | Iron 14.9; Sile 20.7; Defe 19.3; Rege 17.3; Necr 18.8; Fool 23.6 |
| Hf | 20.3% (2183/10775) | 30.0 (n=600) | 32.5 (n=44) | Iron 17.4; Sile 19.2; Defe 22.7; Rege 17.8; Necr 19.7; Fool 25.1 |

## Table 8 Solver stats (mean per run, normal runs)

| Arm | Searches | ms per search | Share hitting time limit | Failures | Fallback to policy | Runs with solver_errors |
|---|---|---|---|---|---|---|
| Hd | 19.3 | 10527 | 10.2 | 1 | 645 | 214 |
| He | 19.2 | 10422 | 9.5 | 0 | 638 | 214 |
| Hf | 19.2 | 10193 | 8.9 | 0 | 662 | 220 |

## Validity

- Hd: abnormal 0/600 = 0.0% (threshold 5%); fallback 0/31616 = 0.0% (threshold 1%)
- He: abnormal 0/600 = 0.0% (threshold 5%); fallback 0/31606 = 0.0% (threshold 1%)
- Hf: abnormal 0/600 = 0.0% (threshold 5%); fallback 0/31368 = 0.0% (threshold 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('Hd', 'ok'): 600, ('He', 'ok'): 600, ('Hf', 'ok'): 600}
end_kind: {('Hd', 'death_combat'): 550, ('Hd', 'victory'): 49, ('Hd', 'death_noncombat'): 1, ('He', 'death_combat'): 560, ('He', 'victory'): 39, ('He', 'death_noncombat'): 1, ('Hf', 'death_combat'): 554, ('Hf', 'victory'): 44, ('Hf', 'death_noncombat'): 2}
asc: {('Hd', 10): 600, ('He', 10): 600, ('Hf', 10): 600} combat: {('Hd', 'solver'): 600, ('He', 'solver'): 600, ('Hf', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a': 1800}
settings: {('Hd', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hd', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('He', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('He', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hf', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hf', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('Hd', 'Machine A', 'Ironclad'): 50, ('Hd', 'Machine A', 'Necrobinder'): 50, ('Hd', 'Machine A', 'Defect'): 50, ('Hd', 'Machine A', 'Silent'): 50, ('Hd', 'Machine A', 'Fool'): 50, ('Hd', 'Machine A', 'Regent'): 50, ('He', 'Machine A', 'Ironclad'): 50, ('He', 'Machine A', 'Necrobinder'): 50, ('He', 'Machine A', 'Defect'): 50, ('He', 'Machine A', 'Silent'): 50, ('He', 'Machine A', 'Fool'): 50, ('He', 'Machine A', 'Regent'): 50, ('Hf', 'Machine A', 'Ironclad'): 50, ('Hf', 'Machine A', 'Necrobinder'): 50, ('Hf', 'Machine A', 'Defect'): 50, ('Hf', 'Machine A', 'Silent'): 50, ('Hf', 'Machine A', 'Fool'): 50, ('Hf', 'Machine A', 'Regent'): 50, ('Hd', 'Machine B', 'Ironclad'): 50, ('Hd', 'Machine B', 'Necrobinder'): 50, ('Hd', 'Machine B', 'Defect'): 50, ('Hd', 'Machine B', 'Silent'): 50, ('Hd', 'Machine B', 'Fool'): 50, ('Hd', 'Machine B', 'Regent'): 50, ('He', 'Machine B', 'Ironclad'): 50, ('He', 'Machine B', 'Necrobinder'): 50, ('He', 'Machine B', 'Defect'): 50, ('He', 'Machine B', 'Silent'): 50, ('He', 'Machine B', 'Fool'): 50, ('He', 'Machine B', 'Regent'): 50, ('Hf', 'Machine B', 'Ironclad'): 50, ('Hf', 'Machine B', 'Necrobinder'): 50, ('Hf', 'Machine B', 'Defect'): 50, ('Hf', 'Machine B', 'Silent'): 50, ('Hf', 'Machine B', 'Fool'): 50, ('Hf', 'Machine B', 'Regent'): 50}
seed prefixes: {'t10q': 1800}
pair set equal: {'Hd': True, 'He': True, 'Hf': True}
abnormal: []

## Table 9 Override rate per kind (override steps / total hybrid decision steps of that kind; run record by_kind hyb; all runs) + decision-file breakdown (normal runs)

| Arm | Kind | Overrides | Hybrid steps total | Override rate % | Fallbacks | a_s != a_p steps | Mean score gap of overrides | Overrides with a_s prob < 0.10 | < 0.05 | < 0.02 | < p_min (violation) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Hd | card_reward | 1561 | 10855 | 14.4 | 0 | 1561 | 0.0098 | 391 | 0 | 0 | 0 |
| Hd | shop | 1375 | 6559 | 21.0 | 0 | 911 | 0.0092 | 265 | 0 | 0 | 0 |
| Hd | relic | 161 | 1564 | 10.3 | 0 | 161 | 0.0143 | 36 | 0 | 0 | 0 |
| Hd | event | 365 | 4918 | 7.4 | 0 | 364 | 0.0042 | 107 | 0 | 0 | 0 |
| Hd | map | 1451 | 7720 | 18.8 | 0 | 1451 | 0.0072 | 165 | 0 | 0 | 0 |
| Hd | card_reward (decision files) | 1561 | 10855 | 14.4 | - | - | - | - | - | - | - |
| Hd | shop (decision files) | 911 | 3871 | 23.5 | - | - | - | - | - | - | - |
| Hd | relic (decision files) | 161 | 1564 | 10.3 | - | - | - | - | - | - | - |
| Hd | remove (decision files) | 1 | 2 | 50.0 | - | - | - | - | - | - | - |
| Hd | event (decision files) | 364 | 4916 | 7.4 | - | - | - | - | - | - | - |
| Hd | map (decision files) | 1451 | 7720 | 18.8 | - | - | - | - | - | - | - |
| Hd | Total (decision files) | 4449 | 28928 | 15.4 | - | - | - | - | - | - | - |
| He | card_reward | 2096 | 10851 | 19.3 | 0 | 2096 | 0.0096 | 943 | 520 | 0 | 0 |
| He | shop | 1667 | 6544 | 25.5 | 0 | 1131 | 0.0096 | 553 | 322 | 0 | 0 |
| He | relic | 197 | 1562 | 12.6 | 0 | 197 | 0.0134 | 79 | 47 | 0 | 0 |
| He | event | 440 | 4885 | 9.0 | 0 | 440 | 0.0044 | 194 | 104 | 0 | 0 |
| He | map | 1521 | 7764 | 19.6 | 0 | 1521 | 0.0073 | 264 | 106 | 0 | 0 |
| He | card_reward (decision files) | 2096 | 10851 | 19.3 | - | - | - | - | - | - | - |
| He | shop (decision files) | 1131 | 3900 | 29.0 | - | - | - | - | - | - | - |
| He | relic (decision files) | 197 | 1562 | 12.6 | - | - | - | - | - | - | - |
| He | remove (decision files) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| He | event (decision files) | 440 | 4883 | 9.0 | - | - | - | - | - | - | - |
| He | map (decision files) | 1521 | 7764 | 19.6 | - | - | - | - | - | - | - |
| He | Total (decision files) | 5385 | 28962 | 18.6 | - | - | - | - | - | - | - |
| Hf | card_reward | 2646 | 10815 | 24.5 | 0 | 2646 | 0.0104 | 1592 | 1171 | 716 | 0 |
| Hf | shop | 1999 | 6287 | 31.8 | 0 | 1409 | 0.0093 | 877 | 700 | 440 | 0 |
| Hf | relic | 251 | 1575 | 15.9 | 0 | 251 | 0.0133 | 140 | 106 | 60 | 0 |
| Hf | event | 615 | 4935 | 12.5 | 0 | 613 | 0.0042 | 389 | 305 | 200 | 0 |
| Hf | map | 1690 | 7756 | 21.8 | 0 | 1690 | 0.0073 | 392 | 229 | 104 | 0 |
| Hf | card_reward (decision files) | 2646 | 10815 | 24.5 | - | - | - | - | - | - | - |
| Hf | shop (decision files) | 1409 | 3800 | 37.1 | - | - | - | - | - | - | - |
| Hf | relic (decision files) | 251 | 1575 | 15.9 | - | - | - | - | - | - | - |
| Hf | remove (decision files) | 2 | 5 | 40.0 | - | - | - | - | - | - | - |
| Hf | event (decision files) | 613 | 4930 | 12.4 | - | - | - | - | - | - | - |
| Hf | map (decision files) | 1690 | 7756 | 21.8 | - | - | - | - | - | - | - |
| Hf | Total (decision files) | 6611 | 28881 | 22.9 | - | - | - | - | - | - | - |

## Table 10 Non-combat deaths / Abyssal Baths (normal runs)

| Arm | Non-combat death runs | Baths entries | Runs entering | First-screen option | Linger count | Exit count | Died in Baths (non-combat death + last decision is Baths) | Death % after entering | Non-combat death location (machine seed character act/floor last decision) | Baths option counts (decision files) |
|---|---|---|---|---|---|---|---|---|---|---|
| Hd | 1 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | Machine A t10q_0000292 Necrobinder 1/9 Brain Leech | Abstain 45 |
| He | 1 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | Machine A t10q_0000292 Necrobinder 1/9 Brain Leech | Abstain 45 |
| Hf | 2 | 46 | 46 | Abstain 46 | 0 | 0 | 0 | 0.0 | Machine A t10q_0000268 Necrobinder 3/6 THERMAE_NONUPEIPE.title; Machine A t10q_0000292 Necrobinder 1/9 Brain Leech | Abstain 46 |

## Table 11 Map path / normal fights

| Arm | Map decisions with an elite option | Chose elite | Chose elite % | Normal fights per run (normal runs) | Elite fights per run |
|---|---|---|---|---|---|
| Hd | 2261 | 601 | 26.6 | 11.31 | 3.97 |
| He | 2265 | 630 | 27.8 | 11.22 | 4.03 |
| Hf | 2242 | 684 | 30.5 | 11.10 | 4.12 |
hyb settings: {('Hd', (0.05, 0.0)): 600, ('He', (0.02, 0.0)): 600, ('Hf', (0.005, 0.0)): 600}

## Table 12 Pre-registered reading aid (He / Hf each vs Hd; both machines pooled)

| Arm | Win % (arm / Hd) | Win >= Hd | Act 2 boss b/c p | Act 2 not significantly worse (p >= 0.05 or arm higher) | Win b/c p | Non-combat death runs | <= 5 | Can replace Hd | Win or Act 2 significantly worse than Hd |
|---|---|---|---|---|---|---|---|---|---|
| He | 6.5 / 8.2 | False | 40/39 1.0000 | True | 11/21 0.1102 | 1 | True | False | False |
| Hf | 7.3 / 8.2 | False | 61/55 0.6427 | True | 17/22 0.5224 | 2 | True | False | False |
Hd noncombat deaths: 1
