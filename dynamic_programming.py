
def dynamic_programming(weights, values, W):
    """0/1 Knapsack using Dynamic Programming.

    Returns (best_value, selected_indices).
    """
    n = len(weights)

    # dp[c] = best value achievable with capacity c
    dp = [0] * (W + 1)

    # Store decisions to reconstruct the selected items
    take = [[False] * (W + 1) for _ in range(n)]

    for i in range(n):
        weight = weights[i]
        value = values[i]

        # Iterate backwards to avoid selecting the same item twice
        for c in range(W, weight - 1, -1):
            candidate = dp[c - weight] + value

            if candidate > dp[c]:
                dp[c] = candidate
                take[i][c] = True

    # Reconstruct selected items
    selected_items = []
    c = W

    for i in range(n - 1, -1, -1):
        if take[i][c]:
            selected_items.append(i)
            c -= weights[i]

    selected_items.reverse()

    return dp[W], selected_items
