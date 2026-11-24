# eval/test — hidden test slice

- `hidden_domains.json`, `hidden_tasks.json`: the hidden domains (opaque names) and tasks (training and held-out examples). Built once by `build_hidden.py` (deterministic seeds) and committed. Nothing outside this folder can regenerate them.
- `popper_lite.py`: the evaluator's constraint-based ILP learner, claim parser and claim verifier. It is a copy of `eval/train/popper_lite.py`; the slices share no code.
- `evaluate.py`: `python -m eval.test.evaluate --output scoring/scores_test.json`. It runs `scripts/preprocess.sh` on each hidden domain, with only the domain's BK in a temporary directory and a 60 s cap per domain. It then checks that no evaluator file changed, verifies every claim and decodes the tasks. Finally it runs the learner on each task with all claims, with each claim type alone, and with none.
  - If any step fails, the method's rows get the worst values.
  - Per-task details go under `_details`, which is not ranked.

Entry point: `bash scripts/evaluate_test.sh` (no arguments).
