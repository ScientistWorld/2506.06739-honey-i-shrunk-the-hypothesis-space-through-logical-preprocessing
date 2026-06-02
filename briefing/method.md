# Paper's Method

## Key Contribution

The paper introduces `shrinker`, a preprocessing system for ILP. It uses only background knowledge, before seeing the training examples for a particular task, to identify body patterns that cannot appear in an optimal definite-clause hypothesis.

## Approach

The method finds four classes of pointless rules:

- Unsatisfiable rules, whose bodies have no grounding in the closed-world background knowledge.
- Implication-reducible rules, where a captured body literal is entailed by the remaining body literals.
- Recall-reducible rules, where background relation recall/functionality means multiple literals force variable equalities and one literal is redundant.
- Singleton-reducible rules, where a total relation literal contains variables that otherwise occur only once.

The discovered patterns are converted to constraints on the ILP hypothesis generator, so the learner never searches hypotheses containing these non-optimal rule bodies. The paper instantiates this by bootstrapping Popper, a constraint-based ILP system. This compact reproduction uses a finite Popper-style rule generator: candidate bodies are represented as `body_literal` facts in Clingo, and the shrinker emits ASP constraints that block candidates containing pointless subrules before the local closed-world tester scores any hypothesis.

## Main Claims

The central claim is that background-knowledge preprocessing can substantially reduce ILP learning time while maintaining predictive accuracy and preserving optimal hypotheses. Secondary claims are that each pointless-rule type can contribute to speedups, and that increasing preprocessing time can help but 10 seconds is often enough.
