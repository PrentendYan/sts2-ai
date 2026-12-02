# 表 1 主表 (A10, 六英雄, 战斗 VeryHigh / 30000 ms / DOP 2, 探索全 0; 异常局不进分母)

| 臂 | 局数 (正常) | 异常局 | 异常 % | 一幕 Boss % | 二幕 Boss % | 三幕首个 Boss % | 通关 % | 平均到达层数 | 每局 CPU 秒 | 每局墙钟秒 |
|---|---|---|---|---|---|---|---|---|---|---|
| P | 600 | 0 | 0.0 | 85.8 | 60.0 | 24.5 | 5.8 | 40.2 | 359.0 | 214.2 |
| Ha | 600 | 0 | 0.0 | 90.5 | 69.3 | 29.7 | 8.0 | 42.9 | 350.6 | 209.4 |
| Hc | 600 | 0 | 0.0 | 87.7 | 61.0 | 27.0 | 6.5 | 40.8 | 360.3 | 215.1 |

## 表 2 McNemar (同机同种子成对, 两局都正常; 精确双侧; b = 比较臂过基准没过, c = 基准过比较臂没过)

| 对比 | 范围 | 指标 | 对数 | 比较臂 % | P % | 差 (点) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|
| Ha vs P | 两台 | WIN | 600 | 8.0 | 5.8 | +2.2 | 32 | 19 | 0.0919 |
| Ha vs P | 两台 | B2 | 600 | 69.3 | 60.0 | +9.3 | 116 | 60 | 0.0000 |
| Ha vs P | 两台 | B3a | 600 | 29.7 | 24.5 | +5.2 | 101 | 70 | 0.0215 |
| Ha vs P | 两台 | B1 | 600 | 90.5 | 85.8 | +4.7 | 54 | 26 | 0.0023 |
| Ha vs P | 训练机 A | WIN | 300 | 12.3 | 7.7 | +4.7 | 23 | 9 | 0.0201 |
| Ha vs P | 训练机 A | B2 | 300 | 72.3 | 62.0 | +10.3 | 58 | 27 | 0.0010 |
| Ha vs P | 训练机 A | B3a | 300 | 33.0 | 26.7 | +6.3 | 55 | 36 | 0.0586 |
| Ha vs P | 训练机 A | B1 | 300 | 91.0 | 87.0 | +4.0 | 26 | 14 | 0.0807 |
| Ha vs P | 训练机 B | WIN | 300 | 3.7 | 4.0 | -0.3 | 9 | 10 | 1.0000 |
| Ha vs P | 训练机 B | B2 | 300 | 66.3 | 58.0 | +8.3 | 58 | 33 | 0.0115 |
| Ha vs P | 训练机 B | B3a | 300 | 26.3 | 22.3 | +4.0 | 46 | 34 | 0.2185 |
| Ha vs P | 训练机 B | B1 | 300 | 90.0 | 84.7 | +5.3 | 28 | 12 | 0.0166 |
| Hc vs P | 两台 | WIN | 600 | 6.5 | 5.8 | +0.7 | 11 | 7 | 0.4807 |
| Hc vs P | 两台 | B2 | 600 | 61.0 | 60.0 | +1.0 | 42 | 36 | 0.5716 |
| Hc vs P | 两台 | B3a | 600 | 27.0 | 24.5 | +2.5 | 47 | 32 | 0.1147 |
| Hc vs P | 两台 | B1 | 600 | 87.7 | 85.8 | +1.8 | 23 | 12 | 0.0895 |
| Hc vs P | 训练机 A | WIN | 300 | 9.3 | 7.7 | +1.7 | 8 | 3 | 0.2266 |
| Hc vs P | 训练机 A | B2 | 300 | 64.7 | 62.0 | +2.7 | 21 | 13 | 0.2295 |
| Hc vs P | 训练机 A | B3a | 300 | 31.0 | 26.7 | +4.3 | 29 | 16 | 0.0725 |
| Hc vs P | 训练机 A | B1 | 300 | 90.0 | 87.0 | +3.0 | 11 | 2 | 0.0225 |
| Hc vs P | 训练机 B | WIN | 300 | 3.7 | 4.0 | -0.3 | 3 | 4 | 1.0000 |
| Hc vs P | 训练机 B | B2 | 300 | 57.3 | 58.0 | -0.7 | 21 | 23 | 0.8804 |
| Hc vs P | 训练机 B | B3a | 300 | 23.0 | 22.3 | +0.7 | 18 | 16 | 0.8642 |
| Hc vs P | 训练机 B | B1 | 300 | 85.3 | 84.7 | +0.7 | 12 | 10 | 0.8318 |

## 表 3 Boss 战 (进入局数 / 该战胜率; fights, 正常局)

| 臂 | 一幕 Boss 进入 | 胜率 | 二幕 Boss 进入 | 胜率 | 终局 Boss 1 进入 | 胜率 | 终局 Boss 2 进入 | 胜率 |
|---|---|---|---|---|---|---|---|---|
| P | 574 | 89.7 | 458 | 78.6 | 311 | 47.3 | 147 | 23.8 |
| Ha | 579 | 93.8 | 508 | 81.9 | 373 | 47.7 | 178 | 27.0 |
| Hc | 580 | 90.7 | 474 | 77.2 | 321 | 50.5 | 162 | 24.1 |
boss_idx seen: {(1, 1): 1733, (2, 1): 1440, (3, 1): 1005, (3, 2): 487}

## 表 4 分英雄 / 分机器 通关 % (二幕 Boss %; 正常局数)

| 分组 | P | Ha | Hc | Ha vs P b/c p | Hc vs P b/c p |
|---|---|---|---|---|---|
| Ironclad | 14.0 (82.0; n=100) | 16.0 (87.0; n=100) | 18.0 (83.0; n=100) | 10/8 0.815 | 4/0 0.125 |
| Silent | 0.0 (31.0; n=100) | 1.0 (46.0; n=100) | 0.0 (34.0; n=100) | 1/0 1.000 | 0/0 1.000 |
| Defect | 11.0 (75.0; n=100) | 13.0 (88.0; n=100) | 11.0 (76.0; n=100) | 8/6 0.791 | 3/3 1.000 |
| Regent | 3.0 (60.0; n=100) | 5.0 (64.0; n=100) | 3.0 (64.0; n=100) | 4/2 0.688 | 1/1 1.000 |
| Necrobinder | 4.0 (53.0; n=100) | 4.0 (55.0; n=100) | 4.0 (49.0; n=100) | 2/2 1.000 | 1/1 1.000 |
| Fool | 3.0 (59.0; n=100) | 9.0 (76.0; n=100) | 3.0 (60.0; n=100) | 7/1 0.070 | 2/2 1.000 |
| 训练机 A | 7.7 (62.0; n=300) | 12.3 (72.3; n=300) | 9.3 (64.7; n=300) | 23/9 0.020 | 8/3 0.227 |
| 训练机 B | 4.0 (58.0; n=300) | 3.7 (66.3; n=300) | 3.7 (57.3; n=300) | 9/10 1.000 | 3/4 1.000 |

## 表 5 决策归属 (覆盖步 [draft_by scorer] / 退回步 / 策略网络步; 全部局, run 记录 draft.by_kind)

| 臂 | card_reward | shop | relic | remove | event | map | rest | 覆盖合计 | 退回合计 | 退回 / (混合步 + 退回) % | scorer_error | 退回原因 (前 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 0 / 0 / 11139 | 0 / 0 / 6009 | 0 / 0 / 1475 | 0 / 0 / 0 | 0 / 0 / 4097 | 0 / 0 / 6789 | 0 / 0 / 5055 | 0 | 0 | - | 0 | - |
| Ha | 1169 / 0 / 9751 | 1012 / 5 / 5324 | 117 / 0 / 1442 | 0 / 0 / 0 | 248 / 0 / 4545 | 1361 / 0 / 6325 | 0 / 0 / 6286 | 3907 | 5 | 0.0 | 0 | shop_cap: 5 |
| Hc | 345 / 0 / 10937 | 251 / 0 / 5791 | 49 / 0 / 1443 | 0 / 0 / 0 | 0 / 0 / 4176 | 0 / 0 / 6856 | 0 / 0 / 5144 | 645 | 0 | 0.0 | 0 | - |

## 表 6 篝火行为 (篝火选项决策, 正常局决策文件)

| 臂 | 篝火决策 | 回血 | 锻造 | 其他 | 回血 % | 满血时的篝火决策 | 其中回血 | 其他选项明细 |
|---|---|---|---|---|---|---|---|---|
| P | 4022 | 2904 | 1033 | 85 | 72.2 | 565 | 172 | DIG 25; KINDLE 18; RESTORE 42 |
| Ha | 4875 | 3332 | 1411 | 132 | 68.3 | 871 | 265 | DIG 41; KINDLE 22; RESTORE 69 |
| Hc | 4096 | 2966 | 1048 | 82 | 72.4 | 592 | 171 | DIG 28; KINDLE 15; RESTORE 39 |

## 表 7 选牌跳过率 / 终局牌组

| 臂 | 全程跳过率 (有跳过项的屏) | 终局牌组张数 (正常局均值) | 通关局牌组张数 | 分英雄跳过率 |
|---|---|---|---|---|
| P | 15.9% (1769/11107) | 30.3 (n=600) | 34.3 (n=35) | Iron 13.6; Sile 19.3; Defe 13.7; Rege 16.9; Necr 13.0; Fool 19.9 |
| Ha | 17.6% (1912/10880) | 30.0 (n=600) | 33.9 (n=48) | Iron 15.2; Sile 20.1; Defe 15.6; Rege 17.9; Necr 15.3; Fool 21.6 |
| Hc | 16.7% (1878/11246) | 30.4 (n=600) | 34.0 (n=39) | Iron 14.1; Sile 18.7; Defe 15.1; Rege 18.1; Necr 13.2; Fool 21.1 |

## 表 8 求解器统计 (每局均值, 正常局)

| 臂 | 搜索次数 | 每次搜索 ms | 触及时间上限占比 | 失败 | 退回策略 | solver_errors 局 |
|---|---|---|---|---|---|---|
| P | 19.7 | 10736 | 10.9 | 0 | 470 | 192 |
| Ha | 19.3 | 10644 | 10.2 | 0 | 618 | 202 |
| Hc | 20.0 | 10568 | 10.2 | 0 | 533 | 193 |

## 有效性

- P: 异常 0/600 = 0.0% (线 5%); 退回 0/0 = -% (线 1%)
- Ha: 异常 0/600 = 0.0% (线 5%); 退回 5/31299 = 0.0% (线 1%)
- Hc: 异常 0/600 = 0.0% (线 5%); 退回 0/18816 = 0.0% (线 1%)

decision-level fallback / explore / abnormal-file counts: {('Ha', '训练机 A', 'fb|shop|shop_cap'): 1}
status: {('P', 'ok'): 600, ('Ha', 'ok'): 600, ('Hc', 'ok'): 600}
end_kind: {('P', 'death_combat'): 564, ('P', 'victory'): 35, ('P', 'death_noncombat'): 1, ('Ha', 'death_combat'): 552, ('Ha', 'victory'): 48, ('Hc', 'death_combat'): 560, ('Hc', 'victory'): 39, ('Hc', 'death_noncombat'): 1}
asc: {('P', 10): 600, ('Ha', 10): 600, ('Hc', 10): 600} combat: {('P', 'solver'): 600, ('Ha', 'solver'): 600, ('Hc', 'solver'): 600}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a': 1800}
settings: {('P', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "policy", "draft_kinds": "", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('P', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "policy", "draft_kinds": "", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ha', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Ha', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hc', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('Hc', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('P', '训练机 A', 'Ironclad'): 50, ('P', '训练机 A', 'Necrobinder'): 50, ('P', '训练机 A', 'Defect'): 50, ('P', '训练机 A', 'Silent'): 50, ('P', '训练机 A', 'Fool'): 50, ('P', '训练机 A', 'Regent'): 50, ('Ha', '训练机 A', 'Ironclad'): 50, ('Ha', '训练机 A', 'Necrobinder'): 50, ('Ha', '训练机 A', 'Defect'): 50, ('Ha', '训练机 A', 'Silent'): 50, ('Ha', '训练机 A', 'Fool'): 50, ('Ha', '训练机 A', 'Regent'): 50, ('Hc', '训练机 A', 'Ironclad'): 50, ('Hc', '训练机 A', 'Necrobinder'): 50, ('Hc', '训练机 A', 'Defect'): 50, ('Hc', '训练机 A', 'Silent'): 50, ('Hc', '训练机 A', 'Fool'): 50, ('Hc', '训练机 A', 'Regent'): 50, ('P', '训练机 B', 'Ironclad'): 50, ('P', '训练机 B', 'Necrobinder'): 50, ('P', '训练机 B', 'Defect'): 50, ('P', '训练机 B', 'Silent'): 50, ('P', '训练机 B', 'Fool'): 50, ('P', '训练机 B', 'Regent'): 50, ('Ha', '训练机 B', 'Ironclad'): 50, ('Ha', '训练机 B', 'Necrobinder'): 50, ('Ha', '训练机 B', 'Defect'): 50, ('Ha', '训练机 B', 'Silent'): 50, ('Ha', '训练机 B', 'Fool'): 50, ('Ha', '训练机 B', 'Regent'): 50, ('Hc', '训练机 B', 'Ironclad'): 50, ('Hc', '训练机 B', 'Necrobinder'): 50, ('Hc', '训练机 B', 'Defect'): 50, ('Hc', '训练机 B', 'Silent'): 50, ('Hc', '训练机 B', 'Fool'): 50, ('Hc', '训练机 B', 'Regent'): 50}
seed prefixes: {'t8q': 1800}
pair set equal: {'P': True, 'Ha': True, 'Hc': True}
abnormal: []

## 表 9 各类覆盖率 (覆盖步 / 该类混合决策总步; run 记录 by_kind hyb; 全部局) + 决策文件明细 (正常局)

| 臂 | 类别 | 覆盖 | 混合总步 | 覆盖率 % | 退回 | a_s != a_p 步 | 覆盖平均分差 | 覆盖中 a_s 概率 < 0.10 |
|---|---|---|---|---|---|---|---|---|
| Ha | card_reward | 1169 | 10920 | 10.7 | 0 | 1169 | 0.0106 | 0 |
| Ha | shop | 1012 | 6336 | 16.0 | 5 | 672 | 0.0097 | 0 |
| Ha | relic | 117 | 1559 | 7.5 | 0 | 117 | 0.0136 | 0 |
| Ha | event | 248 | 4793 | 5.2 | 0 | 248 | 0.0048 | 0 |
| Ha | map | 1361 | 7686 | 17.7 | 0 | 1361 | 0.0072 | 0 |
| Ha | 合计 (决策文件) | 3567 | 28584 | 12.5 | - | - | - | - |
| Hc | card_reward | 345 | 11282 | 3.1 | 0 | 1182 | 0.0284 | 0 |
| Hc | shop | 251 | 6042 | 4.2 | 0 | 595 | 0.0223 | 0 |
| Hc | relic | 49 | 1492 | 3.3 | 0 | 106 | 0.0239 | 0 |
| Hc | 合计 (决策文件) | 606 | 16199 | 3.7 | - | - | - | - |

## 表 10 非战斗死亡 / Abyssal Baths (正常局)

| 臂 | 非战斗死亡局 | 进入 Baths 次数 | 进入局数 | 首屏选项 | Linger 次数 | Exit 次数 | 死在 Baths (非战斗死 + 最后决策是 Baths) | 进入后死亡 % |
|---|---|---|---|---|---|---|---|---|
| P | 1 | 53 | 53 | Abstain 53 | 0 | 0 | 0 | 0.0 |
| Ha | 0 | 55 | 55 | Abstain 55 | 0 | 0 | 0 | 0.0 |
| Hc | 1 | 53 | 53 | Abstain 53 | 0 | 0 | 0 | 0.0 |

## 表 11 走图 / 普通战

| 臂 | 精英可选的走图决策 | 选精英 | 选精英 % | 每局普通战场数 (正常局) | 每局精英战 |
|---|---|---|---|---|---|
| P | 1921 | 433 | 22.5 | 12.52 | 3.68 |
| Ha | 2173 | 553 | 25.4 | 11.48 | 3.90 |
| Hc | 1953 | 434 | 22.2 | 12.68 | 3.70 |
hyb settings: {('P', (None, None)): 600, ('Ha', (0.1, 0.0)): 600, ('Hc', (0.1, 0.01)): 600}
