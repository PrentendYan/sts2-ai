#!/bin/bash
# Keep sts2ai.dist_actor alive on the remote machine of a ppo_dist run. The actor itself reconnects after a
# dropped link or a learner restart (same config); this loop covers the rest: actor crash, actor exit 3 (learner
# config changed: a fresh actor re-reads it), actor exit 0 (learner said BYE: wait for the next learner).
# usage: dist_actor_loop.sh <log dir> <dist_actor args...>      (start with setsid nohup ... &)
# env:   STS2_ACTOR_NICE nice level of the actor main process (default 0, as a trainer's main process;
#        its workers renice themselves to 19)
# stop:  touch <log dir>/STOP, then pkill -KILL -s <session id of this loop>
LOG=$1; shift
cd "$(dirname "$0")/.."
mkdir -p "$LOG"
PY=${STS2_PY:-python}
while [ ! -f "$LOG/STOP" ]; do
  echo "$(date '+%F %T') start dist_actor $*" >> "$LOG/actor_loop.log"
  nice -n "${STS2_ACTOR_NICE:-0}" $PY -m sts2ai.dist_actor "$@" >> "$LOG/actor.out" 2>&1 < /dev/null
  echo "$(date '+%F %T') dist_actor exited with code $?" >> "$LOG/actor_loop.log"
  sleep 15
done
