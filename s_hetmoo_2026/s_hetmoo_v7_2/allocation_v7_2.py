"""Physical reports, shared count experiments and frozen finite-horizon prices."""

from dataclasses import dataclass, replace
from math import factorial, frexp, fsum, log
from bisect import bisect_right

import numpy as np
from scipy.special import owens_t, erf, erfcx, log_ndtr, ndtr, ndtri, ndtri_exp

from s_hetmoo_v3.fh_chv_kg import bvnorm_cdf, pareto_indices
from s_hetmoo_v3.fh_chv_kg import _X as _cdf_nodes, _W as _cdf_weights
from time import perf_counter
from .surrogate_v7_2 import link, psd_root, coupled_scenarios, _singular_tails


@dataclass
class Frontier:
    indices: np.ndarray
    eligible: np.ndarray
    lower: float
    upper: float
    robust_returned: float
    robust_opt: float

    @property
    def no_eligible_in_box(self):
        return not len(self.eligible)


def shortlist_cap(budget):
    return max(48, int(np.ceil(np.sqrt(budget))))


def _shortlist(f, p, beta, eligible, budget):
    x, y = f[eligible].T
    ids = eligible[np.lexsort((-p[eligible], y, x))]
    cap = shortlist_cap(budget)
    if len(ids) <= cap:
        return ids
    utility = (p[ids] - (1-beta)) * (1-f[ids]).prod(axis=1) / beta
    front = pareto_indices(f[ids])
    if len(front) > cap-16:
        front = front[np.linspace(0, len(front)-1, cap-16).round().astype(int)]
    safest = np.lexsort((-utility, -p[ids]))[:8]
    crowding = np.zeros(len(ids))
    for z in f[ids].T:
        order = z.argsort(kind="stable")
        crowding[order[1:-1]] += (z[order[2:]]-z[order[:-2]]) / max(np.ptp(z), 1e-15)
    sparse = np.argsort(-crowding, kind="stable")[:8]
    priority = np.r_[front, safest, sparse, np.argsort(-utility, kind="stable")]
    return ids[sorted(list(dict.fromkeys(priority))[:cap])]


def select_two_cover_frontier(f_norm, pi, both_bad=None, beta_risk=.25, budget=500):
    """Uncapped pair-state DP on strictly increasing x, decreasing y paths.

    Pass a joint failure matrix or a function of shortlisted IDs. Omitting it
    selects by the Fréchet lower utility. The three recurrences share geometry
    but maximize their respective paths separately. K is a sentinel in both
    predecessor and successor positions.
    """
    f, p = np.asarray(f_norm), np.asarray(pi)
    eligible = np.flatnonzero((p >= 1-beta_risk) & (f < 1).all(axis=1))
    if not len(eligible):
        return Frontier(eligible, eligible, 0., 0., 0., 0.)
    ids = _shortlist(f, p, beta_risk, eligible, budget)
    x, y = f[ids].T
    p = p[ids]
    k = len(ids)
    frechet = np.minimum.outer(1-p, 1-p)
    if callable(both_bad):
        bad = both_bad(ids)
    elif both_bad is None:
        bad = frechet
    else:
        bad = np.asarray(both_bad)[np.ix_(ids, ids)]
    prev = np.append(y, 1.)[:, None]
    single = (prev-y) * ((p-(1-beta_risk))/beta_risk)
    rate = np.broadcast_to(single + (1-prev), (3, k+1, k)).copy()
    rate[0, :k] -= (1-prev[:k])*bad
    rate[2, :k] -= (1-prev[:k])*frechet
    score = np.full((3, k+1, k+1), -np.inf)
    score[:, k, :k] = 0.
    back = np.empty((k, k+1), int)
    for j in range(k):
        nxt = np.flatnonzero((x > x[j]) & (y < y[j]))
        width = np.append(x[nxt], 1.) - x[j]
        nxt = np.append(nxt, k)
        # Charge strip j on exit from (i,j). The sentinel permits starting
        # anywhere, including a dominated but better-calibrated alternative.
        values = score[:, :, j, None] + rate[:, :, j, None] * width
        score[:, j, nxt] = values.max(axis=1)
        back[j, nxt] = values[0].argmax(axis=0)
    lo, hi, robust = score[:, :k, k].max(axis=1)
    path = []
    j, l = score[0, :k, k].argmax(), k
    while j != k:
        path.append(j)
        j, l = back[j, l], j
    path = np.asarray(path[::-1])
    prev_ids = np.r_[k, path[:-1]]
    returned = rate[2, prev_ids, path] @ np.diff(x[path], append=1.)
    return Frontier(ids[path], eligible, float(lo), float(hi), float(returned), float(robust))


@dataclass(frozen=True)
class CountGrid:
    h: int
    N: np.ndarray
    t: np.ndarray
    CHILD: np.ndarray
    multinomial: np.ndarray
    layers: tuple


def _grid(h):
    counts = [(i, j, k, t-i-j-k) for t in range(h+1) for i in range(t+1)
              for j in range(t+1-i) for k in range(t+1-i-j)]
    index = {n: i for i, n in enumerate(counts)}
    N = np.array(counts)
    t = N.sum(1)
    steps = np.eye(4, dtype=int)
    child = np.array([[index.get(tuple(n+e), -1) for e in steps] for n in N])
    multi = np.array([factorial(i+j+k+l)//(factorial(i)*factorial(j)*factorial(k)*factorial(l))
                      for i, j, k, l in counts])
    return CountGrid(h, N, t, child, multi, tuple(np.flatnonzero(t == b) for b in range(h+1)))


COUNT_GRIDS = {h: _grid(h) for h in range(1, 9)}


@dataclass(frozen=True)
class PartitionSpec:
    """Frozen raw cutoffs. Only deep-safe readings resolve the last two bins."""
    tau: float
    split: float
    kind: str
    ref: np.ndarray
    front: np.ndarray
    safe_cut: float
    refined: bool = False

    def bin(self, y):
        if self.kind == "joint_copula":
            return 2*int(y[2] > self.tau) + int(y[1] > self.split)
        if y[2] > self.tau:
            return 0
        if y[2] > self.safe_cut:
            return 1
        return 2 if y[2] > self.split else 3


@dataclass
class FiniteTables:
    grid: CountGrid
    P: np.ndarray
    L: np.ndarray
    L0: np.ndarray
    G: np.ndarray
    log_G: np.ndarray
    log_shift: float
    partitions: tuple
    indices: tuple
    keys: tuple
    omission_bound: float
    log_L: np.ndarray
    log_P: np.ndarray
    pi: np.ndarray
    f: np.ndarray
    detail: tuple = ()
    zero_reasons: tuple = ()
    martingale_error: float = 0.
    omitted_count: int = 0
    beta: float = .25
    log_area: np.ndarray | None = None
    log_step_area: np.ndarray | None = None


    scenario_time: float = 0.
    copula_data: tuple | None = None
    sign_active: np.ndarray | None = None
    switch_gains: np.ndarray | None = None
    switch_delta: np.ndarray | None = None
    row_errors: np.ndarray | None = None


def predict_menu(models, ref, U=None, *, fresh=False):
    f, v, noise = [np.column_stack(pair) for pair in zip(*(m.predict(U, fresh=fresh) for m in models[:2]))]
    return f/ref, v/ref**2, noise/ref**2, *models[2].predict_chance(U, fresh=fresh, physical=False)



def _log(x):
    return np.log(x, out=np.full_like(x, -np.inf, dtype=float), where=np.asarray(x) > 0.)


def _sum_log(a, axis):
    """Specialized positive log-sum with an exact empty support."""
    m = np.max(a, axis=axis, keepdims=True)
    m = np.where(np.isfinite(m), m, 0.)
    return np.squeeze(m, axis=axis) + _log(np.exp(a-m).sum(axis=axis))


def _improvement(x, y, front, positions=None):
    """Incremental rectangle area. Deletion uncovers exactly one extra strip."""
    if not len(front):
        return np.maximum(1.-x, 0.) * np.maximum(1.-y, 0.)
    right, top = np.append(front[:, 0], 1.), np.append(1., front[:, 1])
    # Integrate whole strips by two lookups. Only the first strip is partial.
    prefix = np.append(0., np.cumsum(np.diff(right)*top[1:]))
    lo = np.minimum(np.searchsorted(right, x, side="right"), len(front))
    hi = np.maximum(lo, np.searchsorted(-top, -y)-1)
    value = np.maximum(right[lo]-x, 0.) * np.maximum(top[lo]-y, 0.)
    value += np.maximum(prefix[hi]-prefix[lo]-y*(right[hi]-right[lo]), 0.)
    if positions is not None:
        i = np.flatnonzero(positions >= 0)
        j = positions[i]
        expand = (slice(None),) + (None,)*(x.ndim-1)
        width = right[j+1][expand] - np.maximum(x[i], front[j, 0][expand])
        height = top[j][expand] - np.maximum(y[i], front[j, 1][expand])
        value[i] += np.maximum(width, 0.) * np.maximum(height, 0.)
    return value


def _posterior(grid, log_w, log_bins, features, *, moments_only=False):
    """Integrate features and predict the next bin, retaining tiny log masses."""
    # Multiplication by zero counts must annihilate even a log probability of -inf.
    finite = np.isfinite(log_bins)
    loglik = (log_bins if finite.all() else np.where(finite, log_bins, 0.)) @ grid.N.T
    if not finite.all():
        loglik[(~finite).astype(float) @ grid.N.T > 0.] = -np.inf
    loglik += log_w[..., None]
    mode = np.max(loglik, axis=1, keepdims=True)
    loglik -= np.where(np.isfinite(mode), mode, 0.)
    weights = np.exp(loglik)
    total = weights.sum(axis=1, keepdims=True)
    weights /= np.where(total > 0., total, 1.)
    means = weights.transpose(0, 2, 1) @ features
    if moments_only:
        return means
    pred = weights.transpose(0, 2, 1) @ np.exp(log_bins)
    log_pred = _log(pred)
    # Only redo endangered dot products in log space.
    if (pred < 1e-270).any():
        i, s, k = np.where((pred < 1e-270) & (total[:, 0, :, None] > 0.))
        log_pred[i, s, k] = (_sum_log(loglik[i, :, s]+log_bins[i, :, k], 1)
                             - np.log(total[i, 0, s]))
    return means, pred, log_pred


def _forward(grid, P, L, L0, log_P, log_L, shift=0., *, flat=None, pi=None, beta=.25):
    """Propagate the same categorical kernels that the two controllers use."""
    J = len(P)
    G = np.zeros((J, grid.h+1))
    log_G = np.full_like(G, -np.inf)
    mass = np.zeros_like(L)
    mass[:, 0] = 1.
    rare = np.flatnonzero((L0 == 0.) & np.any((log_P < -65.) & np.isfinite(log_P), axis=(1, 2)))
    branch = np.full((len(rare), L.shape[1]), -np.inf)
    branch[:, 0] = 0.
    for t in range(1, grid.h+1):
        level, nxt = grid.layers[t-1:t+1]
        for k in range(4):
            child = grid.CHILD[level, k]
            mass[:, child] += mass[:, level] * P[:, level, k]
            if len(rare):
                val = branch[:, level]+log_P[rare[:, None], level, k]
                branch[:, child] = np.logaddexp(branch[:, child], val)
        G[:, t] = np.einsum('ij,ij->i', mass[:, nxt], L[:, nxt])-L0
        log_G[:, t] = _log(G[:, t])
    # Use direct log integration on every zero-baseline deletion, including a
    # singleton paid site at pi=1-beta. Keep rival curves even at unit shift.
    zero = np.flatnonzero(L0 == 0.)
    if len(zero):
        state = _log(mass)
        state[rare] = branch
        gain = (state+log_L)[zero]
        for t, level in enumerate(grid.layers[1:], 1):
            log_G[zero, t] = _sum_log(gain[:, level], 1)
        # Round a subnormal once, after integration over all count states.
        # Individual products with the transition mass can underflow earlier.
        G[zero, 1:] = np.exp(log_G[zero, 1:]-shift)
    if flat is not None and flat.any():
        # For a constant post-purchase area and a linear branch of the
        # admission factor, the gain stays exactly at its draw-one level.
        n = grid.layers[-1][0]
        res = np.einsum("ijk,ijk->ij", P[:, :n], pi[:, grid.CHILD[:n]])-pi[:, :n]
        active = flat & (np.max(np.abs(res), axis=1) <= 1e-13)
        if len(rare):
            mass[rare] = np.isfinite(branch)
        for b, layer in enumerate(grid.layers[1:], 1):
            gap = pi[:, layer] - (1.-beta)
            reached = mass[:, layer] > 0.
            same = np.where(pi[:, :1] >= 1.-beta, gap >= 0., gap <= 0.)
            active &= (~reached | same).all(1)
            G[active, b] = G[active, 1]
            log_G[active, b] = log_G[active, 1]
    return G, log_G


def _utility(grid, P, log_P, pi, f, front, positions, paid, beta,
             partitions, indices, keys, omission_bound):
    area = _improvement(f[..., 0], f[..., 1], front, positions)
    factor = np.maximum(pi - (1.-beta), 0.) / beta
    log_L = _log(area) + _log(factor)
    shift = log_L.max()
    shift = float(shift) if np.isfinite(shift) and shift < -27. else 0.
    L = np.exp(log_L-shift) if shift else area*factor
    L0 = np.where(paid, L[:, 0], 0.)
    G, log_G = _forward(grid, P, L, L0, log_P, log_L, shift)
    pos = L0 > 0.
    log_G[pos] += shift
    return FiniteTables(grid, P, L, L0, G, log_G, shift, partitions, indices, keys,
                        float(omission_bound), log_L, log_P, pi, f)


def count_tables(grid, log_w, log_bins, feasible, objectives, front, positions,
                 paid, beta_risk=.25, *, partitions=(), indices=(), keys=(),
                 omission_bound=0.):
    """A general finite joint experiment on J x L atoms with four outcome bins."""
    features = np.concatenate((np.asarray(feasible)[..., None], objectives), axis=2)
    means, P, log_P = _posterior(grid, np.asarray(log_w), np.asarray(log_bins), features)
    return _utility(grid, P, log_P, means[..., 0], means[..., 1:], np.asarray(front),
                    np.asarray(positions), paid, beta_risk, partitions, indices, keys,
                    omission_bound)


_LOG_SQRT_2PI = .5*np.log(2*np.pi)


def _log_positive_part(gap, sigma):
    """Log of E[(gap + sigma Z)+], including deterministic zero."""
    gap, sigma = np.broadcast_arrays(np.asarray(gap, float), sigma)
    t = np.divide(gap, sigma, out=np.zeros_like(gap), where=sigma > 0.)
    with np.errstate(divide="ignore"):
        out = np.log(np.maximum(gap, 0.), out=np.empty_like(gap))
        pos = (sigma > 0.) & (t >= 0.)
        z = t[pos]
        out[pos] = np.log(gap[pos]*ndtr(z) + sigma[pos]*np.exp(-.5*z*z-_LOG_SQRT_2PI))
        neg = t < 0.
        z = t[neg]
        phi = -.5*z*z-_LOG_SQRT_2PI
        factor = np.empty_like(z)
        mid = z >= -25.
        factor[mid] = 1.+np.sqrt(np.pi/2)*z[mid]*erfcx(-z[mid]/np.sqrt(2))
        x = 1./z[~mid]**2
        factor[~mid] = x*(1+x*(-3+x*(15+x*(-105+x*(945+x*(-10395+x*(135135-2027025*x)))))))
        out[neg] = np.log(sigma[neg])+phi+np.log(factor)
    return out


def _positive_part(gap, sigma):
    return np.exp(_log_positive_part(gap, sigma))


def _sd(v, noise, blocks):
    """Standard deviation of the posterior-mean movement after t purchases."""
    t = np.asarray(blocks)[None, :, None]
    v, noise = v[:, None], noise[:, None]
    den = t*v + noise
    return np.sqrt(v * np.divide(t*v, den, out=np.zeros_like(den), where=den > 0.))


def _strip_positive(gaps, sigma):
    # Physical strips, including zero residual variance on the realized probe.
    if not sigma.any():
        return np.maximum(gaps, 0.)
    z = gaps / np.maximum(sigma, 1e-100)
    tail = (z < -6.) & (sigma > 0.)
    value = gaps * ndtr(z)
    z *= -.5*z
    np.exp(z, out=z)
    value += (sigma / np.sqrt(2*np.pi))*z
    if tail.any():
        value[tail] = _positive_part(np.broadcast_to(gaps, value.shape)[tail],
                                     np.broadcast_to(sigma, value.shape)[tail])
    return np.maximum(value, 0., out=value)


def _strip_width(edges, centers, sd):
    values = _strip_positive(edges-centers, sd)
    if len(edges) == 1:
        return values
    widths = np.diff(values, axis=-1)
    # For close endpoints integrate the CDF over the actual strip width.
    tiny = widths < 1e-7*values[..., 1:]
    if tiny.any():
        i, t, j = np.where(tiny)
        u = centers[i, 0, 0]
        s = sd[i, t, 0]
        w = edges[j+1] - edges[j]
        z = np.divide((edges[j]-u)+.5*w, s, out=np.zeros_like(u), where=s > 0)
        widths[tiny] = np.where(s > 0, w*ndtr(z), np.clip(edges[j+1]-u, 0., w))
    values[..., 1:] = np.maximum(widths, 0.)
    return values


def _area(f, sd, front, positions=None):
    """Expected strict-reference improvement, with self removed once by ID."""
    if not len(front):
        return _positive_part(1.-f[:, None], sd).prod(axis=-1)
    right, top = np.append(front[:, 0], 1.), np.append(1., front[:, 1])
    area = np.empty(sd.shape[:2])
    a = sd[:, :1, 0, None] if np.all(sd[:, :, 0] == sd[:, :1, 0]) else sd[:, :, 0, None]
    b = sd[:, :1, 1, None] if np.all(sd[:, :, 1] == sd[:, :1, 1]) else sd[:, :, 1, None]
    chunk = max(32, 32768 // (sd.shape[1]*len(right)))
    for start in range(0, len(f), chunk):
        s = slice(start, start+chunk)
        widths = _strip_width(right, f[s, None, 0, None], a[s])
        heights = _strip_positive(top-f[s, None, 1, None], b[s])
        area[s] = np.einsum("ijk,ijk->ij", widths, heights)
    if positions is not None:
        i = np.flatnonzero(positions >= 0)
        j = positions[i]
        gaps = (np.column_stack((right[j+1], top[j]))-f[i])[:, None]
        lower = (front[j]-f[i])[:, None]
        outer = _positive_part(gaps, sd[i])
        diff = outer - _positive_part(lower, sd[i])
        tiny = diff < 1e-7*outer
        if tiny.any():
            w = np.broadcast_to(gaps-lower, diff.shape)[tiny]
            z = np.broadcast_to(lower, diff.shape)[tiny]
            sig = sd[i][tiny]
            d = np.divide(z+.5*w, sig, out=np.zeros_like(z), where=sig > 0)
            diff[tiny] = np.where(sig > 0., w*ndtr(d), np.clip(z+w, 0., w))
        area[i] += np.maximum(diff, 0.).prod(axis=-1)
    return area


def _logdiff(big, small):
    """log(exp(big)-exp(small)), with exact zero for equal endpoints."""
    delta = np.subtract(small, big, out=np.zeros(np.broadcast_shapes(
        np.shape(big), np.shape(small))), where=np.isfinite(big))
    return big + _log(-np.expm1(np.minimum(delta, 0.)))


_STEP_X, _STEP_W = np.polynomial.legendre.leggauss(4)
_STEP_X, _STEP_W = .5*(_STEP_X+1.), np.log(.5*_STEP_W)


def _tail_steps(gap, s, tail):
    """Changes in B(-abs(gap), s) between consecutive purchases."""
    prev, curr = s[:, :, :-1], s[:, :, 1:]
    change = _logdiff(tail[:, :, 1:], tail[:, :, :-1])
    change = np.where(curr > prev, change, -np.inf)
    # dB/ds = phi(gap/s). Integrate it when both endpoints are close.
    # In a steep tail the log values can be well separated even for tiny ds.
    close = (curr > prev) & (curr-prev < 1e-4*curr)
    if close.any():
        i, j, k, l = np.where(close & (tail[:, :, :-1] > tail[:, :, 1:]-.1))
        a = prev[i, j, k, 0]
        ds = curr[i, j, k, 0]-a
        z = gap[i, j, 0, l, None]/(a[:, None]+ds[:, None]*_STEP_X)
        change[i, j, k, l] = np.log(ds)-_LOG_SQRT_2PI+_sum_log(_STEP_W-.5*z*z, 1)
    return change


def _objective_logs(f, sd, front, pos, *, signed=False, static_only=False):
    """Log gains from zero SD and between draws, or signed levels and steps.

    Remove self before forming the strips. Deleted paths repeat their last
    strip endpoint to keep the same array shape, contributing zero width.
    """
    front = np.asarray(front).reshape(-1, 2)
    m = len(front)
    k = np.arange(m+1)
    j = np.where(pos >= 0, pos, m+1)[:, None]
    x = np.append(front[:, 0], 1.)[np.minimum(k+(k >= j), m)]
    y = np.append(1., front[:, 1])[np.minimum(k+(k > j), m)]
    if m:
        y[pos >= 0, -1] = y[pos >= 0, -2]
    edges = np.stack((x, y[:, ::-1]))[:, :, None]
    gap = edges-f.T[:, :, None, None]
    s = sd.transpose(2, 0, 1)[..., None]

    def strips(parts, sigma):
        widths = parts.copy()
        diff = _logdiff(parts[..., 1:], parts[..., :-1])
        widths[..., 1:] = np.where(sigma > 0., diff, deterministic[..., 1:])
        return widths

    deterministic = np.maximum(gap, 0.)
    deterministic[..., 1:] = np.minimum(deterministic[..., 1:], np.diff(edges))
    deterministic = _log(deterministic)
    if signed:
        # Integrate the first objective unconditionally. Only objective 2
        # shares a sign with the first draw. Its signed linear term cancels
        # after that draw and the reflected tail swaps the two signs.
        x_tail = _log_positive_part(-np.abs(gap[0]), s[0])
        x = np.logaddexp(_log(gap[0]), x_tail)
        y = _log_sign_parts(gap[1], s[1], s[1, :, :1])
        parts = np.stack((np.broadcast_to(x, y.shape), y), axis=1)
        widths = strips(parts, s)
        tail = _log_sign_parts(-np.abs(gap[1]), s[1], s[1, :, :1])
        tail = np.where(gap[1] > 0., tail[::-1], tail)
        by = _logdiff(tail[..., 1:, :], tail[..., :-1, :])
        by = np.where(s[1, :, 1:] > s[1, :, :-1], by, -np.inf)
        wx, dy = widths[0, 0], widths[:, 1, ..., ::-1]
        dx = _tail_steps(gap[:1], s[:1], x_tail[None])[0]
        levels = _sum_log(wx + y[..., ::-1], -1)
        steps = np.logaddexp(_sum_log(dx+dy[..., 1:, :], -1),
                             _sum_log(wx[..., :-1, :]+by[..., ::-1], -1))
        return levels, steps

    # B(g,s) = max(g,0) + B(-|g|,s). Abel summation transfers the
    # horizontal differences to vertical strips, leaving two positive sums.
    tail = _log_positive_part(-np.abs(gap), s)
    parts = np.logaddexp(_log(gap), tail)
    wx, dy = strips(parts, s)
    dy = dy[..., ::-1]
    gains = np.logaddexp(_sum_log(tail[0]+dy, -1),
                         _sum_log(deterministic[0]+tail[1, ..., ::-1], -1))
    if static_only:
        return gains
    dx, by = _tail_steps(gap, s, tail)
    steps = np.logaddexp(_sum_log(dx+dy[:, 1:], -1),
                         _sum_log(wx[:, :-1]+by[..., ::-1], -1))
    return gains, steps


def _log_area(f, sd, front, positions, area):
    if not len(front):
        return _log_positive_part(1.-f[:, None], sd).sum(-1)
    out = _log(area)
    rows = np.flatnonzero((area < 1e-24).any(1))
    if len(rows):
        # Only the extreme rows need log integration. Explicit deletion here
        # also handles a zero-valued baseline at the singleton.
        for pos in np.unique(positions[rows]):
            i = rows[positions[rows] == pos]
            path = np.delete(front, pos, axis=0) if pos >= 0 else front
            x, y = np.r_[path[:, 0], 1.], np.r_[1., path[:, 1]]
            w = _log_positive_part(x-f[i, None, 0, None], sd[i, :, 0, None])
            if len(path):
                w[..., 1:] = _logdiff(w[..., 1:], w[..., :-1])
            b = _log_positive_part(y-f[i, None, 1, None], sd[i, :, 1, None])
            out[i] = _sum_log(w+b, 2)
    return out


def _screen(data, front, h, beta, scale, positions=None):
    """Propose jobs using a perfect-feasibility-information upper screen.

    The normalized positive admission factor is at most posterior feasibility.
    For the provisional Gaussian objective updates we therefore rank by pi times
    expected physical area, deducting existing utility for paid sites.
    """
    f, v, noise, pi, q = data[:5]
    sd = _sd(v, noise, np.arange(1, h+1))
    if len(front):
        area = _area(f, sd, front, positions)
        gain = _log(area*pi[:, None])
        if positions is not None:
            tiny = gain[:, 0] <= np.log(np.finfo(float).tiny)
            if tiny.any():
                lp = np.where(pi[tiny] <= np.finfo(float).tiny, log_ndtr(q[tiny]), _log(pi[tiny]))
                gain[tiny] = _log_area(f[tiny], sd[tiny], front, positions[tiny], area[tiny])+lp[:, None]
        tie = -pi
    else:
        gain = _log_positive_part(1.-f[:, None], sd).sum(-1) + log_ndtr(q[:, None])
        violation = _positive_part(f-1., sd[:, 0]) / (1. if scale is None else scale)
        tie = violation.sum(1)+np.maximum(1.-beta-pi, 0.)/(1.-beta)
    if positions is not None:
        base = _improvement(f[:, 0], f[:, 1], front, positions)
        # Below the cutoff the entire score is area times feasibility.
        # Above it, pi - fac = (1-beta)*(1-pi)/beta.
        ids = np.flatnonzero((base > 0.) & (pi >= 1.-beta))
        if len(ids):
            diff = _objective_logs(f[ids], sd[ids], front, positions[ids], static_only=True)
            p = pi[ids]
            spread = (1.-beta)*(1.-p)/beta
            gain[ids] = np.logaddexp(diff+_log(p)[:, None], (_log(base[ids])+_log(spread))[:, None])
    return gain, tie


def entry_scores(existing, H, beta=.25, scale=None):
    h = min(H, 8)
    gains, tie = _screen(existing, (), h, beta, scale)
    f, v, noise, pi, q = existing[:5]
    sd = _sd(v, noise, np.arange(1, h+1))
    t = np.divide(1.-f[:, None], sd, where=sd > 0.,
                  out=np.broadcast_to(np.where(f[:, None] < 1., np.inf, -np.inf), sd.shape).copy())
    return gains.max(1), log_ndtr(t).sum(-1).max(1)+log_ndtr(q), tie


def opening_curves(openings, front, H, beta_risk=.25, alloc_mode="stopping",
                   allow_replication=True, scale=None, *, log_empty=False):
    h = min(H, 8) if allow_replication and alloc_mode != "fixed_stage" else 1
    logs, tie = _screen(openings, front, h, beta_risk, scale)
    return (logs if log_empty else np.exp(logs)), tie


def omission_bounds(data, front, h, beta, first_sign=False, positions=None, paid=None):
    f, v, noise, pi, _, V, aux = data
    if first_sign:
        return np.sqrt((np.maximum(1.-f, 0.)**2+v).prod(1))
    sd = _sd(v, noise, np.array([h]))
    area = _area(f, sd, front, positions)[:, 0]
    upper = pi  # upper bound under the calibrated finite experiment
    if paid is not None:
        # Include the numerical integrated prior used to calibrate the atoms.
        upper = np.maximum(upper, pi)
        base = _improvement(f[:, 0], f[:, 1], front, positions)
        bound = area*upper
        ids = np.flatnonzero(paid & (base > 0.) & (pi >= 1.-beta))
        if len(ids):
            pos = np.full(len(ids), -1, int) if positions is None else positions[ids]
            diff = _objective_logs(f[ids], sd[ids], front, pos, static_only=True)[:, 0]
            spread = (upper[ids]-pi[ids])+(1.-beta)*(1.-pi[ids])/beta
            bound[ids] = np.exp(diff)*upper[ids]+base[ids]*spread
        return bound
    return area*upper


def _retain(h, H, existing, openings, admitted, beta, allow_replication, force,
            scale, reserves, opening_data, site_keys, first_sign=False, prescreen_bounds=(),
            geometric=True):
    front = existing[0][admitted]
    arrays, screens, keep = [], [], []
    n_open = 0
    if openings is not None and not force:
        arrays.append(openings)
        n_open = len(openings[0])
        if opening_data is None:
            opening_data = _screen(openings, front, h, beta, scale)
        screen, tie = opening_data
        scores = screen[:, :h]
        screens.append(scores)
        keep.extend(reserves)
        keep.append(np.lexsort((tie, -scores.max(1)))[0])
    positions = np.full(len(existing[0]), -1, int)
    positions[admitted] = np.arange(len(front))
    if allow_replication:
        arrays.append(existing)
        scores, tie = _screen(existing, front, h, beta, scale, positions)
        screens.append(scores)
        keep.extend(n_open+admitted)
        keep.append(n_open+np.lexsort((tie, -scores.max(1)))[0])
    if not arrays:
        raise ValueError("No payable job remains")
    data = tuple(np.concatenate(columns) for columns in zip(*arrays))
    screen = np.vstack(screens)
    # A cap on optional proposals per depth keeps all protected candidates.
    best = np.argsort(-screen, axis=0, kind="stable")[:h+2]
    ids = np.unique(np.append(best, np.asarray(keep, dtype=int)))
    if site_keys is not None:
        X = np.vstack(([site_keys[1]] if n_open else []) +
                      ([site_keys[0]] if allow_replication else []))
        ids = ids[np.lexsort(X[ids].T[::-1])]
        keys = tuple(map(tuple, X[ids]))
    else:
        keys = tuple((int(i),) for i in ids)
    paid = ids >= n_open
    indices = tuple(("replicate", int(i-n_open)) if i >= n_open else ("open", int(i))
                    for i in ids)
    pos = np.full(len(ids), -1, int)
    pos[paid] = positions[ids[paid]-n_open]
    dropped = np.ones(len(data[0]), bool)
    dropped[ids] = False
    bounds = np.asarray(prescreen_bounds)
    if geometric and dropped.any():
        idx = np.flatnonzero(dropped)
        old = idx >= n_open
        outside = np.full(len(idx), -1, int)
        outside[old] = positions[idx[old]-n_open]
        more = omission_bounds(tuple(x[idx] for x in data), front, h, beta,
                               first_sign, outside, old)
        bounds = np.concatenate((bounds, more))
    omitted = np.sort(bounds)[-H:].sum()
    return tuple(x[ids] for x in data), front, pos, paid, indices, keys, omitted



@dataclass(frozen=True)
class ConstraintAtoms:
    log_weights: np.ndarray
    feasible: np.ndarray
    mu: np.ndarray
    sd: np.ndarray
    b: np.ndarray
    kappa: np.ndarray
    log_event: np.ndarray
    log_safe: np.ndarray


# Conditional Gaussian quantiles. Each column is a permutation of all strata.
# Antithetic permutations prevent spurious drift of the nuisance coordinates.
_LEVELS = (np.arange(12)+.5)/12
_POINTS = ndtri(_LEVELS[np.array([[0,1,2,3,4,5,6,7,8,9,10,11],
                                  [6,1,9,4,11,3,8,0,7,2,10,5],
                                  [8,4,0,10,6,2,9,5,1,11,7,3]])])
_QUANTILES = _LEVELS[[3,10,6,1,8,5,11,4,0,7,2,9]]


def _singular_side(mean, load, tau, za, side):
    """Quantiles on a one-dimensional support missed by the h strata."""
    pieces = _singular_tails(*mean[:3], load[1], load[0], load[2], tau, za, return_intervals=True)
    a, b, mass = np.array([(x, y, lp) for x,y,ok,lp in pieces if ok==(side==0)]).T
    flip = a > 0.
    l = log_ndtr(np.where(flip, -b, a))
    weights = np.exp(mass-mass.max())
    steps = np.r_[0., weights.cumsum()]
    q = _QUANTILES*steps[-1]
    i = np.searchsorted(steps, q)-1
    x = ndtri_exp(np.logaddexp(l[i], mass[i]+np.log((q-steps[i])/weights[i])))
    return mean + np.where(flip[i], -x, x)[:, None]*load


def _endpoint_atoms(V, aux):
    """Stratify h and then the chance plane using symmetric PSD loadings.

    The scalar projection normal to the plane is sampled in both truncated
    strata. All orthogonal variation including kappa remains in the emission.
    """
    mean = aux[:, :4]
    tau, za = aux[:, 5:7].T[:, :, None]
    root, _ = psd_root(V)
    sh = np.linalg.norm(root[:, 1], axis=1, keepdims=True)
    direction = np.divide(root[:, 1], sh, out=np.zeros_like(root[:, 1]), where=sh>0.)
    load = np.einsum('ijk,ik->ij', root, direction)
    residual = root - load[:, :, None]*direction[:, None]
    center = mean[:, None, :]+load[:, None, :]*_POINTS[0, :, None]
    inv_sd = np.exp(-.5*link(center[:, :, 1]))
    axis = residual[:, None, 0]*inv_sd[..., None] + residual[:, None, 2]
    norm = np.linalg.norm(axis, axis=2)
    scale = (np.sqrt(np.maximum(V[:, 0, 0:1], 0.))*inv_sd +
             np.sqrt(np.maximum(V[:, 2, 2:3], 0.)))
    variable = norm > 32.*np.finfo(float).eps*scale
    axis = np.divide(axis, norm[..., None], out=np.zeros_like(axis), where=variable[..., None])
    gap = za - center[:, :, 2] - (center[:, :, 0]-tau)*inv_sd
    threshold = np.divide(gap, norm, out=np.where(gap >= 0., np.inf, -np.inf), where=variable)
    left, right = log_ndtr(threshold), log_ndtr(-threshold)
    # Canonical conditional root for the remaining coordinates (mu,b,k).
    rest = residual[:, [0,2,3]]
    canon = psd_root(rest @ rest.swapaxes(1,2))[0]
    orthogonal = (canon @ _POINTS).swapaxes(1,2)
    coeff = np.einsum("ijk,ilk->ilj", rest, axis)
    # Remove the projection of the nuisance draw along the decision plane.
    deviation = orthogonal[:, :, 0]*inv_sd + orthogonal[:, :, 1]
    value = np.divide(deviation, norm, out=np.zeros_like(norm), where=variable)
    base = center.copy()
    base[:, :, [0,2,3]] += orthogonal - value[..., None]*coeff
    n = len(_QUANTILES)
    latent = np.tile(base, (1,2,1))
    weights = np.full(latent.shape[:2], -np.inf)
    for side, mass in enumerate((left, right)):
        rows = slice(side*n, (side+1)*n)
        target = aux[:, 9+side]
        logsum = _sum_log(mass, 1)
        weights[:, rows] = mass + (target - np.where(np.isfinite(logsum), logsum, 0.))[:, None]
        t = ndtri_exp(np.where(np.isfinite(mass), mass, 0.) + np.log(_QUANTILES))
        latent[:, rows, :][:, :, [0,2,3]] += (1.-2.*side)*t[..., None]*coeff
        for i in np.flatnonzero(~np.isfinite(logsum) & np.isfinite(target)):
            latent[i, rows] = _singular_side(mean[i], load[i], tau[i,0], za[i,0], side)
            weights[i, rows] = target[i]-np.log(n)
    mu, h, b, k = latent.transpose(2,0,1)
    sigma = np.exp(.5*link(h))
    z = (mu-tau)/sigma
    g = za + np.exp(.5*k)*(z-za+b)
    feasible = np.broadcast_to(np.arange(2*n)<n, weights.shape)
    return ConstraintAtoms(weights, feasible, mu, sigma, b, k, log_ndtr(g), log_ndtr(-g))


def constraint_atoms(V, aux):
    """Concatenate posterior endpoint atom laws before any maximization."""
    atoms = []
    for i in range(2):
        lw = aux[:, 36+i:37+i]
        if np.isfinite(lw).any():
            row = _endpoint_atoms(V[:, i], aux[:, 12*(i+1):12*(i+2)])
            atoms.append(replace(row, log_weights=row.log_weights+lw))
    return ConstraintAtoms(*(np.hstack([getattr(row, key) for row in atoms])
                             for key in ConstraintAtoms.__annotations__))


def _safe_quantile(atoms, tau, q):
    """Safeguarded inverse of the conditional predictive CDF on the safe side."""
    log_mass = atoms.log_weights + atoms.log_safe
    norm = _sum_log(log_mass, 1)[:, None]
    mass = np.exp(log_mass-np.where(np.isfinite(norm), norm, 0.))
    positive = atoms.sd > 0.
    inv_sd = np.divide(1., atoms.sd, out=np.zeros_like(atoms.sd), where=positive)
    log_cdf = log_ndtr((tau-atoms.mu)*inv_sd)
    med = atoms.mu + atoms.sd*ndtri_exp(log_cdf+np.log(q))
    lo, hi = med.min(1, keepdims=True), med.max(1, keepdims=True)
    mid = np.clip((mass*med).sum(1, keepdims=True), lo, hi)
    offset = log_cdf+_LOG_SQRT_2PI
    singular = not positive.all()
    for _ in range(64):
        z = (mid-atoms.mu)*inv_sd
        p = np.exp(np.minimum(log_ndtr(z)-log_cdf, 0.))
        if singular:
            p = np.where(positive, p, mid >= atoms.mu)
        error = (mass*p).sum(1, keepdims=True)-q
        done = (np.abs(error) < 1e-13) | (lo == hi) | ~np.isfinite(norm)
        if done.all():
            break
        lo, hi = np.where(error < 0., mid, lo), np.where(error > 0., mid, hi)
        density = (mass*inv_sd*np.exp(-.5*z*z-offset)).sum(1, keepdims=True)
        move = np.where(error > 0., mid-lo, hi-mid)
        # Compare before division: density may be a positive subnormal.
        safe = (~done & (move>0.) & (density>0.) &
                (_log(abs(error)) < _log(density)+_log(move)))
        trial = mid - np.divide(error, density, out=np.zeros_like(mid), where=safe)
        safe &= (trial > lo) & (trial < hi)
        mid = np.where(done, mid, np.where(safe, trial, .5*lo+.5*hi))
    return np.where(np.isfinite(norm), np.minimum(mid, tau), tau)


def _safe_bins(atoms, tau, split):
    """Conditional log probabilities of the lower and upper safe readings."""
    hi = log_ndtr((tau-atoms.mu)/atoms.sd)
    lo = log_ndtr((split-atoms.mu)/atoms.sd)
    log_low = np.minimum(lo-hi, 0.)
    log_high = _log(-np.expm1(log_low))
    # Recover a narrow upper interval even when both CDFs round to one.
    far = split > atoms.mu
    if far.any():
        surv = log_ndtr((atoms.mu-split)/atoms.sd)
        tail = log_ndtr((atoms.mu-tau)/atoms.sd)
        log_high[far] = (surv + _log(-np.expm1(tail-surv))-hi)[far]
    return log_low, log_high



def _posterior_edge(con, tau, median, rows, beta, h):
    """Largest safe cutoff yielding admission on h readings in that bin.

    Search intervals before solving an edge since a heteroscedastic posterior
    may lose feasibility again in the far tail. If no interval qualifies keep
    the highest-odds split in the search, without assigning any entry credit.
    """
    loc, sd = con.mu[rows], con.sd[rows]
    mass, event = con.log_weights[rows], con.log_safe[rows]
    y = tau[rows]
    shift = event-log_ndtr((y-loc)/sd)
    c = con.feasible[rows]
    def margin(x):
        z = (x[..., None]-loc[:, None])/sd[:, None]
        logw = mass[:, None] + h*(log_ndtr(z)+shift[:, None])
        return (_sum_log(np.where(c[:, None], logw, -np.inf), 2)
                - _sum_log(np.where(c[:, None], -np.inf, logw), 2)
                - np.log((1.-beta)/beta))
    width = np.maximum(y-median[rows], np.median(sd, axis=1)[:, None])
    search = y - width*np.array([0., .125, .25, .5, .75, 1., 1.5, 2., 3., 4., 6., 9., 15., 30.])
    score = margin(search)
    r = np.arange(len(rows))
    best = np.where((score>0.).any(1), (score>0.).argmax(1), score.argmax(1))
    lo = search[r, best, None]
    hi = search[r, np.maximum(0, best-1), None]
    active = (score[r, best] > 0.) & (best > 0)
    if active.any():
        for _ in range(20):
            mid = .5*(lo+hi)
            inside = (margin(mid)>0.) & active[:, None]
            lo = np.where(inside, mid, lo)
            hi = np.where(inside, hi, mid)
    return lo


def _bin_logs(con, tau, high, low):
    left, right = _safe_bins(con, tau, high)
    bottom, middle = _safe_bins(con, high, low)
    deep = con.log_safe + left
    return np.stack((con.log_event, con.log_safe+right, deep+middle, deep+bottom), axis=-1)


def _constraint_counts(grid, con, tau, high, low, prior, rows):
    cb = _bin_logs(con, tau, high, low)
    pi, P, log_P = _posterior(grid, con.log_weights[rows], cb[rows],
                              con.feasible[rows, :, None])
    pi = pi[..., 0]
    pi[:, 0] = prior[rows]
    return pi, P, log_P


def _paid_gains(grid, P, pi, beta, area, positive, G, log_G, shift, *,
                log_diff_area=None, log_area=None, log_P=None):
    """Replace cancellation-prone paid gains only on calibrated martingales."""
    nodes = np.arange(grid.layers[-1][0])
    # Node zero compares the actual transition expectation E[pi_1] to
    # the calibrated prior assigned in _constraint_counts.
    residual = np.einsum("ijk,ijk->ij", P[:, nodes], pi[:, grid.CHILD[nodes]])-pi[:, nodes]
    error = np.max(np.abs(residual), axis=1)
    ids = np.flatnonzero(positive & (error <= 1e-13))
    if len(ids):
        p = pi[ids]
        a = 1.-beta
        factor = np.maximum(p[:, 0]-a, 0.)/beta
        changes = np.maximum(np.where(p[:, :1] >= a, a-p, p-a), 0.)/beta
        # Direct callers can supply just the original scaled area table.
        if log_area is None:
            log_area = _log(area)+shift
        if log_diff_area is None:
            log_diff_area = _logdiff(log_area[:, 1:], log_area[:, :1])
        gain = log_diff_area[ids]+_log(factor)[:, None]
        crossing = changes.any()
        if crossing and log_P is None:
            log_P = _log(P)
        rare = crossing and np.any((log_P[ids] < -65.) & np.isfinite(log_P[ids]))
        if rare:
            mass = np.full_like(p, -np.inf)
            mass[:, 0] = 0.
            cross = _log(changes)
            for b in range(1, grid.h+1):
                layer, nxt = grid.layers[b-1:b+1]
                for k in range(4):
                    child = grid.CHILD[layer, k]
                    term = mass[:, layer]+log_P[ids[:, None], layer, k]
                    mass[:, child] = np.logaddexp(mass[:, child], term)
                delta = _sum_log(mass[:, nxt]+cross[:, nxt], 1)
                gain[:, b-1] = np.logaddexp(gain[:, b-1], log_area[ids, b]+delta)
        elif crossing:
            # With at most eight draws these path products stay normal.
            mass = np.zeros_like(p)
            mass[:, 0] = 1.
            delta = np.empty_like(gain)
            for b in range(1, grid.h+1):
                layer, nxt = grid.layers[b-1:b+1]
                for k in range(4):
                    mass[:, grid.CHILD[layer, k]] += mass[:, layer]*P[ids[:, None], layer, k]
                delta[:, b-1] = np.einsum("ij,ij->i", mass[:, nxt], changes[:, nxt])
            gain = np.logaddexp(gain, log_area[ids, 1:]+_log(delta))
        # Round a nondecreasing curve only once, after combining both terms.
        log_G[ids, 1:] = np.maximum.accumulate(gain, axis=1)
        G[ids, 1:] = np.exp(log_G[ids, 1:]-shift)
        if crossing and not rare and not shift:
            direct = np.exp(log_diff_area[ids])*factor[:, None]+area[ids, 1:]*delta
            normal = direct > np.finfo(float).tiny
            G[ids, 1:] = np.maximum.accumulate(np.where(normal, direct, G[ids, 1:]), axis=1)
    return error


def build_tables(h, H, existing, openings, admitted, beta_risk=.25, allow_replication=True,
                 force=False, scale=None, reserves=(), opening_data=None, site_keys=None,
                 ref=(1., 1.), *, first_sign=False, prescreen_bounds=(), payoff="geometric",
                 models=None, normalize=None, both_bad=None, budget=500, n_scenarios=32,
                 obs_code="constraint4", copula=None):
    """Freeze one retained experiment with common targeted constraint cuts."""
    beta = beta_risk
    data, front, pos, paid, indices, keys, omitted = _retain(
        h, H, existing, openings, np.asarray(admitted, int), beta, allow_replication,
        force, scale, reserves, opening_data, site_keys, first_sign, prescreen_bounds,
        geometric=payoff=="geometric")
    f, v, noise, prior, q, V, aux = data
    grid = COUNT_GRIDS[h]
    ref = np.asarray(ref)
    n_pool = len(prescreen_bounds) + (len(openings[0]) if openings is not None and not force else 0)
    total = n_pool + (len(existing[0]) if allow_replication else 0)
    if obs_code=="joint_copula":
        if payoff != "report":
            raise ValueError("The joint code requires report utilities")
        t = _report_experiment(grid, existing, admitted, indices, keys, site_keys, data, beta, ref,
                               (), None, None, models, normalize, both_bad, budget,
                               n_scenarios, obs_code, copula)
        return replace(t, omitted_count=total-len(f))
    con = constraint_atoms(V, aux)
    tau = aux[:, 5:6]
    high = _safe_quantile(con, tau, 2./3.)
    low = _safe_quantile(con, tau, 1./3.)
    if payoff == "report":
        # Only rows not already admitted can trigger the targeted re-split.
        # Their ordinary endpoint kernels are discarded after freezing cuts.
        rows = np.flatnonzero((prior <= 1.-beta) & np.isfinite(aux[:, 9]))
        if len(rows):
            bins = _bin_logs(con, tau, high, low)
            pi = _posterior(grid, con.log_weights[rows], bins[rows], con.feasible[rows,:,None],
                            moments_only=True)[...,0]
            pi[:,0] = prior[rows]
            rows = rows[pi.max(1) <= 1.-beta]
    else:
        pi, P, log_P = _constraint_counts(grid, con, tau, high, low, prior, slice(None))
        rows = np.flatnonzero((pi.max(1) <= 1.-beta) & np.isfinite(aux[:, 9]))
    refined = np.zeros(len(f), bool)
    if len(rows):
        e = _posterior_edge(con, tau, high, rows, beta, h)
        low[rows] = np.where(e < high[rows], e, low[rows])
        high[rows] = np.where((e > high[rows]) & (e < tau[rows]), e, high[rows])
        if payoff != "report":
            pi[rows], P[rows], log_P[rows] = _constraint_counts(
                grid, con, tau, high, low, prior, rows)
        refined[rows] = True
    raw = aux[:, 7:8] + aux[:, 8:9]*np.hstack((low, high))
    partitions = tuple(PartitionSpec(t, l, "constraint", ref, front, u, bool(r))
                       for t, (l, u), r in zip(aux[:, 11], raw, refined))
    if payoff=="report":
        t = _report_experiment(grid, existing, admitted, indices, keys, site_keys, data, beta, ref,
                               partitions, high, low, models, normalize, both_bad, budget,
                               n_scenarios, obs_code, copula)
        return replace(t, omitted_count=total-len(f))
    sd = _sd(v, noise, np.arange(1, h+1))
    base = _improvement(f[:, 0], f[:, 1], front, pos)
    # Keep the physical levels used by the opening portfolio. Even a last-bit
    # change from re-adding the baseline can reorder equal portfolio totals.
    future = _area(f, sd, front, pos)
    log_area = np.column_stack((_log(base), _log_area(f, sd, front, pos, future)))
    area = np.column_stack((base, future))
    diff, steps = _objective_logs(f, sd, front, pos)
    fac = np.maximum(pi-(1.-beta), 0.)/beta
    log_L = log_area[:, grid.t] + _log(fac)
    peak = log_L.max()
    shift = float(peak) if np.isfinite(peak) and peak < -27. else 0.
    L = np.exp(log_L-shift) if shift else area[:, grid.t]*fac
    L0 = np.where(paid, L[:, 0], 0.)
    G, log_G = _forward(grid, P, L, L0, log_P, log_L, shift, pi=pi, beta=beta,
                        flat=~paid & ((noise == 0.) | (v == 0.)).all(1))
    log_G[L0 > 0.] += shift
    error = _paid_gains(grid, P, pi, beta, area, L0 > 0., G, log_G, shift,
                        log_diff_area=diff, log_area=log_area, log_P=log_P)
    reasons = np.full(len(f), None, dtype=object)
    zero = ~np.any(G > 0., axis=1)
    reasons[zero] = "no_increment"
    reasons[zero & (pi.max(1) <= 1.-beta)] = "bin_loss"
    reasons[zero & ~np.any(con.feasible & np.isfinite(con.log_weights), axis=1)] = "atom_support"
    reasons[zero & ~np.isfinite(log_area[:, 1:]).any(1)] = "physical_zero"
    reasons[zero & np.isfinite(log_G).any(1)] = "underflow"
    return FiniteTables(grid, P, L, L0, G, log_G, shift, partitions, indices, keys,
                        float(omitted), log_L, log_P, pi,
                        np.broadcast_to(f[:, None], (*L.shape, 2)),
                        (f, sd, front, pos, fac, ref, area), tuple(reasons), float(error.max()), total-len(f), beta,
                        row_errors=error, sign_active=(v[:,1]>0.),
                        log_area=log_area, log_step_area=np.column_stack((diff[:, 0], steps)))


# Finite portfolio solvers
def _prices(G, H, *, logs=False):
    """Prefix and suffix integer DPs. Slack is free at every capacity."""
    count, width = G.shape
    cap = np.arange(H+1)
    rem = cap[:, None]-np.arange(width)
    rem[rem < 0] = -1
    exact = G.dtype == object
    bad = -1 if exact else -np.inf
    table = np.full((2,count+1,H+2), bad, dtype=object if exact else float)
    if not logs:
        table[:,0,:-1] = 0
    back = np.empty((count,H+1),int)
    add = np.logaddexp if logs else np.add
    for j, row in enumerate(np.stack((G,G[::-1]),1)):
        options = add(table[:,j,rem],row[:,None])
        options[:,rem < 0] = bad
        table[:,j+1,:-1] = options.max(-1)
        back[j] = options[0].argmax(-1)
    blocks = np.zeros(count,int)
    c = H
    for j in range(count-1,-1,-1):
        blocks[j] = back[j,c]
        c -= blocks[j]
    r = cap[:,None]-cap
    options = add(table[0,:-1,None,:-1],table[1,-2::-1][:,r])
    options[:,r < 0] = bad
    return table[0,-1,H],blocks,options.max(-1)


def _segments(G, H, deletions=1):
    """Positive slopes of upper concave hulls, sorted once before deletions."""
    segments = []
    for j,row in enumerate(G.tolist()):
        hull = [(0,row[0])]
        for b,v in enumerate(row[1:],1):
            if v <= hull[-1][1]:
                continue
            while len(hull)>1:
                i,u = hull[-2]
                k,w = hull[-1]
                if (w-u)*(b-k) > (v-w)*(k-i):
                    break
                hull.pop()
            hull.append((b,v))
        for (i,u),(k,w) in zip(hull,hull[1:]):
            slope = (w-u)//(k-i) if G.dtype == object else (w-u)/(k-i)
            segments.append((slope,j,k-i))
    # Each deletion removes at most h units. No other segment can enter
    # the first H units of the relaxed solution.
    segments.sort(reverse=True)
    slopes,owners = [],[]
    for price,j,n in segments:
        slopes.extend([price]*n)
        owners.extend([j]*n)
        if len(slopes) >= H+deletions*(G.shape[1]-1):
            break
    return np.array(slopes+[0]*H, dtype=G.dtype if G.dtype == object else float),np.array(owners+[-1]*H)


def _lp_outside(G, H, probes):
    slopes, owner = _segments(G,H,probes.shape[1])
    keep = owner != probes[:,0,None]
    for j in probes.T[1:]:
        keep &= owner != j[:,None]
    ids = np.nonzero(keep & (keep.cumsum(1)<=H))[1]
    return slopes[ids].reshape(len(probes),H)


def portfolio(G,H):
    value,blocks,minus = _prices(G,H)
    slopes,_ = _segments(G,H)
    upper = float(slopes[:H].sum())
    return value,blocks,minus,float(slopes[H-1]),max(0.,upper-value)


@dataclass
class StoppingPlan:
    job: int
    partition: PartitionSpec
    stop_mask: np.ndarray
    Q_value: float
    F_static: float
    lp_upper: float
    lp_upper_gap: float
    omission_bound: float
    blocks: np.ndarray
    outside_gap: float
    log_Q: float
    static_block: int = 0
    global_lp_gap: float = 0.
    sign_masks: np.ndarray | None = None
    rate: float = 0.
    fixed_rate: float = 0.
    residual: float = 0.
    dinkelbach_iters: int = 0

# The upper sign can be far smaller than an ulp of the lower sign.
_GL_X, _GL_W = np.polynomial.legendre.leggauss(48)
_GL_X, _GL_W = (_GL_X+1.)*.5, _GL_W*.5
_PHI0 = 1./np.sqrt(2.*np.pi)


def _log_sign_parts(gap, sd, first):
    """Both log conditional positive parts, lower sign first.

    Evaluate Owen's formula where resolved. For a vanishing complement,
    integrate the positive density directly after rescaling its tail.
    """
    g, s, s1 = np.broadcast_arrays(np.asarray(gap, float), sd, first)
    base = _log_positive_part(g, s)
    d = np.divide(g, s, out=np.zeros_like(g), where=s > 0.)
    rho = np.minimum(1., np.divide(s1, s, out=np.zeros_like(g), where=s > 0.))
    b = np.sqrt((1.-rho)*(1.+rho))
    k = np.divide(rho, b, out=np.zeros_like(g), where=b > 0.)
    p = .5*ndtr(d) + owens_t(d, k)
    m = np.exp(-.5*d*d)*ndtr(-k*d) + rho*ndtr(
        np.divide(d, b, out=np.zeros_like(g), where=b > 0.))
    lower = 2.*(g*p+s*_PHI0*m)
    both = base+np.log(2.)
    upper = np.asarray(_logdiff(both, _log(lower)))
    # rho=1: the positive sign integrates only on [0,d].
    exact = (b == 0.) & (s > 0.)
    z = np.maximum(d[exact], 0.)
    upper[exact] = _log(s[exact]) + _log(z*erf(z/np.sqrt(2.))+2.*_PHI0*np.expm1(-.5*z*z))
    uncertain = (b > 0.) & (rho > 0.) & (s > 0.)
    small = uncertain & ((d < -5.) | (upper < both-12.))
    rare = small & (d <= 0.)
    if rare.any():
        # Write Z=d-x with x>=0. The decay length is O(b^2/|d|) in
        # the negative tail and O(b) at the origin.
        z, w = d[rare, None], b[rare, None]
        length = 48.*w/(1.-z/w)
        x = length*_GL_X
        kernel = z*x-.5*x*x+log_ndtr(k[rare, None]*(z-x))
        upper[rare] = (_log(s[rare])+np.log(2.*_PHI0)-.5*z[:, 0]**2
                       + 2.*np.log(length[:, 0])+_sum_log(kernel+np.log(_GL_X*_GL_W), 1))
    tiny = small & (d > 0.)
    if tiny.any():
        z = d[tiny, None]*_GL_X
        right = 2.*_PHI0*d[tiny]**2*((np.exp(-.5*z*z)*ndtr(k[tiny, None]*z)) @
                                      (_GL_W*(1.-_GL_X)))
        left = _PHI0*(1.-rho[tiny])+d[tiny]*np.arctan2(b[tiny], rho[tiny])/np.pi
        upper[tiny] = _log(s[tiny])+_log(left+right)
    upper = np.where(rho == 0., base, np.minimum(upper, base))
    return np.stack((_logdiff(both, upper), upper))


def sign_parts(gap, sd, first):
    return np.exp(_log_sign_parts(gap, sd, first))


def _sign_area_logs(tables):
    return _objective_logs(*tables.detail[:4], signed=True)[0]


def sign_areas(tables):
    return np.exp(_sign_area_logs(tables))

def _precise_prices(t, H):
    """Reconstruct outside differences before rounding their two totals.

    Use integer significands for the binary gains. Log-only gains get their
    own binary exponent. Empty gaps beyond the width of a significand plus
    the maximum portfolio carry can be compressed without changing the
    ordering of sums. 840 is divisible by every possible hull length.
    """
    values = []
    for (i, j), x in np.ndenumerate(t.G):
        if x > np.finfo(float).tiny:
            m, e = frexp(x)
            values.append((e, i, j, int(m*2**53)))
        elif np.isfinite(t.log_G[i, j]):
            y = t.log_G[i, j]-t.log_shift
            e = int(np.floor(y/np.log(2.)))+1
            values.append((e, i, j, int(np.exp(y-e*np.log(2.))*2**53)))
    units = np.zeros(t.G.shape, dtype=object)
    offsets, powers = [], []
    for e, i, j, mantissa in sorted(values):
        if not powers or e != powers[-1]:
            offsets.append(offsets[-1]+min(96, e-powers[-1]) if powers else 0)
            powers.append(e)
        units[i, j] = (840*mantissa) << offsets[-1]

    def as_log(v):
        if v <= 0:
            return -np.inf
        k = bisect_right(offsets, v.bit_length()-1)-1
        return log(v/((840*2**53) << offsets[k]))+powers[k]*log(2.)+t.log_shift

    _, blocks, outside = _prices(units, H)
    convert = np.vectorize(as_log, otypes=[float])
    return blocks, convert(outside), convert(np.diff(outside, axis=1)), units, outside


def _portfolio_data(tables, H, *, with_exact=False):
    G = tables.G
    value, blocks, minus = _prices(G, H)
    lp = _lp_outside(G, H, np.arange(len(G))[:, None])
    upper = np.column_stack((np.zeros(len(G)), lp.cumsum(1)))
    log_minus = exact = None
    if np.any(np.isfinite(tables.log_G) & (G <= np.finfo(float).tiny)):
        blocks, log_minus, correction, units, outside = _precise_prices(tables, H)
        exact = correction, units, outside
        small = minus <= np.finfo(float).tiny
        minus[small] = np.exp(log_minus[small]-tables.log_shift)
        if value <= np.finfo(float).tiny:
            total = np.logaddexp.reduce(tables.log_G[np.arange(len(G)), blocks])
            value = np.exp(total-tables.log_shift)
    result = value, blocks, minus, upper, log_minus
    return (*result, exact) if with_exact else result


def _prices_for_stopping(t, H, outside, upper, log_outside, exact=None):
    d = np.diff(outside, axis=1)
    ld = _log(d)+t.log_shift
    if log_outside is not None:
        # A common shift can erase a positive price in the rounded logs.
        lost = (outside[:, 1:] <= np.finfo(float).tiny) & np.isfinite(log_outside[:, 1:])
        ld[lost] = _logdiff(log_outside[:, 1:][lost], log_outside[:, :-1][lost])
    # Reconstruct hidden prices for the actual portfolio only. Independently
    # supplied curves may have the same shape and a different additive level.
    top = np.maximum(t.G, 0.).argmax(1)
    near = (d <= 1e-8*outside[:, 1:]) & (outside[:, 1:] > 0.)
    near &= np.arange(H) < (top.sum()-top)[:, None]
    if exact is not None:
        use = (d <= np.finfo(float).tiny) | near
        ld[use] = exact[0][use]
        d[use] = np.exp(ld[use]-t.log_shift)
    elif near.any() or log_outside is not None:
        _, log_minus, correction, _, _ = _precise_prices(t, H)
        match = np.isclose(np.exp(log_minus-t.log_shift), outside, rtol=1e-12, atol=0.)
        if log_outside is not None:
            match &= np.isclose(log_minus, log_outside, rtol=1e-12, atol=1e-12)
        use = match[:, 1:] & match[:, :-1] & (outside[:, :1] == 0.)
        use &= (d <= np.finfo(float).tiny) | near
        ld[use] = correction[use]
        d[use] = np.exp(ld[use]-t.log_shift)
    return d, ld, upper-outside


def _local_increments(t):
    """Probability-weighted crossings and the deterministic area increment."""
    g = t.grid
    n = g.layers[-1][0]
    children = g.CHILD[:n]
    if t.switch_gains is not None:
        return t.switch_gains, None, None
    if not t.detail:
        return t.P[:, :n]*(t.L[:, children]-t.L[:, :n, None]), None, None
    # E[(p'-a)+] - (p-a)+ equals the expected crossing of the
    # opposite side of a, since E[p'|p] = p. This removes roundoff
    # on subtrees that remain entirely on one side of the threshold.
    cutoff = 1.-t.beta
    gap = t.pi[:, children]-cutoff
    cross = np.maximum(np.where(t.pi[:, :n, None] >= cutoff, -gap, gap), 0.)
    depth = g.t[:n]
    fac = t.detail[4][:, :n]
    areas = t.detail[-1]
    la = t.log_area if t.log_area is not None else _log(areas)
    ls = t.log_step_area
    if ls is None:
        gain, steps = _objective_logs(*t.detail[:4])
        ls = np.column_stack((gain[:, 0], steps))
    # Scale only after combining factors on rows where the area alone
    # would overflow. The reward and its weighted increments remain finite.
    risky = np.max(la, axis=1)-t.log_shift > 700.
    if t.log_shift:
        areas = np.exp(la-t.log_shift, out=np.zeros_like(la), where=~risky[:, None])
    steps = np.exp(ls-t.log_shift, out=np.zeros_like(ls), where=~risky[:, None])
    local = t.P[:, :n]*(cross*(areas[:, depth+1]/t.beta)[:, :, None])
    change = steps[:, depth]*fac
    if risky.any():
        local[risky] = np.exp(t.log_P[risky, :n]+_log(cross[risky]/t.beta)
                              +la[risky][:, depth+1, None]-t.log_shift)
        change[risky] = np.exp(ls[risky][:, depth]+_log(fac[risky])-t.log_shift)
    if t.martingale_error > 1e-13:
        error = t.row_errors
        if error is None:
            residual = np.einsum("ijk,ijk->ij", t.P[:, :n], t.pi[:, children]) - t.pi[:, :n]
            error = np.max(np.abs(residual), 1)
        failed = error > 1e-13
        local[failed] = t.P[failed, :n]*(t.L[failed][:, children]-t.L[failed, :n, None])
        change[failed] = 0.
    else:
        failed = np.zeros(len(t.P), bool)
    return local, change, (cross, la, ls, failed)


def _surplus(t, H, prices, commitment=None):
    """Return expected extra value after draw one, LP slack and stop masks."""
    g = t.grid
    d, ld, outside_gap = prices
    C = np.zeros_like(t.L)
    stop = np.ones_like(C, bool)
    positive = (t.L > 0.) | np.isfinite(t.log_L)
    reachable = np.isfinite(t.log_P)
    terms, change, decomposition = _local_increments(t)

    # Compute the LP premium relative to the integer policy. Both stopping
    # and continuing are feasible in the relaxation, as is the policy itself.
    slack = np.zeros_like(C)
    slack[:, g.layers[-1]] = np.maximum(0., outside_gap[:, H-g.h, None])
    if commitment is not None:
        job, duration = commitment
        regret = np.zeros(len(g.t))

    tiny = np.finfo(float).tiny
    rare = (np.isfinite(t.log_L) & (t.L < tiny)).any(1)
    rare |= (reachable & (t.P < tiny)).any((1, 2))
    rare |= (np.isfinite(ld) & (d <= tiny)).any(1)
    if decomposition is not None:
        cross, la, ls, failed = decomposition
        rare |= (np.isfinite(ls) & (ls-t.log_shift < np.log(tiny)+40.)).any(1)
    ids = np.flatnonzero(rare)
    log_C = np.full((len(ids), C.shape[1]), -np.inf)
    for layer in g.layers[-2:0:-1]:
        c = H-g.t[layer[0]]
        children = g.CHILD[layer]
        p = t.P[:, layer]
        live = (reachable[:, layer] & positive[:, children]).any(2)
        positive[:, layer] |= live
        local = terms[:, layer]
        inc = local.sum(2)
        if change is not None:
            inc += change[:, layer]
        future = p*C[:, children]
        price = d[:, c-1, None]
        net = inc + future.sum(2) - price
        # Re-sum opposing terms at a close decision, without a tie band.
        size = np.maximum(np.abs(inc), price)
        near = live & (np.abs(net) <= 1e-13*np.maximum(1., size))
        negative = (local < 0.).any(2)
        near &= negative | ((price > 0.) & ((inc != 0.) | (future > 0.).any(2)))
        for j, k in zip(*np.nonzero(near)):
            move = 0. if change is None else change[j, layer[k]]
            net[j, k] = fsum((*local[j, k], move, *future[j, k], -price[j, 0]))
        take = live & (net > 0.)
        C[:, layer] = np.where(take, net, 0.)

        if len(ids):
            # Center in log coordinates as well. Split the signed one-step
            # differences into positive and negative parts before summing.
            idx = ids[:, None], layer
            lp = t.log_P[idx]
            minus = ld[ids, c-1, None]
            if t.switch_delta is not None:
                # Use the same child-wise report contrast before multiplying
                # by a probability that may have underflowed to zero.
                up = np.logaddexp(_log(t.switch_delta[idx]), log_C[:, children])
                plus = _sum_log(lp+up, 2)
            elif decomposition is None or failed[ids].any():
                now = t.log_L[idx][:, :, None]
                nxt = t.log_L[ids][:, children]
                up = np.logaddexp(_logdiff(nxt, now), log_C[:, children])
                plus = _sum_log(lp+up, 2)
                minus = np.logaddexp(minus, _sum_log(lp+_logdiff(now, nxt), 2))
            if decomposition is not None:
                depth = g.t[layer[0]]
                crossing = _sum_log(lp+_log(cross[idx]/t.beta), 2)+la[ids, depth+1, None]
                move = ls[ids, depth, None]+_log(t.detail[4][idx])
                stable = np.logaddexp(np.logaddexp(crossing, move),
                                      _sum_log(lp+log_C[:, children], 2))
                if failed[ids].any():
                    use = ~failed[ids]
                    plus[use] = stable[use]
                    minus[use] = ld[ids[use], c-1, None]
                else:
                    plus = stable
            # Keep the compensated linear comparison whenever resolved.
            hidden = (size[ids] <= tiny) & (np.abs(net[ids]) <= tiny) & live[ids]
            take[ids] = np.where(hidden, plus > minus, take[ids])
            log_C[:, layer] = np.where(hidden, _logdiff(plus, minus),
                                       _log(C[idx])+t.log_shift)
            C[idx] = np.where(hidden, np.exp(log_C[:, layer]-t.log_shift), C[idx])
        stop[:, layer] = ~take

        # Subtract the integer optimum from both LP actions. On the
        # continuation branch net-C = min(net,0), exactly zero if taken.
        pay = np.einsum('ijk,ijk->ij', p, slack[:, children]) + np.minimum(net, 0.)
        leave = outside_gap[:, c, None]-C[:, layer]
        slack[:, layer] = np.maximum(0., np.maximum(leave, np.where(live, pay, 0.)))
        if commitment is not None:
            # Price the loss of the funded fixed schedule directly. Its
            # stopping decision forgoes C, its forced draws forgo -net
            # wherever stopping would have been optimal.
            depth = g.t[layer[0]]
            if depth == duration:
                regret[layer] = C[job, layer]
            elif depth < duration:
                regret[layer] = (p[job]*regret[children]).sum(1) - np.minimum(net[job], 0.)

    children = g.CHILD[0]
    extra = (t.P[:, 0]*C[:, children]).sum(1)
    premium = (t.P[:, 0]*slack[:, children]).sum(1)
    if commitment is not None:
        premium[job] += t.P[job, 0] @ regret[children]
    log_extra = _log(extra)+t.log_shift
    if len(ids):
        log_extra[ids] = _sum_log(t.log_P[ids, 0]+log_C[:, children], 1)
        extra[ids] = np.exp(log_extra[ids]-t.log_shift)
    return extra, premium, stop, log_extra


def _roots(t, H, outside, log_outside, extra, premium, log_extra):
    # The first draw is mandatory. Its unconditional net value is already
    # integrated in G, including for paid sites and sign-conditioned policies.
    root = outside[:, H-1]
    q = root + (t.G[:, 1]+extra)
    log_q = _log(q)+t.log_shift
    log_root = _log(root)+t.log_shift if log_outside is None else log_outside[:, H-1]
    nonneg = (t.L0 == 0.) | (t.G[:, 1] >= 0.)
    log_q[nonneg] = np.logaddexp(log_root[nonneg],
                                 np.logaddexp(t.log_G[nonneg, 1], log_extra[nonneg]))
    small = nonneg & (q <= np.finfo(float).tiny)
    q[small] = np.exp(log_q[small]-t.log_shift)
    return q, q+premium, log_q


def stopping_values(tables, H, outside, upper, log_outside=None, *, prices=None):
    """Mandatory first purchase, then count-adapted integer and LP stopping."""
    t = tables
    if prices is None:
        prices = _prices_for_stopping(t, H, outside, upper, log_outside)
    extra, premium, stop, log_extra = _surplus(t, H, prices)
    q, bound, log_q = _roots(t, H, outside, log_outside, extra, premium, log_extra)
    return q, bound, stop, log_q


def _site_key(tables, j):
    return tables.keys[j] if len(tables.keys) else (j,)


def _static_choice(tables, blocks, minus):
    funded = np.flatnonzero(blocks)
    if not len(funded):
        return min(range(len(blocks)), key=lambda j: _site_key(tables, j))
    return min(funded, key=lambda i: (minus[i, -1], _site_key(tables, i)))


def _plan(t, H, mode):
    value, blocks, minus, upper, logs, exact = _portfolio_data(t, H, with_exact=True)
    prices = _prices_for_stopping(t, H, minus, upper, logs, exact)
    deletion = minus if exact is None else exact[2]
    commitment = None
    if mode in ("commit", "fixed_stage"):
        # Deletion values compare portfolio sums. Resolve near ties before
        # either sum rounds, including ordinary-scale gains.
        funded = np.flatnonzero(blocks)
        if exact is None and len(funded) > 1:
            cost = np.sort(minus[funded, -1])
            if cost[1]-cost[0] <= 1e-13*max(cost[1], value):
                blocks, _, _, _, deletion = _precise_prices(t, H)
        j = _static_choice(t, blocks, deletion)
        commitment = j, max(1, blocks[j])
    if mode == "first_sign" and t.grid.h > 1:
        results = []
        fac = _log(t.detail[4])
        levels, steps = _objective_logs(*t.detail[:4], signed=True)
        for areas, delta in zip(levels, steps):
            log_L = t.log_L.copy()
            log_L[:, 1:] = areas[:, t.grid.t[1:]-1]+fac[:, 1:]
            la = np.column_stack((_log(t.detail[-1][:, 0]), areas))
            branch = replace(t, L=np.exp(log_L-t.log_shift), log_L=log_L,
                             detail=(*t.detail[:-1], np.exp(la)), log_area=la,
                             log_step_area=np.column_stack((areas[:, 0], delta)))
            results.append(_surplus(branch, H, prices))
        extras, premiums, masks, log_extras = map(np.asarray, zip(*results))
        # Only nonnegative continuation surpluses depend on the sign.
        extra, premium = extras.mean(0), premiums.mean(0)
        log_extra = _sum_log(log_extras, 0)-np.log(2.)
    else:
        extra, premium, mask, log_extra = _surplus(t, H, prices, commitment)
        if mode == "first_sign":
            masks = np.broadcast_to(mask, (2, *mask.shape))
    q, bound, log_q = _roots(t, H, minus, logs, extra, premium, log_extra)
    lp_static = _segments(t.G, H)[0][:H].sum()
    sign_masks = None
    if mode in ("stopping", "first_sign"):
        peak = q.max()
        if peak > np.finfo(float).tiny:
            ids = np.flatnonzero(peak-q <= 1e-13*peak)
        elif np.isfinite(log_q).any():
            anchor = log_q.max()
            ids = np.flatnonzero(np.isfinite(log_q) &
                                 (anchor-log_q <= 1e-11*max(1., abs(anchor))))
        else:
            ids = np.flatnonzero(q == peak)
        if len(ids) > 1 and np.isfinite(log_q[ids]).any():
            # The window only shortlists contenders. Restoring a rounded
            # outside total can split a true static tie at any magnitude.
            if np.isneginf(log_extra[ids]).all() and (t.G[ids, 1] >= 0.).all():
                if exact is None:
                    _, _, _, units, deletion = _precise_prices(t, H)
                else:
                    _, units, deletion = exact
                totals = deletion[ids, H-1]+units[ids, 1]
            elif peak > np.finfo(float).tiny:
                totals = np.array([fsum((t.G[i, 1], extra[i], minus[i, H-1], -value)) for i in ids])
            else:
                roots = logs[:, H-1] if logs is not None else _log(minus[:, H-1])+t.log_shift
                terms = np.stack((roots[ids], t.log_G[ids, 1], log_extra[ids]), axis=1)
                totals = np.array([fsum((*row, -1.)) for row in np.exp(terms-anchor)])
            ids = ids[totals == totals.max()]
        j = min(ids, key=lambda i: (deletion[i, -1], _site_key(t, i)))
        gain, log_value = q[j], log_q[j]
        if mode == "first_sign":
            sign_masks = masks[:, j].copy()
            stop = sign_masks[0]
        else:
            stop = mask[j]
    else:
        gain = value
        bound[j] = gain + premium[j]
        log_value = float(_log(value)+t.log_shift)
        if value <= np.finfo(float).tiny and logs is not None:
            log_value = float(np.logaddexp.reduce(t.log_G[np.arange(len(blocks)), blocks]))
        stop = t.grid.t >= max(1, blocks[j])
    envelope = max(lp_static, bound.max())
    scale = np.exp(t.log_shift)
    return StoppingPlan(int(j), t.partitions[j] if t.partitions else None, stop,
                        float(gain*scale), float(value*scale), float(bound[j]*scale),
                        float((bound[j]-gain)*scale), t.omission_bound, blocks,
                        float((upper[j]-minus[j]).max()*scale), float(log_value),
                        int(blocks[j]), float((envelope-gain)*scale), sign_masks)


def first_sign_plan(tables, H):
    """Buy before seeing signs, then use the observed branch for all stopping."""
    return _plan(tables, H, "first_sign")


def stopping_plan(tables, H, mode="stopping", *, pricing="integer"):
    if pricing=="rate" or (pricing=="commit" and tables.switch_gains is not None):
        return _rate_plan(tables, commit=pricing=="commit")
    if pricing=="commit":
        mode = "commit"
    if mode not in ("stopping", "first_sign", "commit", "fixed_stage"):
        raise ValueError(mode)
    return _plan(tables, H, mode)

def _canonical_front(y, include):
    """Batched pareto_indices after lexicographic (x, y) sorting."""
    best = np.minimum.accumulate(np.where(include, y, 1.), axis=1)
    return np.diff(best, prepend=1., axis=1) < 0.


def _front_area(x, y, front, left=None, bottom=None):
    """HV or the improvement of (left,bottom) against each canonical front."""
    # Only front points define strip boundaries. Sequential addition keeps
    # the reduction order fixed even when the number of padded sites changes.
    edge = np.minimum.accumulate(np.where(front, x, 1.)[:, ::-1], axis=1)[:, ::-1]
    if left is None:
        strips = np.diff(edge, append=1., axis=1)*(1.-y)
    else:
        # Integrate the part of the query rectangle below the remaining
        # frontier, including the interval preceding its first point.
        width = np.diff(np.maximum(edge, left), append=1., axis=1)
        strips = width*np.maximum(y-bottom, 0.)
        initial = np.maximum(edge[:, 0]-left[:, 0], 0.)*(1.-bottom[:, 0])
        return initial + strips.cumsum(axis=1)[:, -1]
    return strips.cumsum(axis=1)[:, -1]


def report_utility(f, feasible, beta=.25):
    """Feasible HV minus the sum of direct infeasible exclusive areas."""
    f, ok = np.asarray(f, float), np.asarray(feasible, bool)
    shape, n = f.shape[:-2], f.shape[-2]
    if not n:
        return np.zeros(shape)
    x, y = f.reshape(-1, n, 2).transpose(2, 0, 1)
    order = np.lexsort((y, x))
    x, y, ok = (np.take_along_axis(v, order, axis=1) for v in (x, y, ok.reshape(-1, n)))
    inside = (x < 1.) & (y < 1.)
    hv = _front_area(x, y, _canonical_front(y, inside & ok))
    # A dominated point has no exclusive area, but deleting its dominator
    # may expose it. Rebuild each deletion front from the full set.
    candidates = _canonical_front(y, inside) & ~ok
    candidates[:, :-1] &= (x[:, :-1] != x[:, 1:]) | (y[:, :-1] != y[:, 1:])
    rows, cols = np.nonzero(candidates)
    if len(rows):
        keep = inside[rows]
        keep[np.arange(len(rows)), cols] = False
        front = _canonical_front(y[rows], keep)
        exclusive = _front_area(x[rows], y[rows], front,
                                x[rows, cols, None], y[rows, cols, None])
        # nonzero traverses each report in canonical coordinate order.
        hv -= (1.-beta)/beta * np.bincount(rows, weights=exclusive, minlength=len(hv))
    return hv.reshape(shape)


def copula_bins(a, b, rho):
    """Conditional probabilities ordered by 2*exceed + objective_2_above."""
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
    p = bvnorm_cdf(ndtri(a), ndtri(b), rho) if rho else a*b
    p = np.clip(p, np.maximum(0., a+b-1.), np.minimum(a,b))
    p = np.where((a == 1.) | (b == 1.), np.minimum(a,b), p)
    last = np.maximum((1.-a)-(b-p), 0.)
    last = np.where((a==1.) | (b==1.), 0., last)
    return np.stack((p, a-p, b-p, last), axis=-1)


def _copula_panels(grid):
    """Cache the frozen bvnorm_cdf quadrature geometry on the fixed grid."""
    end = np.arccos(np.abs(grid))
    upper = np.pi/2
    panels = []
    while (end < upper).any():
        i = np.flatnonzero(end < upper)
        width = upper - np.maximum(end[i], upper/2)
        u = upper - width[:, None]*_cdf_nodes
        panels.append((i, width[:, None], np.cos(u)[:, None], np.sin(u)[:, None]))
        upper /= 2
    return panels


class CopulaHistory:
    """Fit on completed first symbols. The realized predictive score uses
    the correlation frozen before observing that symbol.
    """
    rho_grid = np.linspace(-.95, .95, 39)
    _fisher = np.arctanh(rho_grid)
    _panels = _copula_panels(rho_grid)

    def __init__(self, fitted=True):
        self.fitted = fitted
        self.rho = 0.
        self.logscore_gain = 0.
        self.history = []
        self.cum_ll = np.zeros_like(self.rho_grid)
        self._score = np.zeros_like(self.rho_grid)

    def update(self, data, j, z):
        if not self.fitted:
            return
        a, b, weights = data
        # Reflect observed upper tails into a lower quadrant.
        u = a[j] if z<2 else 1.-a[j]
        v = b[j] if z%2 == 0 else 1.-b[j]
        sign = 1. if z in (0,3) else -1.
        x, y = ndtri(u), ndtri(v)
        floor = np.finfo(float).tiny
        if self.rho:
            score = max(bvnorm_cdf(x,y,sign*self.rho) @ weights, floor)
            self.logscore_gain += float(np.log(score)-np.log(max((u*v)@weights, floor)))
        self.history.append((x, y, int(z), _log(weights)))
        # Integrate over scenarios before taking the log. Only the new
        # episode contributes work, regardless of the number of earlier fits.
        grid = self.rho_grid
        finite = np.isfinite(x) & np.isfinite(y)
        px, py = ndtr(x), ndtr(y)
        cdf = np.tile(px*py, (len(grid), 1))
        x, y = x[finite], y[finite]
        for i, width, cos, sin in self._panels:
            direction = sign*np.sign(grid[i, None])
            zeta = ((direction*y)[:, :, None] - x[:, None]*cos)/sin
            density = np.exp(-.5*(x[:, None]**2 + zeta**2))
            cdf[np.ix_(i, finite)] += direction*width*(density @ _cdf_weights)
        mass = np.clip(cdf, np.maximum(px+py-1., 0.), np.minimum(px, py)) @ weights
        ll = self.cum_ll
        ll += np.log(np.maximum(mass, floor))

        # Plackett's identity gives the score in Fisher coordinates at the
        # same grid points. Atomic margins have zero correlation derivative.
        v = 1.-grid**2
        q = (x*x + y*y - 2*sign*grid[:, None]*(x*y)) / v[:, None]
        deriv = sign*np.sqrt(v)/(2*np.pi) * (np.exp(-.5*q) @ weights[finite])
        self._score += np.divide(deriv, mass, out=np.zeros_like(mass), where=mass>floor)
        self.rho = float(self._refine(int(ll.argmax())))

    def _refine(self, k):
        """Solve one local three-point score parabola inside the winning bracket."""
        grid, ll, g = self.rho_grid, self.cum_ll, self._score
        if ll.min() == ll[k]:
            return 0.
        i = k - int(g[k] < 0.)
        if i < 0 or i+1 == len(grid) or not (g[i] > 0. > g[i+1]):
            return grid[k]
        # Match both endpoint scores and infer the midpoint by Simpson's
        # rule so the parabola integrates to the exact log-likelihood change.
        a, b = g[i:i+2]
        t, end = self._fisher[i:i+2]
        c = 6*((ll[i+1]-ll[i])/(end-t) - .5*(a+b))
        # Root of a*(1-u) + b*u + c*u*(1-u) on the unit interval.
        d = a-b-c
        disc = np.sqrt((a+b+c)**2 - 4*a*b)
        u = 2*a/(disc+d) if d >= 0. else (disc-d)/(2*c)
        return np.tanh(t + u*(end-t))


def _switch_delta(grid, estimates, winners):
    """Center continuation at the report optimal at the parent node.

    The conditional expected change of that fixed report is exactly zero.
    Subtract before averaging so an unchanged winner gives bitwise zero.
    """
    n = grid.layers[-1][0]
    child = grid.CHILD[:n]
    rows = np.arange(len(estimates))[:, None, None]
    previous = estimates[rows, child, winners[:, :n, None]]
    optimal = estimates[rows, child, winners[:, child]]
    return optimal-previous


def _fixed_gains(grid, P, immediate):
    """Expected sum of one-step gains, all fixed durations at once."""
    mass = np.zeros(P.shape[:2])
    mass[:, 0] = 1.
    gains = np.zeros((len(P), grid.h+1))
    for b, layer in enumerate(grid.layers[:-1], 1):
        gains[:, b] = gains[:, b-1] + np.einsum('ij,ij->i', mass[:, layer], immediate[:, layer])
        if b < grid.h:
            for k in range(4):
                mass[:, grid.CHILD[layer,k]] += mass[:, layer]*P[:, layer,k]
    return gains


def report_tables(grid, weights, emissions, utilities, available, site_keys=None,
                  *, log_emissions=None):
    """Freeze a matched paid baseline and optimize after Bayesian updating."""
    util = np.asarray(utilities)
    lp = _log(emissions) if log_emissions is None else log_emissions
    lw = np.broadcast_to(_log(weights), lp.shape[:2])
    means, P, log_P = _posterior(grid, lw, lp, util)
    winners = np.argmax(means, axis=2)
    winners[:, 0] = np.where(available, means[:, 0], -np.inf).argmax(1)
    # A paid report optimal in every scenario remains optimal after every
    # observation. A rare strict advantage can round to a tie in a posterior
    # average and spuriously switch back to this same report one step later.
    dominant = available & (util == util.max(axis=2, keepdims=True)).all(axis=1)
    fixed = dominant.any(axis=1)
    winners[fixed] = dominant[fixed].argmax(axis=1)[:, None]
    V = np.take_along_axis(means, winners[..., None], axis=2)[..., 0]
    delta = _switch_delta(grid, means, winners)
    terms = P[:, :delta.shape[1]]*delta
    G = _fixed_gains(grid, P, terms.sum(2))
    keys = tuple(site_keys) if site_keys is not None else ()
    return FiniteTables(grid, P, V, V[:,0], G, _log(G), 0.,
                        (), (), keys, 0., _log(V), log_P, None, None,
                        switch_gains=terms, switch_delta=delta)


def _report_library(C, D, jobs):
    """Map each local library to a shared inventory of immutable site sets."""
    C, D = frozenset(C), frozenset(D)
    ids, menus, allowed = {}, [], []
    for j, paid in jobs:
        base = [frozenset(), C, D, C-{j}]
        full = list(dict.fromkeys([*base, C|{j}, D|{j}, frozenset([j])]))
        menus.append([ids.setdefault(s,len(ids)) for s in full])
        allowed.append([paid or s in base for s in full])
    width = max(map(len, menus))
    columns = np.zeros((len(menus), width), int)
    available = np.zeros_like(columns, bool)
    for i, menu in enumerate(menus):
        columns[i, :len(menu)] = menu
        available[i, :len(menu)] = allowed[i]
    return tuple(ids), columns, available


def _alternative(existing, C, both_bad, beta, budget):
    if not len(C):
        return C
    f, pi = existing[0], existing[3].copy()
    path = f[C]
    exclusive = np.diff(path[:,0],append=1.)*(-np.diff(path[:,1],prepend=1.))
    pi[C[exclusive.argmax()]] = 0.
    return select_two_cover_frontier(f, pi, both_bad, beta, budget).indices


def _scenario_utilities(scenarios, sets, beta):
    size = max(map(len, sets))
    ids = np.zeros((len(sets), size), int)
    mask = np.zeros_like(ids, bool)
    for i, sites in enumerate(sets):
        ids[i, :len(sites)] = sorted(sites)
        mask[i, :len(sites)] = True
    batch = np.where(mask[None, ..., None], scenarios.f[:, ids], 1.)
    return report_utility(batch, scenarios.feasible[:, ids], beta).T


def _report_experiment(grid, existing, C, indices, keys, site_keys, data, beta, ref,
                       partitions, high, low, models, normalize, both_bad, budget,
                       n_scenarios, obs_code, copula):
    start = perf_counter()
    D = _alternative(existing, C, both_bad, beta, budget)
    # Use one coordinate per site, including a paid job that is already in C.
    n = len(existing[0])
    jobs = [(i if k=="replicate" else i+n, k=="replicate") for k,i in indices]
    ids = sorted(set(C) | set(D) | {i for i,_ in jobs})
    lookup = {i:k for k,i in enumerate(ids)}
    sites = np.array([site_keys[0][i] if i<n else site_keys[1][i-n] for i in ids])
    local_jobs = [(lookup[i], paid) for i, paid in jobs]
    where = np.array([j for j, _ in local_jobs])
    sets, columns, available = _report_library(map(lookup.get,C), map(lookup.get,D), local_jobs)
    draws = coupled_scenarios(models, normalize(sites), ref, n_scenarios=n_scenarios)
    U = _scenario_utilities(draws, sets, beta)
    utilities = U[columns].transpose(0,2,1)
    f, aux = data[0], data[-1]
    copula_data = None
    if obs_code=="constraint4":
        atoms = ConstraintAtoms(np.broadcast_to(_log(draws.weights), (len(where),n_scenarios)),
                                *(x[:, where].T for x in (draws.feasible, draws.mu, draws.sd,
                                                          draws.b, draws.kappa, draws.log_event,
                                                          draws.log_safe)))
        bins = _bin_logs(atoms, aux[:,5:6], high, low)
    elif obs_code=="joint_copula":
        a = np.exp(draws.log_safe[:,where].T)
        gap = f[:,1:2]-draws.f[:,where,1].T
        sd = np.sqrt(draws.nu2[where])[:,None]
        b = ndtr(np.divide(gap, sd, where=sd>0., out=np.where(gap>=0., np.inf, -np.inf)))
        bins = _log(copula_bins(a,b,copula.rho))
        copula_data = a,b,draws.weights
        partitions = tuple(PartitionSpec(t, m*ref[1], obs_code, ref, existing[0][C], 0.)
                           for t,m in zip(aux[:,11], f[:,1]))
    else:
        raise ValueError(obs_code)
    scenario_time = perf_counter()-start
    tables = report_tables(grid, draws.weights, None, utilities, available, keys, log_emissions=bins)
    return replace(tables, partitions=partitions, indices=indices, scenario_time=scenario_time,
                   copula_data=copula_data, beta=beta, f=f, zero_reasons=tuple(
                       "no_switch" if not row.any() else None for row in tables.G))


@dataclass(frozen=True)
class RateResult:
    job: int
    rate: float
    fixed_rate: float
    residual: float
    dinkelbach_iters: int
    stop_mask: np.ndarray
    duration: float
    explore: bool
    fixed_job: int
    fixed_duration: int


def _best(values, keys):
    tied = np.flatnonzero(values == values.max())
    if len(tied) == 1 or keys is None or not len(keys):
        return int(tied[0])
    return int(min(tied, key=lambda i: keys[i]))


def _fixed_rate(G, keys):
    rates = G[:, 1:]/np.arange(1, G.shape[1])
    j = _best(rates.max(1), keys)
    b = int(rates[j].argmax()+1)
    return float(rates[j,b-1]), j, b


def solve_rate_stopping(grid, P, V, site_keys=None, *, immediate=None, gains=None):
    """Fractional Snell recursion with a compulsory first draw.

    Carry expected *incremental* reward relative to the stopping payoff V
    at each node. This is equivalent to carrying W and subtracting V, while
    permitting exact centering at each fixed local report before summation.
    """
    if immediate is None:
        n = grid.layers[-1][0]
        delta = V[:, grid.CHILD[:n]]-V[:, :n, None]
        immediate = np.einsum('ijk,ijk->ij', P[:, :n], delta)
    if gains is None:
        gains = _fixed_gains(grid, P, immediate)
    fixed, fj, fb = _fixed_rate(gains, site_keys)
    lo, hi = max(0., fixed), np.inf
    rho = lo
    W = np.zeros_like(P[:,:,0], dtype=float)
    D = np.zeros_like(W)
    stop = np.ones_like(W, bool)
    layers = [(layer, grid.CHILD[layer], P[:,layer], immediate[:,layer])
              for layer in grid.layers[-2::-1]]
    for it in range(1,65):
        for layer, child, p, step in layers:
            reward = step + np.einsum("ijk,ijk->ij", p, W[:, child])
            duration = 1.+np.einsum("ijk,ijk->ij", p, D[:, child])
            act = (reward-rho*duration > 0.) if layer[0] else np.ones_like(reward, bool)
            W[:,layer] = np.where(act, reward, 0.)
            D[:,layer] = np.where(act, duration, 0.)
            stop[:,layer] = ~act
        z = W[:,0]-rho*D[:,0]
        j = _best(z, site_keys)
        residual = float(z[j])
        ratio = float(W[j,0]/D[j,0])
        lo = max(lo, ratio)
        hi = min(hi, rho+max(0., residual))
        explore = rho<=0. and residual<=0.
        if explore or lo>=hi or (rho>0. and abs(residual) <= 1e-12*rho):
            return RateResult(j, rho, fixed, residual, it, stop[j].copy(),
                              float(D[j,0]), explore, fj, fb)
        rho = min(hi, max(lo, ratio))
    raise ArithmeticError("Fractional Snell bracket did not converge")


def verify_rate_lp(grid, P, V, rate, tol=1e-12):
    """Evaluate the least super-solution and compulsory-root inequalities."""
    W = np.array(V, dtype=float)
    for layer in grid.layers[-2:0:-1]:
        cont = np.einsum('ijk,ijk->ij', P[:,layer], W[:,grid.CHILD[layer]])-rate
        W[:,layer] = np.maximum(V[:,layer], cont)
    n = grid.layers[-1][0]
    cont = np.einsum('ijk,ijk->ij', P[:, :n], W[:,grid.CHILD[:n]])-rate
    return bool(np.all(W >= V-tol) and np.all(W[:, :n] >= cont-tol))


def _rate_plan(t, commit):
    scale = np.exp(t.log_shift)
    if commit:
        rate, j, duration = _fixed_rate(t.G, t.keys)
        fixed, residual, it = rate, 0., 0
        mask = t.grid.t >= duration
    else:
        terms, change, _ = _local_increments(t)
        move = terms.sum(2)
        if change is not None:
            move += change
        # The first-draw level includes the value of purchasing a new site.
        move[:, 0] = t.G[:,1]
        solution = solve_rate_stopping(t.grid, t.P, t.L, t.keys,
                                       immediate=move, gains=t.G)
        j, mask, rate = solution.job, solution.stop_mask, solution.rate
        residual, it, fixed = solution.residual, solution.dinkelbach_iters, solution.fixed_rate
        duration = int((t.G[j,1:]/np.arange(1,t.grid.h+1)).argmax())+1
    blocks = np.zeros(len(t.G), int)
    blocks[j] = duration
    return StoppingPlan(j, t.partitions[j] if t.partitions else None, mask,
                        rate*scale, fixed*scale, rate*scale, 0., 0., blocks, 0.,
                        float(_log(rate)+t.log_shift), duration,
                        rate=rate*scale, fixed_rate=fixed*scale,
                        residual=residual*scale, dinkelbach_iters=it)

