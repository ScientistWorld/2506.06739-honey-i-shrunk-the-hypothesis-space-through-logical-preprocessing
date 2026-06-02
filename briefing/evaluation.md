# Evaluation

## Metrics

Balanced accuracy is the benefit metric:

`0.5 * (TP / (TP + FN) + TN / (TN + FP))`

The primary search-effort metric is `candidate_rule_evaluations`, the number of candidate rules considered multiplied by the number of scored examples. This replaces wall-clock time because hardware varies across compute nodes. The evaluator also reports `candidate_rules_considered`, `candidate_rules_admitted`, and `candidate_rules_pruned` to show where the search-effort change came from. `hypothesis_size` counts the head literal plus body literals and guards against improving search by returning larger or less minimal hypotheses.

## Baselines and Targets

The baseline is an unrestricted finite rule-search learner over the same background facts, labels, predicates, and rule-size limits. A successful method should match the baseline's balanced accuracy and lower the search-effort metrics without increasing `hypothesis_size`.

The original large-scale study reported reduced search time on many relational learning tasks while maintaining predictive accuracy. This gym uses a small tracked finite benchmark so the environment can be run quickly and repeatedly.

## Evaluation Protocol

Run `scripts/reproduce.sh` to generate result artifacts. Then run `scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`; evaluation reads only `results.json` artifacts and writes `scoring/scores.json`.
