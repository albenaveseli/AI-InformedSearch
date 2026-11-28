"""SpOC-3 Torso Decompositions: graph I/O and the exact objective evaluation.

Decision vector x = [p_1, ..., p_n, t]: p is a permutation of the vertices, t in 0..n-1.
* p orients every edge from the earlier to the later vertex.
* Scanning p left to right, every vertex u makes its out-neighbours (later neighbours,
  including fill edges added before) pairwise adjacent: the classic *elimination game*.
* torso = the last n - t vertices of p;   size = n - t   (maximise)
* width = max out-degree of a torso vertex in the filled graph       (minimise)

Two facts make the evaluation fast and the search smart:
1. Tarjan & Yannakakis (1984): it is enough to merge out(u) into out(v) for the
   *earliest* out-neighbour v of u; the result is exactly the filled graph.
   With out-sets stored as Python int bitsets over positions, one evaluation is
   n bitset ORs, i.e. a few milliseconds even for the dense 'hard' graph.
2. For a fixed p, width(t) = max(outdeg[t:]) is non-increasing in t, so ONE pass
   gives the width for EVERY threshold t, i.e. a whole Pareto front per permutation.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import accumulate
from typing import Iterator, Sequence

WIDTH_CAP = 501          # widths above 500 are scored as 501 by the challenge


@dataclass(frozen=True)
class Graph:
    n: int
    adj: tuple[frozenset[int], ...]

    @property
    def m(self) -> int:
        return sum(len(a) for a in self.adj) // 2

    @classmethod
    def from_edges(cls, n: int, edges: Sequence[tuple[int, int]]) -> "Graph":
        adj: list[set[int]] = [set() for _ in range(n)]
        for u, v in edges:
            if u != v:
                adj[u].add(v)
                adj[v].add(u)
        return cls(n, tuple(frozenset(a) for a in adj))

    @classmethod
    def load(cls, path: str) -> "Graph":
        edges = []
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) >= 2 and not line.startswith(("c", "p", "#", "%")):
                    edges.append((int(parts[0]), int(parts[1])))
        n = 1 + max(max(e) for e in edges)
        return cls.from_edges(n, edges)


def iter_bits(mask: int) -> Iterator[int]:
    while mask:
        low = mask & -mask
        yield low.bit_length() - 1
        mask ^= low


# ------------------------------------------------------------------------- evaluation
def position_adjacency(graph: Graph, perm: Sequence[int]) -> list[int]:
    """A[i] = bitset of the POSITIONS of the neighbours of the vertex at position i."""
    pos = [0] * graph.n
    for i, v in enumerate(perm):
        pos[v] = i
    return [sum(1 << pos[u] for u in graph.adj[v]) for v in perm]


def out_degrees(A: Sequence[int]) -> list[int]:
    """Out-degree of every position in the filled graph (Tarjan-Yannakakis merging)."""
    n = len(A)
    higher = [(A[i] >> (i + 1)) << (i + 1) for i in range(n)]   # keep later positions only
    out = [0] * n
    for i in range(n):
        h = higher[i]
        if h:
            out[i] = h.bit_count()
            low = h & -h                                   # earliest out-neighbour
            higher[low.bit_length() - 1] |= h ^ low
    return out


def width_profile(out: Sequence[int]) -> list[int]:
    """W[t] = width of the torso that starts at position t (suffix maximum)."""
    return list(accumulate(reversed(out), max))[::-1]


def evaluate(graph: Graph, x: Sequence[int]) -> tuple[int, int]:
    """Official objectives of a decision vector: (torso size, width)."""
    perm, t = list(x[:-1]), x[-1]
    if sorted(perm) != list(range(graph.n)) or not 0 <= t < graph.n:
        raise ValueError("x must be a permutation of 0..n-1 followed by t in 0..n-1")
    width = width_profile(out_degrees(position_adjacency(graph, perm)))[t]
    return graph.n - t, min(width, WIDTH_CAP)


def evaluate_naive(graph: Graph, x: Sequence[int]) -> tuple[int, int]:
    """Literal implementation of the challenge text (slow), used only in tests."""
    perm, t = list(x[:-1]), x[-1]
    pos = {v: i for i, v in enumerate(perm)}
    nbrs = [set(a) for a in graph.adj]
    for u in perm:
        out = [v for v in nbrs[u] if pos[v] > pos[u]]
        for a in out:
            for b in out:
                if a != b:
                    nbrs[a].add(b)
    width = max(sum(pos[v] > pos[u] for v in nbrs[u]) for u in perm[t:])
    return graph.n - t, min(width, WIDTH_CAP)
