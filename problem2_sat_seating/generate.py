"""Generate seating instances.

A *planted* instance is built around a hidden valid seating, so it is guaranteed
satisfiable: conflict pairs are drawn only between different tables of the hidden
seating and together pairs only inside a table. An *unsat* instance adds a
contradiction (A~B, B~C together but A,C in conflict).

    python generate.py                       -> instances/planted_*.json, instances/unsat.json
"""
from __future__ import annotations

import os
import random

from seating import FEMALE, MALE, Instance


def planted(seed: int, conflicts: int, together: int, tables: int = 10, seats: int = 10,
            max_diff: int = 3) -> Instance:
    rng = random.Random(seed)
    guests = [f"M{i}" for i in range(1, tables * seats + 1)]
    order = guests[:]
    rng.shuffle(order)
    hidden = {g: i // seats for i, g in enumerate(order)}

    cap = (seats + max_diff) // 2
    gender: dict[str, str] = {}
    for t in range(tables):
        people = [g for g in order if hidden[g] == t]
        men = rng.randint(seats - cap, cap)
        for i, g in enumerate(people):
            gender[g] = MALE if i < men else FEMALE

    pairs_apart, pairs_together = set(), set()
    while len(pairs_apart) < conflicts:
        a, b = rng.sample(guests, 2)
        if hidden[a] != hidden[b]:
            pairs_apart.add(tuple(sorted((a, b), key=lambda g: int(g[1:]))))
    while len(pairs_together) < together:
        a, b = rng.sample(guests, 2)
        if hidden[a] == hidden[b]:
            pairs_together.add(tuple(sorted((a, b), key=lambda g: int(g[1:]))))
    return Instance(guests, gender, sorted(pairs_apart), sorted(pairs_together),
                    tables, seats, max_diff)


def make_unsat(base: Instance) -> Instance:
    a, b, c = base.guests[:3]
    together = [p for p in base.together if not {a, b, c} & set(p)] + [(a, b), (b, c)]
    conflicts = [p for p in base.conflicts if not {a, b, c} & set(p)] + [(a, c)]
    return Instance(base.guests, base.gender, conflicts, together,
                    base.tables, base.seats, base.max_gender_diff)


def main() -> None:
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instances")
    os.makedirs(out, exist_ok=True)
    specs = {"planted_easy": (1, 100, 20), "planted_medium": (2, 400, 40), "planted_hard": (3, 800, 60)}
    for name, (seed, n_conf, n_tog) in specs.items():
        planted(seed, n_conf, n_tog).to_json(os.path.join(out, f"{name}.json"))
    make_unsat(planted(4, 300, 30)).to_json(os.path.join(out, "unsat.json"))
    print("written to", out)


if __name__ == "__main__":
    main()
