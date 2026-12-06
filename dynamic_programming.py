"""Dynamic programming for 0/1 Knapsack: K(i,c) = max(K(i-1,c), K(i-1,c-w_i)+v_i).

dynamic_prog       : 1-D array dp[0..W] iterated from W down to w_i.
                     O(nW) time, O(W) memory, returns the optimal VALUE only
                     (chosen_items = None: the 1-D array forgets the decisions).
dynamic_prog_items : same loop + a BITSET of decisions (one bit per (i, c))
                     to reconstruct the chosen items.
                     O(nW) time, O(W + nW/8 bytes) memory.
Both raise MemoryError (-> MEMOUT) if the table cannot fit the memory guard.
"""
import os
from array import array


def _limit_bytes():
    mb = float(os.environ.get("KNAPSACK_MEM_LIMIT_MB", "0") or 0)
    return mb * 1024 * 1024


def memory_needed(n, W, items=False):
    """Bytes of the DP tables (8-byte int per capacity, + n*(W+1) bits)."""
    need = 8 * (W + 1)
    if items:
        need += n * ((W >> 3) + 1)
    return need


def _check(n, W, items):
    need = memory_needed(n, W, items)
    lim = _limit_bytes()
    if lim and need > lim:
        raise MemoryError(f"DP table needs {need / 2**20:.0f} MB")


def dynamic_prog(weights, values, W):
    _check(len(weights), W, False)
    dp = array("q", [0]) * (W + 1)       # dp[c] = K(i, c), one row only
    for i in range(len(weights)):
        w, v = weights[i], values[i]
        for c in range(W, w - 1, -1):         # downwards: dp[c-w] is row i-1
            cand = dp[c - w] + v
            if cand > dp[c]:
                dp[c] = cand
    return dp[W], None


def dynamic_prog_items(weights, values, W):
    n = len(weights)
    _check(n, W, True)
    dp = array("q", [0]) * (W + 1)
    take = []                                  # take[i] = bitset over c
    for i in range(n):
        w, v = weights[i], values[i]
        bits = bytearray((W >> 3) + 1)
        for c in range(W, w - 1, -1):
            cand = dp[c - w] + v
            if cand > dp[c]:
                dp[c] = cand
                bits[c >> 3] |= 1 << (c & 7)   # item i taken at capacity c
        take.append(bits)
    items, c = [], W                           # walk the decisions backwards
    for i in range(n - 1, -1, -1):
        if (take[i][c >> 3] >> (c & 7)) & 1:
            items.append(i)
            c -= weights[i]
    items.reverse()
    return dp[W], items
