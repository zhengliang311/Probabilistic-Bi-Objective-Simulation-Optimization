"""
Phase 1: Eight synthetic discrete chance-constrained bi-objective heteroscedastic
benchmarks (d = 5 -> 50) plus coordinate-permutation adversarial control.

Every problem satisfies:
  - Discrete integer box X = prod_{j=1}^d {x_{L,j}, ..., x_{U,j}}
  - Bi-objective minimization: min (mu_1(x), mu_2(x))
  - Chance constraint: Pr(G(x, xi) <= tau_e) >= 1 - alpha  (alpha = 0.05)
  - Observations: Y_k(x) = mu_k(x) + sigma_k(x) * eps_k, E[eps_k]=0, Var(eps_k)=1
  - Exact analytical feasibility: mu_3(x) + q_{1-alpha} * sigma_3(x) <= tau_e
    where q_{1-alpha} = Phi^{-1}(1-alpha) for Gaussian and -ln(alpha)-1 for shifted Exp(1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import numpy as np
from scipy.fft import dct
from scipy.stats import norm

from phase0_tan_errata.problems import compute_hv_2d, compute_igd, pareto_nondominated_mask


Z_095 = float(norm.ppf(0.95))              # 1.6448536269514722
EXP1_Q095 = float(-np.log(0.05) - 1.0)     # 1.995732273553991  (standardized Exp(1)-1)
_SPECTRAL_REF_CACHE: Dict[Tuple[str, int], Tuple[np.ndarray, np.ndarray, float]] = {}


@dataclass
class HetDiscreteMOOProblem:
    name: str
    dim: int
    x_lower: np.ndarray
    x_upper: np.ndarray
    tau_e: float
    alpha: float
    domain_type: str                 # "box" | "profile" | "graph"
    constraint_noise_dist: str       # "gaussian" | "shifted_exp"
    hv_ref: Tuple[float, float]
    description: str
    perm_idx: Optional[np.ndarray] = None  # optional permutation for adversarial control

    @property
    def q_crit(self) -> float:
        if self.constraint_noise_dist == "gaussian":
            return float(norm.ppf(1.0 - self.alpha))
        if self.constraint_noise_dist == "shifted_exp":
            # eps = E - 1, E ~ Exp(1): E[eps]=0, Var(eps)=1, Pr(eps <= q) = 1 - exp(-(q+1))
            return float(-np.log(self.alpha) - 1.0)
        raise ValueError(f"Unknown constraint noise dist: {self.constraint_noise_dist}")

    def normalize(self, x_int: np.ndarray) -> np.ndarray:
        return (np.asarray(x_int, dtype=float) - self.x_lower) / (self.x_upper - self.x_lower)

    def denormalize_to_int(self, u: np.ndarray) -> np.ndarray:
        u_clip = np.clip(np.asarray(u, dtype=float), 0.0, 1.0)
        x_int = np.rint(self.x_lower + u_clip * (self.x_upper - self.x_lower)).astype(int)
        return np.clip(x_int, self.x_lower.astype(int), self.x_upper.astype(int))

    def _to_latent_u(self, x_int: np.ndarray) -> Tuple[np.ndarray, bool]:
        x = np.asarray(x_int, dtype=float)
        single = x.ndim == 1
        if single:
            x = x[None, :]
        u = (x - self.x_lower) / (self.x_upper - self.x_lower)
        if self.perm_idx is not None:
            u = u[:, self.perm_idx]
        return u, single

    def true_means_and_stds(self, x_int: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Return (means, stds), each shape (3,) for single x or (K, 3) for batch."""
        u, single = self._to_latent_u(x_int)
        K, d = u.shape

        if self.name == "Het-RZDT1":
            f1 = u[:, 0]
            g = 1.0 + (9.0 / (d - 1)) * np.sum(u[:, 1:], axis=1)
            f2 = g * (1.0 - np.sqrt(np.clip(f1 / g, 0.0, None)))
            f3 = -((u[:, 0] - 0.5) ** 2) + 0.04
            s1 = 0.02 * np.exp(1.0 * u[:, 0])
            s2 = 0.03 * np.exp(0.5 * u[:, 0] + 0.8 * u[:, 1])
            s3 = 0.02 * np.exp(1.7 * u[:, 0] + 0.4 * u[:, 1])  # var ratio > 30x

        elif self.name == "Het-RZDT2":
            f1 = u[:, 0]
            g = 1.0 + (9.0 / (d - 1)) * np.sum(u[:, 1:], axis=1)
            f2 = g * (1.0 - (f1 / g) ** 2)
            f3 = -((u[:, 0] - 0.5) ** 2) + 0.04
            s1 = 0.02 * np.exp(0.9 * (1.0 - u[:, 0]))
            s2 = 0.03 * np.exp(0.7 * (1.0 - u[:, 0]) + 0.5 * u[:, 2])
            s3 = 0.015 * np.exp(2.0 * (1.0 - u[:, 0]) + 0.5 * u[:, 2])  # var ratio > 54x

        elif self.name == "Het-RZDT5-Smooth":
            # Fig. 1(c) true RZDT5 mean structure with strong heteroscedasticity
            f1 = u[:, 0]
            f2 = (1.0 + np.sum(u[:, 1:], axis=1)) / (1.0 + u[:, 0])
            f3 = u[:, 0] - 0.55
            s1 = 0.02 * np.exp(0.8 * u[:, 0])
            s2 = 0.03 * np.exp(0.6 * u[:, 0] + 0.6 * u[:, 1])
            s3 = 0.015 * np.exp(2.0 * u[:, 0] + 0.6 * u[:, 1])  # var ratio > 54x

        elif self.name in ("HD-Sparse-20", "HD-Skewed-20", "Homo-Null-20"):
            # Active mean dims: {0, 1, 2, 3, 4} (s_mu = 5);
            # Active variance dims: {0, 1, 5, 6} (s_sigma = 4, misaligned on 5 & 6!);
            # Weak decaying dense tail on dims 7..19.
            tail_idx = np.arange(7, d)
            tail_w = 0.06 / (1.0 + np.arange(len(tail_idx))) ** 1.3
            tail_1 = u[:, tail_idx] @ (0.5 * tail_w)
            tail_2 = u[:, tail_idx] @ tail_w
            tail_3 = u[:, tail_idx] @ (0.3 * tail_w)

            f1 = 0.75 * u[:, 0] + 0.25 * (u[:, 1] ** 2) + 0.20 * u[:, 2] + tail_1
            f2 = (
                1.25 * (1.0 - 0.70 * np.sqrt(np.clip(u[:, 0] + 0.04, 0.0, None)))
                + 0.45 * (u[:, 1] - 0.2) ** 2
                + 0.35 * u[:, 2]
                + 0.40 * (u[:, 3] ** 2)
                + 0.30 * u[:, 4]
                + 0.25 * u[:, 0] * u[:, 1]
                + tail_2
            )
            f3 = (
                -0.38
                + 0.42 * u[:, 0]
                + 0.22 * (u[:, 0] ** 2)
                - 0.25 * u[:, 2]
                + 0.18 * u[:, 3]
                + 0.12 * u[:, 4]
                + tail_3
            )
            if self.name == "Homo-Null-20":
                s1 = np.full(K, 0.06, dtype=float)
                s2 = np.full(K, 0.08, dtype=float)
                s3 = np.full(K, 0.08, dtype=float)
            else:
                s1 = 0.025 * np.exp(0.9 * u[:, 0] + 0.7 * u[:, 5])
                s2 = 0.030 * np.exp(0.7 * u[:, 1] + 0.9 * u[:, 5] - 0.5 * u[:, 6])
                # Strong heteroscedasticity (std ratio ~ 10x, var ratio ~ 100x!)
                # Setting u_5=0, u_6=1 dramatically reduces constraint noise and expands Pareto front!
                s3 = 0.025 * np.exp(
                    1.2 * u[:, 0] + 0.5 * u[:, 1] + 1.3 * u[:, 5] - 0.9 * u[:, 6]
                )

        elif self.name == "HD-Sparse-50":
            # d = 50, |X| = 11^50 ~ 1.2e52
            # Active mean dims: {0, 1, 2, 3, 4, 5} (s_mu = 6)
            # Active variance dims: {0, 2, 6, 7} (s_sigma = 4, misaligned on 6 & 7!)
            tail_idx = np.arange(8, d)
            tail_w = 0.04 / (1.0 + np.arange(len(tail_idx))) ** 1.35
            tail_1 = u[:, tail_idx] @ (0.4 * tail_w)
            tail_2 = u[:, tail_idx] @ tail_w
            tail_3 = u[:, tail_idx] @ (0.25 * tail_w)

            f1 = 0.72 * u[:, 0] + 0.22 * u[:, 1] + 0.24 * (u[:, 2] ** 2) + 0.15 * u[:, 5] + tail_1
            f2 = (
                1.30 * (1.0 - 0.68 * np.sqrt(np.clip(u[:, 0] + 0.04, 0.0, None)))
                + 0.42 * (u[:, 1] ** 2)
                + 0.36 * u[:, 2]
                + 0.38 * (u[:, 3] - 0.15) ** 2
                + 0.30 * u[:, 4]
                + 0.28 * u[:, 5]
                + 0.22 * u[:, 0] * u[:, 1]
                + 0.18 * u[:, 2] * u[:, 3]
                + tail_2
            )
            f3 = (
                -0.36
                + 0.40 * u[:, 0]
                + 0.20 * (u[:, 0] ** 2)
                - 0.22 * u[:, 2]
                + 0.18 * u[:, 3]
                + 0.15 * u[:, 4]
                + tail_3
            )
            s1 = 0.025 * np.exp(0.8 * u[:, 0] + 0.7 * u[:, 6])
            s2 = 0.030 * np.exp(0.6 * u[:, 2] + 0.9 * u[:, 6] - 0.5 * u[:, 7])
            s3 = 0.024 * np.exp(
                1.15 * u[:, 0] + 0.45 * u[:, 2] + 1.35 * u[:, 6] - 0.95 * u[:, 7]
            )

        elif self.name == "HD-Nonlin-20":
            # d=20 nonlinear congestion-kink benchmark specifically stressing r=1 mean-misspecification contamination!
            # Constraint mu_3 has sharp non-polynomial sinusoidal wave + piecewise congestion threshold kink;
            # Variance support {0, 1, 5, 6} is misaligned with mean support {0, 1, 2, 3, 4}.
            tail_idx = np.arange(7, d)
            tail_w = 0.05 / (1.0 + np.arange(len(tail_idx))) ** 1.3
            tail_1 = u[:, tail_idx] @ (0.5 * tail_w)
            tail_2 = u[:, tail_idx] @ tail_w
            tail_3 = u[:, tail_idx] @ (0.3 * tail_w)

            f1 = 0.78 * u[:, 0] + 0.22 * (u[:, 1] ** 2) + 0.18 * u[:, 2] + tail_1
            f2 = (
                1.28 * (1.0 - 0.72 * np.sqrt(np.clip(u[:, 0] + 0.03, 0.0, None)))
                + 0.42 * (u[:, 1] - 0.2) ** 2
                + 0.34 * u[:, 2]
                + 0.38 * (u[:, 3] ** 2)
                + 0.28 * u[:, 4]
                + 0.24 * np.sin(np.pi * u[:, 0] * u[:, 1])
                + tail_2
            )
            # Strong non-polynomial congestion kink + sinusoidal oscillation in mu_3!
            kink = np.maximum(u[:, 0] + 0.75 * u[:, 1] - 0.65, 0.0) ** 2
            wave = 0.22 * np.sin(2.5 * np.pi * u[:, 0]) * (1.0 - 0.5 * u[:, 2])
            f3 = -0.34 + 0.30 * u[:, 0] + 0.70 * kink + wave - 0.24 * u[:, 2] + 0.16 * u[:, 3] + 0.12 * u[:, 4] + tail_3

            s1 = 0.025 * np.exp(0.9 * u[:, 0] + 0.7 * u[:, 5])
            s2 = 0.030 * np.exp(0.7 * u[:, 1] + 0.9 * u[:, 5] - 0.5 * u[:, 6])
            s3 = 0.022 * np.exp(1.25 * u[:, 0] + 0.45 * u[:, 1] + 1.35 * u[:, 5] - 0.95 * u[:, 6])

        elif self.name in ("HD-Spectral-30", "HD-Spectral-30-Permuted"):
            # Ordered 30-step profile driven STRICTLY by NON-DC spatial frequency modes {1, 2, 3, 5, 6}!
            # Removing permutation-invariant DC mode c0 from primary trade-off ensures HD-Spectral-30-Permuted
            # genuinely breaks the DCT prior and serves as a rigorous adversarial control.
            z = u - 0.5
            c = dct(z, type=2, norm="ortho", axis=1)  # shape (K, 30)
            c0 = c[:, 0] / np.sqrt(d)        # DC mean (only tiny regularization, not trade-off!)
            c1 = c[:, 1] / np.sqrt(d / 2.0)  # primary spatial slope mode (breaks under permutation!)
            c2 = c[:, 2] / np.sqrt(d / 2.0)  # curvature mode
            c3 = c[:, 3] / np.sqrt(d / 2.0)  # variance mode
            c5 = c[:, 5] / np.sqrt(d / 2.0)  # mid-frequency trade-off mode
            c6 = c[:, 6] / np.sqrt(d / 2.0)  # mid-frequency variance mode
            high_energy = np.mean(c[:, 7:] ** 2, axis=1)

            # Bi-objective Pareto trade-off primarily along spatial mode c1 in [-0.55, +0.55]
            f1 = 0.65 + 0.95 * c1 + 0.30 * (c2 ** 2) + 0.25 * (c5 ** 2) + 0.10 * (c0 ** 2) + 0.35 * high_energy
            f2 = (
                0.70 - 0.90 * c1
                + 0.45 * ((c1 + 0.2) ** 2)
                + 0.40 * ((c2 - 0.15) ** 2)
                + 0.35 * ((c5 + 0.15) ** 2)
                + 0.10 * (c0 ** 2)
                + 0.40 * high_energy
            )
            f3 = -0.14 + 0.85 * c1 + 0.45 * (c2 ** 2) - 0.40 * c5 + 0.25 * high_energy
            s1 = 0.025 * np.exp(1.5 * np.abs(c1) + 2.0 * np.abs(c3))
            s2 = 0.030 * np.exp(1.5 * np.abs(c2) + 2.0 * c6)
            # Strong non-DC spectral heteroscedasticity across modes {1, 3, 6}
            s3 = 0.042 * np.exp(3.4 * c1 + 4.8 * c3 + 4.4 * c6)

        else:
            raise ValueError(f"Unknown benchmark: {self.name}")

        means = np.column_stack([f1, f2, f3])
        stds = np.column_stack([s1, s2, s3])
        if single:
            return means[0], stds[0]
        return means, stds

    def true_means(self, x_int: np.ndarray) -> np.ndarray:
        return self.true_means_and_stds(x_int)[0]

    def true_stds(self, x_int: np.ndarray) -> np.ndarray:
        return self.true_means_and_stds(x_int)[1]

    def true_chance_margin(self, x_int: np.ndarray) -> np.ndarray:
        """Exact chance margin c(x) = mu_3(x) + q_{1-alpha} * sigma_3(x) - tau_e (<= 0 iff feasible)."""
        means, stds = self.true_means_and_stds(x_int)
        return means[..., 2] + self.q_crit * stds[..., 2] - self.tau_e

    def is_truly_feasible(self, x_int: np.ndarray) -> np.ndarray:
        return self.true_chance_margin(x_int) <= 1e-12

    def simulate(self, x_int: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """One noisy simulation call returning (Y1, Y2, G)."""
        means, stds = self.true_means_and_stds(x_int)
        eps12 = rng.normal(0.0, 1.0, size=means.shape[:-1] + (2,))
        if self.constraint_noise_dist == "gaussian":
            eps3 = rng.normal(0.0, 1.0, size=means.shape[:-1] + (1,))
        elif self.constraint_noise_dist == "shifted_exp":
            eps3 = rng.exponential(scale=1.0, size=means.shape[:-1] + (1,)) - 1.0
        else:
            raise ValueError(self.constraint_noise_dist)
        eps = np.concatenate([eps12, eps3], axis=-1)
        return means + stds * eps

    def reference_front(self) -> Tuple[np.ndarray, np.ndarray, float]:
        """Compute exact (for d=5) or high-precision reference discrete Pareto front (X_pf, F_pf, true_hv)."""
        if self.name in ("Het-RZDT1", "Het-RZDT2", "Het-RZDT5-Smooth"):
            x1_vals = np.arange(int(self.x_lower[0]), int(self.x_upper[0]) + 1, dtype=int)
            X = np.zeros((len(x1_vals), self.dim), dtype=int)
            X[:, 0] = x1_vals
            feas = self.is_truly_feasible(X)
            X_f = X[feas]
            F_f = self.true_means(X_f)[:, :2]
            nd = pareto_nondominated_mask(F_f)
            X_pf = X_f[nd]
            F_pf = F_f[nd]
            order = np.argsort(F_pf[:, 0])
            X_pf, F_pf = X_pf[order], F_pf[order]
            return X_pf, F_pf, compute_hv_2d(F_pf, self.hv_ref)

        if self.name in ("HD-Sparse-20", "HD-Skewed-20", "Homo-Null-20", "HD-Nonlin-20"):
            # Active dims {0,1,2,3,4,5,6}; optimal inactive tail dims 7..19 are all 0;
            # optimal variance dims are x5=0, x6=10 (minimizes s3 with zero objective penalty!),
            # optimal x3=0, x4=0 (minimize f2 & f3); scan exact grid over (x0, x1, x2) in {0..10}^3
            # plus x3 in {0..2} (11*11*11*3 = 3993 exact candidates -> provably contains exact front!).
            g0, g1, g2, g3 = np.meshgrid(
                np.arange(11), np.arange(11), np.arange(11), np.arange(3), indexing="ij"
            )
            K = g0.size
            X = np.zeros((K, self.dim), dtype=int)
            X[:, 0] = g0.ravel()
            X[:, 1] = g1.ravel()
            X[:, 2] = g2.ravel()
            X[:, 3] = g3.ravel()
            X[:, 5] = 0
            X[:, 6] = 10
            feas = self.is_truly_feasible(X)
            X_f, F_f = X[feas], self.true_means(X[feas])[:, :2]
            nd = pareto_nondominated_mask(F_f)
            order = np.argsort(F_f[nd, 0])
            X_pf, F_pf = X_f[nd][order], F_f[nd][order]
            return X_pf, F_pf, compute_hv_2d(F_pf, self.hv_ref)

        if self.name == "HD-Sparse-50":
            # Active mean dims {0..5}, active var dims {0,2,6,7} -> optimal x4=0, x5=0, x6=0, x7=10, tail=0
            g0, g1, g2, g3 = np.meshgrid(
                np.arange(11), np.arange(11), np.arange(11), np.arange(3), indexing="ij"
            )
            K = g0.size
            X = np.zeros((K, self.dim), dtype=int)
            X[:, 0] = g0.ravel()
            X[:, 1] = g1.ravel()
            X[:, 2] = g2.ravel()
            X[:, 3] = g3.ravel()
            X[:, 6] = 0
            X[:, 7] = 10
            feas = self.is_truly_feasible(X)
            X_f, F_f = X[feas], self.true_means(X[feas])[:, :2]
            nd = pareto_nondominated_mask(F_f)
            order = np.argsort(F_f[nd, 0])
            X_pf, F_pf = X_f[nd][order], F_f[nd][order]
            return X_pf, F_pf, compute_hv_2d(F_pf, self.hv_ref)

        if self.name in ("HD-Spectral-30", "HD-Spectral-30-Permuted"):
            # Tight high-density deterministic reference front:
            # 150,000 wide DCT-II draws + 14 rounds of exact +/-1 coordinate-ascent Pareto
            # polishing (module-cached so repeated calls are instant and identical between
            # ordered and permuted variants).
            cache_key = ("HD-Spectral-30", self.dim)
            if cache_key not in _SPECTRAL_REF_CACHE:
                from scipy.fft import idct
                rng = np.random.default_rng(20261126)
                n_cand = 150000
                C = np.zeros((n_cand, self.dim), dtype=float)
                C[:, 0] = rng.normal(0.0, 0.08, size=n_cand) * np.sqrt(self.dim)
                C[:, 1] = rng.uniform(-0.80, 0.70, size=n_cand) * np.sqrt(self.dim / 2.0)
                C[:, 2] = rng.uniform(-0.15, 0.30, size=n_cand) * np.sqrt(self.dim / 2.0)
                C[:, 3] = rng.uniform(-0.75, 0.05, size=n_cand) * np.sqrt(self.dim / 2.0)
                C[:, 5] = rng.uniform(-0.45, 0.65, size=n_cand) * np.sqrt(self.dim / 2.0)
                C[:, 6] = rng.uniform(-0.75, 0.05, size=n_cand) * np.sqrt(self.dim / 2.0)
                U_lat = np.clip(idct(C, type=2, norm="ortho", axis=1) + 0.5, 0.0, 1.0)
                X_lat = np.unique(np.clip(np.rint(U_lat * 10.0).astype(int), 0, 10), axis=0)
                # Evaluate in unpermuted latent coordinates
                orig_perm = self.perm_idx
                self.perm_idx = None
                try:
                    feas = self.is_truly_feasible(X_lat)
                    X_f, F_f = X_lat[feas], self.true_means(X_lat[feas])[:, :2]
                    nd = pareto_nondominated_mask(F_f)
                    X_pf_lat, F_pf_lat = X_f[nd], F_f[nd]
                    for _ in range(14):
                        ord_i = np.argsort(F_pf_lat[:, 0])
                        X_s = X_pf_lat[ord_i]
                        if len(X_s) > 250:
                            pick = np.unique(np.rint(np.linspace(0, len(X_s) - 1, 250)).astype(int))
                            seeds = X_s[pick]
                        else:
                            seeds = X_s
                        nbrs = [X_pf_lat]
                        for j in range(self.dim):
                            xp = seeds.copy()
                            xp[:, j] = np.minimum(xp[:, j] + 1, 10)
                            nbrs.append(xp)
                            xm = seeds.copy()
                            xm[:, j] = np.maximum(xm[:, j] - 1, 0)
                            nbrs.append(xm)
                        X_all = np.unique(np.vstack(nbrs), axis=0)
                        f_all = self.is_truly_feasible(X_all)
                        X_f, F_f = X_all[f_all], self.true_means(X_all[f_all])[:, :2]
                        nd = pareto_nondominated_mask(F_f)
                        X_pf_lat, F_pf_lat = X_f[nd], F_f[nd]
                    order = np.argsort(F_pf_lat[:, 0])
                    X_pf_lat, F_pf_lat = X_pf_lat[order], F_pf_lat[order]
                    hv_lat = compute_hv_2d(F_pf_lat, self.hv_ref)
                finally:
                    self.perm_idx = orig_perm
                _SPECTRAL_REF_CACHE[cache_key] = (X_pf_lat, F_pf_lat, hv_lat)

            X_pf_lat, F_pf_lat, hv_lat = _SPECTRAL_REF_CACHE[cache_key]
            if self.perm_idx is not None:
                inv_perm = np.argsort(self.perm_idx)
                X_pf = X_pf_lat[:, inv_perm].copy()
            else:
                X_pf = X_pf_lat.copy()
            return X_pf, F_pf_lat.copy(), float(hv_lat)

        raise ValueError(f"Reference front not implemented for {self.name}")


def build_synthetic_suite() -> Dict[str, HetDiscreteMOOProblem]:
    """Construct all 8 Phase-1 synthetic benchmarks + 1 permuted adversarial control."""
    perm_rng = np.random.default_rng(20260908)
    perm_30 = perm_rng.permutation(30)

    suite = {
        "Het-RZDT1": HetDiscreteMOOProblem(
            name="Het-RZDT1",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.full(5, 100, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.2, 1.5),
            description="d=5 RZDT1 with smooth heteroscedasticity (constraint var ratio > 30x).",
        ),
        "Het-RZDT2": HetDiscreteMOOProblem(
            name="Het-RZDT2",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.full(5, 100, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.2, 1.5),
            description="d=5 RZDT2 with misaligned boundary heteroscedasticity (var ratio > 54x).",
        ),
        "Het-RZDT5-Smooth": HetDiscreteMOOProblem(
            name="Het-RZDT5-Smooth",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.array([30, 5, 5, 5, 5], dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.2, 1.5),
            description="d=5 Fig.1(c) true RZDT5 with strong input-dependent constraint variance.",
        ),
        "HD-Sparse-20": HetDiscreteMOOProblem(
            name="HD-Sparse-20",
            dim=20,
            x_lower=np.zeros(20, dtype=int),
            x_upper=np.full(20, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.3, 1.6),
            description="d=20 (|X|=11^20), s_mu=5, s_sigma=4 misaligned variance dims + dense tail.",
        ),
        "HD-Sparse-50": HetDiscreteMOOProblem(
            name="HD-Sparse-50",
            dim=50,
            x_lower=np.zeros(50, dtype=int),
            x_upper=np.full(50, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.3, 1.6),
            description="d=50 (|X|=11^50), s_mu=6, s_sigma=4 misaligned + pairwise + dense tail.",
        ),
        "HD-Spectral-30": HetDiscreteMOOProblem(
            name="HD-Spectral-30",
            dim=30,
            x_lower=np.zeros(30, dtype=int),
            x_upper=np.full(30, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="profile",
            constraint_noise_dist="gaussian",
            hv_ref=(1.5, 1.8),
            description="d=30 ordered profile with low+mid-frequency DCT mean & variance modes.",
        ),
        "HD-Spectral-30-Permuted": HetDiscreteMOOProblem(
            name="HD-Spectral-30-Permuted",
            dim=30,
            x_lower=np.zeros(30, dtype=int),
            x_upper=np.full(30, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="profile",
            constraint_noise_dist="gaussian",
            hv_ref=(1.5, 1.8),
            description="Adversarial coordinate-permuted control of HD-Spectral-30.",
            perm_idx=perm_30,
        ),
        "HD-Skewed-20": HetDiscreteMOOProblem(
            name="HD-Skewed-20",
            dim=20,
            x_lower=np.zeros(20, dtype=int),
            x_upper=np.full(20, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="shifted_exp",
            hv_ref=(1.3, 1.6),
            description="d=20 same mean/var as HD-Sparse-20, right-skewed Exp(1)-1 tail (q95=1.996).",
        ),
        "Homo-Null-20": HetDiscreteMOOProblem(
            name="Homo-Null-20",
            dim=20,
            x_lower=np.zeros(20, dtype=int),
            x_upper=np.full(20, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.3, 1.6),
            description="d=20 strictly homoscedastic null control (sigma=0.08) for anti-overfit check.",
        ),
        "HD-Nonlin-20": HetDiscreteMOOProblem(
            name="HD-Nonlin-20",
            dim=20,
            x_lower=np.zeros(20, dtype=int),
            x_upper=np.full(20, 10, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            domain_type="box",
            constraint_noise_dist="gaussian",
            hv_ref=(1.3, 1.6),
            description="d=20 nonlinear congestion-kink + wave constraint stressing r=1 contamination.",
        ),
    }
    return suite


if __name__ == "__main__":
    # Quick diagnostic: verify every benchmark's front size, true HV, and variance ratio!
    suite = build_synthetic_suite()
    rng = np.random.default_rng(0)
    print(f"{'Benchmark':26s} | {'d':>2s} | {'|PF|':>4s} | {'True HV':>8s} | {'Var3 Ratio':>10s} | {'Feas% (rand)':>12s}")
    print("-" * 80)
    for name, prob in suite.items():
        X_pf, F_pf, hv = prob.reference_front()
        X_rand = np.column_stack(
            [rng.integers(prob.x_lower[j], prob.x_upper[j] + 1, size=2000) for j in range(prob.dim)]
        )
        stds = prob.true_stds(X_rand)[:, 2]
        var_ratio = float((np.quantile(stds, 0.98) / np.quantile(stds, 0.02)) ** 2)
        feas_rate = float(np.mean(prob.is_truly_feasible(X_rand)))
        print(f"{name:26s} | {prob.dim:2d} | {len(X_pf):4d} | {hv:8.4f} | {var_ratio:9.1f}x | {100*feas_rate:11.1f}%")
