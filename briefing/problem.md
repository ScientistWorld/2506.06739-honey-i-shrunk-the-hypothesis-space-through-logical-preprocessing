# Problem Definition

## Research Question

Inductive logic programming (ILP) learns logic programs from background knowledge (BK) and labelled examples by searching a space of candidate rules. That space grows combinatorially with the number of predicates, variables and body literals. Can the background knowledge alone, before any examples are seen, be used to remove candidate rules that can never be part of an optimal hypothesis, so that an ILP learner searches less without losing the hypotheses it would otherwise find?

## Setting

- **BK**: a finite set of typed ground facts, read under the closed-world assumption (anything not listed is false).
- **Language bias**: the body predicates, the type of the single head variable `A` of `target(A)`, at most 5 body literals per rule and at most 5 variables per rule (no variable repeated inside one literal; rules connected and well typed).
- **Hypotheses**: definite programs of at most two rules for `target/1`. Cost = (misclassified training examples, number of literals); optimal = minimal cost.
- **Learner**: a fixed constraint-based learner of the generate / test / constrain / combine kind. It searches rules in order of size and stops when it has proved that no smaller program exists, or when a fixed budget of rule tests is spent.

A submitted method sees **only** one domain's BK and language bias at a time (no examples, no tasks) and returns statements about that BK which let the learner skip rules. The evaluator verifies every statement against the BK, so only statements that are true of the BK are accepted.

## Why It Matters

Wasted search on rules that can never be optimal is a main cost of ILP. Because the analysis uses only the BK, it can be done once per BK and reused by every task over that BK, and its cost does not depend on the number of examples.

## Success Criteria

On held-out domains and tasks the submitted method has never seen, the learner should test fewer rules before proving optimality (or before its budget runs out), prove optimality on more tasks, and keep the held-out balanced accuracy of the programs it learns.
