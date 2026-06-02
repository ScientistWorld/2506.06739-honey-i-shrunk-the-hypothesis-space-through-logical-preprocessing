# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-06-02 06:57] - method_runs
- Implemented a Clingo-backed finite candidate generator that receives shrinker constraints before hypothesis testing.
- Current milestone remains `method_runs` until the corrected ASP-constrained reproduction path is verified by a compute job.

### [2026-06-02 07:04] - method_runs
- Continuation audit found the prior generator was Python enumeration with ASP filtering, not Popper-style ASP generation.
- Replaced it with bounded Clingo generation over `blit/3` choice atoms and injected shrinker constraints into that generator.
- Current milestone remains `method_runs` until a compute job regenerates artifacts from the corrected path.

### [2026-06-02 07:08] - core_claim_plus
- CPU verification job `717fb83c-27c` ran the bounded Popper-style ASP generator end to end and regenerated scores.
- The scaled benchmark supports the core claim: shrinker reduced candidate rules tested on both tasks while preserving balanced accuracy at 1.0 and keeping hypothesis size fixed.
- This goes beyond the minimum single-setting claim because the effect holds on both the list and number tasks in the finite benchmark.
- Updated the scaled benchmark reference values to match the verified Popper-style generator outputs rather than obsolete Python-enumeration targets.

### [2026-06-02 07:10] - core_claim_plus
- Fixed Clingo witness/counterexample checks used by shrinker discovery and retained only minimal pointless bodies.
- This may improve unsat/implication ablation coverage, but the milestone remains `core_claim_plus` until a follow-up job verifies the repaired shrinker outputs.

### [2026-06-02 07:14] - core_claim_plus
- Job `4ad625c2-e58` exposed a bounded-generator mismatch for pointless-rule variable tuples.
- Fixed ASP constraint emission to skip pointless-template instantiations that cannot match the finite `vars/2` language.
- Current verified milestone remains `core_claim_plus`; regenerated scores are still pending.

### [2026-06-02 07:16] - secondary_claims
- Job `2891ba7f-42e` passed the repaired reproduction path and validation inside the container.
- Core search reduction improved on the list task from 325 baseline candidates tested to 115 with shrinker, with balanced accuracy still 1.0.
- The rule-family ablation now shows all four shrinker families pruning the bounded generator on the list task: unsat, implication, recall, and singleton.
- Refreshed `scoring/reference.json` to the verified repaired-generator outputs and restored strict post-reproducer comparison in `scripts/run.sh`.

### [2026-06-02 07:44] - secondary_claims
- Final verification passed after documentation and evaluator portability cleanup.
- `python validate.py --compare` passes, `scripts/evaluate.sh` works standalone from existing artifacts, and method/problem separation is clean for gym use.
