
def backtracking(weights, values, capacity):
    n = len(weights)

    best = 0
    best_items = []
    items = []

    def search(i, cur_weight, cur_value):

        nonlocal best, best_items

        if i == n:
            if cur_value > best:
                best = cur_value
                best_items = items.copy()
            return

        # Case 1: Do not take item i
        search(i + 1, cur_weight, cur_value)

        # Case 2: Take item i
        if cur_weight + weights[i] <= capacity:
            items.append(i)

            search(
                i + 1,
                cur_weight + weights[i],
                cur_value + values[i]
            )

            items.pop()

    search(0, 0, 0)

    return best, best_items
