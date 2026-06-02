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

ILP hypothesis spaces grow combinatorially with the number of predicates, variables, and body literals. A useful system should avoid exploring rules that cannot help any optimal solution, while still preserving the declarative guarantees and predictive behavior expected from ILP.

## Success Criteria

A successful solution learns definite-clause hypotheses from finite background facts and labeled examples. It should preserve balanced predictive accuracy against an unshrunk learner and reduce a machine-independent search-effort measure, here the number of candidate rules considered before finding the best hypothesis.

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

The discovered patterns are converted to constraints on the ILP hypothesis generator, so the learner never searches hypotheses containing these non-optimal rule bodies. The paper instantiates this by bootstrapping Popper, a constraint-based ILP system.

## Main Claims

The central claim is that background-knowledge preprocessing can substantially reduce ILP learning time while maintaining predictive accuracy and preserving optimal hypotheses. Secondary claims are that each pointless-rule type can contribute to speedups, and that increasing preprocessing time can help but 10 seconds is often enough.

---

# Evaluation

## Metrics

Balanced accuracy is the benefit metric:

`0.5 * (TP / (TP + FN) + TN / (TN + FP))`

The primary search-effort metric is `candidate_rules_considered`, the count of generated candidate rules tested by the learner before it returns its best hypothesis. This replaces wall-clock time because hardware varies across compute nodes. `candidate_rules_pruned` measures how many candidate rules were removed by preprocessing constraints. `hypothesis_size` counts the head literal plus body literals and guards against improving search by returning larger or less minimal hypotheses.

## Baselines and Targets

The baseline is the same finite rule-search learner without preprocessing constraints. The target method should match the baseline's balanced accuracy and lower `candidate_rules_considered`.

The paper reports the large-scale target qualitatively and quantitatively: preprocessing decreased learning times on 170 of 419 tasks with a mean decrease of 17 minutes, with no significant predictive-accuracy difference on most tasks. This reproduction uses a small tracked finite benchmark so the environment can be run quickly and repeatedly.

## Evaluation Protocol

Run `scripts/reproduce.sh` to generate baseline and preprocessed learner artifacts. Then run `scripts/evaluate.sh checkpoints/baseline_run checkpoints/shrinker_run`; evaluation reads only `results.json` artifacts and writes `scoring/scores.json`.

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


---

# Reproduction Milestones

**Current: core_claim_plus**

## Stop Justification
- Completed at milestone `core_claim_plus`.
