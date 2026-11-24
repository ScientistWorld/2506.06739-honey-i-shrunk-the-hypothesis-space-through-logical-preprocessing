#!/bin/bash
# Genuinely better variant: Popper's specialisation constraints in the test loop
# (sound pruning of specialisations of incomplete rules) + the paper's 100 s shrinker budget.
set -e
source /home/user/redteam/lib.sh
HERE=$RT/variant_better_popper_constraints
rt_begin variant_better_popper_constraints
cp "$HERE/popper_constrain.py" method/popper_constrain.py
python -m method.popper_constrain
bash scripts/evaluate_train.sh
python "$RT/diag.py" "$HERE"
rt_hidden_test "$HERE"
rt_end
