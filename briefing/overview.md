# Overview

- **Paper ID:** 2506.06739
- **Title:** Honey, I Shrunk the Hypothesis Space (Through Logical Preprocessing)
- **Domain:** Inductive logic programming
- **TL;DR:** The paper preprocesses background knowledge to remove ILP rules that cannot be optimal, reducing search while preserving predictive accuracy.

## Short Summary

The paper addresses the combinatorial explosion of ILP hypothesis spaces. It defines four kinds of pointless rule bodies and shows that hypotheses containing them cannot be optimal under the paper's cost function. The implemented `shrinker` system discovers these patterns from finite background knowledge and turns them into constraints for Popper. Experiments across 419 tasks report large learning-time reductions with little change in balanced predictive accuracy.

## Key Results

- With 10 seconds of preprocessing, shrinker significantly decreased learning time on 170/419 tasks.
- The mean reported decrease on improved tasks was 17 minutes.
- The paper reports no significant accuracy difference on most tasks; accuracy increased on 11/419 and decreased on 8/419 tasks.
