# Research Direction

## Research Problem

Hypothesis-space reduction for inductive logic programming: given only finite, closed-world background knowledge and a language bias, find candidate rules that cannot belong to an optimal hypothesis for any set of examples, so a constraint-based learner never has to test them.

## Core Contribution

The contribution area is BK-only, example-independent preprocessing that soundly shrinks the hypothesis space of an ILP system, reducing search without changing which programs are optimal.

## Approach Scope

Any procedure that reads the BK and language bias and emits claims in the evaluator's vocabulary is in scope. That includes deciding which candidate rule bodies to analyse and in what order, finding larger or new kinds of redundancy that the vocabulary can express (for example implied sub-bodies or variable merges), and making the analysis faster so more fits in the time cap.

## Out of Bounds

- Using examples or task labels, or reading the hidden test files.
- Modifying the evaluator's learner, budget, tasks or metrics.
- Emitting claims that are false of the BK.
- Hard-coding facts about particular domains instead of deriving them from the BK at run time.
