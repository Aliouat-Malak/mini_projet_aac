
def greedy(weights, values, W):
    """Greedy 0/1 Knapsack using value-to-weight ratio.

    Returns (best_value, list_of_selected_indices).
    """
    n = len(weights)

    # Calculate value/weight ratio for each item
    items = []
    for i in range(n):
        ratio = values[i] / weights[i]
        items.append((ratio, i))

    # Sort items by decreasing ratio
    items.sort(reverse=True)

    total_weight = 0
    total_value = 0
    selected_items = []

    # Select items while respecting capacity
    for ratio, i in items:
        if total_weight + weights[i] <= W:
            total_weight += weights[i]
            total_value += values[i]
            selected_items.append(i)

    return total_value, selected_items
