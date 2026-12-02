#!/bin/bash
# E1 temperature sweep + CQL
set -u
cd "${CODE_DIR:-.}"
PY=python
R=${R:-./course_rl}
L=$R/logs
DS=$R/ds
ST=$L/sweep.status
echo "start $(date)" > $ST
T="nice -n 10 $PY -m sts2ai.course.train --ds $DS"
( for b in 1 3 30 100 300; do
    $T --out $R/runs/awr_boss_inv$b --method awr --ret boss --awr_inv 1 --beta $b --v_from $R/runs/awr_boss --device cuda:0 > $L/awr_boss_inv$b.log 2>&1; echo "awr_boss_inv$b rc $? $(date)" >> $ST
  done ) &
( for b in 1 3 30 300; do
    $T --out $R/runs/iql_boss_b$b --method iql --ret boss --beta $b --qv_from $R/runs/iql_boss --device cuda:1 > $L/iql_boss_b$b.log 2>&1; echo "iql_boss_b$b rc $? $(date)" >> $ST
  done
  $T --out $R/runs/cql_boss --method cql --ret boss --q_ep 6 --device cuda:1 > $L/cql_boss.log 2>&1; echo "cql_boss rc $? $(date)" >> $ST ) &
wait
M="bc=$R/runs/bc/model,awr_boss=$R/runs/awr_boss/model,iql_boss=$R/runs/iql_boss/model,iql_boss_b100=$R/runs/iql_boss_b100/model"
for n in awr_boss_inv1 awr_boss_inv3 awr_boss_inv30 awr_boss_inv100 awr_boss_inv300 iql_boss_b1 iql_boss_b3 iql_boss_b30 iql_boss_b300 cql_boss; do
  [ -f $R/runs/$n/model/best.pt ] && M="$M,$n=$R/runs/$n/model"
done
nice -n 10 $PY -m sts2ai.course.offline_eval --ds $DS --models $M --out $R/offline_e1 --v2_gate $R/ref/v2_gate_rows.json > $L/offline_e1.log 2>&1
echo "offline_e1 rc $? $(date)" >> $ST
echo "ALL DONE $(date)" >> $ST
