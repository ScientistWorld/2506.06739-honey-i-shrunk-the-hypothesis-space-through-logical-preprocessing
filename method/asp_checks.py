"""ASP-backed closed-world checks used by shrinker.

The paper materialises Datalog background knowledge and uses clingo to test
candidate rule bodies. This module keeps the same computation at finite scale:
facts are emitted as ASP atoms, and each template is checked for a satisfying
grounding or for a counterexample to an implication.
"""

from __future__ import annotations

from method.logic import Atom, FactBase


def clingo_available() -> bool:
    try:
        import clingo  # noqa: F401
    except Exception:
        return False
    return True


def body_satisfiable(bk: FactBase, body: tuple[Atom, ...]) -> bool:
    import clingo

    ctl = clingo.Control(["--warn=none"])
    ctl.add("base", [], _program(bk, f"witness :- {_body_to_asp(body)}.\n#show witness/0.\n"))
    ctl.ground([("base", [])])
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            if any(symbol.name == "witness" for symbol in model.symbols(shown=True)):
                return True
        return False


def body_implies_literal(bk: FactBase, rest: tuple[Atom, ...], lit: Atom) -> bool:
    import clingo

    ctl = clingo.Control(["--warn=none"])
    body = _body_to_asp(rest)
    negated = f"not {_atom_to_asp(lit)}"
    ctl.add("base", [], _program(bk, f"counterexample :- {body}, {negated}.\n#show counterexample/0.\n"))
    ctl.ground([("base", [])])
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            if any(symbol.name == "counterexample" for symbol in model.symbols(shown=True)):
                return False
        return True


def _program(bk: FactBase, extra: str) -> str:
    lines: list[str] = []
    for pred in bk.preds():
        for row in sorted(bk.tuples(pred)):
            args = ",".join(_const(v) for v in row)
            lines.append(f"{pred}({args}).")
    lines.append(extra)
    return "\n".join(lines)


def _body_to_asp(body: tuple[Atom, ...]) -> str:
    if not body:
        return "true"
    return ", ".join(_atom_to_asp(atom) for atom in body)


def _atom_to_asp(atom: Atom) -> str:
    args = ",".join(arg if arg[:1].isupper() else _const(arg) for arg in atom.args)
    return f"{atom.pred}({args})"


def _const(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'
