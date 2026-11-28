"""Killer Sudoku model: puzzle I/O, CSP construction, rendering and checking.

CSP model
    Variables  X_rc  for the 81 cells (r, c in 0..8), index = 9*r + c
    Domains    {1..9}
    C_row      AllDifferent over each row           (9, permutation)
    C_col      AllDifferent over each column        (9, permutation)
    C_box      AllDifferent over each 3x3 box       (9, permutation)
    C_cage     for each cage: AllDifferent + sum = target  (one GAC propagator)

Puzzle JSON: {"name": "...", "cages": [{"sum": 15, "cells": [[1,1],[1,2]]}, ...]}
with 1-based [row, column]. Cages must not overlap; on sudoku.com they cover all 81 cells.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from constraints import AllDifferent, CageSum
from csp import CSP

N = 9
ALL_DIGITS = sum(1 << d for d in range(1, 10))


@dataclass(frozen=True)
class Cage:
    total: int
    cells: tuple[int, ...]          # cell indices 9*r + c (0-based)


@dataclass(frozen=True)
class Puzzle:
    name: str
    cages: tuple[Cage, ...]

    def __post_init__(self) -> None:
        seen: set[int] = set()
        for cage in self.cages:
            k = len(cage.cells)
            lo, hi = k * (k + 1) // 2, sum(range(10 - k, 10))
            if not 1 <= k <= 9 or not lo <= cage.total <= hi:
                raise ValueError(f"impossible cage: {k} cells summing to {cage.total}")
            if seen & set(cage.cells):
                raise ValueError("cages overlap")
            seen |= set(cage.cells)
        if seen == set(range(81)) and sum(c.total for c in self.cages) != 405:
            raise ValueError(f"cage sums add up to {sum(c.total for c in self.cages)}, expected 405")

    # ------------------------------------------------------------------ I/O
    @classmethod
    def from_json(cls, path: str) -> "Puzzle":
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        cages = tuple(Cage(c["sum"], tuple(9 * (r - 1) + (col - 1) for r, col in c["cells"]))
                      for c in d["cages"])
        return cls(d.get("name", path), cages)

    def to_json(self, path: str) -> None:
        d = {"name": self.name,
             "cages": [{"sum": c.total, "cells": [[i // 9 + 1, i % 9 + 1] for i in c.cells]}
                       for c in self.cages]}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)


def houses() -> list[tuple[int, ...]]:
    rows = [tuple(9 * r + c for c in range(9)) for r in range(9)]
    cols = [tuple(9 * r + c for r in range(9)) for c in range(9)]
    boxes = [tuple(9 * (br + r) + bc + c for r in range(3) for c in range(3))
             for br in (0, 3, 6) for bc in (0, 3, 6)]
    return rows + cols + boxes


def build_csp(puzzle: Puzzle | None) -> CSP:
    """CSP for the puzzle; `None` gives a plain empty Sudoku (used by the generator)."""
    constraints: list = [AllDifferent(h, is_permutation=True) for h in houses()]
    if puzzle is not None:
        constraints += [CageSum(c.cells, c.total) for c in puzzle.cages]
    return CSP([ALL_DIGITS] * 81, constraints)


def is_valid_solution(puzzle: Puzzle, grid: list[int]) -> bool:
    """Independent checker against the rules of Killer Sudoku."""
    if len(grid) != 81 or any(v not in range(1, 10) for v in grid):
        return False
    if any(sorted(grid[i] for i in h) != list(range(1, 10)) for h in houses()):
        return False
    for cage in puzzle.cages:
        vals = [grid[i] for i in cage.cells]
        if len(set(vals)) != len(vals) or sum(vals) != cage.total:
            return False
    return True


# ---------------------------------------------------------------------- rendering
def render_grid(grid: list[int]) -> str:
    out = []
    for r in range(9):
        if r and r % 3 == 0:
            out.append("------+-------+------")
        row = [str(grid[9 * r + c]) for c in range(9)]
        out.append(" | ".join(" ".join(row[i:i + 3]) for i in (0, 3, 6)))
    return "\n".join(out)


def render_cages(puzzle: Puzzle) -> str:
    """Cage map: each cell shows its cage label; the legend gives the sums."""
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789@$%&*+=?!<>"
    owner = {i: labels[k % len(labels)] for k, cage in enumerate(puzzle.cages) for i in cage.cells}
    lines = []
    for r in range(9):
        lines.append(" ".join(owner.get(9 * r + c, ".") for c in range(9)))
    legend = ", ".join(f"{labels[k % len(labels)]}={c.total}" for k, c in enumerate(puzzle.cages))
    return "\n".join(lines) + "\nsums: " + legend
