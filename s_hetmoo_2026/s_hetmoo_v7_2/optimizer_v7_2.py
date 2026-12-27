"""FH-HetKG lattice proposals, finite stopping and physical reporting."""

from collections import Counter
from dataclasses import dataclass
from math import prod
import os
import platform
from time import perf_counter

import numpy as np
import scipy
from scipy.fft import dct, idct
from scipy.spatial.distance import cdist
from scipy.special import ndtri, ndtr, betainc
from scipy.stats.qmc import Sobol
from threadpoolctl import threadpool_info, threadpool_limits

from .allocation_v7_2 import (CopulaHistory, entry_scores, opening_curves, predict_menu,
                              select_two_cover_frontier, build_tables, stopping_plan,
                              first_sign_plan)
from .surrogate_v7_2 import (ConstraintModel, ResponseGP, linear, projection_lattice,
                             transform_basis, psd_root, link)


DEV_SEEDS = [100, 101, 102, 103, 104]


def check_seed(seed):
    ok = (type(seed) is int
          or (isinstance(seed, np.integer) and seed.dtype.kind in ("i", "u")))
    if not ok or int(seed) not in DEV_SEEDS:
        raise ValueError("Only development seeds 100 through 104 are allowed")


_S = dict(payoff="geometric", pricing="integer", single_obj2_sign=True)
FH_HETKG_V72_VARIANTS = {
    "FH-HetKG-R": {},
    "FH-HetKG-RewardOnly": dict(pricing="integer"),
    "FH-HetKG-PriceOnly": dict(payoff="geometric"),
    "FH-HetKG-Control": dict(payoff="geometric", pricing="integer"),
    "FH-HetKG-S": _S,
    "FH-HetKG-R-Joint": dict(obs_code="joint_copula", fit_copula=True),
    "FH-HetKG-R-Joint0": dict(obs_code="joint_copula"),
    "FH-HetKG-R-Commit": dict(pricing="commit", alloc_mode="commit"),
    "FH-HetKG-R-OneDraw": dict(force_one_draw=True),
    "FH-HetKG-R-Gauss": dict(use_tail_gp=False),
    "FH-HetKG-R-Hom": dict(use_heteroscedastic=False),
    "FH-HetKG-R-Unrep": dict(allow_replication=False),
    "FH-HetKG-R-FixedStage": dict(alloc_mode="fixed_stage"),
    "FH-HetKG-R-NoBasis": dict(allow_spectral_basis=False),
    "FH-HetKG-S-Commit": dict(_S, pricing="commit", alloc_mode="commit"),
    "FH-HetKG-S-Gauss": dict(_S, use_tail_gp=False),
    "FH-HetKG-S-Hom": dict(_S, use_heteroscedastic=False),
}


@dataclass(frozen=True)
class FHHetKGConfig:
    total_budget: int = 500
    beta_risk: float = .25
    payoff: str = "report"
    pricing: str = "rate"
    obs_code: str = "constraint4"
    fit_copula: bool = False
    single_obj2_sign: bool = False
    force_one_draw: bool = False
    n_scenarios: int = 32
    scenario_audit: bool = True
    alloc_mode: str = "stopping"
    horizon_mode: str = "single_job"
    screen_mode: str = "joint"
    use_heteroscedastic: bool = True
    use_tail_gp: bool = True
    allow_replication: bool = True
    allow_spectral_basis: bool = True
    tail_mode: str = "aggregate"
    anchor_mode: str = "minimax"
    n_candidates: int = 640
    record_trace: bool = False
    trace_checkpoints: tuple[int, ...] | None = None

    def __post_init__(self):
        if self.payoff not in ("report", "geometric") or self.pricing not in ("integer", "rate", "commit"):
            raise ValueError("unknown reward or pricing rule")
        if self.screen_mode != "joint" or self.horizon_mode != "single_job" or self.tail_mode != "aggregate":
            raise ValueError("expected joint screen, one horizon and endpoint aggregation")
        if self.alloc_mode not in ("stopping", "commit", "fixed_stage") or self.anchor_mode != "minimax":
            raise ValueError("invalid allocation or anchor design")
        if self.obs_code not in ("constraint4", "joint_copula") or self.n_scenarios < 2:
            raise ValueError("invalid observation code or scenario count")
        if self.single_obj2_sign and (self.payoff != "geometric" or self.pricing == "rate"):
            raise ValueError("the single sign uses the geometric portfolio")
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


def _frames(U, proj_U, spectral):
    frames = []
    for basis in (("box", "spectral") if spectral else ("box",)):
        X = transform_basis(U, basis)
        center, spread = X.mean(0), np.maximum(X.std(0), 1e-6)
        A = linear((X-center)/spread)
        D = linear((transform_basis(proj_U, basis)-center)/spread)
        frames.append((A, np.eye(A.shape[1]), (D.T@D)/len(D)))
    return frames


def optimal_anchors(U, proj_U, count, spectral=True):
    """Greedy reduction in integrated trend variance per paid replicate."""
    frames = _frames(U, proj_U, spectral)
    chosen = []
    for _ in range(count):
        gain = np.zeros(len(U))
        for A, C, M in frames:
            V = A@C
            gain += np.sum((V@M)*V, axis=1)/(2+np.sum(A*V, axis=1))
        gain[chosen] = -np.inf
        i = int(gain.argmax())
        chosen.append(i)
        for A, C, _ in frames:
            v = C@A[i]
            C -= np.outer(v, v)/(2+A[i]@v)
    return chosen


def farthest_anchors(U, count):
    dist = ((U - U.mean(0))**2).sum(1)
    anchors = []
    for j in range(count):
        anchors.append(int(dist.argmax()))
        gap = ((U - U[anchors[-1]])**2).sum(1)
        dist = np.minimum(gap, dist) if j else gap
    return anchors


def minimax_anchors(U, proj_U, count, spectral=True):
    """Minimize maximum relative loss over the two response-free designs."""
    if not count:
        return []
    sets = (farthest_anchors(U, count), optimal_anchors(U, proj_U, count, spectral))
    frames = _frames(U, proj_U, spectral)
    criteria = []
    for ids in sets:
        radius = cdist(U, U[ids]).min(1).max()
        risk = sum(np.trace(np.linalg.solve(I + .5*X[ids].T@X[ids], M))
                   for X, I, M in frames)
        criteria.append((radius, risk))
    values = np.array(criteria)
    best = values.min(0)
    ratios = np.divide(values,best,out=np.where(values==0.,1.,np.inf),where=best>0.)
    ratios[:,values[0]==values[1]] = 0.
    return sets[min(range(2),key=lambda k:(ratios[k].max(),tuple(sorted(sets[k]))))]


def _initial(p, cfg, rng, proj_U=None):
    """Use the paired Sobol prefix and six paid replication anchors."""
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
    count = min(6, m, B - m)
    measure = projection_lattice(p) if proj_U is None else proj_U
    ids = minimax_anchors(u, measure, count, cfg.allow_spectral_basis)
    return np.vstack((X, X[ids]))


def projected_lines(X, directions, lower, upper, scale=1.):
    """Round beyond the first movable integer breakpoint on each signed ray."""
    raw = directions * (np.asarray(upper) - lower)
    blocked = ((raw > 0) & (X == upper)) | ((raw < 0) & (X == lower))
    w = np.where(blocked, 0., raw)
    w = np.where(np.any(w, axis=-1, keepdims=True), w, -raw)
    a = (.5 + 1e-9) * np.asarray(scale).reshape(-1, 1) / np.max(abs(w), axis=-1, keepdims=True)
    return np.clip(X + np.rint(w*a).astype(int), lower, upper)


def _unique(X, seen, limit):
    if limit == 0:
        return []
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
    shape = tuple(int(b-a)+1 for a, b in zip(lo, hi))
    total = prod(shape)
    size = min(size, total-len(seen))
    if not size:
        return np.empty((0, d), int), []
    # The first DCT row already supplies the collective shift.
    directions = axes if len(axes) > d else np.vstack((axes, np.ones(d)/np.sqrt(d)))
    rel = np.mean([m.phi**2 for m in models], axis=0)
    z = dct(directions, norm="ortho") if models[0].basis == "spectral" else directions
    weight = np.sqrt(z**2 @ rel)
    local = round(.65*size)
    paired = local // 2 if d > 1 else 0
    ids = rng.choice(len(directions), local - paired, p=weight/weight.sum())
    pool, source = [], []
    for label, rays in (("axis", directions[ids]), ("oblique", _oblique(axes, weight, paired, rng) if paired else [])):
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
    # Sampling the last few unvisited designs by rejection can stall.
    if total <= 4*(len(seen) + size) and len(pool) < size:
        order = rng.permutation(total)
        grid = np.column_stack(np.unravel_index(order, shape)) + lo
        pool.extend(_unique(grid.astype(int), seen, size - len(pool)))
    while len(pool) < size:
        random = rng.integers(lo, hi + 1, size=(size - len(pool), d), dtype=int)
        pool.extend(_unique(random, seen, size - len(pool)))
    return np.array(pool), source


def _parents(existing, admitted, scale, beta, H):
    f, pi = existing[0], existing[3]
    if not len(admitted):
        gains, entry, tie = entry_scores(existing, H, beta, scale)
        if np.isneginf(gains).all():
            admitted = np.argsort(tie, kind="stable")[:8]
        elif gains.max() < np.log(1e-12):
            admitted = np.r_[np.lexsort((tie, -gains))[:4],
                             np.lexsort((-gains, -entry))[:4]]
        else:
            admitted = np.lexsort((tie, -gains))[:8]
    return np.unique(np.r_[admitted, f.argmin(0), np.argsort(-pi)[:4],
                           np.argsort(abs(pi - (1-beta)))[:4]]).astype(int)


def _openings(p, cfg, models, existing, admitted, X, axes, index, ref, h, scale, rng,
              mark):
    parents = _parents(existing, admitted, scale, cfg.beta_risk, h)
    seen = set(index)
    pool, source = _pool(p, cfg, models, X[parents], axes, seen, rng)

    if not len(pool):
        return pool, None, None, (), source

    def score(x):
        options = predict_menu(models, ref, p.normalize(x), fresh=True)
        gains, tie = opening_curves(options, existing[0][admitted], h, cfg.beta_risk, cfg.alloc_mode,
                                    cfg.allow_replication, scale, log_empty=True)
        return options, gains, tie

    options, gains, tie = score(pool)
    peaks = gains.max(1)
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

    mark("proposed", pool)
    extremes = options[0].argmin(0)
    distance = cdist(p.normalize(pool), p.normalize(X[parents]), "sqeuclidean").min(1)
    distance[extremes] = -np.inf
    remote = np.argsort(-distance)[:max(2, len(pool)//4)]
    reserve = remote[np.argsort(-options[1][remote].sum(1))[:2]]
    protected = np.r_[extremes, reserve]
    return pool, options, (gains, tie), protected, source


def expected_oos_pass(models, U, alpha, n_oos=1000):
    """Integrate the finite binomial validation rule under each fitted endpoint.

    A separate fixed Sobol stream integrates the four-dimensional latent
    Gaussian. The conditional binomial CDF is analytical. Validation outcomes
    never enter this prediction or the policy.
    """
    tail = models[2]
    _, _, V, aux, _ = tail.predict_chance(U)
    limit = int(n_oos*alpha)
    if limit >= n_oos:
        return np.ones(len(aux))
    normals = ndtri(Sobol(4, seed=0).random_base2(12))
    result = np.zeros(len(aux))
    for k, col in enumerate((12, 24)):
        w = np.exp(aux[:, 36+k])
        if not w.any():
            continue
        loc = aux[:, col:col+4]
        samples = loc[:, None, :] + normals @ psd_root(V[:, k])[0]
        mu, h, b, kap = np.moveaxis(samples, 2, 0)
        z = (mu-tail.threshold)*np.exp(-.5*link(h))
        g = tail.za+np.exp(.5*kap)*(z-tail.za+b) if k else z
        result += w*betainc(n_oos-limit, limit+1, ndtr(-g)).mean(1)
    return np.clip(result, 0., 1.)


def _site_state(models, u, beta, ref):
    """Optional one-site diagnostics. Report objective forecasts in original units."""
    tail = models[2]
    pi = float(tail.predict_chance(u)[0][0])
    f = [float(m.predict(u)[0][0]) for m in models[:2]]
    mu, var, _ = tail.predict(u)
    eta, ve = tail.predict_log_var(u)
    return dict(f=f, pi=pi, p_exc=float(tail.event_probability(u)[0]),
                basis=tail.basis, branch="slab" if tail.active_var else "null",
                mu=float(mu[0]), v_mu=float(var[0]), eta=float(eta[0]), v_eta=float(ve[0]),
                eligible=bool(pi >= 1 - beta and np.all(f < ref)),
                tail_fallback=bool(tail.tilt_state and tail.tilt_state.fallback))


class FHHetKGOptimizer:
    def __init__(self, problem, config=None):
        self.problem = problem
        self.cfg = config or FHHetKGConfig()

    @threadpool_limits.wrap(limits=1, user_api="blas")
    def run(self, seed):
        check_seed(seed)
        start = perf_counter()
        p, cfg = self.problem, self.cfg
        B, d, ref = cfg.total_budget, p.dim, np.asarray(p.hv_ref)
        wall = dict.fromkeys(("rebuild", "online_update", "candidate_pred", "allocation",
                              "scenario_build", "simulation", "terminal"), 0.)
        sim, rng, audit = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(3))
        proj_U = projection_lattice(p)
        initial = _initial(p, cfg, rng, proj_U)
        lattice_size = prod(int(hi-lo)+1 for lo, hi in zip(p.x_lower, p.x_upper))
        if not cfg.allow_replication and lattice_size < B:
            raise ValueError("The lattice cannot supply the requested distinct evaluations")
        t0 = len(initial)
        m0 = len(np.unique(initial, axis=0))
        audits = {t0 + k*k for k in range(5, int(np.sqrt(B - t0)) + 1)}
        lock = min(B//3, t0 + 2*m0)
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
            return [ResponseGP(b, het, proj_U=proj_U, allow_deterministic=True), ResponseGP(b, het, proj_U=proj_U, allow_deterministic=True),
                    ConstraintModel(b, het, p.tau_e, p.alpha, cfg.tail_mode, cfg.use_tail_gp,
                                    proj_U=proj_U, beta_risk=cfg.beta_risk)]

        fits = {b: new_bank(b) for b in (("box", "spectral") if compare else ("box",))}
        all_models = [model for bank in fits.values() for model in bank]
        X, n = np.empty((B, d), dtype=int), np.zeros(B)
        mean, sse = np.zeros((2, B, 3))
        violations = np.zeros(B, dtype=int)
        index, snapshots, decisions = {}, [], []
        checkpoints = cfg.trace_checkpoints or tuple(round(B*i/4) for i in (1, 2, 3))
        delta = 0.
        queue = []
        lambdas = []
        rebuilds = no_eligible_count = n_audits = audit_reps = 0
        first_eligible = None
        reserved, committed, delivered = Counter(), Counter(), Counter()
        jobs, lp_gaps, global_gaps, omissions, audit_events = [], [], [], [], []
        admitted_levels = []
        scenario_stability = []
        milestones = [t0+1, *[x for x in (lock+1, B//2+1, 3*B//4+1, B-7) if x > t0+1]]
        milestones = sorted(set(milestones))
        copula = CopulaHistory(fitted=cfg.fit_copula) if cfg.obs_code == "joint_copula" else None
        copula_fit_sec = 0.
        release = abandon = basis_new = 0
        entered = exited = 0
        was_eligible = deployed_tail = False
        tail_switches = 0
        signs = cfg.single_obj2_sign
        adaptive = cfg.pricing != "commit" and cfg.alloc_mode == "stopping"
        fixed = cfg.alloc_mode == "fixed_stage"
        portfolio_bounds = cfg.payoff == "geometric" and cfg.pricing != "rate"
        first = {k: np.zeros(p.x_upper[0] - p.x_lower[0] + 1, int)
                 for k in ("proposed", "shortlisted", "positive", "sampled", "eligible", "admitted", "retained")}

        def mark(stage, sites):
            levels = sites[:, 0] - p.x_lower[0]
            a = first[stage]
            a[levels[a[levels] == 0]] = spent

        def both_bad(ids):
            return models[2].pair_failure(ids, pi=existing[3], aux=existing[6])

        def select(f, pi):
            def adjusted(ids):
                return models[2].pair_failure(ids, pi=pi, aux=existing[6])

            return select_two_cover_frontier(f, pi, adjusted, cfg.beta_risk, B)

        def solve_menu(resolution):
            tab = build_tables(h, H, existing, openings, report.indices, cfg.beta_risk,
                               cfg.allow_replication and (not fixed or force), force,
                               scale, reserves, curves, (X[:m], pool), ref, first_sign=signs,
                               payoff=cfg.payoff, models=models, normalize=p.normalize,
                               both_bad=both_bad, budget=B, n_scenarios=resolution,
                               obs_code=cfg.obs_code, copula=copula)
            wall["scenario_build"] += tab.scenario_time
            choice = (first_sign_plan(tab, H) if signs and adaptive else
                      stopping_plan(tab, H, cfg.alloc_mode, pricing=cfg.pricing))
            return tab, choice

        def uniform(stream, fresh):
            if fresh and lattice_size <= 4*len(index):
                shape = (p.x_upper-p.x_lower+1).tolist()
                for j in stream.permutation(lattice_size):
                    x = (np.unravel_index(j, shape) + p.x_lower).astype(int)
                    if x.tobytes() not in index:
                        return x
                raise ValueError("No unobserved lattice site remains")
            while True:
                x = stream.integers(p.x_lower, p.x_upper + 1, dtype=int)
                if not fresh or x.tobytes() not in index:
                    return x

        for spent in range(1, B+1):
            sequential = spent > t0
            if not sequential:
                x = initial[spent-1]
            elif not queue:
                start_step = spent
                plan = None
                if spent in audits:
                    x = uniform(audit, fresh=not cfg.allow_replication)
                    n_audits += 1
                    repeat = x.tobytes() in index
                    audit_events.append(dict(step=spent, x=x.tolist(), is_repeat=repeat))
                    audit_reps += int(repeat)
                    action, source = "audit", "audit"
                else:
                    end = min((a-1 for a in audits if a>spent),default=B)
                    if compare and spent<=lock:
                        end = min(end,lock)
                    capacity = end-spent+1
                    h = 1 if fixed or not cfg.allow_replication else min(8,capacity)
                    H = h
                    force = fixed and B-spent < round(.10*B)
                    pool = openings = curves = None
                    reserves = ()
                    if not force:
                        now = perf_counter()
                        pool, openings, curves, reserves, sources = _openings(
                            p, cfg, models, existing, report.indices, X[:m], axes, index,
                            ref, h, scale, rng, mark)
                        force = not len(pool)
                        wall["candidate_pred"] += perf_counter()-now
                    now = perf_counter()
                    prior_time = wall["scenario_build"]
                    tables, plan = solve_menu(cfg.n_scenarios)
                    if cfg.scenario_audit and cfg.payoff == "report" and milestones and spent >= milestones[0]:
                        while milestones and spent >= milestones[0]:
                            milestones.pop(0)
                        # Reuse exactly the polished pool and paid forecasts. The
                        # scenario generator owns its deterministic stream.
                        def root(size):
                            tab, choice = ((tables, plan) if size == cfg.n_scenarios
                                           else solve_menu(size))
                            if choice.Q_value == 0. and not np.isfinite(choice.log_Q) and not force:
                                return None
                            kind, site = tab.indices[choice.job]
                            return (pool[site] if kind == "open" else X[site]).tolist()
                        r32, r64 = root(32), root(64)
                        scenario_stability.append(dict(step=spent, root32=r32, root64=r64,
                                                       agree=r32 == r64))
                    if not force:
                        opening_ids = [(j, i) for j, (kind, i) in enumerate(tables.indices)
                                       if kind == "open"]
                        mark("shortlisted", pool[[i for _, i in opening_ids]])
                        mark("positive", pool[[i for j, i in opening_ids
                                               if np.isfinite(tables.log_G[j]).any()]])
                    explore = not np.isfinite(plan.log_Q) and plan.Q_value==0. and not force
                    j = plan.job
                    action, i = tables.indices[j]
                    source = sources[i] if action=="open" else "incumbent"
                    static = int(plan.blocks[j])
                    stats = dict(menu_size=len(tables.G), omitted_count=tables.omitted_count,
                                 log_shift=tables.log_shift,
                                 rate=float(plan.rate), fixed_rate=float(plan.fixed_rate),
                                 dinkelbach_iters=int(plan.dinkelbach_iters),
                                 price_residual=float(plan.residual),
                                 opening_count=sum(k=="open" for k,_ in tables.indices),
                                 zero_reasons=dict(Counter(r for r in tables.zero_reasons if r)),
                                 positive_count=int(np.isfinite(tables.log_G).any(1).sum()),
                                 refined_count=sum(z.refined for z in tables.partitions),
                                 martingale_error=tables.martingale_error)
                    if explore:
                        x = uniform(rng, fresh=True)
                        fresh = predict_menu(models,ref,p.normalize(x[None]))
                        tables = build_tables(1,1,existing,fresh,report.indices,cfg.beta_risk,
                                              False,site_keys=(X[:m],x[None]),ref=ref)
                        j, static, action, source = 0, 0, "open", "uniform"
                    else:
                        x = pool[i] if action=="open" else X[i]
                    state = 0
                    r = 1 if explore or cfg.force_one_draw else h if adaptive else max(1, static)
                    queue = [0]*(1 if adaptive else r)
                    stop_mask = plan.stop_mask
                    reserved[r] += 1
                    if portfolio_bounds:
                        lp_gaps.append(plan.lp_upper_gap)
                        global_gaps.append(plan.global_lp_gap)
                        omissions.append(plan.omission_bound)
                    sign_active = bool(signs and adaptive and not explore and tables.sign_active[j])
                    job = dict(step=spent, site_id=index.get(x.tobytes(),m), x=x.tolist(),
                               kind=action,source=source, h=h,H=H,reserved=r,static_block=static,
                               bins=[],first_sign=None,sign_active=sign_active, **stats,
                               funded_jobs=int(np.count_nonzero(plan.blocks)),basis=basis,
                               active_tail=bool(models[2].active_tail),lambda_t=float(models[2].lambda_t),
                               support_failure=False,rebuild_interrupt=False,
                               Q_value=plan.Q_value,F_static=plan.F_static,
                               lp_upper_gap=plan.lp_upper_gap if portfolio_bounds else None,
                               global_lp_gap=plan.global_lp_gap if portfolio_bounds else None,
                               omission_bound=plan.omission_bound if portfolio_bounds else None,
                               log_Q=float(plan.log_Q) if np.isfinite(plan.log_Q) else None,
                               exploration_tie=bool(explore))
                    jobs.append(job)
                    wall["allocation"] += perf_counter()-now-(wall["scenario_build"]-prior_time)
                if cfg.record_trace:
                    item = dict(step=spent,action=action,source=source,x=x.tolist(),draws=[])
                    decisions.append(item)
            if sequential:
                if plan is not None:
                    queue.pop(0)
                if cfg.record_trace:
                    pre = _site_state(models,p.normalize(x),cfg.beta_risk,ref)

            key = x.tobytes()
            is_new = key not in index
            i = index.setdefault(key,len(index))
            m = len(index)
            if is_new:
                X[i] = x
            mark("sampled",X[i:i+1])
            now = perf_counter()
            if spent > first_fit:
                u = p.normalize(x)
                for bank in fits.values():
                    if sequential and spent == start_step:
                        for model in bank:
                            model.start_episode()
                    bank[2].prepare_forecast(u, i)
                wall["online_update"] += perf_counter()-now
                now = perf_counter()
            y = p.simulate(x,sim)
            wall["simulation"] += perf_counter()-now
            now = perf_counter()
            at_lock = compare and spent==lock
            forced = False
            if spent>first_fit:
                scores = {}
                for b,bank in fits.items():
                    scores[b] = sum(model.prequential_score_step(u,y[k],i)
                                    for k,model in enumerate(bank))/3
                    for k,model in enumerate(bank):
                        model.update(u,y[k],i)
                        forced |= bool(model.needs_rebuild)
                if sequential and cfg.record_trace:
                    score = dict(loss=[float(a.last_loss) for a in models],
                                 var_gain=float(models[2].last_increment),
                                 tail_gain=float(models[2].last_tail_increment))
                if compare and spent<=lock and is_new:
                    basis_new += 1
                    delta += scores["spectral"]-scores["box"]
                if at_lock:
                    # Only the basis changes at the lock. Carry forward
                    # every bit scored by the deployed experts, including
                    # this last draw, before predicting under the new basis.
                    if delta > 0:
                        live = fits[basis][2]
                        basis = "spectral"
                        selected = fits[basis][2]
                        selected.experts = live.experts
                        selected.lambda_t = live.lambda_t
                        selected.deployed_loss_sum = live.deployed_loss_sum
                        selected.D_tail = live.D_tail
                    fits = {basis:fits[basis]}
            n[i] += 1
            diff = y-mean[i]
            mean[i] += diff/n[i]
            sse[i] += diff*(y-mean[i])
            violations[i] += y[2]>p.tau_e
            wall["online_update"] += perf_counter()-now

            if sequential and plan is not None:
                now = perf_counter()
                z = tables.partitions[j].bin(y)
                job["bins"].append(int(z))
                if copula is not None and not explore and len(job["bins"]) == 1:
                    fit_start = perf_counter()
                    copula.update(tables.copula_data, j, z)
                    copula_fit_sec += perf_counter()-fit_start
                if sign_active and len(job["bins"]) == 1:
                    center = tables.detail[0][j]
                    branch = int(y[1]/ref[1] > center[1])
                    job["first_sign"] = branch
                    stop_mask = plan.sign_masks[branch]
                support_failure = not np.isfinite(tables.log_P[j,state,z])
                state = tables.grid.CHILD[state,z]
                if support_failure or forced:
                    job.update(support_failure=bool(support_failure),rebuild_interrupt=forced)
                    forced = True
                    queue.clear()
                elif adaptive and len(job["bins"])<r and not stop_mask[state]:
                    queue.append(0)
                if not queue:
                    paid = spent-start_step+1
                    promised = len(job["bins"])
                    if not 1<=paid<=r<=capacity or tables.grid.t[state]>h:
                        raise RuntimeError("Episode crossed its reservation or an interruption")
                    job.update(committed=promised,delivered=paid,released=r-promised)
                    committed[promised] += 1
                    delivered[paid] += 1
                    release += r-promised
                    abandon += int(paid==1 and r>1)
                wall["allocation"] += perf_counter()-now
            if spent==t0:
                scale = np.maximum(mean[:m,:2].std(0),1e-4)/ref

            rebuild = forced or spent in (first_fit,t0,B) or at_lock or (
                spent>first_fit and not queue and (m>=1.25*last_m or spent-last_t>=45))
            if rebuild:
                now = perf_counter()
                U = p.normalize(X[:m])
                for bank in fits.values():
                    for k,model in enumerate(bank):
                        model.fit(U,n[:m],mean[:m,k],sse[:m,k],restart=at_lock,locked=spent>=lock,
                                  **({"events":violations[:m]} if k==2 else {}))
                selected_tail = fits[basis][2].active_tail
                lambdas.append(float(fits[basis][2].lambda_t))
                tail_switches += int(selected_tail!=deployed_tail)
                deployed_tail = selected_tail
                rebuilds += 1
                last_t,last_m = spent,m
                wall["rebuild"] += perf_counter()-now
            if spent<t0:
                continue
            models = fits[basis]
            if sequential and cfg.record_trace:
                post = _site_state(models,u,cfg.beta_risk,ref)
                item["draws"].append(dict(step=spent,pre=pre,post=post,score=score,x=x.tolist(),
                                          y=np.asarray(y).tolist(),rebuild=rebuild))
                if not queue:
                    item.update(committed_block=len(item["draws"]),delivered_block=spent-start_step+1,
                                post_pi=post["pi"])

            checkpoint = cfg.record_trace and spent in checkpoints
            if queue and not checkpoint:
                continue
            now = perf_counter()
            existing = predict_menu(models, ref)
            f, pi = existing[0], existing[3]
            wall["terminal" if spent == B else "candidate_pred"] += perf_counter() - now
            now = perf_counter()
            if spent == B or checkpoint:
                # Checkpoint reporting must leave future acquisition forecasts intact.
                safe_f, safe_pi = empirical_safeguard(
                    f, pi, mean[:m, :2]/ref, n[:m], violations[:m], scale, p.alpha)
                terminal = select(safe_f, safe_pi)
                idx = terminal.indices if len(terminal.indices) else np.array([safe_pi.argmax()])
                wall["terminal"] += perf_counter() - now
                if spent < B:
                    snapshots.append(dict(evals=spent, n_unique=m, n_seq_rep=spent - t0 - m + m0,
                                          n_eligible=len(terminal.eligible),
                                          n_admitted=len(terminal.indices),
                                          no_eligible_in_box=bool(terminal.no_eligible_in_box),
                                          recommended_x=X[idx]))
                    if queue:
                        continue
                else:
                    mark("retained", X[terminal.indices])
            now = perf_counter()
            report = terminal if spent == B else select(f, pi)
            admitted_levels.append([spent, X[report.indices, 0].tolist()])
            mark("eligible", X[report.eligible])
            mark("admitted", X[report.indices])
            if first_eligible is None and len(report.eligible):
                first_eligible = spent
            no_eligible_count += int(report.no_eligible_in_box)
            wall["terminal" if spent == B else "allocation"] += perf_counter() - now

            eligible = bool(len(report.eligible))
            entered += int(eligible and not was_eligible)
            exited += int(not eligible and was_eligible)
            was_eligible = eligible

        if (committed != delivered or sum(b*c for b, c in delivered.items())+n_audits != B-t0
                or release != sum(j["reserved"]-j["committed"] for j in jobs)
                or any(j["committed"] != j["delivered"] for j in jobs)):
            raise RuntimeError("Reservation, commitment or delivery mismatch")
        now = perf_counter()
        pass_prob = expected_oos_pass(models, p.normalize(X[idx]), p.alpha)
        wall["terminal"] += perf_counter()-now
        # Nested fit timers are removed from rebuild, leaving exclusive times.
        for name in ("kernel_opt", "var_fit", "tail_fit"):
            wall[name] = sum(model.timings[name] for model in all_models)
            wall["rebuild"] -= wall[name]
        elapsed = perf_counter() - start
        wall["other"] = elapsed - sum(wall.values())
        nr = B-t0-m+m0
        tail = models[2]

        def counts(attr):
            return [int(sum(getattr(a, attr) for a in all_models[k::3])) for k in range(3)]

        extra = dict(tau_eta3=float(tail.tau_eta), prequential_D_var3=float(tail.D),
                     prequential_D_tail=float(tail.D_tail), basis_locked=basis,
                     basis_lock_step=lock if compare else None, basis_new_sites_count=basis_new,
                     basis_delta_pred=float(delta), n_init_unique=m0, n_seq_rep=nr,
                     n_admitted=len(report.indices),
                     n_eligible=len(report.eligible), no_eligible_in_box=bool(report.no_eligible_in_box),
                     no_eligible_in_box_count=no_eligible_count, first_eligible_step=first_eligible,
                     entry_count=entered, exit_count=exited,
                     two_cover_gap=max(0., float(report.upper-report.lower)),
                     two_cover_gap_frechet=max(0., float(report.upper-report.robust_returned)),
                     two_cover_gap_frechet_opt=max(0., float(report.upper-report.robust_opt)),
                     lp_dual_gap_mean=float(np.mean(lp_gaps)) if lp_gaps else None,
                     lp_upper_gap_mean=float(np.mean(lp_gaps)) if lp_gaps else None,
                     global_lp_gap_mean=float(np.mean(global_gaps)) if global_gaps else None,
                     init_coords=X[:m0].tolist(), audit_events=audit_events,
                     admitted_levels_history=admitted_levels,
                     w_T_final=float(tail.lambda_t), w_T_history=list(tail.w_T_history),
                     expert_logloss_G=float(tail.expert_logloss_G),
                     expert_logloss_T=float(tail.expert_logloss_T),
                     expert_logloss_agg=float(tail.expert_logloss_agg),
                     copula_rho_final=float(copula.rho) if copula else 0.,
                     copula_logscore_gain=float(copula.logscore_gain) if copula else 0.,
                     copula_fit_sec=copula_fit_sec,  # included in allocation time
                     copula_fit_episodes=len(copula.history) if copula else 0,
                     price_residual_max=max((abs(j["price_residual"]) for j in jobs), default=0.),
                     dinkelbach_iters_mean=sum(j["dinkelbach_iters"] for j in jobs)/max(1, len(jobs)),
                     rate_mean=sum(j["rate"] for j in jobs)/max(1, len(jobs)),
                     scenario_stability=scenario_stability,
                     scenario_root_agreement=(sum(r["agree"] for r in scenario_stability)
                                              /len(scenario_stability) if scenario_stability else None),
                     expected_oos_pass_prob_mean=float(pass_prob.mean()),
                     expected_oos_pass_prob=pass_prob.tolist(),
                     n_init=t0, n_seq_explore=m-m0, screen_mode=cfg.screen_mode,
                     deployed_loss_sum=float(tail.deployed_loss_sum), null_var=float(tail.null_var),
                     unqualified_interior_count=sum(counts("unqualified_interior_count")),
                     selected_fit_nonconverged_count=sum(counts("selected_fit_nonconverged_count")),
                     fixed_fallback_count=sum(counts("fixed_fallback_count")),
                     linear_out_of_support_count=sum(counts("linear_out_of_support_count")),
                     admission_interval_count=sum(counts("admission_interval_count")),
                     admission_unresolved_count=sum(counts("admission_unresolved_count")),
                     omission_bound_mean=float(np.mean(omissions)) if omissions else None,
                     stopping_lp_gap_mean=float(np.mean(lp_gaps)) if adaptive and lp_gaps else None,
                     lambda_final=float(tail.lambda_t),lambda_history=lambdas,
                     det_obj_active=[bool(a.deterministic) for a in models[:2]],
                     episode_len_hist=dict(delivered),
                     support_failure_count=sum(j["support_failure"] for j in jobs),
                     rebuild_interrupt_count=sum(j["rebuild_interrupt"] for j in jobs),
                     H_horizon_mode=cfg.horizon_mode,anchor_mode=cfg.anchor_mode,
                     released_capacity_total=release, early_abandon_count=abandon,
                     per_decision=jobs, reserved_block_hist=dict(reserved),
                     committed_block_hist=dict(committed), delivered_block_hist=dict(delivered),
                     tail_switch_count=tail_switches, active_tail_final=bool(tail.active_tail),
                     link_sat_low_count=counts("link_sat_low_count"),
                     link_sat_high_count=counts("link_sat_high_count"), link_prox_count=counts("link_prox_count"),
                     trend_ntrend=[int(a.ntrend) for a in models],
                     trend_info_I_b=[a.trend_info_I_b for a in models],
                     trend_info_R_b=[float(a.trend_info_R_b) for a in models],
                     fit_nonconverged_count=sum(counts("fit_nonconverged_count")),
                     inference_exception_count=sum(counts("inference_exception_count")),
                     wall_breakdown=wall, n_rebuilds=rebuilds,
                     n_audits=n_audits, n_audit_repeats=audit_reps,
                     cpu=dict(model=platform.processor(),machine=platform.machine(),count=os.cpu_count()),
                     blas=[lib for lib in threadpool_info() if lib["user_api"]=="blas"],
                     python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                     ard_history=[model.ard_history for model in models],
                     first_by_level={k: a.tolist() for k, a in first.items()})
        if cfg.record_trace:
            extra["decision_trace"] = decisions
        return FHHetKGResult(B, elapsed, 1000*(elapsed - wall["simulation"])/max(1, B - t0),
                             X[idx], safe_pi[idx], m, t0, m - m0, nr, len(report.indices), basis,
                             float(delta), models, tail, snapshots, extra)
