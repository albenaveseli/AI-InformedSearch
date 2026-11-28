"""Run a metaheuristic on a torso instance and write a submission file.

    python run.py data/easy.gr --method sa --seconds 120
    python run.py data/hard.gr --method hc --seconds 60 --seed 3
Methods: greedy (GRASP min-degree multi-start), hc (hill climbing), sa (simulated annealing),
         ne (neuro-evolution of a GNN ordering policy, then simulated annealing from its best).
Output : results/<instance>_<method>.json in the challenge submission format.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import time

from pareto import Archive, Entry, hypervolume, select_best_subset
from neuro import neuroevolution
from search import PermutationState, calibrate_temperature, local_search, min_degree_order
from torso import WIDTH_CAP, Graph, evaluate

PROBLEM_ID = {"easy": "small-graph", "medium": "medium-graph", "hard": "large-graph"}
CHALLENGE_ID = "spoc-3-torso-decompositions"
MAX_SUBMITTED = 20
NE_SHARE = 0.5                   # method "ne": fraction of the budget for neuro-evolution


def grasp(graph: Graph, archive: Archive, seconds: float, rng: random.Random) -> list[int]:
    """Deterministic min-degree + randomised restarts; returns the best permutation."""
    t0 = time.perf_counter()
    best_perm, best_score = None, -1
    first = True
    while first or time.perf_counter() - t0 < seconds:
        perm = min_degree_order(graph, None if first else rng)
        first = False
        state = PermutationState(graph, perm)
        archive.offer(state.perm, state.profile)
        if state.score > best_score:
            best_perm, best_score = perm, state.score
    return best_perm


def run(graph: Graph, method: str, seconds: float, seed: int, verbose: bool = True) -> Archive:
    rng = random.Random(seed)
    archive = Archive(graph.n)
    if method == "ne":                                # half of the budget for neuro-evolution
        construct_time = NE_SHARE * seconds
        start = neuroevolution(graph, archive, construct_time, seed, verbose)
    else:
        construct_time = seconds if method == "greedy" else min(0.1 * seconds, 30.0)
        start = grasp(graph, archive, construct_time, rng)
    if method == "greedy":
        return archive
    remaining = seconds - construct_time
    temperature = calibrate_temperature(graph, start, rng) if method in ("sa", "ne") else 0.0
    if verbose:
        print(f"  start HV = {PermutationState(graph, start).score}, T0 = {temperature:.1f}")
    _, stats = local_search(graph, start, archive, remaining, rng, temperature,
                            log_every=max(remaining / 10, 1.0) if verbose else 0.0)
    if verbose:
        print(f"  {stats.evaluations} evaluations ({stats.evaluations / stats.seconds:.0f}/s), "
              f"{stats.accepted} accepted moves, {stats.improvements} archive improvements")
        for op, tries in stats.tries.items():
            print(f"    {op:18s} {tries:7d} tries, {stats.gains[op]:5d} improved HV(p)")
    return archive


def submission(entries: list[Entry], problem: str, name: str = "", description: str = "") -> list[dict]:
    """Same structure as the official submission_helper.create_submission."""
    return [{"decisionVector": [e.decision_vector() for e in entries],
             "problem": problem, "challenge": CHALLENGE_ID,
             "name": name, "description": description}]


def finish(graph: Graph, archive: Archive, name: str, method: str, out_dir: str) -> tuple[list[Entry], int]:
    """Pick the best <= 20 points, re-check them with the official evaluation, save JSON."""
    chosen = sorted(select_best_subset(archive.front(), MAX_SUBMITTED, graph.n), key=lambda e: e.t)
    for e in chosen:
        assert evaluate(graph, e.decision_vector()) == (graph.n - e.t, e.width)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, f"{name}_{method}.json"), "w", encoding="utf-8") as fh:
        json.dump(submission(chosen, PROBLEM_ID.get(name, name)), fh)
    return chosen, hypervolume([(e.t, e.width) for e in chosen], graph.n)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("graph")
    ap.add_argument("--method", choices=["greedy", "hc", "sa", "ne"], default="sa")
    ap.add_argument("--seconds", type=float, default=60.0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default="results")
    args = ap.parse_args()

    graph = Graph.load(args.graph)
    name = os.path.splitext(os.path.basename(args.graph))[0]
    print(f"{name}: n={graph.n}, m={graph.m}, method={args.method}, budget={args.seconds}s")
    archive = run(graph, args.method, args.seconds, args.seed)

    front = archive.front()
    chosen, hv_sub = finish(graph, archive, name, args.method, args.out)
    hv_all = hypervolume([(e.t, e.width) for e in front], graph.n)
    box = graph.n * WIDTH_CAP
    print(f"Pareto front: {len(front)} points, HV={hv_all} ({hv_all / box:.4%} of the box)")
    print(f"Submitted {len(chosen)} points, HV={hv_sub} ({hv_sub / box:.4%}), "
          f"saved to {args.out}/{name}_{args.method}.json")
    print("  torso size  width")
    for e in chosen:
        print(f"  {graph.n - e.t:10d}  {e.width:5d}")


if __name__ == "__main__":
    main()
