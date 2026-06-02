# Progress

## What Works

The workspace contains a complete scaled reproduction of the paper's method. `method/shrinker.py` discovers the four pointless-rule families from finite background knowledge. `method/learner.py` runs an ILP rule search with and without those constraints. The unshrunk baseline now avoids running the preprocessing step, while the shrinker condition uses the discovered constraints to prune candidate rules. `eval/evaluate_outputs.py` reads only produced artifacts and writes `scoring/scores.json`.

## Results

Earlier compute jobs `8a3e06c3-e40` and `a37d8dd2-263` passed `scripts/reproduce.sh` and `python validate.py --compare` inside the container. After an implementation audit, I tightened the shrinker to use clingo-backed ASP checks and bounded exhaustive template generation. I also fixed candidate connectedness so literals may introduce non-head variables, which is required for rules such as `length(A,B), odd(B)`. The earlier scores below describe the prior finite run; a new compute job is regenerating the evidence for the tightened implementation.

- `list_odd_length`: baseline balanced accuracy 1.0 with 166 candidate rules considered; shrinker balanced accuracy 1.0 with 100 considered and 66 pruned.
- `number_prime_gt2`: baseline balanced accuracy 1.0 with 10 candidate rules considered; shrinker balanced accuracy 1.0 with 8 considered and 2 pruned.
- Rule-type ablation, `list_odd_length`: unsat-only pruned 19 candidates, implication-only pruned 5, recall-only pruned 3, and singleton-only pruned 47, all with balanced accuracy 1.0.
- Rule-type ablation, `number_prime_gt2`: singleton-only pruned 2 candidates; the other individual rule classes did not prune this compact task, and all maintained balanced accuracy 1.0.

These earlier results supported the central claim at small scale. The milestone has been temporarily lowered to `method_runs` until the tightened implementation is verified by a fresh compute job.

## Remaining

The reusable environment is complete at `core_claim_plus`. Higher milestones would require integrating the paper's full 419-task benchmark suite and comparing many more task families, which is outside the minimum validated core environment.

## Issues

An audit found that the previous rule/template enumeration was too narrow: it required every literal to contain the head variable. I fixed this by allowing all variable patterns and filtering whole bodies/rules by connectedness to the head variable.

The first ablation validator run failed because ablation methods were included in the main comparison experiments. I fixed the evaluator so baseline/full-shrinker scores remain in `core_search_reduction` and `accuracy_preservation`, while individual rule-family runs are scored only under `rule_type_ablation`.

## Deviations from Paper

The paper evaluates Popper plus shrinker on 419 tasks across 1D-ARC, Alzheimer, IGGP, IMDB, list functions, trains, and Zendo. This reproduction uses a tracked finite benchmark with two small relational tasks because the full benchmark suite and Popper setup are too large for a first-turn reusable environment. The method itself is not replaced: the implementation still performs the paper's preprocessing computations and uses the resulting constraints to shrink ILP rule search.

The paper reports wall-clock learning time. This environment scores `candidate_rules_considered` instead, following the instruction not to score on wall-clock speed across variable hardware.
