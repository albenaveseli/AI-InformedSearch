"""Merge all runs of a graph into one final submission.

    python merge.py            -> results/final_<graph>.json for easy, medium, hard

Every decision vector of every results/<graph>_*.json is RE-EVALUATED with the
official definition (nothing is trusted), the non-dominated points are kept and the
<= 20 points with maximum hypervolume are selected with the exact DP.
"""
from __future__ import annotations

import glob
import json
import os

from pareto import Entry, hypervolume, select_best_subset
from run import MAX_SUBMITTED, PROBLEM_ID, submission
from torso import WIDTH_CAP, Graph, evaluate


def merge(name: str) -> None:
    graph = Graph.load(f"data/{name}.gr")
    best: dict[int, Entry] = {}                      # width -> entry with smallest t
    files = sorted(glob.glob(f"results/{name}_*.json"))
    for path in files:
        with open(path, encoding="utf-8") as fh:
            for x in json.load(fh)[0]["decisionVector"]:
                size, width = evaluate(graph, x)
                t = graph.n - size
                if width < WIDTH_CAP and (width not in best or t < best[width].t):
                    best[width] = Entry(t, width, tuple(x[:-1]))
    front, min_t = [], graph.n
    for w in sorted(best):
        if best[w].t < min_t:
            front.append(best[w])
            min_t = best[w].t
    chosen = sorted(select_best_subset(front, MAX_SUBMITTED, graph.n), key=lambda e: e.t)
    hv = hypervolume([(e.t, e.width) for e in chosen], graph.n)
    out = f"results/final_{name}.json"
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(submission(chosen, PROBLEM_ID[name], f"torso-{name}",
                             "GRASP + hill climbing + simulated annealing, merged Pareto archive"), fh)
    print(f"{name}: {len(files)} runs merged, HV={hv} ({hv / (graph.n * WIDTH_CAP):.3%}) -> {out}")
    print("   (size, width): " + ", ".join(f"({graph.n - e.t}, {e.width})" for e in chosen))


if __name__ == "__main__":
    os.makedirs("results", exist_ok=True)
    for name in PROBLEM_ID:
        merge(name)
