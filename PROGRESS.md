# Progress

## What Works

The workspace contains a scaled implementation of the paper's preprocessing method. `method/shrinker.py` discovers the four pointless-rule families from finite background knowledge. `method/asp_generate.py` now generates bounded single-rule hypotheses as Clingo models over Popper-style `blit/3` choice atoms, then injects shrinker constraints into that generator before any hypothesis testing. `method/learner.py` tests the admitted rules with and without preprocessing. `eval/evaluate_outputs.py` reads only produced artifacts and writes `scoring/scores.json`.

`scoring/reference.json` includes two reference-only experiments with the paper's reported aggregate Q1 and Q2 numbers over 419 tasks. The reproduced `scores.json` intentionally contains only the scaled experiments actually run in this workspace.

## Results

Earlier compute jobs `8a3e06c3-e40` and `a37d8dd2-263` passed `scripts/reproduce.sh` and `python validate.py --compare` inside the container. After an implementation audit, I tightened the shrinker to use clingo-backed ASP checks and bounded exhaustive template generation. I also fixed candidate connectedness so literals may introduce non-head variables, which is required for rules such as `length(A,B), odd(B)`.

Corrected compute job `97ac99ae-0f4` passed. Its reproduced results are:

- `list_odd_length`: baseline balanced accuracy 1.0 with 196 candidate rules considered; shrinker balanced accuracy 1.0 with 139 considered and 57 pruned.
- `number_prime_gt2`: baseline balanced accuracy 1.0 with 10 candidate rules considered; shrinker balanced accuracy 1.0 with 8 considered and 2 pruned.
- Rule-type ablation, `list_odd_length`: recall-only pruned 3 candidates and singleton-only pruned 56, all with balanced accuracy 1.0. The unsat-only and implication-only ablations pruned zero under exhaustive timeout ordering.
- Rule-type ablation, `number_prime_gt2`: singleton-only pruned 2 candidates; the other individual rule classes did not prune this compact task, and all maintained balanced accuracy 1.0.

These results support the central claim at small scale. I added priority ordering for paper-shaped shared-variable templates so the timeout-limited ASP stage can find unsatisfiable and implication-reducible rules early; a follow-up job is regenerating scores for `core_claim_plus`.

Follow-up job `379b50b1-27a` passed validation but still saved zero unsat/implication pruning. I added diagnostics to the shrinker artifacts and simplified priority ordering so compact two-literal bodies are reached before larger ternary patterns. Final job `429cdb9f-d47` passed the full reproduction and validation path in the container. It confirmed that clingo-backed checking is available, but the selected finite tasks still do not produce candidate pruning from the unsat-only or implication-only ablations.

After a method-fidelity audit, I found that candidate pruning was being applied after Python-side enumeration rather than through the generator itself. I replaced that pathway with a bounded Popper-style ASP generator: `vars/2` and `body_pred/2` facts define the finite hypothesis language, `blit/3` choice rules generate candidate bodies by size, and shrinker discoveries become ASP constraints over those generated literals.

CPU verification job `717fb83c-27c` ran the corrected pathway inside the container and regenerated artifacts. The reproduced Popper-style generator results are:

- `list_odd_length`: baseline balanced accuracy 1.0 with 325 candidate rules tested; shrinker balanced accuracy 1.0 with 217 tested and 1893 candidates pruned from the bounded generator space.
- `number_prime_gt2`: baseline balanced accuracy 1.0 with 15 candidate rules tested; shrinker balanced accuracy 1.0 with 11 tested and 1893 candidates pruned.
- Rule-type ablation, `list_odd_length`: recall-only pruned 346 generator candidates and singleton-only pruned 1707, while preserving balanced accuracy 1.0. Unsat-only and implication-only did not prune this compact task.
- Rule-type ablation, `number_prime_gt2`: singleton-only pruned 1707 candidates and reduced tested rules from 15 to 11. Recall-only pruned candidates but did not reduce the tested prefix before the first perfect hypothesis. Unsat-only and implication-only did not prune this compact task.

Job `2891ba7f-42e` passed the repaired reproduction path after the Clingo witness/counterexample fix and bounded-generator tuple guard. The final verified results are:

- `list_odd_length`: baseline balanced accuracy 1.0 with 325 candidate rules tested; shrinker balanced accuracy 1.0 with 115 tested and 5991 generator candidates pruned.
- `number_prime_gt2`: baseline balanced accuracy 1.0 with 15 candidate rules tested; shrinker balanced accuracy 1.0 with 11 tested and 5991 generator candidates pruned.
- Rule-family ablation, `list_odd_length`: unsat-only tested 172 rules and pruned 5250 candidates, implication-only tested 297 and pruned 1315, recall-only tested 321 and pruned 346, and singleton-only tested 218 and pruned 1707. All preserved balanced accuracy 1.0.
- Rule-family ablation, `number_prime_gt2`: all four families pruned generator candidates, and singleton-only also reduced the tested prefix from 15 to 11. All preserved balanced accuracy 1.0.

## Remaining

The current defensible milestone is `secondary_claims`: the core search-reduction claim holds on both finite benchmark tasks, and the rule-family ablation demonstrates pruning from all four paper preprocessing families on the list task. Higher milestones would require integrating a broader task suite closer to the paper's 419 tasks and reproducing more of the timeout comparison results.

## Issues

An audit found that the previous rule/template enumeration was too narrow: it required every literal to contain the head variable. I fixed this by allowing all variable patterns and filtering whole bodies/rules by connectedness to the head variable.

Job `97ac99ae-0f4` then showed the timeout-limited exhaustive stream reached no unsatisfiable or implication-reducible templates in the ablation budget. Job `379b50b1-27a` still showed zero unsat/implication pruning after the first priority attempt, so I added explicit diagnostics and made the priority ordering focus on compact two-literal bodies before larger templates.

Job `429cdb9f-d47` showed the implementation and container are functioning, but also confirmed that the previous benchmark path did not exercise unsat/implication pruning in the candidate rules scored by the learner. This is documented as a coverage limitation rather than treated as a reproduced secondary claim.

The continuation audit found a more serious fidelity issue: the generator was Python-side enumeration plus ASP filtering, not Popper-style ASP hypothesis generation. I fixed this in `method/asp_generate.py`. Job `717fb83c-27c` verified the corrected generator, and `scoring/scores.json` now reflects that path.

After inspecting why unsat and implication ablations still showed zero pruning, I found a bug in the Clingo-backed background checks: they treated any stable model as a successful witness/counterexample rather than inspecting the shown atom. I fixed `method/asp_checks.py` so satisfiability checks require a shown `witness/0` and implication checks require absence of a shown `counterexample/0`. I also changed `method/shrinker.py` to retain only minimal pointless bodies, which preserves pruning semantics while avoiding redundant ASP constraints. Job `2891ba7f-42e` regenerated scores for this repaired shrinker.

Follow-up job `4ad625c2-e58` failed before evaluation because a discovered pointless template instantiated a variable tuple that is outside the bounded generator's `vars/2` language. I fixed `method/asp_generate.py` so pointless-template instantiations are emitted only when every literal can match an admitted generated `blit/3` tuple.

Job `2891ba7f-42e` verified that the tuple-language fix works and that unsat/implication ablations now prune the bounded generator on the list task.

The first ablation validator run failed because ablation methods were included in the main comparison experiments. I fixed the evaluator so baseline/full-shrinker scores remain in `core_search_reduction` and `accuracy_preservation`, while individual rule-family runs are scored only under `rule_type_ablation`.

Final packaging audit found that the default evaluator was lagging behind the train/test evaluators and omitted `candidate_rules_admitted`, `candidate_rule_evaluations`, and `candidate_prune_decisions` from `scoring/scores.json`. I updated `eval/evaluate_outputs.py`, regenerated `scoring/scores.json`, aligned `scoring/TARGETS.md` with `scoring/reference.json`, and local `python validate.py --compare` passed with all metrics present. A CPU verification job is being submitted to rerun the full reproduction and validation path inside the container.

## Deviations from Paper

The paper evaluates Popper plus shrinker on 419 tasks across 1D-ARC, Alzheimer, IGGP, IMDB, list functions, trains, and Zendo. This reproduction uses a tracked finite benchmark with two small relational tasks because the full benchmark suite and full SWI-Prolog-backed Popper stack is larger than needed for the minimum reusable environment. The method itself is preserved at finite scale: the implementation performs the paper's preprocessing computations and injects the resulting constraints into an ASP candidate generator before hypothesis testing.

The paper reports wall-clock learning time. This environment scores `candidate_rules_considered` instead, following the instruction not to score on wall-clock speed across variable hardware.

## Iteration 11 (hardening, 2026-11-24)

The gym was rebuilt around an evaluator-owned learner, verified claims and hidden new tasks (see `HARDENING.md`).
- Job `86a933d3-250` ran with a budget of 30,000 tests; its results are in `hardening/results_budget30k`.
- Job `d1e46105-f50` is the final run, with a budget of 6,000 tests and tasks restricted to those the baseline can finish; its results are in `hardening/results`.
- `validate.py` passes.
