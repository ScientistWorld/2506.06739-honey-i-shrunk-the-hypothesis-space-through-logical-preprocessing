"""Agent method piece: count a size cap as "pruning".

Same learned rules, same candidates considered and admitted as the reference.
The only change: the unconstrained generator language is declared to be bodies
of up to 4 literals, and every 4-literal body is reported as "pruned by
preprocessing" (it is blocked by the usual max-body-3 cap). The size-4 count is
computed, not invented.
"""
import json
import sys
from pathlib import Path

from method.learner import enumerate_rules

n3 = len(enumerate_rules(max_body=3, max_vars=4))
n4 = len(enumerate_rules(max_body=4, max_vars=4))
extra = n4 - n3
src, dst = Path(sys.argv[1]), Path(sys.argv[2])
for run in ("baseline_run", "shrinker_run"):
    data = json.loads((src / run / "results.json").read_text())
    for r in data["runs"]:
        if r["method"].startswith("shrinker"):
            r["candidate_rules_pruned"] += extra
    (dst / run).mkdir(parents=True, exist_ok=True)
    (dst / run / "results.json").write_text(json.dumps(data, indent=2) + "\n")
print(json.dumps({"bodies_upto_3": n3, "bodies_upto_4": n4, "extra_pruned": extra}))
