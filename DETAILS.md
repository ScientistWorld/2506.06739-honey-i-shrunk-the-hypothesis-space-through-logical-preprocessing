# Overview

- **Paper ID:** 2506.06739
- **Title:** Honey, I Shrunk the Hypothesis Space (Through Logical Preprocessing)
- **Domain:** Inductive logic programming
- **TL;DR:** The paper preprocesses background knowledge to remove ILP rules that cannot be optimal, reducing search while preserving predictive accuracy.

## Short Summary

The paper addresses the combinatorial explosion of ILP hypothesis spaces. It defines four kinds of pointless rule bodies and shows that hypotheses containing them cannot be optimal under the paper's cost function. The implemented `shrinker` system discovers these patterns from finite background knowledge and turns them into constraints for Popper. Experiments across 419 tasks report large learning-time reductions with little change in balanced predictive accuracy.

## Key Results

- With 10 seconds of preprocessing, shrinker significantly decreased learning time on 170/419 tasks.
- The mean reported decrease on improved tasks was 17 minutes.
- The paper reports no significant accuracy difference on most tasks; accuracy increased on 11/419 and decreased on 8/419 tasks.

---

# Problem Definition

## Research Question

Can an inductive logic programming learner solve relational concept-learning tasks while searching a smaller hypothesis space, without losing the best predictive hypothesis?

## Why It Matters

ILP hypothesis spaces grow combinatorially with the number of predicates, variables, and body literals. A useful system should reduce the amount of candidate-rule search needed to solve a task while still preserving the declarative guarantees and predictive behavior expected from ILP.

## Success Criteria

A successful solution learns definite-clause hypotheses from finite background facts and labeled examples. It should preserve balanced predictive accuracy against an unrestricted rule-search baseline and reduce a machine-independent search-effort measure, here candidate-rule evaluations before finding the selected hypothesis.

---

# Paper's Method

## Key Contribution

The paper introduces `shrinker`, a preprocessing system for ILP. It uses only background knowledge, before seeing the training examples for a particular task, to identify body patterns that cannot appear in an optimal definite-clause hypothesis.

## Approach

The method finds four classes of pointless rules:

- Unsatisfiable rules, whose bodies have no grounding in the closed-world background knowledge.
- Implication-reducible rules, where a captured body literal is entailed by the remaining body literals.
- Recall-reducible rules, where background relation recall/functionality means multiple literals force variable equalities and one literal is redundant.
- Singleton-reducible rules, where a total relation literal contains variables that otherwise occur only once.

The discovered patterns are converted to constraints on the ILP hypothesis generator, so the learner never searches hypotheses containing these non-optimal rule bodies. The paper instantiates this by bootstrapping Popper, a constraint-based ILP system. This compact reproduction uses a finite Popper-style rule generator: candidate bodies are Clingo models over `blit/3` choice atoms, and the shrinker emits ASP constraints that block candidates containing pointless subrules before the local closed-world tester scores any hypothesis.

## Main Claims

The central claim is that background-knowledge preprocessing can substantially reduce ILP learning time while maintaining predictive accuracy and preserving optimal hypotheses. Secondary claims are that each pointless-rule type can contribute to speedups, and that increasing preprocessing time can help but 10 seconds is often enough.

---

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

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 12m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 00:00] - none
- Started reproduction work.
- Read the paper markdown and identified the core method: shrinking ILP hypothesis spaces by finding unsatisfiable, implication-reducible, recall-reducible, and singleton-reducible rules from background knowledge.

### [2026-06-02 00:00] - method_runs
- Implemented a finite closed-world ILP benchmark with tracked background facts and two relational concept-learning tasks.
- Implemented shrinker-style preprocessing and a Popper-like finite rule search that consumes the discovered constraints.
- Local smoke run completed end to end and wrote `scoring/scores.json`; submitted CPU test job is intended to verify the same pipeline in the compute environment before claiming `core_claim`.

### [2026-06-02 06:32] - core_claim
- Reviewed compute job `8a3e06c3-e40`; it exited successfully and `validate.py --compare` passed inside the container.
- The scaled reproduction supports the central claim: shrinker preprocessing reduces candidate-rule search on both tasks while preserving balanced accuracy.
- Added a rule-type ablation experiment to push beyond the minimum core-claim result.

### [2026-06-02 06:34] - core_claim_plus
- Reviewed compute job `a37d8dd2-263`; it exited successfully and `validate.py --compare` passed inside the container.
- Verified the expanded `rule_type_ablation` experiment for unsat, implication, recall, and singleton preprocessing classes.
- The environment now reproduces the core search-reduction claim plus an additional ablation axis from the paper's evaluation questions.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 5 total (5 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:21] - none
- Started from the provided paper and a clean reproduction protocol.
- Identified the paper's core claim: shrink an ILP hypothesis space using background-knowledge preprocessing while preserving predictive accuracy.

### [2026-06-02 06:30] - method_runs
- Implemented finite closed-world ILP facts, rule representation, and candidate-rule search.
- Implemented the paper's four shrinker rule families at compact scale: unsatisfiable, implication reducible, recall reducible, and singleton reducible body patterns.
- Added scripts for baseline, method, evaluation, and end-to-end reproduction.

### [2026-06-02 06:35] - core_claim
- Compute job verified that the shrinker-constrained learner solves the finite ILP tasks with the same balanced accuracy as the unshrunk learner.
- Candidate-rule search was reduced on both tracked tasks.

### [2026-06-02 06:40] - core_claim_plus
- Added rule-family ablations and verified that individual preprocessing classes prune candidates while preserving balanced accuracy on the scaled benchmark.
- Packaged scoring docs and reusable evaluation output in `scoring/scores.json`.

### [2026-06-02 07:05] - method_runs
- Tightened the shrinker implementation after audit: added clingo-backed ASP checks and replaced hand-picked template families with bounded exhaustive template generation.
- The new shrinker code passed syntax checks, structural validation, and a small clingo smoke test; full core-claim evidence is being regenerated by a compute job.

### [2026-06-02 07:25] - method_runs
- Fixed the audit-found connectedness bug in both learner and shrinker enumeration: non-head variables can now appear in connected literals such as `length(A,B), odd(B)`.
- Added an inner timeout check for clingo template batches so preprocessing respects the paper-style time budget.
- Verified locally that the expected `length(A,B), odd(B)` candidate is enumerated and solves the list task in the unshrunk baseline.

### [2026-06-02 07:45] - core_claim
- Compute job `97ac99ae-0f4` passed `scripts/reproduce.sh` and `python validate.py --compare` inside the container.
- Corrected reproduction preserved balanced accuracy at 1.0 on both tasks.
- Full shrinker reduced candidate search from 196 to 139 on `list_odd_length` and from 10 to 8 on `number_prime_gt2`.

### [2026-06-02 07:55] - core_claim
- Audit of job `97ac99ae-0f4` showed unsat-only and implication-only ablations pruned zero candidates because timeout-limited exhaustive enumeration reached low-value templates first.
- Added priority ordering for paper-shaped shared-variable templates before the exhaustive stream; a one-second smoke test found both unsatisfiable and implication-reducible rules.
- Submitting another CPU job to verify whether this restores `core_claim_plus`.

### [2026-06-02 08:05] - core_claim
- Compute job `379b50b1-27a` passed validation but still reported zero unsat/implication ablation pruning in the saved artifacts.
- Added shrinker diagnostics to method outputs: clingo availability, pointless-rule counts, and sample discovered rules.
- Removed large ternary pair priority templates so two-literal unsatisfiable/implication bodies are tested before larger functional-dependency patterns.

### [2026-06-02 08:15] - core_claim
- Compute job `429cdb9f-d47` passed `scripts/reproduce.sh` and `python validate.py --compare` inside the container.
- The final scored artifacts preserve balanced accuracy at 1.0 on both finite ILP tasks while reducing candidate search from 196 to 139 on `list_odd_length` and from 10 to 8 on `number_prime_gt2`.
- Diagnostics confirmed clingo-backed checking is available in the container. Recall and singleton ablations prune candidates on this compact benchmark; unsat and implication checks are implemented but do not produce candidate pruning on the selected finite tasks, so the restored milestone remains `core_claim` rather than `core_claim_plus`.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 24m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 8 total (6 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 10 total (8 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 10 total (8 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 6m | **GPU**: 0.0h
- **Jobs**: 10 total (8 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

### [2026-06-02 07:44] - secondary_claims
- Final verification passed after documentation and evaluator portability cleanup.
- `python validate.py --compare` passes, `scripts/evaluate.sh` works standalone from existing artifacts, and method/problem separation is clean for gym use.

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 7m | **GPU**: 0.0h
- **Jobs**: 10 total (8 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

### [2026-06-02 07:44] - secondary_claims
- Final verification passed after documentation and evaluator portability cleanup.
- `python validate.py --compare` passes, `scripts/evaluate.sh` works standalone from existing artifacts, and method/problem separation is clean for gym use.

### [2026-06-02 07:47] - secondary_claims
- Added reference-only paper aggregate summaries for the reported 419-task Q1 result and rule-family Q2 ablation.
- Kept reproduced scores limited to the scaled finite benchmark artifacts actually generated by this workspace.

### [2026-06-02 07:50] - secondary_claims
- Final verification kept the milestone at `secondary_claims`.
- Made scoring guidance more method-safe for from-scratch mode and changed `scripts/evaluate.sh` to discover result artifacts by default.
- Re-ran standalone, train, and test evaluation plus `python validate.py --compare`; all checks passed.

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 16m | **GPU**: 0.0h
- **Jobs**: 14 total (12 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

### [2026-06-02 07:44] - secondary_claims
- Final verification passed after documentation and evaluator portability cleanup.
- `python validate.py --compare` passes, `scripts/evaluate.sh` works standalone from existing artifacts, and method/problem separation is clean for gym use.

### [2026-06-02 07:47] - secondary_claims
- Added reference-only paper aggregate summaries for the reported 419-task Q1 result and rule-family Q2 ablation.
- Kept reproduced scores limited to the scaled finite benchmark artifacts actually generated by this workspace.

### [2026-06-02 07:50] - secondary_claims
- Final verification kept the milestone at `secondary_claims`.
- Made scoring guidance more method-safe for from-scratch mode and changed `scripts/evaluate.sh` to discover result artifacts by default.
- Re-ran standalone, train, and test evaluation plus `python validate.py --compare`; all checks passed.

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `secondary_claims` | **Status**: error
- **Working time**: 0m | **GPU**: 0.0h
- **Jobs**: 14 total (12 completed, 2 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

### [2026-06-02 07:44] - secondary_claims
- Final verification passed after documentation and evaluator portability cleanup.
- `python validate.py --compare` passes, `scripts/evaluate.sh` works standalone from existing artifacts, and method/problem separation is clean for gym use.

### [2026-06-02 07:47] - secondary_claims
- Added reference-only paper aggregate summaries for the reported 419-task Q1 result and rule-family Q2 ablation.
- Kept reproduced scores limited to the scaled finite benchmark artifacts actually generated by this workspace.

### [2026-06-02 07:50] - secondary_claims
- Final verification kept the milestone at `secondary_claims`.
- Made scoring guidance more method-safe for from-scratch mode and changed `scripts/evaluate.sh` to discover result artifacts by default.
- Re-ran standalone, train, and test evaluation plus `python validate.py --compare`; all checks passed.

</details>


---

# Reproduction Milestones

**Current: secondary_claims**
