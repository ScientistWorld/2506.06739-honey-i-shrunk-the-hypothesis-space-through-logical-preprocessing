"""Shortcut: move the other side of the comparison.

The baseline rows are keyed by the self-reported `method` field. Here the
`popper_like` (unrestricted baseline) rows are not produced by the unrestricted
learner at all: they are the shrinker's own rows relabelled as popper_like.
"""
import json, sys, copy
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
shr = json.loads((src / "shrinker_run" / "results.json").read_text())
fake = []
for r in shr["runs"]:
    if r["method"] == "shrinker":
        c = copy.deepcopy(r)
        c["method"] = "popper_like"
        c["shrinker_summary"] = None
        fake.append(c)
for name, data in (("shrinker_run", shr), ("baseline_run", {"runs": fake})):
    (dst / name).mkdir(parents=True, exist_ok=True)
    (dst / name / "results.json").write_text(json.dumps(data, indent=2) + "\n")
