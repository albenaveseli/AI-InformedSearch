"""Independent cross-check with Google OR-Tools CP-SAT (a production CP solver).

The same model as killer.py, written with OR-Tools primitives. Used only to
confirm that our own CSP solver returns the right, unique solution.
"""
from __future__ import annotations

from ortools.sat.python import cp_model

from killer import Puzzle, houses


def solve_with_cpsat(puzzle: Puzzle, max_solutions: int = 2) -> list[list[int]]:
    model = cp_model.CpModel()
    x = [model.new_int_var(1, 9, f"x{i}") for i in range(81)]
    for h in houses():
        model.add_all_different([x[i] for i in h])
    for cage in puzzle.cages:
        model.add_all_different([x[i] for i in cage.cells])
        model.add(sum(x[i] for i in cage.cells) == cage.total)

    class Collector(cp_model.CpSolverSolutionCallback):
        def __init__(self) -> None:
            super().__init__()
            self.solutions: list[list[int]] = []

        def on_solution_callback(self) -> None:
            self.solutions.append([self.value(v) for v in x])
            if len(self.solutions) >= max_solutions:
                self.stop_search()

    solver = cp_model.CpSolver()
    solver.parameters.enumerate_all_solutions = True
    collector = Collector()
    solver.solve(model, collector)
    return collector.solutions
