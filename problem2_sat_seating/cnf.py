"""Minimal CNF builder with the cardinality encodings the seating model needs.

Literals are non-zero ints (DIMACS convention): v is "v is true", -v is "v is false".

at_most_k uses the *sequential counter* of C. Sinz (2005), "Towards an Optimal CNF
Encoding of Boolean Cardinality Constraints". For x_1..x_n it introduces auxiliary
variables s[i][j] (i = 1..n-1, j = 1..k) meaning "at least j of x_1..x_i are true":

    x_i            -> s[i][1]                  (counting starts)
    s[i-1][j]      -> s[i][j]                  (a count never decreases)
    x_i & s[i-1][j-1] -> s[i][j]               (x_i raises the count by one)
    x_i & s[i-1][k]   -> false                 (a (k+1)-th true literal is forbidden)

O(n*k) clauses and auxiliary variables, and unit propagation keeps it arc-consistent.
"""
from __future__ import annotations

from itertools import combinations
from typing import Iterable, Sequence

Clause = list[int]


class CNF:
    def __init__(self) -> None:
        self.num_vars = 0
        self.clauses: list[Clause] = []

    # ----------------------------------------------------------------- variables / clauses
    def new_var(self) -> int:
        self.num_vars += 1
        return self.num_vars

    def add(self, clause: Iterable[int]) -> None:
        self.clauses.append(list(clause))

    # ----------------------------------------------------------------- cardinality constraints
    def at_least_one(self, lits: Sequence[int]) -> None:
        self.add(lits)

    def at_most_one(self, lits: Sequence[int]) -> None:
        """Pairwise encoding: best for short lists such as the 10 tables of a guest."""
        for a, b in combinations(lits, 2):
            self.add([-a, -b])

    def exactly_one(self, lits: Sequence[int]) -> None:
        self.at_least_one(lits)
        self.at_most_one(lits)

    def at_most_k(self, lits: Sequence[int], k: int) -> None:
        """Sequential counter (Sinz 2005): sum(lits) <= k."""
        n = len(lits)
        if k >= n:
            return
        if k <= 0:
            for x in lits:
                self.add([-x])
            return
        prev: list[int] = []                       # s[i-1][1..k]; empty for i = 1
        for i, x in enumerate(lits):
            if i == n - 1:                         # last literal only needs the overflow clause
                self.add([-x, -prev[k - 1]])
                break
            cur = [self.new_var() for _ in range(k)]
            self.add([-x, cur[0]])
            for j in range(k):
                if prev:
                    self.add([-prev[j], cur[j]])
                    if j > 0:
                        self.add([-x, -prev[j - 1], cur[j]])
            if prev:
                self.add([-x, -prev[k - 1]])
            prev = cur

    def at_least_k(self, lits: Sequence[int], k: int) -> None:
        """sum(lits) >= k  <=>  sum(not lits) <= n - k."""
        self.at_most_k([-x for x in lits], len(lits) - k)

    # ----------------------------------------------------------------- export
    def to_dimacs(self, comments: Iterable[str] = ()) -> str:
        head = [f"c {c}" for c in comments]
        head.append(f"p cnf {self.num_vars} {len(self.clauses)}")
        body = (" ".join(map(str, cl)) + " 0" for cl in self.clauses)
        return "\n".join([*head, *body]) + "\n"
