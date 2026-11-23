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
    "BoTorch-qLogNEHVI": "BoTorch mixed EHVI/qLogNEHVI",
    "MORBO-c": "MORBO-inspired local GP",
    "SAASBO-cMOO": "SAAS-GP with moment-matched EHVI",
    "hetGP-cParEGO": "Replicated variance-GP ParEGO",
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
    from botorch.models import SingleTaskGP
    from botorch.models.transforms.outcome import Standardize

    model = SingleTaskGP(train_X, train_Y, outcome_transform=Standardize(m=1))
    if state is not None:
        model.load_state_dict(state)
        model.outcome_transform.eval()
        transformed_Y, _ = model.outcome_transform(train_Y)
        model.set_train_data(targets=transformed_Y.squeeze(-1), strict=False)
    return model


def _saas_gp_with_cached_samples(train_X, train_Y, samples, outcome_state):
    """Condition cached NUTS draws on all data in their original output units.

    Retaining the NUTS fit's coordinates also retains its noise lower bound;
    rescaling draws into fresh Standardize coordinates could otherwise clip
    noise a second time when BoTorch loads the samples.
    """
    from botorch.models.fully_bayesian import SaasFullyBayesianSingleTaskGP
    from botorch.models.transforms.outcome import Standardize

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
# 1. BoTorch GP with scheduled analytical EHVI / qLogNEHVI
# =============================================================================
class BoTorchQLogNEHVIBaseline:
    """BoTorch GP adapter with feasibility-weighted EHVI and scheduled qLogNEHVI.

    Every fifth step, when the feasible baseline contains at most 45 points,
    qLogNEHVI ranks 24 candidates pre-screened by analytical EHVI. Other steps
    use analytical EHVI. A qLogNEHVI numerical failure uses that same analytical
    score and is counted explicitly in the run result.
    """

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        total_budget: int = 500,
        refit_hyper_every: int = 15,
        n_cand_pool: int = 400,
    ):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.refit_hyper_every = int(refit_hyper_every)
        self.n_cand_pool = int(n_cand_pool)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        import torch
        from botorch.acquisition.multi_objective.logei import (
            qLogNoisyExpectedHypervolumeImprovement,
        )
        from botorch.acquisition.multi_objective.objective import GenericMCMultiOutputObjective
        from botorch.fit import fit_gpytorch_mll
        from botorch.models import ModelListGP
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
                            raise BaselineFitError.from_observations("BoTorch-qLogNEHVI", seed, k, X_arr, Y_arr, exc) from exc
                        saved_states[k] = {kk: vv.detach().clone() for kk, vv in m_k.state_dict().items()}
                    m_k.eval()
                    ms.append(m_k)
            return ms

        # Reference point for BoTorch (maximization -> negate objectives & ref_point!)
        ref_pt_max = torch.tensor(
            [-float(self.problem.hv_ref[0]), -float(self.problem.hv_ref[1])], dtype=dtype
        )

        n_steps = self.total_budget - len(X_obs)
        for step in range(n_steps):
            t_dec0 = time.perf_counter()
            X_arr = np.asarray(X_obs, dtype=int)
            Y_arr = np.asarray(Y_obs, dtype=float)
            do_hp = (step == 0) or (step % self.refit_hyper_every == 0)
            models = fit_three_gps(X_arr, Y_arr, refit_hp=do_hp)

            # Extract fitted homoscedastic noise std of constraint GP (in original Y3 scale)
            with torch.no_grad():
                # Standardize transform scales Y by std_y; true noise variance in raw space:
                std_y3 = float(models[2].outcome_transform.stdvs.item())
                raw_noise_var3 = max(float(models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7)
                last_noise_var3 = raw_noise_var3
                sig3_hat = np.sqrt(raw_noise_var3)

                U_obs_t = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
                p3_obs = models[2].posterior(U_obs_t)
                m3_obs = p3_obs.mean.squeeze(-1).numpy()
                s3_obs = np.sqrt(np.maximum(p3_obs.variance.squeeze(-1).numpy(), 1e-10))
                pfeas_obs = norm.cdf((self.problem.tau_e - m3_obs - self.z_crit * sig3_hat) / s3_obs)

                p1_obs = models[0].posterior(U_obs_t).mean.squeeze(-1).numpy()
                p2_obs = models[1].posterior(U_obs_t).mean.squeeze(-1).numpy()

            # Build discrete candidate pool: local mutations around best observed + global Sobol/LHD
            feas_idx = np.where(pfeas_obs >= 0.55)[0]
            cands_list = [_lhd_int(self.problem, self.n_cand_pool // 2, rng)]
            if len(feas_idx) > 0:
                nd = pareto_nondominated_mask(np.column_stack([p1_obs[feas_idx], p2_obs[feas_idx]]))
                leaders = X_arr[feas_idx[nd]]
            else:
                leaders = X_arr[np.argsort(-pfeas_obs)[: min(8, len(X_arr))]]
            # Local perturbations around leaders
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
                pfeas_c = np.clip(
                    norm.cdf((self.problem.tau_e - m3_c - self.z_crit * sig3_hat) / s3_c),
                    1e-12,
                    1.0,
                )

                # Analytical EHVI under the two independent GP marginals.
                post1 = models[0].posterior(U_cand_t)
                post2 = models[1].posterior(U_cand_t)
                m1_c = post1.mean.squeeze(-1).numpy()
                s1_c = np.sqrt(np.maximum(post1.variance.squeeze(-1).numpy(), 1e-10))
                m2_c = post2.mean.squeeze(-1).numpy()
                s2_c = np.sqrt(np.maximum(post2.variance.squeeze(-1).numpy(), 1e-10))

            if len(feas_idx) > 0:
                pf_obs = np.column_stack([p1_obs[feas_idx], p2_obs[feas_idx]])
                pf_obs = pf_obs[pareto_nondominated_mask(pf_obs)]
                # Pre-screen candidates with analytical EHVI times feasibility.
                ehvi_c = exact_ehvi_2d_batch(m1_c, s1_c, m2_c, s2_c, pf_obs, self.problem.hv_ref)
                log_acq = np.log(np.maximum(ehvi_c, 1e-300)) + np.log(pfeas_c)
                if len(feas_idx) <= 45 and step % 5 == 0:
                    # Direct BoTorch qLogNEHVI evaluation on top-24 discrete candidates
                    top_k = np.argsort(-log_acq)[: min(24, len(C_int))]
                    qlog_attempts += 1
                    try:
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore")
                            U_f = torch.tensor(self.problem.normalize(X_arr[feas_idx]), dtype=dtype)
                            # Negate posterior samples, not training data or saved
                            # Standardize state; covariance and output means then
                            # retain exactly the same fitted model.
                            mlist = ModelListGP(models[0], models[1])
                            acqf = qLogNoisyExpectedHypervolumeImprovement(
                                model=mlist,
                                ref_point=ref_pt_max,
                                X_baseline=U_f,
                                objective=GenericMCMultiOutputObjective(_negate_objectives),
                                prune_baseline=True,
                            )
                            with torch.no_grad():
                                qvals = acqf(U_cand_t[top_k].unsqueeze(1)).numpy()
                            comb_q = qvals + np.log(pfeas_c[top_k])
                            pick_idx = int(top_k[int(np.argmax(comb_q))])
                    except Exception as exc:
                        qlog_fallbacks += 1
                        warnings.warn(
                            f"qLogNEHVI used analytical EHVI at seed={seed}, step={step}: "
                            f"{type(exc).__name__}: {exc}", RuntimeWarning,
                        )
                        pick_idx = int(np.argmax(log_acq))
                else:
                    pick_idx = int(np.argmax(log_acq))
            else:
                pick_idx = int(np.argmax(pfeas_c))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick_idx].copy()
            y_next = self.problem.simulate(x_next, rng)
            X_obs.append(x_next)
            Y_obs.append(y_next)
            obs_keys.add(tuple(int(v) for v in x_next))

        # Final recommendation from BoTorch posterior
        X_arr = np.asarray(X_obs, dtype=int)
        Y_arr = np.asarray(Y_obs, dtype=float)
        models = fit_three_gps(X_arr, Y_arr, refit_hp=True)
        with torch.no_grad():
            std_y3 = float(models[2].outcome_transform.stdvs.item())
            last_noise_var3 = max(float(models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7)
            sig3_hat = np.sqrt(last_noise_var3)
            U_all = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
            m1 = models[0].posterior(U_all).mean.squeeze(-1).numpy()
            m2 = models[1].posterior(U_all).mean.squeeze(-1).numpy()
            p3 = models[2].posterior(U_all)
            m3 = p3.mean.squeeze(-1).numpy()
            s3 = np.sqrt(np.maximum(p3.variance.squeeze(-1).numpy(), 1e-10))
            pfeas = norm.cdf((self.problem.tau_e - m3 - self.z_crit * sig3_hat) / s3)

        admit = pfeas >= 0.60
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            X_a = X_arr[admit]
            F_a = np.column_stack([m1[admit], m2[admit]])
            nd = pareto_nondominated_mask(F_a)
            rec_x = X_a[nd]
        else:
            rec_x = X_arr[int(np.argmax(pfeas)) : int(np.argmax(pfeas)) + 1]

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

        def pred_param(X: np.ndarray) -> np.ndarray:
            Phi = poly_features(self.problem.normalize(X))
            return np.column_stack([Phi @ b[i][: self.p_dim] for i in range(3)])

        decision_times: List[float] = []
        for step in range(1, n_iter + 1):
            t_dec0 = time.perf_counter()
            # Candidate pool S: K1=20 random + K2=80 mutations/frontier candidates (fast discrete EA)
            pool = [_lhd_int(self.problem, 120, rng)]
            if sampled_int:
                Xs = np.asarray(sampled_int, dtype=int)
                ms = pred_param(Xs)
                # Pick top 15 sampled by feasibility/Pareto
                top_s = Xs[np.argsort(ms[:, 2])[: min(15, len(Xs))]]
                u_s = self.problem.normalize(top_s[rng.integers(0, len(top_s), size=80)])
                mut = rng.uniform(0.0, 1.0, size=u_s.shape) < min(0.35, 3.0 / d)
                u_s = np.clip(u_s + mut * rng.normal(0.0, 0.15, size=u_s.shape), 0.0, 1.0)
                pool.append(self.problem.denormalize_to_int(u_s))
                pool.append(top_s)
            C = np.unique(np.vstack(pool), axis=0)
            mC = pred_param(C)
            if step > n_thr:
                v3 = np.array([var_x_single(x)[2] for x in C])
                cv = np.maximum(0.0, mC[:, 2] + self.z_crit * np.sqrt(v3) - self.problem.tau_e)
                feas = np.where(cv <= 1e-12)[0]
                if len(feas) >= 15:
                    nd = pareto_nondominated_mask(mC[feas, :2])
                    pf_c = C[feas[nd]]
                    extra = C[feas[rng.choice(len(feas), size=min(40, len(feas)), replace=False)]]
                    S_int = np.unique(np.vstack([pf_c[:40], extra, _lhd_int(self.problem, 10, rng)]), axis=0)
                else:
                    S_int = C[np.argsort(cv)[: min(60, len(C))]]
            else:
                nd = pareto_nondominated_mask(mC[:, :2])
                S_int = np.unique(np.vstack([C[nd][:50], _lhd_int(self.problem, 15, rng)]), axis=0)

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

        # Final recommendation over sampled + dense search pool
        X_all = np.unique(np.vstack([np.asarray(sampled_int, dtype=int), _lhd_int(self.problem, 400, rng)]), axis=0)
        m_all = pred_param(X_all)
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
# 4. MORBO-c: Multi-Trust-Region Local BoTorch GP + Chance-Constrained EHVI
#    (Daulton et al. 2022 NeurIPS adapted to discrete integer box + chance constraints)
# =============================================================================
class MORBOcBaseline:
    """MORBO-inspired adapter with local BoTorch GPs in four discrete trust regions
    and feasibility-weighted analytical EHVI.
    """

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        total_budget: int = 500,
        n_regions: int = 4,
        local_cap: int = 90,
        refit_hp_every: int = 12,
    ):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.n_regions = int(n_regions)
        self.local_cap = int(local_cap)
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

        n_init = min(max(2 * self.problem.dim + 4, 24), int(0.25 * self.total_budget))
        X_obs = list(_lhd_int(self.problem, n_init, rng))
        Y_obs = [self.problem.simulate(x, rng) for x in X_obs]
        obs_keys = {tuple(int(v) for v in x) for x in X_obs}

        tr_bank = DiscreteTrustRegionBank(
            self.problem.dim, self.problem.x_lower, self.problem.x_upper, n_regions=self.n_regions
        )
        # Per-TR cached BoTorch state dicts (4 TRs x 3 outputs)
        tr_states: List[List[Optional[dict]]] = [[None, None, None] for _ in range(self.n_regions)]
        tr_step_counts = [0] * self.n_regions
        decision_times: List[float] = []
        last_sig3_global = 0.05
        prev_hv = 0.0

        def fit_local_gps(
            U_loc: np.ndarray, Y_loc: np.ndarray, tr_idx: int, refit_hp: bool
        ):
            U_t = torch.tensor(U_loc, dtype=dtype)
            ms = []
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                for k in range(3):
                    yk = torch.tensor(Y_loc[:, k : k + 1], dtype=dtype)
                    mk = _single_task_gp_with_cached_state(
                        U_t, yk, None if refit_hp else tr_states[tr_idx][k]
                    )
                    if refit_hp or tr_states[tr_idx][k] is None:
                        mll = ExactMarginalLogLikelihood(mk.likelihood, mk)
                        try:
                            fit_gpytorch_mll(mll, optimizer_kwargs={"options": {"maxiter": 45}})
                        except Exception as exc:
                            raise BaselineFitError.from_observations(
                                "MORBO-c", seed, k, X_obs, Y_obs, exc
                            ) from exc
                        tr_states[tr_idx][k] = {
                            kk: vv.detach().clone() for kk, vv in mk.state_dict().items()
                        }
                    mk.eval()
                    ms.append(mk)
            return ms

        n_steps = self.total_budget - len(X_obs)
        for step in range(n_steps):
            t_dec0 = time.perf_counter()
            X_arr = np.asarray(X_obs, dtype=int)
            Y_arr = np.asarray(Y_obs, dtype=float)
            U_arr = self.problem.normalize(X_arr)

            # Fast proxy feasibility on archive to anchor TR centers
            sig3_est = max(float(np.std(Y_arr[:, 2])) * 0.25, 0.02) if step == 0 else last_sig3_global
            pfeas_arch = norm.cdf((self.problem.tau_e - Y_arr[:, 2] - self.z_crit * sig3_est) / max(sig3_est, 0.02))
            feas_arch = pfeas_arch >= 0.55
            cur_hv = (
                compute_hv_2d(Y_arr[feas_arch, :2], self.problem.hv_ref) if np.any(feas_arch) else 0.0
            )
            tr_bank.update_centers_and_radii(X_arr, Y_arr, pfeas_arch, cur_hv > prev_hv + 1e-4)
            prev_hv = max(prev_hv, cur_hv)

            # Round-robin active TR (MORBO multi-region exploration)
            tr_idx = step % self.n_regions
            tr = tr_bank.regions[tr_idx]
            u_center = self.problem.normalize(tr.center)

            # Select local neighborhood subset of size <= local_cap around TR center
            dists = np.max(np.abs(U_arr - u_center[None, :]), axis=1)
            loc_idx = np.argsort(dists)[: min(self.local_cap, len(X_arr))]
            do_hp = (tr_step_counts[tr_idx] % self.refit_hp_every == 0)
            tr_step_counts[tr_idx] += 1
            models = fit_local_gps(U_arr[loc_idx], Y_arr[loc_idx], tr_idx, refit_hp=do_hp)

            with torch.no_grad():
                std_y3 = float(models[2].outcome_transform.stdvs.item())
                raw_var3 = max(float(models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7)
                sig3_loc = float(np.sqrt(raw_var3))
                last_sig3_global = 0.7 * last_sig3_global + 0.3 * sig3_loc

                U_loc_t = torch.tensor(U_arr[loc_idx], dtype=dtype)
                m1_l = models[0].posterior(U_loc_t).mean.squeeze(-1).numpy()
                m2_l = models[1].posterior(U_loc_t).mean.squeeze(-1).numpy()
                p3_l = models[2].posterior(U_loc_t)
                m3_l = p3_l.mean.squeeze(-1).numpy()
                s3_l = np.sqrt(np.maximum(p3_l.variance.squeeze(-1).numpy(), 1e-10))
                pf_l = norm.cdf((self.problem.tau_e - m3_l - self.z_crit * sig3_loc) / s3_l)

            # Generate full-space local discrete candidates inside TR box (no subspace compression!)
            n_cand = 320
            half_l = 0.5 * tr.length
            lo_box = np.clip(u_center - half_l, 0.0, 1.0)
            hi_box = np.clip(u_center + half_l, 0.0, 1.0)
            U_cand = np.tile(u_center, (n_cand, 1))
            prob_mut = min(0.45, max(0.15, 4.0 / self.problem.dim))
            mask = rng.uniform(0.0, 1.0, size=(n_cand, self.problem.dim)) < prob_mut
            empty = ~np.any(mask, axis=1)
            if np.any(empty):
                mask[empty, rng.integers(0, self.problem.dim, size=int(np.sum(empty)))] = True
            draws = rng.uniform(lo_box, hi_box, size=(n_cand, self.problem.dim))
            U_cand = np.where(mask, draws, U_cand)
            C_int = np.unique(self.problem.denormalize_to_int(U_cand), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in obs_keys]
            if keep:
                C_int = C_int[keep]

            U_cand_t = torch.tensor(self.problem.normalize(C_int), dtype=dtype)
            with torch.no_grad():
                p1_c = models[0].posterior(U_cand_t)
                p2_c = models[1].posterior(U_cand_t)
                p3_c = models[2].posterior(U_cand_t)
                m1_c, s1_c = p1_c.mean.squeeze(-1).numpy(), np.sqrt(np.maximum(p1_c.variance.squeeze(-1).numpy(), 1e-10))
                m2_c, s2_c = p2_c.mean.squeeze(-1).numpy(), np.sqrt(np.maximum(p2_c.variance.squeeze(-1).numpy(), 1e-10))
                m3_c, s3_c = p3_c.mean.squeeze(-1).numpy(), np.sqrt(np.maximum(p3_c.variance.squeeze(-1).numpy(), 1e-10))
                pfeas_c = np.clip(norm.cdf((self.problem.tau_e - m3_c - self.z_crit * sig3_loc) / s3_c), 1e-12, 1.0)

            feas_l = pf_l >= 0.55
            if np.any(feas_l):
                pf_cur = np.column_stack([m1_l[feas_l], m2_l[feas_l]])
                pf_cur = pf_cur[pareto_nondominated_mask(pf_cur)]
                ehvi_c = exact_ehvi_2d_batch(m1_c, s1_c, m2_c, s2_c, pf_cur, self.problem.hv_ref)
                score = np.log(np.maximum(ehvi_c, 1e-300)) + np.log(pfeas_c)
                pick = int(np.argmax(score))
            else:
                pick = int(np.argmax(pfeas_c))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick].copy()
            y_next = self.problem.simulate(x_next, rng)
            X_obs.append(x_next)
            Y_obs.append(y_next)
            obs_keys.add(tuple(int(v) for v in x_next))

        # Terminal recommendation via final BoTorch global fit on archive
        X_arr = np.asarray(X_obs, dtype=int)
        Y_arr = np.asarray(Y_obs, dtype=float)
        U_all_t = torch.tensor(self.problem.normalize(X_arr), dtype=dtype)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fin_models = []
            for k in range(3):
                mk = _single_task_gp_with_cached_state(
                    U_all_t, torch.tensor(Y_arr[:, k : k + 1], dtype=dtype)
                )
                try:
                    fit_gpytorch_mll(ExactMarginalLogLikelihood(mk.likelihood, mk), optimizer_kwargs={"options": {"maxiter": 50}})
                except Exception as exc:
                    raise BaselineFitError.from_observations("MORBO-c", seed, k, X_arr, Y_arr, exc) from exc
                mk.eval()
                fin_models.append(mk)
        with torch.no_grad():
            std_y3 = float(fin_models[2].outcome_transform.stdvs.item())
            fin_var3 = max(float(fin_models[2].likelihood.noise.mean().item()) * (std_y3 ** 2), 1e-7)
            sig3_fin = float(np.sqrt(fin_var3))
            m1 = fin_models[0].posterior(U_all_t).mean.squeeze(-1).numpy()
            m2 = fin_models[1].posterior(U_all_t).mean.squeeze(-1).numpy()
            p3 = fin_models[2].posterior(U_all_t)
            m3 = p3.mean.squeeze(-1).numpy()
            s3 = np.sqrt(np.maximum(p3.variance.squeeze(-1).numpy(), 1e-10))
            pfeas = norm.cdf((self.problem.tau_e - m3 - self.z_crit * sig3_fin) / s3)

        admit = pfeas >= 0.60
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            Xa, Fa = X_arr[admit], np.column_stack([m1[admit], m2[admit]])
            rec_x = Xa[pareto_nondominated_mask(Fa)]
        else:
            rec_x = X_arr[int(np.argmax(pfeas)) : int(np.argmax(pfeas)) + 1]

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
            extra={"fitted_sig3": sig3_fin},
            log_var3_pred_fn=lambda X_q, c=const_eta3: np.full(len(X_q), c, dtype=float),
        )


# =============================================================================
# 5. hetGP-cParEGO: Uncompressed Full-Space Heteroscedastic GP + cParEGO
#    (Binois et al. 2018 JCGS + Knowles 2006 TEVC chance-constrained scalarization)
# =============================================================================
class HetGPCParEGOBaseline:
    """Full-d uncompressed heteroscedastic GP (replicated sufficient stats + isotropic Matern-5/2
    log-variance GP + heteroscedastic mean GPs across ALL d coordinates) paired with randomized
    augmented Chebyshev scalarization (cParEGO) and chance-constrained EI.
    """

    def __init__(self, problem: HetDiscreteMOOProblem, total_budget: int = 500):
        self.problem = problem
        self.total_budget = int(total_budget)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

    def run(self, seed: int) -> MethodRunResult:
        from scipy.linalg import cho_factor, cho_solve
        from scipy.special import polygamma
        from s_hetmoo.surrogate import _matern52_kernel

        t0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        N_tot = self.total_budget
        d = self.problem.dim

        # Replicate-aggregated archive (identical Welford stats as hetGP)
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

        # Fair Stage-1 micro-replicates (~18% budget, r0=3) so hetGP has pure-error log-var anchors!
        m0 = max(12, int(round((0.18 * N_tot) / 3.0)))
        X_init = _lhd_int(self.problem, m0, rng)
        evals_used = 0
        for x in X_init:
            for _ in range(3):
                if evals_used < N_tot:
                    add_obs(x, self.problem.simulate(x, rng))
                    evals_used += 1

        # Full-space (ALL d dims) log-variance GP + mean GPs
        ls_v_cache = [np.sqrt(d) * 0.5] * 3
        ls_m_cache = [np.sqrt(d) * 0.5] * 3
        var_gp_state = [None, None, None]
        mean_gp_state = [None, None, None]

        def fit_hetgp(refit_ls: bool) -> None:
            X_arr = np.asarray(X_u, dtype=int)
            n_arr = np.asarray(counts, dtype=int)
            Y_arr = np.asarray(y_mean, dtype=float)
            SSE = np.asarray(y_sse, dtype=float)
            U = self.problem.normalize(X_arr)
            m = len(X_arr)
            rep = n_arr >= 2
            U_rep = U[rep]
            df = (n_arr[rep] - 1).astype(float)
            bias_c = digamma(0.5 * df) - np.log(0.5 * df)
            obs_v_w = polygamma(1, 0.5 * df)

            # 1) Full-d Matern-5/2 GP on log-variance
            sig2_train = np.zeros((m, 3), dtype=float)
            for k in range(3):
                s2_rep = np.maximum(SSE[rep, k] / df, 1e-8)
                w_k = np.log(s2_rep) - bias_c
                mu_w = float(np.average(w_k, weights=1.0 / obs_v_w))
                rw = w_k - mu_w
                tau2_w = max(float(np.var(rw)) - float(np.mean(obs_v_w)), 0.15)
                if refit_ls:
                    best_nll, best_ls = 1e18, ls_v_cache[k]
                    for ls in [0.4 * np.sqrt(d), 0.8 * np.sqrt(d), 1.5 * np.sqrt(d), 3.0 * np.sqrt(d)]:
                        Kv = tau2_w * _matern52_kernel(U_rep, U_rep, ls) + np.diag(obs_v_w + 1e-4)
                        try:
                            cf = cho_factor(Kv, lower=True, check_finite=False)
                            nll = float(np.sum(np.log(np.diag(cf[0])))) + 0.5 * float(np.dot(rw, cho_solve(cf, rw, check_finite=False)))
                            if nll < best_nll:
                                best_nll, best_ls = nll, ls
                        except np.linalg.LinAlgError:
                            pass
                    ls_v_cache[k] = best_ls
                Kv = tau2_w * _matern52_kernel(U_rep, U_rep, ls_v_cache[k]) + np.diag(obs_v_w + 1e-4)
                cf_v = cho_factor(Kv, lower=True, check_finite=False)
                alp_v = cho_solve(cf_v, rw, check_finite=False)
                var_gp_state[k] = (U_rep, mu_w, tau2_w, ls_v_cache[k], cf_v, alp_v)
                eta_tr = np.clip(mu_w + tau2_w * _matern52_kernel(U, U_rep, ls_v_cache[k]) @ alp_v, -11.0, 4.0)
                sig2_train[:, k] = np.exp(eta_tr)

            # 2) Full-d heteroscedastic Matern-5/2 GP on means
            for k in range(3):
                mu_y = float(np.mean(Y_arr[:, k]))
                ry = Y_arr[:, k] - mu_y
                nd = np.maximum(sig2_train[:, k] / n_arr, 1e-7)
                tau2_y = max(float(np.var(ry)) - float(np.mean(nd)), 1e-3)
                if refit_ls:
                    best_nll, best_ls = 1e18, ls_m_cache[k]
                    for ls in [0.3 * np.sqrt(d), 0.6 * np.sqrt(d), 1.2 * np.sqrt(d), 2.5 * np.sqrt(d)]:
                        Km = tau2_y * _matern52_kernel(U, U, ls) + np.diag(nd + 1e-6)
                        try:
                            cf = cho_factor(Km, lower=True, check_finite=False)
                            nll = float(np.sum(np.log(np.diag(cf[0])))) + 0.5 * float(np.dot(ry, cho_solve(cf, ry, check_finite=False)))
                            if nll < best_nll:
                                best_nll, best_ls = nll, ls
                        except np.linalg.LinAlgError:
                            pass
                    ls_m_cache[k] = best_ls
                Km = tau2_y * _matern52_kernel(U, U, ls_m_cache[k]) + np.diag(nd + 1e-6)
                cf_m = cho_factor(Km, lower=True, check_finite=False)
                alp_m = cho_solve(cf_m, ry, check_finite=False)
                mean_gp_state[k] = (U, mu_y, tau2_y, ls_m_cache[k], cf_m, alp_m)

        def pred_hetgp(X_q: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
            Uq = self.problem.normalize(X_q)
            K = len(Uq)
            mu_m = np.zeros((K, 3), dtype=float)
            sd_m = np.zeros((K, 3), dtype=float)
            eta_m = np.zeros((K, 3), dtype=float)
            for k in range(3):
                U_rep, mu_w, tau2_w, lsv, _, alp_v = var_gp_state[k]
                eta_m[:, k] = np.clip(mu_w + tau2_w * _matern52_kernel(Uq, U_rep, lsv) @ alp_v, -11.0, 4.0)
                U_tr, mu_y, tau2_y, lsm, cf_m, alp_m = mean_gp_state[k]
                ks = tau2_y * _matern52_kernel(Uq, U_tr, lsm)
                mu_m[:, k] = mu_y + ks @ alp_m
                v = np.maximum(tau2_y - np.sum(ks.T * cho_solve(cf_m, ks.T, check_finite=False), axis=0), 1e-10)
                sd_m[:, k] = np.sqrt(v)
            return mu_m, sd_m, eta_m

        fit_hetgp(refit_ls=True)
        decision_times: List[float] = []
        step = 0
        while evals_used < N_tot:
            t_dec0 = time.perf_counter()
            step += 1
            X_arr = np.asarray(X_u, dtype=int)
            n_arr = np.asarray(counts, dtype=int)
            mu_o, sd_o, eta_o = pred_hetgp(X_arr)
            sig3_o = np.exp(0.5 * eta_o[:, 2])
            pfeas_o = norm.cdf((self.problem.tau_e - mu_o[:, 2] - self.z_crit * sig3_o) / sd_o[:, 2])

            # Periodic heuristic boundary replication (every 7th step)
            if step % 7 == 0:
                grey = np.where((pfeas_o >= 0.15) & (pfeas_o <= 0.92) & (n_arr < 6))[0]
                if len(grey) > 0:
                    pick_r = int(grey[int(np.argmax(sd_o[grey, 2] / np.sqrt(n_arr[grey])))])
                    decision_times.append(time.perf_counter() - t_dec0)
                    add_obs(X_arr[pick_r], self.problem.simulate(X_arr[pick_r], rng))
                    evals_used += 1
                    fit_hetgp(refit_ls=(step % 20 == 0))
                    continue

            # cParEGO: random augmented Chebyshev scalarization weight w in [0, 1]
            w1 = float(rng.uniform(0.0, 1.0))
            w2 = 1.0 - w1
            f1_min, f1_span = float(np.min(mu_o[:, 0])), float(np.ptp(mu_o[:, 0])) + 1e-8
            f2_min, f2_span = float(np.min(mu_o[:, 1])), float(np.ptp(mu_o[:, 1])) + 1e-8

            feas_o = pfeas_o >= 0.55
            cands = [_lhd_int(self.problem, 250, rng)]
            if np.any(feas_o):
                nd = pareto_nondominated_mask(mu_o[feas_o, :2])
                leaders = X_arr[feas_o][nd]
            else:
                leaders = X_arr[np.argsort(-pfeas_o)[: min(8, len(X_arr))]]
            base = leaders[rng.integers(0, len(leaders), size=150)]
            ub = self.problem.normalize(base)
            mm = rng.uniform(0.0, 1.0, size=ub.shape) < min(0.4, 3.0 / d)
            ub = np.clip(ub + mm * rng.normal(0.0, 0.20, size=ub.shape), 0.0, 1.0)
            cands.append(self.problem.denormalize_to_int(ub))
            C_int = np.unique(np.vstack(cands), axis=0)
            keep = [i for i in range(len(C_int)) if tuple(int(v) for v in C_int[i]) not in key_to_idx]
            if keep:
                C_int = C_int[keep]

            mu_c, sd_c, eta_c = pred_hetgp(C_int)
            sig3_c = np.exp(0.5 * eta_c[:, 2])
            pfeas_c = np.clip(norm.cdf((self.problem.tau_e - mu_c[:, 2] - self.z_crit * sig3_c) / sd_c[:, 2]), 1e-12, 1.0)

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
                pick = int(np.argmax(np.log(np.maximum(ei, 1e-300)) + np.log(pfeas_c)))
            else:
                pick = int(np.argmax(pfeas_c))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick].copy()
            add_obs(x_next, self.problem.simulate(x_next, rng))
            evals_used += 1
            fit_hetgp(refit_ls=(step % 20 == 0))

        fit_hetgp(refit_ls=True)
        X_arr = np.asarray(X_u, dtype=int)
        mu_f, sd_f, eta_f = pred_hetgp(X_arr)
        sig3_f = np.exp(0.5 * eta_f[:, 2])
        pfeas = norm.cdf((self.problem.tau_e - mu_f[:, 2] - self.z_crit * sig3_f) / sd_f[:, 2])
        admit = pfeas >= 0.65
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            Xa, Fa = X_arr[admit], mu_f[admit, :2]
            rec_x = Xa[pareto_nondominated_mask(Fa)]
        else:
            rec_x = X_arr[int(np.argmax(pfeas)) : int(np.argmax(pfeas)) + 1]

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
            extra={},
            log_var3_pred_fn=lambda X_q: pred_hetgp(X_q)[2][:, 2],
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
        warmup_steps: int = 64,
        num_samples: int = 32,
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
            pfeas_obs = norm.cdf((self.problem.tau_e - m3_obs - self.z_crit * sig3_hat) / s3_obs)

            feas_idx = np.where(pfeas_obs >= 0.55)[0]
            cands_list = [_lhd_int(self.problem, self.n_cand_pool // 2, rng)]
            if len(feas_idx) > 0:
                nd = pareto_nondominated_mask(np.column_stack([m1_obs[feas_idx], m2_obs[feas_idx]]))
                leaders = X_arr[feas_idx[nd]]
            else:
                leaders = X_arr[np.argsort(-pfeas_obs)[: min(8, len(X_arr))]]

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
            pfeas_c = np.clip(
                norm.cdf((self.problem.tau_e - m3_c - self.z_crit * sig3_hat) / s3_c),
                1e-12,
                1.0,
            )

            if len(feas_idx) > 0:
                pf_obs = np.column_stack([m1_obs[feas_idx], m2_obs[feas_idx]])
                pf_obs = pf_obs[pareto_nondominated_mask(pf_obs)]
                ehvi_c = exact_ehvi_2d_batch(m1_c, s1_c, m2_c, s2_c, pf_obs, self.problem.hv_ref)
                pick_idx = int(np.argmax(np.log(np.maximum(ehvi_c, 1e-300)) + np.log(pfeas_c)))
            else:
                pick_idx = int(np.argmax(pfeas_c))

            decision_times.append(time.perf_counter() - t_dec0)
            x_next = C_int[pick_idx].copy()
            y_next = self.problem.simulate(x_next, rng)
            X_obs.append(x_next)
            Y_obs.append(y_next)
            obs_keys.add(tuple(int(v) for v in x_next))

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
        pfeas = norm.cdf((self.problem.tau_e - m3 - self.z_crit * sig3_hat) / s3)

        admit = pfeas >= 0.60
        if not np.any(admit):
            admit = pfeas >= 0.50
        if np.any(admit):
            X_a = X_arr[admit]
            F_a = np.column_stack([m1[admit], m2[admit]])
            rec_x = X_a[pareto_nondominated_mask(F_a)]
        else:
            rec_x = X_arr[int(np.argmax(pfeas)) : int(np.argmax(pfeas)) + 1]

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
