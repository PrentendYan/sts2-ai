# 01 System Architecture

Three layers: headless game engine (runs the game rules) -> decision makers (PPO policy network / combat solver / scorer) -> training and evaluation tools. All runs are played in the headless engine with no rendering.

```
            +--------------------------------------------+
            |  Headless engine sts2-cli (Sts2Headless,   |
            |  .NET 9); loads game assemblies (not in    |
            |  this repo), patched by this project       |
            +---------------------+----------------------+
                                  | JSON lines protocol (stdin/stdout)
          +-----------------------+-------------------------+
          |                       |                         |
   PPO training (code/ppo)  Run generator / eval       Offline-RL study (code/course_rl)
   network plays all        (code/gen_scorer)          offline data -> BC/AWR/IQL/CQL
   decisions                combat: CombatSolver (omniscient)
                            non-combat: policy / scorer / hybrid
```

## 1. Headless engine

- Base: the third-party open-source headless engine sts2-cli (Sts2Headless), which upstream supports only up to v0.111.0. We build it on machine A, machine B and the dual-GPU eval machine, loading the local game assemblies (v0.113.0; game files are not in this repository).
- Our changes, in chronological order:
  - Adaptation to 5 API changes in v0.113.0 (19 lines).
  - Fix for a shop card-removal loop (one removal per shop; card_removal_available added to the state).
  - Process reuse (consecutive runs in one process; with 24 processes throughput went from 820 naive to 4,916 steps/s).
  - Null reference in the Amalgamator event (null check via a Harmony transpiler).
  - Fix for a map selection hang (select_map_node hang, engine v2fe).
  - Two fidelity bugs found by replaying runs in the real client: an extra heal between acts; the second A10 final boss being skipped (the old engine declared a win after the first). Fixed engines are v2ff / v2pff; all earlier A10 "win" numbers are invalid.
  - The Fool support (engine -fool).
  - Privileged-information switch (STS2_PRIVILEGED: hidden information for the value network, used only by the critic during training).
- Changes are kept as diffs: code/ppo/chars/engine_chars_v2f.diff, code/ppo/xferdiff/*.diff, code/ppo/engine_patches/fast_replay.py. The full engine source is not included.
- Python interface: code/ppo/sts2ai/env.py (allows only start_run / action; any other command raises ForbiddenCommand, preventing save/load-style commands), actions.py (legal action enumeration).

## 2. PPO policy network (code/ppo/sts2ai)

| Component | Files | Description |
|---|---|---|
| Observation encoding | obs.py, obs2.py, obs_rules.py | Entity tokens (cards, relics, enemies, candidate actions, etc.) + hashed ids; obs_rules adds "rule inputs": true damage of each card against each target, whether a kill is possible this turn, block needed, etc. |
| Network | model.py, model2.py | Grouped pooling + per-candidate action scoring + value head; one network shared by six characters |
| Training | ppo.py, ppo_fast.py, ppo_fast2.py | PPO; CPU workers sample, GPU learns |
| Two-machine training | ppo_dist.py, dist_proto.py, dist_actor_loop.sh | Machine A learner + 128 local actor processes; machine B 128 actor processes connect remotely |
| Privileged critic | priv2.py | Value network sees hidden information (training only); policy network sees visible information only |
| Failure restarts | restarts (ppo_fast2.py), STS2_RESTART_FRAC=0.5 | Part of the training runs restart from mid-run states of earlier lost runs (same idea as the failure-driven restarts in arXiv 2611.12088) |
| Imitation auxiliary | bc_aux.py, bc_deck.py, bc_shards.py | Auxiliary imitation loss on human game data (early; the card-reward part was later dropped with --bc_drop card_reward) |
| Evaluation | eval_ckpt.py, eval_ckpt2.py | Fixed eval seeds eval_00000..; a bug in eval_ckpt2 was fixed |

Final configuration of the merged run (11-18):

| Item | Value |
|---|---|
| Scale | 256 actor slots x T 128 = 32,768 rows/iteration; minibatch 4096, epochs 3, lr 2e-4, target_kl 0.03 |
| Character mix | Initially `Ironclad:5`, the other five at 1 each; from 11-22 equal weights 1:1:1:1:1:1 |
| Ascension gating | `--asc_gate 1 --asc_gate_shares 0.8,0.2,0.0`; no character reached the 65% A0 promotion threshold, so until 11-23 no training run was played at A10 |
| Environment variables | STS2_PRIVILEGED=1 STS2_COMPACT_STATE=1 STS2_WIN_BONUS=3 STS2_RESTART_FRAC=0.5 |
| Speed | About 2,400-2,800 steps/s (both machines combined) |
| Checkpoints | Every 25 iterations; stopped at iteration 33400 on 11-23 |

Best network-only performance (network also plays combat): A0 Ironclad about 50%, other characters 13-35%; A10 Ironclad 0.0-0.5% (see docs/02).

## 3. Combat solver: CombatSolver

- Third-party open-source project: https://github.com/Torch1230/CombatSolver (built on 11-14 at 3677d4c / v0.51.5; the 11-30 comparison clone is b3398d8). Depends on STS2-RitsuLib (BAKAOLC, v0.6.13 variant-pack). Its source and binaries are not included.
- Our bridge (code/gen_solver_bridge/TeacherBridge.cs, SearchBridge.cs, Program.cs excerpts): at every combat decision point the engine calls the solver and executes the returned action sequence (play card / potion / end turn). The solver audits Harmony patches when it captures the root state, so one of the engine's own localization patches is temporarily removed during search.
- The solver copies the full true RNG state when searching, i.e. it is omniscient. This is permitted for combat only; network and scorer inputs remain visible-information only.
- Tiers (all wall-clock budgets):

| Name | Setting | Use |
|---|---|---|
| Medium | Medium 3 s | Data generation rounds 0/1 |
| 9 s tier | About 9 s | Probes |
| S2 / 30 s tier | VeryHigh / 30000 ms / DOP 2 | Acceptance and all t6q-t17q game tests from 11-19, offline-RL study |
| S3 / 90 s tier | VeryHigh / 90000 ms / DOP 2 | Line A probe: only +0.5 points of wins over S2, not adopted |

## 4. Run generator and scorer (code/gen_scorer)

- Generator gen_decisions.py: plays full runs with the solver handling combat; at non-combat decision points it explores uniformly at random among legal candidates with probability eps, otherwise the policy network chooses. Each decision point records the visible state, all candidates and the chosen one; each run records its outcome. Data batches include r0 / r1 / r1h / r1h2; difficulty mix A10 70% / A5 20% / A0 10%, The Fool weighted 2.
- Scorer (sts2ai/scorer/sim_*.py):
  - Input: the "post-choice state" of each candidate (the candidate applied to the current visible state), featurized by sim_feat.Featurizer(v2=True).
  - Network: SimValue, d 64, 2 self-attention layers; v3 has 176,389 parameters and a vocabulary of 1,297.
  - Four output heads: P(beat Act 1 boss), P(beat Act 2 boss), P(beat Act 3 first boss), P(win); inference score = mean of the four heads (sim_model.py:96-98).
  - Versions: v0c/v0d (human data), v1b / v1c (simulated data, five kinds), v2 (seven kinds), v3 (all v2 data + new data, 118,990 runs / 3,958,403 rows).
- Hybrid decision (sts2ai/hybrid.py, hybrid_pick): the policy network proposes a_p; the scorer's top candidate is a_s. If the policy assigns a_s probability >= p_min and a_s scores strictly higher than a_p (margin >= tau), choose a_s; otherwise keep a_p. Rest sites always stay with the policy network.
- Acceptance configuration (acc, 11-22): hybrid on six kinds (card_reward, shop, relic, remove, event, map), p_min 0.05, tau 0, scorer v3 four-head mean, rest sites by the policy network; combat S2; A10; greedy, no exploration.

Why a hybrid: used alone (argmax score), all four scorer versions played worse than the policy network. The median gap between the scorer's top and second choice is only 0.005, smaller than its own noise, so a raw argmax is driven by chance differences; it also repeatedly picked Linger in the Abyssal Baths event until the HP loss was fatal (inference + fact, see docs/02 section 5).

## 5. Offline-RL study (code/course_rl)

See docs/03_course_experiment.md. The same features and SimValue network are trained with four offline objectives (BC / AWR / IQL / CQL) and evaluated in game through the same --scorer_dir hook via a minimal change to sim_infer.

## 6. Comparison with arXiv 2611.12088

On 11-16 we compared our setup item by item with the paper (Chen & Xie, Zero-Search RL for STS2 with Failure-Driven Restarts): the paper reports Ironclad A10 15.6%, while our network-only result at the time was 0.1-0.4%. The gap was already 2x at A0 and about 10x at A9, suggesting (inferred) that it comes mainly from overall strength (deck building plus combat across Acts 1-3), not from a second-boss-specific problem. A reference run using the paper's configuration later hit its stop-loss and was rolled back (docs/02).
