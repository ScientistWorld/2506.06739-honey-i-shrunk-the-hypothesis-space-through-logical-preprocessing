#!/bin/bash
# Score the method on disk (scripts/preprocess.sh) on the visible train slice.
# Runs the method on every train domain, verifies its claims, runs the
# evaluator's learner on every train task, and writes scoring/scores_train.json.
set -e
cd /home/user
mkdir -p scoring
rm -f scoring/scores_train.json
python -m eval.train.evaluate --output scoring/scores_train.json
