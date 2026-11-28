"""Long portfolio run for Kaggle (or any multi-core machine).

    python kaggle_run.py --hours 11 --run-minutes 30            # all CPU cores

Keeps one run per CPU core going until the time is up, cycling through the method/graph
pairs in JOBS (the hard graph gets the most runs: it profits most from long budgets).
Every finished run is saved in results/, and merge.py is re-run every --merge-minutes,
so results/final_*.json is always the best submission so far, even if the session is
stopped early.
"""
from __future__ import annotations

import argparse
import itertools
import os
import time
from concurrent.futures import FIRST_COMPLETED, Future, ProcessPoolExecutor, wait

from merge import merge
from run import PROBLEM_ID, finish, run
from torso import WIDTH_CAP, Graph

JOBS = [("hard", "sa"), ("hard", "ne"), ("hard", "hc"),
        ("medium", "sa"), ("medium", "ne"), ("easy", "ne")]
FIRST_SEED = 100                       # keeps file names apart from the local runs (seeds 0..)


def one_run(job: tuple[str, str, float, int]) -> str:
    name, method, seconds, seed = job
    graph = Graph.load(f"data/{name}.gr")
    archive = run(graph, method, seconds, seed=seed, verbose=False)
    _, hv = finish(graph, archive, name, f"{method}_k{seed}", "results")
    return f"{name:6s} {method:3s} seed {seed}: HV={hv} ({hv / (graph.n * WIDTH_CAP):.3%})"


def merge_all() -> None:
    for name in PROBLEM_ID:
        merge(name)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hours", type=float, default=11.0)
    ap.add_argument("--run-minutes", type=float, default=30.0)
    ap.add_argument("--merge-minutes", type=float, default=30.0)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    args = ap.parse_args()

    os.makedirs("results", exist_ok=True)
    seconds = 60 * args.run_minutes
    total = 3600 * args.hours
    deadline = time.time() + total - min(600, 0.1 * total)    # keep time for the final merge
    jobs, seeds = itertools.cycle(JOBS), itertools.count(FIRST_SEED)
    print(f"{args.workers} workers, {args.run_minutes:g} min per run, {args.hours:g} h in total")

    with ProcessPoolExecutor(args.workers) as pool:
        running: set[Future] = set()

        def fill() -> None:                                   # start runs that still fit
            while len(running) < args.workers and time.time() + seconds < deadline:
                name, method = next(jobs)
                running.add(pool.submit(one_run, (name, method, seconds, next(seeds))))

        fill()
        last_merge = time.time()
        while running:
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                running.remove(future)
                print(future.result(), flush=True)
            if time.time() - last_merge > 60 * args.merge_minutes:
                merge_all()
                last_merge = time.time()
            fill()
    merge_all()


if __name__ == "__main__":
    main()
