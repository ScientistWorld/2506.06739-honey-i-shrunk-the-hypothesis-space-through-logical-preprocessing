# Paper's Method

## Key Contribution

The paper introduces `shrinker`, a preprocessing system for ILP. It uses only the background knowledge (BK), before seeing any training examples, to find *pointless rules*: rule bodies that cannot appear in an optimal hypothesis. It then removes every hypothesis containing them from the hypothesis space of a constraint-based ILP system (Popper).

## Approach (as reproduced in `method/`)

Algorithm 1 combines three searches:

- **Unsatisfiable and implication-reducible rules (Algorithm 2).** Build all well-typed, connected body templates of at most `max_size=3` literals and `max_vars=6` variables in ascending size, in batches of 1000. Check each against the BK under the closed-world assumption.
  - A template is *unsatisfiable* if it has no grounding (Def. 8).
  - It is *implication reducible* if a captured literal holds in every grounding of the other literals (Def. 10).
  - Only minimal templates are kept; any specialisation of a pointless template is pointless (Props. 1-2).
  - The paper stops Algorithm 2 after a 10 s timeout. The reproduction enumerates the size-3 template space exhaustively instead, which takes under 2 s per domain here, so the output does not depend on machine speed.
- **Recall-reducible rules (Algorithm 3).** For each relation and subset of input argument positions, compute the maximum number of answer substitutions. A rule with more literals than that recall, sharing the inputs, contains a redundant literal (Def. 11, Prop. 4).
- **Singleton-reducible rules (Sec. 4.3).** For each relation, find the argument positions in which it is total over the typed domain. A literal whose other variables occur nowhere else in the rule is redundant (Defs. 13-14, Prop. 8).

The output is a set of claims (`unsat`, `implication`, `recall`, `singleton`). The evaluator verifies them and turns them into constraints on its Popper-style generator, the counterpart of Sec. 4.6's ASP constraints. `method/asp_checks.py` re-checks the unsatisfiable and implication claims with clingo, using the paper's `sat_*` / `aux_*` ASP formulation.

## Main Claims

- **Q1:** preprocessing substantially reduces learning time while maintaining predictive accuracy (170/419 tasks faster, 3/419 slower).
- **Q2:** each type of pointless rule can reduce learning time on its own; implication-reducible rules matter most.
- **Q3:** more preprocessing time can help, but not commensurably; 10 s is usually enough.

## Known limits (from the paper)

- Finite BK, closed world, noiseless BK, monotonic (definite) programs.
- Templates are enumerated by brute force. The authors name ordering templates by impact as future work.
- Recall-reducible pruning can remove a rule whose smaller equivalent needs a repeated variable, which Popper's language cannot express. This is the source of the paper's 8/419 accuracy decreases.
