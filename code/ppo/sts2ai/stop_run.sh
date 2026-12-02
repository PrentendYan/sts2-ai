#!/bin/bash
# Stop a training run without losing progress: wait for the next checkpoint write, then stop within seconds.
# usage: stop_run.sh <out_dir> [max_wait_seconds]      (run from the project root)
OUT=$1
MAXW=${2:-3600}
cd "${STS2_ROOT:-.}"
P=$(pgrep -f "sts2ai\.ppo[a-z_0-9]* .*--out $OUT" | head -1)
[ -z "$P" ] && { echo "NO_TRAINER for $OUT"; exit 1; }
last_mtime() { ls -t $OUT/ckpt_it*.pt $OUT/ckpt_latest.pt 2>/dev/null | head -1 | xargs -r stat -c %Y; }
M0=$(last_mtime)
T0=$(date +%s)
while true; do
  M1=$(last_mtime)
  [ -n "$M1" ] && [ "$M1" != "$M0" ] && break
  [ $(( $(date +%s) - T0 )) -ge $MAXW ] && { echo "TIMEOUT waiting for a checkpoint; nothing stopped"; exit 2; }
  kill -0 $P 2>/dev/null || { echo "trainer exited by itself"; exit 3; }
  sleep 2
done
sleep 3   # let the write finish
pkill -f "watchdog.sh $OUT"
G=$(ps -o pgid= -p $P | tr -d ' ')
kill -TERM -- -$G 2>/dev/null
sleep 10
kill -KILL -- -$G 2>/dev/null
CK=$(ls -t $OUT/ckpt_it*.pt $OUT/ckpt_latest.pt | head -1)
AGE=$(( $(date +%s) - $(stat -c %Y $CK) ))
IT=$(tail -1 $OUT/log.jsonl | grep -o '"iter": [0-9]*' | head -1)
echo "$(date '+%F %T') stop_run: checkpoint $CK age ${AGE}s, last logged $IT" | tee -a $OUT/watchdog.log
