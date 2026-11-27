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
    use_kish_neff: bool = False,
) -> Tuple[List[int], np.ndarray, float, float]:
    """Weighted forward-stepwise + backward-pruning sparse linear selection by BIC / EBIC.

    When ebic_gamma > 0 (Chen & Chen 2008 Biometrika), adds 2 * ebic_gamma * k_sel * log(p)
    to prevent false-positive selection when p >= n (critical for pure-error log-variance!).
    When use_kish_neff=True, scales the BIC likelihood term by Kish effective sample size
    n_eff = (sum w)^2 / sum(w^2) to guard against heterogeneous anchor/singleton weights.
    X does NOT contain intercept (intercept is always included automatically).
    """
    n, p = X.shape
    w = np.maximum(np.asarray(w, dtype=float), 1e-12)
    sw = np.sqrt(w)
    y_w = y * sw

    # Null model (intercept only)
    w_sum = float(np.sum(w))
    n_bic = (
        max(float((w_sum * w_sum) / max(float(np.sum(w * w)), 1e-18)), 2.0)
        if use_kish_neff
        else float(n)
    )
    denom_rss = w_sum if use_kish_neff else float(n)
    mu0 = float(np.sum(w * y) / w_sum)
    rss0 = float(np.sum(w * (y - mu0) ** 2))
    rss0 = max(rss0, 1e-12)
    log_n = np.log(max(n_bic, 2.0))
    log_p = np.log(max(p, 2))
    bic_null = n_bic * np.log(rss0 / denom_rss) + bic_penalty_mult * log_n

    selected: List[int] = []
    best_bic = bic_null
    best_beta = np.array([mu0], dtype=float)
    max_k = min(max_terms, p, max(1, int(n_bic) // 3))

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
        bic = n_bic * np.log(rss / denom_rss) + bic_penalty_mult * k * log_n + ebic_extra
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
    post_cal_shift: float = 0.0  # Exact post-pooling Total-SSE calibration shift

    def predict(self, Psi_v: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Return (eta_mean, eta_var) for variance feature matrix Psi_v (K, M_v)."""
        k = Psi_v.shape[0]
        if not self.selected_cols or self.shrinkage_rho <= 1e-6:
            eta_m = np.full(k, self.pooled_eta + self.post_cal_shift, dtype=float)
            eta_v = np.full(k, float(self.cov_beta[0, 0]), dtype=float)
            return np.clip(eta_m, self.eta_clip[0], self.eta_clip[1]), np.maximum(eta_v, 1e-6)

        H = np.column_stack([np.ones(k, dtype=float), Psi_v[:, self.selected_cols]])
        eta_het = H @ self.beta
        eta_blend = np.clip(
            (1.0 - self.shrinkage_rho) * self.pooled_eta + self.shrinkage_rho * eta_het,
            self.eta_clip[0],
            self.eta_clip[1],
        )
        eta_m = np.clip(eta_blend + self.post_cal_shift, self.eta_clip[0], self.eta_clip[1])
        # Epistemic variance of eta(x)
        HC = H @ self.cov_beta
        v_het = np.sum(HC * H, axis=1)
        eta_v = (
            (1.0 - self.shrinkage_rho) ** 2 * float(self.cov_beta[0, 0])
            + (self.shrinkage_rho ** 2) * v_het
        )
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
        self.y3_samples: List[List[float]] = []  # Raw constraint observations per unique design
        self.total_evals: int = 0

        # Fitted models
        self.var_models: List[Optional[LogVarModel]] = [None, None, None]
        self.mean_models: List[Optional[MeanResidualGP]] = [None, None, None]
        self.active_coord_dims: List[int] = list(range(min(skeleton.dim, max_subspace_dims)))
        self.calibrated_q: float = self.z_gauss

        # Cached empirical arrays & sample-split directional gate cache
        self._X_arr: Optional[np.ndarray] = None
        self._n_arr: Optional[np.ndarray] = None
        self._Y_arr: Optional[np.ndarray] = None
        self._SSE_arr: Optional[np.ndarray] = None
        self._cached_split_pass: List[bool] = [False, False, False]
        self._last_split_dirs: List[Tuple[List[int], np.ndarray]] = [
            ([], np.zeros(1, dtype=float)) for _ in range(3)
        ]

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
            self.y3_samples.append([float(y[2])])
        else:
            n_new = self.counts[idx] + 1
            delta = y - self.y_mean[idx]
            self.y_mean[idx] = self.y_mean[idx] + delta / n_new
            delta2 = y - self.y_mean[idx]
            self.y_sse[idx] = self.y_sse[idx] + delta * delta2
            self.counts[idx] = n_new
            self.y3_samples[idx].append(float(y[2]))
        self.total_evals += 1
        return idx

    def exceedance_counts(self, tau_e: float) -> np.ndarray:
        """Return observed physical constraint exceedance counts k_i = sum_r I(Y_{3,i,r} > tau_e)."""
        thr = float(tau_e)
        return np.array([sum(1 for v in vals if v > thr) for vals in self.y3_samples], dtype=int)

    def _sync_arrays(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        self._X_arr = np.asarray(self.X_unique, dtype=int)
        self._n_arr = np.asarray(self.counts, dtype=int)
        self._Y_arr = np.asarray(self.y_mean, dtype=float)
        self._SSE_arr = np.asarray(self.y_sse, dtype=float)
        return self._X_arr, self._n_arr, self._Y_arr, self._SSE_arr

    # ------------------------------------------------------------------
    # 1. Pure-Error Log-Variance Field Fitting (Null-Protected, Exact Post-Pooling SSE)
    # ------------------------------------------------------------------
    def _singleton_only_var_directions(
        self, X_s: np.ndarray, Y_s: np.ndarray, Psi_v_s: np.ndarray
    ) -> List[Tuple[List[int], np.ndarray]]:
        """Strictly disjoint singleton-only log-variance directions (S-only; reads zero data from R).

        Fits an auxiliary sparse-trunk + residual-GP mean model exclusively on singleton
        observations {(X_s, Y_s)}, computes exact LOO residuals strictly inside S, and
        selects/fits sparse log-variance directions measurable solely with respect to
        {Y(x_j)}_{j in S} (and design coordinates). Guarantees zero response leakage
        from replicated pure-error anchors R into the directional sample-split test.
        """
        n_s = len(X_s)
        Psi_main_s = self.skeleton.mean_features(X_s)
        w_ones = np.ones(n_s, dtype=float)
        max_m_terms = min(self.max_mean_terms, max(1, n_s // 5))

        sel_trunks: List[List[int]] = []
        active_scores: Dict[int, float] = {}
        for k in range(3):
            sel_k, beta_k, _, _ = _weighted_bic_forward_select(
                Psi_main_s,
                Y_s[:, k],
                w_ones,
                max_terms=max_m_terms,
                bic_penalty_mult=1.0,
                ebic_gamma=0.35,
                ridge=1e-3,
            )
            sel_trunks.append(sel_k)
            for pos, col in enumerate(sel_k):
                g = self.skeleton.mean_feature_groups[col]
                mag = abs(float(beta_k[pos + 1])) if (pos + 1) < len(beta_k) else 0.5
                active_scores[g] = active_scores.get(g, 0.0) + mag

        max_valid_dim = (
            self.skeleton.dim
            if self.skeleton.domain_type == "box"
            else Psi_v_s.shape[1]
        )
        ranked_g = [
            g for g, _ in sorted(active_scores.items(), key=lambda kv: -kv[1]) if g < max_valid_dim
        ]
        if not ranked_g:
            ranked_g = list(range(min(self.skeleton.dim, self.max_subspace_dims)))
        act_dims_s = ranked_g[: self.max_subspace_dims]
        Z_s = self._extract_subspace_coords(X_s, act_dims_s)

        # Hierarchical pairwise interactions strictly from S-only active dims (zero data from R!)
        top_inter_s = [g for g in act_dims_s[:5] if g < self.skeleton.dim]
        cand_pairs_s = [
            (top_inter_s[a], top_inter_s[b])
            for a in range(len(top_inter_s))
            for b in range(a + 1, len(top_inter_s))
        ]
        Psi_full_s = (
            self.skeleton.mean_features(X_s, interaction_pairs=cand_pairs_s)
            if cand_pairs_s
            else Psi_main_s
        )

        # Precompute three Matern-5/2 correlation matrices on Z_s shared across all 3 outputs
        ls_grid = (0.45, 1.0, 2.2)
        R_mats = [_matern52_kernel(Z_s, Z_s, ls) for ls in ls_grid]

        c_chi1 = float(digamma(0.5) - np.log(0.5))
        w_chi1 = np.full(n_s, 1.0 / float(polygamma(1, 0.5)), dtype=float)
        w_s_targets = np.zeros((n_s, 3), dtype=float)

        for k in range(3):
            if cand_pairs_s:
                sel_k, _, _, _ = _weighted_bic_forward_select(
                    Psi_full_s,
                    Y_s[:, k],
                    w_ones,
                    max_terms=max_m_terms,
                    bic_penalty_mult=1.05,
                    ebic_gamma=0.35,
                    ridge=1e-3,
                )
                Psi_use_s = Psi_full_s
            else:
                sel_k = sel_trunks[k]
                Psi_use_s = Psi_main_s
            H_s = (
                np.column_stack([np.ones(n_s, dtype=float), Psi_use_s[:, sel_k]])
                if sel_k
                else np.ones((n_s, 1), dtype=float)
            )
            p_k = H_s.shape[1]
            reg_b = np.eye(p_k, dtype=float) * 1e-3
            reg_b[0, 0] = 1e-6
            beta_ols = np.linalg.solve(H_s.T @ H_s + reg_b, H_s.T @ Y_s[:, k])
            resid = Y_s[:, k] - H_s @ beta_ols
            r_var = max(float(np.var(resid)), 1e-6)

            best_nll = 1e18
            best_cho = None
            for R_m in R_mats:
                for nf in (0.06, 0.22, 0.55):
                    tau2 = max(r_var * (1.0 - nf), 1e-6)
                    sig2_n = max(r_var * nf, _MEAN_NOISE_FLOOR)
                    K_m = tau2 * R_m
                    K_m[np.diag_indices(n_s)] += sig2_n + _MEAN_GP_JITTER
                    try:
                        c_fac = cho_factor(K_m, lower=True, check_finite=False)
                    except np.linalg.LinAlgError:
                        continue
                    logdet = 2.0 * float(np.sum(np.log(np.diag(c_fac[0]))))
                    quad = float(np.dot(resid, cho_solve(c_fac, resid, check_finite=False)))
                    nll = 0.5 * (logdet + quad)
                    if nll < best_nll:
                        best_nll = nll
                        best_cho = c_fac

            if best_cho is not None:
                K_inv = cho_solve(best_cho, np.eye(n_s, dtype=float), check_finite=False)
                K_inv = 0.5 * (K_inv + K_inv.T)
                Kinv_H = K_inv @ H_s
                cov_b = np.linalg.inv(H_s.T @ Kinv_H + reg_b)
                beta_g = cov_b @ (H_s.T @ (K_inv @ Y_s[:, k]))
                alpha_s = K_inv @ (Y_s[:, k] - H_s @ beta_g)
                q_diag = np.maximum(
                    np.diag(K_inv) - np.sum((Kinv_H @ cov_b) * Kinv_H, axis=1), 1e-12
                )
                e_loo_s = alpha_s / q_diag
            else:
                e_loo_s = resid

            sq_raw = e_loo_s ** 2
            med_sq = max(float(np.median(sq_raw)) / 0.4549364, 1e-7)
            s2_s_mod = np.maximum((sq_raw + 0.05 * med_sq) / 1.05, 1e-8)
            w_s_targets[:, k] = np.log(s2_s_mod) - c_chi1

        # Cross-output group score computed strictly on S
        group_s = np.zeros(Psi_v_s.shape[1], dtype=float)
        for k in range(3):
            yk = w_s_targets[:, k]
            yc = yk - float(np.mean(yk))
            num = np.abs(Psi_v_s.T @ yc)
            den = np.sqrt(np.sum(Psi_v_s ** 2, axis=0)) * (np.sqrt(np.sum(yc ** 2)) + 1e-12)
            group_s += (num / (den + 1e-12)) ** 2
        if np.max(group_s) > 0:
            group_s = group_s / np.max(group_s)

        dirs_out: List[Tuple[List[int], np.ndarray]] = []
        for k in range(3):
            yk = w_s_targets[:, k]
            # Mild EBIC (ebic_gamma=0.18) strictly on S blocks high-dimensional noise columns
            # (e.g., p=100 in 50D) while preserving strong detection power for true variance
            # directions; Type-I error is controlled independently on held-out R!
            sel_s, _, _, _ = _weighted_bic_forward_select(
                Psi_v_s,
                yk,
                w_chi1,
                max_terms=self.max_var_terms,
                bic_penalty_mult=1.0,
                ebic_gamma=0.08,
                ridge=0.06,
                group_prior_bonus=group_s,
            )
            if not sel_s:
                dirs_out.append(([], np.array([float(np.mean(yk))], dtype=float)))
            else:
                Hs = np.column_stack([np.ones(n_s, dtype=float), Psi_v_s[:, sel_s]])
                Hsw = Hs * np.sqrt(w_chi1)[:, None]
                reg_s = np.eye(Hs.shape[1], dtype=float) * 0.20
                reg_s[0, 0] = 1e-4
                beta_s = np.linalg.solve(Hsw.T @ Hsw + reg_s, Hs.T @ (w_chi1 * yk))
                dirs_out.append((sel_s, beta_s))
        return dirs_out

    def _fit_log_variances(
        self, X: np.ndarray, n_arr: np.ndarray, Y: np.ndarray, SSE: np.ndarray, rescreen: bool = True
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
                    post_cal_shift=0.0,
                )
            return

        # Pure-error targets on replicated anchors R with censoring-neutral moderation:
        #   - Unclamped anchors (SSE > 0) identify the spatial variance shape.
        #   - Clamped point-mass anchors (SSE == 0) are treated as right-censored
        #     (neutral geometric scale with reduced weight 0.15 so they do not induce
        #     an artificial downward cliff), while ALL anchors (including SSE == 0)
        #     enter the exact post-pooling Total-SSE scale conservation identity!
        X_rep_psi = Psi_v_all[rep_mask]
        df_i = (n_arr[rep_mask] - 1).astype(float)
        nu0_eb = 0.08
        df_eb = df_i + nu0_eb
        half_df_eb = 0.5 * df_eb
        bias_corr = digamma(half_df_eb) - np.log(half_df_eb)
        obs_var_w = polygamma(1, half_df_eb)
        weights_pe_base = 1.0 / np.maximum(obs_var_w, 1e-4)

        w_targets_pe = np.zeros((n_rep_designs, 3), dtype=float)
        weights_pe_mat = np.zeros((n_rep_designs, 3), dtype=float)
        pooled_etas = np.zeros(3, dtype=float)
        s2_pool_lin = np.zeros(3, dtype=float)
        s2_raw_rep = np.zeros((n_rep_designs, 3), dtype=float)
        for k in range(3):
            s2_raw = SSE[rep_mask, k] / df_i
            s2_raw_rep[:, k] = s2_raw
            s2_pool = max(float(np.sum(SSE[rep_mask, k])) / float(np.sum(df_i)), 1e-7)
            s2_pool_lin[k] = s2_pool
            pooled_etas[k] = float(np.log(s2_pool))

            clamped_mask = s2_raw <= max(1e-10 * s2_pool, 1e-11)
            pos_vals = s2_raw[~clamped_mask]
            if len(pos_vals) > 0:
                s2_quiet_prior = float(np.quantile(pos_vals, 0.15))
                s2_geom = float(np.exp(np.mean(np.log(np.maximum(pos_vals, 1e-10)))))
            else:
                s2_quiet_prior = s2_pool
                s2_geom = s2_pool

            s2_mod = np.maximum((SSE[rep_mask, k] + nu0_eb * s2_quiet_prior) / df_eb, 1e-8)
            w_t = np.log(s2_mod) - bias_corr
            wt_k = weights_pe_base.copy()
            if np.any(clamped_mask):
                # Right-censored zero-SSE anchor: neutral geometric scale with low weight
                # (never manufactures a fake downward slope; exact SSE is preserved post-pooling!)
                w_t[clamped_mask] = np.log(max(s2_geom, 1e-8))
                wt_k[clamped_mask] *= 0.15
            w_targets_pe[:, k] = w_t
            weights_pe_mat[:, k] = wt_k

        # Strictly disjoint S -> R sample-split directional validation (on rescreen=True):
        # Fits auxiliary mean & variance directions strictly on singletons S (reading ZERO
        # responses from R) and tests 1-df positive alignment on pure-error anchors R.
        single_mask = n_arr == 1
        n_single = int(np.sum(single_mask))
        if rescreen and n_single >= 20 and n_rep_designs >= 8:
            split_dirs = self._singleton_only_var_directions(
                X[single_mask], Y[single_mask], Psi_v_all[single_mask]
            )
            self._last_split_dirs = split_dirs
            for k in range(3):
                sel_s, beta_s = split_dirs[k]
                if not sel_s:
                    self._cached_split_pass[k] = False
                    continue
                y_pe_k = w_targets_pe[:, k]
                w_pe_k = weights_pe_mat[:, k]
                w_pe_sum = float(np.sum(w_pe_k))
                y_pe_bar = float(np.sum(w_pe_k * y_pe_k) / w_pe_sum)
                pred_pe = X_rep_psi[:, sel_s] @ beta_s[1:]
                pred_pe_c = pred_pe - float(np.sum(w_pe_k * pred_pe) / w_pe_sum)
                denom_pe = float(np.sum(w_pe_k * (pred_pe_c ** 2)))
                if denom_pe <= 1e-9:
                    self._cached_split_pass[k] = False
                else:
                    slope_pe = float(np.sum(w_pe_k * pred_pe_c * (y_pe_k - y_pe_bar)) / denom_pe)
                    rss_pe_0 = float(np.sum(w_pe_k * ((y_pe_k - y_pe_bar) ** 2)))
                    rss_pe_1 = max(rss_pe_0 - (slope_pe ** 2) * denom_pe, 1e-9)
                    df2_pe = float(max(n_rep_designs - 2, 1))
                    f_pe_oos = max(rss_pe_0 - rss_pe_1, 0.0) / max(rss_pe_1 / df2_pe, 1e-9)
                    p_pe_1sided = (
                        0.5 * float(f_dist.sf(f_pe_oos, 1.0, df2_pe)) if slope_pe > 0.0 else 1.0
                    )
                    self._cached_split_pass[k] = bool((slope_pe >= 0.15) and (p_pe_1sided <= 0.05))
        elif n_single < 20 or n_rep_designs < 8:
            self._cached_split_pass = [False, False, False]

        # Synchronized hybrid augmentation (Stage 2+): fuse audited singletons S_clean
        # ONLY when (i) mean model is synchronized with X, (ii) anchor LOO audit passes,
        # AND (iii) the strictly disjoint S -> R sample-split directional gate passed!
        nu0_s = 0.15
        c_chi1_eb = float(digamma(0.5 * (1.0 + nu0_s)) - np.log(0.5 * (1.0 + nu0_s)))
        inv_trigamma_s = 1.0 / float(polygamma(1, 0.5 * (1.0 + nu0_s)))

        X_comb_list: List[np.ndarray] = []
        y_comb_list: List[np.ndarray] = []
        w_comb_list: List[np.ndarray] = []
        used_singletons: List[bool] = [False, False, False]
        for k in range(3):
            Xk_parts = [X_rep_psi]
            yk_parts = [w_targets_pe[:, k]]
            wk_parts = [weights_pe_mat[:, k]]

            mm_k = self.mean_models[k]
            if (
                mm_k is not None
                and self.var_models[k] is not None
                and self._cached_split_pass[k]
                and n_single >= 20
                and n_rep_designs >= 8
                and len(mm_k.y_train) == len(X)
            ):
                e_loo, std_loo = mm_k.loo_residuals()
                z2_pe = (e_loo[rep_mask] / np.maximum(std_loo[rep_mask], 1e-8)) ** 2
                med_ratio = float(np.median(z2_pe)) / 0.4549364
                audit_trust = float(np.exp(-1.6 * max(med_ratio - 1.30, 0.0)))

                if audit_trust > 0.15:
                    sig2_prev = np.exp(self.var_models[k].predict(Psi_v_all)[0])
                    v_epi = np.maximum(std_loo ** 2 - sig2_prev / np.maximum(n_arr, 1), 0.0)
                    epi_mult = 0.90 if audit_trust > 0.65 else 0.50
                    epi_cap = epi_mult * np.maximum(s2_pool_lin[k], sig2_prev)
                    clean_s = single_mask & (v_epi <= epi_cap)
                    if int(np.sum(clean_s)) >= 20:
                        pos_pe_k = s2_raw_rep[:, k][s2_raw_rep[:, k] > 1e-11]
                        s2_geom_k = (
                            float(np.exp(np.mean(np.log(np.maximum(pos_pe_k, 1e-10)))))
                            if len(pos_pe_k) > 0
                            else s2_pool_lin[k]
                        )
                        rel_prec = np.maximum(s2_pool_lin[k], sig2_prev[clean_s]) / np.maximum(
                            np.maximum(s2_pool_lin[k], sig2_prev[clean_s]) + v_epi[clean_s], 1e-10
                        )
                        sq_debias = (e_loo[clean_s] ** 2) * np.sqrt(rel_prec)
                        s2_s_mod = np.maximum((sq_debias + 0.20 * s2_geom_k) / 1.20, 1e-8)
                        w_loo = np.log(s2_s_mod) - c_chi1_eb
                        wt_loo = 0.85 * audit_trust * inv_trigamma_s * rel_prec
                        Xk_parts.append(Psi_v_all[clean_s])
                        yk_parts.append(w_loo)
                        wk_parts.append(wt_loo)
                        used_singletons[k] = True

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
                gamma_ebic = 0.28 if used_singletons[k] else 0.38
                sel_cols, _, bic_sel, bic_null = _weighted_bic_forward_select(
                    Xk,
                    yk,
                    wk,
                    max_terms=self.max_var_terms,
                    bic_penalty_mult=1.0,
                    ebic_gamma=gamma_ebic,
                    ridge=0.06,
                    group_prior_bonus=group_score,
                    use_kish_neff=True,
                )
            else:
                sel_cols = list(self.var_models[k].selected_cols)

            # Refit Bayesian weighted ridge on selected columns
            H_k = (
                np.column_stack([np.ones(n_eff), Xk[:, sel_cols]])
                if sel_cols
                else np.ones((n_eff, 1))
            )
            p_sel = H_k.shape[1]
            prior_prec = np.eye(p_sel, dtype=float) * 0.20
            prior_prec[0, 0] = 1e-4
            Hw = H_k * np.sqrt(wk)[:, None]
            prec = Hw.T @ Hw + prior_prec
            cov_b = np.linalg.inv(prec)
            beta = cov_b @ (H_k.T @ (wk * yk))

            # Multiplicity-protected F-gate + LOO MSE check:
            # When singletons are fused, the strictly disjoint S -> R gate has ALREADY passed.
            # When pure-error-only (no singletons fused), enforce combinatorial multiplicity
            # correction so small n_rep with large p (e.g. p=100 in HD-Sparse-50) never
            # overfits spurious noise columns!
            if len(sel_cols) == 0 or n_eff <= p_sel + 2:
                rho = 0.0
            else:
                hat_diag = np.sum((Hw @ cov_b) * Hw, axis=1)
                resid_het = yk - H_k @ beta
                loo_het = resid_het / np.maximum(1.0 - hat_diag, 0.15)
                loo_mse_het = float(np.sum(wk * (loo_het ** 2)))

                w_tot = float(np.sum(wk))
                w_mean = w_tot / max(float(n_eff), 1.0)
                y_bar_w = float(np.sum(wk * yk) / w_tot)
                loo_null = (yk - y_bar_w) / np.maximum(1.0 - wk / w_tot, 0.15)
                loo_mse_null = float(np.sum(wk * (loo_null ** 2)))

                rss_null = float(np.sum(wk * (yk - y_bar_w) ** 2))
                rss_het = max(float(np.sum(wk * (resid_het ** 2))), 1e-9)
                df1 = float(len(sel_cols))
                df2 = float(max(n_eff - p_sel, 1))
                # Since w_i = 1 / Var(y_i), E[w_i * resid_i^2] == 1.0 under the true model;
                # flooring denom_ms at 0.70 (rather than 0.35 * w_mean ~ 0.12) prevents
                # small-sample outlier F-stat explosions on p > n pure-error-only fits!
                denom_ms = max(rss_het / df2, 0.70)
                f_stat = max((rss_null - rss_het) / df1, 0.0) / max(denom_ms, 1e-9)
                p_raw = float(f_dist.sf(f_stat, df1, df2))
                p_adj = min(1.0, p_raw * max(float(m_v), 1.0))

                p_thresh = 0.10 if used_singletons[k] else 0.05
                if loo_mse_het >= 0.992 * loo_mse_null or p_adj > p_thresh:
                    rho = 0.0
                else:
                    rho = float(np.clip(1.0 - 1.0 / max(f_stat, 1.0), 0.0, 1.0))
                    if p_adj < 0.01:
                        rho = max(rho, 0.94)

            # Exact post-pooling Total-SSE scale conservation on ALL pure-error anchors R:
            # Applies post_cal_shift AFTER convex log-scale shrinkage, eliminating Jensen's
            # inequality downward bias so sum_{i in R} df_i * exp(eta_final(x_i)) == sum_{i in R} SSE_i
            # identically for every shrinkage weight rho in [0, 1] (interior unclipped regime)!
            post_cal_shift = 0.0
            if sel_cols and rho > 1e-6 and n_rep_designs >= 4:
                H_rep_k = np.column_stack([np.ones(n_rep_designs), X_rep_psi[:, sel_cols]])
                eta_rep_het = H_rep_k @ beta
                eta_rep_blend = np.clip(
                    (1.0 - rho) * float(pooled_etas[k]) + rho * eta_rep_het, -11.5, 4.0
                )
                denom_sse_pred = float(np.sum(df_i * np.exp(eta_rep_blend)))
                tot_sse_obs = float(np.sum(SSE[rep_mask, k]))
                if denom_sse_pred > 1e-12 and tot_sse_obs > 1e-12:
                    post_cal_shift = float(np.log(tot_sse_obs / denom_sse_pred))

            self.var_models[k] = LogVarModel(
                selected_cols=sel_cols,
                beta=beta,
                cov_beta=cov_b,
                pooled_eta=float(pooled_etas[k]),
                shrinkage_rho=rho,
                post_cal_shift=post_cal_shift,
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
        # Only re-rank active_coord_dims on rescreen/init steps when (tau2, lengthscale)
        # will also be re-optimized! Mutating active_coord_dims on rescreen=False steps
        # applies cached (tau2, lengthscale) to a changed Z_train subspace.
        do_subspace_update = (
            rescreen or (self.mean_models[0] is None) or (not self.active_coord_dims)
        )
        if do_subspace_update:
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
        if do_subspace_update:
            top_inter_dims = [g for g in self.active_coord_dims[:5] if g < self.skeleton.dim]
            cand_pairs = [
                (top_inter_dims[a], top_inter_dims[b])
                for a in range(len(top_inter_dims))
                for b in range(a + 1, len(top_inter_dims))
            ]
            Psi_full = self.skeleton.mean_features(X, interaction_pairs=cand_pairs) if cand_pairs else Psi_main
        else:
            cand_pairs = []
            Psi_full = Psi_main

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
        q_med = float(np.median(z_std))
        q_lo = float(np.quantile(z_std, self.alpha))

        # Check genuine right-tail heaviness (moment skewness + Bowley upper/lower spread ratio):
        # Distinguishes true right-heavy tails (e.g. Exp(1)-1, Bowley ratio ~3.6) from left-censored
        # droop-clamped Gaussian distributions (e.g. Microgrid 3.10 MW clamping, Bowley ratio ~1.4)
        # whose upper tail remains standard Gaussian!
        skew = float(np.mean(z_std ** 3))
        asym = q_emp + q_lo
        bowley_ratio = (q_emp - q_med) / max(q_med - q_lo, 0.25)

        if skew > 0.35 and asym > 0.25 and bowley_ratio > 1.75 and q_emp > self.z_gauss:
            kappa = 25.0
            w_emp = n_good / (n_good + kappa)
            q_cal = (1.0 - w_emp) * self.z_gauss + w_emp * q_emp
            self.calibrated_q = float(np.clip(q_cal, self.z_gauss, self.z_gauss + 0.38))
        else:
            self.calibrated_q = self.z_gauss

    # ------------------------------------------------------------------
    # Full Refit & Fast Batch Prediction
    # ------------------------------------------------------------------
    def fit(self, rescreen: bool = True) -> None:
        X, n_arr, Y, SSE = self._sync_arrays()
        if self.mean_models[0] is None:
            # Stage-1 initial fit: fit pure-error variances first, then mean UK models.
            self._fit_log_variances(X, n_arr, Y, SSE, rescreen=True)
            self._fit_mean_models(X, n_arr, Y, rescreen=True)
            if int(np.sum(n_arr == 1)) >= 20 and int(np.sum(n_arr >= 2)) >= 8:
                self._fit_log_variances(X, n_arr, Y, SSE, rescreen=True)
                self._fit_mean_models(X, n_arr, Y, rescreen=False)
        else:
            # Stage 2 / Stage 3 synchronized fit:
            # Pass 1: update mean models first so len(mm_k.y_train) == len(X)
            #         and LOO residuals align with the full current design set.
            self._fit_mean_models(X, n_arr, Y, rescreen=rescreen)
            # Pass 2: update log-variance field using current anchors and fresh LOO residuals.
            self._fit_log_variances(X, n_arr, Y, SSE, rescreen=rescreen)
            # Pass 3 (UNCONDITIONAL): refresh fixed-column-support, fixed-(tau2, ls)
            #         GLS / Cholesky / noise_diag against the updated variance field so
            #         mean posteriors, rank-one replicate updates, and tail calibration
            #         all share the exact same frozen variance state.
            self._fit_mean_models(X, n_arr, Y, rescreen=False)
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
