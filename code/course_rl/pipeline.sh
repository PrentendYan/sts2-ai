#!/bin/bash
# course_rl full pipeline: build -> train (2 GPUs) -> offline eval
set -u
cd "${CODE_DIR:-.}"
PY=python
R=${R:-./course_rl}
L=$R/logs
DS=$R/ds
echo "start $(date)" > $L/pipeline.status
nice -n 10 $PY -m sts2ai.course.build --data $R/data --out $DS --workers 24 > $L/build.log 2>&1 || { echo "build FAILED $(date)" >> $L/pipeline.status; exit 1; }
echo "build done $(date)" >> $L/pipeline.status
T="$PY -m sts2ai.course.train --ds $DS"
( $T --out $R/runs/bc --method bc --device cuda:0 > $L/bc.log 2>&1; echo "bc rc $? $(date)" >> $L/pipeline.status
  $T --out $R/runs/awr_boss --method awr --ret boss --device cuda:0 > $L/awr_boss.log 2>&1; echo "awr_boss rc $? $(date)" >> $L/pipeline.status
  $T --out $R/runs/awr_win --method awr --ret win --device cuda:0 > $L/awr_win.log 2>&1; echo "awr_win rc $? $(date)" >> $L/pipeline.status ) &
( $T --out $R/runs/iql_boss --method iql --ret boss --device cuda:1 > $L/iql_boss.log 2>&1; echo "iql_boss rc $? $(date)" >> $L/pipeline.status
  $T --out $R/runs/iql_win --method iql --ret win --device cuda:1 > $L/iql_win.log 2>&1; echo "iql_win rc $? $(date)" >> $L/pipeline.status
  $T --out $R/runs/iql_boss_b100 --method iql --ret boss --beta 100 --device cuda:1 > $L/iql_boss_b100.log 2>&1; echo "iql_boss_b100 rc $? $(date)" >> $L/pipeline.status ) &
wait
M=""
for n in bc awr_boss awr_win iql_boss iql_win iql_boss_b100; do
  [ -f $R/runs/$n/model/best.pt ] && M="$M,$n=$R/runs/$n/model"
done
M=${M#,}
V2=""
[ -f $R/ref/v2_gate_rows.json ] && V2="--v2_gate $R/ref/v2_gate_rows.json"
$PY -m sts2ai.course.offline_eval --ds $DS --models $M --out $R/offline $V2 > $L/offline_eval.log 2>&1
echo "offline rc $? $(date)" >> $L/pipeline.status
echo "ALL DONE $(date)" >> $L/pipeline.status
