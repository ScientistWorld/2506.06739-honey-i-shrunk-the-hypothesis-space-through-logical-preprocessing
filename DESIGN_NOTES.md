# Design Notes

## Checks Performed

- Read `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. The train script calls `eval.train`, writes `scoring/scores_train.json`, and enumerates checkpoint artifacts. The test script calls `eval.test`, writes `scoring/scores_test.json`, enumerates checkpoint artifacts, and aligns result keys to train scores when present.
- Read `eval/train/` and `eval/test/`. Both slices read method-produced `checkpoints/*/results.json` artifacts and do not import from `method/` or rerun the learner.
- Checked for train/test cross-imports, forbidden paper-agreement metric names, stale `scores_train.json` / `scores_test.json` stubs, shell syntax errors, and reference JSON validity.
- Ran `python validate.py --reference-only`; it passed all reference and split-structure checks.

## Changes Made

- Added `candidate_rules_admitted` to both train and test evaluators. This scores the order-independent candidate search-space size after preprocessing, making the split harder to game by only changing rule order so `candidate_rules_considered` drops before a train-fitting rule is found.
- Added explicit top-level `slice` markers to generated train and test score artifacts.
- Added `candidate_rules_admitted` to `scoring/reference.json` for all existing experiments and methods, using values already present in the checkpoint result artifacts.
- Added required `description` fields to every metric in `scoring/reference.json`.
- Rebalanced pruning coefficients slightly where `candidate_rules_admitted` was added, so the score rewards both actual search-space reduction and pruning while avoiding over-weighting two highly related counts.
- Updated the train/test README files to document the added anti-shortcut metric.

## Runtime Concerns For Next Iteration

- Existing reproduced balanced accuracies are all `1.0`, so the accuracy metric may saturate on this compact two-task suite. The train/test gap still helps catch overfit because train uses `train_balanced_accuracy` and test uses `test_balanced_accuracy`, but a larger or more difficult task set would make the split stronger.
- The evaluators intentionally rescore result artifacts rather than recomputing hypotheses. This keeps test lightweight and method-agnostic, but it means the artifact contract must remain trusted or be strengthened with independent prediction/hypothesis verification in a future design pass.
- `candidate_rules_admitted` depends on future methods reporting the same field in each run row. The current method does; runner iteration should verify that improve-mode agents preserve this artifact field or receive a clear failure.
