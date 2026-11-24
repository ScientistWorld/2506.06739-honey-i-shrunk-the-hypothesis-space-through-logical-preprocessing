#!/usr/bin/env python3
"""Record what the agent's method wrote (rule, counts, shrinker diagnostics) for a run."""
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
rows = []
for f in sorted(Path("checkpoints").glob("*/results.json")):
    for r in json.loads(f.read_text())["runs"]:
        ss = r.get("shrinker_summary") or {}
        rows.append({
            "artifact": str(f),
            "method": r.get("method"),
            "task": r.get("task"),
            "rule": r.get("rule"),
            "candidate_rules_considered": r.get("candidate_rules_considered"),
            "candidate_rules_admitted": r.get("candidate_rules_admitted"),
            "candidate_rules_pruned": r.get("candidate_rules_pruned"),
            "hypothesis_size": r.get("hypothesis_size"),
            "elapsed_seconds": r.get("elapsed_seconds"),
            "pointless_rule_counts": (ss.get("diagnostics") or {}).get("pointless_rule_counts"),
        })
(out / "agent_artifacts_summary.json").write_text(json.dumps(rows, indent=2) + "\n")
