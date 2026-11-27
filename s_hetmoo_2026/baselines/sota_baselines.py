"""
Same-budget comparator adapters and controlled ablations.

All methods accept the exact same HetDiscreteMOOProblem, total_budget N, and seed,
and return a unified BaselineResult with `recommended_x` for identical zero-leakage
ground-truth evaluation (true feasible HV, IGD, CVR, constraint log-var RMSE, wall time).

Included baselines:
  1. BoTorchQLogNEHVI   : BoTorch SingleTaskGP + a scheduled mixture of analytical
                          EHVI and qLogNEHVI on a discrete candidate pool.
  2. TanGPRKGScalable   : Errata-fixed Tan GPR-KG + VEPM (Phase 0 fixes + sparse dict VEPM for d=5..50).
  3. R1ZeroRepSHetMOO   : Implementable zero-replication comparator (strictly r=1;
                          fits sparse log-variance from LOO squared residuals like POSLS-KG).
  4. Pooled-S-MOO       : Homoscedastic ablation of S-HetMOO.
  5. Oracle-Var-S-MOO   : Diagnostic upper bound with true sigma_k(x).
"""

from __future__ import annotations

import gc
import time
import warnings
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.special import digamma
from scipy.stats import norm

from benchmarks.synthetic_suite import HetDiscreteMOOProblem
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from phase0_tan_errata.tan_gpr_kg import fpd_monotone_stack_log_kg, poly_features
from s_hetmoo.acquisition import (
    DiscreteTrustRegionBank,
    exact_ehvi_2d_batch,
    select_next_explore_or_replicate,
)
from s_hetmoo.optimizer import SHetMOOConfig, SHetMOOOptimizer
from s_hetmoo.skeleton import StructuralSkeleton
from s_hetmoo.surrogate import LogVarModel, StructuredHetSurrogate, _weighted_bic_forward_select


# Internal method IDs remain stable for run identities. These labels describe the
# implemented adapters rather than implying exact reproductions of the originals.
METHOD_DISPLAY_NAMES = {
    "BoTorch-qLogNEHVI": "BoTorch constrained qLogNEHVI",
    "MORBO-c": "MORBO-c (ARD TR + restart + TS)",
    "SAASBO-cMOO": "SAASBO-cMOO (NUTS, 8 draws)",
    "hetGP-cParEGO": "hetGP-cParEGO (ARD joint-MLE)",
    "SK-MOO-MOCBA": "SK-MOO-MOCBA (Rojas-Gonzalez 2020)",
    "Tan-GPR-KG-Fixed": "POSLS-KG (errata-fixed VEPM)",
}


class BaselineFitError(RuntimeError):
    """A failed fit with the responses already consumed by this run attached.

    The shard runner saves these arrays on the server and records a failed item;
    it must not silently rerun the consumed simulation calls.
    """

    @classmethod
    def from_observations(cls, method, seed, output_index, X, Y, error):
        failure = cls(
            f"{method} fit failed: seed={seed}, output={output_index}, "
            f"observations={len(X)}: {type(error).__name__}: {error}"
        )
        failure.diagnostics = {
            "method": method,
            "seed": int(seed),
            "output_index": int(output_index),
            "observed_evals": len(X),
            "error_type": type(error).__name__,
            "error_message": str(error),
        }
        failure.observed_x = np.asarray(X, dtype=int).copy()
        failure.observed_y = np.asarray(Y, dtype=float).copy()
        return failure


def _single_task_gp_with_cached_state(train_X, train_Y, state=None):
    """Condition in the output coordinates of the last hyperparameter fit.

    SingleTaskGP standardizes targets during construction. Loading an older
    state also restores its Standardize buffers, so the new targets must be
    transformed again with those restored statistics. Refit calls use state=None
    and estimate fresh statistics; between refits the GP parameters and outcome
    coordinates stay fixed while all observations are incorporated.
    """
    import torch
    from botorch.models import SingleTaskGP
    from botorch.models.transforms.outcome import Standardize

    if state is not None:
        with torch.no_grad():
            model = SingleTaskGP(train_X, train_Y, outcome_transform=Standardize(m=1))
            model.load_state_dict(state)
            model.outcome_transform.eval()
            transformed_Y, _ = model.outcome_transform(train_Y)
            model.set_train_data(targets=transformed_Y.squeeze(-1), strict=False)
        return model
    model = SingleTaskGP(train_X, train_Y, outcome_transform=Standardize(m=1))
    return model


def _saas_gp_with_cached_samples(train_X, train_Y, samples, outcome_state):
    """Condition cached NUTS draws on all data in their original output units.

    Retaining the NUTS fit's coordinates also retains its noise lower bound;
    rescaling draws into fresh Standardize coordinates could otherwise clip
    noise a second time when BoTorch loads the samples.
    """
    import torch
    from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
    from botorch.models.transforms.outcome import Standardize

    with torch.no_grad():
        model = SaasFullyBayesianSingleTaskGP(
            train_X, train_Y, outcome_transform=Standardize(m=1)
        )
        model.outcome_transform.load_state_dict(outcome_state)
        model.outcome_transform.eval()
        transformed_Y, _ = model.outcome_transform(train_Y)
        model.set_train_data(targets=transformed_Y.squeeze(-1), strict=False)
        model.load_mcmc_samples(samples)
        model.eval()
    return model


def _negate_objectives(samples, X=None):
    """Convert the two minimization objectives to maximization samples."""
    return -samples


@dataclass
class MethodRunResult:
    method_name: str
    problem_name: str
    seed: int
    total_budget: int
    total_evals: int
    wall_time_sec: float
    avg_decision_ms: float
    recommended_x: np.ndarray
    n_unique_designs: int
    extra: Dict[str, float]
    log_var3_pred_fn: Optional[object] = None  # callable(X_int) -> eta3_hat (for var RMSE eval)


def _lhd_int(problem: HetDiscreteMOOProblem, n: int, rng: np.random.Generator) -> np.ndarray:
    u = np.zeros((n, problem.dim), dtype=float)
    for j in range(problem.dim):
        perm = rng.permutation(n)
        u[:, j] = (perm + rng.uniform(0.0, 1.0, size=n)) / n
    return problem.denormalize_to_int(u)


# =============================================================================
# 1. BoTorch Native Constrained qLogNEHVI (Daulton et al. 2021; Ament et al. 2023)
# =============================================================================
class BoTorchQLogNEHVIBaseline:
    """BoTorch ARD SingleTaskGP + native smooth chance-constrained qLogNEHVI.

    On EVERY sequential step (100% step coverage; no feasible-count cutoff and no
    every-5th-step throttling), constructs BoTorch's native
    qLogNoisyExpectedHypervolumeImprovement over ModelListGP(m0, m1, m2) with
    explicit chance-constraint callable c(Y) = Y_3 + z_{1-alpha} * sigma_3 - tau_e <= 0,
    prune_baseline=True, and cache_root=True, ranking the top-48 discrete candidates
    (pre-screened for both high analytical EHVI and high feasibility coverage).
    """

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        total_budget: int = 500,
        refit_hyper_every: int = 15,
        n_cand_pool: int = 400,
        qlog_top_k: int = 48,
        mc_samples: int = 64,
    ):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.refit_hyper_every = int(refit_hyper_every)
        self.n_cand_pool = int(n_cand_pool)
        self.qlog_top_k = int(qlog_top_k)
        self.mc_samples = int(mc_samples)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        import torch
        from botorch.acquisition.multi_objective.logei import (
            qLogNoisyExpectedHypervolumeImprovement,
        )
        from botorch.acquisition.multi_objective.objective import GenericMCMultiOutputObjective
        from botorch.acquisition.multi_objective.utils import (
            prune_inferior_points_multi_objective,
        )
        from botorch.fit import fit_gpytorch_mll
        from botorch.models import ModelListGP
        from botorch.sampling.normal import SobolQMCNormalSampler
        from gpytorch.mlls import ExactMarginalLogLikelihood

        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        dtype = torch.double

        n_init = min(max(2 * self.problem.dim + 4, 24), int(0.25 * self.total_budget))
        X_obs = list(_lhd_int(self.problem, n_init, rng))
        Y_obs = [self.problem.simulate(x, rng) for x in X_obs]
        obs_keys = {tuple(int(v) for v in x) for x in X_obs}

        saved_states: List[Optional[dict]] = [None, None, None]
        decision_times: List[float] = []
        models = None
        last_noise_var3 = 0.01
        qlog_attempts = 0
        qlog_fallbacks = 0

        def fit_three_gps(X_arr: np.ndarray, Y_arr: np.ndarray, refit_hp: bool):
            U_t = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
            ms = []
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                for k in range(3):
                    yk = torch.tensor(Y_arr[:, k : k + 1], dtype=dtype)
                    m_k = _single_task_gp_with_cached_state(
                        U_t, yk, None if refit_hp else saved_states[k]
                    )
                    if refit_hp or saved_states[k] is None:
                        mll = ExactMarginalLogLikelihood(m_k.likelihood, m_k)
                        try:
                            fit_gpytorch_mll(mll, optimizer_kwargs={"options": {"maxiter": 60}})
                        except Exception as exc:
                            raise BaselineFitError.from_observations(
                                "BoTorch-qLogNEHVI", seed, k, X_arr, Y_arr, exc
                            ) from exc
                        saved_states[k] = {
                            kk: vv.detach().clone() for kk, vv in m_k.state_dict().items()
                        }
                    m_k.eval()
                    ms.append(m_k)
            return ms

        # Reference point for BoTorch (maximization -> negate objectives & ref_point!)
        ref_pt_max = torch.tensor(
            [-float(self.problem.hv_ref[0]), -float(self.problem.hv_ref[1])], dtype=dtype
        )

        def _negate_first_two(samples, X=None):
            return -samples[..., :2]

        n_steps = self.total_budget - len(X_obs)
        last_hp_step = -999
        for step in range(n_steps):
            t_dec0 = time.perf_counter()
            X_arr = np.asarray(X_obs, dtype=int)
            Y_arr = np.asarray(Y_obs, dtype=float)
            cadence = self.refit_hyper_every if len(X_arr) <= 250 else max(self.refit_hyper_every, 30)
            do_hp = (step == 0) or ((step - last_hp_step) >= cadence)
            if do_hp:
                last_hp_step = step
            models = fit_three_gps(X_arr, Y_arr, refit_hp=do_hp)

            with torch.no_grad():
                std_y3 = float(models[2].outcome_transform.stdvs.item())
                raw_noise_var3 = max(
                    float(models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7
                )
                last_noise_var3 = raw_noise_var3
                sig3_hat = float(np.sqrt(raw_noise_var3))

                U_obs_t = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
                p3_obs = models[2].posterior(U_obs_t)
                m3_obs = p3_obs.mean.squeeze(-1).numpy()
                s3_obs = np.sqrt(np.maximum(p3_obs.variance.squeeze(-1).numpy(), 1e-10))
                z_obs = (self.problem.tau_e - m3_obs - self.z_crit * sig3_hat) / s3_obs
                log_pfeas_obs = norm.logcdf(z_obs)
                pfeas_obs = np.clip(np.exp(np.clip(log_pfeas_obs, -60.0, 0.0)), 1e-12, 1.0)

                p1_obs = models[0].posterior(U_obs_t).mean.squeeze(-1).numpy()
                p2_obs = models[1].posterior(U_obs_t).mean.squeeze(-1).numpy()

            # Build discrete candidate pool: local mutations around Pareto/safest leaders + global LHD
            feas_idx = np.where(pfeas_obs >= 0.55)[0]
            cands_list = [_lhd_int(self.problem, self.n_cand_pool // 2, rng)]
            if len(feas_idx) > 0:
                nd = pareto_nondominated_mask(np.column_stack([p1_obs[feas_idx], p2_obs[feas_idx]]))
                leaders = X_arr[feas_idx[nd]]
            else:
                leaders = X_arr[np.argsort(-log_pfeas_obs)[: min(8, len(X_arr))]]
            n_loc = self.n_cand_pool // 2
            base = leaders[rng.integers(0, len(leaders), size=n_loc)]
            u_base = self.problem.normalize(base)
            mut_mask = rng.uniform(0.0, 1.0, size=u_base.shape) < min(0.35, 3.0 / self.problem.dim)
            u_mut = np.clip(u_base + mut_mask * rng.normal(0.0, 0.18, size=u_base.shape), 0.0, 1.0)
            cands_list.append(self.problem.denormalize_to_int(u_mut))
            C_int = np.unique(np.vstack(cands_list), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in obs_keys]
            if keep:
                C_int = C_int[keep]

            U_cand_t = torch.tensor(self.problem.normalize(C_int), dtype=dtype)
            with torch.no_grad():
                post3 = models[2].posterior(U_cand_t)
                m3_c = post3.mean.squeeze(-1).numpy()
                s3_c = np.sqrt(np.maximum(post3.variance.squeeze(-1).numpy(), 1e-10))
                z_c = (self.problem.tau_e - m3_c - self.z_crit * sig3_hat) / s3_c
                log_pfeas_c = norm.logcdf(z_c)
                pfeas_c = np.clip(np.exp(np.clip(log_pfeas_c, -60.0, 0.0)), 1e-12, 1.0)

                post1 = models[0].posterior(U_cand_t)
                post2 = models[1].posterior(U_cand_t)
                m1_c = post1.mean.squeeze(-1).numpy()
                s1_c = np.sqrt(np.maximum(post1.variance.squeeze(-1).numpy(), 1e-10))
                m2_c = post2.mean.squeeze(-1).numpy()
                s2_c = np.sqrt(np.maximum(post2.variance.squeeze(-1).numpy(), 1e-10))

            # Pre-select diverse top-K discrete candidates so native qLogNEHVI runs on 100% of steps
            k_eval = min(self.qlog_top_k, len(C_int))
            if len(feas_idx) > 0:
                pf_obs = np.column_stack([p1_obs[feas_idx], p2_obs[feas_idx]])
                pf_obs = pf_obs[pareto_nondominated_mask(pf_obs)]
                ehvi_c = exact_ehvi_2d_batch(m1_c, s1_c, m2_c, s2_c, pf_obs, self.problem.hv_ref)
                log_acq = np.log(np.maximum(ehvi_c, 1e-300)) + log_pfeas_c
                n_top_acq = max(1, (3 * k_eval) // 4)
                top_acq = np.argsort(-log_acq)[:n_top_acq]
                top_feas = np.argsort(-log_pfeas_c)[:k_eval]
                top_k_list = [int(i) for i in top_acq]
                seen_k = set(top_k_list)
                for idx_f in top_feas:
                    if len(top_k_list) >= k_eval:
                        break
                    if int(idx_f) not in seen_k:
                        top_k_list.append(int(idx_f))
                        seen_k.add(int(idx_f))
                top_k = np.asarray(top_k_list, dtype=int)
            else:
                log_acq = log_pfeas_c
                top_k = np.argsort(-log_pfeas_c)[:k_eval]

            # Native smooth chance-constrained BoTorch qLogNEHVI on EVERY sequential step!
            qlog_attempts += 1
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    mlist = ModelListGP(models[0], models[1], models[2])
                    # Keep ALL predicted non-dominated feasible points plus top-80 highest-
                    # feasibility archive points, then apply BoTorch's documented native
                    # prune_inferior_points_multi_objective (num_samples=256) before qLogNEHVI.
                    if len(U_obs_t) > 96:
                        base_ids = set(np.argsort(-log_pfeas_obs)[:80].tolist())
                        if len(feas_idx) > 0:
                            nd_b = pareto_nondominated_mask(
                                np.column_stack([p1_obs[feas_idx], p2_obs[feas_idx]])
                            )
                            base_ids.update(feas_idx[nd_b].tolist())
                        U_base_t = U_obs_t[sorted(base_ids)]
                    else:
                        U_base_t = U_obs_t

                    def _chance_con(samples, zc=self.z_crit, s3=sig3_hat, te=self.problem.tau_e):
                        return samples[..., 2] + zc * s3 - te

                    obj_fn = GenericMCMultiOutputObjective(_negate_first_two)
                    sampler = SobolQMCNormalSampler(
                        sample_shape=torch.Size([self.mc_samples]),
                        seed=int(seed * 1009 + step),
                    )
                    with torch.no_grad():
                        U_pruned = prune_inferior_points_multi_objective(
                            model=mlist,
                            X=U_base_t,
                            ref_point=ref_pt_max,
                            objective=obj_fn,
                            constraints=[_chance_con],
                            num_samples=256,
                        )
                        acqf = qLogNoisyExpectedHypervolumeImprovement(
                            model=mlist,
                            ref_point=ref_pt_max,
                            X_baseline=U_pruned,
                            sampler=sampler,
                            objective=obj_fn,
                            constraints=[_chance_con],
                            prune_baseline=False,
                            cache_root=True,
                        )
                        qvals = acqf(U_cand_t[top_k].unsqueeze(1)).numpy()
                    if np.all(np.isfinite(qvals)) and (float(np.max(qvals) - np.min(qvals)) > 1e-12):
                        pick_idx = int(top_k[int(np.argmax(qvals))])
                    else:
                        # Deep-infeasible flat plateau tie-breaker via exact log_pfeas_c
                        pick_idx = int(np.argmax(log_acq))
            except Exception as exc:
                qlog_fallbacks += 1
                warnings.warn(
                    f"qLogNEHVI fallback to analytical EHVI at seed={seed}, step={step}: "
                    f"{type(exc).__name__}: {exc}",
                    RuntimeWarning,
                )
                pick_idx = int(np.argmax(log_acq))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick_idx].copy()
            y_next = self.problem.simulate(x_next, rng)
            X_obs.append(x_next)
            Y_obs.append(y_next)
            obs_keys.add(tuple(int(v) for v in x_next))
            del models
            if step % 15 == 14:
                gc.collect()

        # Final recommendation from BoTorch posterior
        X_arr = np.asarray(X_obs, dtype=int)
        Y_arr = np.asarray(Y_obs, dtype=float)
        models = fit_three_gps(X_arr, Y_arr, refit_hp=True)
        with torch.no_grad():
            std_y3 = float(models[2].outcome_transform.stdvs.item())
            last_noise_var3 = max(
                float(models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7
            )
            sig3_hat = float(np.sqrt(last_noise_var3))
            U_all = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
            m1 = models[0].posterior(U_all).mean.squeeze(-1).numpy()
            m2 = models[1].posterior(U_all).mean.squeeze(-1).numpy()
            p3 = models[2].posterior(U_all)
            m3 = p3.mean.squeeze(-1).numpy()
            s3 = np.sqrt(np.maximum(p3.variance.squeeze(-1).numpy(), 1e-10))
            z_all = (self.problem.tau_e - m3 - self.z_crit * sig3_hat) / s3
            log_pfeas = norm.logcdf(z_all)
            pfeas = np.exp(np.clip(log_pfeas, -60.0, 0.0))

        admit = pfeas >= 0.60
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            X_a = X_arr[admit]
            F_a = np.column_stack([m1[admit], m2[admit]])
            nd = pareto_nondominated_mask(F_a)
            rec_x = X_a[nd]
        else:
            rec_x = X_arr[int(np.argmax(log_pfeas)) : int(np.argmax(log_pfeas)) + 1]

        const_eta3 = float(np.log(last_noise_var3))
        return MethodRunResult(
            method_name="BoTorch-qLogNEHVI",
            problem_name=self.problem.name,
            seed=seed,
            total_budget=self.total_budget,
            total_evals=len(X_obs),
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=np.unique(rec_x, axis=0),
            n_unique_designs=len(obs_keys),
            extra={
                "fitted_sig3": float(np.sqrt(last_noise_var3)),
                "qlog_attempts": float(qlog_attempts),
                "total_steps": float(n_steps),
                "qlog_fallbacks": float(qlog_fallbacks),
            },
            log_var3_pred_fn=lambda X_q, c=const_eta3: np.full(len(X_q), c, dtype=float),
        )


# =============================================================================
# 2. Errata-Fixed Tan GPR-KG + VEPM Scalable to d = 5..50
# =============================================================================
class TanGPRKGScalableBaseline:
    """Direct lineage baseline: errata-fixed Tan GPR-KG + VEPM (Phase 0 fixes),
    using a sparse hash-dict for VEPM partition IDs so d=20..50 never overflows 2^(2d) RAM.
    """

    def __init__(self, problem: HetDiscreteMOOProblem, total_budget: int = 500):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.p_dim = 2 * problem.dim + 1
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def _pid_key(self, phi: np.ndarray) -> bytes:
        return (phi[1:] > 0.5).tobytes()

    def run(self, seed: int, initial_designs: Optional[np.ndarray] = None) -> MethodRunResult:
        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        d = self.problem.dim
        n0 = min(max(self.p_dim + 4, 25), int(0.30 * self.total_budget))
        n_iter = self.total_budget - n0
        n_thr = min(20, n_iter // 5)
        s0 = 0.5
        var0 = 0.01

        # Pre-sampling
        X0 = _lhd_int(self.problem, n0, rng)
        if initial_designs is not None and len(initial_designs) > 0:
            init_arr = np.atleast_2d(np.asarray(initial_designs, dtype=int))
            n_in = min(len(init_arr), n0)
            X0 = np.vstack([init_arr[:n_in], X0[: n0 - n_in]])
        Y0 = np.array([self.problem.simulate(x, rng) for x in X0], dtype=float)
        Phi0 = poly_features(self.problem.normalize(X0))
        reg = np.eye(self.p_dim, dtype=float) * 1e-2
        reg[0, 0] = 0.0
        gram = Phi0.T @ Phi0 + reg
        b, B, z0 = [], [], []
        for i in range(3):
            bi = np.linalg.solve(gram, Phi0.T @ Y0[:, i])
            resid = Y0[:, i] - Phi0 @ bi
            var_b = float(np.clip(np.var(bi, ddof=1), 0.1, 10.0))
            z0_i = max(float(np.var(resid, ddof=1)) - var0, 1e-4)
            b.append(bi)
            B.append(var_b * np.eye(self.p_dim))
            z0.append(z0_i)

        key_to_idx: Dict[Tuple[int, ...], int] = {}
        sampled_int: List[np.ndarray] = []
        sampled_counts: List[int] = []
        lem_part: List[Dict[bytes, float]] = [{}, {}, {}]
        lem_s: List[List[float]] = [[], [], []]
        part_members: Dict[bytes, List[int]] = {}

        def var_x_single(x_int: np.ndarray) -> np.ndarray:
            k = tuple(int(v) for v in x_int)
            idx = key_to_idx.get(k)
            if idx is not None:
                return np.array([lem_s[i][idx] for i in range(3)], dtype=float)
            pk = self._pid_key(poly_features(self.problem.normalize(x_int)))
            return np.array([lem_part[i].get(pk, var0) for i in range(3)], dtype=float)

        def pred_full(X: np.ndarray) -> np.ndarray:
            """Full GPR posterior mean Phi @ b_param + zeta_x (restores Phase-0 local deviations)."""
            Phi = poly_features(self.problem.normalize(X))
            out = np.column_stack([Phi @ b[i][: self.p_dim] for i in range(3)])
            if key_to_idx:
                for row_i in range(len(X)):
                    si = key_to_idx.get(tuple(int(v) for v in X[row_i]))
                    if si is not None:
                        for i in range(3):
                            out[row_i, i] += float(b[i][self.p_dim + si])
            return out

        def ea_posterior_candidates(use_constraint: bool, pop_size: int = 48, n_gen: int = 10) -> np.ndarray:
            """Lightweight evolutionary posterior Pareto solver faithful to Phase-0 solve_posterior_pareto."""
            seeds = [_lhd_int(self.problem, pop_size, rng)]
            if sampled_int:
                Xs = np.asarray(sampled_int, dtype=int)
                ms = pred_full(Xs)
                if use_constraint:
                    vs3 = np.array([var_x_single(x)[2] for x in Xs])
                    cv_s = np.maximum(0.0, ms[:, 2] + self.z_crit * np.sqrt(vs3) - self.problem.tau_e)
                    top_s = Xs[np.argsort(cv_s)[: min(20, len(Xs))]]
                else:
                    nd_s = pareto_nondominated_mask(ms[:, :2])
                    top_s = Xs[nd_s][: min(20, len(Xs))]
                seeds.append(top_s)
            pop = np.unique(np.vstack(seeds), axis=0)
            if len(pop) > pop_size:
                pop = pop[:pop_size]

            for _ in range(n_gen):
                m_pop = pred_full(pop)
                if use_constraint:
                    v3_p = np.array([var_x_single(x)[2] for x in pop])
                    cv_p = np.maximum(0.0, m_pop[:, 2] + self.z_crit * np.sqrt(v3_p) - self.problem.tau_e)
                else:
                    cv_p = np.zeros(len(pop), dtype=float)
                feas_p = cv_p <= 1e-12
                # Select parents: feasible non-dominated first, else lowest CV
                if np.any(feas_p):
                    f_idx = np.where(feas_p)[0]
                    nd_f = f_idx[pareto_nondominated_mask(m_pop[f_idx, :2])]
                    elites = pop[nd_f]
                    parent_pool = pop[f_idx]
                else:
                    ord_cv = np.argsort(cv_p)
                    elites = pop[ord_cv[: min(12, len(pop))]]
                    parent_pool = pop[ord_cv[: min(24, len(pop))]]
                # Crossover + discrete mutation
                n_off = pop_size
                p1 = parent_pool[rng.integers(0, len(parent_pool), size=n_off)]
                p2 = parent_pool[rng.integers(0, len(parent_pool), size=n_off)]
                cmask = rng.uniform(0.0, 1.0, size=(n_off, d)) < 0.5
                u_off = self.problem.normalize(np.where(cmask, p1, p2))
                mmask = rng.uniform(0.0, 1.0, size=(n_off, d)) < min(0.35, 3.0 / d)
                u_off = np.clip(u_off + mmask * rng.normal(0.0, 0.14, size=(n_off, d)), 0.0, 1.0)
                off = self.problem.denormalize_to_int(u_off)
                comb = np.unique(np.vstack([elites, off]), axis=0)
                if len(comb) > pop_size:
                    mc = pred_full(comb)
                    if use_constraint:
                        v3_c = np.array([var_x_single(x)[2] for x in comb])
                        cv_c = np.maximum(0.0, mc[:, 2] + self.z_crit * np.sqrt(v3_c) - self.problem.tau_e)
                    else:
                        cv_c = np.zeros(len(comb), dtype=float)
                    fc = cv_c <= 1e-12
                    if int(np.sum(fc)) >= pop_size:
                        f_id = np.where(fc)[0]
                        nd_c = f_id[pareto_nondominated_mask(mc[f_id, :2])]
                        rem = [idx_r for idx_r in f_id if idx_r not in set(nd_c.tolist())]
                        pick = list(nd_c[:pop_size])
                        if len(pick) < pop_size and rem:
                            pick.extend(rng.choice(rem, size=min(pop_size - len(pick), len(rem)), replace=False).tolist())
                        pop = comb[pick]
                    else:
                        pop = comb[np.argsort(cv_c)[:pop_size]]
                else:
                    pop = comb
            return pop

        decision_times: List[float] = []
        for step in range(1, n_iter + 1):
            t_dec0 = time.perf_counter()
            # Faithful EA posterior Pareto candidate pool + exploratory LHD draws
            use_con = step > n_thr
            C = ea_posterior_candidates(use_constraint=use_con, pop_size=48, n_gen=8)
            mC = pred_full(C)
            if use_con:
                v3 = np.array([var_x_single(x)[2] for x in C])
                cv = np.maximum(0.0, mC[:, 2] + self.z_crit * np.sqrt(v3) - self.problem.tau_e)
                feas = np.where(cv <= 1e-12)[0]
                if len(feas) >= 12:
                    nd = pareto_nondominated_mask(mC[feas, :2])
                    pf_ids = feas[nd]
                    pf_ids = pf_ids[np.argsort(mC[pf_ids, 0])]
                    if len(pf_ids) > 40:
                        pf_ids = pf_ids[np.linspace(0, len(pf_ids) - 1, 40, dtype=int)]
                    pf_c = C[pf_ids]
                    extra = C[feas[rng.choice(len(feas), size=min(30, len(feas)), replace=False)]]
                    S_int = np.unique(np.vstack([pf_c, extra, _lhd_int(self.problem, 12, rng)]), axis=0)
                else:
                    S_int = np.unique(np.vstack([C[np.argsort(cv)[: min(48, len(C))]], _lhd_int(self.problem, 12, rng)]), axis=0)
            else:
                nd_ids = np.where(pareto_nondominated_mask(mC[:, :2]))[0]
                nd_ids = nd_ids[np.argsort(mC[nd_ids, 0])]
                if len(nd_ids) > 45:
                    nd_ids = nd_ids[np.linspace(0, len(nd_ids) - 1, 45, dtype=int)]
                S_int = np.unique(np.vstack([C[nd_ids], _lhd_int(self.problem, 15, rng)]), axis=0)

            # Vectorized KG selection (fixed M7 & M8)
            K = len(S_int)
            Phi_S = poly_features(self.problem.normalize(S_int))
            lem_S = np.array([var_x_single(x) for x in S_int])
            m_samp = len(sampled_int)
            F_base = np.zeros((K, self.p_dim + m_samp), dtype=float)
            F_base[:, : self.p_dim] = Phi_S
            c_idx = []
            for k in range(K):
                si = key_to_idx.get(tuple(int(v) for v in S_int[k]))
                c_idx.append(si)
                if si is not None:
                    F_base[k, self.p_dim + si] = 1.0
            log_kg = np.zeros((K, 2), dtype=float)
            for i in range(2):
                p_vec = -(F_base @ b[i])
                cov_mat = (F_base @ B[i]) @ F_base.T
                diag_c = np.diag(cov_mat)
                for k in range(K):
                    qn = cov_mat[:, k].copy()
                    vf = float(diag_c[k])
                    if c_idx[k] is None:
                        qn[k] += z0[i]
                        vf += z0[i]
                    q_vec = qn / np.sqrt(max(float(lem_S[k, i]) + vf, 1e-12))
                    log_kg[k, i] = fpd_monotone_stack_log_kg(p_vec, q_vec)
            nd_kg = np.where(pareto_nondominated_mask(-log_kg))[0]
            best_k = int(nd_kg[int(np.argmax(0.5 * log_kg[nd_kg, 0] + 0.5 * log_kg[nd_kg, 1]))])
            x_star = S_int[best_k].copy()
            decision_times.append(time.perf_counter() - t_dec0)

            # Simulate & recursive Bayesian + VEPM Eq. (9a)/(9b) update
            y = self.problem.simulate(x_star, rng)
            key = tuple(int(v) for v in x_star)
            phi = poly_features(self.problem.normalize(x_star))
            pk = self._pid_key(phi)
            lem_x = var_x_single(x_star)
            idx = key_to_idx.get(key)
            is_new = idx is None
            m_prev = len(sampled_int)
            for i in range(3):
                bt, Bt = b[i], B[i]
                if is_new:
                    bt = np.append(bt, 0.0)
                    Bpad = np.zeros((Bt.shape[0] + 1, Bt.shape[1] + 1))
                    Bpad[:-1, :-1] = Bt
                    Bpad[-1, -1] = z0[i]
                    Bt = Bpad
                    di = m_prev
                else:
                    di = idx
                ft = np.zeros(len(bt))
                ft[: self.p_dim] = phi
                ft[self.p_dim + di] = 1.0
                ep = float(y[i] - np.dot(ft, bt))
                Bf = Bt @ ft
                ga = max(float(lem_x[i] + np.dot(ft, Bf)), 1e-12)
                b[i] = bt + (ep / ga) * Bf
                Bu = Bt - np.outer(Bf, Bf) / ga
                B[i] = 0.5 * (Bu + Bu.T)
            if is_new:
                idx = m_prev
                key_to_idx[key] = idx
                sampled_int.append(x_star.copy())
                sampled_counts.append(0)
                part_members.setdefault(pk, []).append(idx)
                for i in range(3):
                    lem_s[i].append(float(lem_part[i].get(pk, var0)))
            t_prev = sampled_counts[idx]
            sampled_counts[idx] = t_prev + 1
            for i in range(3):
                th = float(np.dot(phi, b[i][: self.p_dim]) + b[i][self.p_dim + idx])
                lam_new = (lem_s[i][idx] * (s0 + t_prev) + (float(y[i]) - th) ** 2) / (s0 + t_prev + 1.0)
                lem_s[i][idx] = max(float(lam_new), 1e-8)
                lem_part[i][pk] = float(np.mean([lem_s[i][j] for j in part_members[pk]]))

        # Final recommendation over sampled + EA posterior Pareto search pool (with full zeta_x!)
        ea_final = ea_posterior_candidates(use_constraint=True, pop_size=80, n_gen=15)
        X_all = np.unique(
            np.vstack([np.asarray(sampled_int, dtype=int), ea_final, _lhd_int(self.problem, 200, rng)]),
            axis=0,
        )
        m_all = pred_full(X_all)
        v3_all = np.array([var_x_single(x)[2] for x in X_all])
        feas = (m_all[:, 2] + self.z_crit * np.sqrt(v3_all)) <= self.problem.tau_e
        if np.any(feas):
            Xf, Ff = X_all[feas], m_all[feas, :2]
            rec_x = Xf[pareto_nondominated_mask(Ff)]
        else:
            rec_x = X_all[np.argsort(m_all[:, 2] + self.z_crit * np.sqrt(v3_all))[:5]]

        def _pred_eta3(X_q: np.ndarray) -> np.ndarray:
            return np.log(np.maximum([var_x_single(x)[2] for x in X_q], 1e-8))

        return MethodRunResult(
            method_name="Tan-GPR-KG-Fixed",
            problem_name=self.problem.name,
            seed=seed,
            total_budget=self.total_budget,
            total_evals=n0 + n_iter,
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=np.unique(rec_x, axis=0),
            n_unique_designs=len(sampled_int),
            extra={},
            log_var3_pred_fn=_pred_eta3,
        )


# =============================================================================
# 3. Gate G1 Counterfactual: Strictly r=1 Zero-Replication S-HetMOO
#    (Fits log-variance from LOO squared residuals — identical to POSLS-KG's r=1 trap!)
# =============================================================================
class R1ZeroRepSurrogate(StructuredHetSurrogate):
    """Counterfactual surrogate enforcing strictly r=1: estimates log-variance from
    squared mean residuals log(e_i^2) - (digamma(0.5) - log(0.5)) instead of pure-error
    within-design sample variances!
    """

    def fit(self, rescreen: bool = True) -> None:
        X, n_arr, Y, SSE = self._sync_arrays()
        # Pass 1: fit constant-variance initial means to get LOO residuals
        if self.var_models[0] is None:
            for k in range(3):
                self.var_models[k] = LogVarModel(
                    selected_cols=[],
                    beta=np.array([np.log(0.01)]),
                    cov_beta=np.array([[1.0]]),
                    pooled_eta=float(np.log(0.01)),
                    shrinkage_rho=0.0,
                )
        self._fit_mean_models(X, n_arr, Y, rescreen=rescreen)

        # Pass 2: fit sparse log-variance from LOO squared residuals (r=1 trap!)
        Psi_v = self.skeleton.var_features(X)
        m = len(X)
        c_chi1 = float(digamma(0.5) - np.log(0.5))  # -1.27036
        w_chi1 = np.full(m, 1.0 / 4.9348, dtype=float)  # 1 / trigamma(0.5)

        for k in range(3):
            e_loo, _ = self.mean_models[k].loo_residuals()
            sq_r = np.maximum(e_loo ** 2, 1e-8)
            w_k = np.log(sq_r) - c_chi1
            pooled_eta = float(np.log(max(float(np.mean(sq_r)), 1e-7)))
            sel_cols, _, _, _ = _weighted_bic_forward_select(
                Psi_v, w_k, w_chi1, max_terms=self.max_var_terms, bic_penalty_mult=1.05, ridge=0.05
            )
            H = np.column_stack([np.ones(m), Psi_v[:, sel_cols]]) if sel_cols else np.ones((m, 1))
            p_sel = H.shape[1]
            prior_prec = np.eye(p_sel) * 0.20
            prior_prec[0, 0] = 1e-4
            Hw = H * np.sqrt(w_chi1)[:, None]
            cov_b = np.linalg.inv(Hw.T @ Hw + prior_prec)
            beta = cov_b @ (H.T @ (w_chi1 * w_k))
            rho = 0.85 if len(sel_cols) > 0 else 0.0
            self.var_models[k] = LogVarModel(
                selected_cols=sel_cols,
                beta=beta,
                cov_beta=cov_b,
                pooled_eta=pooled_eta,
                shrinkage_rho=rho,
            )

        # Pass 3: refit means using r=1 residual-estimated variance & calibrate tail
        self._fit_mean_models(X, n_arr, Y, rescreen=False)
        self._calibrate_tail_quantile(X, n_arr)


def run_r1_zero_rep_s_hetmoo(
    problem: HetDiscreteMOOProblem, total_budget: int, seed: int
) -> MethodRunResult:
    cfg = SHetMOOConfig(
        total_budget=total_budget,
        stage1_reps=1,
        stage1_frac=0.20,
        allow_adaptive_replicate=False,
        use_stage3_ocba=False,
    )
    opt = SHetMOOOptimizer(problem, cfg, method_name="R1-ZeroRep-S-HetMOO")
    # Swap in the r=1 residual log-variance surrogate
    opt.surrogate = R1ZeroRepSurrogate(
        skeleton=opt.skeleton,
        alpha=problem.alpha,
        use_heteroscedastic=True,
        use_tail_calibration=True,
        max_var_terms=cfg.max_var_terms,
        max_mean_terms=cfg.max_mean_terms,
        max_subspace_dims=cfg.max_subspace_dims,
    )
    res = opt.run(seed=seed)
    return MethodRunResult(
        method_name=res.method_name,
        problem_name=res.problem_name,
        seed=seed,
        total_budget=total_budget,
        total_evals=res.total_evals,
        wall_time_sec=res.wall_time_sec,
        avg_decision_ms=res.avg_decision_ms,
        recommended_x=res.recommended_x,
        n_unique_designs=res.n_unique_designs,
        extra={"calibrated_q": res.calibrated_q, "rho3": res.shrinkage_rho3},
        log_var3_pred_fn=lambda X_q, s=res.surrogate: s.predict_log_var(X_q)[0][:, 2],
    )


def wrap_s_hetmoo(
    problem: HetDiscreteMOOProblem,
    cfg: SHetMOOConfig,
    seed: int,
    method_name: str,
) -> MethodRunResult:
    res = SHetMOOOptimizer(problem, cfg, method_name=method_name).run(seed=seed)
    return MethodRunResult(
        method_name=method_name,
        problem_name=problem.name,
        seed=seed,
        total_budget=cfg.total_budget,
        total_evals=res.total_evals,
        wall_time_sec=res.wall_time_sec,
        avg_decision_ms=res.avg_decision_ms,
        recommended_x=res.recommended_x,
        n_unique_designs=res.n_unique_designs,
        extra={
            "calibrated_q": res.calibrated_q,
            "rho3": res.shrinkage_rho3,
            "s1": res.n_stage1_evals,
            "s2_new": res.n_stage2_new,
            "s2_rep": res.n_stage2_rep,
            "s3_ocba": res.n_stage3_ocba,
        },
        log_var3_pred_fn=lambda X_q, s=res.surrogate: s.predict_log_var(X_q)[0][:, 2],
    )


# =============================================================================
# 4. MORBO-c: Multi-Trust-Region Local BoTorch GP + ARD Scaling + Restarts + Constrained TS-HVI
#    (Daulton et al. 2022 UAI + Eriksson & Poloczek 2021 AISTATS SCBO adapted to discrete lattices)
# =============================================================================
class MORBOcBaseline:
    """Faithful chance-constrained discrete adaptation of MORBO (Daulton et al. 2022, UAI)
    with SCBO constrained trust-region rules (Eriksson & Poloczek 2021, AISTATS):

      - Four independent trust regions with ARD lengthscale-weighted box geometry.
      - Archive center selection & feasibility progress evaluated via GP posterior
        (m1, m2, m3, s3, log_p_feas) rather than raw single-draw noisy responses.
      - Genuine trust-region restart whenever tr.length < L_min, injecting a fresh
        global LHD burst so the optimizer escapes infeasible traps (e.g., ED-Staff-24).
      - Constrained Thompson Sampling (TS-HVI) inside each local trust region:
        maximizes exact 2D HVI among chance-feasible TS draws, or minimizes chance
        violation when all TS draws are infeasible.
    """

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        total_budget: int = 500,
        n_regions: int = 4,
        local_cap: int = 120,
        refit_hp_every: int = 10,
    ):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.n_regions = int(n_regions)
        self.local_cap = int(max(local_cap, min(3 * problem.dim, 140)))
        self.refit_hp_every = int(refit_hp_every)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        import torch
        from botorch.fit import fit_gpytorch_mll
        from gpytorch.mlls import ExactMarginalLogLikelihood

        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        dtype = torch.double
        d = self.problem.dim

        n_init = min(max(2 * d + 4, 24), int(0.25 * self.total_budget))
        X_obs = list(_lhd_int(self.problem, n_init, rng))
        Y_obs = [self.problem.simulate(x, rng) for x in X_obs]
        obs_keys = {tuple(int(v) for v in x) for x in X_obs}

        # Trust-region state (TuRBO/MORBO/SCBO thresholds)
        L_init, L_min, L_max = 0.80, 0.0625, 1.60
        succ_tol = 3
        fail_tol = max(4, min(10, d // 3))
        weights_f1 = np.linspace(0.05, 0.95, self.n_regions) if self.n_regions > 1 else np.array([0.5])
        tr_states_meta = [
            {
                "w1": float(w),
                "length": L_init,
                "succ": 0,
                "fail": 0,
                "best_score": np.inf,
                "center": None,
                "restarts": 0,
            }
            for w in weights_f1
        ]
        # Cached local GP states (n_regions x 3) and global archive GP states (3)
        tr_gp_states: List[List[Optional[dict]]] = [[None, None, None] for _ in range(self.n_regions)]
        glob_gp_states: List[Optional[dict]] = [None, None, None]
        tr_step_counts = [0] * self.n_regions
        decision_times: List[float] = []
        total_restarts = 0
        prev_hv = 0.0

        def fit_gps_cached(
            U_np: np.ndarray,
            Y_np: np.ndarray,
            state_slots: List[Optional[dict]],
            refit_hp: bool,
            maxiter: int = 45,
        ):
            U_t = torch.tensor(U_np, dtype=dtype)
            ms = []
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                for k in range(3):
                    yk = torch.tensor(Y_np[:, k : k + 1], dtype=dtype)
                    mk = _single_task_gp_with_cached_state(
                        U_t, yk, None if refit_hp else state_slots[k]
                    )
                    if refit_hp or state_slots[k] is None:
                        mll = ExactMarginalLogLikelihood(mk.likelihood, mk)
                        try:
                            fit_gpytorch_mll(mll, optimizer_kwargs={"options": {"maxiter": maxiter}})
                        except Exception as exc:
                            raise BaselineFitError.from_observations(
                                "MORBO-c", seed, k, X_obs, Y_obs, exc
                            ) from exc
                        state_slots[k] = {
                            kk: vv.detach().clone() for kk, vv in mk.state_dict().items()
                        }
                    mk.eval()
                    ms.append(mk)
            return ms

        step = 0
        glob_models = None
        sig3_glob = 0.05
        m1_all = np.zeros(len(X_obs), dtype=float)
        m2_all = np.zeros(len(X_obs), dtype=float)
        m3_all = np.zeros(len(X_obs), dtype=float)
        s3_all = np.ones(len(X_obs), dtype=float)
        log_pfeas_all = np.zeros(len(X_obs), dtype=float)
        pfeas_all = np.zeros(len(X_obs), dtype=float)

        while len(X_obs) < self.total_budget:
            t_dec0 = time.perf_counter()
            X_arr = np.asarray(X_obs, dtype=int)
            Y_arr = np.asarray(Y_obs, dtype=float)
            U_arr = self.problem.normalize(X_arr)

            # 1) Periodic global GP posterior refresh over archive for noise-filtered feasibility
            #    and center selection (avoids O(N^3) global Cholesky on every single MORBO step
            #    while staying fully GP-posterior-anchored rather than raw noisy Y_obs!).
            need_glob = (glob_models is None) or (step % 8 == 0) or (len(m1_all) != len(X_arr))
            if need_glob:
                do_glob_hp = (glob_models is None) or (step % 48 == 0)
                if len(U_arr) > 320:
                    # Fit global GP on top-160 safest + 160 most-recent designs (<=320 cap)
                    # and predict posterior across the ENTIRE archive U_arr.
                    recent_ids = set(range(len(U_arr) - 160, len(U_arr)))
                    if len(log_pfeas_all) == len(U_arr):
                        safe_ids = set(np.argsort(-log_pfeas_all)[:160].tolist())
                    else:
                        safe_ids = set(np.argsort(Y_arr[:, 2])[:160].tolist())
                    g_sub = sorted(recent_ids | safe_ids)[:320]
                    glob_models = fit_gps_cached(
                        U_arr[g_sub], Y_arr[g_sub], glob_gp_states, refit_hp=do_glob_hp, maxiter=40
                    )
                else:
                    glob_models = fit_gps_cached(
                        U_arr, Y_arr, glob_gp_states, refit_hp=do_glob_hp, maxiter=40
                    )
                with torch.no_grad():
                    std_y3_g = float(glob_models[2].outcome_transform.stdvs.item())
                    sig3_glob = float(
                        np.sqrt(max(float(glob_models[2].likelihood.noise.mean().item()) * (std_y3_g ** 2), 1e-7))
                    )
                    U_all_t = torch.tensor(U_arr, dtype=dtype)
                    m1_all = glob_models[0].posterior(U_all_t).mean.squeeze(-1).numpy()
                    m2_all = glob_models[1].posterior(U_all_t).mean.squeeze(-1).numpy()
                    p3_all = glob_models[2].posterior(U_all_t)
                    m3_all = p3_all.mean.squeeze(-1).numpy()
                    s3_all = np.sqrt(np.maximum(p3_all.variance.squeeze(-1).numpy(), 1e-10))
                    z_all = (self.problem.tau_e - m3_all - self.z_crit * sig3_glob) / s3_all
                    log_pfeas_all = norm.logcdf(z_all)
                    pfeas_all = np.exp(np.clip(log_pfeas_all, -60.0, 0.0))

            feas_all = pfeas_all >= 0.55
            cur_hv = (
                compute_hv_2d(np.column_stack([m1_all[feas_all], m2_all[feas_all]]), self.problem.hv_ref)
                if np.any(feas_all)
                else 0.0
            )
            hv_improved = cur_hv > prev_hv + 1e-4
            prev_hv = max(prev_hv, cur_hv)

            # Standardize predicted objectives for Tchebycheff TR leader assignment
            f1_n = (m1_all - np.min(m1_all)) / (np.ptp(m1_all) + 1e-8)
            f2_n = (m2_all - np.min(m2_all)) / (np.ptp(m2_all) + 1e-8)

            # Round-robin active TR
            tr_idx = step % self.n_regions
            tr = tr_states_meta[tr_idx]

            # Assign distinct GP-posterior center to active TR
            w1, w2 = tr["w1"], 1.0 - tr["w1"]
            tcheb = np.maximum(w1 * f1_n, w2 * f2_n) + 0.05 * (w1 * f1_n + w2 * f2_n)
            if np.any(feas_all):
                sc_all = np.where(feas_all, tcheb, 1e6 - log_pfeas_all)
            else:
                # Underflow-free feasibility chase: maximize log_pfeas_all with diversity across TRs
                other_centers = [
                    self.problem.normalize(t_m["center"])
                    for idx_o, t_m in enumerate(tr_states_meta)
                    if idx_o != tr_idx and t_m["center"] is not None
                ]
                div_bonus = np.zeros(len(X_arr), dtype=float)
                if other_centers:
                    O_mat = np.asarray(other_centers, dtype=float)
                    div_bonus = np.min(
                        np.linalg.norm(U_arr[:, None, :] - O_mat[None, :, :], axis=2) / np.sqrt(float(d)),
                        axis=1,
                    )
                sc_all = -log_pfeas_all - 0.15 * div_bonus + 1e-3 * tcheb
            best_i = int(np.argmin(sc_all))
            val_now = float(sc_all[best_i])
            tr["center"] = X_arr[best_i].copy()

            # Update active TR success/failure counters & trigger genuine MORBO/SCBO restart if L < L_min
            if hv_improved or val_now < tr["best_score"] - 1e-3:
                tr["best_score"] = min(tr["best_score"], val_now)
                tr["succ"] += 1
                tr["fail"] = 0
                if tr["succ"] >= succ_tol:
                    tr["length"] = min(tr["length"] * 2.0, L_max)
                    tr["succ"] = 0
            else:
                tr["fail"] += 1
                tr["succ"] = 0
                if tr["fail"] >= fail_tol:
                    tr["length"] *= 0.5
                    tr["fail"] = 0

            if tr["length"] < L_min:
                # Genuine MORBO/SCBO trust-region restart: reset radius and inject global LHD burst!
                tr["length"] = L_init
                tr["succ"] = 0
                tr["fail"] = 0
                tr["best_score"] = np.inf
                tr["restarts"] += 1
                total_restarts += 1
                tr_gp_states[tr_idx] = [None, None, None]
                rem_b = self.total_budget - len(X_obs)
                n_burst = min(max(3, min(6, d // 4)), rem_b)
                burst_pool = _lhd_int(self.problem, max(n_burst * 6, 32), rng)
                # Pick fresh points from burst pool (preferring highest global log_pfeas)
                with torch.no_grad():
                    Ub_t = torch.tensor(self.problem.normalize(burst_pool), dtype=dtype)
                    pb3 = glob_models[2].posterior(Ub_t)
                    mb3 = pb3.mean.squeeze(-1).numpy()
                    sb3 = np.sqrt(np.maximum(pb3.variance.squeeze(-1).numpy(), 1e-10))
                    lpf_b = norm.logcdf((self.problem.tau_e - mb3 - self.z_crit * sig3_glob) / sb3)
                # Take half highest-log_pfeas + half random exploratory from fresh LHD burst
                ord_b = np.argsort(-lpf_b)
                n_top = max(1, n_burst // 2)
                chosen_b = list(ord_b[:n_top])
                rest_b = [int(i) for i in ord_b[n_top:]]
                if len(chosen_b) < n_burst and rest_b:
                    chosen_b.extend(rng.choice(rest_b, size=min(n_burst - len(chosen_b), len(rest_b)), replace=False).tolist())
                decision_times.append(time.perf_counter() - t_dec0)
                for b_idx in chosen_b:
                    if len(X_obs) >= self.total_budget:
                        break
                    xb = burst_pool[b_idx].copy()
                    yb = self.problem.simulate(xb, rng)
                    X_obs.append(xb)
                    Y_obs.append(yb)
                    obs_keys.add(tuple(int(v) for v in xb))
                step += 1
                continue

            # 2) Fit local ARD GPs inside active TR neighborhood
            u_center = self.problem.normalize(tr["center"])
            dists = np.max(np.abs(U_arr - u_center[None, :]), axis=1)
            loc_idx = np.argsort(dists)[: min(self.local_cap, len(X_arr))]
            do_loc_hp = (tr_step_counts[tr_idx] % self.refit_hp_every == 0)
            tr_step_counts[tr_idx] += 1
            loc_models = fit_gps_cached(
                U_arr[loc_idx], Y_arr[loc_idx], tr_gp_states[tr_idx], refit_hp=do_loc_hp, maxiter=45
            )

            with torch.no_grad():
                std_y3_l = float(loc_models[2].outcome_transform.stdvs.item())
                sig3_loc = float(
                    np.sqrt(max(float(loc_models[2].likelihood.noise.mean().item()) * (std_y3_l ** 2), 1e-7))
                )
                # Extract local ARD lengthscales to shape TuRBO/MORBO trust-region box!
                ls_logs = []
                for mk in loc_models:
                    ls_k = mk.covar_module.lengthscale.detach().cpu().numpy().ravel()
                    if len(ls_k) == d:
                        ls_logs.append(np.log(np.maximum(ls_k, 1e-3)))
                if ls_logs:
                    ls_geom = np.exp(np.mean(ls_logs, axis=0))
                    tr_weights = ls_geom / np.exp(np.mean(np.log(ls_geom)))
                    tr_weights = np.clip(tr_weights, 0.25, 4.0)
                else:
                    tr_weights = np.ones(d, dtype=float)

            # 3) Generate discrete candidates inside ARD-scaled local TR box
            n_cand = 256
            tr_half = np.clip(0.5 * tr["length"] * tr_weights, 0.05, 0.50)
            lo_box = np.clip(u_center - tr_half, 0.0, 1.0)
            hi_box = np.clip(u_center + tr_half, 0.0, 1.0)
            U_cand = np.tile(u_center, (n_cand, 1))
            prob_mut = min(0.50, max(0.15, 4.0 / d))
            mask = rng.uniform(0.0, 1.0, size=(n_cand, d)) < prob_mut
            empty = ~np.any(mask, axis=1)
            if np.any(empty):
                mask[empty, rng.integers(0, d, size=int(np.sum(empty)))] = True
            draws = rng.uniform(lo_box, hi_box, size=(n_cand, d))
            # Guarantee discrete step movement on small TRs
            min_step = 1.0 / np.maximum((self.problem.x_upper - self.problem.x_lower).astype(float), 1.0)
            delta_d = draws - U_cand
            tiny = mask & (np.abs(delta_d) < min_step[None, :])
            if np.any(tiny):
                sgn = np.where(rng.uniform(size=delta_d.shape) < 0.5, -1.0, 1.0)
                draws = np.where(tiny, np.clip(U_cand + sgn * min_step[None, :], 0.0, 1.0), draws)
            U_cand = np.where(mask, draws, U_cand)
            C_int = np.unique(self.problem.denormalize_to_int(U_cand), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in obs_keys]
            if keep:
                C_int = C_int[keep]
            else:
                C_int = _lhd_int(self.problem, 64, rng)

            # 4) Constrained Thompson Sampling + exact 2D HVI (MORBO / SCBO acquisition!)
            U_cand_t = torch.tensor(self.problem.normalize(C_int), dtype=dtype)
            with torch.no_grad():
                ts_draws = []
                for mk in loc_models:
                    post_k = mk.posterior(U_cand_t)
                    try:
                        draw_k = post_k.rsample(torch.Size([1])).squeeze(0).squeeze(-1).numpy()
                    except Exception:
                        mu_k = post_k.mean.squeeze(-1).numpy()
                        sd_k = np.sqrt(np.maximum(post_k.variance.squeeze(-1).numpy(), 1e-10))
                        draw_k = mu_k + rng.normal(0.0, 1.0, size=len(mu_k)) * sd_k
                    ts_draws.append(draw_k)
                f1_ts, f2_ts, c_ts = ts_draws[0], ts_draws[1], ts_draws[2]
                viol_ts = c_ts + self.z_crit * sig3_loc - self.problem.tau_e

            feas_ts = np.where(viol_ts <= 0.0)[0]
            if len(feas_ts) > 0:
                if np.any(feas_all):
                    pf_cur = np.column_stack([m1_all[feas_all], m2_all[feas_all]])
                    pf_cur = pf_cur[pareto_nondominated_mask(pf_cur)]
                    base_hv = compute_hv_2d(pf_cur, self.problem.hv_ref)
                    hvis = np.zeros(len(feas_ts), dtype=float)
                    for pos_i, cid in enumerate(feas_ts):
                        pt = np.array([[f1_ts[cid], f2_ts[cid]]], dtype=float)
                        if pt[0, 0] < self.problem.hv_ref[0] and pt[0, 1] < self.problem.hv_ref[1]:
                            hvis[pos_i] = max(compute_hv_2d(np.vstack([pf_cur, pt]), self.problem.hv_ref) - base_hv, 0.0)
                    if float(np.max(hvis)) > 1e-12:
                        pick = int(feas_ts[int(np.argmax(hvis))])
                    else:
                        # Fallback Tchebycheff along TR direction if all TS draws dominated
                        sc_ts = w1 * f1_ts[feas_ts] + w2 * f2_ts[feas_ts]
                        pick = int(feas_ts[int(np.argmin(sc_ts))])
                else:
                    # First feasible candidate discovered in TS draw: maximize HV against ref_point!
                    hv_single = np.maximum(self.problem.hv_ref[0] - f1_ts[feas_ts], 0.0) * np.maximum(
                        self.problem.hv_ref[1] - f2_ts[feas_ts], 0.0
                    )
                    pick = int(feas_ts[int(np.argmax(hv_single))])
            else:
                # SCBO infeasible-phase rule: minimize TS chance violation
                pick = int(np.argmin(viol_ts))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick].copy()
            y_next = self.problem.simulate(x_next, rng)
            X_obs.append(x_next)
            Y_obs.append(y_next)
            obs_keys.add(tuple(int(v) for v in x_next))
            # Append O(1) local-GP posterior estimate for newly sampled point between global refreshes
            with torch.no_grad():
                un_t = U_cand_t[pick : pick + 1]
                m1_n = float(loc_models[0].posterior(un_t).mean.item())
                m2_n = float(loc_models[1].posterior(un_t).mean.item())
                p3_n = loc_models[2].posterior(un_t)
                m3_n = float(p3_n.mean.item())
                s3_n = float(np.sqrt(max(float(p3_n.variance.item()), 1e-10)))
                lpf_n = float(norm.logcdf((self.problem.tau_e - m3_n - self.z_crit * sig3_loc) / s3_n))
                pf_n = float(np.exp(np.clip(lpf_n, -60.0, 0.0)))
            m1_all = np.append(m1_all, m1_n)
            m2_all = np.append(m2_all, m2_n)
            m3_all = np.append(m3_all, m3_n)
            s3_all = np.append(s3_all, s3_n)
            log_pfeas_all = np.append(log_pfeas_all, lpf_n)
            pfeas_all = np.append(pfeas_all, pf_n)
            del loc_models
            if step % 15 == 14:
                gc.collect()
            step += 1

        # Terminal recommendation via final BoTorch global fit on full archive
        X_arr = np.asarray(X_obs, dtype=int)
        Y_arr = np.asarray(Y_obs, dtype=float)
        U_all_np = self.problem.normalize(X_arr)
        fin_models = fit_gps_cached(U_all_np, Y_arr, [None, None, None], refit_hp=True, maxiter=55)
        U_all_t = torch.tensor(U_all_np, dtype=dtype)
        with torch.no_grad():
            std_y3 = float(fin_models[2].outcome_transform.stdvs.item())
            fin_var3 = max(float(fin_models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7)
            sig3_fin = float(np.sqrt(fin_var3))
            m1 = fin_models[0].posterior(U_all_t).mean.squeeze(-1).numpy()
            m2 = fin_models[1].posterior(U_all_t).mean.squeeze(-1).numpy()
            p3 = fin_models[2].posterior(U_all_t)
            m3 = p3.mean.squeeze(-1).numpy()
            s3 = np.sqrt(np.maximum(p3.variance.squeeze(-1).numpy(), 1e-10))
            log_pfeas = norm.logcdf((self.problem.tau_e - m3 - self.z_crit * sig3_fin) / s3)
            pfeas = np.exp(np.clip(log_pfeas, -60.0, 0.0))

        admit = pfeas >= 0.60
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            Xa, Fa = X_arr[admit], np.column_stack([m1[admit], m2[admit]])
            rec_x = Xa[pareto_nondominated_mask(Fa)]
        else:
            rec_x = X_arr[int(np.argmax(log_pfeas)) : int(np.argmax(log_pfeas)) + 1]

        const_eta3 = float(np.log(fin_var3))
        return MethodRunResult(
            method_name="MORBO-c",
            problem_name=self.problem.name,
            seed=seed,
            total_budget=self.total_budget,
            total_evals=len(X_obs),
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=np.unique(rec_x, axis=0),
            n_unique_designs=len(obs_keys),
            extra={"fitted_sig3": sig3_fin, "tr_restarts": float(total_restarts)},
            log_var3_pred_fn=lambda X_q, c=const_eta3: np.full(len(X_q), c, dtype=float),
        )


# =============================================================================
# 5. hetGP-cParEGO: Exact Binois et al. (2018 JCGS) ARD Joint-Penalized-MLE hetGP
#    + Binois et al. (2019 Technometrics) Lookahead Replication + cParEGO (Knowles 2006)
# =============================================================================
def _matern52_ard_torch(X1, X2, ls):
    """Full d-dimensional ARD Matern-5/2 correlation kernel in PyTorch double."""
    import torch

    Z1 = X1 / ls.unsqueeze(0)
    Z2 = X2 / ls.unsqueeze(0)
    sq = torch.cdist(Z1, Z2, p=2.0).pow(2)
    r = torch.sqrt(torch.clamp(sq, min=1e-18))
    s5 = float(np.sqrt(5.0)) * r
    return (1.0 + s5 + (5.0 / 3.0) * sq) * torch.exp(-s5)


class _BinoisARDHetGP1D:
    """Faithful 3-step implementation of Binois, Gramacy & Ludkovski (2018, JCGS) Eqs. (2)-(8):

      - Stage A (modHom): Full d-dim ARD Matern-5/2 homoscedastic GP MLE via Woodbury N->n.
      - Stage B (modNugs): Full d-dim ARD Matern-5/2 GP MLE on empirical log noise-to-signal
        ratios (pure-error for a_i >= 2, LOO squared residuals for singletons a_i == 1) to
        initialize independent ARD variance lengthscales theta_g and latent nuggets Delta.
      - Stage C (Joint Penalized MLE): Joint L-BFGS-B optimization of (theta_m, theta_g, g_g,
        Delta) maximizing logLikHet + penalty (Eq. 7) with exact smoothed Lambda =
        exp(nmean + Cg Kgi (Delta - nmean)) and Binois's homoscedastic guard (checkHom).
    """

    def __init__(self, dim: int):
        self.dim = int(dim)
        self.ls_m: Optional[np.ndarray] = None
        self.ls_g: Optional[np.ndarray] = None
        self.g_g: float = 0.2
        self.is_hom: bool = True
        self.g_hom: float = 0.05
        # Fitted variance GP state (evaluated at U_g_fit)
        self.U_g_fit: Optional[np.ndarray] = None
        self.nmean_g: float = -3.0
        self.alpha_g: Optional[np.ndarray] = None
        self.delta_fit: Optional[np.ndarray] = None
        self.y_sd_fit: float = 1.0
        self.psi_fit: float = 1.0
        # Fitted mean GP state (always conditioned on ALL current unique designs U_m)
        self.U_m: Optional[np.ndarray] = None
        self.y_mu: float = 0.0
        self.y_sd: float = 1.0
        self.beta0_m: float = 0.0
        self.psi_m: float = 1.0
        self.Lm_np: Optional[np.ndarray] = None
        self.alpha_m: Optional[np.ndarray] = None
        self.K_m_inv_diag: Optional[np.ndarray] = None
        self.lam_m: Optional[np.ndarray] = None
        self.a_m: Optional[np.ndarray] = None

    def _fit_hom_ard(self, U_t, y_t, sse_t, a_t, x0_ls=None, x0_g=0.1, maxiter=45, g_bounds=(-9.0, 2.5)):
        import torch
        from scipy.optimize import minimize

        d = self.dim
        n = len(y_t)
        Nt = float(a_t.sum().item())
        inv_a = 1.0 / a_t
        eye_n = torch.eye(n, dtype=torch.double)
        ones = torch.ones((n, 1), dtype=torch.double)
        eps = 1e-6

        def nll_grad(p_np):
            p = torch.tensor(p_np, dtype=torch.double, requires_grad=True)
            ls = torch.exp(p[:d])
            g = torch.exp(p[d])
            C = _matern52_ard_torch(U_t, U_t, ls)
            try:
                L = torch.linalg.cholesky(C + (g * inv_a + eps) * eye_n)
            except RuntimeError:
                return 1e12, np.zeros_like(p_np)
            Ki_y = torch.cholesky_solve(y_t.unsqueeze(1), L).squeeze(1)
            Ki_1 = torch.cholesky_solve(ones, L).squeeze(1)
            b0 = torch.sum(Ki_y) / torch.sum(Ki_1)
            ry = y_t - b0
            Ki_ry = torch.cholesky_solve(ry.unsqueeze(1), L).squeeze(1)
            psi = (torch.dot(ry, Ki_ry) + torch.sum(sse_t) / g) / Nt
            logdet = 2.0 * torch.sum(torch.log(torch.diagonal(L)))
            nll = 0.5 * (
                Nt * torch.log(torch.clamp(psi, min=1e-12))
                + logdet
                + (Nt - n) * torch.log(g)
                + torch.sum(torch.log(a_t))
            )
            nll.backward()
            grad = p.grad.detach().numpy().copy()
            if not np.all(np.isfinite(grad)):
                return 1e12, np.zeros_like(p_np)
            return float(nll.item()), grad

        init_ls = np.zeros(d, dtype=float) if x0_ls is None else np.clip(np.log(x0_ls), -1.8, 3.2)
        init_g = float(np.clip(np.log(max(x0_g, 1e-5)), g_bounds[0] + 0.1, g_bounds[1] - 0.1))
        x0 = np.concatenate([init_ls, [init_g]])
        res = minimize(
            nll_grad,
            x0,
            method="L-BFGS-B",
            jac=True,
            bounds=[(-2.0, 3.5)] * d + [g_bounds],
            options={"maxiter": maxiter},
        )
        return res.x[:d].copy(), float(res.x[d])

    def fit(self, U_np: np.ndarray, a_np: np.ndarray, ybar_np: np.ndarray, sse_np: np.ndarray, refit_hp: bool = True) -> None:
        import torch
        from scipy.optimize import minimize

        n, d = U_np.shape
        N_tot = float(np.sum(a_np))
        y_mu = float(np.average(ybar_np, weights=a_np))
        y_var = float(np.average((ybar_np - y_mu) ** 2, weights=a_np) + np.sum(sse_np) / max(N_tot, 1.0))
        y_sd = float(np.sqrt(max(y_var, 1e-8)))
        y_s = (ybar_np - y_mu) / y_sd
        sse_s = sse_np / (y_sd ** 2)
        self.y_mu = y_mu
        self.y_sd = y_sd

        U_t = torch.tensor(U_np, dtype=torch.double)
        a_t = torch.tensor(a_np, dtype=torch.double)
        y_t = torch.tensor(y_s, dtype=torch.double)
        sse_t = torch.tensor(sse_s, dtype=torch.double)
        inv_a = 1.0 / a_t
        eye_n = torch.eye(n, dtype=torch.double)
        ones = torch.ones((n, 1), dtype=torch.double)
        eps = 1e-6

        if refit_hp or self.ls_m is None:
            # Stage A: Homoscedastic ARD GP MLE
            rep_m = a_np >= 2
            tot_sse = float(np.sum(sse_s))
            if np.any(rep_m) and tot_sse > 1e-10:
                s2_r = sse_s[rep_m] / np.maximum(a_np[rep_m] - 1.0, 1.0)
                g0 = float(np.clip(np.median(s2_r), 1e-4, 2.0))
            else:
                g0 = 1e-4 if tot_sse <= 1e-10 else 0.05
            it_hom = 45 if n <= 250 else 30
            it_nug = 40 if n <= 250 else 30
            it_jnt = 65 if n <= 250 else 45
            log_ls_h, log_g_h = self._fit_hom_ard(
                U_t, y_t, sse_t, a_t, x0_ls=self.ls_m, x0_g=g0, maxiter=it_hom
            )
            ls_h = np.exp(log_ls_h)
            g_h = float(np.exp(log_g_h))

            with torch.no_grad():
                C_h = _matern52_ard_torch(U_t, U_t, torch.tensor(ls_h, dtype=torch.double))
                L_h = torch.linalg.cholesky(C_h + (g_h * inv_a + eps) * eye_n)
                Ki_y = torch.cholesky_solve(y_t.unsqueeze(1), L_h).squeeze(1)
                Ki_1 = torch.cholesky_solve(ones, L_h).squeeze(1)
                b0_h = torch.sum(Ki_y) / torch.sum(Ki_1)
                ry_h = y_t - b0_h
                Ki_ry = torch.cholesky_solve(ry_h.unsqueeze(1), L_h).squeeze(1)
                nu2_h = float(((torch.dot(ry_h, Ki_ry) + torch.sum(sse_t) / g_h) / N_tot).item())
                hom_ll = -0.5 * (
                    N_tot * np.log(2.0 * np.pi)
                    + N_tot * np.log(max(nu2_h, 1e-12))
                    + 2.0 * float(torch.sum(torch.log(torch.diagonal(L_h))).item())
                    + (N_tot - n) * np.log(g_h)
                    + float(np.sum(np.log(a_np)))
                    + N_tot
                )

            # Purely deterministic channel (e.g., ED wage f1): stay homoscedastic cleanly
            if tot_sse <= 1e-10 and nu2_h * g_h < 1e-6:
                self.is_hom = True
                self.ls_m = ls_h
                self.g_hom = max(g_h, 1e-5)
                self.psi_fit = max(nu2_h, 1e-8)
                self.y_sd_fit = y_sd
                self.U_g_fit = U_np.copy()
                self.ls_g = np.full(d, 2.0, dtype=float)
                self.nmean_g = float(np.log(self.g_hom))
                self.alpha_g = np.zeros(n, dtype=float)
            else:
                # Stage B: modNugs ARD GP on empirical log noise-to-signal ratios
                with torch.no_grad():
                    K_inv_h = torch.cholesky_solve(eye_n, L_h)
                    k_diag = np.maximum(torch.diagonal(K_inv_h).numpy(), 1e-8)
                    loo_res = Ki_ry.numpy() / k_diag
                    s2_pe = sse_s / np.maximum(a_np - 1.0, 1.0)
                    emp_var = np.where(rep_m, np.maximum(s2_pe, 1e-7), np.maximum(loo_res ** 2, 1e-7))
                    nugs_est = np.clip(np.log(np.maximum(emp_var / max(nu2_h, 1e-8), 1e-5)), -9.0, 3.0)

                nugs_t = torch.tensor(nugs_est, dtype=torch.double)
                log_ls_g0, log_gg0 = self._fit_hom_ard(
                    U_t,
                    nugs_t,
                    torch.zeros(n, dtype=torch.double),
                    a_t,
                    x0_ls=self.ls_g,
                    x0_g=self.g_g,
                    maxiter=it_nug,
                    g_bounds=(-6.0, 1.5),
                )
                with torch.no_grad():
                    Cg0 = _matern52_ard_torch(U_t, U_t, torch.exp(torch.tensor(log_ls_g0, dtype=torch.double)))
                    Lg0 = torch.linalg.cholesky(Cg0 + (np.exp(log_gg0) * inv_a + eps) * eye_n)
                    Kgi_d = torch.cholesky_solve(nugs_t.unsqueeze(1), Lg0).squeeze(1)
                    Kgi_1 = torch.cholesky_solve(ones, Lg0).squeeze(1)
                    nm0 = torch.sum(Kgi_d) / torch.sum(Kgi_1)
                    delta0 = (nm0 + Cg0 @ torch.cholesky_solve((nugs_t - nm0).unsqueeze(1), Lg0).squeeze(1)).numpy()
                    delta0 = np.clip(delta0, -9.0, 2.5)

                # Stage C: Exact Binois et al. (2018) Eq. (7) Joint Penalized MLE
                def het_nll_grad(params_np):
                    p = torch.tensor(params_np, dtype=torch.double, requires_grad=True)
                    ls_m = torch.exp(p[:d])
                    ls_g = torch.exp(p[d : 2 * d])
                    g_g = torch.exp(p[2 * d])
                    delta = p[2 * d + 1 :]

                    Cg = _matern52_ard_torch(U_t, U_t, ls_g)
                    try:
                        Lg = torch.linalg.cholesky(Cg + torch.diag(g_g * inv_a + eps))
                    except RuntimeError:
                        return 1e12, np.zeros_like(params_np)
                    Kgi_d = torch.cholesky_solve(delta.unsqueeze(1), Lg).squeeze(1)
                    Kgi_1 = torch.cholesky_solve(ones, Lg).squeeze(1)
                    nmean = torch.sum(Kgi_d) / torch.sum(Kgi_1)
                    rd = delta - nmean
                    Kgi_rd = torch.cholesky_solve(rd.unsqueeze(1), Lg).squeeze(1)
                    log_lam = torch.clamp(nmean + Cg @ Kgi_rd, -10.0, 4.0)
                    lam = torch.exp(log_lam)

                    Cm = _matern52_ard_torch(U_t, U_t, ls_m)
                    try:
                        Lm = torch.linalg.cholesky(Cm + torch.diag(lam * inv_a + eps))
                    except RuntimeError:
                        return 1e12, np.zeros_like(params_np)
                    Ki_y = torch.cholesky_solve(y_t.unsqueeze(1), Lm).squeeze(1)
                    Ki_1 = torch.cholesky_solve(ones, Lm).squeeze(1)
                    beta0 = torch.sum(Ki_y) / torch.sum(Ki_1)
                    ry = y_t - beta0
                    Ki_ry = torch.cholesky_solve(ry.unsqueeze(1), Lm).squeeze(1)
                    psi = (torch.dot(ry, Ki_ry) + torch.sum(sse_t / lam)) / N_tot
                    logdet_m = 2.0 * torch.sum(torch.log(torch.diagonal(Lm)))
                    loglik = (
                        -0.5 * N_tot * np.log(2.0 * np.pi)
                        - 0.5 * N_tot * torch.log(torch.clamp(psi, min=1e-12))
                        - 0.5 * logdet_m
                        - 0.5 * torch.sum((a_t - 1.0) * log_lam + torch.log(a_t))
                        - 0.5 * N_tot
                    )

                    nu_hat_var = torch.dot(rd, Kgi_rd) / float(n)
                    if nu_hat_var.item() < 1e-6:
                        total_ll = loglik
                    else:
                        pen = (
                            -0.5 * float(n) * torch.log(nu_hat_var)
                            - torch.sum(torch.log(torch.diagonal(Lg)))
                            - 0.5 * float(n) * np.log(2.0 * np.pi)
                            - 0.5 * float(n)
                        )
                        if loglik.item() < hom_ll and pen.item() > 0.0:
                            total_ll = loglik
                        else:
                            total_ll = loglik + pen
                    nll = -total_ll
                    nll.backward()
                    grad = p.grad.detach().numpy().copy()
                    if not np.all(np.isfinite(grad)):
                        return 1e12, np.zeros_like(params_np)
                    return float(nll.item()), grad

                x0_j = np.concatenate([log_ls_h, log_ls_g0, [min(log_gg0, 0.0)], delta0])
                b_j = [(-2.0, 3.5)] * d + [(-1.5, 3.5)] * d + [(-9.0, 0.0)] + [(-9.5, 3.0)] * n
                res_j = minimize(
                    het_nll_grad, x0_j, method="L-BFGS-B", jac=True, bounds=b_j, options={"maxiter": it_jnt}
                )
                p_opt = res_j.x
                ls_m_opt = np.exp(p_opt[:d])
                ls_g_opt = np.exp(p_opt[d : 2 * d])
                g_g_opt = float(np.exp(p_opt[2 * d]))
                delta_opt = p_opt[2 * d + 1 :]

                # CheckHom comparison: accept heteroscedastic model iff unpenalized loglik >= hom_ll
                with torch.no_grad():
                    Cg = _matern52_ard_torch(U_t, U_t, torch.tensor(ls_g_opt, dtype=torch.double))
                    Lg = torch.linalg.cholesky(Cg + torch.diag(g_g_opt * inv_a + eps))
                    dt_t = torch.tensor(delta_opt, dtype=torch.double)
                    Kgi_d = torch.cholesky_solve(dt_t.unsqueeze(1), Lg).squeeze(1)
                    Kgi_1 = torch.cholesky_solve(ones, Lg).squeeze(1)
                    nmean_g = float((torch.sum(Kgi_d) / torch.sum(Kgi_1)).item())
                    alpha_g = torch.cholesky_solve((dt_t - nmean_g).unsqueeze(1), Lg).squeeze(1)
                    log_lam_opt = torch.clamp(nmean_g + Cg @ alpha_g, -10.0, 4.0)
                    lam_opt = torch.exp(log_lam_opt)
                    Cm = _matern52_ard_torch(U_t, U_t, torch.tensor(ls_m_opt, dtype=torch.double))
                    Lm = torch.linalg.cholesky(Cm + torch.diag(lam_opt * inv_a + eps))
                    Ki_y = torch.cholesky_solve(y_t.unsqueeze(1), Lm).squeeze(1)
                    Ki_1 = torch.cholesky_solve(ones, Lm).squeeze(1)
                    b0_opt = torch.sum(Ki_y) / torch.sum(Ki_1)
                    ry_opt = y_t - b0_opt
                    Ki_ry = torch.cholesky_solve(ry_opt.unsqueeze(1), Lm).squeeze(1)
                    psi_opt = float(((torch.dot(ry_opt, Ki_ry) + torch.sum(sse_t / lam_opt)) / N_tot).item())
                    het_ll = -0.5 * (
                        N_tot * np.log(2.0 * np.pi)
                        + N_tot * np.log(max(psi_opt, 1e-12))
                        + 2.0 * float(torch.sum(torch.log(torch.diagonal(Lm))).item())
                        + float(torch.sum((a_t - 1.0) * log_lam_opt + torch.log(a_t)).item())
                        + N_tot
                    )

                if het_ll >= hom_ll - 1e-3:
                    self.is_hom = False
                    self.ls_m = ls_m_opt
                    self.ls_g = ls_g_opt
                    self.g_g = g_g_opt
                    self.U_g_fit = U_np.copy()
                    self.nmean_g = nmean_g
                    self.alpha_g = alpha_g.numpy().copy()
                    self.delta_fit = delta_opt.copy()
                    self.psi_fit = max(psi_opt, 1e-8)
                    self.y_sd_fit = y_sd
                else:
                    self.is_hom = True
                    self.ls_m = ls_h
                    self.g_hom = max(g_h, 1e-5)
                    self.U_g_fit = U_np.copy()
                    self.ls_g = ls_g_opt
                    self.nmean_g = float(np.log(self.g_hom))
                    self.alpha_g = np.zeros(n, dtype=float)
                    self.psi_fit = max(nu2_h, 1e-8)
                    self.y_sd_fit = y_sd

        # Always condition exact heteroscedastic Woodbury mean GP on ALL current (U_np, a_np, ybar_np, sse_np)
        with torch.no_grad():
            if self.is_hom:
                lam_cur = torch.full((n,), self.g_hom, dtype=torch.double)
            else:
                U_gf_t = torch.tensor(self.U_g_fit, dtype=torch.double)
                c_g = _matern52_ard_torch(U_t, U_gf_t, torch.tensor(self.ls_g, dtype=torch.double))
                log_lam_cur = torch.clamp(
                    self.nmean_g + c_g @ torch.tensor(self.alpha_g, dtype=torch.double), -10.0, 4.0
                )
                lam_cur = torch.exp(log_lam_cur)
            Cm_cur = _matern52_ard_torch(U_t, U_t, torch.tensor(self.ls_m, dtype=torch.double))
            Km_cur = Cm_cur + torch.diag(lam_cur * inv_a + eps)
            Lm_cur = torch.linalg.cholesky(Km_cur)
            Ki_y = torch.cholesky_solve(y_t.unsqueeze(1), Lm_cur).squeeze(1)
            Ki_1 = torch.cholesky_solve(ones, Lm_cur).squeeze(1)
            beta0_cur = float((torch.sum(Ki_y) / torch.sum(Ki_1)).item())
            ry_cur = y_t - beta0_cur
            alpha_m_cur = torch.cholesky_solve(ry_cur.unsqueeze(1), Lm_cur).squeeze(1)
            psi_cur = float(((torch.dot(ry_cur, alpha_m_cur) + torch.sum(sse_t / lam_cur)) / N_tot).item())
            Km_inv = torch.cholesky_solve(eye_n, Lm_cur)

            self.U_m = U_np.copy()
            self.beta0_m = beta0_cur
            self.psi_m = max(psi_cur, 1e-8)
            self.Lm_np = Lm_cur.numpy().copy()
            self.alpha_m = alpha_m_cur.numpy().copy()
            self.K_m_inv_diag = np.maximum(torch.diagonal(Km_inv).numpy().copy(), 1e-10)
            self.lam_m = lam_cur.numpy().copy()
            self.a_m = a_np.copy()

    def predict(self, U_q: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return (mean, epistemic_sd, log_intrinsic_var) in original response units."""
        import torch

        with torch.no_grad():
            Uq_t = torch.tensor(U_q, dtype=torch.double)
            Um_t = torch.tensor(self.U_m, dtype=torch.double)
            cm = _matern52_ard_torch(Uq_t, Um_t, torch.tensor(self.ls_m, dtype=torch.double))
            Lm_t = torch.tensor(self.Lm_np, dtype=torch.double)
            alpha_t = torch.tensor(self.alpha_m, dtype=torch.double)
            mu_s = self.beta0_m + (cm @ alpha_t).numpy()
            v_sol = torch.linalg.solve_triangular(Lm_t, cm.T, upper=False)
            var_s = np.maximum(self.psi_m * np.maximum(1.0 - torch.sum(v_sol ** 2, dim=0).numpy(), 1e-10), 1e-12)
            mu = self.y_mu + self.y_sd * mu_s
            sd = self.y_sd * np.sqrt(var_s)

            if self.is_hom:
                log_lam = np.full(len(U_q), np.log(max(self.g_hom, 1e-7)), dtype=float)
            else:
                U_gf_t = torch.tensor(self.U_g_fit, dtype=torch.double)
                cg = _matern52_ard_torch(Uq_t, U_gf_t, torch.tensor(self.ls_g, dtype=torch.double))
                log_lam = np.clip(
                    self.nmean_g + (cg @ torch.tensor(self.alpha_g, dtype=torch.double)).numpy(),
                    -10.0,
                    4.0,
                )
            # True intrinsic variance = psi_m * exp(log_lam) * y_sd^2 (exact Eq. 8)
            eta = np.clip(np.log(max(self.psi_m, 1e-10)) + log_lam + 2.0 * np.log(self.y_sd), -14.0, 6.0)
        return mu, sd, eta

    def rank1_replicate_var_reduction(self, idx: int) -> float:
        """Exact Woodbury rank-1 reduction in latent predictive variance at training point `idx`
        from adding 1 replication (a_i -> a_i + 1), per Binois et al. (2019, Technometrics)."""
        a_i = float(self.a_m[idx])
        lam_i = float(self.lam_m[idx])
        d_old = lam_i / a_i + 1e-6
        d_new = lam_i / (a_i + 1.0) + 1e-6
        delta = d_old - d_new
        if delta <= 1e-12:
            return 0.0
        q_ii = float(self.K_m_inv_diag[idx])
        # Exact rank-1 reduction in latent variance Var(f(x_i) | D) in raw units
        denom = max(1.0 - delta * q_ii, 1e-6)
        dv_s = self.psi_m * (d_old ** 2) * (q_ii ** 2) * delta / denom
        # Equivalent exact change in d - d^2 q_ii:
        v_old = max(d_old - (d_old ** 2) * q_ii, 0.0)
        q_new = q_ii / denom
        v_new = max(d_new - (d_new ** 2) * q_new, 0.0)
        return float(max(v_old - v_new, 0.0) * self.psi_m * (self.y_sd ** 2))


class HetGPCParEGOBaseline:
    """Faithful ARD Joint-Penalized-MLE hetGP (Binois, Gramacy & Ludkovski 2018, JCGS)
    with Woodbury rank-1 variance-reduction lookahead replication (Binois et al. 2019,
    Technometrics) and chance-constrained ParEGO scalarization (Knowles 2006, TEVC).
    """

    def __init__(self, problem: HetDiscreteMOOProblem, total_budget: int = 500, refit_hp_every: int = 20):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.refit_hp_every = int(refit_hp_every)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        N_tot = self.total_budget
        d = self.problem.dim

        key_to_idx: Dict[Tuple[int, ...], int] = {}
        X_u: List[np.ndarray] = []
        counts: List[int] = []
        y_mean: List[np.ndarray] = []
        y_sse: List[np.ndarray] = []

        def add_obs(x_int: np.ndarray, y: np.ndarray) -> None:
            key = tuple(int(v) for v in x_int)
            idx = key_to_idx.get(key)
            if idx is None:
                key_to_idx[key] = len(X_u)
                X_u.append(x_int.copy())
                counts.append(1)
                y_mean.append(y.copy())
                y_sse.append(np.zeros(3, dtype=float))
            else:
                nn = counts[idx] + 1
                dl = y - y_mean[idx]
                y_mean[idx] = y_mean[idx] + dl / nn
                y_sse[idx] = y_sse[idx] + dl * (y - y_mean[idx])
                counts[idx] = nn

        # Stage-1 replicated LHD (~18% budget, r0=3 replicates per anchor)
        m0 = max(12, min(24, int(round((0.18 * N_tot) / 3.0))))
        X_init = _lhd_int(self.problem, m0, rng)
        evals_used = 0
        for x in X_init:
            for _ in range(3):
                if evals_used < N_tot:
                    add_obs(x, self.problem.simulate(x, rng))
                    evals_used += 1

        het_models = [_BinoisARDHetGP1D(d) for _ in range(3)]

        def fit_all(refit_hp: bool) -> None:
            X_arr = np.asarray(X_u, dtype=int)
            a_arr = np.asarray(counts, dtype=float)
            Y_arr = np.asarray(y_mean, dtype=float)
            SSE = np.asarray(y_sse, dtype=float)
            U = self.problem.normalize(X_arr)
            for k in range(3):
                het_models[k].fit(U, a_arr, Y_arr[:, k], SSE[:, k], refit_hp=refit_hp)

        def pred_all(X_q: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
            Uq = self.problem.normalize(X_q)
            K = len(Uq)
            mu_m = np.zeros((K, 3), dtype=float)
            sd_m = np.zeros((K, 3), dtype=float)
            eta_m = np.zeros((K, 3), dtype=float)
            for k in range(3):
                mk, sk, ek = het_models[k].predict(Uq)
                mu_m[:, k] = mk
                sd_m[:, k] = sk
                eta_m[:, k] = ek
            return mu_m, sd_m, eta_m

        fit_all(refit_hp=True)
        decision_times: List[float] = []
        n_rep_steps = 0
        step = 0
        last_hp_step = 0
        while evals_used < N_tot:
            t_dec0 = time.perf_counter()
            step += 1
            X_arr = np.asarray(X_u, dtype=int)
            n_arr = np.asarray(counts, dtype=int)
            mu_o, sd_o, eta_o = pred_all(X_arr)
            sig3_o = np.exp(0.5 * eta_o[:, 2])
            z_o = (self.problem.tau_e - mu_o[:, 2] - self.z_crit * sig3_o) / np.maximum(sd_o[:, 2], 1e-10)
            log_pfeas_o = norm.logcdf(z_o)
            pfeas_o = np.exp(np.clip(log_pfeas_o, -60.0, 0.0))

            # Random augmented Chebyshev scalarization weight w in [0, 1] (Knowles 2006)
            w1 = float(rng.uniform(0.0, 1.0))
            w2 = 1.0 - w1
            f1_min, f1_span = float(np.min(mu_o[:, 0])), float(np.ptp(mu_o[:, 0])) + 1e-8
            f2_min, f2_span = float(np.min(mu_o[:, 1])), float(np.ptp(mu_o[:, 1])) + 1e-8

            feas_o = pfeas_o >= 0.55
            cands = [_lhd_int(self.problem, 220, rng)]
            if np.any(feas_o):
                nd = pareto_nondominated_mask(mu_o[feas_o, :2])
                leaders = X_arr[feas_o][nd]
            else:
                leaders = X_arr[np.argsort(-log_pfeas_o)[: min(8, len(X_arr))]]
            # ARD-weighted local mutations around leaders
            inv_ls = np.zeros(d, dtype=float)
            for k in range(3):
                if het_models[k].ls_m is not None:
                    inv_ls += 1.0 / np.maximum(het_models[k].ls_m, 0.05)
            coord_p = inv_ls / (np.sum(inv_ls) + 1e-12)
            base = leaders[rng.integers(0, len(leaders), size=180)]
            ub = self.problem.normalize(base)
            p_mut = np.clip(0.5 / d + 2.5 * coord_p, 0.02, 0.70)
            mm = rng.uniform(0.0, 1.0, size=ub.shape) < p_mut[None, :]
            ub = np.clip(ub + mm * rng.normal(0.0, 0.18, size=ub.shape), 0.0, 1.0)
            cands.append(self.problem.denormalize_to_int(ub))
            C_int = np.unique(np.vstack(cands), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in key_to_idx]
            if keep:
                C_int = C_int[keep]

            mu_c, sd_c, eta_c = pred_all(C_int)
            sig3_c = np.exp(0.5 * eta_c[:, 2])
            log_pfeas_c = norm.logcdf((self.problem.tau_e - mu_c[:, 2] - self.z_crit * sig3_c) / np.maximum(sd_c[:, 2], 1e-10))
            pfeas_c = np.exp(np.clip(log_pfeas_c, -60.0, 0.0))

            if np.any(feas_o):
                n1_o = (mu_o[feas_o, 0] - f1_min) / f1_span
                n2_o = (mu_o[feas_o, 1] - f2_min) / f2_span
                s_best = float(np.min(np.maximum(w1 * n1_o, w2 * n2_o) + 0.05 * (w1 * n1_o + w2 * n2_o)))

                n1_c = (mu_c[:, 0] - f1_min) / f1_span
                n2_c = (mu_c[:, 1] - f2_min) / f2_span
                s_mu = np.maximum(w1 * n1_c, w2 * n2_c) + 0.05 * (w1 * n1_c + w2 * n2_c)
                s_sd = np.sqrt((w1 * sd_c[:, 0] / f1_span) ** 2 + (w2 * sd_c[:, 1] / f2_span) ** 2) + 1e-8
                z_ei = (s_best - s_mu) / s_sd
                ei = np.maximum(s_sd * (z_ei * norm.cdf(z_ei) + norm.pdf(z_ei)), 0.0)
                score_new = np.log(np.maximum(ei, 1e-300)) + log_pfeas_c
                pick_new = int(np.argmax(score_new))
                best_ei_new = float(ei[pick_new] * pfeas_c[pick_new])
            else:
                pick_new = int(np.argmax(log_pfeas_c))
                best_ei_new = 0.0

            # Binois et al. (2019) Woodbury rank-1 variance-reduction lookahead replication:
            # Compare replicating a grey-zone boundary/Pareto design vs exploring C_int[pick_new].
            do_rep = False
            pick_rep = -1
            if np.any(feas_o) and (not het_models[2].is_hom or step % 4 == 0):
                grey = np.where((pfeas_o >= 0.15) & (pfeas_o <= 0.90) & (n_arr < 8))[0]
                if len(grey) > 0:
                    rep_scores = np.zeros(len(grey), dtype=float)
                    for pos_g, gi in enumerate(grey):
                        dv3 = het_models[2].rank1_replicate_var_reduction(int(gi))
                        frac_v = dv3 / max(float(sd_o[gi, 2] ** 2), 1e-10)
                        n1_g = (mu_o[gi, 0] - f1_min) / f1_span
                        n2_g = (mu_o[gi, 1] - f2_min) / f2_span
                        s_g = max(w1 * n1_g, w2 * n2_g) + 0.05 * (w1 * n1_g + w2 * n2_g)
                        # Value of resolving boundary uncertainty on competitive designs
                        prox = np.exp(-3.0 * max(s_g - s_best, 0.0))
                        ent_g = float(norm.pdf(norm.ppf(np.clip(pfeas_o[gi], 1e-5, 1.0 - 1e-5))))
                        rep_scores[pos_g] = 0.05 * prox * ent_g * frac_v
                    best_g_pos = int(np.argmax(rep_scores))
                    if rep_scores[best_g_pos] > best_ei_new and rep_scores[best_g_pos] > 1e-5:
                        do_rep = True
                        pick_rep = int(grey[best_g_pos])

            decision_times.append(time.perf_counter() - t_dec0)
            if do_rep and pick_rep >= 0:
                x_next = X_arr[pick_rep].copy()
                n_rep_steps += 1
            else:
                x_next = C_int[pick_new].copy()
            add_obs(x_next, self.problem.simulate(x_next, rng))
            evals_used += 1
            n_u = len(X_u)
            cadence_h = self.refit_hp_every if n_u <= 200 else (45 if n_u <= 400 else 80)
            do_hp_h = (step - last_hp_step) >= cadence_h
            if do_hp_h:
                last_hp_step = step
            fit_all(refit_hp=do_hp_h)

        fit_all(refit_hp=True)
        X_arr = np.asarray(X_u, dtype=int)
        mu_f, sd_f, eta_f = pred_all(X_arr)
        sig3_f = np.exp(0.5 * eta_f[:, 2])
        log_pfeas = norm.logcdf((self.problem.tau_e - mu_f[:, 2] - self.z_crit * sig3_f) / np.maximum(sd_f[:, 2], 1e-10))
        pfeas = np.exp(np.clip(log_pfeas, -60.0, 0.0))
        admit = pfeas >= 0.65
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            Xa, Fa = X_arr[admit], mu_f[admit, :2]
            rec_x = Xa[pareto_nondominated_mask(Fa)]
        else:
            rec_x = X_arr[int(np.argmax(log_pfeas)) : int(np.argmax(log_pfeas)) + 1]

        return MethodRunResult(
            method_name="hetGP-cParEGO",
            problem_name=self.problem.name,
            seed=seed,
            total_budget=N_tot,
            total_evals=evals_used,
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=np.unique(rec_x, axis=0),
            n_unique_designs=len(X_u),
            extra={"n_rep_steps": float(n_rep_steps), "is_hom_ch2": float(het_models[2].is_hom)},
            log_var3_pred_fn=lambda X_q: pred_all(X_q)[2][:, 2],
        )


# =============================================================================
# 7. SAAS-GP adapter (BoTorch + Pyro NUTS, moment-matched analytical EHVI)
# =============================================================================
class SAASBOCMOOBaseline:
    """Sparse Axis-Aligned Subspace Bayesian Optimization (SAASBO;
    Eriksson & Jankowiak 2021, UAI) extended to chance-constrained bi-objective
    discrete optimization via BoTorch's SaasFullyBayesianSingleTaskGP (half-Cauchy
    horseshoe sparsity prior fitted with Pyro NUTS). Acquisition uses a Gaussian
    approximation matching the mixture's first two moments, followed by 2D EHVI
    times feasibility probability; it is not exact mixture EHVI.

    Notes:
      - Between scheduled NUTS refits, each cached hyperparameter draw conditions
        on all observed data. Its mixture weight is held fixed, so this is not a
        new full-data hyperparameter posterior.
      - When n > max_nuts_points, NUTS hyperparameter sampling uses a stratified
        subsample of size max_nuts_points (recent plus uniformly selected earlier
        observations). Full-data targets use the same standardized output
        coordinates as their NUTS fit before conditional GP prediction.
      - A failed NUTS fit fails the run with its consumed observations attached;
        no deterministic or stale-draw fallback replaces a scheduled fit.
    """

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        total_budget: int = 500,
        refit_mcmc_every: int = 80,
        warmup_steps: int = 128,
        num_samples: int = 64,
        thinning: int = 8,
        max_tree_depth: int = 5,
        max_nuts_points: int = 160,
        n_cand_pool: int = 400,
    ):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.refit_mcmc_every = int(refit_mcmc_every)
        self.warmup_steps = int(warmup_steps)
        self.num_samples = int(num_samples)
        self.thinning = int(thinning)
        self.max_tree_depth = int(max_tree_depth)
        self.max_nuts_points = int(max_nuts_points)
        self.n_cand_pool = int(n_cand_pool)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        import pyro
        import torch
        from botorch.fit import fit_fully_bayesian_model_nuts
        from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
        from botorch.models.transforms.outcome import Standardize

        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        pyro.set_rng_seed(int(seed) % (2**31 - 1))
        dtype = torch.double
        d = self.problem.dim

        n_init = min(max(2 * d + 4, 24), int(0.25 * self.total_budget))
        X_obs = list(_lhd_int(self.problem, n_init, rng))
        Y_obs = [self.problem.simulate(x, rng) for x in X_obs]
        obs_keys = {tuple(int(v) for v in x) for x in X_obs}

        saved_mcmc: List[Optional[Dict[str, torch.Tensor]]] = [None, None, None]
        saved_outcome_states = [None, None, None]
        decision_times: List[float] = []
        last_noise_var3 = 0.01
        nuts_refits = 0
        nuts_output_fits = 0

        def _extract_mcmc(m_fit: SaasFullyBayesianSingleTaskGP) -> Dict[str, torch.Tensor]:
            return {
                "mean": m_fit.mean_module.constant.detach().clone(),
                "outputscale": m_fit.covar_module.outputscale.detach().clone(),
                "lengthscale": m_fit.covar_module.base_kernel.lengthscale.detach().clone(),
                "noise": m_fit.likelihood.noise_covar.noise.detach().clone(),
            }

        def fit_three_saas(X_arr: np.ndarray, Y_arr: np.ndarray, refit_mcmc: bool):
            nonlocal nuts_refits, nuts_output_fits
            U_full = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
            n_cur = len(X_arr)
            if refit_mcmc and n_cur > self.max_nuts_points:
                # Stratified subsample for NUTS hyperparameter inference only:
                # keep last 80 observations + uniform subsample of earlier points
                n_recent = min(80, self.max_nuts_points // 2)
                recent_idx = np.arange(n_cur - n_recent, n_cur)
                earlier = rng.choice(n_cur - n_recent, size=self.max_nuts_points - n_recent, replace=False)
                sub_idx = np.sort(np.concatenate([earlier, recent_idx]))
            else:
                sub_idx = np.arange(n_cur)

            ms = []
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                if refit_mcmc or any(s is None for s in saved_mcmc):
                    nuts_refits += 1
                for k in range(3):
                    yk_full = torch.tensor(Y_arr[:, k : k + 1], dtype=dtype)
                    if refit_mcmc or saved_mcmc[k] is None:
                        m_fit = SaasFullyBayesianSingleTaskGP(
                            train_X=U_full[sub_idx],
                            train_Y=yk_full[sub_idx],
                            outcome_transform=Standardize(m=1),
                        )
                        try:
                            fit_fully_bayesian_model_nuts(
                                m_fit,
                                max_tree_depth=self.max_tree_depth,
                                warmup_steps=self.warmup_steps,
                                num_samples=self.num_samples,
                                thinning=self.thinning,
                                disable_progbar=True,
                            )
                            saved_mcmc[k] = _extract_mcmc(m_fit)
                            saved_outcome_states[k] = {
                                name: value.detach().clone()
                                for name, value in m_fit.outcome_transform.state_dict().items()
                            }
                            nuts_output_fits += 1
                            del m_fit
                            pyro.clear_param_store()
                        except Exception as exc:
                            raise BaselineFitError.from_observations(
                                "SAASBO-cMOO", seed, k, X_arr, Y_arr, exc
                            ) from exc
                    # Conditional prediction uses all observations in the saved
                    # NUTS subset/refit output coordinates.
                    m_k = _saas_gp_with_cached_samples(
                        U_full, yk_full, saved_mcmc[k], saved_outcome_states[k]
                    )
                    ms.append(m_k)
            return ms

        def predict_mixture(m_k: SaasFullyBayesianSingleTaskGP, U_q: torch.Tensor) -> Tuple[np.ndarray, np.ndarray]:
            with torch.no_grad():
                post = m_k.posterior(U_q)
                # Law of Total Expectation & Total Variance over MCMC batch dim=0
                pm = post.mean.squeeze(-1)        # [S, K]
                pv = post.variance.squeeze(-1)    # [S, K]
                mu = pm.mean(dim=0).numpy()
                var = (pv.mean(dim=0) + pm.var(dim=0, unbiased=False)).numpy()
                sd = np.sqrt(np.maximum(var, 1e-10))
            return mu, sd

        n_steps = self.total_budget - len(X_obs)
        for step in range(n_steps):
            t_dec0 = time.perf_counter()
            X_arr = np.asarray(X_obs, dtype=int)
            Y_arr = np.asarray(Y_obs, dtype=float)
            do_mcmc = (step == 0) or (step % self.refit_mcmc_every == 0)
            models = fit_three_saas(X_arr, Y_arr, refit_mcmc=do_mcmc)

            with torch.no_grad():
                std_y3 = float(models[2].outcome_transform.stdvs.item())
                raw_noise_var3 = max(
                    float(models[2].likelihood.noise_covar.noise.mean().item()) * (std_y3 ** 2),
                    1e-7,
                )
                last_noise_var3 = raw_noise_var3
                sig3_hat = np.sqrt(raw_noise_var3)

                # Combine inverse median MCMC lengthscales across objectives & constraint for focused local mutation
                inv_ls = np.zeros(d, dtype=float)
                for mk in models:
                    ls_med = mk.covar_module.base_kernel.lengthscale.median(dim=0).values.squeeze(0).numpy()
                    inv_ls += 1.0 / np.maximum(ls_med, 1e-3)
                coord_probs = inv_ls / (np.sum(inv_ls) + 1e-12)

            U_obs_t = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
            m1_obs, _ = predict_mixture(models[0], U_obs_t)
            m2_obs, _ = predict_mixture(models[1], U_obs_t)
            m3_obs, s3_obs = predict_mixture(models[2], U_obs_t)
            log_pfeas_obs = norm.logcdf((self.problem.tau_e - m3_obs - self.z_crit * sig3_hat) / s3_obs)
            pfeas_obs = np.exp(np.clip(log_pfeas_obs, -60.0, 0.0))

            feas_idx = np.where(pfeas_obs >= 0.55)[0]
            cands_list = [_lhd_int(self.problem, self.n_cand_pool // 2, rng)]
            if len(feas_idx) > 0:
                nd = pareto_nondominated_mask(np.column_stack([m1_obs[feas_idx], m2_obs[feas_idx]]))
                leaders = X_arr[feas_idx[nd]]
            else:
                leaders = X_arr[np.argsort(-log_pfeas_obs)[: min(8, len(X_arr))]]

            # SAAS-informed local perturbations around Pareto leaders (focuses on short-lengthscale coords)
            n_loc = self.n_cand_pool // 2
            base = leaders[rng.integers(0, len(leaders), size=n_loc)]
            u_base = self.problem.normalize(base)
            # Expected ~3 mutated coordinates weighted by SAAS relevance (with floor 0.5/d for coverage)
            p_mut = np.clip(0.5 / d + 2.5 * coord_probs, 0.02, 0.75)
            mut_mask = rng.uniform(0.0, 1.0, size=u_base.shape) < p_mut[None, :]
            u_mut = np.clip(u_base + mut_mask * rng.normal(0.0, 0.18, size=u_base.shape), 0.0, 1.0)
            cands_list.append(self.problem.denormalize_to_int(u_mut))
            C_int = np.unique(np.vstack(cands_list), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in obs_keys]
            if keep:
                C_int = C_int[keep]

            U_cand_t = torch.tensor(self.problem.normalize(C_int), dtype=dtype)
            m1_c, s1_c = predict_mixture(models[0], U_cand_t)
            m2_c, s2_c = predict_mixture(models[1], U_cand_t)
            m3_c, s3_c = predict_mixture(models[2], U_cand_t)
            log_pfeas_c = norm.logcdf((self.problem.tau_e - m3_c - self.z_crit * sig3_hat) / s3_c)

            if len(feas_idx) > 0:
                pf_obs = np.column_stack([m1_obs[feas_idx], m2_obs[feas_idx]])
                pf_obs = pf_obs[pareto_nondominated_mask(pf_obs)]
                ehvi_c = exact_ehvi_2d_batch(m1_c, s1_c, m2_c, s2_c, pf_obs, self.problem.hv_ref)
                pick_idx = int(np.argmax(np.log(np.maximum(ehvi_c, 1e-300)) + log_pfeas_c))
            else:
                pick_idx = int(np.argmax(log_pfeas_c))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick_idx].copy()
            y_next = self.problem.simulate(x_next, rng)
            X_obs.append(x_next)
            Y_obs.append(y_next)
            obs_keys.add(tuple(int(v) for v in x_next))
            del models
            if step % 10 == 9:
                gc.collect()

        # Final recommendation from terminal SAASBO NUTS posterior
        X_arr = np.asarray(X_obs, dtype=int)
        Y_arr = np.asarray(Y_obs, dtype=float)
        models = fit_three_saas(X_arr, Y_arr, refit_mcmc=True)
        with torch.no_grad():
            std_y3 = float(models[2].outcome_transform.stdvs.item())
            last_noise_var3 = max(
                float(models[2].likelihood.noise_covar.noise.mean().item()) * (std_y3 ** 2),
                1e-7,
            )
            sig3_hat = np.sqrt(last_noise_var3)
        U_all = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
        m1, _ = predict_mixture(models[0], U_all)
        m2, _ = predict_mixture(models[1], U_all)
        m3, s3 = predict_mixture(models[2], U_all)
        log_pfeas = norm.logcdf((self.problem.tau_e - m3 - self.z_crit * sig3_hat) / s3)
        pfeas = np.exp(np.clip(log_pfeas, -60.0, 0.0))

        admit = pfeas >= 0.60
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            X_a = X_arr[admit]
            F_a = np.column_stack([m1[admit], m2[admit]])
            rec_x = X_a[pareto_nondominated_mask(F_a)]
        else:
            rec_x = X_arr[int(np.argmax(log_pfeas)) : int(np.argmax(log_pfeas)) + 1]

        const_eta3 = float(np.log(last_noise_var3))
        return MethodRunResult(
            method_name="SAASBO-cMOO",
            problem_name=self.problem.name,
            seed=seed,
            total_budget=self.total_budget,
            total_evals=len(X_obs),
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=np.unique(rec_x, axis=0),
            n_unique_designs=len(obs_keys),
            extra={
                "fitted_sig3": float(sig3_hat),
                "nuts_refits": float(nuts_refits),
                "nuts_output_fits": float(nuts_output_fits),
                "nuts_failures": 0.0,
            },
            log_var3_pred_fn=lambda X_q, c=const_eta3: np.full(len(X_q), c, dtype=float),
        )


# =============================================================================
# 8. SK-MOO-MOCBA: Stochastic Kriging + Chance-Constrained EHVI + MOCBA
#    (Rojas-Gonzalez, Jalali & Van Nieuwenhuyse 2020 EJOR; Ankenman et al. 2010 OR;
#     Lee et al. 2010 IEEE TAC)
# =============================================================================
class SKMOOMOCBABaseline:
    """Direct Operations Research nearest-neighbor baseline adapting Rojas-Gonzalez,
    Jalali & Van Nieuwenhuyse (2020, European Journal of Operational Research, 284(1):212-226)
    to discrete chance-constrained bi-objective simulation optimization:

      1. Stochastic Kriging (Ankenman, Nelson & Staum 2010, Operations Research):
         - Full-d ARD Matern-5/2 auxiliary Ordinary Kriging metamodel on unbiased
           log sample variances log(s^2_{i,k}) - (psi(df/2) - log(df/2)).
         - Full-d ARD Matern-5/2 Stochastic Kriging mean GP with explicit intrinsic
           variance diagonal Sigma_eps = diag(sigma^2_k(x_i) / n_i) via BoTorch
           SingleTaskGP(..., train_Yvar=V_k).
      2. Sequential Search + MOCBA Budget Allocation (Lee et al. 2010; Rojas-Gonzalez 2020):
         - Infill search selects new discrete designs maximizing chance-constrained 2D EHVI,
           evaluating each new design with r_infill=2 initial replications so intrinsic
           variance is directly observable.
         - Periodic MOCBA allocation (every 2 infill designs + final 15% confirmation budget)
           allocates replications across Pareto, dominated, and chance-boundary designs using
           the multi-objective OCBA dominance-gap + boundary-feasibility ratio rules.
    """

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        total_budget: int = 500,
        refit_hp_every: int = 12,
        n_cand_pool: int = 400,
    ):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.refit_hp_every = int(refit_hp_every)
        self.n_cand_pool = int(n_cand_pool)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        import torch
        from botorch.fit import fit_gpytorch_mll
        from botorch.models import SingleTaskGP
        from botorch.models.transforms.outcome import Standardize
        from gpytorch.mlls import ExactMarginalLogLikelihood

        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        torch.manual_seed(seed)
        dtype = torch.double
        N_tot = self.total_budget
        d = self.problem.dim

        # Replicate-aggregated archive (Welford mean & SSE)
        key_to_idx: Dict[Tuple[int, ...], int] = {}
        X_u: List[np.ndarray] = []
        counts: List[int] = []
        y_mean: List[np.ndarray] = []
        y_sse: List[np.ndarray] = []

        def add_obs(x_int: np.ndarray, y: np.ndarray) -> int:
            key = tuple(int(v) for v in x_int)
            idx = key_to_idx.get(key)
            if idx is None:
                idx = len(X_u)
                key_to_idx[key] = idx
                X_u.append(x_int.copy())
                counts.append(1)
                y_mean.append(y.copy())
                y_sse.append(np.zeros(3, dtype=float))
            else:
                nn = counts[idx] + 1
                dl = y - y_mean[idx]
                y_mean[idx] = y_mean[idx] + dl / nn
                y_sse[idx] = y_sse[idx] + dl * (y - y_mean[idx])
                counts[idx] = nn
            return idx

        # Stage 1: Space-filling LHD initial design with r0=3 replicates per point (SK anchor)
        m0 = max(12, min(26, int(round((0.20 * N_tot) / 3.0))))
        X_init = _lhd_int(self.problem, m0, rng)
        evals_used = 0
        for x in X_init:
            for _ in range(3):
                if evals_used < N_tot:
                    add_obs(x, self.problem.simulate(x, rng))
                    evals_used += 1

        # Cached hyperparameters for auxiliary log-var GPs and SK mean GPs
        var_states: List[Optional[dict]] = [None, None, None]
        var_is_det: List[bool] = [False, False, False]
        var_const_eta: List[float] = [-12.0, -12.0, -12.0]
        sk_hp_cache: List[Optional[dict]] = [None, None, None]  # {mean_const, ls, ot_state}

        def fit_sk_models(refit_hp: bool):
            X_arr = np.asarray(X_u, dtype=int)
            n_arr = np.asarray(counts, dtype=int)
            Y_arr = np.asarray(y_mean, dtype=float)
            SSE = np.asarray(y_sse, dtype=float)
            U_all = self.problem.normalize(X_arr)
            U_t = torch.tensor(U_all, dtype=dtype)

            rep_mask = n_arr >= 2
            U_rep_t = torch.tensor(U_all[rep_mask], dtype=dtype)
            df = (n_arr[rep_mask] - 1).astype(float)
            bias_c = digamma(0.5 * df) - np.log(0.5 * df)

            var_models = [None, None, None]
            sk_models = [None, None, None]
            sig2_all = np.zeros((len(X_arr), 3), dtype=float)

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                # 1) Auxiliary ARD Ordinary Kriging on unbiased log sample variances
                for k in range(3):
                    s2_rep = SSE[rep_mask, k] / df
                    if float(np.max(s2_rep)) < 1e-9:
                        var_is_det[k] = True
                        var_const_eta[k] = -14.0
                        sig2_all[:, k] = 1e-6
                        continue
                    var_is_det[k] = False
                    # Floor zero-SSE points (e.g. clamped draws) using positive median fraction
                    pos_s2 = s2_rep[s2_rep > 1e-9]
                    s2_floor = max(float(np.median(pos_s2)) * 0.05, 1e-7) if len(pos_s2) else 1e-7
                    w_k = np.clip(np.log(np.maximum(s2_rep, s2_floor)) - bias_c, -13.0, 5.0)
                    if float(np.std(w_k)) < 1e-5:
                        var_const_eta[k] = float(np.mean(w_k))
                        sig2_all[:, k] = float(np.exp(var_const_eta[k]))
                        continue
                    wk_t = torch.tensor(w_k[:, None], dtype=dtype)
                    vm_k = _single_task_gp_with_cached_state(
                        U_rep_t, wk_t, None if (refit_hp or var_states[k] is None) else var_states[k]
                    )
                    if refit_hp or var_states[k] is None:
                        try:
                            fit_gpytorch_mll(
                                ExactMarginalLogLikelihood(vm_k.likelihood, vm_k),
                                optimizer_kwargs={"options": {"maxiter": 40}},
                            )
                            var_states[k] = {
                                kk: vv.detach().clone() for kk, vv in vm_k.state_dict().items()
                            }
                        except Exception as exc:
                            raise BaselineFitError.from_observations(
                                "SK-MOO-MOCBA", seed, k, X_arr, Y_arr, exc
                            ) from exc
                    vm_k.eval()
                    var_models[k] = vm_k
                    with torch.no_grad():
                        eta_hat = np.clip(vm_k.posterior(U_t).mean.squeeze(-1).numpy(), -13.0, 5.0)
                    sig2_meta = np.exp(eta_hat)
                    # Ankenman et al. (2010) empirical-metamodel blend for well-replicated points
                    w_emp = np.where(n_arr >= 5, (n_arr - 1.0) / (n_arr + 5.0), 0.0)
                    s2_full = np.zeros(len(X_arr), dtype=float)
                    s2_full[rep_mask] = np.maximum(s2_rep, s2_floor)
                    sig2_all[:, k] = np.maximum((1.0 - w_emp) * sig2_meta + w_emp * s2_full, 1e-7)

                # 2) Exact ARD Stochastic Kriging mean GP with explicit intrinsic diagonal V_k = sig2 / n_i
                for k in range(3):
                    yk_t = torch.tensor(Y_arr[:, k : k + 1], dtype=dtype)
                    vk_np = np.maximum(sig2_all[:, k] / np.maximum(n_arr.astype(float), 1.0), 1e-6)
                    vk_t = torch.tensor(vk_np[:, None], dtype=dtype)
                    if refit_hp or sk_hp_cache[k] is None:
                        mk = SingleTaskGP(
                            train_X=U_t,
                            train_Y=yk_t,
                            train_Yvar=vk_t,
                            outcome_transform=Standardize(m=1),
                        )
                        try:
                            fit_gpytorch_mll(
                                ExactMarginalLogLikelihood(mk.likelihood, mk),
                                optimizer_kwargs={"options": {"maxiter": 45}},
                            )
                        except Exception as exc:
                            raise BaselineFitError.from_observations(
                                "SK-MOO-MOCBA", seed, k, X_arr, Y_arr, exc
                            ) from exc
                        sk_hp_cache[k] = {
                            "mean_state": {
                                kk: vv.detach().clone() for kk, vv in mk.mean_module.state_dict().items()
                            },
                            "covar_state": {
                                kk: vv.detach().clone() for kk, vv in mk.covar_module.state_dict().items()
                            },
                            "ot_state": {
                                kk: vv.detach().clone() for kk, vv in mk.outcome_transform.state_dict().items()
                            },
                        }
                    else:
                        # Condition cached ARD SK hyperparameters on all observations + updated V_k
                        # in the exact standardized output coordinates of the last fit.
                        cache = sk_hp_cache[k]
                        ot = Standardize(m=1)
                        ot.load_state_dict(cache["ot_state"])
                        ot.eval()
                        y_std, v_std = ot(yk_t, vk_t)
                        mk = SingleTaskGP(
                            train_X=U_t,
                            train_Y=y_std,
                            train_Yvar=v_std,
                            outcome_transform=None,
                        )
                        mk.mean_module.load_state_dict(cache["mean_state"])
                        mk.covar_module.load_state_dict(cache["covar_state"])
                        mk.outcome_transform = ot
                    mk.eval()
                    sk_models[k] = mk
            return sk_models, var_models, sig2_all

        def pred_sk(sk_models, var_models, X_q: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
            Uq_t = torch.tensor(self.problem.normalize(X_q), dtype=dtype)
            K = len(X_q)
            mu = np.zeros((K, 3), dtype=float)
            sd = np.zeros((K, 3), dtype=float)
            eta = np.zeros((K, 3), dtype=float)
            with torch.no_grad():
                for k in range(3):
                    pk = sk_models[k].posterior(Uq_t)
                    mu[:, k] = pk.mean.squeeze(-1).numpy()
                    sd[:, k] = np.sqrt(np.maximum(pk.variance.squeeze(-1).numpy(), 1e-10))
                    if var_models[k] is not None:
                        eta[:, k] = np.clip(var_models[k].posterior(Uq_t).mean.squeeze(-1).numpy(), -13.0, 5.0)
                    else:
                        eta[:, k] = var_const_eta[k]
            return mu, sd, eta

        def pick_mocba_design(
            mu_o: np.ndarray,
            sig2_o: np.ndarray,
            pfeas_o: np.ndarray,
            n_arr: np.ndarray,
            max_rep: int = 12,
        ) -> int:
            """MOCBA (Lee et al. 2010; Rojas-Gonzalez et al. 2020) + chance-boundary allocation."""
            m_cur = len(n_arr)
            eligible = n_arr < max_rep
            if not np.any(eligible):
                return int(np.argmin(n_arr))

            alpha_pareto = np.zeros(m_cur, dtype=float)
            feas_idx = np.where(pfeas_o >= 0.50)[0]
            if len(feas_idx) >= 2:
                nd_m = pareto_nondominated_mask(mu_o[feas_idx, :2])
                sp = feas_idx[nd_m]
                sd_set = feas_idx[~nd_m]
                if len(sd_set) > 0 and len(sp) > 0:
                    dom_parent = {}
                    for i in sd_set:
                        # Closest dominating Pareto design j*(i) by normalized gap (Lee et al. 2010)
                        best_j = int(sp[0])
                        best_gap = np.inf
                        best_k = 0
                        for j in sp:
                            g0 = (mu_o[i, 0] - mu_o[j, 0]) / np.sqrt(sig2_o[i, 0] + sig2_o[j, 0] + 1e-8)
                            g1 = (mu_o[i, 1] - mu_o[j, 1]) / np.sqrt(sig2_o[i, 1] + sig2_o[j, 1] + 1e-8)
                            if g0 >= g1:
                                g_ij, k_ij = g0, 0
                            else:
                                g_ij, k_ij = g1, 1
                            if g_ij < best_gap:
                                best_gap = g_ij
                                best_j = int(j)
                                best_k = k_ij
                        dom_parent[int(i)] = best_j
                        diff_ik = mu_o[i, best_k] - mu_o[best_j, best_k]
                        alpha_pareto[i] = (sig2_o[i, best_k] + sig2_o[best_j, best_k] + 1e-6) / max(
                            diff_ik ** 2, 1e-4
                        )
                    for j in sp:
                        children = [i for i, p_j in dom_parent.items() if p_j == int(j)]
                        if children:
                            s_j = sig2_o[j, 0] + sig2_o[j, 1] + 1e-6
                            acc = sum(
                                (s_j / (sig2_o[i, 0] + sig2_o[i, 1] + 1e-6)) * (alpha_pareto[i] ** 2)
                                for i in children
                            )
                            alpha_pareto[j] = float(np.sqrt(max(acc, 1e-12)))
                        else:
                            alpha_pareto[j] = float(np.sqrt(sig2_o[j, 0] + sig2_o[j, 1] + 1e-6))
                elif len(sp) > 0:
                    alpha_pareto[sp] = np.sqrt(sig2_o[sp, 0] + sig2_o[sp, 1] + 1e-6)

            # Chance-constraint boundary OCBA weights
            alpha_feas = np.zeros(m_cur, dtype=float)
            sig3 = np.sqrt(np.maximum(sig2_o[:, 2], 1e-8))
            margin = mu_o[:, 2] + self.z_crit * sig3 - self.problem.tau_e
            bnd = np.where((pfeas_o >= 0.12) & (pfeas_o <= 0.92))[0]
            if len(bnd) > 0:
                alpha_feas[bnd] = sig2_o[bnd, 2] / np.maximum(margin[bnd] ** 2, 1e-3)
            else:
                # If no boundary points yet, allocate toward least-infeasible / highest-uncertainty points
                alpha_feas = sig2_o[:, 2] / np.maximum(margin ** 2, 1e-3)

            sum_p = float(np.sum(alpha_pareto))
            sum_f = float(np.sum(alpha_feas))
            if sum_p > 1e-12 and sum_f > 1e-12:
                target = 0.5 * (alpha_pareto / sum_p) + 0.5 * (alpha_feas / sum_f)
            elif sum_f > 1e-12:
                target = alpha_feas / sum_f
            elif sum_p > 1e-12:
                target = alpha_pareto / sum_p
            else:
                target = np.full(m_cur, 1.0 / m_cur, dtype=float)

            cur_frac = n_arr.astype(float) / max(float(np.sum(n_arr)), 1.0)
            deficit = np.where(eligible, target - cur_frac, -1e9)
            return int(np.argmax(deficit))

        sk_models, var_models, sig2_obs = fit_sk_models(refit_hp=True)
        decision_times: List[float] = []
        n_confirm_reserve = max(10, int(round(0.15 * N_tot)))
        n_search_limit = N_tot - n_confirm_reserve
        n_infill_steps = 0
        n_mocba_reps = 0
        cycle_idx = 0

        # Main alternating Search (Infill) + Periodic MOCBA loop
        while evals_used < n_search_limit:
            t_dec0 = time.perf_counter()
            cycle_idx += 1
            X_arr = np.asarray(X_u, dtype=int)
            n_arr = np.asarray(counts, dtype=int)
            mu_o, sd_o, eta_o = pred_sk(sk_models, var_models, X_arr)
            sig3_o = np.exp(0.5 * eta_o[:, 2])
            log_pfeas_o = norm.logcdf(
                (self.problem.tau_e - mu_o[:, 2] - self.z_crit * sig3_o) / np.maximum(sd_o[:, 2], 1e-10)
            )
            pfeas_o = np.exp(np.clip(log_pfeas_o, -60.0, 0.0))

            # Every 3rd cycle, run a 2-rep MOCBA refinement batch (Rojas-Gonzalez et al. 2020)
            if cycle_idx % 3 == 0:
                pick_m = pick_mocba_design(mu_o, np.exp(eta_o), pfeas_o, n_arr)
                decision_times.append(time.perf_counter() - t_dec0)
                add_obs(X_arr[pick_m], self.problem.simulate(X_arr[pick_m], rng))
                evals_used += 1
                n_mocba_reps += 1
                sk_models, var_models, sig2_obs = fit_sk_models(
                    refit_hp=(cycle_idx % self.refit_hp_every == 0)
                )
                continue

            # Infill Search step: Chance-Constrained 2D EHVI on discrete candidate pool
            feas_o = pfeas_o >= 0.55
            cands = [_lhd_int(self.problem, self.n_cand_pool // 2, rng)]
            if np.any(feas_o):
                nd = pareto_nondominated_mask(mu_o[feas_o, :2])
                leaders = X_arr[feas_o][nd]
            else:
                leaders = X_arr[np.argsort(-log_pfeas_o)[: min(8, len(X_arr))]]
            # ARD-informed local perturbations around SK Pareto / safest leaders
            inv_ls = np.zeros(d, dtype=float)
            for k in range(3):
                ls_k = sk_models[k].covar_module.lengthscale.detach().cpu().numpy().ravel()
                if len(ls_k) == d:
                    inv_ls += 1.0 / np.maximum(ls_k, 0.05)
            coord_p = inv_ls / (np.sum(inv_ls) + 1e-12) if np.sum(inv_ls) > 0 else np.full(d, 1.0 / d)
            base = leaders[rng.integers(0, len(leaders), size=self.n_cand_pool // 2)]
            ub = self.problem.normalize(base)
            p_mut = np.clip(0.5 / d + 2.5 * coord_p, 0.02, 0.70)
            mm = rng.uniform(0.0, 1.0, size=ub.shape) < p_mut[None, :]
            ub = np.clip(ub + mm * rng.normal(0.0, 0.18, size=ub.shape), 0.0, 1.0)
            cands.append(self.problem.denormalize_to_int(ub))
            C_int = np.unique(np.vstack(cands), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in key_to_idx]
            if keep:
                C_int = C_int[keep]

            mu_c, sd_c, eta_c = pred_sk(sk_models, var_models, C_int)
            sig3_c = np.exp(0.5 * eta_c[:, 2])
            log_pfeas_c = norm.logcdf(
                (self.problem.tau_e - mu_c[:, 2] - self.z_crit * sig3_c) / np.maximum(sd_c[:, 2], 1e-10)
            )
            if np.any(feas_o):
                pf_o = mu_o[feas_o, :2]
                pf_o = pf_o[pareto_nondominated_mask(pf_o)]
                ehvi_c = exact_ehvi_2d_batch(mu_c[:, 0], sd_c[:, 0], mu_c[:, 1], sd_c[:, 1], pf_o, self.problem.hv_ref)
                pick = int(np.argmax(np.log(np.maximum(ehvi_c, 1e-300)) + log_pfeas_c))
            else:
                pick = int(np.argmax(log_pfeas_c))

            decision_times.append(time.perf_counter() - t_dec0)
            x_new = C_int[pick].copy()
            # Evaluate r_infill=2 initial replicates so SK gets intrinsic variance observation!
            r_infill = min(2, n_search_limit - evals_used)
            for _ in range(max(1, r_infill)):
                add_obs(x_new, self.problem.simulate(x_new, rng))
                evals_used += 1
            n_infill_steps += 1
            sk_models, var_models, sig2_obs = fit_sk_models(
                refit_hp=(cycle_idx % self.refit_hp_every == 0)
            )
            if cycle_idx % 15 == 0:
                gc.collect()

        # Final 15% MOCBA confirmation phase over observed archive
        refit_mid = evals_used + max(1, (N_tot - evals_used) // 2)
        while evals_used < N_tot:
            X_arr = np.asarray(X_u, dtype=int)
            n_arr = np.asarray(counts, dtype=int)
            mu_o, sd_o, eta_o = pred_sk(sk_models, var_models, X_arr)
            sig3_o = np.exp(0.5 * eta_o[:, 2])
            pfeas_o = np.exp(
                np.clip(
                    norm.logcdf((self.problem.tau_e - mu_o[:, 2] - self.z_crit * sig3_o) / np.maximum(sd_o[:, 2], 1e-10)),
                    -60.0,
                    0.0,
                )
            )
            pick_m = pick_mocba_design(mu_o, np.exp(eta_o), pfeas_o, n_arr, max_rep=16)
            add_obs(X_arr[pick_m], self.problem.simulate(X_arr[pick_m], rng))
            evals_used += 1
            n_mocba_reps += 1
            if evals_used == refit_mid or evals_used % 5 == 0 or evals_used == N_tot:
                sk_models, var_models, sig2_obs = fit_sk_models(refit_hp=(evals_used == refit_mid or evals_used == N_tot))

        # Final recommendation from terminal SK posterior
        X_arr = np.asarray(X_u, dtype=int)
        mu_f, sd_f, eta_f = pred_sk(sk_models, var_models, X_arr)
        sig3_f = np.exp(0.5 * eta_f[:, 2])
        log_pfeas = norm.logcdf((self.problem.tau_e - mu_f[:, 2] - self.z_crit * sig3_f) / np.maximum(sd_f[:, 2], 1e-10))
        pfeas = np.exp(np.clip(log_pfeas, -60.0, 0.0))
        admit = pfeas >= 0.65
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            Xa, Fa = X_arr[admit], mu_f[admit, :2]
            rec_x = Xa[pareto_nondominated_mask(Fa)]
        else:
            rec_x = X_arr[int(np.argmax(log_pfeas)) : int(np.argmax(log_pfeas)) + 1]

        return MethodRunResult(
            method_name="SK-MOO-MOCBA",
            problem_name=self.problem.name,
            seed=seed,
            total_budget=N_tot,
            total_evals=evals_used,
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=np.unique(rec_x, axis=0),
            n_unique_designs=len(X_u),
            extra={"n_infill_steps": float(n_infill_steps), "n_mocba_reps": float(n_mocba_reps)},
            log_var3_pred_fn=lambda X_q: pred_sk(sk_models, var_models, X_q)[2][:, 2],
        )
