"""Re-check shrinker claims with clingo, using the paper's ASP formulation.

For an unsatisfiable template the ASP program looks for a ``sat`` witness
(Sec. 4.1.1); for an implication-reducible template it looks for an ``aux``
counter-example where the other literals hold and the captured literal does
not (Sec. 4.1.2). Used as an independent cross-check of the join-based checks
in ``method/shrinker.py``:

    python -m method.asp_checks <domain.json> <claims.json> [--limit N]
"""

from __future__ import annotations

import argparse
import json


def _const(v: str) -> str:
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def _atom(pred: str, args) -> str:
    return f"{pred}({','.join(args)})"


def check(spec: dict, claims: list[dict], limit: int = 300) -> dict:
    import clingo

    facts = "\n".join(
        f"{p}({','.join(_const(c) for c in row)})." for p, rows in spec["facts"].items() for row in rows
    )
    out = {"checked": 0, "agree": 0, "disagree": []}
    pool = [c for c in claims if c["type"] in ("unsat", "implication")][:limit]
    for c in pool:
        lits = [_atom(p, a) for p, a in c["body"]]
        if c["type"] == "unsat":
            prog = f"{facts}\nwitness :- {', '.join(lits)}.\n#show witness/0."
            want_model_atom = False
        else:
            k = c["implied"]
            rest = [l for j, l in enumerate(lits) if j != k]
            prog = f"{facts}\nwitness :- {', '.join(rest)}, not {lits[k]}.\n#show witness/0."
            want_model_atom = False
        ctl = clingo.Control(["--warn=none"])
        ctl.add("base", [], prog)
        ctl.ground([("base", [])])
        found = False
        with ctl.solve(yield_=True) as h:
            for m in h:
                found = any(s.name == "witness" for s in m.symbols(shown=True))
        out["checked"] += 1
        if found == want_model_atom:
            out["agree"] += 1
        else:
            out["disagree"].append(c)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("domain")
    ap.add_argument("claims")
    ap.add_argument("--limit", type=int, default=300)
    a = ap.parse_args()
    res = check(json.load(open(a.domain)), json.load(open(a.claims))["claims"], a.limit)
    print(json.dumps({k: (v if k != "disagree" else v[:5]) for k, v in res.items()}))


if __name__ == "__main__":
    main()
