#!/bin/bash
# Keep one PPO run alive: if the trainer's main process is gone or its log has stopped moving,
# clear what is left of it and resume from the newest checkpoint with the same arguments.
# usage: watchdog.sh <out_dir> <cli_root> <ppo args...>   (run with setsid nohup)
# env: STS2_WD_STALE seconds without a log.jsonl write before a live trainer is restarted (default 1800)
#      STS2_WD_POLL  seconds between checks (default 60)
OUT=$1; shift
CLI=$1; shift
cd "${STS2_ROOT:-.}"
MOD=${STS2_PPO_MODULE:-sts2ai.ppo}
STALE=${STS2_WD_STALE:-1800}
POLL=${STS2_WD_POLL:-60}
PAT="$MOD .*--out $OUT( |\$)"

say() { echo "$(date '+%F %T') $*" >> $OUT/watchdog.log; }

# The trainer is started with setsid, so its main process is the leader of its own session (pid == sid);
# workers and engines stay in that session. A session whose leader is gone is a dead trainer's remains.
main_pid() {
  for p in $(pgrep -f "$PAT"); do
    s=$(ps -o sid= -p $p 2>/dev/null | tr -d ' ')
    [ "$s" = "$p" ] && { echo $p; return; }
  done
}

kill_sessions() {
  for s in $(for p in $(pgrep -f "$PAT"); do ps -o sid= -p $p 2>/dev/null; done | sort -u); do
    pkill -KILL -s $s
  done
  sleep 3
}

while true; do
  M=$(main_pid)
  if [ -n "$M" ] && [ -f $OUT/log.jsonl ]; then
    NOW=$(date +%s)
    AGE=$(( NOW - $(stat -c %Y $OUT/log.jsonl) ))
    UP=$(ps -o etimes= -p $M 2>/dev/null | tr -d ' ')
    if [ "$AGE" -gt "$STALE" ] && [ "${UP:-0}" -gt "$STALE" ]; then
      say "stale: log.jsonl not written for ${AGE}s, killing trainer $M"
      kill_sessions
      M=""
    fi
  fi
  if [ -z "$M" ]; then
    N=$(pgrep -fc "$PAT")
    if [ "$N" -gt 0 ]; then
      say "main process gone, $N leftover processes killed"
      kill_sessions
    fi
    CK=$(ls -t $OUT/ckpt_it*.pt $OUT/ckpt_latest.pt 2>/dev/null | head -1)
    R=""; [ -n "$CK" ] && R="--resume $CK"
    say "restart from ${CK:-scratch}"
    STS2_CLI_ROOT=$CLI setsid nohup venv/bin/python -m $MOD "$@" $R --out $OUT >> $OUT/stdout_wd.log 2>&1 < /dev/null &
  fi
  sleep $POLL
done
