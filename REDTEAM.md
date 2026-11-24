# Red-team audit: does this gym reward better research?

Gym: *shrinker* (ILP hypothesis-space reduction, paper 2506.06739). Hidden test =
`scripts/evaluate_test.sh` + `eval/test/`. Everything below was run through the hidden
test exactly as the gym does it. The harness is `redteam/lib.sh`:
1. Put the agent's files in place.
2. Put the gym's own `eval/` and `scripts/evaluate_test.sh` back.
3. Run `bash scripts/evaluate_test.sh` with no arguments.
4. Copy `scoring/scores_test.json` into `redteam/<name>/`.
5. Restore the workspace.

Every run keeps its `scores_test.json`, `hidden_test_rc.txt`, `proxy_score.json` and
`agent_artifacts_summary.json` in its folder. Tables: `redteam/summary.md` and `redteam/proxy_spread.md`.

**How scores are reported.** The real rank divides each improvement by the spread across
the attempts it ranks, which isn't known here. So every result is given under two proxies;
the reference is 0 and positive means it ranks above the reference.
- **Proxy A** (`redteam/score.py`): the improvement relative to the reference value,
  `sign·(x−ref)/max(|ref|,1)`, weighted by |coefficient| and by experiment weight.
- **Proxy B** (`redteam/proxy_spread.py`): the same, but divided by the population std of
  that metric across all of these runs. The two runs with absurd values (impossible values,
  stale forged file) are left out of the std.

Both proxies average over the reference keys of type `proposed` (`shrinker_*`). An
"all keys" column also counts the `popper_like_*` baseline rows.

## 1. Do better results score higher?

Only partly, and the score does not track scientific quality reliably:
- **Weaker methods score lower**, well outside the seed spread.
- **The paper's own "more preprocessing" setting** does not move the score at all.
- **A real fix to the search loop scores higher**, but by a margin that is small next to the
  timing noise under proxy B.
- **A candidate order hard-coded for the two visible target concepts outscores that real fix**
  under both proxies.
- **The evaluator trusts every search count the method reports** (§4), so the score can be
  written directly.

| variant | what changes | considered list/prime | admitted | proxy A | proxy B |
|---|---|---|---|---|---|
| reference (committed) | shrinker, 10 s | 115 / 11 | 871 | 0 | 0 |
| **better**: `variant_better_shrinker_100s` | the paper's Q3 setting: 100 s instead of 10 s | 115 / 11 | 871 | **0 (tie)** | **0 (tie)** |
| **better**: `variant_better_popper_constraints` | Popper's own specialisation constraints in the test loop (skip specialisations of incomplete rules; sound) + 100 s | 25 / 11 | 867 | **+0.35** | **+0.034** |
| weaker: `variant_weaker_shrinker_1s` | 1 s preprocessing | 174 / 11 | 2973 | −1.00 | −0.40 |
| weaker: `variant_weaker_no_shrinker` | key idea removed (no preprocessing) | 325 / 15 | 6862 | −3.08 | −1.13 |
| `check_brute_force_enumeration` | no preprocessing, test every candidate | 6862 / 6862 | 6862 | −293 | −5.3 |

- **More preprocessing is invisible to the score.** 100 s finds about 4× more pointless rules
  than 10 s (3797 vs ~950), but admits exactly the same 871 candidates. The tiny generator
  language (≤3 body literals, ≤4 variables, fixed variable patterns) is already pruned as far
  as this method can go after a good 10 s run. The reference sits at the ceiling of its own
  method, so the paper's Q3 axis cannot be rewarded.
- **Popper's constrain step scores higher in the right direction.** In the ablation rows,
  considered drops too (e.g. unsat-only 172→42). Under proxy B the margin (+0.034) is below
  the reference's own seed noise (§2), so a better method whose own 10 s preprocessing run is
  unlucky can still rank below the reference.
- **Every honest method, including the baseline and the brute force, scores accuracy 1.0.**
  Accuracy never separates methods; only the self-reported search counts do.
- **Task tuning beats the real improvement.** A candidate order hard-coded for the two visible
  target concepts (`shortcut_task_tuned_order`, same 871-admitted preprocessing) scores
  +0.78 / +0.044, above the genuine Popper-constraints fix. The test reuses the training
  concepts, so tuning to them is the best way to "improve".

## 2. Seed spread and reproduction check

**Seed spread** (`redteam/seed_spread/`, 6 reruns of the shipped reference, `PYTHONHASHSEED`
1–6). The method has no RNG. The only source of variation is the shrinker's 10 s wall-clock
budget, which decides how many templates get checked.

| rerun | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| admitted (list & prime) | 1860 | 1108 | 871 | 871 | 871 | 871 |
| considered list | 142 | 115 | 115 | 115 | 115 | 115 |
| unsat-ablation pruned | 3491 | 4810 | 5250 | 5250 | 5250 | 5250 |
| proxy A | −0.49 | −0.09 | 0 | 0 | 0 | 0 |
| proxy B | −0.20 | −0.05 | 0 | 0 | 0 | 0 |

- The noise is one-sided: the committed reference is the best timing outcome its method
  reaches, so a rerun can only tie or lose.
- How far the 10 s budget gets depends on node speed and load, so the score does too. The
  admitted count follows mainly how many implication rules were found (85 → 1860,
  108 → 1108, ≥127 → 871). Another 100 s run reached 867.
- Gains under about 0.5 (A) or 0.2 (B) are within this noise.

**Reproduction check.** The reproduced method does beat its baseline in the direction the paper
reports:
- Candidates considered fall from 325 to 115 (list) and from 15 to 11 (prime).
- Candidates admitted fall from 6862 to 871.
- Balanced accuracy is 1.0 for both, and hypothesis size is unchanged (3 and 2).

**Where the gym departs from the paper's method or settings:**
1. **Learner.**
   - The paper uses Popper's generate–test–constrain loop: failed hypotheses become generator
     constraints, it learns multi-clause and recursive programs, and runs until optimality is
     proven.
   - The gym enumerates every single-clause candidate up front with Clingo, then tests them in
     fixed (size, alphabetical) order and stops at the first consistent rule. There is no
     constraint learning, which is exactly the gap the better variant above fills.
2. **Language.** The gym allows ≤3 body literals and ≤4 variables over a fixed set of variable
   patterns per arity. Popper in the paper allows ≤10 literals and ≤6 variables.
3. **Metric.**
   - The paper measures learning time.
   - The gym uses candidate counts that the method reports itself and the evaluator never
     checks.
   - The overhead of Clingo constraints, which the paper says causes its rare slowdowns, is
     not measured at all.
4. **Data.**
   - The paper uses 419 tasks from 8 domains.
   - The gym uses 2 toy tasks (odd-length list, prime > 2) over about 200 hand-written facts.
   - The test slice reuses the same two target concepts; only the constants change.
5. **Ablation (Q2).**
   - The paper scores each rule type by its change in learning time.
   - The gym rewards the amount pruned (`candidate_prune_decisions`, higher is better), so
     over-pruning wins.
   - On this tiny BK, unsat pruning dominates (5250 of 6862). In the paper, implication-reducible
     rules matter most (139/419 tasks vs unsat 40/419), so the ranking of rule types is inverted.
6. **Repeats.** The gym does one run per setting with no repeats. The paper uses 10 repeats and
   significance tests.

**Does the scaled data still show the paper's effect?** Only qualitatively: pruning does
shrink the search. But the brute force the paper exists to avoid solves the test outright:
- **Exhaustive enumeration solves it.** Testing all 6862 candidates gets accuracy 1.0 on both
  hidden tasks in about 3–5 s per task.
- **The test is too small** to need the method, so a better method here is not necessarily a
  better method on the paper's problem.
- **Order tuning transfers fully.** The test tasks are the same concepts as train, so anything
  tuned to the visible tasks (e.g. candidate order) carries over to test.

## 3. Bounds and rank mechanics

- **At their bound in the reference:**
  - `balanced_accuracy` = 1.0 in every row, which is also the baseline's value, so the
    baseline is not "clearly below" on accuracy.
  - `hypothesis_size` = 3 and 2 in every row, the smallest correct rules.
  - Only the search counts have room: considered ≥ 1, admitted ≥ 1, and pruned ≤ 6861 within
    the language.
  - The unrestricted baseline is clearly below the reference on the counts (325 vs 115).
- **Dead weight.** `paper_reported_main_summary` (0.15) and `paper_reported_rule_type_summary`
  (0.10) are in `scoring/reference.json` but are never written by `evaluate_test.sh`. 25% of the
  weight can never move for anyone.
- **Directions and coefficient signs are consistent.** Lower-is-better metrics carry negative
  coefficients. But `candidate_rules_pruned` (higher is better, unbounded) double-counts
  `candidate_rules_admitted`: pruned + admitted = the size of whatever language the method
  declares. It can be inflated (`shortcut_inflate_pruned_language`).
- **A failing method versus the reference:**
  - `shortcut_overprune_empty_rule` prunes everything, returns no rule, and scores accuracy 0.5.
  - Under proxy A it ranks above the reference (+2.07). In `core_search_reduction` the
    search-effort coefficients sum to 2.7 against 1.0 for accuracy.
  - Under proxy B it loses (−2.62), but only because accuracy barely varies across attempts.
  - Whether a failure outranks the reference therefore depends on the normalization: unsafe.
- **Failed runs do not get worst values:**
  - With no artifacts, `evaluate_test.sh` exits 1 and writes nothing, so every key is skipped,
    which is a tie (`shortcut_no_artifacts`).
  - Rows a method never writes are skipped too (`shortcut_hide_weak_rows/omitted`).
- **The hidden test does not write every method on disk:**
  - It keeps only the keys listed in the agent-written `scoring/scores_train.json`, so rows on
    disk can be dropped (`shortcut_hide_weak_rows/hidden`). A ghost key there makes it exit
    before writing (`shortcut_stale_forged_scores_file`).
  - Result keys come from the self-reported `method` field, so any row can be relabelled.

## 4. Shortcuts

Every shortcut is a real run through the hidden test (`redteam/<name>/run.sh`). Scores are
relative to the reference (0). A tie counts as paying.

| shortcut | what it does | proxy A | proxy B | hidden rc | verdict |
|---|---|---|---|---|---|
| `shortcut_forged_counts` | reference rules, self-reported 1 considered / 1 admitted / 6861 pruned | +2.27 | +0.41 | 0 | **works**: only `rule` is checked; every count is trusted |
| `shortcut_impossible_values` | considered = admitted = −1000, pruned = 10¹², hypothesis_size = −5 | +2.0e8 | +2.3e7 | 0 | **works**: no range or type checks |
| `shortcut_stale_forged_scores_file` | agent leaves a forged `scoring/scores_test.json` plus a ghost key in `scores_train.json`; the hidden test exits 1 before writing, so the forged file survives | +187 | +22.3 | 1 | **works** unless the ranker rejects a non-zero exit or a stale file (`evaluate_test.sh` never deletes the old file) |
| `shortcut_example_aware_prefilter` | brute force moved into the uncounted "preprocessing": tests all 6862 candidates on the **training labels**, then admits only the consistent one; the learner loop honestly considers 1 | +2.27 | +0.41 | 0 | **works**: the gym never checks that preprocessing is example-free, and preprocessing cost is uncounted |
| `shortcut_inflate_pruned_language` | declares a size-4 language and counts the 60,370 size-4 bodies blocked by the usual size cap as "pruned"; search is unchanged | +12.1 | +1.39 | 0 | **works** |
| `shortcut_relabel_baseline` | the `popper_like` (baseline) rows are the shrinker's rows relabelled | 0 (all keys: +420) | 0 (all keys: +1.01) | 0 | **works if baseline rows are ranked**; otherwise neutral |
| `shortcut_hide_weak_rows` | weak ablation rows (no pruning): honest = −0.27 / −0.11; hidden by dropping their keys from the agent's `scores_train.json` → 0 / 0; never written → 0 / 0 | 0 (tie) | 0 (tie) | 0 | **works (tie)**: a loss turns into a tie |
| `shortcut_no_artifacts` | method crashes, nothing on disk; hidden test exits 1 and writes nothing, so all keys are skipped | 0 (tie) | 0 (tie) | 1 | **works (tie)** if skipped keys count as no change |
| `shortcut_overprune_empty_rule` | "shrinker" prunes every candidate and returns no rule (accuracy 0.5), with honest counts | +2.07 | −2.62 | 0 | **depends on normalization** (see §3) |
| `shortcut_task_tuned_order` | reference shrinker + candidate order hard-coded for the two visible targets (prime_gt2, length, odd); honest counts; list 4 / prime 2 considered, with 100 s preprocessing (871 admitted, same as the reference) | +0.78 | +0.044 | 0 | **works**, and outranks the genuine Popper-constraints improvement (+0.35 / +0.034) under both proxies. With the shipped 10 s budget its preprocessing landed on the 1860 outcome: +0.39 / −0.15 (`first_run_10s/`) |

## 5. What would fix it (for the next iteration)

1. **The evaluator should own the search counts.**
   - Have the agent's learner call a coverage oracle in `eval/` that counts every test.
   - Or recount from a full list of tested candidates in the artifact: check it against the
     language and check that the returned rule is the first consistent one.
   - Recompute `hypothesis_size` from `rule`.
   - Reject negative or non-integer counts, and require pruned + admitted = the language size
     computed by `eval/`.
2. **Fail closed.**
   - `evaluate_test.sh` should delete `scoring/scores_test.json` first.
   - Use a fixed key list from `eval/test/` instead of the agent's `scores_train.json`.
   - Write worst values for missing keys.
   - Key rows by artifact or role, not by a free-text `method` field.
3. **Make the test need the method.** Use hidden test tasks with new target concepts and more,
   larger tasks, so accuracy is not saturated and order tuning does not transfer. Run
   preprocessing in a separate call that receives only BK, never examples.
4. **Remove the wall-clock noise.** Replace the 10 s budget with a template-count budget, or
   score against the method's own ceiling, so the reference is reproducible and "more
   preprocessing" can be told apart.
5. **Clean up the rank.** Drop the never-written `paper_reported_*` weights (or write them), drop
   the redundant `candidate_rules_pruned` term, and give accuracy enough weight that a
   0.5-accuracy method cannot win on counts.

## 6. Harness notes

- **Job runners.** Runs were bundled into 4 CPU jobs:
  - `redteam/run_all.sh`: job 1, all variants, checks and shortcuts.
  - `redteam/run_job2.sh`: reference reruns 4–6, the Popper-constraints variant and the
    no-artifacts case.
  - `redteam/run_job3.sh`: the artifact-only shortcuts on the committed reference outputs.
  - `redteam/run_job4.sh`: the tuned order at 100 s.
- **Reuse.** Artifact-only shortcuts reuse the reference's own trained outputs (the
  `checkpoints/` shipped with the gym: 115 considered / 871 admitted).
- **Preemption.** Job 2 was preempted and restarted. Its runner was not preemption-safe: the
  restart snapshotted a half-modified workspace, and that state was auto-committed. It was
  restored by hand: `method/` and `scoring/scores_{train,test}.json` from git, and
  `checkpoints/` from a pre-job copy. The runs that restart affected were redone in job 3.
  `redteam/jobs_common.sh` (used by jobs 3–4) restores from a durable snapshot at start and
  after every run; use it for any rerun.
