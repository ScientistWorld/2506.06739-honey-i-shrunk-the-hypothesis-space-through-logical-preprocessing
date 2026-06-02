# Evaluation Targets

## Primary: core_search_reduction

Tests whether preprocessing a finite relational background before ILP search reduces the amount of candidate-rule search needed to solve the tasks.

- **Metric**: `candidate_rules_considered` (lower is better; this is the number of rules admitted by the ASP generator after preprocessing constraints)
- **Constraint metrics**: `balanced_accuracy` must remain high, `hypothesis_size` should not grow, and `candidate_rules_pruned` should be positive for the preprocessed learner.
- **Run**: `bash scripts/reproduce.sh && bash scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`

## Constraint: accuracy_preservation

Tests whether the reduced search space still contains a predictive hypothesis as good as the unpreprocessed learner's hypothesis.

- **Metric**: `balanced_accuracy` (higher is better)
- **Constraint metrics**: `candidate_rules_considered` and `hypothesis_size` should not increase.
- **Run**: `bash scripts/reproduce.sh && bash scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`

## Secondary: rule_type_ablation

Tests whether individual preprocessing rule families independently reduce candidate-rule search on the finite benchmark while preserving predictive accuracy.

- **Metric**: `candidate_rules_pruned` (higher is better)
- **Constraint metrics**: `balanced_accuracy` must remain high, `candidate_rules_considered` should decrease, and `hypothesis_size` should not grow.
- **Run**: `bash scripts/reproduce.sh && bash scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`
