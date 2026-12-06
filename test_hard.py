"""Hard-level tests for all algorithms.  Run:  python test_hard.py -v

Hard level = w in [10^4, 10^6], rho = 0.5,
             strongly correlated (v = w + 1000) or subset-sum (v = w).
The exact algorithms cannot finish at the real Hard sizes in a unit test, so
  * correctness is checked on SMALL instances that have the Hard structure,
  * the behaviour at the real Hard sizes (TIMEOUT / MEMOUT) is checked through
    the protected runner with very short time limits.
The whole file runs in about one minute.
"""
import unittest

from algorithms import ALGORITHMS
from brute_force import brute_force
from dynamic_programming import dynamic_prog, dynamic_prog_items, memory_needed
from generator import generate
from greedy import greedy, greedy_best_item
from runner import run_with_timeout
from verify import verify_solution

HARD_TYPES = ["strong", "subset"]
MEM_MB = 1536                     # memory guard used for the Hard benchmark


def scaled_hard(n, seed, hard_type, scale=1000):
    """Hard structure with weights divided by `scale` so DP finishes quickly."""
    w, _, _ = generate(n, "hard", seed, hard_type)
    w = [max(1, x // scale) for x in w]
    v = [x + 1000 // scale for x in w] if hard_type == "strong" else list(w)
    return w, v, sum(w) // 2


class TestHardGenerator(unittest.TestCase):
    def test_ranges_and_capacity(self):
        for ht in HARD_TYPES:
            for n in (100, 200, 500, 1000):
                w, v, W = generate(n, "hard", 1, ht)
                self.assertEqual(len(w), n)
                self.assertTrue(all(10**4 <= x <= 10**6 for x in w))
                self.assertEqual(W, sum(w) * 5 // 10)          # floor(0.5 * sum)
                self.assertEqual(v, [x + 1000 for x in w] if ht == "strong" else w)

    def test_reproducible_and_n_limit(self):
        self.assertEqual(generate(500, "hard", 3), generate(500, "hard", 3))
        self.assertNotEqual(generate(500, "hard", 3), generate(500, "hard", 4))
        with self.assertRaises(AssertionError):
            generate(1001, "hard", 1)

    def test_W_is_huge(self):
        # what makes the level hard for DP: W ~ 2.5e5 * n  (vs W ~ 400 on Easy)
        self.assertGreater(generate(100, "hard", 1)[2], 10**7)
        self.assertLess(generate(30, "easy", 1)[2], 1000)


class TestHardExactAgreement(unittest.TestCase):
    def test_exponential_algorithms_agree(self):
        """brute force = backtracking = divide & conquer on real Hard weights."""
        for ht in HARD_TYPES:
            for seed in range(1, 6):
                for n in (8, 12, 16):
                    w, v, W = generate(n, "hard", seed, ht)
                    ref = brute_force(w, v, W)
                    for name in ("backtracking", "divide_conquer"):
                        res = ALGORITHMS[name](w, v, W)
                        self.assertEqual(res[0], ref[0], (name, ht, seed, n))
                        self.assertTrue(verify_solution(w, v, W, *res))

    def test_dp_versions_agree(self):
        """value-only DP = DP with items = brute force (Hard structure, scaled)."""
        for ht in HARD_TYPES:
            for seed in range(1, 6):
                w, v, W = scaled_hard(16, seed, ht)
                ref = brute_force(w, v, W)[0]
                self.assertEqual(dynamic_prog(w, v, W), (ref, None))
                val, items = dynamic_prog_items(w, v, W)
                self.assertEqual(val, ref)
                self.assertTrue(verify_solution(w, v, W, val, items))

    def test_dp_on_real_hard_weights(self):
        """DP also works with the real huge W (n = 6, W ~ 1.5e6)."""
        w, v, W = generate(6, "hard", 2, "strong")
        self.assertEqual(dynamic_prog_items(w, v, W)[0], brute_force(w, v, W)[0])

    def test_divide_conquer_many_equal_weights(self):
        """subset-sum has many equal (weight, value) pairs: dominance removal
        must keep one of them, not lose the optimum."""
        for seed in range(1, 11):
            w, v, W = generate(18, "hard", seed, "subset")
            w = [x // 100000 + 1 for x in w]           # force duplicates
            v = list(w)
            W = sum(w) // 2
            self.assertEqual(ALGORITHMS["divide_conquer"](w, v, W)[0],
                             brute_force(w, v, W)[0])


class TestHardGreedy(unittest.TestCase):
    def test_valid_on_all_hard_sizes(self):
        for ht in HARD_TYPES:
            for n in (100, 200, 500, 1000):
                for seed in range(1, 6):
                    w, v, W = generate(n, "hard", seed, ht)
                    g = greedy(w, v, W)
                    b = greedy_best_item(w, v, W)
                    self.assertTrue(verify_solution(w, v, W, *g))
                    self.assertTrue(verify_solution(w, v, W, *b))
                    self.assertGreaterEqual(b[0], g[0])

    def test_greedy_not_optimal_on_hard(self):
        worse = sum(greedy(*generate(14, "hard", s, "subset"))[0] <
                    brute_force(*generate(14, "hard", s, "subset"))[0] for s in range(1, 21))
        self.assertGreater(worse, 0)

    def test_arbitrarily_large_gap_family(self):
        """w = (1, M), v = (2, M), W = M: greedy = 2, OPT = M -> gap -> 100 %."""
        for M in (10, 10**3, 10**6):
            self.assertEqual(greedy([1, M], [2, M], M)[0], 2)
            self.assertEqual(brute_force([1, M], [2, M], M)[0], M)
            self.assertEqual(greedy_best_item([1, M], [2, M], M)[0], M)


class TestHardLimits(unittest.TestCase):
    """Protocol at the real Hard sizes: TIMEOUT and MEMOUT are detected."""

    def test_exponential_timeout(self):
        w, v, W = generate(100, "hard", 1, "strong")
        for name in ("brute_force", "backtracking"):
            r = run_with_timeout(name, w, v, W, time_limit=2, mem_limit_mb=MEM_MB)
            self.assertEqual(r["status"], "TIMEOUT", name)

    def test_divide_conquer_stops(self):
        w, v, W = generate(100, "hard", 1, "strong")
        r = run_with_timeout("divide_conquer", w, v, W, 5, MEM_MB)
        self.assertIn(r["status"], ("TIMEOUT", "MEMOUT"))

    def test_dp_is_time_heavy(self):
        """n = 100: the table fits (~210 MB) but 2.7e9 cell updates take
        minutes in Python -> TIMEOUT with a 5 s limit (Easy needs < 1 ms)."""
        w, v, W = generate(100, "hard", 1, "strong")
        self.assertLess(memory_needed(100, W), MEM_MB * 2**20)
        r = run_with_timeout("dynamic_prog", w, v, W, 5, MEM_MB)
        self.assertEqual(r["status"], "TIMEOUT")

    def test_dp_is_memory_heavy(self):
        """items version at n = 200 and value version at n = 1000 cannot
        allocate their tables under the guard -> MEMOUT immediately."""
        w, v, W = generate(200, "hard", 1, "strong")
        self.assertGreater(memory_needed(200, W, items=True), MEM_MB * 2**20)
        self.assertEqual(run_with_timeout("dynamic_prog_items", w, v, W, 60, MEM_MB)["status"], "MEMOUT")
        w, v, W = generate(1000, "hard", 1, "strong")
        self.assertEqual(run_with_timeout("dynamic_prog", w, v, W, 60, MEM_MB)["status"], "MEMOUT")

    def test_items_version_needs_more_memory(self):
        """the bitset costs n/64 times the 1-D array: at n = 100, 2.6x more."""
        W = generate(100, "hard", 1)[2]
        self.assertGreater(memory_needed(100, W, True), 2 * memory_needed(100, W))


if __name__ == "__main__":
    unittest.main()
