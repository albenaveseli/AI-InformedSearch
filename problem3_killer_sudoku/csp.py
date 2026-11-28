"""A small, generic finite-domain CSP solver.

* Domains are bitmasks: bit v set  <=>  value v is still possible.
* Each constraint implements `propagate(dom) -> dict[var, new_mask] | None`
  (None = some domain became empty = inconsistency).
* `propagate_all` runs an AC-3 style queue: whenever a domain shrinks, every
  constraint on that variable is re-queued, until a fixpoint is reached.
* Search = backtracking + MRV (minimum remaining values) + full propagation
  (MAC: Maintaining Arc Consistency) after every decision.
"""
from __future__ import annotations

import random
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Iterator, Protocol, Sequence


def bits(mask: int) -> Iterator[int]:
    """Values (bit positions) present in mask, ascending."""
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


def single_value(mask: int) -> int | None:
    return mask.bit_length() - 1 if mask and mask & (mask - 1) == 0 else None


class Constraint(Protocol):
    scope: tuple[int, ...]

    def propagate(self, dom: list[int]) -> dict[int, int] | None: ...


@dataclass
class Stats:
    nodes: int = 0
    backtracks: int = 0
    propagations: int = 0
    seconds: float = 0.0


@dataclass
class CSP:
    domains: list[int]
    constraints: Sequence[Constraint]
    watchers: list[list[int]] = field(init=False)          # var -> indices of its constraints

    def __post_init__(self) -> None:
        self.watchers = [[] for _ in self.domains]
        for ci, c in enumerate(self.constraints):
            for v in c.scope:
                self.watchers[v].append(ci)

    # ------------------------------------------------------------------ propagation
    def propagate_all(self, dom: list[int], queue_from: Sequence[int] | None, stats: Stats) -> bool:
        """Shrink `dom` in place to a fixpoint. Returns False on inconsistency."""
        if queue_from is None:
            pending = deque(range(len(self.constraints)))
        else:
            pending = deque(dict.fromkeys(ci for v in queue_from for ci in self.watchers[v]))
        queued = set(pending)
        while pending:
            ci = pending.popleft()
            queued.discard(ci)
            stats.propagations += 1
            changes = self.constraints[ci].propagate(dom)
            if changes is None:
                return False
            for var, mask in changes.items():
                if mask == 0:
                    return False
                dom[var] = mask
                for cj in self.watchers[var]:
                    if cj != ci and cj not in queued:
                        queued.add(cj)
                        pending.append(cj)
        return True

    # ------------------------------------------------------------------ search
    def solve(self, limit: int = 1, rng: random.Random | None = None) -> tuple[list[list[int]], Stats]:
        """Return up to `limit` solutions (as value lists) and search statistics.

        With `rng`, value order is shuffled (used to generate random grids)."""
        stats = Stats()
        t0 = time.perf_counter()
        solutions: list[list[int]] = []
        dom = list(self.domains)
        if self.propagate_all(dom, None, stats):
            self._search(dom, limit, rng, solutions, stats)
        stats.seconds = time.perf_counter() - t0
        return solutions, stats

    def _search(self, dom: list[int], limit: int, rng, solutions: list, stats: Stats) -> None:
        stats.nodes += 1
        var = self._select_mrv(dom)
        if var is None:                                       # every domain is a singleton
            solutions.append([single_value(m) for m in dom])
            return
        values = list(bits(dom[var]))
        if rng is not None:
            rng.shuffle(values)
        for value in values:
            child = list(dom)
            child[var] = 1 << value
            if self.propagate_all(child, [var], stats):
                self._search(child, limit, rng, solutions, stats)
                if len(solutions) >= limit:
                    return
            stats.backtracks += 1

    @staticmethod
    def _select_mrv(dom: list[int]) -> int | None:
        best, best_size = None, 99
        for v, m in enumerate(dom):
            size = m.bit_count()
            if 1 < size < best_size:
                best, best_size = v, size
                if size == 2:
                    break
        return best
