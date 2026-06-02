"""Held-out test-slice evaluator for learner result artifacts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean


ACCURACY_FIELD = "test_balanced_accuracy"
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


def row_accuracy(row: dict) -> float:
    if ACCURACY_FIELD not in row:
        raise KeyError(f"result row is missing {ACCURACY_FIELD!r}: {row.get('method')} {row.get('task')}")
    return row[ACCURACY_FIELD]


def aggregate(runs: list[dict]) -> dict:
    grouped: dict[tuple[str, str], list[dict]] = {}
    for row in runs:
        grouped.setdefault((row["task"], row["method"]), []).append(row)

    experiments: dict[str, dict] = {name: {"results": {}} for name in EXPERIMENT_NAMES}
    for (task, method), rows in sorted(grouped.items()):
        name = f"{method}_{task}"
        avg_considered = mean(r["candidate_rules_considered"] for r in rows)
        avg_admitted = mean(r["candidate_rules_admitted"] for r in rows)
        avg_pruned = mean(r["candidate_rules_pruned"] for r in rows)
        avg_acc = mean(row_accuracy(r) for r in rows)
        avg_size = mean(r["hypothesis_size"] for r in rows)
        if method not in ABLATION_METHODS:
            experiments["core_search_reduction"]["results"][name] = {
                "balanced_accuracy": avg_acc,
                "candidate_rules_considered": avg_considered,
                "candidate_rules_admitted": avg_admitted,
                "candidate_rules_pruned": avg_pruned,
                "hypothesis_size": avg_size,
            }
            experiments["accuracy_preservation"]["results"][name] = {
                "balanced_accuracy": avg_acc,
                "candidate_rules_considered": avg_considered,
                "candidate_rules_admitted": avg_admitted,
                "hypothesis_size": avg_size,
            }
        if method in ABLATION_METHODS:
            experiments["rule_type_ablation"]["results"][name] = {
                "balanced_accuracy": avg_acc,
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
