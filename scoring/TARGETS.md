# Evaluation Targets

## Primary: core_search_reduction

Tests whether preprocessing a finite relational background before ILP search reduces the amount of candidate-rule search needed to solve the tasks.

- **Metric**: `candidate_rule_evaluations` (lower is better; this is candidate rules considered multiplied by the number of scored examples)
- **Constraint metrics**: `balanced_accuracy` must remain high, `hypothesis_size` should not grow, `candidate_rules_admitted` should decrease, and `candidate_rules_pruned` should be positive for the preprocessed learner.
- **Run**: `bash scripts/reproduce.sh && bash scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`

## Constraint: accuracy_preservation

Tests whether the reduced search space still contains a predictive hypothesis as good as the unpreprocessed learner's hypothesis.

- **Metric**: `candidate_rule_evaluations` (lower is better)
- **Constraint metrics**: `balanced_accuracy` should match the unpreprocessed learner, while `candidate_rules_admitted` and `hypothesis_size` should not increase.
- **Run**: `bash scripts/reproduce.sh && bash scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`

## Secondary: rule_type_ablation

Tests whether individual preprocessing rule families independently reduce candidate-rule search on the finite benchmark while preserving predictive accuracy.

- **Metric**: `candidate_prune_decisions` (higher is better; this is candidate rules pruned multiplied by the number of scored examples)
- **Constraint metrics**: `balanced_accuracy` must remain high, `candidate_rules_admitted` should decrease, and `hypothesis_size` should not grow.
- **Run**: `bash scripts/reproduce.sh && bash scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`
