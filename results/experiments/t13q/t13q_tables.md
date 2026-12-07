# Table 1 Main table (A10, six heroes, combat VeryHigh / 30000 ms / DOP 2, all exploration 0; abnormal games excluded from denominator)

| arm | games (normal) | abnormal games | abnormal % | Act 1 boss % | Act 2 boss % | first Act 3 boss % | win % | mean floor reached | CPU s per game | wall s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 600 | 0 | 0.0 | 93.5 | 72.0 | 28.3 | 9.0 | 44.1 | 372.0 | 218.0 |
| W3 | 600 | 0 | 0.0 | 93.3 | 71.8 | 29.3 | 8.8 | 44.0 | 371.9 | 218.0 |
| WA | 600 | 0 | 0.0 | 88.5 | 68.2 | 31.7 | 9.3 | 42.4 | 371.8 | 218.0 |

## Table 2 McNemar (same machine, same seed, paired, both games normal; exact two-sided; b = compare arm passed and baseline did not, c = baseline passed and compare arm did not)

| comparison | scope | metric | pairs | compare arm % | baseline arm % | diff (pt) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| W3 vs B | both | WIN | 600 | 8.8 | 9.0 | -0.2 | 5 | 6 | 1.0000 |
| W3 vs B | both | B2 | 600 | 71.8 | 72.0 | -0.2 | 4 | 5 | 1.0000 |
| W3 vs B | both | B3a | 600 | 29.3 | 28.3 | +1.0 | 23 | 17 | 0.4296 |
| W3 vs B | both | B1 | 600 | 93.3 | 93.5 | -0.2 | 0 | 1 | 1.0000 |
| W3 vs B | machine A | WIN | 300 | 11.0 | 11.0 | +0.0 | 3 | 3 | 1.0000 |
| W3 vs B | machine A | B2 | 300 | 74.7 | 75.0 | -0.3 | 3 | 4 | 1.0000 |
| W3 vs B | machine A | B3a | 300 | 32.0 | 30.7 | +1.3 | 14 | 10 | 0.5413 |
| W3 vs B | machine A | B1 | 300 | 92.7 | 93.0 | -0.3 | 0 | 1 | 1.0000 |
| W3 vs B | machine B | WIN | 300 | 6.7 | 7.0 | -0.3 | 2 | 3 | 1.0000 |
| W3 vs B | machine B | B2 | 300 | 69.0 | 69.0 | +0.0 | 1 | 1 | 1.0000 |
| W3 vs B | machine B | B3a | 300 | 26.7 | 26.0 | +0.7 | 9 | 7 | 0.8036 |
| W3 vs B | machine B | B1 | 300 | 94.0 | 94.0 | +0.0 | 0 | 0 | 1.0000 |
| WA vs B | both | WIN | 600 | 9.3 | 9.0 | +0.3 | 27 | 25 | 0.8899 |
| WA vs B | both | B2 | 600 | 68.2 | 72.0 | -3.8 | 48 | 71 | 0.0433 |
| WA vs B | both | B3a | 600 | 31.7 | 28.3 | +3.3 | 73 | 53 | 0.0901 |
| WA vs B | both | B1 | 600 | 88.5 | 93.5 | -5.0 | 9 | 39 | 0.0000 |
| WA vs B | machine A | WIN | 300 | 11.3 | 11.0 | +0.3 | 15 | 14 | 1.0000 |
| WA vs B | machine A | B2 | 300 | 70.0 | 75.0 | -5.0 | 24 | 39 | 0.0769 |
| WA vs B | machine A | B3a | 300 | 34.3 | 30.7 | +3.7 | 42 | 31 | 0.2416 |
| WA vs B | machine A | B1 | 300 | 89.7 | 93.0 | -3.3 | 6 | 16 | 0.0525 |
| WA vs B | machine B | WIN | 300 | 7.3 | 7.0 | +0.3 | 12 | 11 | 1.0000 |
| WA vs B | machine B | B2 | 300 | 66.3 | 69.0 | -2.7 | 24 | 32 | 0.3497 |
| WA vs B | machine B | B3a | 300 | 29.0 | 26.0 | +3.0 | 31 | 22 | 0.2717 |
| WA vs B | machine B | B1 | 300 | 87.3 | 94.0 | -6.7 | 3 | 23 | 0.0001 |
| WA vs W3 | both | WIN | 600 | 9.3 | 8.8 | +0.5 | 30 | 27 | 0.7914 |
| WA vs W3 | both | B2 | 600 | 68.2 | 71.8 | -3.7 | 50 | 72 | 0.0568 |
| WA vs W3 | both | B3a | 600 | 31.7 | 29.3 | +2.3 | 68 | 54 | 0.2391 |
| WA vs W3 | both | B1 | 600 | 88.5 | 93.3 | -4.8 | 9 | 38 | 0.0000 |
| WA vs W3 | machine A | WIN | 300 | 11.3 | 11.0 | +0.3 | 16 | 15 | 1.0000 |
| WA vs W3 | machine A | B2 | 300 | 70.0 | 74.7 | -4.7 | 26 | 40 | 0.1089 |
| WA vs W3 | machine A | B3a | 300 | 34.3 | 32.0 | +2.3 | 38 | 31 | 0.4704 |
| WA vs W3 | machine A | B1 | 300 | 89.7 | 92.7 | -3.0 | 6 | 15 | 0.0784 |
| WA vs W3 | machine B | WIN | 300 | 7.3 | 6.7 | +0.7 | 14 | 12 | 0.8450 |
| WA vs W3 | machine B | B2 | 300 | 66.3 | 69.0 | -2.7 | 24 | 32 | 0.3497 |
| WA vs W3 | machine B | B3a | 300 | 29.0 | 26.7 | +2.3 | 30 | 23 | 0.4101 |
| WA vs W3 | machine B | B1 | 300 | 87.3 | 94.0 | -6.7 | 3 | 23 | 0.0001 |

## Table 3 Boss fights (games entered / fight win rate; fights, normal games)

| arm | Act 1 boss entered | win rate | Act 2 boss entered | win rate | final boss 1 entered | win rate | final boss 2 entered | win rate |
|---|---|---|---|---|---|---|---|---|
| B | 593 | 94.6 | 527 | 82.0 | 391 | 43.5 | 170 | 31.8 |
| W3 | 592 | 94.6 | 527 | 81.8 | 388 | 45.4 | 176 | 30.1 |
| WA | 578 | 91.9 | 485 | 84.3 | 377 | 50.4 | 190 | 29.5 |
boss_idx seen: {(1, 1): 1763, (2, 1): 1539, (3, 1): 1156, (3, 2): 536}

## Table 4 win % by hero / by machine (Act 2 boss %; normal game count)

| group | B | W3 | WA | W3 vs B b/c p | WA vs B b/c p | WA vs W3 b/c p |
|---|---|---|---|---|---|---|
| Ironclad | 24.0 (89.0; n=100) | 22.0 (88.0; n=100) | 26.0 (85.0; n=100) | 0/2 0.500 | 13/11 0.839 | 15/11 0.557 |
| Silent | 1.0 (54.0; n=100) | 1.0 (55.0; n=100) | 0.0 (46.0; n=100) | 0/0 1.000 | 0/1 1.000 | 0/1 1.000 |
| Defect | 4.0 (84.0; n=100) | 5.0 (84.0; n=100) | 9.0 (84.0; n=100) | 1/0 1.000 | 6/1 0.125 | 6/2 0.289 |
| Regent | 8.0 (72.0; n=100) | 10.0 (72.0; n=100) | 8.0 (69.0; n=100) | 2/0 0.500 | 3/3 1.000 | 3/5 0.727 |
| Necrobinder | 8.0 (60.0; n=100) | 4.0 (59.0; n=100) | 6.0 (60.0; n=100) | 0/4 0.125 | 3/5 0.727 | 5/3 0.727 |
| Fool | 9.0 (73.0; n=100) | 11.0 (73.0; n=100) | 7.0 (65.0; n=100) | 2/0 0.500 | 2/4 0.688 | 1/5 0.219 |
| machine A | 11.0 (75.0; n=300) | 11.0 (74.7; n=300) | 11.3 (70.0; n=300) | 3/3 1.000 | 15/14 1.000 | 16/15 1.000 |
| machine B | 7.0 (69.0; n=300) | 6.7 (69.0; n=300) | 7.3 (66.3; n=300) | 2/3 1.000 | 12/11 1.000 | 14/12 0.845 |

## Table 5 Decision attribution (override steps [draft_by scorer] / fallback steps / policy-network steps; all games, run record draft.by_kind)

| arm | card_reward | shop | relic | remove | event | map | rest | override total | fallback total | fallback / (hybrid steps + fallback) % | scorer_error | fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 1570 / 0 / 9406 | 1508 / 0 / 5940 | 169 / 0 / 1424 | 0 / 0 / 0 | 305 / 0 / 4761 | 1379 / 0 / 6420 | 0 / 0 / 6292 | 4931 | 0 | 0.0 | 0 | - |
| W3 | 1554 / 0 / 9426 | 1509 / 0 / 5887 | 162 / 0 / 1429 | 0 / 0 / 0 | 314 / 0 / 4749 | 1371 / 0 / 6354 | 0 / 0 / 6281 | 4910 | 0 | 0.0 | 0 | - |
| WA | 1603 / 0 / 9320 | 1440 / 0 / 5381 | 165 / 0 / 1375 | 0 / 0 / 0 | 296 / 0 / 4568 | 1375 / 0 / 5719 | 0 / 0 / 5715 | 4879 | 0 | 0.0 | 0 | - |

## Table 6 Rest site behavior (rest site option decisions, normal-game decision files)

| arm | rest site decisions | heal | smith | other | heal % | rest site decisions at full HP | of which heal | other options detail |
|---|---|---|---|---|---|---|---|---|
| B | 4882 | 3338 | 1410 | 134 | 68.4 | 897 | 269 | DIG 36; KINDLE 54; LIFT 5; RESTORE 39 |
| W3 | 4873 | 3331 | 1408 | 134 | 68.4 | 898 | 273 | DIG 38; KINDLE 54; LIFT 4; RESTORE 38 |
| WA | 4519 | 3202 | 1196 | 121 | 70.9 | 756 | 249 | DIG 36; HATCH 1; KINDLE 47; LIFT 4; RESTORE 33 |

## Table 7 Card reward skip rate / final deck

| arm | overall skip rate (screens with a skip option) | final deck size (normal-game mean) | deck size in won games | skip rate by hero |
|---|---|---|---|---|
| B | 16.6% (1823/10950) | 30.7 (n=600) | 33.3 (n=54) | Iron 16.3; Sile 16.4; Defe 13.9; Rege 16.5; Necr 16.0; Fool 20.9 |
| W3 | 16.8% (1841/10954) | 30.7 (n=600) | 32.7 (n=53) | Iron 16.5; Sile 15.9; Defe 14.1; Rege 16.5; Necr 17.0; Fool 21.0 |
| WA | 17.9% (1947/10888) | 29.9 (n=600) | 32.8 (n=56) | Iron 16.9; Sile 16.8; Defe 15.4; Rege 19.4; Necr 18.8; Fool 20.6 |

## Table 8 Solver stats (per-game mean, normal games)

| arm | searches | ms per search | time-limit hit share | failures | policy fallback | solver_errors games |
|---|---|---|---|---|---|---|
| B | 19.5 | 10979 | 11.0 | 0 | 624 | 218 |
| W3 | 19.5 | 11008 | 11.1 | 1 | 610 | 220 |
| WA | 19.4 | 11051 | 11.4 | 1 | 544 | 199 |

## Validity

- B: abnormal 0/600 = 0.0% (limit 5%); fallback 0/32882 = 0.0% (limit 1%)
- W3: abnormal 0/600 = 0.0% (limit 5%); fallback 0/32755 = 0.0% (limit 1%)
- WA: abnormal 0/600 = 0.0% (limit 5%); fallback 0/31242 = 0.0% (limit 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('B', 'ok'): 600, ('W3', 'ok'): 600, ('WA', 'ok'): 600}
end_kind: {('B', 'victory'): 54, ('B', 'death_combat'): 546, ('W3', 'victory'): 53, ('W3', 'death_combat'): 547, ('WA', 'death_combat'): 543, ('WA', 'victory'): 56, ('WA', 'death_noncombat'): 1}
asc: {('B', 10): 600, ('W3', 10): 600, ('WA', 10): 600} combat: {('B', 'solver'): 600, ('W3', 'solver'): 600, ('WA', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a+wh_e23a698': 1800}
settings: {('B', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('B', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('W3', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "win_act3", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('W3', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "win_act3", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('WA', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "win_all", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('WA', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "win_all", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('B', 'machine A', 'Ironclad'): 50, ('B', 'machine A', 'Necrobinder'): 50, ('B', 'machine A', 'Defect'): 50, ('B', 'machine A', 'Silent'): 50, ('B', 'machine A', 'Fool'): 50, ('B', 'machine A', 'Regent'): 50, ('W3', 'machine A', 'Ironclad'): 50, ('W3', 'machine A', 'Necrobinder'): 50, ('W3', 'machine A', 'Defect'): 50, ('W3', 'machine A', 'Silent'): 50, ('W3', 'machine A', 'Fool'): 50, ('W3', 'machine A', 'Regent'): 50, ('WA', 'machine A', 'Ironclad'): 50, ('WA', 'machine A', 'Necrobinder'): 50, ('WA', 'machine A', 'Defect'): 50, ('WA', 'machine A', 'Silent'): 50, ('WA', 'machine A', 'Fool'): 50, ('WA', 'machine A', 'Regent'): 50, ('B', 'machine B', 'Ironclad'): 50, ('B', 'machine B', 'Necrobinder'): 50, ('B', 'machine B', 'Defect'): 50, ('B', 'machine B', 'Silent'): 50, ('B', 'machine B', 'Fool'): 50, ('B', 'machine B', 'Regent'): 50, ('W3', 'machine B', 'Ironclad'): 50, ('W3', 'machine B', 'Necrobinder'): 50, ('W3', 'machine B', 'Defect'): 50, ('W3', 'machine B', 'Silent'): 50, ('W3', 'machine B', 'Fool'): 50, ('W3', 'machine B', 'Regent'): 50, ('WA', 'machine B', 'Ironclad'): 50, ('WA', 'machine B', 'Necrobinder'): 50, ('WA', 'machine B', 'Defect'): 50, ('WA', 'machine B', 'Silent'): 50, ('WA', 'machine B', 'Fool'): 50, ('WA', 'machine B', 'Regent'): 50}
seed prefixes: {'t13q': 1800}
pair set equal: {'B': True, 'W3': True, 'WA': True}
abnormal: []

## Table 9 override rate by kind (override steps / total hybrid decision steps of that kind; run record by_kind hyb; all games) + decision-file detail (normal games)

| arm | kind | override | hybrid steps | override rate % | fallback | a_s != a_p steps | override mean score gap | override with a_s prob < 0.10 | < 0.05 | < 0.02 | < p_min (violation) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | card_reward | 1570 | 10976 | 14.3 | 0 | 1570 | 0.0295 | 415 | 0 | 0 | 0 |
| B | shop | 1508 | 7448 | 20.2 | 0 | 945 | 0.0244 | 305 | 0 | 0 | 0 |
| B | relic | 169 | 1593 | 10.6 | 0 | 169 | 0.0355 | 49 | 0 | 0 | 0 |
| B | event | 305 | 5066 | 6.0 | 0 | 305 | 0.0179 | 86 | 0 | 0 | 0 |
| B | map | 1379 | 7799 | 17.7 | 0 | 1379 | 0.0201 | 156 | 0 | 0 | 0 |
| B | card_reward (decision files) | 1570 | 10976 | 14.3 | - | - | - | - | - | - | - |
| B | shop (decision files) | 945 | 4347 | 21.7 | - | - | - | - | - | - | - |
| B | relic (decision files) | 169 | 1593 | 10.6 | - | - | - | - | - | - | - |
| B | remove (decision files) | 0 | 1 | 0.0 | - | - | - | - | - | - | - |
| B | event (decision files) | 305 | 5065 | 6.0 | - | - | - | - | - | - | - |
| B | map (decision files) | 1379 | 7799 | 17.7 | - | - | - | - | - | - | - |
| B | total (decision files) | 4368 | 29781 | 14.7 | - | - | - | - | - | - | - |
| W3 | card_reward | 1554 | 10980 | 14.2 | 0 | 1554 | 0.0322 | 409 | 0 | 0 | 0 |
| W3 | shop | 1509 | 7396 | 20.4 | 0 | 952 | 0.0261 | 308 | 0 | 0 | 0 |
| W3 | relic | 162 | 1591 | 10.2 | 0 | 162 | 0.0380 | 51 | 0 | 0 | 0 |
| W3 | event | 314 | 5063 | 6.2 | 0 | 314 | 0.0173 | 89 | 0 | 0 | 0 |
| W3 | map | 1371 | 7725 | 17.7 | 0 | 1371 | 0.0218 | 149 | 0 | 0 | 0 |
| W3 | card_reward (decision files) | 1554 | 10980 | 14.2 | - | - | - | - | - | - | - |
| W3 | shop (decision files) | 952 | 4317 | 22.1 | - | - | - | - | - | - | - |
| W3 | relic (decision files) | 162 | 1591 | 10.2 | - | - | - | - | - | - | - |
| W3 | remove (decision files) | 0 | 1 | 0.0 | - | - | - | - | - | - | - |
| W3 | event (decision files) | 314 | 5062 | 6.2 | - | - | - | - | - | - | - |
| W3 | map (decision files) | 1371 | 7725 | 17.7 | - | - | - | - | - | - | - |
| W3 | total (decision files) | 4353 | 29676 | 14.7 | - | - | - | - | - | - | - |
| WA | card_reward | 1603 | 10923 | 14.7 | 0 | 1603 | 0.0265 | 426 | 0 | 0 | 0 |
| WA | shop | 1440 | 6821 | 21.1 | 0 | 869 | 0.0239 | 294 | 0 | 0 | 0 |
| WA | relic | 165 | 1540 | 10.7 | 0 | 165 | 0.0280 | 49 | 0 | 0 | 0 |
| WA | event | 296 | 4864 | 6.1 | 0 | 296 | 0.0138 | 88 | 0 | 0 | 0 |
| WA | map | 1375 | 7094 | 19.4 | 0 | 1375 | 0.0146 | 177 | 0 | 0 | 0 |
| WA | card_reward (decision files) | 1603 | 10923 | 14.7 | - | - | - | - | - | - | - |
| WA | shop (decision files) | 869 | 3912 | 22.2 | - | - | - | - | - | - | - |
| WA | relic (decision files) | 165 | 1540 | 10.7 | - | - | - | - | - | - | - |
| WA | remove (decision files) | 0 | 3 | 0.0 | - | - | - | - | - | - | - |
| WA | event (decision files) | 296 | 4861 | 6.1 | - | - | - | - | - | - | - |
| WA | map (decision files) | 1375 | 7094 | 19.4 | - | - | - | - | - | - | - |
| WA | total (decision files) | 4308 | 28333 | 15.2 | - | - | - | - | - | - | - |

## Table 10 Non-combat deaths / Abyssal Baths (normal games)

| arm | non-combat death games | Baths entries | games entered | first-screen option | Linger count | Exit count | died in Baths (non-combat death + last decision is Baths) | death after entry % | non-combat death location (machine seed hero act/floor last decision) | Baths option counts (decision files) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 0 | 48 | 48 | Abstain 48 | 0 | 0 | 0 | 0.0 | - | Abstain 48 |
| W3 | 0 | 48 | 48 | Abstain 48 | 0 | 0 | 0 | 0.0 | - | Abstain 48 |
| WA | 1 | 48 | 48 | Abstain 48 | 0 | 0 | 0 | 0.0 | machine B t13q_0000571 Silent 3/12 card_reward | Abstain 48 |

## Table 11 Map path / normal fights

| arm | map decisions with an elite option | elite chosen | elite chosen % | normal fights per game (normal games) | elite fights per game |
|---|---|---|---|---|---|
| B | 2205 | 569 | 25.8 | 11.12 | 4.36 |
| W3 | 2186 | 570 | 26.1 | 11.11 | 4.36 |
| WA | 1974 | 551 | 27.9 | 11.06 | 4.53 |
hyb settings: {('B', (0.05, 0.0)): 600, ('W3', (0.05, 0.0)): 600, ('WA', (0.05, 0.0)): 600}

## Table 12 pre-registered reading aid (both machines pooled, paired McNemar; criterion: win >= B + 1.0 pt, or [first Act 3 boss paired significantly better (p < 0.05 and arm higher) or higher final boss 2 fight win rate] and win not below B)

| comparison | win % (arm / baseline) | diff (pt) | win b/c p | first Act 3 boss % (arm / baseline) | first Act 3 boss b/c p | final boss 2 win rate (arm / baseline; entered) | non-combat death games (arm / baseline) |
|---|---|---|---|---|---|---|---|
| W3 vs B | 8.8 / 9.0 | -0.2 | 5/6 1.0000 | 29.3 / 28.3 | 23/17 0.4296 | 30.1 / 31.8 (176 / 170) | 0 / 0 |
| WA vs B | 9.3 / 9.0 | +0.3 | 27/25 0.8899 | 31.7 / 28.3 | 73/53 0.0901 | 29.5 / 31.8 (190 / 170) | 1 / 0 |
| WA vs W3 | 9.3 / 8.8 | +0.5 | 30/27 0.7914 | 31.7 / 29.3 | 68/54 0.2391 | 29.5 / 30.1 (190 / 176) | 1 / 0 |
- W3 vs B: win diff -0.2 pt (threshold +1.0); first Act 3 boss p 0.4296 (arm higher); final boss 2 win rate not higher (0.301 vs 0.318) ; win not below B: False -> criterion not met; significant diff: False
- WA vs B: win diff +0.3 pt (threshold +1.0); first Act 3 boss p 0.0901 (arm higher); final boss 2 win rate not higher (0.295 vs 0.318) ; win not below B: True -> criterion not met; significant diff: False
- WA vs W3 (reference): win diff +0.5 pt, win p 0.7914, first Act 3 boss p 0.2391

## Table 13 scorer top-choice agreement rate (same machine, same seed, paired; the two games' decision sequences are compared step by step from the start, keeping only the common prefix where kind + candidate-set hash match, stopping at the first difference; only steps with a hybrid record on both sides are counted)

| comparison | kind | comparable steps | same top choice | agreement % |
|---|---|---|---|---|
| W3 vs B | card_reward | 9700 | 9634 | 99.3 |
| W3 vs B | shop | 3692 | 3647 | 98.8 |
| W3 vs B | relic | 1544 | 1527 | 98.9 |
| W3 vs B | remove | 1 | 1 | 100.0 |
| W3 vs B | event | 4423 | 4403 | 99.5 |
| W3 vs B | map | 6920 | 6879 | 99.4 |
| W3 vs B | total | 26280 | 26091 | 99.3 |
W3 vs B mean common-prefix length (steps) 52.9 (pairs 600)
| WA vs B | card_reward | 2863 | 2732 | 95.4 |
| WA vs B | shop | 952 | 894 | 93.9 |
| WA vs B | relic | 800 | 759 | 94.9 |
| WA vs B | remove | 1 | 1 | 100.0 |
| WA vs B | event | 1493 | 1451 | 97.2 |
| WA vs B | map | 2224 | 1984 | 89.2 |
| WA vs B | total | 8333 | 7821 | 93.9 |
WA vs B mean common-prefix length (steps) 16.3 (pairs 600)
| WA vs W3 | card_reward | 2919 | 2792 | 95.6 |
| WA vs W3 | shop | 975 | 921 | 94.5 |
| WA vs W3 | relic | 799 | 761 | 95.2 |
| WA vs W3 | remove | 1 | 1 | 100.0 |
| WA vs W3 | event | 1517 | 1477 | 97.4 |
| WA vs W3 | map | 2259 | 2022 | 89.5 |
| WA vs W3 | total | 8470 | 7974 | 94.1 |
WA vs W3 mean common-prefix length (steps) 16.6 (pairs 600)

## Table 14 per-arm override rate by act + scorer_head distribution (decision files, normal games; scored step = step whose record has scorer_head; override = draft_by scorer; expected: B all mean, W3 Act 1-2 mean / Act 3 win, WA all win)

| arm | act | six-kind decision steps | scored steps | override steps | override rate % (override / scored) | scorer_head distribution | head check |
|---|---|---|---|---|---|---|---|
| B | 1 | 12049 | 12049 | 1587 | 13.2 | mean 12049 | OK |
| B | 2 | 10480 | 10480 | 1530 | 14.6 | mean 10480 | OK |
| B | 3 | 7252 | 7252 | 1251 | 17.3 | mean 7252 | OK |
| W3 | 1 | 12038 | 12038 | 1577 | 13.1 | mean 12038 | OK |
| W3 | 2 | 10474 | 10474 | 1527 | 14.6 | mean 10474 | OK |
| W3 | 3 | 7164 | 7164 | 1249 | 17.4 | win 7164 | OK |
| WA | 1 | 11783 | 11783 | 1597 | 13.6 | win 11783 | OK |
| WA | 2 | 9723 | 9723 | 1527 | 15.7 | win 9723 | OK |
| WA | 3 | 6827 | 6827 | 1184 | 17.3 | win 6827 | OK |
run settings scorer_head: {('B', 'mean'): 600, ('W3', 'win_act3'): 600, ('WA', 'win_all'): 600}
