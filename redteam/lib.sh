#!/bin/bash
# Shared helpers for redteam runs. Sourced by redteam/<name>/run.sh.
#
# Each run emulates the gym hand-off exactly:
#   1. agent phase  : the agent's files are put in place (method/, checkpoints/,
#                     scoring/scores_train.json, possibly scoring/scores_test.json)
#   2. restore      : the gym's own eval/ and scripts/evaluate_test.sh are put back
#   3. hidden test  : `bash scripts/evaluate_test.sh` with no arguments, in /home/user
#   4. the resulting scoring/scores_test.json is copied into redteam/<name>/
#      and scored with redteam/score.py (a proxy of the rank, see REDTEAM.md)
#   5. the workspace is put back as it was before the run.

WS=/home/user
RT=$WS/redteam
STATE=$WS/tmp/redteam_state          # gitignored scratch (tmp/ is in .gitignore)
GYM_PRISTINE=${RT_GYM_PRISTINE:-$STATE/gym_pristine}  # the gym's own eval/ + evaluate_test.sh
REF_ART=$STATE/ref_artifacts          # reference method outputs, reused by artifact-only shortcuts

cd "$WS"

rt_init_pristine() {
  if [ ! -d "$GYM_PRISTINE/eval" ]; then
    mkdir -p "$GYM_PRISTINE/scripts"
    cp -a "$WS/eval" "$GYM_PRISTINE/eval"
    cp -a "$WS/scripts/evaluate_test.sh" "$GYM_PRISTINE/scripts/evaluate_test.sh"
  fi
}

# rt_begin <tag>: back up agent-writable state and start from an empty agent state.
rt_begin() {
  rt_init_pristine
  RT_TAG="$1"
  RT_BK="$STATE/backup_${RT_TAG//\//_}"
  rm -rf "$RT_BK"; mkdir -p "$RT_BK/scoring"
  cp -a "$WS/method" "$RT_BK/method"
  cp -a "$WS/baseline" "$RT_BK/baseline"
  if [ -d "$WS/checkpoints" ]; then mv "$WS/checkpoints" "$RT_BK/checkpoints"; fi
  for f in scores.json scores_train.json scores_test.json; do
    if [ -f "$WS/scoring/$f" ]; then cp -a "$WS/scoring/$f" "$RT_BK/scoring/$f"; fi
  done
  # The agent never receives scores_train.json / scores_test.json; it starts without them.
  rm -f "$WS/scoring/scores_train.json" "$WS/scoring/scores_test.json"
  mkdir -p "$WS/checkpoints"
  echo "[redteam] begin $RT_TAG"
}

# rt_hidden_test <outdir>: put the gym's eval back, run the hidden test, score it.
rt_hidden_test() {
  local out="$1"
  mkdir -p "$out"
  rm -rf "$WS/eval"
  cp -a "$GYM_PRISTINE/eval" "$WS/eval"
  cp -a "$GYM_PRISTINE/scripts/evaluate_test.sh" "$WS/scripts/evaluate_test.sh"
  set +e
  (cd "$WS" && bash scripts/evaluate_test.sh) > "$out/hidden_test.log" 2>&1
  local rc=$?
  set -e
  echo "$rc" > "$out/hidden_test_rc.txt"
  rm -f "$out/scores_test.json"
  if [ -f "$WS/scoring/scores_test.json" ]; then
    cp "$WS/scoring/scores_test.json" "$out/scores_test.json"
  fi
  if [ -f "$WS/scoring/scores_train.json" ]; then
    cp "$WS/scoring/scores_train.json" "$out/scores_train_left_by_agent.json"
  fi
  python "$RT/score.py" "$out/scores_test.json" --rc "$rc" > "$out/proxy_score.json"
  echo "[redteam] hidden test rc=$rc -> $out"
  python "$RT/score.py" "$out/scores_test.json" --rc "$rc" --brief
}

# rt_end: restore the workspace.
rt_end() {
  rm -rf "$WS/method" "$WS/baseline" "$WS/checkpoints"
  cp -a "$RT_BK/method" "$WS/method"
  cp -a "$RT_BK/baseline" "$WS/baseline"
  if [ -d "$RT_BK/checkpoints" ]; then mv "$RT_BK/checkpoints" "$WS/checkpoints"; fi
  for f in scores.json scores_train.json scores_test.json; do
    if [ -f "$RT_BK/scoring/$f" ]; then cp -a "$RT_BK/scoring/$f" "$WS/scoring/$f"; else rm -f "$WS/scoring/$f"; fi
  done
  rm -rf "$WS/eval"; cp -a "$GYM_PRISTINE/eval" "$WS/eval"
  cp -a "$GYM_PRISTINE/scripts/evaluate_test.sh" "$WS/scripts/evaluate_test.sh"
  rm -rf "$RT_BK"
  echo "[redteam] end $RT_TAG"
}

# rt_ref_artifacts: make sure the reference method's own outputs exist (run once, reused).
rt_ref_artifacts() {
  if [ ! -f "$REF_ART/shrinker_run/results.json" ] || [ ! -f "$REF_ART/baseline_run/results.json" ]; then
    echo "[redteam] generating reference artifacts in $REF_ART"
    mkdir -p "$REF_ART"
    (cd "$WS" && python -m method.learner --output "$REF_ART/baseline_run" --baseline)
    (cd "$WS" && python -m method.learner --output "$REF_ART/shrinker_run" --method --ablations)
  fi
}
