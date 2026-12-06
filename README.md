# 0/1 Knapsack — AAC mini-project

Five algorithms for the 0/1 Knapsack problem (brute force, backtracking, divide & conquer,
greedy, dynamic programming) and the variants required by the assignment
(`greedy_best_item`, value-only DP and DP with item reconstruction), compared on
Easy / Medium / Hard instances with a 30-minute limit and a memory guard.

- Report: `report/Rapport_Knapsack_AAC.pdf` (main report) and `report/Annexe_Knapsack_AAC.pdf` (all console captures, source code, list of changes)
- Results: `results.csv` (every run), `results_dp_vs_W.csv` (DP vs W)
- What changed and why: `CHANGES.md`

## Install
```
pip install -r requirements.txt
```
Python 3.10+ (measured with 3.13). `psutil` is needed for the memory guard on Windows.

## Run one instance — `knapsack.py` (= `main.py`)
```
python knapsack.py --level easy --n 20 --seed 1 --algo all
python knapsack.py --level hard --n 100 --seed 1 --algo dynamic_prog --hard-type strong
python knapsack.py --level hard --n 1000 --seed 1 --algo greedy --hard-type subset
```
Options: `--level easy|medium|hard`, `--n`, `--seed`, `--algo NAME|all`,
`--time-limit` (s, default 1800), `--mem-limit-mb` (default 1536), `--hard-type strong|subset`.
It prints value, solution size, time, peak memory, verification, and the end-to-end time
split (a) generation, (b) algorithms, (c) verification and output.

Algorithm names: `brute_force`, `backtracking`, `divide_conquer`, `greedy`,
`greedy_best_item`, `dynamic_prog` (value only, O(W) memory), `dynamic_prog_items` (bitset, returns the items).

## Full benchmark → results.csv
```
python run_all.py 1800 1536 2000 10     # time limit, memory guard, global memory budget (MB), parallel runs
```
Runs every algorithm, level, n and 5 seeds (Hard: both strong and subset-sum) with the
protocol of the assignment, in parallel without exceeding the memory budget (~2–3 h).
It resumes if interrupted. The sequential version is
`python knapsack.py --benchmark --levels easy,medium,hard --seeds 5 --out results.csv`.
```
python dp_vs_W.py                       # DP runtime vs W at fixed n = 50
python knapsack.py --summary --out results.csv
```

## Tests
```
python test_knapsack.py     # correctness of every algorithm (session tests)
python test_hard.py -v      # 15 Hard-level tests, ~20 s
```

## After the benchmark: one command
```
python finish.py            # DP-vs-W, captures, figures and both PDFs (~45 min)
python finish.py --pdf      # only rebuild figures + PDFs
```

## Report
```
python analysis.py          # tables + figures -> report/figures, report/data.json
python build_report.py      # report/rapport.html and report/annexe.html
```
Print both HTML files to PDF (e.g. `msedge --headless --print-to-pdf=... file.html`).
`python capture.py NAME script.py args` saves the console output of a command as
`report/captures/NAME.png` and `logs/NAME.txt`.

## Files
| file | role |
|---|---|
| config.py | levels, n values, CSV columns |
| generator.py | `generate(n, level, seed, hard_type)` |
| brute_force.py, backtracking.py, divide_conquer.py, greedy.py, dynamic_programming.py | algorithms |
| algorithms.py | registry name -> function |
| runner.py | child process, timeout, memory guard, median of short runs |
| verify.py | independent solution check |
| benchmark.py, run_all.py | benchmark -> CSV |
| main.py, knapsack.py | command line |
| report.py | `--summary` / `--plot` |
| analysis.py, build_report.py, capture.py | report |
| results_easy.csv, results_medium.csv | first Easy/Medium run (source of the brute-force rows) |
