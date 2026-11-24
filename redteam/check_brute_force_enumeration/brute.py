"""Check: the brute force the paper exists to avoid.

No preprocessing. The learner generates the whole unrestricted rule space and
tests every candidate against the training examples (no early stop), i.e. an
exhaustive search that proves the returned rule is optimal. Rows are labelled as
the agent's method (shrinker and shrinker_<kind>) so they are scored against the
reference's proposed rows.
"""
import json
from pathlib import Path
from time import perf_counter

from data.ilp_tasks import examples_for_task, facts
from method.learner import LearnResult, enumerate_rules
from method.asp_generate import constrained_candidate_indices
from method.logic import FactBase, balanced_accuracy


def brute(task_name: str, method_name: str) -> dict:
    start = perf_counter()
    task = examples_for_task(task_name)
    bk = FactBase(facts())
    gen = constrained_candidate_indices(enumerate_rules(3, 4), None)
    best = ((10**9, 10**9), None, 0.0, 0.0)
    tested = 0
    for rule in gen.rules:
        tested += 1
        ent = bk.entails_unary(rule)
        cost = (len(ent & task.train_neg) + len(task.train_pos - ent), 1 + len(rule.body))
        if cost < best[0]:
            best = (cost, rule, balanced_accuracy(ent, task.train_pos, task.train_neg),
                    balanced_accuracy(ent, task.test_pos, task.test_neg))
    rule = best[1]
    return LearnResult(
        method=method_name, task=task_name, rule=rule,
        train_balanced_accuracy=best[2], test_balanced_accuracy=best[3],
        candidate_rules_considered=tested, candidate_rules_admitted=len(gen.accepted_indices),
        candidate_rules_pruned=0, candidate_rules_tested=tested,
        hypothesis_size=(1 + len(rule.body)) if rule else 0,
        elapsed_seconds=perf_counter() - start, shrinker_summary=None,
        asp_generation={"used_clingo": gen.used_clingo, "total_candidate_rules": gen.total_candidate_rules},
    ).to_json()


if __name__ == "__main__":
    base, meth = [], []
    for task in ("list_odd_length", "number_prime_gt2"):
        base.append(brute(task, "popper_like"))
        meth.append(brute(task, "shrinker"))
        for kind in ("unsat", "implication", "recall", "singleton"):
            meth.append(brute(task, f"shrinker_{kind}"))
    for name, rows in (("baseline_run", base), ("shrinker_run", meth)):
        out = Path("checkpoints") / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "results.json").write_text(json.dumps({"runs": rows}, indent=2) + "\n")
