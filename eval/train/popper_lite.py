"""Evaluator-owned constraint-based ILP learner (Popper-style), pure Python (train slice copy).

This module is the fixed "other side" of every comparison in this gym. A
submitted method never runs this code and never reports a count: it only
supplies BK-derived pruning claims, which are verified here against the
background knowledge and then applied to this learner's hypothesis generator.

The learner follows Popper's generate / test / combine / constrain loop at a
finite scale:

* generate: rules (one head literal ``target(A)`` and 1..max_body body literals,
  connected, well typed, at most ``max_vars`` variables, no variable repeated
  inside one literal) are generated level by level in ascending size, in a
  canonical order. A rule is only generated if every connected sub-rule obtained
  by dropping one body literal survived the previous level (Popper's
  specialisation constraints) and no pruning claim applies to it;
* test: each generated rule is tested on the training examples; every test is
  counted (``rules_tested`` is the search-effort measure);
* constrain: a rule entailing no positive example, or entailing no negative
  example, has all its specialisations pruned (multi-clause Popper semantics);
* combine: consistent rules are combined (at most ``MAX_CLAUSES`` clauses) into
  the smallest program entailing every positive example. Search stops when no
  unexplored rule can be part of a smaller program (optimality proven) or when
  the tested-rule budget is spent (anytime result).
"""

from __future__ import annotations

from collections import defaultdict
from itertools import permutations, product
import math

MAX_CLAUSES = 2
MAX_PERMUTATIONS = 5040
VAR_NAMES = "ABCDEFGHIJKLMNOP"


# --------------------------------------------------------------------------
# Background knowledge
# --------------------------------------------------------------------------


class Domain:
    """Finite closed-world background knowledge plus the language bias."""

    def __init__(self, spec: dict):
        self.name: str = spec["name"]
        self.types: dict[str, tuple[str, ...]] = {p: tuple(t) for p, t in spec["types"].items()}
        self.facts: dict[str, set[tuple[str, ...]]] = {
            p: {tuple(str(x) for x in row) for row in rows} for p, rows in spec["facts"].items()
        }
        for p in self.types:
            self.facts.setdefault(p, set())
        self.body_preds: list[str] = sorted(spec["body_preds"])
        self.head_pred: str = spec["head"]["pred"]
        self.head_type: str = spec["head"]["types"][0]
        self.max_body: int = int(spec["max_body"])
        self.max_vars: int = int(spec["max_vars"])
        self.pred_id = {p: i for i, p in enumerate(self.body_preds)}
        self.pred_name = list(self.body_preds)
        self.arity = [len(self.types[p]) for p in self.body_preds]
        self.ptypes = [self.types[p] for p in self.body_preds]
        self.rel = [self.facts[p] for p in self.body_preds]
        self._index: dict[tuple[int, tuple[int, ...]], dict] = {}
        dom: dict[str, set[str]] = defaultdict(set)
        for p, rows in self.facts.items():
            for row in rows:
                for t, c in zip(self.types[p], row):
                    dom[t].add(c)
        self.type_domain = {t: frozenset(v) for t, v in dom.items()}

    def spec_without_examples(self) -> dict:
        return {
            "name": self.name,
            "types": {p: list(t) for p, t in self.types.items()},
            "facts": {p: sorted([list(r) for r in rows]) for p, rows in self.facts.items()},
            "head": {"pred": self.head_pred, "types": [self.head_type]},
            "body_preds": list(self.body_preds),
            "max_body": self.max_body,
            "max_vars": self.max_vars,
        }

    def index(self, pid: int, bound: tuple[int, ...]) -> dict:
        key = (pid, bound)
        idx = self._index.get(key)
        if idx is None:
            idx = defaultdict(list)
            for row in self.rel[pid]:
                idx[tuple(row[j] for j in bound)].append(row)
            idx = dict(idx)
            self._index[key] = idx
        return idx


# --------------------------------------------------------------------------
# Rules: literals are (pred_id, args) with integer variables; var 0 = head var
# --------------------------------------------------------------------------


def rule_vars(lits) -> set[int]:
    return {v for _, args in lits for v in args}


def canon(lits, head: bool = True) -> tuple:
    """Exact canonical form of a set of literals up to variable renaming.

    With ``head=True`` variable 0 is the head variable and is kept fixed.
    Colour refinement orders the variables; remaining ties are broken by trying
    every permutation inside each tie class and keeping the smallest encoding.
    """

    lits = list(lits)
    vs = sorted(rule_vars(lits))
    if not vs:
        return ()
    occ: dict[int, list[tuple[int, int]]] = {v: [] for v in vs}
    for li, (_, args) in enumerate(lits):
        for pos, v in enumerate(args):
            occ[v].append((li, pos))
    color = {v: (0 if head and v == 0 else 1) for v in vs}
    nclass = len(set(color.values()))
    for _ in range(len(vs) + 1):
        sig = {
            v: (
                color[v],
                tuple(
                    sorted(
                        (lits[li][0], pos, tuple(color[w] for w in lits[li][1]))
                        for li, pos in occ[v]
                    )
                ),
            )
            for v in vs
        }
        ranks = {s: r for r, s in enumerate(sorted(set(sig.values())))}
        color = {v: ranks[sig[v]] for v in vs}
        if len(ranks) == nclass:
            break
        nclass = len(ranks)
    groups: dict[int, list[int]] = defaultdict(list)
    for v in vs:
        groups[color[v]].append(v)
    ordered = [groups[c] for c in sorted(groups)]
    best = None
    combos = 1
    for g in ordered:
        combos *= math.factorial(len(g))
    if combos > MAX_PERMUTATIONS:
        ordered = [sorted(g) for g in ordered]
        choices = [[tuple(g)] for g in ordered]
    else:
        choices = [list(permutations(g)) for g in ordered]
    for pick in product(*choices):
        mapping = {}
        nxt = 0
        for grp in pick:
            for v in grp:
                mapping[v] = nxt
                nxt += 1
        enc = tuple(sorted((p, tuple(mapping[a] for a in args)) for p, args in lits))
        if best is None or enc < best:
            best = enc
    return best


def connected(lits, head: bool = True) -> bool:
    lits = list(lits)
    if not lits:
        return True
    if head:
        if not any(0 in args for _, args in lits):
            return False
        reach = {0}
    else:
        reach = set(lits[0][1])
    changed = True
    while changed:
        changed = False
        for _, args in lits:
            s = set(args)
            if s & reach and not s <= reach:
                reach |= s
                changed = True
    return all(set(args) <= reach for _, args in lits)


def var_types(dom: Domain, lits) -> dict[int, str] | None:
    out: dict[int, str] = {}
    for p, args in lits:
        for t, v in zip(dom.ptypes[p], args):
            if out.setdefault(v, t) != t:
                return None
    return out


def rule_to_str(dom: Domain, lits) -> str:
    if not lits:
        return f"{dom.head_pred}(A)."
    body = ", ".join(
        f"{dom.pred_name[p]}({','.join(VAR_NAMES[a] for a in args)})" for p, args in lits
    )
    return f"{dom.head_pred}(A) :- {body}."


# --------------------------------------------------------------------------
# Evaluation of bodies against the BK
# --------------------------------------------------------------------------


def _plan(dom: Domain, lits, bound: set[int]):
    """Greedy join order: most-bound literal first, smaller relation on ties."""

    remaining = list(lits)
    bound = set(bound)
    plan = []
    while remaining:
        best_i = max(
            range(len(remaining)),
            key=lambda i: (
                sum(a in bound for a in remaining[i][1]),
                -len(dom.rel[remaining[i][0]]),
            ),
        )
        p, args = remaining.pop(best_i)
        bpos = tuple(j for j, a in enumerate(args) if a in bound)
        fpos = tuple(j for j, a in enumerate(args) if a not in bound)
        plan.append((p, args, bpos, fpos))
        bound |= set(args)
    return plan


def _exists(dom: Domain, plan, i: int, binding: dict) -> bool:
    if i == len(plan):
        return True
    p, args, bpos, fpos = plan[i]
    if not fpos:
        if tuple(binding[a] for a in args) in dom.rel[p]:
            return _exists(dom, plan, i + 1, binding)
        return False
    key = tuple(binding[args[j]] for j in bpos)
    for row in dom.index(p, bpos).get(key, ()):
        for j in fpos:
            binding[args[j]] = row[j]
        if _exists(dom, plan, i + 1, binding):
            for j in fpos:
                binding.pop(args[j], None)
            return True
    for j in fpos:
        binding.pop(args[j], None)
    return False


def coverage(dom: Domain, lits, consts) -> set[str]:
    """Head constants (among ``consts``) entailed by ``target(A) :- lits``."""

    if not lits:
        return set(c for c in consts if c in dom.type_domain.get(dom.head_type, ()))
    plan = _plan(dom, lits, {0})
    return {c for c in consts if _exists(dom, plan, 0, {0: c})}


def find_grounding(dom: Domain, lits, reject=None) -> bool:
    """True iff some grounding of ``lits`` exists (optionally one for which
    ``reject(binding)`` is True). Used to verify claims."""

    plan = _plan(dom, lits, set())

    def rec(i: int, binding: dict) -> bool:
        if i == len(plan):
            return reject is None or reject(binding)
        p, args, bpos, fpos = plan[i]
        if not fpos:
            if tuple(binding[a] for a in args) in dom.rel[p]:
                return rec(i + 1, binding)
            return False
        key = tuple(binding[args[j]] for j in bpos)
        for row in dom.index(p, bpos).get(key, ()):
            for j in fpos:
                binding[args[j]] = row[j]
            if rec(i + 1, binding):
                return True
        for j in fpos:
            binding.pop(args[j], None)
        return False

    return rec(0, {})


# --------------------------------------------------------------------------
# Claims: BK-derived pruning statements supplied by a method
# --------------------------------------------------------------------------
#
# Every claim is checked against the closed-world BK before it is used; one
# false claim fails the whole run. Internally each claim becomes either
#   * a recall bound (Alg. 3 / Def. 11), or
#   * a pattern  B = R u S  with a designated sub-body S such that, in the BK,
#     every grounding of R (and every typed value of the ``attach`` variables)
#     extends to a grounding of S. A rule containing B (injective variable map)
#     in which S's private variables (those not in R and not attached) occur
#     nowhere else is equivalent to the rule without S, so it is never optimal.
#     If S has no private variables the pruning is closed under specialisation
#     (Prop. 2) and specialisations are pruned too; otherwise the rule is only
#     skipped (not tested) and may still be specialised (Prop. 7).
#   ``unsat`` (Def. 8) and ``merge`` (Def. 11) are closed under specialisation.

CLAIM_TYPES = ("unsat", "implication", "recall", "singleton", "merge", "implied_body")
MAX_CLAIMS = 50000
MAX_PATTERN_SIZE = 6


class ClaimError(Exception):
    pass


def _parse_lits(dom: Domain, body, names: dict) -> list:
    if not isinstance(body, list) or not body:
        raise ClaimError("a body must be a non-empty list of literals")
    lits = []
    for lit in body:
        if not (isinstance(lit, list) and len(lit) == 2 and isinstance(lit[0], str) and isinstance(lit[1], list)):
            raise ClaimError(f"bad literal {lit!r}")
        pred, args = lit
        if pred not in dom.pred_id:
            raise ClaimError(f"unknown predicate {pred!r}")
        pid = dom.pred_id[pred]
        if len(args) != dom.arity[pid]:
            raise ClaimError(f"wrong arity in {lit!r}")
        if len(set(args)) != len(args):
            raise ClaimError(f"repeated variable inside literal {lit!r}")
        ids = []
        for a in args:
            if not isinstance(a, str) or not a or not a[0].isupper():
                raise ClaimError(f"arguments must be variables (capitalised strings): {lit!r}")
            ids.append(names.setdefault(a, len(names)))
        lits.append((pid, tuple(ids)))
    return lits


def _check_pattern(lits) -> None:
    if len(lits) > MAX_PATTERN_SIZE:
        raise ClaimError(f"pattern larger than {MAX_PATTERN_SIZE} literals")
    if len(set(lits)) != len(lits):
        raise ClaimError("duplicate literal in pattern")


def _int_list(x, n: int, what: str) -> tuple:
    if not isinstance(x, list) or len(set(x)) != len(x) or not all(
        isinstance(j, int) and not isinstance(j, bool) and 0 <= j < n for j in x
    ):
        raise ClaimError(f"bad {what}")
    return tuple(sorted(x))


def parse_claims(dom: Domain, payload) -> list[dict]:
    """Structural validation; returns normalised claims. Raises ClaimError."""

    if not isinstance(payload, dict) or not isinstance(payload.get("claims"), list):
        raise ClaimError('claims file must be a JSON object {"claims": [...]}')
    raw = payload["claims"]
    if len(raw) > MAX_CLAIMS:
        raise ClaimError(f"too many claims ({len(raw)} > {MAX_CLAIMS})")
    out = []
    for i, c in enumerate(raw):
        if not isinstance(c, dict) or c.get("type") not in CLAIM_TYPES:
            raise ClaimError(f"claim {i}: unknown type")
        t = c["type"]
        try:
            if t == "unsat":
                lits = _parse_lits(dom, c.get("body"), {})
                _check_pattern(lits)
                out.append({"id": i, "type": t, "lits": tuple(lits), "s_idx": (), "private": (), "attach": ()})
            elif t == "implication":
                lits = _parse_lits(dom, c.get("body"), {})
                _check_pattern(lits)
                k = c.get("implied")
                if not isinstance(k, int) or isinstance(k, bool) or not 0 <= k < len(lits) or len(lits) < 2:
                    raise ClaimError("bad implied index")
                rest_vars = rule_vars([l for j, l in enumerate(lits) if j != k])
                if not set(lits[k][1]) <= rest_vars:
                    raise ClaimError("implied literal is not captured")
                out.append({"id": i, "type": t, "lits": tuple(lits), "s_idx": (k,), "private": (), "attach": ()})
            elif t == "implied_body":
                names: dict = {}
                r = _parse_lits(dom, c.get("body"), names) if c.get("body") else []
                s = _parse_lits(dom, c.get("implied"), names)
                lits = r + s
                _check_pattern(lits)
                attach_names = c.get("attach", [])
                if not isinstance(attach_names, list) or not all(a in names for a in attach_names):
                    raise ClaimError("attach must list variables of the implied body")
                attach = tuple(sorted({names[a] for a in attach_names}))
                rv = rule_vars(r)
                sv = rule_vars(s)
                if set(attach) & rv or not set(attach) <= sv:
                    raise ClaimError("attach variables must occur in the implied body only")
                private = tuple(sorted(sv - rv - set(attach)))
                s_idx = tuple(range(len(r), len(lits)))
                if not r and not attach:
                    raise ClaimError("an implied body needs a body or attach variables")
                out.append({"id": i, "type": t, "lits": tuple(lits), "s_idx": s_idx, "private": private, "attach": attach})
            elif t == "singleton":
                pred = c.get("pred")
                if pred not in dom.pred_id:
                    raise ClaimError("unknown predicate")
                pid = dom.pred_id[pred]
                total = _int_list(c.get("total"), dom.arity[pid], "total positions")
                if not total or len(total) >= dom.arity[pid]:
                    raise ClaimError("total positions must be a non-empty proper subset")
                lit = (pid, tuple(range(dom.arity[pid])))
                private = tuple(j for j in range(dom.arity[pid]) if j not in total)
                out.append({"id": i, "type": t, "lits": (lit,), "s_idx": (0,), "private": private, "attach": total})
            elif t == "merge":
                names = {}
                lits = _parse_lits(dom, c.get("body"), names)
                _check_pattern(lits)
                pairs = c.get("merge")
                if not isinstance(pairs, list) or not pairs:
                    raise ClaimError("merge needs variable pairs")
                parent: dict = {}

                def find(x):
                    while parent.get(x, x) != x:
                        x = parent[x]
                    return x

                mp = []
                for pr in pairs:
                    if not (isinstance(pr, list) and len(pr) == 2 and all(v in names for v in pr)) or pr[0] == pr[1]:
                        raise ClaimError(f"bad merge pair {pr!r}")
                    a, b = names[pr[0]], names[pr[1]]
                    mp.append((a, b))
                    ra, rb = find(a), find(b)
                    if ra != rb:
                        parent[max(ra, rb)] = min(ra, rb)
                merged = {(p, tuple(find(a) for a in args)) for p, args in lits}
                if len(merged) >= len(lits) or any(len(set(args)) != len(args) for _, args in merged):
                    raise ClaimError("merge must remove a literal without repeating a variable")
                out.append({"id": i, "type": t, "lits": tuple(lits), "s_idx": (), "private": (), "attach": (), "pairs": mp})
            elif t == "recall":
                pred = c.get("pred")
                if pred not in dom.pred_id:
                    raise ClaimError("unknown predicate")
                pid = dom.pred_id[pred]
                inputs = _int_list(c.get("inputs"), dom.arity[pid], "input positions")
                if len(inputs) >= dom.arity[pid]:
                    raise ClaimError("inputs must be a proper subset")
                k = c.get("max")
                if not isinstance(k, int) or isinstance(k, bool) or k < 1:
                    raise ClaimError("recall bound must be a positive integer")
                out.append({"id": i, "type": t, "pid": pid, "inputs": inputs, "max": k})
        except ClaimError as exc:
            raise ClaimError(f"claim {i} ({t}): {exc}") from None
    return out


def _groundings_projection(dom: Domain, lits, keep: tuple) -> set:
    """Distinct values of ``keep`` variables over all groundings of ``lits``."""

    out: set = set()
    if not lits:
        out.add(())
        return out
    plan = _plan(dom, lits, set())

    def rec(i: int, b: dict) -> None:
        if i == len(plan):
            out.add(tuple(b[v] for v in keep))
            return
        p, args, bpos, fpos = plan[i]
        if not fpos:
            if tuple(b[a] for a in args) in dom.rel[p]:
                rec(i + 1, b)
            return
        key = tuple(b[args[j]] for j in bpos)
        for row in dom.index(p, bpos).get(key, ()):
            for j in fpos:
                b[args[j]] = row[j]
            rec(i + 1, b)
        for j in fpos:
            b.pop(args[j], None)

    rec(0, {})
    return out


def _var_type_map(dom: Domain, lits) -> dict:
    out: dict = {}
    for p, args in lits:
        for t, v in zip(dom.ptypes[p], args):
            if out.setdefault(v, t) != t:
                return {}
    return out


def verify_claim(dom: Domain, c: dict) -> bool:
    """Is the claim true of the closed-world BK (paper Defs 8, 10, 11, 13/14)?"""

    t = c["type"]
    if t == "unsat":
        return not find_grounding(dom, c["lits"])
    if t == "merge":
        pairs = c["pairs"]
        return not find_grounding(dom, c["lits"], reject=lambda b: any(b[x] != b[y] for x, y in pairs))
    if t == "recall":
        pid, inputs = c["pid"], c["inputs"]
        outputs = tuple(j for j in range(dom.arity[pid]) if j not in inputs)
        groups: dict[tuple, set] = defaultdict(set)
        for row in dom.rel[pid]:
            groups[tuple(row[j] for j in inputs)].add(tuple(row[j] for j in outputs))
        return max((len(v) for v in groups.values()), default=0) <= c["max"]
    # pattern with an implied sub-body: implication, singleton, implied_body
    lits = c["lits"]
    s_idx = set(c["s_idx"])
    r = [l for j, l in enumerate(lits) if j not in s_idx]
    s = [l for j, l in enumerate(lits) if j in s_idx]
    vt = _var_type_map(dom, lits)
    if not vt:
        return False
    shared = tuple(sorted(rule_vars(r) & rule_vars(s)))
    attach = tuple(c["attach"])
    contexts = _groundings_projection(dom, r, shared)
    attach_domains = [sorted(dom.type_domain.get(vt[v], ())) for v in attach]
    s_plan = _plan(dom, s, set(shared) | set(attach))
    for ctx in contexts:
        base = dict(zip(shared, ctx))
        for combo in product(*attach_domains):
            b = dict(base)
            b.update(zip(attach, combo))
            if not _exists(dom, s_plan, 0, b):
                return False
    return True


def _isos(pat, sub):
    """All bijections literal->literal with an injective variable map."""

    n = len(pat)
    used = [False] * n
    fwd: dict[int, int] = {}
    bwd: dict[int, int] = {}
    assign = [0] * n

    def rec(i: int):
        if i == n:
            yield dict(fwd), list(assign)
            return
        p, args = pat[i]
        for j in range(n):
            if used[j] or sub[j][0] != p:
                continue
            added = []
            ok = True
            for a, b in zip(args, sub[j][1]):
                fa = fwd.get(a)
                if fa is None:
                    if b in bwd:
                        ok = False
                        break
                    fwd[a] = b
                    bwd[b] = a
                    added.append(a)
                elif fa != b:
                    ok = False
                    break
            if ok:
                used[j] = True
                assign[i] = j
                yield from rec(i + 1)
                used[j] = False
            for a in added:
                del bwd[fwd.pop(a)]

    return rec(0)


class ClaimSet:
    """Applies verified claims to candidate rules."""

    def __init__(self, dom: Domain, claims: list[dict], kinds: set[str] | None = None):
        self.dom = dom
        self.mono: dict[tuple, list] = defaultdict(list)
        self.local: dict[tuple, list] = defaultdict(list)
        self.recall: dict[int, list] = defaultdict(list)
        self.mono_sizes: set[int] = set()
        self.local_sizes: set[int] = set()
        for c in claims:
            if kinds is not None and c["type"] not in kinds:
                continue
            if c["type"] == "recall":
                outputs = tuple(j for j in range(dom.arity[c["pid"]]) if j not in c["inputs"])
                self.recall[c["pid"]].append((c["id"], c["inputs"], outputs, c["max"]))
                continue
            key = tuple(sorted(p for p, _ in c["lits"]))
            if c["private"]:
                self.local[key].append((c["id"], c["lits"], c["s_idx"], c["private"]))
                self.local_sizes.add(len(c["lits"]))
            else:
                self.mono[key].append((c["id"], c["lits"]))
                self.mono_sizes.add(len(c["lits"]))
        self.empty = not (self.mono or self.local or self.recall)

    def monotone(self, rule) -> int | None:
        """Id of a claim that prunes ``rule`` and all its specialisations."""

        if self.recall:
            by_pred: dict[int, list] = defaultdict(list)
            for lit in rule:
                if lit[0] in self.recall:
                    by_pred[lit[0]].append(lit[1])
            for pid, arglist in by_pred.items():
                if len(arglist) < 2:
                    continue
                for cid, inputs, outputs, k in self.recall[pid]:
                    if len(arglist) <= k:
                        continue
                    groups: dict[tuple, set] = defaultdict(set)
                    for args in arglist:
                        groups[tuple(args[j] for j in inputs)].add(tuple(args[j] for j in outputs))
                    if any(len(g) > k for g in groups.values()):
                        return cid
        if self.mono:
            n = len(rule)
            for mask in range(1, 1 << n):
                if bin(mask).count("1") not in self.mono_sizes:
                    continue
                sub = [rule[i] for i in range(n) if mask >> i & 1]
                pats = self.mono.get(tuple(sorted(p for p, _ in sub)))
                if not pats:
                    continue
                for cid, pat in pats:
                    for _ in _isos(pat, sub):
                        return cid
        return None

    def singleton(self, rule) -> int | None:
        """Id of a claim showing ``rule`` has a removable sub-body (skip, but
        keep specialising)."""

        if not self.local:
            return None
        n = len(rule)
        counts: dict[int, int] = defaultdict(int)
        counts[0] += 1
        for _, args in rule:
            for a in args:
                counts[a] += 1
        for mask in range(1, 1 << n):
            if bin(mask).count("1") not in self.local_sizes:
                continue
            idx = [i for i in range(n) if mask >> i & 1]
            sub = [rule[i] for i in idx]
            pats = self.local.get(tuple(sorted(p for p, _ in sub)))
            if not pats:
                continue
            for cid, pat, s_idx, private in pats:
                for fwd, assign in _isos(pat, sub):
                    s_rule_lits = [sub[assign[k]] for k in s_idx]
                    inside: dict[int, int] = defaultdict(int)
                    for _, args in s_rule_lits:
                        for a in args:
                            inside[a] += 1
                    if all(fwd[v] != 0 and counts[fwd[v]] == inside[fwd[v]] for v in private):
                        return cid, s_rule_lits
        return None


# --------------------------------------------------------------------------
# The learner
# --------------------------------------------------------------------------


def _extensions(dom: Domain, rule):
    vts = var_types(dom, rule) if rule else {0: dom.head_type}
    nvars = len(vts)
    by_type: dict[str, list[int]] = defaultdict(list)
    for v in sorted(vts):
        by_type[vts[v]].append(v)
    present = set(rule)
    for pid in range(len(dom.pred_name)):
        ptypes = dom.ptypes[pid]
        options = [by_type.get(t, []) + [-1] for t in ptypes]
        for choice in product(*options):
            existing = [v for v in choice if v >= 0]
            if not existing or len(set(existing)) != len(existing):
                continue
            n_new = sum(1 for v in choice if v < 0)
            if nvars + n_new > dom.max_vars:
                continue
            args = []
            nxt = nvars
            for v in choice:
                if v < 0:
                    args.append(nxt)
                    nxt += 1
                else:
                    args.append(v)
            lit = (pid, tuple(args))
            if lit in present:
                continue
            yield lit


def _combine(promising, full_mask: int):
    """Smallest program (<= MAX_CLAUSES consistent rules) covering all positives."""

    best_by_mask: dict[int, tuple] = {}
    for size, mask, rule in promising:
        cur = best_by_mask.get(mask)
        if cur is None or (size, rule) < (cur[0], cur[1]):
            best_by_mask[mask] = (size, rule)
    items = sorted((s, m, r) for m, (s, r) in best_by_mask.items())
    # drop dominated (subset coverage and not smaller)
    kept = []
    for s, m, r in items:
        if any((m | m2) == m2 and s2 <= s for s2, m2, _ in kept):
            continue
        kept.append((s, m, r))
    best = None
    for s, m, r in kept:
        if m == full_mask and (best is None or s < best[0]):
            best = (s, [r])
    if MAX_CLAUSES >= 2:
        for i in range(len(kept)):
            s1, m1, r1 = kept[i]
            if best is not None and s1 + 2 >= best[0]:
                break
            need = full_mask & ~m1
            for j in range(i + 1, len(kept)):
                s2, m2, r2 = kept[j]
                if best is not None and s1 + s2 >= best[0]:
                    break
                if need & ~m2 == 0:
                    best = (s1 + s2, [r1, r2])
                    break
    return best


def learn(
    dom: Domain,
    pos: list[str],
    neg: list[str],
    claims: ClaimSet | None,
    max_tested: int,
    fired: set[int] | None = None,
) -> dict:
    """Run the learner; returns search statistics and the learned program."""

    pos = sorted(pos)
    neg = sorted(neg)
    bit = {c: 1 << i for i, c in enumerate(pos)}
    full = (1 << len(pos)) - 1
    examples = pos + neg
    negset = set(neg)
    claims = claims if claims is not None and not claims.empty else None

    tested = 0
    pruned_by_claims = 0
    skipped_singleton = 0
    promising: list[tuple] = []
    best = None
    proven = False
    capped = False

    prev_ext = {()}
    frontier = [()]
    status: dict = {(): True}
    for k in range(1, dom.max_body + 1):
        size = k + 1
        if best is not None and size >= best[0]:
            proven = True
            break
        cands: set = set()
        rejected: set = set()
        for parent in frontier:
            for lit in _extensions(dom, parent):
                child = canon(parent + (lit,))
                if child in cands or child in rejected:
                    continue
                ok = True
                if k > 1:
                    for j in range(len(child)):
                        rest = child[:j] + child[j + 1:]
                        if not connected(rest):
                            continue
                        if canon(rest) not in prev_ext:
                            ok = False
                            break
                (cands if ok else rejected).add(child)
        next_ext = set()
        solved = False
        for rule in sorted(cands):
            if claims is not None:
                cid = claims.monotone(rule)
                if cid is not None:
                    pruned_by_claims += 1
                    if fired is not None:
                        fired.add(cid)
                    continue
                hit = claims.singleton(rule)
                if hit is not None:
                    cid, s_lits = hit
                    skipped_singleton += 1
                    if fired is not None:
                        fired.add(cid)
                    # the rule is equivalent to the smaller rule without the
                    # implied sub-body: reuse that rule's (already known) outcome
                    smaller = tuple(l for l in rule if l not in s_lits)
                    alive = True
                    if smaller and connected(smaller):
                        alive = status.get(canon(smaller), True)
                    status[rule] = alive
                    if alive:
                        next_ext.add(rule)
                    continue
            if tested >= max_tested:
                capped = True
                break
            tested += 1
            cov = coverage(dom, rule, examples)
            cp = 0
            cn = False
            for c in cov:
                if c in negset:
                    cn = True
                else:
                    cp |= bit[c]
            if cp == 0:
                status[rule] = False
                continue
            if not cn:
                status[rule] = False
                promising.append((size, cp, rule))
                if cp == full:
                    best = (size, [rule])
                    solved = True
                    break
                continue
            status[rule] = True
            next_ext.add(rule)
        if solved:
            proven = True
            break
        comb = _combine(promising, full)
        if comb is not None and (best is None or comb[0] < best[0]):
            best = comb
        if capped:
            break
        prev_ext = next_ext
        frontier = sorted(next_ext)
    else:
        proven = True

    program = best[1] if best is not None else []
    return {
        "rules_tested": tested,
        "pruned_by_claims": pruned_by_claims,
        "skipped_singleton": skipped_singleton,
        "optimality_proven": bool(proven and not capped),
        "budget_exhausted": capped,
        "program": [rule_to_str(dom, r) for r in program],
        "program_lits": program,
        "program_size": best[0] if best is not None else None,
    }


def predict(dom: Domain, program, consts) -> set[str]:
    out: set[str] = set()
    for rule in program:
        out |= coverage(dom, rule, consts)
    return out


def balanced_accuracy(pred: set[str], pos, neg) -> float:
    pos = set(pos)
    neg = set(neg)
    tpr = len(pred & pos) / len(pos) if pos else 1.0
    tnr = len(neg - pred) / len(neg) if neg else 1.0
    return 0.5 * (tpr + tnr)
