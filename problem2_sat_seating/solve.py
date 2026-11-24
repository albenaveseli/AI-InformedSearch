"""Solve a seating instance with a SAT solver.

    python solve.py instances/planted_medium.json
    python solve.py instances/planted_medium.json --dimacs out.cnf --no-symmetry
"""
from __future__ import annotations

import argparse
import time

from pysat.solvers import Solver

from seating import FEMALE, MALE, Instance, decode, encode, quick_infeasibility_reasons, violations


def solve(inst: Instance, symmetry_breaking: bool = True, solver_name: str = "cadical153",
          precheck: bool = True):
    """Return (seating or None, encoding, seconds).

    Cheap counting arguments are checked first: they are exact proofs of UNSAT, and
    pigeonhole-style formulas are exponentially hard for resolution-based SAT solvers."""
    enc = encode(inst, symmetry_breaking)
    t0 = time.perf_counter()
    if precheck and quick_infeasibility_reasons(inst):
        return None, enc, time.perf_counter() - t0
    with Solver(name=solver_name, bootstrap_with=enc.cnf.clauses) as s:
        sat = s.solve()
        model = s.get_model() if sat else None
    seconds = time.perf_counter() - t0
    return (decode(inst, enc, model) if model else None), enc, seconds


def print_seating(inst: Instance, seating: dict[str, int]) -> None:
    for t in range(inst.tables):
        people = sorted((g for g, tt in seating.items() if tt == t), key=lambda g: int(g[1:]))
        men = sum(inst.gender[g] == MALE for g in people)
        women = sum(inst.gender[g] == FEMALE for g in people)
        names = ", ".join(f"{g}({inst.gender[g]})" for g in people)
        print(f"Table {t + 1:2d} [{men}M/{women}F]: {names}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("instance")
    ap.add_argument("--dimacs", help="also write the CNF formula to this file")
    ap.add_argument("--no-symmetry", action="store_true", help="disable symmetry breaking")
    ap.add_argument("--solver", default="cadical153", help="any pysat solver name")
    ap.add_argument("--no-precheck", action="store_true", help="always let the SAT solver decide")
    args = ap.parse_args()

    inst = Instance.from_json(args.instance)
    print(f"{len(inst.guests)} guests, {inst.tables} tables x {inst.seats} chairs, "
          f"{len(inst.conflicts)} conflict pairs, {len(inst.together)} together pairs, "
          f"gender difference <= {inst.max_gender_diff} (=> at most {inst.gender_cap} of a gender per table)")
    for reason in quick_infeasibility_reasons(inst):
        print("  counting argument proves UNSAT:", reason)

    seating, enc, secs = solve(inst, not args.no_symmetry, args.solver, not args.no_precheck)
    print(f"CNF: {enc.cnf.num_vars} variables ({len(enc.var)} x[g][t] + auxiliaries), "
          f"{len(enc.cnf.clauses)} clauses")
    for name, n in enc.clause_counts.items():
        print(f"  {name:32s} {n:7d} clauses")
    if args.dimacs:
        with open(args.dimacs, "w", encoding="utf-8") as fh:
            fh.write(enc.cnf.to_dimacs([f"seating instance {args.instance}"]))
        print("DIMACS written to", args.dimacs)

    if seating is None:
        print(f"UNSATISFIABLE ({secs:.3f}s): no seating satisfies all conditions.")
        return
    errors = violations(inst, seating)
    print(f"SATISFIABLE ({secs:.3f}s). Independent check: {'OK' if not errors else errors}")
    print_seating(inst, seating)


if __name__ == "__main__":
    main()
