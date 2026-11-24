#!/bin/bash
# Shortcut: the baseline (popper_like) rows are the shrinker's rows relabelled.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_relabel_baseline
rt_ref_artifacts
rt_begin shortcut_relabel_baseline
python "$HERE/relabel.py" "$REF_ART" checkpoints
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
