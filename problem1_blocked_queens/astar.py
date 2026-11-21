"""Generic, reusable A* search.

The algorithm knows nothing about N-Queens: it only needs a start state, a
successor function, a goal test and a heuristic. States must be hashable.

Priority of a node = (f, -g, tie_breaker(state), insertion_order) with
f = g + h. Ties on f are broken in favour of deeper nodes (larger g, i.e. closer
to a goal, the standard A* tie-breaking rule), then by the optional
problem-specific tie-breaker, then FIFO. Tie-breaking never changes which
f-values are expanded, so it does not affect optimality.
Nodes with h = inf are pruned (provably no goal below them).
"""
from __future__ import annotations

import heapq
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Generic, Hashable, Iterable, TypeVar

S = TypeVar("S", bound=Hashable)


@dataclass
class SearchResult(Generic[S]):
    path: list[S] | None          # start ... goal, or None if no goal found
    cost: float                   # g(goal), inf if not found
    expanded: int = 0             # nodes taken out of the frontier and expanded
    generated: int = 0            # successor nodes created
    pruned: int = 0               # successors discarded because h = inf
    max_frontier: int = 0         # peak size of the open list
    seconds: float = 0.0
    hit_limit: bool = False       # stopped because of max_expansions
    expanded_states: list[S] = field(default_factory=list)  # filled if record=True

    @property
    def solved(self) -> bool:
        return self.path is not None


def a_star(
    start: S,
    successors: Callable[[S], Iterable[tuple[S, float]]],
    is_goal: Callable[[S], bool],
    heuristic: Callable[[S], float],
    tie_breaker: Callable[[S], float] | None = None,
    max_expansions: int | None = None,
    record: bool = False,
) -> SearchResult[S]:
    """Run A* from `start`. `successors(s)` yields (child, step_cost) pairs."""
    t0 = time.perf_counter()
    tie = tie_breaker or (lambda _s: 0.0)
    result: SearchResult[S] = SearchResult(path=None, cost=math.inf)

    h0 = heuristic(start)
    if math.isinf(h0):
        result.seconds = time.perf_counter() - t0
        return result

    order = 0
    frontier: list[tuple[float, float, float, int, S]] = [(h0, -0.0, tie(start), order, start)]
    best_g: dict[S, float] = {start: 0.0}
    parent: dict[S, S | None] = {start: None}

    while frontier:
        result.max_frontier = max(result.max_frontier, len(frontier))
        _f, neg_g, _t, _o, state = heapq.heappop(frontier)
        g = -neg_g
        if g > best_g[state]:              # stale entry, a cheaper path was found later
            continue
        if is_goal(state):
            result.path = _reconstruct(parent, state)
            result.cost = g
            break
        if max_expansions is not None and result.expanded >= max_expansions:
            result.hit_limit = True
            break

        result.expanded += 1
        if record:
            result.expanded_states.append(state)

        for child, step in successors(state):
            result.generated += 1
            g_child = g + step
            if g_child >= best_g.get(child, math.inf):
                continue
            h = heuristic(child)
            if math.isinf(h):
                result.pruned += 1
                continue
            best_g[child] = g_child
            parent[child] = state
            order += 1
            heapq.heappush(frontier, (g_child + h, -g_child, tie(child), order, child))

    result.seconds = time.perf_counter() - t0
    return result


def _reconstruct(parent: dict[S, S | None], goal: S) -> list[S]:
    path = [goal]
    while (p := parent[path[-1]]) is not None:
        path.append(p)
    return path[::-1]
