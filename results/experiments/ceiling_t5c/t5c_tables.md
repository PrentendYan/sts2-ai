## Table 1 A10 (five heroes, abnormal games excluded from denominator)

| arm | games | abnormal games | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | win % | avg floor | engine CPU s per game | wall-clock s per game |
|---|---|---|---|---|---|---|---|---|---|
| A10 S0 | 500 | 0 | 75.0 | 32.6 | 6.8 | 1.4 | 33.6 | 37.9 | 37.9 |
| A10 S1 | 500 | 0 | 77.6 | 42.2 | 11.6 | 3.0 | 36.0 | 184.4 | 108.7 |
| A10 CP | 500 | 0 | 46.6 | 9.2 | 2.2 | 0.2 | 22.6 | 3.8 | 3.9 |

## Table 2 A0 (five heroes, abnormal games excluded from denominator)

| arm | games | abnormal games | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | win % | avg floor | engine CPU s per game | wall-clock s per game |
|---|---|---|---|---|---|---|---|---|---|
| A0 S0 | 300 | 0 | 87.7 | 54.7 | 18.3 | 18.3 | 40.5 | 50.5 | 50.5 |
| A0 CP | 300 | 0 | 92.3 | 67.0 | 26.0 | 26.0 | 42.1 | 7.7 | 7.8 |

## Table 3 Boss fight (games entering / win rate of that fight; fight records, normal games)

| arm | Act 1 Boss entered | Act 1 Boss win rate | Act 2 Boss entered | Act 2 Boss win rate | Final Boss 1 entered | Final Boss 1 win rate | Final Boss 2 entered | Final Boss 2 win rate |
|---|---|---|---|---|---|---|---|---|
| A10 S0 | 473 | 79.3 | 310 | 52.6 | 128 | 26.6 | 34 | 20.6 |
| A10 S1 | 477 | 81.3 | 336 | 62.8 | 181 | 32.0 | 58 | 25.9 |
| A10 CP | 362 | 64.4 | 100 | 46.0 | 31 | 35.5 | 11 | 9.1 |
| A0 S0 | 300 | 87.7 | 257 | 63.8 | 159 | 34.6 | 0 | - |
| A0 CP | 295 | 93.9 | 243 | 82.7 | 171 | 45.6 | 0 | - |

## Table 4 Average HP lost per fight (hp_in - hp_out; lost fights hp_out = 0; parentheses = fight count)

| arm | act | normal | elite | Boss |
|---|---|---|---|---|
| A10 S0 | 1 | 2.3 (2858) | 14.6 (791) | 44.0 (473) |
| A10 S0 | 2 | 5.6 (1753) | 21.6 (551) | 52.1 (310) |
| A10 S0 | 3 | 6.1 (699) | 32.2 (196) | 65.5 (162) |
| A10 S0 | all | 3.9 (5310) | 19.4 (1538) | 50.4 (945) |
| A10 S1 | 1 | 2.2 (2858) | 13.6 (803) | 41.6 (477) |
| A10 S1 | 2 | 5.1 (1848) | 18.5 (618) | 47.3 (336) |
| A10 S1 | 3 | 5.4 (936) | 24.9 (264) | 63.2 (239) |
| A10 S1 | all | 3.7 (5642) | 17.2 (1685) | 48.4 (1052) |
| A10 CP | 1 | 5.5 (2674) | 24.4 (661) | 44.2 (362) |
| A10 CP | 2 | 12.3 (966) | 31.8 (249) | 49.9 (100) |
| A10 CP | 3 | 13.8 (180) | 34.2 (41) | 59.5 (42) |
| A10 CP | all | 7.6 (3820) | 26.8 (951) | 46.6 (504) |
| A0 S0 | 1 | 1.1 (1847) | 6.8 (358) | 34.6 (300) |
| A0 S0 | 2 | 3.2 (1388) | 10.1 (287) | 46.5 (257) |
| A0 S0 | 3 | 3.3 (809) | 19.0 (147) | 70.9 (159) |
| A0 S0 | all | 2.3 (4044) | 10.3 (792) | 46.9 (716) |
| A0 CP | 1 | 3.3 (1854) | 14.1 (345) | 29.8 (295) |
| A0 CP | 2 | 7.6 (1449) | 17.9 (266) | 36.2 (243) |
| A0 CP | 3 | 8.7 (971) | 26.3 (160) | 60.2 (171) |
| A0 CP | all | 6.0 (4274) | 18.0 (771) | 39.3 (709) |

## McNemar (paired by same machine and seed, both games normal; exact two-sided; b = comparison arm passed and S0 did not, c = S0 passed and comparison arm did not)

| comparison | metric | pairs | comparison arm % | S0 % | diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|
| a10_S1 vs a10_S0 | B2 | 500 | 42.2 | 32.6 | +9.6 | 80 | 32 | 0.0000 |
| a10_S1 vs a10_S0 | WIN | 500 | 3.0 | 1.4 | +1.6 | 12 | 4 | 0.0768 |
| a10_S1 vs a10_S0 | B3a | 500 | 11.6 | 6.8 | +4.8 | 42 | 18 | 0.0027 |
| a10_CP vs a10_S0 | B2 | 500 | 9.2 | 32.6 | -23.4 | 16 | 133 | 0.0000 |
| a10_CP vs a10_S0 | WIN | 500 | 0.2 | 1.4 | -1.2 | 0 | 6 | 0.0312 |
| a0_CP vs a0_S0 | B2 | 300 | 67.0 | 54.7 | +12.3 | 75 | 38 | 0.0006 |
| a0_CP vs a0_S0 | WIN | 300 | 26.0 | 18.3 | +7.7 | 48 | 25 | 0.0095 |

## Final Boss fight win-rate difference (S1 vs S0, A10; two-sample proportion z-test, unpaired)

| fight | S1 wins/entered | S0 wins/entered | diff (pts) | z | p |
|---|---|---|---|---|---|
| Final Boss 1 | 58/181 (32.0%) | 34/128 (26.6%) | +5.5 | 1.04 | 0.2993 |
| Final Boss 2 | 15/58 (25.9%) | 7/34 (20.6%) | +5.3 | 0.57 | 0.5670 |

## By hero win % / Act 2 Boss % (normal game count)

| hero | A10 S0 | A10 S1 | A10 CP | A0 S0 | A0 CP |
|---|---|---|---|---|---|
| Ironclad | 5.0 / 51.0 (100) | 10.0 / 71.0 (100) | 1.0 / 19.0 (100) | 38.3 / 80.0 (60) | 51.7 / 81.7 (60) |
| Silent | 0.0 / 8.0 (100) | 0.0 / 13.0 (100) | 0.0 / 0.0 (100) | 1.7 / 28.3 (60) | 6.7 / 50.0 (60) |
| Defect | 0.0 / 53.0 (100) | 4.0 / 61.0 (100) | 0.0 / 14.0 (100) | 26.7 / 70.0 (60) | 36.7 / 85.0 (60) |
| Regent | 1.0 / 34.0 (100) | 1.0 / 40.0 (100) | 0.0 / 8.0 (100) | 13.3 / 58.3 (60) | 16.7 / 61.7 (60) |
| Necrobinder | 1.0 / 17.0 (100) | 0.0 / 26.0 (100) | 0.0 / 5.0 (100) | 11.7 / 36.7 (60) | 18.3 / 56.7 (60) |

## By machine win % / Act 2 Boss %

| machine A | 1.2 / 31.6 (250) | 2.4 / 45.2 (250) | 0.0 / 9.2 (250) | 20.0 / 55.3 (150) | 28.0 / 68.7 (150) |
| machine B | 1.6 / 33.6 (250) | 3.6 / 39.2 (250) | 0.4 / 9.2 (250) | 16.7 / 54.0 (150) | 24.0 / 65.3 (150) |

## Solver stats (per-game mean, normal games)

| arm | searches | ms per search | share of searches hitting time limit | failures | fallback to policy | solver_errors |
|---|---|---|---|---|---|---|
| A10 S0 | 17.8 | 1980 | 37.8 | 0 | 387 | 127 |
| A10 S1 | 18.6 | 5699 | 35.3 | 0 | 360 | 135 |
| A10 CP | 0.0 | - | - | 0 | 0 | 0 |
| A0 S0 | 21.7 | 2182 | 49.5 | 0 | 272 | 107 |
| A0 CP | 0.0 | - | - | 0 | 0 | 0 |

status: {('a0_CP', 'ok'): 300, ('a0_S0', 'ok'): 300, ('a10_CP', 'ok'): 500, ('a10_S0', 'ok'): 500, ('a10_S1', 'ok'): 500}
settings: {'a10_S0': {'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'draft': 'policy', 'ckpt': '[remote path omitted], 'a10_S1': {'profile': 'VeryHigh', 'budget_ms': 9000, 'dop': 2, 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'draft': 'policy', 'ckpt': '[remote path omitted], 'a10_CP': {'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'draft': 'policy', 'ckpt': '[remote path omitted], 'a0_S0': {'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'draft': 'policy', 'ckpt': '[remote path omitted], 'a0_CP': {'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'draft': 'policy', 'ckpt': '[remote path omitted]
combat: {('a0_CP', 'policy'): 300, ('a0_S0', 'solver'): 300, ('a10_CP', 'policy'): 500, ('a10_S0', 'solver'): 500, ('a10_S1', 'solver'): 500} gen_commit: {'649c090': 2100}
asc: {('a0_CP', 0): 300, ('a0_S0', 0): 300, ('a10_CP', 10): 500, ('a10_S0', 10): 500, ('a10_S1', 10): 500}
abnormal: []
