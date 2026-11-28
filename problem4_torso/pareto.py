"""Pareto archive, 2-D hypervolume and optimal selection of the <= 20 submitted points.

Both objectives are expressed as minimisation:  f1 = t (= n - torso size),  f2 = width.
Reference point: (n, 501): t can be at most n-1 and widths above 500 score as 501
(the challenge does not publish its reference point, so this is our assumption).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from torso import WIDTH_CAP


@dataclass
class Entry:
    t: int
    width: int
    perm: tuple[int, ...]

    def decision_vector(self) -> list[int]:
        return [*self.perm, self.t]


class Archive:
    """For every width w: the smallest t reached with width <= w, and its permutation."""

    def __init__(self, n: int) -> None:
        self.n = n
        self.best: dict[int, Entry] = {}

    def offer(self, perm: Sequence[int], profile: Sequence[int]) -> int:
        """Insert the front of one permutation; returns how many points improved."""
        improved = 0
        perm_copy: tuple[int, ...] | None = None
        prev = None
        for t, w in enumerate(profile):                 # profile is non-increasing
            if w == prev or w >= WIDTH_CAP:
                prev = w
                continue
            prev = w
            cur = self.best.get(w)
            if cur is None or t < cur.t:
                perm_copy = perm_copy or tuple(perm)
                self.best[w] = Entry(t, w, perm_copy)
                improved += 1
        return improved

    def front(self) -> list[Entry]:
        """Non-dominated entries sorted by t ascending (so width descending)."""
        result, best_t = [], self.n
        for w in sorted(self.best):
            e = self.best[w]
            if e.t < best_t:
                result.append(e)
                best_t = e.t
        return sorted(result, key=lambda e: e.t)


def hypervolume(points: Sequence[tuple[int, int]], n: int, ref_w: int = WIDTH_CAP) -> int:
    """Area dominated by (t, w) points inside the box [0, n] x [0, ref_w]."""
    area, last_t, best_w = 0, None, ref_w
    pts = sorted(p for p in points if p[1] < ref_w)
    staircase = []
    for t, w in pts:
        if w < best_w:
            staircase.append((t, w))
            best_w = w
    for k, (t, w) in enumerate(staircase):
        nxt = staircase[k + 1][0] if k + 1 < len(staircase) else n
        area += (nxt - t) * (ref_w - w)
    return area


def profile_hypervolume(profile: Sequence[int]) -> int:
    """Hypervolume of ALL (t, W[t]) points of one permutation (the search objective)."""
    return sum(WIDTH_CAP - min(w, WIDTH_CAP) for w in profile)


def select_best_subset(front: Sequence[Entry], k: int, n: int, ref_w: int = WIDTH_CAP) -> list[Entry]:
    """Exact DP: the <= k front points with the largest hypervolume.

    Points sorted by t ascending have widths descending; choosing i followed by j
    contributes the rectangle (t_j - t_i) * (ref_w - w_i).  O(k * m^2)."""
    pts = sorted(front, key=lambda e: e.t)
    m = len(pts)
    if m <= k:
        return list(pts)
    NEG = -1
    # value[c][i] = best area using point i as the first of at most c chosen points
    value = [[NEG] * m for _ in range(k + 1)]
    choice = [[None] * m for _ in range(k + 1)]
    for c in range(1, k + 1):
        for i in range(m - 1, -1, -1):
            h = ref_w - pts[i].width
            best, arg = (n - pts[i].t) * h, None             # i is the last point
            if c > 1:
                for j in range(i + 1, m):
                    v = (pts[j].t - pts[i].t) * h + value[c - 1][j]
                    if v > best:
                        best, arg = v, j
            value[c][i], choice[c][i] = best, arg
    i = max(range(m), key=lambda i: value[k][i])
    chosen, c = [], k
    while i is not None:
        chosen.append(pts[i])
        i, c = choice[c][i], c - 1
    return chosen
