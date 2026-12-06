"""Step 4: independent verification of a solution."""


def verify_solution(weights, values, W, value, items):
    """Recompute weight and value of `items` from scratch and check them.
    items is None for the value-only DP: nothing to check here, its value is
    cross-checked against the other exact algorithms (returns 'value-only')."""
    if items is None:
        return "value-only"
    if len(set(items)) != len(items):
        return False
    total_w = sum(weights[j] for j in items)
    total_v = sum(values[j] for j in items)
    return total_w <= W and total_v == value
