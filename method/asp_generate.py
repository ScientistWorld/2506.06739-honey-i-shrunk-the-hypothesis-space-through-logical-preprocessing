"""ASP-side candidate filtering for shrinker constraints.

The paper's method does not merely learn a different classifier: it derives
logical constraints from the background knowledge and injects those constraints
into Popper's ASP generate stage.  This module implements that same interface
for the compact finite benchmark used in this reproduction.  The learner still
tests hypotheses with the local closed-world evaluator, but the candidate set
it receives is produced by Clingo under generated shrinker constraints.
"""

from __future__ import annotations

from dataclasses import dataclass

from method.logic import Atom, Rule
from method.shrinker import ShrinkerResult, canonical_body, violates_shrinker


@dataclass(frozen=True)
class AspGenerationResult:
    accepted_indices: list[int]
    pruned_indices: list[int]
    used_clingo: bool
    constraint_counts: dict[str, int]


def constrained_candidate_indices(
    rules: list[Rule],
    shrink: ShrinkerResult | None,
    kinds: set[str] | None = None,
) -> AspGenerationResult:
    """Return candidate rule indices admitted by the ASP generator.

    For unsatisfiable and implication-reducible subrules, the generated ASP
    constraints mirror Popper's ``body_literal`` constraints: a candidate rule
    is blocked when its body contains every literal in a pointless subrule.
    Recall and singleton reductions depend on aggregate/count structure over a
    whole candidate body, so the finite reproduction emits precomputed blocker
    facts and lets the same ASP generator exclude them.
    """

    if shrink is None:
        return AspGenerationResult(
            accepted_indices=list(range(len(rules))),
            pruned_indices=[],
            used_clingo=False,
            constraint_counts={},
        )

    kinds = {"unsat", "implication", "recall", "singleton"} if kinds is None else kinds
    try:
        import clingo  # type: ignore
    except Exception:
        accepted = [
            i for i, rule in enumerate(rules) if not violates_shrinker(rule, shrink, kinds=kinds)
        ]
        accepted_set = set(accepted)
        return AspGenerationResult(
            accepted_indices=accepted,
            pruned_indices=[i for i in range(len(rules)) if i not in accepted_set],
            used_clingo=False,
            constraint_counts=_constraint_counts(shrink, kinds),
        )

    literal_ids: dict[Atom, int] = {}

    def lid(atom: Atom) -> int:
        atom = canonical_body((atom,))[0]
        if atom not in literal_ids:
            literal_ids[atom] = len(literal_ids)
        return literal_ids[atom]

    lines: list[str] = [
        "accepted(R) :- candidate(R), not blocked(R).",
        "blocked(R) :- contains_pointless(R,P), pointless_size(P,N), "
        "N = #count { L : pointless_literal(P,L), body_literal(R,L) }.",
        "blocked(R) :- finite_blocked(R).",
        "#show accepted/1.",
        "#show blocked/1.",
    ]

    for i, rule in enumerate(rules):
        lines.append(f"candidate(r{i}).")
        for atom in rule.canonical_body():
            lines.append(f"body_literal(r{i},l{lid(atom)}).")

    pointless_id = 0
    for pointless in shrink.pointless_rules:
        if pointless.kind not in kinds:
            continue
        body = tuple(canonical_body(pointless.body))
        lines.append(f"pointless_size(p{pointless_id},{len(body)}).")
        for atom in body:
            lines.append(f"pointless_literal(p{pointless_id},l{lid(atom)}).")
        for i, rule in enumerate(rules):
            rule_body = set(rule.canonical_body())
            if set(body) <= rule_body:
                lines.append(f"contains_pointless(r{i},p{pointless_id}).")
        pointless_id += 1

    structural_kinds = kinds.intersection({"recall", "singleton"})
    if structural_kinds:
        for i, rule in enumerate(rules):
            if violates_shrinker(rule, shrink, kinds=structural_kinds):
                lines.append(f"finite_blocked(r{i}).")

    ctl = clingo.Control(["-Wnone"])
    ctl.add("base", [], "\n".join(lines))
    ctl.ground([("base", [])])

    accepted: set[int] = set()
    blocked: set[int] = set()
    with ctl.solve(yield_=True) as handle:
        model = next(iter(handle), None)
        if model is not None:
            for symbol in model.symbols(shown=True):
                idx = int(str(symbol.arguments[0])[1:])
                if symbol.name == "accepted":
                    accepted.add(idx)
                elif symbol.name == "blocked":
                    blocked.add(idx)

    return AspGenerationResult(
        accepted_indices=sorted(accepted),
        pruned_indices=sorted(blocked),
        used_clingo=True,
        constraint_counts=_constraint_counts(shrink, kinds),
    )


def _constraint_counts(shrink: ShrinkerResult, kinds: set[str]) -> dict[str, int]:
    counts = {kind: 0 for kind in ("unsat", "implication", "recall", "singleton")}
    for pointless in shrink.pointless_rules:
        if pointless.kind in counts and pointless.kind in kinds:
            counts[pointless.kind] += 1
    if "recall" in kinds:
        counts["recall"] = len(shrink.recall_constraints)
    if "singleton" in kinds:
        counts["singleton"] = len(shrink.total_constraints)
    return {key: value for key, value in counts.items() if key in kinds}
