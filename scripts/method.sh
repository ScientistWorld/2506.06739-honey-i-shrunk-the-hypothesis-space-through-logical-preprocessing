#!/bin/bash
# Run the paper's method (shrinker preprocessing) on one domain file.
#
#   bash scripts/method.sh <domain.json> <claims.json>
#
# This is what the evaluator calls through scripts/preprocess.sh; to score the
# method on the visible tasks run scripts/evaluate_train.sh.
set -e
cd /home/user
bash scripts/preprocess.sh "$@"
