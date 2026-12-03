
from bisect import bisect_right


def divide_conquer(weights, values, capacity):
    n = len(weights)
    mid = n // 2

    left_weights = weights[:mid]
    left_values = values[:mid]

    right_weights = weights[mid:]
    right_values = values[mid:]

    # Generate all subsets of the right half
    right_subsets = []

    for mask in range(1 << len(right_weights)):
        total_weight = 0
        total_value = 0

        for j in range(len(right_weights)):
            if (mask >> j) & 1:
                total_weight += right_weights[j]
                total_value += right_values[j]

        if total_weight <= capacity:
            right_subsets.append(
                (total_weight, total_value, mask)
            )

    # Sort right subsets by weight
    right_subsets.sort(key=lambda x: x[0])

    # Build prefix best values and corresponding masks
    right_sorted_weights = []
    prefix_values = []
    prefix_masks = []

    best_value_right = -1
    best_mask_right = 0

    for weight, value, mask in right_subsets:
        right_sorted_weights.append(weight)

        if value > best_value_right:
            best_value_right = value
            best_mask_right = mask

        prefix_values.append(best_value_right)
        prefix_masks.append(best_mask_right)

    # Try every subset of the left half
    best_value = 0
    best_left_mask = 0
    best_right_mask = 0

    for mask in range(1 << len(left_weights)):
        total_weight = 0
        total_value = 0

        for j in range(len(left_weights)):
            if (mask >> j) & 1:
                total_weight += left_weights[j]
                total_value += left_values[j]

        remaining_capacity = capacity - total_weight

        if remaining_capacity < 0:
            continue

        # Find the best right subset that fits
        pos = bisect_right(
            right_sorted_weights,
            remaining_capacity
        ) - 1

        if pos >= 0:
            candidate_value = total_value + prefix_values[pos]

            if candidate_value > best_value:
                best_value = candidate_value
                best_left_mask = mask
                best_right_mask = prefix_masks[pos]

    # Reconstruct selected item indices
    items = []

    for j in range(len(left_weights)):
        if (best_left_mask >> j) & 1:
            items.append(j)

    for j in range(len(right_weights)):
        if (best_right_mask >> j) & 1:
            items.append(mid + j)

    return best_value, items
