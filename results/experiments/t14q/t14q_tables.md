# Table 1 Main table (A10, six characters, combat VeryHigh / 30000 ms / DOP 2, all exploration 0; abnormal games excluded from denominator)

| Arm | Games (normal) | Abnormal games | Abnormal % | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % | Mean floor reached | CPU s per game | Wall s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 600 | 0 | 0.0 | 92.3 | 70.0 | 31.7 | 10.0 | 43.5 | 385.2 | 226.5 |
| Ne | 600 | 0 | 0.0 | 91.8 | 70.5 | 30.8 | 9.3 | 43.5 | 385.5 | 226.6 |
| Nes | 600 | 0 | 0.0 | 92.5 | 73.0 | 31.5 | 9.5 | 44.1 | 385.9 | 226.7 |

## Table 2 McNemar (paired by same machine and seed, both games normal; exact two-sided; b = compared arm passed and reference did not, c = reference passed and compared arm did not)

| Comparison | Scope | Metric | Pairs | Compared arm % | Reference arm % | Diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Ne vs B | both | WIN | 600 | 9.3 | 10.0 | -0.7 | 10 | 14 | 0.5413 |
| Ne vs B | both | B2 | 600 | 70.5 | 70.0 | +0.5 | 22 | 19 | 0.7552 |
| Ne vs B | both | B3a | 600 | 30.8 | 31.7 | -0.8 | 29 | 34 | 0.6147 |
| Ne vs B | both | B1 | 600 | 91.8 | 92.3 | -0.5 | 4 | 7 | 0.5488 |
| Ne vs B | Machine A | WIN | 300 | 13.3 | 14.3 | -1.0 | 7 | 10 | 0.6291 |
| Ne vs B | Machine A | B2 | 300 | 74.0 | 74.7 | -0.7 | 7 | 9 | 0.8036 |
| Ne vs B | Machine A | B3a | 300 | 38.3 | 41.3 | -3.0 | 14 | 23 | 0.1877 |
| Ne vs B | Machine A | B1 | 300 | 90.7 | 90.7 | +0.0 | 2 | 2 | 1.0000 |
| Ne vs B | Machine B | WIN | 300 | 5.3 | 5.7 | -0.3 | 3 | 4 | 1.0000 |
| Ne vs B | Machine B | B2 | 300 | 67.0 | 65.3 | +1.7 | 15 | 10 | 0.4244 |
| Ne vs B | Machine B | B3a | 300 | 23.3 | 22.0 | +1.3 | 15 | 11 | 0.5572 |
| Ne vs B | Machine B | B1 | 300 | 93.0 | 94.0 | -1.0 | 2 | 5 | 0.4531 |
| Nes vs B | both | WIN | 600 | 9.5 | 10.0 | -0.5 | 18 | 21 | 0.7493 |
| Nes vs B | both | B2 | 600 | 73.0 | 70.0 | +3.0 | 48 | 30 | 0.0535 |
| Nes vs B | both | B3a | 600 | 31.5 | 31.7 | -0.2 | 51 | 52 | 1.0000 |
| Nes vs B | both | B1 | 600 | 92.5 | 92.3 | +0.2 | 11 | 10 | 1.0000 |
| Nes vs B | Machine A | WIN | 300 | 12.3 | 14.3 | -2.0 | 10 | 16 | 0.3269 |
| Nes vs B | Machine A | B2 | 300 | 75.0 | 74.7 | +0.3 | 20 | 19 | 1.0000 |
| Nes vs B | Machine A | B3a | 300 | 37.7 | 41.3 | -3.7 | 25 | 36 | 0.2000 |
| Nes vs B | Machine A | B1 | 300 | 92.0 | 90.7 | +1.3 | 8 | 4 | 0.3877 |
| Nes vs B | Machine B | WIN | 300 | 6.7 | 5.7 | +1.0 | 8 | 5 | 0.5811 |
| Nes vs B | Machine B | B2 | 300 | 71.0 | 65.3 | +5.7 | 28 | 11 | 0.0095 |
| Nes vs B | Machine B | B3a | 300 | 25.3 | 22.0 | +3.3 | 26 | 16 | 0.1641 |
| Nes vs B | Machine B | B1 | 300 | 93.0 | 94.0 | -1.0 | 3 | 6 | 0.5078 |
| Nes vs Ne | both | WIN | 600 | 9.5 | 9.3 | +0.2 | 16 | 15 | 1.0000 |
| Nes vs Ne | both | B2 | 600 | 73.0 | 70.5 | +2.5 | 38 | 23 | 0.0722 |
| Nes vs Ne | both | B3a | 600 | 31.5 | 30.8 | +0.7 | 48 | 44 | 0.7547 |
| Nes vs Ne | both | B1 | 600 | 92.5 | 91.8 | +0.7 | 9 | 5 | 0.4240 |
| Nes vs Ne | Machine A | WIN | 300 | 12.3 | 13.3 | -1.0 | 9 | 12 | 0.6636 |
| Nes vs Ne | Machine A | B2 | 300 | 75.0 | 74.0 | +1.0 | 17 | 14 | 0.7201 |
| Nes vs Ne | Machine A | B3a | 300 | 37.7 | 38.3 | -0.7 | 23 | 25 | 0.8854 |
| Nes vs Ne | Machine A | B1 | 300 | 92.0 | 90.7 | +1.3 | 7 | 3 | 0.3438 |
| Nes vs Ne | Machine B | WIN | 300 | 6.7 | 5.3 | +1.3 | 7 | 3 | 0.3438 |
| Nes vs Ne | Machine B | B2 | 300 | 71.0 | 67.0 | +4.0 | 21 | 9 | 0.0428 |
| Nes vs Ne | Machine B | B3a | 300 | 25.3 | 23.3 | +2.0 | 25 | 19 | 0.4514 |
| Nes vs Ne | Machine B | B1 | 300 | 93.0 | 93.0 | +0.0 | 2 | 2 | 1.0000 |

## Table 3 Boss fights (games reaching the fight / fight win rate; fights, normal games)

| Arm | Act 1 boss reached | Win rate | Act 2 boss reached | Win rate | Final boss 1 reached | Win rate | Final boss 2 reached | Win rate |
|---|---|---|---|---|---|---|---|---|
| B | 586 | 94.5 | 517 | 81.2 | 379 | 50.1 | 189 | 31.7 |
| Ne | 585 | 94.2 | 518 | 81.7 | 382 | 48.4 | 185 | 30.3 |
| Nes | 585 | 94.9 | 526 | 83.3 | 394 | 48.0 | 189 | 30.2 |
boss_idx seen: {(1, 1): 1756, (2, 1): 1561, (3, 1): 1155, (3, 2): 563}

## Table 4 Win % by character / machine (Act 2 boss %; normal game count)

| Group | B | Ne | Nes | Ne vs B b/c p | Nes vs B b/c p | Nes vs Ne b/c p |
|---|---|---|---|---|---|---|
| Ironclad | 22.0 (85.0; n=100) | 19.0 (86.0; n=100) | 22.0 (87.0; n=100) | 0/3 0.250 | 4/4 1.000 | 4/1 0.375 |
| Silent | 3.0 (48.0; n=100) | 2.0 (55.0; n=100) | 1.0 (57.0; n=100) | 0/1 1.000 | 0/2 0.500 | 0/1 1.000 |
| Defect | 9.0 (83.0; n=100) | 11.0 (83.0; n=100) | 14.0 (84.0; n=100) | 5/3 0.727 | 7/2 0.180 | 6/3 0.508 |
| Regent | 4.0 (73.0; n=100) | 8.0 (73.0; n=100) | 7.0 (74.0; n=100) | 4/0 0.125 | 4/1 0.375 | 2/3 1.000 |
| Necrobinder | 8.0 (59.0; n=100) | 5.0 (59.0; n=100) | 6.0 (62.0; n=100) | 0/3 0.250 | 3/5 0.727 | 3/2 1.000 |
| Fool | 14.0 (72.0; n=100) | 11.0 (67.0; n=100) | 7.0 (74.0; n=100) | 1/4 0.375 | 0/7 0.016 | 1/5 0.219 |
| Machine A | 14.3 (74.7; n=300) | 13.3 (74.0; n=300) | 12.3 (75.0; n=300) | 7/10 0.629 | 10/16 0.327 | 9/12 0.664 |
| Machine B | 5.7 (65.3; n=300) | 5.3 (67.0; n=300) | 6.7 (71.0; n=300) | 3/4 1.000 | 8/5 0.581 | 7/3 0.344 |

## Table 5 Decision attribution (override steps [draft_by scorer] / fallback steps / policy steps; all games, run record draft.by_kind)

| Arm | card_reward | shop | relic | remove | event | map | rest | Override total | Fallback total | Fallback / (hybrid steps + fallback) % | scorer_error | Fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 1564 / 0 / 9431 | 1503 / 0 / 5677 | 178 / 0 / 1396 | 0 / 0 / 0 | 325 / 0 / 4713 | 1455 / 0 / 6113 | 0 / 0 / 6111 | 5025 | 0 | 0.0 | 0 | - |
| Ne | 1529 / 0 / 9422 | 1484 / 0 / 5696 | 175 / 0 / 1399 | 0 / 0 / 0 | 0 / 0 / 5084 | 1414 / 0 / 6191 | 0 / 0 / 6055 | 4602 | 0 | 0.0 | 0 | - |
| Nes | 1538 / 0 / 9546 | 0 / 0 / 7338 | 176 / 0 / 1417 | 0 / 0 / 0 | 0 / 0 / 5127 | 1441 / 0 / 6245 | 0 / 0 / 6148 | 3155 | 0 | 0.0 | 0 | - |

## Table 6 Rest site behavior (rest site option decisions, normal-game decision files)

| Arm | Rest site decisions | Heal | Smith | Other | Heal % | Rest site decisions at full HP | Of which heal | Other option breakdown |
|---|---|---|---|---|---|---|---|---|
| B | 4813 | 3326 | 1298 | 189 | 69.1 | 917 | 309 | DIG 25; KINDLE 45; LIFT 1; RESTORE 118 |
| Ne | 4779 | 3310 | 1276 | 193 | 69.3 | 898 | 289 | DIG 26; KINDLE 46; LIFT 1; RESTORE 120 |
| Nes | 4860 | 3382 | 1288 | 190 | 69.6 | 899 | 286 | DIG 25; KINDLE 50; LIFT 5; RESTORE 110 |

## Table 7 Card reward skip rate / final deck

| Arm | Overall skip rate (screens with a skip option) | Final deck size (normal-game mean) | Deck size in won games | Skip rate by character |
|---|---|---|---|---|
| B | 16.3% (1781/10942) | 30.9 (n=600) | 34.2 (n=60) | Iron 14.5; Sile 16.1; Defe 14.2; Rege 15.8; Necr 17.2; Fool 20.4 |
| Ne | 16.2% (1762/10898) | 30.9 (n=600) | 34.3 (n=56) | Iron 14.3; Sile 16.1; Defe 13.8; Rege 15.4; Necr 17.2; Fool 20.9 |
| Nes | 16.2% (1783/11028) | 31.2 (n=600) | 33.8 (n=57) | Iron 14.3; Sile 16.3; Defe 13.8; Rege 16.0; Necr 16.9; Fool 20.1 |

## Table 8 Solver statistics (per-game mean, normal games)

| Arm | Searches | ms per search | Share hitting time limit | Failures | Fallback to policy | solver_errors games |
|---|---|---|---|---|---|---|
| B | 19.3 | 11511 | 12.5 | 0 | 627 | 205 |
| Ne | 19.4 | 11503 | 12.3 | 0 | 621 | 207 |
| Nes | 19.6 | 11381 | 12.3 | 1 | 642 | 210 |

## Validity

- B: abnormal 0/600 = 0.0% (threshold 5%); fallback 0/32355 = 0.0% (threshold 1%)
- Ne: abnormal 0/600 = 0.0% (threshold 5%); fallback 0/27310 = 0.0% (threshold 1%)
- Nes: abnormal 0/600 = 0.0% (threshold 5%); fallback 0/20363 = 0.0% (threshold 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('B', 'ok'): 600, ('Ne', 'ok'): 600, ('Nes', 'ok'): 600}
end_kind: {('B', 'death_combat'): 539, ('B', 'victory'): 60, ('B', 'death_noncombat'): 1, ('Ne', 'death_combat'): 544, ('Ne', 'victory'): 56, ('Nes', 'death_combat'): 543, ('Nes', 'victory'): 57}
asc: {('B', 10): 600, ('Ne', 10): 600, ('Nes', 10): 600} combat: {('B', 'solver'): 600, ('Ne', 'solver'): 600, ('Nes', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a+wh_e23a698': 1800}
settings: {('B', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('B', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ne', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ne', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Nes', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Nes', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('B', 'Machine A', 'Ironclad'): 50, ('B', 'Machine A', 'Necrobinder'): 50, ('B', 'Machine A', 'Defect'): 50, ('B', 'Machine A', 'Silent'): 50, ('B', 'Machine A', 'Fool'): 50, ('B', 'Machine A', 'Regent'): 50, ('Ne', 'Machine A', 'Ironclad'): 50, ('Ne', 'Machine A', 'Necrobinder'): 50, ('Ne', 'Machine A', 'Defect'): 50, ('Ne', 'Machine A', 'Silent'): 50, ('Ne', 'Machine A', 'Fool'): 50, ('Ne', 'Machine A', 'Regent'): 50, ('Nes', 'Machine A', 'Ironclad'): 50, ('Nes', 'Machine A', 'Necrobinder'): 50, ('Nes', 'Machine A', 'Defect'): 50, ('Nes', 'Machine A', 'Silent'): 50, ('Nes', 'Machine A', 'Fool'): 50, ('Nes', 'Machine A', 'Regent'): 50, ('B', 'Machine B', 'Ironclad'): 50, ('B', 'Machine B', 'Necrobinder'): 50, ('B', 'Machine B', 'Defect'): 50, ('B', 'Machine B', 'Silent'): 50, ('B', 'Machine B', 'Fool'): 50, ('B', 'Machine B', 'Regent'): 50, ('Ne', 'Machine B', 'Ironclad'): 50, ('Ne', 'Machine B', 'Necrobinder'): 50, ('Ne', 'Machine B', 'Defect'): 50, ('Ne', 'Machine B', 'Silent'): 50, ('Ne', 'Machine B', 'Fool'): 50, ('Ne', 'Machine B', 'Regent'): 50, ('Nes', 'Machine B', 'Ironclad'): 50, ('Nes', 'Machine B', 'Necrobinder'): 50, ('Nes', 'Machine B', 'Defect'): 50, ('Nes', 'Machine B', 'Silent'): 50, ('Nes', 'Machine B', 'Fool'): 50, ('Nes', 'Machine B', 'Regent'): 50}
seed prefixes: {'t14q': 1800}
pair set equal: {'B': True, 'Ne': True, 'Nes': True}
abnormal: []

## Table 9 Override rate per type (override steps / total hybrid decision steps of that type; run record by_kind hyb; all games) + decision file details (normal games)

| Arm | Type | Override | Hybrid total steps | Override rate % | Fallback | a_s != a_p steps | Mean score gap on override | Overrides with a_s prob < 0.10 | < 0.05 | < 0.02 | < p_min (violation) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | card_reward | 1564 | 10995 | 14.2 | 0 | 1564 | 0.0293 | 400 | 0 | 0 | 0 |
| B | shop | 1503 | 7180 | 20.9 | 0 | 965 | 0.0237 | 269 | 0 | 0 | 0 |
| B | relic | 178 | 1574 | 11.3 | 0 | 178 | 0.0466 | 48 | 0 | 0 | 0 |
| B | event | 325 | 5038 | 6.5 | 0 | 325 | 0.0152 | 97 | 0 | 0 | 0 |
| B | map | 1455 | 7568 | 19.2 | 0 | 1455 | 0.0207 | 172 | 0 | 0 | 0 |
| B | card_reward (decision file) | 1564 | 10995 | 14.2 | - | - | - | - | - | - | - |
| B | shop (decision file) | 965 | 4167 | 23.2 | - | - | - | - | - | - | - |
| B | relic (decision file) | 178 | 1574 | 11.3 | - | - | - | - | - | - | - |
| B | remove (decision file) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| B | event (decision file) | 325 | 5036 | 6.5 | - | - | - | - | - | - | - |
| B | map (decision file) | 1455 | 7568 | 19.2 | - | - | - | - | - | - | - |
| B | total (decision file) | 4487 | 29342 | 15.3 | - | - | - | - | - | - | - |
| Ne | card_reward | 1529 | 10951 | 14.0 | 0 | 1529 | 0.0296 | 395 | 0 | 0 | 0 |
| Ne | shop | 1484 | 7180 | 20.7 | 0 | 953 | 0.0227 | 268 | 0 | 0 | 0 |
| Ne | relic | 175 | 1574 | 11.1 | 0 | 175 | 0.0463 | 41 | 0 | 0 | 0 |
| Ne | map | 1414 | 7605 | 18.6 | 0 | 1414 | 0.0208 | 155 | 0 | 0 | 0 |
| Ne | card_reward (decision file) | 1529 | 10951 | 14.0 | - | - | - | - | - | - | - |
| Ne | shop (decision file) | 953 | 4186 | 22.8 | - | - | - | - | - | - | - |
| Ne | relic (decision file) | 175 | 1574 | 11.1 | - | - | - | - | - | - | - |
| Ne | map (decision file) | 1414 | 7605 | 18.6 | - | - | - | - | - | - | - |
| Ne | total (decision file) | 4071 | 24316 | 16.7 | - | - | - | - | - | - | - |
| Nes | card_reward | 1538 | 11084 | 13.9 | 0 | 1538 | 0.0288 | 399 | 0 | 0 | 0 |
| Nes | relic | 176 | 1593 | 11.0 | 0 | 176 | 0.0442 | 43 | 0 | 0 | 0 |
| Nes | map | 1441 | 7686 | 18.7 | 0 | 1441 | 0.0205 | 151 | 0 | 0 | 0 |
| Nes | card_reward (decision file) | 1538 | 11084 | 13.9 | - | - | - | - | - | - | - |
| Nes | relic (decision file) | 176 | 1593 | 11.0 | - | - | - | - | - | - | - |
| Nes | map (decision file) | 1441 | 7686 | 18.7 | - | - | - | - | - | - | - |
| Nes | total (decision file) | 3155 | 20363 | 15.5 | - | - | - | - | - | - | - |

## Table 10 Non-combat deaths / Abyssal Baths (normal games)

| Arm | Non-combat death games | Baths entries | Games entering | First-screen option | Linger count | Exit count | Died in Baths (non-combat death + last decision is Baths) | Death after entering % | Non-combat death location (machine seed character Act/floor last decision) | Baths option counts (decision file) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 1 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | Machine A t14q_0000187 Silent 3/16 rest | Abstain 45 |
| Ne | 0 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | - | Abstain 45 |
| Nes | 0 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | - | Abstain 45 |

## Table 11 Map path / normal fights

| Arm | Map decisions with an elite option | Chose elite | Chose elite % | Normal fights per game (normal games) | Elite fights per game |
|---|---|---|---|---|---|
| B | 2158 | 580 | 26.9 | 10.99 | 4.35 |
| Ne | 2175 | 574 | 26.4 | 10.99 | 4.32 |
| Nes | 2199 | 579 | 26.3 | 11.09 | 4.37 |
hyb settings: {('B', (0.05, 0.0)): 600, ('Ne', (0.05, 0.0)): 600, ('Nes', (0.05, 0.0)): 600}

## Table 12 Pre-registered reading aid (both machines pooled, paired McNemar; criterion: win >= B + 1.0 pts, or Act 2 boss significantly better in pairs (p < 0.05 and arm higher) with win not below B; significantly worse = p < 0.05 and arm lower on win or Act 2 boss)

| Comparison | Win % (arm / reference) | Diff (pts) | Win b/c p | Act 2 boss % (arm / reference) | Diff (pts) | Act 2 b/c p | Non-combat death games (arm / reference) |
|---|---|---|---|---|---|---|---|
| Ne vs B | 9.3 / 10.0 | -0.7 | 10/14 0.5413 | 70.5 / 70.0 | +0.5 | 22/19 0.7552 | 0 / 1 |
| Nes vs B | 9.5 / 10.0 | -0.5 | 18/21 0.7493 | 73.0 / 70.0 | +3.0 | 48/30 0.0535 | 0 / 1 |
| Nes vs Ne | 9.5 / 9.3 | +0.2 | 16/15 1.0000 | 73.0 / 70.5 | +2.5 | 38/23 0.0722 | 0 / 0 |
- Ne vs B: win diff -0.7 pts (threshold +1.0); Act 2 boss p 0.7552 (arm higher); win not below B: False -> criterion not met; significantly worse: False
- Nes vs B: win diff -0.5 pts (threshold +1.0); Act 2 boss p 0.0535 (arm higher); win not below B: False -> criterion not met; significantly worse: False
- Nes vs Ne (reference): win diff +0.2 pts, win p 1.0000, Act 2 boss p 0.0722
- Reading-aid conclusion (if both arms meet the criterion, take the higher win rate): no arm meets the criterion, keep B

## Table 13 Scorer top-choice agreement (paired by same machine and seed; the two games' decision sequences are compared step by step from the start, only over the common prefix where type + candidate-set hash match, stopping at the first difference; only steps with hybrid records on both sides)

| Comparison | Type | Comparable steps | Same top choice | Agreement % |
|---|---|---|---|---|
| Ne vs B | card_reward | 7956 | 7941 | 99.8 |
| Ne vs B | shop | 2848 | 2846 | 99.9 |
| Ne vs B | relic | 1293 | 1293 | 100.0 |
| Ne vs B | map | 5501 | 5497 | 99.9 |
| Ne vs B | total | 17598 | 17577 | 99.9 |
Ne vs B mean common-prefix steps 42.5 (pairs 600)
| Nes vs B | card_reward | 4650 | 4644 | 99.9 |
| Nes vs B | relic | 927 | 927 | 100.0 |
| Nes vs B | map | 3316 | 3316 | 100.0 |
| Nes vs B | total | 8893 | 8887 | 99.9 |
Nes vs B mean common-prefix steps 24.7 (pairs 600)
| Nes vs Ne | card_reward | 5529 | 5523 | 99.9 |
| Nes vs Ne | relic | 1021 | 1021 | 100.0 |
| Nes vs Ne | map | 3941 | 3939 | 99.9 |
| Nes vs Ne | total | 10491 | 10483 | 99.9 |
Nes vs Ne mean common-prefix steps 29.4 (pairs 600)

## Table 14 Hybrid steps and override rate per arm and type (run record draft.by_kind, all games; decision file draft_by distribution, normal games; expected: Ne has 0 hybrid event steps, Nes has 0 hybrid event and shop steps, i.e. all policy)

| Arm | Type | Hybrid steps (hyb) | Override (scorer) | Override rate % | Fallback | Policy-decided (policy + explore, incl. hybrid not overridden) | Decision file steps | Decision file draft_by distribution | Check |
|---|---|---|---|---|---|---|---|---|---|
| B | card_reward | 10995 | 1564 | 14.2 | 0 | 9431 | 10995 | policy 9431; scorer 1564 | OK (hybrid) |
| B | shop | 7180 | 1503 | 20.9 | 0 | 5677 | 4167 | policy 3202; scorer 965 | OK (hybrid) |
| B | relic | 1574 | 178 | 11.3 | 0 | 1396 | 1574 | policy 1396; scorer 178 | OK (hybrid) |
| B | remove | 0 | 0 | - | 0 | 0 | 2 | policy 2 | no hybrid steps |
| B | event | 5038 | 325 | 6.5 | 0 | 4713 | 5036 | policy 4711; scorer 325 | OK (hybrid) |
| B | map | 7568 | 1455 | 19.2 | 0 | 6113 | 7568 | policy 6113; scorer 1455 | OK (hybrid) |
| B | rest | 0 | 0 | - | 0 | 6111 | 6111 | policy 6111 | - |
| Ne | card_reward | 10951 | 1529 | 14.0 | 0 | 9422 | 10951 | policy 9422; scorer 1529 | OK (hybrid) |
| Ne | shop | 7180 | 1484 | 20.7 | 0 | 5696 | 4186 | policy 3233; scorer 953 | OK (hybrid) |
| Ne | relic | 1574 | 175 | 11.1 | 0 | 1399 | 1574 | policy 1399; scorer 175 | OK (hybrid) |
| Ne | remove | 0 | 0 | - | 0 | 0 | 2 | policy 2 | no hybrid steps |
| Ne | event | 0 | 0 | - | 0 | 5084 | 5082 | policy 5082 | OK (all policy) |
| Ne | map | 7605 | 1414 | 18.6 | 0 | 6191 | 7605 | policy 6191; scorer 1414 | OK (hybrid) |
| Ne | rest | 0 | 0 | - | 0 | 6055 | 6055 | policy 6055 | - |
| Nes | card_reward | 11084 | 1538 | 13.9 | 0 | 9546 | 11084 | policy 9546; scorer 1538 | OK (hybrid) |
| Nes | shop | 0 | 0 | - | 0 | 7338 | 4212 | policy 4212 | OK (all policy) |
| Nes | relic | 1593 | 176 | 11.0 | 0 | 1417 | 1593 | policy 1417; scorer 176 | OK (hybrid) |
| Nes | remove | 0 | 0 | - | 0 | 0 | 1 | policy 1 | no hybrid steps |
| Nes | event | 0 | 0 | - | 0 | 5127 | 5126 | policy 5126 | OK (all policy) |
| Nes | map | 7686 | 1441 | 18.7 | 0 | 6245 | 7686 | policy 6245; scorer 1441 | OK (hybrid) |
| Nes | rest | 0 | 0 | - | 0 | 6148 | 6148 | policy 6148 | - |
run settings draft_kinds: {('B', 'card_reward,shop,relic,remove,event,map'): 600, ('Ne', 'card_reward,shop,relic,remove,map'): 600, ('Nes', 'card_reward,relic,remove,map'): 600}
run settings scorer_head: {('B', 'mean'): 600, ('Ne', 'mean'): 600, ('Nes', 'mean'): 600}
