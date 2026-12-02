# 权重清单

所有 .pt / .pt.gz 都在 git-lfs 里, 克隆后 `git lfs pull`。md5 在打包时 (12-01) 现算; 与笔记里记录的 md5 一致的已标 "核对一致"。

## 1. PPO 策略网络 (weights/ppo/)

| 文件 | 字节 | md5 | 是什么 | 产出了哪些结果 |
|---|---|---|---|---|
| ckpt_it27025.pt | 93,029,977 | 8444bc0efa292a0a315aabaca88fc39a | 合并线 PPO 第 27025 轮 (约 8.35 亿步, 11-20 00:04 北京时间写入), 六英雄共用。原路径 双卡评测机 [远程路径略] (= 训练机 A gen_solver/ckpt.pt 的副本; 核对一致, 笔记 md5 8444bc0e) | 训练机 A 一侧的全部生成数据和 t3-t15q、验收 acc 的 训练机 A 半边; t16q 对照臂; t17q/O; "同网络口径 15.2%"; 课程实验的行为策略 (beh / beh2 臂) |
| early/ppo_it500_net_fp16.pt.gz | 4,179,257 | e437e542965d01d4cd48ce3afef8776b | PPO v1 早期检查点 (第 500 轮, 只含网络, fp16, gzip), 11-14 存到 Mac。所属运行推断为 ppo_v1_act2 (只打到第二幕的课程阶段), 未核实 | 早期第一 / 二幕评测 (内部笔记, 已删) |
| early/ppo_it1800_net_fp16.pt.gz | 4,220,995 | 0e847d3cc54175e66bfcd6ac6d8bb170 | 同上, 第 1800 轮 | 同上 |

不在仓库里: 合并线最新检查点 训练机 A ckpt_latest.pt (第 33400 轮, md5 687cc7e9b8e5fe6ed46985313662b533), 等权加训的 ckpt_eq_it30350.pt (md5 faa24abb...), 训练机 B 的第 12252 轮网络 (md5 f996b378...), 以及其余 ckpt_it*.pt。原因: 只在 训练机 A / 训练机 B 上, 本次不允许在这两台机器上起进程。

加载方式: code/ppo/sts2ai/ppo_fast2.py / model2.py (检查点里带元数据 iter 等字段); 生成器用 `--ckpt` 参数指向它 (code/gen_scorer/sts2ai/gen_decisions.py)。

## 2. 打分器 (weights/scorer/)

每个目录是一个 --scorer_dir: best.pt + meta.json + names.json + vocab.json, 由 code/gen_scorer/sts2ai/scorer/sim_infer.py (ScorerSim) 加载。

| 目录 | best.pt 字节 | md5 | 是什么 | 产出了哪些结果 |
|---|---|---|---|---|
| v1b/ | 703,847 | 50a8d256eea32a56c7f6c2fe5c7cde50 | 第 1 版模拟数据打分器 (v1b 结构) | t4q (推断, 见 results/experiments/scorer_simv1/t4q/t4q_tables.md)、t6q 的 "v1b 只管选牌" 臂 (通关 1.0%, 与策略网络无可分辨差别) |
| v1c/ | 772,239 | d696031e2212d6d141a88524e0595f3f | v1c 重训版 | t6q 的 "v1c 只管选牌" 臂 (显著差于策略网络, 已弃用) |
| v3/ | 717,159 | 8c2b8373f5270d3c7cb776f927c9f696 | v3 七类打分器: 118,990 局 / 3,958,403 行, 参数 176,389, 5 轮, 词表 1,297, 分数 = 四头平均 (核对一致; 双卡评测机 副本 md5 相同) | t11q Hd3, t13q, t14q, 验收 acc (9.6%), t16q, t17q, 课程实验 scorer_v3 臂 |

不在仓库里: v2 (out_v2/model, md5 dfeec637942e97496862c4308517bceb), 用于 t7q-t11q; 只在 训练机 A / 训练机 B 上。v0c / v0d (人类数据版) 的权重也不在 Mac 备份里。

## 3. 课程实验模型 (weights/course/)

全部是同一个网络结构 (SimValue, d 64, 2 层自注意力, 与打分器 v2/v3 同构), 每个 best.pt 717,159 字节; 目录格式同打分器 (best.pt, meta.json 带训练参数和每轮损失, names.json, vocab.json)。model/ = 用于决策的策略; value/ = V(s); q/ = IQL 的 Q(s,a)。训练数据 data/course_rl/, 代码 code/course_rl/course/train.py。结果见 docs/03。

| 目录 | md5 (model/best.pt) | 方法 | 离线 / 在线结果 |
|---|---|---|---|
| bc/ | f62ff5aa99c87a62c4e5705d066abb14 | BC | R1, R2 (bc 臂通关 4.67%) |
| awr_boss/ | daf3f0cb2c2050097c96848d2396e221 | AWR, 回报 boss, 逆温度 2 (value/ 66b40e7d2640a0e910264a2bcd8a11c9) | R1, R2 (6.00%) |
| awr_win/ | ccc42551e7f6c6461ba15105bb88f130 | AWR, 回报 win (value/ 19744d05be10b786d8244f0d018fabfa) | R1 (只离线) |
| awr_boss_inv1/ | 40586dfee057d9ccf0b2d4dd70e9250e | AWR 逆温度 1 (复用 awr_boss 的 V) | R3 |
| awr_boss_inv3/ | 941f6adea9e1c06e3762c7c549f1d541 | AWR 逆温度 3 | R3, R5 (awr_boss_inv3 臂 4.67%) |
| awr_boss_inv30/ | faf947f0aa4970b79798809878317eac | AWR 逆温度 30 | R3 |
| awr_boss_inv100/ | bdb619f19072988a0f0026a6a7b3cf7c | AWR 逆温度 100 | R3 |
| awr_boss_inv300/ | da4521beb74d402c4c29c609b155002f | AWR 逆温度 300 | R3 |
| iql_boss/ | 7c2f1a2eac5bb795cefc04f428e9a261 | IQL beta 10, 回报 boss (q/ cb21d4a8687e27d327aa8c499f3fa259, value/ aa754cd7f6bddcd9ba8d775023f74f9a) | R1, R2 (3.67%) |
| iql_win/ | 1ca4c8407a264f047f1080cc9fcaf6e6 | IQL beta 10, 回报 win (q/ d1c9d1c36bc850de15daab43a133be12, value/ 19e0c6decd0d7f0005ec9c9fc12c8661) | R1 (只离线) |
| iql_boss_b1/ | 93146fba8915ef56af0c2c4090e806df | IQL beta 1 (复用 iql_boss 的 Q/V) | R3 |
| iql_boss_b3/ | 43b5a878b1dfb0d37c0dd508b111a5a4 | IQL beta 3 | R3 |
| iql_boss_b30/ | 703d73383a4494c5d39e92f0b6652f96 | IQL beta 30 | R3 |
| iql_boss_b100/ | e42a4596754f944f2c8e869d33bc1a98 | IQL beta 100 (q/ 39dfa9b034c56564d1b83e7a43eb227e, value/ 820fd7504434d715a8ecaf74e7d4c130) | R1, R3, R5 (iql_b100 臂 4.33%; hybrid_remove 臂的删牌模型) |
| iql_boss_b300/ | 0be2683f0a4834a22fa445e5b56e7302 | IQL beta 300 | R3 |
| cql_boss/ | 05164ceefc04cec2fb915242a0c374e2 | 离散 CQL, alpha 0.5 | R3 |

共 24 个 best.pt (16 个策略 + 5 个 value + 3 个 q)。

## 4. 第三方权重 (不在仓库里)

| 项目 | 获取 |
|---|---|
| spirenet v2.1 (6 个英雄, *-ema.pt) | https://github.com/YuuLuo/spirenet/releases/tag/v2.1 ; sha256 见 mod/packaging/SpireNet-SHA256SUMS.txt |
| AlphaDefect | 作者仓库 (AlphaDefect-Public, 提交 51b6ccb) |
| CombatSolver | 不是神经网络, 源码 https://github.com/Torch1230/CombatSolver |
