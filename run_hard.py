"""Fast driver for the HARD level benchmark.

Runs main.py --benchmark for every (algorithm, hard_type) as separate
processes so the slow ones overlap:
  lane A (CPU only, tiny memory) : brute_force, backtracking, greedy -> parallel
  lane B (memory heavy)          : divide_conquer, dynamic_programming, dp_numpy
                                   -> one at a time (the machine has little free RAM)
Then merges the per-algorithm CSVs into results_hard_<type>.csv.
Usage: python run_hard.py [time_limit_s] [mem_limit_mb]
"""
import csv
import os
import subprocess
import sys
import time

TL = sys.argv[1] if len(sys.argv) > 1 else "120"
MEM = sys.argv[2] if len(sys.argv) > 2 else "1024"
TYPES = ["strong", "subset"]
LANE_A = ["brute_force", "backtracking", "greedy"]
LANE_B = ["divide_conquer", "dynamic_programming", "dp_numpy"]
os.makedirs("logs", exist_ok=True)
os.makedirs("hard_parts", exist_ok=True)


def cmd(algo, ht):
    out = f"hard_parts/{ht}_{algo}.csv"
    if os.path.exists(out):
        os.remove(out)
    return [sys.executable, "main.py", "--benchmark", "--levels", "hard",
            "--algo", algo, "--hard-type", ht, "--seeds", "5",
            "--time-limit", TL, "--mem-limit-mb", MEM, "--out", out]


def launch(algo, ht):
    log = open(f"logs/hard_{ht}_{algo}.log", "w")
    return subprocess.Popen(cmd(algo, ht), stdout=log, stderr=subprocess.STDOUT)


t0 = time.perf_counter()
lane_a = [launch(a, t) for t in TYPES for a in LANE_A]
for t in TYPES:
    for a in LANE_B:
        launch(a, t).wait()
        print(f"[{time.perf_counter()-t0:7.1f}s] done {t:6s} {a}", flush=True)
for p in lane_a:
    p.wait()
print(f"[{time.perf_counter()-t0:7.1f}s] lane A done", flush=True)

order = LANE_A[:1] + LANE_A[1:2] + LANE_B[:1] + LANE_A[2:] + LANE_B[1:]
for t in TYPES:
    rows = []
    for a in order:
        with open(f"hard_parts/{t}_{a}.csv", newline="") as f:
            rows += list(csv.DictReader(f))
    rows.sort(key=lambda r: (int(r["n"]), int(r["seed"]), order.index(r["algorithm"])))
    with open(f"results_hard_{t}.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    print(f"results_hard_{t}.csv: {len(rows)} rows")
print(f"total wall time: {time.perf_counter()-t0:.1f}s")
