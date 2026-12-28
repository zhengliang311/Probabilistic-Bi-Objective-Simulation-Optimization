"""One-site report replacement with a fixed physical reference mapped to (1, 1).

Rows of a menu are experiments, so one design may occur at several horizons.
The outside option is the full paid optimum excluding the queried design.
"""

from dataclasses import dataclass

import numpy as np
from scipy.special import erfcx, log_ndtr, ndtr, ndtri, owens_t


_SQRT2 = np.sqrt(2.)
_TINY = np.finfo(float).tiny
_LOG_NORM = .5 * np.log(2 * np.pi)
_GL_X, _GL_W = np.polynomial.legendre.leggauss(32)
_GL_X = (_GL_X + 1.) / 2.
_GL_W /= 2.
_SPLITS = (.25, .5, .75)
_STRIKES = np.array([.75, .8125, .875, .9375])
_THETA = ndtri(_STRIKES)


def _vectors(*args):
    if all(isinstance(x, np.ndarray) and x.dtype == float and x.shape == args[0].shape
           for x in args):
        return args[0].shape, *(x.ravel() for x in args)
    arrays = np.broadcast_arrays(*(np.asarray(x, float) for x in args))
    return arrays[0].shape, *(x.ravel() for x in arrays)


def bvnorm_cdf_exact(a, b, rho):
    """Standard bivariate normal CDF via Owen's two T functions."""
    shape, a, b, r = _vectors(a, b, rho)
    pa, pb = ndtr(a), ndtr(b)
    out = pa * pb
    pos, neg = r == 1., r == -1.
    out[pos] = np.minimum(pa[pos], pb[pos])
    # Reflect the interval at rho=-1 before subtracting two near-unit CDFs.
    if neg.any():
        out[neg] = np.minimum(pa[neg], pb[neg]) - ndtr(-np.maximum(a[neg], b[neg]))
    mid = (np.abs(r) < 1.) & (r != 0.) & np.isfinite(a) & np.isfinite(b)
    # Two Owen terms on very different scales can cancel the entire joint
    # tail. Condition on the rarer marginal, factoring out its endpoint PDF.
    rare = mid & (np.minimum(a, b) < -8.)
    if rare.any():
        from scipy.integrate import quad
        for i in np.flatnonzero(rare):
            u, v = sorted((a[i], b[i]))
            corr = r[i]
            sd = np.sqrt((1.-corr)*(1.+corr))
            # Resolve a narrow conditional step when |rho| approaches one.
            shift = (v+u) - (1.+corr)*u if corr < 0. else (v-u) + (1.-corr)*u
            end = 96. / (np.hypot(u, np.sqrt(96.))-u)
            points = [(z*sd-shift)/corr for z in (-40., -8., 0., 8.)]

            def integrand(t):
                return np.exp(t*(u-.5*t)) * ndtr((shift+corr*t)/sd)

            out[i] = np.exp(-.5*u*u-_LOG_NORM) * quad(
                integrand, 0., end, points=points, epsabs=1.e-310, epsrel=1.e-12)[0]
        mid &= ~rare
    axis = mid & ((a == 0.) | (b == 0.))
    if axis.any():
        h, corr = a[axis] + b[axis], r[axis]
        out[axis] = .5 * ndtr(h) + owens_t(h, corr / np.sqrt((1.-corr)*(1.+corr)))
    both = mid & ~axis
    if both.any():
        u, v, corr = a[both], b[both], r[both]
        # Form the small differences before multiplying by the correlation.
        sign = np.sign(corr)
        gap = sign - corr
        scale = np.sqrt((1.-corr)*(1.+corr))
        with np.errstate(over="ignore"):
            h1 = ((v-sign*u) + gap*u) / u / scale
            h2 = ((u-sign*v) + gap*v) / v / scale
        out[both] = (.5 * (pa[both] + pb[both]) - owens_t(u, h1) - owens_t(v, h2)
                     - .5 * ((u < 0.) != (v < 0.)))
    return np.clip(out, 0., np.minimum(pa, pb)).reshape(shape)


def _threshold(q, rho, t, p, theta=None):
    # Never divide a difference of two rounded quantiles by a tiny rho.
    # With probability inputs, invert the local Taylor series for Phi at
    # the strike. In particular a closed-threshold tie has exactly gap=0.
    if theta is None:
        theta = ndtri(t)
    gap = q-theta
    near = (np.abs(gap) < 1e-4) & (rho < 1e-4)
    difference = (ndtr(q) if p is None else p) - t
    if near.any():
        if p is not None:
            h = theta[near]
            d = difference[near]*np.exp(.5*h*h + _LOG_NORM)
            gap[near] = d*(1. + d*(h/2. + d*((2.*h*h+1.)/6. + d*h*(6.*h*h+7.)/24.)))
        else:
            # Standalone log_K accepts q itself. Resolve its last bits
            # relative to the mathematical quantile, once per close pair.
            import mpmath as mp
            with mp.workdps(50):
                for i in np.flatnonzero(near):
                    x, y = mp.mpf(float(q[i])), mp.mpf(float(t[i]))
                    gap[i] = float(x - mp.sqrt(2)*mp.erfinv(2*y-1))
                    difference[i] = float(mp.ncdf(x)-y)
    k = np.sqrt((1.-rho)*(1.+rho))
    return (gap + rho*rho*theta/(1.+k)) / rho, difference


def T(p, rho, t, *, q=None):
    """Probability of reaching the *closed* eligibility threshold."""
    theta = _THETA[0] if np.isscalar(t) and t == .75 else ndtri(t)
    shape, p, r, t, q, theta = _vectors(p, rho, t, ndtri(p) if q is None else q, theta)
    out = (p >= t).astype(float)
    binary = (r == 1.) & (t > 0.)
    out[binary] = p[binary]
    mid = (r > 0.) & (r < 1.) & (p > 0.) & (p < 1.) & (t > 0.) & (t < 1.)
    out[mid] = ndtr(_threshold(q[mid], r[mid], t[mid], p[mid], theta[mid])[0])
    return out.reshape(shape)


def T_upper(p, rho, c=.75, *, q=None):
    """Closed admission bound given only an upper bound on rho.

    For p < c and c >= .5 the derivative of the standardized cutoff has
    sign ndtri(c)/sqrt(1-rho**2) - ndtri(p) > 0. At and above the strike,
    rho=0 already admits with certainty.
    """
    if q is None:
        q = ndtri(p)
    p, rho, q = np.broadcast_arrays(p, rho, q)
    if c < .5:
        return markov_admission(p, c)
    low = p < c
    out = np.ones(p.shape)
    if low.any():
        out[low] = T(p[low], rho[low], c, q=q[low])
    return out


def _tail_log_hinge(theta, r, z):
    """Positive integral for z <= 0, free of small-CDF subtraction.

    Integrate P(P' >= u) from t to 1, substituting u=Phi(theta+r*v).
    Factoring phi(theta)*Phi(z) leaves a scaled erfcx ratio times
    exp(-rate*v-v^2/2). Integrate to a relative exponent drop of 48.
    """
    k = np.sqrt((1.-r)*(1.+r))
    rate = theta*r - z*k
    end = 96. / (np.hypot(rate, np.sqrt(96.)) + rate)
    v = end[:, None] * _GL_X
    ratio = erfcx((k[:, None]*v - z[:, None])/_SQRT2) / erfcx(-z/_SQRT2)[:, None]
    integral = end * np.sum(_GL_W * ratio * np.exp(-(rate[:, None] + .5*v)*v), axis=1)
    return -.5*theta*theta - _LOG_NORM + log_ndtr(z) + np.log(r) + np.log(integral)


def _interior_hinge(q, r, t, want_log, p, theta):
    z, diff = _threshold(q, r, t, p, theta)
    # Rare right-tail events need relative accuracy, including when Phi(z)
    # and the hinge have both rounded to zero. Near rho=0 use the same
    # integral to resolve cancellation at the strike.
    tail = (z < -3.) | ((z <= 0.) & ((r < 1e-5) | (t > .999999)))
    regular = ~tail
    out = np.zeros_like(q)
    if tail.any():
        value = _tail_log_hinge(theta[tail], r[tail], z[tail])
        out[tail] = value if want_log else np.exp(value)
    if regular.any():
        a, b, corr, strike = q[regular], z[regular], r[regular], t[regular]
        h = bvnorm_cdf_exact(a, b, corr) - strike * ndtr(b)
        # K(p,t) = p-t + K(1-p,1-t). This avoids subtraction of
        # nearly equal central probabilities for very narrow innovations.
        reflect = (b > 0.) & ((corr < 1e-5) | (strike > .999999))
        if reflect.any():
            put = _tail_log_hinge(-theta[regular][reflect], corr[reflect], -b[reflect])
            h[reflect] = diff[regular][reflect] + np.exp(put)
        h = np.maximum(h, np.maximum(diff[regular], 0.))
        with np.errstate(divide="ignore"):
            out[regular] = np.log(h) if want_log else h
    return out


def K(p, rho, t, *, q=None, theta=None):
    """E[(P'-t)_+] in the Gaussian rank experiment, including all atoms."""
    if theta is None:
        theta = _THETA[0] if np.isscalar(t) and t == .75 else ndtri(t)
    shape, p, r, t, q, theta = _vectors(p, rho, t, ndtri(p) if q is None else q, theta)
    out = np.maximum(p-t, 0.)
    binary = r == 1.
    out[binary] = p[binary] * (1.-t[binary])
    mid = (r > 0.) & (r < 1.) & (p > 0.) & (p < 1.) & (t > 0.) & (t < 1.)
    if mid.any():
        out[mid] = _interior_hinge(q[mid], r[mid], t[mid], False, p[mid], theta[mid])
    return out.reshape(shape)


def log_K(q, rho, t, *, probability=None):
    """Log hinge, accepting a probit q so finite far tails remain distinct."""
    theta = _THETA[0] if np.isscalar(t) and t == .75 else ndtri(t)
    shape, q, r, t, theta = _vectors(q, rho, t, theta)
    with np.errstate(divide="ignore"):
        p = None if probability is None else np.broadcast_to(probability, shape).ravel()
        out = np.log(np.maximum((ndtr(q) if p is None else p)-t, 0.))
        out[t == 0.] = log_ndtr(q[t == 0.])
        binary = r == 1.
        out[binary] = log_ndtr(q[binary]) + np.log1p(-t[binary])
    mid = np.isfinite(q) & (r > 0.) & (r < 1.) & (t > 0.) & (t < 1.)
    if mid.any():
        out[mid] = _interior_hinge(q[mid], r[mid], t[mid], True,
                                   None if p is None else p[mid], theta[mid])
    return out.reshape(shape)


def updated_sd(v, noise, b):
    """Standard deviation of an updated mean, for per-call noise variance."""
    v, noise, b = np.broadcast_arrays(v, noise, b)
    sd = np.sqrt(v + noise / b)
    return np.where(noise == 0., np.sqrt(v),
                    np.divide(v, sd, out=np.zeros_like(sd), where=sd > 0.))


def _ei_ratio(a):
    """EI(-a, 1) / phi(a) for positive tail distances."""
    far = a > 100.
    ratio = np.empty_like(a)
    u = a[~far]
    ratio[~far] = 1. - u*np.sqrt(np.pi/2.)*erfcx(u*np.sqrt(.5))
    x = 1. / a[far]**2
    ratio[far] = x*(1.-x*(3.-x*(15.-105.*x)))
    return ratio


def _ei(diff, sd):
    """Positive part of N(diff,sd**2), with an exact zero-variance atom."""
    pos = sd > 0.
    z = diff / np.where(pos, sd, 1.)
    d, s = np.broadcast_arrays(diff, sd)
    # Only the right tail rounds to the deterministic payoff. Price each
    # left tail on its own scale, independent of the number of strips.
    out = np.maximum(d, 0., out=np.empty_like(z))
    mid = pos & (np.abs(z) <= 9.)
    u = z[mid]
    out[mid] = np.maximum(d[mid]*ndtr(u) + s[mid]*np.exp(-.5*u*u-_LOG_NORM), 0.)
    left = pos & (z < -9.)
    if left.any():
        a = -z[left]
        out[left] = s[left]*np.exp(-.5*a*a-_LOG_NORM)*_ei_ratio(a)
    return out


def expected_area(means, sds):
    return np.prod(_ei(1.-np.asarray(means), np.asarray(sds)), axis=-1)


def full_reoptimization_upper(means, sds, horizons, admit_upper, deletion_gap=0.):
    """Bound full post-observation DP gain per call over a site/horizon grid.

    Removing the queried site leaves a feasible paid path worth at most d_j.
    Its insertion changes density only in its rectangle, by at most one.
    Prefix SDs are safe by separate convexity and objective independence.
    """
    area = expected_area(means[:, None, :], sds)
    return float(np.max((deletion_gap + admit_upper * area) / horizons)) + 1.e-12


def log_E_area(means, sds):
    """Log expected in-box area via the scaled normal Mills ratio."""
    diff, sd = 1.-np.asarray(means), np.asarray(sds)
    z = diff / np.where(sd > 0., sd, 1.)
    with np.errstate(divide="ignore"):
        out = np.log(_ei(diff, sd))
    tail = (sd > 0.) & (z < -5.)
    a = -z[tail]
    out[tail] = np.log(sd[tail]) - .5*a*a - _LOG_NORM + np.log(_ei_ratio(a))
    return out.sum(axis=-1)


@dataclass
class Menu:
    """One row per (site,b). Site IDs from len(p) onward denote openings."""
    site_ids: np.ndarray
    means: np.ndarray
    sds: np.ndarray
    admission: np.ndarray
    rho: np.ndarray
    b: np.ndarray

    def __post_init__(self):
        self.site_ids = np.asarray(self.site_ids, int)
        self.means = np.asarray(self.means, float)
        self.sds = np.asarray(self.sds, float)
        self.admission = np.asarray(self.admission, float)
        self.rho = np.asarray(self.rho, float)
        self.b = np.asarray(self.b, int)


@dataclass
class MenuResult:
    """Winner and distinct polish origins are row indices into the input menu."""
    winner: int
    top_openings: np.ndarray
    scores: np.ndarray
    log_scores: np.ndarray
    tie_ei: np.ndarray
    upper_bounds: np.ndarray
    n_exact_evals: int
    n_pruned: int


def _axis(edges, mean, sd, descending):
    """In-box interval mass, conditional mean, and strict right rank per axis.

    A point on an edge occupies the slot to its left but the right rank is
    incremented. The two ranks thus exclude ties from both surviving chains.
    """
    n = len(edges)
    breaks = edges[:, ::-1] if descending else edges
    a = np.column_stack((np.full(n, -np.inf), breaks, np.ones(n)))
    z = (a - mean[:, None]) / np.where(sd > 0., sd, 1.)[:, None]
    # At a positive left endpoint subtract survival functions. Evaluate
    # once at each boundary, converting to a CDF only across zero.
    small = ndtr(-np.abs(z))
    lo, hi = z[:, :-1], z[:, 1:]
    w = np.where(lo > 0., small[:, :-1] - small[:, 1:],
                 np.where(hi > 0., 1.-small[:, 1:], small[:, 1:]) - small[:, :-1])
    dm = -np.diff(np.exp(-.5*z*z-_LOG_NORM), axis=1)
    mu = mean[:, None] + sd[:, None]*np.divide(dm, w, out=dm, where=w > 0.)
    mu = np.clip(mu, a[:, :-1], a[:, 1:])
    if descending:
        w, mu = w[:, ::-1], mu[:, ::-1]
    right = np.broadcast_to(np.arange(w.shape[1]), w.shape)
    atoms = np.flatnonzero(sd == 0.)
    if len(atoms):
        edge, val = edges[atoms], mean[atoms, None]
        left = np.sum(edge > val if descending else edge < val, axis=1)
        right = right.copy()
        right[atoms, left] += np.any(edge == val, axis=1)
        w[atoms] = 0.
        w[atoms, left] = mean[atoms] < 1.
        mu[atoms, left] = mean[atoms]
    return w, mu, right


def _insertion_cells(front, prob, means, sds, deletion, beta):
    """Cell weights and hinge coefficients shared by both envelope endpoints."""
    c = 1. - beta
    n = len(means)
    x, y = front[..., 0], front[..., 1]
    k = x.shape[-1]
    wx, mx, rx = _axis(np.broadcast_to(x, (n, k)), means[:, 0], sds[:, 0], False)
    wy, my, ry = _axis(np.broadcast_to(y, (n, k)), means[:, 1], sds[:, 1], True)
    # Form cell geometry only for occupied intervals, including every
    # positive Gaussian tail and the single rank of an exact atom.
    if k > 8:
        # Skip empty X intervals before building the Cartesian product.
        # np.nonzero preserves the (row, i, j) summation order.
        rows, ix = np.nonzero(wx)
        pair, j = np.nonzero(wy[rows])
        row, i = rows[pair], ix[pair]
    else:
        row, i, j = np.nonzero((wx[:, :, None] != 0.) & (wy[:, None, :] != 0.))
    mass = wx[row, i]*wy[row, j]
    # Positions [0,L) and [R,n) survive, including with an exact atom tie.
    L = np.minimum(i, j)
    R = np.maximum(rx[row, i], ry[row, j])
    X, Y = mx[row, i], my[row, j]
    x, y, prob = np.atleast_2d(x, y, prob)
    ones = np.ones(len(x))
    xs, yp = np.column_stack((x, ones)), np.column_stack((ones, y))
    pp = np.column_stack((c*ones, prob))
    rate = (prob-c)/beta
    height = ((yp[:, :-1]-y)*rate + (1.-yp[:, :-1])*np.maximum(pp[:, :-1], prob))
    dx = np.diff(xs, axis=1)
    zeros = np.zeros(len(x))
    prefix = np.column_stack((zeros, np.cumsum(height*dx, axis=1)))
    # The same path is used for each opening and nonincumbent repeat.
    # Incumbent rows can have different paths after deletion.
    path = 0 if len(x) == 1 else row
    if deletion is None:
        deletion = prefix[path, -1]
    else:
        deletion = np.broadcast_to(deletion, (n,))[row]
    # Shorten the last left strip to X. Replace the first right strip's
    # predecessor by Y. The suffix after that strip stays unchanged.
    left_height = np.column_stack((zeros, height))[path, L]
    left = prefix[path, L] + left_height*(X-xs[path, L])
    nxt = np.minimum(R+1, k)
    span = np.column_stack((dx, zeros))[path, R]
    pl, pr = pp[path, L], pp[path, nxt]
    right = (prefix[path, -1] - prefix[path, nxt]
             + span*((Y-yp[path, nxt])*(pr-c)/beta + (1.-Y)*pr))
    width = xs[path, R]-X
    w1, w2 = width*(1.-yp[path, L]), span*(1.-Y)
    slope = width*(yp[path, L]-Y)/beta
    # B(p')-d = gap + slope*(p'-c) + w1*(p'-pL)+ + w2*(p'-pR)+.
    gap = left + right + w1*pl - deletion
    geometry = i, j, xs, yp, left_height, span, prefix[:, -1]
    return row, mass, gap, slope, w1, w2, L, nxt, np.broadcast_to(pp, (n, k+1)), geometry


def _replay_residual(mean, sd, lower, upper, a0, ax, ay, axy):
    """Integrate the bilinear excess on the mean cell, net of its value at the mean."""
    # Each axis loses two tails. Integrate the residual of (upper-X)
    # directly, including a zero lower-tail contribution at -infinity.
    scale = np.where(sd > 0., sd, 1.)
    below = np.where(sd > 0., ndtr((lower-mean)/scale), 0.)
    above = np.where(sd > 0., ndtr((mean-upper)/scale), 0.)
    width = np.where(np.isfinite(lower), upper-lower, 0.)
    dx, dy = (_ei(mean-upper, sd) - width*below - _ei(lower-mean, sd)).T
    lost_x, lost_y = (below+above).T
    wx, wy = 1.-lost_x, 1.-lost_y
    u, v = (upper-mean).T
    return (-a0*(lost_x + wx*lost_y) + ax*(dx*wy - u*lost_y) + ay*(dy*wx - v*lost_x)
            + axy*(u*dy + v*dx + dx*dy))


def _cell_excess(front, prob, means, sds, admission, rho, deletion, beta,
                 q=None, front_theta=None, log_excess=None, *, loss=0., replay=None):
    """Conditional insertion excess, net of any incumbent deletion loss."""
    c, n = 1. - beta, len(means)
    row, mass, gap, slope, w1, w2, L, nxt, pp, geometry = _insertion_cells(
        front, prob, means, sds, deletion, beta)
    first = pp[row, L] <= pp[row, nxt]
    lo, hi = np.where(first, L, nxt), np.where(first, nxt, L)
    wl, wh = np.where(first, w1, w2), np.where(first, w2, w1)
    tl, th = pp[row, lo], pp[row, hi]
    gl = gap + slope*(tl-c)
    gh = gl + (slope+wl)*(th-tl)
    # Active knots and the slope just below the first crossing account
    # for each slope increment once, including coincident knots.
    # Sum nonnegative coefficients at the common strikes *before* pricing.
    # Most neighbor strikes have zero aggregate weight.
    if q is None:
        q = ndtri(admission)
    jump = np.bincount(row, weights=mass*np.maximum(gap, 0.), minlength=n)
    cols = pp.shape[1]
    start = row * cols
    coef = (np.bincount(start+lo, weights=np.where(gl >= 0., mass*wl, 0.), minlength=pp.size)
            + np.bincount(start+hi, weights=np.where(gh >= 0., mass*wh, 0.), minlength=pp.size))
    coef[::cols] += np.bincount(row, weights=np.where(gap >= 0., mass*slope, 0.), minlength=n)
    active = np.flatnonzero(coef)
    rows = active // cols
    strikes = pp[rows, active % cols]
    if front_theta is None:
        front_theta = ndtri(pp[:1] if prob.ndim == 1 else pp)
    theta = np.broadcast_to(front_theta, pp.shape)[rows, active % cols]
    coeff = coef[active]
    cross = (gap < 0.) & (gh + (slope+wl+wh)*(1.-th) > 0.)
    if cross.any():
        # Interpolate from the upper endpoint of the crossing segment to
        # preserve a crossing that coincides with a neighbor's knot.
        s = (slope + wl*(gl < 0.) + wh*(gh < 0.))[cross]
        tk = np.where(gl >= 0., tl, th)[cross]
        gk = np.where(gl >= 0., gl, gh)[cross]
        root = np.clip(tk - np.divide(gk, s, out=np.zeros_like(gk), where=s > 0.), c, 1.)
        rows = np.concatenate((rows, row[cross]))
        strikes = np.concatenate((strikes, root))
        theta = np.concatenate((theta, ndtri(root)))
        coeff = np.concatenate((coeff, s * mass[cross]))
    # Price the envelope at p separately from the innovation. Above the
    # closed threshold only a downward crossing loses the admission jump.
    admitted = admission >= c
    base = np.where(admitted, jump, 0.)
    tail = np.zeros(n)
    j = np.flatnonzero((jump > 0.) & (rho > 0.) & (c > 0.))
    if len(j):
        down = admitted[j]
        tail[j] = np.where(down, -jump[j], jump[j]) * T(
            np.where(down, 1.-admission[j], admission[j]), rho[j],
            np.where(down, 1.-c, c), q=np.where(down, -q[j], q[j]))

    # K(p,t) = (p-t) + K(1-p,1-t) for every t < p, including
    # neighbour knots and the crossing of the deletion alternative.
    prob_k, q_k = admission[rows], q[rows]
    put = strikes < prob_k
    if put.any():
        base += np.bincount(rows[put], weights=coeff[put]*(prob_k[put]-strikes[put]), minlength=n)
        prob_k[put] = 1.-prob_k[put]
        q_k[put] *= -1.
        strikes[put] = 1.-strikes[put]
        theta[put] *= -1.
    if len(rows):
        values = K(prob_k, rho[rows], strikes, q=q_k, theta=theta)
        tail += np.bincount(rows, weights=coeff * values, minlength=n)
    if replay is not None and replay.any():
        # On a strict front the deleted site's two ranks coincide. Only
        # that cell can absorb the loss, and only on the unclipped branch.
        i, j, xs, yp, left_height, span, path_value = geometry
        rank = np.sum(xs < means[:, :1], axis=1)
        p = admission[row]
        raw = (gap + slope*(p-c) + w1*np.maximum(p-pp[row, L], 0.)
               + w2*np.maximum(p-pp[row, nxt], 0.))
        center = np.flatnonzero(replay[row] & admitted[row] & (i == j)
                                & (i == rank[row]) & (raw >= 0.))
        r, m, right = row[center], L[center], nxt[center]
        # At the upper corner only the overlap on the next strip changes.
        # Moving left shortens the preceding strip, moving down changes
        # the next strip's density, and the exclusive rectangle is bilinear.
        bx, by = xs[r, m], yp[r, m]
        lower = np.column_stack((np.where(m > 0, xs[r, m-1], -np.inf),
                                 np.where(m < cols-1, yp[r, right], -np.inf)))
        pl, pr, p = pp[r, m], pp[r, right], admission[r]
        width = span[center]
        a0 = (path_value[r] - deletion[r]
              + width*(1.-by)*(np.maximum(p, pr)-np.maximum(pl, pr)))
        ax = (1.-by)*np.maximum(p, pl) - left_height[center]
        ay = width*(np.maximum(p, pr) - (pr-c)/beta)
        cell = mass*np.maximum(raw, 0.)
        cell[center] = _replay_residual(means[r], sds[r], lower, np.column_stack((bx, by)),
                                        a0, ax, ay, (p-c)/beta)
        base[r] = np.bincount(row, weights=cell, minlength=n)[r]
        loss = np.broadcast_to(loss, (n,)).copy()
        loss[r] = 0.
    base -= loss
    value = base + tail
    if log_excess is not None and (value < _TINY).any():
        # Log addition is valid only for a sum of nonnegative tails.
        tiny = ((value < _TINY) & (rho > 0.) & np.isfinite(q)
                & (base == 0.) & ~(admitted & (jump > 0.)))
        j = tiny & (jump > 0.)
        if j.any():
            z = q[j]
            mid = rho[j] < 1.
            if mid.any():
                i = np.flatnonzero(j)[mid]
                z[mid], _ = _threshold(q[i], rho[i], np.full(len(i), c), admission[i])
            log_excess[j] = np.log(jump[j]) + log_ndtr(z)
        k = tiny[rows] & (coeff > 0.) & (strikes < 1.)
        if k.any():
            i = rows[k]
            terms = np.log(coeff[k]) + log_K(q_k[k], rho[i], strikes[k], probability=prob_k[k])
            np.logaddexp.at(log_excess, i, terms)
    return value


def _switch(f, p, sol, menu, rows, deletion, beta, q, front_theta, logs):
    ids = menu.site_ids[rows]
    front = np.asarray(sol.indices, int)
    hit = ids[:, None] == front
    incumbent = hit.any(axis=1)
    same = ids < len(p)
    ii = np.flatnonzero(same)
    same[ii] &= ((menu.means[rows[ii]] == f[ids[ii]]).all(axis=1)
                 & (menu.admission[rows[ii]] == p[ids[ii]]))
    gain = np.empty(len(rows))
    for remove in (False, True):
        loc = np.flatnonzero(incumbent == remove)
        if not len(loc):
            continue
        path = front
        theta = front_theta
        if remove:
            full = np.broadcast_to(front, (len(loc), len(front)))
            path = full[~hit[loc]].reshape(len(loc), -1)
            # The first column is always the admission threshold.
            kept = np.column_stack((np.ones(len(loc), bool), ~hit[loc]))
            theta = np.broadcast_to(front_theta, kept.shape)[kept].reshape(len(loc), -1)
        r = rows[loc]
        log_excess = logs[r]
        gain[loc] = _cell_excess(f[path], p[path], menu.means[r], menu.sds[r],
                                 menu.admission[r], menu.rho[r], deletion[r], beta, q[r], theta,
                                 log_excess, loss=sol.lower-deletion[r],
                                 replay=same[loc] if remove else None)
        tiny = np.isfinite(log_excess)
        if tiny.any():
            logs[r[tiny]] = log_excess[tiny] - np.log(menu.b[r[tiny]])
    # A paid design with no innovation reproduces its state.
    constant = ((menu.rho[rows] == 0.) | (menu.admission[rows] == 0.)
                | (menu.admission[rows] == 1.))
    gain[same & constant & (menu.sds[rows] == 0.).all(axis=1)] = 0.
    return gain / menu.b[rows]


def _ehvi(front, means, sds):
    # Each strip has width (upper-X)+ - (lower-X)+ and a constant ceiling.
    x = np.r_[front[:, 0], 1.]
    y = np.r_[1., front[:, 1]]
    corners = _ei(x-means[:, :1], sds[:, :1])
    widths = np.maximum(np.diff(corners, axis=1, prepend=0.), 0.)
    return np.sum(widths*_ei(y-means[:, 1:], sds[:, 1:]), axis=1)


class StripGain:
    """Upper bound on the positive *excess*, before the admission experiment.

    To the right of X the new density is at most the union height. Integrating
    the uncovered part gives HV improvement, the covered part at most slack.
    A forced insertion can also REMOVE dominators left of X. There the new
    density is unchanged or extends an earlier strip. Hence a strip with
    density H needs a left allowance A=max(previous H, H)-H <= slack.
    Charge A across the strip, then slack-A only to the right of X.

    For a prefix screen drop the Y indicator and the subtracted left hinge,
    capping at total slack. Each remaining hinge is convex, as is improvement
    separately in each coordinate (integrate over uncovered horizontal or
    vertical slices). Independent Gaussian variance increments therefore
    increase both bounds by Jensen. At exact SDs use both hinges and P(Y<1).
    The area cap follows by removing the insertion from its new chain:
    the resulting paid chain is feasible, and the insertion can improve its
    density only inside its rectangle, by at most one.
    """
    def __init__(self, front, prob, beta=.25):
        self.x = np.r_[front[:, 0], 1.]
        self.y = np.r_[1., front[:, 1]]
        self.coarse = (front[np.linspace(0, len(front)-1, 5, dtype=int)]
                       if len(front) > 8 else None)
        prev = np.r_[1.-beta, prob[:-1]]
        if len(front):
            height = (-np.diff(self.y) * ((prob-(1.-beta))/beta)
                      + (1.-self.y[:-1])*np.maximum(prev, prob))
            slack = np.maximum(1.-self.y[1:] - height, 0.)
            left = np.maximum.accumulate(height) - height
            self.rest = np.maximum(slack - left, 0.)
            self.base = np.diff(self.x) @ left
            self.cap = np.diff(self.x) @ slack
            self.rate = np.clip((prob-(1.-beta))/beta, 0., 1.)
            self.ceiling = self.y[1:] + np.divide(slack, 1.-self.rate,
                                                  out=np.zeros_like(slack), where=self.rate < 1.)

    def __call__(self, means, sds, *, prefix=False, floor=-np.inf):
        return self.horizons(means, sds[:, None, :], prefix=prefix,
                             floor=np.asarray(floor).reshape(-1, 1))[:, 0]

    def coarse_bound(self, means, sd_max, floor):
        """One horizon in gain units. Removing points expands uncovered
        area. Keep the slack cap of the full front.
        """
        area = expected_area(means, sd_max)
        if self.coarse is not None:
            live = np.flatnonzero(area >= floor)
            if len(live):
                hv = _ehvi(self.coarse, means[live], sd_max[live])
                area[live] = np.minimum(area[live], hv + self.cap)
        return area

    def prefix_max(self, means, sds, h, floor=-np.inf):
        """Maximum prefix gain per call, or a cheaper upper bound below floor.

        Updated SDs increase with b, so by separate convexity each
        intermediate gain is at most the last gain (before division by b).
        """
        if floor > 0.:
            cutoff = floor - 2.e-12
            bound = self.coarse_bound(means, sds[:, -1], cutoff*h[0]) / h[0]
            live = np.flatnonzero(bound >= cutoff)
            if len(live):
                bound[live] = self._prefix_live(means[live], sds[live], h, cutoff)
            return bound
        return self._prefix_live(means, sds, h, floor)

    def _prefix_live(self, means, sds, h, floor):
        if len(h) <= 2:
            return (self.horizons(means, sds, prefix=True, floor=floor*h) / h).max(axis=1)
        ends = self.horizons(means, sds[:, ::len(h)-1], prefix=True, floor=floor*h[0])
        best = np.maximum(ends[:, 0]/h[0], ends[:, 1]/h[-1])
        for j in range(1, len(h)-1):
            i = np.flatnonzero(ends[:, 1]/h[j] + 1.e-12 >= best)
            if len(i):
                value = self(means[i], sds[i, j], prefix=True, floor=floor*h[j])
                best[i] = np.maximum(best[i], value/h[j])
        return best

    def horizons(self, means, sds, *, prefix=False, floor=-np.inf):
        """Gain bounds for (site, horizon) pairs. A floor is in gain units."""
        sx, sy = sds[..., :1], sds[..., 1:]
        if sx.shape[1] > 1 and (sx == sx[:, :1]).all():
            sx = sx[:, :1]
        if sy.shape[1] > 1 and (sy == sy[:, :1]).all():
            sy = sy[:, :1]
        ex = _ei(self.x-means[:, None, :1], sx)
        ey = _ei(self.y-means[:, None, 1:], sy)
        area = ex[..., -1]*ey[..., 0]
        if len(self.x) == 1:
            return area if area.shape == sds.shape[:2] else np.broadcast_to(area, sds.shape[:2]).copy()
        widths = np.maximum(ex[..., 1:] - ex[..., :-1], 0.)
        first = ex[..., 0]*ey[..., 0]
        hv = first + np.einsum('...i,...i->...', widths, ey[..., 1:])
        if prefix:
            bonus = np.minimum(self.cap, self.base + ex[..., 1:] @ self.rest)
        else:
            dy = 1.-means[:, 1:]
            std = sy[..., 0]
            inside = np.where(std > 0., ndtr(dy / np.where(std > 0., std, 1.)), dy > 0.)
            bonus = inside * (self.base + widths @ self.rest)
        bound = np.minimum(area, hv + bonus)
        # Both terms above are independently valid. Once below the floor,
        # the third (ceiling) term cannot change the screening decision.
        take = bound >= floor
        sparse = not take.all()
        if sparse:
            if not take.any():
                return np.broadcast_to(bound, sds.shape[:2]).copy()
            i, j = np.nonzero(take)
            widths = widths[i, j if widths.shape[1] > 1 else 0]
            ey = ey[i, j if ey.shape[1] > 1 else 0]
            first = first[i, j if first.shape[1] > 1 else 0]
            ceiling = _ei(self.ceiling-means[i, 1:], sds[i, j, 1:])
        else:
            ceiling = _ei(self.ceiling-means[:, None, 1:], sy)
        # For X in or before strip s and Y > y_s, s either keeps its
        # predecessor or follows the insertion. Its latter density is
        # <= 1-Y + rate_s*(Y-y_s). For Y <= y_s it is at most 1-Y.
        # Thus the positive change is bounded by the sum of two hinges
        # below. Majorize by the suffix maximum to make the integrated
        # bound convex in X, retaining monotonicity in both Gaussian SDs.
        # H_s >= rate_s*(1-y_s), so ceiling_s <= 1 and the first
        # (uncovered) density dominates every suffix maximum.
        density = self.rate * ey[..., 1:] + (1.-self.rate)*ceiling
        if prefix:
            density = np.maximum.accumulate(density[..., ::-1], axis=-1)[..., ::-1]
        local = self.base + first + np.einsum('...i,...i->...', widths, density)
        if sparse:
            bound = np.broadcast_to(bound, take.shape).copy()
            bound[i, j] = np.minimum(bound[i, j], local)
        else:
            bound = np.minimum(bound, local)
        return bound if bound.shape == sds.shape[:2] else np.broadcast_to(bound, sds.shape[:2]).copy()


def markov_admission(p, c=.75):
    """c * 1{P' >= c} <= P' pointwise, with E[P']=p at every rho."""
    return np.minimum(1., p / c) if c else np.ones_like(p)


def certain_insertion_bounds(front, prob, means, sds, beta=.25, *, deletion=None,
                             split=False):
    """Integrate [B(c)-d]+ and [B(1)-d]+ in the same conditional cells.

    At c only the two neighbours' probabilities contribute to overlap.
    Moving to 1 adds the exclusive rectangle and both overlap increments.
    An incumbent's outside option can exceed the value of its reduced path.
    """
    n = len(means)
    if front.shape[-2] == 0 and (deletion is None or not np.any(deletion)):
        area = expected_area(means, sds)
        return (np.zeros(n), area, *(r*area for r in _SPLITS)) if split else (np.zeros(n), area)
    row, mass, gap, slope, w1, w2, left, right, pp, _ = _insertion_cells(
        front, prob, means, sds, deletion, beta)
    pl, pr = pp[row, left], pp[row, right]
    high = gap + beta*slope + w1*(1.-pl) + w2*(1.-pr)
    a0 = np.bincount(row, weights=mass*np.maximum(gap, 0.), minlength=n)
    a1 = np.bincount(row, weights=mass*np.maximum(high, 0.), minlength=n)
    a1 = np.maximum(a0, a1)
    if not split:
        return a0, a1
    interior = []
    for r in _SPLITS:
        t = 1. - (1.-r)*beta
        mid = (gap + r*beta*slope + w1*np.maximum(t-pl, 0.) + w2*np.maximum(t-pr, 0.))
        interior.append(np.bincount(row, weights=mass*np.maximum(mid, 0.), minlength=n))
    return a0, a1, *interior


def certain_insertion(front, prob, means, sds, beta=.25):
    return certain_insertion_bounds(front, prob, means, sds, beta)[1]


def _scalar_area(f, front_ids, menu):
    front = f[front_ids]
    paid = menu.site_ids < len(f)
    area = np.empty(len(paid))
    if paid.any():
        ids, rows = np.unique(menu.site_ids[paid], return_inverse=True)
        delta = _ehvi(front, f[ids], np.zeros((len(ids), 2)))
        if len(front):
            exclusive = np.diff(np.r_[front[:, 0], 1.]) * -np.diff(np.r_[1., front[:, 1]])
            _, i, j = np.intersect1d(ids, front_ids, assume_unique=True, return_indices=True)
            delta[i] = exclusive[j]
        area[paid] = delta[rows]
    if not paid.all():
        area[~paid] = _ehvi(front, menu.means[~paid], menu.sds[~paid])
    return area


def _scalar(area, paid, menu, beta, logs=None):
    c = 1.-beta
    # Put-call parity computes K(c)-(p-c)+ without losing small gains.
    put = paid & (menu.admission > c)
    p, strike = np.where(put, 1.-menu.admission, menu.admission), np.where(put, beta, c)
    score = area*K(p, menu.rho, strike)/(beta*menu.b)
    if logs is not None:
        tiny = (score < _TINY) & (area > 0.) & (menu.rho > 0.) & (p > 0.) & (p < 1.)
        if tiny.any():
            logs[tiny] = (np.log(area[tiny]) - np.log(beta*menu.b[tiny])
                          + log_K(ndtri(p[tiny]), menu.rho[tiny], strike[tiny], probability=p[tiny]))
    return score


def insertion_endpoints(f, p, solution, menu, *, scalar=False, beta=.25, split=False):
    """Rowwise envelope endpoints, including the reduced paths of incumbents."""
    front = np.asarray(solution.indices, int)
    n = len(menu.b)
    if scalar:
        return np.zeros(n), _scalar_area(f, front, menu)
    if not len(front):
        return np.zeros(n), expected_area(menu.means, menu.sds)
    values = tuple(np.empty(n) for _ in range(2 + (len(_SPLITS) if split else 0)))
    incumbent = np.isin(menu.site_ids, front)
    block = max(1, 100000 // (len(front)+1)**2)
    for remove in (False, True):
        loc = np.flatnonzero(incumbent == remove)
        for start in range(0, len(loc), block):
            rows = loc[start:start+block]
            path, d = front, solution.lower
            if remove:
                ids = menu.site_ids[rows]
                full = np.broadcast_to(front, (len(rows), len(front)))
                path = full[full != ids[:, None]].reshape(len(rows), -1)
                d = np.asarray(solution.deletion_values)[ids]
            block_values = certain_insertion_bounds(
                f[path], p[path], menu.means[rows], menu.sds[rows], beta,
                deletion=d, split=split)
            for dest, src in zip(values, block_values):
                dest[rows] = src
    return values


def _deletion(p, solution, menu):
    d = np.full(len(menu.b), solution.lower, float)
    ids = menu.site_ids
    paid = ids < len(p)
    d[paid] = np.asarray(solution.deletion_values)[ids[paid]]
    return d


def envelope_upper(f, p, solution, menu, endpoints, *, scalar=False, beta=.25, exact=False,
                   floor=-np.inf, q=None, tol=1.e-12):
    """Upper score per call using an upper or exact rank correlation.

    On [c,1], the positive part is convex with nonnegative slopes, hence
    bounded by its secant. Its nonnegative integrated intercept and slope
    multiply T and K respectively. Gaussian garbling from a larger rho to
    a smaller one contracts the expectation of the convex hinge K.
    """
    a0, a1 = endpoints[:2]
    if scalar:
        return _scalar(a1, menu.site_ids < len(f), menu, beta) + 1.e-12
    c = 1. - beta
    if q is None:
        q = ndtri(menu.admission)
    value = _deletion(p, solution, menu) - solution.lower
    admit = a0 > 0.
    if admit.any():
        prob = (T if exact else T_upper)(menu.admission[admit], menu.rho[admit], c, q=q[admit])
        value[admit] += a0[admit] * prob
    hinge = a1 > a0
    if floor > 0.:
        # Even the binary experiment gives K(c) <= beta*p. Use this
        # endpoint bound before pricing either of the two outer knots.
        binary = value + (a1-a0)*menu.admission
        drop = hinge & (binary/menu.b + 1.e-12 < floor-tol)
        value[drop] = binary[drop]
        hinge &= ~drop
    idx = np.flatnonzero(hinge)
    if not len(idx):
        return value/menu.b + 1.e-12
    slope = (a1[idx]-a0[idx])/beta
    if len(endpoints) == 2:
        value[idx] += slope * K(menu.admission[idx], menu.rho[idx], c, q=q[idx])
        return value/menu.b + 1.e-12

    # Price c and the last knot in one vector. A slope increment at c+r*beta
    # subtracts that increment times (1-r)K(c)-K(c+r*beta) from the secant.
    strikes = _STRIKES if beta == .25 else 1.-beta*np.array([1., .75, .5, .25])
    theta = _THETA if beta == .25 else ndtri(strikes)
    ordinates = np.stack([a[idx] for a in (a0, *endpoints[2:], a1)])
    slopes = np.diff(ordinates, axis=0) / (.25*beta)
    delta = np.maximum(np.diff(slopes, axis=0), 0.)
    coarse = np.maximum(slopes[3] - (ordinates[3]-ordinates[0])/(.75*beta), 0.)
    active = np.flatnonzero((coarse > 0.) | (delta[2] > 0.))
    i = np.concatenate((idx, idx[active]))
    knots = np.zeros(len(i), int)
    knots[len(idx):] = 3
    prices = K(menu.admission[i], menu.rho[i], strikes[knots], q=q[i], theta=theta[knots])
    price = prices[:len(idx)]
    gap = np.zeros(len(idx))
    gap[active] = np.maximum(.25*price[active]-prices[len(idx):], 0.)
    single = value[idx] + slope*price
    two = single - coarse*gap
    # A row below the floor keeps its two-chord bound. Reuse the last
    # knot for survivors and sum their discounts in original knot order.
    live = two/menu.b[idx] + 1.e-12 >= floor-tol
    knot, row = np.nonzero((delta[:2] > 0.) & live)
    discount = np.zeros(len(idx))
    if len(row):
        i = idx[row]
        high = K(menu.admission[i], menu.rho[i], strikes[knot+1],
                 q=q[i], theta=theta[knot+1])
        amount = delta[knot, row]*np.maximum((.75-.25*knot)*price[row]-high, 0.)
        discount = np.bincount(row, weights=amount, minlength=len(idx))
    value[idx] = np.where(live, single-(discount+delta[2]*gap), two)
    return value/menu.b + 1.e-12


def _empty(f, p, menu, beta, scalar, q):
    means, sds = menu.means, menu.sds
    if scalar:
        paid = menu.site_ids < len(f)
        means, sds = means.copy(), sds.copy()
        means[paid], sds[paid] = f[menu.site_ids[paid]], 0.
    logs = (log_E_area(means, sds) + log_K(q, menu.rho, 1.-beta, probability=menu.admission)
            - np.log(beta*menu.b))
    if scalar:
        # Positive-area paid sites on an empty optimal report have p <= c.
        # At a deterministic p>c a scalar repeat has zero information value.
        higher = paid & (menu.admission > 1.-beta)
        if higher.any():
            logs[higher] = (log_E_area(means[higher], sds[higher])
                            + log_K(-q[higher], menu.rho[higher], beta,
                                    probability=1.-menu.admission[higher])
                            - np.log(beta*menu.b[higher]))
    ties = np.zeros(len(q))
    finite = p[(p > 0.) & (p < 1.)]
    zero = np.isneginf(logs) & np.isfinite(q)
    if len(finite) and zero.any():
        best = ndtri(finite.max())
        r = menu.rho[zero]
        k = np.sqrt((1.-r)*(1.+r))
        gain = _ei(q[zero]-best*k, r)
        ties[zero] = np.divide(gain, k, out=np.full_like(k, np.inf), where=k > 0.)
    return np.exp(logs), logs, ties


def _leaders(rows, menu, scores, logs, ties, n_paid, top_k, *, empty=False):
    # Site IDs preserve generator order when a variance screen or a bound
    # has permuted the input. Ranks must agree across those separate batches.
    ranked = rows[np.lexsort((rows, menu.b[rows], menu.site_ids[rows],
                              -ties[rows], -logs[rows], -scores[rows]))]
    sites = menu.site_ids[ranked]
    opening = ranked[sites >= n_paid]
    _, first = np.unique(menu.site_ids[opening], return_index=True)
    winner = ranked[0]
    # Empty-front scores and margin EI are nonnegative. A zero leader
    # with no finite log price means every available comparison tied.
    if (empty and len(opening) and scores[winner] == 0. and
            logs[winner] == -np.inf and ties[winner] == 0.):
        winner = opening[0]
    return int(winner), opening[np.sort(first)[:top_k]]


def score_menu_with_pruning(f_norm, p, solution, menu, *, beta_risk=.25, top_k=3,
                            tol=1e-12, prune=True, scalar=False, gain=None, floor=-np.inf,
                            endpoints=None, q=None):
    """Rank all actions and retain top_k *distinct* opening sites for polish.

    Pruned scores remain NaN. A paid row competes with the overall leader,
    whereas an opening must also be excluded from the polish set. Batches
    may compute extra rows near the cutoff, never skip a competing row.
    """
    f, p = np.asarray(f_norm, float).reshape(-1, 2), np.asarray(p, float)
    ids = menu.site_ids
    n = len(ids)
    if not n:
        raise ValueError("a menu must contain at least one action")
    rows = np.arange(n)
    front = np.asarray(solution.indices, int)
    paid = ids < len(p)
    logs, ties = np.full(n, -np.inf), np.zeros(n)
    if q is None:
        q = ndtri(menu.admission)
    if not len(front):
        # Here the secant is exact. Preserve rare-event log and EI ties.
        scores, logs, ties = _empty(f, p, menu, beta_risk, scalar, q)
        upper = scores + 1.e-12
    elif scalar:
        scores = _scalar(_scalar_area(f, front, menu), paid, menu, beta_risk, logs)
        upper = scores + 1.e-12
    else:
        d = _deletion(p, solution, menu)
        front_theta = np.empty(len(front)+1)
        front_theta[0] = _THETA[0] if beta_risk == .25 else ndtri(1.-beta_risk)
        front_theta[1:] = ndtri(p[front])
        if prune:
            if endpoints is None:
                if floor > 0.:
                    # Later batches (in particular polish) need endpoint
                    # geometry only where the coarser bound can still win.
                    area = expected_area(menu.means, menu.sds) if gain is None else gain
                    coarse = (d-solution.lower + T(menu.admission, menu.rho, 1.-beta_risk, q=q)*area)
                    live = np.flatnonzero(coarse/menu.b + 1.e-12 >= floor-tol)
                    a0, a1 = area.copy(), area.copy()
                    if len(live):
                        subset = Menu(ids[live], menu.means[live], menu.sds[live],
                                      menu.admission[live], menu.rho[live], menu.b[live])
                        a0[live], a1[live] = insertion_endpoints(f, p, solution, subset, beta=beta_risk)
                    endpoints = a0, a1
                else:
                    endpoints = insertion_endpoints(f, p, solution, menu, beta=beta_risk)
            upper = envelope_upper(f, p, solution, menu, endpoints, beta=beta_risk, exact=True,
                                   floor=floor, q=q, tol=tol)
        scores = np.full(n, np.nan)
        pending = rows[np.argsort(-upper, kind="stable")] if prune else rows
        block = min(1024, max(1, 100000 // (1+len(front))**2))
        if prune and floor > 0.:
            # A later opening-only batch can use an already priced third
            # origin. Keep its leading row for a well-defined local result.
            pending = pending[:max(1, np.count_nonzero(upper >= floor-tol))]
        size = min(block, 64 if floor > 0. else 12) if prune else block
        while len(pending):
            batch = pending[:size]
            scores[batch] = _switch(f, p, solution, menu, batch, d, beta_risk, q, front_theta, logs)
            pending = pending[size:]
            if prune:
                size = min(block, 64, 2*size)
            if prune and len(pending):
                exact = rows[~np.isnan(scores)]
                best, origins = _leaders(exact, menu, scores, logs, ties, len(p), top_k)
                cutoff = scores[best]
                if top_k:
                    polish = scores[origins[-1]] if len(origins) == top_k else -np.inf
                    cutoff = np.where(paid[pending], cutoff, polish)
                pending = pending[upper[pending] >= cutoff - tol]
        if not prune:
            upper = scores + 1.e-12
    if len(front):
        tiny = np.isfinite(logs)
        scores[tiny] = np.exp(logs[tiny])
        np.log(scores, where=(scores > 0.) & ~tiny, out=logs)
    exact = rows[~np.isnan(scores)]
    best, origins = _leaders(exact, menu, scores, logs, ties, len(p), top_k, empty=not len(front))
    return MenuResult(best, origins, scores, logs, ties, upper, len(exact), n-len(exact))


def analytic_switch_score(f_norm, p, solution, site_id, mean, sd, admission, rho,
                          b=1, beta_risk=.25):
    """Signed switch gain per call for one experiment."""
    menu = Menu([site_id], [mean], [sd], [admission], [rho], [b])
    result = score_menu_with_pruning(f_norm, p, solution, menu, beta_risk=beta_risk)
    return float(result.scores[0])


def score_scalar_control(f_norm, p, solution, site_id, mean, sd, admission, rho,
                         b=1, beta_risk=.25):
    """Matched scalar exclusive/marginal-area and EHVI acquisition."""
    menu = Menu([site_id], [mean], [sd], [admission], [rho], [b])
    result = score_menu_with_pruning(f_norm, p, solution, menu, beta_risk=beta_risk, scalar=True)
    return float(result.scores[0])
