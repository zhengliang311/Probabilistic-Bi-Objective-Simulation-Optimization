"""FH-HetKG lattice proposals, committed execution and physical reporting."""

from collections import Counter
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.fft import dct, idct
from scipy.spatial.distance import cdist
from scipy.special import ndtri
from scipy.stats.qmc import Sobol
from threadpoolctl import threadpool_limits

from .allocation_v5 import (bvnorm_cdf, opening_curves, select_two_cover_frontier,
                            whole_block_plan)
from .surrogate_v5 import ConstraintModel, ResponseGP


FH_HETKG_V5_VARIANTS = {
    "FH-HetKG": {},
    "FH-HetKG-Stop": {"alloc_mode": "stopping"},
    "FH-HetKG-Cut": {"tail_mode": "cut_tilt"},
    "FH-HetKG-Hom": {"use_heteroscedastic": False},
    "FH-HetKG-Gauss": {"use_tail_gp": False},
    "FH-HetKG-Unrep": {"allow_replication": False},
    "FH-HetKG-Myopic": {"alloc_mode": "myopic"},
    "FH-HetKG-FixedStage": {"alloc_mode": "fixed_stage"},
    "FH-HetKG-NoBasis": {"allow_spectral_basis": False},
}


@dataclass(frozen=True)
class FHHetKGConfig:
    total_budget: int = 500
    beta_risk: float = .25
    alloc_mode: str = "portfolio"
    use_heteroscedastic: bool = True
    use_tail_gp: bool = True
    allow_replication: bool = True
    allow_spectral_basis: bool = True
    tail_mode: str = "joint_tilt"
    n_candidates: int = 640
    record_trace: bool = False
    trace_checkpoints: tuple[int, ...] | None = None

    def __post_init__(self):
        if self.alloc_mode not in ("portfolio", "stopping", "myopic", "fixed_stage"):
            raise ValueError(self.alloc_mode)
        if self.tail_mode not in ("joint_tilt", "cut_tilt"):
            raise ValueError(self.tail_mode)
        if self.total_budget < 2 or self.n_candidates < 1 or not 0 < self.beta_risk < 1:
            raise ValueError("Expected at least two calls, positive pool size and 0 < beta < 1")


@dataclass
class FHHetKGResult:
    total_evals: int
    wall_time_sec: float
    avg_decision_ms: float
    recommended_x: np.ndarray
    recommended_p_feas: np.ndarray
    n_unique_designs: int
    n_init_evals: int
    n_seq_explore: int
    n_seq_replicate: int
    n_admitted: int
    selected_basis: str
    basis_delta_pred: float
    models: list
    tail_model: ConstraintModel
    trace: list
    extra: dict

    @property
    def basis_locked(self):
        return self.selected_basis


def empirical_safeguard(f, pi, means, n, violations, scale, alpha):
    """Project reported means and feasibility onto shrinking empirical bands.

    Both objective arrays and the frozen prefix scales use the same units.
    Violations are counts of responses strictly above the threshold.
    """
    f, pi = np.array(f, float), np.array(pi, float)
    n = np.asarray(n)
    i = np.flatnonzero(n >= 5)
    radius = 3. * np.sqrt(np.log1p(n[i]) / n[i])
    half_width = radius[:, None] * scale
    center = np.asarray(means)[i]
    f[i] = np.clip(f[i], center - half_width, center + half_width)
    rates = np.asarray(violations)[i] / n[i]
    low = np.where(rates + radius < alpha, 1. - radius, 0.)
    high = np.where(rates - radius > alpha, radius, 1.)
    pi[i] = np.clip(pi[i], low, high)
    return f, np.clip(pi, 0., 1.)


def _initial(p, cfg, rng):
    """Use the paired Sobol prefix and farthest-point replication anchors."""
    B, d = cfg.total_budget, p.dim
    fixed = cfg.alloc_mode == "fixed_stage"
    first = round(.17 * B) if fixed else int(.14 * B)
    m = max(2, first // 3 if fixed else min(max(24, d + 6), first))
    u = Sobol(d, seed=rng).random_base2(m.bit_length() + 1)
    if d >= 12 and cfg.allow_spectral_basis:
        v = Sobol(d + 1, seed=rng).random_base2((m - 1).bit_length())[:m // 4]
        s = idct((v[:, :-1] - .5) / np.sqrt(1 + np.arange(d)**2), norm="ortho")
        smooth = np.clip(.5 + .5*v[:, -1:]*s/np.max(abs(s), axis=1, keepdims=True), 0, 1)
        u = np.insert(u, 3*np.arange(1, len(v) + 1), smooth, axis=0)
    X = p.denormalize_to_int(u)
    X = X[np.sort(np.unique(X, axis=0, return_index=True)[1])[:m]]
    if not cfg.allow_replication:
        return X
    m = len(X)
    if fixed:
        return X[np.arange(max(first, m)) % m]
    u = p.normalize(X)
    dist = ((u - u.mean(0))**2).sum(1)
    anchors = []
    for j in range(min(6, m, B - m)):
        anchors.append(dist.argmax())
        gap = ((u - u[anchors[-1]])**2).sum(1)
        dist = np.minimum(gap, dist) if j else gap
    return np.vstack((X, X[anchors]))


def projected_lines(X, directions, lower, upper, scale=1.):
    """Round beyond the first movable integer breakpoint on each signed ray."""
    raw = directions * (np.asarray(upper) - lower)
    blocked = ((raw > 0) & (X == upper)) | ((raw < 0) & (X == lower))
    w = np.where(blocked, 0., raw)
    w = np.where(np.any(w, axis=-1, keepdims=True), w, -raw)
    a = (.5 + 1e-9) * np.asarray(scale).reshape(-1, 1) / np.max(abs(w), axis=-1, keepdims=True)
    return np.clip(X + np.rint(w*a).astype(int), lower, upper)


def _unique(X, seen, limit):
    keep = []
    for x in X:
        key = x.tobytes()
        if key not in seen:
            keep.append(x)
            seen.add(key)
            if len(keep) == limit:
                break
    return keep


def _oblique(axes, weight, size, rng):
    """Sample two distinct axes without replacement within one random frame."""
    d = axes.shape[1]
    frames = rng.integers(len(axes) // d, size=size)
    rates = weight[:len(axes)].reshape(-1, d)[frames]
    clocks = rng.exponential(size=rates.shape) / rates
    pair = np.argpartition(clocks, 1, axis=1)[:, :2] + d*frames[:, None]
    theta = rng.uniform(0., np.pi/2, size=size)
    c = np.column_stack((np.cos(theta), np.sin(theta)))
    c *= rng.choice([-1., 1.], size=c.shape)
    return (c[:, :, None] * axes[pair]).sum(1)


def _pool(p, cfg, models, parents, axes, seen, rng):
    d, size, lo, hi = p.dim, cfg.n_candidates, p.x_lower, p.x_upper
    # The first DCT row already supplies the collective shift.
    directions = axes if len(axes) > d else np.vstack((axes, np.ones(d)/np.sqrt(d)))
    rel = np.mean([m.phi**2 for m in models], axis=0)
    z = dct(directions, norm="ortho") if models[0].basis == "spectral" else directions
    weight = np.sqrt(z**2 @ rel)
    local = round(.65*size)
    paired = local // 2
    ids = rng.choice(len(directions), local - paired, p=weight/weight.sum())
    pool, source = [], []
    for label, rays in (("axis", directions[ids]), ("oblique", _oblique(axes, weight, paired, rng))):
        n = len(rays)
        if not n:
            continue
        v = np.repeat(rays, 4, axis=0)
        v[1::2] *= -1
        X = np.repeat(parents[rng.integers(len(parents), size=n)], 4, axis=0)
        step = np.ones((n, 4))
        step[:, 2:] = (2*(hi - lo).max())**rng.random((n, 1))
        pool.extend(_unique(projected_lines(X, v, lo, hi, step), seen, n))
        source.extend([label] * (len(pool) - len(source)))
    count = round(.15*size)
    a, b = parents[rng.integers(len(parents), size=(2, 4*count))]
    cross = np.where(rng.random(a.shape) < .5, a, b)
    pool.extend(_unique(cross, seen, count))
    source.extend(["crossover"] * (len(pool) - len(source)))
    source.extend(["uniform"] * (size - len(pool)))
    while len(pool) < size:
        random = rng.integers(lo, hi + 1, size=(size - len(pool), d), dtype=int)
        pool.extend(_unique(random, seen, size - len(pool)))
    return np.array(pool), source


def _parents(f, pi, admitted, scale, beta):
    """Only parent selection may reach beyond the physical reference."""
    boundary = 1. - beta
    padded = False
    if not len(admitted):
        distance = ((f - np.clip(f, 0., 1.))**2).sum(1)
        anchor = np.lexsort((distance, -pi))[0]
        pad = np.maximum(1., f[anchor] + scale)
        if np.any(pad > 1.):
            ids = np.flatnonzero((pi >= boundary) & (f < pad).all(1))
            if len(ids):
                order = ids[np.lexsort((f[ids, 1], f[ids, 0]))]
                y = f[order, 1]
                admitted = order[y < np.minimum.accumulate(np.r_[np.inf, y[:-1]])]
                padded = True
    return np.unique(np.r_[admitted, f.argmin(0), np.argsort(-pi)[:4],
                           np.argsort(abs(pi - boundary))[:4]]), padded


def _predict(models, ref, U=None):
    f, v, noise = [np.column_stack(pair) for pair in zip(*(m.predict(U) for m in models[:2]))]
    return f/ref, v/ref**2, noise/ref**2, *models[2].predict_chance(U)[:-1]


def _openings(p, cfg, models, existing, admitted, X, axes, index, ref, H, scale, rng):
    f, pi = existing[0], existing[3]
    parents, padded = _parents(f, pi, admitted, scale, cfg.beta_risk)
    seen = set(index)
    pool, source = _pool(p, cfg, models, X[parents], axes, seen, rng)

    def score(x):
        options = _predict(models, ref, p.normalize(x))
        gains, tie = opening_curves(options, f[admitted], H, cfg.beta_risk, cfg.alloc_mode,
                                    cfg.allow_replication, scale)
        return options, gains, tie

    options, gains, tie = score(pool)
    peaks = (gains / np.arange(1, gains.shape[1]+1) if cfg.alloc_mode == "stopping" else gains).max(1)
    best = pool[np.lexsort((tie, -peaks))[:4]]
    sweep = np.vstack((axes, -axes))
    origins = np.repeat(best, len(sweep), axis=0)
    polish = projected_lines(origins, np.tile(sweep, (len(best), 1)), p.x_lower, p.x_upper)
    extra = _unique(polish, seen, len(polish))
    if extra:
        pool = np.vstack((pool, extra))
        source.extend(["polish"] * len(extra))
        more, g, t = score(np.asarray(extra))
        options = tuple(np.concatenate(pair) for pair in zip(options, more))
        gains, tie = np.vstack((gains, g)), np.r_[tie, t]

    extremes = options[0].argmin(0)
    distance = cdist(p.normalize(pool), p.normalize(X[parents]), "sqeuclidean").min(1)
    distance[extremes] = -np.inf
    remote = np.argsort(-distance)[:max(2, len(pool)//4)]
    reserve = remote[np.argsort(-options[1][remote].sum(1))[:2]]
    return pool, options, (gains, tie), np.r_[extremes, reserve], padded, source


def _site_state(models, u, beta, ref):
    """Optional one-site diagnostics. Report objective forecasts in original units."""
    tail = models[2]
    pi = float(tail.predict_chance(u)[0][0])
    f = [float(m.predict(u)[0][0]) for m in models[:2]]
    mu, var, _ = tail.predict(u)
    eta, ve = tail.predict_log_var(u)
    return dict(f=f, pi=pi, p_exc=float(tail.event_probability(u)[0]),
                basis=tail.basis, branch="slab" if tail.active else "null",
                mu=float(mu[0]), v_mu=float(var[0]), eta=float(eta[0]), v_eta=float(ve[0]),
                eligible=bool(pi >= 1 - beta and np.all(f < ref)),
                tail_fallback=bool(tail.states[tail.active].fallback))


class FHHetKGOptimizer:
    def __init__(self, problem, config=None):
        self.problem = problem
        self.cfg = config or FHHetKGConfig()

    @threadpool_limits.wrap(limits=1, user_api="blas")
    def run(self, seed):
        start = perf_counter()
        p, cfg = self.problem, self.cfg
        B, d, ref = cfg.total_budget, p.dim, np.asarray(p.hv_ref)
        wall = dict.fromkeys(("rebuild", "online_update", "candidate_pred", "allocation",
                              "simulation", "terminal"), 0.)
        sim, rng, audit = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(3))
        initial = _initial(p, cfg, rng)
        t0 = len(initial)
        m0 = len(np.unique(initial, axis=0))
        audits = {t0 + k*k for k in range(5, int(np.sqrt(B - t0)) + 1)}
        lock = min(B//3, max(2*m0, 64))
        compare = d >= 8 and cfg.allow_spectral_basis and m0 < lock
        # A fixed-stage prefix may still be repeating its initial sites at lock.
        early = compare and lock <= t0
        first_fit = m0 if early else t0
        axes = np.eye(d)
        if cfg.allow_spectral_basis:
            axes = np.vstack((axes, dct(axes, norm="ortho", axis=0)))
        basis = "box"
        het = cfg.use_heteroscedastic

        def new_bank(b):
            return [ResponseGP(b, het), ResponseGP(b, het),
                    ConstraintModel(b, het, p.tau_e, p.alpha, cfg.tail_mode, cfg.use_tail_gp)]

        fits = {b: new_bank(b) for b in (("box", "spectral") if compare else ("box",))}
        all_models = [model for bank in fits.values() for model in bank]
        X, n = np.empty((B, d), dtype=int), np.zeros(B)
        mean, sse = np.zeros((2, B, 3))
        violations = np.zeros(B, dtype=int)
        index, draws, snapshots, decisions = {}, [], [], []
        checkpoints = cfg.trace_checkpoints or tuple(round(B*i/4) for i in (1, 2, 3))
        delta = 0.
        remaining = rebuilds = no_eligible_count = n_audits = audit_reps = 0
        first_eligible = None
        planned, delivered = Counter(), Counter()
        lp_gaps = []
        first = {k: np.zeros(p.x_upper[0] - p.x_lower[0] + 1, int)
                 for k in ("proposed", "sampled", "eligible", "admitted", "retained")}

        def mark(stage, sites):
            levels = sites[:, 0] - p.x_lower[0]
            a = first[stage]
            a[levels[a[levels] == 0]] = spent

        def select(f, pi, q):
            def both_bad(ids):
                corr = np.clip(models[2].correlation(ids), -1., 1.)
                return bvnorm_cdf(-q[ids, None], -q[None, ids], corr)

            return select_two_cover_frontier(f, pi, both_bad, cfg.beta_risk, B)

        def uniform(stream, fresh):
            while True:
                x = stream.integers(p.x_lower, p.x_upper + 1, dtype=int)
                if not fresh or x.tobytes() not in index:
                    return x

        for spent in range(1, B + 1):
            sequential = spent > t0
            if not sequential:
                x = initial[spent - 1]
            elif remaining == 0:
                # A review only prices draws that can be made before an interrupt.
                plan, padded = None, False
                if spent in audits:
                    x = uniform(audit, fresh=not cfg.allow_replication)
                    n_audits += 1
                    audit_reps += int(x.tobytes() in index)
                    action, block, source = "audit", 1, "audit"
                else:
                    end = min((a - 1 for a in audits if a > spent), default=B)
                    if compare and spent <= lock:
                        end = min(end, lock)
                    H = end - spent + 1
                    force = cfg.alloc_mode == "fixed_stage" and B - spent < round(.10*B)
                    openings = curves = None
                    reserves = ()
                    if not force:
                        now = perf_counter()
                        pool, openings, curves, reserves, padded, sources = _openings(
                            p, cfg, models, existing, report.indices, X, axes, index,
                            ref, H, scale, rng)
                        mark("proposed", pool)
                        wall["candidate_pred"] += perf_counter() - now
                    now = perf_counter()
                    plan = whole_block_plan(H, existing, openings, report.indices, cfg.beta_risk,
                                            cfg.alloc_mode, cfg.allow_replication, force, scale,
                                            reserves=reserves, opening_data=curves)
                    action, block = plan.kind, int(plan.block)
                    if action == "open":
                        x, source = pool[plan.index], sources[plan.index]
                    elif action == "replicate":
                        x, source = X[plan.index], "incumbent"
                    else:
                        x, source = uniform(rng, fresh=True), "uniform"
                    planned[block] += 1
                    if cfg.alloc_mode == "portfolio":
                        lp_gaps.append(float(plan.lp_dual_gap))
                    wall["allocation"] += perf_counter() - now
                remaining = block
                block_start = spent
                if cfg.record_trace:
                    pre = _site_state(models, p.normalize(x), cfg.beta_risk, ref)
                    item = dict(step=spent, site_id=index.get(x.tobytes(), len(index)),
                                x=x.tolist(), action=action, source=source, planned_block=block,
                                pi=pre["pi"], pad_used=padded, G=float(plan.value) if plan else 0.,
                                dual_price=float(plan.dual_price) if plan else 0.,
                                opportunity_cost=float(plan.opportunity_cost) if plan else 0.,
                                lp_dual_gap=float(plan.lp_dual_gap) if plan else 0.,
                                no_eligible_in_box=bool(report.no_eligible_in_box), draws=[])
                    decisions.append(item)

            i = index.setdefault(x.tobytes(), len(index))
            m = len(index)
            if not n[i]:
                X[i] = x
                draws.append([])
            mark("sampled", X[i:i+1])
            now = perf_counter()
            y = p.simulate(x, sim)
            wall["simulation"] += perf_counter() - now
            now = perf_counter()
            at_lock = compare and spent == lock
            if spent > first_fit:
                u = p.normalize(x)
                scores = {}
                for b, bank in fits.items():
                    scores[b] = sum(model.prequential_score_step(u, y[k], i)
                                    for k, model in enumerate(bank))
                    for k, model in enumerate(bank):
                        model.update(u, y[k], i)
                if sequential and cfg.record_trace:
                    score = dict(loss=[float(a.last_loss) for a in models],
                                 var_gain=float(models[2].last_increment),
                                 tail_gain=float(models[2].last_tail_increment))
                # Each contribution is minus the bounded pre-outcome loss.
                if compare and spent <= lock:
                    delta += scores["spectral"] - scores["box"]
                if at_lock:
                    basis = "spectral" if delta > 0 else "box"
                    fits = {basis: fits[basis]}
            n[i] += 1
            diff = y - mean[i]
            mean[i] += diff / n[i]
            sse[i] += diff * (y - mean[i])
            draws[i].append(y[2])
            violations[i] += y[2] > p.tau_e
            if sequential:
                remaining -= 1
                if not remaining and action != "audit":
                    delivered[spent - block_start + 1] += 1
            wall["online_update"] += perf_counter() - now
            if spent == t0:
                scale = np.maximum(mean[:m, :2].std(0), 1e-4) / ref
                if early:
                    # The scheduled repeats were available for the basis comparison.
                    # Start the two post-initial diagnostics at the same origin.
                    for model in fits[basis]:
                        model.D = model.steps = 0
                    fits[basis][2].D_tail = 0.

            rebuild = spent in (first_fit, t0, B) or at_lock or (
                sequential and not remaining and (m >= 1.25*last_m or spent - last_t >= 45))
            if rebuild:
                now = perf_counter()
                U = p.normalize(X[:m])
                for bank in fits.values():
                    for k, model in enumerate(bank):
                        model.fit(U, n[:m], mean[:m, k], sse[:m, k], draws if k == 2 else None,
                                  restart=at_lock, locked=spent >= lock)
                rebuilds += 1
                last_t, last_m = spent, m
                wall["rebuild"] += perf_counter() - now
            if spent < t0:
                continue
            models = fits[basis]
            if sequential and cfg.record_trace:
                post = _site_state(models, u, cfg.beta_risk, ref)
                item["draws"].append(dict(step=spent, pre=pre, post=post, score=score,
                                          y=np.asarray(y).tolist(), rebuild=rebuild))
                pre = post
                if not remaining:
                    item.update(delivered_block=spent - block_start + 1, post_pi=post["pi"])

            checkpoint = cfg.record_trace and spent in checkpoints
            if remaining and not checkpoint:
                continue
            now = perf_counter()
            existing = _predict(models, ref)
            f, pi, q = existing[0], existing[3], existing[4]
            wall["terminal" if spent == B else "candidate_pred"] += perf_counter() - now
            now = perf_counter()
            if spent == B or checkpoint:
                # Checkpoint reporting must leave future acquisition forecasts intact.
                safe_f, safe_pi = empirical_safeguard(
                    f, pi, mean[:m, :2]/ref, n[:m], violations[:m], scale, p.alpha)
                safe_q = np.where(safe_pi != pi, ndtri(np.clip(safe_pi, 1e-15, 1 - 1e-15)), q)
                terminal = select(safe_f, safe_pi, safe_q)
                idx = terminal.indices if len(terminal.indices) else np.array([safe_pi.argmax()])
                wall["terminal"] += perf_counter() - now
                if spent < B:
                    snapshots.append(dict(evals=spent, n_unique=m, n_seq_rep=spent - t0 - m + m0,
                                          n_eligible=len(terminal.eligible),
                                          n_admitted=len(terminal.indices),
                                          no_eligible_in_box=bool(terminal.no_eligible_in_box),
                                          recommended_x=X[idx]))
                    if remaining:
                        continue
                else:
                    mark("retained", X[idx])
            now = perf_counter()
            report = terminal if spent == B else select(f, pi, q)
            mark("eligible", X[report.eligible])
            mark("admitted", X[report.indices])
            if first_eligible is None and len(report.eligible):
                first_eligible = spent
            no_eligible_count += int(report.no_eligible_in_box)
            wall["terminal" if spent == B else "allocation"] += perf_counter() - now

        elapsed = perf_counter() - start
        wall["other"] = elapsed - sum(wall.values())
        nr = B - t0 - m + m0
        tail = models[2]
        extra = dict(tau_eta3=float(tail.tau_eta), prequential_D_var3=float(tail.D),
                     prequential_D_tail=float(tail.D_tail), basis_locked=basis,
                     basis_delta_pred=float(delta), n_seq_rep=nr, n_admitted=len(report.indices),
                     n_eligible=len(report.eligible), no_eligible_in_box=bool(report.no_eligible_in_box),
                     no_eligible_in_box_count=no_eligible_count, first_eligible_step=first_eligible,
                     two_cover_gap=float(report.upper - report.lower),
                     two_cover_gap_frechet=float(report.upper - report.lower_frechet),
                     lp_dual_gap_mean=float(np.mean(lp_gaps)) if lp_gaps else 0.,
                     planned_block_hist=dict(planned), delivered_block_hist=dict(delivered),
                     link_sat_count=int(sum(a.link_sat_count for a in all_models)),
                     fit_nonconverged_count=int(sum(a.fit_nonconverged_count for a in all_models)),
                     cut_drift_max=float(tail.cut_drift_max),
                     wall_breakdown=wall, n_rebuilds=rebuilds,
                     n_audits=n_audits, n_audit_repeats=audit_reps,
                     ard_history=[model.ard_history for model in models],
                     first_by_level={k: a.tolist() for k, a in first.items()})
        if cfg.record_trace:
            extra["decision_trace"] = decisions
        return FHHetKGResult(B, elapsed, 1000*(elapsed - wall["simulation"])/max(1, B - t0),
                             X[idx], safe_pi[idx], m, t0, m - m0, nr, len(report.indices), basis,
                             float(delta), models, tail, snapshots, extra)
