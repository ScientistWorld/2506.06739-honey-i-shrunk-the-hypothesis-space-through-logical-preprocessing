#!/bin/bash
# Clearly weaker variant: shrinker budget cut from 10 s to 1 s, so it finds
# fewer pointless rules and the generator admits more candidates.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/variant_weaker_shrinker_1s
rt_begin variant_weaker_shrinker_1s
sed -i 's/cached_shrinker(3, 6, 1000, 10.0)/cached_shrinker(3, 6, 1000, 1.0)/' method/learner.py
grep -q 'cached_shrinker(3, 6, 1000, 1.0)' method/learner.py
python -m method.learner --output checkpoints/baseline_run --baseline
python -m method.learner --output checkpoints/shrinker_run --method --ablations
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
