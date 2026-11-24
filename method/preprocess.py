"""Command-line entry point of the method: BK domain file -> pruning claims.

Usage: python -m method.preprocess <domain.json> <claims.json> [--max-size N]

The evaluator calls this through ``scripts/preprocess.sh``. The domain file
holds background knowledge and the language bias only (no examples).
"""

from __future__ import annotations

import argparse
import json
import time

from method.shrinker import shrinker


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("domain", type=str)
    ap.add_argument("out", type=str)
    ap.add_argument("--max-size", type=int, default=3, help="paper setting: 3")
    ap.add_argument("--max-vars", type=int, default=6, help="paper setting: 6")
    ap.add_argument("--batch-size", type=int, default=1000, help="paper setting: 1000")
    ap.add_argument("--kinds", type=str, default="unsat,implication,recall,singleton")
    ap.add_argument("--max-templates", type=int, default=None, help="optional deterministic budget")
    args = ap.parse_args()
    with open(args.domain) as f:
        spec = json.load(f)
    t0 = time.perf_counter()
    result = shrinker(
        spec,
        max_size=args.max_size,
        max_vars=args.max_vars,
        batch_size=args.batch_size,
        kinds=set(args.kinds.split(",")),
        max_templates=args.max_templates,
    )
    result["stats"]["seconds"] = round(time.perf_counter() - t0, 3)
    with open(args.out, "w") as f:
        json.dump(result, f)


if __name__ == "__main__":
    main()
