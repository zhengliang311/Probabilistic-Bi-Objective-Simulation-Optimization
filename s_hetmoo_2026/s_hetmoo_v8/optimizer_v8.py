"""Paid RPR-HetKG search and isolated cache-only replay of the frozen parent."""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from functools import wraps
from math import isqrt
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.special import ndtri
from threadpoolctl import threadpool_limits

from s_hetmoo_v2 import optimizer_v2 as parent, woodbury_reml as reml
from s_hetmoo_v2.optimizer_v2 import Sobol, dct, idct, pareto_nondominated_mask
from s_hetmoo_v2.runner_v2 import _build_problem as build_problem
from s_hetmoo_v7_2.optimizer_v7_2 import empirical_safeguard
from . import surrogate_v8 as fast
from .surrogate_v8 import CachedWoodburyGP, CrossingTailModel, SECTPTailAdapter
from .pareto_dp_v8 import solve_robust_pareto_all_deletions
from .analytic_switch_v8 import (Menu, StripGain, markov_admission, T, T_upper,
                                 full_reoptimization_upper,
                                 insertion_endpoints, envelope_upper,
                                 updated_sd, score_menu_with_pruning)


DEV_SEEDS = [100, 101, 102, 103, 104]
ARMS = ("A00", "A10", "A01", "A11", "A11-Commit")
TIERS = ("1a_prefix_gain", "1b_prefix_pi", "2a_markov", "2b_poincare_T",
         "2c_poincare_convex", "3_exact_rho")
TIMERS = ("kernel_opt", "var_fit", "tail_fit", "recondition", "candidate_gen",
          "candidate_pred", "dp_all_del", "acquisition", "polish", "simulation",
          "terminal", "other")


def check_seed(seed):
    if (type(seed) is not int and not isinstance(seed, np.integer)) or seed not in DEV_SEEDS:
        raise ValueError("Only development seeds 100 through 104 are permitted")


class ExclusiveTimers:
    """Single-worker instrumentation. A nested scope suspends its caller."""
    def __init__(self):
        self.seconds = dict.fromkeys(TIMERS, 0.)
        self.calls = Counter()
        self.active = None
        self.since = perf_counter()

    def _enter(self, name):
        now = perf_counter()
        if self.active:
            self.seconds[self.active] += now - self.since
        self.active, self.since = name, now

    @contextmanager
    def scope(self, name):
        prev = self.active
        self._enter(name)
        self.calls[name] += 1
        try:
            yield
        finally:
            self._enter(prev)

    def timed(self, fn, name):
        @wraps(fn)
        def call(*args, **kwargs):
            with self.scope(name):
                return fn(*args, **kwargs)
        return call

    @contextmanager
    def profile(self):
        # Subdivide the parent's monolithic fit without changing its inputs.
        with ExitStack() as stack:
            for attr in ("_fit_kernel_reml", "_sobolev_spectral_lrt", "_fit_var_given_kernel"):
                scope = "var_fit" if attr == "_fit_var_given_kernel" else "kernel_opt"
                stack.enter_context(patch.object(reml, attr, self.timed(getattr(reml, attr), scope)))
                if attr != "_sobolev_spectral_lrt":
                    stack.enter_context(patch.object(fast, attr, self.timed(getattr(fast, attr), scope)))
            with self.scope("other"):
                yield


class CacheOnlyParentReplay(parent.SHetKGOptimizer):
    """All parent policy decisions, including legacy training-point jitter semantics."""
    def __init__(self, problem, total_budget=80, *, legacy_train_shortcut=True):
        super().__init__(problem, parent.SHetKGConfig(total_budget=total_budget), "ParentReplayCached")
        self.legacy = legacy_train_shortcut
        self.rebuilds = 0
        self.max_gap = 0.

    def _fit_surrogates(self, check_basis=False):
        super()._fit_surrogates(check_basis=check_basis)
        self.models = [CachedWoodburyGP(gp, legacy_train_shortcut=self.legacy) for gp in self.models]

    def _fast_recondition(self, refit_tail=False):
        _, u, n, y, ss = self._sync_arrays()
        for k, model in enumerate(self.models):
            prev = model.fallback_count
            model.recondition(u, n, y[:, k], ss[:, k])
            self.rebuilds += model.fallback_count - prev
            self.max_gap = max(self.max_gap, model.legacy_mean_gap)
        if refit_tail and len(u) >= 15:
            self.tail_model = parent.recondition_sectp_tail_model(
                self.tail_model, self.models[2], [np.asarray(a) for a in self._y3_draws],
                tau_e=self.problem.tau_e, alpha=self.problem.alpha)

    def run(self, seed):
        check_seed(seed)
        return super().run(int(seed))


class _Replay:
    """Compare actual arrays in memory, including both raw and polished candidate pools."""
    def __init__(self):
        self.events = []
        self.cursor = 0
        self.divergence = None
        self.rank_swaps = 0
        self.max_error = {"opening_scores": 0., "repeat_scores": 0.}
        self.score_divergence = None

    def record(self, cached, step, kind, data):
        if self.divergence:
            return
        if not cached:
            self.events.append((step, kind, np.array(data, copy=True)))
            return
        if self.cursor >= len(self.events):
            self.divergence = dict(step=step, field=kind, reason="extra event")
            return
        t, key, base = self.events[self.cursor]
        self.cursor += 1
        if (t, key, base.shape) != (step, kind, np.shape(data)):
            self.divergence = dict(step=step, field=kind, reason="different schedule or shape")
        elif kind in self.max_error:
            error = float(np.max(np.abs(base - data), initial=0.))
            self.max_error[kind] = max(error, self.max_error[kind])
            if error > 1.e-9 and self.score_divergence is None:
                self.score_divergence = dict(step=step, field=kind, reason="score error exceeds 1e-9",
                                             error=error)
            if kind == "repeat_scores":
                return
            data = np.asarray(data)
            rank = np.argsort(base)[::-1]
            changes = np.diff(data[rank]) > 0.
            self.rank_swaps += int(changes.sum())
            if np.any(np.diff(data[rank]) > 1e-9):
                self.divergence = dict(step=step, field=kind, reason="rank reversal beyond tolerance")
        elif not np.array_equal(base, data):
            self.divergence = dict(step=step, field=kind, reason="unequal values")

    def summary(self, budget):
        if not self.divergence and self.cursor != len(self.events):
            self.divergence = dict(step=budget, reason="missing event")
        discrete = self.divergence is None
        numerical = (self.cursor == len(self.events) and
                     all(error <= 1.e-9 for error in self.max_error.values()))
        return dict(identical=discrete and numerical, discrete_identical=discrete,
                    numerically_equivalent=numerical,
                    first_divergence=self.score_divergence or self.divergence,
                    events_compared=self.cursor, rank_inversions=self.rank_swaps,
                    max_opening_score_error=self.max_error["opening_scores"],
                    max_repeat_score_error=self.max_error["repeat_scores"])


def _profile_parent(opt, seed, replay, cached):
    clock = ExclusiveTimers()
    step = 0

    def record(kind, data):
        replay.record(cached, step, kind, data)

    simulate = opt.problem.simulate
    fit = opt._fit_surrogates
    score = opt._score_explore_candidates
    repeat = parent.compute_kg_rep
    polish = opt._polish_top_candidates
    generate = opt._generate_candidates
    parent_numpy = parent.np

    class ReplayNumpy:
        """Observe argmax in the frozen optimizer without patching NumPy globally."""
        def __getattr__(self, name):
            return getattr(parent_numpy, name)

        def argmax(self, values, *args, **kwargs):
            self.last_argmax_input = values
            return parent_numpy.argmax(values, *args, **kwargs)

    observed = ReplayNumpy()

    def draw(x, rng):
        nonlocal step
        record("action", x)
        with clock.scope("simulation"):
            y = simulate(x, rng)
        record("observation", y)
        step += 1
        return y

    def refit(check_basis=False):
        with clock.scope("terminal" if step == opt.cfg.total_budget else "recondition"):
            fit(check_basis=check_basis)
            record("refit", (check_basis, opt.active_basis))

    def pool(x, pred, ids, rng):
        # During discovery the last argmax before candidate generation uses
        # the masked inline EFI vector, bypassing compute_kg_rep.
        if (opt.cfg.allow_replication and not opt.cfg.fixed_stage_mode and
                len(ids) == 0 and np.max(pred["p_feas"]) < .50):
            record("repeat_scores", observed.last_argmax_input)
        record("report_ids", ids)
        return generate(x, pred, ids, rng)

    def prices(x, *args):
        record("candidates", x)
        values = score(x, *args)
        record("opening_scores", values)
        return values

    def repeat_prices(*args, **kwargs):
        values = repeat(*args, **kwargs)
        record("repeat_scores", values)
        return values

    def origins(x, *args):
        record("polish_origins", x)
        return polish(x, *args)

    with ExitStack() as hooks:
        for obj, field, fn in (
            (parent, "np", observed),
            (opt.problem, "simulate", draw), (opt, "_fit_surrogates", refit),
            (opt, "_generate_candidates", clock.timed(pool, "candidate_gen")),
            (opt, "_score_explore_candidates", clock.timed(prices, "acquisition")),
            (parent, "compute_kg_rep", clock.timed(repeat_prices, "acquisition")),
            (opt, "_polish_top_candidates", clock.timed(origins, "polish")),
        ):
            hooks.enter_context(patch.object(obj, field, fn))
        for obj, field, name in (
            (opt, "_predict_all", "candidate_pred"), (opt, "_fast_recondition", "recondition"),
            (opt, "_recommend_current_frontier", "terminal"),
            (parent, "compute_exclusive_and_marginal_hv", "acquisition"),
            (parent, "select_bayes_optimal_frontier", "acquisition"),
            (parent, "fit_sectp_tail_model", "tail_fit"),
            (parent, "recondition_sectp_tail_model", "tail_fit"),
        ):
            hooks.enter_context(patch.object(obj, field, clock.timed(getattr(obj, field), name)))
        with clock.profile():
            result = opt.run(seed)
        record("terminal", result.recommended_x)
    return dict(total_sec=sum(clock.seconds.values()), exclusive_sec=clock.seconds,
                calls=dict(clock.calls), n_unique=result.n_unique_designs, total_evals=result.total_evals,
                n_seq_rep=result.n_seq_replicate, basis=result.selected_basis,
                n_rec=len(result.recommended_x))


def parent_equivalence(problem, budget=80, seed=100):
    check_seed(seed)
    replay = _Replay()
    with threadpool_limits(1, user_api="blas"):
        parent_opt = parent.SHetKGOptimizer(problem, parent.SHetKGConfig(total_budget=budget))
        original = _profile_parent(parent_opt, seed, replay, False)
        opt = CacheOnlyParentReplay(problem, budget)
        cached = _profile_parent(opt, seed, replay, True)
    return dict(**replay.summary(budget), legacy_mean_gap=opt.max_gap,
                rebuilds=opt.rebuilds, parent_sec=original["total_sec"], cached_sec=cached["total_sec"],
                parent=original, cached=cached)


@dataclass
class DecisionState:
    spent: int
    x: np.ndarray
    f: np.ndarray
    v: np.ndarray
    noise: np.ndarray
    p: np.ndarray
    solution: object
    pred: dict
    horizons: tuple
    proposals: np.ndarray | None = None
    polish: np.ndarray | None = None
    menu: Menu | None = None
    winner: int | None = None
    score: float | None = None
    origins: list | None = None
    tier_pruned: tuple = ()


@dataclass
class RPRResult:
    method_name: str
    problem_name: str
    seed: int
    total_budget: int
    total_evals: int
    wall_time_sec: float
    recommended_x: np.ndarray
    recommended_pi: np.ndarray
    n_unique_designs: int
    n_init_evals: int
    n_seq_explore: int
    n_seq_replicate: int
    selected_basis: str
    models: list
    tail_model: object
    trace: list
    extra: dict


def _menu(ids, means, var, noise, p, rho, horizons):
    b = np.tile(horizons, len(ids))
    rows = np.repeat(np.arange(len(ids)), len(horizons))
    return Menu(ids[rows], means[rows], updated_sd(var[rows], noise[rows], b[:, None]),
                p[rows], np.column_stack([rho(j) for j in horizons]).ravel(), b)


def _join(menus):
    return Menu(*(np.concatenate([getattr(m, field) for m in menus])
                  for field in ("site_ids", "means", "sds", "admission", "rho", "b")))


class RPRHetKGOptimizer(parent.SHetKGOptimizer):
    """Shared fixed-reference policy. The parent supplies design and search geometry."""
    def __init__(self, problem, arm="A11", total_budget=800, *, trace_checkpoints=(), on_decision=None):
        if arm not in (*ARMS, "ParentReplayCached"):
            raise ValueError(arm)
        if total_budget < 12:
            raise ValueError("Six distinct pure-error pairs need at least 12 calls")
        super().__init__(problem, parent.SHetKGConfig(total_budget=total_budget), arm)
        self.ref = np.array(problem.hv_ref, float)
        if np.any(self.ref <= 0):
            raise ValueError("The fixed scale must be positive")
        self.scalar = arm in ("A00", "A10")
        self.tail_model = (SECTPTailAdapter if arm in ("A00", "A01") else CrossingTailModel)(
            problem.tau_e, problem.alpha)
        self.clock = ExclusiveTimers()
        self.on_decision = on_decision
        self.checkpoints = set(trace_checkpoints)
        self.refits = []
        self.tail_fits = []
        self.fallbacks = []
        self.max_gap = 0.
        self.violations = Counter()
        self.prequential = []
        self._state = None

    def _fit(self, spent, full, check_basis=False, refit_tail=True):
        _, u, n, y, ss = self._sync_arrays()
        self.deterministic = np.all(ss[:, :2] == 0., axis=0) & (n.sum() > len(n))
        with self.clock.scope("recondition"):
            if full:
                compete = check_basis and self.problem.dim >= 8
                if compete:
                    self.active_basis, fitted, self.basis_delta_ev = fast.select_basis_by_reml_evidence(
                        u, n, y, ss, use_heteroscedastic=True, allow_spectral=True,
                        bayes_factor_nats=2., warm_states=self._warm_states,
                        sobolev_eval_count=self._n_sobol_init if self._n_sobol_init >= 18 else None)
                else:
                    warm = self._warm_states.get(self.active_basis)
                    fitted = [fast.fit_woodbury_reml_model(
                        u, n, y[:, k], ss[:, k], basis_type=self.active_basis,
                        warm_state=warm[k] if warm else None, c_kappa_cap=4.5 if k < 2 else 2.)
                        for k in range(3)]
                self._save_warm(self.active_basis, fitted)
                self.models = [CachedWoodburyGP(gp, need_var_cov=(k == 2))
                               for k, gp in enumerate(fitted)]
                self.refits.append(dict(spent=spent, basis=self.active_basis, compete=compete,
                                        unique=len(u), delta=float(self.basis_delta_ev)))
            else:
                for k, gp in enumerate(self.models):
                    old = gp.fallback_count
                    gp.recondition(u, n, y[:, k], ss[:, k])
                    if gp.fallback_count != old:
                        self.fallbacks.append(dict(spent=spent, response=k, basis=self.active_basis,
                                                   reason=gp.fallback_reason))
            self.max_gap = max(self.max_gap, *(gp.legacy_mean_gap for gp in self.models))
        with self.clock.scope("tail_fit"):
            self.tail_model.fit(self.models[2], self._y3_draws, refit=full, refit_tail=refit_tail)
            if isinstance(self.tail_model, CrossingTailModel):
                self.tail_fits.append(dict(spent=spent, basis=self.active_basis,
                                           first_converged=self.tail_model.first_fit_success,
                                           first_message=self.tail_model.first_fit_message,
                                           first_iterations=self.tail_model.first_fit_iterations,
                                           converged=self.tail_model.fit_success,
                                           message=self.tail_model.fit_message,
                                           iterations=self.tail_model.fit_iterations,
                                           gradient=self.tail_model.fit_gradient))

    def _paid(self, spent, horizons=()):
        with self.clock.scope("candidate_pred"):
            x, u, n, y, _ = self._sync_arrays()
            f, v, noise = (np.column_stack(z) for z in zip(*(
                model.train_posteriors_and_lodo() for model in self.models[:2])))
            # A channel is treated as noiseless only while all observed pairs agree.
            det = self.deterministic
            f[:, det], v[:, det], noise[:, det] = y[:, :2][:, det], 0., 0.
            tail = self.tail_model.predict(u, is_train=True, second=False)
            f, p = empirical_safeguard(f, tail.pi, y[:, :2], n,
                                       [self.violations[i] for i in range(len(n))],
                                       self.ref, self.problem.alpha)
            pred = dict(mu1=f[:, 0].copy(), mu2=f[:, 1].copy(), m_zeta=tail.m_zeta, tail=tail)
            f /= self.ref
        with self.clock.scope("dp_all_del"):
            sol = solve_robust_pareto_all_deletions(f, p)
        return DecisionState(spent, x, f, v / self.ref**2, noise / self.ref**2, p, sol, pred, horizons)

    def _generate_candidates(
        self,
        X_obs: np.ndarray,
        tr_pred: dict[str, np.ndarray],
        admitted_idx: np.ndarray,
        rng: np.random.Generator,
    ) -> np.ndarray:
        """v2 generator with the same draws and ordering, converting keys once."""
        d = self.problem.dim
        n_tot = self.cfg.n_candidates
        lo = self.problem.x_lower.astype(int)
        hi = self.problem.x_upper.astype(int)
        span = np.maximum(hi - lo, 1)

        # Combine ARD inverse lengthscales across all 3 responses to weight active coordinates/modes
        phi_comb = np.mean([np.exp(m.log_phi) for m in self.models], axis=0)
        w_active = np.sqrt(np.maximum(phi_comb, 1e-4))
        w_prob = w_active / max(float(np.sum(w_active)), 1e-12)
        # Blend 70% ARD-weighted + 30% uniform so inactive coordinates never freeze completely
        w_prob = 0.70 * w_prob + 0.30 / float(d)

        # Anchor parents: admitted frontier + top feasibility/near-frontier points
        if len(admitted_idx) > 0:
            parents = list(admitted_idx)
        else:
            parents = []
        # Add top feasible-most / lowest m_zeta designs so feasibility discovery is razor sharp
        top_feas = np.argsort(tr_pred["m_zeta"])[: min(10, len(X_obs))]
        for idx in top_feas:
            if int(idx) not in parents:
                parents.append(int(idx))
        # Also include top non-dominated observed designs ignoring feasibility (uncertified potential!)
        f12_tr = np.column_stack([tr_pred["mu1"], tr_pred["mu2"]])
        nd_all = np.where(pareto_nondominated_mask(f12_tr))[0]
        for idx in nd_all[: min(10, len(nd_all))]:
            if int(idx) not in parents:
                parents.append(int(idx))
        parents_arr = np.asarray(parents, dtype=int)
        X_par = X_obs[parents_arr]
        U_par = self.problem.normalize(X_par)

        parts: list[np.ndarray] = []

        # 1) Global Sobol candidates (~20%)
        n_glob = int(0.20 * n_tot)
        sob = Sobol(d=d, scramble=True, seed=int(rng.integers(1, 2**30)))
        pow2_g = int(np.ceil(np.log2(max(n_glob, 2))))
        parts.append(self.problem.denormalize_to_int(sob.random_base2(pow2_g)[:n_glob]))

        # 1b) Global ARD-active coordinate/mode slice jumps (~15%) — 100% vectorized!
        n_slice = int(0.15 * n_tot)
        par_sl = rng.integers(0, len(X_par), size=n_slice)
        # Vectorized Gumbel-top-k weighted sampling (zero Python loop!)
        log_w = np.log(np.maximum(w_prob, 1e-12))[None, :]
        gumbel_sl = -np.log(-np.log(np.clip(rng.random((n_slice, d)), 1e-12, 1.0 - 1e-12))) + log_w
        ranks_sl = np.argsort(-gumbel_sl, axis=1)
        k_sl = rng.integers(1, min(3, d) + 1, size=n_slice)
        mask_sl = np.zeros((n_slice, d), dtype=bool)
        row_idx_sl = np.arange(n_slice)
        mask_sl[row_idx_sl, ranks_sl[:, 0]] = True
        if d >= 2:
            two_m = k_sl >= 2
            mask_sl[row_idx_sl[two_m], ranks_sl[two_m, 1]] = True

        if self.active_basis == "spectral":
            Z_par = dct(U_par - 0.5, type=2, norm="ortho", axis=1)
            Z_sl = np.where(mask_sl, rng.uniform(-1.5, 1.5, size=(n_slice, d)), Z_par[par_sl])
            U_sl = np.clip(idct(Z_sl, type=2, norm="ortho", axis=1) + 0.5, 0.0, 1.0)
            parts.append(self.problem.denormalize_to_int(U_sl))
        else:
            rand_full = lo[None, :] + np.floor(rng.random((n_slice, d)) * (span[None, :] + 1)).astype(int)
            rand_full = np.minimum(rand_full, hi[None, :])
            X_sl = np.where(mask_sl, rand_full, X_par[par_sl])
            parts.append(X_sl)

        # 2) Multi-scale local perturbations around Pareto & near-feasible parents (~50%) — 100% vectorized!
        n_local = int(0.50 * n_tot)
        par_pick = rng.integers(0, len(X_par), size=n_local)
        if self.active_basis == "spectral":
            Z_par = dct(U_par - 0.5, type=2, norm="ortho", axis=1)
            # Bernoulli inclusion mask proportional to ARD weights (expected 1..6 modes mutated)
            n_exp = rng.uniform(1.0, float(min(6, d)), size=(n_local, 1))
            p_inc = np.clip(w_prob[None, :] * n_exp, 0.0, 0.95)
            mut_mask = rng.random((n_local, d)) < p_inc
            # Guarantee at least 1 mutated mode per candidate
            empty_m = ~np.any(mut_mask, axis=1)
            if np.any(empty_m):
                j_fb = rng.choice(d, size=int(np.sum(empty_m)), p=w_prob)
                mut_mask[empty_m, j_fb] = True
            scales = rng.choice([0.08, 0.20, 0.45], size=(n_local, 1))
            Z_cand = Z_par[par_pick] + np.where(mut_mask, rng.normal(0.0, 1.0, size=(n_local, d)) * scales, 0.0)
            U_cand = np.clip(idct(Z_cand, type=2, norm="ortho", axis=1) + 0.5, 0.0, 1.0)
            parts.append(self.problem.denormalize_to_int(U_cand))
        else:
            n_sparse_loc = int(0.70 * n_local)
            n_dense_loc = n_local - n_sparse_loc
            # 2a) ARD-weighted sparse coordinate mutations
            par_sp = par_pick[:n_sparse_loc]
            n_exp = rng.choice([1.0, 2.0, 3.0, float(min(6, d))], size=(n_sparse_loc, 1), p=[0.35, 0.30, 0.20, 0.15])
            p_inc = np.clip(w_prob[None, :] * n_exp, 0.0, 0.95)
            mut_mask = rng.random((n_sparse_loc, d)) < p_inc
            empty_m = ~np.any(mut_mask, axis=1)
            if np.any(empty_m):
                j_fb = rng.choice(d, size=int(np.sum(empty_m)), p=w_prob)
                mut_mask[empty_m, j_fb] = True
            rad_fracs = rng.choice([0.12, 0.25, 0.50], size=(n_sparse_loc, 1), p=[0.45, 0.35, 0.20])
            step_scale = np.maximum(1.0, rad_fracs * span[None, :])
            delta = np.rint(rng.normal(0.0, step_scale)).astype(int)
            delta = np.where((delta == 0) & mut_mask, rng.choice([-1, 1], size=(n_sparse_loc, d)), delta)
            X_loc_sp = np.clip(X_par[par_sp] + np.where(mut_mask, delta, 0), lo[None, :], hi[None, :])
            parts.append(X_loc_sp)

            # 2b) Permutation-invariant full-d oblique trust-region & collective-shift moves
            if n_dense_loc > 0:
                par_dn = par_pick[n_sparse_loc:]
                tr_rad = rng.choice([0.08, 0.18, 0.32], size=(n_dense_loc, 1), p=[0.45, 0.35, 0.20])
                col_scale = np.maximum(0.6, tr_rad * span[None, :])
                # Blend oblique isotropic noise + collective level shift (100% permutation-invariant!)
                shift_mask = (rng.random((n_dense_loc, 1)) < 0.35).astype(float)
                common_shift = shift_mask * rng.choice([-2.0, -1.0, 1.0, 2.0], size=(n_dense_loc, 1))
                delta_dn = np.rint(rng.normal(0.0, col_scale) + common_shift).astype(int)
                X_loc_dn = np.clip(X_par[par_dn] + delta_dn, lo[None, :], hi[None, :])
                parts.append(X_loc_dn)

        # 3) Recombination / crossover between parent pairs (~15%) — 100% vectorized!
        n_cross = max(n_tot - n_glob - n_slice - n_local, 0)
        if len(X_par) >= 2 and n_cross > 0:
            p1 = rng.integers(0, len(X_par), size=n_cross)
            p2 = rng.integers(0, len(X_par), size=n_cross)
            if self.active_basis == "spectral":
                Z_par = dct(U_par - 0.5, type=2, norm="ortho", axis=1)
                w_mix = rng.uniform(-0.15, 1.15, size=(n_cross, 1))
                Z_mix = w_mix * Z_par[p1] + (1.0 - w_mix) * Z_par[p2]
                Z_mix += rng.normal(0.0, 0.05, size=Z_mix.shape) * (w_prob[None, :] * d)
                U_mix = np.clip(idct(Z_mix, type=2, norm="ortho", axis=1) + 0.5, 0.0, 1.0)
                parts.append(self.problem.denormalize_to_int(U_mix))
            else:
                mask = rng.random((n_cross, d)) < 0.5
                X_mix = np.where(mask, X_par[p1], X_par[p2])
                j_mut = rng.choice(d, size=n_cross, p=w_prob)
                d_mut = rng.choice([-1, 0, 1], size=n_cross)
                r_c = np.arange(n_cross)
                X_mix[r_c, j_mut] = np.clip(X_mix[r_c, j_mut] + d_mut, lo[j_mut], hi[j_mut])
                parts.append(X_mix)

        proposals = np.vstack(parts)
        self._n_generated = len(proposals)
        X_cand = np.unique(proposals, axis=0)
        # Keep only unobserved designs for KG_exp
        seen = self._key_to_idx
        keep = [i for i, row in enumerate(X_cand.tolist()) if tuple(row) not in seen]
        if not keep:
            # Fallback random discrete draws
            fallback = np.column_stack([rng.integers(lo[j], hi[j] + 1, size=64) for j in range(d)])
            return fallback
        return X_cand[keep]

    def _objectives(self, u, prefix=False, *, Z=None, cache=None, linear=()):
        if Z is None:
            Z = reml.transform_basis(u, self.active_basis)
        pairs = [g.predict_z(Z, 64 if prefix else None, cache, linear=linear)
                 for g in self.models[:2]]
        f, v = (np.column_stack(z) for z in zip(*pairs))
        noise = np.column_stack([np.exp(g.log_var_z(Z, variance=False)) for g in self.models[:2]])
        noise[:, self.deterministic] = 0.
        return f / self.ref, v / self.ref**2, noise / self.ref**2

    def menu_for(self, state, x_new, *, include_paid=True):
        """Unscreened same-state pricing, also used for offline diagnostics."""
        m = len(state.p)
        menus = []
        if include_paid:
            t = state.pred["tail"]
            t = self.tail_model.from_fields(t.pi, t.fields, second=True, active_only=True)
            menus.append(_menu(np.arange(m), state.f, state.v, state.noise,
                               state.p, t.rho, state.horizons))
        if len(x_new):
            u = self.problem.normalize(x_new)
            Z = reml.transform_basis(u, self.active_basis)
            linear = self.models[0].linear_terms(Z)
            f, v, noise = self._objectives(u, Z=Z, linear=linear)
            t = self.tail_model.predict(u, Z=Z, linear=linear)
            menus.append(_menu(m + np.arange(len(u)), f, v, noise, t.pi, t.rho, state.horizons))
        return _join(menus)

    def _price(self, s, menu, k=3, floor=-np.inf, endpoints=None, q=None):
        with self.clock.scope("acquisition"):
            return score_menu_with_pruning(s.f, s.p, s.solution, menu, top_k=k,
                                           scalar=self.scalar, endpoints=endpoints, floor=floor, q=q)

    def _score_explore_candidates(self, X_cand, *args):
        # Called by the unmodified v2 coordinate / spectral polish generator.
        s = self._state
        s.polish = X_cand
        groups, n1, n2, upper, full = self._screen(s, X_cand, polish=True)
        self._polish_counts = n1, n2, upper, full
        self._polished = groups[0] if groups else None
        scores = np.full(len(X_cand), -np.inf)
        if groups:
            menu, result = self._polished
            loc = menu.site_ids - len(s.p) - len(s.proposals)
            np.fmax.at(scores, loc, result.scores)
        return scores

    @staticmethod
    def _key(menu, result, row, *, explore_from=None):
        score = float(result.scores[row])
        log, tie = float(result.log_scores[row]), float(result.tie_ei[row])
        site = int(menu.site_ids[row])
        # A batch containing only repeats must not win an all-degenerate
        # empty-front tie against a separately screened opening batch.
        explore = (explore_from is not None and site >= explore_from and
                   score == 0. and log == -np.inf and tie == 0.)
        return score, log, tie, explore, -site, -int(menu.b[row])

    def _screen(self, s, pool, *, polish=False):
        """Screen sites before exact moments, then individual site/horizon rows.

        The best exact score is a floor for repeats. Only the third distinct
        raw opening can set the opening floor. Both retain all numeric ties,
        including zeros ordered by log score or the auxiliary EI.
        """
        m, h = len(s.x), np.asarray(s.horizons)
        nh = len(h)
        front = s.solution.indices
        gain = StripGain(s.f[front], s.p[front])
        model = self.tail_model
        offset = m + len(s.proposals) if polish else m
        cache = []
        counts = [0] * 5
        rejected_max = -np.inf

        def keep(upper, floor, tier, multiplicity=1):
            nonlocal rejected_max
            dropped = upper + 1.e-12 < floor - 1.e-12
            if dropped.any():
                counts[tier] += int(dropped.sum()) * multiplicity
                rejected_max = max(rejected_max, float(upper[dropped].max()))
            return np.flatnonzero(~dropped)

        def admission_bound(pi):
            # Below c the rank cutoff increases with rho up to the binary
            # endpoint T=pi. At and above c retain the closed atom at rho=0.
            return np.where(pi < .75, pi, markov_admission(pi))

        def variance(rows):
            return np.column_stack([gp.finish_variance(saved, rows)
                                    for gp, saved in zip(self.models, cache)]) / self.ref**2

        def moments(pi, fields, rows, upper):
            return model.from_fields(pi[rows], tuple(a[rows] for a in fields),
                                     second=True, active_only=True, cache=upper.nodes, rows=rows)

        with self.clock.scope("candidate_pred"):
            u = self.problem.normalize(pool)
            Z = reml.transform_basis(u, self.active_basis)
            linear = self.models[0].linear_terms(Z)
            f, v, noise = self._objectives(u, prefix=True, Z=Z, cache=cache, linear=linear)
        with self.clock.scope("acquisition"):
            sd1 = updated_sd(v[:, None], noise[:, None], h[:, None])
            # Full reoptimization has no strip or incumbent-path restriction.
            # Until admission is bounded, even tier-1a rejects retain T <= 1.
            admit = np.ones((len(pool) if polish else m + len(pool), nh))
            opening_admit = admit if polish else admit[m:]
        if polish:
            # No polish site can become a new origin. All compete directly
            # against the best paid or raw action, including numerical ties.
            best = threshold = self._best_raw
            groups = []
            rest = np.arange(len(pool))
        else:
            with self.clock.scope("candidate_pred"):
                paid = s.pred["tail"]
                paid_ub = model.poincare_bounds(paid.pi, paid.fields, cache=paid.nodes)
            with self.clock.scope("acquisition"):
                # Each updated SD increases with v. The separate convexity
                # arguments for the strip bounds imply monotonicity of each
                # expected bound, hence also of their minimum.
                bounds = (gain.prefix_max(f, sd1, h) if gain.coarse is None else
                          gain.coarse_bound(f, sd1[:, -1], 0.) / h[0])
                order = np.argsort(-bounds, kind="stable")
                first = np.sort(order[:16])
                # Incumbents need the reduced front and their own deletion value.
                # Price these exactly to seed the repeat floor. For an empty front
                # seed by the Poincare upper bound instead.
                paid_sd = updated_sd(s.v[:, None], s.noise[:, None], h[:, None])
                admit[:m] = admission_bound(s.p)[:, None]
                if len(front):
                    seed = front
                else:
                    scale = np.zeros_like(paid_sd) if self.scalar else paid_sd
                    area = gain.horizons(s.f, scale)
                    rho = paid_ub.rho(h[:, None]).T
                    priority = (T_upper(s.p[:, None], rho) * area / h).max(axis=1)
                    seed = np.argsort(-priority, kind="stable")[:16]
            with self.clock.scope("candidate_pred"):
                t = model.predict(u[first], Z=Z[first], linear=tuple(a[first] for a in linear))
                repeat = moments(paid.pi, paid.fields, seed, paid_ub)
                menu0 = _join([_menu(seed, s.f[seed], s.v[seed], s.noise[seed], s.p[seed], repeat.rho, h),
                               _menu(m + first, f[first], variance(first), noise[first], t.pi, t.rho, h)])
                sd1[first] = menu0.sds[len(seed)*nh:].reshape(-1, nh, 2)
            initial = self._price(s, menu0)
            groups = [(menu0, initial)]
            best = initial.scores[initial.winner]
            leaders = initial.scores[initial.top_openings]
            threshold = leaders[-1] if len(leaders) == 3 else -np.inf

            rest = order[len(first):]

        def price_rows(ids, means, sd, pi, fields, bounds_pred, i, j, area, *, repeats=False):
            """i,j map surviving rows to their site and horizon within this block."""
            nonlocal best, threshold, leaders
            with self.clock.scope("acquisition"):
                floor = best if repeats else threshold
                p = s.p if repeats else pi
                q = ndtri(p)
                rho = bounds_pred.rho(h[:, None]).T
                if area is not None:
                    upper = T_upper(p[i], rho[i, j], q=q[i]) * area[i, j] / h[j]
                    loc = keep(upper, floor, 3)
                    if not len(loc):
                        return
                    i, j = i[loc], j[loc]
                q = q[i]
                approx = Menu(ids[i], means[i], sd[i, j], p[i], rho[i, j], h[j])
                ends = insertion_endpoints(s.f, s.p, s.solution, approx, scalar=self.scalar, split=True)
                upper = envelope_upper(s.f, s.p, s.solution, approx, ends,
                                       scalar=self.scalar, floor=floor, q=q)
                # Keep all horizons for one site in the same batch. A site
                # contributes at most one distinct origin across all batches.
                priority = np.full(len(ids), -np.inf)
                np.maximum.at(priority, i, upper)
                pending = np.flatnonzero(priority > -np.inf)
                pending = pending[np.argsort(-priority[pending], kind="stable")]
                # Arrange rows by site priority once so each batch is a slice.
                rank = np.empty(len(ids), int)
                rank[pending] = np.arange(len(pending))
                order = np.argsort(rank[i], kind="stable")
                stop = np.cumsum(np.bincount(rank[i]))
                offset = 0
                size = len(pending) if polish else 32
            while len(pending):
                with self.clock.scope("acquisition"):
                    floor = best if repeats else threshold
                    # The leading site's best bound covers the remaining rows.
                    if priority[pending[0]] + 1.e-12 < floor - 1.e-12:
                        keep(upper[order[offset:]], floor, 4)
                        break
                    last = stop[rank[pending[min(size, len(pending))-1]]]
                    rows = order[offset:last]
                    offset, pending, size = last, pending[size:], 64
                    rows = rows[keep(upper[rows], floor, 4)]
                    sites, inverse = np.unique(i[rows], return_inverse=True)
                with self.clock.scope("candidate_pred"):
                    t = moments(pi, fields, sites, bounds_pred)
                    exact_rho = t.rho(h[:, None]).T
                    menu = Menu(approx.site_ids[rows], approx.means[rows], approx.sds[rows],
                                approx.admission[rows], exact_rho[inverse, j[rows]], approx.b[rows])
                result = self._price(s, menu, k=0 if repeats or polish else 3, floor=floor,
                                     endpoints=tuple(a[rows] for a in ends), q=q[rows])
                groups.append((menu, result))
                best = max(best, result.scores[result.winner])
                if not (repeats or polish):
                    leaders = np.sort(np.concatenate((leaders, result.scores[result.top_openings])))[-3:]
                    if len(leaders) == 3:
                        threshold = leaders[0]

        with self.clock.scope("acquisition"):
            if polish:
                bounds = gain.prefix_max(f, sd1, h, threshold)
            elif gain.coarse is not None:
                # The coarse ordering only seeds the first exact cutoff.
                bounds[rest] = gain.prefix_max(f[rest], sd1[rest], h, threshold)
            raw = np.sort(rest[keep(bounds[rest], threshold, 0, nh)])
        if len(raw):
            with self.clock.scope("candidate_pred"):
                pi_ub, saved = model.prefix_admission(u[raw], Z[raw], prefix_r=64,
                                                      linear=tuple(a[raw] for a in linear))
                del linear
            with self.clock.scope("acquisition"):
                cap = admission_bound(pi_ub)
                opening_admit[raw] = cap[:, None]
                bound1b = cap * bounds[raw]
                pending = np.argsort(-bound1b, kind="stable")
            # Revisit the prefix cutoff after an initial block. A poor seed
            # (e.g. low-cost, infeasible ED designs) need not force full solves.
            block = len(pending) if polish else (32 if threshold <= 1.e-12 else 256)
            while len(pending):
                with self.clock.scope("acquisition"):
                    pending = pending[keep(bound1b[pending], threshold, 1, nh)]
                    if not len(pending):
                        break
                    take, pending = pending[:block], pending[block:]
                    block = min(256, 2*block)
                    rows = raw[take]
                with self.clock.scope("candidate_pred"):
                    pi, fields = model.finish_admission(saved, take)
                    v2 = variance(rows)
                with self.clock.scope("acquisition"):
                    sd = updated_sd(v2[:, None], noise[rows, None], h[:, None])
                    areas = gain.horizons(f[rows], sd, floor=threshold*h)
                    cap = admission_bound(pi)[:, None]
                    opening_admit[rows] = cap
                    sd1[rows] = sd
                    upper = cap*areas/h
                    valid = keep(upper.ravel(), threshold, 2)
                    if not len(valid):
                        continue
                    sites, i = np.unique(valid // nh, return_inverse=True)
                    fields = tuple(a[sites] for a in fields)
                    pi = pi[sites]
                with self.clock.scope("candidate_pred"):
                    pred = model.poincare_bounds(pi, fields)
                price_rows(offset + rows[sites], f[rows[sites]], sd[sites], pi, fields,
                           pred, i, valid % nh, areas[sites])

        with self.clock.scope("acquisition"):
            # The remaining paid sites are nonincumbents, hence d_j=V.
            # Scalar repeats use deterministic marginal area and a put above c.
            others = () if polish else np.setdiff1d(np.arange(m), seed, assume_unique=True)
            if len(others):
                i = np.repeat(others, nh)
                j = np.tile(np.arange(nh), len(others))
                areas = None
                if not self.scalar:
                    areas = np.empty((m, nh))
                    areas[others] = gain.horizons(s.f[others], paid_sd[others], floor=best*h)
                price_rows(np.arange(m), s.f, paid_sd, paid.pi, paid.fields, paid_ub,
                           i, j, areas, repeats=True)

            # Use exact T for every menu row, including final-stage rejects.
            # Earlier rejects keep their last safe admission and SD bounds.
            if groups:
                ids, b, pi, rho = (np.concatenate([getattr(a, key) for a, _ in groups])
                                   for key in ("site_ids", "b", "admission", "rho"))
                admit[ids - (offset if polish else 0), np.searchsorted(h, b)] = T(pi, rho, .75)
            full = full_reoptimization_upper(f, sd1, h, opening_admit)
            if polish:
                s.tier_pruned = tuple(a+b for a, b in zip(s.tier_pruned, counts))
            else:
                gap = (s.solution.deletion_values - s.solution.lower)[:, None]
                full = max(full, full_reoptimization_upper(s.f, paid_sd, h, admit[:m], gap))
                s.tier_pruned = tuple(counts)
        return groups, sum(counts[:2]), sum(counts[2:]), rejected_max, full

    def _choose(self, s, rng):
        m = len(s.x)
        with self.clock.scope("candidate_gen"):
            pool = self._generate_candidates(s.x, s.pred, s.solution.indices, rng)
            s.proposals = pool
        groups, n1, n2, screened_upper, full_upper = self._screen(s, pool)
        with self.clock.scope("polish"):
            origins = [(self._key(a, r, i), int(a.site_ids[i]) - m)
                       for a, r in groups for i in r.top_openings]
            origins = [i for _, i in sorted(origins, reverse=True)[:3]]
            s.origins = origins
            self._state, self._polished = s, None
            self._polish_counts = 0, 0, -np.inf, -np.inf
            self._best_raw = max(r.scores[r.winner] for _, r in groups)
            self._polish_top_candidates(pool[origins], s.f[s.solution.indices],
                                        (0., self.ref[0], 0., self.ref[1]), False, 0.)
            a, b, upper, full = self._polish_counts
            n1, n2 = n1+a, n2+b
            screened_upper = max(screened_upper, upper)
            full_upper = max(full_upper, full)
            if self._polished is not None:
                groups.append(self._polished)
            self._state = self._polished = None
        with self.clock.scope("acquisition"):
            start = None if len(s.solution.indices) else m
            g = max(range(len(groups)), key=lambda j: self._key(
                *groups[j], groups[j][1].winner, explore_from=start))
            menu, out = groups[g]
            row = out.winner
            site = int(menu.site_ids[row])
            s.score = float(out.scores[row])
            s.winner = sum(len(a.b) for a, _ in groups[:g]) + row
            s.menu = _join([a for a, _ in groups]) if self.on_decision else None
            source = "repeat" if site < m else ("opening" if site < m + len(pool) else "polish")
            x = (s.x[site] if site < m else pool[site-m] if site < m+len(pool)
                 else s.polish[site-m-len(pool)])
            upper = max(float(r.upper_bounds.max()) for _, r in groups)
            upper = max(upper, screened_upper)
            n3 = sum(r.n_pruned for _, r in groups)
            log_score = float(out.log_scores[row])
            job = dict(step=s.spent+1, source=source, x=x.tolist(), b=int(menu.b[row]),
                       paid_id=site if site < m else None, p=float(menu.admission[row]),
                       rho=float(menu.rho[row]), score=s.score,
                       log_score=log_score if np.isfinite(log_score) else None,
                       V=float(s.solution.lower), d=float(s.solution.deletion_values[site]
                       if site < m else s.solution.lower), restricted_menu_width=upper-s.score,
                       restriction_bound=full_upper-s.score,
                       n_generated=self._n_generated, n_proposals=len(pool),
                       n_origins=len(set(origins)), n_area_pruned=n1,
                       tier_pruned=(*s.tier_pruned, n3),
                       n_exact_evals=sum(r.n_exact_evals for _, r in groups),
                       n_pruned=n1 + n2 + n3)
        return x, job


    def _draw(self, x, rng, spent):
        if spent >= self.t0:
            with self.clock.scope("candidate_pred"):
                forecast = self.tail_model.predict(self.problem.normalize(x[None, :]), second=False)
        with self.clock.scope("simulation"):
            y = self.problem.simulate(x, rng)
        exceeded = bool(y[2] > self.problem.tau_e)
        if spent >= self.t0:
            with self.clock.scope("tail_fit"):
                self.tail_model.observe(forecast.experts[0], exceeded)
                self.prequential.append(dict(step=spent+1, experts=forecast.experts[0].tolist(),
                                             event=exceeded, weights=list(self.tail_model.weights),
                                             losses=list(self.tail_model.losses)))
        i = self._add_observation(x, y)
        self.violations[i] += int(exceeded)
        return exceeded, self._n[i] > 1

    def _recommend(self, s):
        ids = s.solution.indices
        if len(ids):
            return ids
        inside = np.flatnonzero((s.f < 1.).all(axis=1) & (s.p >= .4))
        return np.array([inside[s.p[inside].argmax()] if len(inside) else s.p.argmax()])

    def run(self, seed):
        check_seed(seed)
        with threadpool_limits(1, user_api="blas"):
            if self.method_name == "ParentReplayCached":
                return CacheOnlyParentReplay(self.problem, self.cfg.total_budget).run(seed)
            with self.clock.profile():
                result = self._run(int(seed))
        result.wall_time_sec = sum(self.clock.seconds.values())
        return result

    def _run(self, seed):
        B = self.cfg.total_budget
        sim, search, audit = map(np.random.default_rng, np.random.SeedSequence(seed).spawn(3))
        m0 = min(max(24, self.problem.dim + 6), max(16, round(.14 * B)), B - 6)
        self.t0 = m0 + 6
        initial = self._generate_initial_designs(m0, search)
        anchors = self._select_maximin_anchors(self.problem.normalize(initial), 6)
        for i, x in enumerate(np.vstack([initial, initial[anchors]])):
            self._draw(x, sim, i)
        spent = self.t0
        if spent < B:
            self._fit(spent, True, True)
        # Audit times are 1-based call numbers, as in v7.2.
        audits = {spent+k*k for k in range(5, isqrt(B-spent)+1)}
        last_refit = last_basis = spent
        jobs, audit_events, trace, report_history = [], [], [], []
        priced, delivered = Counter(), Counter()
        remaining = 0
        previous = set()
        entries = exits = 0
        while spent < B:
            if spent in self.checkpoints or not remaining:
                limit = min((a-1 for a in audits if a > spent+1), default=B) - spent
                state = self._paid(spent, tuple(b for b in (1, 2, 4, 8) if b <= limit))
                if spent in self.checkpoints:
                    trace.append(dict(evals=spent, recommended_x=state.x[self._recommend(state)].copy(),
                                      n_unique=len(state.x), basis=self.active_basis))
            if not remaining:
                current = set(state.solution.indices)
                entries += len(current - previous)
                exits += len(previous - current)
                previous = current
                report_history.append((spent, len(state.solution.eligible), len(current)))
                if spent + 1 in audits:
                    x = audit.integers(self.problem.x_lower, self.problem.x_upper+1, dtype=int)
                    audit_events.append(dict(step=spent+1, x=x.tolist(), is_repeat=tuple(x) in self._key_to_idx))
                    remaining = 1
                else:
                    x, job = self._choose(state, search)
                    if self.on_decision:
                        self.on_decision(self, state)
                    remaining = job["b"] if self.method_name == "A11-Commit" else 1
                    job.update(delivered=remaining, horizon_limit=limit, basis=self.active_basis)
                    priced[job["b"]] += 1
                    delivered[remaining] += 1
                    jobs.append(job)
            exceeded, repeat = self._draw(x, sim, spent)
            remaining -= 1
            spent += 1
            if spent < B:
                cadence = 15 if len(self._n) < 250 else 25
                refit = spent-last_refit >= cadence
                compete = refit and spent-last_basis >= 100 and spent <= 260
                self._fit(spent, refit, compete, exceeded or repeat)
                if refit:
                    last_refit = spent
                if compete:
                    last_basis = spent
        with self.clock.scope("terminal"):
            self._fit(B, True)
            s = self.terminal_state = self._paid(B)
            sol = s.solution
            rec = self._recommend(s)
            if B in self.checkpoints:
                trace.append(dict(evals=B, recommended_x=s.x[rec].copy(), n_unique=len(s.x),
                                  basis=self.active_basis))
        count = sum(self._n)
        if count != B or remaining or self.t0+len(audit_events)+sum(k*v for k, v in delivered.items()) != B:
            raise RuntimeError("Unbalanced paid calendar")
        m = len(s.x)
        nr = B-self.t0-(m-m0)
        g, t, agg = map(float, self.tail_model.losses)
        area_scale = float(self.ref.prod())
        extra = dict(n_init=self.t0, n_init_unique=m0, init_coords=initial.tolist(), anchors=anchors,
                     n_seq_rep=nr, n_seq_explore=m-m0, n_admitted=len(sol.indices),
                     n_eligible=len(sol.eligible), no_eligible_in_box=not len(sol.eligible),
                     first_eligible_step=next((u for u, n, _ in report_history if n), B if len(sol.eligible) else None),
                     no_eligible_in_box_count=sum(n == 0 for _, n, _ in report_history),
                     fallback=not len(sol.indices), report_ids=sol.indices.tolist(),
                     physical_lower=sol.lower*area_scale, physical_upper=sol.upper*area_scale,
                     physical_worst_returned=sol.worst_returned*area_scale, reference=self.ref.tolist(),
                     two_cover_gap=sol.upper-sol.lower, two_cover_gap_frechet=sol.upper-sol.worst_returned,
                     det_obj_active=self.deterministic.tolist(), entry_count=entries, exit_count=exits,
                     report_history=report_history, per_decision=jobs, audit_events=audit_events,
                     n_audits=len(audit_events), n_audit_repeats=sum(e["is_repeat"] for e in audit_events),
                     refits=self.refits, n_rebuilds=len(self.refits), basis_locked=self.active_basis,
                     tail_fits=self.tail_fits,
                     first_failures=dict(Counter(r["first_message"] for r in self.tail_fits
                                                 if not r["first_converged"])),
                     fit_nonconverged_count=sum(not r["converged"] for r in self.tail_fits),
                     basis_delta_pred=float(self.basis_delta_ev), cache_fallbacks=self.fallbacks,
                     legacy_mean_gap=self.max_gap, wall_breakdown=self.clock.seconds, calls=self.clock.calls,
                     n_exact_evals=sum(j["n_exact_evals"] for j in jobs),
                     n_pruned=sum(j["n_pruned"] for j in jobs),
                     tier_names=TIERS,
                     tier_pruned=[sum(j["tier_pruned"][i] for j in jobs) for i in range(len(TIERS))],
                     n_area_pruned=sum(j["n_area_pruned"] for j in jobs),
                     reserved_block_hist=dict(priced), committed_block_hist=dict(delivered),
                     delivered_block_hist=dict(delivered), episode_len_hist=dict(delivered),
                     prequential=self.prequential, w_T_history=[r["weights"][1] for r in self.prequential],
                     w_T_final=float(self.tail_model.weights[1]), expert_logloss_G=g,
                     expert_logloss_T=t, expert_logloss_agg=agg)
        return RPRResult(self.method_name, self.problem.name, seed, B, count, 0., s.x[rec], s.p[rec], m,
                         self.t0, m-m0, nr, self.active_basis, self.models, self.tail_model, trace, extra)
