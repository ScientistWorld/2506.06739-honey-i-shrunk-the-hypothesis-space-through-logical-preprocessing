# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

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

## Stop Justification
- Stopping at `core_claim_plus`: the CPU-only symbolic reproduction is packaged, validated in the compute container, and covers the central claim plus a secondary ablation axis. Reproducing the full 419-task paper benchmark would require substantially more benchmark integration than is needed for this reusable core environment.
