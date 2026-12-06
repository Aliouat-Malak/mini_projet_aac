"""Quick correctness tests. Run: python test_knapsack.py"""
import random

from brute_force import brute_force, brute_force_naive
from generator import generate
from verify import verify_solution
from backtracking import backtracking
from divide_conquer import divide_conquer
from greedy import greedy
from dynamic_programming import dynamic_prog, dynamic_prog_items
from greedy import greedy_best_item

assert brute_force([2, 3, 4], [3, 4, 5], 5) == (7, [0, 1])
assert generate(10, "easy", 7) == generate(10, "easy", 7)
assert generate(10, "easy", 7) != generate(10, "easy", 8)
w, v, W = generate(15, "medium", 3)
assert W == (sum(w) * 3) // 10

random.seed(0)
for t in range(300):
    n = random.randint(1, 12)
    level = random.choice(["easy", "medium", "hard"])
    w, v, W = generate(n, level, t)
    a = brute_force(w, v, W)
    b = brute_force_naive(w, v, W)
    assert a[0] == b[0], (n, level, t, a, b)
    assert verify_solution(w, v, W, *a)

print("all tests passed")

w = [2, 3, 4]
v = [3, 4, 5]
W = 5

result = backtracking(w, v, W)

assert result == (7, [0, 1])

# Test Divide and Conquer
w = [2, 3, 4]
v = [3, 4, 5]
W = 5

result = divide_conquer(w, v, W)

assert result[0] == 7
assert verify_solution(w, v, W, *result)


import random
from brute_force import brute_force
from divide_conquer import divide_conquer

for seed in range(100):
    random.seed(seed)

    n = random.randint(1, 12)
    weights = [random.randint(1, 20) for _ in range(n)]
    values = [random.randint(1, 30) for _ in range(n)]
    capacity = random.randint(1, 50)

    result_bf = brute_force(weights, values, capacity)
    result_dc = divide_conquer(weights, values, capacity)

    assert result_bf[0] == result_dc[0]


# 5) Greedy algorithm tests

# Simple example: Greedy selects items 0 and 1
result = greedy([2, 3, 4], [3, 4, 5], 5)

assert result[0] == 7
assert verify_solution([2, 3, 4], [3, 4, 5], 5, *result)

# Counterexample: Greedy is valid but not optimal
weights = [10, 20, 30]
values = [60, 100, 120]
capacity = 50

result = greedy(weights, values, capacity)

assert result[0] == 160
assert verify_solution(weights, values, capacity, *result)

# Exact optimal value is 220
assert brute_force(weights, values, capacity)[0] == 220# 6) Dynamic Programming tests

# Simple example
result = dynamic_prog_items([2, 3, 4], [3, 4, 5], 5)

assert result == (7, [0, 1])
assert verify_solution([2, 3, 4], [3, 4, 5], 5, *result)
assert dynamic_prog([2, 3, 4], [3, 4, 5], 5) == (7, None)

# greedy variant: max(greedy, best single item)
assert greedy([1, 10], [2, 10], 10)[0] == 2          # ratio 2 first, then 10 no longer fits
assert greedy_best_item([1, 10], [2, 10], 10) == (10, [1])

# Compare DP with Brute Force on random instances
for seed in range(100):
    w, v, W = generate(10, "easy", seed)

    result_dp = dynamic_prog_items(w, v, W)
    result_bf = brute_force(w, v, W)

    assert result_dp[0] == result_bf[0] == dynamic_prog(w, v, W)[0]
    assert verify_solution(w, v, W, *result_dp)
    assert backtracking(w, v, W)[0] == result_bf[0]
    assert verify_solution(w, v, W, *divide_conquer(w, v, W))
    assert greedy_best_item(w, v, W)[0] >= greedy(w, v, W)[0]

print("all tests passed (including DP, greedy and backtracking checks)")