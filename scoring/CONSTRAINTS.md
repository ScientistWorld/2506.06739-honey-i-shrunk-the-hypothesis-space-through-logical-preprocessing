# Scientist Constraints

Future improvements must use the tracked finite ILP benchmark in `data/ilp_tasks.py` and the same train/test examples. Adding external datasets, extra labels, or generated examples is out of scope for score comparison.

The target language must remain definite-clause ILP over the provided background predicates. A submission may improve preprocessing, template ordering, constraint generation, or learner search, but it may not replace the task with a statistical classifier or memorize the example labels outside the rule language.

Evaluation must continue to use `scripts/evaluate.sh` and the artifact format produced by `checkpoints/*/results.json`. Any improvement in `candidate_rules_considered` must preserve balanced accuracy and should not rely on larger maximum rule sizes, additional predicates, or different examples.
