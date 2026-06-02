# Experiment Overview

## core_search_reduction

Tests whether the main claimed efficiency effect appears on the finite benchmark: the same relational learning tasks should be solved while requiring less candidate-rule search. The purpose is to evaluate search-space reduction independently of machine speed.

## accuracy_preservation

Tests whether the efficiency gain comes without losing predictive quality. This experiment checks that the restricted search space still allows hypotheses that classify held-out positive and negative examples as well as the unrestricted baseline.

## rule_type_ablation

Tests whether smaller parts of the preprocessing restriction set still have measurable pruning effects. Each scored run enables one restriction family and checks candidate search reduction under the same held-out classification objective.
