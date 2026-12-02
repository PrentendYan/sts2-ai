# 表 1 主表 (A10, 六英雄, 战斗 VeryHigh / 30000 ms / DOP 2, 探索全 0; 异常局不进分母)

| 臂 | 局数 (正常) | 异常局 | 异常 % | 一幕 Boss % | 二幕 Boss % | 三幕首个 Boss % | 通关 % | 平均到达层数 | 每局 CPU 秒 | 每局墙钟秒 |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 600 | 0 | 0.0 | 86.8 | 60.5 | 23.3 | 6.7 | 40.7 | 321.6 | 186.7 |
| Q2 | 600 | 0 | 0.0 | 80.3 | 45.7 | 12.0 | 3.0 | 36.2 | 231.6 | 134.3 |
| Q2r | 600 | 0 | 0.0 | 84.2 | 55.5 | 17.8 | 4.2 | 38.6 | 251.3 | 145.7 |

## 表 2 McNemar (同机同种子成对, 两局都正常; 精确双侧; b = 比较臂过基准没过, c = 基准过比较臂没过)

| 对比 | 范围 | 指标 | 对数 | 比较臂 % | P % | 差 (点) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Q2 vs P | 两台 | WIN | 600 | 3.0 | 6.7 | -3.7 | 14 | 36 | 0.0026 |
| Q2 vs P | 两台 | B2 | 600 | 45.7 | 60.5 | -14.8 | 84 | 173 | 0.0000 |
| Q2 vs P | 两台 | B3a | 600 | 12.0 | 23.3 | -11.3 | 41 | 109 | 0.0000 |
| Q2 vs P | 两台 | B1 | 600 | 80.3 | 86.8 | -6.5 | 60 | 99 | 0.0025 |
| Q2 vs P | 训练机 A | WIN | 300 | 3.0 | 7.3 | -4.3 | 8 | 21 | 0.0241 |
| Q2 vs P | 训练机 A | B2 | 300 | 47.0 | 66.0 | -19.0 | 42 | 99 | 0.0000 |
| Q2 vs P | 训练机 A | B3a | 300 | 13.0 | 26.3 | -13.3 | 21 | 61 | 0.0000 |
| Q2 vs P | 训练机 A | B1 | 300 | 82.3 | 87.3 | -5.0 | 33 | 48 | 0.1193 |
| Q2 vs P | 训练机 B | WIN | 300 | 3.0 | 6.0 | -3.0 | 6 | 15 | 0.0784 |
| Q2 vs P | 训练机 B | B2 | 300 | 44.3 | 55.0 | -10.7 | 42 | 74 | 0.0038 |
| Q2 vs P | 训练机 B | B3a | 300 | 11.0 | 20.3 | -9.3 | 20 | 48 | 0.0009 |
| Q2 vs P | 训练机 B | B1 | 300 | 78.3 | 86.3 | -8.0 | 27 | 51 | 0.0088 |
| Q2r vs P | 两台 | WIN | 600 | 4.2 | 6.7 | -2.5 | 17 | 32 | 0.0444 |
| Q2r vs P | 两台 | B2 | 600 | 55.5 | 60.5 | -5.0 | 99 | 129 | 0.0545 |
| Q2r vs P | 两台 | B3a | 600 | 17.8 | 23.3 | -5.5 | 62 | 95 | 0.0104 |
| Q2r vs P | 两台 | B1 | 600 | 84.2 | 86.8 | -2.7 | 62 | 78 | 0.2047 |
| Q2r vs P | 训练机 A | WIN | 300 | 4.3 | 7.3 | -3.0 | 8 | 17 | 0.1078 |
| Q2r vs P | 训练机 A | B2 | 300 | 59.0 | 66.0 | -7.0 | 52 | 73 | 0.0732 |
| Q2r vs P | 训练机 A | B3a | 300 | 18.7 | 26.3 | -7.7 | 30 | 53 | 0.0152 |
| Q2r vs P | 训练机 A | B1 | 300 | 87.3 | 87.3 | +0.0 | 34 | 34 | 1.0000 |
| Q2r vs P | 训练机 B | WIN | 300 | 4.0 | 6.0 | -2.0 | 9 | 15 | 0.3075 |
| Q2r vs P | 训练机 B | B2 | 300 | 52.0 | 55.0 | -3.0 | 47 | 56 | 0.4307 |
| Q2r vs P | 训练机 B | B3a | 300 | 17.0 | 20.3 | -3.3 | 32 | 42 | 0.2954 |
| Q2r vs P | 训练机 B | B1 | 300 | 81.0 | 86.3 | -5.3 | 28 | 44 | 0.0764 |
| Q2r vs Q2 (只报) | 两台 | WIN | 600 | 4.2 | 3.0 (Q2) | +1.2 | 16 | 9 | 0.2295 |

## 表 3 Boss 战 (进入局数 / 该战胜率; fights, 正常局)

| 臂 | 一幕 Boss 进入 | 胜率 | 二幕 Boss 进入 | 胜率 | 终局 Boss 1 进入 | 胜率 | 终局 Boss 2 进入 | 胜率 |
|---|---|---|---|---|---|---|---|---|
| P | 570 | 91.4 | 472 | 76.9 | 327 | 42.8 | 140 | 28.6 |
| Q2 | 541 | 89.1 | 418 | 65.6 | 199 | 36.2 | 72 | 25.0 |
| Q2r | 545 | 92.7 | 439 | 75.9 | 272 | 39.3 | 107 | 23.4 |
boss_idx seen: {(1, 1): 1656, (2, 1): 1329, (3, 1): 798, (3, 2): 319}

## 表 4 分英雄 / 分机器 通关 % (二幕 Boss %; 正常局数)

| 分组 | P | Q2 | Q2r | Q2 vs P b/c p | Q2r vs P b/c p |
|---|---|---|---|---|---|
| Ironclad | 15.0 (81.0; n=100) | 2.0 (49.0; n=100) | 5.0 (58.0; n=100) | 1/14 0.001 | 3/13 0.021 |
| Silent | 0.0 (33.0; n=100) | 0.0 (38.0; n=100) | 0.0 (41.0; n=100) | 0/0 1.000 | 0/0 1.000 |
| Defect | 12.0 (75.0; n=100) | 7.0 (62.0; n=100) | 9.0 (70.0; n=100) | 4/9 0.267 | 5/8 0.581 |
| Regent | 5.0 (64.0; n=100) | 3.0 (43.0; n=100) | 5.0 (53.0; n=100) | 3/5 0.727 | 3/3 1.000 |
| Necrobinder | 2.0 (50.0; n=100) | 1.0 (35.0; n=100) | 1.0 (45.0; n=100) | 1/2 1.000 | 1/2 1.000 |
| Fool | 6.0 (60.0; n=100) | 5.0 (47.0; n=100) | 5.0 (66.0; n=100) | 5/6 1.000 | 5/6 1.000 |
| 训练机 A | 7.3 (66.0; n=300) | 3.0 (47.0; n=300) | 4.3 (59.0; n=300) | 8/21 0.024 | 8/17 0.108 |
| 训练机 B | 6.0 (55.0; n=300) | 3.0 (44.3; n=300) | 4.0 (52.0; n=300) | 6/15 0.078 | 9/15 0.307 |

## 表 5 决策归属 (打分器步 / 退回步 / 策略网络步; 全部局, run 记录 draft.by_kind)

| 臂 | card_reward | shop | relic | remove | event | map | rest | 打分器合计 | 退回合计 | 退回占打分器类别步 % | scorer_error | 退回原因 (前 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 0 / 0 / 11078 | 0 / 0 / 5961 | 0 / 0 / 1484 | 0 / 0 / 0 | 0 / 0 / 4364 | 0 / 0 / 6837 | 0 / 0 / 5162 | 0 | 0 | - | 0 | - |
| Q2 | 8916 / 0 / 0 | 3265 / 13 / 0 | 1356 / 0 / 0 | 107 / 0 / 0 | 4474 / 0 / 0 | 6640 / 0 / 0 | 4647 / 0 / 0 | 29405 | 13 | 0.0 | 0 | shop_cap: 13 |
| Q2r | 9507 / 0 / 0 | 3671 / 16 / 0 | 1438 / 0 / 0 | 124 / 0 / 0 | 4705 / 0 / 0 | 7017 / 0 / 0 | 0 / 0 / 5905 | 26462 | 16 | 0.1 | 0 | shop_cap: 16 |

## 表 6 篝火行为 (篝火选项决策, 正常局决策文件)

| 臂 | 篝火决策 | 回血 | 锻造 | 其他 | 回血 % | 满血时的篝火决策 | 其中回血 | 其他选项明细 |
|---|---|---|---|---|---|---|---|---|
| P | 4061 | 2847 | 1101 | 113 | 70.1 | 625 | 187 | DIG 32; KINDLE 29; RESTORE 52 |
| Q2 | 4367 | 4004 | 280 | 83 | 91.7 | 741 | 689 | DIG 39; KINDLE 14; LIFT 30 |
| Q2r | 4650 | 3354 | 1255 | 41 | 72.1 | 707 | 247 | DIG 30; KINDLE 10; RESTORE 1 |

## 表 7 选牌跳过率 / 终局牌组

| 臂 | 全程跳过率 (有跳过项的屏) | 终局牌组张数 (正常局均值) | 通关局牌组张数 | 分英雄跳过率 |
|---|---|---|---|---|
| P | 15.2% (1683/11053) | 30.5 (n=600) | 34.8 (n=40) | Iron 12.9; Sile 17.5; Defe 12.0; Rege 15.7; Necr 15.0; Fool 19.4 |
| Q2 | 23.3% (2070/8866) | 27.7 (n=600) | 32.8 (n=18) | Iron 25.3; Sile 12.3; Defe 36.5; Rege 23.9; Necr 17.0; Fool 23.8 |
| Q2r | 25.2% (2387/9455) | 28.9 (n=600) | 33.7 (n=25) | Iron 27.7; Sile 13.7; Defe 37.5; Rege 26.3; Necr 19.3; Fool 25.4 |

## 表 8 求解器统计 (每局均值, 正常局)

| 臂 | 搜索次数 | 每次搜索 ms | 触及时间上限占比 | 失败 | 退回策略 | solver_errors 局 |
|---|---|---|---|---|---|---|
| P | 19.7 | 9326 | 8.7 | 0 | 525 | 188 |
| Q2 | 16.0 | 8238 | 6.4 | 1 | 599 | 176 |
| Q2r | 17.0 | 8415 | 6.5 | 0 | 563 | 187 |

## 有效性

- P: 异常 0/600 = 0.0% (线 5%); 退回 0/0 = -% (线 1%)
- Q2: 异常 0/600 = 0.0% (线 5%); 退回 13/29418 = 0.0% (线 1%)
- Q2r: 异常 0/600 = 0.0% (线 5%); 退回 16/26478 = 0.1% (线 1%)

decision-level fallback / explore / abnormal-file counts: {('Q2', '训练机 A', 'fb|shop|shop_cap'): 2, ('Q2r', '训练机 A', 'fb|shop|shop_cap'): 4, ('Q2', '训练机 B', 'fb|shop|shop_cap'): 2, ('Q2r', '训练机 B', 'fb|shop|shop_cap'): 2}
status: {('P', 'ok'): 600, ('Q2', 'ok'): 600, ('Q2r', 'ok'): 600}
end_kind: {('P', 'death_combat'): 559, ('P', 'victory'): 40, ('P', 'death_noncombat'): 1, ('Q2', 'death_combat'): 543, ('Q2', 'death_noncombat'): 39, ('Q2', 'victory'): 18, ('Q2r', 'death_combat'): 538, ('Q2r', 'death_noncombat'): 37, ('Q2r', 'victory'): 25}
asc: {('P', 10): 600, ('Q2', 10): 600, ('Q2r', 10): 600} combat: {('P', 'solver'): 600, ('Q2', 'solver'): 600, ('Q2r', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c': 1800}
settings: {('P', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "policy", "draft_kinds": "", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('P', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "policy", "draft_kinds": "", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Q2', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "scorer_sim", "draft_kinds": "card_reward,shop,relic,remove,event,map,rest", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Q2', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "scorer_sim", "draft_kinds": "card_reward,shop,relic,remove,event,map,rest", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Q2r', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "scorer_sim", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Q2r', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "scorer_sim", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('P', '训练机 A', 'Ironclad'): 50, ('P', '训练机 A', 'Necrobinder'): 50, ('P', '训练机 A', 'Defect'): 50, ('P', '训练机 A', 'Silent'): 50, ('P', '训练机 A', 'Fool'): 50, ('P', '训练机 A', 'Regent'): 50, ('Q2', '训练机 A', 'Ironclad'): 50, ('Q2', '训练机 A', 'Necrobinder'): 50, ('Q2', '训练机 A', 'Defect'): 50, ('Q2', '训练机 A', 'Silent'): 50, ('Q2', '训练机 A', 'Fool'): 50, ('Q2', '训练机 A', 'Regent'): 50, ('Q2r', '训练机 A', 'Ironclad'): 50, ('Q2r', '训练机 A', 'Necrobinder'): 50, ('Q2r', '训练机 A', 'Defect'): 50, ('Q2r', '训练机 A', 'Silent'): 50, ('Q2r', '训练机 A', 'Fool'): 50, ('Q2r', '训练机 A', 'Regent'): 50, ('P', '训练机 B', 'Ironclad'): 50, ('P', '训练机 B', 'Necrobinder'): 50, ('P', '训练机 B', 'Defect'): 50, ('P', '训练机 B', 'Silent'): 50, ('P', '训练机 B', 'Fool'): 50, ('P', '训练机 B', 'Regent'): 50, ('Q2', '训练机 B', 'Ironclad'): 50, ('Q2', '训练机 B', 'Necrobinder'): 50, ('Q2', '训练机 B', 'Defect'): 50, ('Q2', '训练机 B', 'Silent'): 50, ('Q2', '训练机 B', 'Fool'): 50, ('Q2', '训练机 B', 'Regent'): 50, ('Q2r', '训练机 B', 'Ironclad'): 50, ('Q2r', '训练机 B', 'Necrobinder'): 50, ('Q2r', '训练机 B', 'Defect'): 50, ('Q2r', '训练机 B', 'Silent'): 50, ('Q2r', '训练机 B', 'Fool'): 50, ('Q2r', '训练机 B', 'Regent'): 50}
seed prefixes: {'t7q': 1800}
pair set equal: {'P': True, 'Q2': True, 'Q2r': True}
abnormal: []
