"""Build the hidden test domains and tasks (run once; outputs are committed).

Hidden domains use the same domain families as the visible ones, but with
different sizes, seeds and structural variants, and with opaque predicate,
type and constant names. Target programs are new random draws. Tasks are kept
when the evaluator's learner *without* preprocessing needs at least
``MIN_TESTED`` rule tests and proves optimality within ``BUILD_MAX_TESTED``
(tasks no learner can finish only add a constant to every score); the hardest
such tasks per domain are kept.

Usage: python -m eval.test.build_hidden [--workers N]
"""

from __future__ import annotations

import argparse
import json
import random
from multiprocessing import Pool
from pathlib import Path

from data import ilp_domains as D
from eval.test import popper_lite as L
from eval.test.evaluate import DOMAINS_FILE, TASKS_FILE

PER_DOMAIN = 5
CANDIDATES = 24
MIN_TESTED = 500
BUILD_MAX_TESTED = 30000  # selection budget (5x the scoring budget)


def hidden_specs() -> list[dict]:
    fams = [
        D._spec("numbers", D.numbers(32, random.Random(9101), variant=True)),
        D._spec("lists", D.lists(40, "abeiloru", "aeiou", 5, random.Random(9102), variant=True)),
        D._spec("trains", D.trains(28, random.Random(9103), variant=True)),
        D._spec("zendo", D.zendo(32, random.Random(9104), variant=True)),
        D._spec("kinship", D.kinship(40, random.Random(9105), variant=True)),
        D._spec("grid", D.grid(6, 7, random.Random(9106), variant=True)),
    ]
    rng = random.Random(9100)
    order = list(range(len(fams)))
    rng.shuffle(order)
    return [obfuscate(fams[j], f"h{i + 1}", random.Random(9200 + i)) for i, j in enumerate(order)]


def obfuscate(spec: dict, name: str, rng: random.Random) -> dict:
    preds = sorted(spec["types"])
    rng.shuffle(preds)
    pmap = {p: f"r{i:02d}" for i, p in enumerate(preds)}
    tnames = sorted({t for ts in spec["types"].values() for t in ts})
    rng.shuffle(tnames)
    tmap = {t: f"t{i}" for i, t in enumerate(tnames)}
    consts = sorted({c for rows in spec["facts"].values() for r in rows for c in r})
    rng.shuffle(consts)
    cmap = {c: f"k{i}" for i, c in enumerate(consts)}
    return {
        "name": name,
        "types": {pmap[p]: [tmap[t] for t in ts] for p, ts in spec["types"].items()},
        "facts": {pmap[p]: sorted([cmap[c] for c in r] for r in rows) for p, rows in spec["facts"].items()},
        "head": {"pred": "target", "types": [tmap[spec["head"]["types"][0]]]},
        "body_preds": sorted(pmap[p] for p in spec["body_preds"]),
        "max_body": spec["max_body"],
        "max_vars": spec["max_vars"],
    }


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
    specs = hidden_specs()
    cands = []
    for i, spec in enumerate(specs):
        cands += D.candidate_tasks(spec, random.Random(9300 + i), CANDIDATES, D.TARGET_SIZES)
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
