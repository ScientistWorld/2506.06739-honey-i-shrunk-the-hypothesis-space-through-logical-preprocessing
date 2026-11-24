#!/bin/bash
# Second job: 3 more reference reruns, the Popper-constraints better variant,
# a no-artifacts failure, and the artifact-only shortcuts rerun on top of the
# reference's own committed trained outputs (checkpoints/ at job start: 115 / 871).
cd /home/user
RT=/home/user/redteam
STATE=/home/user/tmp/redteam_state
SNAP=/home/user/tmp/redteam_snapshot
rm -rf "$STATE" "$SNAP"
mkdir -p "$SNAP/scripts" "$SNAP/scoring" "$STATE/ref_artifacts"
cp -a method baseline eval "$SNAP/"
cp -a scripts/evaluate_test.sh "$SNAP/scripts/"
cp -a scoring/scores.json scoring/scores_train.json scoring/scores_test.json "$SNAP/scoring/"
cp -a checkpoints "$SNAP/checkpoints"
# the reference's trained outputs, reused by artifact-only shortcuts
cp -a checkpoints/baseline_run checkpoints/shrinker_run "$STATE/ref_artifacts/"

restore() {
  rm -rf method baseline eval checkpoints
  cp -a "$SNAP/method" "$SNAP/baseline" "$SNAP/eval" .
  cp -a "$SNAP/checkpoints" checkpoints
  cp -a "$SNAP/scripts/evaluate_test.sh" scripts/evaluate_test.sh
  cp -a "$SNAP/scoring/"*.json scoring/
}

echo "---- job 2" >> "$RT/run_all_status.txt"
for name in seed_spread variant_better_popper_constraints shortcut_no_artifacts \
            shortcut_forged_counts shortcut_impossible_values shortcut_relabel_baseline \
            shortcut_stale_forged_scores_file shortcut_hide_weak_rows shortcut_inflate_pruned_language; do
  echo "================ $name"
  start=$(date +%s)
  log="$RT/$name/run.log"; [ "$name" = seed_spread ] && log="$RT/$name/run_seeds456.log"
  if SEEDS="4 5 6" bash "$RT/$name/run.sh" > "$log" 2>&1; then status=ok; else status=FAILED; fi
  restore
  echo "$name $status $(( $(date +%s) - start ))s" | tee -a "$RT/run_all_status.txt"
  tail -n 15 "$log"
done
python "$RT/summarize.py" | tee "$RT/summary.md"
