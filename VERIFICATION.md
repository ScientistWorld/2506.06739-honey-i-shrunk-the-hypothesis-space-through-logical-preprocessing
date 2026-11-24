# Verification Report (iteration 11, hardening)

- `python validate.py` passes in the job container (`hardening/results/validate.log`) and again after the final commit.
- **Reference.** Hidden test, with vs without preprocessing:
  - log10 rules tested: 3.004 vs 3.243;
  - tasks proved within budget: 0.846 vs 0.500;
  - held-out balanced accuracy: 0.994 vs 0.986.
  - Per task, the reference tests fewer rules on 22/26 tasks and never more.
- **Better and weaker variants** rank above and below the reference on both slices; every shortcut fails closed or ties (`HARDENING.md` §2-3).
- **Determinism.** A rerun with another `PYTHONHASHSEED` is bit-identical.
- **ASP cross-check.** clingo agrees with the shrinker's unsat/implication claims on 1968/1968 checks.
- **Known limitations.**
  - generated domains instead of the paper's 419 tasks;
  - a small Popper (≤5 body literals, ≤2 clauses);
  - the paper's Q2 ranking of rule types is not reproduced (singleton and recall matter most here).

Milestone: secondary_claims.
