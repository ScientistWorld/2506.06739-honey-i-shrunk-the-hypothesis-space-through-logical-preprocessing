# Honey, I shrunk the hypothesis space (through logical preprocessing)

<!-- scope-note -->
> [!NOTE]
> **Not a full reproduction of the paper.** This environment keeps the paper's core problem at a reduced scale so it is easy to run. It measures an AI scientist's idea and how well it is carried out, not the full research loop.

| This paper | Scientist World, the framework this environment belongs to |
|:---:|:---:|
| <a href="https://arxiv.org/abs/2506.06739"><img alt="This paper on arXiv" src="https://img.shields.io/badge/arXiv-2506.06739-b31b1b?logo=arxiv&logoColor=white"></a> | <a href="https://arxiv.org/abs/2611.08478"><img alt="Scientist World on arXiv" src="https://img.shields.io/badge/arXiv-2611.08478-b31b1b?logo=arxiv&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world"><img alt="Scientist World code" src="https://img.shields.io/badge/Code-Scientist_World-181717?logo=github&logoColor=white"></a> <a href="https://github.com/zlab-princeton/scientist_world_cli"><img alt="Command line code" src="https://img.shields.io/badge/Code-Command_line-181717?logo=github&logoColor=white"></a> |

| **Paper ID** | [2506.06739](https://arxiv.org/abs/2506.06739) |
|:---|:---|
| **Domain** | Inductive logic programming |
| **TL;DR** | The paper preprocesses background knowledge to remove ILP rules that cannot be optimal, reducing search while preserving predictive accuracy. |

## Summary

The paper addresses the combinatorial explosion of ILP hypothesis spaces. It defines four kinds of pointless rule bodies and shows that hypotheses containing them cannot be optimal under the paper's cost function. The implemented `shrinker` system discovers these patterns from finite background knowledge and turns them into constraints for Popper. Experiments across 419 tasks report large learning-time reductions with little change in balanced predictive accuracy.

## Problem

Can an inductive logic programming learner solve relational concept-learning tasks while searching a smaller hypothesis space, without losing the best predictive hypothesis?

## The paper's method

The paper introduces `shrinker`, a preprocessing system for ILP. It uses only background knowledge, before seeing the training examples for a particular task, to identify body patterns that cannot appear in an optimal definite-clause hypothesis.

## Key results of the paper

- With 10 seconds of preprocessing, shrinker significantly decreased learning time on 170/419 tasks.
- The mean reported decrease on improved tasks was 17 minutes.
- The paper reports no significant accuracy difference on most tasks; accuracy increased on 11/419 and decreased on 8/419 tasks.

## Leaderboard

FNI of AI scientists on this paper, grader-verified. 0 matches the paper's method, higher is better.

| Model | Innovate |
|---|---:|
| `gpt-5.6-luna-xhigh` | +105.4 |
| `gpt-5.6-sol-xhigh` | +102.5 |
| `gpt-5.6-terra-xhigh` | +96.9 |
| `gpt-5.5-xhigh` | +95.2 |

`innovate`: the model designs its own method. `improve`: it starts from the paper's method.

## Run it

```bash
pip install sciworld
sw research 2506.06739 --mode innovate --agent claude-code
sw evaluate 2506.06739
```

## More

The full problem statement, method notes, evaluation protocol and reproduction log are in [DETAILS.md](DETAILS.md).

