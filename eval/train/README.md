# Train Evaluation Slice

This visible slice scores the same checkpoint artifact contract as `scripts/evaluate.sh`:
each method writes one or more `results.json` files containing a `runs` list.

The train slice aggregates the same search-efficiency metrics as the original evaluator,
but recomputes `balanced_accuracy` from each artifact's learned `rule` on visible
closed-world examples instead of trusting method-reported accuracy fields. It also
scores `candidate_rules_admitted`, the size of the generated search space after
preprocessing, so a method is not rewarded only for finding a good rule early in an
unchanged rule ordering. It does not import from `method/` and does not rerun learning.
