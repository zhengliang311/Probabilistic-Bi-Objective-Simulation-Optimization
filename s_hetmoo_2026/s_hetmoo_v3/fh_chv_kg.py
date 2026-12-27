"""Finite-horizon knowledge gradients in normalized, two-objective HV units."""

import numpy as np
from scipy.special import log_ndtr, ndtr, ndtri


_X, _W = np.polynomial.legendre.leggauss(16)
_X, _W = (_X + 1) / 2, _W / (4 * np.pi)


def bvnorm_cdf(a, b, rho):
    """Drezner–Wesolowsky quadrature, including both singular correlations."""
    a, b, r = np.broadcast_arrays(a, b, rho)
    shape = a.shape
    a, b, r = a.ravel(), b.ravel(), r.ravel()
    pa, pb = ndtr(a), ndtr(b)
    lo, hi = np.maximum(pa + pb - 1, 0), np.minimum(pa, pb)
    out = np.where(r == 1, hi, np.where(r == -1, lo, pa * pb))

    # Reflect negative correlations. In u = pi/2 - theta the integration
    # panels halve towards zero to resolve the narrow peak as |rho| -> 1.
    end = np.arccos(np.abs(r))
    sign = np.sign(r)
    i = np.flatnonzero((end > 0) & (r != 0) & np.isfinite(a) & np.isfinite(b))
    upper = np.pi / 2
    while i.size:
        width = upper - np.maximum(end[i], upper / 2)
        u = upper - width[:, None] * _X
        z = ((b[i] * sign[i])[:, None] - a[i, None] * np.cos(u)) / np.sin(u)
        density = np.exp(-0.5 * (a[i, None] ** 2 + z ** 2))
        out[i] += sign[i] * width * (density @ _W)
        upper /= 2
        i = i[end[i] < upper]
    return np.clip(out, lo, hi).reshape(shape)


def pareto_indices(f):
    """Unique minimization frontier, ordered by increasing first objective."""
    x, y = np.asarray(f).T
    order = np.lexsort((y, x))
    best = np.minimum.accumulate(y[order])
    return order[np.diff(best, prepend=np.inf) < 0]


def _front(f, ref):
    f = np.asarray(f).reshape(-1, 2)
    valid = f[np.all(f < ref, axis=1)]
    return valid[pareto_indices(valid)]


def _hv(front, ref):
    return np.diff(front[:, 0], append=ref[0]) @ (ref[1] - front[:, 1])


def _positive_part(d, sigma):
    """Expectation of a positive Gaussian part, including point masses."""
    z = np.divide(d, sigma, out=np.zeros_like(d, dtype=float), where=sigma > 0)
    value = d * ndtr(z) + sigma * np.exp(-0.5 * z ** 2) / np.sqrt(2 * np.pi)
    return np.where(sigma > 0, value, np.maximum(d, 0))


def expected_feasibility_improvement(q, v_zeta, rho):
    """Expected positive posterior margin after one observation at a new site."""
    # The current mean margin is q * sd. Its posterior mean moves with sd * rho.
    sd = np.sqrt(v_zeta)
    return _positive_part(q * sd, rho * sd)


def compute_ehvi_2d(mu1, sig1, mu2, sig2, pareto_f, ref_pt=(1., 1.)):
    """Expected area added by independent normal objectives, via vertical strips."""
    pf = _front(pareto_f, ref_pt)
    x, sx, y, sy = np.broadcast_arrays(mu1, sig1, mu2, sig2)
    right = np.append(pf[:, 0], ref_pt[0])
    ceiling = np.append(ref_pt[1], pf[:, 1])
    widths = np.diff(_positive_part(right - x[..., None], sx[..., None]),
                     axis=-1, prepend=0.)
    heights = _positive_part(ceiling - y[..., None], sy[..., None])
    return np.sum(np.maximum(widths, 0) * np.maximum(heights, 0), axis=-1)


def select_bayes_optimal_frontier(f_norm, p_feas, beta_risk=0.25, ref_pt=(1., 1.)):
    """Return certified Pareto indices and their HV. Certify before sorting."""
    f = np.asarray(f_norm)
    ok = np.flatnonzero((np.asarray(p_feas) >= 1 - beta_risk) & np.all(f < ref_pt, axis=1))
    idx = ok[pareto_indices(f[ok])]
    return idx, _hv(f[idx], ref_pt)


def compute_exclusive_and_marginal_hv(f_all, admitted_idx, ref_pt=(1., 1.)):
    """Exclusive areas on the admitted frontier and addition gains off it."""
    f = np.asarray(f_all)
    idx = np.asarray(admitted_idx, dtype=int)
    idx = idx[np.argsort(f[idx, 0])]
    pf = f[idx]
    right = np.append(pf[:, 0], ref_pt[0])
    ceiling = np.append(ref_pt[1], pf[:, 1])
    widths = np.diff(np.maximum(right - f[:, :1], 0), axis=1, prepend=0.)
    gains = np.sum(widths * np.maximum(ceiling - f[:, 1:], 0), axis=1)
    gains[idx] = -np.diff(right) * np.diff(ceiling)
    return gains, _hv(pf, ref_pt)


def realized_utility(f, feasible, beta_risk=0.25, ref_pt=(1., 1.)):
    """Realized U_beta. True objectives can reorder the recommended designs."""
    f = np.asarray(f).reshape(-1, 2)
    ok = np.asarray(feasible, dtype=bool)
    hv = _hv(_front(f, ref_pt), ref_pt)
    loss = sum(hv - _hv(_front(np.delete(f, i, axis=0), ref_pt), ref_pt)
               for i in np.flatnonzero(~ok))
    return _hv(_front(f[ok], ref_pt), ref_pt) - (1 - beta_risk) / beta_risk * loss


def _kg(area, q, rho, beta, replicate):
    area, q, r = np.broadcast_arrays(area, q, rho)
    threshold = ndtri(1 - beta)
    z = np.divide(q - np.sqrt(1 - r ** 2) * threshold, r,
                  out=np.zeros_like(q, dtype=float), where=r > 0)
    # For an admitted point, integrate the value of revoking admission in
    # the opposite tail. This avoids subtracting two almost equal utilities.
    reverse = replicate & (q >= threshold)
    z = np.where(reverse, -z, z)
    value = bvnorm_cdf(z, np.where(reverse, -q, q), r)
    value -= np.where(reverse, beta, 1 - beta) * ndtr(z)
    current = 0. if replicate else np.maximum(ndtr(q) - (1 - beta), 0)
    return area * np.where(r > 0, np.maximum(value, 0), current) / beta


def compute_kg_rep(delta_hv, q_feas, rho, beta_risk=0.25):
    """One-step option value above the current optimal admission decision."""
    return _kg(delta_hv, q_feas, rho, beta_risk, True)


def compute_kg_exp(ehvi, q_feas, rho=None, beta_risk=0.25):
    """Value of a new design at finite resolution or in the full-information limit."""
    if rho is None:
        return np.asarray(ehvi) * ndtr(q_feas)
    return _kg(ehvi, q_feas, rho, beta_risk, False)


def projected_rho(v_zeta, s2_3, sig2_3, s2_eta3, z_base, s2_delta, m_zeta,
                  b=1, *, observed=True):
    """Rank-b correlation under fixed local Gaussian and probit Fisher information."""
    m = np.asarray(m_zeta)
    info = np.exp(-m ** 2 - np.log(2 * np.pi) - log_ndtr(m) - log_ndtr(-m))
    mean_var = np.asarray(s2_3) / sig2_3
    # At a new site the first b observations supply b-1 pure-error contrasts
    # and one attenuated sample mean. Replicates supply b new contrasts.
    b = np.asarray(b)
    df = b if observed else b - 1 + (1 + b * mean_var) ** -2.
    a, c, d = b * mean_var, 0.5 * df * s2_eta3, b * info * s2_delta
    reduction = (mean_var * a / (1 + a)
                 + 0.25 * np.square(z_base) * s2_eta3 * c / (1 + c)
                 + s2_delta * d / (1 + d))
    fraction = np.divide(reduction, v_zeta, out=np.zeros_like(reduction),
                         where=np.asarray(v_zeta) > 0)
    return np.sqrt(np.clip(fraction, 0, 1))


def compute_certification_demand(delta_obs, q_feas, v_zeta, s2_3, sig2_3, s2_eta3,
                                 z_base, s2_delta, m_zeta, beta_risk=0.25,
                                 max_b=8, eps_cert=None, *, budget=None):
    """Expected certification demand for the supplied active frontier pool.

    By iterated expectations the expected next KG after b observations is
    the difference between the cumulative option values at b+1 and b.
    The allocator supplies the full frontier threshold. For standalone calls
    only the largest supplied contribution is available as a scale.
    """
    if eps_cert is None:
        eps_cert = 1e-3 * max(float(np.max(delta_obs, initial=0.)), 1e-6)
    b = np.arange(1, max_b + 1)[:, None]
    rho = projected_rho(v_zeta, s2_3, sig2_3, s2_eta3, z_base, s2_delta, m_zeta, b)
    cumulative = compute_kg_rep(delta_obs, q_feas, rho, beta_risk)
    marginal = np.diff(cumulative, axis=0, prepend=0.)
    demand = int(np.logical_and.accumulate(marginal >= eps_cert, axis=0).sum())
    return demand if budget is None else min(demand, budget // 4)
