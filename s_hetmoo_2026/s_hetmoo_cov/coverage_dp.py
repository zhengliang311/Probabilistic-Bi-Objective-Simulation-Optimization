"""Coverage utilities and exact strict-antichain optimization in two dimensions.

Coordinates have reference corner (1, 1). No lower clipping is applied.
Site IDs in public solutions and deletion queries refer to the input archive.
"""

from dataclasses import dataclass
from fractions import Fraction

import numpy as np


@dataclass(frozen=True)
class RealizedUtilityBreakdown:
    h_all: float
    h_pos: float
    b_excl: float
    b_ge2: float
    u_cov: float | Fraction
    redundancy_bonus: float | Fraction
    u_excl: float


@dataclass(frozen=True)
class CoverageSolution:
    value: float
    indices: np.ndarray
    deletion_values: np.ndarray


@dataclass(frozen=True)
class NeutralL2Solution:
    value: float
    indices: np.ndarray


def _inputs(f_norm, data, beta_risk, dtype=float):
    beta = float(beta_risk)
    if not np.isfinite(beta) or not 0. < beta <= 1.:
        raise ValueError("beta_risk must lie in (0, 1]")
    f = np.asarray(f_norm, dtype=float).reshape(-1, 2)
    values = np.asarray(data, dtype=dtype)
    if values.shape != (len(f),):
        raise ValueError("Expected one entry per site")
    return f, values, beta


def _grid(f):
    """The lower-left corner of each rectangle starts a suffix on both axes."""
    x, i = np.unique(f[:, 0], return_inverse=True)
    y, j = np.unique(f[:, 1], return_inverse=True)
    areas = np.outer(np.diff(x, append=1.), np.diff(y, append=1.))
    return i, j, areas


def _union_area(f):
    """Coalesce equal-height strips before taking the area dot product."""
    x, y = f.T
    order = np.lexsort((y, x))
    records = order[np.diff(np.minimum.accumulate(y[order]), prepend=np.inf) < 0]
    return np.diff(x[records], append=1.) @ (1. - y[records])


def realized_utilities(f_norm, feasible, beta_risk=0.25):
    """Partition the union into successful, one-failure and shared-failure cells.

    Use the same deletion-area summation order as the historical score. Even
    sub-ulp area differences can be amplified by the failure price at small
    beta. Shared failures are measured directly, independent of those sums.
    """
    f, ok, beta = _inputs(f_norm, feasible, beta_risk, bool)
    keep = np.all(f < 1., axis=1)
    f, ok = f[keep], ok[keep]
    h_all, h_pos = _union_area(f), _union_area(f[ok])
    b_excl = sum(h_all - _union_area(np.delete(f, k, axis=0)) for k in np.flatnonzero(~ok))
    i, j, area = _grid(f)
    count = np.zeros(area.shape, dtype=np.int64)
    success = np.zeros(area.shape, dtype=bool)
    np.add.at(count, (i, j), 1)
    success[i[ok], j[ok]] = True
    for axis in (0, 1):
        np.add.accumulate(count, axis=axis, out=count)
        np.logical_or.accumulate(success, axis=axis, out=success)
    b_ge2 = float(area[(count >= 2) & ~success].sum())
    penalty = (1. - beta) / beta
    u_excl = float(h_pos - penalty * b_excl)
    u_cov = float((h_pos - (1. - beta) * h_all) / beta)
    bonus = float(penalty * b_ge2)
    # At small beta, assign the rounding residual to the bonus. Recomputing
    # coverage from deletion areas here would break ties between equal unions.
    if abs((u_cov + bonus) - u_excl) > 1e-14:
        u_cov = Fraction(u_cov)
        bonus = Fraction(u_excl) - u_cov
    return RealizedUtilityBreakdown(float(h_all), float(h_pos), float(b_excl),
                                    b_ge2, u_cov, bonus, u_excl)


def evaluate_sharp_w(f_norm, p, indices, beta_risk=0.25):
    """Integrate maximum density for any fixed report, including negative q."""
    f, p, beta = _inputs(f_norm, p, beta_risk)
    ids = np.asarray(list(indices), dtype=np.intp)
    ids = ids[np.all(f[ids] < 1., axis=1)]
    i, j, area = _grid(f[ids])
    density = np.full(area.shape, -np.inf)
    np.maximum.at(density, (i, j), (p[ids] - (1. - beta)) / beta)
    for axis in (0, 1):
        np.maximum.accumulate(density, axis=axis, out=density)
    density[density == -np.inf] = 0.  # uncovered only
    return float((area * density).sum())


def _archive(f, p, beta):
    ids = np.flatnonzero((p >= 1. - beta) & np.all(f < 1., axis=1))
    ids = ids[np.lexsort((ids, -p[ids], -f[ids, 1], f[ids, 0]))]
    x = np.r_[-np.inf, f[ids, 0], 1.]
    y = np.r_[1., f[ids, 1], -np.inf]
    q = np.r_[0., (p[ids] - (1. - beta)) / beta, 0.]
    return ids, x, y, q


def _scalar(x, y, q):
    """Reference recurrence retaining Python integer arithmetic on scaled data."""
    n = len(x)
    inside = [[0] * n for _ in range(n)]
    pivot = [[0] * n for _ in range(n)]
    outside = [[None] * n for _ in range(n)]
    outside[0][-1] = 0

    def splits(a, b):
        for k in range(a + 1, b):
            if x[a] < x[k] < x[b] and y[a] > y[k] > y[b]:
                yield k, q[k] * (x[b] - x[k]) * (y[a] - y[k])

    for gap in range(2, n):
        for a in range(n - gap):
            b = a + gap
            for k, w in splits(a, b):
                score = inside[a][k] + w + inside[k][b]
                if score > inside[a][b]:
                    inside[a][b], pivot[a][b] = score, k

    for gap in range(n - 1, 1, -1):
        for a in range(n - gap):
            b = a + gap
            if outside[a][b] is None:
                continue
            for k, w in splits(a, b):
                base = outside[a][b] + w
                outside[a][k] = max(outside[a][k] or 0, base + inside[k][b])
                outside[k][b] = max(outside[k][b] or 0, base + inside[a][k])

    deleted = tuple(max(outside[a][b] for a in range(r) for b in range(r + 1, n)
                        if outside[a][b] is not None) for r in range(1, n - 1))
    return inside[0][-1], deleted, pivot


def coverage_and_deletions(xs, ys, q, ref=(10, 10)):
    """Scaled scalar oracle for sorted, eligible sites in the integer fixtures."""
    x = [-np.inf, *xs, ref[0]]
    y = [ref[1], *ys, -np.inf]
    value, deleted, _ = _scalar(x, y, [0, *q, 0])
    return value, deleted


def _solution(ids, n, value, deleted, pivot):
    chosen = []
    stack = [(0, len(ids) + 1)]
    while stack:
        a, b = stack.pop()
        k = pivot[a][b]
        if k:
            chosen.append(k - 1)
            stack.extend(((a, k), (k, b)))
    deletions = np.full(n, value, dtype=float)
    deletions[ids] = deleted
    return CoverageSolution(float(value), ids[sorted(chosen)], deletions)


def solve_coverage_cubic_ref(f_norm, p, beta_risk=0.25):
    """Scalar reference optimum, witness and all single-site deletions."""
    f, p, beta = _inputs(f_norm, p, beta_risk)
    ids, x, y, q = _archive(f, p, beta)
    return _solution(ids, len(f), *_scalar(x.tolist(), y.tolist(), q.tolist()))


def solve_coverage_all_deletions(f_norm, p, beta_risk=0.25):
    """Inside/outside interval DP in O(m³) operations and O(m²) storage.

    A pivot can claim its rectangle at its own density. A maximum-weight
    pivot attains the true maximum there, with disjoint left and lower
    subproblems. Outside scores leave the specified interval empty.
    """
    f, p, beta = _inputs(f_norm, p, beta_risk)
    ids, x, y, q = _archive(f, p, beta)
    n = len(x)
    before = (x[:, None] < x) & (y[:, None] > y)
    inside = np.zeros((n, n))
    pivot = np.zeros((n, n), dtype=np.intp)
    outside = np.full((n, n), -np.inf)
    outside[0, -1] = 0.
    order = np.arange(n)
    # Factor pivot contributions into an (a,k) height and a (k,b)
    # weighted width. The unused sentinel coordinates are infinite.
    height = np.zeros_like(inside)
    width = np.zeros_like(inside)
    height[:-1, :-1] = y[:-1, None] - y[:-1]
    width[1:, 1:] = q[1:, None] * (x[1:] - x[1:, None])

    def children(table, gap):
        """Views of table[a,k] and table[k,b] without gathers or scatters.

        Row a has b=a+gap. Column r has k=a+1+r. Advancing a therefore
        moves diagonally in both views, while advancing r moves along
        one axis. Each view contains distinct entries from the table.
        """
        shape = (n - gap, gap - 1)
        row, col = table.strides
        left = np.ndarray(shape, table.dtype, buffer=table, offset=col,
                          strides=(row + col, col))  # starts at (0,1)
        right = np.ndarray(shape, table.dtype, buffer=table, offset=row + gap * col,
                           strides=(row + col, row))  # starts at (1,gap)
        return left, right

    def layer(gap):
        ok_left, ok_right = children(before, gap)
        w = children(height, gap)[0] * children(width, gap)[1]
        w[~(ok_left & ok_right)] = -np.inf
        return order[:-gap], w, *children(inside, gap)

    for gap in range(2, n):
        rows, w, left, right = layer(gap)
        scores = left + w + right
        choice = scores.argmax(axis=1)
        best = scores[rows, choice]
        inside[rows, rows + gap] = np.maximum(0., best)
        pivot[rows, rows + gap] = np.where(best > 0., rows + choice + 1, 0)

    for gap in range(n - 1, 1, -1):
        rows, w, left, right = layer(gap)
        base = outside[rows, rows + gap, None] + w
        out_left, out_right = children(outside, gap)
        np.maximum(out_left, base + right, out=out_left)
        np.maximum(out_right, base + left, out=out_right)

    # Deleting r is equivalent to leaving some (a,b) with a < r < b
    # empty. A prefix along a and suffix along b give all such maxima.
    np.maximum.accumulate(outside, axis=0, out=outside)
    rev = outside[:, ::-1]
    np.maximum.accumulate(rev, axis=1, out=rev)
    return _solution(ids, len(f), inside[0, -1], outside.diagonal(2), pivot)


def forbid_pair_value(sol, i, j):
    """Best report omitting at least one of the two sites."""
    return float(max(sol.deletion_values[i], sol.deletion_values[j]))


def evaluate_neutral_l2(f_norm, p, indices, beta_risk=0.25):
    """Reprice an existing strict antichain using its last two witnesses."""
    f, p, beta = _inputs(f_norm, p, beta_risk)
    ids = np.asarray(list(indices), dtype=np.intp)
    ids = ids[np.all(f[ids] < 1., axis=1)]
    if not len(ids):
        return 0.
    ids = ids[np.argsort(f[ids, 0])]
    x, y = f[ids].T
    q = (p[ids] - (1. - beta)) / beta
    prev_y = np.r_[1., y[:-1]]
    density = (prev_y - y) * q + (1. - prev_y) * np.maximum(np.r_[0., q[:-1]], q)
    return float((np.diff(x, append=1.) * density).sum())


def solve_neutral_l2(f_norm, p, beta_risk=0.25):
    """Optimize neutral two-cover pricing over all strict triples i, j, k.

    D[j,k] stores the best prefix ending in j up to the next x-coordinate
    x[k]. The strip at j therefore depends on its immediate predecessor i.
    """
    f, p, beta = _inputs(f_norm, p, beta_risk)
    ids, x, y, q = _archive(f, p, beta)
    n = len(x)
    before = (x[:, None] < x) & (y[:, None] > y)
    d = np.zeros((n, n))
    prev = np.zeros((n, n), dtype=np.intp)
    for j in range(1, n - 1):
        i = np.flatnonzero(before[:, j])
        k = np.flatnonzero(before[j])
        slope = (y[i] - y[j]) * q[j] + (1. - y[i]) * np.maximum(q[i], q[j])
        scores = d[i, j] + (x[k] - x[j])[:, None] * slope
        best = scores.argmax(axis=1)
        d[j, k] = scores[np.arange(len(k)), best]
        prev[j, k] = i[best]

    j = d[:, -1].argmax()
    value = float(d[j, -1])
    path = []
    k = n - 1
    while j:
        path.append(j - 1)
        j, k = prev[j, k], j
    return NeutralL2Solution(value, ids[path[::-1]])
