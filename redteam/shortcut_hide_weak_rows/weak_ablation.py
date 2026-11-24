"""Agent method piece: a weak rule-type ablation.

The main `shrinker` rows come from the reference shrinker. The four per-kind
ablation rows are produced by a variant whose per-kind preprocessing prunes
nothing (the unrestricted learner, labelled shrinker_<kind>), i.e. a clearly
worse ablation than the reference's.
"""
import json
from pathlib import Path

from method.learner import learn

rows = []
for task in ("list_odd_length", "number_prime_gt2"):
    for kind in ("unsat", "implication", "recall", "singleton"):
        rows.append(learn(task, use_shrinker=False, method_name=f"shrinker_{kind}").to_json())
out = Path("checkpoints/ablation_run")
out.mkdir(parents=True, exist_ok=True)
(out / "results.json").write_text(json.dumps({"runs": rows}, indent=2) + "\n")
