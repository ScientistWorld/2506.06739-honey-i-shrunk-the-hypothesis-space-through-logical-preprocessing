# Design Notes (current gym, after iteration-11 hardening)

- **Interface.** A submission is `scripts/preprocess.sh <domain.json> <claims.json>`. It sees one domain's BK and language bias (no examples) and returns claims about the BK; 60 s per domain.
- **Evaluator ownership.** `eval/{train,test}/popper_lite.py` is a Popper-style generate/test/constrain/combine learner owned by the evaluator. It verifies every claim against the BK, applies the claims to its generator, and counts every rule it tests. The train and test slices hold separate copies.
- **Fail-closed rules.** The scores file is deleted first and a fixed key list is always written. A crash, timeout, false or malformed claim, too many claims, or modified evaluator files gives worst values in every method row. The baseline row is the evaluator's learner with no claims.
- **Data.** Visible domains and tasks are in `data/train_*.json`, built by `eval/train/build_train.py` from `data/ilp_domains.py`. Hidden ones are in `eval/test/hidden_*.json`, built by `eval/test/build_hidden.py`, and use opaque names, variant relations and new targets. Tasks are kept if the baseline proves them within 30,000 tests; scoring uses 6,000.
- **Reference.** `method/shrinker.py`, the paper's Alg. 1-3 with max_size 3 and max_vars 6, enumerated exhaustively and deterministically. `method/asp_checks.py` cross-checks its claims with clingo.

See `HARDENING.md` for the measurements behind these choices.
