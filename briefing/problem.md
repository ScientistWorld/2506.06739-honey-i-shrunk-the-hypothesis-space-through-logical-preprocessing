# Problem Definition

## Research Question

Can an inductive logic programming learner solve relational concept-learning tasks while searching a smaller hypothesis space, without losing the best predictive hypothesis?

## Why It Matters

ILP hypothesis spaces grow combinatorially with the number of predicates, variables, and body literals. A useful system should avoid exploring rules that cannot help any optimal solution, while still preserving the declarative guarantees and predictive behavior expected from ILP.

## Success Criteria

A successful solution learns definite-clause hypotheses from finite background facts and labeled examples. It should preserve balanced predictive accuracy against an unshrunk learner and reduce a machine-independent search-effort measure, here the number of candidate rules considered before finding the best hypothesis.
