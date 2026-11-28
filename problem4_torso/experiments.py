"""Compare the four methods on the three graphs, same time budget, several seeds.

    python experiments.py [seconds_per_run] [seeds]      -> results.md, results/*.json

Runs are executed in parallel processes (one CPU core per run), so every run gets
the same wall-clock budget on its own core.
"""
from __future__ import annotations

import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

from run import finish, run
from torso import WIDTH_CAP, Graph

GRAPHS = ("easy", "medium", "hard")
METHODS = ("greedy", "hc", "sa", "ne")
SHOW_WIDTHS = (10, 50, 100, 200, 400)


def one_run(job: tuple[str, str, float, int]) -> dict:
    name, method, seconds, seed = job
    graph = Graph.load(f"data/{name}.gr")
    archive = run(graph, method, seconds, seed=seed, verbose=False)
    _, hv = finish(graph, archive, name, f"{method}_seed{seed}", "results")
    front = archive.front()
    return {
        "name": name, "method": method, "seed": seed, "hv": hv, "box": graph.n * WIDTH_CAP,
        "full": min((e.width for e in front if e.t == 0), default=None),
        "best": [max((graph.n - e.t for e in front if e.width <= w), default=0) for w in SHOW_WIDTHS],
    }


def main() -> None:
    seconds = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
    seeds = range(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    jobs = [(g, m, seconds, s) for g in GRAPHS for m in METHODS for s in seeds]
    with ProcessPoolExecutor(max_workers=min(len(jobs), 9)) as pool:
        results = list(pool.map(one_run, jobs))

    lines = [f"# Torso decompositions: {seconds:.0f}s per run, seeds {list(seeds)}\n",
             f"HV = hypervolume of the <= 20 submitted points, reference point (n, {WIDTH_CAP}); "
             f"box % = HV / (n * {WIDTH_CAP}). Columns 'w <= k': largest torso with width <= k "
             "(best seed).\n",
             "| graph | method | HV mean | HV std | HV best | box % (best) | full-graph width | "
             + " | ".join(f"w <= {w}" for w in SHOW_WIDTHS) + " |",
             "|---|---|---|---|---|---|---|" + "---|" * len(SHOW_WIDTHS)]
    for g in GRAPHS:
        for m in METHODS:
            rs = [r for r in results if r["name"] == g and r["method"] == m]
            hvs = [r["hv"] for r in rs]
            best = max(rs, key=lambda r: r["hv"])
            std = statistics.stdev(hvs) if len(hvs) > 1 else 0.0
            lines.append(f"| {g} | {m} | {statistics.mean(hvs):.0f} | {std:.0f} | {best['hv']} | "
                         f"{best['hv'] / best['box']:.3%} | {best['full']} | "
                         + " | ".join(map(str, best["best"])) + " |")
    text = "\n".join(lines) + "\n"
    print(text)
    with open("results.md", "w", encoding="utf-8") as fh:
        fh.write(text)


if __name__ == "__main__":
    main()
