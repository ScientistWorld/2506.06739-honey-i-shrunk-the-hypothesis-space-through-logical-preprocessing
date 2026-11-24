#!/usr/bin/env python3
"""Proxy of the gym rank for one hidden-test output.

The gym's rank sums, over every scored metric, |coefficient| (from
scoring/reference.json) times the improvement over the reference in the metric's
better direction, weighted by experiment, and skips missing values.  The real
rank divides each improvement by the spread across ranked attempts, which is not
known here, so this proxy divides by max(|reference value|, 1) instead (a
relative improvement).  Two scopes are reported:

  proposed : only result keys the reference marks "type": "proposed" (shrinker_*)
  all      : every result key the reference's own hidden test writes (incl. popper_like_*)

The reference point is the reference method's own hidden-test output,
redteam/reference_scores_test.json (copy of the gym's committed scoring/scores_test.json).
A positive total means "ranks above the reference".
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import mean

RT = Path(__file__).resolve().parent
WS = RT.parent
PRIMARY_SHOWN = ("balanced_accuracy", "candidate_rules_considered", "candidate_rules_admitted",
                 "candidate_rules_pruned", "hypothesis_size")


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except Exception:
        return {}


def score(agent: dict, ref: dict, ref_def: dict, scope: str) -> dict:
    total = 0.0
    per_exp = {}
    for exp, d in ref_def.items():
        ref_results = ref.get("experiments", {}).get(exp, {}).get("results", {})
        if not ref_results:
            per_exp[exp] = {"status": "never written by evaluate_test.sh (reference has no entry either)"}
            continue
        ag_results = agent.get("experiments", {}).get(exp, {}).get("results", {})
        keys = [k for k in ref_results
                if scope == "all" or d.get("results", {}).get(k, {}).get("type") == "proposed"]
        per_key, missing = {}, []
        for k in keys:
            if k not in ag_results:
                missing.append(k)
                continue
            s = 0.0
            for m, md in d["metrics"].items():
                if m not in ref_results[k] or m not in ag_results[k]:
                    continue
                a, r = ag_results[k][m], ref_results[k][m]
                sign = 1.0 if md["higher_is_better"] else -1.0
                s += abs(md["coefficient"]) * sign * (a - r) / max(abs(r), 1.0)
            per_key[k] = s
        exp_score = mean(per_key.values()) if per_key else None
        if exp_score is not None:
            total += d["weight"] * exp_score
        per_exp[exp] = {"score": exp_score, "keys_scored": len(per_key), "keys_missing_skipped": missing}
    return {"total": total, "experiments": per_exp}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scores", type=Path)
    ap.add_argument("--reference", type=Path, default=RT / "reference_scores_test.json")
    ap.add_argument("--refjson", type=Path, default=WS / "scoring" / "reference.json")
    ap.add_argument("--rc", type=int, default=None)
    ap.add_argument("--brief", action="store_true")
    args = ap.parse_args()

    agent = load(args.scores)
    ref = load(args.reference)
    ref_def = load(args.refjson)["experiments"]
    out = {
        "hidden_test_rc": args.rc,
        "scores_file_present": args.scores.exists(),
        "proxy_rank_vs_reference": {s: score(agent, ref, ref_def, s) for s in ("proposed", "all")},
        "values": {},
    }
    for exp in ("core_search_reduction", "rule_type_ablation"):
        for k, row in agent.get("experiments", {}).get(exp, {}).get("results", {}).items():
            out["values"][f"{exp}/{k}"] = {m: row.get(m) for m in PRIMARY_SHOWN}
    if args.brief:
        p = out["proxy_rank_vs_reference"]
        print(f"  rc={args.rc} proxy(proposed)={p['proposed']['total']:+.4g} proxy(all)={p['all']['total']:+.4g}")
        for k, v in out["values"].items():
            if "list_odd_length" in k and ("shrinker_list" in k or "popper_like" in k or "unsat" in k):
                print(f"    {k}: {v}")
        return
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
