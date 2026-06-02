"""Evaluate learner artifacts without importing method code."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean


ABLATION_METHODS = {
    "shrinker_unsat",
    "shrinker_implication",
    "shrinker_recall",
    "shrinker_singleton",
}


def load_runs(paths: list[Path]) -> list[dict]:
    runs: list[dict] = []
    for path in paths:
        data = json.loads((path / "results.json").read_text())
        runs.extend(data["runs"])
    return runs


def discover_artifacts() -> list[Path]:
    checkpoints = Path("checkpoints")
    if not checkpoints.exists():
        return []
    return sorted(path.parent for path in checkpoints.glob("*/results.json"))


def aggregate(runs: list[dict]) -> dict:
    grouped: dict[tuple[str, str], list[dict]] = {}
    for row in runs:
        grouped.setdefault((row["task"], row["method"]), []).append(row)

    experiments: dict[str, dict] = {
        "core_search_reduction": {"results": {}},
        "accuracy_preservation": {"results": {}},
        "rule_type_ablation": {"results": {}},
    }
    for (task, method), rows in grouped.items():
        name = f"{method}_{task}"
        avg_considered = mean(r["candidate_rules_considered"] for r in rows)
        avg_admitted = mean(r["candidate_rules_admitted"] for r in rows)
        avg_pruned = mean(r["candidate_rules_pruned"] for r in rows)
        avg_acc = mean(r["test_balanced_accuracy"] for r in rows)
        avg_size = mean(r["hypothesis_size"] for r in rows)
        avg_evaluations = mean(
            r["candidate_rules_considered"] * _example_count(r["task"]) for r in rows
        )
        avg_prune_decisions = mean(
            r["candidate_rules_pruned"] * _example_count(r["task"]) for r in rows
        )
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
    return {"experiments": experiments}


def _example_count(task: str) -> int:
    if task == "list_odd_length":
        return 9
    if task == "number_prime_gt2":
        return 8
    raise KeyError(f"unknown task: {task}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", nargs="*", type=Path)
    parser.add_argument("--output", type=Path, default=Path("scoring/scores.json"))
    args = parser.parse_args()
    artifacts = args.artifacts or discover_artifacts()
    if not artifacts:
        raise SystemExit("no result artifacts found; pass checkpoint directories or create checkpoints/*/results.json")
    scores = aggregate(load_runs(artifacts))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(scores, indent=2) + "\n")


if __name__ == "__main__":
    main()
