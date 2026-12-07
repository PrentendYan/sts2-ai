## Per arm (five heroes, abnormal games excluded from denominator)

| arm | games | abnormal games | abnormal % | Act 1 Boss % | Act 2 Boss % | Act 3 first Boss % | win % | avg floor reached |
|---|---|---|---|---|---|---|---|---|
| P | 500 | 0 | 0.0 | 62.4 | 21.4 | 3.8 | 0.2 | 29.7 |
| Qc | 500 | 0 | 0.0 | 67.2 | 19.8 | 1.2 | 0.2 | 29.9 |
| Qall | 500 | 0 | 0.0 | 60.6 | 14.0 | 1.0 | 0.0 | 27.0 |

## McNemar (paired by same machine and seed, both games normal; exact two-sided; b = scorer arm passed and P did not, c = P passed and scorer arm did not)

| comparison | scope | metric | pairs | scorer arm % | P % | diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Qc vs P | both | B2 | 500 | 19.8 | 21.4 | -1.6 | 47 | 55 | 0.4884 |
| Qc vs P | both | B1 | 500 | 67.2 | 62.4 | +4.8 | 73 | 49 | 0.0369 |
| Qc vs P | machine A | B2 | 250 | 20.8 | 22.4 | -1.6 | 26 | 30 | 0.6889 |
| Qc vs P | machine A | B1 | 250 | 64.0 | 63.6 | +0.4 | 35 | 34 | 1.0000 |
| Qc vs P | machine B | B2 | 250 | 18.8 | 20.4 | -1.6 | 21 | 25 | 0.6587 |
| Qc vs P | machine B | B1 | 250 | 70.4 | 61.2 | +9.2 | 38 | 15 | 0.0022 |
| Qall vs P | both | B2 | 500 | 14.0 | 21.4 | -7.4 | 32 | 69 | 0.0003 |
| Qall vs P | both | B1 | 500 | 60.6 | 62.4 | -1.8 | 77 | 86 | 0.5310 |
| Qall vs P | machine A | B2 | 250 | 12.0 | 22.4 | -10.4 | 14 | 40 | 0.0005 |
| Qall vs P | machine A | B1 | 250 | 59.6 | 63.6 | -4.0 | 36 | 46 | 0.3203 |
| Qall vs P | machine B | B2 | 250 | 16.0 | 20.4 | -4.4 | 18 | 29 | 0.1439 |
| Qall vs P | machine B | B1 | 250 | 61.6 | 61.2 | +0.4 | 41 | 40 | 1.0000 |

## By hero / by machine Act 2 Boss % (normal game count)

| group | P | Qc | Qall |
|---|---|---|---|
| Ironclad | 39.0 (100) | 32.0 (100) | 33.0 (100) |
| Silent | 3.0 (100) | 7.0 (100) | 6.0 (100) |
| Defect | 28.0 (100) | 31.0 (100) | 22.0 (100) |
| Regent | 22.0 (100) | 15.0 (100) | 5.0 (100) |
| Necrobinder | 15.0 (100) | 14.0 (100) | 4.0 (100) |
| machine A | 22.4 (250) | 20.8 (250) | 12.0 (250) |
| machine B | 20.4 (250) | 18.8 (250) | 16.0 (250) |

## Scorer usage (scorer steps / fallback steps, five heroes, normal games)

| arm | card_reward | shop | relic | remove | event | total fallback | scorer_error | fallback reasons |
|---|---|---|---|---|---|---|---|---|
| P | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | - |
| Qc | 6869 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 | 0 | - |
| Qall | 6196 / 0 | 2033 / 6 | 873 / 0 | 192 / 0 | 2643 / 0 | 6 | 0 | shop_cap: 6 |

## Card reward behavior (five heroes; decision records)

| arm | Act 1 first-5-floor skip rate (screens with a skip option) | skip rate over all card reward screens | attack share of picked cards | avg deck size (final, normal games) |
|---|---|---|---|---|
| P | 12.9% (162/1259) | 14.9% (1012/6782) | 61.8% (3580/5791) | 25.7 (n=500) |
| Qc | 12.4% (157/1262) | 24.6% (1684/6843) | 65.4% (3392/5185) | 24.4 (n=500) |
| Qall | 14.5% (179/1238) | 26.0% (1594/6128) | 64.8% (2981/4602) | 22.9 (n=500) |

decision-level fallback (all heroes): {('Qall', 'fb|shop|shop_cap'): 3}
status: {('P', 'ok'): 500, ('Qc', 'ok'): 500, ('Qall', 'ok'): 500}
settings: {'P': {'draft': 'policy', 'draft_kinds': '', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': ''}, 'Qc': {'draft': 'scorer_sim', 'draft_kinds': 'card_reward', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': '[remote path omitted], 'Qall': {'draft': 'scorer_sim', 'draft_kinds': '', 'skip_chars': 'Fool', 'greedy': 1, 'explore_eps': 0.0, 'explore_eps_remove': 0.0, 'explore_eps_event': 0.0, 'solver_profile': None, 'solver_budget_ms': None, 'solver_dop': None, 'asc': None, 'scorer_dir': '[remote path omitted] gen_commit: Counter({'649c090': 1500})
abnormal: []
