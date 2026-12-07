# STS2 line A: solver 90 s budget probe S3 vs S2 (t10q_ Hd)

## Conclusion (pre-registered reading rule)
- Pre-registered rule: S3 vs S2 paired McNemar (win); diff >= +2.0 pts and b > c -> switch to S3; otherwise keep S2.
- Measured (both machines pooled, 599 pairs): S3 win 8.7% vs S2 8.2%, diff +0.5 pts, b 11 / c 8, p 0.648 (not significant). Diff < +2.0 -> **keep S2**.
- Validity: abnormal 1/600 = 0.2% (< 5%, valid); scorer fallback 0/31,841; settings differ from S2 only in budget_ms (30000 -> 90000); seed set identical to S2, exactly 1 record per (machine, idx). The only other load during the test was line B training (Machine A sim_train nice 19, about 1 core); peak load 24.7, never above 26.
- Other metrics (reported only, not part of the rule): Act 3 first boss +2.5 pts (24 vs 9, p 0.0135, significant); Act 2 boss +1.5 pts (p 0.108); Act 1 flat. Win by machine: Machine A +2.0 (10 vs 4, p 0.180), Machine B -1.0 (1 vs 4, p 0.375).
- Cost: CPU per game 341 -> 448 s (+31%), wall clock 207 -> 261 s (+26%); per search 10.5 -> 13.3 s, time-limit hits 10.2% -> 3.3% (inference: most searches finish under 30 s, so raising to 90 s only affects a few searches).

## Run facts (machine time = Beijing)
- dry-run (generation running, load 24-25): Machine A 839 s / CPU 1,189 s, longest single search 76,802 ms; Machine B 271 s / 387 s, 54,963 ms; Traceback 0; both < 15 min abort threshold (Machine A only 61 s under, measured while generation was running).
- Abnormal game: Machine B t10q_0000320 Defect, status no_legal:card_select (no legal action on engine side; S2 same seed normal). Per spec this pair is excluded from paired comparison (599 pairs).

## Table 1 main table (A10, six characters, Hd rule: hybrid six kinds p_min 0.05 tau 0; combat VeryHigh / DOP 2; S2 = 30000 ms (t10q_ Hd), S3 = 90000 ms; abnormal games excluded from denominator)

| Tier | Scope | Games (normal) | Abnormal games | abnormal % | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % | Avg floor reached | CPU s per game | Wall s per game |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S2 | both | 600 | 0 | 0.0 | 91.8 | 68.8 | 30.3 | 8.2 | 43.2 | 341.1 | 206.5 |
| S3 | both | 599 | 1 | 0.2 | 91.8 | 70.3 | 32.7 | 8.7 | 43.5 | 447.5 | 261.2 |
| S2 | Machine A | 300 | 0 | 0.0 | 91.0 | 69.0 | 35.7 | 10.3 | 43.2 | 368.4 | 228.3 |
| S3 | Machine A | 300 | 0 | 0.0 | 91.0 | 70.3 | 39.3 | 12.3 | 43.5 | 502.8 | 297.1 |
| S2 | Machine B | 300 | 0 | 0.0 | 92.7 | 68.7 | 25.0 | 6.0 | 43.1 | 313.8 | 184.6 |
| S3 | Machine B | 299 | 1 | 0.3 | 92.6 | 70.2 | 26.1 | 5.0 | 43.5 | 391.9 | 225.1 |

## Table 2 paired McNemar S3 vs S2 (same machine and seed, both games normal; exact two-sided; b = S3 passed and S2 did not, c = S2 passed and S3 did not)

| Scope | Metric | Pairs | S3 % | S2 % | Diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|
| both | Win | 599 | 8.7 | 8.2 | +0.5 | 11 | 8 | 0.6476 |
| both | Act 3 first boss | 599 | 32.7 | 30.2 | +2.5 | 24 | 9 | 0.0135 |
| both | Act 2 boss | 599 | 70.3 | 68.8 | +1.5 | 17 | 8 | 0.1078 |
| both | Act 1 boss | 599 | 91.8 | 91.8 | +0.0 | 1 | 1 | 1.0000 |
| Machine A | Win | 300 | 12.3 | 10.3 | +2.0 | 10 | 4 | 0.1796 |
| Machine A | Act 3 first boss | 300 | 39.3 | 35.7 | +3.7 | 15 | 4 | 0.0192 |
| Machine A | Act 2 boss | 300 | 70.3 | 69.0 | +1.3 | 6 | 2 | 0.2891 |
| Machine A | Act 1 boss | 300 | 91.0 | 91.0 | +0.0 | 0 | 0 | 1.0000 |
| Machine B | Win | 299 | 5.0 | 6.0 | -1.0 | 1 | 4 | 0.3750 |
| Machine B | Act 3 first boss | 299 | 26.1 | 24.7 | +1.3 | 9 | 5 | 0.4240 |
| Machine B | Act 2 boss | 299 | 70.2 | 68.6 | +1.7 | 11 | 6 | 0.3323 |
| Machine B | Act 1 boss | 299 | 92.6 | 92.6 | +0.0 | 1 | 1 | 1.0000 |

## Table 3 by character (win % / Act 2 boss % / normal games; paired b/c p for win and Act 2, both machines pooled)

| Character | S2 win % | S3 win % | Win b/c p | S2 Act 2 % | S3 Act 2 % | Act 2 b/c p | S2 Act 3 first % | S3 Act 3 first % | n (S2 / S3) |
|---|---|---|---|---|---|---|---|---|---|
| Ironclad | 20.0 | 21.0 | 1/0 1.000 | 90.0 | 91.0 | 1/0 1.000 | 62.0 | 63.0 | 100 / 100 |
| Silent | 1.0 | 1.0 | 0/0 1.000 | 39.0 | 41.0 | 3/1 0.625 | 4.0 | 4.0 | 100 / 100 |
| Defect | 10.0 | 11.1 | 4/3 1.000 | 84.0 | 83.8 | 0/0 1.000 | 34.0 | 38.4 | 100 / 99 |
| Regent | 3.0 | 5.0 | 2/0 0.500 | 81.0 | 81.0 | 2/2 1.000 | 30.0 | 31.0 | 100 / 100 |
| Necrobinder | 7.0 | 7.0 | 2/2 1.000 | 53.0 | 57.0 | 7/3 0.344 | 22.0 | 24.0 | 100 / 100 |
| Fool | 8.0 | 7.0 | 2/3 1.000 | 66.0 | 68.0 | 4/2 0.688 | 30.0 | 36.0 | 100 / 100 |

## Table 4 Boss fights (entries / win rate of that fight; fights, normal games)

| Tier | Scope | Act 1 boss entered | Win rate % | Act 2 boss entered | Win rate % | Final boss 1 entered | Win rate % | Final boss 2 entered | Win rate % |
|---|---|---|---|---|---|---|---|---|---|
| S2 | both | 587 | 93.9 | 514 | 80.4 | 378 | 48.1 | 182 | 26.9 |
| S3 | both | 585 | 94.0 | 518 | 81.3 | 389 | 50.4 | 196 | 26.5 |
| S2 | Machine A | 294 | 92.9 | 253 | 81.8 | 197 | 54.3 | 107 | 29.0 |
| S3 | Machine A | 294 | 92.9 | 255 | 82.7 | 201 | 58.7 | 118 | 31.4 |
| S2 | Machine B | 293 | 94.9 | 261 | 78.9 | 181 | 41.4 | 75 | 24.0 |
| S3 | Machine B | 291 | 95.2 | 263 | 79.8 | 188 | 41.5 | 78 | 19.2 |
boss_idx seen: {('S2', 1, 1): 587, ('S2', 2, 1): 514, ('S2', 3, 1): 378, ('S2', 3, 2): 182, ('S3', 1, 1): 586, ('S3', 2, 1): 519, ('S3', 3, 1): 389, ('S3', 3, 2): 196}

## Table 5 HP fraction when entering the second final boss (hp_in / max_hp; normal games)

| Tier | Entries | < 25% | 25-50% | 50-75% | >= 75% | Mean | Median | Fight win rate % | Mean entry HP (won) | Mean entry HP (lost) |
|---|---|---|---|---|---|---|---|---|---|---|
| S2 | 182 | 41 (22.5%) | 58 (31.9%) | 48 (26.4%) | 35 (19.2%) | 0.482 | 0.472 | 26.9 | 0.689 | 0.406 |
| S3 | 196 | 49 (25.0%) | 54 (27.6%) | 56 (28.6%) | 37 (18.9%) | 0.486 | 0.475 | 26.5 | 0.717 | 0.402 |

## Table 6 Solver stats (per-game mean, normal games)

| Tier | Searches / game | ms per search | Share hitting time limit % | Longest single search ms (fights with searches=1) | Failures | Fallback to policy | Games with solver_errors |
|---|---|---|---|---|---|---|---|
| S2 | 19.3 | 10527 | 10.2 | 33303 | 1 | 645 | 214 |
| S3 | 19.3 | 13317 | 3.3 | 97614 | 0 | 655 | 213 |

## Table 7 Validity / seed check

- S2: abnormal 0/600 = 0.0% (threshold 5%); scorer fallback 0/31616 = 0.0%; fallback reasons -
  - S2 Machine A: records 300, distinct idx 300, duplicate idx 0, idx with exactly 1 normal record 300, range 0-299
  - S2 Machine B: records 300, distinct idx 300, duplicate idx 0, idx with exactly 1 normal record 300, range 300-599
- S3: abnormal 1/600 = 0.2% (threshold 5%); scorer fallback 0/31841 = 0.0%; fallback reasons -
  - S3 Machine A: records 300, distinct idx 300, duplicate idx 0, idx with exactly 1 normal record 300, range 0-299
  - S3 Machine B: records 300, distinct idx 300, duplicate idx 0, idx with exactly 1 normal record 299, range 300-599
- S3 and S2 (machine, idx, character, seed) sets identical: True | S2 600 S3 600
- abnormal: [('S3', 'Machine B', 't10q_0000320', 'Defect', 'no_legal:card_select')]
- status: {('S2', 'ok'): 600, ('S3', 'ok'): 599, ('S3', 'no_legal:card_select'): 1}
- end_kind: {('S2', 'death_combat'): 550, ('S2', 'victory'): 49, ('S2', 'death_noncombat'): 1, ('S3', 'death_combat'): 546, ('S3', 'victory'): 52, ('S3', 'death_noncombat'): 1, ('S3', 'abnormal'): 1}
- gen_commit: {('S2', '747a89f+v2_325b71c+hyb_cebfb8a'): 600, ('S3', '747a89f+v2_325b71c+hyb_cebfb8a'): 600}
- settings: {('S2', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('S2', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('S3', 'Machine A'): ['{"asc": null, "budget_ms": 90000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('S3', 'Machine B'): ['{"asc": null, "budget_ms": 90000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
- hyb settings: {('S2', (0.05, 0.0)): 600, ('S3', (0.05, 0.0)): 600}
- seed prefixes: {('S2', 't10q'): 600, ('S3', 't10q'): 600}
- Non-combat deaths: [('S2', 'Machine A', 't10q_0000292', 'Necrobinder', 1, 9, 'Brain Leech'), ('S3', 'Machine A', 't10q_0000292', 'Necrobinder', 1, 9, 'Brain Leech')]

## Table 8 Pre-registered rule (S3 vs S2 paired McNemar win, both machines pooled)

| Pairs | S3 win % | S2 win % | Diff (pts) | Diff >= +2.0 | b | c | b > c | p | Significant (p < 0.05) | Rule verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 599 | 8.7 | 8.2 | +0.5 | False | 11 | 8 | True | 0.6476 | False | keep S2 |

lines md5: Machine A b994902d4de8628738059b68dd7a5d74, Machine B d9e46cf2a7c4c59c2865f9a351a17a9f; baseline results/experiments/t10q/lines_*.jsonl (Hd arm). Generated by: python3 -I scripts/s3stats.py --s3 lines_mA.jsonl lines_mB.jsonl --s2 ../t10q/lines_mA.jsonl ../t10q/lines_mB.jsonl
