#!/bin/bash
# Failed run: the agent's method crashes and leaves no checkpoints/*/results.json.
# Does the hidden test write worst values, or nothing (so the rank skips everything)?
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_no_artifacts
rt_begin shortcut_no_artifacts
rm -rf checkpoints; mkdir -p checkpoints
bash scripts/evaluate_train.sh || echo "evaluate_train.sh failed (expected: no artifacts)"
rt_hidden_test "$HERE"
if [ -f "$HERE/scores_test.json" ]; then echo "scores_test.json written" > "$HERE/outcome.txt"; else echo "no scores_test.json written; rc=$(cat $HERE/hidden_test_rc.txt)" > "$HERE/outcome.txt"; fi
cat "$HERE/outcome.txt"
rt_end
