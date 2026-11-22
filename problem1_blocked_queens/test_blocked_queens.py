"""python -m unittest -v   (run inside this folder)"""
import math
import unittest

from blocked_queens import (Instance, is_valid_solution, parse_asp, planted_instance,
                            random_instance, start_state, successors, to_asp)
from experiments import exact_cost_to_go
from heuristics import HEURISTICS
from solve import solve

EXAMPLE = "num(1). num(2). num(3). num(4). block(1,1). block(2,2). block(4,3)."


class BlockedQueensTest(unittest.TestCase):
    def test_example_from_benchmark_page(self):
        inst = parse_asp(EXAMPLE)
        expected = (2, 0, 3, 1)               # queen(1,3) queen(2,1) queen(3,4) queen(4,2)
        for spec in HEURISTICS.values():
            res = solve(inst, spec)
            self.assertEqual(res.path[-1].columns(4), expected, spec.name)
            self.assertEqual(res.cost, 4)

    def test_asp_range_syntax(self):
        self.assertEqual(parse_asp("num(1..4). block(1,1). block(2,2). block(4,3)."), parse_asp(EXAMPLE))

    def test_asp_round_trip(self):
        inst = random_instance(7, 0.2, 3)
        self.assertEqual(parse_asp(to_asp(inst)), inst)

    def test_planted_instances_are_solved_correctly(self):
        cases = [(n, key) for n in (5, 8, 12) for key in HEURISTICS]
        cases += [(n, key) for n in (20, 40) for key in ("h1", "hA")]   # H2/H3 blow up here
        for n, key in cases:
            inst = planted_instance(n, 0.3, n)
            spec = HEURISTICS[key]
            with self.subTest(n=n, heuristic=key):
                res = solve(inst, spec, max_expansions=200_000)
                self.assertTrue(res.solved, (n, spec.name))
                self.assertTrue(is_valid_solution(inst, res.path[-1].columns(n)))

    def test_unsolvable_instances_are_reported(self):
        blocked_row = Instance(5, frozenset((2, c) for c in range(5)))
        for inst in (Instance(3, frozenset()), blocked_row):
            for spec in HEURISTICS.values():
                res = solve(inst, spec)
                self.assertFalse(res.solved)
                self.assertFalse(res.hit_limit)

    def test_admissible_heuristics_never_overestimate(self):
        for seed in range(6):
            inst = random_instance(7, 0.15, seed)
            h_star = exact_cost_to_go(inst)
            stack, seen = [start_state(inst)], set()
            while stack:                                   # every reachable state
                s = stack.pop()
                if s in seen:
                    continue
                seen.add(s)
                for key in ("h1", "hA"):
                    self.assertLessEqual(HEURISTICS[key].make(7)(s), h_star(s))
                stack.extend(c for c, _ in successors(s))

    def test_dead_end_means_infinite(self):
        inst = Instance(4, frozenset({(1, 0), (1, 1), (1, 2), (1, 3)}))
        self.assertTrue(math.isinf(HEURISTICS["hA"].make(4)(start_state(inst))))


if __name__ == "__main__":
    unittest.main()
