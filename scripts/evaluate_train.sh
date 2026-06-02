#!/bin/bash
# Evaluate the visible train slice using checkpoint result artifacts.

set -e

cd /home/user

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  mapfile -t artifacts < <(find checkpoints -mindepth 2 -maxdepth 2 -name results.json -printf '%h\n' | sort)
  if [ "${#artifacts[@]}" -eq 0 ]; then
    echo "No checkpoint result artifacts found under checkpoints/*/results.json" >&2
    exit 1
  fi
  set -- "${artifacts[@]}"
fi

python -m eval.train.evaluate_outputs "$@" --output scoring/scores_train.json
