"""Greedy 0/1 Knapsack (value/weight ratio) and the best-single-item variant."""


def greedy(weights, values, W):
    """Sort once by decreasing ratio v/w, take every item that still fits.
    O(n log n). Not exact. Returns (best_value, chosen_items)."""
    n = len(weights)
    order = sorted(range(n), key=lambda i: values[i] / weights[i], reverse=True)
    total_weight = total_value = 0
    chosen = []
    for i in order:
        if total_weight + weights[i] <= W:
            total_weight += weights[i]
            total_value += values[i]
            chosen.append(i)
    return total_value, chosen


def greedy_best_item(weights, values, W):
    """max(greedy solution, best single item that fits).
    Still O(n log n); this variant is a 1/2-approximation."""
    g_value, g_items = greedy(weights, values, W)
    best_i = max((i for i in range(len(weights)) if weights[i] <= W),
                 key=lambda i: values[i], default=None)
    if best_i is not None and values[best_i] > g_value:
        return values[best_i], [best_i]
    return g_value, g_items
