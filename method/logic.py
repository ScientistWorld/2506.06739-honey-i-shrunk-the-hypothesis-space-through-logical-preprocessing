"""Relational rule representation and finite closed-world evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from itertools import product
from typing import Iterable

Fact = tuple[str, tuple[str, ...]]


@dataclass(frozen=True, order=True)
class Atom:
    pred: str
    args: tuple[str, ...]

    def variables(self) -> set[str]:
        return {a for a in self.args if a[:1].isupper()}

    def __str__(self) -> str:
        return f"{self.pred}({','.join(self.args)})"


@dataclass(frozen=True)
class Rule:
    head_pred: str
    head_args: tuple[str, ...]
    body: tuple[Atom, ...]

    def variables(self) -> set[str]:
        vs = set(self.head_args)
        for atom in self.body:
            vs |= atom.variables()
        return {v for v in vs if v[:1].isupper()}

    def canonical_body(self) -> tuple[Atom, ...]:
        mapping: dict[str, str] = {}
        names = [chr(ord("A") + i) for i in range(12)]
        for arg in self.head_args:
            if arg[:1].isupper() and arg not in mapping:
                mapping[arg] = names[len(mapping)]

        def canon_arg(arg: str) -> str:
            if not arg[:1].isupper():
                return arg
            if arg not in mapping:
                mapping[arg] = names[len(mapping)]
            return mapping[arg]

        atoms = []
        for atom in self.body:
            atoms.append(Atom(atom.pred, tuple(canon_arg(a) for a in atom.args)))
        return tuple(sorted(atoms, key=str))

    def canonical_key(self) -> tuple[str, tuple[Atom, ...]]:
        return self.head_pred, self.canonical_body()

    def __str__(self) -> str:
        return f"{self.head_pred}({','.join(self.head_args)}) :- " + ", ".join(
            str(a) for a in self.body
        )


class FactBase:
    def __init__(self, facts: Iterable[Fact]):
        self.by_pred: dict[str, set[tuple[str, ...]]] = {}
        for pred, args in facts:
            self.by_pred.setdefault(pred, set()).add(tuple(args))

    def preds(self) -> list[str]:
        return sorted(self.by_pred)

    def arity(self, pred: str) -> int:
        return len(next(iter(self.by_pred[pred])))

    def tuples(self, pred: str) -> set[tuple[str, ...]]:
        return self.by_pred.get(pred, set())

    def satisfy_body(self, body: Iterable[Atom]) -> list[dict[str, str]]:
        assignments: list[dict[str, str]] = [{}]
        for atom in body:
            next_assignments: list[dict[str, str]] = []
            for row in self.tuples(atom.pred):
                for assignment in assignments:
                    merged = dict(assignment)
                    ok = True
                    for arg, value in zip(atom.args, row):
                        if arg[:1].isupper():
                            old = merged.get(arg)
                            if old is not None and old != value:
                                ok = False
                                break
                            merged[arg] = value
                        elif arg != value:
                            ok = False
                            break
                    if ok:
                        next_assignments.append(merged)
            assignments = next_assignments
            if not assignments:
                break
        return assignments

    def entails_unary(self, rule: Rule) -> set[str]:
        assert len(rule.head_args) == 1
        head_var = rule.head_args[0]
        return {a[head_var] for a in self.satisfy_body(rule.body) if head_var in a}


def balanced_accuracy(predicted: set[str], pos: set[str], neg: set[str]) -> float:
    tpr = len(predicted & pos) / len(pos) if pos else 1.0
    tnr = len(neg - predicted) / len(neg) if neg else 1.0
    return 0.5 * (tpr + tnr)


def variable_tuples(arity: int, variables: tuple[str, ...]) -> list[tuple[str, ...]]:
    return list(product(variables, repeat=arity))
