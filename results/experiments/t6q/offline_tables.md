# t6q offline check: card reward decisions under r0 uniform random exploration (no model training)

- Data: *_r0_rows / *_r0_runs under [remote path omitted]; only kind=card_reward, explore=True and explore_src=eps, candidates > 1.
- Outcome: beat the boss of the Act the decision was made in (Act 1 b1 / Act 2 b2 / Act 3 b3a). Tertiles are computed separately within each Act group (boundary values go to the lower bin).
- Interval: run-level bootstrap (all decisions in a run resampled together), 2000 resamples, 2.5 / 97.5 percentiles.
- Decisions included 49592 (runs 13891); excluded: {'chosen other (select_bundle )': 93, 'run excluded (acc_/combat/ancient skipped)': 3}
- Decisions per Act per group: {'Act1 atk': 11802, 'Act1 non': 13653, 'Act1 skip': 8396, 'Act2 atk': 4606, 'Act2 non': 5306, 'Act2 skip': 3293, 'Act3 atk': 941, 'Act3 non': 952, 'Act3 skip': 643}

## Table 3a: by deck attack-card share tertile, random pick of attack / non-attack / skip

| Act | Bin (range) | Comparison | n_A / n_B (decisions) | Runs | A beat-Act-boss % | B % | Diff A-B (pts) | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Act 1 | low [0.214, 0.467] | attack vs non-attack (skill/power) | 3914 / 5029 | 6207 | 48.3 | 46.0 | +2.30 | [+0.09, +4.42] |
| Act 1 | low [0.214, 0.467] | attack vs skip | 3914 / 2977 | 6207 | 48.3 | 44.1 | +4.21 | [+1.90, +6.58] |
| Act 1 | low [0.214, 0.467] | non-attack (skill/power) vs skip | 5029 / 2977 | 6207 | 46.0 | 44.1 | +1.91 | [-0.23, +4.13] |
| Act 1 | mid (0.467, 0.545] | attack vs non-attack (skill/power) | 4126 / 4579 | 7201 | 49.3 | 46.4 | +2.94 | [+0.89, +5.06] |
| Act 1 | mid (0.467, 0.545] | attack vs skip | 4126 / 2891 | 7201 | 49.3 | 47.4 | +1.99 | [-0.38, +4.45] |
| Act 1 | mid (0.467, 0.545] | non-attack (skill/power) vs skip | 4579 / 2891 | 7201 | 46.4 | 47.4 | -0.95 | [-3.19, +1.36] |
| Act 1 | high (0.545, 0.846] | attack vs non-attack (skill/power) | 3762 / 4045 | 5613 | 55.9 | 55.7 | +0.25 | [-1.91, +2.46] |
| Act 1 | high (0.545, 0.846] | attack vs skip | 3762 / 2528 | 5613 | 55.9 | 56.2 | -0.24 | [-2.61, +2.25] |
| Act 1 | high (0.545, 0.846] | non-attack (skill/power) vs skip | 4045 / 2528 | 5613 | 55.7 | 56.2 | -0.50 | [-2.84, +1.95] |
| Act 2+ | low [0.2, 0.5] | attack vs non-attack (skill/power) | 2131 / 2579 | 2897 | 22.9 | 21.7 | +1.18 | [-1.10, +3.44] |
| Act 2+ | low [0.2, 0.5] | attack vs skip | 2131 / 1515 | 2897 | 22.9 | 21.0 | +1.86 | [-1.19, +4.48] |
| Act 2+ | low [0.2, 0.5] | non-attack (skill/power) vs skip | 2579 / 1515 | 2897 | 21.7 | 21.0 | +0.68 | [-1.97, +3.36] |
| Act 2+ | mid (0.5, 0.579] | attack vs non-attack (skill/power) | 1557 / 1771 | 2472 | 25.1 | 24.1 | +1.00 | [-1.92, +3.96] |
| Act 2+ | mid (0.5, 0.579] | attack vs skip | 1557 / 1113 | 2472 | 25.1 | 23.7 | +1.39 | [-1.93, +4.72] |
| Act 2+ | mid (0.5, 0.579] | non-attack (skill/power) vs skip | 1771 / 1113 | 2472 | 24.1 | 23.7 | +0.39 | [-2.78, +3.72] |
| Act 2+ | high (0.579, 0.867] | attack vs non-attack (skill/power) | 1859 / 1908 | 2326 | 26.1 | 27.6 | -1.53 | [-4.56, +1.33] |
| Act 2+ | high (0.579, 0.867] | attack vs skip | 1859 / 1308 | 2326 | 26.1 | 27.6 | -1.51 | [-4.77, +1.72] |
| Act 2+ | high (0.579, 0.867] | non-attack (skill/power) vs skip | 1908 / 1308 | 2326 | 27.6 | 27.6 | +0.02 | [-3.02, +3.16] |

## Table 3b: by deck size tertile, random pick of take a card (any) vs skip

| Act | Bin (range) | Comparison | n_A / n_B (decisions) | Runs | A beat-Act-boss % | B % | Diff A-B (pts) | 95% CI |
|---|---|---|---|---|---|---|---|---|
| Act 1 | small [8, 13] | take card vs skip | 8887 / 2945 | 8138 | 47.1 | 44.6 | +2.54 | [+0.45, +4.60] |
| Act 1 | mid (13, 16] | take card vs skip | 9410 / 3106 | 8684 | 48.2 | 47.1 | +1.12 | [-0.95, +3.18] |
| Act 1 | large (16, 28] | take card vs skip | 7158 / 2345 | 6230 | 55.9 | 56.6 | -0.72 | [-3.05, +1.54] |
| Act 2+ | small [10, 20] | take card vs skip | 4079 / 1341 | 3334 | 23.5 | 24.8 | -1.35 | [-3.97, +1.34] |
| Act 2+ | mid (20, 24] | take card vs skip | 4347 / 1520 | 3725 | 26.2 | 25.1 | +1.18 | [-1.36, +3.71] |
| Act 2+ | large (24, 70] | take card vs skip | 3379 / 1075 | 2284 | 23.0 | 21.3 | +1.69 | [-1.03, +4.51] |
