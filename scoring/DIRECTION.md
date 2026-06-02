# Research Direction

## Research Problem

This benchmark studies how to reduce the search space of inductive logic programming over finite relational background knowledge while preserving the optimal predictive hypothesis.

## Core Contribution

The contribution area is declarative preprocessing for ILP hypothesis spaces: discovering rule-body patterns that are redundant, impossible, or non-discriminative before task-specific search begins.

## Approach Scope

Scientists may improve the discovery of pointless rules, the ordering or batching of templates, the conversion of discovered patterns into constraints, or the way the ILP search consumes constraints. They should stay within finite, closed-world, definite-clause relational learning.

## Out of Bounds

Switching to neural, tree-based, propositional, or memorization-based classifiers is out of bounds. Expanding the background facts, adding new body predicates, or changing the labeled examples is also out of bounds for score comparisons because it changes the problem rather than improving hypothesis-space reduction.
