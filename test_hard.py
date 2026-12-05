"""Hard-level tests for all algorithms.  Run:  python test_hard.py -v

Hard level = w in [10^4, 10^6], rho = 0.5,
             strongly correlated (v = w + 1000) or subset-sum (v = w).
The exact exponential algorithms cannot run at n = 100, so correctness is
checked on SMALL hard instances (same weight range, same correlation), and the
behaviour at real hard sizes (TIMEOUT / MEMOUT / greedy validity) is checked
with short time limits so the whole file runs in well under a minute.
"""
import random
import time
import unittest

from algorithms import ALGORITHMS
from brute_force import brute_force
from config import LEVELS
from dp_numpy import dp_numpy, estimate_bytes
from generator import generate
from runner import run_with_timeout
from verify import verify_solution

EXACT = ["brute_force", "backtracking", "divide_conquer", "dp_numpy"]
HARD_TYPES = ["strong", "subset"]


def small_hard(n, seed, hard_type, scale=1):
    """Hard-level instance with weights divided by `scale` (keeps the same
    correlation structure but lets the pure-Python DP finish quickly)."""
    w, v, W = generate(n, "hard", seed, hard_type)
    if scale > 1:
        w = [max(1, x // scale) for x in w]
        v = [x + 1000 // scale for x in w] if hard_type == "strong" else list(w)
        W = sum(w) // 2
    return w, v, W


class TestHardGenerator(unittest.TestCase):
    def test_ranges_and_capacity(self):
        for ht in HARD_TYPES:
            for n in (100, 200, 500, 1000):
                w, v, W = generate(n, "hard", 1, ht)
                self.assertEqual(len(w), n)
                self.assertTrue(all(10**4 <= x <= 10**6 for x in w))
                self.assertEqual(W, sum(w) * 5 // 10)          # floor(0.5*sum)
                if ht == "strong":
                    self.assertEqual(v, [x + 1000 for x in w])
                else:
                    self.assertEqual(v, w)

    def test_reproducible(self):
        self.assertEqual(generate(500, "hard", 3), generate(500, "hard", 3))
        self.assertNotEqual(generate(500, "hard", 3), generate(500, "hard", 4))

    def test_n_limit(self):
        with self.assertRaises(AssertionError):
            generate(1001, "hard", 1)

    def test_W_is_huge(self):
        # This is what makes the level hard for DP: W ~ 2.5e5 * n
        _, _, W = generate(100, "hard", 1)
        self.assertGreater(W, 10**7)


class TestHardExactAgreement(unittest.TestCase):
    """All exact algorithms must agree on small hard instances."""

    def test_exponential_vs_dp_numpy(self):
        for ht in HARD_TYPES:
            for seed in range(1, 6):
                for n in (8, 12, 16):
                    w, v, W = generate(n, "hard", seed, ht)
                    ref = dp_numpy(w, v, W)
                    self.assertTrue(verify_solution(w, v, W, *ref))
                    for name in ("brute_force", "backtracking", "divide_conquer"):
                        res = ALGORITHMS[name](w, v, W)
                        self.assertEqual(res[0], ref[0], (name, ht, seed, n))
                        self.assertTrue(verify_solution(w, v, W, *res))

    def test_python_dp_vs_dp_numpy(self):
        # original list-based DP only fits if W is reduced (scale weights)
        for ht in HARD_TYPES:
            for seed in range(1, 4):
                w, v, W = small_hard(20, seed, ht, scale=1000)
                a = ALGORITHMS["dynamic_programming"](w, v, W)
                b = dp_numpy(w, v, W)
                self.assertEqual(a[0], b[0])
                self.assertTrue(verify_solution(w, v, W, *a))
                self.assertEqual(a[0], brute_force(w, v, W)[0])

    def test_dp_numpy_real_hard_n100(self):
        # dp_numpy solves a REAL hard instance (n=100, W ~ 2.5e7) exactly
        w, v, W = generate(100, "hard", 1, "strong")
        t0 = time.perf_counter()
        val, items = dp_numpy(w, v, W)
        self.assertTrue(verify_solution(w, v, W, val, items))
        g = ALGORITHMS["greedy"](w, v, W)[0]
        self.assertGreaterEqual(val, g)                # OPT >= greedy
        self.assertLess(time.perf_counter() - t0, 60)


class TestHardGreedy(unittest.TestCase):
    def test_valid_on_all_hard_sizes(self):
        for ht in HARD_TYPES:
            for n in (100, 200, 500, 1000):
                for seed in range(1, 6):
                    w, v, W = generate(n, "hard", seed, ht)
                    val, items = ALGORITHMS["greedy"](w, v, W)
                    self.assertTrue(verify_solution(w, v, W, val, items))

    def test_greedy_not_optimal_on_hard(self):
        # subset-sum: every ratio is 1, so greedy = "take in index order"
        # and it is usually beaten by the exact optimum
        worse = 0
        for seed in range(1, 21):
            w, v, W = generate(14, "hard", seed, "subset")
            if ALGORITHMS["greedy"](w, v, W)[0] < brute_force(w, v, W)[0]:
                worse += 1
        self.assertGreater(worse, 0)


class TestHardLimits(unittest.TestCase):
    """The protocol on real hard sizes: TIMEOUT and MEMOUT are detected."""

    def test_exponential_timeout(self):
        w, v, W = generate(100, "hard", 1, "strong")
        for name in ("brute_force", "backtracking"):
            r = run_with_timeout(name, w, v, W, time_limit=2, mem_limit_mb=1024)
            self.assertEqual(r["status"], "TIMEOUT", name)

    def test_divide_conquer_stops(self):
        w, v, W = generate(100, "hard", 1, "strong")
        r = run_with_timeout("divide_conquer", w, v, W, 3, 1024)
        self.assertIn(r["status"], ("TIMEOUT", "MEMOUT"))

    def test_python_dp_memout(self):
        # n*(W+1) Python bools for n=100, W~2.5e7  -> ~20 GB  -> MEMOUT
        w, v, W = generate(100, "hard", 1, "strong")
        r = run_with_timeout("dynamic_programming", w, v, W, 60, 1024)
        self.assertEqual(r["status"], "MEMOUT")

    def test_dp_numpy_memout_n1000(self):
        w, v, W = generate(1000, "hard", 1, "strong")
        self.assertGreater(estimate_bytes(1000, W), 1024 * 2**20)
        r = run_with_timeout("dp_numpy", w, v, W, 60, 1024)
        self.assertEqual(r["status"], "MEMOUT")


if __name__ == "__main__":
    unittest.main()
