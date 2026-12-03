"""Quick correctness tests. Run: python test_knapsack.py"""
import random

from brute_force import brute_force, brute_force_naive
from generator import generate
from verify import verify_solution
from backtracking import backtracking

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