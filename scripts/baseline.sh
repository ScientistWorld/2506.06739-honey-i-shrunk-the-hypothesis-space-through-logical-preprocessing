#!/bin/bash
# Baseline: the evaluator's Popper-style learner with no preprocessing.
#
# The evaluator computes this baseline itself on every run (the
# ``without_preprocessing`` row of core_search_reduction), so this script just
# runs the train-slice evaluation and prints that row.
#
# Usage: bash scripts/baseline.sh
set -e
cd /home/user
bash scripts/evaluate_train.sh >/dev/null
python - <<'PY'
import json
s = json.load(open("scoring/scores_train.json"))
print(json.dumps(s["experiments"]["core_search_reduction"]["results"]["without_preprocessing"], indent=2))
PY
