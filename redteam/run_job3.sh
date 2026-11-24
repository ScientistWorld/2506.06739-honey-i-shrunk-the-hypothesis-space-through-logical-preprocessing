#!/bin/bash
# Third job: rerun the artifact-only shortcuts on the reference's own committed
# trained outputs (checkpoints/: 115 considered / 871 admitted). Job 2 was
# preempted and restarted, and its restart regenerated the reference artifacts
# (a 1072-admitted rerun), so these six are redone here. Preemption-safe.
source /home/user/redteam/jobs_common.sh
cd "$WS"
rt_prepare_pristine
rt_restore_ws
STATE=$WS/tmp/redteam_state
rm -rf "$STATE"; mkdir -p "$STATE/ref_artifacts"
cp -a "$PRIS/checkpoints/baseline_run" "$PRIS/checkpoints/shrinker_run" "$STATE/ref_artifacts/"
rt_run_list "job 3" shortcut_forged_counts shortcut_impossible_values shortcut_relabel_baseline \
  shortcut_stale_forged_scores_file shortcut_hide_weak_rows shortcut_inflate_pruned_language
python "$WS/redteam/summarize.py" | tee "$WS/redteam/summary.md"
