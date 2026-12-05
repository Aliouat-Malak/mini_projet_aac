"""Hard level: vectorised 0/1 Knapsack DP (NumPy, bit-packed decision table).

Same recurrence as dynamic_programming.py:
    K(i, c) = max(K(i-1, c), K(i-1, c - w_i) + v_i)
but each row update (all capacities c at once) is one NumPy vector operation,
and the decision table take[i][c] is stored as 1 bit instead of a Python bool
object (8 bytes per list slot). Time is still Theta(n*W) - it is still
pseudo-polynomial - but the constant factor is ~100x smaller.

Memory estimate (bytes): 2*(W+1)*4 (dp + temp) + (W+1) (mask) + n*(W+1)/8 (take).
If it exceeds KNAPSACK_MEM_LIMIT_MB we raise MemoryError -> status MEMOUT.
"""
import os

import numpy as np


def estimate_bytes(n, W, itemsize=4):
    return 2 * (W + 1) * itemsize + (W + 1) + n * ((W + 1 + 7) // 8)


def dp_numpy(weights, values, W):
    n = len(weights)
    dtype = np.int32 if sum(values) < 2**31 - 1 else np.int64
    limit_mb = float(os.environ.get("KNAPSACK_MEM_LIMIT_MB", "0") or 0)
    need = estimate_bytes(n, W, np.dtype(dtype).itemsize)
    if limit_mb and need > limit_mb * 1024 * 1024:
        raise MemoryError(f"DP table needs {need / 2**20:.0f} MB")

    dp = np.zeros(W + 1, dtype=dtype)
    tmp = np.empty(W + 1, dtype=dtype)
    take = []                                   # one packed bit row per item
    for i in range(n):
        w, v = weights[i], values[i]
        if w > W:                               # item never fits
            take.append(None)
            continue
        m = W + 1 - w                           # capacities c = w..W
        cand = tmp[:m]
        np.add(dp[:m], v, out=cand)             # K(i-1, c-w) + v  (copy first)
        mask = cand > dp[w:]                    # take item i at capacity c ?
        np.maximum(dp[w:], cand, out=dp[w:])    # K(i, c)
        take.append((w, np.packbits(mask)))

    items, c = [], W                            # backtrack the decisions
    for i in range(n - 1, -1, -1):
        row = take[i]
        if row is None:
            continue
        w, bits = row
        if c >= w:
            k = c - w                           # index inside the row
            if (bits[k >> 3] >> (7 - (k & 7))) & 1:
                items.append(i)
                c -= w
    items.reverse()
    return int(dp[W]), items
