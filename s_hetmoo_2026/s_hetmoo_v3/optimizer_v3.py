"""Finite-horizon allocation on an integer lattice using only simulation draws."""

from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.fft import idct
from scipy.special import ndtr, ndtri
from scipy.stats.qmc import Sobol
from threadpoolctl import threadpool_limits

from .fh_chv_kg import (
    compute_certification_demand, compute_ehvi_2d, compute_exclusive_and_marginal_hv,
    compute_kg_exp, compute_kg_rep, expected_feasibility_improvement, pareto_indices, projected_rho,
    select_bayes_optimal_frontier,
)
from .joint_hetgp import JointHetGP, recondition, transform_basis
from .tail_gp import TailGP, fit_tail_gp


@dataclass(frozen=True)
class FHHetKGConfig:
    total_budget: int = 500
    beta_risk: float = 0.25
    horizon_mode: str = "finite_horizon"
    use_heteroscedastic: bool = True
    use_tail_gp: bool = True
    allow_replication: bool = True
    allow_spectral_basis: bool = True
    tail_mode: str = "pure_binomial"
    n_candidates: int = 1000
    record_trace: bool = False
    trace_checkpoints: tuple[int, ...] | None = None

    def __post_init__(self):
        if self.horizon_mode not in ("finite_horizon", "myopic", "fixed_stage"):
            raise ValueError(f"Unknown horizon mode {self.horizon_mode!r}")
        if self.tail_mode not in ("pure_binomial", "residual_score"):
            raise ValueError(f"Unknown tail mode {self.tail_mode!r}")
        if self.total_budget < 2:
            raise ValueError("Universal kriging requires at least two designs.")


@dataclass
class FHHetKGResult:
    total_evals: int
    wall_time_sec: float
    avg_decision_ms: float
    recommended_x: np.ndarray
    n_admitted: int
    recommended_p_feas: np.ndarray
    n_unique_designs: int
    n_init_evals: int
    n_seq_explore: int
    n_seq_replicate: int
    selected_basis: str
    basis_delta_ev: float
    basis_rate: float
    models: list[JointHetGP]
    tail_model: TailGP | None
    trace: list[dict]


def _initial(problem, cfg, rng):
    B, d = cfg.total_budget, problem.dim
    fixed = cfg.horizon_mode == "fixed_stage"
    first = round(.17 * B) if fixed else int(.14 * B)
    m = max(2, first // 3 if fixed else min(max(24, d+6), first))
    u = Sobol(d, scramble=True, seed=rng).random_base2((m-1).bit_length())
    X = problem.denormalize_to_int(u)
    X = X[np.sort(np.unique(X, axis=0, return_index=True)[1])][:m]
    if not cfg.allow_replication:
        return X
    if fixed:
        return X[np.arange(max(m, first)) % len(X)]
    u = problem.normalize(X)
    dist = np.sum((u - u.mean(0))**2, axis=1)
    anchors = []
    for j in range(min(6, len(X), B-len(X))):
        i = np.argmax(dist)
        anchors.append(i)
        gap = np.sum((u - u[i])**2, axis=1)
        dist = gap if j == 0 else np.minimum(dist, gap)
    return np.vstack((X, X[anchors]))


def _candidates(problem, models, U, parents, observed, size, rng):
    d = problem.dim
    g = size // 5
    local = size - 2*g
    z = transform_basis(U[parents], models[0].basis)
    a = z[rng.integers(len(z), size=local+g)]
    b = z[rng.integers(len(z), size=g)]
    a[local:] = np.where(rng.random((g, d)) < .5, a[local:], b)
    # ARD controls mutation probabilities. Draw the radius between one
    # lattice interval and the domain width on a logarithmic scale.
    rel = np.sqrt(np.mean([model.phi**2 for model in models], axis=0))
    prob = rel / np.linalg.norm(rel)
    change = rng.random((local, d)) < prob
    change[np.arange(local), rng.choice(d, local, p=rel/rel.sum())] = True
    width = (problem.x_upper - problem.x_lower).max()
    radius = width ** (-rng.random((local, 1)))
    a[:local] += change * radius * rng.normal(size=(local, d))
    if models[0].basis == "spectral":
        a = idct(a, type=2, norm="ortho") + .5
    global_x = rng.integers(problem.x_lower, problem.x_upper + 1, size=(g, d))
    pool = np.vstack((global_x, problem.denormalize_to_int(a)))
    # Recombination can reproduce parents, particularly on a singleton front.
    seen = set(observed)
    keep = []
    for x in pool:
        key = x.tobytes()
        if key not in seen:
            keep.append(x)
            seen.add(key)
    if len(keep) < size:
        extra = rng.integers(problem.x_lower, problem.x_upper+1, size=(size-len(keep), d))
        keep.extend(x for x in extra if x.tobytes() not in seen)
    return np.asarray(keep)


def _objectives(problem, models, U=None):
    if U is None:
        return np.column_stack([m.train_posteriors_and_lodo()[0] for m in models[:2]]) / problem.hv_ref
    means, scales = [], []
    for m in models[:2]:
        mu, v = m.predict_mean(U)
        eta, _ = m.predict_log_var(U, uncertainty=False)
        means.append(mu)
        scales.append(v / np.sqrt(v + np.exp(eta)))
    return np.column_stack(means) / problem.hv_ref, np.column_stack(scales) / problem.hv_ref


def _feasibility(problem, model, tail, U=None):
    """Probit chance margin with mean, log-variance and discrepancy uncertainty."""
    if U is None:
        mu, s2, noise = model.train_posteriors_and_lodo()
        v_eta = model.train_log_variance_uncertainty()
        delta, v_delta = tail.train_predict() if tail else (0., 0.)
    else:
        mu, s2 = model.predict_mean(U)
        eta, v_eta = model.predict_log_var(U)
        noise = np.exp(eta)
        delta, v_delta = tail.predict(U) if tail else (0., 0.)
    base = (mu - problem.tau_e) / np.sqrt(noise)
    zeta = base + delta
    v = s2/noise + 0.25*base**2*v_eta + v_delta
    q = (ndtri(problem.alpha) - zeta) / np.sqrt(np.maximum(v, np.finfo(float).tiny))
    channels = (v, s2, noise, np.broadcast_to(v_eta, v.shape), base,
                np.broadcast_to(v_delta, v.shape), zeta)
    return q, channels


def _best_exploration(p, models, tail, U, front, remaining_horizon: int, beta, best_rep,
                      horizon_mode="finite_horizon", max_b: int = 8):
    """Exact maximization using KG_exp <= EHVI at every horizon."""
    b = 1 if horizon_mode == "myopic" else remaining_horizon
    mu, sig = _objectives(p, models, U)
    area = compute_ehvi_2d(mu[:, 0], sig[:, 0], mu[:, 1], sig[:, 1], front)
    order = np.argsort(-area)
    best, score = order[0], 0.
    block = int(np.ceil(np.sqrt(len(order))))
    while len(order) and area[order[0]] > 0 and area[order[0]] >= max(best_rep, score):
        idx = order[:block]
        q, ch = _feasibility(p, models[2], tail, U[idx])
        rho = projected_rho(*ch, b=b, observed=False) if b <= max_b else None
        values = compute_kg_exp(area[idx], q, rho, beta)
        j = values.argmax()
        if values[j] > score:
            best, score = idx[j], values[j]
        order = order[block:]
        block *= 2
    if score <= 0 and best_rep <= 0:
        # Zero-area candidates may never have reached the branch-and-bound loop.
        q, ch = _feasibility(p, models[2], tail, U)
        rho = projected_rho(*ch, observed=False)
        efi = expected_feasibility_improvement(q, ch[0], rho)
        # If EFI vanishes, rank by q. Lexicographic minimization respects
        # objective dominance on ties. Keep the returned score in KG units.
        best = np.lexsort((mu[:, 1], mu[:, 0], -q, -efi))[0]
    return best, score


def _allocation(cfg, remaining, f, q, channels, admitted):
    """Return parent pool, one-step replication scores and whether certification binds."""
    delta, hv_adm = compute_exclusive_and_marginal_hv(f, admitted)
    hv_scale = max(float(hv_adm), float(np.max(delta)) if len(delta) else 0.0, 1e-6)
    eps_cert = 1e-3 * hv_scale
    plausible = ndtr(q) >= .15
    near = np.flatnonzero(plausible & (delta > eps_cert))
    if not len(admitted) and not len(near):
        near = np.flatnonzero(plausible)
    active = np.union1d(admitted, near[pareto_indices(f[near])])
    parents = active if len(active) else np.array([q.argmax()])
    rep = np.zeros(len(q))
    if not cfg.allow_replication:
        return parents, rep, False
    if cfg.horizon_mode == "fixed_stage" and remaining > round(.10 * cfg.total_budget):
        return parents, rep, False
    if cfg.horizon_mode == "finite_horizon":
        demand = compute_certification_demand(
            delta[active], q[active], *(c[active] for c in channels),
            cfg.beta_risk, eps_cert=eps_cert, budget=cfg.total_budget)
        binding = remaining <= demand
    else:
        binding = cfg.horizon_mode == "fixed_stage"
    idx = active if binding else np.flatnonzero(delta > 0)
    rho = projected_rho(*(c[idx] for c in channels))
    rep[idx] = compute_kg_rep(delta[idx], q[idx], rho, cfg.beta_risk)
    return parents, rep, binding


class FHHetKGOptimizer:
    def __init__(self, problem, config=None):
        self.problem = problem
        self.cfg = config or FHHetKGConfig()

    def _refit(self, U, n, mean, sse, warm):
        bases = ("box", "spectral") if self.cfg.allow_spectral_basis and U.shape[1] >= 8 else ("box",)
        for basis in bases:
            old = warm.get(basis, [None]*3)
            warm[basis] = [
                JointHetGP.fit(U, n, mean[:, k], sse[:, k], basis,
                               self.cfg.use_heteroscedastic, old[k]) for k in range(3)]
        delta = sum(s.joint_evidence - b.joint_evidence for s, b in
                    zip(warm.get("spectral", []), warm["box"]))
        return warm["spectral" if delta > 2.0 else "box"], delta

    @threadpool_limits.wrap(limits=1, user_api="blas")
    def run(self, seed):
        start = perf_counter()
        p, cfg = self.problem, self.cfg
        B = cfg.total_budget
        rng = np.random.default_rng(seed)
        initial = _initial(p, cfg, rng)
        X = np.empty((B, p.dim), dtype=int)
        n = np.zeros(B)
        mean, sse = np.zeros((2, B, 3))
        draws, index = [], {}
        trace, warm = [], {}
        checkpoints = cfg.trace_checkpoints or tuple(round(B*i/4) for i in (1, 2, 3))
        spectral = refits = 0
        last_fit = None
        tail = None
        simulation_time = 0.
        for t in range(B):
            x = initial[t] if t < len(initial) else choice
            i = index.setdefault(x.tobytes(), len(index))
            if not n[i]:
                X[i] = x
                draws.append([])
            t0 = perf_counter()
            y = p.simulate(x, rng)
            simulation_time += perf_counter() - t0
            n[i] += 1
            diff = y - mean[i]
            mean[i] += diff / n[i]
            sse[i] += diff * (y - mean[i])
            draws[i].append(y[2])
            spent = t + 1
            if spent < len(initial):
                continue
            m = len(index)
            if spent == len(initial):
                len_init = m
            U = p.normalize(X[:m])
            counts = n[:m].copy()
            if last_fit is None or spent - last_fit >= (20 if m < 250 else 35):
                models, delta = self._refit(U, counts, mean[:m].copy(), sse[:m], warm)
                last_fit = spent
                spectral += models[0].basis == "spectral"
                refits += 1
                tail = None
            else:
                models = [recondition(model, U, counts, mean[:m, k].copy(), sse[:m, k])
                          for k, model in enumerate(models)]
            if cfg.use_tail_gp:
                tail = fit_tail_gp(models[2], draws, p.tau_e, p.alpha, cfg.tail_mode, tail)
            f = _objectives(p, models)
            q, channels = _feasibility(p, models[2], tail)
            admitted, _ = select_bayes_optimal_frontier(f, ndtr(q), cfg.beta_risk)
            if spent == B or (cfg.record_trace and spent in checkpoints):
                # Keep a best-effort recommendation distinct from certification.
                idx = admitted if len(admitted) else [q.argmax()]
                recommended = X[idx]
                if spent == B:
                    break
                trace.append(dict(evals=spent, n_unique=m, n_seq_rep=spent-len(initial)-m+len_init,
                                  n_admitted=len(admitted), recommended_x=recommended))
            remaining = B - spent
            parents, rep, binding = _allocation(cfg, remaining, f, q, channels, admitted)
            best = rep.argmax()
            if binding and rep[best] > 0:
                choice = X[best]
                continue
            if binding and cfg.horizon_mode == "fixed_stage":
                choice = X[q.argmax()]
                continue
            pool = _candidates(p, models, U, parents, index, cfg.n_candidates, rng)
            j, value = _best_exploration(p, models, tail, p.normalize(pool), f[admitted],
                                         remaining, cfg.beta_risk, rep[best], cfg.horizon_mode)
            choice = X[best] if rep[best] > value else pool[j]

        elapsed = perf_counter() - start
        n_explore = m - len_init if B > len(initial) else 0
        return FHHetKGResult(
            spent, elapsed, 1000*(elapsed-simulation_time)/max(1, B-len(initial)),
            recommended, len(admitted), ndtr(q[idx]), m, len(initial), n_explore, B-len(initial)-n_explore,
            models[0].basis, delta, spectral/refits, models, tail, trace)
