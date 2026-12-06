"""Backtracking (DFS) for 0/1 Knapsack.

Recursion with the running weight and value; the current choice is an integer
bitmask passed as an argument (no list is ever copied). The only pruning is
infeasibility: the "take item i" branch is opened only if the item still fits.
Returns (best_value, chosen_items).
"""
import sys


def backtracking(weights, values, capacity):
    n = len(weights)
    sys.setrecursionlimit(max(1000, n + 100))
    best_value = 0
    best_mask = 0

    def search(i, cur_weight, cur_value, mask):
        nonlocal best_value, best_mask
        if i == n:
            if cur_value > best_value:
                best_value = cur_value
                best_mask = mask              # an int: O(1) to store, no copy
            return
        # Case 1: do not take item i
        search(i + 1, cur_weight, cur_value, mask)
        # Case 2: take item i, only if the capacity is not exceeded
        new_weight = cur_weight + weights[i]
        if new_weight <= capacity:
            search(i + 1, new_weight, cur_value + values[i], mask | (1 << i))

    search(0, 0, 0, 0)
    items = [j for j in range(n) if (best_mask >> j) & 1]
    return best_value, items
