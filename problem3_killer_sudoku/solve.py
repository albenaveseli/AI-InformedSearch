"""Solve a Killer Sudoku with our CSP solver (MAC + MRV + GAC cage propagator).

    python solve.py instances/killer_hard.json
    python solve.py instances/killer_hard.json --check     # also verify with OR-Tools CP-SAT
"""
from __future__ import annotations

import argparse

from killer import Puzzle, build_csp, is_valid_solution, render_cages, render_grid


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("puzzle")
    ap.add_argument("--check", action="store_true", help="cross-check with OR-Tools CP-SAT")
    args = ap.parse_args()

    puzzle = Puzzle.from_json(args.puzzle)
    print(f"{puzzle.name}: {len(puzzle.cages)} cages\n{render_cages(puzzle)}\n")

    solutions, stats = build_csp(puzzle).solve(limit=2)        # 2 -> also proves uniqueness
    print(f"search nodes={stats.nodes} backtracks={stats.backtracks} "
          f"propagator calls={stats.propagations} time={stats.seconds:.3f}s")
    if not solutions:
        print("no solution")
        return
    grid = solutions[0]
    print("unique solution" if len(solutions) == 1 else "WARNING: puzzle has several solutions")
    print(render_grid(grid))
    print("rules check:", "OK" if is_valid_solution(puzzle, grid) else "FAILED")

    if args.check:
        from cpsat_check import solve_with_cpsat
        ref = solve_with_cpsat(puzzle)
        same = len(ref) == len(solutions) and ref[0] == grid
        print(f"OR-Tools CP-SAT: {len(ref)} solution(s) found, agrees with our solver: {same}")


if __name__ == "__main__":
    main()
