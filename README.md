# 0/1 Knapsack — AAC mini-project

Five algorithms (brute force, backtracking, divide & conquer, greedy, dynamic programming)
plus `dp_numpy` (vectorised DP for the Hard level), compared on Easy / Medium / Hard instances.

## Install
```
pip install numpy psutil matplotlib
```
`psutil` is required on Windows for the memory guard (MEMOUT).

## Run
```
python main.py --level easy --n 20 --seed 1 --algo all            # one instance, all algorithms
python main.py --level hard --n 100 --seed 1 --algo dp_numpy --mem-limit-mb 1024
python main.py --benchmark --levels easy,medium --seeds 5 --out results.csv
python main.py --summary --out results_easy.csv                   # tables
```

## Hard phase (fast)
```
python test_hard.py -v          # 13 hard-level tests, ~20 s
python run_hard.py 120 1024     # full Hard benchmark (strong + subset-sum), ~2 min
python dp_vs_W.py               # DP runtime vs W at fixed n = 50
```

## Tests
```
python test_knapsack.py         # session tests (all algorithms)
python test_hard.py -v          # Hard-level tests
```

## Report
```
python analysis.py              # tables + figures -> report/figures, report/data.json
python build_report.py          # report/rapport.html (print to PDF from the browser)
```
`capture.py <name> <script> [args]` runs a command and saves its console output as
`report/captures/<name>.png`.

## Files
| file | role |
|---|---|
| config.py | levels, n values, CSV columns |
| generator.py | `generate(n, level, seed, hard_type)` |
| brute_force.py, backtracking.py, divide_conquer.py, greedy.py, dynamic_programming.py, dp_numpy.py | algorithms |
| algorithms.py | registry name -> function |
| runner.py | child process, timeout, memory guard, median of short runs |
| verify.py | independent solution check |
| benchmark.py | writes the results CSV (resumable) |
| results_easy.csv, results_medium.csv, results_hard_strong.csv, results_hard_subset.csv, results_dp_vs_W.csv | results |
