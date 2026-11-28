"""python -m unittest -v   (run inside this folder)"""
import glob
import itertools
import random
import unittest

from constraints import AllDifferent, CageSum
from cpsat_check import solve_with_cpsat
from csp import bits
from killer import Puzzle, build_csp, is_valid_solution


def brute_force_gac(doms, total):
    """Supported values per cell, by enumerating every assignment."""
    support = [0] * len(doms)
    for combo in itertools.product(*[list(bits(d)) for d in doms]):
        if len(set(combo)) == len(combo) and sum(combo) == total:
            for i, v in enumerate(combo):
                support[i] |= 1 << v
    return support


class CageSumTest(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(0)
        for _ in range(400):
            k = rng.randint(1, 4)
            doms = [sum(1 << v for v in rng.sample(range(1, 10), rng.randint(1, 9))) for _ in range(k)]
            total = rng.randint(1, 30)
            expected = brute_force_gac(doms, total)
            changes = CageSum(tuple(range(k)), total).propagate(list(doms))
            if not any(expected):
                self.assertIsNone(changes)
            else:
                got = [changes.get(i, doms[i]) for i in range(k)]
                self.assertEqual(got, expected)


class AllDifferentTest(unittest.TestCase):
    def test_detects_duplicate_singletons(self):
        self.assertIsNone(AllDifferent((0, 1)).propagate([1 << 3, 1 << 3]))

    def test_hidden_single_only_for_permutations(self):
        full = sum(1 << v for v in range(1, 10))
        dom = [full & ~(1 << 9)] * 8 + [full]                 # 9 only possible in the last cell
        self.assertEqual(AllDifferent(tuple(range(9)), True).propagate(dom)[8], 1 << 9)
        self.assertEqual(AllDifferent(tuple(range(9)), False).propagate(dom), {})


class PuzzleTest(unittest.TestCase):
    def test_instances_unique_valid_and_agree_with_cpsat(self):
        files = sorted(glob.glob("instances/*.json"))
        self.assertTrue(files)
        for path in files:
            puzzle = Puzzle.from_json(path)
            solutions, _ = build_csp(puzzle).solve(limit=2)
            self.assertEqual(len(solutions), 1, path)
            self.assertTrue(is_valid_solution(puzzle, solutions[0]))
            self.assertEqual(solve_with_cpsat(puzzle), solutions, path)


if __name__ == "__main__":
    unittest.main()
