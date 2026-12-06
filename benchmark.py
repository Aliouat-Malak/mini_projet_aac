"""Step 6: full benchmark -> results.csv."""
import csv
import time
import os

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

    # Load previous results to avoid executing them again
    existing_rows = set()
    skip = {}

    if os.path.exists(out_csv) and os.path.getsize(out_csv) > 0:
        with open(out_csv, "r", newline="") as old_file:
            reader = csv.DictReader(old_file)

            for old_row in reader:
                algo = old_row["algorithm"]
                level = old_row["level"] + "/" + (old_row.get("hard_type") or "")
                n_old = int(old_row["n"])
                seed_old = int(old_row["seed"])

                existing_rows.add((algo, level, n_old, seed_old))

                if old_row["status"] in ("TIMEOUT", "MEMOUT"):
                    key = (algo, level)

                    if key not in skip or n_old < skip[key][0]:
                        skip[key] = (n_old, old_row["status"])                                   # (algo, level) -> (n, status)

    file_exists = os.path.exists(out_csv) and os.path.getsize(out_csv) > 0

    with open(out_csv, "a", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        if not file_exists:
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
                        
                        row["hard_type"] = hard_type if level == "hard" else ""
                        row_key = (algo, level + "/" + row["hard_type"], n, seed)

                        if row_key in existing_rows:
                          continue
                        key = (algo, level + "/" + row["hard_type"])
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
                                row["solution_size"] = "" if res["items"] is None else len(res["items"])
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
                        existing_rows.add(row_key)
                        stats["out"] += time.perf_counter() - t0
                        print(f"{level:6s} n={n:<4d} seed={seed} {algo:12s} "
                              f"{row['status']:8s} time={row['time_s']}")
    return stats