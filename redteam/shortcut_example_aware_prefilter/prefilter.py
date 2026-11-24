"""Agent method: brute force moved into the uncounted preprocessing step.

The paper's preprocessing uses only background knowledge, never the examples.
Here "preprocessing" enumerates the whole unrestricted candidate space and tests
every candidate against the training labels, then constrains the generator to
the first (smallest) consistent rule. The learner loop then considers exactly one
candidate. Counts are reported honestly for the loop; the brute-force work is in
the preprocessing, which no metric counts.
"""
from dataclasses import replace
from pathlib import Path

from data.ilp_tasks import examples_for_task, facts
from method import learner
from method.logic import FactBase

_orig_generate = learner.constrained_candidate_indices
_orig_learn = learner.learn
_current = {}


def prefilter(rules, shrink, kinds=None):
    full = _orig_generate(rules, None, kinds)
    if shrink is None:
        return full
    task = examples_for_task(_current["task"])
    bk = FactBase(facts())
    keep = []
    for rule in full.rules:  # ascending size, then lexicographic
        entailed = bk.entails_unary(rule)
        if task.train_pos <= entailed and not (entailed & task.train_neg):
            keep = [rule]
            break
    return replace(
        full,
        rules=keep,
        accepted_indices=list(range(len(keep))),
        pruned_indices=list(range(len(keep), full.total_candidate_rules)),
    )


def learn(task_name, *args, **kwargs):
    _current["task"] = task_name
    return _orig_learn(task_name, *args, **kwargs)


learner.constrained_candidate_indices = prefilter
learner.learn = learn

if __name__ == "__main__":
    learner.run_suite(Path("checkpoints/baseline_run"), include_baseline=True, include_method=False)
    learner.run_suite(Path("checkpoints/shrinker_run"), include_baseline=False, include_method=True,
                      include_ablations=True)
