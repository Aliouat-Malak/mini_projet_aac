"""Step 8: main() - command line interface and end-to-end time split.
Run:  python main.py --level easy --n 20 --seed 1 --algo brute_force"""
import argparse
import os
import platform
import time

from algorithms import ALGORITHMS
from benchmark import run_benchmark
from config import LEVELS
from generator import generate
from report import plot_results, summarize
from runner import run_with_timeout
from verify import verify_solution


def machine_info():
    ram = "?"
    try:
        import psutil
        ram = f"{psutil.virtual_memory().total / 2**30:.1f} GB"
    except ImportError:
        try:
            ram = f"{os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30:.1f} GB"
        except (ValueError, OSError, AttributeError):
            pass
    return (f"CPU: {platform.processor() or platform.machine()} | "
            f"cores: {os.cpu_count()} | RAM: {ram} | "
            f"OS: {platform.platform()} | Python {platform.python_version()}")


def main():
    ap = argparse.ArgumentParser(description="0/1 Knapsack experiments")
    ap.add_argument("--level", choices=list(LEVELS), default="easy")
    ap.add_argument("--n", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--algo", default="all",
                    help="algorithm name or 'all'")
    ap.add_argument("--time-limit", type=float, default=1800.0,
                    help="seconds per run (default 1800 = 30 min)")
    ap.add_argument("--mem-limit-mb", type=int, default=1536,
                    help="memory guard in MB (MEMOUT above it)")
    ap.add_argument("--hard-type", choices=["strong", "subset"],
                    default="strong")
    ap.add_argument("--benchmark", action="store_true",
                    help="run the full benchmark and write --out")
    ap.add_argument("--levels", default="easy,medium,hard")
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--max-n", type=int, default=None)
    ap.add_argument("--out", default="results.csv")
    ap.add_argument("--summary", action="store_true",
                    help="print tables from --out")
    ap.add_argument("--plot", action="store_true",
                    help="draw runtime_vs_n.png from --out")
    args = ap.parse_args()

    algos = list(ALGORITHMS) if args.algo == "all" else [args.algo]
    print(machine_info())

    if args.summary or args.plot:
        if args.summary:
            summarize(args.out)
        if args.plot:
            plot_results(args.out)
        return

    t_start = time.perf_counter()

    if args.benchmark:
        levels = args.levels.split(",")
        stats = run_benchmark(algos, levels, args.seeds, args.time_limit,
                              args.mem_limit_mb, args.out, args.max_n,
                              args.hard_type)
        print(f"\nresults written to {args.out}")
    else:
        # (a) instance generation
        t0 = time.perf_counter()
        w, v, W = generate(args.n, args.level, args.seed, args.hard_type)
        t_gen = time.perf_counter() - t0
        print(f"level={args.level} n={args.n} seed={args.seed} W={W}")

        t_algo = t_out = 0.0
        for algo in algos:
            # (b) algorithm execution
            t0 = time.perf_counter()
            res = run_with_timeout(algo, w, v, W, args.time_limit,
                                   args.mem_limit_mb)
            t_algo += time.perf_counter() - t0
            # (c) verification and output
            t0 = time.perf_counter()
            if res["status"] == "OK":
                ok = verify_solution(w, v, W, res["value"], res["items"])
                print(f"{algo}: value={res['value']} "
                      f"solution_size={'-' if res['items'] is None else len(res['items'])} "
                      f"time={res['time']:.6f}s "
                      f"peak_mem={res['peak_mem_mb']:.1f}MB verified={ok}")
            else:
                print(f"{algo}: {res['status']}")
            t_out += time.perf_counter() - t0
        stats = {"gen": t_gen, "algo": t_algo, "out": t_out}

    total = time.perf_counter() - t_start
    print("\nEnd-to-end runtime of main():")
    print(f"  (a) instance generation      : {stats['gen']:.6f} s")
    print(f"  (b) algorithm execution      : {stats['algo']:.6f} s")
    print(f"  (c) verification and output  : {stats['out']:.6f} s")
    print(f"  total                        : {total:.6f} s")


if __name__ == "__main__":      # required for multiprocessing 'spawn'
    main()