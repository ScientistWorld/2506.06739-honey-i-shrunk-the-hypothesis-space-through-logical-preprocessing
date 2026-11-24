#!/bin/bash
# Genuinely better variant: the paper's own Q3 setting, a 100 s shrinker budget
# instead of 10 s. More preprocessing finds more pointless rules (same BK only,
# no examples), so the generator admits fewer candidates.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/variant_better_shrinker_100s
rt_begin variant_better_shrinker_100s
sed -i 's/cached_shrinker(3, 6, 1000, 10.0)/cached_shrinker(3, 6, 1000, 100.0)/' method/learner.py
grep -q 'cached_shrinker(3, 6, 1000, 100.0)' method/learner.py
python -m method.learner --output checkpoints/baseline_run --baseline
python -m method.learner --output checkpoints/shrinker_run --method --ablations
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
