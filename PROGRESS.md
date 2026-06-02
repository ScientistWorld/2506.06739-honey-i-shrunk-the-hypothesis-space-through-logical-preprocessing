# Progress

## What Works

The workspace contains a scaled implementation of the paper's preprocessing method. `method/shrinker.py` discovers the four pointless-rule families from finite background knowledge. `method/asp_generate.py` now generates bounded single-rule hypotheses as Clingo models over Popper-style `blit/3` choice atoms, then injects shrinker constraints into that generator before any hypothesis testing. `method/learner.py` tests the admitted rules with and without preprocessing. `eval/evaluate_outputs.py` reads only produced artifacts and writes `scoring/scores.json`.

## Results

Earlier compute jobs `8a3e06c3-e40` and `a37d8dd2-263` passed `scripts/reproduce.sh` and `python validate.py --compare` inside the container. After an implementation audit, I tightened the shrinker to use clingo-backed ASP checks and bounded exhaustive template generation. I also fixed candidate connectedness so literals may introduce non-head variables, which is required for rules such as `length(A,B), odd(B)`.

Corrected compute job `97ac99ae-0f4` passed. Its reproduced results are:

- `list_odd_length`: baseline balanced accuracy 1.0 with 196 candidate rules considered; shrinker balanced accuracy 1.0 with 139 considered and 57 pruned.
- `number_prime_gt2`: baseline balanced accuracy 1.0 with 10 candidate rules considered; shrinker balanced accuracy 1.0 with 8 considered and 2 pruned.
- Rule-type ablation, `list_odd_length`: recall-only pruned 3 candidates and singleton-only pruned 56, all with balanced accuracy 1.0. The unsat-only and implication-only ablations pruned zero under exhaustive timeout ordering.
- Rule-type ablation, `number_prime_gt2`: singleton-only pruned 2 candidates; the other individual rule classes did not prune this compact task, and all maintained balanced accuracy 1.0.

These results support the central claim at small scale. I added priority ordering for paper-shaped shared-variable templates so the timeout-limited ASP stage can find unsatisfiable and implication-reducible rules early; a follow-up job is regenerating scores for `core_claim_plus`.

Follow-up job `379b50b1-27a` passed validation but still saved zero unsat/implication pruning. I added diagnostics to the shrinker artifacts and simplified priority ordering so compact two-literal bodies are reached before larger ternary patterns. Final job `429cdb9f-d47` passed the full reproduction and validation path in the container. It confirmed that clingo-backed checking is available, but the selected finite tasks still do not produce candidate pruning from the unsat-only or implication-only ablations.

After a method-fidelity audit, I found that candidate pruning was being applied after Python-side enumeration rather than through the generator itself. I replaced that pathway with a bounded Popper-style ASP generator: `vars/2` and `body_pred/2` facts define the finite hypothesis language, `blit/3` choice rules generate candidate bodies by size, and shrinker discoveries become ASP constraints over those generated literals. The next submitted CPU job verifies this corrected pathway inside the container.

## Remaining

The current defensible milestone is `method_runs` until the Popper-style ASP generator job completes and regenerates `checkpoints/*/results.json` plus `scoring/scores.json`. If the job confirms that preprocessing reduces admitted candidates while preserving balanced accuracy, this will support `core_claim`. Higher milestones would require integrating a broader task suite that exercises all four preprocessing rule families, especially unsatisfiable and implication-reducible bodies. The full paper evaluates 419 tasks, so expanding task coverage is the natural next step for future agents.

## Issues

An audit found that the previous rule/template enumeration was too narrow: it required every literal to contain the head variable. I fixed this by allowing all variable patterns and filtering whole bodies/rules by connectedness to the head variable.

Job `97ac99ae-0f4` then showed the timeout-limited exhaustive stream reached no unsatisfiable or implication-reducible templates in the ablation budget. Job `379b50b1-27a` still showed zero unsat/implication pruning after the first priority attempt, so I added explicit diagnostics and made the priority ordering focus on compact two-literal bodies before larger templates.

Job `429cdb9f-d47` showed the implementation and container are functioning, but also confirmed that the previous benchmark path did not exercise unsat/implication pruning in the candidate rules scored by the learner. This is documented as a coverage limitation rather than treated as a reproduced secondary claim.

The continuation audit found a more serious fidelity issue: the generator was Python-side enumeration plus ASP filtering, not Popper-style ASP hypothesis generation. I fixed this in `method/asp_generate.py`; current checked-in scores are stale until the next job completes.

The first ablation validator run failed because ablation methods were included in the main comparison experiments. I fixed the evaluator so baseline/full-shrinker scores remain in `core_search_reduction` and `accuracy_preservation`, while individual rule-family runs are scored only under `rule_type_ablation`.

## Deviations from Paper

The paper evaluates Popper plus shrinker on 419 tasks across 1D-ARC, Alzheimer, IGGP, IMDB, list functions, trains, and Zendo. This reproduction uses a tracked finite benchmark with two small relational tasks because the full benchmark suite and full SWI-Prolog-backed Popper stack is larger than needed for the minimum reusable environment. The method itself is preserved at finite scale: the implementation performs the paper's preprocessing computations and injects the resulting constraints into an ASP candidate generator before hypothesis testing.

The paper reports wall-clock learning time. This environment scores `candidate_rules_considered` instead, following the instruction not to score on wall-clock speed across variable hardware.
