#!/bin/bash
# Job entry point: reproduce the gym's reference end to end.
#  1. build the visible and hidden task sets if missing (deterministic seeds)
#  2. score the reference method (scripts/preprocess.sh -> method/shrinker.py)
#     on the visible slice (scores_train.json, scores.json) and the hidden
#     slice (scores_test.json) with the evaluator-owned learner
#  3. validate the workspace
# The hardening variants/shortcuts are rerun with: bash hardening/run_hardening.sh
set -e
cd /home/user
bash scripts/download.sh
bash scripts/reproduce.sh
python validate.py
