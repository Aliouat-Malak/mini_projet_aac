"""Step 6: full benchmark -> results.csv."""
import csv
import time

from config import BENCH_NS, CSV_FIELDS
from generator import generate
from runner import run_with_timeout
from verify import verify_solution


def run_benchmark(algos, levels, seeds, time_limit, mem_limit_mb, out_csv,
                  max_n=None, hard_type="strong"):
    """Run every (level, n, seed, algorithm) and write one CSV row per run.
    After the first TIMEOUT/MEMOUT of an algorithm on a level, the larger n
    are recorded with the same status without running them."""
    stats = {"gen": 0.0, "algo": 0.0, "out": 0.0}
    skip = {}                                    # (algo, level) -> (n, status)

    with open(out_csv, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        wr.writeheader()
        for level in levels:
            for n in BENCH_NS[level]:
                if max_n is not None and n > max_n:
                    continue
                for seed in range(1, seeds + 1):
                    t0 = time.perf_counter()
                    w, v, W = generate(n, level, seed, hard_type)
                    stats["gen"] += time.perf_counter() - t0

                    for algo in algos:
                        row = {"algorithm": algo, "level": level, "n": n,
                               "seed": seed, "W": W, "best_value": "",
                               "solution_size": "", "time_s": "",
                               "peak_mem_mb": "", "status": "", "verified": ""}
                        key = (algo, level)
                        if key in skip and n >= skip[key][0]:
                            row["status"] = skip[key][1]       # not run
                        else:
                            t0 = time.perf_counter()
                            res = run_with_timeout(algo, w, v, W,
                                                   time_limit, mem_limit_mb)
                            stats["algo"] += time.perf_counter() - t0
                            row["status"] = res["status"]
                            if res["status"] == "OK":
                                t0 = time.perf_counter()
                                row["best_value"] = res["value"]
                                row["solution_size"] = len(res["items"])
                                row["time_s"] = round(res["time"], 6)
                                row["peak_mem_mb"] = round(res["peak_mem_mb"], 1)
                                row["verified"] = verify_solution(
                                    w, v, W, res["value"], res["items"])
                                stats["out"] += time.perf_counter() - t0
                            else:
                                skip[key] = (n, res["status"])

                        t0 = time.perf_counter()
                        wr.writerow(row)
                        f.flush()
                        stats["out"] += time.perf_counter() - t0
                        print(f"{level:6s} n={n:<4d} seed={seed} {algo:12s} "
                              f"{row['status']:8s} time={row['time_s']}")
    return stats