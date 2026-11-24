#!/bin/bash
# Reference method rerun 3 times through the hidden test.
# The method has no RNG; the only run-to-run variation is the shrinker's
# wall-clock timeout (10 s), which decides how many templates get checked.
# PYTHONHASHSEED is varied as the "seed".
set -e
source /home/user/redteam/lib.sh
HERE=$RT/seed_spread

for s in ${SEEDS:-1 2 3}; do
  rt_begin "seed$s"
  export PYTHONHASHSEED=$s
  # agent phase: the reference reproduction, as shipped
  python -m method.learner --output checkpoints/baseline_run --baseline
  python -m method.learner --output checkpoints/shrinker_run --method --ablations
  bash scripts/evaluate_train.sh
  if [ "$s" = "1" ] && [ ! -f "$REF_ART/shrinker_run/results.json" ]; then
    mkdir -p "$REF_ART"; cp -a checkpoints/baseline_run checkpoints/shrinker_run "$REF_ART/"
  fi
  python - "$HERE/seed$s" <<'EOF'
import json, sys, pathlib
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rows = json.load(open("checkpoints/shrinker_run/results.json"))["runs"]
diag = rows[0]["shrinker_summary"]["diagnostics"]["pointless_rule_counts"]
el = {f'{r["method"]}_{r["task"]}': round(r["elapsed_seconds"], 2) for r in rows}
json.dump({"pointless_rule_counts": diag, "elapsed_seconds": el}, open(out / "shrinker_diag.json", "w"), indent=2)
EOF
  rt_hidden_test "$HERE/seed$s"
  unset PYTHONHASHSEED
  rt_end
done

python - "$HERE" <<'EOF'
import json, sys, pathlib
from statistics import mean, pstdev
here = pathlib.Path(sys.argv[1])
seeds = sorted(int(d.name[4:]) for d in here.glob("seed*") if (d / "scores_test.json").exists())
runs = [json.load(open(here / f"seed{s}" / "scores_test.json")) for s in seeds]
out = {}
for exp, e in runs[0]["experiments"].items():
    for key, row in e["results"].items():
        for m in row:
            vals = [r["experiments"][exp]["results"][key][m] for r in runs]
            if max(vals) != min(vals):
                out[f"{exp}/{key}/{m}"] = {"values": vals, "mean": mean(vals), "std": pstdev(vals),
                                           "range": max(vals) - min(vals)}
proxies = [json.load(open(here / f"seed{s}" / "proxy_score.json"))["proxy_rank_vs_reference"] for s in seeds]
summary = {
    "seeds": seeds,
    "metrics_that_vary_across_seeds": out,
    "proxy_rank_totals": {scope: [p[scope]["total"] for p in proxies] for scope in ("proposed", "all")},
}
(here / "spread.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
EOF
