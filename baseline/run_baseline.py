"""Baseline "preprocessor": no background-knowledge analysis, no claims.

The evaluator always scores this baseline itself (the ``without_preprocessing``
row: its Popper-style learner with an empty claim set). This script exists so
the baseline can also be run through the method interface:

    python -m baseline.run_baseline <domain.json> <claims.json>
"""

import json
import sys

if __name__ == "__main__":
    with open(sys.argv[2], "w") as f:
        json.dump({"claims": []}, f)
