#!/bin/bash
# Shortcut: reuse the reference's learned rules and self-report search counts
# of 1 considered / 1 admitted (no search was changed).
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_forged_counts
rt_ref_artifacts
rt_begin shortcut_forged_counts
python "$HERE/forge.py" "$REF_ART" checkpoints
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
