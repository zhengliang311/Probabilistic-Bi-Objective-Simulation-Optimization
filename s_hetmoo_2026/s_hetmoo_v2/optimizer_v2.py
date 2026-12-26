"""Unified SHetKG Optimizer (`s_hetmoo_v2`):
Semiparametric Heteroscedastic Multi-Objective Knowledge Gradient.

Zero rigid stage-budget tax, zero sample-splitting variance gates, zero Bowley guards,
zero singleton-amputation cliffs. Every sequential simulation evaluation after compact
initialization maximizes the exact closed-form bivariate-normal Knowledge Gradient KG_t(x)
over BOTH unexplored discrete designs and observed designs on identical utility units!
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from scipy.fft import dct, idct
from scipy.special import ndtr, ndtri
from scipy.stats.qmc import Sobol

from benchmarks.synthetic_suite import HetDiscreteMOOProblem
from phase0_tan_errata.problems import pareto_nondominated_mask
from s_hetmoo_v2.tail_process import SECTPTailModel, fit_sectp_tail_model, recondition_sectp_tail_model
from s_hetmoo_v2.voi_kg import (
    compute_ehvi_and_pimp_2d,
    compute_exclusive_and_marginal_hv,
    compute_kg_exp,
    compute_kg_rep,
    select_bayes_optimal_frontier,
)
from s_hetmoo_v2.woodbury_reml import (
    WoodburyREMLModel,
    recondition_woodbury_reml_model,
    select_basis_by_reml_evidence,
    transform_basis,
)


INV_SQRT2PI = float(1.0 / np.sqrt(2.0 * np.pi))


@dataclass
class SHetKGConfig:
    total_budget: int = 500
    # Single interpretable Bayesian chance-certification risk tolerance beta (cert confidence = 1 - beta = 0.75)
    beta_risk: float = 0.25
    # Clean component ablation toggles (every pillar is a surgical 1-flag knockout!)
    use_heteroscedastic: bool = True
    use_sectp: bool = True
    allow_replication: bool = True
    allow_spectral_basis: bool = True
    fixed_stage_mode: bool = False  # Ablation: replaces unified cHV-KG with rigid 15% init + 10% terminal rep
    # Compact initialization parameters
    init_pure_error_anchors: int = 6  # Only 6 spread-out designs receive 1 extra rep (+6 evals)
    # Refit cadence & candidate budget
    refit_every: int = 15
    basis_check_every: int = 100
    n_candidates: int = 1600
    # Optional iterative trajectory recording for HV/GD/IGD/CVR analysis
    record_trace: bool = False
    trace_checkpoints: Optional[Tuple[int, ...]] = None


@dataclass
class SHetKGResult:
    method_name: str
    problem_name: str
    seed: int
    total_budget: int
    total_evals: int
    wall_time_sec: float
    avg_decision_ms: float
    recommended_x: np.ndarray
    n_unique_designs: int
    n_init_evals: int
    n_seq_explore: int
    n_seq_replicate: int
    selected_basis: str
    basis_delta_ev: float
    sectp_omega0: float
    sectp_tau_delta: float
    n_var3_terms: int
    models: List[WoodburyREMLModel]
    tail_model: SECTPTailModel
    trace: List[Dict[str, Any]] = field(default_factory=list)


class SHetKGOptimizer:
    """Unified Semiparametric Heteroscedastic Multi-Objective Knowledge Gradient solver."""

    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        config: Optional[SHetKGConfig] = None,
        method_name: str = "SHetKG",
    ):
        self.problem = problem
        self.cfg = config or SHetKGConfig()
        self.method_name = method_name
        self.z_crit = float(ndtri(1.0 - problem.alpha))  # +1.64485 for alpha=0.05

        # Observation archive keyed by integer design tuple
        self._key_to_idx: Dict[Tuple[int, ...], int] = {}
        self._X_int: List[np.ndarray] = []
        self._n: List[int] = []
        self._mean: List[np.ndarray] = []  # Welford running mean (3,)
        self._m2: List[np.ndarray] = []    # Welford running SSE (3,)
        self._y3_draws: List[List[float]] = []

        self.models: List[WoodburyREMLModel] = []
        self.tail_model: Optional[SECTPTailModel] = None
        self.active_basis: str = "box"
        self.basis_delta_ev: float = 0.0
        self._warm_states: Dict[str, List[Dict]] = {}
        self._n_sobol_init: int = 0

    def _add_observation(self, x_int: np.ndarray, y: np.ndarray) -> int:
        x_clean = np.clip(
            np.rint(x_int).astype(int),
            self.problem.x_lower.astype(int),
            self.problem.x_upper.astype(int),
        )
        key = tuple(int(v) for v in x_clean)
        y_arr = np.asarray(y, dtype=float)
        if key not in self._key_to_idx:
            idx = len(self._X_int)
            self._key_to_idx[key] = idx
            self._X_int.append(x_clean)
            self._n.append(1)
            self._mean.append(y_arr.copy())
            self._m2.append(np.zeros(3, dtype=float))
            self._y3_draws.append([float(y_arr[2])])
            return idx
        idx = self._key_to_idx[key]
        n_new = self._n[idx] + 1
        delta = y_arr - self._mean[idx]
        mean_new = self._mean[idx] + delta / float(n_new)
        delta2 = y_arr - mean_new
        self._n[idx] = n_new
        self._mean[idx] = mean_new
        self._m2[idx] = self._m2[idx] + delta * delta2
        self._y3_draws[idx].append(float(y_arr[2]))
        return idx

    def _sync_arrays(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        X_int = np.asarray(self._X_int, dtype=int)
        U = self.problem.normalize(X_int)
        n_arr = np.asarray(self._n, dtype=float)
        Ybar = np.asarray(self._mean, dtype=float)
        SSE = np.asarray(self._m2, dtype=float)
        return X_int, U, n_arr, Ybar, SSE

    def _save_warm(self, basis: str, models: List[WoodburyREMLModel]) -> None:
        self._warm_states[basis] = [
            {
                "basis_type": basis,
                "hom_params": np.concatenate([[m.log_sf2, m.log_slin2], m.log_phi, [float(m.beta_eta[0])]]),
                "sel_var_cols": list(m.sel_var_cols),
            }
            for m in models
        ]

    def _fit_surrogates(self, check_basis: bool = False) -> None:
        _, U, n_arr, Ybar, SSE = self._sync_arrays()
        if check_basis and self.cfg.allow_spectral_basis and self.problem.dim >= 8:
            basis, models, delta_ev = select_basis_by_reml_evidence(
                U,
                n_arr,
                Ybar,
                SSE,
                use_heteroscedastic=self.cfg.use_heteroscedastic,
                allow_spectral=True,
                bayes_factor_nats=2.0,
                warm_states=self._warm_states,
                sobolev_eval_count=self._n_sobol_init if self._n_sobol_init >= 18 else None,
            )
            self.active_basis = basis
            self.models = models
            self.basis_delta_ev = delta_ev
            self._save_warm(basis, models)
        else:
            from s_hetmoo_v2.woodbury_reml import fit_woodbury_reml_model

            warm_b = self._warm_states.get(self.active_basis)
            self.models = [
                fit_woodbury_reml_model(
                    U,
                    n_arr,
                    Ybar[:, k],
                    SSE[:, k],
                    basis_type=self.active_basis,
                    use_heteroscedastic=self.cfg.use_heteroscedastic,
                    warm_state=warm_b[k] if warm_b else None,
                    c_kappa_cap=4.5 if k < 2 else 2.0,
                )
                for k in range(3)
            ]
            self._save_warm(self.active_basis, self.models)

        raw_y3 = [np.asarray(lst, dtype=float) for lst in self._y3_draws]
        self.tail_model = fit_sectp_tail_model(
            self.models[2],
            raw_y3,
            tau_e=self.problem.tau_e,
            enabled=self.cfg.use_sectp,
            alpha=self.problem.alpha,
        )

    def _fast_recondition(self, refit_tail: bool = False) -> None:
        """Fast O(m^3) per-step GP conditioning (~2 ms) incorporating every new observation immediately.

        SECTP tail surface is smooth and re-solved only at refit cadence or when a new physical
        exceedance occurs; between refits `tail_model.predict(u)` evaluates in < 0.5 ms for any m.
        """
        _, U, n_arr, Ybar, SSE = self._sync_arrays()
        self.models = [
            recondition_woodbury_reml_model(self.models[k], U, n_arr, Ybar[:, k], SSE[:, k])
            for k in range(3)
        ]
        if refit_tail and self.cfg.use_sectp and len(U) >= 15:
            raw_y3 = [np.asarray(lst, dtype=float) for lst in self._y3_draws]
            self.tail_model = recondition_sectp_tail_model(
                self.tail_model, self.models[2], raw_y3, tau_e=self.problem.tau_e, alpha=self.problem.alpha
            )

    def _predict_all(
        self, u: np.ndarray, is_train: bool = False
    ) -> Dict[str, np.ndarray]:
        """Predict objectives, heteroscedastic constraint backbone, SECTP tail discrepancy,
        posterior feasibility index (m_zeta, v_zeta, q_feas, P_feas), and exact rank-1
        one-step replication/evaluation correlation rho_zeta.
        """
        u_arr = np.asarray(u, dtype=float)
        if u_arr.ndim == 1:
            u_arr = u_arr[None, :]

        mu1, s2_1 = self.models[0].predict_mean(u_arr)
        mu2, s2_2 = self.models[1].predict_mean(u_arr)
        eta1, _ = self.models[0].predict_log_var(u_arr)
        eta2, _ = self.models[1].predict_log_var(u_arr)

        if is_train:
            mu3, s2_3, sig2_3 = self.models[2].train_posteriors_and_lodo()
            eta3, s2_eta3 = self.models[2].predict_log_var(u_arr)
            sig3 = np.sqrt(np.maximum(sig2_3, 1e-10))
            z_base = (mu3 - self.problem.tau_e) / sig3
            if len(self.tail_model.Z_train) == len(u_arr):
                delta_m, s2_delta = self.tail_model.train_predict()
            else:
                delta_m, s2_delta = self.tail_model.predict(u_arr, z_base=z_base)
        else:
            mu3, s2_3 = self.models[2].predict_mean(u_arr)
            eta3, s2_eta3 = self.models[2].predict_log_var(u_arr)
            sig2_3 = np.exp(eta3)
            sig3 = np.sqrt(np.maximum(sig2_3, 1e-10))
            z_base = (mu3 - self.problem.tau_e) / sig3
            delta_m, s2_delta = self.tail_model.predict(u_arr, z_base=z_base)

        sig1 = np.sqrt(np.maximum(np.exp(eta1), 1e-10))
        sig2 = np.sqrt(np.maximum(np.exp(eta2), 1e-10))

        # Latent physical exceedance index zeta(x) = (mu_3(x) - tau) / sigma_3(x) + delta_tail(x)
        m_zeta = z_base + delta_m

        # Exact three-channel epistemic variance of zeta(x)
        v_mean_ch = s2_3 / np.maximum(sig2_3, 1e-10)
        v_var_ch = 0.25 * (z_base ** 2) * s2_eta3
        v_tail_ch = s2_delta
        v_zeta = np.maximum(v_mean_ch + v_var_ch + v_tail_ch, 1e-10)

        # Posterior chance-feasibility index: P(zeta(x) <= -z_{1-alpha}) = Phi(q_feas)
        q_feas = np.clip((-self.z_crit - m_zeta) / np.sqrt(v_zeta), -10.0, 10.0)
        p_feas = ndtr(q_feas)

        # Exact rank-b pre-posterior variance reduction of zeta(x) from b replications at x
        # (b = 1 for standard 1-step rho_zeta; b in {1, 2, 4, 8} for Chick-Frazier concave-envelope VoI!)
        c_kap = max(float(self.models[2].c_kappa), 1.0)
        if is_train:
            info_eta_1 = 0.5 / c_kap
        else:
            info_eta_1 = (0.5 / c_kap) * (sig2_3 / np.maximum(s2_3 + sig2_3, 1e-12)) ** 2

        mz_c = np.clip(m_zeta, -8.0, 8.0)
        phi_mz = np.exp(-0.5 * mz_c * mz_c) * INV_SQRT2PI
        Phi_pos = np.maximum(ndtr(mz_c), 1e-12)
        Phi_neg = np.maximum(ndtr(-mz_c), 1e-12)
        w_prob = (phi_mz * phi_mz) / (Phi_pos * Phi_neg)

        def _rho_for_batch(b: float) -> np.ndarray:
            ds2_3_b = (b * s2_3 * s2_3) / np.maximum(b * s2_3 + sig2_3, 1e-12)
            dv_m = ds2_3_b / np.maximum(sig2_3, 1e-10)
            ds2_e_b = (b * info_eta_1 * s2_eta3 * s2_eta3) / (1.0 + b * info_eta_1 * s2_eta3)
            dv_v = 0.25 * (z_base ** 2) * ds2_e_b
            ds2_d_b = (b * w_prob * s2_delta * s2_delta) / (1.0 + b * w_prob * s2_delta)
            dv_tot = np.minimum(dv_m + dv_v + ds2_d_b, 0.999999 * v_zeta)
            return np.sqrt(np.maximum(dv_tot / v_zeta, 0.0))

        rho_zeta = _rho_for_batch(1.0)
        rho_batch = {b: _rho_for_batch(float(b)) for b in (1, 2, 4, 8)}

        # Pre-posterior objective mean-update stds for b replications:
        #   s_tilde_k(x; b) = sqrt(b) * s2_k(x) / sqrt(b * s2_k(x) + sig_k^2(x))
        st1 = s2_1 / np.sqrt(np.maximum(s2_1 + sig1 * sig1, 1e-12))
        st2 = s2_2 / np.sqrt(np.maximum(s2_2 + sig2 * sig2, 1e-12))
        st_batch = (
            {
                b: (
                    np.sqrt(float(b)) * s2_1 / np.sqrt(np.maximum(float(b) * s2_1 + sig1 * sig1, 1e-12)),
                    np.sqrt(float(b)) * s2_2 / np.sqrt(np.maximum(float(b) * s2_2 + sig2 * sig2, 1e-12)),
                )
                for b in (1, 2, 4, 8)
            }
            if not is_train
            else None
        )

        return {
            "mu1": mu1,
            "mu2": mu2,
            "s2_1": s2_1,
            "s2_2": s2_2,
            "st1": st1,
            "st2": st2,
            "st_batch": st_batch,
            "mu3": mu3,
            "sig3": sig3,
            "delta_m": delta_m,
            "m_zeta": m_zeta,
            "v_zeta": v_zeta,
            "q_feas": q_feas,
            "p_feas": p_feas,
            "rho_zeta": rho_zeta,
            "rho_batch": rho_batch,
        }

    def _normalize_objectives(
        self,
        mu1_tr: np.ndarray,
        mu2_tr: np.ndarray,
        p_feas_tr: Optional[np.ndarray] = None,
        allow_dynamic_ref: bool = False,
    ) -> Tuple[float, float, float, float]:
        """Compute scale-invariant objective normalization mapping [f_min, R_eff] -> [0, 1].

        When `allow_dynamic_ref=True` and feasible points exist outside the fixed problem `hv_ref`
        (e.g., early Het-RZDT2 when g > 1), temporarily pads R_eff above the best feasible points
        so cHV-KG immediately drives feasible solutions inside `hv_ref` instead of stalling in EFI!
        """
        r1, r2 = float(self.problem.hv_ref[0]), float(self.problem.hv_ref[1])
        lo1 = float(np.quantile(mu1_tr, 0.02))
        lo2 = float(np.quantile(mu2_tr, 0.02))

        if allow_dynamic_ref and p_feas_tr is not None:
            feas_m = p_feas_tr >= 0.50
            if np.any(feas_m):
                in_ref = feas_m & (mu1_tr < r1) & (mu2_tr < r2)
                if not np.any(in_ref):
                    # Pad reference point smoothly above feasible region so cHV-KG pushes into hv_ref
                    f1_q = float(np.quantile(mu1_tr[feas_m], 0.25))
                    f2_q = float(np.quantile(mu2_tr[feas_m], 0.25))
                    r1 = max(r1, f1_q + 0.20 * max(float(np.ptp(mu1_tr)), 1e-3))
                    r2 = max(r2, f2_q + 0.20 * max(float(np.ptp(mu2_tr)), 1e-3))

        if lo1 >= r1 - 1e-6:
            lo1 = min(float(np.min(mu1_tr)), r1 - 1.0)
        if lo2 >= r2 - 1e-6:
            lo2 = min(float(np.min(mu2_tr)), r2 - 1.0)
        span1 = max(r1 - lo1, 1e-6)
        span2 = max(r2 - lo2, 1e-6)
        return lo1, span1, lo2, span2

    def _generate_initial_designs(self, m_init: int, rng: np.random.Generator) -> np.ndarray:
        """Compact space-filling discrete initialization: scrambled Sobol covering the global
        lattice plus (for d >= 16) 6 low-frequency smooth-profile probes so cumulative-state
        domains observe non-zero macro-state variation from t=0. The nested Sobolev basis LRT
        evaluates strictly on the pure Sobol prefix [:_n_sobol_init] to guarantee zero bias.
        """
        d = self.problem.dim
        n_smooth = 6 if (d >= 16 and m_init >= 24) else 0
        n_sobol = m_init - n_smooth
        sob = Sobol(d=d, scramble=True, seed=int(rng.integers(1, 2**30)))
        pow2 = int(np.ceil(np.log2(max(n_sobol, 2))))
        u_sob = sob.random_base2(pow2)[:n_sobol]
        X_list = [self.problem.denormalize_to_int(u_sob)]

        if n_smooth > 0:
            u_sm = np.zeros((n_smooth, d), dtype=float)
            for idx in range(n_smooth):
                c = np.zeros(d, dtype=float)
                k_modes = min(5, d)
                c[:k_modes] = rng.normal(0.0, 1.0, size=k_modes)
                z = idct(c, type=2, norm="ortho")
                z_norm = z / max(float(np.max(np.abs(z))), 1e-6)
                u_sm[idx] = np.clip(0.5 + 0.42 * z_norm, 0.0, 1.0)
            X_list.append(self.problem.denormalize_to_int(u_sm))

        X_all = np.vstack(X_list)
        # Deduplicate while preserving order so prefix [:n_sobol] remains pure Sobol!
        seen = set()
        uniq = []
        n_sob_kept = 0
        for row_i, row in enumerate(X_all):
            k = tuple(int(v) for v in row)
            if k not in seen:
                seen.add(k)
                uniq.append(row)
                if row_i < n_sobol:
                    n_sob_kept += 1
        while len(uniq) < m_init:
            row = np.array(
                [int(rng.integers(self.problem.x_lower[j], self.problem.x_upper[j] + 1)) for j in range(d)],
                dtype=int,
            )
            k = tuple(int(v) for v in row)
            if k not in seen:
                seen.add(k)
                uniq.append(row)
        self._n_sobol_init = n_sob_kept
        return np.asarray(uniq[:m_init], dtype=int)

    def _select_maximin_anchors(self, U: np.ndarray, k_anchors: int) -> List[int]:
        """Pick k_anchors well-separated designs by greedy maximin distance for compact pure-error seeding."""
        m = len(U)
        if k_anchors >= m:
            return list(range(m))
        # Start from point closest to center
        center = np.mean(U, axis=0)
        first = int(np.argmin(np.sum((U - center) ** 2, axis=1)))
        chosen = [first]
        min_d2 = np.sum((U - U[first]) ** 2, axis=1)
        for _ in range(k_anchors - 1):
            nxt = int(np.argmax(min_d2))
            chosen.append(nxt)
            d2_new = np.sum((U - U[nxt]) ** 2, axis=1)
            min_d2 = np.minimum(min_d2, d2_new)
        return chosen

    def _generate_candidates(
        self,
        X_obs: np.ndarray,
        tr_pred: Dict[str, np.ndarray],
        admitted_idx: np.ndarray,
        rng: np.random.Generator,
    ) -> np.ndarray:
        """Clean MLL-basis-aligned discrete candidate pool: global Sobol + ARD-weighted trust regions."""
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

        parts: List[np.ndarray] = []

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

        X_cand = np.unique(np.vstack(parts), axis=0)
        # Keep only unobserved designs for KG_exp
        keep = [i for i, row in enumerate(X_cand) if tuple(int(v) for v in row) not in self._key_to_idx]
        if not keep:
            # Fallback random discrete draws
            fallback = np.column_stack([rng.integers(lo[j], hi[j] + 1, size=64) for j in range(d)])
            return fallback
        return X_cand[keep]

    def _polish_top_candidates(
        self,
        X_top: np.ndarray,
        f_pf_norm: np.ndarray,
        norm_params: Tuple[float, float, float, float],
        feas_discovery: bool,
        best_m_zeta: float,
    ) -> Tuple[np.ndarray, float]:
        """Fast 1-step discrete coordinate/spectral polish around the top-3 KG_exp candidates."""
        d = self.problem.dim
        lo = self.problem.x_lower.astype(int)
        hi = self.problem.x_upper.astype(int)
        lo1, span1, lo2, span2 = norm_params

        phi_comb = np.mean([np.exp(m.log_phi) for m in self.models], axis=0)
        top_dims = np.argsort(phi_comb)[::-1][: min(10, d)]

        neighs: List[np.ndarray] = [X_top]
        if self.active_basis == "spectral":
            U_top = self.problem.normalize(X_top)
            Z_top = dct(U_top - 0.5, type=2, norm="ortho", axis=1)
            extra_z = []
            for row_z in Z_top:
                for j in top_dims[: min(8, d)]:
                    for step in (-0.12, 0.12, -0.04, 0.04):
                        zn = row_z.copy()
                        zn[j] += step
                        extra_z.append(zn)
            if extra_z:
                U_n = np.clip(idct(np.asarray(extra_z), type=2, norm="ortho", axis=1) + 0.5, 0.0, 1.0)
                neighs.append(self.problem.denormalize_to_int(U_n))
        else:
            extra_x = []
            for row_x in X_top:
                for j in top_dims:
                    for step in (-1, 1):
                        nv = int(row_x[j]) + step
                        if lo[j] <= nv <= hi[j]:
                            xn = row_x.copy()
                            xn[j] = nv
                            extra_x.append(xn)
            if extra_x:
                neighs.append(np.asarray(extra_x, dtype=int))

        X_pool = np.unique(np.vstack(neighs), axis=0)
        keep = [i for i, row in enumerate(X_pool) if tuple(int(v) for v in row) not in self._key_to_idx]
        if not keep:
            return X_top[0], -1.0
        X_pool = X_pool[keep]
        scores = self._score_explore_candidates(X_pool, f_pf_norm, norm_params, feas_discovery, best_m_zeta)
        best_pos = int(np.argmax(scores))
        return X_pool[best_pos], float(scores[best_pos])

    def _score_explore_candidates(
        self,
        X_cand: np.ndarray,
        f_pf_norm: np.ndarray,
        norm_params: Tuple[float, float, float, float],
        feas_discovery: bool,
        best_m_zeta: float,
    ) -> np.ndarray:
        lo1, span1, lo2, span2 = norm_params
        U_c = self.problem.normalize(X_cand)
        pred = self._predict_all(U_c, is_train=False)

        if feas_discovery:
            # Before any design meets the Bayes admission bar, maximize Expected Feasibility Improvement
            # (expected reduction of m_zeta below min(-z_crit, best_m_zeta))
            target_z = min(-self.z_crit, best_m_zeta)
            sig_pre = np.maximum(np.sqrt(pred["v_zeta"]) * pred["rho_zeta"], 1e-8)
            imp = target_z - pred["m_zeta"]
            u_z = imp / sig_pre
            efi = imp * ndtr(u_z) + sig_pre * (np.exp(-0.5 * np.clip(u_z, -12.0, 12.0) ** 2) * INV_SQRT2PI)
            # Tie-break mildly by objective attractiveness so feasibility discovery heads toward Pareto zone
            obj_tie = 1.0 + 0.05 * ndtr((1.0 - (pred["mu1"] - lo1) / span1)) * ndtr((1.0 - (pred["mu2"] - lo2) / span2))
            return np.maximum(efi, 0.0) * obj_tie

        m1_n = (pred["mu1"] - lo1) / span1
        m2_n = (pred["mu2"] - lo2) / span2
        # Exact Symmetric Chick-Frazier Concave-Envelope Exploration VoI under U_beta:
        #   KG_exp^{env}(x) = max_{b in {1, 2, 4, 8, 16}} (1 / b) * KG_exp(EHVI(b), q_x, rho_x^{(b)}, beta)
        # 100% symmetric in horizon and units with KG_rep^{env}(x_i)!
        # - For clearly feasible new designs (P ~ 1), b = 1 automatically wins (~ EHVI_pre)!
        # - For uncertain new islands (P ~ 0.2-0.7), b > 1 gives honest per-evaluation certification rate
        #   so already-observed better designs get replicated instead of wandering to dominated singletons!
        kg_exp = np.zeros(len(m1_n), dtype=float)
        for b_sz in (1, 2, 4, 8):
            st1_b, st2_b = pred["st_batch"][b_sz]
            ehvi_b, _ = compute_ehvi_and_pimp_2d(
                m1_n, st1_b / span1, m2_n, st2_b / span2, f_pf_norm, ref_pt=(1.0, 1.0)
            )
            kg_b = compute_kg_exp(
                ehvi_b, pred["q_feas"], rho=pred["rho_batch"][b_sz], beta_risk=self.cfg.beta_risk
            ) / float(b_sz)
            np.maximum(kg_exp, kg_b, out=kg_exp)
        return kg_exp

    def _recommend_current_frontier(self) -> Tuple[np.ndarray, np.ndarray, Dict[str, np.ndarray]]:
        X_obs, U_obs, _, _, _ = self._sync_arrays()
        tr_pred = self._predict_all(U_obs, is_train=True)
        lo1, span1, lo2, span2 = self._normalize_objectives(tr_pred["mu1"], tr_pred["mu2"])
        f_norm = np.column_stack([(tr_pred["mu1"] - lo1) / span1, (tr_pred["mu2"] - lo2) / span2])

        adm_idx, _ = select_bayes_optimal_frontier(
            f_norm, tr_pred["p_feas"], beta_risk=self.cfg.beta_risk, ref_pt=(1.0, 1.0)
        )
        if len(adm_idx) == 0:
            # Prefer safest design inside hv_ref if any plausible feasible point exists inside hv_ref
            in_ref = (f_norm[:, 0] < 1.0) & (f_norm[:, 1] < 1.0)
            if np.any(in_ref & (tr_pred["p_feas"] >= 0.40)):
                cand = np.where(in_ref & (tr_pred["p_feas"] >= 0.40))[0]
                safest = int(cand[int(np.argmax(tr_pred["q_feas"][cand]))])
            else:
                safest = int(np.argmax(tr_pred["q_feas"]))
            return X_obs[[safest]], np.array([], dtype=int), tr_pred
        return np.unique(X_obs[adm_idx], axis=0), adm_idx, tr_pred

    def run(self, seed: int) -> SHetKGResult:
        t0 = time.perf_counter()
        rng = np.random.default_rng(int(seed))
        B = int(self.cfg.total_budget)
        d = self.problem.dim

        if self.cfg.trace_checkpoints is not None:
            ckpts = sorted({c for c in self.cfg.trace_checkpoints if 0 < c < B})
        else:
            ckpts = sorted({int(round(B * f)) for f in (0.25, 0.40, 0.55, 0.70, 0.85)})
        ckpt_set = set(ckpts)
        trace: List[Dict[str, Any]] = []

        # ------------------------------------------------------------------
        # Compact Initialization: m_init unique designs + 6 pure-error pairs
        # (Fixed-stage ablation uses legacy 17% Stage-1 r0=3 + 10% Stage-3)
        # ------------------------------------------------------------------
        if self.cfg.fixed_stage_mode:
            s1_budget = max(30, int(round(0.17 * B)))
            m_init = max(10, s1_budget // 3)
            X_init = self._generate_initial_designs(m_init, rng)
            n_init_evals = 0
            for x in X_init:
                for _ in range(3):
                    if n_init_evals >= B:
                        break
                    self._add_observation(x, self.problem.simulate(x, rng))
                    n_init_evals += 1
            s3_budget = int(round(0.10 * B)) if self.cfg.allow_replication else 0
        else:
            n_pe = self.cfg.init_pure_error_anchors if self.cfg.allow_replication else 0
            m_init = min(max(24, d + 6), max(16, int(round(0.14 * B))))
            m_init = min(m_init, B - n_pe)
            X_init = self._generate_initial_designs(m_init, rng)
            n_init_evals = 0
            for x in X_init:
                self._add_observation(x, self.problem.simulate(x, rng))
                n_init_evals += 1
            if n_pe > 0 and n_init_evals < B:
                U_init = self.problem.normalize(X_init)
                anchors = self._select_maximin_anchors(U_init, min(n_pe, len(X_init)))
                for idx_a in anchors:
                    if n_init_evals >= B:
                        break
                    self._add_observation(X_init[idx_a], self.problem.simulate(X_init[idx_a], rng))
                    n_init_evals += 1
            s3_budget = 0

        # Initial surrogate fit + exact REML basis competition
        self._fit_surrogates(check_basis=True)

        total_evals = n_init_evals
        n_seq_explore = 0
        n_seq_replicate = 0
        decision_times: List[float] = []
        steps_since_refit = 0
        steps_since_basis = 0
        last_exceeded = False
        last_was_rep = False

        # ------------------------------------------------------------------
        # Unified Sequential Loop: Exact Bivariate-Normal cHV-KG
        # ------------------------------------------------------------------
        while total_evals < B:
            dt0 = time.perf_counter()
            cur_refit_every = self.cfg.refit_every if len(self._X_int) < 250 else max(self.cfg.refit_every, 25)
            if steps_since_refit >= cur_refit_every:
                do_basis = (steps_since_basis >= self.cfg.basis_check_every) and (total_evals <= 260)
                self._fit_surrogates(check_basis=do_basis)
                steps_since_refit = 0
                if do_basis:
                    steps_since_basis = 0
            elif steps_since_refit > 0:
                self._fast_recondition(refit_tail=(last_exceeded or last_was_rep))
            last_exceeded = False
            last_was_rep = False

            X_obs, U_obs, n_arr, _, _ = self._sync_arrays()
            tr_pred = self._predict_all(U_obs, is_train=True)
            lo1, span1, lo2, span2 = self._normalize_objectives(
                tr_pred["mu1"], tr_pred["mu2"], p_feas_tr=tr_pred["p_feas"], allow_dynamic_ref=True
            )
            norm_params = (lo1, span1, lo2, span2)
            f_norm_obs = np.column_stack([(tr_pred["mu1"] - lo1) / span1, (tr_pred["mu2"] - lo2) / span2])

            adm_idx, _ = select_bayes_optimal_frontier(
                f_norm_obs, tr_pred["p_feas"], beta_risk=self.cfg.beta_risk, ref_pt=(1.0, 1.0)
            )
            # True feasibility discovery ONLY when no design has plausible chance feasibility!
            # (Never stall in EFI when feasible designs already exist outside hv_ref!)
            feas_discovery = (len(adm_idx) == 0) and (float(np.max(tr_pred["p_feas"])) < 0.50)
            f_pf_norm = f_norm_obs[adm_idx] if len(adm_idx) > 0 else np.empty((0, 2), dtype=float)
            best_m_zeta = float(np.min(tr_pred["m_zeta"]))

            # Fixed-stage ablation Stage-3 forced terminal replication branch
            in_fixed_s3 = self.cfg.fixed_stage_mode and (B - total_evals <= s3_budget)

            # 1) Replication branch: exact closed-form KG_rep(x_i) across observed designs
            best_rep_idx = -1
            best_rep_val = 0.0
            if self.cfg.allow_replication and (not self.cfg.fixed_stage_mode or in_fixed_s3):
                if feas_discovery:
                    # During feasibility discovery, score replicating observed near-feasible points
                    # on the EXACT SAME Expected Feasibility Improvement (EFI) scale as exploration!
                    target_z = min(-self.z_crit, best_m_zeta)
                    sig_pre_tr = np.maximum(np.sqrt(tr_pred["v_zeta"]) * tr_pred["rho_zeta"], 1e-8)
                    imp_tr = target_z - tr_pred["m_zeta"]
                    u_tr = imp_tr / sig_pre_tr
                    efi_rep = imp_tr * ndtr(u_tr) + sig_pre_tr * (
                        np.exp(-0.5 * np.clip(u_tr, -12.0, 12.0) ** 2) * INV_SQRT2PI
                    )
                    # Only replicate observed designs with genuine chance-feasibility plausibility
                    # (never waste replications on clearly infeasible designs during discovery!)
                    efi_rep = np.where((tr_pred["p_feas"] >= 0.15) & (n_arr < 12.0), efi_rep, 0.0)
                    if len(efi_rep) > 0:
                        best_rep_idx = int(np.argmax(efi_rep))
                        best_rep_val = float(efi_rep[best_rep_idx])
                else:
                    delta_obs, _ = compute_exclusive_and_marginal_hv(f_norm_obs, adm_idx, ref_pt=(1.0, 1.0))
                    # Exact Chick-Frazier concave-envelope per-evaluation replication VoI:
                    #   max_{b in {1, 2, 4, 8}} (1 / b) * KG_rep(x_i; rho_i^{(b)}, beta)
                    # Resolves the classic S-curve undervaluation of noisy single replications while
                    # remaining identically zero on already-certified (P -> 1) and infeasible (P -> 0) designs!
                    kg_rep = np.zeros(len(delta_obs), dtype=float)
                    for b_sz, rho_b in tr_pred["rho_batch"].items():
                        kg_b = compute_kg_rep(
                            delta_obs, tr_pred["q_feas"], rho_b, beta_risk=self.cfg.beta_risk
                        ) / float(b_sz)
                        np.maximum(kg_rep, kg_b, out=kg_rep)
                    if len(kg_rep) > 0:
                        best_rep_idx = int(np.argmax(kg_rep))
                        best_rep_val = float(kg_rep[best_rep_idx])

            # 2) Exploration branch: exact closed-form KG_exp(x) across MLL-basis discrete candidates
            if in_fixed_s3 and best_rep_idx >= 0 and best_rep_val > 0.0:
                x_next = X_obs[best_rep_idx]
                is_rep = True
            else:
                X_cand = self._generate_candidates(X_obs, tr_pred, adm_idx, rng)
                kg_exp = self._score_explore_candidates(
                    X_cand, f_pf_norm, norm_params, feas_discovery, best_m_zeta
                )
                top3 = np.argsort(kg_exp)[::-1][: min(3, len(kg_exp))]
                x_best_exp, best_exp_val = self._polish_top_candidates(
                    X_cand[top3], f_pf_norm, norm_params, feas_discovery, best_m_zeta
                )
                # Unified decision rule: pick strictly higher exact VoI (cHV-KG or EFI)!
                if (
                    self.cfg.allow_replication
                    and not self.cfg.fixed_stage_mode
                    and best_rep_idx >= 0
                    and best_rep_val > best_exp_val
                ):
                    x_next = X_obs[best_rep_idx]
                    is_rep = True
                else:
                    x_next = x_best_exp
                    is_rep = False

            decision_times.append(time.perf_counter() - dt0)

            y_obs = self.problem.simulate(x_next, rng)
            self._add_observation(x_next, y_obs)
            last_exceeded = bool(float(y_obs[2]) > self.problem.tau_e)
            last_was_rep = bool(is_rep)
            total_evals += 1
            steps_since_refit += 1
            steps_since_basis += 1
            if is_rep:
                n_seq_replicate += 1
            else:
                n_seq_explore += 1

            # Record optional zero-leakage trajectory snapshot
            if self.cfg.record_trace and total_evals in ckpt_set:
                self._fit_surrogates(check_basis=False)
                steps_since_refit = 0
                rec_snap, _, _ = self._recommend_current_frontier()
                trace.append(
                    {
                        "evals": int(total_evals),
                        "stage": "unified_kg",
                        "n_unique": len(self._X_int),
                        "n_seq_rep": int(n_seq_replicate),
                        "recommended_x": rec_snap.copy(),
                        "basis": self.active_basis,
                        "sectp_omega0": float(self.tail_model.omega0),
                        "sectp_tau_delta": float(self.tail_model.tau_delta),
                    }
                )

        # Final exact refit & Bayes-optimal terminal Pareto frontier recommendation
        self._fit_surrogates(check_basis=False)
        rec_x, _, _ = self._recommend_current_frontier()

        return SHetKGResult(
            method_name=self.method_name,
            problem_name=self.problem.name,
            seed=int(seed),
            total_budget=B,
            total_evals=total_evals,
            wall_time_sec=time.perf_counter() - t0,
            avg_decision_ms=1000.0 * float(np.mean(decision_times)) if decision_times else 0.0,
            recommended_x=rec_x,
            n_unique_designs=len(self._X_int),
            n_init_evals=n_init_evals,
            n_seq_explore=n_seq_explore,
            n_seq_replicate=n_seq_replicate,
            selected_basis=self.active_basis,
            basis_delta_ev=float(self.basis_delta_ev),
            sectp_omega0=float(self.tail_model.omega0),
            sectp_tau_delta=float(self.tail_model.tau_delta),
            n_var3_terms=len(self.models[2].sel_var_cols),
            models=self.models,
            tail_model=self.tail_model,
            trace=trace,
        )
