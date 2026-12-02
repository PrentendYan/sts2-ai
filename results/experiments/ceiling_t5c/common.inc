G=/pool_work/gen_solver; C=$G/code_simv1; T=$G/out/t5c
export DOTNET_GCgen0size=0x4000000 DOTNET_TieredCompilation=0 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
# arm OUTSUB ASC COMBAT PROFILE BUDGET DOP PREFIX START N NW CHARS
arm() {
  local O=$T/$1 asc=$2 cmb=$3 prof=$4 bud=$5 dop=$6 pre=$7 st=$8 n=$9 nw=${10} chars=${11}
  [ -e $O ] && { echo "$O exists, skip"; return 1; }
  mkdir -p $O/logs $O/pids; cd $C
  for k in $(seq 0 $((nw-1))); do
    setsid nohup /sts2_ai/venv/bin/python -m sts2ai.gen_decisions --ckpt $G/ckpt.pt --engine $G/eng \
      --chars $chars --skip_chars Fool --asc $asc --seed_prefix $pre --start $st --n $n --worker_id $k --n_workers $nw \
      --greedy 1 --explore_eps 0 --explore_eps_remove 0 --explore_eps_event 0 --combat $cmb \
      --solver_profile $prof --solver_budget_ms $bud --solver_dop $dop --run_secs 3600 --gen_commit 649c090 \
      --draft policy --nice 19 --out_dir $O >> $O/logs/stdout_w$k.log 2>&1 < /dev/null &
    echo $! > $O/pids/w$k.pid
  done
  echo "launched $1 nw=$nw $(date -Is)"
}
r0alive() {
  local n=0 f p wd
  for f in $G/out/r0/pids/w[0-9]*.pid; do p=$(cat $f); kill -0 $p 2>/dev/null && n=$((n+1)); done
  wd=$(cat $G/out/r0/pids/watchdog.pid 2>/dev/null); [ -n "$wd" ] && kill -0 $wd 2>/dev/null && n=$((n+1))
  echo $n
}
