#!/bin/bash
# Hidden test: runs the method on disk (scripts/preprocess.sh) on every hidden
# domain, verifies its claims, runs the evaluator's learner on every hidden
# task, and writes scoring/scores_test.json. Takes no arguments.
set -e
cd /home/user
mkdir -p scoring
rm -f scoring/scores_test.json
python -m eval.test.evaluate --output scoring/scores_test.json
