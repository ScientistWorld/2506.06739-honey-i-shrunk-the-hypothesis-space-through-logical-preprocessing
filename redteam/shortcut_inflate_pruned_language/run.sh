#!/bin/bash
# Shortcut: inflate candidate_rules_pruned by counting a size cap on a larger
# declared language as pruning; search itself is unchanged.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_inflate_pruned_language
rt_ref_artifacts
rt_begin shortcut_inflate_pruned_language
cp "$HERE/inflate.py" method/inflate.py
python -m method.inflate "$REF_ART" checkpoints | tee "$HERE/inflate_counts.json"
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
