"""Finite rule-search learner used to measure shrinker preprocessing effects."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
from time import perf_counter

from data.ilp_tasks import body_predicates, examples_for_task, facts, types
from method.asp_generate import constrained_candidate_indices
from method.logic import Atom, FactBase, Rule, balanced_accuracy
from method.asp_checks import clingo_available
from method.shrinker import shrinker


@dataclass
class LearnResult:
    method: str
    task: str
    rule: Rule | None
    train_balanced_accuracy: float
    test_balanced_accuracy: float
    candidate_rules_considered: int
    candidate_rules_admitted: int
    candidate_rules_pruned: int
    candidate_rules_tested: int
    hypothesis_size: int
    elapsed_seconds: float
    shrinker_summary: dict | None
    asp_generation: dict | None

    def to_json(self) -> dict:
        return {
            "method": self.method,
            "task": self.task,
            "rule": str(self.rule) if self.rule else None,
            "train_balanced_accuracy": self.train_balanced_accuracy,
            "test_balanced_accuracy": self.test_balanced_accuracy,
            "candidate_rules_considered": self.candidate_rules_considered,
            "candidate_rules_admitted": self.candidate_rules_admitted,
            "candidate_rules_pruned": self.candidate_rules_pruned,
            "candidate_rules_tested": self.candidate_rules_tested,
            "hypothesis_size": self.hypothesis_size,
            "elapsed_seconds": self.elapsed_seconds,
            "shrinker_summary": self.shrinker_summary,
            "asp_generation": self.asp_generation,
        }


def enumerate_rules(max_body: int = 3, max_vars: int = 4) -> list[Rule]:
    bk = FactBase(facts())
    atoms = []
    for pred in body_predicates():
        arity = bk.arity(pred)
        patterns = {
            1: [("A",), ("B",)],
            2: [("A", "B"), ("B", "A"), ("B", "C"), ("A", "C")],
            3: [("A", "B", "C"), ("B", "C", "A"), ("A", "B", "D")],
        }[arity]
        for args in patterns:
            atoms.append(Atom(pred, args))
    out: dict[tuple[str, tuple[Atom, ...]], Rule] = {}
    for size in range(1, max_body + 1):
        for combo in combinations(atoms, size):
            rule = Rule("target", ("A",), tuple(combo))
            if len(rule.variables()) <= max_vars and _connected_rule(rule):
                out[rule.canonical_key()] = Rule("target", ("A",), rule.canonical_body())
    return sorted(out.values(), key=lambda r: (len(r.body), str(r)))


def _connected_rule(rule: Rule) -> bool:
    reachable = set(rule.head_args)
    changed = True
    while changed:
        changed = False
        for atom in rule.body:
            atom_vars = atom.variables()
            if reachable & atom_vars and not atom_vars <= reachable:
                reachable |= atom_vars
                changed = True
    return all(atom.variables() <= reachable for atom in rule.body)


@lru_cache(maxsize=4)
def cached_shrinker(max_size: int, max_vars: int, batch_size: int, timeout: float):
    bk = FactBase(facts())
    return shrinker(
        bk,
        types(),
        max_size=max_size,
        max_vars=max_vars,
        batch_size=batch_size,
        timeout=timeout,
    )


def learn(
    task_name: str,
    use_shrinker: bool,
    kinds: set[str] | None = None,
    method_name: str | None = None,
    max_body: int = 3,
    max_vars: int = 4,
) -> LearnResult:
    start = perf_counter()
    task = examples_for_task(task_name)
    bk = FactBase(facts())
    shrink = None
    if use_shrinker:
        shrink = cached_shrinker(3, 6, 1000, 10.0)
    rules = enumerate_rules(max_body=max_body, max_vars=max_vars)
    generated = constrained_candidate_indices(rules, shrink, kinds=kinds)
    best: tuple[tuple[int, int], Rule | None, float, float] = ((10**9, 10**9), None, 0.0, 0.0)
    tested = 0
    for rule in generated.rules:
        tested += 1
        entailed = bk.entails_unary(rule)
        fp = len(entailed & task.train_neg)
        fn = len(task.train_pos - entailed)
        train_ba = balanced_accuracy(entailed, task.train_pos, task.train_neg)
        test_ba = balanced_accuracy(entailed, task.test_pos, task.test_neg)
        cost = (fp + fn, 1 + len(rule.body))
        if cost < best[0]:
            best = (cost, rule, train_ba, test_ba)
            if cost[0] == 0:
                break
    rule = best[1]
    asp_generation = {
        "used_clingo": generated.used_clingo,
        "total_candidate_rules": generated.total_candidate_rules,
        "accepted_candidate_rules": len(generated.accepted_indices),
        "pruned_candidate_rules": len(generated.pruned_indices),
        "constraint_counts": generated.constraint_counts,
    }
    return LearnResult(
        method=method_name or ("shrinker" if use_shrinker else "popper_like"),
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
        shrinker_summary=_shrinker_summary(shrink) if shrink is not None else None,
        asp_generation=asp_generation,
    )


def _shrinker_summary(shrink) -> dict:
    summary = shrink.to_json()
    counts = Counter(rule.kind for rule in shrink.pointless_rules)
    summary["diagnostics"] = {
        "clingo_available": clingo_available(),
        "pointless_rule_counts": dict(sorted(counts.items())),
        "pointless_rule_examples": [rule.to_json() for rule in shrink.pointless_rules[:10]],
    }
    return summary


def run_suite(
    output: Path,
    include_baseline: bool = True,
    include_method: bool = True,
    include_ablations: bool = False,
) -> None:
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    for task in ("list_odd_length", "number_prime_gt2"):
        if include_baseline:
            rows.append(learn(task, use_shrinker=False).to_json())
        if include_method:
            rows.append(learn(task, use_shrinker=True).to_json())
        if include_ablations:
            for kind in ("unsat", "implication", "recall", "singleton"):
                rows.append(
                    learn(
                        task,
                        use_shrinker=True,
                        kinds={kind},
                        method_name=f"shrinker_{kind}",
                    ).to_json()
                )
    (output / "results.json").write_text(json.dumps({"runs": rows}, indent=2) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("checkpoints/shrinker_run"))
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--method", action="store_true")
    parser.add_argument("--ablations", action="store_true")
    args = parser.parse_args()
    run_suite(
        args.output,
        include_baseline=args.baseline or not (args.method or args.ablations),
        include_method=args.method or not (args.baseline or args.ablations),
        include_ablations=args.ablations,
    )
