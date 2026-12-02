# -*- coding: utf-8 -*-
"""v3 gate rows (out_v3/gate_rows.json) re-scored by the v2 full model -> side-by-side table (v3 cross-fit / v2 full /
policy / global). Rows rebuilt in the same order as sim_train.main. v2 saw the runs of data_v2 in training (in-sample);
the "new runs" table keeps only runs not in data_v2 (out-of-sample for both models).

python comp_v2.py DATA_V3 OUT_V3 V2_MODEL_DIR DATA_V2 OUT_MD
"""

import glob
import json
import os
import sys

import numpy as np
import torch

from sts2ai.scorer.sim_feat import KINDS7
from sts2ai.scorer.sim_infer import ScorerSim
from sts2ai.scorer.sim_train import GATE_SETS, cluster_boot, fold_of, is_uniform, load

data3, out3, v2dir, data2, out_md = sys.argv[1:6]
torch.set_num_threads(3)
runs, rows, names, drop = load(data3)
G = json.load(open(os.path.join(out3, "gate_rows.json")))
ev = []
for f in range(5):
    ev += [
        r
        for r in rows
        if r["set"] in GATE_SETS
        and fold_of(r["r"]) == f
        and is_uniform(r)
        and len(r["c"]) > 1
    ]
assert len(ev) == len(G), (len(ev), len(G))
for r, g in zip(ev, G):
    assert r["r"] == g["r"] and r["k"] == g["k"] and r["ci"] == g["ci"], (
        r["r"],
        g["r"],
    )


def key(x):
    return x["r"] if x["set"] == "r0" else "%s|%s|%s" % (x["m"], x["set"], x["r"])


old = set()
for p in glob.glob(os.path.join(data2, "*_runs.jsonl")):
    for line in open(p):
        old.add(key(json.loads(line)))
sc = ScorerSim(v2dir, device="cuda" if torch.cuda.is_available() else "cpu")
for r, g in zip(ev, G):
    s = [x["score"] for x in sc.score_row(r)]
    g["v2"] = int(np.argmax(np.array(s))) == r["ci"]
    g["in_v2"] = r["r"] in old


def tab(g, sel):
    if len(g) < 20:
        return None
    return cluster_boot(
        np.array([x["r"] for x in g]),
        np.array([x[sel] for x in g], bool),
        np.array([x["ya"] for x in g], float),
        np.array([x["n"] for x in g], float),
    )


def ci(t):
    return (
        "%+.2f [%+.2f, %+.2f]" % (100 * t["diff"], 100 * t["lo"], 100 * t["hi"])
        if t
        else "<20 行"
    )


def table(Gs):
    L = [
        "| 类别 | 行数 (局) | 打分器 v3 差 [95% 区间] | 打分器 v2 (全量模型) 差 [区间] | 策略网络首选 差 [区间] (行数) | "
        "全局选取率最高项 差 [区间] | v3 - v2 (点) | v3 - 策略网络 (点) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for k in KINDS7:
        g = [x for x in Gs if x["k"] == k]
        gp = [x for x in g if x["pol_ok"]]
        t3, t2, tp, tg = (
            tab(g, "model"),
            tab(g, "v2"),
            tab(gp, "policy"),
            tab(g, "global"),
        )
        if t3 is None:
            L.append("| %s | <20 行 | | | | | | |" % k)
            continue
        L.append(
            "| %s | %d (%d) | %s | %s | %s (%d) | %s | %+.2f | %s |"
            % (
                k,
                t3["n"],
                t3["runs"],
                ci(t3),
                ci(t2),
                ci(tp),
                len(gp),
                ci(tg),
                100 * (t3["diff"] - t2["diff"]),
                ("%+.2f" % (100 * (t3["diff"] - tp["diff"]))) if tp else "",
            )
        )
    return "\n".join(L)


new = [x for x in G if not x["in_v2"]]
md = [
    "## v3 / v2 同批数据闸门对照 (指标 = 打过决策所在幕的 Boss, 差 = 随机选中项与首选相等 - 不等, 点; 按局自助 2000 次; 只报)",
    "",
    "- v3 = out_v3 五折交叉拟合 (留出); v2 = out_v2/model 全量模型直接打分。v2 训练用过 data_v2 的局 (在样本内, 对 v2 偏有利);"
    " 表 B 只留 data_v2 里没有的局, 对两者都是样本外。",
    "- 闸门行 %d (局 %d), 其中 data_v2 里已有的局的行 %d, 新局的行 %d。"
    % (len(G), len({x["r"] for x in G}), len(G) - len(new), len(new)),
    "",
    "### A. 全部闸门行",
    "",
    table(G),
    "",
    "### B. 只新局 (不在 data_v2, 两个模型都没见过)",
    "",
    table(new),
    "",
    "### C. 只 30 秒档局 (VeryHigh / 30000), 全部",
    "",
    table([x for x in G if x["s30"]]),
    "",
    "### D. 只 30 秒档新局",
    "",
    table([x for x in new if x["s30"]]),
    "",
]
open(out_md, "w").write("\n".join(md))
print("\n".join(md))
