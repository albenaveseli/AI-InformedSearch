"""python -m unittest -v   (run inside this folder)"""
import itertools
import random
import unittest

import numpy as np

from neuro import FullEvaluator, GNNPolicy, core_numbers, evolution_strategy
from pareto import Archive, Entry, hypervolume, select_best_subset
from search import OPERATORS, PermutationState, min_degree_order
from torso import Graph, evaluate, evaluate_naive, out_degrees, position_adjacency, width_profile

README_EDGES = [(0, 1), (0, 2), (1, 6), (2, 8), (3, 8), (3, 9), (4, 5), (4, 6), (4, 7)]


def random_graph(rng: random.Random) -> Graph:
    n = rng.randint(2, 18)
    p = rng.random() * 0.5
    return Graph.from_edges(n, [(a, b) for a in range(n) for b in range(a + 1, n) if rng.random() < p])


class EvaluationTest(unittest.TestCase):
    def test_readme_example(self):
        g = Graph.from_edges(10, README_EDGES)
        self.assertEqual(evaluate(g, [0, 1, 2, 4, 5, 3, 6, 8, 9, 7, 6]), (4, 2))

    def test_fast_equals_literal_definition(self):
        rng = random.Random(1)
        for _ in range(300):
            g = random_graph(rng)
            perm = list(range(g.n))
            rng.shuffle(perm)
            x = perm + [rng.randrange(g.n)]
            self.assertEqual(evaluate(g, x), evaluate_naive(g, x))

    def test_incremental_moves_equal_rebuild(self):
        rng = random.Random(2)
        g = random_graph(random.Random(7))
        state = PermutationState(g, list(range(g.n)))
        for _ in range(400):
            move = (rng.choice(["swap", "insert"]), *rng.sample(range(g.n), 2))
            state.apply(move)
            self.assertEqual(state.A, position_adjacency(g, state.perm), move)
            if rng.random() < 0.3:                             # undo restores the state
                before = list(state.perm)
                state.undo(move)
                state.apply(move)
                self.assertEqual(state.perm, before)
        state.evaluate()
        self.assertEqual(state.out, out_degrees(position_adjacency(g, state.perm)))

    def test_operators_propose_valid_moves(self):
        g = random_graph(random.Random(5))
        state, rng = PermutationState(g, list(range(g.n))), random.Random(0)
        for op in OPERATORS:
            for _ in range(50):
                move = op(state, rng)
                if move is not None:
                    state.apply(move)
                    state.evaluate()
        self.assertEqual(sorted(state.perm), list(range(g.n)))

    def test_min_degree_is_permutation(self):
        g = random_graph(random.Random(3))
        self.assertEqual(sorted(min_degree_order(g, random.Random(0))), list(range(g.n)))

    def test_invalid_vector_rejected(self):
        g = Graph.from_edges(3, [(0, 1)])
        with self.assertRaises(ValueError):
            evaluate(g, [0, 0, 1, 0])


class NeuroTest(unittest.TestCase):
    def test_core_numbers_on_known_graph(self):
        # triangle 0-1-2 (2-core) with a pendant path 2-3-4 (1-core)
        g = Graph.from_edges(5, [(0, 1), (1, 2), (0, 2), (2, 3), (3, 4)])
        self.assertEqual(core_numbers(g), [2, 2, 2, 1, 1])

    def test_zero_weights_reproduce_min_degree(self):
        g = random_graph(random.Random(8))
        policy = GNNPolicy(g)
        self.assertEqual(policy.permutation(np.zeros(policy.dim)), min_degree_order(g))

    def test_full_evaluator_dense_equals_python(self):
        g = Graph.from_edges(60, [(a, b) for a in range(60) for b in range(a + 1, 60)
                                  if random.Random(a * 60 + b).random() < 0.9])   # avg degree > 50
        ev, rng = FullEvaluator(g), random.Random(9)
        self.assertIsNotNone(ev.dense)
        for _ in range(20):
            perm = list(range(g.n))
            rng.shuffle(perm)
            self.assertEqual(ev.profile(perm),
                             width_profile(out_degrees(position_adjacency(g, perm))))

    def test_evolution_strategy_optimises(self):
        target = np.linspace(-1, 1, 10)
        fit = lambda th: -float(np.sum((th - target) ** 2))
        _, best, _ = evolution_strategy(fit, 10, 0.5, np.random.default_rng(0), sigma=0.1, lr=0.05)
        self.assertGreater(best, 0.5 * fit(np.zeros(10)))


class ParetoTest(unittest.TestCase):
    def test_subset_selection_is_optimal(self):
        rng = random.Random(4)
        for _ in range(50):
            n = 100
            ts = sorted(rng.sample(range(n), 8))
            ws = sorted(rng.sample(range(1, 60), 8), reverse=True)
            front = [Entry(t, w, ()) for t, w in zip(ts, ws)]
            k = rng.randint(1, 5)
            best = max(hypervolume([(e.t, e.width) for e in c], n)
                       for r in range(1, k + 1) for c in itertools.combinations(front, r))
            got = select_best_subset(front, k, n)
            self.assertLessEqual(len(got), k)
            self.assertEqual(hypervolume([(e.t, e.width) for e in got], n), best)

    def test_archive_keeps_smallest_t_per_width(self):
        a = Archive(5)
        a.offer([0, 1, 2, 3, 4], [3, 3, 2, 1, 0])
        a.offer([4, 3, 2, 1, 0], [3, 2, 2, 1, 0])
        self.assertEqual([(e.t, e.width) for e in a.front()], [(0, 3), (1, 2), (3, 1), (4, 0)])


if __name__ == "__main__":
    unittest.main()
