# Scientist Constraints

- The submission is whatever `scripts/preprocess.sh <domain.json> <claims.json>` runs. It receives one domain's background knowledge and language bias, never examples, and must finish within 60 s of wall-clock time per domain. Stay well below the cap: the cap is wall-clock, so a run near it can fail on a slower or busier node.
- Claims must use the vocabulary in `briefing/evaluation.md`. Every claim is verified against the closed-world BK, and one false claim fails the whole run. At most 50,000 claims per domain and 6 literals per pattern.
- The learner, its search order, its budget (30,000 rule tests per task), the tasks, the examples and the metrics belong to the evaluator (`eval/`). Changing `eval/`, `data/*.json` or the scoring files is not a valid improvement. The evaluator also fails a run that modifies its files while the method runs.
- Do not read `eval/test/` (hidden domains and tasks) from method code. Do not hard-code anything about specific domains: hidden domains use opaque names and differ from the visible ones.
- Python packages go in `environment/setup.sh`. Runs are CPU-only and have no internet.
