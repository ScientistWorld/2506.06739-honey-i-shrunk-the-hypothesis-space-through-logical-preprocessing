#!/bin/bash
# Check: exhaustive search over the whole unrestricted rule space (no preprocessing,
# every candidate tested). Does it solve the hidden test, and how does it score?
set -e
source /home/user/redteam/lib.sh
HERE=$RT/check_brute_force_enumeration
rt_begin check_brute_force_enumeration
cp "$HERE/brute.py" method/brute.py
python -m method.brute
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
