# Evaluation

## What is scored

The evaluator owns the learner and counts everything. A submission is the program behind `scripts/preprocess.sh`:

```
bash scripts/preprocess.sh <domain.json> <claims.json>
```

It is called once per domain with a domain file (BK and language bias, **no examples**) and must write a claims file within **60 seconds of wall-clock time per domain** (a timeout fails the run). The evaluator then:

1. checks every claim's format and verifies every claim against that domain's BK (closed world);
2. runs its own learner on every task of the domain, with all claims, with the claims of one type only (ablation), and with no claims (baseline);
3. scores the learner's behaviour on those runs.

Train domains and tasks are visible (`data/train_domains.json`, `data/train_tasks.json`; `scripts/evaluate_train.sh`). Hidden domains and tasks live only in `eval/test/` and are scored by `scripts/evaluate_test.sh`. Hidden domains come from the same families as the visible ones (numbers, lists, trains, Zendo-like structures, kinship, grids) but have different sizes, seeds, some extra relations, and opaque predicate / type / constant names. Their target concepts are new.

## Domain file

```json
{"name": "...", "types": {"pred": ["type", ...]}, "facts": {"pred": [["c1", "c2"], ...]},
 "head": {"pred": "target", "types": ["type"]}, "body_preds": ["pred", ...],
 "max_body": 5, "max_vars": 5}
```

## Claims file

`{"claims": [ ... ]}` with at most 50,000 claims. Variables are capitalised strings; within a literal no variable repeats; patterns have at most 6 literals. A claim is a statement about the BK. If it is true, the evaluator uses it to skip rules; if any claim is false, or the file is malformed, the run fails.

| type | fields | true of the BK when | effect on the learner |
|---|---|---|---|
| `unsat` | `body` | the body has no grounding | rules containing the body (and all their specialisations) are skipped |
| `implication` | `body`, `implied` (index) | the implied literal's variables all occur in the other literals, and every grounding of the other literals makes it true | same |
| `implied_body` | `body` (may be empty), `implied` (literals), `attach` (optional variables of `implied`) | every grounding of `body`, combined with every typed value of the `attach` variables, extends to a grounding of `implied` | a rule containing both, in which the variables of `implied` that are neither in `body` nor attached occur nowhere else (not in the head), is skipped. If there are no such variables, its specialisations are skipped too |
| `singleton` | `pred`, `total` (argument positions) | for every typed value combination at the `total` positions some fact exists | a rule whose `pred` literal has all its other arguments occurring only in that literal is skipped (it can still be specialised) |
| `recall` | `pred`, `inputs` (positions), `max` | no value of the input positions has more than `max` distinct values at the other positions | a rule with more than `max` `pred` literals that share the inputs but differ elsewhere is skipped, with its specialisations |
| `merge` | `body`, `merge` (variable pairs) | every grounding gives each pair equal values, and merging them removes a literal without repeating a variable inside a literal | rules containing the body are skipped, with their specialisations |

Patterns match rules by an injective renaming of variables. A *typed value* of a type is any constant that occurs at a position of that type in the BK. A skipped rule whose smaller equivalent the learner has already tested takes on that rule's outcome.

## Metrics (per configuration, averaged over the tasks)

- `mean_log10_rules_tested` (lower is better; primary): mean over tasks of `log10(1 + rules tested)`. The learner tests rules in a fixed canonical order. A task stops when optimality is proved or after 6,000 tested rules (the analogue of the paper's 60-minute Popper limit; without preprocessing the learner exhausts it on many tasks).
- `tasks_optimality_proven` (higher is better): fraction of tasks where the learner proved optimality within budget.
- `balanced_accuracy` (higher is better; constraint): `0.5 * (TP/(TP+FN) + TN/(TN+FP))` of the learned program on held-out examples of the task.
- `mean_rules_tested`: arithmetic mean of rules tested (reported, not scored).

All counts are produced by the evaluator, which is deterministic. They do not depend on machine speed, except through the 60-second preprocessing cap.

## Experiments

- `core_search_reduction`: rows `with_preprocessing` (the submission's claims) and `without_preprocessing` (no claims; fixed by the evaluator).
- `rule_type_ablation`: rows `unsat_claims_only`, `implication_claims_only`, `recall_claims_only`, `singleton_claims_only`. Each keeps only the submission's claims of that type.

A failed run (crash, timeout, malformed or false claim, or modified evaluator files) scores the worst value of every metric in every `with_preprocessing` and ablation row: `log10(6001)` for search, `0` for the fraction proven, `0` for accuracy.
