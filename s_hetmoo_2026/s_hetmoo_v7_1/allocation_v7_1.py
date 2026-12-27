"""Physical terminal utility and the common finite observation experiment."""

from dataclasses import dataclass, replace
from math import factorial, frexp, fsum, log
from bisect import bisect_right

import numpy as np
from scipy.special import owens_t, erf, erfcx, log_ndtr, ndtr, ndtri, ndtri_exp

from s_hetmoo_v3.fh_chv_kg import bvnorm_cdf, pareto_indices
from .surrogate_v7_1 import (_scale_crossings, _support_factor, _support_intervals,
                             chance_from_moments, conditional_boundary, link, psd_root)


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


def predict_menu(models=None, ref=None, U=None, *, moments=None):
    if moments is not None:
        # The proposal pass already evaluated both objective GPs and the
        # full joint covariance. Discard its approximate feasibility scores.
        (f, v, noise, _, _, V, aux), offset, unit, tau = moments
        lam, threshold, za = aux[0, 4:7]
        chance = chance_from_moments(aux[:, 0], aux[:, 1], V, aux[0, 2:4],
                                     threshold, za, lam, offset, unit, tau)
        return f, v, noise, *chance
    f, v, noise = [np.column_stack(pair) for pair in zip(*(m.predict(U) for m in models[:2]))]
    return f/ref, v/ref**2, noise/ref**2, *models[2].predict_chance(U)[:-1]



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


def _posterior(grid, log_w, log_bins, features):
    """Integrate features and predict the next bin, retaining tiny log masses."""
    # Multiplication by zero counts must annihilate even a log probability of -inf.
    finite = np.isfinite(log_bins)
    loglik = np.where(finite, log_bins, 0.) @ grid.N.T
    if not finite.all():
        loglik[(~finite).astype(float) @ grid.N.T > 0.] = -np.inf
    loglik += log_w[..., None]
    mode = np.max(loglik, axis=1, keepdims=True)
    loglik -= np.where(np.isfinite(mode), mode, 0.)
    weights = np.exp(loglik)
    total = weights.sum(axis=1, keepdims=True)
    weights /= np.where(total > 0., total, 1.)
    pred = weights.transpose(0, 2, 1) @ np.exp(log_bins)
    log_pred = _log(pred)
    # Only redo endangered dot products in log space.
    if (pred < 1e-270).any():
        i, s, k = np.where((pred < 1e-270) & (total[:, 0, :, None] > 0.))
        log_pred[i, s, k] = (_sum_log(loglik[i, :, s]+log_bins[i, :, k], 1)
                             - np.log(total[i, 0, s]))
    means = weights.transpose(0, 2, 1) @ features
    return means, pred, log_pred


def _forward(grid, P, L, L0, log_P, log_L, shift=0.):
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
        parts = _log_sign_parts(gap, s, s[:, :, :1])
        widths = strips(parts, s)
        # Reflection swaps signs. The conditional linear term is constant
        # after the first observation and cancels before any subtraction.
        tail = _log_sign_parts(-np.abs(gap), s, s[:, :, :1])
        tail = np.where(gap > 0., tail[::-1], tail)
        delta = _logdiff(tail[..., 1:, :], tail[..., :-1, :])
        delta = np.where(s[:, :, 1:] > s[:, :, :-1], delta, -np.inf)
        wx, dy = widths[:, 0, None], widths[None, :, 1, ..., ::-1]
        dx, by = delta[:, 0, None], delta[None, :, 1, ..., ::-1]
        levels = _sum_log(wx+parts[None, :, 1, ..., ::-1], -1)
        steps = np.logaddexp(_sum_log(dx+dy[..., 1:, :], -1),
                             _sum_log(wx[..., :-1, :]+by, -1))
        return levels.reshape(4, len(f), -1), steps.reshape(4, len(f), -1)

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


def _marginal_upper(V, aux):
    """Enclose both necessary events without assuming independent nuisances.

    On a marginal Gaussian box, bound the location threshold by its supremum.
    Add the exact one-sided Gaussian tail costs of the excluded faces by the
    union bound. Every box provides an upper bound even for singular V.
    """
    mu, h, a, k, lam, tau, za = aux[:, :7].T[:, :, None]
    alpha = ndtr(za)
    widths = np.array([.5, 1., 1.5, 2., 2.5, 3., 4., 5., 6., 8.])
    tails = ndtr(-widths)
    sd = np.sqrt(np.maximum(V.diagonal(axis1=1, axis2=2), 0.))
    sm, sh = sd[:, :1], sd[:, 1:2]
    low, high = np.exp(.5*link(h-sh*widths)), np.exp(.5*link(h+sh*widths))

    def bound(z, cost):
        gap = tau + z*np.where(z < 0., low, high) - mu
        # Keep the inclusive face when a zero-variance comparison rounds
        # across the boundary in the CDF / inverse-CDF round trip.
        t = np.divide(gap, sm, out=np.where(gap < -1e-12, -np.inf, np.inf), where=sm > 0.)
        return np.minimum(1., (ndtr(t)+cost).min(1))

    out = np.ones(len(V))
    keep = 1.-lam > alpha
    if keep.any():
        z = ndtri(alpha/np.where(keep, 1.-lam, 1.))
        out = np.where(keep[:, 0], bound(z, tails*(sh > 0)), out)
    keep = lam > alpha
    if keep.any() and sd.shape[1] == 4:
        sa, sk = sd[:, 2:3], sd[:, 3:4]
        dz = ndtri(alpha/np.where(keep, lam, 1.)) - za - (a-sa*widths)
        scale = np.exp(-.5*(k-np.sign(dz)*sk*widths))
        cost = tails*((sh > 0).astype(int) + (sa > 0) + (sk > 0))
        b = bound(za+scale*dz, cost)
        out = np.where(keep[:, 0], np.minimum(out, b), out)
    point = ~sd.any(1)
    if point.any():
        z = (za[point] if sd.shape[1] == 2 else
             conditional_boundary(a[point], k[point], lam[point], za[point]))
        edge = tau[point]+np.exp(.5*link(h[point]))*z
        out[point] = ~(mu[point] > edge+1e-12).ravel()
    return np.where(np.isfinite(out), out, 1.)


def omission_bounds(data, front, h, beta, first_sign=False, positions=None, paid=None):
    f, v, noise, pi, _, V, aux = data
    if first_sign:
        return np.sqrt((np.maximum(1.-f, 0.)**2+v).prod(1))
    sd = _sd(v, noise, np.array([h]))
    area = _area(f, sd, front, positions)[:, 0]
    upper = _marginal_upper(V, aux)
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
            scale, reserves, opening_data, site_keys, first_sign=False, prescreen_bounds=()):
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
    if dropped.any():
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
    a: np.ndarray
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


def _rank_one_strata(row, V, crit):
    """Stratify the common Gaussian variate, keeping mu tied to h."""
    m, h, tau = row[0], row[1], row[5]
    slope, _, roots, _ = _scale_crossings(m, h, V[1, 1], V[0, 1], tau, crit)
    intervals = list(zip([-np.inf, *roots], [*roots, np.inf]))
    n = len(_QUANTILES)
    weights = np.full(2*n, -np.inf)
    latent = np.zeros(2*n)
    for side in (0, 1):
        parts = intervals[side ^ int(slope < 0.)::2]
        if not parts:
            continue
        size = n//len(parts)
        u = _QUANTILES if size == n else (np.arange(size)+.5)/size
        for j, (left, right) in enumerate(parts):
            start = side*n+j*size
            group = slice(start, start+size)
            a, b = (-right, -left) if left > 0. else (left, right)
            mass = _logdiff(log_ndtr(b), log_ndtr(a))
            t = ndtri_exp(np.logaddexp(log_ndtr(a), mass+np.log(u)))
            latent[group] = -t if left > 0. else t
            weights[group] = mass-np.log(size)
    return m+slope*latent, np.exp(.5*link(h+np.sqrt(V[1, 1])*latent)), weights


def _tilted_strata(row, V):
    """Place both strata on the same Gaussian support used for admission."""
    mean = row[:4]
    lam, tau, za = row[4:7]
    F = _support_factor(mean, V, za, lam)
    # A finite log tail from an analytic pivot can lie beyond the default
    # crossing grid. Include its Gaussian equivalent in the search.
    targets = row[9:11]
    extent = max(48., 8.-ndtri_exp(min(targets[np.isfinite(targets)])))
    left, right, ok, logs, base, axis = _support_intervals(mean, F, tau, za, lam, 96, extent)
    n = len(_QUANTILES)
    values = np.tile(mean, (2*n, 1))
    weights = np.full(2*n, -np.inf)
    for side, target in enumerate(targets):
        if not np.isfinite(target):
            continue
        ids = np.flatnonzero((ok if side == 0 else ~ok) & np.isfinite(logs))
        # Take stratified quantiles of the conditional interval mixture.
        # For a single crossing this is one truncated normal on each side.
        p = np.exp(logs[ids]-logs[ids].max())
        cdf = np.r_[0., np.cumsum(p)]
        u = _QUANTILES*cdf[-1]
        j = np.searchsorted(cdf, u)-1
        q = (u-cdf[j])/p[j]
        q = np.where((q > 0.) & (q < 1.), q, .5)
        i = ids[j]
        lo, hi = left[i], right[i]
        flip = lo > 0.
        a = log_ndtr(np.where(flip, -hi, lo))
        b = log_ndtr(np.where(flip, -lo, hi))
        t = ndtri_exp(np.logaddexp(a, _logdiff(b, a)+np.log(q)))
        group = slice(side*n, (side+1)*n)
        values[group] = base[i]+np.where(flip, -t, t)[:, None]*axis
        weights[group] = target-np.log(n)
    m, h, a, k = values.T
    return m, np.exp(.5*link(h)), a, k, weights


def constraint_atoms(V, aux):
    """Condition on (h,a,kappa) and stratify location at the exact event edge.

    Every nuisance node has a lower and an upper truncated-normal location.
    Calibration uses the integrated log mass of each stratum from inference.
    """
    mu0, h0, a0, k0, lam, tau, za, _, _, lp, lq = aux[:, :11].T[:, :, None]
    d = V.shape[1]-1
    eig = np.linalg.eigvalsh(.5*(V+V.swapaxes(1, 2)))
    if np.any(eig[:, 0] < -1e-7*np.maximum(1., eig[:, -1])):
        raise ValueError("Indefinite joint covariance")
    root, inv = psd_root(V[:, 1:, 1:])
    load = np.einsum("ij,ijk->ik", V[:, 0, 1:], inv)
    residual = V[:, 0, 0:1] - (load**2).sum(1, keepdims=True)
    error = V[:, 0, 1:] - np.einsum("ij,ijk->ik", load, root)
    tol = 1e-7 * np.maximum(1., np.max(abs(V), axis=(1, 2)))[:, None]
    if np.any(residual < -tol) or np.any(abs(error) > tol):
        raise ValueError("Inconsistent conditional location covariance")
    points = root @ _POINTS[:d]
    h = h0 + points[:, 0]
    a, k = (a0, k0) if d == 1 else (a0+points[:, 1], k0+points[:, 2])
    a, k = np.broadcast_to(a, h.shape), np.broadcast_to(k, h.shape)
    m = mu0 + load @ _POINTS[:d]
    # A deterministic conditional location can acquire an O(eps) Schur
    # remainder under a rotation. Taking its square root would create a
    # spurious O(sqrt(eps)) perturbation of all location quantiles.
    scale = np.trace(V, axis1=1, axis2=2)[:, None]
    cutoff = 1e-11*scale
    s = np.sqrt(np.where(residual > cutoff, residual, 0.))
    zcrit = np.broadcast_to(za, h.shape) if d == 1 else conditional_boundary(a, k, lam, za)
    sd = np.exp(.5*link(h))
    edge = tau + sd*zcrit
    t = np.divide(edge-m, s, out=np.where(m <= edge, np.inf, -np.inf), where=s > 0.)
    left, right = log_ndtr(t), log_ndtr(-t)
    # Degenerate location can leave a scale tail entirely outside the twelve
    # nuisance nodes. Truncate h directly in this case, with the reverse
    # inequality for positive critical z.
    missing = ((~np.isfinite(left).any(1) & np.isfinite(lp[:, 0])) |
               (~np.isfinite(right).any(1) & np.isfinite(lq[:, 0])))
    coupled = ((s[:, 0] == 0.) & (V[:, 0, 1] != 0.) &
               (np.abs(V[:, 0, 1]) >= np.sqrt(V[:, 0, 0]*V[:, 1, 1])*
                (1.-4*np.finfo(float).eps)))
    tilted = (lam[:, 0] != 0.) & V[:, 2:, 2:].any((1, 2))
    coupled &= ~tilted
    scale_tail = missing & ~coupled & ~tilted & (V[:, 1, 1] > 0.)
    if scale_tail.any():
        ii = np.flatnonzero(scale_tail)
        z = zcrit[ii]
        b = np.divide(m[ii]-tau[ii], z, out=np.zeros_like(z), where=z != 0.)**2
        hmax = _log(b-1e-6) - _log(1.-b*1e-4)
        # The squared inverse is meaningful only on the signed half-line.
        hmax = np.where((m[ii]-tau[ii])*z > 0., hmax, -np.inf)
        sh = np.sqrt(V[ii, 1, 1:2])
        w = np.divide(hmax-h0[ii], sh, out=np.zeros_like(z), where=sh > 0.)
        lo = log_ndtr(w)
        hi = log_ndtr(-w)
        low_h = h0[ii]+sh*ndtri_exp(lo+np.log(_QUANTILES))
        high_h = h0[ii]-sh*ndtri_exp(hi+np.log(_QUANTILES))
        cond = np.where(z < 0., lo, hi)
        left[ii], right[ii] = cond, np.where(z < 0., hi, lo)
        hs = np.concatenate((h,h), 1)
        hs[ii] = np.concatenate((np.where(z < 0., low_h, high_h),
                                 np.where(z < 0., high_h, low_h)), 1)
        sigma = np.exp(.5*link(hs))
    else:
        sigma = np.concatenate((sd, sd), 1)
    def calibrate(log_mass, target):
        normalizer = _sum_log(log_mass, 1)[:, None]
        return (log_mass - np.where(np.isfinite(normalizer), normalizer, 0.)) + target

    lw = np.concatenate((calibrate(left, lp), calibrate(right, lq)), 1)
    l = np.where(np.isfinite(left), left, 0.)+np.log(_QUANTILES)
    r = np.where(np.isfinite(right), right, 0.)+np.log(_QUANTILES)
    mu = np.concatenate((m+s*ndtri_exp(l), m-s*ndtri_exp(r)), 1)
    a = np.concatenate((a, a), 1)
    k = np.concatenate((k, k), 1)
    for i in np.flatnonzero(coupled):
        mu[i], sigma[i], lw[i] = _rank_one_strata(aux[i], V[i], zcrit[i, 0])
    fixed = (V[:, 0, 0] == 0.) & (V[:, 1, 1] == 0.)
    point = fixed & ((lam[:, 0] == 0.) | (scale[:, 0] == 0.))
    if d != 1:
        # With known location and scale the remaining split is in a | k.
        # Sample both truncated tails, including offsets outside all the
        # unconditional nuisance nodes.
        ii = np.flatnonzero(fixed & ~point)
        if len(ii):
            sk = np.sqrt(V[ii, 3, 3:4])
            ak = np.divide(V[ii, 2, 3:4], sk, out=np.zeros_like(sk), where=sk > 0.)
            var = V[ii, 2, 2:3]-ak**2
            sa = np.sqrt(np.where(var > 1e-11*V[ii, 2, 2:3], var, 0.))
            kk = k0[ii]+sk*_POINTS[0]
            ma = a0[ii]+ak*_POINTS[0]
            x = (mu0[ii]-tau[ii])/sigma[ii, :1]
            target = (ndtr(za[ii])-(1.-lam[ii])*ndtr(x))/lam[ii]
            bound = ndtri(np.clip(target, 0., 1.))-za[ii]-np.exp(.5*kk)*(x-za[ii])
            t = np.divide(bound-ma, sa, out=np.where(ma <= bound, np.inf, -np.inf), where=sa > 0.)
            lo, hi = log_ndtr(t), log_ndtr(-t)
            q = np.log(_QUANTILES)
            below = ma+sa*ndtri_exp(np.where(np.isfinite(lo), lo, 0.)+q)
            above = ma-sa*ndtri_exp(np.where(np.isfinite(hi), hi, 0.)+q)
            a[ii], k[ii] = np.hstack((below, above)), np.hstack((kk, kk))
            lw[ii] = np.hstack((calibrate(lo, lp[ii]), calibrate(hi, lq[ii])))
            missing[ii] = ((~np.isfinite(lo).any(1) & np.isfinite(lp[ii, 0])) |
                           (~np.isfinite(hi).any(1) & np.isfinite(lq[ii, 0])))
        # A deterministic conditional location can leave one entire
        # calibrated stratum outside the unconditional nuisance nodes.
        for i in np.flatnonzero(tilted & (s[:, 0] == 0.) & missing):
            mu[i], sigma[i], a[i], k[i], lw[i] = _tilted_strata(aux[i], V[i])
    z = (mu-tau)/sigma
    event, safe = log_ndtr(z), log_ndtr(-z)
    if d != 1:
        g = za + a + np.exp(.5*k)*(z-za)
        event = np.logaddexp(_log(1.-lam)+event, _log(lam)+log_ndtr(g))
        safe = np.logaddexp(_log(1.-lam)+safe, _log(lam)+log_ndtr(-g))
    c = np.broadcast_to(np.arange(lw.shape[1]) < h.shape[1], lw.shape)
    if fixed.any():
        c = c.copy()
        c[fixed] = event[fixed] <= log_ndtr(za[fixed])
        # At a point mass use the inclusive analytic comparison from
        # admission. A CDF/quantile round trip can reverse exact equality.
        c[point] = np.isfinite(lp[point])
        lw[point] = -np.log(lw.shape[1])
        lw[fixed] -= _sum_log(lw[fixed], 1)[:, None]
    return ConstraintAtoms(lw, c, mu, sigma, a, k, event, safe)


def _safe_quantile(atoms, tau, q):
    """Quantile of the tilted predictive law conditional on nonexceedance."""
    log_mass = atoms.log_weights + atoms.log_safe
    mass = np.exp(log_mass-_sum_log(log_mass, 1)[:, None])
    ztau = (tau-atoms.mu)/atoms.sd
    # A mixture quantile lies between the extreme component quantiles.
    log_cdf = log_ndtr(ztau)
    med = atoms.mu + atoms.sd*ndtri_exp(log_cdf+np.log(q))
    lo, hi = med.min(1)[:, None], med.max(1)[:, None]
    mid = (mass*med).sum(1, keepdims=True)
    inv_sd = 1./atoms.sd
    offset = log_cdf+_LOG_SQRT_2PI
    for _ in range(40):
        z = (mid-atoms.mu)*inv_sd
        p = np.exp(log_ndtr(z)-log_cdf)
        error = (mass*p).sum(1, keepdims=True)-q
        done = np.abs(error) < 1e-13
        if done.all():
            break
        lo, hi = np.where(error < 0., mid, lo), np.where(error > 0., mid, hi)
        density = (mass*inv_sd*np.exp(-.5*z*z-offset)).sum(1, keepdims=True)
        trial = mid - np.divide(error, density, out=np.zeros_like(mid), where=density > 0.)
        safe = (trial > lo) & (trial < hi)
        mid = np.where(done, mid, np.where(safe, trial, .5*(lo+hi)))
    return mid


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


def _constraint_counts(grid, con, tau, high, low, prior, rows):
    left, right = _safe_bins(con, tau, high)
    bottom, middle = _safe_bins(con, high, low)
    deep = con.log_safe + left
    cb = np.stack((con.log_event, con.log_safe+right, deep+middle, deep+bottom), axis=-1)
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
    return float(error.max())


def build_tables(h, H, existing, openings, admitted, beta_risk=.25, allow_replication=True,
                 force=False, scale=None, reserves=(), opening_data=None, site_keys=None,
                 ref=(1., 1.), *, first_sign=False, prescreen_bounds=()):
    """Freeze one constraint experiment. Objectives integrate out at each count."""
    beta = beta_risk
    data, front, pos, paid, indices, keys, omitted = _retain(
        h, H, existing, openings, np.asarray(admitted, int), beta, allow_replication,
        force, scale, reserves, opening_data, site_keys, first_sign, prescreen_bounds)
    f, v, noise, prior, q, V, aux = data
    grid = COUNT_GRIDS[h]
    con = constraint_atoms(V, aux)
    tau = aux[:, 5:6]
    high = _safe_quantile(con, tau, 2./3.)
    low = _safe_quantile(con, tau, 1./3.)
    pi, P, log_P = _constraint_counts(grid, con, tau, high, low, prior, slice(None))
    rows = np.flatnonzero((pi.max(1) <= 1.-beta) & np.isfinite(aux[:, 9]))
    refined = np.zeros(len(f), bool)
    if len(rows):
        e = _posterior_edge(con, tau, high, rows, beta, h)
        low[rows] = np.where(e < high[rows], e, low[rows])
        high[rows] = np.where((e > high[rows]) & (e < tau[rows]), e, high[rows])
        pi[rows], P[rows], log_P[rows] = _constraint_counts(
            grid, con, tau, high, low, prior, rows)
        refined[rows] = True
    raw = aux[:, 7:8] + aux[:, 8:9]*np.hstack((low, high))
    ref = np.asarray(ref)
    partitions = tuple(PartitionSpec(t, l, "constraint", ref, front, u, bool(r))
                       for t, (l, u), r in zip(aux[:, 11], raw, refined))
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
    G, log_G = _forward(grid, P, L, L0, log_P, log_L, shift)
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
    n_pool = len(prescreen_bounds) + (len(openings[0]) if openings is not None and not force else 0)
    total = n_pool + (len(existing[0]) if allow_replication else 0)
    return FiniteTables(grid, P, L, L0, G, log_G, shift, partitions, indices, keys,
                        float(omitted), log_L, log_P, pi,
                        np.broadcast_to(f[:, None], (*L.shape, 2)),
                        (f, sd, front, pos, fac, ref, area), tuple(reasons), error, total-len(f), beta,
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
    if not t.detail or t.martingale_error > 1e-13:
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
    return local, change, (cross, la, ls)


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
        cross, la, ls = decomposition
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
        negative = (local < 0.).any(2) if change is None else change[:, layer] < 0.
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
            if decomposition is None:
                now = t.log_L[idx][:, :, None]
                nxt = t.log_L[ids][:, children]
                up = np.logaddexp(_logdiff(nxt, now), log_C[:, children])
                plus = _sum_log(lp+up, 2)
                minus = np.logaddexp(minus, _sum_log(lp+_logdiff(now, nxt), 2))
            else:
                depth = g.t[layer[0]]
                crossing = _sum_log(lp+_log(cross[idx]/t.beta), 2)+la[ids, depth+1, None]
                move = ls[ids, depth, None]+_log(t.detail[4][idx])
                plus = np.logaddexp(np.logaddexp(crossing, move),
                                    _sum_log(lp+log_C[:, children], 2))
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
        log_extra = _sum_log(log_extras, 0)-np.log(4.)
    else:
        extra, premium, mask, log_extra = _surplus(t, H, prices, commitment)
        if mode == "first_sign":
            masks = np.broadcast_to(mask, (4, *mask.shape))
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


def stopping_plan(tables, H, mode="stopping"):
    if mode not in ("stopping", "first_sign", "commit", "fixed_stage"):
        raise ValueError(mode)
    return _plan(tables, H, mode)
