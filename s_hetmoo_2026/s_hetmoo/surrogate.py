"""
Module B/C: Structured Heteroscedastic Surrogate for S-HetMOO.

Combines:
  1. Exact replicate-aggregated sufficient statistics (n_i, y_bar_i, sse_i) keyed by integer tuples.
  2. Pure-error log-variance sparse regression (on designs with n_i >= 2)
     with trigamma weighting, cross-output group importance, null-protected homoscedastic shrinkage,
     and Bayesian posterior epistemic variance v_{eta,k}(x).
  3. Inverse-variance weighted sparse orthogonal trunk (plus hierarchical pairwise interactions)
     coupled with a compressed active-subspace Matern-5/2 residual GP using exact Woodbury
     heteroscedastic aggregation (complexity O(m^3) over unique designs m <= N).
  4. Fixed-model LOO standardized residuals for a gated, shrunk empirical tail quantile;
     this is a working tail correction, not a conformal coverage guarantee.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.linalg import cho_factor, cho_solve
from scipy.optimize import minimize_scalar
from scipy.special import digamma, logsumexp, polygamma
from scipy.stats import f as f_dist
from scipy.stats import norm

from .skeleton import StructuralSkeleton


_MEAN_NOISE_FLOOR = 1e-7
_MEAN_GP_JITTER = 1e-6


def _matern52_kernel(Z1: np.ndarray, Z2: np.ndarray, lengthscale: float) -> np.ndarray:
    """Isotropic Matern-5/2 kernel on standardized active-subspace coordinates Z."""
    diff = Z1[:, None, :] - Z2[None, :, :]
    r = np.sqrt(np.maximum(np.sum(diff * diff, axis=2), 0.0)) / max(lengthscale, 1e-3)
    s5 = np.sqrt(5.0) * r
    return (1.0 + s5 + (5.0 / 3.0) * r * r) * np.exp(-s5)


def _weighted_bic_forward_select(
    X: np.ndarray,
    y: np.ndarray,
    w: np.ndarray,
    max_terms: int = 8,
    bic_penalty_mult: float = 1.0,
    ebic_gamma: float = 0.0,
    ridge: float = 1e-3,
    group_prior_bonus: Optional[np.ndarray] = None,
) -> Tuple[List[int], np.ndarray, float, float]:
    """Weighted forward-stepwise + backward-pruning sparse linear selection by BIC / EBIC.

    When ebic_gamma > 0 (Chen & Chen 2008 Biometrika), adds 2 * ebic_gamma * k_sel * log(p)
    to prevent false-positive selection when p >= n (critical for pure-error log-variance!).
    X does NOT contain intercept (intercept is always included automatically).
    """
    n, p = X.shape
    w = np.maximum(np.asarray(w, dtype=float), 1e-12)
    sw = np.sqrt(w)
    y_w = y * sw

    # Null model (intercept only)
    w_sum = float(np.sum(w))
    mu0 = float(np.sum(w * y) / w_sum)
    rss0 = float(np.sum(w * (y - mu0) ** 2))
    rss0 = max(rss0, 1e-12)
    log_n = np.log(max(n, 2))
    log_p = np.log(max(p, 2))
    bic_null = n * np.log(rss0 / n) + bic_penalty_mult * log_n

    selected: List[int] = []
    best_bic = bic_null
    best_beta = np.array([mu0], dtype=float)
    max_k = min(max_terms, p, max(1, n // 3))

    def fit_subset(cols: List[int]) -> Tuple[np.ndarray, float, float]:
        if not cols:
            return np.array([mu0], dtype=float), rss0, bic_null
        H = np.column_stack([np.ones(n, dtype=float), X[:, cols]])
        Hw = H * sw[:, None]
        k = H.shape[1]
        reg = np.eye(k, dtype=float) * ridge
        reg[0, 0] = 0.0
        G = Hw.T @ Hw + reg
        try:
            beta = np.linalg.solve(G, Hw.T @ y_w)
        except np.linalg.LinAlgError:
            beta = np.linalg.lstsq(Hw, y_w, rcond=None)[0]
        resid = y - H @ beta
        rss = max(float(np.sum(w * resid * resid)), 1e-12)
        ebic_extra = 2.0 * ebic_gamma * len(cols) * log_p
        bic = n * np.log(rss / n) + bic_penalty_mult * k * log_n + ebic_extra
        return beta, rss, bic

    # Forward greedy with optional small cross-output group bonus for tie-breaking
    for _ in range(max_k):
        best_cand = None
        best_cand_score = best_bic
        best_cand_bic = best_bic
        best_cand_beta = best_beta

        # Fast screen top-25 correlated candidates by weighted residual correlation
        if not selected:
            resid_cur = y - mu0
        else:
            H_cur = np.column_stack([np.ones(n, dtype=float), X[:, selected]])
            resid_cur = y - H_cur @ best_beta

        wr = w * resid_cur
        corr_scores = np.abs(X.T @ wr) / (np.sqrt(np.sum((X * X) * w[:, None], axis=0)) + 1e-12)
        if group_prior_bonus is not None:
            corr_scores = corr_scores * (1.0 + 0.15 * group_prior_bonus)
        for c in selected:
            corr_scores[c] = -1.0
        top_cands = np.argsort(-corr_scores)[: min(25, p)]

        for c in top_cands:
            c_int = int(c)
            if c_int in selected or corr_scores[c_int] <= 0:
                continue
            cand_cols = selected + [c_int]
            beta_c, _, bic_c = fit_subset(cand_cols)
            bonus = 0.0
            if group_prior_bonus is not None:
                bonus = 0.4 * float(group_prior_bonus[c_int])
            score_c = bic_c - bonus
            if score_c < best_cand_score - 1e-6:
                best_cand = c_int
                best_cand_score = score_c
                best_cand_bic = bic_c
                best_cand_beta = beta_c

        if best_cand is None:
            break
        selected.append(best_cand)
        best_bic = best_cand_bic
        best_beta = best_cand_beta

    # Backward pruning pass (strict BIC improvement)
    improved = True
    while improved and len(selected) > 0:
        improved = False
        for pos in range(len(selected)):
            trial = selected[:pos] + selected[pos + 1 :]
            beta_t, _, bic_t = fit_subset(trial)
            if bic_t < best_bic - 1e-6:
                selected = trial
                best_bic = bic_t
                best_beta = beta_t
                improved = True
                break

    return selected, best_beta, best_bic, bic_null


@dataclass
class LogVarModel:
    """Sparse null-protected Bayesian linear model for eta(x) = log sigma^2(x)."""
    selected_cols: List[int]
    beta: np.ndarray           # [intercept, beta_sel...]
    cov_beta: np.ndarray       # posterior covariance of beta (for Gauss-Hermite v_eta!)
    pooled_eta: float          # homoscedastic constant log-variance estimate
    shrinkage_rho: float       # 0 = fully pooled homoscedastic, 1 = full heteroscedastic
    eta_clip: Tuple[float, float] = (-11.5, 4.0)

    def predict(self, Psi_v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Return (eta_mean, eta_var) for variance feature matrix Psi_v (K, M_v)."""
        k = Psi_v.shape[0]
        if not self.selected_cols or self.shrinkage_rho <= 1e-6:
            eta_m = np.full(k, self.pooled_eta, dtype=float)
            eta_v = np.full(k, float(self.cov_beta[0, 0]), dtype=float)
            return np.clip(eta_m, self.eta_clip[0], self.eta_clip[1]), np.maximum(eta_v, 1e-6)

        H = np.column_stack([np.ones(k, dtype=float), Psi_v[:, self.selected_cols]])
        eta_het = H @ self.beta
        eta_m = (1.0 - self.shrinkage_rho) * self.pooled_eta + self.shrinkage_rho * eta_het
        # Epistemic variance of eta(x)
        HC = H @ self.cov_beta
        v_het = np.sum(HC * H, axis=1)
        eta_v = (
            (1.0 - self.shrinkage_rho) ** 2 * float(self.cov_beta[0, 0])
            + (self.shrinkage_rho ** 2) * v_het
        )
        eta_m = np.clip(eta_m, self.eta_clip[0], self.eta_clip[1])
        eta_v = np.clip(eta_v, 1e-5, 2.5)
        return eta_m, eta_v


@dataclass
class MeanResidualGP:
    """Weighted Sparse-Trunk Universal Kriging / Residual GP on compressed active subspace."""
    selected_cols: List[int]
    interaction_pairs: List[Tuple[int, int]]
    beta: np.ndarray                 # trunk coefficients [intercept, beta_sel...]
    cov_beta: np.ndarray             # trunk posterior covariance (for epistemic mean uncertainty)
    active_z_dims: List[int]         # compressed subspace indices
    Z_train: np.ndarray              # shape (m, d_act)
    H_train: np.ndarray              # shape (m, 1 + len(selected_cols))
    y_train: np.ndarray              # replicate-averaged y_bar, shape (m,)
    noise_diag: np.ndarray           # sigma^2(x_i) / n_i, shape (m,)
    tau2: float                      # residual GP signal variance
    lengthscale: float               # Matern-5/2 lengthscale on Z
    cho_K: Tuple[np.ndarray, bool]   # Cholesky factor of K_y = tau2 * R + diag(noise_diag)
    alpha_gp: np.ndarray             # K_y^{-1} (y_train - H_train @ beta)
    K_inv: np.ndarray                # explicit K_y^{-1} (m <= 400 -> fast Woodbury & LOO!)
    residual_precision_diag: np.ndarray = field(init=False, repr=False)

    def __post_init__(self) -> None:
        # Integrating the ridge-regularized trend gives the residual precision
        # Q = K^-1 - K^-1 H (H' K^-1 H + Lambda)^-1 H' K^-1.
        # Cache its diagonal once per fit for O(1) replicate scoring.
        Kinv_H = self.K_inv @ self.H_train
        self.residual_precision_diag = np.maximum(
            np.diag(self.K_inv) - np.sum((Kinv_H @ self.cov_beta) * Kinv_H, axis=1),
            1e-12,
        )

    def predict(
        self, H_test: np.ndarray, Z_test: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Return (mu_mean, mu_var) combining sparse linear trunk + residual GP."""
        trunk_mean = H_test @ self.beta
        if self.tau2 <= 1e-10 or len(self.Z_train) == 0:
            v_trunk = np.sum((H_test @ self.cov_beta) * H_test, axis=1)
            return trunk_mean, np.maximum(v_trunk, 1e-8)

        k_star = self.tau2 * _matern52_kernel(Z_test, self.Z_train, self.lengthscale)  # (K, m)
        mu = trunk_mean + k_star @ self.alpha_gp

        # Exact Universal Kriging variance:
        # s^2(x) = tau2 - k*^T K^{-1} k* + (h - H^T K^{-1} k*)^T (H^T K^{-1} H + reg)^{-1} (h - H^T K^{-1} k*)
        Kinv_k = cho_solve(self.cho_K, k_star.T)  # (m, K)
        gp_var = np.maximum(self.tau2 - np.sum(k_star.T * Kinv_k, axis=0), 0.0)
        u_mat = H_test.T - self.H_train.T @ Kinv_k  # (p, K)
        trunk_var = np.sum((self.cov_beta @ u_mat) * u_mat, axis=0)
        total_var = np.maximum(gp_var + trunk_var, 1e-8)
        return mu, total_var

    def loo_residuals(self) -> Tuple[np.ndarray, np.ndarray]:
        """LOO residuals and observation standard deviations for the fitted UK model.

        With support, kernel, noise estimates and ridge penalty held fixed,
        e_i = (Q y)_i / Q_ii and v_i = 1 / Q_ii. The stored alpha_gp is Q y.
        These identities refit the trend after deleting a design; they do not
        redo feature selection or hyperparameter estimation. The observation
        variance includes the numerical nugget used in K.
        """
        e_loo = self.alpha_gp / self.residual_precision_diag
        v_loo = 1.0 / self.residual_precision_diag
        return e_loo, np.sqrt(np.maximum(v_loo, 1e-12))

    def rank1_replicate_var_reduction(self, train_idx: int, sigma2_i: float, n_i: int) -> float:
        """O(1) full-UK variance reduction for one additional replicate at x_i.

        Hold the support, kernel, ridge penalty and per-response noise estimate
        fixed, and reduce the aggregate noise from sigma2_i/n_i to
        sigma2_i/(n_i+1), with the same floor and nugget as the fitted model.
        Writing delta = d_new - d_old and q = Q_ii, Sherman--Morrison gives
        Q_new,ii = q/(1 + delta*q). The full latent variance is d - d^2 Q_ii,
        so its reduction is -delta*(1 - d_old*q)^2/(1 + delta*q).
        The trend posterior covariance changes in this calculation. Refitting
        noise, features or kernel parameters is outside this conditional update.
        """
        d_old = float(self.noise_diag[train_idx]) + _MEAN_GP_JITTER
        d_new = max(sigma2_i / (n_i + 1), _MEAN_NOISE_FLOOR) + _MEAN_GP_JITTER
        delta_d = d_new - d_old
        qii = float(self.residual_precision_diag[train_idx])
        reduction = -delta_d * (1.0 - d_old * qii) ** 2 / (1.0 + delta_d * qii)
        return max(float(reduction), 0.0)


class StructuredHetSurrogate:
    """Complete S-HetMOO joint surrogate managing archive, log-variance, means, and tail calibration."""

    def __init__(
        self,
        skeleton: StructuralSkeleton,
        alpha: float = 0.05,
        use_heteroscedastic: bool = True,
        use_tail_calibration: bool = True,
        oracle_std_fn=None,
        max_var_terms: int = 6,
        max_mean_terms: int = 10,
        max_subspace_dims: int = 8,
    ):
        self.skeleton = skeleton
        self.alpha = float(alpha)
        self.z_gauss = float(norm.ppf(1.0 - alpha))
        self.use_heteroscedastic = use_heteroscedastic
        self.use_tail_calibration = use_tail_calibration
        self.oracle_std_fn = oracle_std_fn
        self.max_var_terms = max_var_terms
        self.max_mean_terms = max_mean_terms
        self.max_subspace_dims = max_subspace_dims

        # Exact integer-key replicate-aggregated archive
        self.key_to_idx: Dict[Tuple[int, ...], int] = {}
        self.X_unique: List[np.ndarray] = []
        self.counts: List[int] = []
        self.y_mean: List[np.ndarray] = []
        self.y_sse: List[np.ndarray] = []  # Welford exact sum of squared deviations within design
        self.total_evals: int = 0

        # Fitted models
        self.var_models: List[Optional[LogVarModel]] = [None, None, None]
        self.mean_models: List[Optional[MeanResidualGP]] = [None, None, None]
        self.active_coord_dims: List[int] = list(range(min(skeleton.dim, max_subspace_dims)))
        self.calibrated_q: float = self.z_gauss

        # Cached empirical arrays
        self._X_arr: Optional[np.ndarray] = None
        self._n_arr: Optional[np.ndarray] = None
        self._Y_arr: Optional[np.ndarray] = None
        self._SSE_arr: Optional[np.ndarray] = None

    def add_observation(self, x_int: np.ndarray, y: np.ndarray) -> int:
        """Record one simulation evaluation using Welford's exact online update."""
        x_int = np.asarray(x_int, dtype=int)
        y = np.asarray(y, dtype=float)
        key = tuple(int(v) for v in x_int)
        idx = self.key_to_idx.get(key)
        if idx is None:
            idx = len(self.X_unique)
            self.key_to_idx[key] = idx
            self.X_unique.append(x_int.copy())
            self.counts.append(1)
            self.y_mean.append(y.copy())
            self.y_sse.append(np.zeros(3, dtype=float))
        else:
            n_new = self.counts[idx] + 1
            delta = y - self.y_mean[idx]
            self.y_mean[idx] = self.y_mean[idx] + delta / n_new
            delta2 = y - self.y_mean[idx]
            self.y_sse[idx] = self.y_sse[idx] + delta * delta2
            self.counts[idx] = n_new
        self.total_evals += 1
        return idx

    def _sync_arrays(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        self._X_arr = np.asarray(self.X_unique, dtype=int)
        self._n_arr = np.asarray(self.counts, dtype=int)
        self._Y_arr = np.asarray(self.y_mean, dtype=float)
        self._SSE_arr = np.asarray(self.y_sse, dtype=float)
        return self._X_arr, self._n_arr, self._Y_arr, self._SSE_arr

    # ------------------------------------------------------------------
    # 1. Pure-Error Log-Variance Field Fitting (Null-Protected)
    # ------------------------------------------------------------------
    def _fit_log_variances(
        self, X: np.ndarray, n_arr: np.ndarray, SSE: np.ndarray, rescreen: bool = True
    ) -> None:
        Psi_v_all = self.skeleton.var_features(X)
        rep_mask = n_arr >= 2
        n_rep_designs = int(np.sum(rep_mask))

        if n_rep_designs < 3 or not self.use_heteroscedastic:
            # Pooled constant variance fallback (or homoscedastic ablation)
            for k in range(3):
                if n_rep_designs >= 1:
                    df_tot = float(np.sum(n_arr[rep_mask] - 1))
                    s2_pool = max(float(np.sum(SSE[rep_mask, k])) / max(df_tot, 1.0), 1e-6)
                    eta0 = float(np.log(s2_pool))
                    v0 = float(polygamma(1, max(0.5 * df_tot, 0.5)))
                else:
                    eta0 = float(np.log(0.01))
                    v0 = 1.0
                self.var_models[k] = LogVarModel(
                    selected_cols=[],
                    beta=np.array([eta0]),
                    cov_beta=np.array([[max(v0, 1e-4)]]),
                    pooled_eta=eta0,
                    shrinkage_rho=0.0,
                )
            return

        # Pure-error targets use within-design deviations, avoiding contamination
        # by the fitted mean. The digamma/trigamma formulas are exact for fixed
        # replicate counts under Gaussian responses; later adaptive counts and
        # non-Gaussian responses use them as working approximations.
        X_rep_psi = Psi_v_all[rep_mask]
        df_i = (n_arr[rep_mask] - 1).astype(float)
        half_df = 0.5 * df_i
        # Unbiased log-chi2 bias correction: E[log(S^2)] = log(sigma^2) + digamma(df/2) - log(df/2)
        bias_corr = digamma(half_df) - np.log(half_df)
        obs_var_w = polygamma(1, half_df)
        weights_pe = 1.0 / np.maximum(obs_var_w, 1e-4)

        w_targets_pe = np.zeros((n_rep_designs, 3), dtype=float)
        pooled_etas = np.zeros(3, dtype=float)
        for k in range(3):
            s2_i = np.maximum(SSE[rep_mask, k] / df_i, 1e-8)
            w_targets_pe[:, k] = np.log(s2_i) - bias_corr
            # Exact df-weighted pooled variance estimate
            s2_pool = max(float(np.sum(SSE[rep_mask, k])) / float(np.sum(df_i)), 1e-7)
            pooled_etas[k] = float(np.log(s2_pool))

        # Anchor-weighted hybrid augmentation (Stage 2+): use anchor LOO residuals
        # to downweight single-evaluation residual targets when their scale is
        # inconsistent with the current model. This empirical weighting does not
        # establish mean unbiasedness or detect every local misspecification.
        single_mask = n_arr == 1
        n_single = int(np.sum(single_mask))
        c_chi1 = float(digamma(0.5) - np.log(0.5))  # -1.27036
        inv_trigamma_half = 1.0 / float(polygamma(1, 0.5))  # ~0.2026 (3x smaller than r=3's 0.608)

        X_comb_list: List[np.ndarray] = []
        y_comb_list: List[np.ndarray] = []
        w_comb_list: List[np.ndarray] = []
        for k in range(3):
            Xk_parts = [X_rep_psi]
            yk_parts = [w_targets_pe[:, k]]
            wk_parts = [weights_pe]

            mm_k = self.mean_models[k]
            if (
                mm_k is not None
                and self.var_models[k] is not None
                and n_single >= 25
                and n_rep_designs >= 8
                and len(mm_k.y_train) == len(X)
            ):
                e_loo, std_loo = mm_k.loo_residuals()
                # The chi-square_1 median (~0.455) is a reference for this scale
                # diagnostic; adaptive LOO residuals are neither iid nor exactly N(0,1).
                z2_pe = (e_loo[rep_mask] / np.maximum(std_loo[rep_mask], 1e-8)) ** 2
                med_ratio = float(np.median(z2_pe)) / 0.4549364
                # Smoothly reduce augmentation weight for inflated anchor residuals.
                audit_trust = float(np.exp(-1.5 * max(med_ratio - 1.35, 0.0)))

                if audit_trust > 0.10:
                    sig2_prev = np.exp(self.var_models[k].predict(Psi_v_all)[0])
                    v_epi = np.maximum(std_loo ** 2 - sig2_prev / np.maximum(n_arr, 1), 0.0)
                    # Only include single-eval points where mean epistemic uncertainty is modest
                    clean_s = single_mask & (v_epi <= 0.85 * sig2_prev)
                    if int(np.sum(clean_s)) >= 15:
                        ratio_noise = sig2_prev[clean_s] / np.maximum(sig2_prev[clean_s] + v_epi[clean_s], 1e-10)
                        sq_debias = np.maximum((e_loo[clean_s] ** 2) * ratio_noise, 1e-8)
                        w_loo = np.log(sq_debias) - c_chi1
                        wt_loo = audit_trust * inv_trigamma_half * ratio_noise
                        Xk_parts.append(Psi_v_all[clean_s])
                        yk_parts.append(w_loo)
                        wk_parts.append(wt_loo)

            X_comb_list.append(np.vstack(Xk_parts))
            y_comb_list.append(np.concatenate(yk_parts))
            w_comb_list.append(np.concatenate(wk_parts))

        # Cross-output standardized correlation score (soft group prior across k=0,1,2)
        group_score = np.zeros(Psi_v_all.shape[1], dtype=float)
        for k in range(3):
            Xk, yk, wk = X_comb_list[k], y_comb_list[k], w_comb_list[k]
            ym = float(np.average(yk, weights=wk))
            wc = wk * (yk - ym)
            num = np.abs(Xk.T @ wc)
            den = np.sqrt(np.sum((Xk ** 2) * wk[:, None], axis=0)) * (
                np.sqrt(np.sum(wk * (yk - ym) ** 2)) + 1e-12
            )
            group_score += (num / (den + 1e-12)) ** 2
        if np.max(group_score) > 0:
            group_score = group_score / np.max(group_score)

        # Fit each output's sparse log-variance model with EBIC + multiplicity-adjusted null protection
        m_v = Psi_v_all.shape[1]
        for k in range(3):
            Xk, yk, wk = X_comb_list[k], y_comb_list[k], w_comb_list[k]
            n_eff = len(yk)
            if rescreen or self.var_models[k] is None:
                # Calibrated EBIC gamma: slightly softer when n_eff >= 80 so d=50 active variance dims are recovered
                gamma_ebic = 0.40 if n_eff >= 80 else 0.50
                sel_cols, _, bic_sel, bic_null = _weighted_bic_forward_select(
                    Xk,
                    yk,
                    wk,
                    max_terms=self.max_var_terms,
                    bic_penalty_mult=1.0,
                    ebic_gamma=gamma_ebic,
                    ridge=0.08,
                    group_prior_bonus=group_score,
                )
            else:
                sel_cols = list(self.var_models[k].selected_cols)

            # Refit Bayesian weighted ridge on selected columns + multiplicity-adjusted null protection
            H_k = (
                np.column_stack([np.ones(n_eff), Xk[:, sel_cols]])
                if sel_cols
                else np.ones((n_eff, 1))
            )
            p_sel = H_k.shape[1]
            # Precision matrix: H^T diag(wk) H + prior_prec
            prior_prec = np.eye(p_sel, dtype=float) * 0.25
            prior_prec[0, 0] = 1e-4
            Hw = H_k * np.sqrt(wk)[:, None]
            prec = Hw.T @ Hw + prior_prec
            cov_b = np.linalg.inv(prec)
            beta = cov_b @ (H_k.T @ (wk * yk))

            # Pooled shrinkage rho in [0, 1], guided by stabilized fixed-model LOO
            # and an F-reference statistic. Selection, ridge and adaptive targets
            # mean this is not an exact post-selection hypothesis test.
            if len(sel_cols) == 0 or n_eff <= p_sel + 2:
                rho = 0.0
            else:
                hat_diag = np.sum((Hw @ cov_b) * Hw, axis=1)
                resid_het = yk - H_k @ beta
                loo_het = resid_het / np.maximum(1.0 - hat_diag, 0.15)
                loo_mse_het = float(np.sum(wk * (loo_het ** 2)))

                w_tot = float(np.sum(wk))
                y_bar_w = float(np.sum(wk * yk) / w_tot)
                loo_null = (yk - y_bar_w) / np.maximum(1.0 - wk / w_tot, 0.15)
                loo_mse_null = float(np.sum(wk * (loo_null ** 2)))

                rss_null = float(np.sum(wk * (yk - y_bar_w) ** 2))
                rss_het = max(float(np.sum(wk * (resid_het ** 2))), 1e-9)
                df1 = float(len(sel_cols))
                df2 = float(max(n_eff - p_sel, 1))
                f_stat = max((rss_null - rss_het) / df1, 0.0) / max(rss_het / df2, 0.50)
                p_raw = float(f_dist.sf(f_stat, df1, df2))
                p_adj = min(1.0, p_raw * max(float(m_v), 1.0))

                if loo_mse_het >= 0.995 * loo_mse_null or p_adj > 0.12:
                    rho = 0.0
                else:
                    # Empirical shrinkage based on the F-reference statistic.
                    rho = float(np.clip(1.0 - 1.0 / max(f_stat, 1.0), 0.0, 1.0))
                    if p_adj < 0.01:
                        rho = max(rho, 0.95)

            self.var_models[k] = LogVarModel(
                selected_cols=sel_cols,
                beta=beta,
                cov_beta=cov_b,
                pooled_eta=float(pooled_etas[k]),
                shrinkage_rho=rho,
            )

    def predict_log_var(self, X_int: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Return (eta_mean (K,3), eta_var (K,3)) for integer batch X_int."""
        X = np.asarray(X_int, dtype=int)
        if X.ndim == 1:
            X = X[None, :]
        K = len(X)
        if self.oracle_std_fn is not None:
            stds = np.asarray(self.oracle_std_fn(X), dtype=float)
            if stds.ndim == 1:
                stds = stds[None, :]
            return 2.0 * np.log(np.maximum(stds, 1e-6)), np.full((K, 3), 1e-6, dtype=float)

        Psi_v = self.skeleton.var_features(X)
        eta_m = np.zeros((K, 3), dtype=float)
        eta_v = np.zeros((K, 3), dtype=float)
        for k in range(3):
            em, ev = self.var_models[k].predict(Psi_v)
            eta_m[:, k] = em
            eta_v[:, k] = ev
        return eta_m, eta_v

    def predict_sigma2(self, X_int: np.ndarray) -> np.ndarray:
        """Plug-in variance sigma^2(x) = exp(eta_mean) (K, 3)."""
        eta_m, _ = self.predict_log_var(X_int)
        return np.exp(eta_m)

    # ------------------------------------------------------------------
    # 2. Compressed Subspace Projection + Weighted Sparse-Trunk Residual GP
    # ------------------------------------------------------------------
    def _extract_subspace_coords(self, X_int: np.ndarray, dims: List[int]) -> np.ndarray:
        """Project X_int onto compressed active subspace (standardized coords or DCT/graph modes)."""
        if self.skeleton.domain_type == "box":
            U = self.skeleton._normalize_u(X_int)
            return U[:, dims]
        if self.skeleton.domain_type == "profile":
            Psi_v = self.skeleton.var_features(X_int)  # [DCT modes 0..d-1, coord linear d..2d-1]
            return Psi_v[:, dims] * 0.35
        if self.skeleton.domain_type == "graph":
            Psi_v = self.skeleton.var_features(X_int)
            return Psi_v[:, dims] * 0.35
        return self.skeleton._normalize_u(X_int)[:, dims]

    def _fit_mean_models(
        self, X: np.ndarray, n_arr: np.ndarray, Y: np.ndarray, rescreen: bool = True
    ) -> None:
        m = len(X)
        sigma2_hat = self.predict_sigma2(X)  # (m, 3)
        Psi_main = self.skeleton.mean_features(X)  # (m, M_main)

        # Step A: Inverse-variance weighted sparse screening for each output k=0,1,2
        selected_main: List[List[int]] = []
        active_groups_score: Dict[int, float] = {}

        # Include active variance groups in subspace awareness!
        for k in range(3):
            vm = self.var_models[k]
            if vm is not None and vm.shrinkage_rho > 0.1:
                for pos, col in enumerate(vm.selected_cols):
                    g = self.skeleton.var_feature_groups[col]
                    active_groups_score[g] = active_groups_score.get(g, 0.0) + (
                        2.0 if k == 2 else 0.8
                    ) * abs(float(vm.beta[pos + 1]))

        for k in range(3):
            w_inv = n_arr.astype(float) / np.maximum(sigma2_hat[:, k], 1e-6)
            # Clip extreme inverse-variance ratios to avoid single-point leverage collapse
            w_med = float(np.median(w_inv))
            w_inv = np.clip(w_inv, 0.05 * w_med, 20.0 * w_med)

            if rescreen or self.mean_models[k] is None:
                sel_k, beta_k, _, _ = _weighted_bic_forward_select(
                    Psi_main,
                    Y[:, k],
                    w_inv,
                    max_terms=self.max_mean_terms,
                    bic_penalty_mult=1.0,
                    ebic_gamma=0.35,
                    ridge=1e-3,
                )
            else:
                sel_k = [c for c in self.mean_models[k].selected_cols if c < Psi_main.shape[1]]
                beta_k = self.mean_models[k].beta[: len(sel_k) + 1]
            selected_main.append(sel_k)
            for pos, col in enumerate(sel_k):
                g = self.skeleton.mean_feature_groups[col]
                mag = abs(float(beta_k[pos + 1])) if (pos + 1) < len(beta_k) else 0.5
                active_groups_score[g] = active_groups_score.get(g, 0.0) + mag

        # Determine compressed active subspace dims (cap at max_subspace_dims)
        max_valid_dim = (
            self.skeleton.dim
            if self.skeleton.domain_type == "box"
            else self.skeleton.var_features(X[:1]).shape[1]
        )
        ranked_groups = [
            g for g, _ in sorted(active_groups_score.items(), key=lambda kv: -kv[1]) if g < max_valid_dim
        ]
        if not ranked_groups:
            ranked_groups = list(range(min(self.skeleton.dim, self.max_subspace_dims)))
        self.active_coord_dims = ranked_groups[: self.max_subspace_dims]
        Z_train = self._extract_subspace_coords(X, self.active_coord_dims)

        # Build hierarchical pairwise interaction candidates among top-5 active box/profile dims
        top_inter_dims = [g for g in self.active_coord_dims[:5] if g < self.skeleton.dim]
        cand_pairs = [
            (top_inter_dims[a], top_inter_dims[b])
            for a in range(len(top_inter_dims))
            for b in range(a + 1, len(top_inter_dims))
        ]
        Psi_full = self.skeleton.mean_features(X, interaction_pairs=cand_pairs) if cand_pairs else Psi_main

        # Step B: Fit Weighted Sparse-Trunk + Active-Subspace Matern-5/2 Residual GP for k=0,1,2
        for k in range(3):
            noise_diag = np.maximum(sigma2_hat[:, k] / np.maximum(n_arr, 1), _MEAN_NOISE_FLOOR)
            w_inv = 1.0 / noise_diag
            w_med = float(np.median(w_inv))
            w_inv_clip = np.clip(w_inv, 0.05 * w_med, 20.0 * w_med)

            if rescreen or self.mean_models[k] is None:
                sel_full, _, _, _ = _weighted_bic_forward_select(
                    Psi_full,
                    Y[:, k],
                    w_inv_clip,
                    max_terms=self.max_mean_terms,
                    bic_penalty_mult=1.05,
                    ebic_gamma=0.35,
                    ridge=1e-3,
                )
                # Keep only interaction pairs actually selected
                n_main = Psi_main.shape[1]
                kept_main = [c for c in sel_full if c < n_main]
                kept_pairs = [cand_pairs[c - n_main] for c in sel_full if c >= n_main]
                Psi_k = self.skeleton.mean_features(X, interaction_pairs=kept_pairs)
                sel_k_final = kept_main + list(range(n_main, n_main + len(kept_pairs)))
            else:
                kept_pairs = list(self.mean_models[k].interaction_pairs)
                Psi_k = self.skeleton.mean_features(X, interaction_pairs=kept_pairs)
                sel_k_final = list(self.mean_models[k].selected_cols)

            H_train = (
                np.column_stack([np.ones(m, dtype=float), Psi_k[:, sel_k_final]])
                if sel_k_final
                else np.ones((m, 1), dtype=float)
            )
            p_k = H_train.shape[1]
            # Weighted GLS initial trunk fit
            Hw = H_train * np.sqrt(w_inv_clip)[:, None]
            reg_b = np.eye(p_k, dtype=float) * 1e-3
            reg_b[0, 0] = 1e-6
            beta_init = np.linalg.solve(Hw.T @ Hw + reg_b, Hw.T @ (Y[:, k] * np.sqrt(w_inv_clip)))
            resid = Y[:, k] - H_train @ beta_init

            # Fast marginal log-likelihood fit of residual GP (tau2, lengthscale):
            # Only perform full 2D MLL optimization on rescreen/init steps; reuse (tau2, ls)
            # on intermediate steps for a ~15x speedup while keeping exact Cholesky & GLS updates!
            if rescreen or self.mean_models[k] is None:
                resid_var = float(np.var(resid)) if m > 2 else 0.05
                mean_noise = float(np.mean(noise_diag))
                excess_var = max(resid_var - mean_noise, 1e-4)

                def neg_log_lik(log_ls: float, tau2_val: float) -> float:
                    ls = float(np.exp(log_ls))
                    K_mat = tau2_val * _matern52_kernel(Z_train, Z_train, ls)
                    K_mat[np.diag_indices(m)] += noise_diag + _MEAN_GP_JITTER
                    try:
                        c_fac = cho_factor(K_mat, lower=True, check_finite=False)
                    except np.linalg.LinAlgError:
                        return 1e12
                    logdet = 2.0 * float(np.sum(np.log(np.diag(c_fac[0]))))
                    quad = float(np.dot(resid, cho_solve(c_fac, resid, check_finite=False)))
                    return 0.5 * (logdet + quad)

                best_nll = 1e18
                best_ls = 1.0
                best_tau2 = excess_var
                tau2_grid = [max(excess_var * f, 1e-5) for f in (0.15, 0.5, 1.0, 2.0)]
                ls_grid = [0.35, 0.7, 1.2, 2.2, 4.0]
                for t2 in tau2_grid:
                    for ls in ls_grid:
                        val = neg_log_lik(np.log(ls), t2)
                        if val < best_nll:
                            best_nll = val
                            best_ls = ls
                            best_tau2 = t2

                opt_res = minimize_scalar(
                    lambda log_ls: neg_log_lik(log_ls, best_tau2),
                    bounds=(np.log(max(best_ls * 0.4, 0.15)), np.log(min(best_ls * 2.5, 8.0))),
                    method="bounded",
                    options={"maxiter": 10},
                )
                if opt_res.success and opt_res.fun < best_nll:
                    best_ls = float(np.exp(opt_res.x))
            else:
                best_tau2 = float(self.mean_models[k].tau2)
                best_ls = float(self.mean_models[k].lengthscale)

            # Final Universal Kriging exact Cholesky & GLS beta update
            K_mat = best_tau2 * _matern52_kernel(Z_train, Z_train, best_ls)
            K_mat[np.diag_indices(m)] += noise_diag + _MEAN_GP_JITTER
            cho_K = cho_factor(K_mat, lower=True, check_finite=False)
            K_inv = cho_solve(cho_K, np.eye(m, dtype=float), check_finite=False)
            K_inv = 0.5 * (K_inv + K_inv.T)

            # Exact GLS trunk beta & posterior covariance: (H^T K^{-1} H + reg)^{-1}
            Kinv_H = K_inv @ H_train
            Ht_Kinv_H = H_train.T @ Kinv_H + reg_b
            cov_beta = np.linalg.inv(Ht_Kinv_H)
            beta_gls = cov_beta @ (H_train.T @ (K_inv @ Y[:, k]))
            alpha_gp = K_inv @ (Y[:, k] - H_train @ beta_gls)

            self.mean_models[k] = MeanResidualGP(
                selected_cols=sel_k_final,
                interaction_pairs=kept_pairs,
                beta=beta_gls,
                cov_beta=cov_beta,
                active_z_dims=list(self.active_coord_dims),
                Z_train=Z_train.copy(),
                H_train=H_train.copy(),
                y_train=Y[:, k].copy(),
                noise_diag=noise_diag.copy(),
                tau2=best_tau2,
                lengthscale=best_ls,
                cho_K=cho_K,
                alpha_gp=alpha_gp,
                K_inv=K_inv,
            )

    # ------------------------------------------------------------------
    # 3. Empirical Tail Quantile Correction (Fixed-Model LOO Standardized Residuals)
    # ------------------------------------------------------------------
    def _calibrate_tail_quantile(self, X: np.ndarray, n_arr: np.ndarray) -> None:
        if not self.use_tail_calibration or self.mean_models[2] is None:
            self.calibrated_q = self.z_gauss
            return

        # Use fixed-model LOO residuals on single-observation designs (n_i == 1),
        # because un-averaged observations preserve the true skewness/heavy tail of eps_3!
        e_loo, std_loo = self.mean_models[2].loo_residuals()
        sig3_hat = np.sqrt(np.maximum(self.predict_sigma2(X)[:, 2], 1e-8))
        # Filter to single-eval designs where mean uncertainty doesn't overwhelm noise
        epistemic_var = np.maximum(std_loo ** 2 - sig3_hat ** 2 / np.maximum(n_arr, 1), 0.0)
        good_mask = (n_arr == 1) & (epistemic_var <= 1.0 * (sig3_hat ** 2))
        n_good = int(np.sum(good_mask))

        if n_good < 25:
            # Too few selected single-evaluation residuals: keep the Gaussian reference.
            self.calibrated_q = self.z_gauss
            return

        z_res = e_loo[good_mask] / np.maximum(std_loo[good_mask], 1e-8)
        # Standardize to zero-mean, unit-variance pure distributional shape!
        # Without dividing by z_sd, any residual GP underfitting (z_sd > 1.0) gets
        # double-counted into q_emp (inflating q_emp far above true q_{1-alpha}(eps_3)
        # where E[eps_3]=0, Var(eps_3)=1 by Eq. (3.1)).
        z_cent = z_res - float(np.mean(z_res))
        z_sd = float(np.std(z_cent, ddof=1)) + 1e-12
        z_std = z_cent / z_sd

        # Empirical upper quantile on standardized shape residuals. Adaptive
        # sampling, LOO dependence, gating and clipping preclude a conformal claim.
        level = min(((n_good + 1.0) * (1.0 - self.alpha)) / float(n_good), 0.985)
        q_emp = float(np.quantile(z_std, level))
        q_lo = float(np.quantile(z_std, self.alpha))

        # Check right-skewness evidence (third central moment + upper/lower tail asymmetry)
        skew = float(np.mean(z_std ** 3))
        asym = q_emp + q_lo  # ~0 for symmetric Gaussian, > 0.35 for right-skewed Exp/Gamma/LogNormal

        # Smooth shrinkage: only inflate above z_gauss when genuine right-tail asymmetry exists,
        # preventing both false conservatism on Gaussian tasks and overshoot under tight margins.
        if skew > 0.35 and asym > 0.25 and q_emp > self.z_gauss:
            kappa = 25.0
            w_emp = n_good / (n_good + kappa)
            q_cal = (1.0 - w_emp) * self.z_gauss + w_emp * q_emp
            self.calibrated_q = float(np.clip(q_cal, self.z_gauss, self.z_gauss + 0.65))
        else:
            self.calibrated_q = self.z_gauss

    # ------------------------------------------------------------------
    # Full Refit & Fast Batch Prediction
    # ------------------------------------------------------------------
    def fit(self, rescreen: bool = True) -> None:
        X, n_arr, Y, SSE = self._sync_arrays()
        self._fit_log_variances(X, n_arr, SSE, rescreen=rescreen)
        self._fit_mean_models(X, n_arr, Y, rescreen=rescreen)
        self._calibrate_tail_quantile(X, n_arr)

    def predict_all(
        self, X_int: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Batch predict (mu_mean (K,3), mu_var (K,3), eta_mean (K,3), eta_var (K,3))."""
        X = np.asarray(X_int, dtype=int)
        if X.ndim == 1:
            X = X[None, :]
        K = len(X)
        eta_m, eta_v = self.predict_log_var(X)
        mu_m = np.zeros((K, 3), dtype=float)
        mu_v = np.zeros((K, 3), dtype=float)

        Z_test = self._extract_subspace_coords(X, self.active_coord_dims)
        for k in range(3):
            mm = self.mean_models[k]
            Psi_k = self.skeleton.mean_features(X, interaction_pairs=mm.interaction_pairs)
            H_test = (
                np.column_stack([np.ones(K, dtype=float), Psi_k[:, mm.selected_cols]])
                if mm.selected_cols
                else np.ones((K, 1), dtype=float)
            )
            mk, vk = mm.predict(H_test, Z_test)
            mu_m[:, k] = mk
            mu_v[:, k] = vk
        return mu_m, mu_v, eta_m, eta_v

    def predict_log_chance_feasibility(
        self,
        mu3: np.ndarray,
        var_mu3: np.ndarray,
        eta3: np.ndarray,
        var_eta3: np.ndarray,
        tau_e: float,
        q_factor: Optional[float] = None,
    ) -> np.ndarray:
        """Seven-point Gauss-Hermite approximation to log P_feas(x), evaluated in log space.

        Mathematically identical to log(predict_chance_feasibility(...)) whenever P_feas > 1e-12,
        Log-space evaluation retains ranking when the probability is very small.
        """
        q_use = self.calibrated_q if q_factor is None else float(q_factor)
        nodes, log_weights = _GH7_NODES, _GH7_LOG_WEIGHTS
        sd_mu = np.sqrt(np.maximum(var_mu3, 1e-10))[:, None]   # (K, 1)
        sd_eta = np.sqrt(np.maximum(var_eta3, 1e-10))[:, None] # (K, 1)
        eta_grid = eta3[:, None] + sd_eta * nodes[None, :]     # (K, 7)
        sig_grid = np.exp(0.5 * np.clip(eta_grid, -12.0, 5.0)) # (K, 7)
        z_arg = (tau_e - mu3[:, None] - q_use * sig_grid) / sd_mu
        return logsumexp(norm.logcdf(z_arg) + log_weights[None, :], axis=1)

    def predict_chance_feasibility(
        self,
        mu3: np.ndarray,
        var_mu3: np.ndarray,
        eta3: np.ndarray,
        var_eta3: np.ndarray,
        tau_e: float,
        q_factor: Optional[float] = None,
    ) -> np.ndarray:
        """Seven-point quadrature for the working posterior feasibility probability,
        propagating mean and log-variance epistemic uncertainty.

        P_feas(x) = E_{eta3 ~ N(eta_hat, v_eta)} [ Phi((tau - mu_hat - q * exp(eta3/2)) / s_mu) ]
        """
        log_p = self.predict_log_chance_feasibility(
            mu3, var_mu3, eta3, var_eta3, tau_e=tau_e, q_factor=q_factor
        )
        return np.clip(np.exp(np.clip(log_p, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)


# Precompute 7-point standard-normal Gauss-Hermite quadrature nodes & normalized weights
_gh_x, _gh_w = np.polynomial.hermite.hermgauss(7)
_GH7_NODES = np.sqrt(2.0) * _gh_x
_GH7_WEIGHTS = _gh_w / np.sqrt(np.pi)
_GH7_LOG_WEIGHTS = np.log(_GH7_WEIGHTS)
