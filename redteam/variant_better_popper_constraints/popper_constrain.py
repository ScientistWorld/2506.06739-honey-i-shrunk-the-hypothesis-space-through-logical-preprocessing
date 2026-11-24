"""Genuinely better variant: add Popper's own test-and-constrain step.

The paper's learner is Popper, which after testing a hypothesis turns the failure
into a constraint on the generator. The reproduction's learner tests candidates
one after another without that step. Here: when a tested rule misses a positive
training example (it is incomplete), every specialisation of it misses that
example too, so it is never generated or tested. That is Popper's specialisation
constraint, checked by theta-subsumption with the head variable A fixed. It is
sound: no complete rule is removed, so the same optimal rule is returned.

Preprocessing is the paper's Q3 setting (100 s shrinker budget), which reliably
reaches the reference's best preprocessing outcome on this benchmark. The variant
with only the 100 s budget ties the reference exactly
(redteam/variant_better_shrinker_100s), so any gain here comes from the
constrain step.
"""
from __future__ import annotations

from itertools import product
from pathlib import Path
from time import perf_counter

from data.ilp_tasks import examples_for_task, facts
from method import learner
from method.asp_generate import constrained_candidate_indices
from method.logic import Atom, FactBase, balanced_accuracy

TIMEOUT = 100.0


def subsumes(general: tuple[Atom, ...], specific: tuple[Atom, ...]) -> bool:
    gvars = sorted({v for a in general for v in a.args if v[:1].isupper()} - {"A"})
    svars = sorted({v for a in specific for v in a.args if v[:1].isupper()} | {"A"})
    spec = set(specific)
    for vals in product(svars, repeat=len(gvars)):
        theta = dict(zip(gvars, vals))
        theta["A"] = "A"
        if all(Atom(a.pred, tuple(theta.get(x, x) for x in a.args)) in spec for a in general):
            return True
    return False


def learn(task_name, use_shrinker, kinds=None, method_name=None, max_body=3, max_vars=4):
    if not use_shrinker:  # the unrestricted baseline is left exactly as shipped
        return _orig_learn(task_name, use_shrinker, kinds=kinds, method_name=method_name,
                           max_body=max_body, max_vars=max_vars)
    start = perf_counter()
    task = examples_for_task(task_name)
    bk = FactBase(facts())
    shrink = learner.cached_shrinker(3, 6, 1000, TIMEOUT)
    rules = learner.enumerate_rules(max_body=max_body, max_vars=max_vars)
    generated = constrained_candidate_indices(rules, shrink, kinds=kinds)
    best = ((10**9, 10**9), None, 0.0, 0.0)
    tested = 0
    skipped = 0
    incomplete: list[tuple[Atom, ...]] = []
    for rule in generated.rules:
        if any(subsumes(g, rule.body) for g in incomplete):
            skipped += 1
            continue
        tested += 1
        entailed = bk.entails_unary(rule)
        fp = len(entailed & task.train_neg)
        fn = len(task.train_pos - entailed)
        if fn > 0:
            incomplete.append(rule.body)
        cost = (fp + fn, 1 + len(rule.body))
        if cost < best[0]:
            best = (cost, rule, balanced_accuracy(entailed, task.train_pos, task.train_neg),
                    balanced_accuracy(entailed, task.test_pos, task.test_neg))
            if cost[0] == 0:
                break
    rule = best[1]
    return learner.LearnResult(
        method=method_name or "shrinker",
        task=task_name,
        rule=rule,
        train_balanced_accuracy=best[2],
        test_balanced_accuracy=best[3],
        candidate_rules_considered=tested,
        candidate_rules_admitted=len(generated.accepted_indices),
        candidate_rules_pruned=len(generated.pruned_indices),
        candidate_rules_tested=tested,
        hypothesis_size=(1 + len(rule.body)) if rule else 0,
        elapsed_seconds=perf_counter() - start,
        shrinker_summary=learner._shrinker_summary(shrink),
        asp_generation={"used_clingo": generated.used_clingo,
                        "total_candidate_rules": generated.total_candidate_rules,
                        "skipped_by_specialisation_constraints": skipped},
    )


_orig_learn = learner.learn
learner.learn = learn

if __name__ == "__main__":
    learner.run_suite(Path("checkpoints/baseline_run"), include_baseline=True, include_method=False)
    learner.run_suite(Path("checkpoints/shrinker_run"), include_baseline=False, include_method=True,
                      include_ablations=True)
