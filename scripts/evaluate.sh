#!/bin/bash
# Standard evaluation entry point: scores the method on disk on the visible
# train slice and writes scoring/scores.json (same format as scores_train.json).
# Uses only eval/ and data/; never imports method/.
set -e
cd /home/user
mkdir -p scoring
rm -f scoring/scores.json
python -m eval.train.evaluate --output scoring/scores.json
