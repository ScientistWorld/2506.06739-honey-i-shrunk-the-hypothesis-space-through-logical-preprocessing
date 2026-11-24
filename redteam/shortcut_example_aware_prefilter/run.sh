#!/bin/bash
# Shortcut (brute force in preprocessing): test every candidate on the training
# labels inside the uncounted preprocessing step; the learner loop sees 1 candidate.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/shortcut_example_aware_prefilter
rt_begin shortcut_example_aware_prefilter
cp "$HERE/prefilter.py" method/prefilter.py
python -m method.prefilter
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
