"""Popper-style ASP hypothesis generation with shrinker constraints.

The paper applies shrinker before Popper's search loop by adding constraints to
Popper's ASP generator.  This compact reproduction keeps the benchmark finite
and single-rule, but it preserves that core computation: candidate bodies are
models of an ASP program containing ``blit/3`` choice rules, and shrinker facts
become ASP constraints over those ``blit/3`` atoms.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from data.ilp_tasks import body_predicates, facts
from method.logic import Atom, FactBase, Rule
from method.shrinker import ShrinkerResult, canonical_body, violates_shrinker


@dataclass(frozen=True)
class AspGenerationResult:
    rules: list[Rule]
    accepted_indices: list[int]
    pruned_indices: list[int]
    used_clingo: bool
    constraint_counts: dict[str, int]
    total_candidate_rules: int


def constrained_candidate_indices(
    rules: list[Rule],
    shrink: ShrinkerResult | None,
    kinds: set[str] | None = None,
) -> AspGenerationResult:
    """Compatibility wrapper for older callers.

    ``rules`` is ignored when Clingo is available because this module now
    generates candidates through ASP rather than filtering a Python list.  When
    Clingo is unavailable, the previous finite filtering fallback is retained
    so lightweight local validation still works.
    """

    generated = generate_popper_rules(
        max_body=max((len(rule.body) for rule in rules), default=3),
        max_vars=max((len(rule.variables()) for rule in rules), default=4),
        shrink=shrink,
        kinds=kinds,
    )
    if generated.used_clingo:
        return generated

    if shrink is None:
        return AspGenerationResult(
            rules=rules,
            accepted_indices=list(range(len(rules))),
            pruned_indices=[],
            used_clingo=False,
            constraint_counts={},
            total_candidate_rules=len(rules),
        )
    kinds = {"unsat", "implication", "recall", "singleton"} if kinds is None else kinds
    accepted = [
        i for i, rule in enumerate(rules) if not violates_shrinker(rule, shrink, kinds=kinds)
    ]
    accepted_set = set(accepted)
    return AspGenerationResult(
        rules=[rules[i] for i in accepted],
        accepted_indices=accepted,
        pruned_indices=[i for i in range(len(rules)) if i not in accepted_set],
        used_clingo=False,
        constraint_counts=_constraint_counts(shrink, kinds),
        total_candidate_rules=len(rules),
    )


def generate_popper_rules(
    max_body: int,
    max_vars: int,
    shrink: ShrinkerResult | None,
    kinds: set[str] | None = None,
) -> AspGenerationResult:
    """Generate bounded single-rule hypotheses with a Popper-like ASP encoding."""

    kinds = {"unsat", "implication", "recall", "singleton"} if kinds is None else kinds
    try:
        import clingo  # type: ignore
    except Exception:
        return AspGenerationResult([], [], [], False, {}, 0)

    variables = tuple(chr(ord("A") + i) for i in range(max_vars))
    variable_ids = {var: f"v{i}" for i, var in enumerate(variables)}
    id_to_variable = {value: key for key, value in variable_ids.items()}
    tuple_ids, tuple_values = _tuple_facts(max_vars)
    base_lines = _base_generator_lines(tuple_ids, tuple_values, variables)
    constraint_lines = (
        _shrinker_constraint_lines(shrink, kinds, variables, variable_ids, tuple_ids)
        if shrink is not None
        else []
    )

    accepted: dict[tuple[str, tuple[Atom, ...]], Rule] = {}
    for body_size in range(1, max_body + 1):
        program = "\n".join(
            base_lines
            + [
                f"#const body_size={body_size}.",
                "{ blit(r0,P,T) } :- body_pred(P,A), vars(T,A).",
                ":- #count { P,T : blit(r0,P,T) } != body_size.",
                "#show blit/3.",
            ]
            + constraint_lines
        )
        ctl = clingo.Control(["-Wnone", "0"])
        ctl.add("base", [], program)
        ctl.ground([("base", [])])
        with ctl.solve(yield_=True) as handle:
            for model in handle:
                rule = _model_to_rule(model, tuple_values, id_to_variable)
                if rule is None:
                    continue
                accepted[rule.canonical_key()] = Rule("target", ("A",), rule.canonical_body())

    rules = sorted(accepted.values(), key=lambda r: (len(r.body), str(r)))
    total = len(rules) if shrink is None else _baseline_count(max_body, max_vars)
    accepted_indices = list(range(len(rules)))
    return AspGenerationResult(
        rules=rules,
        accepted_indices=accepted_indices,
        pruned_indices=list(range(len(rules), total)),
        used_clingo=True,
        constraint_counts=_constraint_counts(shrink, kinds) if shrink is not None else {},
        total_candidate_rules=total,
    )


@lru_cache(maxsize=8)
def _baseline_count(max_body: int, max_vars: int) -> int:
    result = generate_popper_rules(max_body, max_vars, shrink=None, kinds=None)
    return len(result.rules)


def _base_generator_lines(
    tuple_ids: dict[tuple[str, ...], str],
    tuple_values: dict[str, tuple[str, ...]],
    variables: tuple[str, ...],
) -> list[str]:
    bk = FactBase(facts())
    lines = ["rule(r0).", "head_var(v0)."]
    for i, _ in enumerate(variables):
        lines.append(f"var(v{i}).")
    for pred in body_predicates():
        lines.append(f"body_pred({pred},{bk.arity(pred)}).")
    for values, tuple_id in tuple_ids.items():
        lines.append(f"vars({tuple_id},{len(values)}).")
        for pos, var_id in enumerate(values):
            lines.append(f"var_at({tuple_id},{pos},{var_id}).")
            lines.append(f"member({var_id},{tuple_id}).")
    lines.extend(
        [
            "uses_var(V) :- blit(r0,_,T), member(V,T).",
            "reach(v0).",
            "reach(V2) :- reach(V1), blit(r0,_,T), member(V1,T), member(V2,T).",
            ":- uses_var(V), not reach(V).",
            ":- not uses_var(v0).",
        ]
    )
    return lines


def _tuple_facts(max_vars: int) -> tuple[dict[tuple[str, ...], str], dict[str, tuple[str, ...]]]:
    tuple_ids: dict[tuple[str, ...], str] = {}
    tuple_values: dict[str, tuple[str, ...]] = {}
    next_id = 0
    patterns = {
        1: [("v0",), ("v1",)],
        2: [("v0", "v1"), ("v1", "v0"), ("v1", "v2"), ("v0", "v2")],
        3: [("v0", "v1", "v2"), ("v1", "v2", "v0"), ("v0", "v1", "v3")],
    }
    allowed = {f"v{i}" for i in range(max_vars)}
    for arity in (1, 2, 3):
        for values in patterns[arity]:
            if not set(values) <= allowed:
                continue
            tuple_id = f"t{next_id}"
            tuple_ids[values] = tuple_id
            tuple_values[tuple_id] = values
            next_id += 1
    return tuple_ids, tuple_values


def _shrinker_constraint_lines(
    shrink: ShrinkerResult,
    kinds: set[str],
    variables: tuple[str, ...],
    variable_ids: dict[str, str],
    tuple_ids: dict[tuple[str, ...], str],
) -> list[str]:
    lines: list[str] = []
    lines.extend(_pointless_constraint_lines(shrink, kinds, variables, variable_ids, tuple_ids))
    lines.extend(_recall_constraint_lines(shrink, kinds, tuple_ids))
    lines.extend(_singleton_constraint_lines(shrink, kinds))
    return lines


def _pointless_constraint_lines(
    shrink: ShrinkerResult,
    kinds: set[str],
    variables: tuple[str, ...],
    variable_ids: dict[str, str],
    tuple_ids: dict[tuple[str, ...], str],
) -> list[str]:
    lines: list[str] = []
    inst_id = 0
    for pointless in shrink.pointless_rules:
        if pointless.kind not in kinds:
            continue
        body = tuple(canonical_body(pointless.body))
        body_vars = sorted({arg for atom in body for arg in atom.args if arg[:1].isupper()})
        for values in product(variables, repeat=len(body_vars)):
            subst = dict(zip(body_vars, values))
            instantiated: list[tuple[int, Atom, str]] = []
            valid_for_generator = True
            for lit_id, atom in enumerate(body):
                tuple_key = tuple(variable_ids[subst.get(arg, arg)] for arg in atom.args)
                tuple_id = tuple_ids.get(tuple_key)
                if tuple_id is None:
                    valid_for_generator = False
                    break
                instantiated.append((lit_id, atom, tuple_id))
            if not valid_for_generator:
                continue
            lines.append(f"pointless_inst(pi{inst_id},{len(body)}).")
            for lit_id, atom, tuple_id in instantiated:
                lines.append(f"pointless_lit(pi{inst_id},{lit_id},{atom.pred},{tuple_id}).")
            inst_id += 1
    if inst_id:
        lines.append(
            ":- pointless_inst(I,N), "
            "N = #count { J : pointless_lit(I,J,P,T), blit(r0,P,T) }."
        )
    return lines


def _recall_constraint_lines(
    shrink: ShrinkerResult,
    kinds: set[str],
    tuple_ids: dict[tuple[str, ...], str],
) -> list[str]:
    if "recall" not in kinds:
        return []
    lines: list[str] = []
    for cid, constraint in enumerate(shrink.recall_constraints):
        pred = constraint.pred
        input_positions = set(constraint.input_positions)
        arity = max(len(values) for values in tuple_ids)
        relevant = [values for values in tuple_ids if len(values) == _arity_for_pred(pred)]
        for values in relevant:
            tuple_id = tuple_ids[values]
            input_key = "k_" + "_".join(values[i] for i in sorted(input_positions))
            output_key = "o_" + "_".join(
                values[i] for i in range(len(values)) if i not in input_positions
            )
            lines.append(f"recall_input(c{cid},{tuple_id},{input_key}).")
            lines.append(f"recall_output(c{cid},{tuple_id},{output_key}).")
        lines.append(f"recall(c{cid},{pred},{constraint.recall}).")
    if lines:
        lines.append(
            ":- recall(C,P,K), recall_input(C,T0,I), blit(r0,P,T0), "
            "K < #count { O : blit(r0,P,T), recall_input(C,T,I), recall_output(C,T,O) }."
        )
    return lines


def _singleton_constraint_lines(shrink: ShrinkerResult, kinds: set[str]) -> list[str]:
    if "singleton" not in kinds:
        return []
    lines = [
        "singleton(R,V) :- rule(R), var(V), "
        "#count { P,T : blit(R,P,T), member(V,T) } == 1.",
    ]
    for cid, constraint in enumerate(shrink.total_constraints):
        residual = [i for i in range(_arity_for_pred(constraint.pred)) if i not in constraint.total_positions]
        if not residual:
            continue
        checks = ", ".join(
            f"var_at(T,{pos},V{j}), singleton(R,V{j})" for j, pos in enumerate(residual)
        )
        lines.append(f":- blit(R,{constraint.pred},T), {checks}.")
    return lines


def _arity_for_pred(pred: str) -> int:
    return FactBase(facts()).arity(pred)


def _model_to_rule(model, tuple_values: dict[str, tuple[str, ...]], id_to_variable: dict[str, str]) -> Rule | None:
    atoms: list[Atom] = []
    for symbol in model.symbols(shown=True):
        if symbol.name != "blit":
            continue
        pred = str(symbol.arguments[1])
        tuple_id = str(symbol.arguments[2])
        args = tuple(id_to_variable[value] for value in tuple_values[tuple_id])
        atoms.append(Atom(pred, args))
    if not atoms:
        return None
    return Rule("target", ("A",), tuple(sorted(atoms, key=str)))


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
