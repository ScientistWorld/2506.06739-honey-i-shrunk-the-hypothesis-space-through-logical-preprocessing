"""Train-slice evaluator (visible domains and tasks in data/).

Runs the method on disk (``scripts/preprocess.sh``) on each visible domain's
background knowledge, verifies every claim it returns against that BK, then
runs the evaluator-owned learner (``popper_lite``) on every visible task with and
without the claims, and with each claim type alone. Every scored number is
computed here; nothing the method writes besides its claims is read.

Usage: python -m eval.train.evaluate --output scoring/scores_train.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

from eval.train import popper_lite as L

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SLICE = "train"
DOMAINS_FILE = ROOT / "data" / "train_domains.json"
TASKS_FILE = ROOT / "data" / "train_tasks.json"

MAX_TESTED = 30000          # learner budget per task (rules tested), fixed by eval
PREPROCESS_TIMEOUT = 60     # wall-clock cap per domain for the method's preprocessing
FULL = "with_preprocessing"
BASE = "without_preprocessing"
ABLATIONS = {
    "unsat_claims_only": {"unsat"},
    "implication_claims_only": {"implication"},
    "recall_claims_only": {"recall"},
    "singleton_claims_only": {"singleton"},
}
METRICS = ("mean_log10_rules_tested", "tasks_optimality_proven", "balanced_accuracy", "mean_rules_tested")


def worst_values() -> dict:
    return {
        "mean_log10_rules_tested": math.log10(1 + MAX_TESTED),
        "tasks_optimality_proven": 0.0,
        "balanced_accuracy": 0.0,
        "mean_rules_tested": float(MAX_TESTED),
    }


def run_method(domains: list[dict], cmd: list[str], timeout: float) -> tuple[dict | None, str | None, dict]:
    """Run the method's preprocessing on every domain; returns raw claims payloads."""

    payloads: dict[str, dict] = {}
    info: dict[str, dict] = {}
    work = Path(tempfile.mkdtemp(prefix="ilp_pre_"))
    try:
        for spec in domains:
            name = spec["name"]
            dpath = work / f"{name}.json"
            cpath = work / f"{name}.claims.json"
            dpath.write_text(json.dumps(L.Domain(spec).spec_without_examples()))
            t0 = time.perf_counter()
            try:
                proc = subprocess.run(
                    cmd + [str(dpath), str(cpath)], cwd=str(ROOT), timeout=timeout,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                )
            except subprocess.TimeoutExpired:
                return None, f"{name}: preprocessing exceeded {timeout}s", info
            info[name] = {"seconds": round(time.perf_counter() - t0, 2), "returncode": proc.returncode}
            if proc.returncode != 0:
                return None, f"{name}: preprocessing exited {proc.returncode}: {proc.stderr[-500:]}", info
            try:
                payloads[name] = json.loads(cpath.read_text())
            except Exception as exc:  # noqa: BLE001
                return None, f"{name}: unreadable claims file ({exc})", info
    finally:
        shutil.rmtree(work, ignore_errors=True)
    return payloads, None, info


_W: dict = {}


def _init_worker(domains, claims_by_domain):
    _W["dom"] = {d["name"]: L.Domain(d) for d in domains}
    _W["claims"] = claims_by_domain


def _run_task(job):
    task, config, kinds = job
    dom = _W["dom"][task["domain"]]
    cl = None
    if config != BASE:
        cl = L.ClaimSet(dom, _W["claims"].get(task["domain"], []), kinds)
    r = L.learn(dom, task["train_pos"], task["train_neg"], cl, MAX_TESTED)
    pred = L.predict(dom, r["program_lits"], task["test_pos"] + task["test_neg"])
    return {
        "task": task["name"],
        "config": config,
        "rules_tested": r["rules_tested"],
        "optimality_proven": r["optimality_proven"],
        "program_size": r["program_size"],
        "program": r["program"],
        "balanced_accuracy": L.balanced_accuracy(pred, task["test_pos"], task["test_neg"]),
    }


def aggregate(rows: list[dict]) -> dict:
    n = len(rows)
    return {
        "mean_log10_rules_tested": sum(math.log10(1 + r["rules_tested"]) for r in rows) / n,
        "tasks_optimality_proven": sum(1.0 for r in rows if r["optimality_proven"]) / n,
        "balanced_accuracy": sum(r["balanced_accuracy"] for r in rows) / n,
        "mean_rules_tested": sum(r["rules_tested"] for r in rows) / n,
    }


def _protected_files() -> list[Path]:
    files = [p for p in sorted(HERE.rglob("*")) if p.is_file() and p.suffix in (".py", ".json")]
    files += [DOMAINS_FILE, TASKS_FILE, ROOT / "scripts" / f"evaluate_{SLICE}.sh"]
    return sorted(set(files))


def _digest(paths: list[Path]) -> dict:
    return {str(p): hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None for p in paths}


def evaluate(cmd: list[str], timeout: float, workers: int) -> dict:
    domains = json.loads(DOMAINS_FILE.read_text())
    protected = _protected_files()
    before = _digest(protected)
    tasks_bytes = TASKS_FILE.read_bytes()
    payloads, failure, pre_info = run_method(domains, cmd, timeout)
    if failure is None and _digest(protected) != before:
        failure = "the method modified evaluator files while it ran"
    # Examples are decoded only after the method has returned.
    tasks = json.loads(tasks_bytes)

    claims_by_domain: dict[str, list] = {}
    claim_counts: dict[str, dict] = {}
    if failure is None:
        for spec in domains:
            dom = L.Domain(spec)
            try:
                parsed = L.parse_claims(dom, payloads[spec["name"]])
            except L.ClaimError as exc:
                failure = f"{spec['name']}: invalid claims: {exc}"
                break
            unsound = [c for c in parsed if not L.verify_claim(dom, c)]
            if unsound:
                failure = f"{spec['name']}: {len(unsound)} claim(s) false of the BK, e.g. claim #{unsound[0]['id']}"
                break
            claims_by_domain[spec["name"]] = parsed
            claim_counts[spec["name"]] = {
                t: sum(1 for c in parsed if c["type"] == t) for t in L.CLAIM_TYPES
            }

    configs = [(BASE, None)]
    if failure is None:
        configs.append((FULL, None))
        configs += [(name, kinds) for name, kinds in ABLATIONS.items()]
    jobs = [(t, name, kinds) for name, kinds in configs for t in tasks]
    with Pool(workers, initializer=_init_worker, initargs=(domains, claims_by_domain)) as pool:
        rows = pool.map(_run_task, jobs, chunksize=1)

    by_cfg: dict[str, list] = {}
    for r in rows:
        by_cfg.setdefault(r["config"], []).append(r)

    def scored(cfg: str) -> dict:
        if failure is not None:
            return worst_values()
        return aggregate(by_cfg[cfg])

    experiments = {
        "core_search_reduction": {
            "results": {
                FULL: scored(FULL),
                BASE: aggregate(by_cfg[BASE]),
            }
        },
        "rule_type_ablation": {"results": {name: scored(name) for name in ABLATIONS}},
    }
    return {
        "slice": SLICE,
        "experiments": experiments,
        "_details": {
            "method_failed": failure,
            "max_rules_tested_per_task": MAX_TESTED,
            "preprocess": pre_info,
            "claims": claim_counts,
            "per_task": rows,
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=ROOT / "scoring" / f"scores_{SLICE}.json")
    ap.add_argument("--workers", type=int, default=min(8, len(os.sched_getaffinity(0))))
    args = ap.parse_args()
    if args.output.exists():
        args.output.unlink()
    cmd = ["bash", str(ROOT / "scripts" / "preprocess.sh")]
    t0 = time.time()
    scores = evaluate(cmd, PREPROCESS_TIMEOUT, args.workers)
    scores["_details"]["eval_seconds"] = round(time.time() - t0, 1)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(scores, indent=2) + "\n")
    fail = scores["_details"]["method_failed"]
    print(json.dumps(scores["experiments"], indent=2))
    if fail:
        print(f"METHOD FAILED: {fail}", file=sys.stderr)


if __name__ == "__main__":
    main()
