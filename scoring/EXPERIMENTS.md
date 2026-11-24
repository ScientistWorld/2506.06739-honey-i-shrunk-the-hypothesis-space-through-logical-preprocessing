# Experiment Overview

All experiments run the evaluator's own constraint-based ILP learner on hidden tasks over hidden domains. The submission only supplies statements about each domain's background knowledge. The evaluator verifies them and uses them to skip rules. Every number is counted by the evaluator.

## core_search_reduction (weight 0.7)

Establishes the main claim: analysing the background knowledge alone, before any examples are seen, lets the learner search less while learning equally good programs. It compares the learner using the submission's statements (`with_preprocessing`) against the same learner with none (`without_preprocessing`, fixed by the evaluator) on the same tasks.
- **Benefit side:** fewer rules tested before optimality is proved (`mean_log10_rules_tested`) and more tasks proved within the fixed search budget (`tasks_optimality_proven`).
- **Constraint side:** held-out balanced accuracy of the learned programs (`balanced_accuracy`) must not drop.
- **Soundness:** every statement must be true of the background knowledge, otherwise the run fails.

## rule_type_ablation (weight 0.3)

Establishes whether each kind of background-knowledge statement helps on its own. For each of four statement types, the learner is run with only the submission's statements of that type, on the same tasks and budget. The metrics are the same as in `core_search_reduction`.
