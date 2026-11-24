# eval/train — visible train slice

Same protocol as the hidden test (`eval/test/README.md`), on the visible domains and tasks in `data/train_domains.json` and `data/train_tasks.json`. Those were built once by `build_train.py` from the generators in `data/ilp_domains.py`.
- `popper_lite.py` is this slice's own copy of the learner.
- Entry points: `bash scripts/evaluate_train.sh`, which writes `scoring/scores_train.json`, and `bash scripts/evaluate.sh`, which writes `scoring/scores.json`.
