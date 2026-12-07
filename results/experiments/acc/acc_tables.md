# Table 1 main table (A10, six characters, combat VeryHigh / 30000 ms / DOP 2, all exploration 0; abnormal games excluded from denominator)

| Arm | Games (normal) | Abnormal games | Abnormal % | Act 1 boss % | Act 2 boss % | Act 3 first boss % | Win % | Avg floor reached | CPU s per game | Wall s per game |
|---|---|---|---|---|---|---|---|---|---|---|
| ACC | 1200 | 0 | 0.0 | 92.2 | 71.5 | 31.4 | 9.6 | 43.8 | 380.8 | 224.6 |

## Table 2 McNemar (paired by same machine and seed, both games normal; exact two-sided; b = comparison arm passed and baseline did not, c = baseline passed and comparison arm did not)

| Comparison | Scope | Metric | Pairs | Comparison arm % | Baseline arm % | Diff (pts) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|

## Table 3 Boss fights (games entering / win rate of that fight; fights, normal games)

| Arm | Act 1 boss entered | Win rate | Act 2 boss entered | Win rate | Final boss 1 entered | Win rate | Final boss 2 entered | Win rate |
|---|---|---|---|---|---|---|---|---|
| ACC | 1183 | 93.6 | 1043 | 82.3 | 773 | 48.8 | 376 | 30.6 |
boss_idx seen: {(1, 1): 1183, (2, 1): 1043, (3, 1): 773, (3, 2): 376}

## Table 4 Win % by character / machine (Act 2 boss %; normal games)

| Group | ACC |  |
|---|---|
| Ironclad | 24.5 (92.5; n=200) |  |
| Silent | 3.0 (48.0; n=200) |  |
| Defect | 12.5 (85.0; n=200) |  |
| Regent | 5.0 (77.5; n=200) |  |
| Necrobinder | 7.5 (58.5; n=200) |  |
| Fool | 5.0 (67.5; n=200) |  |
| Machine A | 11.8 (73.0; n=600) |  |
| Machine B | 7.3 (70.0; n=600) |  |

## Table 5 Decision attribution (override steps [draft_by scorer] / fallback steps / policy network steps; all games, run record draft.by_kind)

| Arm | card_reward | shop | relic | remove | event | map | rest | Override total | Fallback total | Fallback / (hybrid steps + fallback) % | scorer_error | Fallback reasons (top 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ACC | 3121 / 0 / 18863 | 3150 / 0 / 11780 | 332 / 0 / 2833 | 0 / 0 / 0 | 690 / 0 / 9218 | 2899 / 0 / 12484 | 0 / 0 / 12182 | 10192 | 0 | 0.0 | 0 | - |

## Table 6 Rest site behavior (rest site option decisions, normal-game decision files)

| Arm | Rest site decisions | Heal | Smith | Other | Heal % | Rest site decisions at full HP | Of which heal | Other option breakdown |
|---|---|---|---|---|---|---|---|---|
| ACC | 9612 | 6675 | 2570 | 367 | 69.4 | 1669 | 535 | DIG 88; KINDLE 75; LIFT 1; RESTORE 203 |

## Table 7 Card reward skip rate / final deck

| Arm | Overall skip rate (screens with a skip option) | Final deck size (normal-game mean) | Deck size in won games | Skip rate by character |
|---|---|---|---|---|
| ACC | 16.1% (3528/21908) | 30.9 (n=1200) | 33.9 (n=115) | Iron 15.2; Sile 16.4; Defe 12.9; Rege 15.8; Necr 15.6; Fool 21.3 |

## Table 8 Solver stats (per-game mean, normal games)

| Arm | Searches | ms per search | Share hitting time limit | Failures | Fallback to policy | Games with solver_errors |
|---|---|---|---|---|---|---|
| ACC | 19.6 | 11257 | 11.7 | 0 | 1309 | 431 |

## Validity

- ACC: abnormal 0/1200 = 0.0% (threshold 5%); fallback 0/65370 = 0.0% (threshold 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('ACC', 'ok'): 1200}
end_kind: {('ACC', 'victory'): 115, ('ACC', 'death_combat'): 1081, ('ACC', 'death_noncombat'): 4}
asc: {('ACC', 10): 1200} combat: {('ACC', 'solver'): 1200}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a+wh_e23a698': 1200}
settings: {('ACC', 'Machine A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('ACC', 'Machine B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[remote path omitted], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('ACC', 'Machine A', 'Ironclad'): 100, ('ACC', 'Machine A', 'Silent'): 100, ('ACC', 'Machine A', 'Defect'): 100, ('ACC', 'Machine A', 'Regent'): 100, ('ACC', 'Machine A', 'Necrobinder'): 100, ('ACC', 'Machine A', 'Fool'): 100, ('ACC', 'Machine B', 'Ironclad'): 100, ('ACC', 'Machine B', 'Silent'): 100, ('ACC', 'Machine B', 'Defect'): 100, ('ACC', 'Machine B', 'Regent'): 100, ('ACC', 'Machine B', 'Necrobinder'): 100, ('ACC', 'Machine B', 'Fool'): 100}
seed prefixes: {'acc': 1200}
pair set equal: {'ACC': True}
abnormal: []

## Table 9 Override rate by kind (override steps / total hybrid decision steps of that kind; run record by_kind hyb; all games) + decision-file breakdown (normal games)

| Arm | Kind | Overrides | Hybrid total steps | Override rate % | Fallback | a_s != a_p steps | Mean score gap on overrides | Overrides with a_s prob < 0.10 | < 0.05 | < 0.02 | < p_min (violation) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ACC | card_reward | 3121 | 21984 | 14.2 | 0 | 3121 | 0.0285 | 854 | 0 | 0 | 0 |
| ACC | shop | 3150 | 14930 | 21.1 | 0 | 1981 | 0.0236 | 564 | 0 | 0 | 0 |
| ACC | relic | 332 | 3165 | 10.5 | 0 | 332 | 0.0377 | 75 | 0 | 0 | 0 |
| ACC | event | 690 | 9908 | 7.0 | 0 | 690 | 0.0166 | 210 | 0 | 0 | 0 |
| ACC | map | 2899 | 15383 | 18.8 | 0 | 2899 | 0.0206 | 344 | 0 | 0 | 0 |
| ACC | card_reward (decision file) | 3121 | 21984 | 14.2 | - | - | - | - | - | - | - |
| ACC | shop (decision file) | 1981 | 8555 | 23.2 | - | - | - | - | - | - | - |
| ACC | relic (decision file) | 332 | 3165 | 10.5 | - | - | - | - | - | - | - |
| ACC | remove (decision file) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| ACC | event (decision file) | 690 | 9906 | 7.0 | - | - | - | - | - | - | - |
| ACC | map (decision file) | 2899 | 15383 | 18.8 | - | - | - | - | - | - | - |
| ACC | Total (decision file) | 9023 | 58995 | 15.3 | - | - | - | - | - | - | - |

## Table 10 Non-combat deaths / Abyssal Baths (normal games)

| Arm | Non-combat death games | Baths entries | Games entering | First-screen option | Linger count | Exit count | Died in Baths (non-combat death + last decision is Baths) | Death % after entering | Non-combat death location (machine seed character act/floor last decision) | Baths option counts (decision file) |
|---|---|---|---|---|---|---|---|---|---|---|
| ACC | 4 | 99 | 99 | Abstain 99 | 0 | 0 | 0 | 0.0 | Machine A acc_0000147 Regent 3/13 Slippery Bridge; Machine A acc_0000364 Necrobinder 3/4 Slippery Bridge; Machine A acc_0000202 Necrobinder 3/3 Slippery Bridge; Machine B acc_0000757 Silent 3/16 rest | Abstain 99 |

## Table 11 Map path / normal fights

| Arm | Map decisions with an elite option | Chose elite | Chose elite % | Normal fights per game (normal games) | Elite fights per game |
|---|---|---|---|---|---|
| ACC | 4420 | 1172 | 26.5 | 11.18 | 4.34 |
hyb settings: {('ACC', (0.05, 0.0)): 1200}

## Table 12 Pre-registered reading aid (both machines pooled, paired McNemar; criterion: win >= B + 1.0 pts, or Act 2 boss paired significantly better (p < 0.05 and arm higher) and win not below B; significantly worse = p < 0.05 on win or Act 2 boss and arm lower)

| Comparison | Win % (arm / baseline) | Diff (pts) | Win b/c p | Act 2 boss % (arm / baseline) | Diff (pts) | Act 2 b/c p | Non-combat death games (arm / baseline) |
|---|---|---|---|---|---|---|---|
