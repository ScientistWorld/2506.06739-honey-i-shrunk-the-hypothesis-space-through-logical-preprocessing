# Evaluation

## Metrics

Balanced accuracy is the benefit metric:

`0.5 * (TP / (TP + FN) + TN / (TN + FP))`

The primary search-effort metric is `candidate_rules_considered`, the count of candidate rules admitted by the ASP generator after preprocessing constraints are applied. This replaces wall-clock time because hardware varies across compute nodes. `candidate_rules_pruned` measures how many candidate rules were removed by preprocessing constraints, and `candidate_rules_tested` in the raw artifacts records how many admitted candidates were evaluated before the learner returned a hypothesis. `hypothesis_size` counts the head literal plus body literals and guards against improving search by returning larger or less minimal hypotheses.

## Baselines and Targets

The baseline is the same finite rule-search learner without preprocessing constraints. The target method should match the baseline's balanced accuracy and lower `candidate_rules_considered`.

The paper reports the large-scale target qualitatively and quantitatively: preprocessing decreased learning times on 170 of 419 tasks with a mean decrease of 17 minutes, with no significant predictive-accuracy difference on most tasks. This reproduction uses a small tracked finite benchmark so the environment can be run quickly and repeatedly.

## Evaluation Protocol

Run `scripts/reproduce.sh` to generate baseline and preprocessed learner artifacts. Then run `scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`; evaluation reads only `results.json` artifacts and writes `scoring/scores.json`.
