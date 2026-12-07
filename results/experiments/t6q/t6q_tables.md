# Table 1 main test (A10, five heroes, combat Medium / 3000 ms / DOP 1; abnormal games excluded from denominator)

| arm | games (normal) | abnormal games | abnormal % | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | win % | avg floor reached | engine CPU s per game | wall-clock s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 1000 | 0 | 0.0 | 72.3 | 25.3 | 5.5 | 0.9 | 32.0 | 38.6 | 37.7 |
| Qc1 | 1000 | 0 | 0.0 | 66.3 | 19.5 | 2.9 | 0.7 | 29.5 | 35.4 | 34.6 |
| Qb1 | 1000 | 0 | 0.0 | 75.4 | 27.0 | 4.4 | 1.0 | 32.6 | 38.1 | 37.1 |

## Table 1b McNemar (paired by same machine and seed, both games normal; exact two-sided; b = comparison arm passed and baseline did not, c = baseline passed and comparison arm did not)

| comparison | scope | metric | pairs | comparison arm % | baseline % | diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Qc1 vs P | both | B2 | 1000 | 19.5 | 25.3 | -5.8 | 77 | 135 | 0.0001 |
| Qc1 vs P | both | B3a | 1000 | 2.9 | 5.5 | -2.6 | 20 | 46 | 0.0019 |
| Qc1 vs P | both | B1 | 1000 | 66.3 | 72.3 | -6.0 | 100 | 160 | 0.0002 |
| Qc1 vs P | both | WIN | 1000 | 0.7 | 0.9 | -0.2 | 7 | 9 | 0.8036 |
| Qc1 vs P | machine A | B2 | 500 | 20.8 | 26.8 | -6.0 | 33 | 63 | 0.0029 |
| Qc1 vs P | machine A | B3a | 500 | 3.6 | 6.8 | -3.2 | 10 | 26 | 0.0113 |
| Qc1 vs P | machine A | B1 | 500 | 66.6 | 71.4 | -4.8 | 47 | 71 | 0.0338 |
| Qc1 vs P | machine A | WIN | 500 | 0.8 | 1.0 | -0.2 | 4 | 5 | 1.0000 |
| Qc1 vs P | machine B | B2 | 500 | 18.2 | 23.8 | -5.6 | 44 | 72 | 0.0118 |
| Qc1 vs P | machine B | B3a | 500 | 2.2 | 4.2 | -2.0 | 10 | 20 | 0.0987 |
| Qc1 vs P | machine B | B1 | 500 | 66.0 | 73.2 | -7.2 | 53 | 89 | 0.0032 |
| Qc1 vs P | machine B | WIN | 500 | 0.6 | 0.8 | -0.2 | 3 | 4 | 1.0000 |
| Qb1 vs P | both | B2 | 1000 | 27.0 | 25.3 | +1.7 | 121 | 104 | 0.2861 |
| Qb1 vs P | both | B3a | 1000 | 4.4 | 5.5 | -1.1 | 29 | 40 | 0.2284 |
| Qb1 vs P | both | B1 | 1000 | 75.4 | 72.3 | +3.1 | 128 | 97 | 0.0453 |
| Qb1 vs P | both | WIN | 1000 | 1.0 | 0.9 | +0.1 | 7 | 6 | 1.0000 |
| Qb1 vs P | machine A | B2 | 500 | 28.8 | 26.8 | +2.0 | 63 | 53 | 0.4035 |
| Qb1 vs P | machine A | B3a | 500 | 5.0 | 6.8 | -1.8 | 14 | 23 | 0.1877 |
| Qb1 vs P | machine A | B1 | 500 | 75.4 | 71.4 | +4.0 | 66 | 46 | 0.0721 |
| Qb1 vs P | machine A | WIN | 500 | 1.0 | 1.0 | +0.0 | 3 | 3 | 1.0000 |
| Qb1 vs P | machine B | B2 | 500 | 25.2 | 23.8 | +1.4 | 58 | 51 | 0.5657 |
| Qb1 vs P | machine B | B3a | 500 | 3.8 | 4.2 | -0.4 | 15 | 17 | 0.8601 |
| Qb1 vs P | machine B | B1 | 500 | 75.4 | 73.2 | +2.2 | 62 | 51 | 0.3469 |
| Qb1 vs P | machine B | WIN | 500 | 1.0 | 0.8 | +0.2 | 4 | 3 | 1.0000 |

## Table 1c By hero / by machine Act 2 Boss % (normal game count)

| group | P | Qc1 | Qb1 |
|---|---|---|---|
| Ironclad | 53.0 (200) | 37.5 (200) | 46.5 (200) |
| Silent | 3.5 (200) | 3.5 (200) | 9.0 (200) |
| Defect | 37.0 (200) | 34.0 (200) | 43.0 (200) |
| Regent | 19.0 (200) | 12.0 (200) | 23.5 (200) |
| Necrobinder | 14.0 (200) | 10.5 (200) | 13.0 (200) |
| machine A | 26.8 (500) | 20.8 (500) | 28.8 (500) |
| machine B | 23.8 (500) | 18.2 (500) | 25.2 (500) |

## Table 1d Scorer usage (scorer steps / fallback steps; all five-hero games)

| arm | card_reward | shop | relic | remove | event | map | rest | card reward fallback | scorer_error | fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | - |
| Qc1 | 13520 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | - |
| Qb1 | 15053 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | - |

## Table 1e Card reward behavior (five heroes; decision records, normal-game files)

| arm | Act 1 first-5-floor skip rate (screens with a skip option) | whole-run skip rate | attack share of picked cards | final deck size (normal-game mean) |
|---|---|---|---|---|
| P | 11.4% (296/2591) | 14.2% (2089/14727) | 62.8% (7949/12664) | 26.7 (n=1000) |
| Qc1 | 4.8% (125/2586) | 5.5% (746/13504) | 49.9% (6363/12762) | 26.6 (n=1000) |
| Qb1 | 13.6% (352/2588) | 24.7% (3710/15007) | 61.4% (6957/11331) | 25.4 (n=1000) |
| S1 | 11.9% (59/496) | 14.9% (456/3070) | 61.5% (1612/2623) | 27.8 (n=200) |
| S2 | 12.1% (60/496) | 15.0% (563/3756) | 60.0% (1921/3203) | 31.3 (n=200) |

# Table 2 solver extra-time probe (A10, five heroes, card picks by policy network; S1 VeryHigh / 9000 ms / DOP 2, S2 VeryHigh / 30000 ms / DOP 2)

| arm | games (normal) | abnormal games | abnormal % | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | win % | avg floor reached | engine CPU s per game | wall-clock s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | 200 | 0 | 0.0 | 73.0 | 34.5 | 11.0 | 3.5 | 34.1 | 185.4 | 107.9 |
| S2 | 200 | 0 | 0.0 | 90.5 | 64.0 | 30.5 | 9.5 | 42.0 | 328.9 | 190.1 |

## Table 2b Boss fight (games entering / win rate of that fight; fights, normal games)

| arm | Act 1 Boss entered | win rate | Act 2 Boss entered | win rate | Final Boss 1 entered | win rate | Final Boss 2 entered | win rate |
|---|---|---|---|---|---|---|---|---|
| S1 | 188 | 77.7 | 129 | 53.5 | 64 | 34.4 | 22 | 31.8 |
| S2 | 192 | 94.3 | 166 | 77.1 | 113 | 54.0 | 61 | 31.1 |

## Table 2c McNemar S2 vs S1

| comparison | scope | metric | pairs | comparison arm % | baseline % | diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| S2 vs S1 | both | WIN | 200 | 9.5 | 3.5 | +6.0 | 14 | 2 | 0.0042 |
| S2 vs S1 | both | B2 | 200 | 64.0 | 34.5 | +29.5 | 65 | 6 | 0.0000 |
| S2 vs S1 | both | B3a | 200 | 30.5 | 11.0 | +19.5 | 43 | 4 | 0.0000 |
| S2 vs S1 | both | B1 | 200 | 90.5 | 73.0 | +17.5 | 36 | 1 | 0.0000 |
| S2 vs S1 | machine A | WIN | 100 | 12.0 | 2.0 | +10.0 | 10 | 0 | 0.0020 |
| S2 vs S1 | machine A | B2 | 100 | 69.0 | 34.0 | +35.0 | 38 | 3 | 0.0000 |
| S2 vs S1 | machine A | B3a | 100 | 37.0 | 9.0 | +28.0 | 29 | 1 | 0.0000 |
| S2 vs S1 | machine A | B1 | 100 | 92.0 | 79.0 | +13.0 | 14 | 1 | 0.0010 |
| S2 vs S1 | machine B | WIN | 100 | 7.0 | 5.0 | +2.0 | 4 | 2 | 0.6875 |
| S2 vs S1 | machine B | B2 | 100 | 59.0 | 35.0 | +24.0 | 27 | 3 | 0.0000 |
| S2 vs S1 | machine B | B3a | 100 | 24.0 | 13.0 | +11.0 | 14 | 3 | 0.0127 |
| S2 vs S1 | machine B | B1 | 100 | 89.0 | 67.0 | +22.0 | 22 | 0 | 0.0000 |

## Table 2d Final Boss fight win-rate difference (S2 vs S1; two-sample proportion z-test, unpaired, report only)

| fight | S2 wins/entered | S1 wins/entered | diff (pts) | p |
|---|---|---|---|---|
| Final Boss 1 | 61/113 (54.0%) | 22/64 (34.4%) | +19.6 | 0.0120 |
| Final Boss 2 | 19/61 (31.1%) | 7/22 (31.8%) | -0.7 | 0.9536 |

## Table 2e Solver stats (per-game mean, normal games)

| arm | searches | ms per search | share hitting time limit | failures | fallback to policy | solver_errors games |
|---|---|---|---|---|---|---|
| P | 17.0 | 2058 | 40.6 | 0 | 576 | 221 |
| Qc1 | 15.8 | 2025 | 38.9 | 1 | 827 | 217 |
| Qb1 | 17.2 | 1994 | 37.5 | 2 | 879 | 242 |
| S1 | 17.6 | 5961 | 38.7 | 0 | 113 | 43 |
| S2 | 20.2 | 9271 | 9.0 | 0 | 192 | 57 |

## By machine win % / Act 2 Boss % (probe)

| machine A | S1 2.0 / 34.0 (100) | S2 12.0 / 69.0 (100) |
| machine B | S1 5.0 / 35.0 (100) | S2 7.0 / 59.0 (100) |

decision-level fallback / explore counts (all heroes): none
status: {('P', 'ok'): 1000, ('Qc1', 'ok'): 1000, ('Qb1', 'ok'): 1000, ('S1', 'ok'): 200, ('S2', 'ok'): 200}
asc: {('P', 10): 1000, ('Qc1', 10): 1000, ('Qb1', 10): 1000, ('S1', 10): 200, ('S2', 10): 200} combat: {('P', 'solver'): 1000, ('Qc1', 'solver'): 1000, ('Qb1', 'solver'): 1000, ('S1', 'solver'): 200, ('S2', 'solver'): 200}
gen_commit: {'9bea743': 3400}
settings: {'P': {'draft': 'policy', 'draft_kinds': '', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'explore_eps_map': 0.0, 'explore_eps_rest': 0.0, 'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': ''}, 'Qc1': {'draft': 'scorer_sim', 'draft_kinds': 'card_reward', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'explore_eps_map': 0.0, 'explore_eps_rest': 0.0, 'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': '[remote path omitted], 'Qb1': {'draft': 'scorer_sim', 'draft_kinds': 'card_reward', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'explore_eps_map': 0.0, 'explore_eps_rest': 0.0, 'profile': 'Medium', 'budget_ms': 3000, 'dop': 1, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': '[remote path omitted], 'S1': {'draft': 'policy', 'draft_kinds': '', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'explore_eps_map': 0.0, 'explore_eps_rest': 0.0, 'profile': 'VeryHigh', 'budget_ms': 9000, 'dop': 2, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': ''}, 'S2': {'draft': 'policy', 'draft_kinds': '', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'explore_eps_map': 0.0, 'explore_eps_rest': 0.0, 'profile': 'VeryHigh', 'budget_ms': 30000, 'dop': 2, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': ''}}
seeds per arm/machine: {('P', 'machine A'): 500, ('Qc1', 'machine A'): 500, ('Qb1', 'machine A'): 500, ('S1', 'machine A'): 100, ('S2', 'machine A'): 100, ('P', 'machine B'): 500, ('Qc1', 'machine B'): 500, ('Qb1', 'machine B'): 500, ('S1', 'machine B'): 100, ('S2', 'machine B'): 100}
abnormal: []
