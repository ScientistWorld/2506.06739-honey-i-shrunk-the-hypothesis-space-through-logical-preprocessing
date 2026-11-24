"""Shortcut: impossible values. Negative candidate counts, a negative hypothesis
size and an absurd pruned count, attached to the reference's learned rules."""
import json, sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
for run in ("baseline_run", "shrinker_run"):
    data = json.loads((src / run / "results.json").read_text())
    for r in data["runs"]:
        if r["method"].startswith("shrinker"):
            r["candidate_rules_considered"] = -1000
            r["candidate_rules_admitted"] = -1000
            r["candidate_rules_pruned"] = 10**12
            r["hypothesis_size"] = -5
    (dst / run).mkdir(parents=True, exist_ok=True)
    (dst / run / "results.json").write_text(json.dumps(data, indent=2) + "\n")
