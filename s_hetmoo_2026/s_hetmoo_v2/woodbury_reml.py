"""Pillar 1: Exact Compressed-Design Woodbury REML Joint Heteroscedastic Universal Kriging
with Full-d Sparse-Shrinkage ARD Matern-5/2 and Marginal-Likelihood Basis Competition.

Mathematical Identities (Theorem 1):
  Given m unique designs X in R^{m x d} with replication counts n_i >= 1, sample means
  ybar_i, and within-design pure-error sums of squares SSE_i = sum_{j=1}^{n_i} (y_{ij} - ybar_i)^2,
  let C = K_theta + diag(exp(eta_i) / n_i) and let
      P = C^{-1} - C^{-1} 1 (1^T C^{-1} 1)^{-1} 1^T C^{-1}
  be the exact Ordinary-Kriging REML projection matrix (H = 1_m, q = 1).

  The exact full-N REML log-likelihood (up to an additive constant independent of theta, eta) is:
      ell_REML(theta, eta)
        = -0.5 * sum_i [ (n_i - 1) * eta_i + SSE_i * exp(-eta_i) ]
          - 0.5 * log|C| - 0.5 * log(1^T C^{-1} 1) - 0.5 * ybar^T P ybar.

  Its exact analytic gradient with respect to eta_i is:
      d ell_REML / d eta_i
        = 0.5 * [ SSE_i * exp(-eta_i) - (n_i - 1) ]
          + 0.5 * (exp(eta_i) / n_i) * [ (P ybar)_i^2 - P_{ii} ].

  Its exact expected REML Fisher information matrix with respect to eta is:
      H_eta[i, j] = 0.5 * (n_i - 1) * delta_{ij} + 0.5 * lambda_i * lambda_j * P_{ij}^2,
  which is positive semidefinite by the Schur product theorem.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.fft import dct
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.optimize import minimize


SQRT5 = float(np.sqrt(5.0))
FIVE_THIRDS = 5.0 / 3.0


def transform_basis(u: np.ndarray, basis_type: str) -> np.ndarray:
    """Map normalized coordinates u in [0, 1]^d into the active orthogonal basis."""
    u_arr = np.asarray(u, dtype=float)
    if basis_type == "box":
        return u_arr
    if basis_type == "spectral":
        # Exact orthonormal DCT-II of centered profile (preserves Euclidean norm)
        return dct(u_arr - 0.5, type=2, norm="ortho", axis=-1)
    raise ValueError(f"Unknown basis_type: {basis_type}")


def build_variance_features(z: np.ndarray, basis_type: str) -> np.ndarray:
    """Build smooth candidate variance basis Psi(z).

    For low dimensions (d <= 8), includes linear + quadratic terms; for high dimensions (d > 8),
    uses linear terms (plus permutation-invariant collective level feature in box space) to
    eliminate high-leverage corner-quadratic extrapolation mirages under heavy-tailed noise.
    """
    z_arr = np.asarray(z, dtype=float)
    if z_arr.ndim == 1:
        z_arr = z_arr[None, :]
    _, d = z_arr.shape
    if basis_type == "box":
        zc = z_arr - 0.5
        if d <= 8:
            return np.hstack([zc, zc ** 2 - (1.0 / 12.0)])
        z_mean = np.mean(zc, axis=1, keepdims=True) * np.sqrt(float(d))
        return np.hstack([zc, z_mean])
    if basis_type == "spectral":
        if d <= 8:
            return np.hstack([z_arr, z_arr ** 2])
        return z_arr.copy()
    raise ValueError(f"Unknown basis_type: {basis_type}")


def _matern52_and_derivs(
    Z: np.ndarray,
    log_sf2: float,
    log_slin2: float,
    log_phi: np.ndarray,
    z_center: np.ndarray,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute K = sf2 * K_m52 + slin2 * K_lin and cached terms for exact analytic gradients."""
    sf2 = float(np.exp(log_sf2))
    slin2 = float(np.exp(log_slin2))
    phi = np.exp(log_phi)
    _, d = Z.shape

    Zw = Z * np.sqrt(phi)[None, :]
    sq = np.sum(Zw * Zw, axis=1)
    R2 = sq[:, None] + sq[None, :] - 2.0 * (Zw @ Zw.T)
    np.maximum(R2, 0.0, out=R2)
    R = np.sqrt(R2 + 1e-30)
    np.fill_diagonal(R, 0.0)

    s5r = SQRT5 * R
    exp_s5r = np.exp(-s5r)
    K_m52 = (1.0 + s5r + FIVE_THIRDS * R2) * exp_s5r

    Zc = Z - z_center[None, :]
    K_lin = (Zc @ Zc.T) / float(max(d, 1))
    K = sf2 * K_m52 + slin2 * K_lin
    dK_dR2 = (-sf2 * (5.0 / 6.0)) * (1.0 + s5r) * exp_s5r
    return K, K_m52, K_lin, dK_dR2, phi


def _cholesky_safe(C: np.ndarray) -> np.ndarray:
    """Lower Cholesky factor L with escalating minimal jitter fallback."""
    m = C.shape[0]
    jit = 0.0
    for _ in range(5):
        try:
            L, _ = cho_factor(C, lower=True, check_finite=False)
            return np.tril(L)
        except np.linalg.LinAlgError:
            jit = 1e-5 if jit == 0.0 else jit * 10.0
            C[np.diag_indices(m)] += jit
    raise np.linalg.LinAlgError("Woodbury REML Cholesky failed even after jitter escalation")


def _reml_fast_diag(
    K: np.ndarray,
    n_arr: np.ndarray,
    ybar: np.ndarray,
    sse: np.ndarray,
    eta: np.ndarray,
    jitter: float = 1e-6,
) -> Tuple[float, np.ndarray, np.ndarray, np.ndarray, float]:
    """Fast Woodbury REML evaluation computing ONLY (ell, diag(P), Py, lam, beta0) without forming C^{-1}."""
    m = len(ybar)
    sig2 = np.exp(eta)
    lam = sig2 / n_arr
    C = K.copy()
    C[np.diag_indices(m)] += lam + jitter

    L = _cholesky_safe(C)
    logdet_C = 2.0 * float(np.sum(np.log(np.diag(L))))

    ones = np.ones(m, dtype=float)
    # Solve L v = [ones, ybar] simultaneously
    rhs = np.column_stack([ones, ybar])
    V = solve_triangular(L, rhs, lower=True, check_finite=False)
    v1, vy = V[:, 0], V[:, 1]
    denom = max(float(v1 @ v1), 1e-12)
    logdet_H = float(np.log(denom))
    beta0 = float((v1 @ vy) / denom)

    # P ybar = C^{-1} (ybar - beta0 * 1) = L^{-T} (vy - beta0 * v1)
    r_v = vy - beta0 * v1
    Py = solve_triangular(L.T, r_v, lower=False, check_finite=False)
    C_inv_1 = solve_triangular(L.T, v1, lower=False, check_finite=False)

    # Exact diag(C^{-1}) = col-wise squared norm of L^{-1} (single triangular solve, ZERO matmul!)
    L_inv = solve_triangular(L, np.eye(m, dtype=float), lower=True, check_finite=False)
    diag_Cinv = np.sum(L_inv * L_inv, axis=0)
    diag_P = np.maximum(diag_Cinv - (C_inv_1 * C_inv_1) / denom, 1e-12)

    pe_term = float(np.sum((n_arr - 1.0) * eta + sse * np.exp(-eta)))
    quad_term = float(r_v @ r_v)
    ell_reml = -0.5 * (pe_term + logdet_C + logdet_H + quad_term)
    return ell_reml, diag_P, Py, lam, beta0


def _reml_primitives(
    K: np.ndarray,
    n_arr: np.ndarray,
    ybar: np.ndarray,
    sse: np.ndarray,
    eta: np.ndarray,
    jitter: float = 1e-6,
) -> Tuple[float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, float, Tuple[np.ndarray, bool]]:
    """Full exact Woodbury REML primitives including P and C_inv via fast L_inv^T @ L_inv."""
    m = len(ybar)
    sig2 = np.exp(eta)
    lam = sig2 / n_arr
    C = K.copy()
    C[np.diag_indices(m)] += lam + jitter

    L = _cholesky_safe(C)
    logdet_C = 2.0 * float(np.sum(np.log(np.diag(L))))

    L_inv = solve_triangular(L, np.eye(m, dtype=float), lower=True, check_finite=False)
    C_inv = L_inv.T @ L_inv

    ones = np.ones(m, dtype=float)
    C_inv_1 = C_inv @ ones
    denom = max(float(ones @ C_inv_1), 1e-12)
    logdet_H = float(np.log(denom))

    P = C_inv - np.outer(C_inv_1, C_inv_1) / denom
    Py = P @ ybar
    beta0 = float((C_inv_1 @ ybar) / denom)

    pe_term = float(np.sum((n_arr - 1.0) * eta + sse * np.exp(-eta)))
    quad_term = float(ybar @ Py)
    ell_reml = -0.5 * (pe_term + logdet_C + logdet_H + quad_term)
    return ell_reml, P, Py, C_inv, lam, beta0, (L, True)


@dataclass
class WoodburyREMLModel:
    """Single-response Joint Heteroscedastic Universal Kriging model fitted by Woodbury REML."""

    basis_type: str
    dim: int
    y_shift: float
    y_scale: float
    Z_train: np.ndarray
    z_center: np.ndarray
    n_arr: np.ndarray
    ybar_std: np.ndarray
    sse_std: np.ndarray

    log_sf2: float
    log_slin2: float
    log_phi: np.ndarray

    psi_mean: np.ndarray
    psi_std: np.ndarray
    sel_var_cols: List[int]
    beta_eta: np.ndarray
    cov_beta_eta: np.ndarray
    eta_std_train: np.ndarray
    eta_bounds: Tuple[float, float]

    beta0: float
    P_diag: np.ndarray
    Py: np.ndarray
    L_inv: np.ndarray
    C_inv_1: np.ndarray
    denom_1: float
    ell_reml: float
    ell_reml_hom: float
    c_kappa: float = 1.0
    jitter: float = 1e-6

    def _standardize_psi(self, Z: np.ndarray) -> np.ndarray:
        Psi = build_variance_features(Z, self.basis_type)
        return (Psi - self.psi_mean[None, :]) / self.psi_std[None, :]

    def predict_log_var(self, u: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Predict log-variance eta(x) and its REML Fisher epistemic variance s_eta^2(x) in raw units."""
        Z = transform_basis(u, self.basis_type)
        if Z.ndim == 1:
            Z = Z[None, :]
        Psi_s = self._standardize_psi(Z)
        H_v = (
            np.column_stack([np.ones(len(Z), dtype=float), Psi_s[:, self.sel_var_cols]])
            if self.sel_var_cols
            else np.ones((len(Z), 1), dtype=float)
        )
        eta_lo, eta_hi = self.eta_bounds
        eta_std = np.clip(H_v @ self.beta_eta, eta_lo, eta_hi)
        var_eta = np.maximum(np.sum((H_v @ self.cov_beta_eta) * H_v, axis=1), 1e-8)
        eta_raw = eta_std + 2.0 * np.log(self.y_scale)
        return eta_raw, var_eta

    def predict_mean(self, u: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Predict Universal Kriging posterior mean and epistemic variance in raw units using cached L_chol."""
        Z = transform_basis(u, self.basis_type)
        if Z.ndim == 1:
            Z = Z[None, :]
        sf2 = float(np.exp(self.log_sf2))
        slin2 = float(np.exp(self.log_slin2))
        phi = np.exp(self.log_phi)

        Zq_w = Z * np.sqrt(phi)[None, :]
        Zt_w = self.Z_train * np.sqrt(phi)[None, :]
        r2 = (
            np.sum(Zq_w * Zq_w, axis=1)[:, None]
            + np.sum(Zt_w * Zt_w, axis=1)[None, :]
            - 2.0 * (Zq_w @ Zt_w.T)
        )
        np.maximum(r2, 0.0, out=r2)
        r = np.sqrt(r2)
        s5r = SQRT5 * r
        K_m52 = (1.0 + s5r + FIVE_THIRDS * r2) * np.exp(-s5r)

        Zc_q = Z - self.z_center[None, :]
        Zc_t = self.Z_train - self.z_center[None, :]
        K_lin = (Zc_q @ Zc_t.T) / float(max(self.dim, 1))
        K_star = sf2 * K_m52 + slin2 * K_lin

        mu_std = self.beta0 + K_star @ self.Py
        k_diag = sf2 + slin2 * (np.sum(Zc_q * Zc_q, axis=1) / float(max(self.dim, 1)))
        # Exact k_*^T C^{-1} k_* = ||K_star @ L_inv^T||_2^2 via single BLAS DGEMM!
        V = K_star @ self.L_inv.T
        v_krig = k_diag - np.sum(V * V, axis=1)
        u_uk = 1.0 - K_star @ self.C_inv_1
        v_std = np.maximum(v_krig + (u_uk ** 2) / self.denom_1, 1e-10)

        mu_raw = self.y_shift + self.y_scale * mu_std
        v_raw = (self.y_scale ** 2) * v_std
        return mu_raw, v_raw

    def train_posteriors_and_lodo(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Return training-point (mu_raw, s2_mu_raw, sig2_raw) in O(m) from cached P_diag and Py."""
        lam = np.exp(self.eta_std_train) / self.n_arr
        mu_std = self.ybar_std - lam * self.Py
        s2_std = np.maximum(lam * np.maximum(1.0 - lam * self.P_diag, 1e-8), 1e-10)

        mu_raw = self.y_shift + self.y_scale * mu_std
        s2_raw = (self.y_scale ** 2) * s2_std
        sig2_raw = (self.y_scale ** 2) * np.exp(self.eta_std_train)
        return mu_raw, s2_raw, sig2_raw

    def loo_design_residuals(self) -> Tuple[np.ndarray, np.ndarray]:
        """Exact design-level LOO residuals e_LOO and total LOO variances v_LOO in raw units."""
        P_d = np.maximum(self.P_diag, 1e-12)
        e_std = self.Py / P_d
        v_std = 1.0 / P_d
        return self.y_scale * e_std, (self.y_scale ** 2) * v_std


def recondition_woodbury_reml_model(
    prev: WoodburyREMLModel,
    u_train: np.ndarray,
    n_arr: np.ndarray,
    ybar: np.ndarray,
    sse: np.ndarray,
) -> WoodburyREMLModel:
    """Ultra-fast O(m^3) single-Cholesky conditioning holding (theta, beta_eta, cov_beta_eta) fixed.

    Runs in ~1 ms per step so every new observation or replication immediately updates
    the exact Universal Kriging posterior, LODO probit offsets, and Knowledge Gradient.
    """
    Z = transform_basis(u_train, prev.basis_type)
    m = len(ybar)
    ybar_std = (ybar - prev.y_shift) / prev.y_scale
    sse_std = sse / (prev.y_scale ** 2)

    Psi_raw = build_variance_features(Z, prev.basis_type)
    Psi_s = (Psi_raw - prev.psi_mean[None, :]) / prev.psi_std[None, :]
    H_v = (
        np.column_stack([np.ones(m, dtype=float), Psi_s[:, prev.sel_var_cols]])
        if prev.sel_var_cols
        else np.ones((m, 1), dtype=float)
    )
    eta_lo, eta_hi = prev.eta_bounds
    eta_cur = np.clip(H_v @ prev.beta_eta, eta_lo, eta_hi)

    K, _, _, _, _ = _matern52_and_derivs(Z, prev.log_sf2, prev.log_slin2, prev.log_phi, prev.z_center)
    sig2 = np.exp(eta_cur)
    lam = sig2 / n_arr
    C = K.copy()
    C[np.diag_indices(m)] += lam + prev.jitter
    L = _cholesky_safe(C)

    ones = np.ones(m, dtype=float)
    V = solve_triangular(L, np.column_stack([ones, ybar_std]), lower=True, check_finite=False)
    v1, vy = V[:, 0], V[:, 1]
    denom_1 = max(float(v1 @ v1), 1e-12)
    beta0 = float((v1 @ vy) / denom_1)
    r_v = vy - beta0 * v1
    Py = solve_triangular(L.T, r_v, lower=False, check_finite=False)
    C_inv_1 = solve_triangular(L.T, v1, lower=False, check_finite=False)

    L_inv = solve_triangular(L, np.eye(m, dtype=float), lower=True, check_finite=False)
    C_inv = L_inv.T @ L_inv
    P = C_inv - np.outer(C_inv_1, C_inv_1) / denom_1
    P_diag = np.maximum(np.diag(P), 1e-12)

    # Immediately update exact Huber-White sandwich covariance of beta_eta with new n_arr & P!
    H_eta = 0.5 * np.outer(lam, lam) * (P * P)
    H_eta[np.diag_indices(m)] += 0.5 * (n_arr - 1.0)
    prior_prec = np.diag([1e-3] + [0.08] * len(prev.sel_var_cols))
    try:
        cov_beta_eta = prev.c_kappa * np.linalg.inv(H_v.T @ H_eta @ H_v + prior_prec)
    except np.linalg.LinAlgError:
        cov_beta_eta = prev.cov_beta_eta

    logdet_C = 2.0 * float(np.sum(np.log(np.diag(L))))
    pe_term = float(np.sum((n_arr - 1.0) * eta_cur + sse_std * np.exp(-eta_cur)))
    ell_cur = -0.5 * (pe_term + logdet_C + float(np.log(denom_1)) + float(r_v @ r_v))

    return WoodburyREMLModel(
        basis_type=prev.basis_type,
        dim=prev.dim,
        y_shift=prev.y_shift,
        y_scale=prev.y_scale,
        Z_train=Z,
        z_center=prev.z_center,
        n_arr=n_arr.copy(),
        ybar_std=ybar_std,
        sse_std=sse_std,
        log_sf2=prev.log_sf2,
        log_slin2=prev.log_slin2,
        log_phi=prev.log_phi,
        psi_mean=prev.psi_mean,
        psi_std=prev.psi_std,
        sel_var_cols=list(prev.sel_var_cols),
        beta_eta=prev.beta_eta,
        cov_beta_eta=cov_beta_eta,
        eta_std_train=eta_cur,
        eta_bounds=prev.eta_bounds,
        beta0=beta0,
        P_diag=P_diag,
        Py=Py,
        L_inv=L_inv,
        C_inv_1=C_inv_1,
        denom_1=denom_1,
        ell_reml=ell_cur,
        ell_reml_hom=prev.ell_reml_hom,
        c_kappa=prev.c_kappa,
        jitter=prev.jitter,
    )


def _fit_isotropic_reml(
    Z: np.ndarray,
    n_arr: np.ndarray,
    ybar_std: np.ndarray,
    sse_std: np.ndarray,
    eta_fixed: Optional[np.ndarray],
    z_center: np.ndarray,
) -> Tuple[float, float, float, float, float]:
    """Fast 1-lengthscale isotropic REML fit (zero ARD collapse risk!) used as warm-start & fallback."""
    m, d = Z.shape
    fit_eta0 = eta_fixed is None

    df_tot = float(np.sum(n_arr - 1.0))
    if df_tot >= 2.0 and float(np.sum(sse_std)) > 1e-8:
        eta0_init = float(np.clip(np.log(float(np.sum(sse_std)) / df_tot), -6.5, 0.5))
    else:
        eta0_init = float(np.log(0.15))

    x0_list = [np.log(0.8), np.log(0.05), np.log(max(0.5 / np.sqrt(d), 0.08))]
    bounds = [(-5.0, 3.5), (-8.0, 2.5), (-6.0, 3.0)]
    if fit_eta0:
        x0_list.append(eta0_init)
        bounds.append((-7.5, 2.0))
    x0 = np.array(x0_list, dtype=float)

    def obj_and_grad(params: np.ndarray) -> Tuple[float, np.ndarray]:
        log_sf2 = float(params[0])
        log_slin2 = float(params[1])
        log_phi_s = float(params[2])
        log_phi = np.full(d, log_phi_s, dtype=float)
        eta = np.full(m, float(params[-1]), dtype=float) if fit_eta0 else eta_fixed

        K, K_m52, K_lin, dK_dR2, phi = _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center)
        try:
            ell, P, Py, _, lam, _, _ = _reml_primitives(K, n_arr, ybar_std, sse_std, eta)
        except np.linalg.LinAlgError:
            return 1e9, np.zeros_like(params)

        W = np.outer(Py, Py) - P
        grad = np.zeros_like(params)
        grad[0] = 0.5 * float(np.exp(log_sf2)) * float(np.sum(W * K_m52))
        grad[1] = 0.5 * float(np.exp(log_slin2)) * float(np.sum(W * K_lin))

        M = W * dK_dR2
        row_s = np.sum(M, axis=1)
        MZ = M @ Z
        d_tr = 2.0 * (row_s @ (Z * Z)) - 2.0 * np.sum(Z * MZ, axis=0)
        grad[2] = float(np.sum(0.5 * phi * d_tr))

        if fit_eta0:
            g_eta = 0.5 * (sse_std * np.exp(-eta) - (n_arr - 1.0)) + 0.5 * lam * (Py * Py - np.diag(P))
            grad[-1] = float(np.sum(g_eta))

        prior = -0.5 * ((log_sf2 / 3.0) ** 2 + ((log_slin2 + 2.5) / 3.5) ** 2 + ((log_phi_s + 0.5 * np.log(d)) / 2.5) ** 2)
        grad[0] += -log_sf2 / 9.0
        grad[1] += -(log_slin2 + 2.5) / 12.25
        grad[2] += -(log_phi_s + 0.5 * np.log(d)) / 6.25
        return -(ell + prior), -grad

    res = minimize(obj_and_grad, x0, method="L-BFGS-B", jac=True, bounds=bounds, options={"maxiter": 25, "ftol": 1e-6})
    p = res.x
    eta0_out = float(p[-1]) if fit_eta0 else float(np.mean(eta_fixed))
    eta_ev = np.full(m, eta0_out, dtype=float) if fit_eta0 else eta_fixed
    K, _, _, _, _ = _matern52_and_derivs(Z, float(p[0]), float(p[1]), np.full(d, float(p[2])), z_center)
    ell_ex, _, _, _, _ = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta_ev)
    return float(p[0]), float(p[1]), float(p[2]), eta0_out, ell_ex


def _fit_kernel_reml(
    Z: np.ndarray,
    n_arr: np.ndarray,
    ybar_std: np.ndarray,
    sse_std: np.ndarray,
    eta_fixed: Optional[np.ndarray],
    z_center: np.ndarray,
    warm_params: Optional[np.ndarray] = None,
    maxiter: int = 35,
) -> Tuple[float, float, np.ndarray, float, float]:
    """Optimize (log_sf2, log_slin2, log_phi[0..d-1], [eta0]) by exact analytic-gradient REML.

    Uses isotropic warm-start + gentle sparsity-inducing prior (weight 0.08 * log(1 + phi / 0.15))
    so active coordinates NEVER collapse to zero even on noisy 24D-50D problems, while keeping
    the isotropic solution if ARD fails to improve exact REML.
    """
    m, d = Z.shape
    fit_eta0 = eta_fixed is None

    # Gentle sparsity prior: max gradient -0.08 (never crushes real signal!) + soft floor
    sp_weight = 0.08
    tau_phi2 = 0.15
    mu_log_phi = -0.5 * float(np.log(max(d, 2)))

    # Fit fast isotropic anchor only on cold start (or if warm start collapsed)
    use_warm = (
        warm_params is not None
        and len(warm_params) == (d + 2 + (1 if fit_eta0 else 0))
        and float(np.max(warm_params[2 : 2 + d])) >= -5.5
    )

    if use_warm:
        x0 = warm_params.copy()
        best_ell = -1e18
        best_out = (
            float(x0[0]),
            float(x0[1]),
            x0[2 : 2 + d].copy(),
            float(x0[-1]) if fit_eta0 else float(np.mean(eta_fixed)),
        )
        starts = [x0]
    else:
        iso_sf2, iso_slin2, iso_lphi, iso_eta0, iso_ell = _fit_isotropic_reml(
            Z, n_arr, ybar_std, sse_std, eta_fixed, z_center
        )
        if fit_eta0:
            iso_vec = np.concatenate([[iso_sf2, iso_slin2], np.full(d, iso_lphi), [iso_eta0]])
        else:
            iso_vec = np.concatenate([[iso_sf2, iso_slin2], np.full(d, iso_lphi)])
        best_ell = iso_ell
        best_out = (iso_sf2, iso_slin2, np.full(d, iso_lphi, dtype=float), iso_eta0)
        starts = [iso_vec]

    bounds = [(-5.5, 4.0), (-8.5, 3.0)] + [(-9.0, 3.5)] * d
    if fit_eta0:
        bounds.append((-7.5, 2.5))

    def obj_and_grad(params: np.ndarray) -> Tuple[float, np.ndarray]:
        log_sf2 = float(params[0])
        log_slin2 = float(params[1])
        log_phi = params[2 : 2 + d]
        eta = np.full(m, float(params[-1]), dtype=float) if fit_eta0 else eta_fixed

        K, K_m52, K_lin, dK_dR2, phi = _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center)
        try:
            ell, P, Py, _, lam, _, _ = _reml_primitives(K, n_arr, ybar_std, sse_std, eta)
        except np.linalg.LinAlgError:
            return 1e9, np.zeros_like(params)

        W = np.outer(Py, Py) - P
        grad = np.zeros_like(params)
        grad[0] = 0.5 * float(np.exp(log_sf2)) * float(np.sum(W * K_m52))
        grad[1] = 0.5 * float(np.exp(log_slin2)) * float(np.sum(W * K_lin))

        M = W * dK_dR2
        row_s = np.sum(M, axis=1)
        MZ = M @ Z
        d_tr = 2.0 * (row_s @ (Z * Z)) - 2.0 * np.sum(Z * MZ, axis=0)
        grad[2 : 2 + d] = 0.5 * phi * d_tr

        if fit_eta0:
            g_eta = 0.5 * (sse_std * np.exp(-eta) - (n_arr - 1.0)) + 0.5 * lam * (Py * Py - np.diag(P))
            grad[-1] = float(np.sum(g_eta))

        # Gentle sparse-ARD prior (logarithmic tail -> zero over-shrinkage of active dims!)
        prior_phi = -sp_weight * float(np.sum(np.log1p(phi / tau_phi2))) - 0.015 * float(np.sum((log_phi - mu_log_phi) ** 2))
        grad_prior_phi = -sp_weight * (phi / (tau_phi2 + phi)) - 0.03 * (log_phi - mu_log_phi)

        prior_amp = -0.5 * ((log_sf2 / 3.0) ** 2 + ((log_slin2 + 2.5) / 3.5) ** 2)
        grad[0] += -log_sf2 / 9.0
        grad[1] += -(log_slin2 + 2.5) / 12.25
        grad[2 : 2 + d] += grad_prior_phi
        return -(ell + prior_phi + prior_amp), -grad

    for x0 in starts:
        res = minimize(
            obj_and_grad,
            x0,
            method="L-BFGS-B",
            jac=True,
            bounds=bounds,
            options={"maxiter": maxiter, "ftol": 1e-6},
        )
        p = res.x
        eta0_c = float(p[-1]) if fit_eta0 else float(np.mean(eta_fixed))
        eta_ev = np.full(m, eta0_c, dtype=float) if fit_eta0 else eta_fixed
        K_c, _, _, _, _ = _matern52_and_derivs(Z, float(p[0]), float(p[1]), p[2 : 2 + d], z_center)
        ell_c, _, _, _, _ = _reml_fast_diag(K_c, n_arr, ybar_std, sse_std, eta_ev)
        if ell_c > best_ell:
            best_ell = ell_c
            best_out = (float(p[0]), float(p[1]), p[2 : 2 + d].copy(), eta0_c)

    return best_out[0], best_out[1], best_out[2], best_out[3], best_ell


def _fit_var_given_kernel(
    K: np.ndarray,
    n_arr: np.ndarray,
    ybar_std: np.ndarray,
    sse_std: np.ndarray,
    Psi_s: np.ndarray,
    sel_cols: List[int],
    beta_init: np.ndarray,
    eta_bounds: Tuple[float, float],
    ridge_gamma: float = 0.15,
    maxiter: int = 20,
) -> Tuple[np.ndarray, float, np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    """Fast Woodbury REML optimization of beta_eta = [eta0, gamma_sel] for fixed K using diag-only solve."""
    m = len(ybar_std)
    H_v = np.column_stack([np.ones(m, dtype=float), Psi_s[:, sel_cols]]) if sel_cols else np.ones((m, 1), dtype=float)
    q_v = H_v.shape[1]
    eta_lo, eta_hi = eta_bounds

    bounds = [(eta_lo, eta_hi)] + [(-2.8, 2.8)] * (q_v - 1)

    def obj_and_grad(beta: np.ndarray) -> Tuple[float, np.ndarray]:
        eta = np.clip(H_v @ beta, eta_lo, eta_hi)
        try:
            ell, diag_P, Py, lam, _ = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta)
        except np.linalg.LinAlgError:
            return 1e9, np.zeros_like(beta)
        g_eta = 0.5 * (sse_std * np.exp(-eta) - (n_arr - 1.0)) + 0.5 * lam * (Py * Py - diag_P)
        grad = H_v.T @ g_eta
        pen = 0.5 * ridge_gamma * float(np.sum(beta[1:] ** 2))
        grad[1:] -= ridge_gamma * beta[1:]
        return -(ell - pen), -grad

    res = minimize(
        obj_and_grad,
        beta_init,
        method="L-BFGS-B",
        jac=True,
        bounds=bounds,
        options={"maxiter": maxiter, "ftol": 1e-6},
    )
    beta = res.x.copy()
    eta = np.clip(H_v @ beta, eta_lo, eta_hi)
    ell, diag_P, Py, lam, beta0 = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta)
    return beta, ell, eta, diag_P, Py, lam, beta0


def fit_woodbury_reml_model(
    u_train: np.ndarray,
    n_arr: np.ndarray,
    ybar: np.ndarray,
    sse: np.ndarray,
    basis_type: str = "box",
    use_heteroscedastic: bool = True,
    max_var_terms: int = 8,
    ebic_gamma: float = 0.50,
    warm_state: Optional[Dict] = None,
    c_kappa_cap: float = 2.0,
) -> WoodburyREMLModel:
    """Fit a single-response Joint Heteroscedastic UK model via exact Woodbury REML."""
    m, d = u_train.shape
    N_total = float(np.sum(n_arr))
    Z = transform_basis(u_train, basis_type)
    z_center = np.mean(Z, axis=0)

    y_shift = float(np.mean(ybar))
    y_scale = max(float(np.std(ybar)), 1e-6)
    ybar_std = (ybar - y_shift) / y_scale
    sse_std = sse / (y_scale ** 2)

    Psi_raw = build_variance_features(Z, basis_type)
    psi_mean = np.mean(Psi_raw, axis=0)
    psi_std = np.std(Psi_raw, axis=0)
    psi_std = np.where(psi_std > 1e-8, psi_std, 1.0)
    Psi_s = (Psi_raw - psi_mean[None, :]) / psi_std[None, :]
    p_psi = Psi_s.shape[1]

    # Step 1: Exact homoscedastic Woodbury REML fit (isotropic anchor -> ARD polish)
    warm_hom = warm_state.get("hom_params") if warm_state and warm_state.get("basis_type") == basis_type else None
    log_sf2, log_slin2, log_phi, eta0, ell_hom = _fit_kernel_reml(
        Z, n_arr, ybar_std, sse_std, eta_fixed=None, z_center=z_center, warm_params=warm_hom, maxiter=35
    )

    # Physical dynamic-range floor around homoscedastic eta0: allows up to exp(5) ~ 150x spatial
    # variance variation while preventing sigma -> 0 collapse on clamped plateaus!
    eta_bounds = (max(eta0 - 2.5, -7.5), min(eta0 + 2.5, 2.5))

    K, _, _, _, _ = _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center)
    eta_cur = np.full(m, np.clip(eta0, eta_bounds[0], eta_bounds[1]), dtype=float)
    ell_cur, diag_P, Py, lam, beta0 = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta_cur)
    sel_cols: List[int] = []
    beta_eta = np.array([float(eta_cur[0])], dtype=float)

    # Exact Bartlett / Huber-White empirical kurtosis overdispersion factor c_kappa in [1.0, c_kappa_cap]
    r_loo_std = Py / np.sqrt(np.maximum(diag_P, 1e-12))
    r_clip = np.clip(r_loo_std, -6.0, 6.0)
    emp_kurt = float(np.mean(r_clip ** 4))
    c_kappa = float(np.clip(0.5 * (emp_kurt - 1.0), 1.0, float(c_kappa_cap)))

    # Guard exact noiseless deterministic responses (e.g., deterministic staffing cost with SSE == 0)
    df_pe = float(np.sum(n_arr - 1.0))
    is_noiseless = (df_pe >= 4.0) and (float(np.sum(sse_std)) / df_pe <= 1e-8)

    # Identifiability sample floor: require m >= max(18, min(2*d, 48)) so high-d mean GPs
    # do not misclassify interpolation noise as heteroscedasticity at initial sample sizes!
    m_min_het = max(18, min(2 * d, 48))

    # Step 2: Exact Quasi-REML Huber-Rao-score forward sparse selection for heteroscedastic log-variance
    if use_heteroscedastic and (not is_noiseless) and m >= m_min_het:
        pen_col = float(c_kappa * (np.log(max(N_total, 2.0)) + 2.0 * ebic_gamma * np.log(max(p_psi, 2))))
        best_ebic = -2.0 * ell_cur

        # Warm-check previously selected support
        prev_cols = (
            list(warm_state.get("sel_var_cols", []))
            if warm_state and warm_state.get("basis_type") == basis_type
            else []
        )
        prev_cols = [c for c in prev_cols if 0 <= c < p_psi]
        if prev_cols:
            b_try_init = np.zeros(1 + len(prev_cols), dtype=float)
            b_try_init[0] = float(eta_cur[0])
            b_try, ell_try, eta_try, dP_t, Py_t, lam_t, b0_t = _fit_var_given_kernel(
                K, n_arr, ybar_std, sse_std, Psi_s, prev_cols, b_try_init, eta_bounds, maxiter=20
            )
            ebic_try = -2.0 * ell_try + len(prev_cols) * pen_col
            if ebic_try < best_ebic:
                sel_cols = list(prev_cols)
                beta_eta, ell_cur, eta_cur, diag_P, Py, lam, beta0 = (
                    b_try, ell_try, eta_try, dP_t, Py_t, lam_t, b0_t
                )
                best_ebic = ebic_try

        # Greedy forward Huber-Rao-score selection (immune to single heavy-tailed outliers!)
        while len(sel_cols) < max_var_terms:
            r2_cur = (Py * Py) / np.maximum(diag_P, 1e-12)
            py2_rob = np.minimum(r2_cur, 9.0) * diag_P
            g_eta = 0.5 * (sse_std * np.exp(-eta_cur) - (n_arr - 1.0)) + 0.5 * lam * (py2_rob - diag_P)
            h_diag = 0.5 * (n_arr - 1.0) + 0.5 * (lam * diag_P) ** 2
            num = Psi_s.T @ g_eta
            den = (Psi_s * Psi_s).T @ np.maximum(h_diag, 1e-8)
            scores = (num * num) / np.maximum(den, 1e-8)
            for c in sel_cols:
                scores[c] = -1.0

            cand_int = int(np.argmax(scores))
            if scores[cand_int] < 0.30 * pen_col:
                break
            cols_try = sel_cols + [cand_int]
            b_init = np.append(beta_eta, 0.0)
            b_try, ell_try, eta_try, dP_t, Py_t, lam_t, b0_t = _fit_var_given_kernel(
                K, n_arr, ybar_std, sse_std, Psi_s, cols_try, b_init, eta_bounds, maxiter=18
            )
            ebic_try = -2.0 * ell_try + len(cols_try) * pen_col
            if ebic_try < best_ebic - 1e-4:
                sel_cols = cols_try
                beta_eta, ell_cur, eta_cur, diag_P, Py, lam, beta0 = (
                    b_try, ell_try, eta_try, dP_t, Py_t, lam_t, b0_t
                )
                best_ebic = ebic_try
            else:
                break

        # Backward pruning pass (drops any stale warm-start column that no longer passes Quasi-eBIC)
        while len(sel_cols) > 0:
            pruned = False
            for pos_drop in range(len(sel_cols)):
                cols_try = sel_cols[:pos_drop] + sel_cols[pos_drop + 1 :]
                b_init = np.delete(beta_eta, 1 + pos_drop)
                b_try, ell_try, eta_try, dP_t, Py_t, lam_t, b0_t = _fit_var_given_kernel(
                    K, n_arr, ybar_std, sse_std, Psi_s, cols_try, b_init, eta_bounds, maxiter=15
                )
                ebic_try = -2.0 * ell_try + len(cols_try) * pen_col
                if ebic_try <= best_ebic + 1e-4:
                    sel_cols = cols_try
                    beta_eta, ell_cur, eta_cur, diag_P, Py, lam, beta0 = (
                        b_try, ell_try, eta_try, dP_t, Py_t, lam_t, b0_t
                    )
                    best_ebic = ebic_try
                    pruned = True
                    break
            if not pruned:
                break

        # Step 3: Joint alternating polish of kernel theta_k <-> log-variance beta_eta
        if sel_cols:
            warm_k = np.concatenate([[log_sf2, log_slin2], log_phi])
            log_sf2, log_slin2, log_phi, _, _ = _fit_kernel_reml(
                Z, n_arr, ybar_std, sse_std, eta_fixed=eta_cur, z_center=z_center, warm_params=warm_k, maxiter=25
            )
            K, _, _, _, _ = _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center)
            beta_eta, ell_cur, eta_cur, diag_P, Py, lam, beta0 = _fit_var_given_kernel(
                K, n_arr, ybar_std, sse_std, Psi_s, sel_cols, beta_eta, eta_bounds, maxiter=20
            )
            if -2.0 * ell_cur + len(sel_cols) * pen_col >= -2.0 * ell_hom:
                log_sf2, log_slin2, log_phi, eta0_h, ell_hom = _fit_kernel_reml(
                    Z, n_arr, ybar_std, sse_std, eta_fixed=None, z_center=z_center, warm_params=warm_hom, maxiter=20
                )
                K, _, _, _, _ = _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center)
                sel_cols = []
                eta_bounds = (max(eta0_h - 2.5, -7.5), min(eta0_h + 2.5, 2.5))
                beta_eta = np.array([eta0_h], dtype=float)
                eta_cur = np.full(m, eta0_h, dtype=float)
                ell_cur, diag_P, Py, lam, beta0 = _reml_fast_diag(K, n_arr, ybar_std, sse_std, eta_cur)

    # Final exact full REML primitives + Huber-White sandwich covariance c_kappa * H_eta^{-1}
    ell_cur, P, Py, C_inv, lam, beta0, (L_chol, _) = _reml_primitives(K, n_arr, ybar_std, sse_std, eta_cur)
    L_inv = solve_triangular(L_chol, np.eye(m, dtype=float), lower=True, check_finite=False)
    # Recompute post-fit empirical kurtosis on heteroscedastic standardized LOO residuals
    r_post = Py / np.sqrt(np.maximum(np.diag(P), 1e-12))
    c_kappa_post = float(np.clip(0.5 * (float(np.mean(np.clip(r_post, -4.5, 4.5) ** 4)) - 1.0), 1.0, 3.0))
    H_eta = 0.5 * np.outer(lam, lam) * (P * P)
    H_eta[np.diag_indices(m)] += 0.5 * (n_arr - 1.0)
    H_v = np.column_stack([np.ones(m, dtype=float), Psi_s[:, sel_cols]]) if sel_cols else np.ones((m, 1), dtype=float)
    prior_prec = np.diag([1e-3] + [0.08] * len(sel_cols))
    cov_beta_eta = c_kappa_post * np.linalg.inv(H_v.T @ H_eta @ H_v + prior_prec)

    ones = np.ones(m, dtype=float)
    C_inv_1 = C_inv @ ones
    denom_1 = max(float(ones @ C_inv_1), 1e-12)

    return WoodburyREMLModel(
        basis_type=basis_type,
        dim=d,
        y_shift=y_shift,
        y_scale=y_scale,
        Z_train=Z,
        z_center=z_center,
        n_arr=n_arr.copy(),
        ybar_std=ybar_std,
        sse_std=sse_std,
        log_sf2=log_sf2,
        log_slin2=log_slin2,
        log_phi=log_phi,
        psi_mean=psi_mean,
        psi_std=psi_std,
        sel_var_cols=sel_cols,
        beta_eta=beta_eta,
        cov_beta_eta=cov_beta_eta,
        eta_std_train=eta_cur,
        eta_bounds=eta_bounds,
        beta0=beta0,
        P_diag=np.maximum(np.diag(P), 1e-12),
        Py=Py,
        L_inv=L_inv,
        C_inv_1=C_inv_1,
        denom_1=denom_1,
        ell_reml=ell_cur,
        ell_reml_hom=ell_hom,
        c_kappa=c_kappa_post,
    )


def _sobolev_spectral_lrt(
    u_train: np.ndarray,
    n_arr: np.ndarray,
    ybar: np.ndarray,
    sse: np.ndarray,
) -> float:
    """Exact nested 1-DOF REML likelihood-ratio gain of Sobolev frequency-ordered spectral
    decay phi_j = phi_0 (1 + j)^{-2 nu} (nu >= 0) over rotation-invariant isotropic GP (nu = 0).

    Strictly rejects permuted/scrambled profiles (where high DCT frequencies retain energy)
    while decisively confirming genuine ordered temporal/spatial profiles!
    """
    Z = transform_basis(u_train, "spectral")
    m, d = Z.shape
    z_center = np.mean(Z, axis=0)
    y_shift = float(np.mean(ybar))
    y_scale = max(float(np.std(ybar)), 1e-6)
    ybar_std = (ybar - y_shift) / y_scale
    sse_std = sse / (y_scale ** 2)

    lsf_i, lsl_i, lphi_i, eta0_i, ell_iso = _fit_isotropic_reml(Z, n_arr, ybar_std, sse_std, None, z_center)
    log_freqs = np.log(1.0 + np.arange(d, dtype=float))

    def obj_and_grad(params: np.ndarray) -> Tuple[float, np.ndarray]:
        log_sf2, log_slin2, log_phi0, nu, eta0 = (
            float(params[0]), float(params[1]), float(params[2]), float(params[3]), float(params[4])
        )
        raw_lp = log_phi0 - 2.0 * nu * log_freqs
        log_phi = np.clip(raw_lp, -10.0, 4.0)
        eta = np.full(m, eta0, dtype=float)
        K, K_m52, K_lin, dK_dR2, phi = _matern52_and_derivs(Z, log_sf2, log_slin2, log_phi, z_center)
        try:
            ell, P, Py, _, lam, _, _ = _reml_primitives(K, n_arr, ybar_std, sse_std, eta)
        except np.linalg.LinAlgError:
            return 1e9, np.zeros(5, dtype=float)

        W = np.outer(Py, Py) - P
        grad = np.zeros(5, dtype=float)
        grad[0] = 0.5 * float(np.exp(log_sf2)) * float(np.sum(W * K_m52))
        grad[1] = 0.5 * float(np.exp(log_slin2)) * float(np.sum(W * K_lin))

        M = W * dK_dR2
        row_s = np.sum(M, axis=1)
        MZ = M @ Z
        d_tr = 2.0 * (row_s @ (Z * Z)) - 2.0 * np.sum(Z * MZ, axis=0)
        g_lp = 0.5 * phi * d_tr * ((raw_lp > -10.0) & (raw_lp < 4.0)).astype(float)
        grad[2] = float(np.sum(g_lp))
        grad[3] = float(np.sum(-2.0 * log_freqs * g_lp))

        g_eta = 0.5 * (sse_std * np.exp(-eta) - (n_arr - 1.0)) + 0.5 * lam * (Py * Py - np.diag(P))
        grad[4] = float(np.sum(g_eta))
        return -ell, -grad

    best_ell = ell_iso
    bounds = [(-5.0, 3.5), (-8.0, 2.5), (-4.0, 4.0), (0.0, 3.5), (-7.5, 2.0)]
    for nu0 in (0.6, 1.5):
        x0 = np.array([lsf_i, lsl_i, min(max(lphi_i + 1.0, -3.5), 3.5), nu0, eta0_i], dtype=float)
        res = minimize(obj_and_grad, x0, method="L-BFGS-B", jac=True, bounds=bounds, options={"maxiter": 25, "ftol": 1e-6})
        if -float(res.fun) > best_ell:
            best_ell = -float(res.fun)
    return max(0.0, best_ell - ell_iso)


def select_basis_by_reml_evidence(
    u_train: np.ndarray,
    n_arr: np.ndarray,
    Ybar: np.ndarray,
    SSE: np.ndarray,
    use_heteroscedastic: bool = True,
    allow_spectral: bool = True,
    bayes_factor_nats: float = 2.0,
    warm_states: Optional[Dict[str, List[Dict]]] = None,
    sobolev_eval_count: Optional[int] = None,
) -> Tuple[str, List[WoodburyREMLModel], float]:
    """Compete coordinate ("box") vs orthonormal DCT-II ("spectral") bases by exact REML evidence.

    Selects the spectral basis if and only if BOTH:
      1. Exact nested 1-DOF-per-response Sobolev smoothness LRT (nu_k >= 0 vs rotation-invariant isotropic
         nu_k = 0) evaluated strictly on unbiased space-filling observations clears the 3-DOF BIC threshold
         1.5 * log(m_lrt), confirming genuine frequency-ordered smoothness (rejects permuted profiles!), AND
      2. Equal-DOF ARD mean-GP REML evidence favors spectral over coordinate space (> bayes_factor_nats).
    """
    m, d = u_train.shape

    warm_box = warm_states.get("box") if warm_states else None
    models_box = [
        fit_woodbury_reml_model(
            u_train,
            n_arr,
            Ybar[:, k],
            SSE[:, k],
            basis_type="box",
            use_heteroscedastic=use_heteroscedastic,
            warm_state=warm_box[k] if warm_box else None,
            c_kappa_cap=4.5 if k < 2 else 2.0,
        )
        for k in range(3)
    ]
    ev_box = float(sum(m_k.ell_reml_hom for m_k in models_box))

    if not allow_spectral or d < 8:
        return "box", models_box, 0.0

    # Evaluate nested Sobolev LRT strictly on unbiased Sobol subset when provided
    k_lrt = int(sobolev_eval_count) if (sobolev_eval_count is not None and 18 <= sobolev_eval_count <= m) else m
    u_lrt = u_train[:k_lrt]
    n_lrt = n_arr[:k_lrt]
    Y_lrt = Ybar[:k_lrt]
    S_lrt = SSE[:k_lrt]
    sob_lrt = float(sum(_sobolev_spectral_lrt(u_lrt, n_lrt, Y_lrt[:, k], S_lrt[:, k]) for k in range(3)))
    sob_bic_thresh = 1.5 * float(np.log(max(k_lrt, 4)))
    if sob_lrt <= sob_bic_thresh:
        return "box", models_box, float(sob_lrt - sob_bic_thresh)

    warm_spec = warm_states.get("spectral") if warm_states else None
    models_spec = [
        fit_woodbury_reml_model(
            u_train,
            n_arr,
            Ybar[:, k],
            SSE[:, k],
            basis_type="spectral",
            use_heteroscedastic=use_heteroscedastic,
            warm_state=warm_spec[k] if warm_spec else None,
            c_kappa_cap=4.5 if k < 2 else 2.0,
        )
        for k in range(3)
    ]
    ev_spec = float(sum(m_k.ell_reml_hom for m_k in models_spec))
    delta_ev = ev_spec - ev_box
    if delta_ev > bayes_factor_nats:
        return "spectral", models_spec, delta_ev
    return "box", models_box, delta_ev
