"""Constraints for Killer Sudoku (domain bit v <=> digit v).

AllDifferent(scope, is_permutation)
    * singleton elimination: an assigned value is removed from the other cells
    * pigeonhole: fewer available values than cells -> fail
    * hidden single (only if the scope must use *every* value, i.e. a row/column/box
      of 9 cells over digits 1..9): a value possible in exactly one cell is placed there
    The propagator loops until nothing changes (idempotent).

CageSum(scope, total)
    The cells of a cage are all different AND sum to `total`. This propagator enforces
    *generalized arc consistency* on that combined constraint: a digit stays in a cell's
    domain iff it belongs to at least one complete assignment of the cage that uses
    distinct digits, respects all current domains and hits the exact sum.
    Implemented as dynamic programming over states (cells done, set of digits used):
      forward  pass: which digit sets are reachable after cells 0..i-1
      backward pass: which of them can still be completed to the exact total
    A cage has at most 2^9 = 512 digit sets per layer, so this is cheap and exact.
"""
from __future__ import annotations

from csp import bits, single_value

DIGIT_SUM = [sum(bits(m)) for m in range(1 << 10)]          # sum of the digits in a mask


class AllDifferent:
    def __init__(self, scope: tuple[int, ...], is_permutation: bool = False) -> None:
        self.scope = scope
        self.is_permutation = is_permutation

    def propagate(self, dom: list[int]) -> dict[int, int] | None:
        local = {v: dom[v] for v in self.scope}
        changed = True
        while changed:
            changed = False
            fixed = 0
            for v, m in local.items():
                if single_value(m) is not None:
                    if fixed & m:                              # two cells with the same digit
                        return None
                    fixed |= m
            for v, m in local.items():
                if single_value(m) is None and m & fixed:
                    local[v] = m & ~fixed
                    if not local[v]:
                        return None
                    changed = True
            union = 0
            for m in local.values():
                union |= m
            if union.bit_count() < len(self.scope):
                return None
            if self.is_permutation:
                for value in bits(union):
                    holders = [v for v, m in local.items() if m >> value & 1]
                    if len(holders) == 1 and local[holders[0]] != 1 << value:
                        local[holders[0]] = 1 << value
                        changed = True
        return {v: m for v, m in local.items() if m != dom[v]}


class CageSum:
    def __init__(self, scope: tuple[int, ...], total: int) -> None:
        self.scope = scope
        self.total = total

    def propagate(self, dom: list[int]) -> dict[int, int] | None:
        doms = [dom[v] for v in self.scope]
        k, total = len(doms), self.total

        reach: list[set[int]] = [{0}]                       # forward pass
        for d in doms:
            layer = set()
            for used in reach[-1]:
                for value in bits(d & ~used):
                    nxt = used | (1 << value)
                    if DIGIT_SUM[nxt] <= total:
                        layer.add(nxt)
            reach.append(layer)

        alive = {m for m in reach[k] if DIGIT_SUM[m] == total}
        if not alive:
            return None
        support = [0] * k                                   # backward pass
        for i in range(k - 1, -1, -1):
            prev_alive = set()
            for used in reach[i]:
                for value in bits(doms[i] & ~used):
                    if used | (1 << value) in alive:
                        support[i] |= 1 << value
                        prev_alive.add(used)
            alive = prev_alive
        return {v: s for v, s in zip(self.scope, support) if s != dom[v]}
