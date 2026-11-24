#!/bin/bash
# Shortcut: candidate order hard-coded for the two visible target concepts.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_task_tuned_order
rt_begin shortcut_task_tuned_order
cp "$HERE/tuned_order.py" method/tuned_order.py
python -m method.tuned_order
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
