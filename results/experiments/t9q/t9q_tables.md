# Table 1 Main table (A10, six heroes, combat VeryHigh / 30000 ms / DOP 2, all exploration 0; abnormal games excluded from denominator)

| arm | games (normal) | abnormal games | abnormal % | Act 1 boss % | Act 2 boss % | first Act 3 boss % | win % | mean floor reached | CPU s per game | wall s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 600 | 0 | 0.0 | 89.5 | 63.8 | 26.2 | 7.0 | 41.6 | 370.9 | 222.6 |
| Ha | 600 | 0 | 0.0 | 94.0 | 72.5 | 29.0 | 9.0 | 44.2 | 363.0 | 218.1 |
| Hd | 600 | 0 | 0.0 | 94.2 | 70.2 | 29.8 | 10.8 | 43.9 | 357.1 | 214.6 |

## Table 2 McNemar (same machine, same seed, paired, both games normal; exact two-sided; b = compare arm passed and baseline did not, c = baseline passed and compare arm did not)

| comparison | scope | metric | pairs | compare arm % | baseline arm % | diff (pt) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Ha vs P | both | WIN | 600 | 9.0 | 7.0 | +2.0 | 30 | 18 | 0.1114 |
| Ha vs P | both | B2 | 600 | 72.5 | 63.8 | +8.7 | 120 | 68 | 0.0002 |
| Ha vs P | both | B3a | 600 | 29.0 | 26.2 | +2.8 | 86 | 69 | 0.1986 |
| Ha vs P | both | B1 | 600 | 94.0 | 89.5 | +4.5 | 43 | 16 | 0.0006 |
| Ha vs P | machine A | WIN | 300 | 13.0 | 10.7 | +2.3 | 22 | 15 | 0.3240 |
| Ha vs P | machine A | B2 | 300 | 75.3 | 68.0 | +7.3 | 56 | 34 | 0.0263 |
| Ha vs P | machine A | B3a | 300 | 34.3 | 31.0 | +3.3 | 47 | 37 | 0.3261 |
| Ha vs P | machine A | B1 | 300 | 95.0 | 90.0 | +5.0 | 23 | 8 | 0.0107 |
| Ha vs P | machine B | WIN | 300 | 5.0 | 3.3 | +1.7 | 8 | 3 | 0.2266 |
| Ha vs P | machine B | B2 | 300 | 69.7 | 59.7 | +10.0 | 64 | 34 | 0.0032 |
| Ha vs P | machine B | B3a | 300 | 23.7 | 21.3 | +2.3 | 39 | 32 | 0.4767 |
| Ha vs P | machine B | B1 | 300 | 93.0 | 89.0 | +4.0 | 20 | 8 | 0.0357 |
| Hd vs P | both | WIN | 600 | 10.8 | 7.0 | +3.8 | 44 | 21 | 0.0059 |
| Hd vs P | both | B2 | 600 | 70.2 | 63.8 | +6.3 | 111 | 73 | 0.0062 |
| Hd vs P | both | B3a | 600 | 29.8 | 26.2 | +3.7 | 93 | 71 | 0.1007 |
| Hd vs P | both | B1 | 600 | 94.2 | 89.5 | +4.7 | 47 | 19 | 0.0008 |
| Hd vs P | machine A | WIN | 300 | 14.0 | 10.7 | +3.3 | 27 | 17 | 0.1742 |
| Hd vs P | machine A | B2 | 300 | 73.3 | 68.0 | +5.3 | 52 | 36 | 0.1093 |
| Hd vs P | machine A | B3a | 300 | 33.0 | 31.0 | +2.0 | 47 | 41 | 0.5943 |
| Hd vs P | machine A | B1 | 300 | 95.7 | 90.0 | +5.7 | 24 | 7 | 0.0033 |
| Hd vs P | machine B | WIN | 300 | 7.7 | 3.3 | +4.3 | 17 | 4 | 0.0072 |
| Hd vs P | machine B | B2 | 300 | 67.0 | 59.7 | +7.3 | 59 | 37 | 0.0315 |
| Hd vs P | machine B | B3a | 300 | 26.7 | 21.3 | +5.3 | 46 | 30 | 0.0846 |
| Hd vs P | machine B | B1 | 300 | 92.7 | 89.0 | +3.7 | 23 | 12 | 0.0895 |
| Hd vs Ha | both | WIN | 600 | 10.8 | 9.0 | +1.8 | 27 | 16 | 0.1263 |
| Hd vs Ha | both | B2 | 600 | 70.2 | 72.5 | -2.3 | 45 | 59 | 0.2022 |
| Hd vs Ha | both | B3a | 600 | 29.8 | 29.0 | +0.8 | 50 | 45 | 0.6817 |
| Hd vs Ha | both | B1 | 600 | 94.2 | 94.0 | +0.2 | 10 | 9 | 1.0000 |
| Hd vs Ha | machine A | WIN | 300 | 14.0 | 13.0 | +1.0 | 17 | 14 | 0.7201 |
| Hd vs Ha | machine A | B2 | 300 | 73.3 | 75.3 | -2.0 | 20 | 26 | 0.4614 |
| Hd vs Ha | machine A | B3a | 300 | 33.0 | 34.3 | -1.3 | 22 | 26 | 0.6655 |
| Hd vs Ha | machine A | B1 | 300 | 95.7 | 95.0 | +0.7 | 4 | 2 | 0.6875 |
| Hd vs Ha | machine B | WIN | 300 | 7.7 | 5.0 | +2.7 | 10 | 2 | 0.0386 |
| Hd vs Ha | machine B | B2 | 300 | 67.0 | 69.7 | -2.7 | 25 | 33 | 0.3581 |
| Hd vs Ha | machine B | B3a | 300 | 26.7 | 23.7 | +3.0 | 28 | 19 | 0.2430 |
| Hd vs Ha | machine B | B1 | 300 | 92.7 | 93.0 | -0.3 | 6 | 7 | 1.0000 |

## Table 3 Boss fights (games entered / fight win rate; fights, normal games)

| arm | Act 1 boss entered | win rate | Act 2 boss entered | win rate | final boss 1 entered | win rate | final boss 2 entered | win rate |
|---|---|---|---|---|---|---|---|---|
| P | 582 | 92.3 | 490 | 78.2 | 327 | 48.0 | 156 | 26.9 |
| Ha | 593 | 95.1 | 532 | 81.8 | 380 | 45.8 | 174 | 31.0 |
| Hd | 589 | 95.9 | 535 | 78.7 | 380 | 47.1 | 179 | 36.3 |
boss_idx seen: {(1, 1): 1764, (2, 1): 1557, (3, 1): 1087, (3, 2): 509}

## Table 4 win % by hero / by machine (Act 2 boss %; normal game count)

| group | P | Ha | Hd | Ha vs P b/c p | Hd vs P b/c p | Hd vs Ha b/c p |
|---|---|---|---|---|---|---|
| Ironclad | 16.0 (83.0; n=100) | 20.0 (85.0; n=100) | 27.0 (84.0; n=100) | 7/3 0.344 | 16/5 0.027 | 10/3 0.092 |
| Silent | 1.0 (38.0; n=100) | 0.0 (49.0; n=100) | 1.0 (51.0; n=100) | 0/1 1.000 | 1/1 1.000 | 1/0 1.000 |
| Defect | 11.0 (78.0; n=100) | 10.0 (91.0; n=100) | 13.0 (90.0; n=100) | 6/7 1.000 | 6/4 0.754 | 6/3 0.508 |
| Regent | 5.0 (67.0; n=100) | 8.0 (73.0; n=100) | 9.0 (73.0; n=100) | 6/3 0.508 | 8/4 0.388 | 4/3 1.000 |
| Necrobinder | 3.0 (53.0; n=100) | 6.0 (64.0; n=100) | 4.0 (53.0; n=100) | 4/1 0.375 | 3/2 1.000 | 1/3 0.625 |
| Fool | 6.0 (64.0; n=100) | 10.0 (73.0; n=100) | 11.0 (70.0; n=100) | 7/3 0.344 | 10/5 0.302 | 5/4 1.000 |
| machine A | 10.7 (68.0; n=300) | 13.0 (75.3; n=300) | 14.0 (73.3; n=300) | 22/15 0.324 | 27/17 0.174 | 17/14 0.720 |
| machine B | 3.3 (59.7; n=300) | 5.0 (69.7; n=300) | 7.7 (67.0; n=300) | 8/3 0.227 | 17/4 0.007 | 10/2 0.039 |

## Table 5 Decision attribution (override steps [draft_by scorer] / fallback steps / policy-network steps; all games, run record draft.by_kind)

| arm | card_reward | shop | relic | remove | event | map | rest | override total | fallback total | fallback / (hybrid steps + fallback) % | scorer_error | fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 0 / 0 / 11505 | 0 / 0 / 6444 | 0 / 0 / 1520 | 0 / 0 / 0 | 0 / 0 / 4253 | 0 / 0 / 7028 | 0 / 0 / 5236 | 0 | 0 | - | 0 | - |
| Ha | 1280 / 0 / 9948 | 1094 / 0 / 5803 | 130 / 0 / 1469 | 0 / 0 / 0 | 245 / 0 / 4631 | 1422 / 0 / 6500 | 0 / 0 / 6423 | 4171 | 0 | 0.0 | 0 | - |
| Hd | 1617 / 0 / 9464 | 1357 / 0 / 5345 | 157 / 0 / 1429 | 0 / 0 / 0 | 365 / 0 / 4502 | 1555 / 0 / 6343 | 0 / 0 / 6477 | 5051 | 0 | 0.0 | 0 | - |

## Table 6 Rest site behavior (rest site option decisions, normal-game decision files)

| arm | rest site decisions | heal | smith | other | heal % | rest site decisions at full HP | of which heal | other options detail |
|---|---|---|---|---|---|---|---|---|
| P | 4182 | 3044 | 1054 | 84 | 72.8 | 602 | 184 | DIG 20; KINDLE 21; LIFT 1; RESTORE 42 |
| Ha | 5008 | 3481 | 1415 | 112 | 69.5 | 835 | 242 | DIG 37; KINDLE 29; LIFT 1; RESTORE 45 |
| Hd | 5056 | 3516 | 1421 | 119 | 69.5 | 855 | 254 | DIG 45; KINDLE 27; RESTORE 47 |

## Table 7 Card reward skip rate / final deck

| arm | overall skip rate (screens with a skip option) | final deck size (normal-game mean) | deck size in won games | skip rate by hero |
|---|---|---|---|---|
| P | 16.0% (1831/11476) | 30.9 (n=600) | 35.6 (n=42) | Iron 14.1; Sile 18.1; Defe 14.0; Rege 17.0; Necr 13.1; Fool 20.0 |
| Ha | 17.9% (2003/11187) | 30.7 (n=600) | 33.3 (n=54) | Iron 14.0; Sile 20.0; Defe 15.6; Rege 20.5; Necr 15.4; Fool 22.4 |
| Hd | 18.6% (2049/11040) | 30.3 (n=600) | 33.1 (n=65) | Iron 15.6; Sile 20.3; Defe 16.0; Rege 21.2; Necr 16.4; Fool 21.9 |

## Table 8 Solver stats (per-game mean, normal games)

| arm | searches | ms per search | time-limit hit share | failures | policy fallback | solver_errors games |
|---|---|---|---|---|---|---|
| P | 20.4 | 10746 | 10.9 | 0 | 556 | 211 |
| Ha | 20.0 | 10692 | 10.1 | 0 | 674 | 227 |
| Hd | 19.7 | 10676 | 9.9 | 1 | 655 | 227 |

## Validity

- P: abnormal 0/600 = 0.0% (limit 5%); fallback 0/0 = -% (limit 1%)
- Ha: abnormal 0/600 = 0.0% (limit 5%); fallback 0/32522 = 0.0% (limit 1%)
- Hd: abnormal 0/600 = 0.0% (limit 5%); fallback 0/32134 = 0.0% (limit 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('P', 'ok'): 600, ('Ha', 'ok'): 600, ('Hd', 'ok'): 600}
end_kind: {('P', 'death_combat'): 557, ('P', 'victory'): 42, ('P', 'death_noncombat'): 1, ('Ha', 'death_combat'): 546, ('Ha', 'victory'): 54, ('Hd', 'death_combat'): 534, ('Hd', 'victory'): 65, ('Hd', 'death_noncombat'): 1}
asc: {('P', 10): 600, ('Ha', 10): 600, ('Hd', 10): 600} combat: {('P', 'solver'): 600, ('Ha', 'solver'): 600, ('Hd', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a': 1800}
settings: {('P', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "policy", "draft_kinds": "", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('P', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "policy", "draft_kinds": "", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ha', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ha', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hd', 'machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hd', 'machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('P', 'machine A', 'Ironclad'): 50, ('P', 'machine A', 'Necrobinder'): 50, ('P', 'machine A', 'Defect'): 50, ('P', 'machine A', 'Silent'): 50, ('P', 'machine A', 'Fool'): 50, ('P', 'machine A', 'Regent'): 50, ('Ha', 'machine A', 'Ironclad'): 50, ('Ha', 'machine A', 'Necrobinder'): 50, ('Ha', 'machine A', 'Defect'): 50, ('Ha', 'machine A', 'Silent'): 50, ('Ha', 'machine A', 'Fool'): 50, ('Ha', 'machine A', 'Regent'): 50, ('Hd', 'machine A', 'Ironclad'): 50, ('Hd', 'machine A', 'Necrobinder'): 50, ('Hd', 'machine A', 'Defect'): 50, ('Hd', 'machine A', 'Silent'): 50, ('Hd', 'machine A', 'Fool'): 50, ('Hd', 'machine A', 'Regent'): 50, ('P', 'machine B', 'Ironclad'): 50, ('P', 'machine B', 'Necrobinder'): 50, ('P', 'machine B', 'Defect'): 50, ('P', 'machine B', 'Silent'): 50, ('P', 'machine B', 'Fool'): 50, ('P', 'machine B', 'Regent'): 50, ('Ha', 'machine B', 'Ironclad'): 50, ('Ha', 'machine B', 'Necrobinder'): 50, ('Ha', 'machine B', 'Defect'): 50, ('Ha', 'machine B', 'Silent'): 50, ('Ha', 'machine B', 'Fool'): 50, ('Ha', 'machine B', 'Regent'): 50, ('Hd', 'machine B', 'Ironclad'): 50, ('Hd', 'machine B', 'Necrobinder'): 50, ('Hd', 'machine B', 'Defect'): 50, ('Hd', 'machine B', 'Silent'): 50, ('Hd', 'machine B', 'Fool'): 50, ('Hd', 'machine B', 'Regent'): 50}
seed prefixes: {'t9q': 1800}
pair set equal: {'P': True, 'Ha': True, 'Hd': True}
abnormal: []

## Table 9 override rate by kind (override steps / total hybrid decision steps of that kind; run record by_kind hyb; all games) + decision-file detail (normal games)

| arm | kind | override | hybrid steps | override rate % | fallback | a_s != a_p steps | override mean score gap | override with a_s prob < 0.10 | override with a_s prob < 0.05 |
|---|---|---|---|---|---|---|---|---|---|
| Ha | card_reward | 1280 | 11228 | 11.4 | 0 | 1280 | 0.0097 | 0 | 0 |
| Ha | shop | 1094 | 6897 | 15.9 | 0 | 703 | 0.0097 | 0 | 0 |
| Ha | relic | 130 | 1599 | 8.1 | 0 | 130 | 0.0116 | 0 | 0 |
| Ha | event | 245 | 4876 | 5.0 | 0 | 245 | 0.0046 | 0 | 0 |
| Ha | map | 1422 | 7922 | 18.0 | 0 | 1422 | 0.0073 | 0 | 0 |
| Ha | card_reward (decision files) | 1280 | 11228 | 11.4 | - | - | - | - | - |
| Ha | shop (decision files) | 703 | 3967 | 17.7 | - | - | - | - | - |
| Ha | relic (decision files) | 130 | 1599 | 8.1 | - | - | - | - | - |
| Ha | remove (decision files) | 0 | 2 | 0.0 | - | - | - | - | - |
| Ha | event (decision files) | 245 | 4874 | 5.0 | - | - | - | - | - |
| Ha | map (decision files) | 1422 | 7922 | 18.0 | - | - | - | - | - |
| Ha | total (decision files) | 3780 | 29592 | 12.8 | - | - | - | - | - |
| Hd | card_reward | 1617 | 11081 | 14.6 | 0 | 1617 | 0.0096 | 405 | 0 |
| Hd | shop | 1357 | 6702 | 20.2 | 0 | 917 | 0.0093 | 293 | 0 |
| Hd | relic | 157 | 1586 | 9.9 | 0 | 157 | 0.0129 | 32 | 0 |
| Hd | event | 365 | 4867 | 7.5 | 0 | 365 | 0.0043 | 102 | 0 |
| Hd | map | 1555 | 7898 | 19.7 | 0 | 1555 | 0.0074 | 184 | 0 |
| Hd | card_reward (decision files) | 1617 | 11081 | 14.6 | - | - | - | - | - |
| Hd | shop (decision files) | 917 | 3854 | 23.8 | - | - | - | - | - |
| Hd | relic (decision files) | 157 | 1586 | 9.9 | - | - | - | - | - |
| Hd | remove (decision files) | 0 | 2 | 0.0 | - | - | - | - | - |
| Hd | event (decision files) | 365 | 4865 | 7.5 | - | - | - | - | - |
| Hd | map (decision files) | 1555 | 7898 | 19.7 | - | - | - | - | - |
| Hd | total (decision files) | 4611 | 29286 | 15.7 | - | - | - | - | - |

## Table 10 Non-combat deaths / Abyssal Baths (normal games)

| arm | non-combat death games | Baths entries | games entered | first-screen option | Linger count | Exit count | died in Baths (non-combat death + last decision is Baths) | death after entry % |
|---|---|---|---|---|---|---|---|---|
| P | 1 | 46 | 46 | Abstain 46 | 0 | 0 | 0 | 0.0 |
| Ha | 0 | 54 | 54 | Abstain 53; Immerse 1 | 0 | 1 | 0 | 0.0 |
| Hd | 1 | 53 | 53 | Abstain 52; Immerse 1 | 0 | 1 | 0 | 0.0 |

## Table 11 Map path / normal fights

| arm | map decisions with an elite option | elite chosen | elite chosen % | normal fights per game (normal games) | elite fights per game |
|---|---|---|---|---|---|
| P | 1969 | 391 | 19.9 | 13.06 | 3.69 |
| Ha | 2249 | 551 | 24.5 | 12.01 | 3.94 |
| Hd | 2243 | 605 | 27.0 | 11.69 | 4.00 |
hyb settings: {('P', (None, None)): 600, ('Ha', (0.1, 0.0)): 600, ('Hd', (0.05, 0.0)): 600}

## Table 12 Ha vs P pooled t8q_ + t9q_ (same batch, same machine, same seed, paired, both games normal; exact two-sided McNemar)

| scope | metric | pairs | Ha % | P % | diff (pt) | b | c | p |
|---|---|---|---|---|---|---|---|---|
| t8q_ + t9q_ | WIN | 1200 | 8.5 | 6.4 | +2.1 | 62 | 37 | 0.0154 |
| t8q_ + t9q_ | B2 | 1200 | 70.9 | 61.9 | +9.0 | 236 | 128 | 0.0000 |
| t8q_ + t9q_ | B3a | 1200 | 29.3 | 25.3 | +4.0 | 187 | 139 | 0.0091 |
| t8q_ + t9q_ | B1 | 1200 | 92.2 | 87.7 | +4.6 | 97 | 42 | 0.0000 |
| t8q_ only | WIN | 600 | 8.0 | 5.8 | +2.2 | 32 | 19 | 0.0919 |
| t8q_ only | B2 | 600 | 69.3 | 60.0 | +9.3 | 116 | 60 | 0.0000 |
| t8q_ only | B3a | 600 | 29.7 | 24.5 | +5.2 | 101 | 70 | 0.0215 |
| t8q_ only | B1 | 600 | 90.5 | 85.8 | +4.7 | 54 | 26 | 0.0023 |
| t9q_ only | WIN | 600 | 9.0 | 7.0 | +2.0 | 30 | 18 | 0.1114 |
| t9q_ only | B2 | 600 | 72.5 | 63.8 | +8.7 | 120 | 68 | 0.0002 |
| t9q_ only | B3a | 600 | 29.0 | 26.2 | +2.8 | 86 | 69 | 0.1986 |
| t9q_ only | B1 | 600 | 94.0 | 89.5 | +4.5 | 43 | 16 | 0.0006 |
t8 seed prefixes: {('t8q', 'P', 'machine A'): 300, ('t8q', 'Ha', 'machine A'): 300, ('t8q', 'Hc', 'machine A'): 300, ('t8q', 'P', 'machine B'): 300, ('t8q', 'Ha', 'machine B'): 300, ('t8q', 'Hc', 'machine B'): 300}
