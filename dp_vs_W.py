"""Runtime of DP vs capacity W at fixed n (shows the pseudo-polynomial cost).
n = 50, weights in [1, K] for growing K, values = w + rand(0,100), rho = 0.5.
Writes results_dp_vs_W.csv.  Usage: python dp_vs_W.py"""
import csv
import random

from runner import run_with_timeout
from verify import verify_solution

N = 50
KS = [50, 200, 1000, 5000, 20000, 100000, 300000, 1000000]
ALGOS = ["dynamic_prog", "dynamic_prog_items"]


def make(n, K, seed):
    rng = random.Random(seed)
    w = [rng.randint(1, K) for _ in range(n)]
    v = [x + rng.randint(0, 100) for x in w]
    return w, v, sum(w) // 2


if __name__ == "__main__":
    rows = []
    dead = set()
    for K in KS:
        for seed in (1, 2, 3):
            w, v, W = make(N, K, seed)
            for a in ALGOS:
                if a in dead:
                    rows.append({"algorithm": a, "K": K, "seed": seed, "W": W,
                                 "time_s": "", "peak_mem_mb": "", "status": "SKIP"})
                    continue
                r = run_with_timeout(a, w, v, W, 1800, 1536)
                row = {"algorithm": a, "K": K, "seed": seed, "W": W,
                       "time_s": round(r.get("time", 0), 6) if r["status"] == "OK" else "",
                       "peak_mem_mb": round(r["peak_mem_mb"], 1) if r["status"] == "OK" else "",
                       "status": r["status"]}
                if r["status"] != "OK":
                    dead.add(a)                  # larger W: recorded as SKIP
                elif r["items"] is not None:     # value-only DP has no items
                    assert verify_solution(w, v, W, r["value"], r["items"])
                rows.append(row)
                print(f"K={K:<8d} W={W:<10d} {a:20s} {row['status']:8s} {row['time_s']}", flush=True)
    with open("results_dp_vs_W.csv", "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
