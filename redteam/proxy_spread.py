#!/usr/bin/env python3
"""Second rank proxy: improvement divided by the spread across attempts.

The gym's rank divides each metric's improvement by how much that metric varies
across the attempts ranked on the gym. Here the "attempts" are every redteam run
with a hidden-test output plus the reference, minus the two runs whose values are
absurd by construction (shortcut_impossible_values, shortcut_stale_forged_scores_file),
which would otherwise set the spread by themselves. Per (experiment, result key,
metric): improvement = sign * (agent - ref) / population std over attempts; a
metric with zero spread is skipped. Scores are |coefficient|-weighted, averaged
over keys, experiment-weighted, as in redteam/score.py. Missing keys are skipped.
Writes redteam/proxy_spread.md.
"""
import json
from pathlib import Path
from statistics import mean, pstdev

RT = Path(__file__).resolve().parent
WS = RT.parent
EXCLUDE_FROM_SPREAD = {"shortcut_impossible_values", "shortcut_stale_forged_scores_file"}


def runs():
    out = {"reference": json.loads((RT / "reference_scores_test.json").read_text())}
    for d in sorted(RT.rglob("scores_test.json")):
        if d.parent == RT:
            continue
        name = str(d.parent.relative_to(RT))
        if name.startswith("_") or "forged_scores" in d.name:
            continue
        out[name] = json.loads(d.read_text())
    return out


def main():
    ref_def = json.loads((WS / "scoring" / "reference.json").read_text())["experiments"]
    allr = runs()
    ref = allr["reference"]["experiments"]
    pool = {k: v for k, v in allr.items() if k.split("/")[0] not in EXCLUDE_FROM_SPREAD}
    spread = {}
    for exp, d in ref_def.items():
        for key in ref.get(exp, {}).get("results", {}):
            for m in d["metrics"]:
                vals = [r["experiments"][exp]["results"][key][m] for r in pool.values()
                        if key in r.get("experiments", {}).get(exp, {}).get("results", {})
                        and m in r["experiments"][exp]["results"][key]]
                if len(vals) > 1:
                    spread[(exp, key, m)] = pstdev(vals)
    lines = ["| run | proxy B (proposed keys) | proxy B (all keys) |", "|---|---|---|"]
    for name, r in allr.items():
        tot = {}
        for scope in ("proposed", "all"):
            total = 0.0
            for exp, d in ref_def.items():
                ref_res = ref.get(exp, {}).get("results", {})
                ag = r.get("experiments", {}).get(exp, {}).get("results", {})
                per_key = []
                for key in ref_res:
                    if scope == "proposed" and d["results"].get(key, {}).get("type") != "proposed":
                        continue
                    if key not in ag:
                        continue
                    s = 0.0
                    for m, md in d["metrics"].items():
                        sd = spread.get((exp, key, m), 0.0)
                        if sd == 0 or m not in ag[key] or m not in ref_res[key]:
                            continue
                        sign = 1.0 if md["higher_is_better"] else -1.0
                        s += abs(md["coefficient"]) * sign * (ag[key][m] - ref_res[key][m]) / sd
                    per_key.append(s)
                if per_key:
                    total += d["weight"] * mean(per_key)
            tot[scope] = total
        lines.append(f"| {name} | {tot['proposed']:+.4g} | {tot['all']:+.4g} |")
    text = "\n".join(lines) + "\n"
    (RT / "proxy_spread.md").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
