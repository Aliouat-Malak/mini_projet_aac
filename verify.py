"""Step 4: independent verification of a solution."""


def verify_solution(weights, values, W, value, items):
    """Recompute weight and value of `items` from scratch and check them."""
    if len(set(items)) != len(items):
        return False
    total_w = sum(weights[j] for j in items)
    total_v = sum(values[j] for j in items)
    return total_w <= W and total_v == value
