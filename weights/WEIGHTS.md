# Weights

All .pt / .pt.gz files are stored in git-lfs; run `git lfs pull` after cloning. md5 values were computed at packaging time (12-01); entries marked "verified" match the md5 recorded during the experiments.

## 1. PPO policy network (weights/ppo/)

| File | Bytes | md5 | What it is | Results produced |
|---|---|---|---|---|
| ckpt_it27025.pt | 93,029,977 | 8444bc0efa292a0a315aabaca88fc39a | Merged-run PPO iteration 27025 (about 835 million steps, written 11-20 00:04 Beijing time), shared by six characters. Copy of machine A's gen_solver/ckpt.pt (verified, recorded md5 8444bc0e) | All generated data from machine A and the machine A half of t3-t15q and the acceptance run acc; t16q control arm; t17q/O; the "same-network basis 15.2%"; behavior policy of the offline-RL study (beh / beh2 arms) |
| early/ppo_it500_net_fp16.pt.gz | 4,179,257 | e437e542965d01d4cd48ce3afef8776b | Early PPO v1 checkpoint (iteration 500, network only, fp16, gzip), saved 11-14. Inferred to belong to run ppo_v1_act2 (curriculum stage up to Act 2), not verified | Early Act 1 / Act 2 evaluations |
| early/ppo_it1800_net_fp16.pt.gz | 4,220,995 | 0e847d3cc54175e66bfcd6ac6d8bb170 | Same as above, iteration 1800 | Same as above |

Not included: the latest merged-run checkpoint, machine A ckpt_latest.pt (iteration 33400, md5 687cc7e9b8e5fe6ed46985313662b533), the equal-weight training checkpoint ckpt_eq_it30350.pt (md5 faa24abb...), machine B's iteration 12252 network (md5 f996b378...), and the remaining ckpt_it*.pt. These were not exported from the training machines.

Loading: code/ppo/sts2ai/ppo_fast2.py / model2.py (checkpoints carry metadata such as iter); the generator takes it via `--ckpt` (code/gen_scorer/sts2ai/gen_decisions.py).

## 2. Scorer (weights/scorer/)

Each directory is a --scorer_dir: best.pt + meta.json + names.json + vocab.json, loaded by code/gen_scorer/sts2ai/scorer/sim_infer.py (ScorerSim).

| Directory | best.pt bytes | md5 | What it is | Results produced |
|---|---|---|---|---|
| v1b/ | 703,847 | 50a8d256eea32a56c7f6c2fe5c7cde50 | First scorer trained on simulated data (v1b architecture) | t4q (inferred, see results/experiments/scorer_simv1/t4q/t4q_tables.md); t6q "v1b card rewards only" arm (win 1.0%, indistinguishable from the policy network) |
| v1c/ | 772,239 | d696031e2212d6d141a88524e0595f3f | Retrained v1c | t6q "v1c card rewards only" arm (significantly worse than the policy network, dropped) |
| v3/ | 717,159 | 8c2b8373f5270d3c7cb776f927c9f696 | v3 seven-kind scorer: 118,990 runs / 3,958,403 rows, 176,389 parameters, 5 epochs, vocabulary 1,297, score = four-head mean (verified; the dual-GPU eval machine copy has the same md5) | t11q Hd3, t13q, t14q, acceptance run acc (9.6%), t16q, t17q, offline-RL study scorer_v3 arm |

Not included: v2 (out_v2/model, md5 dfeec637942e97496862c4308517bceb), used in t7q-t11q, which was not exported from the training machines. Weights for v0c / v0d (human-data versions) are also not available.

## 3. Offline-RL study models (weights/course/)

All share one architecture (SimValue, d 64, 2 self-attention layers, same as scorer v2/v3); every best.pt is 717,159 bytes. Directory format matches the scorer (best.pt, meta.json with training parameters and per-epoch losses, names.json, vocab.json). model/ = decision policy; value/ = V(s); q/ = IQL's Q(s,a). Training data: data/course_rl/; code: code/course_rl/course/train.py. Results: docs/03_course_experiment.md.

| Directory | md5 (model/best.pt) | Method | Offline / online results |
|---|---|---|---|
| bc/ | f62ff5aa99c87a62c4e5705d066abb14 | BC | R1, R2 (bc arm win 4.67%) |
| awr_boss/ | daf3f0cb2c2050097c96848d2396e221 | AWR, return boss, inverse temperature 2 (value/ 66b40e7d2640a0e910264a2bcd8a11c9) | R1, R2 (6.00%) |
| awr_win/ | ccc42551e7f6c6461ba15105bb88f130 | AWR, return win (value/ 19744d05be10b786d8244f0d018fabfa) | R1 (offline only) |
| awr_boss_inv1/ | 40586dfee057d9ccf0b2d4dd70e9250e | AWR inverse temperature 1 (reuses awr_boss's V) | R3 |
| awr_boss_inv3/ | 941f6adea9e1c06e3762c7c549f1d541 | AWR inverse temperature 3 | R3, R5 (awr_boss_inv3 arm 4.67%) |
| awr_boss_inv30/ | faf947f0aa4970b79798809878317eac | AWR inverse temperature 30 | R3 |
| awr_boss_inv100/ | bdb619f19072988a0f0026a6a7b3cf7c | AWR inverse temperature 100 | R3 |
| awr_boss_inv300/ | da4521beb74d402c4c29c609b155002f | AWR inverse temperature 300 | R3 |
| iql_boss/ | 7c2f1a2eac5bb795cefc04f428e9a261 | IQL beta 10, return boss (q/ cb21d4a8687e27d327aa8c499f3fa259, value/ aa754cd7f6bddcd9ba8d775023f74f9a) | R1, R2 (3.67%) |
| iql_win/ | 1ca4c8407a264f047f1080cc9fcaf6e6 | IQL beta 10, return win (q/ d1c9d1c36bc850de15daab43a133be12, value/ 19e0c6decd0d7f0005ec9c9fc12c8661) | R1 (offline only) |
| iql_boss_b1/ | 93146fba8915ef56af0c2c4090e806df | IQL beta 1 (reuses iql_boss's Q/V) | R3 |
| iql_boss_b3/ | 43b5a878b1dfb0d37c0dd508b111a5a4 | IQL beta 3 | R3 |
| iql_boss_b30/ | 703d73383a4494c5d39e92f0b6652f96 | IQL beta 30 | R3 |
| iql_boss_b100/ | e42a4596754f944f2c8e869d33bc1a98 | IQL beta 100 (q/ 39dfa9b034c56564d1b83e7a43eb227e, value/ 820fd7504434d715a8ecaf74e7d4c130) | R1, R3, R5 (iql_b100 arm 4.33%; card-removal model of the hybrid_remove arm) |
| iql_boss_b300/ | 0be2683f0a4834a22fa445e5b56e7302 | IQL beta 300 | R3 |
| cql_boss/ | 05164ceefc04cec2fb915242a0c374e2 | Discrete CQL, alpha 0.5 | R3 |

24 best.pt files in total (16 policies + 5 value + 3 q).

## 4. Third-party weights (not included)

| Project | Where to get it |
|---|---|
| spirenet v2.1 (6 characters, *-ema.pt) | https://github.com/YuuLuo/spirenet/releases/tag/v2.1 ; sha256 in mod/packaging/SpireNet-SHA256SUMS.txt |
| AlphaDefect | Author repository (AlphaDefect-Public, commit 51b6ccb) |
| CombatSolver | Not a neural network; source at https://github.com/Torch1230/CombatSolver |
