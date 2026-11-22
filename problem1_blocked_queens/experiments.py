"""Compare the heuristics and audit their admissibility empirically.

    python experiments.py            -> prints Markdown tables, writes results.md

Part 1 (performance): every heuristic on the same instances:
    planted instances (a hidden solution is never blocked -> guaranteed solvable) and
    dense random instances (often unsolvable: A* must then exhaust the space to prove it).
Part 2 (admissibility audit, small N): for every state that A* expanded we compute the
exact cost-to-go h*(s) (N-k if completable, inf otherwise) by exhaustive search and
count how often h(s) > h*(s), i.e. how often the heuristic overestimates.
"""
from __future__ import annotations

import math
from functools import lru_cache

from blocked_queens import Instance, State, is_goal, planted_instance, random_instance, successors
from heuristics import HEURISTICS
from solve import solve

PERF_SIZES = (8, 12, 16, 20, 30, 40, 60)
UNSAT_SIZES = (8, 10, 12)
AUDIT_SIZES = (6, 7, 8, 9)
SEEDS = (0, 1, 2)
DENSITY = 0.25            # planted instances
UNSAT_DENSITY = 0.45      # random instances
LIMIT = 20_000            # max expansions per run


def benchmark() -> list[tuple[str, int, int, Instance]]:
    cases = [("planted", n, s, planted_instance(n, DENSITY, s)) for n in PERF_SIZES for s in SEEDS]
    cases += [("random", n, s, random_instance(n, UNSAT_DENSITY, s)) for n in UNSAT_SIZES for s in SEEDS]
    return cases


def exact_cost_to_go(inst: Instance):
    """Return h*(s) for this instance (memoised exhaustive search)."""
    @lru_cache(maxsize=None)
    def completable(s: State) -> bool:
        return is_goal(s) or any(completable(c) for c, _ in successors(s))

    def h_star(s: State) -> float:
        return float(s.remaining) if completable(s) else math.inf
    return h_star


def performance_table() -> str:
    keys = list(HEURISTICS)
    lines = ["| kind | N | seed | solvable | " + " | ".join(f"{k} expanded (s)" for k in keys) + " |",
             "|---|---|---|---|" + "---|" * len(keys)]
    totals = {k: [0, 0.0, 0] for k in keys}            # expanded, seconds, decided
    for kind, n, seed, inst in benchmark():
        cells, status = [], "?"
        for k in keys:
            r = solve(inst, HEURISTICS[k], LIMIT)
            if r.solved:
                status = "yes"
            elif not r.hit_limit and status == "?":
                status = "no"                           # space exhausted: proven unsolvable
            totals[k][0] += r.expanded
            totals[k][1] += r.seconds
            totals[k][2] += not r.hit_limit             # solved or proven unsolvable
            cells.append(f"{'LIMIT' if r.hit_limit else r.expanded} ({r.seconds:.2f})")
        lines.append(f"| {kind} | {n} | {seed} | {status} | " + " | ".join(cells) + " |")
    n_cases = len(benchmark())
    lines.append("| **total** | | | | " + " | ".join(
        f"**{e}** ({s:.1f}s), decided {ok}/{n_cases}" for e, s, ok in totals.values()) + " |")
    return "\n".join(lines)


def audit_table() -> str:
    keys = list(HEURISTICS)
    seen, dead, over = ({k: 0 for k in keys} for _ in range(3))
    for n in AUDIT_SIZES:
        for seed in SEEDS:
            inst = random_instance(n, 0.15, seed)
            h_star = exact_cost_to_go(inst)
            for k in keys:
                spec = HEURISTICS[k]
                h = spec.make(n)
                for s in solve(inst, spec, record=True).expanded_states:
                    hs = h_star(s)
                    seen[k] += 1
                    dead[k] += math.isinf(hs)
                    over[k] += h(s) > hs
    lines = ["| heuristic | expanded states | of which dead ends | h > h* (overestimates) | admissible on sample |",
             "|---|---|---|---|---|"]
    for k in keys:
        pct = 100 * over[k] / max(seen[k], 1)
        lines.append(f"| {HEURISTICS[k].name} | {seen[k]} | {dead[k]} | {over[k]} ({pct:.1f}%) | "
                     f"{'yes' if over[k] == 0 else 'NO'} |")
    return "\n".join(lines)


def main() -> None:
    perf = performance_table()
    print(perf, "\n")
    audit = audit_table()
    print(audit)
    header = (f"# Results\n\nplanted density={DENSITY}, random density={UNSAT_DENSITY}, "
              f"seeds={SEEDS}, expansion limit={LIMIT}\n\n")
    with open("results.md", "w", encoding="utf-8") as fh:
        fh.write(header + "## Performance\n\n" + perf + "\n\n## Admissibility audit\n\n" + audit + "\n")


if __name__ == "__main__":
    main()
