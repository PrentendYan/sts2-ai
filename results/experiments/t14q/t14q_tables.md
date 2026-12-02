# 表 1 主表 (A10, 六英雄, 战斗 VeryHigh / 30000 ms / DOP 2, 探索全 0; 异常局不进分母)

| 臂 | 局数 (正常) | 异常局 | 异常 % | 一幕 Boss % | 二幕 Boss % | 三幕首个 Boss % | 通关 % | 平均到达层数 | 每局 CPU 秒 | 每局墙钟秒 |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 600 | 0 | 0.0 | 92.3 | 70.0 | 31.7 | 10.0 | 43.5 | 385.2 | 226.5 |
| Ne | 600 | 0 | 0.0 | 91.8 | 70.5 | 30.8 | 9.3 | 43.5 | 385.5 | 226.6 |
| Nes | 600 | 0 | 0.0 | 92.5 | 73.0 | 31.5 | 9.5 | 44.1 | 385.9 | 226.7 |

## 表 2 McNemar (同机同种子成对, 两局都正常; 精确双侧; b = 比较臂过基准没过, c = 基准过比较臂没过)

| 对比 | 范围 | 指标 | 对数 | 比较臂 % | 基准臂 % | 差 (点) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Ne vs B | 两台 | WIN | 600 | 9.3 | 10.0 | -0.7 | 10 | 14 | 0.5413 |
| Ne vs B | 两台 | B2 | 600 | 70.5 | 70.0 | +0.5 | 22 | 19 | 0.7552 |
| Ne vs B | 两台 | B3a | 600 | 30.8 | 31.7 | -0.8 | 29 | 34 | 0.6147 |
| Ne vs B | 两台 | B1 | 600 | 91.8 | 92.3 | -0.5 | 4 | 7 | 0.5488 |
| Ne vs B | 训练机 A | WIN | 300 | 13.3 | 14.3 | -1.0 | 7 | 10 | 0.6291 |
| Ne vs B | 训练机 A | B2 | 300 | 74.0 | 74.7 | -0.7 | 7 | 9 | 0.8036 |
| Ne vs B | 训练机 A | B3a | 300 | 38.3 | 41.3 | -3.0 | 14 | 23 | 0.1877 |
| Ne vs B | 训练机 A | B1 | 300 | 90.7 | 90.7 | +0.0 | 2 | 2 | 1.0000 |
| Ne vs B | 训练机 B | WIN | 300 | 5.3 | 5.7 | -0.3 | 3 | 4 | 1.0000 |
| Ne vs B | 训练机 B | B2 | 300 | 67.0 | 65.3 | +1.7 | 15 | 10 | 0.4244 |
| Ne vs B | 训练机 B | B3a | 300 | 23.3 | 22.0 | +1.3 | 15 | 11 | 0.5572 |
| Ne vs B | 训练机 B | B1 | 300 | 93.0 | 94.0 | -1.0 | 2 | 5 | 0.4531 |
| Nes vs B | 两台 | WIN | 600 | 9.5 | 10.0 | -0.5 | 18 | 21 | 0.7493 |
| Nes vs B | 两台 | B2 | 600 | 73.0 | 70.0 | +3.0 | 48 | 30 | 0.0535 |
| Nes vs B | 两台 | B3a | 600 | 31.5 | 31.7 | -0.2 | 51 | 52 | 1.0000 |
| Nes vs B | 两台 | B1 | 600 | 92.5 | 92.3 | +0.2 | 11 | 10 | 1.0000 |
| Nes vs B | 训练机 A | WIN | 300 | 12.3 | 14.3 | -2.0 | 10 | 16 | 0.3269 |
| Nes vs B | 训练机 A | B2 | 300 | 75.0 | 74.7 | +0.3 | 20 | 19 | 1.0000 |
| Nes vs B | 训练机 A | B3a | 300 | 37.7 | 41.3 | -3.7 | 25 | 36 | 0.2000 |
| Nes vs B | 训练机 A | B1 | 300 | 92.0 | 90.7 | +1.3 | 8 | 4 | 0.3877 |
| Nes vs B | 训练机 B | WIN | 300 | 6.7 | 5.7 | +1.0 | 8 | 5 | 0.5811 |
| Nes vs B | 训练机 B | B2 | 300 | 71.0 | 65.3 | +5.7 | 28 | 11 | 0.0095 |
| Nes vs B | 训练机 B | B3a | 300 | 25.3 | 22.0 | +3.3 | 26 | 16 | 0.1641 |
| Nes vs B | 训练机 B | B1 | 300 | 93.0 | 94.0 | -1.0 | 3 | 6 | 0.5078 |
| Nes vs Ne | 两台 | WIN | 600 | 9.5 | 9.3 | +0.2 | 16 | 15 | 1.0000 |
| Nes vs Ne | 两台 | B2 | 600 | 73.0 | 70.5 | +2.5 | 38 | 23 | 0.0722 |
| Nes vs Ne | 两台 | B3a | 600 | 31.5 | 30.8 | +0.7 | 48 | 44 | 0.7547 |
| Nes vs Ne | 两台 | B1 | 600 | 92.5 | 91.8 | +0.7 | 9 | 5 | 0.4240 |
| Nes vs Ne | 训练机 A | WIN | 300 | 12.3 | 13.3 | -1.0 | 9 | 12 | 0.6636 |
| Nes vs Ne | 训练机 A | B2 | 300 | 75.0 | 74.0 | +1.0 | 17 | 14 | 0.7201 |
| Nes vs Ne | 训练机 A | B3a | 300 | 37.7 | 38.3 | -0.7 | 23 | 25 | 0.8854 |
| Nes vs Ne | 训练机 A | B1 | 300 | 92.0 | 90.7 | +1.3 | 7 | 3 | 0.3438 |
| Nes vs Ne | 训练机 B | WIN | 300 | 6.7 | 5.3 | +1.3 | 7 | 3 | 0.3438 |
| Nes vs Ne | 训练机 B | B2 | 300 | 71.0 | 67.0 | +4.0 | 21 | 9 | 0.0428 |
| Nes vs Ne | 训练机 B | B3a | 300 | 25.3 | 23.3 | +2.0 | 25 | 19 | 0.4514 |
| Nes vs Ne | 训练机 B | B1 | 300 | 93.0 | 93.0 | +0.0 | 2 | 2 | 1.0000 |

## 表 3 Boss 战 (进入局数 / 该战胜率; fights, 正常局)

| 臂 | 一幕 Boss 进入 | 胜率 | 二幕 Boss 进入 | 胜率 | 终局 Boss 1 进入 | 胜率 | 终局 Boss 2 进入 | 胜率 |
|---|---|---|---|---|---|---|---|---|
| B | 586 | 94.5 | 517 | 81.2 | 379 | 50.1 | 189 | 31.7 |
| Ne | 585 | 94.2 | 518 | 81.7 | 382 | 48.4 | 185 | 30.3 |
| Nes | 585 | 94.9 | 526 | 83.3 | 394 | 48.0 | 189 | 30.2 |
boss_idx seen: {(1, 1): 1756, (2, 1): 1561, (3, 1): 1155, (3, 2): 563}

## 表 4 分英雄 / 分机器 通关 % (二幕 Boss %; 正常局数)

| 分组 | B | Ne | Nes | Ne vs B b/c p | Nes vs B b/c p | Nes vs Ne b/c p |
|---|---|---|---|---|---|---|
| Ironclad | 22.0 (85.0; n=100) | 19.0 (86.0; n=100) | 22.0 (87.0; n=100) | 0/3 0.250 | 4/4 1.000 | 4/1 0.375 |
| Silent | 3.0 (48.0; n=100) | 2.0 (55.0; n=100) | 1.0 (57.0; n=100) | 0/1 1.000 | 0/2 0.500 | 0/1 1.000 |
| Defect | 9.0 (83.0; n=100) | 11.0 (83.0; n=100) | 14.0 (84.0; n=100) | 5/3 0.727 | 7/2 0.180 | 6/3 0.508 |
| Regent | 4.0 (73.0; n=100) | 8.0 (73.0; n=100) | 7.0 (74.0; n=100) | 4/0 0.125 | 4/1 0.375 | 2/3 1.000 |
| Necrobinder | 8.0 (59.0; n=100) | 5.0 (59.0; n=100) | 6.0 (62.0; n=100) | 0/3 0.250 | 3/5 0.727 | 3/2 1.000 |
| Fool | 14.0 (72.0; n=100) | 11.0 (67.0; n=100) | 7.0 (74.0; n=100) | 1/4 0.375 | 0/7 0.016 | 1/5 0.219 |
| 训练机 A | 14.3 (74.7; n=300) | 13.3 (74.0; n=300) | 12.3 (75.0; n=300) | 7/10 0.629 | 10/16 0.327 | 9/12 0.664 |
| 训练机 B | 5.7 (65.3; n=300) | 5.3 (67.0; n=300) | 6.7 (71.0; n=300) | 3/4 1.000 | 8/5 0.581 | 7/3 0.344 |

## 表 5 决策归属 (覆盖步 [draft_by scorer] / 退回步 / 策略网络步; 全部局, run 记录 draft.by_kind)

| 臂 | card_reward | shop | relic | remove | event | map | rest | 覆盖合计 | 退回合计 | 退回 / (混合步 + 退回) % | scorer_error | 退回原因 (前 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 1564 / 0 / 9431 | 1503 / 0 / 5677 | 178 / 0 / 1396 | 0 / 0 / 0 | 325 / 0 / 4713 | 1455 / 0 / 6113 | 0 / 0 / 6111 | 5025 | 0 | 0.0 | 0 | - |
| Ne | 1529 / 0 / 9422 | 1484 / 0 / 5696 | 175 / 0 / 1399 | 0 / 0 / 0 | 0 / 0 / 5084 | 1414 / 0 / 6191 | 0 / 0 / 6055 | 4602 | 0 | 0.0 | 0 | - |
| Nes | 1538 / 0 / 9546 | 0 / 0 / 7338 | 176 / 0 / 1417 | 0 / 0 / 0 | 0 / 0 / 5127 | 1441 / 0 / 6245 | 0 / 0 / 6148 | 3155 | 0 | 0.0 | 0 | - |

## 表 6 篝火行为 (篝火选项决策, 正常局决策文件)

| 臂 | 篝火决策 | 回血 | 锻造 | 其他 | 回血 % | 满血时的篝火决策 | 其中回血 | 其他选项明细 |
|---|---|---|---|---|---|---|---|---|
| B | 4813 | 3326 | 1298 | 189 | 69.1 | 917 | 309 | DIG 25; KINDLE 45; LIFT 1; RESTORE 118 |
| Ne | 4779 | 3310 | 1276 | 193 | 69.3 | 898 | 289 | DIG 26; KINDLE 46; LIFT 1; RESTORE 120 |
| Nes | 4860 | 3382 | 1288 | 190 | 69.6 | 899 | 286 | DIG 25; KINDLE 50; LIFT 5; RESTORE 110 |

## 表 7 选牌跳过率 / 终局牌组

| 臂 | 全程跳过率 (有跳过项的屏) | 终局牌组张数 (正常局均值) | 通关局牌组张数 | 分英雄跳过率 |
|---|---|---|---|---|
| B | 16.3% (1781/10942) | 30.9 (n=600) | 34.2 (n=60) | Iron 14.5; Sile 16.1; Defe 14.2; Rege 15.8; Necr 17.2; Fool 20.4 |
| Ne | 16.2% (1762/10898) | 30.9 (n=600) | 34.3 (n=56) | Iron 14.3; Sile 16.1; Defe 13.8; Rege 15.4; Necr 17.2; Fool 20.9 |
| Nes | 16.2% (1783/11028) | 31.2 (n=600) | 33.8 (n=57) | Iron 14.3; Sile 16.3; Defe 13.8; Rege 16.0; Necr 16.9; Fool 20.1 |

## 表 8 求解器统计 (每局均值, 正常局)

| 臂 | 搜索次数 | 每次搜索 ms | 触及时间上限占比 | 失败 | 退回策略 | solver_errors 局 |
|---|---|---|---|---|---|---|
| B | 19.3 | 11511 | 12.5 | 0 | 627 | 205 |
| Ne | 19.4 | 11503 | 12.3 | 0 | 621 | 207 |
| Nes | 19.6 | 11381 | 12.3 | 1 | 642 | 210 |

## 有效性

- B: 异常 0/600 = 0.0% (线 5%); 退回 0/32355 = 0.0% (线 1%)
- Ne: 异常 0/600 = 0.0% (线 5%); 退回 0/27310 = 0.0% (线 1%)
- Nes: 异常 0/600 = 0.0% (线 5%); 退回 0/20363 = 0.0% (线 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('B', 'ok'): 600, ('Ne', 'ok'): 600, ('Nes', 'ok'): 600}
end_kind: {('B', 'death_combat'): 539, ('B', 'victory'): 60, ('B', 'death_noncombat'): 1, ('Ne', 'death_combat'): 544, ('Ne', 'victory'): 56, ('Nes', 'death_combat'): 543, ('Nes', 'victory'): 57}
asc: {('B', 10): 600, ('Ne', 10): 600, ('Nes', 10): 600} combat: {('B', 'solver'): 600, ('Ne', 'solver'): 600, ('Nes', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a+wh_e23a698': 1800}
settings: {('B', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('B', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ne', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ne', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Nes', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Nes', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,relic,remove,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('B', '训练机 A', 'Ironclad'): 50, ('B', '训练机 A', 'Necrobinder'): 50, ('B', '训练机 A', 'Defect'): 50, ('B', '训练机 A', 'Silent'): 50, ('B', '训练机 A', 'Fool'): 50, ('B', '训练机 A', 'Regent'): 50, ('Ne', '训练机 A', 'Ironclad'): 50, ('Ne', '训练机 A', 'Necrobinder'): 50, ('Ne', '训练机 A', 'Defect'): 50, ('Ne', '训练机 A', 'Silent'): 50, ('Ne', '训练机 A', 'Fool'): 50, ('Ne', '训练机 A', 'Regent'): 50, ('Nes', '训练机 A', 'Ironclad'): 50, ('Nes', '训练机 A', 'Necrobinder'): 50, ('Nes', '训练机 A', 'Defect'): 50, ('Nes', '训练机 A', 'Silent'): 50, ('Nes', '训练机 A', 'Fool'): 50, ('Nes', '训练机 A', 'Regent'): 50, ('B', '训练机 B', 'Ironclad'): 50, ('B', '训练机 B', 'Necrobinder'): 50, ('B', '训练机 B', 'Defect'): 50, ('B', '训练机 B', 'Silent'): 50, ('B', '训练机 B', 'Fool'): 50, ('B', '训练机 B', 'Regent'): 50, ('Ne', '训练机 B', 'Ironclad'): 50, ('Ne', '训练机 B', 'Necrobinder'): 50, ('Ne', '训练机 B', 'Defect'): 50, ('Ne', '训练机 B', 'Silent'): 50, ('Ne', '训练机 B', 'Fool'): 50, ('Ne', '训练机 B', 'Regent'): 50, ('Nes', '训练机 B', 'Ironclad'): 50, ('Nes', '训练机 B', 'Necrobinder'): 50, ('Nes', '训练机 B', 'Defect'): 50, ('Nes', '训练机 B', 'Silent'): 50, ('Nes', '训练机 B', 'Fool'): 50, ('Nes', '训练机 B', 'Regent'): 50}
seed prefixes: {'t14q': 1800}
pair set equal: {'B': True, 'Ne': True, 'Nes': True}
abnormal: []

## 表 9 各类覆盖率 (覆盖步 / 该类混合决策总步; run 记录 by_kind hyb; 全部局) + 决策文件明细 (正常局)

| 臂 | 类别 | 覆盖 | 混合总步 | 覆盖率 % | 退回 | a_s != a_p 步 | 覆盖平均分差 | 覆盖中 a_s 概率 < 0.10 | < 0.05 | < 0.02 | < p_min (违规) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B | card_reward | 1564 | 10995 | 14.2 | 0 | 1564 | 0.0293 | 400 | 0 | 0 | 0 |
| B | shop | 1503 | 7180 | 20.9 | 0 | 965 | 0.0237 | 269 | 0 | 0 | 0 |
| B | relic | 178 | 1574 | 11.3 | 0 | 178 | 0.0466 | 48 | 0 | 0 | 0 |
| B | event | 325 | 5038 | 6.5 | 0 | 325 | 0.0152 | 97 | 0 | 0 | 0 |
| B | map | 1455 | 7568 | 19.2 | 0 | 1455 | 0.0207 | 172 | 0 | 0 | 0 |
| B | card_reward (决策文件) | 1564 | 10995 | 14.2 | - | - | - | - | - | - | - |
| B | shop (决策文件) | 965 | 4167 | 23.2 | - | - | - | - | - | - | - |
| B | relic (决策文件) | 178 | 1574 | 11.3 | - | - | - | - | - | - | - |
| B | remove (决策文件) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| B | event (决策文件) | 325 | 5036 | 6.5 | - | - | - | - | - | - | - |
| B | map (决策文件) | 1455 | 7568 | 19.2 | - | - | - | - | - | - | - |
| B | 合计 (决策文件) | 4487 | 29342 | 15.3 | - | - | - | - | - | - | - |
| Ne | card_reward | 1529 | 10951 | 14.0 | 0 | 1529 | 0.0296 | 395 | 0 | 0 | 0 |
| Ne | shop | 1484 | 7180 | 20.7 | 0 | 953 | 0.0227 | 268 | 0 | 0 | 0 |
| Ne | relic | 175 | 1574 | 11.1 | 0 | 175 | 0.0463 | 41 | 0 | 0 | 0 |
| Ne | map | 1414 | 7605 | 18.6 | 0 | 1414 | 0.0208 | 155 | 0 | 0 | 0 |
| Ne | card_reward (决策文件) | 1529 | 10951 | 14.0 | - | - | - | - | - | - | - |
| Ne | shop (决策文件) | 953 | 4186 | 22.8 | - | - | - | - | - | - | - |
| Ne | relic (决策文件) | 175 | 1574 | 11.1 | - | - | - | - | - | - | - |
| Ne | map (决策文件) | 1414 | 7605 | 18.6 | - | - | - | - | - | - | - |
| Ne | 合计 (决策文件) | 4071 | 24316 | 16.7 | - | - | - | - | - | - | - |
| Nes | card_reward | 1538 | 11084 | 13.9 | 0 | 1538 | 0.0288 | 399 | 0 | 0 | 0 |
| Nes | relic | 176 | 1593 | 11.0 | 0 | 176 | 0.0442 | 43 | 0 | 0 | 0 |
| Nes | map | 1441 | 7686 | 18.7 | 0 | 1441 | 0.0205 | 151 | 0 | 0 | 0 |
| Nes | card_reward (决策文件) | 1538 | 11084 | 13.9 | - | - | - | - | - | - | - |
| Nes | relic (决策文件) | 176 | 1593 | 11.0 | - | - | - | - | - | - | - |
| Nes | map (决策文件) | 1441 | 7686 | 18.7 | - | - | - | - | - | - | - |
| Nes | 合计 (决策文件) | 3155 | 20363 | 15.5 | - | - | - | - | - | - | - |

## 表 10 非战斗死亡 / Abyssal Baths (正常局)

| 臂 | 非战斗死亡局 | 进入 Baths 次数 | 进入局数 | 首屏选项 | Linger 次数 | Exit 次数 | 死在 Baths (非战斗死 + 最后决策是 Baths) | 进入后死亡 % | 非战斗死亡所在 (机器 种子 英雄 幕/层 最后决策) | Baths 各选项次数 (决策文件) |
|---|---|---|---|---|---|---|---|---|---|---|
| B | 1 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | 训练机 A t14q_0000187 Silent 3/16 rest | Abstain 45 |
| Ne | 0 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | - | Abstain 45 |
| Nes | 0 | 45 | 45 | Abstain 45 | 0 | 0 | 0 | 0.0 | - | Abstain 45 |

## 表 11 走图 / 普通战

| 臂 | 精英可选的走图决策 | 选精英 | 选精英 % | 每局普通战场数 (正常局) | 每局精英战 |
|---|---|---|---|---|---|
| B | 2158 | 580 | 26.9 | 10.99 | 4.35 |
| Ne | 2175 | 574 | 26.4 | 10.99 | 4.32 |
| Nes | 2199 | 579 | 26.3 | 11.09 | 4.37 |
hyb settings: {('B', (0.05, 0.0)): 600, ('Ne', (0.05, 0.0)): 600, ('Nes', (0.05, 0.0)): 600}

## 表 12 写死读法辅助 (两台合并, 成对 McNemar; 判据: 通关 >= B + 1.0 点, 或 二幕 Boss 成对显著好 (p < 0.05 且臂高) 且通关不低于 B; 显著差 = 通关或二幕 Boss 上 p < 0.05 且臂低)

| 比较 | 通关 % (臂 / 基准) | 差 (点) | 通关 b/c p | 二幕 Boss % (臂 / 基准) | 差 (点) | 二幕 b/c p | 非战斗死亡局 (臂 / 基准) |
|---|---|---|---|---|---|---|---|
| Ne vs B | 9.3 / 10.0 | -0.7 | 10/14 0.5413 | 70.5 / 70.0 | +0.5 | 22/19 0.7552 | 0 / 1 |
| Nes vs B | 9.5 / 10.0 | -0.5 | 18/21 0.7493 | 73.0 / 70.0 | +3.0 | 48/30 0.0535 | 0 / 1 |
| Nes vs Ne | 9.5 / 9.3 | +0.2 | 16/15 1.0000 | 73.0 / 70.5 | +2.5 | 38/23 0.0722 | 0 / 0 |
- Ne vs B: 通关差 -0.7 点 (线 +1.0); 二幕 Boss p 0.7552 (臂高); 通关不低于 B: False -> 不达标; 显著差: False
- Nes vs B: 通关差 -0.5 点 (线 +1.0); 二幕 Boss p 0.0535 (臂高); 通关不低于 B: False -> 不达标; 显著差: False
- Nes vs Ne (参考): 通关差 +0.2 点, 通关 p 1.0000, 二幕 Boss p 0.0722
- 读法辅助结论 (两臂都达标取通关高者): 无臂达标, 保持 B

## 表 13 打分器首选一致率 (同机同种子成对; 两局决策序列从开头起逐步比较, 只取类别 + 候选集哈希都相同的公共前缀, 遇第一个不同即停; 只统计两边都有 hybrid 记录的步)

| 对比 | 类别 | 可比步 | 首选相同 | 一致率 % |
|---|---|---|---|---|
| Ne vs B | card_reward | 7956 | 7941 | 99.8 |
| Ne vs B | shop | 2848 | 2846 | 99.9 |
| Ne vs B | relic | 1293 | 1293 | 100.0 |
| Ne vs B | map | 5501 | 5497 | 99.9 |
| Ne vs B | 合计 | 17598 | 17577 | 99.9 |
Ne vs B 公共前缀平均步数 42.5 (对数 600)
| Nes vs B | card_reward | 4650 | 4644 | 99.9 |
| Nes vs B | relic | 927 | 927 | 100.0 |
| Nes vs B | map | 3316 | 3316 | 100.0 |
| Nes vs B | 合计 | 8893 | 8887 | 99.9 |
Nes vs B 公共前缀平均步数 24.7 (对数 600)
| Nes vs Ne | card_reward | 5529 | 5523 | 99.9 |
| Nes vs Ne | relic | 1021 | 1021 | 100.0 |
| Nes vs Ne | map | 3941 | 3939 | 99.9 |
| Nes vs Ne | 合计 | 10491 | 10483 | 99.9 |
Nes vs Ne 公共前缀平均步数 29.4 (对数 600)

## 表 14 各臂按类别的混合步数和覆盖率 (run 记录 draft.by_kind, 全部局; 决策文件 draft_by 分布, 正常局; 预期: Ne 的 event 混合 0 步, Nes 的 event 和 shop 混合 0 步, 即全是策略网络)

| 臂 | 类别 | 混合步 (hyb) | 覆盖 (scorer) | 覆盖率 % | 退回 | 策略网络定 (policy + explore, 含混合未覆盖) | 决策文件步 | 决策文件 draft_by 分布 | 核对 |
|---|---|---|---|---|---|---|---|---|---|
| B | card_reward | 10995 | 1564 | 14.2 | 0 | 9431 | 10995 | policy 9431; scorer 1564 | OK (混合) |
| B | shop | 7180 | 1503 | 20.9 | 0 | 5677 | 4167 | policy 3202; scorer 965 | OK (混合) |
| B | relic | 1574 | 178 | 11.3 | 0 | 1396 | 1574 | policy 1396; scorer 178 | OK (混合) |
| B | remove | 0 | 0 | - | 0 | 0 | 2 | policy 2 | 无混合步 |
| B | event | 5038 | 325 | 6.5 | 0 | 4713 | 5036 | policy 4711; scorer 325 | OK (混合) |
| B | map | 7568 | 1455 | 19.2 | 0 | 6113 | 7568 | policy 6113; scorer 1455 | OK (混合) |
| B | rest | 0 | 0 | - | 0 | 6111 | 6111 | policy 6111 | - |
| Ne | card_reward | 10951 | 1529 | 14.0 | 0 | 9422 | 10951 | policy 9422; scorer 1529 | OK (混合) |
| Ne | shop | 7180 | 1484 | 20.7 | 0 | 5696 | 4186 | policy 3233; scorer 953 | OK (混合) |
| Ne | relic | 1574 | 175 | 11.1 | 0 | 1399 | 1574 | policy 1399; scorer 175 | OK (混合) |
| Ne | remove | 0 | 0 | - | 0 | 0 | 2 | policy 2 | 无混合步 |
| Ne | event | 0 | 0 | - | 0 | 5084 | 5082 | policy 5082 | OK (全策略网络) |
| Ne | map | 7605 | 1414 | 18.6 | 0 | 6191 | 7605 | policy 6191; scorer 1414 | OK (混合) |
| Ne | rest | 0 | 0 | - | 0 | 6055 | 6055 | policy 6055 | - |
| Nes | card_reward | 11084 | 1538 | 13.9 | 0 | 9546 | 11084 | policy 9546; scorer 1538 | OK (混合) |
| Nes | shop | 0 | 0 | - | 0 | 7338 | 4212 | policy 4212 | OK (全策略网络) |
| Nes | relic | 1593 | 176 | 11.0 | 0 | 1417 | 1593 | policy 1417; scorer 176 | OK (混合) |
| Nes | remove | 0 | 0 | - | 0 | 0 | 1 | policy 1 | 无混合步 |
| Nes | event | 0 | 0 | - | 0 | 5127 | 5126 | policy 5126 | OK (全策略网络) |
| Nes | map | 7686 | 1441 | 18.7 | 0 | 6245 | 7686 | policy 6245; scorer 1441 | OK (混合) |
| Nes | rest | 0 | 0 | - | 0 | 6148 | 6148 | policy 6148 | - |
run settings draft_kinds: {('B', 'card_reward,shop,relic,remove,event,map'): 600, ('Ne', 'card_reward,shop,relic,remove,map'): 600, ('Nes', 'card_reward,relic,remove,map'): 600}
run settings scorer_head: {('B', 'mean'): 600, ('Ne', 'mean'): 600, ('Nes', 'mean'): 600}
