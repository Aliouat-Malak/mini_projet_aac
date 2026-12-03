"""Step 3: brute force (bitmask + Gray code) and the naive baseline."""


def brute_force(weights, values, W):
    """Exhaustive search over all 2^n subsets.

    Subsets are bitmasks, visited in Gray code order: between two consecutive
    subsets exactly one item enters or leaves, so the current weight and value
    are updated in O(1). Time Theta(2^n), auxiliary space O(1).
    Returns (best_value, list_of_selected_indices).
    """
    n = len(weights)
    cur_w = cur_v = 0            # weight and value of the current subset
    best_v = 0                   # best feasible value found so far
    best_mask = 0                # mask of the best subset
    mask = 0                     # current subset (empty at the start)

    for i in range(1, 1 << n):                  # 2^n - 1 steps
        b = (i & -i).bit_length() - 1           # item whose bit flips
        mask ^= (1 << b)                        # flip it
        if (mask >> b) & 1:                     # item entered
            cur_w += weights[b]
            cur_v += values[b]
        else:                                   # item left
            cur_w -= weights[b]
            cur_v -= values[b]
        if cur_w <= W and cur_v > best_v:       # feasible and better
            best_v = cur_v
            best_mask = mask

    items = [j for j in range(n) if (best_mask >> j) & 1]
    return best_v, items


def brute_force_naive(weights, values, W):
    """Baseline only (Theta(n * 2^n)): recomputes each subset from scratch.
    Used for cross-checking and for the report, never in the benchmark."""
    n = len(weights)
    best_v, best_mask = 0, 0
    for mask in range(1 << n):
        w = v = 0
        for j in range(n):
            if (mask >> j) & 1:
                w += weights[j]
                v += values[j]
        if w <= W and v > best_v:
            best_v, best_mask = v, mask
    return best_v, [j for j in range(n) if (best_mask >> j) & 1]