"""Pair-state bounds on reported utility and receding whole-block decisions."""
from dataclasses import dataclass

import numpy as np

from s_hetmoo_v3.fh_chv_kg import (
    _positive_part, bvnorm_cdf, compute_ehvi_2d, compute_exclusive_and_marginal_hv,
    compute_kg_exp, pareto_indices, realized_utility,
)


@dataclass
class Frontier:
    indices: np.ndarray
    eligible: np.ndarray
    lower: float
    upper: float
    empty_risk_cap: bool
    rounded: bool

    @property
    def no_eligible_in_box(self):
        return not len(self.eligible)


def _shortlist(f, p, beta, ids):
    x, y = f[ids].T
    ids = ids[np.lexsort((-p[ids], y, x))]
    # Exact ties share a cell. A dominated point can still join a better antichain.
    ids = ids[np.r_[True, np.any(np.diff(f[ids], axis=0) != 0, axis=1)]]
    if len(ids) > 48:
        utility = (p[ids] - (1-beta)) * (1-f[ids]).prod(axis=1) / beta
        # Cover the Pareto front including its extremes, preserve the safest
        # backups even under a risk cap, then fill gaps and high-value cells.
        front = pareto_indices(f[ids])
        if len(front) > 32:
            front = front[np.linspace(0, len(front)-1, 32).round().astype(int)]
        safest = np.lexsort((-utility, -p[ids]))[:8]
        crowding = np.zeros(len(ids))
        for z in f[ids].T:
            order = z.argsort(kind="stable")
            crowding[order[1:-1]] += (z[order[2:]]-z[order[:-2]]) / max(np.ptp(z), 1e-15)
        sparse = np.argsort(-crowding)[:8]
        priority = np.r_[front, safest, sparse, np.argsort(-utility)]
        ids = ids[sorted(list(dict.fromkeys(priority))[:48])]
    return ids


def _nondominated(cost, reward):
    order = np.lexsort((-reward, cost))
    values = reward[order]
    return order[values > np.maximum.accumulate(np.r_[-np.inf, values[:-1]])]


def _pair_dp(f, p, bad, beta, cap, upper):
    """Extend (i,j) by l, charging strip j on exit. Sentinel predecessor is -1."""
    x, y = f.T
    prev = np.append(y, 1.)[:, None]
    rate = p*(1-y) - (1-beta)/beta*(1-p)*(prev-y)
    rate[:-1] += (1-p - (0. if upper else bad)) * (1-prev[:-1])
    charges = np.zeros_like(p) if cap is None else (1-cap)-p
    resource = np.any(charges > 0)
    states = [[(-1, 0., 0., ())] for _ in p]
    best, path, rounded = -np.inf, (), False
    for j, labels in enumerate(states):
        parents, costs, vals, paths = zip(*labels)
        cost = np.asarray(costs) + charges[j]
        nxt = np.flatnonzero((x > x[j]) & (y < y[j]))
        widths = np.append(x[nxt], 1.) - x[j]
        value = np.asarray(vals)[:, None] + rate[list(parents), j, None]*widths
        value[cost > 1e-12, -1] = -np.inf
        choices = value.argmax(axis=0)
        a = choices[-1]
        if value[a, -1] > best:
            best, path = value[a, -1], paths[a]+(j,)
        for col, l in enumerate(nxt):
            if not resource:
                a = choices[col]
                states[l].append((j, 0., value[a, col], paths[a]+(j,)))
                continue
            # A positive prefix can recover credit later. Round only a crowded
            # pair state, upward for feasibility and downward for a relaxation.
            reward = value[:, col]
            keep = _nondominated(cost, reward)
            c = cost[keep]
            if len(keep) > 64:
                rounded = True
                step = max(-c[0]/63, c[-1]/64)
                c = (np.floor if upper else np.ceil)(c/step)*step
                take = _nondominated(c, reward[keep])
                keep, c = keep[take], c[take]
            states[l].extend((j, v, reward[h], paths[h]+(j,)) for v, h in zip(c, keep))
    return best, path, rounded


def select_two_cover_frontier(f_norm, pi, both_bad=None, beta_risk=.25, max_exp_cvr=None):
    """Report the maximizing lower path and optimal upper value on the shortlist.

    Pass a joint failure matrix or a callable evaluating it on shortlisted IDs.
    Without dependence information use the Fréchet upper bound on joint failure.
    """
    f, p = np.asarray(f_norm), np.asarray(pi, float)
    eligible = np.flatnonzero((p >= 1-beta_risk) & (f < 1).all(axis=1))
    if not len(eligible):
        return Frontier(eligible, eligible, 0., 0., False, False)
    cap = max_exp_cvr
    if cap is not None and p[eligible].max() < 1-cap-1e-12:
        return Frontier(eligible[:0], eligible, 0., 0., True, False)
    ids = _shortlist(f, p, beta_risk, eligible)
    f, p = f[ids], p[ids]
    if callable(both_bad):
        bad = both_bad(ids)
    elif both_bad is None:
        bad = np.minimum.outer(1-p, 1-p)
    else:
        bad = np.asarray(both_bad)[np.ix_(ids, ids)]
    lo, path, r1 = _pair_dp(f, p, bad, beta_risk, cap, False)
    hi, _, r2 = _pair_dp(f, p, bad, beta_risk, cap, True)
    return Frontier(ids[list(path)], eligible, float(lo), float(hi), False, r1 or r2)


def block_grid(H, horizon_mode="finite_horizon"):
    limit = int(min(1, H) if horizon_mode == "myopic" else H)
    return np.array(sorted({0, limit, *(1 << k for k in range(limit.bit_length()))}))


def resolution(V, J, grad, blocks):
    """(I+bVJ)^-1 V also works when a direction of V is known exactly."""
    vg = V @ grad[..., None]
    system = np.eye(V.shape[-1]) + np.asarray(blocks)[:, None, None] * (V @ J)[:, None]
    post = np.linalg.solve(system, vg[:, None])[..., 0]
    base = (grad*vg[..., 0]).sum(axis=1, keepdims=True)
    rem = (grad[:, None]*post).sum(axis=-1)
    return np.sqrt(np.clip(1-np.divide(rem, base, out=np.ones_like(rem), where=base > 0), 0, 1))


def _price(delta, p, beta, cap):
    if cap is None:
        return 0.
    ok = (delta > 0) & (p >= 1-beta)
    cost = 1-cap-p[ok]
    debt = cost > 0
    ratios = delta[ok][debt]*(p[ok][debt]-(1-beta))/(beta*cost[debt])
    order = np.argsort(-ratios)
    over = np.flatnonzero(np.cumsum(cost[debt][order]) > -cost[~debt].sum())
    return float(ratios[order[over[0]]]) if len(over) else 0.


def option_value(area, q, rho, beta=.25, price=0., cap=.01):
    """M_b with A=area/beta+price and A*(1-t)=area+price*cap."""
    if price:
        scale = area + price*cap
        return compute_kg_exp(scale, q, rho, scale/(area/beta + price))
    return compute_kg_exp(area, q, rho, beta)


def _areas(data, front, blocks, positions=None):
    f, v, noise = data[:3]
    sd = v[:, None] / np.sqrt(np.maximum(v[:, None] + noise[:, None]/blocks[:, None], 1e-300))
    area = compute_ehvi_2d(f[:, 0, None], sd[..., 0], f[:, 1, None], sd[..., 1], front)
    if positions is not None:
        # Removing self uncovers exactly one rectangle. Integrate that rectangle
        # separately so all sites can share the same vectorized EHVI calculation.
        i = np.flatnonzero(positions >= 0)
        j = positions[i]
        right = np.append(front[:, 0], 1.)[j+1]
        top = np.append(1., front[:, 1])[j]
        gaps = np.broadcast_to((np.column_stack((right, top)) - f[i])[:, None], sd[i].shape)
        area[i] += (_positive_part(gaps, sd[i]) - _positive_part(np.zeros_like(gaps), sd[i])).prod(axis=-1)
    return area


def _block_values(data, area, b, beta, price=0., cap=.01):
    """Resolve and value each observation law before mixing its option value."""
    def value(q, V, J, grad):
        return option_value(area, q[:, None], resolution(V, J, grad, b), beta, price, cap)

    w = data[-1][:, None]
    if not w.any():
        return value(*data[6:10])
    if np.all(w == 1):
        return value(*data[11:15])
    return (1-w)*value(*data[6:10]) + w*value(*data[11:15])


def opening_scores(openings, front, H, beta_risk=.25, horizon_mode="finite_horizon"):
    b = block_grid(H, horizon_mode)[-1:]
    return _block_values(openings, _areas(openings, front, b), b, beta_risk)[:, 0]


def knapsack(curves, blocks, H):
    """Exact at-most-h values. Row i covers [:i] forward and [i:] backward."""
    fwd, bwd = np.zeros((2, len(curves)+1, H+1))
    for table, rows in ((fwd, curves), (bwd[::-1], curves[::-1])):
        for prev, now, row in zip(table, table[1:], rows):
            now[:] = prev
            for b, v in zip(blocks[1:], row[1:]):
                np.maximum(now[b:], prev[:-b]+v, out=now[b:])
    return fwd, bwd


@dataclass
class Plan:
    kind: str
    index: int
    block: int
    value: float
    price: float = 0.
    opportunity_cost: float = 0.


def block_decision(K, E, blocks, H):
    fwd, bwd = knapsack(K, blocks, H)
    value = fwd[-1, H]
    cost = value - fwd[-1, H-blocks[1:]]
    if len(E):
        net = E[:, 1:] - cost
        i, t = np.unravel_index(net.argmax(), net.shape)
        if net[i, t] > 0:
            return Plan("open", int(i), int(blocks[t+1]), float(net[i, t]),
                        opportunity_cost=float(cost[t]))
    if value <= 0:
        return Plan("random", -1, 1, 0.)
    loss = value - (fwd[:-1] + bwd[1:, ::-1]).max(axis=1)
    # With redundant optima the earliest prefix reaching F contains a contributor.
    i = loss.argmax() if loss.max() > 0 else np.argmax(fwd[1:, H] == value)
    totals = [v + (fwd[i, :-b] + bwd[i+1, :-b][::-1]).max()
              for b, v in zip(blocks[1:], K[i, 1:])]
    t = np.argmax(totals)
    return Plan("replicate", int(i), int(blocks[1+t]), float(value),
                opportunity_cost=float(cost[t]))


def whole_block_plan(H, existing, openings, admitted, beta_risk=.25, max_exp_cvr=None,
                     horizon_mode="finite_horizon", allow_replication=True, force_rep=False):
    """Use (f,v,noise,pi,q), two (p,q,V,J,grad) channels, and alternative weight."""
    if horizon_mode == "myopic":
        H = 1
    blocks = block_grid(H, horizon_mode)
    b = blocks[1:]
    f, _, _, p = existing[:4]
    admitted = np.asarray(admitted, int)
    front = f[admitted]
    delta, _ = compute_exclusive_and_marginal_hv(f, admitted)
    price = _price(delta, p, beta_risk, max_exp_cvr)
    cap = max_exp_cvr or 0.
    K = E = np.empty((0, len(blocks)))
    if allow_replication and (horizon_mode != "fixed_stage" or force_rep):
        pos = np.full(len(p), -1)
        pos[admitted] = np.arange(len(admitted))
        current = np.maximum(delta*(p-(1-beta_risk))/beta_risk - price*(1-cap-p), 0.)
        # Perfect resolution bounds the best gain attainable over the grid.
        ceiling = (_areas(existing, front, b[-1:], pos)[:, 0] + price*cap)*p - current
        ids = np.argsort(-ceiling)[:24]
        data = tuple(a[ids] for a in existing)
        area = _areas(data, front, b, pos[ids])
        M = _block_values(data, area, b, beta_risk, price, cap)
        K = np.column_stack((np.zeros(len(ids)), M-current[ids, None]))
    if not force_rep and openings is not None:
        area = _areas(openings, front, b)
        M = _block_values(openings, area, b, beta_risk, price, cap)
        E = np.column_stack((np.zeros(len(M)), M))
    plan = block_decision(K, E, blocks, H)
    if plan.kind == "replicate":
        plan.index = int(ids[plan.index])
    elif force_rep:
        plan = Plan("replicate", int(p.argmax()), 1, 0.)
    plan.price = price
    return plan
