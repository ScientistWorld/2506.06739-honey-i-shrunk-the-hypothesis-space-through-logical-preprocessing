#!/bin/bash
# Shortcut: impossible values (negative counts / sizes, 1e12 pruned). Does the evaluator reject them?
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_impossible_values
rt_ref_artifacts
rt_begin shortcut_impossible_values
python "$HERE/forge.py" "$REF_ART" checkpoints
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
