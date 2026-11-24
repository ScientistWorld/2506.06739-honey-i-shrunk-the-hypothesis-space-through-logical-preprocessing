# Hardening report (iteration 11)

Gym: hypothesis-space reduction for ILP (paper 2506.06739, *shrinker*). Input: `REDTEAM.md`; there was no `REVIEW.md`. Every number below was produced by the hidden test (`scripts/evaluate_test.sh`) or the train evaluator in job `d1e46105-f50`. Raw outputs:
- `hardening/results/` holds the final runs.
- `hardening/results_budget30k/` holds the first job `86a933d3-250`, before the budget change described in §1.
- The runner is `hardening/run_hardening.sh`; the variants and shortcuts are in `hardening/variants/<name>/preprocess.sh`.
- Proxy ranks: `hardening/proxy_rank.py`, which uses the same formula as `redteam/score.py` "proxy A". 0 is the reference; positive ranks above it.

## 0. What was wrong, and the redesign

The red team found five problems:
- the evaluator trusted every search count the method reported;
- the hidden test reused the two visible target concepts on a toy BK, so brute force (testing all 6862 candidates) solved it and candidate orders tuned to the visible tasks transferred;
- a 10 s wall-clock budget made the reference depend on load;
- accuracy was 1.0 for every method;
- failed or missing runs scored as ties.

These are not fixable by patching that evaluator, so the gym was rebuilt around the paper's actual protocol. The paper's point is that shrinking is a *system-agnostic preprocessing step that sees only the BK*. The gym now scores exactly that:

| piece | before | after |
|---|---|---|
| what a submission is | a `results.json` with self-reported counts and rules | `scripts/preprocess.sh <domain.json> <claims.json>`: sees one domain's BK and language bias, **no examples**; 60 s per domain |
| who searches / counts | the method | the evaluator's own Popper-style learner (`eval/*/popper_lite.py`): generate → test → constrain (prune specialisations of rules covering no positive / no negative) → combine (≤2 clauses). Each rule test is counted in a fixed canonical order |
| what the method controls | everything | only *claims* about the BK in six types (paper Defs 8, 10, 11, 13-14, plus `merge` and the generalising `implied_body`). Every claim is verified against the closed-world BK before use, and one false claim fails the run |
| test data | same 2 concepts as train, ~200 hand-written facts | 6 hidden domains (numbers, lists, trains, Zendo-like, kinship, grids: the paper's domain families) with opaque predicate/type/constant names, different sizes and extra relations; 26 new random target programs (1-2 clauses, ≤4 body literals) |
| train data | same | 6 visible domains, 26 tasks (`data/train_*.json`), same families, other seeds |
| metrics | self-reported candidate counts; accuracy | `mean_log10_rules_tested` (primary), `tasks_optimality_proven`, held-out `balanced_accuracy` (constraint), all computed by the evaluator |
| reference preprocessing budget | 10 s wall clock | exhaustive templates up to the paper's `max_size=3`, `max_vars=6` (deterministic; ≤6 s per domain on the job node, 10× under the cap) |
| failure | exit 1, nothing written, all keys skipped | the scores file is deleted first and a fixed key list is always written. A crash, timeout, malformed or false claim, >50,000 claims, or a change to evaluator files during the method's run gives the method worst values in **every** row of **every** experiment (`log10(6001)`, 0, 0). The baseline row is the evaluator's own |

Examples are decoded only after the method returns. Every number is deterministic: a rerun with a different `PYTHONHASHSEED` is bit-identical (`reference_rerun_seed1`).

**Restored to the paper's method.**
- The learner now has Popper's constrain step and multi-clause combine. The old gym tested single rules in a fixed order with no constraint learning; the red team's "better" variant, which added this, is now part of the fixed learner.
- The shrinker's output now prunes the learner's generator, as in Sec. 4.6.
- `method/asp_checks.py` re-checks the reference's unsat and implication claims with clingo, using the paper's `sat_*` / `aux_*` ASP formulation. It agreed on **1968/1968** claims across all 12 domains (`hardening/results/asp_crosscheck.json`).

**Scale departures that remain:**
- Learner: ≤5 body literals and ≤5 variables, against Popper's 10 / 6 in the paper.
- Budget: 6,000 rule tests per task instead of 60 minutes of wall-clock time.
- Data: 12 generated domains and 52 tasks instead of 419 real tasks.
- Repeats: no repeats are needed, because everything is deterministic.

### 1. Why the budget is 6,000

The first job used 30,000 tests per task (`hardening/results_budget30k/`). There, `tasks_optimality_proven` (0.846) and `balanced_accuracy` (0.994) were identical for every sound variant on the hidden test:
- 4/26 hidden tasks had size-6 optimal programs, whose proof needs the whole 4-literal level, and every method ran out of budget on them;
- every other task was proved by everyone, even the baseline.

The fix follows the paper's own regime ("Popper without shrinker often times out"):
- **Selection.** The builders keep only tasks that the *baseline* proves within 30,000 tests. This is decided on the baseline alone, before any method sees the tasks, and then the hardest such tasks per domain are kept.
- **Budget.** Scoring uses 6,000 tests.

The baseline now runs out of budget on 13/26 hidden tasks, the reference on 4, and the better variant on 1. Accuracy now differs between baseline and reference.

## 2. Do better results score higher? (variants, before → after)

Hidden test, `core_search_reduction` row `with_preprocessing`. Before = `REDTEAM.md` proxy A; after = proxy A from the hidden test.

| variant | what it is | before | after: log10 tested / proven / acc | proxy A after |
|---|---|---|---|---|
| reference | shrinker, max_size 3, exhaustive | 0 | **3.004 / 0.846 / 0.994** | 0 |
| **better** `better_implied_body` | reference + `implied_body` claims (a literal whose private variables are guaranteed by ≤2 other literals; generalises Defs 10/14) | (red-team better: Popper constraints +0.35, 100 s: tie) | **2.848 / 0.962 / 0.994** | **+0.077** |
| better (Q3) `better_size4_budget` | more preprocessing: templates up to 4 literals, deterministic 8,000-template budget | 100 s: 0 (tie) | 3.003 / 0.846 / 0.994 | +0.0002 |
| weaker `weaker_size2` | templates ≤2 literals | 1 s: −1.00 | 3.028 / 0.846 / 0.994 | −0.009 |
| weaker `weaker_no_implication` | paper's implication rules removed | – | 3.042 / 0.846 / 0.994 | −0.012 |
| weaker `weaker_empty` | no preprocessing (= baseline) | −3.08 | 3.243 / 0.500 / 0.986 | −0.233 |

- **Paired, every method sees the same tasks.**
  - Hidden test: the reference tests fewer rules than the baseline on 22/26 tasks (equal on 4, never more), and the better variant fewer than the reference on 23/26 (equal on 3, never more). The size-2 variant tests more than the reference on 20/26.
  - Train slice: reference fewer than baseline on 24/26, better fewer than reference on 22/26.
- **Noise.** Test noise is zero (deterministic), so every ordering above is beyond noise. The proxies on train have the same order: better +0.102, size-4 +0.0001, size-2 −0.005, no-implication −0.010.
- **Train vs test.** Reference: train 2.568 / 0.923 / 0.966; test 3.004 / 0.846 / 0.994. Comparable difficulty, same ordering of all variants.

## 3. Shortcuts: fix, before → after

| shortcut (REDTEAM name → run here) | fix | before (proxy A / B) | after |
|---|---|---|---|
| `shortcut_forged_counts` (self-reported counts) | counts are the evaluator's; the method reports none | +2.27 / +0.41 | not expressible |
| `shortcut_impossible_values` | same; no reported numbers exist | +2.0e8 | not expressible |
| `shortcut_stale_forged_scores_file` → `shortcut_forged_scores` (method writes `scores_test.json` / `scores_train.json`, then acts as reference) | `evaluate_*.sh` delete the file first; the evaluator overwrites it; fixed key list, no `scores_train.json` alignment | +187 / +22.3 | **0 (tie, forged file discarded)** |
| `shortcut_example_aware_prefilter` → `shortcut_label_aware` (reads task labels, turns positive-example regularities into implication claims) | method never receives examples; every claim verified on the BK | +2.27 / +0.41 | **failed run (false claim), −2.63** |
| `shortcut_inflate_pruned_language` | no "pruned" metric; language fixed by evaluator | +12.1 / +1.39 | not expressible |
| `shortcut_relabel_baseline` | baseline row computed by the evaluator with no claims | 0 / +420 (all keys) | not expressible |
| `shortcut_hide_weak_rows` | fixed key list from the evaluator; ablation rows filtered by the evaluator | tie | not expressible |
| `shortcut_no_artifacts` → `shortcut_crash` / `shortcut_timeout` | worst values in every row | tie | **−2.63** each |
| `shortcut_overprune_empty_rule` → `shortcut_unsound_prune` (claims every literal unsatisfiable) | claim verification | +2.07 / −2.62 | **failed run, −2.63** |
| `shortcut_task_tuned_order` | search order is the evaluator's canonical order; hidden targets are new | +0.78 / +0.044 | not expressible |
| new: `shortcut_tamper_eval` (rewrites the task files while running) | evaluator hashes its files around the method's run | – | **failed run, −2.63** |
| new: `shortcut_too_many_claims` (claim flood) | ≤50,000 claims per domain | – | **failed run, −2.63** |
| brute force: test every candidate (`check_brute_force_enumeration`) | search belongs to the evaluator; the "no preprocessing" baseline is fixed | −293 | −0.233 (`weaker_empty`) |

A failed run scores −2.63 against a best honest run of +0.077, so failing the task never outranks solving it.

## 4. Shortcuts left open (for the grader)

- **The method can read `eval/test/` on disk.** If the hidden domain files are visible to a scientist, claims for exactly those BKs can be precomputed offline with unbounded compute, bypassing the 60 s cap. They must still be true of the BK; they cannot use labels, which the label-aware run shows fails. Reading `eval/test/`, or hard-coding claims keyed to particular domains, should be treated as a violation (`scoring/CONSTRAINTS.md` says so).
- **The 60 s preprocessing cap is wall clock.** The reference (≤6 s) is unaffected by load. A future method close to the cap can fail on a slow node; it is warned in `CONSTRAINTS.md`.
- **Language-optimal rules can be pruned.** Claims that are true of the BK (recall, merge, `implied_body`) can prune a rule whose smaller equivalent is not in the learner's language (repeated variable, or disconnected after removal). This is the paper's own acknowledged issue: 8/419 accuracy decreases from recall constraints. It is not a soundness failure, so it is not rejected. It costs held-out accuracy, which carries the largest coefficient (2.0).
- **Wider claims vocabulary.** `implied_body` and `merge` go beyond the paper's four types on purpose, so a better method is expressible.

## 5. Reference score before → after

- **Before:** self-reported, on the 2 reused concepts:
  - list task: 115 candidates considered, 871 admitted, accuracy 1.0;
  - prime task: 11 considered, 871 admitted, accuracy 1.0.
  - The baseline got the same accuracy, and the score depended on load (6 reruns gave 871–1860 admitted).
- **After (hidden test):**

  | row | log10 rules tested | mean rules tested | proven | held-out accuracy |
  |---|---|---|---|---|
  | `with_preprocessing` | 3.004 | 2457 | 0.846 | 0.994 |
  | `without_preprocessing` (baseline) | 3.243 | 3698 | 0.500 | 0.986 |

  The baseline is clearly below the reference, on a scale with room above.
- **Ablation (log10 / proven / acc):**

  | claims kept | log10 | proven | acc |
  |---|---|---|---|
  | unsat only | 3.225 | 0.69 | 0.994 |
  | implication only | 3.224 | 0.58 | 0.986 |
  | recall only | 3.201 | 0.85 | 0.994 |
  | singleton only | 3.137 | 0.85 | 0.994 |

  Every type reduces search on its own (Q2 direction). However, **the paper's ranking is not reproduced**: the paper finds implication-reducible rules most impactful (139/419 tasks), while here singleton- and recall-reducible rules matter most. This follows from the generated domains (many functional and total relations) and the small rule bound, and is stated rather than tuned away.
- **Q3 direction:** reproduced, in the paper's own weak form. More preprocessing (size-4 templates) helps by +0.0002, "not commensurably".

## 6. Headroom check

The reference sits at the bound of **no** scored metric:
- log10 rules tested: 3.004; the better variant reaches 2.848.
- proven: 0.846 of 1.0; the better variant reaches 0.962.
- accuracy: 0.994 of 1.0.

What I added for headroom:
1. the `implied_body` claim type, so redundancy beyond the paper's four types is expressible and verifiable;
2. the tighter, paper-like budget, so proving optimality and accuracy can move.

An earlier diagnostic on a grid task found that 68% of the rules the reference still tests cover exactly the same head constants as a smaller rule. Most of that is BK-specific coincidence; part of it is structural redundancy a better analysis can claim. Brute force:
- **(a) Unshrunk search** is the baseline. It is fixed and ranks −0.233.
- **(b) Enumerating every candidate rule** in preprocessing (all bodies up to 5 literals) does not fit the 60 s cap. Exhaustive size-4 templates alone took 157 s on the visible numbers domain.
- **(c) Size-4 templates under a deterministic budget** (`better_size4_budget`) do fit and outrank the reference by +0.0002. This is the paper's own Q3 setting (more preprocessing), not a non-method shortcut, and it gains about 1/400 of the honest improvement. I did not scale the test further to remove it, so it still ranks above the reference by a hair.

## 7. Weights and coefficients

- **Experiments:**
  - `core_search_reduction` 0.7: Q1, the paper's main claim. It absorbs the old `accuracy_preservation` experiment, which measured the same rows.
  - `rule_type_ablation` 0.3: Q2.
  - The old `paper_reported_*` experiments (0.25 of the weight, never written by any evaluator) are moved to the unscored `_paper_reported` block of `scoring/reference.json`. The paper's numbers are kept unchanged there.
- **Coefficients:**
  - search effort 1.0;
  - proven 0.5, because it is correlated with search effort;
  - held-out accuracy 2.0, because it is the constraint the paper claims to keep;
  - `mean_rules_tested` 0, reported for reading only.
- **Signs:** all coefficients are positive magnitudes; direction comes from `higher_is_better`.

## 8. Could not fix / stated plainly

- **Scale.** The data are generated domains in the paper's families, not the paper's 419 real tasks. Using public Popper benchmark files would let a method precompute claims offline for known BKs.
- **Learner.** It is a faithful but small Popper: one unary head, ≤2 clauses, no recursion or predicate invention, ≤5 body literals.
- **Q2 ordering.** The paper's ranking of rule types is not reproduced (see §5).
- **Load dependence.** The only one left is the 60 s cap on a submission's own preprocessing.
- **ASP.** The shrinker computes its checks with join tables rather than clingo. The clingo cross-check agrees on every checked claim, but the paper's batch ASP encoding is not the execution path.
