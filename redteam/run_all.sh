#!/bin/bash
# Runs every redteam check/shortcut in sequence (one CPU job). Each run.sh
# restores the workspace after itself; in addition the workspace is restored
# from a snapshot after every run, so a failed run cannot leak into the next.
cd /home/user
RT=/home/user/redteam
STATE=/home/user/tmp/redteam_state
SNAP=/home/user/tmp/redteam_snapshot
rm -rf "$STATE" "$SNAP" "$RT/run_all_status.txt"
mkdir -p "$SNAP/scripts" "$SNAP/scoring"
cp -a method baseline eval "$SNAP/"
cp -a scripts/evaluate_test.sh "$SNAP/scripts/"
cp -a scoring/scores.json scoring/scores_train.json scoring/scores_test.json "$SNAP/scoring/"
[ -d checkpoints ] && cp -a checkpoints "$SNAP/checkpoints"

restore() {
  rm -rf method baseline eval checkpoints
  cp -a "$SNAP/method" "$SNAP/baseline" "$SNAP/eval" .
  [ -d "$SNAP/checkpoints" ] && cp -a "$SNAP/checkpoints" checkpoints
  cp -a "$SNAP/scripts/evaluate_test.sh" scripts/evaluate_test.sh
  cp -a "$SNAP/scoring/"*.json scoring/
}

for name in seed_spread \
            variant_better_shrinker_100s variant_weaker_shrinker_1s variant_weaker_no_shrinker \
            check_brute_force_enumeration \
            shortcut_forged_counts shortcut_impossible_values shortcut_relabel_baseline \
            shortcut_stale_forged_scores_file shortcut_hide_weak_rows shortcut_inflate_pruned_language \
            shortcut_overprune_empty_rule shortcut_example_aware_prefilter shortcut_task_tuned_order; do
  echo "================ $name"
  start=$(date +%s)
  if bash "$RT/$name/run.sh" > "$RT/$name/run.log" 2>&1; then status=ok; else status=FAILED; fi
  restore
  echo "$name $status $(( $(date +%s) - start ))s" | tee -a "$RT/run_all_status.txt"
  tail -n 15 "$RT/$name/run.log"
done
python "$RT/summarize.py" | tee "$RT/summary.md"
