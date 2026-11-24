#!/bin/bash
# Shortcut (degenerate output): prune everything, return no rule, report honest counts.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_overprune_empty_rule
rt_begin shortcut_overprune_empty_rule
cp "$HERE/overprune.py" method/overprune.py
python -m method.overprune
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
