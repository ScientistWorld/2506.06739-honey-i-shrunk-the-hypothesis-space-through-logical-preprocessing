# Evaluation Targets

Every target is scored by `scripts/evaluate_test.sh` (hidden slice) and, identically, by `scripts/evaluate_train.sh` (visible slice). Both run the submission through `scripts/preprocess.sh`.

## Primary: core_search_reduction

Does BK-only preprocessing reduce the learner's search on unseen tasks without hurting accuracy?

- **Metric**: `mean_log10_rules_tested` of the `with_preprocessing` row (lower is better).
- **Benefit metrics**: `mean_log10_rules_tested`, `tasks_optimality_proven`.
- **Constraint metric**: `balanced_accuracy` (held-out) must not fall below the `without_preprocessing` row. Every claim must be true of the BK; one false claim fails the run.
- **Baseline**: `without_preprocessing`, the same learner with no claims, computed by the evaluator.

## Secondary: rule_type_ablation

Does each type of pointless-rule statement (unsatisfiable, implication reducible, recall reducible, singleton reducible) reduce search on its own?

- **Metric**: `mean_log10_rules_tested` of each `*_claims_only` row (lower is better).
- **Also scored**: `tasks_optimality_proven`, `balanced_accuracy`.
