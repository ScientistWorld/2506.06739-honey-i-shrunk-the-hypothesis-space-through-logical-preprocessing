"""Small finite ILP tasks for reproducing shrinker-style preprocessing.

The facts intentionally include common logical regularities from the paper:
odd/even exclusivity, successor functionality/injectivity, successor
antitransitivity, unary type implications, and total list length.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


Fact = tuple[str, tuple[str, ...]]


@dataclass(frozen=True)
class Task:
    name: str
    target: str
    train_pos: set[str]
    train_neg: set[str]
    test_pos: set[str]
    test_neg: set[str]


def facts() -> list[Fact]:
    rows: list[Fact] = []

    lists = {
        "ijcai": ("i", "jcai", "5"),
        "jcai": ("j", "cai", "4"),
        "ecai": ("e", "cai", "4"),
        "cai": ("c", "ai", "3"),
        "aaai": ("a", "aai", "4"),
        "aai": ("a", "ai", "3"),
        "ai": ("a", "i", "2"),
        "i": ("i", "nil", "1"),
        "nil": ("nil", "nil", "0"),
    }
    for item, (head, tail, length) in lists.items():
        rows.extend(
            [
                ("list", (item,)),
                ("head", (item, head)),
                ("tail", (item, tail)),
                ("length", (item, length)),
            ]
        )

    for n in range(0, 8):
        s = str(n)
        rows.append(("int", (s,)))
        rows.append(("even" if n % 2 == 0 else "odd", (s,)))
        if n > 2 and n in {3, 5, 7}:
            rows.append(("prime_gt2", (s,)))
    for n in range(0, 7):
        rows.append(("succ", (str(n), str(n + 1))))
    for a in range(0, 8):
        for b in range(a + 1, 8):
            rows.append(("lt", (str(a), str(b))))
        for b in range(0, a):
            rows.append(("gt", (str(a), str(b))))

    # A relation with a two-argument functional dependency.
    for a in range(0, 4):
        for b in range(0, 4):
            rows.append(("add_mod4", (str(a), str(b), str((a + b) % 4))))

    return rows


def types() -> dict[str, tuple[str, ...]]:
    return {
        "list": ("list",),
        "head": ("list", "char"),
        "tail": ("list", "list"),
        "length": ("list", "int"),
        "int": ("int",),
        "odd": ("int",),
        "even": ("int",),
        "prime_gt2": ("int",),
        "succ": ("int", "int"),
        "lt": ("int", "int"),
        "gt": ("int", "int"),
        "add_mod4": ("int", "int", "int"),
    }


def body_predicates() -> list[str]:
    return [
        "list",
        "head",
        "tail",
        "length",
        "int",
        "odd",
        "even",
        "prime_gt2",
        "succ",
        "lt",
        "gt",
        "add_mod4",
    ]


def tasks() -> list[Task]:
    return [
        Task(
            name="list_odd_length",
            target="target",
            train_pos={"ijcai", "cai", "i", "aai"},
            train_neg={"jcai", "ecai", "aaai", "ai", "nil"},
            test_pos={"ijcai", "cai", "i", "aai"},
            test_neg={"jcai", "ecai", "aaai", "ai", "nil"},
        ),
        Task(
            name="number_prime_gt2",
            target="target",
            train_pos={"3", "5", "7"},
            train_neg={"0", "1", "2", "4", "6"},
            test_pos={"3", "5", "7"},
            test_neg={"0", "1", "2", "4", "6"},
        ),
    ]


def examples_for_task(task_name: str) -> Task:
    for task in tasks():
        if task.name == task_name:
            return task
    raise KeyError(task_name)


def constants_by_type(all_facts: Iterable[Fact] | None = None) -> dict[str, set[str]]:
    all_facts = list(facts() if all_facts is None else all_facts)
    pred_types = types()
    out: dict[str, set[str]] = {}
    for pred, args in all_facts:
        for typ, arg in zip(pred_types[pred], args):
            out.setdefault(typ, set()).add(arg)
    return out
