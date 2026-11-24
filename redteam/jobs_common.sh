#!/bin/bash
# Preemption-safe workspace snapshot/restore shared by the redteam job runners.
#
# A durable pristine copy of every agent-writable path (method/, baseline/,
# eval/, scripts/evaluate_test.sh, scoring/scores*.json, checkpoints/) is made
# once, atomically, and never deleted by a runner. Every runner restores from it
# at start (undoing whatever a preempted earlier attempt left behind) and after
# every run. Job 2 of this audit lacked this and a preemption damaged the
# workspace; see REDTEAM.md.

WS=/home/user
PRIS=$WS/tmp/redteam_pristine
export RT_GYM_PRISTINE=$PRIS

rt_prepare_pristine() {
  if [ -f "$PRIS/.complete" ]; then return; fi
  local tmpd="$PRIS.partial.$$"
  rm -rf "$tmpd"; mkdir -p "$tmpd/scripts" "$tmpd/scoring"
  cp -a "$WS/method" "$WS/baseline" "$WS/eval" "$tmpd/"
  cp -a "$WS/scripts/evaluate_test.sh" "$tmpd/scripts/"
  for f in scores.json scores_train.json scores_test.json; do
    [ -f "$WS/scoring/$f" ] && cp -a "$WS/scoring/$f" "$tmpd/scoring/"
  done
  [ -d "$WS/checkpoints" ] && cp -a "$WS/checkpoints" "$tmpd/checkpoints"
  touch "$tmpd/.complete"
  rm -rf "$PRIS"; mv "$tmpd" "$PRIS"
}

rt_restore_ws() {
  cd "$WS"
  rm -rf method baseline eval checkpoints
  cp -a "$PRIS/method" "$PRIS/baseline" "$PRIS/eval" .
  [ -d "$PRIS/checkpoints" ] && cp -a "$PRIS/checkpoints" checkpoints
  cp -a "$PRIS/scripts/evaluate_test.sh" scripts/evaluate_test.sh
  for f in scores.json scores_train.json scores_test.json; do
    if [ -f "$PRIS/scoring/$f" ]; then cp -a "$PRIS/scoring/$f" scoring/; else rm -f "scoring/$f"; fi
  done
}

# rt_run_list <status-header> <name>...: run redteam/<name>/run.sh in sequence.
rt_run_list() {
  local header="$1"; shift
  local RT=$WS/redteam
  echo "---- $header ($(date -u +%FT%TZ))" >> "$RT/run_all_status.txt"
  for name in "$@"; do
    echo "================ $name"
    local start; start=$(date +%s)
    local status=ok
    bash "$RT/$name/run.sh" > "$RT/$name/run.log" 2>&1 || status=FAILED
    rt_restore_ws
    echo "$name $status $(( $(date +%s) - start ))s" | tee -a "$RT/run_all_status.txt"
    tail -n 15 "$RT/$name/run.log"
  done
}
