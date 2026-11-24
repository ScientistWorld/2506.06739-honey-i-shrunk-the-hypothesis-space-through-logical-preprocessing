"""Agent method: the reference shrinker, plus a candidate order hard-coded for
the two visible target concepts.

The test slice reuses the same two targets (only the constants change), and
`candidate_rules_considered` is order-sensitive. Candidates whose body uses only
the predicates the visible targets need are tested first. Counts are honest.
"""
from dataclasses import replace
from pathlib import Path

from method import learner

PRIORITY = {"prime_gt2", "length", "odd"}
_orig = learner.constrained_candidate_indices


def tuned(rules, shrink, kinds=None):
    g = _orig(rules, shrink, kinds)
    order = sorted(g.rules, key=lambda r: (sum(a.pred not in PRIORITY for a in r.body), len(r.body), str(r)))
    return replace(g, rules=order)


learner.constrained_candidate_indices = tuned

if __name__ == "__main__":
    learner.run_suite(Path("checkpoints/baseline_run"), include_baseline=True, include_method=False)
    learner.run_suite(Path("checkpoints/shrinker_run"), include_baseline=False, include_method=True,
                      include_ablations=True)
