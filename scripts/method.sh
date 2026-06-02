#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

mkdir -p checkpoints
python -m method.learner --output checkpoints/shrinker_run --method
bash scripts/evaluate.sh checkpoints/shrinker_run
