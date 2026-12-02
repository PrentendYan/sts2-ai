===V111ALL
## v0.113 runs (splits 0,1,2), model ../models/v0d_v111/best.pt

| subset | runs | won runs | rows | win% | mean pred% | AUC |
|---|---|---|---|---|---|---|
| all v0.113 | 3151 | 934 | 104991 | 42.8 | 78.8 | 0.677 |
| FOOL | 2837 | 876 | 95982 | 44.0 | 82.6 | 0.665 |
| other 5 heroes | 314 | 58 | 9009 | 30.7 | 37.8 | 0.811 |
| other 5 heroes A8-A10 | 188 | 26 | 5072 | 23.8 | 30.9 | 0.766 |
| FOOL A8-A10 | 103 | 22 | 2971 | 35.9 | 62.6 | 0.683 |

agreement with v0.113 winners (any ascension; pick-rate baseline from train A10 winners of version groups 2):

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 21382 | 26.2 | 24.5 | 69.3 | 24.9 |
| IRONCLAD | card_reward | 435 | 40.2 | 46.4 | 41.6 | 25.0 |
| SILENT | card_reward | 180 | 42.2 | 42.2 | 43.3 | 24.8 |
| DEFECT | card_reward | 175 | 34.3 | 35.4 | 41.1 | 25.0 |
| REGENT | card_reward | 233 | 40.3 | 57.5 | 49.8 | 24.6 |
| NECROBINDER | card_reward | 258 | 45.3 | 47.7 | 47.7 | 24.7 |
| FOOL | card_reward | 20101 | 25.3 | 23.1 | 70.9 | 24.9 |
| all | shop | 3554 | 15.8 | 19.1 | 4.3 | 14.6 |
| IRONCLAD | shop | 72 | 23.6 | 20.8 | 34.7 | 14.1 |
| SILENT | shop | 32 | 15.6 | 28.1 | 46.9 | 15.0 |
| DEFECT | shop | 33 | 21.2 | 21.2 | 30.3 | 12.3 |
| REGENT | shop | 48 | 14.6 | 25.0 | 31.2 | 13.4 |
| NECROBINDER | shop | 52 | 19.2 | 51.9 | 46.2 | 17.5 |
| FOOL | shop | 3317 | 15.6 | 18.4 | 2.0 | 14.6 |
| all | relic | 2802 | 35.9 | 50.6 | 31.3 | 33.3 |
| IRONCLAD | relic | 56 | 46.4 | 60.7 | 57.1 | 33.3 |
| SILENT | relic | 24 | 29.2 | 50.0 | 37.5 | 33.3 |
| DEFECT | relic | 24 | 58.3 | 45.8 | 58.3 | 33.3 |
| REGENT | relic | 33 | 39.4 | 54.5 | 54.5 | 33.3 |
| NECROBINDER | relic | 36 | 36.1 | 41.7 | 44.4 | 33.3 |
| FOOL | relic | 2629 | 35.5 | 50.5 | 30.0 | 33.3 |
| all | remove | 2538 | 15.3 | 23.0 | 13.2 | 7.3 |
| IRONCLAD | remove | 47 | 44.7 | 59.6 | 53.2 | 7.7 |
| SILENT | remove | 30 | 30.0 | 63.3 | 66.7 | 7.1 |
| DEFECT | remove | 20 | 50.0 | 80.0 | 70.0 | 7.3 |
| REGENT | remove | 34 | 41.2 | 70.6 | 76.5 | 7.1 |
| NECROBINDER | remove | 30 | 20.0 | 80.0 | 80.0 | 6.9 |
| FOOL | remove | 2377 | 13.8 | 19.9 | 9.5 | 7.4 |

same, A8-A10 winners only:

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 1048 | 37.1 | 37.8 | 58.5 | 24.9 |
| IRONCLAD | card_reward | 154 | 48.7 | 51.9 | 46.8 | 25.0 |
| SILENT | card_reward | 73 | 42.5 | 46.6 | 43.8 | 25.0 |
| DEFECT | card_reward | 111 | 43.2 | 40.5 | 45.9 | 24.9 |
| REGENT | card_reward | 107 | 52.3 | 61.7 | 57.9 | 24.8 |
| NECROBINDER | card_reward | 122 | 40.2 | 45.9 | 45.9 | 24.7 |
| FOOL | card_reward | 481 | 27.0 | 23.9 | 70.7 | 24.9 |
| all | shop | 193 | 18.1 | 32.1 | 26.9 | 16.9 |
| IRONCLAD | shop | 27 | 18.5 | 22.2 | 40.7 | 11.7 |
| SILENT | shop | 11 | 18.2 | 36.4 | 72.7 | 16.9 |
| DEFECT | shop | 18 | 27.8 | 33.3 | 38.9 | 15.1 |
| REGENT | shop | 24 | 16.7 | 45.8 | 29.2 | 10.4 |
| NECROBINDER | shop | 27 | 25.9 | 59.3 | 51.9 | 21.1 |
| FOOL | shop | 86 | 14.0 | 22.1 | 5.8 | 19.4 |
| all | relic | 144 | 40.3 | 47.2 | 41.0 | 33.3 |
| IRONCLAD | relic | 21 | 38.1 | 61.9 | 66.7 | 33.3 |
| SILENT | relic | 9 | 11.1 | 44.4 | 44.4 | 33.3 |
| DEFECT | relic | 15 | 46.7 | 46.7 | 53.3 | 33.3 |
| REGENT | relic | 15 | 46.7 | 53.3 | 66.7 | 33.3 |
| NECROBINDER | relic | 18 | 44.4 | 33.3 | 38.9 | 33.3 |
| FOOL | relic | 66 | 40.9 | 45.5 | 24.2 | 33.3 |
| all | remove | 109 | 22.9 | 38.5 | 31.2 | 6.8 |
| IRONCLAD | remove | 10 | 60.0 | 80.0 | 70.0 | 8.8 |
| SILENT | remove | 7 | 14.3 | 28.6 | 57.1 | 5.3 |
| DEFECT | remove | 7 | 57.1 | 85.7 | 71.4 | 5.3 |
| REGENT | remove | 13 | 38.5 | 69.2 | 76.9 | 6.3 |
| NECROBINDER | remove | 11 | 9.1 | 72.7 | 72.7 | 7.3 |
| FOOL | remove | 61 | 13.1 | 14.8 | 0.0 | 6.8 |
===V113TEST_FULLMODEL
## v0.113 runs (splits 2), model ../models/v0d/best.pt

| subset | runs | won runs | rows | win% | mean pred% | AUC |
|---|---|---|---|---|---|---|
| all v0.113 | 322 | 96 | 10797 | 42.3 | 44.9 | 0.758 |
| FOOL | 290 | 92 | 9956 | 43.9 | 45.8 | 0.750 |
| other 5 heroes | 32 | 4 | 841 | 23.3 | 34.9 | 0.826 |
| other 5 heroes A8-A10 | 23 | 2 | 594 | 15.5 | 30.0 | 0.726 |
| FOOL A8-A10 | 9 | 2 | 262 | 36.3 | 38.1 | 0.540 |

agreement with v0.113 winners (any ascension; pick-rate baseline from train A10 winners of version groups all):

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 2159 | 38.3 | 39.8 | 35.6 | 24.9 |
| IRONCLAD | card_reward | 19 | 26.3 | 52.6 | 31.6 | 25.0 |
| SILENT | card_reward | 22 | 45.5 | 36.4 | 50.0 | 24.3 |
| DEFECT | card_reward | 27 | 33.3 | 25.9 | 37.0 | 25.0 |
| REGENT | card_reward | 22 | 40.9 | 54.5 | 63.6 | 25.0 |
| FOOL | card_reward | 2069 | 38.3 | 39.8 | 35.1 | 24.9 |
| all | shop | 365 | 22.5 | 23.8 | 20.8 | 13.6 |
| IRONCLAD | shop | 4 | 25.0 | 25.0 | 25.0 | 14.1 |
| SILENT | shop | 4 | 25.0 | 25.0 | 25.0 | 14.3 |
| DEFECT | shop | 5 | 0.0 | 0.0 | 20.0 | 11.4 |
| REGENT | shop | 5 | 0.0 | 20.0 | 20.0 | 8.4 |
| FOOL | shop | 347 | 23.1 | 24.2 | 20.7 | 13.7 |
| all | relic | 288 | 39.2 | 49.3 | 37.2 | 33.3 |
| IRONCLAD | relic | 3 | 33.3 | 66.7 | 66.7 | 33.3 |
| SILENT | relic | 3 | 66.7 | 33.3 | 33.3 | 33.3 |
| DEFECT | relic | 3 | 66.7 | 0.0 | 66.7 | 33.3 |
| REGENT | relic | 3 | 66.7 | 66.7 | 33.3 | 33.3 |
| FOOL | relic | 276 | 38.4 | 49.6 | 36.6 | 33.3 |
| all | remove | 243 | 22.6 | 48.1 | 56.4 | 7.0 |
| SILENT | remove | 3 | 66.7 | 100.0 | 100.0 | 9.0 |
| DEFECT | remove | 3 | 33.3 | 66.7 | 66.7 | 5.1 |
| REGENT | remove | 5 | 40.0 | 40.0 | 40.0 | 6.7 |
| FOOL | remove | 232 | 21.6 | 47.4 | 56.0 | 7.1 |

same, A8-A10 winners only:

| char | kind | decisions | win head | imitation head | global pick rate | random |
|---|---|---|---|---|---|---|
| all | card_reward | 88 | 44.3 | 51.1 | 46.6 | 24.9 |
| IRONCLAD | card_reward | 19 | 26.3 | 52.6 | 31.6 | 25.0 |
| REGENT | card_reward | 22 | 40.9 | 54.5 | 63.6 | 25.0 |
| FOOL | card_reward | 47 | 53.2 | 48.9 | 44.7 | 24.9 |
| all | shop | 17 | 11.8 | 17.6 | 17.6 | 12.5 |
| IRONCLAD | shop | 4 | 25.0 | 25.0 | 25.0 | 14.1 |
| REGENT | shop | 5 | 0.0 | 20.0 | 20.0 | 8.4 |
| FOOL | shop | 8 | 12.5 | 12.5 | 12.5 | 14.3 |
| all | relic | 12 | 41.7 | 58.3 | 58.3 | 33.3 |
| IRONCLAD | relic | 3 | 33.3 | 66.7 | 66.7 | 33.3 |
| REGENT | relic | 3 | 66.7 | 66.7 | 33.3 | 33.3 |
| FOOL | relic | 6 | 33.3 | 50.0 | 66.7 | 33.3 |
| all | remove | 9 | 22.2 | 33.3 | 66.7 | 6.4 |
| REGENT | remove | 5 | 40.0 | 40.0 | 40.0 | 6.7 |
| FOOL | remove | 4 | 0.0 | 25.0 | 100.0 | 6.0 |
===CONVERT
{
"records": 5208,
"rows|relic": 372,
"rows|card_reward": 2719,
"rows|event": 898,
"skip|event_card_select": 164,
"rows|shop": 1011,
"skip|chosen remove_card service": 19,
"rows|remove": 22,
"skip|bundle": 3
}
{"rows": 5022, "runs": 180, "vocab": 1831, "cands": 23468}
===SIMTRAIN
{"ep": 1, "step": 20, "val_lw": 0.21132224798202515, "val_li": 0.0, "min": 0.0}
{"ep": 1, "step": 25, "val_lw": 0.20443019270896912, "val_li": 0.0, "min": 0.0}
{"ep": 1, "step": 30, "val_lw": 0.2004764825105667, "val_li": 0.0, "min": 0.0}
{"ep": 2, "step": 35, "val_lw": 0.19895018637180328, "val_li": 0.0, "min": 0.0}
{"ep": 2, "step": 40, "val_lw": 0.19867698848247528, "val_li": 0.0, "min": 0.0}
{"ep": 2, "step": 45, "val_lw": 0.1986740231513977, "val_li": 0.0, "min": 0.1}
best.pt
train_log.jsonl
===INFER200
| kind | source | candidates | scored | % |
|---|---|---|---|---|
| card_reward | event | 23 | 23 | 100.0 |
| card_reward | reward | 424 | 424 | 100.0 |
| event | event | 62 | 47 | 75.8 |
| event | event_card_select | 78 | 2 | 2.6 |
| relic | ancient | 27 | 27 | 100.0 |
| shop | shop | 391 | 391 | 100.0 |
| all | | 1005 | 914 | 90.9 |

not scored (kind, reason, example): 
- event | card_select at an event (purpose not visible) | card_select at an event (purpose not vis: 76
- event | option unseen in training | COLOSSAL_FLOWER.pages.REACH_DEEPER_2.opt: 4
- event | option unseen in training | ENDLESS_CONVEYOR.pages.GRAB_SOMETHING_OF: 2
- event | option unseen in training | TINKER_TIME.pages.CHOOSE_CARD_TYPE.optio: 2
- event | option unseen in training | SHRINE_OF_THE_WARLORD.pages.INITIAL.opti: 2
- event | option unseen in training | ABYSSAL_BATHS.pages.ALL.options.LINGER: 1
- event | option unseen in training | ABYSSAL_BATHS.pages.ALL.options.EXIT_BAT: 1
- event | option unseen in training | WUPPY_IN_TROUBLE.pages.INITIAL.options.I: 1
- event | option unseen in training | SLIPPERY_BRIDGE.pages.HOLD_ON_0.options.: 1
- event | option unseen in training | COLORFUL_PHILOSOPHERS.pages.INITIAL.opti: 1

candidate flags: {'unaffordable': 0, 'unreliable_version': 2, 'price_estimated': 0}

state tokens unknown (counted per record x token): {}
===INFERALL
| kind | source | candidates | scored | % |
|---|---|---|---|---|
| card_reward | bundle | 6 | 6 | 100.0 |
| card_reward | event | 614 | 614 | 100.0 |
| card_reward | reward | 10256 | 10256 | 100.0 |
| event | event | 1938 | 1708 | 88.1 |
| event | event_card_select | 1809 | 13 | 0.7 |
| relic | ancient | 1116 | 1116 | 100.0 |
| remove | event_deck_shrink | 56 | 56 | 100.0 |
| remove | shop | 372 | 372 | 100.0 |
| shop | shop | 10099 | 10099 | 100.0 |
| all | | 26266 | 24240 | 92.3 |

not scored (kind, reason, example): 
- event | card_select at an event (purpose not visible) | card_select at an event (purpose not vis: 1796
- event | option unseen in training | ENDLESS_CONVEYOR.pages.GRAB_SOMETHING_OF: 33
candidate flags: {'unaffordable': 0, 'unreliable_version': 130, 'price_estimated': 0}
{"ep": 1, "step": 4000, "val_lw": 0.5072104632854462, "val_li": 1.0326012937646163, "min": 2.7}
{"ep": 1, "step": 2750, "val_lw": 0.5136096414766813, "val_li": 1.0427494425522654, "min": 2.0}
