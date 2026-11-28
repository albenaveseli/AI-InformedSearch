"""Generate Killer Sudoku puzzles with a UNIQUE solution.

1. Random solved grid: solve the empty Sudoku CSP with shuffled value order.
2. Random partition into connected cages (no repeated digit inside a cage).
3. Uniqueness repair: while the CSP finds two solutions, split the cage that
   contains a cell where the two solutions differ (never adds a given digit
   unless a cage has shrunk to one cell).

    python generate.py            -> instances/killer_*.json
"""
from __future__ import annotations

import os
import random

from killer import Cage, Puzzle, build_csp


def neighbours(i: int) -> list[int]:
    r, c = divmod(i, 9)
    return [9 * rr + cc for rr, cc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
            if 0 <= rr < 9 and 0 <= cc < 9]


def random_grid(rng: random.Random) -> list[int]:
    solutions, _ = build_csp(None).solve(limit=1, rng=rng)
    return solutions[0]


def random_cages(grid: list[int], max_size: int, rng: random.Random) -> list[list[int]]:
    free = set(range(81))
    cages = []
    while free:
        start = rng.choice(sorted(free))
        cage, digits = [start], {grid[start]}
        free.discard(start)
        target = rng.randint(2, max_size)
        while len(cage) < target:
            frontier = sorted({n for i in cage for n in neighbours(i)
                               if n in free and grid[n] not in digits})
            if not frontier:
                break
            nxt = rng.choice(frontier)
            cage.append(nxt)
            digits.add(grid[nxt])
            free.discard(nxt)
        cages.append(cage)
    return merge_singletons(grid, cages)


def merge_singletons(grid: list[int], cages: list[list[int]]) -> list[list[int]]:
    """A 1-cell cage is just a given digit: merge it into a neighbouring cage when possible."""
    for single in [c for c in cages if len(c) == 1]:
        cell = single[0]
        for other in cages:
            if other is not single and len(other) < 9 and grid[cell] not in {grid[i] for i in other} \
                    and any(n in other for n in neighbours(cell)):
                other.append(cell)
                cages.remove(single)
                break
    return cages


def connected_parts(cells: list[int]) -> list[list[int]]:
    left, parts = set(cells), []
    while left:
        stack, part = [left.pop()], []
        while stack:
            i = stack.pop()
            part.append(i)
            for n in neighbours(i):
                if n in left:
                    left.discard(n)
                    stack.append(n)
        parts.append(part)
    return parts


def split(cage: list[int], at: int) -> list[list[int]]:
    """Split a cage into a connected half containing `at` plus the connected rest."""
    half, order = {at}, [at]
    while len(half) < (len(cage) + 1) // 2:
        frontier = [n for i in order for n in neighbours(i) if n in cage and n not in half]
        if not frontier:
            break
        half.add(frontier[0])
        order.append(frontier[0])
    rest = [i for i in cage if i not in half]
    return [sorted(half)] + connected_parts(rest)


def make_puzzle(name: str, seed: int, max_size: int) -> Puzzle:
    rng = random.Random(seed)
    grid = random_grid(rng)
    cages = random_cages(grid, max_size, rng)
    while True:
        puzzle = Puzzle(name, tuple(Cage(sum(grid[i] for i in c), tuple(sorted(c))) for c in cages))
        solutions, _ = build_csp(puzzle).solve(limit=2)
        if len(solutions) == 1:
            return puzzle
        a, b = solutions
        diff = next(i for i in range(81) if a[i] != b[i])
        k = next(k for k, c in enumerate(cages) if diff in c)
        cages[k:k + 1] = split(cages[k], diff)


def main() -> None:
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instances")
    os.makedirs(out, exist_ok=True)
    for name, seed, size in (("killer_easy", 11, 3), ("killer_medium", 22, 4), ("killer_hard", 33, 6)):
        p = make_puzzle(name, seed, size)
        p.to_json(os.path.join(out, f"{name}.json"))
        sizes = [len(c.cells) for c in p.cages]
        print(f"{name}: {len(p.cages)} cages, sizes {min(sizes)}..{max(sizes)}, "
              f"singletons {sizes.count(1)}")


if __name__ == "__main__":
    main()
