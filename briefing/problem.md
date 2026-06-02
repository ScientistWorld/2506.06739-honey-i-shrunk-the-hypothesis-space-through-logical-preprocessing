# Problem Definition

## Research Question

Can an inductive logic programming learner solve relational concept-learning tasks while searching a smaller hypothesis space, without losing the best predictive hypothesis?

## Why It Matters

ILP hypothesis spaces grow combinatorially with the number of predicates, variables, and body literals. A useful system should reduce the amount of candidate-rule search needed to solve a task while still preserving the declarative guarantees and predictive behavior expected from ILP.

## Success Criteria

A successful solution learns definite-clause hypotheses from finite background facts and labeled examples. It should preserve balanced predictive accuracy against an unrestricted rule-search baseline and reduce a machine-independent search-effort measure, here candidate-rule evaluations before finding the selected hypothesis.
