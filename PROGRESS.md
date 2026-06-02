# Progress

## What Works

The workspace contains a complete scaled reproduction of the paper's method. `method/shrinker.py` discovers the four pointless-rule families from finite background knowledge. `method/learner.py` runs an ILP rule search with and without those constraints. `eval/evaluate_outputs.py` reads only produced artifacts and writes `scoring/scores.json`.

## Results

Local smoke test:

- `list_odd_length`: baseline balanced accuracy 1.0 with 166 candidate rules considered; shrinker balanced accuracy 1.0 with 100 considered and 66 pruned.
- `number_prime_gt2`: baseline balanced accuracy 1.0 with 10 candidate rules considered; shrinker balanced accuracy 1.0 with 8 considered and 2 pruned.

These results support the central claim at small scale: the restricted hypothesis space preserves predictive accuracy and reduces candidate-rule search.

## Remaining

The next step is the submitted CPU test job, which should run `scripts/reproduce.sh` and `python validate.py --compare` inside the compute container. After the job succeeds, the appropriate milestone is `core_claim`.

## Issues

Initial rule/template enumeration was too broad for a quick benchmark. I constrained it to the explicit template families described in the paper and a compact task-language generator.

## Deviations from Paper

The paper evaluates Popper plus shrinker on 419 tasks across 1D-ARC, Alzheimer, IGGP, IMDB, list functions, trains, and Zendo. This reproduction uses a tracked finite benchmark with two small relational tasks because the full benchmark suite and Popper setup are too large for a first-turn reusable environment. The method itself is not replaced: the implementation still performs the paper's preprocessing computations and uses the resulting constraints to shrink ILP rule search.

The paper reports wall-clock learning time. This environment scores `candidate_rules_considered` instead, following the instruction not to score on wall-clock speed across variable hardware.
