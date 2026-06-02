"""Reproduction of the paper's shrinker preprocessing algorithm.

This implementation follows Algorithm 1 at finite scale: it materializes BK as
facts, builds small templates, checks unsatisfiable and implication-reducible
rules under the closed-world assumption, computes recall constraints from
ground substitution counts, and detects total literals for singleton pruning.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from itertools import combinations, islice, product
from time import monotonic
from typing import Iterable

from method.logic import Atom, FactBase, Rule
from method.asp_checks import body_implies_literal as asp_body_implies_literal
from method.asp_checks import body_satisfiable as asp_body_satisfiable
from method.asp_checks import clingo_available


@dataclass(frozen=True)
class PointlessRule:
    kind: str
    body: tuple[Atom, ...]
    detail: str

    def to_json(self) -> dict:
        return {
            "kind": self.kind,
            "body": [str(a) for a in self.body],
            "detail": self.detail,
        }


@dataclass(frozen=True)
class RecallConstraint:
    pred: str
    input_positions: tuple[int, ...]
    recall: int


@dataclass(frozen=True)
class TotalConstraint:
    pred: str
    total_positions: tuple[int, ...]


@dataclass
class ShrinkerResult:
    pointless_rules: list[PointlessRule]
    recall_constraints: list[RecallConstraint]
    total_constraints: list[TotalConstraint]

    def to_json(self) -> dict:
        return {
            "pointless_rules": [p.to_json() for p in self.pointless_rules],
            "recall_constraints": [asdict(r) for r in self.recall_constraints],
            "total_constraints": [asdict(t) for t in self.total_constraints],
        }


def shrinker(
    bk: FactBase,
    pred_types: dict[str, tuple[str, ...]],
    max_size: int = 3,
    max_vars: int = 6,
    batch_size: int = 1000,
    timeout: float = 10.0,
) -> ShrinkerResult:
    start = monotonic()
    pointless = find_unsat_impli(bk, max_size, max_vars, batch_size, timeout, start)
    recalls = find_recall_reducible(bk)
    totals = find_singleton_reducible(bk, pred_types)
    return ShrinkerResult(pointless, recalls, totals)


def find_unsat_impli(
    bk: FactBase,
    max_size: int,
    max_vars: int,
    batch_size: int,
    timeout: float,
    start_time: float,
) -> list[PointlessRule]:
    variables = tuple(chr(ord("A") + i) for i in range(max_vars))
    templates = build_templates(bk, variables, max_size, max_vars)
    found: dict[tuple[str, tuple[Atom, ...]], PointlessRule] = {}
    use_asp = clingo_available()
    while monotonic() - start_time < timeout:
        batch = list(islice(templates, batch_size))
        if not batch:
            break
        for body in batch:
            if monotonic() - start_time >= timeout:
                break
            if not _body_satisfiable(bk, body, use_asp):
                key = ("unsat", canonical_body(body))
                _add_minimal_pointless(
                    found,
                    PointlessRule("unsat", key[1], "body has no closed-world grounding"),
                )
                continue
            for lit in body:
                if not _captured(lit, body):
                    continue
                rest = tuple(a for a in body if a != lit)
                if _body_implies_literal(bk, rest, lit, use_asp):
                    canon = canonical_body(body)
                    _add_minimal_pointless(
                        found,
                        PointlessRule(
                            "implication",
                            canon,
                            f"{lit} is implied by the remaining literals",
                        ),
                    )
                    break
    return sorted(found.values(), key=lambda p: (p.kind, [str(a) for a in p.body]))


def build_templates(
    bk: FactBase, variables: tuple[str, ...], max_size: int, max_vars: int
) -> Iterable[tuple[Atom, ...]]:
    """Generate bounded templates in ascending body size.

    This follows Algorithm 2's "all possible templates" step at finite scale.
    We enumerate every predicate/variable atom over the active variables and
    then every canonical body up to ``max_size``. The active variable set is
    capped by the largest body that can use distinct connected variables, which
    keeps the compact reproduction tractable while preserving exhaustive
    enumeration for the configured finite language.
    """

    active_vars = variables[: min(max_vars, max_size + 1)]
    atoms: list[Atom] = []
    for pred in bk.preds():
        arity = bk.arity(pred)
        for args in product(active_vars, repeat=arity):
            atoms.append(Atom(pred, tuple(args)))
    atoms = sorted(set(atoms), key=str)

    seen: set[tuple[Atom, ...]] = set()
    for combo in _priority_template_combos(bk, active_vars, max_size):
        canon = canonical_body(combo)
        if canon in seen:
            continue
        if len(_body_vars(canon)) > max_vars or not _connected_to_head(canon, "A"):
            continue
        seen.add(canon)
        yield canon

    for size in range(1, max_size + 1):
        for combo in combinations(atoms, size):
            canon = canonical_body(combo)
            if canon in seen:
                continue
            if len(_body_vars(canon)) > max_vars or not _connected_to_head(canon, "A"):
                continue
            seen.add(canon)
            yield canon


def _priority_template_combos(
    bk: FactBase, variables: tuple[str, ...], max_size: int
) -> Iterable[tuple[Atom, ...]]:
    """Yield compact semantic templates before the exhaustive stream.

    Algorithm 2 is timeout-limited, so template order matters. The paper's
    examples and Popper constraints prioritize bodies with shared variables:
    mutual exclusion/implication pairs, binary symmetry/asymmetry patterns, and
    binary transitivity triangles. These are still ordinary bounded templates;
    they are yielded first so a short preprocessing budget can discover useful
    pointless rules before exhaustive enumeration continues.
    """

    preds_by_arity: dict[int, list[str]] = {}
    for pred in bk.preds():
        preds_by_arity.setdefault(bk.arity(pred), []).append(pred)

    unary = preds_by_arity.get(1, [])
    binary = preds_by_arity.get(2, [])
    for var in variables:
        for p, q in product(unary, unary):
            yield (Atom(p, (var,)), Atom(q, (var,)))

    if max_size >= 2:
        for x, y in product(variables, repeat=2):
            if x == y:
                continue
            for p, q in product(binary, binary):
                yield (Atom(p, (x, y)), Atom(q, (y, x)))
                yield (Atom(p, (x, y)), Atom(q, (x, y)))

    if max_size >= 3:
        for x, y, z in product(variables, repeat=3):
            if len({x, y, z}) < 3:
                continue
            for p, q, r in product(binary, binary, binary):
                yield (Atom(p, (x, y)), Atom(q, (y, z)), Atom(r, (x, z)))


def find_recall_reducible(bk: FactBase) -> list[RecallConstraint]:
    constraints: list[RecallConstraint] = []
    for pred in bk.preds():
        rows = bk.tuples(pred)
        arity = bk.arity(pred)
        for r in range(0, arity):
            for input_positions in combinations(range(arity), r):
                groups: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
                output_positions = tuple(i for i in range(arity) if i not in input_positions)
                for row in rows:
                    key = tuple(row[i] for i in input_positions)
                    val = tuple(row[i] for i in output_positions)
                    groups.setdefault(key, set()).add(val)
                recall = max((len(v) for v in groups.values()), default=0)
                if recall >= 1:
                    constraints.append(RecallConstraint(pred, input_positions, recall))
    return sorted(constraints, key=lambda r: (r.pred, r.input_positions, r.recall))


def find_singleton_reducible(
    bk: FactBase, pred_types: dict[str, tuple[str, ...]]
) -> list[TotalConstraint]:
    domains: dict[str, set[str]] = {}
    for pred, rows in bk.by_pred.items():
        for row in rows:
            for typ, value in zip(pred_types[pred], row):
                domains.setdefault(typ, set()).add(value)

    constraints: list[TotalConstraint] = []
    for pred, rows in bk.by_pred.items():
        arity = bk.arity(pred)
        for r in range(1, arity + 1):
            for total_positions in combinations(range(arity), r):
                needed = list(product(*(domains[pred_types[pred][i]] for i in total_positions)))
                seen = {tuple(row[i] for i in total_positions) for row in rows}
                if needed and all(vals in seen for vals in needed):
                    constraints.append(TotalConstraint(pred, total_positions))
    return sorted(constraints, key=lambda t: (t.pred, t.total_positions))


def violates_shrinker(rule: Rule, result: ShrinkerResult, kinds: set[str] | None = None) -> bool:
    kinds = {"unsat", "implication", "recall", "singleton"} if kinds is None else kinds
    body = rule.canonical_body()
    if any(p.kind in kinds and _contains_subrule(body, p.body) for p in result.pointless_rules):
        return True
    if "recall" in kinds and _violates_recall(body, result.recall_constraints):
        return True
    if "singleton" in kinds and _violates_singleton(body, result.total_constraints):
        return True
    return False


def canonical_body(body: Iterable[Atom]) -> tuple[Atom, ...]:
    rule = Rule("h", ("A",), tuple(body))
    return rule.canonical_body()


def _captured(lit: Atom, body: tuple[Atom, ...]) -> bool:
    rest_vars = set()
    for atom in body:
        if atom != lit:
            rest_vars |= atom.variables()
    return lit.variables() <= rest_vars


def _add_minimal_pointless(
    found: dict[tuple[str, tuple[Atom, ...]], PointlessRule],
    candidate: PointlessRule,
) -> None:
    """Keep only minimal bodies for a pointless-rule family.

    Any specialisation of an already-pointless body is also pointless, so
    retaining supersets only bloats the generated ASP constraints without
    changing the pruned hypothesis space.
    """

    candidate_body = tuple(candidate.body)
    for (kind, body), _ in list(found.items()):
        if kind != candidate.kind:
            continue
        if _contains_subrule(candidate_body, body):
            return
        if _contains_subrule(body, candidate_body):
            del found[(kind, body)]
    found[(candidate.kind, candidate_body)] = candidate


def _body_satisfiable(bk: FactBase, body: tuple[Atom, ...], use_asp: bool) -> bool:
    if use_asp:
        return asp_body_satisfiable(bk, body)
    return bool(bk.satisfy_body(body))


def _body_implies_literal(
    bk: FactBase, rest: tuple[Atom, ...], lit: Atom, use_asp: bool = False
) -> bool:
    if use_asp:
        return asp_body_implies_literal(bk, rest, lit)
    for assignment in bk.satisfy_body(rest):
        grounded = []
        for arg in lit.args:
            if arg[:1].isupper():
                if arg not in assignment:
                    return False
                grounded.append(assignment[arg])
            else:
                grounded.append(arg)
        if tuple(grounded) not in bk.tuples(lit.pred):
            return False
    return True


def _body_vars(body: Iterable[Atom]) -> set[str]:
    out = set()
    for atom in body:
        out |= atom.variables()
    return out


def _connected_to_head(body: Iterable[Atom], head_var: str) -> bool:
    atoms = list(body)
    if not any(head_var in atom.args for atom in atoms):
        return False
    reachable = {head_var}
    changed = True
    while changed:
        changed = False
        for atom in atoms:
            atom_vars = atom.variables()
            if reachable & atom_vars and not atom_vars <= reachable:
                reachable |= atom_vars
                changed = True
    return all(atom.variables() <= reachable for atom in atoms)


def _contains_subrule(body: tuple[Atom, ...], sub: tuple[Atom, ...]) -> bool:
    body_counts: dict[Atom, int] = {}
    for atom in body:
        body_counts[atom] = body_counts.get(atom, 0) + 1
    for atom in sub:
        if body_counts.get(atom, 0) <= 0:
            return False
        body_counts[atom] -= 1
    return True


def _violates_recall(body: tuple[Atom, ...], constraints: list[RecallConstraint]) -> bool:
    for constraint in constraints:
        atoms = [a for a in body if a.pred == constraint.pred]
        if len(atoms) <= constraint.recall:
            continue
        buckets: dict[tuple[str, ...], set[tuple[str, ...]]] = {}
        for atom in atoms:
            key = tuple(atom.args[i] for i in constraint.input_positions)
            out = tuple(atom.args[i] for i in range(len(atom.args)) if i not in constraint.input_positions)
            buckets.setdefault(key, set()).add(out)
        if any(len(values) > constraint.recall for values in buckets.values()):
            return True
    return False


def _violates_singleton(body: tuple[Atom, ...], constraints: list[TotalConstraint]) -> bool:
    counts: dict[str, int] = {}
    for atom in body:
        for arg in atom.args:
            if arg[:1].isupper():
                counts[arg] = counts.get(arg, 0) + 1
    for atom in body:
        for constraint in constraints:
            if atom.pred != constraint.pred:
                continue
            singleton_positions = [i for i in range(len(atom.args)) if i not in constraint.total_positions]
            if singleton_positions and all(counts.get(atom.args[i], 0) == 1 for i in singleton_positions):
                return True
    return False
