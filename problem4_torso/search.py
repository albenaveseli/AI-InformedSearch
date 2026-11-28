"""Construction heuristic + local-search metaheuristics over permutations.

Representation : a permutation p (the threshold t is NOT searched: one evaluation of p
                 yields the width for every t, and the archive keeps the best t per width).
Objective      : maximise the hypervolume of p's own front, HV(p) = sum_t (501 - W_p[t]).
                 Every evaluated p is also offered to the global Pareto archive.

Algorithms
* min_degree_order : greedy elimination (repeatedly eliminate a vertex of minimum
  current degree); randomised tie-breaking gives a GRASP-style multi-start.
* local_search     : four simple move operators, from the lightest to the heaviest
  change (see OPERATORS), chosen adaptively by their recent success (OperatorSelector).
    - temperature 0     -> hill climbing (accept only non-worsening moves)
    - temperature > 0   -> simulated annealing, Metropolis acceptance, geometric
                           cooling on a wall-clock schedule.
"""
from __future__ import annotations

import heapq
import math
import random
import time
from dataclasses import dataclass, field
from typing import Callable

from pareto import Archive, profile_hypervolume
from torso import Graph, iter_bits, out_degrees, position_adjacency, width_profile


# ------------------------------------------------------------------------- construction
def min_degree_order(graph: Graph, rng: random.Random | None = None) -> list[int]:
    """Minimum-degree elimination ordering (ties broken at random if rng is given)."""
    adj = [sum(1 << u for u in graph.adj[v]) for v in range(graph.n)]
    alive = (1 << graph.n) - 1
    noise = (lambda: rng.random()) if rng else (lambda: 0.0)
    heap = [(adj[v].bit_count(), noise(), v) for v in range(graph.n)]
    heapq.heapify(heap)
    order, done = [], [False] * graph.n
    while heap:
        deg, _, v = heapq.heappop(heap)
        if done[v] or deg != adj[v].bit_count():
            continue                                          # stale heap entry
        done[v] = True
        order.append(v)
        alive &= ~(1 << v)
        nb = adj[v] & alive
        for u in iter_bits(nb):                               # neighbours become a clique
            adj[u] = (adj[u] | nb) & alive & ~(1 << u)
            heapq.heappush(heap, (adj[u].bit_count(), noise(), u))
    return order


# ------------------------------------------------------------------------- state
Move = tuple[str, int, int]          # ("swap", i, j) or ("insert", src, dst)


class PermutationState:
    """A permutation with its position-space adjacency A (A[i] = bitset of the positions
    of the neighbours of the vertex at position i), updated incrementally by moves."""

    def __init__(self, graph: Graph, perm: list[int]) -> None:
        self.perm = list(perm)
        self.A = position_adjacency(graph, self.perm)
        self.evaluate()

    def evaluate(self) -> None:
        self.out = out_degrees(self.A)
        self.profile = width_profile(self.out)
        self.score = profile_hypervolume(self.profile)

    def swap(self, i: int, j: int) -> None:
        """Exchange the vertices at positions i and j. O(deg): only their neighbours change."""
        A, both = self.A, (1 << i) | (1 << j)
        for x in iter_bits(A[i] | A[j] | both):
            a = A[x]
            if ((a >> i) ^ (a >> j)) & 1:                     # exactly one of the bits set
                A[x] = a ^ both
        A[i], A[j] = A[j], A[i]
        self.perm[i], self.perm[j] = self.perm[j], self.perm[i]

    def insert(self, src: int, dst: int) -> None:
        """Move the vertex at position src to position dst; the vertices in between shift
        by one place. In every bitset this rotates the window [lo, hi] by one bit."""
        lo, hi = min(src, dst), max(src, dst)
        size, full = hi - lo + 1, (1 << (hi - lo + 1)) - 1
        A = self.A
        for x in range(len(A)):
            w = (A[x] >> lo) & full
            if w and w != full:
                if src > dst:                                 # vertex moves earlier
                    w = ((w << 1) | (w >> (size - 1))) & full
                else:                                         # vertex moves later
                    w = (w >> 1) | ((w & 1) << (size - 1))
                A[x] = (A[x] & ~(full << lo)) | (w << lo)
        A.insert(dst, A.pop(src))
        self.perm.insert(dst, self.perm.pop(src))

    def apply(self, move: Move) -> None:
        kind, a, b = move
        self.swap(a, b) if kind == "swap" else self.insert(a, b)

    def undo(self, move: Move) -> None:
        kind, a, b = move
        self.swap(a, b) if kind == "swap" else self.insert(b, a)

    def bottleneck(self, t: int) -> int:
        """Position in t.. whose out-degree equals the torso width W[t]."""
        w = self.profile[t]
        return next(b for b in range(t, len(self.out)) if self.out[b] == w)


# ------------------------------------------------------------------------- operators
# Each operator proposes one move for the current state (None = no move possible).
# Ordered from the lightest change to the heaviest one.
def adjacent_swap(s: PermutationState, rng: random.Random) -> Move:
    """Exchange two neighbouring vertices: the smallest possible change."""
    i = rng.randrange(len(s.perm) - 1)
    return ("swap", i, i + 1)


def random_swap(s: PermutationState, rng: random.Random) -> Move:
    """Exchange two arbitrary vertices."""
    i, j = rng.sample(range(len(s.perm)), 2)
    return ("swap", i, j)


def bottleneck_swap(s: PermutationState, rng: random.Random) -> Move | None:
    """Pick a random threshold t, take the vertex b that defines the width W[t] and
    exchange it with a random earlier vertex (b leaves the torso, someone else enters)."""
    b = s.bottleneck(rng.randrange(len(s.perm)))
    return ("swap", b, rng.randrange(b)) if b else None


def bottleneck_insert(s: PermutationState, rng: random.Random) -> Move | None:
    """Like bottleneck_swap, but b is moved earlier and everyone in between shifts one
    place later: the relative order of all other vertices is kept."""
    b = s.bottleneck(rng.randrange(len(s.perm)))
    return ("insert", b, rng.randrange(b)) if b else None


Operator = Callable[[PermutationState, random.Random], "Move | None"]
OPERATORS: tuple[Operator, ...] = (adjacent_swap, random_swap, bottleneck_swap, bottleneck_insert)


class OperatorSelector:
    """Adaptive operator selection (probability matching).

    Every operator keeps an exponentially smoothed success rate (how often it improved
    HV(p) recently) and is chosen with probability proportional to rate + floor. The
    floor keeps every operator in play, so one that becomes useful later is noticed."""

    def __init__(self, n_ops: int, alpha: float = 0.02, floor: float = 0.02) -> None:
        self.rates = [1.0] * n_ops                             # optimistic start: try all
        self.alpha, self.floor = alpha, floor

    def choose(self, rng: random.Random) -> int:
        return rng.choices(range(len(self.rates)), [r + self.floor for r in self.rates])[0]

    def reward(self, k: int, success: bool) -> None:
        self.rates[k] += self.alpha * (success - self.rates[k])


# ------------------------------------------------------------------------- local search
@dataclass
class RunStats:
    evaluations: int = 0
    accepted: int = 0
    improvements: int = 0                                      # archive improvements
    seconds: float = 0.0
    tries: dict[str, int] = field(default_factory=dict)       # per operator
    gains: dict[str, int] = field(default_factory=dict)       # per operator: HV(p) increased

    def record(self, op: Operator, improved: bool) -> None:
        self.tries[op.__name__] = self.tries.get(op.__name__, 0) + 1
        self.gains[op.__name__] = self.gains.get(op.__name__, 0) + improved


def local_search(graph: Graph, start: list[int], archive: Archive, seconds: float,
                 rng: random.Random, temperature: float = 0.0, t_end_ratio: float = 1e-3,
                 log_every: float = 0.0) -> tuple[PermutationState, RunStats]:
    """Hill climbing (temperature = 0) or simulated annealing (temperature > 0),
    both with adaptive selection among OPERATORS."""
    state = PermutationState(graph, start)
    archive.offer(state.perm, state.profile)
    best_score, best_perm = state.score, list(state.perm)
    stats = RunStats()
    selector = OperatorSelector(len(OPERATORS))
    t0 = last_log = time.perf_counter()

    while (elapsed := time.perf_counter() - t0) < seconds:
        k = selector.choose(rng)
        op = OPERATORS[k]
        move = op(state, rng)
        if move is None:
            continue
        old_score, old = state.score, (state.out, state.profile)
        state.apply(move)
        state.evaluate()
        stats.evaluations += 1
        stats.improvements += archive.offer(state.perm, state.profile) > 0   # even if rejected below
        delta = state.score - old_score
        stats.record(op, delta > 0)
        selector.reward(k, delta > 0)

        T = temperature * t_end_ratio ** (elapsed / seconds) if temperature > 0 else 0.0
        if delta >= 0 or (T > 0 and rng.random() < math.exp(delta / T)):
            stats.accepted += 1
            if state.score > best_score:
                best_score, best_perm = state.score, list(state.perm)
        else:
            state.undo(move)
            state.score, (state.out, state.profile) = old_score, old

        if log_every and time.perf_counter() - last_log > log_every:
            last_log = time.perf_counter()
            print(f"    {elapsed:6.1f}s  evals={stats.evaluations}  current HV={state.score}  "
                  f"best HV={best_score}  T={T:.1f}")

    stats.seconds = time.perf_counter() - t0
    return PermutationState(graph, best_perm), stats


def calibrate_temperature(graph: Graph, perm: list[int], rng: random.Random,
                          samples: int = 60, accept_prob: float = 0.05) -> float:
    """T0 such that an average worsening move is accepted with probability accept_prob."""
    state = PermutationState(graph, perm)
    losses = []
    for _ in range(samples):
        move = random_swap(state, rng)
        before = state.score
        state.apply(move)
        state.evaluate()
        if state.score < before:
            losses.append(before - state.score)
        state.undo(move)
        state.evaluate()
    mean_loss = sum(losses) / len(losses) if losses else 1.0
    return -mean_loss / math.log(accept_prob)
