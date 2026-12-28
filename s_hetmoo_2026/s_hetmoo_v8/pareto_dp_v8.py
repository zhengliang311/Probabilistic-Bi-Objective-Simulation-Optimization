"""Exact two-cover report optimization on strict paid antichains (Theorem 2)."""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RobustParetoSolution:
    """All paths and all deletion queries use original site IDs."""

    indices: np.ndarray
    eligible: np.ndarray
    lower: float
    upper: float
    worst_returned: float
    deletion_values: np.ndarray
    upper_indices: np.ndarray
    deletion_paths: tuple[tuple[int, ...], ...]


def _hull(slopes, intercepts, queries):
    """Maximize affine lines at arbitrary queries, returning local argmax IDs."""
    # All queries are nonnegative. With decreasing slopes a line must
    # improve the intercept to be useful, including for duplicate slopes.
    order = np.lexsort((-intercepts, -slopes))
    heights = intercepts[order]
    keep = np.empty(len(order), dtype=bool)
    keep[0] = True
    keep[1:] = heights[1:] > np.maximum.accumulate(heights[:-1])
    active = order[keep][::-1]
    if len(active) == 1:
        i = active[0]
        return slopes[i] * queries + intercepts[i], np.full(len(queries), i, dtype=int)
    a, b = slopes[active].tolist(), intercepts[active].tolist()
    lines, breaks = [], []
    for i in range(len(a)):
        while lines:
            last = lines[-1]
            cross = (b[last] - b[i]) / (a[i] - a[last])
            if cross > breaks[-1]:
                break
            lines.pop()
            breaks.pop()
        breaks.append(cross if lines else -np.inf)
        lines.append(i)
    winners = active[np.asarray(lines)[np.searchsorted(breaks, queries, side="right") - 1]]
    return slopes[winners] * queries + intercepts[winners], winners


def _direct(slopes, intercepts, queries):
    """Cubic oracle transition, explicitly evaluate every valid triple."""
    values = queries[:, None] * slopes + intercepts
    ids = values.argmax(axis=1)
    return values[np.arange(len(ids)), ids], ids


def _live_edges(x, y, prob, q, chain):
    """O(m²) deletion-safe elimination before the two DP sweeps.

    Write h=1-y. If i≺r≺j, p_r>=p_i and (h_r-h_i)q_r > h_i(1-p_r),
    inserting r raises the density on [x_r,x_j) from at most h_i to
    strictly above h_i. On the next strip B(r,j) >= B(i,j), since
    max(p_r,p_j) >= max(p_i,p_j) >= q_j. The upper DP satisfies the
    same inequalities with the maxima replaced by 1. Two such r suffice
    to exclude edge (i,j) even when any single site is unavailable.
    """
    end = len(x) - 1
    h = 1. - y
    # The strict inequality is h_i < h_r q_r/(1-p_r+q_r).
    # Keep near equalities in the graph.
    limit = h[:-1] * q[:-1] / (1. - prob[:-1] + q[:-1])
    good = ((h[:-1, None] < limit - 1.e-12 * np.maximum(1., limit))
            & (prob[:-1, None] <= prob[:-1]))
    if chain:
        # Both coordinates are strictly ordered. The second qualifying
        # vertex is the final possible right endpoint in each row.
        rows = np.arange(end)
        good[rows, good.argmax(axis=1)] = False
        stop = good.argmax(axis=1)
        stop[stop == 0] = end
        counts = stop - rows
        i = np.repeat(rows, counts)
        j = np.arange(len(i)) - (counts.cumsum() - counts)[i] + i + 1
        return i, j

    # Subtraction from 1 can round distinct y's to the same height.
    # Exclude (i,j) only if the second largest qualifying y before x_j
    # is strictly greater than y_j. Exclude equal-x blocks.
    ordered = (x[:-1, None] < x[1:]) & (y[:-1, None] > y[1:])
    good[:, 1:] &= ordered[:, :-1]
    second = np.where(good, y[:-1], -np.inf)
    first = np.maximum.accumulate(second, axis=1)
    np.minimum(second[:, 1:], first[:, :-1], out=second[:, 1:])
    np.maximum.accumulate(second, axis=1, out=second)
    if np.any(x[1:] == x[:-1]):
        second = second[:, x.searchsorted(x[1:]) - 1]
    live = ordered & (y[1:] >= second)
    i, j = live.nonzero()
    return i, j + 1


def _active_sites(x, y, p, q):
    """Upper bound each path through a site by ordinary union area.

    A path through j misses the part of that union to its left at greater
    height than h_j. Compare against a feasible lower witness for *every*
    single deletion. Only the deleted strip and its successor change.
    """
    envelope = np.minimum.accumulate(y)
    records = np.flatnonzero(envelope < np.r_[1., envelope[:-1]])
    # Only the last height record in each equal-x block is on the front.
    front = records[np.r_[x[records[1:]] != x[records[:-1]], True]]
    w = np.diff(x[front], append=1.)
    fy, fp, fq = y[front], p[front], q[front]
    py, pp = np.r_[1., fy[:-1]], np.r_[0., fp[:-1]]
    density = (py - fy) * fq + (1. - py) * np.maximum(pp, fp)
    loss = w * (density - np.r_[0., density[:-1]])
    bridge = (py[:-1] - fy[1:]) * fq[1:] + (1. - py[:-1]) * np.maximum(pp[:-1], fp[1:])
    loss[:-1] += w[1:] * (density[1:] - bridge)
    floor = density @ w - loss.max(initial=0.)
    left = np.r_[0., np.cumsum((1. - envelope) * np.diff(x, append=1.))]
    a = np.searchsorted(-envelope, -y)
    missed = left[:-1] - left[a] - (x - x[a]) * (1. - y)
    return left[-1] - missed + 1.e-12 * max(1., left[-1]) >= floor


def _sparse_solution(ids, x, y, prob, beta, n):
    """Solve on compact edge IDs. Small transitions evaluate the full
    envelope directly. Wide ones retain the O(m² log m) hull bound.
    """
    end = len(ids) + 1
    q = (prob - (1. - beta)) / beta
    q[0] = q[-1] = 0.
    chain = (x[1:] > x[:-1]).all() and (y[1:] < y[:-1]).all()
    eligible = ids
    # Chains have no area to exclude. For small graphs the bound costs
    # more than the sweeps it saves. Preserve the full eligibility list.
    if not chain and len(ids) >= 64:
        active = _active_sites(x[1:-1], y[1:-1], prob[1:-1], q[1:-1])
        if not active.all():
            ids = ids[active]
            keep = np.r_[True, active, True]
            x, y, prob, q = x[keep], y[keep], prob[keep], q[keep]
            end = len(ids) + 1
    i, j = _live_edges(x, y, prob, q, chain)
    # Edges are stored in outgoing order. At each j only the incoming
    # edge IDs need a gather. The terminal vertex has no density.
    out = np.bincount(i, minlength=end).cumsum().tolist()
    inc = np.bincount(j, minlength=end+1).cumsum().tolist()
    width = x[j] - x[i]
    last = j == end
    exclusive = (y[i] - np.where(last, 1., y[j])) * q[j]
    b = exclusive + (1. - y[i]) * np.maximum(prob[i], prob[j])
    b[last] = 0.
    # Preserve ascending predecessor IDs on tied direct transitions,
    # including zero-density strips, as in the complete graph oracle.
    order = j.argsort(kind="stable")
    D = np.empty_like(b)
    D[:out[0]] = 0.
    H = np.empty_like(D)
    H[last] = 0.
    prev = np.empty_like(i)
    after = np.empty_like(i)
    cutoff = 64
    columns = []
    for a in range(1, end):
        z = order[inc[a-1]:inc[a]]
        k = slice(out[a-1], out[a])
        w, slope = width[k], b[z]
        columns.append((z, k, w, slope))
        if min(len(z), len(w)) <= cutoff:
            vals = w[:, None] * slope + D[z]
            prev[k] = z[vals.argmax(axis=1)]
            D[k] = vals.max(axis=1)
        else:
            D[k], who = _hull(slope, D[z], w)
            prev[k] = z[who]

    for z, k, w, slope in reversed(columns):
        if min(len(z), len(w)) <= cutoff:
            vals = w * slope[:, None] + H[k]
            after[z] = k.start + vals.argmax(axis=1)
            H[z] = vals.max(axis=1)
        else:
            H[z], who = _hull(w, H[k], slope)
            after[z] = k.start + who

    def best_edges(values, parent):
        terminal = order[inc[end-1]:]
        a = terminal[values[terminal].argmax()]
        path = [a]
        while i[a]:
            a = parent[a]
            path.append(a)
        path.reverse()
        return path

    path = best_edges(D, prev)
    value = float(D[path[-1]])
    best = j[path[:-1]]
    indices = ids[best-1]
    if chain and np.all(q[1:end] > 0.):
        # Inserting any missing vertex increases its own upper strip and
        # never reduces the next. Hence the full chain is optimal.
        density = (y[:end-1] - y[1:end]) * q[1:end] + (1. - y[:end-1])
        upper = float(np.cumsum(density * (x[2:] - x[1:end]))[-1])
        upper_indices = ids.copy()
    else:
        ub = exclusive + (1. - y[i])
        up = np.empty_like(D)
        up[:out[0]] = 0.
        back = np.empty_like(i)
        for z, k, w, _ in columns:
            if min(len(z), len(w)) <= cutoff:
                vals = w[:, None] * ub[z] + up[z]
                back[k] = z[vals.argmax(axis=1)]
                up[k] = vals.max(axis=1)
            else:
                up[k], who = _hull(ub[z], up[z], w)
                back[k] = z[who]
        high = best_edges(up, back)
        upper = float(up[high[-1]])
        upper_indices = ids[j[high[:-1]]-1]

    # Sweep only deletions on the best path. A rank per edge turns
    # grouped interval maxima into vectorized integer updates. Ties
    # prefer the first right endpoint, then the first left endpoint.
    pair = D + H
    sorted_edges = np.lexsort((-i, -j, pair))
    rank = np.empty_like(i)
    rank[sorted_edges] = np.arange(len(i))
    active = np.full(end+1, -1)
    full = tuple(indices.tolist())
    witnesses = [full] * n
    deletions = np.full(n, value)
    prefix = {edge: full[:a] for a, edge in enumerate(path)}
    suffix = {path[-1]: ()}
    for a in reversed(path[:-1]):
        if after[a] in suffix:
            suffix[a] = (int(ids[j[a]-1]),) + suffix[after[a]]
    start = 0
    for r in best:
        block = slice(start, out[r-1])
        start = out[r-1]
        np.maximum.at(active, j[block], rank[block])
        edge = sorted_edges[active[r+1:].max()]
        site = ids[r-1]
        deletions[site] = min(value, pair[edge])

        # A replacement usually shares most of the original witness.
        a, left = edge, []
        while i[a] and a not in prefix:
            left.append(int(ids[i[a]-1]))
            a = prev[a]
        head = prefix.get(a, ()) + tuple(reversed(left))
        right = []
        while j[edge] != end and edge not in suffix:
            right.append(int(ids[j[edge]-1]))
            edge = after[edge]
        witnesses[site] = head + tuple(right) + suffix.get(edge, ())

    return RobustParetoSolution(indices, eligible, value, upper,
        _worst(best.tolist(), x, y, prob, beta), deletions, upper_indices, tuple(witnesses))


def _worst(path, x, y, p, beta):
    """Integrate the simultaneous Fréchet lower density over all covers."""
    if not path:
        return 0.0
    ids = np.asarray(path)
    widths = np.diff(np.r_[x[ids], 1.0])
    heights = -np.diff(np.r_[1.0, y[ids]])
    probs = p[ids]
    density = heights * ((probs - (1 - beta)) / beta)
    # In strip j, band i<j has covering points i,...,j.
    for j in range(1, len(path)):
        maxima = np.maximum.accumulate(probs[j::-1])
        density[j] += heights[:j] @ maxima[:0:-1]
    return float(widths @ density)


def _solve(f_norm, p, beta, fast):
    f, p = np.asarray(f_norm, float), np.asarray(p, float)
    if f.size == 0:
        f = f.reshape(0, 2)
    if p.ndim != 1 or f.shape != (len(p), 2) or not 0 < beta <= 1:
        raise ValueError("Expected (N,2) objectives, N probabilities and 0 < beta <= 1")
    c = 1.0 - beta
    paid = np.flatnonzero((p >= c) & (f[:, 0] < 1) & (f[:, 1] < 1))
    ids = paid[np.lexsort((paid, -p[paid], -f[paid, 1], f[paid, 0]))]
    # Shift all graph vertices by one so the start is index zero.
    end = len(ids) + 1
    x = np.r_[-np.inf, f[ids, 0], 1.0]
    y = np.r_[1.0, f[ids, 1], -np.inf]
    prob = np.r_[0.0, p[ids], 0.0]
    if fast and len(ids):
        return _sparse_solution(ids, x, y, prob, beta, len(p))

    # Independent cubic oracle on the complete eligible graph.
    edge = (x[:, None] < x) & (y[:, None] > y)
    D = np.full(edge.shape, -np.inf)
    D[0] = 0.0
    upper = D.copy()
    H = np.full_like(D, -np.inf)
    H[:, end] = 0.0
    prev = np.zeros_like(edge, dtype=int)
    prev_upper = np.zeros_like(prev)
    after = np.zeros_like(prev)

    columns = []
    for j in range(1, end):
        i, k = np.flatnonzero(edge[:, j]), np.flatnonzero(edge[j])
        width = x[k] - x[j]
        exclusive = (y[i] - y[j]) * ((prob[j] - c) / beta)
        bracket = exclusive + (1 - y[i]) * np.maximum(prob[i], prob[j])
        columns.append((i, k, width, bracket))
        D[j, k], who = _direct(bracket, D[i, j], width)
        prev[j, k] = i[who]
        upper[j, k], who = _direct(exclusive + (1 - y[i]), upper[i, j], width)
        prev_upper[j, k] = i[who]
    for j in range(end - 1, 0, -1):
        i, k, width, bracket = columns[j - 1]
        H[i, j], who = _direct(width, H[j, k], bracket)
        after[i, j] = k[who]

    def path(i, j, back):
        prefix = []
        u, v = i, j
        while u:
            prefix.append(u)
            u, v = back[u, v], u
        prefix.reverse()
        while j != end:
            prefix.append(j)
            i, j = j, after[i, j]
        return prefix

    def original(vertices):
        return ids[np.asarray(vertices, dtype=int) - 1]

    last, last_upper = D[:, end].argmax(), upper[:, end].argmax()
    value = float(D[last, end])
    best = path(last, end, prev)
    indices = original(best)
    deletion_values = np.full(len(p), value)
    witnesses = [tuple(indices.tolist())] * len(p)
    pair = D + H
    in_best = set(best)
    for r in range(1, end):
        region = pair[:r, r+1:]
        i, offset = divmod(region.argmax(), region.shape[1])
        j = r + 1 + offset
        if r in in_best:
            site = ids[r-1]
            deletion_values[site] = min(value, pair[i, j])
            witnesses[site] = tuple(original(path(i, j, prev)).tolist())
    return RobustParetoSolution(
        indices, ids, value, float(upper[last_upper, end]),
        _worst(best, x, y, prob, beta), deletion_values,
        original(path(last_upper, end, prev_upper)), tuple(witnesses),
    )


def solve_robust_pareto_cubic(f_norm, p, beta_risk=0.25):
    """Exhaustive pair-state transitions and crossing queries in O(m³)."""
    return _solve(f_norm, p, beta_risk, fast=False)


def solve_robust_pareto_all_deletions(f_norm, p, beta_risk=0.25):
    """All deletion witnesses via sparse DP and hull sweeps in O(m² log m)."""
    return _solve(f_norm, p, beta_risk, fast=True)


def solve_robust_pareto_batch(f_norm, p, beta_risk=0.25):
    """Full lower DP for coupled posterior draws (S,N,2) and (S,N).

    Only the optimal lower value is needed in the reference integration.
    Branch and bound on the full eligible graph separately in every draw.
    The ordinary union gives an admissible upper bound, since the charge
    density is at most one. A path through j cannot cover any point
    strictly southwest of j. Subtract the area of that part of the union
    from the upper bound for every state through j. Compare only to the
    value of a feasible path, retaining equality and all unresolved states.
    """
    f, p = np.asarray(f_norm, float), np.asarray(p, float)
    c = 1 - beta_risk
    eligible = (p >= c) & (f[..., 0] < 1) & (f[..., 1] < 1)
    counts = eligible.sum(axis=1)
    out = np.zeros(len(p))
    m = int(counts.max(initial=0))
    if not m:
        return out
    # Sort the full eligible set. Ordering within a block of equal x has
    # no effect on the value, since every within-block transition is illegal.
    key = np.where(eligible, f[..., 0], 1.)
    order = np.argsort(key, axis=1, kind="stable")[:, :m]
    row = np.arange(len(p))[:, None]
    sx = key[row, order]
    sy = f[row, order, 1]
    sh = np.where(sx < 1., 1. - sy, 0.)
    sp = p[row, order]
    active = sx < 1.
    if m >= 12:
        envelope = np.minimum.accumulate(np.where(active, sy, 1.), axis=1)
        area = (1. - envelope) * np.diff(sx, axis=1, append=1.)
        left = np.zeros((len(p), m + 1))
        np.cumsum(area, axis=1, out=left[:, 1:])
        hv = left[:, -1]
        # Two feasible witnesses, the best singleton and the path of
        # successive envelope records (including only one at each x).
        r, col = np.nonzero(np.diff(envelope, axis=1, prepend=1.) < 0.)
        xx = sx[r, col]
        keep = np.r_[(r[:-1] != r[1:]) | (xx[:-1] != xx[1:]), True]
        r, col, xx = r[keep], col[keep], xx[keep]
        hh, pr = sh[r, col], sp[r, col]
        start = np.r_[True, r[1:] != r[:-1]]
        width = np.where(np.r_[start[1:], True], 1., np.roll(xx, -1)) - xx
        yy = sy[r, col]
        previous = np.where(start, 1., np.roll(yy, 1))
        bracket = (previous - yy) * ((pr - c) / beta_risk)
        bracket += (1. - previous) * np.maximum(np.roll(pr, 1), pr)
        out = np.bincount(r, weights=bracket * width, minlength=len(p))
        singleton = (1 - sx) * sh * ((sp - c) / beta_risk)
        out = np.maximum(out, singleton.max(axis=1))

        # For cumulative area A(z) and first envelope step i reaching
        # height h_j, the forbidden area is A(x_j)-A(x_i)-(x_j-x_i)h_j.
        # Offsets segregate draws in the search. Any earlier step also
        # yields a safe, weaker bound. Empty rows have no active states.
        shift = (1. + hh.max()) * np.arange(len(p))
        cross = np.searchsorted(shift[r] + hh, sh + shift[:, None])
        i = col[np.minimum(cross, len(col) - 1)]
        lost = left[:, :-1] - left[row, i] - (sx - sx[row, i]) * sh
        slack = 1.e-12 * np.maximum(1., hv)
        active &= (hv - out + slack)[:, None] >= lost
        counts = active.sum(axis=1)

    rows = np.flatnonzero(counts)
    rows = rows[counts[rows].argsort()]
    while len(rows):
        m = int(counts[rows[-1]])
        # Bound peak memory and keep a handful of long paths from padding
        # every shorter draw to their length.
        chunk = max(1, 1_000_000 // (m + 2)**2)
        cut = max(len(rows) - chunk, np.searchsorted(counts[rows], m // 2))
        batch, rows = rows[cut:], rows[:cut]
        r, col = np.nonzero(active[batch])
        starts = np.cumsum(counts[batch]) - counts[batch]
        # Store draws along the contiguous axis. In D[k,j] every draw
        # ends in edge (j,k), so D[j,:j] is the whole predecessor block.
        ix = np.arange(len(r)) - starts[r] + 1, r
        x = np.ones((m + 2, len(batch)))
        y = np.ones_like(x)
        prob = np.zeros_like(x)
        selected = batch[r], col
        x[ix], y[ix], prob[ix] = sx[selected], sy[selected], sp[selected]
        y[-1] = -np.inf
        D = np.empty((m + 2, m + 1, len(batch)))
        D[:, 0] = 0.0
        work = np.empty(((m + 1)**2 // 4, len(batch)))
        for j in range(1, m + 1):
            yi, yj, pj = y[:j], y[j], prob[j]
            bracket = (yi - yj) * ((pj - c) / beta_risk)
            bracket += (1 - yi) * np.maximum(prob[:j], pj)
            widths = x[j+1:] - x[j]
            valid = (widths > 0) & (y[j+1:] < yj)
            scores = work[:j*len(widths)].reshape(j, len(widths), len(batch))
            np.multiply(bracket[:, None], widths, out=scores)
            scores += D[j, :j, None]
            D[j+1:, j] = np.where(valid, scores.max(axis=0), -np.inf)
        out[batch] = np.maximum(out[batch], D[-1].max(axis=0))
    return out
