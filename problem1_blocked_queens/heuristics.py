"""Heuristics for A* on Blocked N-Queens.

Notation for a state s with k queens placed:
    R      = the N-k rows still empty
    f_r    = number of legal (free) squares left in row r in R
Every solution costs exactly N, so the true cost-to-go is
    h*(s) = N - k   if s can still be completed,   h*(s) = inf otherwise.
A heuristic is admissible iff h(s) <= N - k for every state that can be completed.

H1, H2 and H3 below all have the same form  h(s) = sum over r in R of phi(f_r).
They differ only in the per-row cost phi:

    H1 remaining queens   phi(f) = 1                    admissible, consistent, no dead-end detection
    H2 attacked squares   phi(f) = 2 - f/N              NOT admissible (phi > 1 when a square is lost)
    H3 MRV / freedom      phi(f) = N/f  (inf if f = 0)  NOT admissible (phi > 1 when f < N)

H_A is the admissible heuristic proposed from the experiments (see README):
keep the exact value N-k of H1, but return inf whenever a *necessary* condition
for completion fails (that is h* = inf, so admissibility holds):
    (a) some row in R has f_r = 0              (MRV dead end, the strength of H3)
    (b) fewer free columns than empty rows     (pigeonhole / Hall condition)
    (c) fewer free diagonals (either direction) than empty rows
Its tie-breaker uses H3, so it explores like H3 but keeps the guarantee.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

from blocked_queens import State

Heuristic = Callable[[State], float]


def h1_remaining_queens(n: int) -> Heuristic:
    def h(s: State) -> float:
        return float(s.remaining)
    return h


def h2_attacked_squares(n: int) -> Heuristic:
    def h(s: State) -> float:
        return sum(2.0 - mask.bit_count() / n for mask in s.free)
    return h


def h3_mrv(n: int) -> Heuristic:
    def h(s: State) -> float:
        total = 0.0
        for mask in s.free:
            f = mask.bit_count()
            if f == 0:
                return math.inf
            total += n / f
        return total
    return h


def is_dead_end(s: State) -> bool:
    """True if a necessary condition for completing s fails (so h*(s) = inf)."""
    need = s.remaining
    if need == 0:
        return False
    n_rows = max(s.rows) + 1
    cols = diags = antis = 0
    for r, mask in zip(s.rows, s.free):
        if mask == 0:                                    # (a) empty row
            return True
        cols |= mask                                     # bit c
        antis |= mask << r                               # bit r + c      (anti-diagonal id)
        diags |= mask << (n_rows - r)                    # bit c - r + n  (diagonal id)
    return min(cols.bit_count(), diags.bit_count(), antis.bit_count()) < need   # (b), (c)


def h_admissible(n: int) -> Heuristic:
    def h(s: State) -> float:
        return math.inf if is_dead_end(s) else float(s.remaining)
    return h


@dataclass(frozen=True)
class HeuristicSpec:
    key: str
    name: str
    make: Callable[[int], Heuristic]
    make_tie: Callable[[int], Heuristic] | None = None   # optional tie-breaker on equal f


HEURISTICS: dict[str, HeuristicSpec] = {
    spec.key: spec
    for spec in (
        HeuristicSpec("h1", "H1 remaining queens", h1_remaining_queens),
        HeuristicSpec("h2", "H2 attacked squares", h2_attacked_squares),
        HeuristicSpec("h3", "H3 MRV (N / free squares)", h3_mrv),
        HeuristicSpec("hA", "HA admissible (dead-end aware)", h_admissible, make_tie=h3_mrv),
    )
}
