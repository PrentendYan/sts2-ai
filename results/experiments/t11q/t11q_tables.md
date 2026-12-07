# Table 1 Main table (A10, six heroes, combat VeryHigh / 30000 ms / DOP 2, all exploration 0; abnormal games excluded from denominator)

| arm | games (normal) | abnormal games | abnormal % | Act 1 boss % | Act 2 boss % | first Act 3 boss % | win % | mean floor reached | CPU s per game | wall s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| Hd2 | 600 | 0 | 0.0 | 92.8 | 70.0 | 30.3 | 7.2 | 43.7 | 352.7 | 205.0 |
| Hd3 | 600 | 0 | 0.0 | 93.2 | 72.7 | 32.8 | 8.8 | 44.1 | 375.8 | 218.4 |
| Hn2 | 600 | 0 | 0.0 | 91.3 | 68.3 | 26.3 | 6.7 | 42.9 | 374.7 | 217.7 |

## Table 2 McNemar (same machine, same seed, paired, both games normal; exact two-sided; b = compare arm passed and baseline did not, c = baseline passed and compare arm did not)

| comparison | scope | metric | pairs | compare arm % | baseline arm % | diff (pt) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Hd3 vs Hd2 | both | WIN | 600 | 8.8 | 7.2 | +1.7 | 38 | 28 | 0.2678 |
| Hd3 vs Hd2 | both | B2 | 600 | 72.7 | 70.0 | +2.7 | 88 | 72 | 0.2356 |
| Hd3 vs Hd2 | both | B3a | 600 | 32.8 | 30.3 | +2.5 | 89 | 74 | 0.2728 |
| Hd3 vs Hd2 | both | B1 | 600 | 93.2 | 92.8 | +0.3 | 27 | 25 | 0.8899 |
| Hd3 vs Hd2 | machine A | WIN | 300 | 11.3 | 8.0 | +3.3 | 24 | 14 | 0.1433 |
| Hd3 vs Hd2 | machine A | B2 | 300 | 74.3 | 70.7 | +3.7 | 43 | 32 | 0.2480 |
| Hd3 vs Hd2 | machine A | B3a | 300 | 36.0 | 33.3 | +2.7 | 49 | 41 | 0.4608 |
| Hd3 vs Hd2 | machine A | B1 | 300 | 93.7 | 93.0 | +0.7 | 14 | 12 | 0.8450 |
| Hd3 vs Hd2 | machine B | WIN | 300 | 6.3 | 6.3 | +0.0 | 14 | 14 | 1.0000 |
| Hd3 vs Hd2 | machine B | B2 | 300 | 71.0 | 69.3 | +1.7 | 45 | 40 | 0.6646 |
| Hd3 vs Hd2 | machine B | B3a | 300 | 29.7 | 27.3 | +2.3 | 40 | 33 | 0.4828 |
| Hd3 vs Hd2 | machine B | B1 | 300 | 92.7 | 92.7 | +0.0 | 13 | 13 | 1.0000 |
| Hn2 vs Hd2 | both | WIN | 600 | 6.7 | 7.2 | -0.5 | 30 | 33 | 0.8013 |
| Hn2 vs Hd2 | both | B2 | 600 | 68.3 | 70.0 | -1.7 | 76 | 86 | 0.4796 |
| Hn2 vs Hd2 | both | B3a | 600 | 26.3 | 30.3 | -4.0 | 61 | 85 | 0.0566 |
| Hn2 vs Hd2 | both | B1 | 600 | 91.3 | 92.8 | -1.5 | 20 | 29 | 0.2529 |
| Hn2 vs Hd2 | machine A | WIN | 300 | 7.0 | 8.0 | -1.0 | 17 | 20 | 0.7428 |
| Hn2 vs Hd2 | machine A | B2 | 300 | 71.0 | 70.7 | +0.3 | 39 | 38 | 1.0000 |
| Hn2 vs Hd2 | machine A | B3a | 300 | 27.3 | 33.3 | -6.0 | 34 | 52 | 0.0662 |
| Hn2 vs Hd2 | machine A | B1 | 300 | 93.3 | 93.0 | +0.3 | 11 | 10 | 1.0000 |
| Hn2 vs Hd2 | machine B | WIN | 300 | 6.3 | 6.3 | +0.0 | 13 | 13 | 1.0000 |
| Hn2 vs Hd2 | machine B | B2 | 300 | 65.7 | 69.3 | -3.7 | 37 | 48 | 0.2780 |
| Hn2 vs Hd2 | machine B | B3a | 300 | 25.3 | 27.3 | -2.0 | 27 | 33 | 0.5190 |
| Hn2 vs Hd2 | machine B | B1 | 300 | 89.3 | 92.7 | -3.3 | 9 | 19 | 0.0872 |

## Table 3 Boss fights (games entered / fight win rate; fights, normal games)

| arm | Act 1 boss entered | win rate | Act 2 boss entered | win rate | final boss 1 entered | win rate | final boss 2 entered | win rate |
|---|---|---|---|---|---|---|---|---|
| Hd2 | 587 | 94.9 | 536 | 78.4 | 376 | 48.4 | 182 | 23.6 |
| Hd3 | 583 | 95.9 | 533 | 81.8 | 401 | 49.1 | 197 | 26.9 |
| Hn2 | 589 | 93.0 | 508 | 80.7 | 357 | 44.3 | 158 | 25.3 |
boss_idx seen: {(1, 1): 1759, (2, 1): 1577, (3, 1): 1134, (3, 2): 537}

## Table 4 win % by hero / by machine (Act 2 boss %; normal game count)

| group | Hd2 | Hd3 | Hn2 | Hd3 vs Hd2 b/c p | Hn2 vs Hd2 b/c p |
|---|---|---|---|---|---|
| Ironclad | 18.0 (88.0; n=100) | 24.0 (90.0; n=100) | 20.0 (93.0; n=100) | 15/9 0.307 | 14/12 0.845 |
| Silent | 1.0 (50.0; n=100) | 1.0 (58.0; n=100) | 0.0 (47.0; n=100) | 1/1 1.000 | 0/1 1.000 |
| Defect | 9.0 (86.0; n=100) | 9.0 (86.0; n=100) | 10.0 (85.0; n=100) | 7/7 1.000 | 8/7 1.000 |
| Regent | 5.0 (68.0; n=100) | 9.0 (73.0; n=100) | 5.0 (65.0; n=100) | 8/4 0.388 | 5/5 1.000 |
| Necrobinder | 3.0 (59.0; n=100) | 4.0 (62.0; n=100) | 4.0 (57.0; n=100) | 3/2 1.000 | 3/2 1.000 |
| Fool | 7.0 (69.0; n=100) | 6.0 (67.0; n=100) | 1.0 (63.0; n=100) | 4/5 1.000 | 0/6 0.031 |
| machine A | 8.0 (70.7; n=300) | 11.3 (74.3; n=300) | 7.0 (71.0; n=300) | 24/14 0.143 | 17/20 0.743 |
| machine B | 6.3 (69.3; n=300) | 6.3 (71.0; n=300) | 6.3 (65.7; n=300) | 14/14 1.000 | 13/13 1.000 |

## Table 5 Decision attribution (override steps [draft_by scorer] / fallback steps / policy-network steps; all games, run record draft.by_kind)

| arm | card_reward | shop | relic | remove | event | map | rest | override total | fallback total | fallback / (hybrid steps + fallback) % | scorer_error | fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hd2 | 1572 / 0 / 9345 | 1439 / 0 / 5386 | 162 / 0 / 1415 | 0 / 0 / 0 | 330 / 0 / 4623 | 1483 / 0 / 6326 | 0 / 0 / 6517 | 4986 | 0 | 0.0 | 0 | - |
| Hd3 | 1596 / 0 / 9413 | 1682 / 0 / 6210 | 167 / 0 / 1428 | 0 / 0 / 0 | 324 / 0 / 4741 | 1415 / 0 / 6369 | 0 / 0 / 6176 | 5184 | 0 | 0.0 | 0 | - |
| Hn2 | 1735 / 0 / 10069 | 1340 / 0 / 4939 | 149 / 0 / 1409 | 0 / 0 / 0 | 295 / 0 / 4197 | 0 / 0 / 7289 | 0 / 0 / 5453 | 3519 | 0 | 0.0 | 0 | - |

## Table 6 Rest site behavior (rest site option decisions, normal-game decision files)

| arm | rest site decisions | heal | smith | other | heal % | rest site decisions at full HP | of which heal | other options detail |
|---|---|---|---|---|---|---|---|---|
| Hd2 | 5031 | 3393 | 1486 | 152 | 67.4 | 986 | 315 | COOK 1; DIG 24; KINDLE 23; LIFT 2; RESTORE 102 |
| Hd3 | 4814 | 3323 | 1362 | 129 | 69.0 | 900 | 270 | DIG 27; KINDLE 26; LIFT 3; RESTORE 73 |
| Hn2 | 4351 | 3136 | 1102 | 113 | 72.1 | 678 | 203 | DIG 19; KINDLE 22; LIFT 5; RESTORE 67 |

## Table 7 Card reward skip rate / final deck

| arm | overall skip rate (screens with a skip option) | final deck size (normal-game mean) | deck size in won games | skip rate by hero |
|---|---|---|---|---|
| Hd2 | 18.4% (2001/10874) | 30.2 (n=600) | 33.2 (n=43) | Iron 14.6; Sile 19.3; Defe 16.9; Rege 17.7; Necr 18.2; Fool 24.4 |
| Hd3 | 15.9% (1751/10981) | 31.2 (n=600) | 33.3 (n=53) | Iron 15.4; Sile 15.8; Defe 13.1; Rege 15.6; Necr 14.3; Fool 21.8 |
| Hn2 | 17.7% (2088/11773) | 31.2 (n=600) | 35.0 (n=40) | Iron 13.6; Sile 19.3; Defe 17.0; Rege 18.6; Necr 17.5; Fool 21.3 |

## Table 8 Solver stats (per-game mean, normal games)

| arm | searches | ms per search | time-limit hit share | failures | policy fallback | solver_errors games |
|---|---|---|---|---|---|---|
| Hd2 | 19.3 | 10412 | 9.5 | 0 | 598 | 211 |
| Hd3 | 19.7 | 10915 | 11.0 | 0 | 613 | 212 |
| Hn2 | 20.9 | 10247 | 9.3 | 0 | 622 | 210 |

## Validity

- Hd2: abnormal 0/600 = 0.0% (limit 5%); fallback 0/32081 = 0.0% (limit 1%)
- Hd3: abnormal 0/600 = 0.0% (limit 5%); fallback 0/33345 = 0.0% (limit 1%)
- Hn2: abnormal 0/600 = 0.0% (limit 5%); fallback 0/24133 = 0.0% (limit 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('Hd2', 'ok'): 600, ('Hd3', 'ok'): 600, ('Hn2', 'ok'): 600}
end_kind: {('Hd2', 'death_combat'): 557, ('Hd2', 'victory'): 43, ('Hd3', 'death_combat'): 546, ('Hd3', 'victory'): 53, ('Hd3', 'death_noncombat'): 1, ('Hn2', 'death_combat'): 558, ('Hn2', 'death_noncombat'): 2, ('Hn2', 'victory'): 40}
asc: {('Hd2', 10): 600, ('Hd3', 10): 600, ('Hn2', 10): 600} combat: {('Hd2', 'solver'): 600, ('Hd3', 'solver'): 600, ('Hn2', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a': 1800}
settings: {('Hd2', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hd2', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hd3', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hd3', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hn2', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hn2', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('Hd2', 'machine A', 'Ironclad'): 50, ('Hd2', 'machine A', 'Necrobinder'): 50, ('Hd2', 'machine A', 'Defect'): 50, ('Hd2', 'machine A', 'Silent'): 50, ('Hd2', 'machine A', 'Fool'): 50, ('Hd2', 'machine A', 'Regent'): 50, ('Hd3', 'machine A', 'Ironclad'): 50, ('Hd3', 'machine A', 'Necrobinder'): 50, ('Hd3', 'machine A', 'Defect'): 50, ('Hd3', 'machine A', 'Silent'): 50, ('Hd3', 'machine A', 'Fool'): 50, ('Hd3', 'machine A', 'Regent'): 50, ('Hn2', 'machine A', 'Ironclad'): 50, ('Hn2', 'machine A', 'Necrobinder'): 50, ('Hn2', 'machine A', 'Defect'): 50, ('Hn2', 'machine A', 'Silent'): 50, ('Hn2', 'machine A', 'Fool'): 50, ('Hn2', 'machine A', 'Regent'): 50, ('Hd2', 'machine B', 'Ironclad'): 50, ('Hd2', 'machine B', 'Necrobinder'): 50, ('Hd2', 'machine B', 'Defect'): 50, ('Hd2', 'machine B', 'Silent'): 50, ('Hd2', 'machine B', 'Fool'): 50, ('Hd2', 'machine B', 'Regent'): 50, ('Hd3', 'machine B', 'Ironclad'): 50, ('Hd3', 'machine B', 'Necrobinder'): 50, ('Hd3', 'machine B', 'Defect'): 50, ('Hd3', 'machine B', 'Silent'): 50, ('Hd3', 'machine B', 'Fool'): 50, ('Hd3', 'machine B', 'Regent'): 50, ('Hn2', 'machine B', 'Ironclad'): 50, ('Hn2', 'machine B', 'Necrobinder'): 50, ('Hn2', 'machine B', 'Defect'): 50, ('Hn2', 'machine B', 'Silent'): 50, ('Hn2', 'machine B', 'Fool'): 50, ('Hn2', 'machine B', 'Regent'): 50}
seed prefixes: {'t11q': 1800}
pair set equal: {'Hd2': True, 'Hd3': True, 'Hn2': True}
abnormal: []

## Table 9 override rate by kind (override steps / total hybrid decision steps of that kind; run record by_kind hyb; all games) + decision-file detail (normal games)

| arm | kind | override | hybrid steps | override rate % | fallback | a_s != a_p steps | override mean score gap | override with a_s prob < 0.10 | < 0.05 | < 0.02 | < p_min (violation) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Hd2 | card_reward | 1572 | 10917 | 14.4 | 0 | 1572 | 0.0100 | 405 | 0 | 0 | 0 |
| Hd2 | shop | 1439 | 6825 | 21.1 | 0 | 949 | 0.0099 | 290 | 0 | 0 | 0 |
| Hd2 | relic | 162 | 1577 | 10.3 | 0 | 162 | 0.0111 | 40 | 0 | 0 | 0 |
| Hd2 | event | 330 | 4953 | 6.7 | 0 | 330 | 0.0045 | 95 | 0 | 0 | 0 |
| Hd2 | map | 1483 | 7809 | 19.0 | 0 | 1483 | 0.0075 | 158 | 0 | 0 | 0 |
| Hd2 | card_reward (decision files) | 1572 | 10917 | 14.4 | - | - | - | - | - | - | - |
| Hd2 | shop (decision files) | 949 | 3902 | 24.3 | - | - | - | - | - | - | - |
| Hd2 | relic (decision files) | 162 | 1577 | 10.3 | - | - | - | - | - | - | - |
| Hd2 | remove (decision files) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| Hd2 | event (decision files) | 330 | 4951 | 6.7 | - | - | - | - | - | - | - |
| Hd2 | map (decision files) | 1483 | 7809 | 19.0 | - | - | - | - | - | - | - |
| Hd2 | total (decision files) | 4496 | 29158 | 15.4 | - | - | - | - | - | - | - |
| Hd3 | card_reward | 1596 | 11009 | 14.5 | 0 | 1596 | 0.0297 | 424 | 0 | 0 | 0 |
| Hd3 | shop | 1682 | 7892 | 21.3 | 0 | 1018 | 0.0233 | 303 | 0 | 0 | 0 |
| Hd3 | relic | 167 | 1595 | 10.5 | 0 | 167 | 0.0321 | 39 | 0 | 0 | 0 |
| Hd3 | event | 324 | 5065 | 6.4 | 0 | 324 | 0.0169 | 82 | 0 | 0 | 0 |
| Hd3 | map | 1415 | 7784 | 18.2 | 0 | 1415 | 0.0210 | 146 | 0 | 0 | 0 |
| Hd3 | card_reward (decision files) | 1596 | 11009 | 14.5 | - | - | - | - | - | - | - |
| Hd3 | shop (decision files) | 1018 | 4421 | 23.0 | - | - | - | - | - | - | - |
| Hd3 | relic (decision files) | 167 | 1595 | 10.5 | - | - | - | - | - | - | - |
| Hd3 | remove (decision files) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| Hd3 | event (decision files) | 324 | 5063 | 6.4 | - | - | - | - | - | - | - |
| Hd3 | map (decision files) | 1415 | 7784 | 18.2 | - | - | - | - | - | - | - |
| Hd3 | total (decision files) | 4520 | 29874 | 15.1 | - | - | - | - | - | - | - |
| Hn2 | card_reward | 1735 | 11804 | 14.7 | 0 | 1735 | 0.0105 | 455 | 0 | 0 | 0 |
| Hn2 | shop | 1340 | 6279 | 21.3 | 0 | 880 | 0.0097 | 275 | 0 | 0 | 0 |
| Hn2 | relic | 149 | 1558 | 9.6 | 0 | 149 | 0.0113 | 40 | 0 | 0 | 0 |
| Hn2 | event | 295 | 4492 | 6.6 | 0 | 295 | 0.0044 | 92 | 0 | 0 | 0 |
| Hn2 | card_reward (decision files) | 1735 | 11804 | 14.7 | - | - | - | - | - | - | - |
| Hn2 | shop (decision files) | 880 | 3606 | 24.4 | - | - | - | - | - | - | - |
| Hn2 | relic (decision files) | 149 | 1558 | 9.6 | - | - | - | - | - | - | - |
| Hn2 | remove (decision files) | 0 | 3 | 0.0 | - | - | - | - | - | - | - |
| Hn2 | event (decision files) | 295 | 4489 | 6.6 | - | - | - | - | - | - | - |
| Hn2 | total (decision files) | 3059 | 21460 | 14.3 | - | - | - | - | - | - | - |

## Table 10 Non-combat deaths / Abyssal Baths (normal games)

| arm | non-combat death games | Baths entries | games entered | first-screen option | Linger count | Exit count | died in Baths (non-combat death + last decision is Baths) | death after entry % | non-combat death location (machine seed hero act/floor last decision) | Baths option counts (decision files) |
|---|---|---|---|---|---|---|---|---|---|---|
| Hd2 | 0 | 41 | 41 | Abstain 41 | 0 | 0 | 0 | 0.0 | - | Abstain 41 |
| Hd3 | 1 | 40 | 40 | Abstain 40 | 0 | 0 | 0 | 0.0 | machine A t11q_0000091 Silent 2/5 Doll Room | Abstain 40 |
| Hn2 | 2 | 34 | 34 | Abstain 34 | 0 | 0 | 0 | 0.0 | machine A t11q_0000004 Necrobinder 3/13 Hungry for Mushrooms; machine A t11q_0000057 Regent 3/13 card_reward | Abstain 34 |

## Table 11 Map path / normal fights

| arm | map decisions with an elite option | elite chosen | elite chosen % | normal fights per game (normal games) | elite fights per game |
|---|---|---|---|---|---|
| Hd2 | 2186 | 568 | 26.0 | 11.46 | 3.96 |
| Hd3 | 2160 | 572 | 26.5 | 11.17 | 4.39 |
| Hn2 | 2031 | 406 | 20.0 | 13.20 | 3.84 |
hyb settings: {('Hd2', (0.05, 0.0)): 600, ('Hd3', (0.05, 0.0)): 600, ('Hn2', (0.05, 0.0)): 600}

## Table 12 pre-registered reading aid (both machines pooled, paired McNemar)

| comparison | win % (arm / Hd2) | diff (pt) | win b/c p | Act 2 boss % (arm / Hd2) | Act 2 boss b/c p | non-combat death games (arm / Hd2) |
|---|---|---|---|---|---|---|
| Hd3 vs Hd2 | 8.8 / 7.2 | +1.7 | 38/28 0.2678 | 72.7 / 70.0 | 88/72 0.2356 | 1 / 0 |
| Hn2 vs Hd2 | 6.7 / 7.2 | -0.5 | 30/33 0.8013 | 68.3 / 70.0 | 76/86 0.4796 | 2 / 0 |
- (a) v3: win diff +1.7 pt (threshold +1.0), Act 2 boss p 0.2356 (v3 higher) -> use v3 for acceptance; v3 significantly worse (discard condition): False
- (b) drop map path: win diff -0.5 pt (threshold +1.0), Act 2 boss p 0.4796 (Hn2 not higher) -> keep map path

## Table 13 Hd3 vs Hd2 scorer top-choice agreement rate (same machine, same seed, paired; the two games' decision sequences are compared step by step from the start, keeping only the common prefix where kind + candidate-set hash match, stopping at the first difference; only steps with a hybrid record on both sides are counted)

| kind | comparable steps | same top choice | agreement % |
|---|---|---|---|
| card_reward | 1427 | 1290 | 90.4 |
| shop | 462 | 396 | 85.7 |
| relic | 653 | 590 | 90.4 |
| remove | 2 | 2 | 100.0 |
| event | 776 | 732 | 94.3 |
| map | 1328 | 1083 | 81.6 |
| total | 4648 | 4093 | 88.1 |
mean common-prefix length (steps) 8.8 (pairs 600)
