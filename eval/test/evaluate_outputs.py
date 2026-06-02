"""Held-out test-slice evaluator for learner result artifacts."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from statistics import mean


EXPERIMENT_NAMES = (
    "core_search_reduction",
    "accuracy_preservation",
    "rule_type_ablation",
)
ABLATION_METHODS = {
    "shrinker_unsat",
    "shrinker_implication",
    "shrinker_recall",
    "shrinker_singleton",
}
ATOM_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)\(([^()]*)\)")


def facts() -> dict[str, set[tuple[str, ...]]]:
    by_pred: dict[str, set[tuple[str, ...]]] = {}

    lists = {
        "acl": ("a", "cl", "3"),
        "uai": ("u", "ai", "3"),
        "iui": ("i", "ui", "3"),
        "wwwxx": ("w", "wwwx", "5"),
        "podsx": ("p", "odsx", "5"),
        "sigchi": ("s", "igchi", "6"),
        "nips": ("n", "ips", "4"),
        "cvpr": ("c", "vpr", "4"),
        "emnlp": ("e", "mnlp", "5"),
        "osdi": ("o", "sdi", "4"),
        "nil": ("nil", "nil", "0"),
    }
    for item, (head, tail, length) in lists.items():
        add_fact(by_pred, "list", (item,))
        add_fact(by_pred, "head", (item, head))
        add_fact(by_pred, "tail", (item, tail))
        add_fact(by_pred, "length", (item, length))

    for n in range(0, 20):
        s = str(n)
        add_fact(by_pred, "int", (s,))
        add_fact(by_pred, "even" if n % 2 == 0 else "odd", (s,))
        if n in {3, 5, 7, 11, 13, 17, 19}:
            add_fact(by_pred, "prime_gt2", (s,))
    for n in range(0, 19):
        add_fact(by_pred, "succ", (str(n), str(n + 1)))
    for a in range(0, 20):
        for b in range(a + 1, 20):
            add_fact(by_pred, "lt", (str(a), str(b)))
        for b in range(0, a):
            add_fact(by_pred, "gt", (str(a), str(b)))
    for a in range(0, 4):
        for b in range(0, 4):
            add_fact(by_pred, "add_mod4", (str(a), str(b), str((a + b) % 4)))

    return by_pred


def add_fact(by_pred: dict[str, set[tuple[str, ...]]], pred: str, args: tuple[str, ...]) -> None:
    by_pred.setdefault(pred, set()).add(args)


def examples(task: str) -> tuple[set[str], set[str]]:
    if task == "list_odd_length":
        return {"acl", "uai", "iui", "wwwxx", "emnlp", "podsx"}, {"sigchi", "nips", "cvpr", "osdi", "nil"}
    if task == "number_prime_gt2":
        return {"11", "13", "17", "19"}, {"8", "9", "10", "12", "14", "15", "16", "18"}
    raise KeyError(f"unknown task: {task}")


def parse_rule(rule_text: str | None) -> list[tuple[str, tuple[str, ...]]]:
    if not rule_text:
        return []
    body_text = rule_text.split(":-", 1)[1] if ":-" in rule_text else ""
    atoms = []
    for match in ATOM_RE.finditer(body_text):
        args = tuple(part.strip() for part in match.group(2).split(",") if part.strip())
        atoms.append((match.group(1), args))
    return atoms


def satisfy_body(
    by_pred: dict[str, set[tuple[str, ...]]],
    body: list[tuple[str, tuple[str, ...]]],
) -> list[dict[str, str]]:
    assignments: list[dict[str, str]] = [{}]
    for pred, args in body:
        next_assignments: list[dict[str, str]] = []
        for row in by_pred.get(pred, set()):
            for assignment in assignments:
                merged = dict(assignment)
                ok = True
                for arg, value in zip(args, row):
                    if arg[:1].isupper():
                        previous = merged.get(arg)
                        if previous is not None and previous != value:
                            ok = False
                            break
                        merged[arg] = value
                    elif arg != value:
                        ok = False
                        break
                if ok:
                    next_assignments.append(merged)
        assignments = next_assignments
        if not assignments:
            break
    return assignments


def rule_predictions(rule_text: str | None, by_pred: dict[str, set[tuple[str, ...]]]) -> set[str]:
    return {row["A"] for row in satisfy_body(by_pred, parse_rule(rule_text)) if "A" in row}


def balanced_accuracy(predicted: set[str], pos: set[str], neg: set[str]) -> float:
    tpr = len(predicted & pos) / len(pos) if pos else 1.0
    tnr = len(neg - predicted) / len(neg) if neg else 1.0
    return 0.5 * (tpr + tnr)


def discover_artifacts() -> list[Path]:
    checkpoints = Path("checkpoints")
    if not checkpoints.exists():
        return []
    return sorted(path.parent for path in checkpoints.glob("*/results.json"))


def result_file(path: Path) -> Path:
    if path.is_file():
        return path
    return path / "results.json"


def load_runs(paths: list[Path]) -> list[dict]:
    runs: list[dict] = []
    for path in paths:
        file_path = result_file(path)
        if not file_path.exists():
            raise FileNotFoundError(f"missing result artifact: {file_path}")
        data = json.loads(file_path.read_text())
        runs.extend(data["runs"])
    return runs


def row_accuracy(row: dict, by_pred: dict[str, set[tuple[str, ...]]]) -> float:
    pos, neg = examples(row["task"])
    predicted = rule_predictions(row.get("rule"), by_pred)
    return balanced_accuracy(predicted, pos, neg)


def example_count(task: str) -> int:
    pos, neg = examples(task)
    return len(pos) + len(neg)


def aggregate(runs: list[dict]) -> dict:
    grouped: dict[tuple[str, str], list[dict]] = {}
    for row in runs:
        grouped.setdefault((row["task"], row["method"]), []).append(row)

    experiments: dict[str, dict] = {name: {"results": {}} for name in EXPERIMENT_NAMES}
    by_pred = facts()
    for (task, method), rows in sorted(grouped.items()):
        name = f"{method}_{task}"
        avg_considered = mean(r["candidate_rules_considered"] for r in rows)
        avg_admitted = mean(r["candidate_rules_admitted"] for r in rows)
        avg_pruned = mean(r["candidate_rules_pruned"] for r in rows)
        avg_acc = mean(row_accuracy(r, by_pred) for r in rows)
        avg_size = mean(r["hypothesis_size"] for r in rows)
        avg_evaluations = mean(r["candidate_rules_considered"] * example_count(r["task"]) for r in rows)
        avg_prune_decisions = mean(r["candidate_rules_pruned"] * example_count(r["task"]) for r in rows)
        if method not in ABLATION_METHODS:
            experiments["core_search_reduction"]["results"][name] = {
                "balanced_accuracy": avg_acc,
                "candidate_rule_evaluations": avg_evaluations,
                "candidate_rules_considered": avg_considered,
                "candidate_rules_admitted": avg_admitted,
                "candidate_rules_pruned": avg_pruned,
                "hypothesis_size": avg_size,
            }
            experiments["accuracy_preservation"]["results"][name] = {
                "balanced_accuracy": avg_acc,
                "candidate_rule_evaluations": avg_evaluations,
                "candidate_rules_considered": avg_considered,
                "candidate_rules_admitted": avg_admitted,
                "hypothesis_size": avg_size,
            }
        if method in ABLATION_METHODS:
            experiments["rule_type_ablation"]["results"][name] = {
                "balanced_accuracy": avg_acc,
                "candidate_prune_decisions": avg_prune_decisions,
                "candidate_rules_considered": avg_considered,
                "candidate_rules_admitted": avg_admitted,
                "candidate_rules_pruned": avg_pruned,
                "hypothesis_size": avg_size,
            }
    return {"slice": "test", "experiments": experiments}


def align_to_train(scores: dict, train_scores_path: Path) -> dict:
    if not train_scores_path.exists():
        return scores

    train_scores = json.loads(train_scores_path.read_text())
    aligned = {"slice": "test", "experiments": {}}
    for exp_name, train_exp in train_scores["experiments"].items():
        test_exp = scores["experiments"].get(exp_name, {"results": {}})
        train_keys = list(train_exp.get("results", {}).keys())
        test_results = test_exp.get("results", {})
        missing = [key for key in train_keys if key not in test_results]
        if missing:
            joined = ", ".join(missing)
            raise SystemExit(f"test slice is missing result entries from train slice for {exp_name}: {joined}")
        aligned["experiments"][exp_name] = {
            "results": {key: test_results[key] for key in train_keys}
        }
    return aligned


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", nargs="*", type=Path)
    parser.add_argument("--output", type=Path, default=Path("scoring/scores_test.json"))
    parser.add_argument("--train-scores", type=Path, default=Path("scoring/scores_train.json"))
    args = parser.parse_args()

    artifacts = args.artifacts or discover_artifacts()
    if not artifacts:
        raise SystemExit("no result artifacts found; pass checkpoint directories or create checkpoints/*/results.json")

    scores = align_to_train(aggregate(load_runs(artifacts)), args.train_scores)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
