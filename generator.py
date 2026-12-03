"""Step 2: instance generator."""
import random

from config import LEVELS


def generate(n, level, seed, hard_type="strong"):
    """Return (weights, values, capacity). Same seed -> same instance."""
    assert 1 <= n <= 1000, "n must satisfy n <= 1000"
    rng = random.Random(seed)            # private generator, reproducible
    lo, hi = LEVELS[level]["w"]
    num, den = LEVELS[level]["rho"]

    weights = [rng.randint(lo, hi) for _ in range(n)]

    if level == "easy":                  # independent values
        values = [rng.randint(1, 100) for _ in range(n)]
    elif level == "medium":              # weakly correlated
        values = [w + rng.randint(0, 100) for w in weights]
    elif hard_type == "strong":          # strongly correlated
        values = [w + 1000 for w in weights]
    else:                                # subset-sum
        values = list(weights)

    capacity = sum(weights) * num // den     # floor(rho * sum(w))
    return weights, values, capacity