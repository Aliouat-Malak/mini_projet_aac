"""Full benchmark with the assignment protocol, run in parallel -> results.csv

Protocol: 1800 s per run, memory guard (MEMOUT), 5 seeds per (level, n),
median of 5 repeats for runs < 1 s, every solution verified.
Hard is run for both instance types (strong: v = w + 1000, subset: v = w).

Parallelism (to finish in hours, not days) without breaking the machine:
  * at most CPU_SLOTS runs at the same time,
  * a global memory budget: a run starts only if its estimated memory fits,
  * per (algorithm, level): n in increasing order; seed 1 is run first, and if
    it is OK the 4 other seeds run in parallel. After the first TIMEOUT/MEMOUT,
    the remaining seeds and all larger n are recorded with that status without
    running (same rule as benchmark.py).
Brute force on Easy/Medium is not re-run: its code did not change, its rows are
copied from results_easy.csv / results_medium.csv.
The script resumes: rows already in results.csv are not run again.
Usage: python run_all.py [time_limit_s] [mem_limit_mb] [mem_budget_mb] [cpu_slots]
"""
import csv
import os
import sys
import threading
import time

from config import BENCH_NS, CSV_FIELDS
from dynamic_programming import memory_needed
from generator import generate
from runner import run_with_timeout
from verify import verify_solution

TL = float(sys.argv[1]) if len(sys.argv) > 1 else 1800.0
MEM = int(sys.argv[2]) if len(sys.argv) > 2 else 1536
BUDGET = int(sys.argv[3]) if len(sys.argv) > 3 else 2000
SLOTS = int(sys.argv[4]) if len(sys.argv) > 4 else 10
OUT = "results.csv"
SEEDS = [1, 2, 3, 4, 5]
NEW = ["backtracking", "divide_conquer", "greedy", "greedy_best_item",
       "dynamic_prog", "dynamic_prog_items"]
# (level, hard_type, algorithms); longest chains first
CHAINS = ([("hard", "strong", ["dynamic_prog", "dynamic_prog_items"]),
           ("hard", "subset", ["dynamic_prog", "dynamic_prog_items"]),
           ("hard", "strong", ["divide_conquer", "brute_force", "backtracking",
                               "greedy", "greedy_best_item"]),
           ("hard", "subset", ["divide_conquer", "brute_force", "backtracking",
                               "greedy", "greedy_best_item"]),
           ("medium", "", NEW), ("easy", "", NEW)])

lock = threading.Condition()
state = {"cpu": SLOTS, "mem": BUDGET}
write_lock = threading.Lock()
T0 = time.perf_counter()


def est_mb(algo, n, W):
    base = 45
    if algo == "dynamic_prog" or algo == "dynamic_prog_items":
        need = memory_needed(n, W, algo == "dynamic_prog_items") / 2**20
        return base if need > MEM else base + need * 1.05     # too big -> instant MEMOUT
    if algo == "divide_conquer":
        return base + min(MEM, 2 * 2 ** ((n + 1) // 2) * 120 / 2**20)
    return base


def acquire(mb):
    mb = min(mb, BUDGET)
    with lock:
        lock.wait_for(lambda: state["cpu"] > 0 and state["mem"] >= mb)
        state["cpu"] -= 1
        state["mem"] -= mb
    return mb


def release(mb):
    with lock:
        state["cpu"] += 1
        state["mem"] += mb
        lock.notify_all()


def write(row):
    with write_lock:
        new = not os.path.exists(OUT) or os.path.getsize(OUT) == 0
        with open(OUT, "a", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            if new:
                wr.writeheader()
            wr.writerow(row)
        el = time.perf_counter() - T0
        lvl = row["level"] + (f"/{row['hard_type']}" if row["hard_type"] else "")
        line = (f"[{el / 60:6.1f} min] {lvl:12s} n={row['n']:<5} seed={row['seed']} "
                f"{row['algorithm']:19s} {row['status']:8s} time={row['time_s']} "
                f"mem={row['peak_mem_mb']}MB")
        print(line, flush=True)


def run_one(algo, level, ht, n, seed, done, skip_status=None):
    key = (algo, level, ht, n, seed)
    if key in done:
        return done[key]
    w, v, W = generate(n, level, seed, ht or "strong")
    row = {f: "" for f in CSV_FIELDS}
    row.update(algorithm=algo, level=level, n=n, seed=seed, W=W, hard_type=ht)
    if skip_status:
        row["status"] = skip_status
    else:
        mb = acquire(est_mb(algo, n, W))
        try:
            res = run_with_timeout(algo, w, v, W, TL, MEM)
        finally:
            release(mb)
        row["status"] = res["status"]
        if res["status"] == "OK":
            row["best_value"] = res["value"]
            row["solution_size"] = "" if res["items"] is None else len(res["items"])
            row["time_s"] = round(res["time"], 6)
            row["peak_mem_mb"] = round(res["peak_mem_mb"], 1)
            row["verified"] = verify_solution(w, v, W, res["value"], res["items"])
    write(row)
    done[key] = row["status"]
    return row["status"]


def chain(level, ht, algo, done):
    failed = None
    for n in BENCH_NS[level]:
        if failed:
            for s in SEEDS:
                run_one(algo, level, ht, n, s, done, failed)
            continue
        st = run_one(algo, level, ht, n, SEEDS[0], done)      # probe seed
        if st != "OK":
            failed = st
            for s in SEEDS[1:]:
                run_one(algo, level, ht, n, s, done, failed)
            continue
        res = {}
        ths = [threading.Thread(target=lambda s=s: res.__setitem__(s, run_one(algo, level, ht, n, s, done)))
               for s in SEEDS[1:]]
        for t in ths:
            t.start()
        for t in ths:
            t.join()
        bad = [r for r in res.values() if r != "OK"]
        if bad:
            failed = bad[0]


def main():
    done = {}
    if os.path.exists(OUT):
        with open(OUT, newline="") as f:
            for r in csv.DictReader(f):
                done[(r["algorithm"], r["level"], r["hard_type"] or "", int(r["n"]), int(r["seed"]))] = r["status"]
    # brute force Easy/Medium: copy the existing rows (code unchanged)
    for level, path in (("easy", "results_easy.csv"), ("medium", "results_medium.csv")):
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                k = (r["algorithm"], level, "", int(r["n"]), int(r["seed"]))
                if r["algorithm"] == "brute_force" and k not in done:
                    r = {f: r.get(f, "") or "" for f in CSV_FIELDS}
                    write(r)
                    done[k] = r["status"]
    print(f"time limit {TL:.0f} s, memory guard {MEM} MB, budget {BUDGET} MB, {SLOTS} slots", flush=True)
    threads = [threading.Thread(target=chain, args=(lv, ht, a, done))
               for lv, ht, algos in CHAINS for a in algos]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print(f"finished in {(time.perf_counter() - T0) / 60:.1f} min", flush=True)


if __name__ == "__main__":
    main()
