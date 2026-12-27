"""Physical two-cover terminal decision and frozen one-probe integer portfolios."""
from dataclasses import dataclass

import numpy as np
from scipy.special import erfcx, log_ndtr, ndtr, ndtri

from s_hetmoo_v3.fh_chv_kg import (
    bvnorm_cdf, compute_exclusive_and_marginal_hv, pareto_indices, realized_utility,
)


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


def block_grid(H, alloc_mode="recourse"):
    limit = {"recourse": 8, "commit": 8, "fixed_stage": 1}[alloc_mode]
    return np.arange(min(H, limit)+1)


def resolution(V_upd, J, d, v_perp, b):
    """Projected correlation, one row per site and one column per duration.

    Factor J=L L' and diagonalize L' V L once per site. Summing the positive
    reduction terms avoids cancellation as information vanishes, and accepts
    singular V and J without regularizing known directions into noisy ones.
    """
    V, J = np.asarray(V_upd), np.asarray(J)
    b = np.atleast_1d(b)
    vd = (V @ np.asarray(d)[..., None])[..., 0]
    base = (d*vd).sum(axis=-1) + np.asarray(v_perp)
    info, axes = np.linalg.eigh(J)
    L = axes * np.sqrt(np.maximum(info, 0.))[..., None, :]
    L_T = L.swapaxes(-1, -2)
    strength, R = np.linalg.eigh(L_T @ V @ L)
    w = ((R.swapaxes(-1, -2) @ (L_T @ vd[..., None]))[..., 0])**2
    factors = b[:, None] / (1 + b[:, None] * np.maximum(strength, 0.)[..., None, :])
    reduction = (w[..., None, :] * factors).sum(axis=-1)
    ratio = np.divide(reduction, base[..., None], out=np.zeros_like(reduction),
                      where=base[..., None] > 0.)
    return np.sqrt(np.clip(ratio, 0., 1.))




_LOG_SQRT_2PI = .5*np.log(2*np.pi)
_LAG, _LW = np.polynomial.laguerre.laggauss(24)
_GL, _GW = np.polynomial.legendre.leggauss(32)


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


def _rare_option_log(t, r, threshold, beta):
    """Positive tail integral with distance measured from the admission edge.

    With the favorable innovation entering as +rho*Z the edge is Z=-t.
    Set Z=-t+u/(-t), absorbing exp(-u) into the Laguerre weights.
    """
    s = -t[:, None]
    width = r[:, None]/(s*np.sqrt(1-r[:, None]**2))
    u = _LAG
    a = ndtri(threshold)[:, None]
    d = width*u
    positive = ndtr(a+d)-threshold[:, None]
    # Local normal-density integral for near-zero increments.
    small = d < 1e-4
    if small.any():
        x = np.broadcast_to(a, d.shape)[small]
        y = d[small]
        positive[small] = np.exp(-.5*x*x-_LOG_SQRT_2PI)*y*(
            1.-x*y/2+(x*x-1)*y*y/6-x*(x*x-3)*y**3/24)
    integral = (np.exp(-.5*(u/s)**2)*positive) @ _LW
    # At nearly complete resolution, the transition can be narrower
    # than the Laguerre mesh. Integrate up to a+d=9, then use the
    # saturated normal probability and its analytic Gaussian tail.
    steep = width[:, 0] > .3
    if steep.any():
        A, W, S = a[steep], width[steep], s[steep]
        C = threshold[steep, None]
        edge = (9.-A)/W
        u = .5*edge*(_GL+1.)
        panel = .5*edge[:, 0]*((np.exp(-u-.5*(u/S)**2)*(ndtr(A+W*u)-C)) @ _GW)
        tail = (1.-C)*np.sqrt(np.pi/2)*S*np.exp(-edge-.5*(edge/S)**2)
        integral[steep] = panel+(tail*erfcx((S+edge/S)/np.sqrt(2)))[:, 0]
    return -.5*t*t-_LOG_SQRT_2PI-np.log(-t)+np.log(integral/beta)


def _option_log(q, rho, beta, reverse=False):
    """Reverse the admission event to price only the revocation option."""
    q, r, rev = np.broadcast_arrays(q, rho, reverse)
    c = np.where(rev, beta, 1.-beta)
    q = np.where(rev, -q, q)
    with np.errstate(divide="ignore"):
        ans = np.log(np.maximum(ndtr(q)-c, 0.)/beta, out=np.empty_like(q, float))
        full = r == 1.
        ans[full] = log_ndtr(q[full])+np.log((1.-c[full])/beta)
        mid = (r > 0.) & (r < 1.) & np.isfinite(q)
        t = np.divide(q-np.sqrt(1-r*r)*ndtri(c), r, out=np.zeros_like(ans), where=mid)
        rare = mid & (t < -4.)
        if rare.any():
            ans[rare] = _rare_option_log(t[rare], r[rare], c[rare], beta)
        reg = mid & ~rare
        if reg.any():
            z, m, s = t[reg], q[reg], r[reg]
            gain = bvnorm_cdf(z, m, s)-c[reg]*ndtr(z)
            ans[reg] = np.log(np.maximum(0., gain)/beta)
    return ans


def log_option_value(q, rho, beta=.25):
    return _option_log(q, rho, beta)


def option_value(area, q, rho, beta=.25):
    return np.asarray(area)*np.exp(log_option_value(q, rho, beta))


def _rho(data, blocks):
    V, J, d, v_perp, cut = data[5:]
    if cut.shape[1]:
        return cut[:, blocks-1]
    return resolution(V, J, d, v_perp, blocks)


def _sd(v, noise, blocks):
    return v[:, None] / np.sqrt(np.maximum(v[:, None]+noise[:, None]/blocks[:, None], 1e-300))


def _strip_positive(gaps, sigma):
    # Physical strips, including zero residual variance on the realized probe.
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
    chunk = max(32, 16384 // (sd.shape[1]*len(right)))
    for start in range(0, len(f), chunk):
        s = slice(start, start+chunk)
        widths = _strip_positive(right-f[s, None, 0, None], sd[s, :, 0, None])
        widths[:, :, 1:] -= widths[:, :, :-1]
        np.maximum(widths, 0., out=widths)
        heights = _strip_positive(top-f[s, None, 1, None], sd[s, :, 1, None])
        area[s] = np.einsum("ijk,ijk->ij", widths, heights)
    if positions is not None:
        # The only area uncovered by removing self is its exclusive rectangle.
        i = np.flatnonzero(positions >= 0)
        j = positions[i]
        gaps = (np.column_stack((right[j+1], top[j]))-f[i])[:, None]
        area[i] += (_positive_part(gaps, sd[i])-sd[i]/np.sqrt(2*np.pi)).prod(axis=-1)
    return area


def _areas(data, front, blocks, positions=None):
    f, v, noise = data[:3]
    sd = _sd(v, noise, blocks)
    return _area(f, sd, front, positions), sd


def _cut_direct(data, option):
    # Column 8 holds the direct common-outcome one-draw factor when the
    # diagnostic moment fails. Longer Cut durations use its KL projection.
    if data[-1].shape[1] == 9:
        direct = data[-1][:, 8]
        use = np.isfinite(direct)
        option[use, 0] = direct[use]


def _entry(data, blocks, beta, scale):
    f, v, noise, pi, q = data[:5]
    sd = _sd(v, noise, blocks)
    rho = _rho(data, blocks)
    log_unit = log_option_value(q[:, None], rho, beta)
    if data[-1].shape[1] == 9:
        direct = data[-1][:, 8]
        use = np.isfinite(direct)
        with np.errstate(divide="ignore"):
            log_unit[use, 0] = np.log(direct[use])
    gains = _log_positive_part(1.-f[:, None], sd).sum(-1)+log_unit
    c = 1.-beta
    violation = _positive_part(f-1., sd[:, 0]) / (1. if scale is None else scale)
    tie = violation.sum(1)+np.maximum(c-pi+beta*np.exp(log_unit[:, 0]), 0.)/c
    return gains, tie, rho, sd


def entry_scores(existing, H, beta=.25, scale=None):
    """Physical log gains and simultaneous log-entry probabilities for search."""
    gains, tie, rho, sd = _entry(existing, block_grid(H)[1:], beta, scale)
    f, q = existing[0], existing[4]
    gap = 1.-f[:, None]
    t = np.divide(gap, sd, out=np.broadcast_to(np.where(gap > 0., np.inf, -np.inf),
                                              sd.shape).copy(), where=sd > 0.)
    margin = q[:, None]-np.sqrt(1.-rho*rho)*ndtri(1.-beta)
    tg = np.divide(margin, rho, out=np.where(margin >= 0., np.inf, -np.inf), where=rho > 0.)
    return gains.max(1), (log_ndtr(t).sum(-1)+log_ndtr(tg)).max(1), tie


def opening_curves(openings, front, H, beta_risk=.25, alloc_mode="recourse",
                   allow_replication=True, scale=None, *, log_empty=False):
    blocks = block_grid(H if allow_replication else 1, alloc_mode)[1:]
    if not len(front):
        logs, tie, _, _ = _entry(openings, blocks, beta_risk, scale)
        return (logs if log_empty else np.exp(logs)), tie
    area, _ = _areas(openings, front, blocks)
    unit = option_value(1., openings[4][:, None], _rho(openings, blocks), beta_risk)
    _cut_direct(openings, unit)
    return area*unit, np.zeros(len(area))


def repeat_curves(existing, admitted, H, beta_risk=.25, alloc_mode="recourse"):
    f, v, _, pi, q = existing[:5]
    admitted = np.asarray(admitted, int)
    blocks = block_grid(H, alloc_mode)[1:]
    delta, _ = compute_exclusive_and_marginal_hv(f, admitted)
    positions = np.full(len(pi), -1)
    positions[admitted] = np.arange(len(admitted))
    area, _ = _areas(existing, f[admitted], blocks, positions)
    rho = _rho(existing, blocks)
    c = 1.-beta_risk
    rate = np.maximum(pi-c, 0.)/beta_risk
    current = delta*rate
    increment = np.maximum(area - delta[:, None], 0.)
    known = (v == 0.).all(axis=1)
    increment[known] = 0.
    option = np.exp(_option_log(q[:, None], rho, beta_risk, pi[:, None] >= c))
    gain = area*option+increment*rate[:, None]
    gain[known[:, None] & (rho == 0.)] = 0.
    if existing[-1].shape[1] == 9:
        direct = existing[-1][:, 8]
        use = np.isfinite(direct)
        gain[use, 0] = area[use, 0]*direct[use]-current[use]
    return gain, area, rho, current



def _dual(curves, h):
    """Fractionally fill positive segments of the upper concave envelopes."""
    segments = []
    value = 0.
    for row in np.asarray(curves).tolist():
        value += row[0]
        hull = [(0, row[0])]
        for b, y in enumerate(row[1:], 1):
            if y <= hull[-1][1]:
                continue
            while len(hull) > 1:
                i, u = hull[-2]
                j, v = hull[-1]
                if (v-u)*(b-j) > (y-v)*(j-i):
                    break
                hull.pop()
            hull.append((b, y))
        for (i, u), (j, v) in zip(hull, hull[1:]):
            segments.append(((v-u)/(j-i), j-i))
    for price, width in sorted(segments, reverse=True):
        value += price*min(h, width)
        h -= width
        if h <= 0:
            return price, value
    return 0., value


def lp_dual_bound(curves, h):
    return _dual(curves, h)[1]


def portfolio(curves, h):
    """Integer optimum, blocks, full single-deletion tables, LP price and gap."""
    G = np.asarray(curves, float)
    n = len(G)
    cap = np.arange(h+1)
    rem = cap[:, None]-cap
    rem[rem < 0] = -1
    table = np.zeros((2, n+1, h+2))
    table[:, :, -1] = -np.inf
    back = np.empty((n, h+1), int)
    rows = np.stack((G, G[::-1]), axis=1)
    for j, row in enumerate(rows):
        choices = table[:, j, rem] + row[:, None]
        table[:, j+1, :-1] = choices.max(axis=-1)
        back[j] = choices[0].argmax(axis=-1)
    value = table[0, -1, h]
    prefix = table[0, :-1, :-1]
    suffix = table[1, -2::-1]
    minus = (prefix[:, None]+suffix[:, rem]).max(axis=-1)
    blocks = np.zeros(n, int)
    c = h
    for j in range(n-1, -1, -1):
        blocks[j] = back[j, c]
        c -= blocks[j]
    price, upper = _dual(G, h)
    return float(value), blocks, minus, price, max(0., float(upper-value))


@dataclass
class JobState:
    f: np.ndarray
    v: np.ndarray
    noise: np.ndarray
    q: float
    rho: np.ndarray
    L0: float
    front_minus_j: np.ndarray
    beta: float = .25
    incumbent: bool = True


@dataclass
class RecoursePlan:
    kind: str
    index: int
    reserved_h: int
    static_block: int
    Q_value: float
    F_static: float
    omission_bound: float
    F_minus_j: np.ndarray
    j_state: JobState
    rivals_G: np.ndarray
    value: float
    dual_price: float
    lp_dual_gap: float
    opportunity_cost: float
    nonmonotone_rho_count: int
    funded_jobs: list
    log_shift: float = 0.
    residual_logs: tuple | None = None

    @property
    def block(self):
        return self.static_block

    @property
    def funded_count(self):
        return len(self.funded_jobs)


@dataclass
class Continuation:
    block: int
    released: int
    branch_lp_gap: float
    upper: float
    value: float
    gains: np.ndarray
    log_shift: float
    log_value: float
    log_upper: float


_NODES = np.sqrt(3.)*np.array([-1., 0., 1.])
_WEIGHTS = np.array([1., 4., 1.])/6.
_OBJECTIVE = np.column_stack((np.repeat(_NODES, 3), np.tile(_NODES, 3)))
_MASS = np.kron(np.kron(_WEIGHTS, _WEIGHTS), _WEIGHTS)


def _conditional_terms(job, objective, margin):
    """Objective locations, remaining spread and conditional admission option."""
    h = len(job.rho)
    r = job.rho**2
    sd = job.v / np.sqrt(np.maximum(job.v+job.noise/np.arange(1,h+1)[:,None], 1e-300))
    loc = job.f + sd[0]*objective
    rest = np.sqrt(np.maximum(sd**2-sd[0]**2, 0.))
    if r[0] >= 1.-1e-14:
        log_factor = np.where((job.q+margin[:, None]) >= 0., 0., -np.inf)
    else:
        q1 = (job.q+job.rho[0]*margin)/np.sqrt(1.-r[0])
        rho = np.sqrt(np.clip((r-r[0])/(1.-r[0]), 0., 1.))
        log_factor = log_option_value(q1[:, None], rho, job.beta)
    return loc, rest, log_factor


def _conditional_log(job, objective, margin):
    """Log gains on an empty physical front with zero baseline utility."""
    h = len(job.rho)
    if job.incumbent and not job.v.any() and not job.rho.any():
        return np.full((len(objective)*len(margin), h), -np.inf)
    loc, rest, log_factor = _conditional_terms(job, objective, margin)
    log_area = _log_positive_part(1.-loc[:, None], rest).sum(-1)
    return (log_area[:, None]+log_factor[None]).reshape(-1, h)


def _conditional(job, objective, margin):
    """Cartesian product of objective and favorable margin innovations."""
    h = len(job.rho)
    if job.incumbent and not job.v.any() and not job.rho.any():
        return np.zeros((len(objective)*len(margin), h))
    loc, rest, log_factor = _conditional_terms(job, objective, margin)
    area = _area(loc, np.broadcast_to(rest, (len(loc), h, 2)), job.front_minus_j)
    gain = area[:, None]*np.exp(log_factor)[None]-job.L0
    return gain.reshape(-1, h)


def conditional_gains(state, z_obs):
    z = np.asarray(z_obs)
    return _conditional(state, z[None, :2], z[2:])[0]


def _log_unscale(values, shift):
    return np.log(values, out=np.full_like(values, -np.inf, dtype=float), where=values>0.) + shift


def _branch_scale(log_gains, log_outside):
    shift = np.maximum(log_gains.max(axis=-1), log_outside.max())
    return np.where(np.isfinite(shift), shift, 0.)


def probe_value(state, G_j, F_minus_j, shift=0.):
    outside = F_minus_j[-2::-1]
    static = G_j[1:]+outside
    b0 = static.argmax()
    if not len(state.front_minus_j) and state.L0 == 0.:
        log_gains = _conditional_log(state, _OBJECTIVE, _NODES)
        log_outside = _log_unscale(outside, shift)
        local = _branch_scale(log_gains, log_outside)
        W = np.exp(log_gains-local[:, None])+np.exp(log_outside-local[:, None])
        # Convert only the nonnegative flexibility increment back to DP units.
        increment = np.exp(_log_unscale(W.max(axis=1)-W[:, b0], local-shift))
    else:
        W = _conditional(state, _OBJECTIVE, _NODES)+outside
        increment = W.max(axis=1)-W[:, b0]
    return float(static[b0]+_MASS @ increment)


def resolve_probe_continuation(plan, z_obs):
    """One observed branch, with its own residual-capacity LP certificate."""
    z = np.asarray(z_obs)
    h = plan.reserved_h
    outside, rivals = plan.F_minus_j[h-1::-1], plan.rivals_G[:, :h]
    shift = 0.
    if not len(plan.j_state.front_minus_j) and plan.j_state.L0 == 0.:
        log_gains = _conditional_log(plan.j_state, z[None, :2], z[2:])[0]
        if plan.residual_logs is None:
            log_outside = _log_unscale(outside, plan.log_shift)
            log_rivals = _log_unscale(rivals, plan.log_shift)
        else:
            log_outside, log_rivals = plan.residual_logs
        shift = float(_branch_scale(log_gains, log_outside))
        gains = np.exp(log_gains-shift)
        outside = np.exp(log_outside-shift)
        rivals = np.exp(log_rivals-shift)
    else:
        gains = conditional_gains(plan.j_state, z)
    W = gains+outside
    b = int(W.argmax())+1
    tab = np.vstack((gains-gains[0], rivals))
    upper = gains[0]+lp_dual_bound(tab, h-1)
    scale = np.exp(shift) if shift >= -700. else 0.
    log_value, log_upper = _log_unscale(np.array([W[b-1], upper]), shift)
    return Continuation(b, h-b, float(max(0., upper-W[b-1])*scale),
                        float(upper*scale), float(W[b-1]*scale), gains*scale, shift,
                        float(log_value), float(log_upper))



def _select(G, h, ids, n_open, make_state=None, site_keys=None, shift=0., log_curves=None):
    """Price funded probes independently of job class, on one shared scale."""
    value, blocks, minus, price, gap = portfolio(G, h)
    chosen = np.flatnonzero(blocks)
    loss = np.maximum(value-minus[:, h], 0.)
    omitted = blocks == 0
    bound = max(0., (minus[omitted, h-1]+G[omitted, h]).max(initial=0.)-value)
    funded = []
    nonmonotone = 0
    rank = None
    for j in chosen:
        i = int(ids[j])
        fresh = i < n_open
        kind, index = ("open", i) if fresh else ("replicate", i-n_open)
        funded.append([kind, index, int(blocks[j])])
        state = make_state(fresh, index) if make_state else None
        Q = value
        if state is not None:
            nonmonotone += int(np.count_nonzero(np.diff(state.rho**2) < -1e-10))
            if h > 1:
                Q = max(value, probe_value(state, G[j], minus[j], shift))
        key = tuple(site_keys[int(fresh)][index]) if site_keys is not None else (i,)
        score = (-Q, -loss[j], key)
        if rank is None or score < rank:
            rank = score
            winner = j, kind, index, state, Q
    j, kind, index, state, Q = winner
    b = int(blocks[j])
    scale = float(np.exp(shift))
    residual_logs = None
    if log_curves is not None and make_state and h > 1:
        logs = log_curves[ids, :h-1]
        logs[j] = -np.inf
        log_outside = None
        if minus[j, h-1] < np.finfo(float).tiny:
            # Reprice the deletion table at the best remaining rival's scale.
            best = logs.max()
            if np.isfinite(best):
                residual = np.column_stack((np.zeros(len(ids)), np.exp(logs-best)))
                outside = portfolio(residual, h-1)[2][j, ::-1]
                log_outside = _log_unscale(outside, best)
        elif np.any((G[:, 1:h] == 0.) & np.isfinite(logs)):
            # A representable outside option can mask a smaller positive rival.
            log_outside = _log_unscale(minus[j, h-1::-1], shift)
        if log_outside is not None:
            rivals = np.column_stack((np.full(len(ids), -np.inf), logs))
            residual_logs = log_outside, np.delete(rivals, j, axis=0)
    return RecoursePlan(kind, index, h if make_state else b, b, Q*scale, value*scale,
                        float(bound*scale), minus[j], state, np.delete(G, j, axis=0),
                        float(G[j, b]*scale), price*scale, gap*scale,
                        float(max(0., G[j, b]-loss[j])*scale), nonmonotone, funded, shift,
                        residual_logs)


def block_decision(K, E):
    """Static symmetric commitment from dense gains including the zero option."""
    G = np.vstack((E, K))
    return _select(G, G.shape[1]-1, np.arange(len(G)), len(E))


def whole_block_plan(H, existing, openings, admitted, beta_risk=.25, alloc_mode="recourse",
                     allow_replication=True, force_rep=False, scale=None, reserves=(),
                     opening_data=None, site_keys=None):
    """Use cached opening curves with log_empty=True for lossless screening.

    On an empty front the static DP and each observed branch use separate
    common scales. Reported utilities, prices and certificates
    are in original physical units.
    """
    admitted = np.asarray(admitted, int)
    front = existing[0][admitted]
    blocks = block_grid(H if allow_replication else 1, alloc_mode)[1:]
    h = len(blocks)
    E = K = np.empty((0, h))
    if openings is not None and not force_rep:
        if opening_data is None:
            opening_data = opening_curves(openings, front, H, beta_risk, alloc_mode,
                                          allow_replication, scale, log_empty=True)
        E, tie = opening_data
    if allow_replication and (alloc_mode != "fixed_stage" or force_rep):
        if len(front):
            K, _, rho, current = repeat_curves(existing, admitted, h, beta_risk, alloc_mode)
        else:
            K, ktie, rho, _ = _entry(existing, blocks, beta_risk, scale)
            current = np.zeros(len(K))
    if not len(E) and not len(K):
        raise ValueError("No fresh lattice sites remain and repeats are disabled")
    G = np.vstack((E, K))
    shift = 0.
    log_curves = None
    if not len(front):
        maximum = G.max()
        if np.isfinite(maximum) and maximum < np.log(1e-12):
            shift = float(maximum)
        log_curves = G
        G = np.exp(G-shift)
    if G.max() <= 0.:
        if len(E):
            kind, i = "open", int(tie.argmin())
        else:
            kind = "replicate"
            i = int(ktie.argmin() if not len(front) else existing[3].argmax())
        return RecoursePlan(kind, i, 1, 1, 0., 0., 0., np.zeros(2), None,
                            np.empty((0, 2)), 0., 0., 0., 0., 0, [])

    # For every deletion, at most h-1 other jobs are in a feasible plan
    # containing an omitted job. A top h+1 substitute therefore exists.
    order = np.argsort(-(G if log_curves is None else log_curves), axis=0, kind="stable")
    ids = np.unique(np.append(order[:h+1], np.asarray(reserves, int)))
    curves = np.column_stack((np.zeros(len(ids)), G[ids]))

    def freeze(fresh, i):
        data = openings if fresh else existing
        if fresh:
            r = _rho(tuple(a[i:i+1] for a in data), blocks)[0]
            outside = front
        else:
            r = rho[i]
            outside = front[admitted != i]
        return JobState(*(a[i].copy() for a in data[:3]), float(data[4][i]), r.copy(),
                        0. if fresh else float(current[i]), outside, beta_risk, not fresh)

    return _select(curves, h, ids, len(E), freeze if alloc_mode == "recourse" else None,
                   site_keys, shift, log_curves)

