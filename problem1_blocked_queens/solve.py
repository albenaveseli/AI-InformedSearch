"""Solve one Blocked N-Queens instance with A*.

Usage:
    python solve.py instances/example.lp               # proposed admissible heuristic (hA)
    python solve.py instances/planted_n12.lp --heuristic h3
    python solve.py --random 20 --density 0.15 --seed 1 --heuristic all
    python solve.py --random 40 --planted --density 0.3      # guaranteed solvable
"""
from __future__ import annotations

import argparse

from astar import SearchResult, a_star
from blocked_queens import (Instance, is_goal, is_valid_solution, load, planted_instance,
                            random_instance, render, solution_to_asp, start_state, successors)
from heuristics import HEURISTICS, HeuristicSpec


def solve(inst: Instance, spec: HeuristicSpec, max_expansions: int | None = None,
          record: bool = False) -> SearchResult:
    tie = spec.make_tie(inst.n) if spec.make_tie else None
    return a_star(start_state(inst), successors, is_goal, spec.make(inst.n),
                  tie_breaker=tie, max_expansions=max_expansions, record=record)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("instance", nargs="?", help="ASP instance file (num/1, block/2 facts)")
    ap.add_argument("--random", type=int, metavar="N", help="generate a random N x N instance instead")
    ap.add_argument("--density", type=float, default=0.15, help="block probability for --random")
    ap.add_argument("--planted", action="store_true", help="--random instance with a hidden solution")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--heuristic", default="hA", choices=[*HEURISTICS, "all"])
    ap.add_argument("--max-expansions", type=int, default=1_000_000)
    args = ap.parse_args()

    if args.random:
        make = planted_instance if args.planted else random_instance
        inst = make(args.random, args.density, args.seed)
    elif args.instance:
        inst = load(args.instance)
    else:
        ap.error("give an instance file or --random N")

    print(f"N = {inst.n}, blocked squares = {len(inst.blocked)}\n{render(inst)}\n")
    keys = list(HEURISTICS) if args.heuristic == "all" else [args.heuristic]
    for key in keys:
        spec = HEURISTICS[key]
        res = solve(inst, spec, args.max_expansions)
        print(f"[{spec.name}] expanded={res.expanded} generated={res.generated} "
              f"pruned={res.pruned} time={res.seconds:.3f}s")
        if res.solved:
            queens = res.path[-1].columns(inst.n)
            assert is_valid_solution(inst, queens), "internal error: invalid solution"
            print(solution_to_asp(queens))
            print(render(inst, queens), "\n")
        elif res.hit_limit:
            print("  stopped: expansion limit reached\n")
        else:
            print("  no solution exists (search space exhausted)\n")


if __name__ == "__main__":
    main()
