"""Physical two-cover utility, committed portfolios and local stopping indices.

Objective coordinates, their variances and noise are in units of the frozen
physical reference. A search-parent reference never enters these functions.
"""
from dataclasses import dataclass

import numpy as np
from scipy.special import ndtr

from s_hetmoo_v3.fh_chv_kg import (
    _positive_part, bvnorm_cdf, compute_exclusive_and_marginal_hv,
    compute_kg_exp, compute_kg_rep, pareto_indices, realized_utility,
)


@dataclass
class Frontier:
    indices: np.ndarray
    eligible: np.ndarray
    lower: float
    upper: float
    lower_frechet: float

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
        return Frontier(eligible, eligible, 0., 0., 0.)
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
    return Frontier(ids[path[::-1]], eligible, float(lo), float(hi), float(robust))


def block_grid(H, alloc_mode="portfolio"):
    limit = {"portfolio": 8, "stopping": 3, "myopic": 1, "fixed_stage": 1}[alloc_mode]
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


def option_value(area, q, rho, beta=.25):
    """Isolated-cell expected positive utility under a single projected law."""
    return compute_kg_exp(area, q, rho, beta)


def _rho(data, blocks):
    V, J, d, v_perp, cut = data[5:]
    if cut.shape[1]:
        # Common-outcome matching already includes magnitude/sign dependence.
        return cut[:, blocks-1]
    return resolution(V, J, d, v_perp, blocks)


def _strip_positive(gaps, sigma):
    """E[(gap + sigma Z)_+] over a block of strips, including point masses."""
    z = gaps / np.maximum(sigma, 1e-100)
    value = gaps * ndtr(z)
    z *= -.5*z
    np.exp(z, out=z)
    value += (sigma / np.sqrt(2*np.pi))*z
    return value


def _areas(data, front, blocks, positions=None):
    f, v, noise = data[:3]
    sd = v[:, None] / np.sqrt(np.maximum(v[:, None] + noise[:, None]/blocks[:, None], 1e-300))
    right = np.append(front[:, 0], 1.)
    top = np.append(1., front[:, 1])
    area = np.empty(sd.shape[:2])
    # Integrate all durations together, streaming the physical vertical strips
    # in site chunks so that no pool-by-duration-by-front tensor persists.
    chunk = max(32, 16384 // (len(blocks)*len(right)))
    for start in range(0, len(f), chunk):
        s = slice(start, start+chunk)
        widths = _strip_positive(right-f[s, None, 0, None], sd[s, :, 0, None])
        widths[:, :, 1:] -= widths[:, :, :-1]
        np.maximum(widths, 0., out=widths)
        heights = _strip_positive(top-f[s, None, 1, None], sd[s, :, 1, None])
        np.maximum(heights, 0., out=heights)
        area[s] = np.einsum("ijk,ijk->ij", widths, heights)
    if positions is not None:
        # Removing self uncovers precisely the exclusive rectangle. Integrate
        # its intersection with the new random rectangle separately.
        i = np.flatnonzero(positions >= 0)
        j = positions[i]
        gaps = np.broadcast_to((np.column_stack((right[j+1], top[j])) - f[i])[:, None], sd[i].shape)
        area[i] += (_positive_part(gaps, sd[i]) -
                    _positive_part(np.zeros_like(gaps), sd[i])).prod(axis=-1)
    return area, sd


def opening_curves(openings, front, H, beta_risk=.25, alloc_mode="portfolio",
                   allow_replication=True, scale=None):
    """Evaluate a proposal chunk. Return G[:,1:h+1] and a smaller-is-better tie key."""
    empty = not len(front)
    h = 1 if not allow_replication or (empty and alloc_mode != "stopping") else H
    blocks = block_grid(h, alloc_mode)[1:]
    f, _, _, pi, q = openings[:5]
    area, sd = _areas(openings, front, blocks)
    rho = _rho(openings, blocks)
    if not empty:
        return option_value(area, q[:, None], rho, beta_risk), np.zeros(len(q))
    unit = option_value(1., q[:, None], rho, beta_risk)
    # Compare the physical objective and chance factors on their log scale.
    with np.errstate(divide="ignore"):
        gains = np.exp(np.log(area) + np.log(unit))
    # E[(c-pi^+)_+] = c-pi + E[(pi^+-c)_+], for the same scalar experiment.
    c = 1-beta_risk
    violation = _positive_part(f-1., sd[:, 0]) / (1. if scale is None else scale)
    tie = violation.sum(axis=1) + np.maximum(c-pi + beta_risk*unit[:, 0], 0.)/c
    return gains, tie


def repeat_curves(existing, admitted, H, beta_risk=.25, alloc_mode="portfolio"):
    """Observed-site local gains with the current single-law payoff removed."""
    f, v, _, pi, q = existing[:5]
    admitted = np.asarray(admitted, int)
    blocks = block_grid(H, alloc_mode)[1:]
    delta, _ = compute_exclusive_and_marginal_hv(f, admitted)
    positions = np.full(len(pi), -1)
    positions[admitted] = np.arange(len(admitted))
    area, _ = _areas(existing, f[admitted], blocks, positions)
    rho = _rho(existing, blocks)
    rate = np.maximum(pi-(1-beta_risk), 0.)/beta_risk
    # M(area)-v(delta) = [M(area)-v(area)] + v(area-delta).
    # The first difference is integrated directly in the reverse tail. For
    # known objectives force the second difference to its exact value zero.
    increment = np.maximum(area - delta[:, None], 0.)
    increment[(v == 0.).all(axis=1)] = 0.
    gain = compute_kg_rep(area, q[:, None], rho, beta_risk) + increment*rate[:, None]
    return gain, area, rho, delta*rate


@dataclass
class Plan:
    kind: str
    index: int
    block: int
    value: float
    dual_price: float = 0.
    lp_dual_gap: float = 0.
    opportunity_cost: float = 0.
    portfolio_value: float = 0.


def _dual(curves, h):
    b = np.arange(h+1)
    i, j = np.triu_indices(h+1, k=1)
    slopes = (curves[:, j]-curves[:, i])/(j-i)
    prices = np.unique(np.append(slopes[slopes >= 0.], 0.))
    bound = prices*h
    for row in curves:
        bound += (row-prices[:, None]*b).max(axis=1)
    # Prefer the largest minimizing breakpoint on a flat interval.
    i = len(prices)-1-bound[::-1].argmin()
    return float(prices[i]), float(bound[i])


def portfolio(curves, h):
    """Integer optimum, durations, deletion losses, dual price and LP gap.

    Curves include their free zero option. Forward and reverse recurrences
    give every single-job deletion optimum from one capacity convolution.
    """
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
    loss = value - (table[0, :-1, :-1] + table[1, -2::-1, h::-1]).max(axis=1)
    blocks = np.zeros(n, int)
    c = h
    for j in range(n-1, -1, -1):
        blocks[j] = back[j, c]
        c -= blocks[j]
    price, upper = _dual(G, h)
    return float(value), blocks, np.maximum(loss, 0.), price, max(0., float(upper-value))


def block_decision(K, E, deletion_floor=0.):
    """Solve a dense table of incumbents K and openings E, including b=0."""
    curves = np.vstack((E, K))
    value, blocks, losses, price, gap = portfolio(curves, curves.shape[1]-1)
    if value <= 0.:
        return Plan("random", -1, 1, 0.)
    losses = np.minimum(losses, np.maximum(value-deletion_floor, 0.))
    chosen = np.flatnonzero(blocks)
    opening = chosen[0] < len(E)
    if opening:
        chosen = chosen[chosen < len(E)]
    j = chosen[losses[chosen].argmax()]
    gain = float(curves[j, blocks[j]])
    return Plan("open" if opening else "replicate", int(j if opening else j-len(E)),
                int(blocks[j]), gain, price, gap, max(0., float(gain-losses[j])), value)


def stopping_index(payoffs, weights):
    """Forced-first break-even rate on a batched, fixed-branching tree.

    Level t has shape (jobs, branching**t), children contiguous per parent.
    """
    weights = np.asarray(weights)
    # Subtract L(s0) before any weighted sums, so unchanged states stay at
    # exactly zero even if the floating-point quadrature masses sum to 1-ulp.
    payoffs = [a-payoffs[0] for a in payoffs]
    if len(payoffs) == 2:
        return payoffs[1] @ weights
    low = np.minimum.reduce([a.min(axis=1, keepdims=True) for a in payoffs])
    high = np.maximum.reduce([a.max(axis=1, keepdims=True) for a in payoffs])
    for _ in range(42):
        price = .5*(low+high)
        W = payoffs[-1]
        for stop in payoffs[-2:0:-1]:
            continuation = W.reshape(*stop.shape, len(weights)) @ weights - price
            W = np.maximum(stop, continuation)
        positive = (W @ weights)[:, None] > price
        low = np.where(positive, price, low)
        high = np.where(positive, high, price)
    return (.5*(low+high))[:, 0]


def _tree_rates(q, rho, area, current, beta):
    # The projected unstandardized margin acquires independent innovations
    # with variances rho_t^2-rho_{t-1}^2. Only this margin drives stopping.
    nodes = np.sqrt(3.)*np.array([-1., 0., 1.])
    mass = np.array([1., 4., 1.])/6.
    payoffs = [current[:, None]]
    margin = q[:, None]
    resolved = 0.
    for b, r in enumerate(rho.T):
        next_resolved = np.maximum(r*r, resolved)
        step = np.sqrt(next_resolved-resolved)
        margin = (margin[:, :, None]+step[:, None, None]*nodes).reshape(len(q), -1)
        remaining = np.sqrt(np.maximum(1-next_resolved, 1e-300))
        pi = ndtr(margin/remaining[:, None])
        payoffs.append(area[:, b, None]*np.maximum(pi-(1-beta), 0.)/beta)
        resolved = next_resolved
    return stopping_index(payoffs, mass)


def stopping_decision(existing_rates, opening_rates, in_box=None):
    """Ties favor a fresh site. Its best competitor sets the outside price."""
    K, E = np.asarray(existing_rates), np.asarray(opening_rates)
    if in_box is not None:
        K = np.where(in_box, K, -np.inf)
    rates = np.concatenate((E, K))
    j = rates.argmax()
    rival = np.partition(rates, -2)[-2] if len(rates) > 1 else 0.
    return Plan("open" if j < len(E) else "replicate", int(j if j < len(E) else j-len(E)),
                1, float(rates[j]), opportunity_cost=float(max(rival, 0.)))


def _stopping_plan(existing, openings, front, E, tie, K, area, rho, current, beta, reserves):
    h = E.shape[1]
    b = np.arange(1, h+1)
    rate = (E/b).max(axis=1)
    candidates = np.lexsort((tie, -rate))[:48]
    ids = np.array(list(dict.fromkeys([*candidates, *reserves])), int)
    fresh = tuple(a[ids] for a in openings)
    fresh_area, _ = _areas(fresh, front, b)
    opening_rates = _tree_rates(fresh[4], _rho(fresh, b), fresh_area, np.zeros(len(ids)), beta)
    allowed = np.arange(len(K))
    if not len(front):
        allowed = allowed[(existing[0][allowed] < 1.).all(axis=1)]
    order = np.argsort(-(K[allowed]/b).max(axis=1), kind="stable")[:24]
    obs = allowed[order]
    repeat_rates = np.empty(0)
    if len(obs):
        repeat_rates = _tree_rates(existing[4][obs], rho[obs], area[obs], current[obs], beta)
        unchanged = (rho[obs] == 0.).all(1) & (existing[1][obs] == 0.).all(1)
        repeat_rates[unchanged] = 0.
    plan = stopping_decision(repeat_rates, opening_rates)
    if plan.value <= 0.:
        if len(front):
            return Plan("random", -1, 1, 0.)
        return Plan("open", int(np.lexsort((tie, -E[:, 0]))[0]), 1, 0.)
    plan.index = int((ids if plan.kind == "open" else obs)[plan.index])
    return plan


def whole_block_plan(H, existing, openings, admitted, beta_risk=.25, alloc_mode="portfolio",
                     allow_replication=True, force_rep=False, scale=None, reserves=(),
                     opening_data=None):
    """H has already been truncated at the next interruption by the scheduler."""
    front = existing[0][np.asarray(admitted, int)]
    if not allow_replication:
        H = 1
    h = block_grid(H, alloc_mode)[-1]
    E = np.empty((0, h))
    if openings is not None and not force_rep:
        if opening_data is None:
            opening_data = opening_curves(openings, front, H, beta_risk, alloc_mode,
                                          allow_replication, scale)
        E, tie = opening_data
        if not len(front) and alloc_mode != "stopping":
            j = np.lexsort((tie, -E[:, 0]))[0]
            return Plan("open", int(j), 1, float(E[j, 0]))
    K = np.empty((0, h))
    area = rho = current = None
    if allow_replication and (alloc_mode != "fixed_stage" or force_rep):
        K, area, rho, current = repeat_curves(existing, admitted, H, beta_risk, alloc_mode)
    if alloc_mode == "stopping":
        return _stopping_plan(existing, openings, front, E, tie, K, area, rho, current,
                              beta_risk, reserves)

    # Every funded portfolio has at most h jobs. At each duration an omitted
    # job can be exchanged for an unused no-worse member of its top h.
    G = np.vstack((E, K))
    order = np.argsort(-G, axis=0, kind="stable")
    ids = np.unique(np.append(order[:h], np.asarray(reserves, int)))
    n = np.count_nonzero(ids < len(E))
    curves = np.column_stack((np.zeros(len(ids)), G[ids]))
    # After deleting one retained job, an omitted job can be indispensable
    # only in a plan of h one-call jobs. Replace a deleted top-h one-call
    # job with rank h+1 to compute each such plan's value exactly.
    spare = G[order[h, 0], 0] if len(G) > h else 0.
    floor = G[order[:h, 0], 0].sum() - np.maximum(G[ids, 0]-spare, 0.)
    plan = block_decision(curves[n:], curves[:n], floor)
    if len(G) > h:
        # Extend the price certificate to *all* jobs. Below this rate at
        # least h retained jobs want a positive duration, so the restricted
        # dual is nonincreasing up to it. Above it all omitted surpluses vanish.
        b = np.arange(1, h+1)
        outside = np.max(G[order[h], b-1]/b)
        plan.dual_price = max(plan.dual_price, float(outside))
    if plan.kind == "open":
        plan.index = int(ids[plan.index])
    elif plan.kind == "replicate":
        plan.index = int(ids[n+plan.index]-len(E))
    elif force_rep:
        plan = Plan("replicate", int(existing[3].argmax()), 1, 0.)
    return plan
