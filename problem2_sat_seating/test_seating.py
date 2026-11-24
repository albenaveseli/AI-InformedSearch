"""python -m unittest -v   (run inside this folder)"""
import itertools
import unittest

from pysat.solvers import Solver

from cnf import CNF
from generate import make_unsat, planted
from seating import Instance, encode, violations
from solve import solve


def satisfiable_with(cnf: CNF, assumptions: list[int]) -> bool:
    with Solver(name="cadical153", bootstrap_with=cnf.clauses) as s:
        return s.solve(assumptions=assumptions)


class CardinalityTest(unittest.TestCase):
    """The sequential counter must accept exactly the assignments with the right count."""

    def check(self, build, ok):
        for n in range(1, 7):
            for k in range(0, n + 1):
                cnf = CNF()
                xs = [cnf.new_var() for _ in range(n)]
                build(cnf, xs, k)
                for values in itertools.product((0, 1), repeat=n):
                    lits = [x if v else -x for x, v in zip(xs, values)]
                    self.assertEqual(satisfiable_with(cnf, lits), ok(sum(values), k), (n, k, values))

    def test_at_most_k(self):
        self.check(CNF.at_most_k, lambda s, k: s <= k)

    def test_at_least_k(self):
        self.check(CNF.at_least_k, lambda s, k: s >= k)

    def test_exactly_one(self):
        self.check(lambda cnf, xs, _k: cnf.exactly_one(xs), lambda s, _k: s == 1)


class SeatingTest(unittest.TestCase):
    def test_gender_cap(self):
        inst = planted(0, 10, 5)
        self.assertEqual(inst.gender_cap, 6)            # |M - F| <= 3 with 10 chairs -> 4..6 men

    def test_planted_instances_are_sat_and_valid(self):
        for seed, conflicts, together in ((1, 100, 20), (2, 600, 50)):
            inst = planted(seed, conflicts, together)
            for sb in (True, False):
                seating, _, _ = solve(inst, symmetry_breaking=sb)
                self.assertIsNotNone(seating)
                self.assertEqual(violations(inst, seating), [])

    def test_contradiction_is_unsat(self):
        for precheck in (True, False):                  # the SAT solver alone proves it too
            seating, _, _ = solve(make_unsat(planted(4, 300, 30)), precheck=precheck)
            self.assertIsNone(seating)

    def test_too_many_men_is_unsat(self):
        base = planted(5, 50, 10)
        men = {g: "M" for g in base.guests[:61]} | {g: "F" for g in base.guests[61:]}
        inst = Instance(base.guests, men, [], [])
        self.assertIsNone(solve(inst)[0])               # at most 6 * 10 = 60 men fit

    def test_together_groups_from_json(self):
        import json, os, tempfile
        base = planted(1, 0, 0)
        d = {"guests": [{"id": g, "gender": base.gender[g]} for g in base.guests],
             "conflicts": [["M1", "M3"]], "together": [["M1", "M2", "M3"]]}
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "i.json")
            with open(path, "w") as fh:
                json.dump(d, fh)
            inst = Instance.from_json(path)
        self.assertEqual(inst.together, [("M1", "M2"), ("M2", "M3")])
        self.assertIsNone(solve(inst, precheck=False)[0])   # M1~M2~M3 together but M1, M3 apart

    def test_variable_count(self):
        enc = encode(planted(1, 10, 5))
        self.assertEqual(len(enc.var), 1000)


if __name__ == "__main__":
    unittest.main()
