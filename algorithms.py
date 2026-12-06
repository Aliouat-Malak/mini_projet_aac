"""Registry: algorithm name -> function f(weights, values, W) -> (best_value, items).
items is None for dynamic_prog (value-only, O(W) memory)."""
from brute_force import brute_force
from backtracking import backtracking
from divide_conquer import divide_conquer
from greedy import greedy, greedy_best_item
from dynamic_programming import dynamic_prog, dynamic_prog_items

ALGORITHMS = {
    "brute_force": brute_force,
    "backtracking": backtracking,
    "divide_conquer": divide_conquer,
    "greedy": greedy,
    "greedy_best_item": greedy_best_item,
    "dynamic_prog": dynamic_prog,
    "dynamic_prog_items": dynamic_prog_items,
}

EXACT = ["brute_force", "backtracking", "divide_conquer", "dynamic_prog", "dynamic_prog_items"]
