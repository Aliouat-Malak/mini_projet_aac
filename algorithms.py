"""Registry: algorithm name -> function f(weights, values, W) -> (best_value, items).
To add a new algorithm: create its file (dp.py, greedy.py ...) and register it here."""
from brute_force import brute_force
from backtracking import backtracking
from divide_conquer import divide_conquer
from greedy import greedy
from dynamic_programming import dynamic_programming
from dp_numpy import dp_numpy

ALGORITHMS = {
    "brute_force": brute_force,
    "backtracking": backtracking,
    "divide_conquer": divide_conquer,
    "greedy": greedy,
    "dynamic_programming": dynamic_programming,
    "dp_numpy": dp_numpy,
}
