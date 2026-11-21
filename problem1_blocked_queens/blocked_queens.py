"""Blocked N-Queens: instance I/O (ASP-competition format) and the search problem.

Search formulation
------------------
* Every row must hold exactly one queen.
* State  : (queens, rows, free)
    queens  = placed queens as sorted (row, col) pairs;
    rows    = the rows that are still empty (ascending);
    free[i] = bitmask of columns still *legal* in rows[i]: not blocked and not
              attacked (column or diagonal) by a placed queen (forward checking).
* Start  : no queens; free[r] = the non-blocked squares of row r.
* Action : put a queen on a legal square of the MOST CONSTRAINED empty row
           (fewest legal squares, "fail-first"). This loses no solution, because that
           row needs a queen in any case, and it cuts the branching factor a lot.
           Step cost 1.
* Goal   : N queens placed.
Only legal squares are offered, so every reachable state is conflict-free and any goal
state is a valid solution. Every solution costs exactly N (one step per queen).
Rows / columns are 0-based internally and 1-based in the ASP files.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass
from typing import Iterator, NamedTuple


@dataclass(frozen=True)
class Instance:
    n: int
    blocked: frozenset[tuple[int, int]]   # 0-based (row, col)

    @property
    def full_mask(self) -> int:
        return (1 << self.n) - 1

    def row_mask(self, r: int) -> int:
        """Bitmask of the non-blocked columns of row r."""
        mask = self.full_mask
        for (br, bc) in self.blocked:
            if br == r:
                mask &= ~(1 << bc)
        return mask


class State(NamedTuple):
    queens: tuple[tuple[int, int], ...]
    rows: tuple[int, ...]
    free: tuple[int, ...]

    @property
    def placed(self) -> int:
        return len(self.queens)

    @property
    def remaining(self) -> int:
        return len(self.rows)

    def columns(self, n: int) -> tuple[int, ...]:
        """Column of the queen in each row 0..n-1 (only meaningful for a goal state)."""
        cols = [-1] * n
        for r, c in self.queens:
            cols[r] = c
        return tuple(cols)


# --------------------------------------------------------------------------- search problem
def start_state(inst: Instance) -> State:
    return State((), tuple(range(inst.n)), tuple(inst.row_mask(r) for r in range(inst.n)))


def is_goal(state: State) -> bool:
    return state.remaining == 0


def successors(state: State) -> Iterator[tuple[State, float]]:
    """Place a queen on each legal square of the most constrained empty row (cost 1 each)."""
    if not state.rows:
        return
    i = min(range(len(state.rows)), key=lambda k: state.free[k].bit_count())
    row = state.rows[i]
    rows = state.rows[:i] + state.rows[i + 1:]
    rest = state.free[:i] + state.free[i + 1:]
    for col in iter_bits(state.free[i]):
        new_free = tuple(mask & ~attacked_columns(col, abs(r - row)) for r, mask in zip(rows, rest))
        yield State(tuple(sorted(state.queens + ((row, col),))), rows, new_free), 1.0


def attacked_columns(col: int, distance: int) -> int:
    """Columns attacked by a queen in column `col` in a row `distance` rows away."""
    mask = (1 << col) | (1 << (col + distance))       # bits beyond N are harmless
    if col >= distance:
        mask |= 1 << (col - distance)
    return mask


def iter_bits(mask: int) -> Iterator[int]:
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


# --------------------------------------------------------------------------- validation
def is_valid_solution(inst: Instance, queens: tuple[int, ...]) -> bool:
    """Independent checker: N queens, none blocked, no shared column/diagonal."""
    if len(queens) != inst.n:
        return False
    if any((r, c) in inst.blocked or not 0 <= c < inst.n for r, c in enumerate(queens)):
        return False
    cols = set(queens)
    diag = {r - c for r, c in enumerate(queens)}
    anti = {r + c for r, c in enumerate(queens)}
    return len(cols) == len(diag) == len(anti) == inst.n


# --------------------------------------------------------------------------- ASP format I/O
_NUM = re.compile(r"num\(\s*(\d+)\s*(?:\.\.\s*(\d+)\s*)?\)")      # num(3). or num(1..N).
_BLOCK = re.compile(r"block\(\s*(\d+)\s*,\s*(\d+)\s*\)")


def parse_asp(text: str) -> Instance:
    """Parse `num(1). ... num(N).` (or `num(1..N).`) and `block(i,j).` facts (1-based)."""
    nums = [int(hi or lo) for lo, hi in _NUM.findall(text)]
    if not nums:
        raise ValueError("no num/1 facts found")
    n = max(nums)
    blocked = set()
    for i, j in _BLOCK.findall(text):
        r, c = int(i) - 1, int(j) - 1
        if not (0 <= r < n and 0 <= c < n):
            raise ValueError(f"block({i},{j}) is outside a {n}x{n} board")
        blocked.add((r, c))
    return Instance(n, frozenset(blocked))


def load(path: str) -> Instance:
    with open(path, encoding="utf-8") as fh:
        return parse_asp(fh.read())


def to_asp(inst: Instance) -> str:
    nums = " ".join(f"num({i})." for i in range(1, inst.n + 1))
    blocks = " ".join(f"block({r + 1},{c + 1})." for r, c in sorted(inst.blocked))
    return f"{nums}\n{blocks}\n"


def solution_to_asp(queens: tuple[int, ...]) -> str:
    return " ".join(f"queen({r + 1},{c + 1})." for r, c in enumerate(queens))


def render(inst: Instance, queens: tuple[int, ...] = ()) -> str:
    """ASCII board: Q = queen, # = blocked, . = empty."""
    rows = []
    for r in range(inst.n):
        cells = []
        for c in range(inst.n):
            if r < len(queens) and queens[r] == c:
                cells.append("Q")
            elif (r, c) in inst.blocked:
                cells.append("#")
            else:
                cells.append(".")
        rows.append(" ".join(cells))
    return "\n".join(rows)


def random_solution(n: int, rng: random.Random, max_steps: int = 100_000) -> tuple[int, ...]:
    """A random N-queens solution (empty board) by the min-conflicts local search."""
    if n in (2, 3):
        raise ValueError("N-queens has no solution for N = 2 or 3")
    while True:                                           # restart if a run gets stuck
        cols = [rng.randrange(n) for _ in range(n)]
        col_cnt, diag_cnt, anti_cnt = [0] * n, [0] * (2 * n), [0] * (2 * n)

        def move(r: int, c: int, delta: int) -> None:
            col_cnt[c] += delta
            diag_cnt[r - c + n] += delta
            anti_cnt[r + c] += delta

        def attackers(r: int, c: int) -> int:
            return col_cnt[c] + diag_cnt[r - c + n] + anti_cnt[r + c]

        for r, c in enumerate(cols):
            move(r, c, +1)
        for _ in range(max_steps):
            bad = [r for r, c in enumerate(cols) if attackers(r, c) > 3]   # 3 = the queen itself
            if not bad:
                return tuple(cols)
            r = rng.choice(bad)
            move(r, cols[r], -1)
            scores = [attackers(r, x) for x in range(n)]
            best = min(scores)
            cols[r] = rng.choice([x for x in range(n) if scores[x] == best])
            move(r, cols[r], +1)


def planted_instance(n: int, density: float, seed: int) -> Instance:
    """Guaranteed solvable: block squares at random but never those of a hidden solution."""
    rng = random.Random(seed)
    hidden = set(enumerate(random_solution(n, rng)))
    blocked = {(r, c) for r in range(n) for c in range(n)
               if (r, c) not in hidden and rng.random() < density}
    return Instance(n, frozenset(blocked))


def random_instance(n: int, density: float, seed: int) -> Instance:
    """Block each square independently with probability `density` (may be unsolvable)."""
    rng = random.Random(seed)
    blocked = {(r, c) for r in range(n) for c in range(n) if rng.random() < density}
    return Instance(n, frozenset(blocked))
