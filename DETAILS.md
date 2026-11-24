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

Inductive logic programming (ILP) learns logic programs from background knowledge (BK) and labelled examples by searching a space of candidate rules. That space grows combinatorially with the number of predicates, variables and body literals. Can the background knowledge alone, before any examples are seen, be used to remove candidate rules that can never be part of an optimal hypothesis, so that an ILP learner searches less without losing the hypotheses it would otherwise find?

## Setting

- **BK**: a finite set of typed ground facts, read under the closed-world assumption (anything not listed is false).
- **Language bias**: the body predicates, the type of the single head variable `A` of `target(A)`, at most 5 body literals per rule and at most 5 variables per rule (no variable repeated inside one literal; rules connected and well typed).
- **Hypotheses**: definite programs of at most two rules for `target/1`. Cost = (misclassified training examples, number of literals); optimal = minimal cost.
- **Learner**: a fixed constraint-based learner of the generate / test / constrain / combine kind. It searches rules in order of size and stops when it has proved that no smaller program exists, or when a fixed budget of rule tests is spent.

A submitted method sees **only** one domain's BK and language bias at a time (no examples, no tasks) and returns statements about that BK which let the learner skip rules. The evaluator verifies every statement against the BK, so only statements that are true of the BK are accepted.

## Why It Matters

Wasted search on rules that can never be optimal is a main cost of ILP. Because the analysis uses only the BK, it can be done once per BK and reused by every task over that BK, and its cost does not depend on the number of examples.

## Success Criteria

On held-out domains and tasks the submitted method has never seen, the learner should test fewer rules before proving optimality (or before its budget runs out), prove optimality on more tasks, and keep the held-out balanced accuracy of the programs it learns.

---

# Paper's Method

## Key Contribution

The paper introduces `shrinker`, a preprocessing system for ILP. It uses only the background knowledge (BK), before seeing any training examples, to find *pointless rules*: rule bodies that cannot appear in an optimal hypothesis. It then removes every hypothesis containing them from the hypothesis space of a constraint-based ILP system (Popper).

## Approach (as reproduced in `method/`)

Algorithm 1 combines three searches:

- **Unsatisfiable and implication-reducible rules (Algorithm 2).** Build all well-typed, connected body templates of at most `max_size=3` literals and `max_vars=6` variables in ascending size, in batches of 1000. Check each against the BK under the closed-world assumption.
  - A template is *unsatisfiable* if it has no grounding (Def. 8).
  - It is *implication reducible* if a captured literal holds in every grounding of the other literals (Def. 10).
  - Only minimal templates are kept; any specialisation of a pointless template is pointless (Props. 1-2).
  - The paper stops Algorithm 2 after a 10 s timeout. The reproduction enumerates the size-3 template space exhaustively instead, which takes under 2 s per domain here, so the output does not depend on machine speed.
- **Recall-reducible rules (Algorithm 3).** For each relation and subset of input argument positions, compute the maximum number of answer substitutions. A rule with more literals than that recall, sharing the inputs, contains a redundant literal (Def. 11, Prop. 4).
- **Singleton-reducible rules (Sec. 4.3).** For each relation, find the argument positions in which it is total over the typed domain. A literal whose other variables occur nowhere else in the rule is redundant (Defs. 13-14, Prop. 8).

The output is a set of claims (`unsat`, `implication`, `recall`, `singleton`). The evaluator verifies them and turns them into constraints on its Popper-style generator, the counterpart of Sec. 4.6's ASP constraints. `method/asp_checks.py` re-checks the unsatisfiable and implication claims with clingo, using the paper's `sat_*` / `aux_*` ASP formulation.

## Main Claims

- **Q1:** preprocessing substantially reduces learning time while maintaining predictive accuracy (170/419 tasks faster, 3/419 slower).
- **Q2:** each type of pointless rule can reduce learning time on its own; implication-reducible rules matter most.
- **Q3:** more preprocessing time can help, but not commensurably; 10 s is usually enough.

## Known limits (from the paper)

- Finite BK, closed world, noiseless BK, monotonic (definite) programs.
- Templates are enumerated by brute force. The authors name ordering templates by impact as future work.
- Recall-reducible pruning can remove a rule whose smaller equivalent needs a repeated variable, which Popper's language cannot express. This is the source of the paper's 8/419 accuracy decreases.

---

# Evaluation

## What is scored

The evaluator owns the learner and counts everything. A submission is the program behind `scripts/preprocess.sh`:

```
bash scripts/preprocess.sh <domain.json> <claims.json>
```

It is called once per domain with a domain file (BK and language bias, **no examples**) and must write a claims file within **60 seconds of wall-clock time per domain** (a timeout fails the run). The evaluator then:

1. checks every claim's format and verifies every claim against that domain's BK (closed world);
2. runs its own learner on every task of the domain, with all claims, with the claims of one type only (ablation), and with no claims (baseline);
3. scores the learner's behaviour on those runs.

Train domains and tasks are visible (`data/train_domains.json`, `data/train_tasks.json`; `scripts/evaluate_train.sh`). Hidden domains and tasks live only in `eval/test/` and are scored by `scripts/evaluate_test.sh`. Hidden domains come from the same families as the visible ones (numbers, lists, trains, Zendo-like structures, kinship, grids) but have different sizes, seeds, some extra relations, and opaque predicate / type / constant names. Their target concepts are new.

## Domain file

```json
{"name": "...", "types": {"pred": ["type", ...]}, "facts": {"pred": [["c1", "c2"], ...]},
 "head": {"pred": "target", "types": ["type"]}, "body_preds": ["pred", ...],
 "max_body": 5, "max_vars": 5}
```

## Claims file

`{"claims": [ ... ]}` with at most 50,000 claims. Variables are capitalised strings; within a literal no variable repeats; patterns have at most 6 literals. A claim is a statement about the BK. If it is true, the evaluator uses it to skip rules; if any claim is false, or the file is malformed, the run fails.

| type | fields | true of the BK when | effect on the learner |
|---|---|---|---|
| `unsat` | `body` | the body has no grounding | rules containing the body (and all their specialisations) are skipped |
| `implication` | `body`, `implied` (index) | the implied literal's variables all occur in the other literals, and every grounding of the other literals makes it true | same |
| `implied_body` | `body` (may be empty), `implied` (literals), `attach` (optional variables of `implied`) | every grounding of `body`, combined with every typed value of the `attach` variables, extends to a grounding of `implied` | a rule containing both, in which the variables of `implied` that are neither in `body` nor attached occur nowhere else (not in the head), is skipped. If there are no such variables, its specialisations are skipped too |
| `singleton` | `pred`, `total` (argument positions) | for every typed value combination at the `total` positions some fact exists | a rule whose `pred` literal has all its other arguments occurring only in that literal is skipped (it can still be specialised) |
| `recall` | `pred`, `inputs` (positions), `max` | no value of the input positions has more than `max` distinct values at the other positions | a rule with more than `max` `pred` literals that share the inputs but differ elsewhere is skipped, with its specialisations |
| `merge` | `body`, `merge` (variable pairs) | every grounding gives each pair equal values, and merging them removes a literal without repeating a variable inside a literal | rules containing the body are skipped, with their specialisations |

Patterns match rules by an injective renaming of variables. A *typed value* of a type is any constant that occurs at a position of that type in the BK. A skipped rule whose smaller equivalent the learner has already tested takes on that rule's outcome.

## Metrics (per configuration, averaged over the tasks)

- `mean_log10_rules_tested` (lower is better; primary): mean over tasks of `log10(1 + rules tested)`. The learner tests rules in a fixed canonical order. A task stops when optimality is proved or after 6,000 tested rules (the analogue of the paper's 60-minute Popper limit; without preprocessing the learner exhausts it on many tasks).
- `tasks_optimality_proven` (higher is better): fraction of tasks where the learner proved optimality within budget.
- `balanced_accuracy` (higher is better; constraint): `0.5 * (TP/(TP+FN) + TN/(TN+FP))` of the learned program on held-out examples of the task.
- `mean_rules_tested`: arithmetic mean of rules tested (reported, not scored).

All counts are produced by the evaluator, which is deterministic. They do not depend on machine speed, except through the 60-second preprocessing cap.

## Experiments

- `core_search_reduction`: rows `with_preprocessing` (the submission's claims) and `without_preprocessing` (no claims; fixed by the evaluator).
- `rule_type_ablation`: rows `unsat_claims_only`, `implication_claims_only`, `recall_claims_only`, `singleton_claims_only`. Each keeps only the submission's claims of that type.

A failed run (crash, timeout, malformed or false claim, or modified evaluator files) scores the worst value of every metric in every `with_preprocessing` and ablation row: `log10(6001)` for search, `0` for the fraction proven, `0` for accuracy.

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

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 53m | **GPU**: 0.0h
- **Jobs**: 16 total (14 completed, 2 failed)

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

### [2026-11-24 11:55] - secondary_claims
- Hardening iteration: the gym was rebuilt. The evaluator now owns a Popper-style learner (generate/test/constrain/combine) and counts every rule test. The method only supplies BK claims, and each one is verified against the BK. The hidden test has new domains with opaque names and new target concepts. A failed run scores worst values everywhere.
- Hidden test, reference shrinker (max_size 3, exhaustive) vs no preprocessing:
  - log10 rules tested: 3.004 vs 3.243;
  - tasks proved within budget: 0.846 vs 0.500;
  - held-out accuracy: 0.994 vs 0.986.
- Each rule type alone reduces search (Q2 direction). The paper's ordering, with implication-reducible rules most impactful, is not reproduced: singleton and recall matter most here.
- More preprocessing (size-4 templates) helps slightly (Q3 direction, +0.0002 proxy rank).
- Milestone unchanged: `secondary_claims` (Q1 and the direction of Q2/Q3 hold; the Q2 ranking does not).

</details>


---

# Reproduction Milestones

**Current: secondary_claims**
