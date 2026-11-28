"""Neuro-evolution: a graph neural network that orders the vertices, evolved without gradients.

Idea
* A small graph neural network (GNN) reads features of every vertex and of its
  neighbourhood (message passing along the edges) and outputs a priority score.
  Sorting the vertices by score gives the permutation p.
* The network is not trained with gradients (the objective is not differentiable):
  its weights theta are EVOLVED with a natural Evolution Strategy (OpenAI-ES,
  Salimans et al. 2017). The fitness of theta is HV(p), the same objective the local
  search uses, and every permutation the network produces goes to the Pareto archive.
* The network has a skip connection from the min-degree rank, and theta = 0 makes the
  learned part vanish: the evolution STARTS from the min-degree (GRASP) ordering and
  only keeps what improves on it. The best permutation is then handed to simulated
  annealing (run.py, method "ne").

Network (h hidden units, A_hat = row-normalised adjacency, i.e. mean over neighbours):
    H1    = tanh(X  W1 + A_hat X  U1 + b1)
    H2    = tanh(H1 W2 + A_hat H1 U2 + b2)
    score = rank_min_degree + H2 w
"""
from __future__ import annotations

import time
from typing import Callable

import numpy as np
from scipy import sparse

from pareto import Archive, profile_hypervolume
from search import min_degree_order
from torso import Graph, out_degrees, position_adjacency, width_profile

FEATURE_NAMES = ("log degree", "core number", "mean neighbour log degree",
                 "clustering coefficient", "min-degree rank", "min-degree elimination degree")


# ------------------------------------------------------------------------- vertex features
def core_numbers(graph: Graph) -> list[int]:
    """k-core number of every vertex (repeatedly peel a vertex of minimum degree)."""
    deg = [len(a) for a in graph.adj]
    buckets: dict[int, set[int]] = {}
    for v, d in enumerate(deg):
        buckets.setdefault(d, set()).add(v)
    core, removed, k = [0] * graph.n, [False] * graph.n, 0
    for _ in range(graph.n):
        d = min(b for b, vs in buckets.items() if vs)
        v = buckets[d].pop()
        k = max(k, d)
        core[v], removed[v] = k, True
        for u in graph.adj[v]:
            if not removed[u]:
                buckets[deg[u]].discard(u)
                deg[u] -= 1
                buckets.setdefault(deg[u], set()).add(u)
    return core


def clustering(graph: Graph) -> list[float]:
    """Local clustering coefficient: fraction of neighbour pairs that are adjacent."""
    bits = [sum(1 << u for u in a) for a in graph.adj]
    result = []
    for v, a in enumerate(graph.adj):
        d = len(a)
        links = sum((bits[v] & bits[u]).bit_count() for u in a) // 2
        result.append(2 * links / (d * (d - 1)) if d > 1 else 0.0)
    return result


def vertex_features(graph: Graph) -> tuple[np.ndarray, np.ndarray]:
    """Standardised feature matrix X (n x F) and the min-degree rank in [0, 1]."""
    deg = np.array([len(a) for a in graph.adj], dtype=float)
    log_deg = np.log1p(deg)
    mean_nb = np.array([log_deg[list(a)].mean() if a else 0.0 for a in graph.adj])
    order = min_degree_order(graph)
    rank = np.empty(graph.n)
    rank[order] = np.arange(graph.n) / graph.n
    elim_deg = np.empty(graph.n)
    elim_deg[order] = out_degrees(position_adjacency(graph, order))
    X = np.column_stack([log_deg, core_numbers(graph), mean_nb, clustering(graph),
                         rank, np.log1p(elim_deg)])
    X = (X - X.mean(axis=0)) / np.maximum(X.std(axis=0), 1e-9)
    return X, rank


# ------------------------------------------------------------------------- the network
class GNNPolicy:
    """Two message-passing layers; all weights live in one flat vector theta."""

    def __init__(self, graph: Graph, hidden: int = 8) -> None:
        self.X, self.rank = vertex_features(graph)
        rows = [v for v, a in enumerate(graph.adj) for _ in a]
        cols = [u for a in graph.adj for u in a]
        A = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(graph.n, graph.n))
        deg = np.maximum(np.asarray(A.sum(axis=1)).ravel(), 1)
        self.A_hat = sparse.diags(1 / deg) @ A
        f, h = self.X.shape[1], hidden
        self.shapes = [(f, h), (f, h), (h,), (h, h), (h, h), (h,), (h,)]   # W1 U1 b1 W2 U2 b2 w
        self.dim = sum(int(np.prod(s)) for s in self.shapes)

    def unpack(self, theta: np.ndarray) -> list[np.ndarray]:
        parts, k = [], 0
        for s in self.shapes:
            size = int(np.prod(s))
            parts.append(theta[k:k + size].reshape(s))
            k += size
        return parts

    def scores(self, theta: np.ndarray) -> np.ndarray:
        W1, U1, b1, W2, U2, b2, w = self.unpack(theta)
        X, A = self.X, self.A_hat
        H1 = np.tanh(X @ W1 + A @ (X @ U1) + b1)
        H2 = np.tanh(H1 @ W2 + A @ (H1 @ U2) + b2)
        return self.rank + H2 @ w

    def permutation(self, theta: np.ndarray) -> list[int]:
        return np.argsort(self.scores(theta), kind="stable").tolist()


# ------------------------------------------------------------------------- fitness
class FullEvaluator:
    """Evaluates a permutation from scratch. For dense graphs the position adjacency is
    built with numpy (permute a boolean matrix, pack each row into an int), which is
    ~5x faster than the pure-Python construction; for sparse graphs Python is faster."""

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.dense = None
        if 2 * graph.m / graph.n > 50:                       # average degree
            self.dense = np.zeros((graph.n, graph.n), dtype=bool)
            for v, a in enumerate(graph.adj):
                self.dense[v, list(a)] = True

    def profile(self, perm: list[int]) -> list[int]:
        if self.dense is None:
            A = position_adjacency(self.graph, perm)
        else:
            p = np.asarray(perm)
            rows = np.packbits(self.dense[np.ix_(p, p)], axis=1, bitorder="little")
            A = [int.from_bytes(r.tobytes(), "little") for r in rows]
        return width_profile(out_degrees(A))


# ------------------------------------------------------------------------- evolution
def evolution_strategy(fitness: Callable[[np.ndarray], float], dim: int, seconds: float,
                       rng: np.random.Generator, pairs: int = 8, sigma: float = 0.02,
                       lr: float = 0.008) -> tuple[np.ndarray, float, int]:
    """OpenAI-ES with antithetic sampling and centred-rank fitness shaping.

    Each generation samples `pairs` directions eps, evaluates theta +- sigma*eps and moves
    theta along the rank-weighted average direction. Returns the best theta ever seen,
    its fitness and the number of generations."""
    theta = np.zeros(dim)
    best_theta, best_fit = theta.copy(), fitness(theta)
    t0, generations = time.perf_counter(), 0
    while time.perf_counter() - t0 < seconds:
        eps = rng.standard_normal((pairs, dim))
        candidates = np.concatenate([theta + sigma * eps, theta - sigma * eps])
        fits = np.array([fitness(c) for c in candidates])
        ranks = fits.argsort().argsort() / (len(fits) - 1) - 0.5         # in [-0.5, 0.5]
        theta = theta + lr / (pairs * sigma) * (ranks[:pairs] - ranks[pairs:]) @ eps
        k = int(fits.argmax())
        if fits[k] > best_fit:
            best_theta, best_fit = candidates[k].copy(), float(fits[k])
        generations += 1
    return best_theta, best_fit, generations


def neuroevolution(graph: Graph, archive: Archive, seconds: float, seed: int,
                   verbose: bool = False) -> list[int]:
    """Evolve a GNN ordering policy; every produced permutation is offered to the archive.
    Returns the best permutation found (never worse than the min-degree ordering)."""
    policy, evaluator = GNNPolicy(graph), FullEvaluator(graph)

    def fitness(theta: np.ndarray) -> float:
        perm = policy.permutation(theta)
        profile = evaluator.profile(perm)
        archive.offer(perm, profile)
        return profile_hypervolume(profile)

    start = fitness(np.zeros(policy.dim))
    theta, best, generations = evolution_strategy(fitness, policy.dim, seconds,
                                                  np.random.default_rng(seed))
    if verbose:
        print(f"  neuro-evolution: {policy.dim} weights, {generations} generations, "
              f"HV(p) {start} -> {best:.0f}")
    return policy.permutation(theta)
