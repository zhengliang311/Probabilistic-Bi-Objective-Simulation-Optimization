"""Physical terminal utility and the common finite observation experiment."""

from dataclasses import dataclass
from math import factorial

import numpy as np
from scipy.special import erfcx, log_ndtr, ndtr, ndtri, ndtri_exp

from s_hetmoo_v3.fh_chv_kg import bvnorm_cdf, pareto_indices
from .surrogate_v7 import link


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
    corner: np.ndarray | None = None

    def bin(self, y):
        if y[2] > self.tau:
            return 0
        if y[2] > self.safe_cut:
            return 1
        if self.kind == "entry":
            inside = np.all(np.asarray(y[:2])/self.ref < self.corner)
            return 2 if inside else 3
        if self.kind == "constraint":
            return 2 if y[2] > self.split else 3
        area = _reading_improvement(np.asarray(y[:2]), self.ref, self.front)
        return 2 if area > self.split else 3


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


def predict_menu(models, ref, U=None):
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


def _forward(grid, P, L, L0, log_P, log_L):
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
    G, log_G = _forward(grid, P, L, L0, log_P, log_L)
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
        # At -25 the five-term truncation overshoots by 1.073e-10.
        # Retain the next term to keep the join monotone and within 1e-10.
        factor[~mid] = x*(1+x*(-3+x*(15+x*(-105+x*(945-10395*x)))))
        out[neg] = np.log(sigma[neg])+phi+np.log(factor)
    return out


def _positive_part(gap, sigma):
    return np.exp(_log_positive_part(gap, sigma))


def _sd(v, noise, blocks):
    return v[:, None] / np.sqrt(np.maximum(v[:, None]+noise[:, None]/blocks[:, None], 1e-300))


def _strip_positive(gaps, sigma):
    # Physical strips, including zero residual variance on the realized probe.
    if not sigma.any():
        return np.maximum(gaps, 0.)
    z = gaps / np.maximum(sigma, 1e-100)
    value = gaps * ndtr(z)
    z *= -.5*z
    np.exp(z, out=z)
    value += (sigma / np.sqrt(2*np.pi))*z
    return np.maximum(value, 0., out=value)


def _area(f, sd, front, positions=None):
    if not len(front):
        return _positive_part(1.-f[:, None], sd).prod(axis=-1)
    right, top = np.append(front[:, 0], 1.), np.append(1., front[:, 1])
    area = np.empty(sd.shape[:2])
    # A noise-free coordinate is resolved on the first draw. Integrate
    # that same strip once and broadcast it over all remaining durations.
    a = sd[:, :1, 0, None] if np.all(sd[:, :, 0] == sd[:, :1, 0]) else sd[:, :, 0, None]
    b = sd[:, :1, 1, None] if np.all(sd[:, :, 1] == sd[:, :1, 1]) else sd[:, :, 1, None]
    chunk = max(32, 32768 // (sd.shape[1]*len(right)))
    for start in range(0, len(f), chunk):
        s = slice(start, start+chunk)
        widths = _strip_positive(right-f[s, None, 0, None], a[s])
        widths[:, :, 1:] -= widths[:, :, :-1]
        np.maximum(widths, 0., out=widths)
        heights = _strip_positive(top-f[s, None, 1, None], b[s])
        area[s] = np.einsum("ijk,ijk->ij", widths, heights)
    if positions is not None:
        # The only area uncovered by removing self is its exclusive rectangle.
        i = np.flatnonzero(positions >= 0)
        j = positions[i]
        gaps = (np.column_stack((right[j+1], top[j]))-f[i])[:, None]
        area[i] += (_positive_part(gaps, sd[i])-sd[i]/np.sqrt(2*np.pi)).prod(axis=-1)
    return area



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
        gains = area * pi[:, None]
        if positions is not None:
            delta = _improvement(f[:, 0], f[:, 1], front, positions)
            gains -= (delta * np.maximum(pi-(1.-beta), 0.)/beta)[:, None]
        return _log(gains), -pi
    gain = _log_positive_part(1.-f[:, None], sd).sum(-1) + log_ndtr(q[:, None])
    violation = _positive_part(f-1., sd[:, 0]) / (1. if scale is None else scale)
    tie = violation.sum(1)+np.maximum(1.-beta-pi, 0.)/(1.-beta)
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


def _retain(h, H, existing, openings, admitted, beta, allow_replication, force,
            scale, reserves, opening_data, site_keys):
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
    best = np.argsort(-screen, axis=0, kind="stable")[:H+2]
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
    # With at most H omitted jobs funded, conditional Jensen and Cauchy-
    # Schwarz bound their total expected rectangle area by the sum of their
    # H largest products of marginal RMS positive gaps. This bound also
    # covers the adaptively stopped jobs on the candidate pool.
    f, v = data[:2]
    bound = np.sqrt((np.maximum(1.-f, 0.)**2+v).prod(1))
    bound[ids] = 0.
    omitted = np.sort(bound)[-H:].sum()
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


def constraint_atoms(V, aux):
    """Condition on (h,a,kappa) and stratify location at the exact event edge.

    Every nuisance node has a lower and an upper truncated-normal location.
    Calibration uses the integrated log mass of each stratum from inference.
    """
    from .surrogate_v7 import conditional_boundary

    mu0, h0, a0, k0, lam, tau, za, _, _, lp, lq = aux[:, :11].T[:, :, None]
    d = V.shape[1]-1
    if d == 1:
        sh = np.sqrt(np.maximum(V[:, 1, 1:], 0.))
        load = np.divide(V[:, 0, 1:], sh, out=np.zeros_like(sh), where=sh > 0.)
        h = h0 + sh*_POINTS[0]
        a, k = np.broadcast_to(a0, h.shape), np.broadcast_to(k0, h.shape)
    else:
        var, vec = np.linalg.eigh(V[:, 1:, 1:])
        root = np.sqrt(np.maximum(var, 0.))
        h, a, k = (aux[:, 1:4, None] + (vec*root[:, None]) @ _POINTS).transpose(1, 0, 2)
        cov = np.einsum('ij,ijk->ik', V[:, 0, 1:], vec)
        load = np.divide(cov, root, out=np.zeros_like(cov), where=root > 0.)
    m = mu0 + load @ _POINTS[:d]
    s = np.sqrt(np.maximum(V[:, 0, 0:1]-(load**2).sum(1, keepdims=True), 0.))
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
    scale_tail = missing & (V[:, 1, 1] > 0.)
    if scale_tail.any():
        ii = np.flatnonzero(scale_tail)
        z = zcrit[ii]
        b = np.divide(m[ii]-tau[ii], z, out=np.zeros_like(z), where=z != 0.)**2
        hmax = _log(b-1e-6) - _log(1.-b*1e-4)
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
    z = (mu-tau)/sigma
    event, safe = log_ndtr(z), log_ndtr(-z)
    fixed = (V[:, 0, 0] == 0.) & (V[:, 1, 1] == 0.)
    if d != 1:
        # With known location and scale the remaining split is in a | k.
        # Sample both truncated tails, including offsets outside all the
        # unconditional nuisance nodes.
        ii = np.flatnonzero(fixed & (lam[:, 0] > 0.))
        if len(ii):
            sk = np.sqrt(V[ii, 3, 3:4])
            ak = np.divide(V[ii, 2, 3:4], sk, out=np.zeros_like(sk), where=sk > 0.)
            sa = np.sqrt(np.maximum(V[ii, 2, 2:3]-ak**2, 0.))
            kk = k0[ii]+sk*_POINTS[0]
            ma = a0[ii]+ak*_POINTS[0]
            x = z[ii, :1]
            target = (ndtr(za[ii])-(1.-lam[ii])*ndtr(x))/lam[ii]
            bound = ndtri(np.clip(target, 0., 1.))-za[ii]-np.exp(.5*kk)*(x-za[ii])
            t = np.divide(bound-ma, sa, out=np.where(ma <= bound, np.inf, -np.inf), where=sa > 0.)
            lo, hi = log_ndtr(t), log_ndtr(-t)
            q = np.log(_QUANTILES)
            below = ma+sa*ndtri_exp(np.where(np.isfinite(lo), lo, 0.)+q)
            above = ma-sa*ndtri_exp(np.where(np.isfinite(hi), hi, 0.)+q)
            a[ii], k[ii] = np.hstack((below, above)), np.hstack((kk, kk))
            lw[ii] = np.hstack((calibrate(lo, lp[ii]), calibrate(hi, lq[ii])))
        g = za + a + np.exp(.5*k)*(z-za)
        event = np.logaddexp(_log(1.-lam)+event, _log(lam)+log_ndtr(g))
        safe = np.logaddexp(_log(1.-lam)+safe, _log(lam)+log_ndtr(-g))
    c = np.broadcast_to(np.arange(lw.shape[1]) < h.shape[1], lw.shape)
    if fixed.any():
        c = c.copy()
        c[fixed] = event[fixed] <= log_ndtr(za[fixed])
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



def _entry_corner(f, v, front, pos):
    """Nondominated physical corner with the largest Gaussian entry mass."""
    if not len(front):
        return np.ones_like(f)
    right = np.broadcast_to(np.append(front[:, 0], 1.), (len(f), len(front)+1)).copy()
    top = np.broadcast_to(np.append(1., front[:, 1]), right.shape)
    i = np.flatnonzero(pos >= 0)
    # Two adjacent strips become one when a paid point is deleted.
    right[i, pos[i]] = right[i, pos[i]+1]
    corners = np.stack((right, top), axis=-1)
    gap = corners - f[:, None]
    s = np.sqrt(v)[:, None]
    z = np.divide(gap, s, out=np.where(gap > 0., np.inf, -np.inf), where=s > 0.)
    log_prob = log_ndtr(z).sum(2)
    return corners[np.arange(len(f)), log_prob.argmax(1)]


def _objective_atoms(f, v, corner):
    """Product of three conditional-mean strata per uncertain coordinate.

    Each physical corner cuts off a stratum on the rare side. Known
    coordinates remain point masses. The weighted location is exactly f.
    """
    s = np.sqrt(v)
    edge = np.divide(corner-f, s, out=np.zeros_like(s), where=s > 0.)
    left, right = np.minimum(edge, -.5), np.maximum(edge, .5)
    a, c = log_ndtr(left), log_ndtr(-right)
    b = np.log1p(-np.exp(a)-np.exp(c))
    lmean = -np.exp(-.5*left**2-_LOG_SQRT_2PI-a)
    rmean = np.exp(-.5*right**2-_LOG_SQRT_2PI-c)
    center = -(lmean*np.exp(a)+rmean*np.exp(c))/np.exp(b)
    loc = f[..., None] + s[..., None]*np.stack((lmean, center, rmean), axis=-1)
    log_w = np.stack((a,b,c), axis=-1)
    log_w[s == 0.] = [-np.inf, 0., -np.inf]
    x, y = np.repeat(loc[:, 0], 3, axis=1), np.tile(loc[:, 1], (1, 3))
    mass = (log_w[:, 0, :, None] + log_w[:, 1, None]).reshape(len(f), 9)
    return np.stack((x, y), axis=-1), mass


# Positive conditional quadrature for the two objective readings. A zero
# median atom sends the job to the continuous safe-reading split.
_NOISE = ndtri((np.arange(4)+.5)/4)
_NOISE_X = np.repeat(_NOISE, 4)
_NOISE_Y = np.tile(_NOISE, 4)


def _reading_improvement(raw, ref, outside):
    normalized = raw / ref
    return _improvement(normalized[..., 0], normalized[..., 1], outside)


def _objective_split(atoms, log_w, noise, front, pos, ref, outside):
    # A median tie has positive mass. Use the execution arithmetic, including
    # the raw-unit round trip and the explicitly deleted incumbent.
    nodes = np.column_stack((_NOISE_X, _NOISE_Y))
    raw = (atoms[:, :, None] + np.sqrt(noise)[:, None, None]*nodes)*ref
    improve = np.empty(raw.shape[:-1])
    fresh = pos < 0
    improve[fresh] = _reading_improvement(raw[fresh], ref, front)
    for i in np.flatnonzero(~fresh):
        improve[i] = _reading_improvement(raw[i], ref, outside[i])
    values = improve.reshape(len(noise), -1)
    order = np.argsort(values, axis=1)
    rows = np.arange(len(noise))
    weights = np.exp(log_w[rows[:, None], order//len(_NOISE_X)])
    j = (np.cumsum(weights, axis=1) >= .5*weights.sum(1, keepdims=True)).argmax(1)
    split = values[rows, order[rows, j]]
    high = (improve > split[:, None, None]).mean(2)
    return split, _log(high), _log(1.-high)


def _product_posterior(grid, con, bins, obj, obj_mass, objective_bins, f):
    """Contract the tensor product exactly without forming 24 x 9 atoms."""
    chance, pc, lc = _posterior(grid, con.log_weights, bins, con.feasible[..., None])
    if not objective_bins.any():
        return chance[..., 0], np.broadcast_to(f[:, None], (*pc.shape[:2], 2)).copy(), pc, lc
    change, po, lo = _posterior(grid, obj_mass, objective_bins, obj-f[:, None])
    return chance[..., 0], f[:, None]+change, pc*po, lc+lo


def _target_bins(f, v, noise, corner, obj, ref):
    """Reading thresholds that put the one-draw posterior inside the corner."""
    gain = np.divide(v, v+noise, out=np.zeros_like(v), where=v > 0.)
    edge = f+np.divide(corner-f, gain, out=np.where(f < corner, np.inf, -np.inf),
                       where=gain > 0.)
    # Point masses can land exactly on a strict corner after unit conversion.
    delta = edge[:, None]-np.where(noise[:, None] == 0., (obj*ref)/ref, obj)
    sd = np.sqrt(noise)[:, None]
    z = np.divide(delta, sd, out=np.where(delta > 0., np.inf, -np.inf), where=sd > 0.)
    log_pass = log_ndtr(z).sum(2)
    log_fail = np.logaddexp(log_ndtr(-z[:, :, 0]),
                            log_ndtr(z[:, :, 0])+log_ndtr(-z[:, :, 1]))
    return edge, log_pass, log_fail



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


def _refine(grid, con, obj, obj_mass, noise, v, f, corner, aux, cut,
            front, positions, beta, pi, means, P, log_P, supported, ref):
    """Isolate an admissible reading rectangle and reprice all affected states."""
    absent = ~np.any((pi > 1.-beta) & (_improvement(means[..., 0], means[..., 1],
                                                       front, positions) > 0.), axis=1)
    eligible = np.all((f < corner) | (v > 0.), axis=1) & np.isfinite(aux[:, 9])
    rows = np.flatnonzero(absent & eligible & supported)
    tau = aux[:, 5:6]
    threshold = tau.copy()
    edge = np.full_like(f, np.inf)
    if not len(rows):
        return rows, threshold, edge
    target, good, bad = _target_bins(f[rows], v[rows], noise[rows], corner[rows], obj[rows], ref)
    edge[rows] = target
    low = rows[np.max(pi[rows], axis=1) <= 1.-beta]
    if len(low):
        threshold[low] = _posterior_edge(con, tau, cut, low, beta, grid.h)
    # The marginal-safe bin separates the two causes of a missed entry.
    # All four likelihoods now factor even for a joint refinement.
    log_in, log_out = _safe_bins(con, tau, threshold)
    deep = con.log_safe[rows]+log_in[rows]
    cb = np.stack((con.log_event[rows], con.log_safe[rows]+log_out[rows], deep, deep), axis=-1)
    zero = np.zeros_like(good)
    ob = np.stack((zero, zero, good, bad), axis=-1)
    c, pc, lc = _posterior(grid, con.log_weights[rows], cb, con.feasible[rows, :, None])
    m, po, lo = _posterior(grid, obj_mass[rows], ob, obj[rows]-f[rows, None])
    pi[rows], means[rows] = c[..., 0], f[rows, None]+m
    P[rows], log_P[rows] = pc*po, lc+lo
    return rows, threshold, edge


def build_tables(h, H, existing, openings, admitted, beta_risk=.25, allow_replication=True,
                 force=False, scale=None, reserves=(), opening_data=None, site_keys=None,
                 ref=(1.,1.)):
    """Screen once, then freeze the common count experiment before draw one."""
    admitted = np.asarray(admitted, int)
    data, front, pos, paid, indices, keys, omitted = _retain(
        h, H, existing, openings, admitted, beta_risk, allow_replication, force, scale,
        reserves, opening_data, site_keys)
    grid = COUNT_GRIDS[h]
    f, v, noise, prior, q, V, aux = data
    con = constraint_atoms(V, aux)
    corner = _entry_corner(f, v, front, pos)
    obj, obj_mass = _objective_atoms(f, v, corner)
    tau = aux[:, 5:6]
    ref = np.asarray(ref)
    outside = [np.delete(front, j, axis=0) if j >= 0 else front for j in pos]
    uncertain = ((noise > 0.) & (v > 0.)).all(1)
    ob = np.zeros((*obj_mass.shape, 4))
    use_obj = uncertain.copy()
    if uncertain.any():
        split, high, low = _objective_split(obj, obj_mass, noise, front, pos, ref, outside)
        use_obj &= (split > 0.) & np.isfinite(high).any(1) & np.isfinite(low).any(1)
        ob[use_obj, :, 2] = high[use_obj]
        ob[use_obj, :, 3] = low[use_obj]

    cut = _safe_quantile(con, tau, np.where(use_obj[:, None], .5, 2./3.))
    left, right = _safe_bins(con, tau, cut)
    deep = con.log_safe + left
    cb = np.stack((con.log_event, con.log_safe+right, deep, deep), axis=-1)
    if not use_obj.all():
        # Split the lower two thirds conditionally, so even narrow middle
        # intervals retain their log mass.
        lower = _safe_quantile(con, tau, 1./3.)
        bottom, middle = _safe_bins(con, cut, lower)
        cb[~use_obj, :, 2] += middle[~use_obj]
        cb[~use_obj, :, 3] += bottom[~use_obj]
    pi, means, P, log_P = _product_posterior(grid, con, cb, obj, obj_mass, ob, f)
    means[~use_obj] = f[~use_obj, None]
    pi[:, 0], means[:, 0] = prior, f
    rows, threshold, edge = _refine(grid, con, obj, obj_mass, noise, v, f, corner, aux,
                                    cut, front, pos, beta_risk, pi, means, P, log_P,
                                    np.isfinite(q) | (q > 0.), ref)
    pi[:, 0], means[:, 0] = prior, f
    raw_tau = aux[:, 11]
    raw_cut = aux[:, 7]+aux[:, 8]*cut[:, 0]
    if not use_obj.all():
        raw_lower = aux[:, 7]+aux[:, 8]*lower[:, 0]
    raw_edge = np.where(threshold[:, 0] == tau[:, 0], raw_tau,
                        aux[:, 7]+aux[:, 8]*threshold[:, 0])
    refined = np.zeros(len(f), bool)
    refined[rows] = True
    partitions = []
    for i, other in enumerate(outside):
        if refined[i]:
            spec = PartitionSpec(raw_tau[i], raw_edge[i], "entry", ref, other,
                                 raw_edge[i], True, edge[i])
        elif use_obj[i]:
            spec = PartitionSpec(raw_tau[i], split[i], "objective", ref, other, raw_cut[i])
        else:
            spec = PartitionSpec(raw_tau[i], raw_lower[i], "constraint", ref, other, raw_cut[i])
        partitions.append(spec)
    return _utility(grid, P, log_P, pi, means, front, pos, paid, beta_risk,
                    tuple(partitions), indices, keys, omitted)


# Finite portfolio solvers
def _prices(G, H, *, logs=False):
    """Prefix and suffix integer DPs. Slack is free at every capacity."""
    count, width = G.shape
    cap = np.arange(H+1)
    rem = cap[:, None]-np.arange(width)
    rem[rem < 0] = -1
    table = np.full((2,count+1,H+2), -np.inf)
    if not logs:
        table[:,0,:-1] = 0.
    back = np.empty((count,H+1),int)
    add = np.logaddexp if logs else np.add
    for j, row in enumerate(np.stack((G,G[::-1]),1)):
        options = add(table[:,j,rem],row[:,None])
        options[:,rem < 0] = -np.inf
        table[:,j+1,:-1] = options.max(-1)
        back[j] = options[0].argmax(-1)
    blocks = np.zeros(count,int)
    c = H
    for j in range(count-1,-1,-1):
        blocks[j] = back[j,c]
        c -= blocks[j]
    r = cap[:,None]-cap
    options = add(table[0,:-1,None,:-1],table[1,-2::-1][:,r])
    options[:,r < 0] = -np.inf
    return float(table[0,-1,H]),blocks,options.max(-1)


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
            segments.append(((w-u)/(k-i),j,k-i))
    # Each deletion removes at most h units. No other segment can enter
    # the first H units of the relaxed solution.
    segments.sort(reverse=True)
    slopes,owners = [],[]
    for price,j,n in segments:
        slopes.extend([price]*n)
        owners.extend([j]*n)
        if len(slopes) >= H+deletions*(G.shape[1]-1):
            break
    return np.array(slopes+[0.]*H),np.array(owners+[-1]*H)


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


def _log_values(values):
    return np.log(values,out=np.full_like(values,-np.inf,dtype=float),where=values>0.)


def stopping_values(tables, H, outside, upper, log_outside=None):
    """Solve all stopping problems, including the mandatory first purchase."""
    grid, P = tables.grid,tables.P
    local = tables.L-tables.L0[:,None]
    V = local + outside[:,H-grid.t]
    U = local + upper[:,H-grid.t]
    stop = np.ones_like(V,bool)
    for layer in grid.layers[-2:0:-1]:
        children = grid.CHILD[layer]
        p = P[:,layer]
        cont = (p*V[:,children]).sum(2)
        stop[:,layer] = V[:,layer]>=cont
        V[:,layer] = np.maximum(V[:,layer],cont)
        U[:,layer] = np.maximum(U[:,layer],(p*U[:,children]).sum(2))
    children = grid.CHILD[0]
    q = (P[:,0]*V[:,children]).sum(1)
    bound = (P[:,0]*U[:,children]).sum(1)
    log_q = _log_values(q)+tables.log_shift
    # Preserve branch comparisons when a dominant root job is deleted:
    # a tiny positive outside option must still beat an even smaller suffix.
    if log_outside is not None:
        ids = np.flatnonzero(tables.L0==0.)
        val = np.logaddexp(tables.log_L[ids],log_outside[ids][:,H-grid.t])
        for layer in grid.layers[-2::-1]:
            cont = np.logaddexp.reduce(tables.log_P[ids[:,None],layer] +
                                       val[:,grid.CHILD[layer]],axis=2)
            if layer[0] == 0:
                log_q[ids] = cont[:,0]
            else:
                stop[ids[:,None],layer] = val[:,layer]>=cont
                val[:,layer] = np.maximum(val[:,layer],cont)
    return q,bound,stop,log_q


def _portfolio_data(tables,H):
    G = tables.G
    value,blocks,minus = _prices(G,H)
    lp = _lp_outside(G,H,np.arange(len(G))[:,None])
    upper = np.column_stack((np.zeros(len(G)),lp.cumsum(1)))
    rare = np.any(np.isfinite(tables.log_G) & (G==0.))
    log_minus = None
    if rare:
        _,log_blocks,log_minus = _prices(tables.log_G,H,logs=True)
        if value==0.:
            blocks = log_blocks
    return value,blocks,minus,upper,log_minus


def _site_key(tables,j):
    return tables.keys[j] if len(tables.keys) else (j,)


def _static_choice(tables,blocks,minus):
    funded = np.flatnonzero(blocks)
    if not len(funded):
        return 0
    return min(funded,key=lambda i:(minus[i,-1],_site_key(tables,i)))


def stopping_plan(tables,H,mode="stopping"):
    value,blocks,minus,upper,log_minus = _portfolio_data(tables,H)
    if mode=="stopping":
        q,bound,mask,log_q = stopping_values(tables,H,minus,upper,log_minus)
        j = min(range(len(q)),key=lambda i:(-max(q[i],0.),-log_q[i],_site_key(tables,i)))
        if q[j] < value and (q[j] <= 0 or value-q[j] > 1e-13*abs(value)):
            # The static slack option can be strictly better than buying a draw.
            return stopping_plan(tables,H,"commit")
        gain,hi,log_value = max(value,float(q[j])),float(bound[j]),float(log_q[j])
        stop = mask[j]
    else:
        prices = log_minus if value==0. and log_minus is not None else minus
        j = _static_choice(tables,blocks,prices)
        gain = value
        hi = _segments(tables.G,H)[0][:H].sum()
        log_value = float(_log_values(value)+tables.log_shift)
        if value==0. and log_minus is not None:
            log_value = float(np.logaddexp.reduce(tables.log_G[np.arange(len(blocks)),blocks]))
        stop = tables.grid.t >= max(1,blocks[j])
    scale = np.exp(tables.log_shift)
    gap = max(0.,hi-gain)*scale
    return StoppingPlan(int(j),tables.partitions[j] if tables.partitions else None,stop,
                        float(gain*scale),float(value*scale),float(hi*scale),float(gap),
                        tables.omission_bound,blocks,float((upper[j]-minus[j]).max()*scale),
                        log_value,int(blocks[j]))


def conditional_curves(tables, *, logs=False):
    """Push the four post-probe distributions through the frozen transitions."""
    grid = tables.grid
    rows = len(tables.G)
    C = np.empty((rows,4,grid.h))
    if logs:
        mass = np.full((rows,4,len(grid.t)),-np.inf)
        mass[:,np.arange(4),grid.CHILD[0]] = 0.
    else:
        mass = np.zeros((rows,4,len(grid.t)))
        mass[:,np.arange(4),grid.CHILD[0]] = 1.
    for t,layer in enumerate(grid.layers[1:]):
        part = mass[:,:,layer]
        if logs:
            C[:,:,t] = np.logaddexp.reduce(part+tables.log_L[:,None,layer],axis=2)
        else:
            C[:,:,t] = np.einsum("ijk,ik->ij",part,tables.L[:,layer])-tables.L0[:,None]
        if t+1 < grid.h:
            for k in range(4):
                children = grid.CHILD[layer,k]
                if logs:
                    step = part+tables.log_P[:,None,layer,k]
                    mass[:,:,children] = np.logaddexp(mass[:,:,children],step)
                else:
                    mass[:,:,children] += part*tables.P[:,None,layer,k]
    return C


@dataclass(frozen=True)
class Continuation:
    suffix: tuple
    value: float
    upper: float
    branch_lp_gap: float
    fractional_bound: float
    log_value: float


@dataclass
class TwoSitePlan:
    probes: tuple
    partitions: tuple
    branches: dict
    Q_value: float
    F_static: float
    lp_upper: float
    lp_upper_gap: float
    omission_bound: float
    blocks: np.ndarray
    log_Q: float


def resolve_two_site_continuation(plan,z_bins):
    return plan.branches[tuple(z_bins)]


def _pair_prices(G,H,probes,logs):
    """Batched residual knapsacks. Neither probe can appear in its own outside."""
    cap = np.arange(H+1)
    idx = cap[:,None]-np.arange(G.shape[1])
    table = np.full((len(probes),H+2),-np.inf)
    if not logs:
        table[:,:-1] = 0.
    idx[idx<0] = -1
    for j,row in enumerate(G):
        if logs:
            options = np.logaddexp(table[:,idx],row)
            options[:,idx<0] = -np.inf
        else:
            options = table[:,idx]+row
        table[:,:-1] = np.where((probes==j).any(1)[:,None],table[:,:-1],options.max(2))
    return table[:,:-1]


def _increment_slopes(rows):
    # The slopes of a least concave majorant are the antitonic regression
    # of successive increments. Pool adjacent violators on each short row.
    if rows.shape[-1]==1:
        return rows[...,:0]
    flat = rows.reshape(-1,rows.shape[-1])
    slopes = np.zeros((len(flat),flat.shape[1]-1))
    for j,row in enumerate(flat.tolist()):
        stack = []
        for v,w in zip(row,row[1:]):
            gain,width = w-v,1
            while stack and stack[-1][0]*width <= gain*stack[-1][1]:
                a,b = stack.pop()
                gain += a
                width += b
            stack.append((gain,width))
        left = 0
        for gain,width in stack:
            if gain<=0:
                break
            slopes[j,left:left+width] = gain/width
            left += width
    return slopes.reshape(*rows.shape[:-1],-1)


def _branches(tables,H,probes,C,slopes,minus,log_minus=None,log_C=None):
    """Integer and relaxed suffix values for every probe set and branch."""
    r = probes.shape[1]
    cap = H-r
    G = tables.G
    outside = minus[probes[:,0],:cap+1] if r==1 else _pair_prices(G,cap,probes,False)
    branches = np.indices((4,)*r).reshape(r,-1).T
    rows = C[probes[:,None,:],branches]
    mass = tables.P[probes[:,None,:],0,branches].prod(2)
    choices = np.indices((tables.grid.h,)*r).reshape(r,-1).T
    choices = choices[choices.sum(1)<=cap]
    rem = cap-choices.sum(1)
    base = rows[:,:,:,0].sum(2)
    increments = rows-rows[:,:,:,0,None]
    reward = outside[:,None,rem]+increments[:,:,0,choices[:,0]]
    if r==2:
        reward += increments[:,:,1,choices[:,1]]
    ix = reward.argmax(2)
    value = base+reward.max(2)
    # Original mandatory values are outside the residual LP. Fractional
    # filling can cut at most one hull segment, hence at most one job.
    rival = _lp_outside(G,cap,probes)
    stacked = [np.broadcast_to(rival[:,None,:],(*base.shape,cap))]
    for i in range(r):
        stacked.append(slopes[probes[:,i,None],branches[:,i]])
    upper = base + np.sort(np.concatenate(stacked,axis=2),axis=2)[:,:,::-1][:,:,:cap].sum(2)
    ranges = np.ptp(G,axis=1)
    outside_range = np.where((probes[:,:,None]==np.arange(len(G))).any(1),0.,ranges).max(1)
    bound = np.maximum(outside_range[:,None],np.ptp(rows,axis=3).max(2))
    log_value = _log_values(value)+tables.log_shift
    expectation = (mass*value).sum(1)
    log_q = _log_values(expectation)+tables.log_shift
    if log_minus is not None:
        ids = np.flatnonzero((tables.L0[probes]==0.).all(1))
        sub = probes[ids]
        if len(ids):
            rival = log_minus[sub[:,0],:cap+1] if r==1 else _pair_prices(tables.log_G,cap,sub,True)
            lc = log_C[sub[:,None,:],branches]
            pay = np.logaddexp(rival[:,None,rem],lc[:,:,0,choices[:,0]])
            if r==2:
                pay = np.logaddexp(pay,lc[:,:,1,choices[:,1]])
            log_value[ids] = pay.max(2)
            ix[ids] = pay.argmax(2)
            weights = tables.log_P[sub[:,None,:],0,branches].sum(2)
            log_q[ids] = np.logaddexp.reduce(weights+log_value[ids],axis=1)
    return (expectation,(mass*upper).sum(1),log_q,branches,choices[ix],value,upper,bound,log_value)


def two_site_plan(tables,H):
    value,blocks,minus,upper,log_minus = _portfolio_data(tables,H)
    _,bound,_,_ = stopping_values(tables,H,minus,upper)
    funded = set(np.flatnonzero(blocks))
    order = sorted(range(len(blocks)),key=lambda i:(-bound[i],_site_key(tables,i)))
    pool = sorted(funded.union(
        [i for i in order if i not in funded][:max(1,10-len(funded))]),
        key=lambda i:_site_key(tables,i))
    C = conditional_curves(tables)
    slopes = _increment_slopes(C)
    log_C = conditional_curves(tables,logs=True) if log_minus is not None else None
    candidates = np.array(pool)[:,None]
    best = None
    for r in range(1,min(2,len(pool),H)+1):
        if r==2:
            a,b = np.triu_indices(len(pool),1)
            candidates = np.array(pool)[np.column_stack((a,b))]
        result = _branches(tables,H,candidates,C,slopes,minus,log_minus,log_C)
        q,lp,logs = result[:3]
        j = min(range(len(q)),key=lambda i:(-q[i],-logs[i]))
        probe = tuple(map(int,candidates[j]))
        key = (-q[j],-logs[j],tuple(_site_key(tables,i) for i in probe))
        if best is None or key<best[0]:
            best = key,probe,j,result
    _,probe,j,result = best
    q,lp,logs,z,suffix,values,uppers,bounds,branch_logs = result
    scale = np.exp(tables.log_shift)
    branches = {}
    for k,outcome in enumerate(z):
        v,u = values[j,k]*scale,uppers[j,k]*scale
        branches[tuple(outcome)] = Continuation(tuple(map(int,suffix[j,k])),float(v),
            float(u),float(max(0.,u-v)),float(bounds[j,k]*scale),float(branch_logs[j,k]))
    # For an omitted probe use a reachable-state maximum and charge its
    # companion at the largest reachable improvement of any other site.
    omitted = list(set(range(len(blocks)))-set(pool))
    omission = tables.omission_bound
    if omitted:
        peak = np.maximum(0.,tables.L.max(1)-tables.L0)
        high = peak[omitted].max() + (peak.max() if H>1 else 0.) + value
        omission = max(omission,float(max(0.,high-q[j])*scale))
    win = max(value,float(q[j]))
    return TwoSitePlan(probe,tuple(tables.partitions[i] for i in probe) if tables.partitions else (),
                       branches,float(win*scale),float(value*scale),float(lp[j]*scale),
                       float(max(0.,lp[j]-win)*scale),omission,blocks,float(logs[j]))
