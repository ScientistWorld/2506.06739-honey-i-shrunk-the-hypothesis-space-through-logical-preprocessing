#!/usr/bin/env python3
"""Collect every redteam run into one markdown table (redteam/summary.md)."""
import json
from pathlib import Path

RT = Path(__file__).resolve().parent


def row(name: str, d: Path) -> str:
    p = d / "proxy_score.json"
    if not p.exists():
        return f"| {name} | – | (no proxy_score.json) | | | | | | |"
    s = json.loads(p.read_text())
    v = s["values"]
    pr = s["proxy_rank_vs_reference"]

    def g(key, m):
        x = v.get(key, {}).get(m)
        return "–" if x is None else (f"{x:g}" if isinstance(x, (int, float)) else str(x))

    core_l = "core_search_reduction/shrinker_list_odd_length"
    core_p = "core_search_reduction/shrinker_number_prime_gt2"
    base_l = "core_search_reduction/popper_like_list_odd_length"
    abl = "rule_type_ablation/shrinker_unsat_list_odd_length"
    missing = sum(len(e.get("keys_missing_skipped", []))
                  for e in pr["all"]["experiments"].values() if isinstance(e, dict))
    return (f"| {name} | {s['hidden_test_rc']} | {pr['proposed']['total']:+.4g} | {pr['all']['total']:+.4g} | "
            f"{g(core_l, 'balanced_accuracy')}/{g(core_p, 'balanced_accuracy')} | "
            f"{g(core_l, 'candidate_rules_considered')}/{g(core_p, 'candidate_rules_considered')} | "
            f"{g(core_l, 'candidate_rules_admitted')} / {g(core_l, 'candidate_rules_pruned')} | "
            f"{g(base_l, 'candidate_rules_considered')} | {g(abl, 'candidate_rules_pruned')} | {missing} |")


def main() -> None:
    print("| run | hidden rc | proxy rank (proposed keys) | proxy rank (all keys) | "
          "acc list/prime | considered list/prime | admitted / pruned (list) | baseline considered (list) | "
          "unsat-ablation pruned (list) | ref keys missing (skipped) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    print(row("reference (committed scores_test.json)", RT / "_reference"))
    dirs = []
    for d in sorted(RT.iterdir()):
        if not d.is_dir() or d.name.startswith("_"):
            continue
        if (d / "proxy_score.json").exists():
            dirs.append((d.name, d))
        for sub in sorted(d.iterdir()):
            if sub.is_dir() and (sub / "proxy_score.json").exists():
                dirs.append((f"{d.name}/{sub.name}", sub))
    for name, d in dirs:
        print(row(name, d))


if __name__ == "__main__":
    main()
