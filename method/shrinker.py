"""shrinker: find pointless rules from background knowledge alone (paper Alg. 1-3).

Input: a domain file (finite closed-world BK as typed facts plus the language
bias); no examples. Output: pruning claims in the gym's claim vocabulary:

* ``unsat``        - a body template with no grounding in the BK (Def. 8);
* ``implication``  - a body template whose captured literal is implied by the
                     other literals (Def. 10);
* ``recall``       - the maximum number of answer substitutions of a relation
                     for a subset of input argument positions (Alg. 3, Def. 11);
* ``singleton``    - a set of argument positions in which a relation is total,
                     so a literal whose remaining variables occur only once is
                     redundant (Defs. 13-14).

Algorithm 2 (unsatisfiable and implication reducible rules) builds every
well-typed, connected template with at most ``max_size`` literals and
``max_vars`` variables in ascending size and checks each one bottom-up against
the BK, exactly as the ASP encodings of Section 4.1 do (a ``sat_*`` counter-
example for unsatisfiability, an ``aux_*`` counter-example for implication).
The checks are computed with join tables: a template is unsatisfiable iff its
table of groundings is empty, and a captured literal ``l`` is implied iff the
templates ``B`` and ``B \\ {l}`` (which have the same variables) have the same
number of groundings. ``method/asp_checks.py`` re-checks claims with clingo.

The paper bounds Algorithm 2 with a wall-clock timeout. Here the template space
for ``max_size`` is enumerated exhaustively instead (``batch_size`` only sets
the batching), so the output does not depend on machine speed or load.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations, permutations, product
import math


class BK:
    def __init__(self, spec: dict):
        self.types = {p: tuple(t) for p, t in spec["types"].items()}
        self.preds = sorted(spec["body_preds"])
        self.pid = {p: i for i, p in enumerate(self.preds)}
        self.ptypes = [self.types[p] for p in self.preds]
        self.arity = [len(t) for t in self.ptypes]
        self.rel = [
            {tuple(str(x) for x in row) for row in spec["facts"].get(p, [])} for p in self.preds
        ]
        self._index: dict = {}
        dom = defaultdict(set)
        for i, rows in enumerate(self.rel):
            for row in rows:
                for t, c in zip(self.ptypes[i], row):
                    dom[t].add(c)
        self.type_domain = {t: frozenset(v) for t, v in dom.items()}

    def index(self, p: int, bound: tuple[int, ...]):
        key = (p, bound)
        idx = self._index.get(key)
        if idx is None:
            idx = defaultdict(list)
            for row in self.rel[p]:
                idx[tuple(row[j] for j in bound)].append(row)
            idx = dict(idx)
            self._index[key] = idx
        return idx


# ---------------------------------------------------------------- templates


def canon_with_map(lits):
    """Canonical form of a body up to variable renaming (no fixed head var).

    Returns (canonical literal tuple, mapping old var -> canonical var)."""

    lits = list(lits)
    vs = sorted({v for _, a in lits for v in a})
    occ = {v: [] for v in vs}
    for li, (_, args) in enumerate(lits):
        for pos, v in enumerate(args):
            occ[v].append((li, pos))
    color = {v: 0 for v in vs}
    nclass = 1
    for _ in range(len(vs) + 1):
        sig = {
            v: (color[v], tuple(sorted((lits[li][0], pos, tuple(color[w] for w in lits[li][1])) for li, pos in occ[v])))
            for v in vs
        }
        ranks = {s: r for r, s in enumerate(sorted(set(sig.values())))}
        color = {v: ranks[sig[v]] for v in vs}
        if len(ranks) == nclass:
            break
        nclass = len(ranks)
    groups = defaultdict(list)
    for v in vs:
        groups[color[v]].append(v)
    ordered = [groups[c] for c in sorted(groups)]
    combos = 1
    for g in ordered:
        combos *= math.factorial(len(g))
    choices = [list(permutations(g)) for g in ordered] if combos <= 5040 else [[tuple(g)] for g in ordered]
    best = None
    best_map = None
    for pick in product(*choices):
        mapping = {}
        for grp in pick:
            for v in grp:
                mapping[v] = len(mapping)
        enc = tuple(sorted((p, tuple(mapping[a] for a in args)) for p, args in lits))
        if best is None or enc < best:
            best, best_map = enc, mapping
    return best, best_map


def _connected(lits) -> bool:
    if not lits:
        return True
    reach = set(lits[0][1])
    changed = True
    while changed:
        changed = False
        for _, args in lits:
            s = set(args)
            if s & reach and not s <= reach:
                reach |= s
                changed = True
    return all(set(a) <= reach for _, a in lits)


def _var_types(bk: BK, lits):
    out = {}
    for p, args in lits:
        for t, v in zip(bk.ptypes[p], args):
            out[v] = t
    return out


def _extensions(bk: BK, body, max_vars: int):
    vts = _var_types(bk, body)
    nv = len(vts)
    by_type = defaultdict(list)
    for v in sorted(vts):
        by_type[vts[v]].append(v)
    present = set(body)
    for p in range(len(bk.preds)):
        opts = [by_type.get(t, []) + [-1] for t in bk.ptypes[p]]
        for choice in product(*opts):
            ex = [v for v in choice if v >= 0]
            if not ex or len(set(ex)) != len(ex):
                continue
            nn = sum(1 for v in choice if v < 0)
            if nv + nn > max_vars:
                continue
            args, nxt = [], nv
            for v in choice:
                if v < 0:
                    args.append(nxt)
                    nxt += 1
                else:
                    args.append(v)
            lit = (p, tuple(args))
            if lit not in present:
                yield lit


def _extend_table(bk: BK, table, nvars: int, lit):
    """Join a grounding table (tuples over vars 0..nvars-1) with one literal."""

    p, args = lit
    bpos = tuple(j for j, a in enumerate(args) if a < nvars)
    fpos = tuple(j for j, a in enumerate(args) if a >= nvars)
    idx = bk.index(p, bpos)
    out = []
    if not fpos:
        rel = bk.rel[p]
        for row in table:
            if tuple(row[a] for a in args) in rel:
                out.append(row)
        return out
    new_order = sorted(fpos, key=lambda j: args[j])
    for row in table:
        for fact in idx.get(tuple(row[args[j]] for j in bpos), ()):
            out.append(row + tuple(fact[j] for j in new_order))
    return out


def _count_extension(bk: BK, table, nvars: int, lit) -> int:
    """Number of groundings of (body + lit) without materialising them."""

    p, args = lit
    bpos = tuple(j for j, a in enumerate(args) if a < nvars)
    if len(bpos) == len(args):
        rel = bk.rel[p]
        return sum(1 for row in table if tuple(row[a] for a in args) in rel)
    idx = bk.index(p, bpos)
    bargs = [args[j] for j in bpos]
    total = 0
    for row in table:
        m = idx.get(tuple(row[a] for a in bargs))
        if m:
            total += len(m)
    return total


def find_unsat_impli(bk: BK, max_size: int, max_vars: int, batch_size: int = 1000,
                     max_templates: int | None = None):
    """Algorithm 2 without a timeout: all templates up to ``max_size``.

    ``max_templates`` optionally stops after a fixed number of checked
    templates (a deterministic stand-in for the paper's timeout)."""

    claims = []
    # level 1: single literals over fresh variables
    level = {}
    for p in range(len(bk.preds)):
        body = ((p, tuple(range(bk.arity[p]))),)
        table = [tuple(row) for row in sorted(bk.rel[p])]
        if not table:
            claims.append(("unsat", body, None))
            continue
        level[body] = table
    counts = {b: len(t) for b, t in level.items()}
    templates_checked = len(bk.preds)
    for size in range(2, max_size + 1):
        nxt = {}
        dominated = set()
        bodies = sorted(level)
        for start in range(0, len(bodies), batch_size):
            for parent in bodies[start:start + batch_size]:
                if max_templates is not None and templates_checked >= max_templates:
                    break
                ptable = level[parent]
                pv = 1 + max(v for _, a in parent for v in a)
                for lit in _extensions(bk, parent, max_vars):
                    raw = parent + (lit,)
                    child, mapping = canon_with_map(raw)
                    if child in nxt or child in dominated:
                        continue
                    ok = True
                    for j in range(len(child)):
                        rest = child[:j] + child[j + 1:]
                        if _connected(rest):
                            rc, _ = canon_with_map(rest)
                            if rc not in counts:
                                ok = False
                                break
                    if not ok:
                        dominated.add(child)
                        continue
                    templates_checked += 1
                    last = size == max_size
                    if last:
                        n_ground = _count_extension(bk, ptable, pv, lit)
                    else:
                        rtable = _extend_table(bk, ptable, pv, lit)
                        nvars = len(mapping)
                        inv = [0] * nvars
                        for old, new in mapping.items():
                            inv[new] = old
                        table = [tuple(row[inv[k]] for k in range(nvars)) for row in rtable]
                        n_ground = len(table)
                    if n_ground == 0:
                        claims.append(("unsat", child, None))
                        dominated.add(child)
                        continue
                    implied = _implied_literal(child, n_ground, counts)
                    if implied is not None:
                        claims.append(("implication", child, implied))
                        dominated.add(child)
                        continue
                    nxt[child] = None if last else table
        for b, t in nxt.items():
            if t is not None:
                counts[b] = len(t)
        level = nxt
    return claims, templates_checked


def _implied_literal(body, n_ground: int, counts):
    """Index of a captured literal implied by the rest (|T(B)| == |T(B\\l)|)."""

    for j, (p, args) in enumerate(body):
        rest = body[:j] + body[j + 1:]
        rest_vars = {v for _, a in rest for v in a}
        if not set(args) <= rest_vars:
            continue
        # number of groundings of the rest = product over connected components
        comps = _components(rest)
        total = 1
        for comp in comps:
            c, _ = canon_with_map(comp)
            n = counts.get(c)
            if n is None:
                total = None
                break
            total *= n
        if total is not None and total == n_ground:
            return j
    return None


def _components(lits):
    lits = list(lits)
    comps = []
    while lits:
        comp = [lits.pop(0)]
        vs = set(comp[0][1])
        changed = True
        while changed:
            changed = False
            for l in list(lits):
                if set(l[1]) & vs:
                    comp.append(l)
                    vs |= set(l[1])
                    lits.remove(l)
                    changed = True
        comps.append(comp)
    return comps


def find_recall_reducible(bk: BK, max_recall: int = 4):
    """Algorithm 3: maximum answer substitutions per relation and input subset."""

    out = []
    for p in range(len(bk.preds)):
        a = bk.arity[p]
        rows = bk.rel[p]
        if a < 2 or not rows:
            continue
        for r in range(0, a):
            for inputs in combinations(range(a), r):
                outputs = tuple(j for j in range(a) if j not in inputs)
                groups = defaultdict(set)
                for row in rows:
                    groups[tuple(row[j] for j in inputs)].add(tuple(row[j] for j in outputs))
                recall = max(len(v) for v in groups.values())
                if recall <= max_recall:
                    out.append((p, inputs, recall))
    return out


def find_singleton_reducible(bk: BK):
    """Total argument positions (Sec. 4.3): every typed instance holds."""

    out = []
    for p in range(len(bk.preds)):
        a = bk.arity[p]
        rows = bk.rel[p]
        if a < 2 or not rows:
            continue
        for r in range(1, a):
            for total in combinations(range(a), r):
                seen = {tuple(row[j] for j in total) for row in rows}
                doms = [sorted(bk.type_domain[bk.ptypes[p][j]]) for j in total]
                if all(combo in seen for combo in product(*doms)):
                    out.append((p, total))
    return out


VAR = "ABCDEFGHIJKLMNOP"


def _body_json(bk: BK, body):
    return [[bk.preds[p], [VAR[a] for a in args]] for p, args in body]


def shrinker(spec: dict, max_size: int = 3, max_vars: int = 6, batch_size: int = 1000,
             kinds: set[str] | None = None, max_templates: int | None = None) -> dict:
    """Algorithm 1. Returns {"claims": [...], "stats": {...}}."""

    kinds = kinds or {"unsat", "implication", "recall", "singleton"}
    bk = BK(spec)
    claims = []
    stats = {}
    if kinds & {"unsat", "implication"}:
        found, checked = find_unsat_impli(bk, max_size, max_vars, batch_size, max_templates)
        stats["templates_checked"] = checked
        for kind, body, implied in found:
            if kind not in kinds:
                continue
            c = {"type": kind, "body": _body_json(bk, body)}
            if kind == "implication":
                c["implied"] = implied
            claims.append(c)
    if "recall" in kinds:
        for p, inputs, recall in find_recall_reducible(bk):
            claims.append({"type": "recall", "pred": bk.preds[p], "inputs": list(inputs), "max": recall})
    if "singleton" in kinds:
        for p, total in find_singleton_reducible(bk):
            claims.append({"type": "singleton", "pred": bk.preds[p], "total": list(total)})
    stats["claims_by_type"] = {
        k: sum(1 for c in claims if c["type"] == k) for k in ("unsat", "implication", "recall", "singleton")
    }
    return {"claims": claims, "stats": stats}
