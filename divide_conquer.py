"""Divide & conquer (meet in the middle) for 0/1 Knapsack.

1. Split the items in two halves.
2. Generate the subset sums of each half INCREMENTALLY: start from the empty
   subset and, for every item, add a copy of the current list shifted by
   (w_i, v_i). Each new subset costs O(1). Subsets heavier than W are dropped.
3. Sort the right half by weight and REMOVE DOMINATED PAIRS (a pair is
   dominated if another one is lighter or equal and at least as valuable).
   What is left has strictly increasing weight AND value.
4. Combine with TWO POINTERS: left subsets in increasing weight, a pointer
   that moves down the right list while the right weight does not fit.
Time O(n * 2^(n/2)), memory O(2^(n/2)). Returns (best_value, chosen_items).
"""


def _subset_sums(weights, values, offset, W):
    """All subsets of one half with weight <= W, as 3 parallel lists."""
    sw, sv, sm = [0], [0], [0]
    for j in range(len(weights)):
        w, v, bit = weights[j], values[j], 1 << (offset + j)
        for k in range(len(sw)):              # only the subsets built so far
            nw = sw[k] + w
            if nw <= W:
                sw.append(nw)
                sv.append(sv[k] + v)
                sm.append(sm[k] | bit)
    return sw, sv, sm


def divide_conquer(weights, values, capacity):
    n = len(weights)
    mid = n // 2
    lw, lv, lm = _subset_sums(weights[:mid], values[:mid], 0, capacity)
    rw, rv, rm = _subset_sums(weights[mid:], values[mid:], mid, capacity)

    # sort the right half by weight (heavier-equal first by value desc)
    order = sorted(range(len(rw)), key=lambda k: (rw[k], -rv[k]))
    pw, pv, pm = [], [], []                   # non-dominated pairs
    for k in order:
        if not pv or rv[k] > pv[-1]:          # strictly better value
            if pw and rw[k] == pw[-1]:        # same weight, better value
                pw.pop(); pv.pop(); pm.pop()
            pw.append(rw[k]); pv.append(rv[k]); pm.append(rm[k])
    del rw, rv, rm, order

    # two pointers: left in increasing weight, j moves down the right list
    best_value, best_mask = 0, 0
    j = len(pw) - 1
    for k in sorted(range(len(lw)), key=lambda k: lw[k]):
        rest = capacity - lw[k]
        while j >= 0 and pw[j] > rest:
            j -= 1
        if j < 0:
            break                              # heavier left subsets fit nothing
        total = lv[k] + pv[j]
        if total > best_value:
            best_value, best_mask = total, lm[k] | pm[j]

    items = [i for i in range(n) if (best_mask >> i) & 1]
    return best_value, items
