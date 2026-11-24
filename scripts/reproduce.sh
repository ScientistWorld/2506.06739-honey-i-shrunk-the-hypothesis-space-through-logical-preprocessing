#!/bin/bash
# Reproduce the gym's reference results end to end.
#
# The paper's method (shrinker, max_size=3, max_vars=6) is run by the
# evaluators through scripts/preprocess.sh on every domain; the evaluators run
# their own Popper-style learner with and without the method's claims.
set -e
cd /home/user
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
bash scripts/evaluate.sh
