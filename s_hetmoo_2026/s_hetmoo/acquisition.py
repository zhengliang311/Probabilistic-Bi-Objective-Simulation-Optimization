"""
Module C: Fast Decision-Coupled Acquisition & Discrete Multi-Trust-Region Search.

Features:
  1. Exact closed-form 2D box-decomposition EHVI (Emmerich-Deutz-Klinkenberg identity):
     EHVI(mu, s) = sum_{i=0}^K [EI(x_{i+1}; mu1, s1) - EI(x_i; mu1, s1)] * EI(y_i; mu2, s2)
     Zero Monte Carlo noise, vectorized in < 1 ms for 500 candidates!
  2. Discrete Multi-Trust-Region Bank (MORBO / CASMOPOLITAN inspired) operating primarily
     in the learned compressed active subspace S_act while preserving global exploration.
  3. Unified Explore-vs-Replicate decision rule comparing:
     - New candidates: chance-feasible EHVI = EHVI(x) * P_feas(x)
     - Replicate candidates in frontier grey zone: Woodbury rank-1 expected gain in
       certifiable feasible hypervolume + boundary classification certainty.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
from scipy.special import polygamma
from scipy.stats import norm

from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from .surrogate import StructuredHetSurrogate


def _gaussian_ei_upper(a: np.ndarray, mu: np.ndarray, sd: np.ndarray) -> np.ndarray:
    """Exact E[max(a - F, 0)] for F ~ N(mu, sd^2), with asymptotic tail stability."""
    sd_safe = np.maximum(sd, 1e-10)
    z = (a - mu) / sd_safe
    sd_b = np.broadcast_to(sd_safe, z.shape)
    ei = np.empty_like(z, dtype=float)
    normal_mask = z >= -10.0
    if np.any(normal_mask):
        zm = z[normal_mask]
        ei[normal_mask] = sd_b[normal_mask] * np.maximum(zm * norm.cdf(zm) + norm.pdf(zm), 0.0)
    if np.any(~normal_mask):
        zt = z[~normal_mask]
        inv_z2 = 1.0 / (zt * zt)
        log_val = -0.5 * np.log(2.0 * np.pi) - 0.5 * zt * zt + np.log(inv_z2 * np.maximum(1.0 - 3.0 * inv_z2, 1e-6))
        ei[~normal_mask] = sd_b[~normal_mask] * np.exp(np.maximum(log_val, -700.0))
    return np.maximum(ei, 0.0)


def exact_ehvi_2d_batch(
    mu1: np.ndarray,
    sd1: np.ndarray,
    mu2: np.ndarray,
    sd2: np.ndarray,
    pareto_front: np.ndarray,
    ref_point: Tuple[float, float],
) -> np.ndarray:
    """Exact closed-form 2D Expected Hypervolume Improvement for minimization.

    Parameters
    ----------
    mu1, sd1, mu2, sd2 : shape (C,) predictive means and standard deviations.
    pareto_front       : shape (K, 2) current feasible non-dominated objectives (may be empty).
    ref_point          : (r1, r2) hypervolume reference point.
    """
    r1, r2 = float(ref_point[0]), float(ref_point[1])
    mu1 = np.asarray(mu1, dtype=float)
    sd1 = np.asarray(sd1, dtype=float)
    mu2 = np.asarray(mu2, dtype=float)
    sd2 = np.asarray(sd2, dtype=float)

    if pareto_front is None or len(pareto_front) == 0:
        return _gaussian_ei_upper(np.full_like(mu1, r1), mu1, sd1) * _gaussian_ei_upper(
            np.full_like(mu2, r2), mu2, sd2
        )

    pf = np.asarray(pareto_front, dtype=float)
    valid = (pf[:, 0] < r1) & (pf[:, 1] < r2)
    pf = pf[valid]
    if len(pf) == 0:
        return _gaussian_ei_upper(np.full_like(mu1, r1), mu1, sd1) * _gaussian_ei_upper(
            np.full_like(mu2, r2), mu2, sd2
        )

    pf = pf[pareto_nondominated_mask(pf)]
    pf = pf[np.argsort(pf[:, 0])]
    K = len(pf)

    # Strip boundaries: x_edges = [-inf, p_{1,1}, ..., p_{K,1}, r1], y_caps = [r2, p_{1,2}, ..., p_{K,2}]
    x_right = np.append(pf[:, 0], r1)           # shape (K+1,)
    y_caps = np.concatenate([[r2], pf[:, 1]])   # shape (K+1,)

    # Vectorized over (C, K+1)
    ei_xr = _gaussian_ei_upper(x_right[None, :], mu1[:, None], sd1[:, None])  # (C, K+1)
    ei_xl = np.zeros_like(ei_xr)
    ei_xl[:, 1:] = ei_xr[:, :-1]  # since x_0 = -inf => EI(-inf) = 0
    dx_ei = np.maximum(ei_xr - ei_xl, 0.0)
    dy_ei = _gaussian_ei_upper(y_caps[None, :], mu2[:, None], sd2[:, None])   # (C, K+1)
    return np.sum(dx_ei * dy_ei, axis=1)


def _binary_entropy(p: np.ndarray) -> np.ndarray:
    p_c = np.clip(p, 1e-12, 1.0 - 1e-12)
    return -(p_c * np.log(p_c) + (1.0 - p_c) * np.log(1.0 - p_c))


@dataclass
class TrustRegionState:
    tr_id: int
    weight_f1: float              # trade-off direction weight in [0, 1]
    length: float = 0.45          # normalized side length in [0.12, 0.90]
    success_count: int = 0
    failure_count: int = 0
    best_scalar_val: float = np.inf
    center: Optional[np.ndarray] = None


class DiscreteTrustRegionBank:
    """MORBO / CASMOPOLITAN-inspired bank of M discrete trust regions in active subspace."""

    def __init__(
        self,
        dim: int,
        x_lower: np.ndarray,
        x_upper: np.ndarray,
        n_regions: int = 4,
    ):
        self.dim = dim
        self.x_lower = np.asarray(x_lower, dtype=int)
        self.x_upper = np.asarray(x_upper, dtype=int)
        self.span = np.maximum((self.x_upper - self.x_lower).astype(float), 1.0)
        weights = np.linspace(0.05, 0.95, n_regions) if n_regions > 1 else np.array([0.5])
        self.regions = [TrustRegionState(tr_id=i, weight_f1=float(w)) for i, w in enumerate(weights)]

    def update_centers_and_radii(
        self,
        X_unique: np.ndarray,
        mu_m: np.ndarray,
        p_feas: np.ndarray,
        hv_improved: bool,
        log_p_feas: Optional[np.ndarray] = None,
    ) -> None:
        """Anchor each trust region on its best predicted feasible (or least-infeasible) leader."""
        if len(X_unique) == 0:
            return
        # Standardize predicted objectives across observed archive for Tchebycheff scalarization
        f1 = mu_m[:, 0]
        f2 = mu_m[:, 1]
        f1_norm = (f1 - np.min(f1)) / (np.ptp(f1) + 1e-8)
        f2_norm = (f2 - np.min(f2)) / (np.ptp(f2) + 1e-8)

        feas_mask = p_feas >= 0.55
        log_p = log_p_feas if log_p_feas is not None else np.log(np.maximum(p_feas, 1e-300))
        chosen_centers: List[np.ndarray] = []
        n_reg = len(self.regions)
        for r_idx, tr in enumerate(self.regions):
            # Dedicate the last region (when n_reg >= 4 and >=3 feasible candidates exist)
            # as a multi-branch decision-space diversity scout to avoid trapping all regions
            # on a single disconnected Pareto branch (e.g., Het-RZDT2).
            if r_idx == n_reg - 1 and n_reg >= 4 and int(np.sum(feas_mask)) >= 3 and chosen_centers:
                cand_ids = np.where(p_feas >= 0.45)[0]
                U_cand = (X_unique[cand_ids] - self.x_lower) / self.span
                U_prev = np.array([(c - self.x_lower) / self.span for c in chosen_centers], dtype=float)
                # Normalized min Euclidean distance to already-anchored trust regions
                dists = np.min(
                    np.linalg.norm(U_cand[:, None, :] - U_prev[None, :, :], axis=2) / np.sqrt(float(self.dim)),
                    axis=1,
                )
                obj_rank = 0.5 * f1_norm[cand_ids] + 0.5 * f2_norm[cand_ids]
                div_score = obj_rank - 0.85 * dists
                best_i = int(cand_ids[int(np.argmin(div_score))])
                tr.center = X_unique[best_i].copy()
                tr.length = max(tr.length, 0.35)
                chosen_centers.append(tr.center)
                continue

            w1 = tr.weight_f1
            w2 = 1.0 - w1
            # Augmented Tchebycheff scalarization along direction (w1, w2)
            tcheb = np.maximum(w1 * f1_norm, w2 * f2_norm) + 0.05 * (w1 * f1_norm + w2 * f2_norm)
            if np.any(feas_mask):
                score = np.where(feas_mask, tcheb, 1e6 - log_p)
            else:
                # Underflow-free feasibility discovery: strictly chase highest log P_feas!
                score = -log_p + 1e-3 * tcheb
            best_i = int(np.argmin(score))
            tr.center = X_unique[best_i].copy()
            chosen_centers.append(tr.center)
            val_now = float(score[best_i])

            if hv_improved or val_now < tr.best_scalar_val - 1e-3:
                tr.best_scalar_val = min(tr.best_scalar_val, val_now)
                tr.success_count += 1
                tr.failure_count = 0
                if tr.success_count >= 3:
                    tr.length = min(tr.length * 1.35, 0.85)
                    tr.success_count = 0
            else:
                tr.failure_count += 1
                tr.success_count = 0
                if tr.failure_count >= 5:
                    tr.length = max(tr.length * 0.72, 0.12)
                    tr.failure_count = 0

    def sample_candidates(
        self,
        active_dims: List[int],
        domain_type: str,
        n_local_total: int,
        n_global: int,
        rng: np.random.Generator,
        observed_keys: set,
        pareto_centers: Optional[np.ndarray] = None,
        graph_eigvecs: Optional[np.ndarray] = None,
        k_graph: int = 0,
    ) -> np.ndarray:
        """Generate deduplicated new discrete integer candidates across trust regions + global space."""
        pieces: List[np.ndarray] = []

        # Map active_dims into coordinate-space indices cleanly for each skeleton type
        if domain_type == "graph" and k_graph > 0:
            graph_modes = [j for j in active_dims if 0 <= j < k_graph]
            box_active = [j - k_graph for j in active_dims if k_graph <= j < k_graph + self.dim]
        else:
            graph_modes = []
            box_active = [j for j in active_dims if 0 <= j < self.dim]
        if not box_active:
            box_active = list(range(self.dim))
        n_per_tr = max(16, n_local_total // max(len(self.regions), 1))

        for tr in self.regions:
            if tr.center is None:
                continue
            center = tr.center
            u_c = (center - self.x_lower) / self.span

            if domain_type == "profile":
                # Smooth spectral-aware perturbation: perturb active DCT modes + occasional local coords
                from scipy.fft import dct, idct
                z_c = u_c - 0.5
                c_base = dct(z_c, type=2, norm="ortho")
                active_modes = [m for m in active_dims if 0 <= m < self.dim]
                if not active_modes:
                    active_modes = list(range(min(8, self.dim)))

                # Half spectral mutations (preserves smooth/mid-freq structure!), half coordinate mutations
                n_spec = n_per_tr // 2
                C_pert = np.tile(c_base, (n_spec, 1))
                # Perturb 1-3 active modes + tiny decay on all modes
                for r_i in range(n_spec):
                    k_pick = rng.integers(1, min(4, len(active_modes)) + 1)
                    chosen_m = rng.choice(active_modes, size=k_pick, replace=False)
                    C_pert[r_i, chosen_m] += rng.normal(0.0, 0.35 * tr.length * np.sqrt(self.dim / 2.0), size=k_pick)
                # Also allow subtle damping of high-frequency noise modes (encourages clean profiles!)
                if n_spec >= 8:
                    C_pert[: n_spec // 3, 7:] *= rng.uniform(0.0, 0.5, size=(n_spec // 3, max(0, self.dim - 7)))
                U_spec = np.clip(idct(C_pert, type=2, norm="ortho", axis=1) + 0.5, 0.0, 1.0)
                X_spec = np.clip(np.rint(self.x_lower + U_spec * self.span).astype(int), self.x_lower, self.x_upper)
                pieces.append(X_spec)

                # Coordinate-space TR perturbations (protects permuted adversarial control!)
                n_coord = n_per_tr - n_spec
                U_mut = np.tile(u_c, (n_coord, 1))
                prob_mut = min(0.35, 3.0 / self.dim)
                mask = rng.uniform(0.0, 1.0, size=(n_coord, self.dim)) < prob_mut
                # Ensure at least 1 dim mutated per row
                empty_r = ~np.any(mask, axis=1)
                if np.any(empty_r):
                    mask[empty_r, rng.integers(0, self.dim, size=int(np.sum(empty_r)))] = True
                U_mut = np.clip(U_mut + mask * rng.normal(0.0, 0.45 * tr.length, size=(n_coord, self.dim)), 0.0, 1.0)
                X_coord = np.clip(np.rint(self.x_lower + U_mut * self.span).astype(int), self.x_lower, self.x_upper)
                pieces.append(X_coord)
            elif domain_type == "graph" and graph_eigvecs is not None and k_graph > 0:
                # Graph-Laplacian-aware perturbations (corridor eigenmodes) + local active-coordinate TR moves
                n_gmut = n_per_tr // 2
                n_cmut = n_per_tr - n_gmut
                use_modes = graph_modes if graph_modes else list(range(min(6, k_graph)))
                V_sub = graph_eigvecs[:, use_modes]  # (d, n_modes)
                U_g = np.tile(u_c, (n_gmut, 1))
                for r_i in range(n_gmut):
                    k_pick = int(rng.integers(1, min(4, len(use_modes)) + 1))
                    picked = rng.choice(len(use_modes), size=k_pick, replace=False)
                    coeff = rng.normal(0.0, 0.45 * tr.length * np.sqrt(self.dim / 4.0), size=k_pick)
                    U_g[r_i] = np.clip(U_g[r_i] + V_sub[:, picked] @ coeff, 0.0, 1.0)
                X_g = np.clip(np.rint(self.x_lower + U_g * self.span).astype(int), self.x_lower, self.x_upper)
                pieces.append(X_g)

                U_mut = np.tile(u_c, (n_cmut, 1))
                n_act = len(box_active)
                for r_i in range(n_cmut):
                    k_act = int(rng.integers(1, min(4, n_act) + 1))
                    cols_act = rng.choice(box_active, size=k_act, replace=False)
                    scale = 0.20 * tr.length if (r_i % 3 == 0) else 0.55 * tr.length
                    delta = rng.normal(0.0, scale, size=k_act)
                    min_step = 1.0 / self.span[cols_act]
                    delta = np.where(np.abs(delta) < min_step, np.sign(delta + 1e-9) * min_step, delta)
                    U_mut[r_i, cols_act] = np.clip(U_mut[r_i, cols_act] + delta, 0.0, 1.0)
                    if self.dim > n_act and rng.uniform() < 0.25:
                        j_rand = int(rng.integers(0, self.dim))
                        U_mut[r_i, j_rand] = np.clip(u_c[j_rand] + rng.normal(0.0, 0.4 * tr.length), 0.0, 1.0)
                X_c = np.clip(np.rint(self.x_lower + U_mut * self.span).astype(int), self.x_lower, self.x_upper)
                pieces.append(X_c)
            else:
                # Box / Graph domain: concentrated multi-scale perturbations in compressed active subspace!
                U_mut = np.tile(u_c, (n_per_tr, 1))
                n_act = len(box_active)
                for r_i in range(n_per_tr):
                    # Mutate 1..min(4, n_act) active coordinates
                    k_act = int(rng.integers(1, min(4, n_act) + 1))
                    cols_act = rng.choice(box_active, size=k_act, replace=False)
                    # Mix tight discrete steps and TR-radius steps
                    scale = 0.18 * tr.length if (r_i % 3 == 0) else 0.55 * tr.length
                    delta = rng.normal(0.0, scale, size=k_act)
                    # Guarantee at least 1 grid step change when scale is small
                    min_step = 1.0 / self.span[cols_act]
                    delta = np.where(np.abs(delta) < min_step, np.sign(delta + 1e-9) * min_step, delta)
                    U_mut[r_i, cols_act] = np.clip(U_mut[r_i, cols_act] + delta, 0.0, 1.0)

                    # With 20% probability, also perturb 1 non-active dim (keeps global discovery alive)
                    if self.dim > n_act and rng.uniform() < 0.20:
                        j_rand = int(rng.integers(0, self.dim))
                        U_mut[r_i, j_rand] = rng.uniform(0.0, 1.0)

                X_tr = np.clip(np.rint(self.x_lower + U_mut * self.span).astype(int), self.x_lower, self.x_upper)
                pieces.append(X_tr)

                # Also add exact +/-1 active-coordinate neighbors of TR center for discrete precision
                nbrs = []
                for j in box_active:
                    for step in (-1, 1):
                        cand = center.copy()
                        cand[j] = int(np.clip(cand[j] + step, self.x_lower[j], self.x_upper[j]))
                        nbrs.append(cand)
                if nbrs:
                    pieces.append(np.asarray(nbrs, dtype=int))

        # Crossover between current Pareto leaders (accelerates front fill-in)
        if pareto_centers is not None and len(pareto_centers) >= 2:
            n_cross = 40
            i1 = rng.integers(0, len(pareto_centers), size=n_cross)
            i2 = rng.integers(0, len(pareto_centers), size=n_cross)
            mask = rng.uniform(0.0, 1.0, size=(n_cross, self.dim)) < 0.5
            X_cross = np.where(mask, pareto_centers[i1], pareto_centers[i2])
            pieces.append(X_cross.astype(int))

        # Global stratified exploration pool
        U_glob = np.zeros((n_global, self.dim), dtype=float)
        for j in range(self.dim):
            perm = rng.permutation(n_global)
            U_glob[:, j] = (perm + rng.uniform(0.0, 1.0, size=n_global)) / n_global
        X_glob = np.clip(np.rint(self.x_lower + U_glob * self.span).astype(int), self.x_lower, self.x_upper)
        pieces.append(X_glob)

        X_all = np.unique(np.vstack(pieces), axis=0)
        # Filter out already-observed designs (those compete in C_rep explicitly!)
        if observed_keys:
            keep = [i for i in range(len(X_all)) if tuple(int(v) for v in X_all[i]) not in observed_keys]
            if keep:
                return X_all[keep]
        return X_all


def select_next_explore_or_replicate(
    surrogate: StructuredHetSurrogate,
    tr_bank: DiscreteTrustRegionBank,
    tau_e: float,
    ref_point: Tuple[float, float],
    rng: np.random.Generator,
    allow_adaptive_replicate: bool = True,
    max_rep_per_design: int = 8,
    replicate_boost: float = 1.0,
) -> Tuple[np.ndarray, bool, Dict[str, float]]:
    """Unified Explore-vs-Replicate decision rule (Stage 2).

    Compares:
      - Best new candidate x_new in C_new by Chance-Feasible Exact 2D EHVI:
            alpha_new(x) = EHVI_2d(x) * P_feas(x)
        (or pure P_feas(x) if no design has P_feas >= 0.50 yet).
      - Best existing grey-zone frontier design x_rep in C_rep by Woodbury rank-1
        expected decision-risk / certifiable-HV gain from adding 1 replication!
    """
    X_obs = surrogate._X_arr
    n_obs = surrogate._n_arr
    mu_obs, var_mu_obs, eta_obs, var_eta_obs = surrogate.predict_all(X_obs)
    p_feas_obs = surrogate.predict_chance_feasibility(
        mu_obs[:, 2], var_mu_obs[:, 2], eta_obs[:, 2], var_eta_obs[:, 2], tau_e=tau_e
    )

    # Current predicted feasible Pareto front (for exact 2D box-decomposition EHVI)
    feas_hi = p_feas_obs >= 0.60
    if np.any(feas_hi):
        F_hi = mu_obs[feas_hi, :2]
        nd_mask = pareto_nondominated_mask(F_hi)
        cur_pf = F_hi[nd_mask]
        cur_pf_x = X_obs[feas_hi][nd_mask]
        cur_hv = compute_hv_2d(cur_pf, ref_point)
    else:
        cur_pf = np.empty((0, 2), dtype=float)
        cur_pf_x = None
        cur_hv = 0.0

    # 1) Generate & score new candidate pool C_new
    C_new = tr_bank.sample_candidates(
        active_dims=surrogate.active_coord_dims,
        domain_type=surrogate.skeleton.domain_type,
        n_local_total=300,
        n_global=100,
        rng=rng,
        observed_keys=set(surrogate.key_to_idx.keys()),
        pareto_centers=cur_pf_x,
        graph_eigvecs=surrogate.skeleton.graph_eigvecs,
        k_graph=surrogate.skeleton.k_g if surrogate.skeleton.domain_type == "graph" else 0,
    )
    mu_new, var_mu_new, eta_new, var_eta_new = surrogate.predict_all(C_new)
    log_p_feas_new = surrogate.predict_log_chance_feasibility(
        mu_new[:, 2], var_mu_new[:, 2], eta_new[:, 2], var_eta_new[:, 2], tau_e=tau_e
    )
    p_feas_new = np.clip(np.exp(np.clip(log_p_feas_new, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)

    if len(cur_pf) > 0:
        ehvi_new = exact_ehvi_2d_batch(
            mu_new[:, 0],
            np.sqrt(np.maximum(var_mu_new[:, 0], 1e-10)),
            mu_new[:, 1],
            np.sqrt(np.maximum(var_mu_new[:, 1], 1e-10)),
            pareto_front=cur_pf,
            ref_point=ref_point,
        )
        score_new = ehvi_new * p_feas_new
        best_new_idx = int(np.argmax(score_new))
        best_new_val = float(score_new[best_new_idx])
        if best_new_val <= 1e-12:
            # Underflow-free log-space tie-breaker when EHVI or P_feas values are tiny
            log_score = np.log(np.maximum(ehvi_new, 1e-300)) + log_p_feas_new
            best_new_idx = int(np.argmax(log_score))
            best_new_val = float(score_new[best_new_idx])
    else:
        # Underflow-free feasibility-discovery mode: maximize exact log P_feas(x)
        best_new_idx = int(np.argmax(log_p_feas_new))
        best_new_val = float(p_feas_new[best_new_idx])

    x_best_new = C_new[best_new_idx].copy()

    # 2) Score replicate candidates C_rep in frontier-boundary grey zone (Woodbury rank-1!)
    best_rep_val = -1.0
    best_rep_idx = -1
    if allow_adaptive_replicate and len(cur_pf) > 0:
        # Select observed points near/on Pareto front in the chance-boundary grey zone;
        # stop repeating designs whose feasibility is already well-resolved or empirically violated.
        k_exc = surrogate.exceedance_counts(tau_e)
        emp_ok = (n_obs < 4) | ((k_exc / np.maximum(n_obs, 1)) <= surrogate.alpha * 2.2)
        grey_mask = (p_feas_obs >= 0.16) & (p_feas_obs <= 0.90) & (n_obs < max_rep_per_design) & emp_ok
        grey_indices = np.where(grey_mask)[0]

        if len(grey_indices) > 0:
            # Compute marginal HV contribution (if feasible) or EHVI-like frontier relevance
            sig2_obs = np.exp(eta_obs)
            # Rank grey candidates by frontier proximity (EHVI at their predicted mean)
            cand_hv_gain = np.zeros(len(grey_indices), dtype=float)
            for pos, i in enumerate(grey_indices):
                pt = mu_obs[i : i + 1, :2]
                # Marginal HV if this point is confirmed feasible on top of current PF
                if len(cur_pf) > 0:
                    comb = np.vstack([cur_pf, pt])
                    hv_with = compute_hv_2d(comb, ref_point)
                    # If pt is already in cur_pf, measure HV lost if pt were removed!
                    hv_without = cur_hv
                    if hv_with <= cur_hv + 1e-10 and len(cur_pf) >= 1:
                        dists = np.linalg.norm(cur_pf - pt[0], axis=1)
                        nearest = int(np.argmin(dists))
                        if dists[nearest] < 1e-8:
                            hv_without = (
                                0.0
                                if len(cur_pf) == 1
                                else compute_hv_2d(np.delete(cur_pf, nearest, axis=0), ref_point)
                            )
                            hv_with = cur_hv
                    marginal_hv = max(hv_with - hv_without, 0.0)
                else:
                    marginal_hv = 0.0

                # Also include objective uncertainty HV bonus for noisy frontier points
                ehvi_i = float(
                    exact_ehvi_2d_batch(
                        mu_obs[i : i + 1, 0],
                        np.sqrt(np.maximum(var_mu_obs[i : i + 1, 0], 1e-10)),
                        mu_obs[i : i + 1, 1],
                        np.sqrt(np.maximum(var_mu_obs[i : i + 1, 1], 1e-10)),
                        pareto_front=cur_pf,
                        ref_point=ref_point,
                    )[0]
                )
                decision_stake = max(marginal_hv, ehvi_i)
                if decision_stake <= 1e-8:
                    continue

                # Full UK rank-one reduction in constraint-mean variance, conditional
                # on the current support, kernel, ridge and noise estimates.
                dv_mu3 = surrogate.mean_models[2].rank1_replicate_var_reduction(
                    train_idx=int(i), sigma2_i=float(sig2_obs[i, 2]), n_i=int(n_obs[i])
                )
                v_mu3_old = float(max(var_mu_obs[i, 2], 1e-10))
                frac_mu_red = float(np.clip(dv_mu3 / v_mu3_old, 0.0, 0.99))

                # Pure-error log-variance epistemic reduction when replicating:
                # Active while heteroscedasticity is detected (rho_3 > 0.1) or pure-error
                # coverage is still building (< 20 replicated designs); attenuated once a
                # homoscedastic null is confirmed across >= 20 pure-error anchors!
                if n_obs[i] == 1:
                    frac_eta_red = 0.35
                else:
                    v_w_old = float(polygamma(1, 0.5 * (n_obs[i] - 1)))
                    v_w_new = float(polygamma(1, 0.5 * n_obs[i]))
                    frac_eta_red = max((v_w_old - v_w_new) / max(v_w_old, 1e-6), 0.0) * 0.5

                rho3_act = (
                    float(surrogate.var_models[2].shrinkage_rho)
                    if surrogate.var_models[2] is not None
                    else 0.0
                )
                n_rep_designs = int(np.sum(n_obs >= 2))
                hom_confirmed = (rho3_act <= 0.1) and (n_rep_designs >= 20)
                eta_w = 0.0 if hom_confirmed else 0.35
                info_gain = min((1.0 - eta_w) * frac_mu_red + eta_w * frac_eta_red, 0.90)
                ent_i = float(_binary_entropy(p_feas_obs[i])) / np.log(2.0)  # in [0, 1]
                # Under confirmed homoscedasticity (rho_3 <= 0.1 across >=20 pure-error anchors),
                # avoid late-stage over-replication driven by static marginal HV vs small EHVI.
                rep_mult = (0.35 * replicate_boost) if hom_confirmed else replicate_boost
                cand_hv_gain[pos] = rep_mult * decision_stake * ent_i * info_gain

            top_pos = int(np.argmax(cand_hv_gain))
            if cand_hv_gain[top_pos] > 0:
                best_rep_val = float(cand_hv_gain[top_pos])
                best_rep_idx = int(grey_indices[top_pos])

    if best_rep_idx >= 0 and best_rep_val > best_new_val:
        return (
            X_obs[best_rep_idx].copy(),
            True,
            {"best_new": best_new_val, "best_rep": best_rep_val, "cur_hv": cur_hv},
        )
    return (
        x_best_new,
        False,
        {"best_new": best_new_val, "best_rep": best_rep_val, "cur_hv": cur_hv},
    )
