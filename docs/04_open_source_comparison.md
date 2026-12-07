# 04 Evaluation of Open-Source STS2 Agents (11-30)

Result files: results/oss/. The goal was to reproduce the published agents locally and verify that they play without save/load (NoSL).

## 1. Projects evaluated (third-party, MIT; source and weights are not included here)

| Project | Link | Version / commit | Game version |
|---|---|---|---|
| spirenet | https://github.com/YuuLuo/spirenet | v2.1 (commit 36cf473); weights from the v2.1 release: https://github.com/YuuLuo/spirenet/releases/tag/v2.1 | v0.114.0 (hard hash check) |
| AlphaDefect | AlphaDefect-Public (author repository; cloned at commit 51b6ccb) | Weights fool_ema_v24181 / ironclad_ema_v24782 / necrobinder_raw_v25875, etc. | Original training: Ironclad / Necrobinder / The Fool on v0.113.1, Defect / Regent / Silent on v0.111.0; tested on v0.114.0 using the author's game-v0.114.0 adaptation code |
| sts2-sim | (cloned at the same time, commit 3980785) | Not tested | - |
| CombatSolver | https://github.com/Torch1230/CombatSolver | b3398d8 (training used 3677d4c) | - |

The exact URL of AlphaDefect-Public was not recorded (UNKNOWN).

## 2. NoSL (no save/load) read-only code audit

Two review passes, code read only and not executed; 6 cited lines spot-checked.

- spirenet: NoSL holds at the code level. Evaluation uses only RESET / STEP / QUIT; FORK is registered only with --search; HIDDEN bits are cleared during evaluation (habit_eval.py:2151,2159); lost runs stay in the denominator (evalpanel.py:10-11). Gray areas: "?" room odds (derivable from rules, not shown in the UI); FORECAST / CALC / tables 21-26 are not covered by the perturbation leakage test.
- AlphaDefect greedy: NoSL holds (evaluator.py:707 counts a stuck run as a loss; privileged features are 0 during evaluation). Search mode: no rewinding in the actual game, rollouts re-sample RNG in a separate process; known gap: in v0.113.1, reseeding does not change the card / monster RNG (stated by the author, RunSession.cs:786), and three streams are skipped (UpFront / UnknownMapPoint / TreasureRoomRelics); impact UNKNOWN.
- Not verifiable from code for either project: the actual run parameters and raw logs behind the authors' published win rates, and whether runs were filtered afterwards.

## 3. spirenet v2.1 (dual-GPU eval machine, v0.114.0, A10, greedy network-only with no rollouts, 500 freshly drawn seeds per character, run offline)

| Character | Normal A10 wins / 500 | % | Dread mode (--dread, another 500 seeds) wins / 500 | % |
|---|---|---|---|---|
| Ironclad | 438 | 87.6 | 146 | 29.2 |
| Defect | 453 | 90.6 | 134 | 26.8 |
| Silent | 447 | 89.4 | 149 | 29.8 |
| Regent | 417 | 83.4 | 108 | 21.6 |
| Necrobinder | 415 | 83.0 | 98 | 19.6 |
| The Fool | 363 | 72.6 | 65 | 13.0 |
| Total | 2533 / 3000 | 84.4 | 700 / 3000 | 23.3 |

- 0 errors / timeouts, 0 truncations, 500 rows per character, seeds unique and identical to the panel.
- Cross-hardware reproduction: on machine A with the same seeds, Ironclad 438 and Defect 455 (dual-GPU eval machine 453, a difference of 2 runs).
- Dread mode uses the same weights unchanged (not trained for Dread mode); design in docs/06.
- Files: results/oss/spirenet/results/ours500_<character>/ (summary.json, games.jsonl, per-run episodes) and dread500_<character>/; seed panels in results/oss/spirenet/panels/; run scripts run_one.sh, chain_dread.sh.

## 4. AlphaDefect reference test (dual-GPU eval machine, v0.114.0, A10, greedy with no rollouts, CPU inference, run offline, 500 freshly drawn seeds per character, excluding the author's 21,000-seed pool)

Note: the networks were not trained on v0.114.0, so these are reference numbers.

| Character | Wins / 500 | % | Author-reported (original version, greedy) % |
|---|---|---|---|
| Ironclad | 340 | 68.0 | 67.9 (v0.113.1) |
| Defect | 388 | 77.6 | 76.7 (v0.111.0) |
| Silent | 354 | 70.8 | 71.3 (v0.111.0) |
| Regent | 350 | 70.0 | 74.1 (v0.111.0) |
| Necrobinder | 312 | 62.4 | 63.1 (v0.113.1) |
| The Fool | 108 | 21.6 | 62.2 (v0.113.1) |
| Total | 1852 / 3000 | 61.7 | - |

- 0 stuck runs, 0 errors, 500 rows per character, seeds unique and identical to the panel. Rollout (search) mode was not tested.
- Files: results/oss/alphadefect/results/ours500_<character>_s{0,1}.log (two shards per character; the last log line has run and win counts), panels/. Per-run runs_s*.jsonl (219 MB) is not included.

## 5. Comparison with this project (different settings, qualitative only)

| System | Combat | Non-combat | Game version | A10 win |
|---|---|---|---|---|
| spirenet v2.1 | Network greedy | Network greedy | v0.114.0 | 84.4% (3,000) |
| AlphaDefect | Network greedy | Network greedy | v0.114.0 (not its training version) | 61.7% (3,000) |
| This project: same-network basis | Omniscient solver, 30 s tier | Policy network + scorer hybrid | v0.113.0 | 15.2% (599) |
| This project: network only | Network | Network | v0.113.0 | 0.0-0.5% (Ironclad) |

- Fact: the open-source agents playing network-only are more than 4-5x better than our "network + omniscient solver" system.
- Inferred: the gap comes mainly from training scale and network / observation design (spirenet trained on 0.66-10.4 billion samples per character; our six characters combined had about 0.83 billion steps at iteration 27175, followed by about 6,000 more iterations), and from our weak non-combat decisions (deck building). Our own step count is estimated from "about 2,500 steps/s" and the iteration count; the exact value is UNKNOWN.
