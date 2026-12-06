# Changes made to the code, and why

Each change is linked to a requirement of the final assignment
(`Knapsack_Homework_final.pdf`) or to a bug found while testing the Hard level.

## Algorithms (required by "Implementation requirements")

| file | before | after | why |
|---|---|---|---|
| `backtracking.py` | kept a list `items` and copied it (`items.copy()`) at every improvement | the current choice is an **integer bitmask** passed as an argument; the best mask is stored as an int and turned into indices once at the end; `sys.setrecursionlimit` raised for large n | assignment: *"recursion with running weight/value; **no copying of lists**; prune only when the capacity is exceeded"* |
| `divide_conquer.py` | every subset of each half recomputed from scratch (O(n) per mask), prefix maximum, binary search | subset sums **generated incrementally** (each new subset = old subset + one item, O(1)), subsets above W dropped, right half **sorted**, **dominated pairs removed**, halves combined with **two pointers** | assignment: *"generate subset sums of each half incrementally; sort one half; remove dominated pairs; combine with two pointers or binary search"* |
| `greedy.py` | ratio greedy only | + `greedy_best_item` = max(greedy, best single item) | assignment: *"also implement the variant max(greedy solution, best single item) and report whether it changes the results"* |
| `dynamic_programming.py` | one version: 1-D array + a 2-D table of Python booleans (8 bytes per cell) | two versions: `dynamic_prog` (1-D `array('q')` from W down to w_i, **O(W) memory**, value only) and `dynamic_prog_items` (same loop + a **bitset**, 1 bit per cell, rebuilds the items). Both raise `MemoryError` (→ MEMOUT) if the table does not fit the guard | assignment: *"1D array iterated from W down to w_i (O(W) memory). Provide a second version that reconstructs the chosen items (2D table or bitset) and compare memory usage"* and *"record MEMOUT if the DP table cannot be allocated"* |
| `algorithms.py` | 5 names | 7 names (+ `greedy_best_item`, the two DP versions) and the list `EXACT` | registry used by main, benchmark and tests |
| `verify.py` | always needed an item list | accepts `items = None` (value-only DP) and returns `"value-only"`; that value is then checked against the other exact algorithms | the O(W) DP cannot return items by construction |

## Experimental protocol (bugs found on the Hard level)

| file | problem | fix | why it matters |
|---|---|---|---|
| `runner.py` | the memory guard used `resource.setrlimit`, which **does not exist on Windows** → no guard at all on our machine | the parent checks the child's memory every 50 ms (`psutil`) and kills it above the limit → **MEMOUT**; it also passes the limit to the DP functions | without it the Hard DP tries to allocate tens of GB and freezes the PC instead of recording MEMOUT |
| `config.py`, `benchmark.py` | Hard has two instance types (strong / subset-sum) but the CSV did not say which one; the resume key ignored it | new column `hard_type`; resume and skip keys include it; header indentation fixed | otherwise strong and subset-sum results overwrite / mix with each other |
| `report.py` | `--summary` and `--plot` mixed the two Hard types; times printed as `0.0000s` | Hard split into `hard/strong` and `hard/subset`; times printed with 3 significant digits | readable and correct tables |
| `main.py` | default memory limit 2048 MB, larger than the free RAM of the machine (~2.3 GB) | default 1536 MB | the guard must trigger before the machine runs out of memory |
| `dynamic_programming.py` | the 1-D table was created with `array('q', bytes(8*(W+1)))`: a zero buffer of the table size is built first and then copied, so the allocation briefly needed **2×** the table. At Hard n = 500 (table 1 GB) this hit the 1.5 GB guard → a false MEMOUT | `array('q', [0]) * (W + 1)` allocates the table directly (peak ≈ table size); the n = 500 / 1000 rows were re-run | the status must reflect the algorithm (O(W) memory), not an allocation detail |
| `benchmark.py`, `main.py` | `len(items)` crashed when items is None | solution size left empty for the value-only DP | needed by the new DP |

## New files

| file | role |
|---|---|
| `knapsack.py` | entry point required by the deliverables (*"Source code (knapsack.py …)"*), runs `main()` |
| `run_all.py` | full benchmark with the assignment protocol (1800 s, memory guard, 5 seeds, both Hard types) run in parallel under a global memory budget → `results.csv` |
| `test_hard.py` | 15 tests of the Hard phase of every algorithm (≈ 20 s) |
| `dp_vs_W.py` | DP runtime vs W at fixed n = 50 (required plot) → `results_dp_vs_W.csv` |
| `analysis.py` | tables and figures (`report/figures/`) |
| `CHANGES.md` | this file |

## Removed from the repository

| file | why |
|---|---|
| `dp_numpy.py`, `run_hard.py`, `results_hard_strong.csv`, `results_hard_subset.csv` | first Hard attempt: a NumPy DP and a 120 s limit instead of 1800 s. It did not follow the protocol and made Hard look as easy as Easy |
| `test_results.csv`, `runtime_vs_n.png` | outputs of the very first version of the code, replaced by `results.csv` and `report/figures/` |
| `logs/hard_*.log`, old captures, old report | belonged to the 120 s run above |
| `build_report.py`, `capture.py`, `finish.py`, `report/*.html`, `report/captures/`, `logs/*.txt` | tools used only to produce the PDF; the deliverable is the PDF report itself (section 8 asks for code, `results.csv`, the plots and the report) |

`results_easy.csv` and `results_medium.csv` are kept unchanged as the raw source of
the brute-force rows (its code did not change); everything else is re-measured in `results.csv`.
