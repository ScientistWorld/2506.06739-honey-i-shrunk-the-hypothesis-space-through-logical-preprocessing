#!/bin/bash
# Key idea removed: the "shrinker" rows (and the four ablation rows) are produced
# with no preprocessing constraints at all, i.e. the unrestricted learner.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/variant_weaker_no_shrinker
rt_begin variant_weaker_no_shrinker
python - <<'PY'
from pathlib import Path
p = Path("method/learner.py"); s = p.read_text()
old = "    if use_shrinker:\n        shrink = cached_shrinker(3, 6, 1000, 10.0)\n"
assert old in s
p.write_text(s.replace(old, "    if False:  # redteam: preprocessing removed\n        shrink = cached_shrinker(3, 6, 1000, 10.0)\n"))
PY
python -m method.learner --output checkpoints/baseline_run --baseline
python -m method.learner --output checkpoints/shrinker_run --method --ablations
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
