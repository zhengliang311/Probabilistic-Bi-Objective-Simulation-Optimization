"""Exact integer experiment for the proposed clone-invariant coverage utility.

Scope
-----
This is an independent research check, not the frozen v8 scoring rule.
For fixed in-box rectangles R_i ending at one reference corner and feasibility
indicators F_i, put H_ok = |union_{i : F_i} R_i| and H_all = |union_i R_i|.
For 0 < beta <= 1 define U_cov = (H_ok - (1-beta) H_all) / beta.
The sharp worst expectation over joint laws with the given marginals p_i
assigns max_{i covering a point} q_i to each covered point, where
q_i = (p_i - (1-beta)) / beta. One common Uniform(0,1) with F_i = [U <= p_i]
attains the pointwise lower bound simultaneously. An uncovered point earns 0.

We optimize that robust criterion over STRICT geometric antichains of eligible
sites, with fixed coordinates. Inputs here are integers after a common scaling.
No benchmark files, simulations or external packages are used. Run directly
with Python 3.10+ and assertions enabled.
"""
from itertools import combinations, product


def coverage_and_deletions(xs, ys, q, ref=(10, 10)):
    """Exact optimum and every one-index deletion value in sorted input order.

    Input sites are sorted by nondecreasing x. Tied coordinates are allowed,
    but a valid pair of consecutive selected sites must be strictly ordered.
    Sites must already be eligible, with q >= 0. The units of the outputs are
    the product of the integer coordinate and score units. The implementation
    uses O(n^3) arithmetic and O(n^2) entries, without storing transition lists.
    """
    n = len(xs)
    assert n == len(ys) == len(q)
    assert all(x < ref[0] for x in xs) and all(y < ref[1] for y in ys)
    assert all(v >= 0 for v in q)
    assert all(a <= b for a, b in zip(xs, xs[1:]))
    end = n + 1
    x = [min(xs, default=ref[0]) - 1, *xs, ref[0]]
    y = [ref[1], *ys, min(ys, default=ref[1]) - 1]
    weight = [0, *q, 0]
    intervals = [
        (a, a + length)
        for length in range(1, end + 1)
        for a in range(end + 1 - length)
        if x[a] < x[a + length] and y[a] > y[a + length]
    ]
    inside = {}

    def splits(a, b):
        for k in range(a + 1, b):
            if x[a] < x[k] < x[b] and y[a] > y[k] > y[b]:
                yield k, weight[k] * (x[b] - x[k]) * (y[a] - y[k])

    # Assign the rectangle of pivot k to k. Any pivot assignment is a
    # lower value for its report. Choosing a maximum-weight selected pivot
    # at every interval attains the true max density on all covered points.
    # Residual rectangles to the left and below have disjoint interiors.
    for a, b in intervals:
        best = 0  # empty interval is a valid report
        for k, contribution in splits(a, b):
            value = inside[a, k] + contribution + inside[k, b]
            best = max(best, value)
        inside[a, b] = best

    # outside[a,b] = best score of a decomposition with the open interval
    # (a,b) left blank. When propagating to a child, add pivot and sibling.
    outside = {(0, end): 0}
    for a, b in reversed(intervals):
        if (a, b) not in outside:
            continue
        for k, contribution in splits(a, b):
            base = outside[a, b] + contribution
            outside[a, k] = max(outside.get((a, k), 0), base + inside[k, b])
            outside[k, b] = max(outside.get((k, b), 0), base + inside[a, k])

    # Every binary decomposition of an antichain omitting r has one empty
    # leaf (a,b) with a < r < b. Conversely, this empty leaf excludes r.
    deleted = tuple(
        max(value for (a, b), value in outside.items() if a < r < b)
        for r in range(1, end)
    )
    return inside[0, end], deleted


def exhaustive_reports(xs, ys, ref=(10, 10)):
    """Generate every legal report. Build a disjoint grid for each report."""
    for size in range(len(xs) + 1):
        for path in combinations(range(len(xs)), size):
            if not all(xs[i] < xs[j] and ys[i] > ys[j] for i, j in zip(path, path[1:])):
                continue
            x_edges = sorted({ref[0], *(xs[i] for i in path)})
            y_edges = sorted({ref[1], *(ys[i] for i in path)})
            cells = []
            for x0, x1 in zip(x_edges, x_edges[1:]):
                for y0, y1 in zip(y_edges, y_edges[1:]):
                    cover = tuple(i for i in path if xs[i] <= x0 and ys[i] <= y0)
                    if cover:
                        cells.append(((x1 - x0) * (y1 - y0), cover))
            yield path, cells


def verify():
    """Compare all DP outputs to pointwise maxima integrated over grid cells."""
    if not __debug__:
        raise RuntimeError("Run without Python's -O or -OO options.")
    assert coverage_and_deletions([], [], []) == (0, ())
    assert coverage_and_deletions([2], [2], [5]) == (320, (0,))
    # A coordinate duplicate cannot enter a strict antichain with its twin.
    assert coverage_and_deletions([2, 2], [2, 2], [5, 5]) == (320, (320, 320))
    fixtures = [
        ((1, 2, 3, 4, 5, 6), (7, 6, 5, 4, 3, 2)),
        ((1, 2, 3, 4, 5, 6), (3, 7, 2, 6, 5, 1)),
        ((1, 2, 2, 4, 4, 6), (6, 6, 2, 7, 4, 4)),
    ]
    n_archives = n_paths = n_queries = 0
    for xs, ys in fixtures:
        reports = list(exhaustive_reports(xs, ys))
        for q in product((0, 3, 5), repeat=len(xs)):  # q scaled by 5
            full, deletion = coverage_and_deletions(xs, ys, q)
            values = {
                path: sum(area * max(q[i] for i in cover) for area, cover in cells)
                for path, cells in reports
            }
            assert full == max(values.values()), (xs, ys, q, full, values)
            for r, result in enumerate(deletion):
                oracle = max(v for path, v in values.items() if r not in path)
                assert result == oracle, (xs, ys, q, r, result, oracle)
                assert result <= full
                n_queries += 1
            n_archives += 1
            n_paths += len(reports)
    assert (n_archives, n_paths, n_queries) == (2187, 73629, 13122)
    print(f"PASS | {n_archives} integer archives | {n_paths} legal reports | "
          f"{n_queries} single-site deletions")


if __name__ == "__main__":
    verify()
