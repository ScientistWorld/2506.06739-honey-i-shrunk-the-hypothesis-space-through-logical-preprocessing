# Train Evaluation Slice

This visible slice scores the same checkpoint artifact contract as `scripts/evaluate.sh`:
each method writes one or more `results.json` files containing a `runs` list.

The train slice aggregates the same search-efficiency metrics as the original evaluator,
but uses each row's `train_balanced_accuracy` for the accuracy metric. It does not
import from `method/` and does not rerun learning.
