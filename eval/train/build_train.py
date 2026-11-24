"""Build the visible train domains and tasks (run once; outputs are committed
to data/train_domains.json and data/train_tasks.json).

Tasks are kept
when the evaluator's learner *without* preprocessing needs at least
``MIN_TESTED`` rule tests and proves optimality within ``BUILD_MAX_TESTED``
(tasks no learner can finish only add a constant to every score); the hardest
such tasks per domain are kept.

Usage: python -m eval.train.build_train [--workers N]
"""

from __future__ import annotations

import argparse
import json
import random
from multiprocessing import Pool
from pathlib import Path

from data import ilp_domains as D
from eval.train import popper_lite as L
from eval.train.evaluate import DOMAINS_FILE, TASKS_FILE

PER_DOMAIN = 5
CANDIDATES = 24
MIN_TESTED = 500
BUILD_MAX_TESTED = 30000  # selection budget (5x the scoring budget)


def train_specs() -> list[dict]:
    return D.train_domains()


_DOMS: dict = {}


def _init(specs):
    for s in specs:
        _DOMS[s["name"]] = L.Domain(s)


def _baseline(task):
    r = L.learn(_DOMS[task["domain"]], task["train_pos"], task["train_neg"], None, BUILD_MAX_TESTED)
    return r["rules_tested"], r["optimality_proven"]


def select(cands: list[dict]) -> list[dict]:
    out = []
    rest = sorted((t for t in cands if t["baseline_proven"]), key=lambda t: -t["baseline_tested"])
    for t in rest:
        if len(out) < PER_DOMAIN and t["baseline_tested"] >= MIN_TESTED:
            out.append(t)
    for t in rest:
        if len(out) < PER_DOMAIN and t not in out:
            out.append(t)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()
    specs = train_specs()
    cands = []
    for i, spec in enumerate(specs):
        cands += D.candidate_tasks(spec, random.Random(300 + i), CANDIDATES, D.TARGET_SIZES)
    with Pool(args.workers, initializer=_init, initargs=(specs,)) as pool:
        res = pool.map(_baseline, cands, chunksize=1)
    for t, (tested, proven) in zip(cands, res):
        t["baseline_tested"] = tested
        t["baseline_proven"] = proven
    tasks = []
    for spec in specs:
        chosen = select([t for t in cands if t["domain"] == spec["name"]])
        for k, t in enumerate(chosen):
            t["name"] = f"{spec['name']}_t{k}"
            tasks.append(t)
    DOMAINS_FILE.write_text(json.dumps(specs, separators=(",", ":")) + "\n")
    TASKS_FILE.write_text(json.dumps(tasks, indent=1) + "\n")
    for t in tasks:
        print(t["name"], t["baseline_tested"], t["baseline_proven"], t["target"])


if __name__ == "__main__":
    main()
