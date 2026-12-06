"""Step 1: constants (levels, values of n, csv columns)."""

# Parameters of each level (taken from the assignment).
# rho is stored as a fraction num/den to avoid floating point errors.
LEVELS = {
    "easy":   {"w": (1, 50),        "rho": (5, 10)},   # rho = 0.5
    "medium": {"w": (1, 1000),      "rho": (3, 10)},   # rho = 0.3
    "hard":   {"w": (10**4, 10**6), "rho": (5, 10)},   # rho = 0.5
}

# Values of n tested for each level.
BENCH_NS = {
    "easy":   [10, 15, 20, 25, 30],
    "medium": [35, 40, 50, 100, 200, 500],
    "hard":   [100, 200, 500, 1000],
}

#هي قائمة (List) فيها أسماء الأعمدة اللي راح تكون في ملف results.csv
CSV_FIELDS = ["algorithm",
                "level",
                "n",
                "seed",
                "W",
                "best_value",
                "solution_size",
                "time_s",
                "peak_mem_mb",
                "status",
                "verified",
                "hard_type"]