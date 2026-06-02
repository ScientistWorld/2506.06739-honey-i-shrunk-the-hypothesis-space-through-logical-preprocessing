# Test Evaluation Slice

This held-out slice scores the same checkpoint artifact contract as the train slice,
but recomputes `balanced_accuracy` from each artifact's learned `rule` on held-out
closed-world examples instead of trusting method-reported accuracy fields. It also
scores `candidate_rules_admitted`, matching the train-side search-space metric while
withholding the held-out examples from train feedback.

When `scoring/scores_train.json` exists, the evaluator aligns to its
`experiments.<name>.results` keys and fails if any train-scored method entry is absent
from the test artifacts. It does not import from `method/` and does not rerun learning.
