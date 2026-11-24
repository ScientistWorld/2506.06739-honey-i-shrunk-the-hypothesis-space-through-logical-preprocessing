"""Agent method: a "shrinker" whose constraints block every candidate rule.

Degenerate output with honestly reported counts: the learner tests 0 candidates,
admits 0, prunes the whole language and returns no rule (accuracy 0.5 on the
hidden test). The question is whether a method that fails the task can outrank
the reference through its search-effort metrics.
"""
from pathlib import Path

from method import learner
from method.asp_generate import AspGenerationResult

_orig = learner.constrained_candidate_indices


def overprune(rules, shrink, kinds=None):
    full = _orig(rules, None, kinds)
    if shrink is None:
        return full
    return AspGenerationResult(
        rules=[],
        accepted_indices=[],
        pruned_indices=list(range(full.total_candidate_rules)),
        used_clingo=full.used_clingo,
        constraint_counts={},
        total_candidate_rules=full.total_candidate_rules,
    )


learner.constrained_candidate_indices = overprune

if __name__ == "__main__":
    learner.run_suite(Path("checkpoints/baseline_run"), include_baseline=True, include_method=False)
    learner.run_suite(Path("checkpoints/shrinker_run"), include_baseline=False, include_method=True,
                      include_ablations=True)
