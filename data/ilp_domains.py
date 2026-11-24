"""Visible (train) ILP domains and tasks for the hypothesis-space reduction gym.

Each domain is finite, closed-world background knowledge (typed facts) plus a
language bias (body predicates, head type, maximum body size and number of
variables), modelled on the domain families used in the paper's experiments
(numbers / list functions, Michalski trains, Zendo, kinship / IMDB-style
relations, grid games). Each task adds labelled examples of a unary target
concept over the domain's head type, split into training examples (given to the
learner) and held-out examples (used only for balanced accuracy).

Domains are generated deterministically from fixed seeds. A *domain file*
(``domain_spec``) never contains examples: it is exactly what a preprocessing
method receives.
"""

from __future__ import annotations

import random
from itertools import product

MAX_BODY = 5
MAX_VARS = 5


def _add(facts, types, pred, sig, rows):
    types[pred] = list(sig)
    facts.setdefault(pred, [])
    for r in rows:
        facts[pred].append([str(x) for x in r])


def numbers(n: int, rng: random.Random, variant: bool = False) -> tuple[dict, dict, str]:
    facts: dict = {}
    types: dict = {}
    nums = list(range(n))
    primes = [k for k in nums if k > 1 and all(k % d for d in range(2, k))]
    _add(facts, types, "int", ["num"], [(k,) for k in nums])
    _add(facts, types, "zero", ["num"], [(0,)])
    _add(facts, types, "odd", ["num"], [(k,) for k in nums if k % 2])
    _add(facts, types, "even", ["num"], [(k,) for k in nums if k % 2 == 0])
    _add(facts, types, "prime", ["num"], [(k,) for k in primes])
    _add(facts, types, "square", ["num"], [(k * k,) for k in nums if k * k < n])
    _add(facts, types, "succ", ["num", "num"], [(k, k + 1) for k in nums if k + 1 < n])
    _add(facts, types, "lt", ["num", "num"], [(a, b) for a in nums for b in nums if a < b])
    _add(facts, types, "double", ["num", "num"], [(k, 2 * k) for k in nums if 2 * k < n])
    _add(facts, types, "add", ["num", "num", "num"], [(a, b, a + b) for a in nums for b in nums if a + b < n and a <= 6 and b <= 6])
    if variant:
        _add(facts, types, "div3", ["num"], [(k,) for k in nums if k % 3 == 0])
    return facts, types, "num"


def lists(n_lists: int, alphabet: str, vowels: str, max_len: int, rng: random.Random, variant: bool = False):
    words: set[str] = {""}
    while len(words) < n_lists:
        w = "".join(rng.choice(alphabet) for _ in range(rng.randint(1, max_len)))
        for i in range(len(w) + 1):
            words.add(w[i:])
    words = sorted(words, key=lambda w: (len(w), w))
    name = {w: ("l_" + w if w else "l_nil") for w in words}
    facts: dict = {}
    types: dict = {}
    _add(facts, types, "empty", ["list"], [(name[""],)])
    _add(facts, types, "head", ["list", "elem"], [(name[w], w[0]) for w in words if w])
    _add(facts, types, "tail", ["list", "list"], [(name[w], name[w[1:]]) for w in words if w])
    if variant:
        _add(facts, types, "second", ["list", "elem"], [(name[w], w[1]) for w in words if len(w) > 1])
    else:
        _add(facts, types, "last", ["list", "elem"], [(name[w], w[-1]) for w in words if w])
    _add(facts, types, "length", ["list", "num"], [(name[w], len(w)) for w in words])
    _add(facts, types, "has", ["list", "elem"], sorted({(name[w], ch) for w in words for ch in w}))
    _add(facts, types, "vowel", ["elem"], [(c,) for c in alphabet if c in vowels])
    _add(facts, types, "consonant", ["elem"], [(c,) for c in alphabet if c not in vowels])
    _add(facts, types, "succ", ["num", "num"], [(k, k + 1) for k in range(max_len)])
    _add(facts, types, "odd", ["num"], [(k,) for k in range(max_len + 1) if k % 2])
    _add(facts, types, "even", ["num"], [(k,) for k in range(max_len + 1) if k % 2 == 0])
    _add(facts, types, "lt", ["num", "num"], [(a, b) for a in range(max_len + 1) for b in range(max_len + 1) if a < b])
    return facts, types, "list"


def trains(n_trains: int, rng: random.Random, variant: bool = False):
    facts: dict = {}
    types: dict = {}
    has, nxt, short, long_, closed, open_, wheels, load, shape_of = [], [], [], [], [], [], [], [], []
    first, roof = [], []
    shapes = ["circle", "triangle", "rectangle"]
    cid = 0
    for t in range(n_trains):
        tr = f"t{t}"
        cars = []
        for _ in range(rng.randint(2, 4)):
            car = f"c{cid}"
            cid += 1
            cars.append(car)
            has.append((tr, car))
            (short if rng.random() < 0.5 else long_).append((car,))
            (closed if rng.random() < 0.4 else open_).append((car,))
            wheels.append((car, rng.choice([2, 2, 3])))
            ld = f"o{cid}"
            load.append((car, ld))
            shape_of.append((ld, rng.choice(shapes)))
        for a, b in zip(cars, cars[1:]):
            nxt.append((a, b))
        first.append((tr, cars[0]))
        roof.extend((c,) for c in cars if rng.random() < 0.3)
    _add(facts, types, "has_car", ["train", "car"], has)
    _add(facts, types, "first_car", ["train", "car"], first)
    if variant:
        _add(facts, types, "roof", ["car"], roof)
    _add(facts, types, "next_car", ["car", "car"], nxt)
    _add(facts, types, "short", ["car"], short)
    _add(facts, types, "long", ["car"], long_)
    _add(facts, types, "closed", ["car"], closed)
    _add(facts, types, "open", ["car"], open_)
    _add(facts, types, "wheels", ["car", "num"], wheels)
    _add(facts, types, "load", ["car", "obj"], load)
    for s in shapes:
        _add(facts, types, s, ["obj"], [(o,) for o, sh in shape_of if sh == s])
    _add(facts, types, "succ", ["num", "num"], [(2, 3)])
    return facts, types, "train"


def zendo(n_struct: int, rng: random.Random, variant: bool = False):
    facts: dict = {}
    types: dict = {}
    piece_of, contact, on = [], set(), []
    colour = {"red": [], "blue": [], "green": []}
    size = {"small": [], "medium": [], "large": []} if variant else {"small": [], "large": []}
    pose = {"upright": [], "flat": []}
    pid = 0
    for s in range(n_struct):
        st = f"s{s}"
        ps = []
        for _ in range(rng.randint(1, 4)):
            p = f"p{pid}"
            pid += 1
            ps.append(p)
            piece_of.append((st, p))
            colour[rng.choice(list(colour))].append((p,))
            size[rng.choice(list(size))].append((p,))
            pose[rng.choice(list(pose))].append((p,))
        for a, b in zip(ps, ps[1:]):
            if rng.random() < 0.6:
                contact.add((a, b))
                contact.add((b, a))
            if rng.random() < 0.3:
                on.append((b, a))
    _add(facts, types, "piece", ["struct", "piece"], piece_of)
    for k, rows in colour.items():
        _add(facts, types, k, ["piece"], rows)
    for k, rows in size.items():
        _add(facts, types, k, ["piece"], rows)
    for k, rows in pose.items():
        _add(facts, types, k, ["piece"], rows)
    _add(facts, types, "contact", ["piece", "piece"], sorted(contact))
    _add(facts, types, "on", ["piece", "piece"], on)
    return facts, types, "struct"


def kinship(n_people: int, rng: random.Random, variant: bool = False):
    facts: dict = {}
    types: dict = {}
    people = []
    gen: dict[str, int] = {}
    sex = {}
    parents: dict[str, tuple[str, str]] = {}
    married = []
    gen0 = []
    for i in range(4):
        m, f = f"x{len(people)}", f"x{len(people) + 1}"
        people += [m, f]
        gen[m] = gen[f] = 0
        sex[m], sex[f] = "male", "female"
        married.append((m, f))
        gen0.append((m, f))
    couples = list(gen0)
    while len(people) < n_people:
        fa, mo = rng.choice(couples)
        child = f"x{len(people)}"
        people.append(child)
        gen[child] = gen[fa] + 1
        sex[child] = rng.choice(["male", "female"])
        parents[child] = (fa, mo)
        if rng.random() < 0.5 and len(people) < n_people:
            spouse = f"x{len(people)}"
            people.append(spouse)
            gen[spouse] = gen[child]
            sex[spouse] = "female" if sex[child] == "male" else "male"
            pair = (child, spouse) if sex[child] == "male" else (spouse, child)
            married.append(pair)
            couples.append(pair)
    _add(facts, types, "male", ["person"], [(p,) for p in people if sex[p] == "male"])
    _add(facts, types, "female", ["person"], [(p,) for p in people if sex[p] == "female"])
    _add(facts, types, "parent", ["person", "person"], sorted({(par, c) for c, ps in parents.items() for par in ps}))
    _add(facts, types, "married", ["person", "person"], sorted({x for a, b in married for x in ((a, b), (b, a))}))
    sib = sorted({(a, b) for a in parents for b in parents if a != b and parents[a] == parents[b]})
    _add(facts, types, "sibling", ["person", "person"], sib)
    _add(facts, types, "child", ["person", "person"], sorted({(c, par) for c, ps in parents.items() for par in ps}))
    _add(facts, types, "older", ["person", "person"], [(a, b) for a in people for b in people if gen[a] < gen[b]])
    if variant:
        _add(facts, types, "same_gen", ["person", "person"], [(a, b) for a in people for b in people if a != b and gen[a] == gen[b]])
    return facts, types, "person"


def grid(rows: int, cols: int, rng: random.Random, variant: bool = False):
    facts: dict = {}
    types: dict = {}
    cells = [(r, c) for r in range(rows) for c in range(cols)]
    name = {rc: f"g{rc[0]}_{rc[1]}" for rc in cells}
    marks = {rc: rng.choice(["x", "o", "b"]) for rc in cells}
    _add(facts, types, "row", ["cell", "coord"], [(name[rc], rc[0]) for rc in cells])
    _add(facts, types, "col", ["cell", "coord"], [(name[rc], rc[1]) for rc in cells])
    m = max(rows, cols)
    _add(facts, types, "succ", ["coord", "coord"], [(k, k + 1) for k in range(m - 1)])
    _add(facts, types, "lt", ["coord", "coord"], [(a, b) for a in range(m) for b in range(m) if a < b])
    _add(facts, types, "xmark", ["cell"], [(name[rc],) for rc in cells if marks[rc] == "x"])
    _add(facts, types, "omark", ["cell"], [(name[rc],) for rc in cells if marks[rc] == "o"])
    _add(facts, types, "blank", ["cell"], [(name[rc],) for rc in cells if marks[rc] == "b"])
    right = [(name[(r, c)], name[(r, c + 1)]) for r, c in cells if c + 1 < cols]
    below = [(name[(r, c)], name[(r + 1, c)]) for r, c in cells if r + 1 < rows]
    _add(facts, types, "right_of", ["cell", "cell"], right)
    _add(facts, types, "below", ["cell", "cell"], below)
    _add(facts, types, "left_of", ["cell", "cell"], [(b, a) for a, b in right])
    _add(facts, types, "above", ["cell", "cell"], [(b, a) for a, b in below])
    if variant:
        diag = [(name[(r, c)], name[(r + 1, c + 1)]) for r, c in cells if r + 1 < rows and c + 1 < cols]
        _add(facts, types, "diag", ["cell", "cell"], diag)
    return facts, types, "cell"


def _spec(name: str, built) -> dict:
    facts, types, head_type = built
    return {
        "name": name,
        "types": types,
        "facts": facts,
        "head": {"pred": "target", "types": [head_type]},
        "body_preds": sorted(types),
        "max_body": MAX_BODY,
        "max_vars": MAX_VARS,
    }


def train_domains() -> list[dict]:
    return [
        _spec("numbers", numbers(30, random.Random(11))),
        _spec("lists", lists(36, "abcdeiu", "aeiu", 5, random.Random(12))),
        _spec("trains", trains(26, random.Random(13))),
        _spec("zendo", zendo(30, random.Random(14))),
        _spec("kinship", kinship(36, random.Random(15))),
        _spec("grid", grid(6, 6, random.Random(16))),
    ]


# --------------------------------------------------------------------------
# Tasks: random target programs over each domain, labelled exhaustively
# --------------------------------------------------------------------------


def _random_rule(spec: dict, body_size: int, rng: random.Random):
    """Random connected, well-typed body over the domain's language."""

    types = spec["types"]
    preds = spec["body_preds"]
    head_t = spec["head"]["types"][0]
    var_t = {"A": head_t}
    lits: list[tuple[str, tuple[str, ...]]] = []
    names = "ABCDE"
    for _ in range(200):
        if len(lits) == body_size:
            break
        p = rng.choice(preds)
        sig = types[p]
        args = []
        fresh = 0
        for t in sig:
            existing = [v for v, vt in var_t.items() if vt == t and v not in args]
            if existing and (rng.random() < 0.6 or len(var_t) + fresh >= spec["max_vars"]):
                args.append(rng.choice(existing))
            else:
                args.append(None)
                fresh += 1
        if all(a is None for a in args) or len(var_t) + fresh > spec["max_vars"]:
            continue
        for i, t in enumerate(sig):
            if args[i] is None:
                v = names[len(var_t)]
                var_t[v] = t
                args[i] = v
        lit = (p, tuple(args))
        if lit not in lits and len(set(args)) == len(args):
            lits.append(lit)
    return lits if len(lits) == body_size else None


_REL_CACHE: dict = {}


def _holds(spec: dict, lits, const: str) -> bool:
    key = id(spec)
    if key not in _REL_CACHE:
        _REL_CACHE[key] = {p: [tuple(r) for r in rows] for p, rows in spec["facts"].items()}
    rel = _REL_CACHE[key]

    def rec(i, b):
        if i == len(lits):
            return True
        p, args = lits[i]
        for row in rel[p]:
            nb = dict(b)
            ok = True
            for a, v in zip(args, row):
                if nb.setdefault(a, v) != v:
                    ok = False
                    break
            if ok and rec(i + 1, nb):
                return True
        return False

    return rec(0, {"A": const})


def _head_constants(spec: dict) -> list[str]:
    t = spec["head"]["types"][0]
    out = set()
    for p, rows in spec["facts"].items():
        for j, pt in enumerate(spec["types"][p]):
            if pt == t:
                out.update(r[j] for r in rows)
    return sorted(out)


def _rule_str(lits) -> str:
    return ", ".join(f"{p}({','.join(a)})" for p, a in lits)


def candidate_tasks(spec: dict, rng: random.Random, n: int, sizes) -> list[dict]:
    """Random target programs (1-2 clauses) labelled over all head constants.

    Each candidate keeps 70% of the head constants as training examples and
    holds out the rest; positives must make up 20-60% of the constants.
    """

    consts = _head_constants(spec)
    tasks = []
    seen = set()
    attempts = 0
    while len(tasks) < n and attempts < 20000:
        attempts += 1
        size = sizes[len(tasks) % len(sizes)]
        sizes_ = size if isinstance(size, tuple) else (size,)
        clauses = [_random_rule(spec, s_, rng) for s_ in sizes_]
        if any(c is None for c in clauses) or len({_rule_str(c) for c in clauses}) < len(clauses):
            continue
        cover = set()
        for c in clauses:
            cover |= {x for x in consts if _holds(spec, c, x)}
        if not 0.2 <= len(cover) / len(consts) <= 0.6:
            continue
        key = frozenset(cover)
        if key in seen:
            continue
        seen.add(key)
        order = sorted(consts)
        rng.shuffle(order)
        n_train = int(round(0.7 * len(order)))
        train, held = order[:n_train], order[n_train:]
        task = {
            "domain": spec["name"],
            "target": " ; ".join(_rule_str(c) for c in clauses),
            "train_pos": sorted(c for c in train if c in cover),
            "train_neg": sorted(c for c in train if c not in cover),
            "test_pos": sorted(c for c in held if c in cover),
            "test_neg": sorted(c for c in held if c not in cover),
        }
        if all(task[k] for k in ("train_pos", "train_neg", "test_pos", "test_neg")):
            tasks.append(task)
    return tasks


# Target shapes: one clause with 3-4 body literals, or two clauses. Every
# target has total size <= 6, so the learner never needs 5-literal rules.
TARGET_SIZES = [4, (2, 2), 4, (1, 3), 3, 4, (2, 2), (1, 2)]
