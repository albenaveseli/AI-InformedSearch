"""Wedding seating as SAT: instance, CNF encoding, decoding and an independent checker.

Variables:  x[g][t]  <=>  guest g sits at table t        (G*T = 100*10 = 1000 variables)

Constraints (README.md has the formula in mathematical notation):
  C1  every guest sits at exactly one table      ALO + pairwise AMO over t
  C2  every table has at most S chairs used      sequential counter, sum_g x[g][t] <= S
      (G = T*S, so C1 + C2 force every table to be exactly full)
  C3  conflict pair (a, b): not together         for all t: -x[a][t] v -x[b][t]
  C4  together pair (a, b): same table           for all t: x[a][t] <-> x[b][t]
  C5  gender balance |M_t - F_t| <= D            full table: M_t + F_t = S, so
          |2 M_t - S| <= D  <=>  S - U <= M_t <= U  with  U = floor((S + D) / 2)
      encoded as two at-most constraints:  M_t <= U  and  F_t <= U
      (S=10, D=3: U = 6, every table has 4, 5 or 6 men)
  SB  symmetry breaking (optional): tables are interchangeable, so guest number g
      (0-based) may only use tables 0..g. Any solution can be relabelled to meet this.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Iterable

from cnf import CNF

MALE, FEMALE = "M", "F"


@dataclass(frozen=True)
class Instance:
    guests: list[str]                         # guest ids, e.g. "M1" .. "M100"
    gender: dict[str, str]                    # id -> "M" | "F"
    conflicts: list[tuple[str, str]]          # may NOT share a table
    together: list[tuple[str, str]]           # MUST share a table
    tables: int = 10
    seats: int = 10
    max_gender_diff: int = 3

    def __post_init__(self) -> None:
        if len(set(self.guests)) != len(self.guests):
            raise ValueError("duplicate guest ids")
        if len(self.guests) != self.tables * self.seats:
            raise ValueError(f"need exactly tables*seats = {self.tables * self.seats} guests, "
                             f"got {len(self.guests)}")
        known = set(self.guests)
        for a, b in [*self.conflicts, *self.together]:
            if a not in known or b not in known or a == b:
                raise ValueError(f"bad pair ({a}, {b})")
        if set(self.gender) != known or not set(self.gender.values()) <= {MALE, FEMALE}:
            raise ValueError("every guest needs gender 'M' or 'F'")

    @property
    def gender_cap(self) -> int:
        """U: the maximum number of guests of one gender at a (full) table."""
        return (self.seats + self.max_gender_diff) // 2

    # ------------------------------------------------------------------ JSON I/O
    @classmethod
    def from_json(cls, path: str) -> "Instance":
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        return cls(
            guests=[g["id"] for g in d["guests"]],
            gender={g["id"]: g["gender"] for g in d["guests"]},
            conflicts=[_pair(p) for p in d["conflicts"]],
            together=[pair for group in d["together"] for pair in _chain(group)],
            tables=d.get("tables", 10), seats=d.get("seats", 10),
            max_gender_diff=d.get("max_gender_diff", 3),
        )

    def to_json(self, path: str) -> None:
        d = {
            "tables": self.tables, "seats": self.seats, "max_gender_diff": self.max_gender_diff,
            "guests": [{"id": g, "gender": self.gender[g]} for g in self.guests],
            "conflicts": [list(p) for p in self.conflicts],
            "together": [list(p) for p in self.together],
        }
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(d, fh, indent=1)


def _pair(p: list[str]) -> tuple[str, str]:
    if len(p) != 2:
        raise ValueError(f"a conflict must be a pair, got {p}")
    return p[0], p[1]


def _chain(group: list[str]) -> list[tuple[str, str]]:
    """A 'together' group [a, b, c, ...] of any size >= 2 becomes the pairs (a,b), (b,c), ...
    (sitting together is transitive, so a chain is enough)."""
    if len(group) < 2:
        raise ValueError(f"a together group needs at least 2 guests, got {group}")
    return list(zip(group, group[1:]))


@dataclass
class Encoding:
    cnf: CNF
    var: dict[tuple[str, int], int]            # (guest, table) -> variable x[g][t]
    clause_counts: dict[str, int] = field(default_factory=dict)


def encode(inst: Instance, symmetry_breaking: bool = True) -> Encoding:
    cnf = CNF()
    T = range(inst.tables)
    var = {(g, t): cnf.new_var() for g in inst.guests for t in T}
    counts: dict[str, int] = {}

    def section(name: str, build) -> None:
        before = len(cnf.clauses)
        build()
        counts[name] = len(cnf.clauses) - before

    def c1():
        for g in inst.guests:
            cnf.exactly_one([var[g, t] for t in T])

    def c2():
        for t in T:
            cnf.at_most_k([var[g, t] for g in inst.guests], inst.seats)

    def c3():
        for a, b in inst.conflicts:
            for t in T:
                cnf.add([-var[a, t], -var[b, t]])

    def c4():
        for a, b in inst.together:
            for t in T:
                cnf.add([-var[a, t], var[b, t]])
                cnf.add([var[a, t], -var[b, t]])

    def c5():
        for t in T:
            for sex in (MALE, FEMALE):
                cnf.at_most_k([var[g, t] for g in inst.guests if inst.gender[g] == sex],
                              inst.gender_cap)

    def sb():
        for i, g in enumerate(inst.guests):
            for t in T:
                if t > i:
                    cnf.add([-var[g, t]])

    section("C1 exactly one table per guest", c1)
    section("C2 table capacity", c2)
    section("C3 conflict pairs", c3)
    section("C4 together pairs", c4)
    section("C5 gender balance", c5)
    if symmetry_breaking:
        section("SB symmetry breaking", sb)
    return Encoding(cnf, var, counts)


def decode(inst: Instance, enc: Encoding, model: Iterable[int]) -> dict[str, int]:
    true = {lit for lit in model if lit > 0}
    return {g: t for (g, t), v in enc.var.items() if v in true}


def violations(inst: Instance, seating: dict[str, int]) -> list[str]:
    """Check a seating against the ORIGINAL problem statement (not the CNF)."""
    errors = []
    if set(seating) != set(inst.guests):
        errors.append("not every guest is seated exactly once")
    tables: dict[int, list[str]] = {t: [] for t in range(inst.tables)}
    for g, t in seating.items():
        tables.setdefault(t, []).append(g)
    for t, people in tables.items():
        if len(people) > inst.seats:
            errors.append(f"table {t + 1} has {len(people)} > {inst.seats} guests")
        men = sum(inst.gender[g] == MALE for g in people)
        women = len(people) - men
        if abs(men - women) > inst.max_gender_diff:
            errors.append(f"table {t + 1}: {men} men vs {women} women")
    for a, b in inst.conflicts:
        if seating.get(a) == seating.get(b):
            errors.append(f"conflict pair ({a}, {b}) shares table {seating[a] + 1}")
    for a, b in inst.together:
        if seating.get(a) != seating.get(b):
            errors.append(f"together pair ({a}, {b}) is split")
    return errors


def quick_infeasibility_reasons(inst: Instance) -> list[str]:
    """Cheap counting arguments that prove UNSAT before calling the solver.

    Not needed for correctness (the CNF is UNSAT in these cases too), but counting
    arguments are pigeonhole-like and therefore hard for resolution-based solvers.
    """
    reasons = []
    men = sum(v == MALE for v in inst.gender.values())
    women = len(inst.guests) - men
    cap = inst.gender_cap * inst.tables
    if men > cap or women > cap:
        reasons.append(f"{men} men / {women} women, but at most {inst.gender_cap} of each per table")

    # Union-find over 'together' pairs: a group must fit at one table and contain no conflict.
    parent = {g: g for g in inst.guests}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b in inst.together:
        parent[find(a)] = find(b)
    sizes: dict[str, int] = {}
    for g in inst.guests:
        sizes[find(g)] = sizes.get(find(g), 0) + 1
    for root, size in sizes.items():
        if size > inst.seats:
            reasons.append(f"a 'together' group of {size} guests exceeds {inst.seats} chairs")
    for a, b in inst.conflicts:
        if find(a) == find(b):
            reasons.append(f"({a}, {b}) must be both together (transitively) and apart")
    return reasons
