"""Integer-lattice search, predictive basis selection and receding allocation."""
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.fft import dct, idct
from scipy.spatial.distance import cdist
from scipy.stats.qmc import Sobol
from threadpoolctl import threadpool_limits

from .block_allocation import bvnorm_cdf, opening_scores, select_two_cover_frontier, whole_block_plan
from .surrogate_v4 import ConstraintModel, ResponseGP


@dataclass(frozen=True)
class FHHetKGConfig:
    total_budget: int = 500
    beta_risk: float = .25
    max_exp_cvr: float | None = None
    horizon_mode: str = "finite_horizon"
    use_heteroscedastic: bool = True
    use_tail_gp: bool = True
    allow_replication: bool = True
    allow_spectral_basis: bool = True
    tail_mode: str = "tilt"
    n_candidates: int = 640
    record_trace: bool = False
    trace_checkpoints: tuple[int, ...] | None = None

    def __post_init__(self):
        if self.horizon_mode not in ("finite_horizon", "myopic", "fixed_stage"):
            raise ValueError(self.horizon_mode)
        if self.tail_mode not in ("tilt", "ordinal") or self.total_budget < 2:
            raise ValueError("Expected a tilt or ordinal model and at least two evaluations.")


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


def _initial(p, cfg, rng):
    B, d = cfg.total_budget, p.dim
    fixed = cfg.horizon_mode == "fixed_stage"
    first = round(.17 * B) if fixed else int(.14 * B)
    m = max(2, first // 3 if fixed else min(max(24, d+6), first))
    u = Sobol(d, seed=rng).random_base2(m.bit_length()+1)
    if d >= 12 and cfg.allow_spectral_basis:
        v = Sobol(d+1, seed=rng).random_base2((m-1).bit_length())[:m//4]
        s = idct((v[:, :-1]-.5) / np.sqrt(1+np.arange(d)**2), norm="ortho")
        smooth = np.clip(.5 + .5*v[:, -1:]*s/np.max(abs(s), axis=1, keepdims=True), 0, 1)
        u = np.insert(u, 3*np.arange(1, len(v)+1), smooth, axis=0)
    X = p.denormalize_to_int(u)
    X = X[np.sort(np.unique(X, axis=0, return_index=True)[1])[:m]]
    if not cfg.allow_replication:
        return X
    if fixed:
        return X[np.arange(max(first, m)) % m]
    u = p.normalize(X)
    dist = ((u-u.mean(0))**2).sum(1)
    anchors = []
    for j in range(min(6, m, B-m)):
        anchors.append(dist.argmax())
        gap = ((u-u[anchors[-1]])**2).sum(1)
        dist = np.minimum(gap, dist) if j else gap
    return np.vstack((X, X[anchors]))


def projected_lines(X, directions, lower, upper, scale=1.):
    """First movable breakpoint after box projection, or a larger multiple."""
    raw = directions * (np.asarray(upper)-lower)
    w = np.where(((raw > 0) & (X == upper)) | ((raw < 0) & (X == lower)), 0., raw)
    w = np.where(np.any(w, axis=-1, keepdims=True), w, -raw)
    a = (.5+1e-9) * np.asarray(scale).reshape(-1, 1) / np.max(abs(w), axis=-1, keepdims=True)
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


def _pool(p, cfg, models, parents, axes, seen, rng):
    d, size, lo, hi = p.dim, cfg.n_candidates, p.x_lower, p.x_upper
    # Rotate ARD sensitivities into each search frame and the collective shift.
    rel = np.mean([m.phi**2 for m in models], axis=0)
    directions = np.vstack((axes, np.ones(d)/np.sqrt(d)))
    z = dct(directions, norm="ortho") if models[0].basis == "spectral" else directions
    weight = np.sqrt(z**2 @ rel)
    n = round(.65*size)
    ids = rng.choice(len(directions), n, p=weight/weight.sum())
    v = np.repeat(directions[ids], 4, axis=0)
    v[1::2] *= -1
    X = np.repeat(parents[rng.integers(len(parents), size=n)], 4, axis=0)
    step = np.ones(4*n)
    step.reshape(n, 4)[:, 2:] = (2*(hi-lo).max())**rng.random((n, 1))
    pool = _unique(projected_lines(X, v, lo, hi, step), seen, n)
    count = round(.15*size)
    a, b = parents[rng.integers(len(parents), size=(2, 4*count))]
    cross = np.where(rng.random(a.shape) < .5, a, b)
    pool.extend(_unique(cross, seen, count))
    while len(pool) < size:
        random = rng.integers(lo, hi+1, size=(size-len(pool), d), dtype=int)
        pool.extend(_unique(random, seen, size-len(pool)))
    return np.array(pool)


def _predict(models, ref, U=None):
    f, v, noise = [np.column_stack(pair) for pair in zip(*(m.predict(U) for m in models[:2]))]
    return (f/ref, v/ref**2, noise/ref**2, *models[2].predict_chance(U)[:-1])


def _openings(p, cfg, models, existing, admitted, X, axes, index, ref, H, rng, mark):
    f, _, _, pi, q = existing[:5]
    parents = X[np.unique(np.r_[admitted, f.argmin(0), np.argsort(-pi)[:4], np.argsort(abs(q))[:4]])]
    seen = set(index)
    pool = _pool(p, cfg, models, parents, axes, seen, rng)

    def score(x):
        options = _predict(models, ref, p.normalize(x))
        values = opening_scores(options, f[admitted], H, cfg.beta_risk, cfg.horizon_mode)
        return options, values

    options, values = score(pool)
    # One local sweep around each leading opening in both signed frames.
    sweep = np.vstack((axes, -axes))
    origins = np.repeat(pool[np.argsort(-values)[:4]], len(sweep), axis=0)
    polish = projected_lines(origins, np.tile(sweep, (min(4, len(pool)), 1)), p.x_lower, p.x_upper)
    extra = _unique(polish, seen, len(polish))
    if extra:
        pool = np.vstack((pool, extra))
        new, scores = score(np.asarray(extra))
        options = tuple(np.concatenate(pair) for pair in zip(options, new))
        values = np.r_[values, scores]
    mark("proposed", pool)
    # Keep the extremes and two distant, uncertain alternatives regardless of KG.
    extremes = options[0].argmin(0)
    distance = cdist(p.normalize(pool), p.normalize(parents), "sqeuclidean").min(1)
    distance[extremes] = -np.inf
    remote = np.argsort(-distance)[:max(2, len(pool)//4)]
    uncertainty = options[1][remote].sum(1)
    reserve = remote[np.argsort(-uncertainty)[:2]]
    idx = list(dict.fromkeys(np.r_[extremes, reserve, np.argsort(-values)]))[:48]
    return pool[idx], tuple(a[idx] for a in options)


def _reference(f, pi, scale, beta):
    if np.any((pi >= 1-beta) & (f < 1).all(1)):
        return np.ones(2)
    distance = ((f-np.clip(f, 0, 1))**2).sum(1)
    i = np.lexsort((distance, -pi))[0]
    return np.maximum(1., f[i]+scale)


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
        audits = {k*k for k in range(5, int(np.sqrt(B-t0))+1)}
        lock = min(B//3, max(2*m0, 64))
        compare = d >= 8 and cfg.allow_spectral_basis and m0 < lock
        # FixedStage can still be taking scheduled repeats at the lock. For
        # that case only, compare from its first complete cycle of sites.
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
        X, n = np.empty((B, d), dtype=int), np.zeros(B)
        mean, sse = np.zeros((2, B, 3))
        index, draws, trace = {}, [], []
        checkpoints = cfg.trace_checkpoints or tuple(round(B*i/4) for i in (1, 2, 3))
        delta = 0.
        padded = rebuilds = empty_count = no_eligible_count = n_audits = audit_reps = 0
        allocation = {}
        first = {k: np.zeros(p.x_upper[0]-p.x_lower[0]+1, int)
                 for k in ("proposed", "sampled", "eligible", "admitted", "retained")}

        def mark(stage, sites):
            levels = sites[:, 0]-p.x_lower[0]
            first[stage][levels[first[stage][levels] == 0]] = spent + int(stage == "proposed")

        def both_bad(ids):
            corr = np.clip(models[2].correlation(ids), -1., 1.)
            return bvnorm_cdf(-q[ids, None], -q[None, ids], corr)

        def select(r):
            return select_two_cover_frontier(f/r, pi, both_bad, cfg.beta_risk, cfg.max_exp_cvr)

        for spent in range(1, B+1):
            x = initial[spent-1] if spent <= t0 else choice
            i = index.setdefault(x.tobytes(), len(index))
            m = len(index)
            if not n[i]:
                X[i] = x
                draws.append([])
            mark("sampled", X[i:i+1])
            now = perf_counter()
            y = p.simulate(x, sim)
            wall["simulation"] += perf_counter()-now
            now = perf_counter()
            if spent-t0 in audits:
                n_audits += 1
                audit_reps += int(n[i] > 0)
            at_lock = compare and spent == lock
            rebuild = spent in (first_fit, t0, B) or at_lock or (spent > t0 and (
                m >= round(1.25*last_m) or spent-last_t >= 45))
            if spent > t0 or (early and m0 < spent <= lock):
                u = p.normalize(x)
                scores = {b: sum(model.prequential_score_step(u, y[k], i)
                                 for k, model in enumerate(bank)) for b, bank in fits.items()}
                if compare and spent <= lock:
                    delta += scores["spectral"]-scores["box"]
                if at_lock:
                    basis = "spectral" if delta > 0 else "box"
                    fits = {basis: fits[basis]}
                if not rebuild:
                    for bank in fits.values():
                        for k, model in enumerate(bank):
                            model.update(u, y[k], i)
            n[i] += 1
            diff = y-mean[i]
            mean[i] += diff/n[i]
            sse[i] += diff*(y-mean[i])
            draws[i].append(y[2])
            wall["online_update"] += perf_counter()-now
            if spent < t0 and not rebuild:
                continue
            if spent == t0:
                scale = np.maximum(.15, mean[:m, :2].std(axis=0)/ref)
                if early:
                    # FixedStage used scheduled repeats for basis comparison.
                    # Keep the locked fit and begin variance/tail scoring at t0+1.
                    for model in fits[basis]:
                        model.D = model.steps = 0
                    fits[basis][2].D_tail = 0.
            now = perf_counter()
            if rebuild:
                U = p.normalize(X[:m])
                for bank in fits.values():
                    for k, model in enumerate(bank):
                        model.fit(U, n[:m], mean[:m, k], sse[:m, k], draws if k == 2 else None,
                                  restart=at_lock)
                rebuilds += 1
                last_t, last_m = spent, m
                wall["rebuild"] += perf_counter()-now
            if spent < t0:
                continue
            snapshot = spent == B or (cfg.record_trace and spent in checkpoints)
            k_next = spent+1-t0
            if k_next in audits:
                choice = audit.integers(p.x_lower, p.x_upper+1, dtype=int)
                if not snapshot:
                    continue
            models = fits[basis]
            now = perf_counter()
            existing = _predict(models, ref)
            f, v, noise, pi, q = existing[:5]
            wall["terminal" if spent == B else "candidate_pred"] += perf_counter()-now
            now = perf_counter()
            # Only the physical reference can establish report eligibility.
            pad = np.ones(2)
            report = select(pad)
            mark("eligible", X[report.eligible])
            mark("admitted", X[report.indices])
            empty_count += int(report.empty_risk_cap)
            no_eligible_count += int(report.no_eligible_in_box)
            if snapshot:
                idx = report.indices if len(report.indices) else [pi.argmax()]
                if spent == B:
                    mark("retained", X[idx])
                    wall["terminal"] += perf_counter()-now
                    break
                trace.append(dict(evals=spent, n_unique=m, n_seq_rep=spent-t0-m+m0,
                                  n_eligible=len(report.eligible), n_admitted=len(report.indices),
                                  empty_risk_cap=report.empty_risk_cap,
                                  no_eligible_in_box=report.no_eligible_in_box, recommended_x=X[idx]))
                if k_next in audits:
                    wall["allocation"] += perf_counter()-now
                    continue
            if report.no_eligible_in_box:
                pad = _reference(f, pi, scale, cfg.beta_risk)
                if np.any(pad > 1):
                    report = select(pad)
            padded += int(np.any(pad > 1))
            existing = (f/pad, v/pad**2, noise/pad**2, *existing[3:])
            H = B-spent-sum(k > k_next for k in audits)
            force = cfg.horizon_mode == "fixed_stage" and B-spent <= round(.10*B)
            wall["allocation"] += perf_counter()-now
            now = perf_counter()
            openings = None
            if not force:
                pool, openings = _openings(p, cfg, models, existing, report.indices, X, axes,
                                           index, ref*pad, H, rng, mark)
            wall["candidate_pred"] += perf_counter()-now
            now = perf_counter()
            plan = whole_block_plan(H, existing, openings, report.indices, cfg.beta_risk,
                                    cfg.max_exp_cvr, cfg.horizon_mode, cfg.allow_replication, force)
            if plan.kind == "open":
                choice = pool[plan.index]
            elif plan.kind == "replicate":
                choice = X[plan.index]
            else:
                choice = rng.integers(p.x_lower, p.x_upper+1, dtype=int)
                while not cfg.allow_replication and choice.tobytes() in index:
                    choice = rng.integers(p.x_lower, p.x_upper+1, dtype=int)
            # Receding allocation delivers one draw, irrespective of block size.
            row = allocation.setdefault((plan.kind, plan.block), [0, 0, 0.])
            row[0] += 1
            row[1] += int(choice.tobytes() in index)
            row[2] += plan.opportunity_cost
            wall["allocation"] += perf_counter()-now

        elapsed = perf_counter()-start
        wall["other"] = elapsed-sum(wall.values())
        nr = B-t0-m+m0
        tail = models[2]
        extra = dict(tau_eta3=float(tail.tau_eta), prequential_D_var3=float(tail.D),
                     prequential_D_tail=float(tail.D_tail), basis_locked=basis,
                     basis_delta_pred=float(delta), n_seq_rep=nr, n_admitted=len(report.indices),
                     n_eligible=len(report.eligible), no_eligible_in_box=report.no_eligible_in_box,
                     no_eligible_in_box_count=no_eligible_count,
                     empty_risk_cap=bool(report.empty_risk_cap), empty_risk_cap_count=empty_count,
                     two_cover_gap=float(report.upper-report.lower), risk_rounded=bool(report.rounded),
                     padded_ref_steps=padded, wall_breakdown=wall, n_rebuilds=rebuilds,
                     n_audits=n_audits, n_audit_repeats=audit_reps,
                     allocation=[dict(action=kind, planned_block=b, openings=count-reps,
                                      replications=reps, mean_opportunity_cost=cost/count)
                                 for (kind, b), (count, reps, cost) in allocation.items()],
                     ard_history=[model.ard_history for model in models],
                     first_by_level={k: a.tolist() for k, a in first.items()})
        return FHHetKGResult(B, elapsed, 1000*(elapsed-wall["simulation"])/max(1, B-t0),
                             X[idx], pi[idx], m, t0, m-m0, nr, len(report.indices), basis,
                             float(delta), models, tail, trace, extra)
