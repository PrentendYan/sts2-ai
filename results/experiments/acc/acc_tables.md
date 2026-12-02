# 表 1 主表 (A10, 六英雄, 战斗 VeryHigh / 30000 ms / DOP 2, 探索全 0; 异常局不进分母)

| 臂 | 局数 (正常) | 异常局 | 异常 % | 一幕 Boss % | 二幕 Boss % | 三幕首个 Boss % | 通关 % | 平均到达层数 | 每局 CPU 秒 | 每局墙钟秒 |
|---|---|---|---|---|---|---|---|---|---|---|
| ACC | 1200 | 0 | 0.0 | 92.2 | 71.5 | 31.4 | 9.6 | 43.8 | 380.8 | 224.6 |

## 表 2 McNemar (同机同种子成对, 两局都正常; 精确双侧; b = 比较臂过基准没过, c = 基准过比较臂没过)

| 对比 | 范围 | 指标 | 对数 | 比较臂 % | 基准臂 % | 差 (点) | b | c | p |
|---|---|---|---|---|---|---|---|---|---|

## 表 3 Boss 战 (进入局数 / 该战胜率; fights, 正常局)

| 臂 | 一幕 Boss 进入 | 胜率 | 二幕 Boss 进入 | 胜率 | 终局 Boss 1 进入 | 胜率 | 终局 Boss 2 进入 | 胜率 |
|---|---|---|---|---|---|---|---|---|
| ACC | 1183 | 93.6 | 1043 | 82.3 | 773 | 48.8 | 376 | 30.6 |
boss_idx seen: {(1, 1): 1183, (2, 1): 1043, (3, 1): 773, (3, 2): 376}

## 表 4 分英雄 / 分机器 通关 % (二幕 Boss %; 正常局数)

| 分组 | ACC |  |
|---|---|
| Ironclad | 24.5 (92.5; n=200) |  |
| Silent | 3.0 (48.0; n=200) |  |
| Defect | 12.5 (85.0; n=200) |  |
| Regent | 5.0 (77.5; n=200) |  |
| Necrobinder | 7.5 (58.5; n=200) |  |
| Fool | 5.0 (67.5; n=200) |  |
| 训练机 A | 11.8 (73.0; n=600) |  |
| 训练机 B | 7.3 (70.0; n=600) |  |

## 表 5 决策归属 (覆盖步 [draft_by scorer] / 退回步 / 策略网络步; 全部局, run 记录 draft.by_kind)

| 臂 | card_reward | shop | relic | remove | event | map | rest | 覆盖合计 | 退回合计 | 退回 / (混合步 + 退回) % | scorer_error | 退回原因 (前 5) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ACC | 3121 / 0 / 18863 | 3150 / 0 / 11780 | 332 / 0 / 2833 | 0 / 0 / 0 | 690 / 0 / 9218 | 2899 / 0 / 12484 | 0 / 0 / 12182 | 10192 | 0 | 0.0 | 0 | - |

## 表 6 篝火行为 (篝火选项决策, 正常局决策文件)

| 臂 | 篝火决策 | 回血 | 锻造 | 其他 | 回血 % | 满血时的篝火决策 | 其中回血 | 其他选项明细 |
|---|---|---|---|---|---|---|---|---|
| ACC | 9612 | 6675 | 2570 | 367 | 69.4 | 1669 | 535 | DIG 88; KINDLE 75; LIFT 1; RESTORE 203 |

## 表 7 选牌跳过率 / 终局牌组

| 臂 | 全程跳过率 (有跳过项的屏) | 终局牌组张数 (正常局均值) | 通关局牌组张数 | 分英雄跳过率 |
|---|---|---|---|---|
| ACC | 16.1% (3528/21908) | 30.9 (n=1200) | 33.9 (n=115) | Iron 15.2; Sile 16.4; Defe 12.9; Rege 15.8; Necr 15.6; Fool 21.3 |

## 表 8 求解器统计 (每局均值, 正常局)

| 臂 | 搜索次数 | 每次搜索 ms | 触及时间上限占比 | 失败 | 退回策略 | solver_errors 局 |
|---|---|---|---|---|---|---|
| ACC | 19.6 | 11257 | 11.7 | 0 | 1309 | 431 |

## 有效性

- ACC: 异常 0/1200 = 0.0% (线 5%); 退回 0/65370 = 0.0% (线 1%)

decision-level fallback / explore / abnormal-file counts: none
status: {('ACC', 'ok'): 1200}
end_kind: {('ACC', 'victory'): 115, ('ACC', 'death_combat'): 1081, ('ACC', 'death_noncombat'): 4}
asc: {('ACC', 10): 1200} combat: {('ACC', 'solver'): 1200}
gen_commit: {'747a89f+v2_325b71c+hyb_cebfb8a+wh_e23a698': 1200}
settings: {('ACC', '训练机 A'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}'], ('ACC', '训练机 B'): ['{"asc": null, "budget_ms": 30000, "char_weights": "", "dop": 2, "draft": "hybrid", "draft_kinds": "card_reward,shop,relic,remove,event,map", "explore_eps": 0.0, "explore_eps_event": 0.0, "explore_eps_map": 0.0, "explore_eps_remove": 0.0, "explore_eps_rest": 0.0, "greedy": 1, "profile": "VeryHigh", "scorer_dir": "[远程路径略], "scorer_head": "mean", "skip_chars": "", "solver_budget_ms": null, "solver_dop": null, "solver_profile": null}']}
seeds per arm/machine/char: {('ACC', '训练机 A', 'Ironclad'): 100, ('ACC', '训练机 A', 'Silent'): 100, ('ACC', '训练机 A', 'Defect'): 100, ('ACC', '训练机 A', 'Regent'): 100, ('ACC', '训练机 A', 'Necrobinder'): 100, ('ACC', '训练机 A', 'Fool'): 100, ('ACC', '训练机 B', 'Ironclad'): 100, ('ACC', '训练机 B', 'Silent'): 100, ('ACC', '训练机 B', 'Defect'): 100, ('ACC', '训练机 B', 'Regent'): 100, ('ACC', '训练机 B', 'Necrobinder'): 100, ('ACC', '训练机 B', 'Fool'): 100}
seed prefixes: {'acc': 1200}
pair set equal: {'ACC': True}
abnormal: []

## 表 9 各类覆盖率 (覆盖步 / 该类混合决策总步; run 记录 by_kind hyb; 全部局) + 决策文件明细 (正常局)

| 臂 | 类别 | 覆盖 | 混合总步 | 覆盖率 % | 退回 | a_s != a_p 步 | 覆盖平均分差 | 覆盖中 a_s 概率 < 0.10 | < 0.05 | < 0.02 | < p_min (违规) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ACC | card_reward | 3121 | 21984 | 14.2 | 0 | 3121 | 0.0285 | 854 | 0 | 0 | 0 |
| ACC | shop | 3150 | 14930 | 21.1 | 0 | 1981 | 0.0236 | 564 | 0 | 0 | 0 |
| ACC | relic | 332 | 3165 | 10.5 | 0 | 332 | 0.0377 | 75 | 0 | 0 | 0 |
| ACC | event | 690 | 9908 | 7.0 | 0 | 690 | 0.0166 | 210 | 0 | 0 | 0 |
| ACC | map | 2899 | 15383 | 18.8 | 0 | 2899 | 0.0206 | 344 | 0 | 0 | 0 |
| ACC | card_reward (决策文件) | 3121 | 21984 | 14.2 | - | - | - | - | - | - | - |
| ACC | shop (决策文件) | 1981 | 8555 | 23.2 | - | - | - | - | - | - | - |
| ACC | relic (决策文件) | 332 | 3165 | 10.5 | - | - | - | - | - | - | - |
| ACC | remove (决策文件) | 0 | 2 | 0.0 | - | - | - | - | - | - | - |
| ACC | event (决策文件) | 690 | 9906 | 7.0 | - | - | - | - | - | - | - |
| ACC | map (决策文件) | 2899 | 15383 | 18.8 | - | - | - | - | - | - | - |
| ACC | 合计 (决策文件) | 9023 | 58995 | 15.3 | - | - | - | - | - | - | - |

## 表 10 非战斗死亡 / Abyssal Baths (正常局)

| 臂 | 非战斗死亡局 | 进入 Baths 次数 | 进入局数 | 首屏选项 | Linger 次数 | Exit 次数 | 死在 Baths (非战斗死 + 最后决策是 Baths) | 进入后死亡 % | 非战斗死亡所在 (机器 种子 英雄 幕/层 最后决策) | Baths 各选项次数 (决策文件) |
|---|---|---|---|---|---|---|---|---|---|---|
| ACC | 4 | 99 | 99 | Abstain 99 | 0 | 0 | 0 | 0.0 | 训练机 A acc_0000147 Regent 3/13 Slippery Bridge; 训练机 A acc_0000364 Necrobinder 3/4 Slippery Bridge; 训练机 A acc_0000202 Necrobinder 3/3 Slippery Bridge; 训练机 B acc_0000757 Silent 3/16 rest | Abstain 99 |

## 表 11 走图 / 普通战

| 臂 | 精英可选的走图决策 | 选精英 | 选精英 % | 每局普通战场数 (正常局) | 每局精英战 |
|---|---|---|---|---|---|
| ACC | 4420 | 1172 | 26.5 | 11.18 | 4.34 |
hyb settings: {('ACC', (0.05, 0.0)): 1200}

## 表 12 写死读法辅助 (两台合并, 成对 McNemar; 判据: 通关 >= B + 1.0 点, 或 二幕 Boss 成对显著好 (p < 0.05 且臂高) 且通关不低于 B; 显著差 = 通关或二幕 Boss 上 p < 0.05 且臂低)

| 比较 | 通关 % (臂 / 基准) | 差 (点) | 通关 b/c p | 二幕 Boss % (臂 / 基准) | 差 (点) | 二幕 b/c p | 非战斗死亡局 (臂 / 基准) |
|---|---|---|---|---|---|---|---|
