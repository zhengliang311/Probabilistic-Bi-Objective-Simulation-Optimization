"""
Module A: Domain-declared zero-leakage orthogonal structural prior skeletons &
Christoffel / D-optimal leverage anchor design.

Supports three domain topologies declared purely from public problem metadata
(ZERO response dependence):
  1. 'box'     : Discrete orthonormal Legendre/Hahn polynomials (deg 1..3) on each
                 coordinate grid {x_L..x_U}, eliminating Tan's Corr(u, u^2)=0.968 collinearity,
                 plus optional hierarchical pairwise interactions on screened active dims.
  2. 'profile' : Orthonormal DCT-II spectral basis (all frequencies + quadratic mode energy)
                 allowing sparse learning to identify BOTH low- and mid-frequency modes,
                 with coordinate linear fallback for graceful degradation under permutation.
  3. 'graph'   : Normalized Graph Laplacian eigenbasis U_G of a public network adjacency matrix
                 (e.g., road intersection graph from ingolstadt21.net.xml) combined with
                 local discrete orthogonal phase features.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

import numpy as np
from scipy.fft import dct


def _discrete_orthonormal_poly_table(n_levels: int, max_deg: int = 3) -> np.ndarray:
    """Exact discrete orthonormal polynomials on {0, 1, ..., n_levels-1} wrt uniform measure.

    Returns P of shape (n_levels, deg_actual) where columns are degrees 1..deg_actual
    satisfying mean(P[:, k]) = 0 and mean(P[:, k] * P[:, l]) = delta_{kl}.
    """
    deg = min(max_deg, max(1, n_levels - 1))
    t = np.linspace(-1.0, 1.0, n_levels) if n_levels > 1 else np.zeros(1)
    # Build Vandermonde [1, t, t^2, ..., t^deg] and apply modified Gram-Schmidt wrt uniform inner prod
    cols = [np.ones(n_levels, dtype=float)]
    for k in range(1, deg + 1):
        v = t ** k
        for prev in cols:
            v = v - (np.dot(v, prev) / np.dot(prev, prev)) * prev
        norm_u = np.sqrt(np.mean(v * v))
        if norm_u > 1e-12:
            cols.append(v / norm_u)
    return np.column_stack(cols[1:]) if len(cols) > 1 else np.zeros((n_levels, 1), dtype=float)


@dataclass
class StructuralSkeleton:
    dim: int
    x_lower: np.ndarray
    x_upper: np.ndarray
    domain_type: str = "box"      # "box" | "profile" | "graph"
    mean_max_deg: int = 3
    var_max_deg: int = 2
    graph_adj: Optional[np.ndarray] = None  # optional (d, d) symmetric non-negative adjacency

    def __post_init__(self) -> None:
        self.x_lower = np.asarray(self.x_lower, dtype=int)
        self.x_upper = np.asarray(self.x_upper, dtype=int)
        self.n_levels = (self.x_upper - self.x_lower + 1).astype(int)
        self.poly_tables: List[np.ndarray] = [
            _discrete_orthonormal_poly_table(int(L), max_deg=max(self.mean_max_deg, self.var_max_deg))
            for L in self.n_levels
        ]

        # Precompute graph Laplacian eigenbasis if domain_type == "graph"
        self.graph_eigvecs: Optional[np.ndarray] = None
        if self.domain_type == "graph" and self.graph_adj is not None:
            A = np.asarray(self.graph_adj, dtype=float)
            A = 0.5 * (A + A.T)
            np.fill_diagonal(A, 0.0)
            deg = np.sum(A, axis=1)
            inv_sqrt = np.where(deg > 1e-12, 1.0 / np.sqrt(np.maximum(deg, 1e-12)), 0.0)
            L_sym = np.eye(self.dim) - (inv_sqrt[:, None] * A * inv_sqrt[None, :])
            eigvals, eigvecs = np.linalg.eigh(L_sym)
            self.graph_eigvecs = eigvecs[:, np.argsort(eigvals)]

        # Metadata mapping each feature column back to coordinate/mode groups
        self.mean_feature_groups: List[int] = []
        self.var_feature_groups: List[int] = []
        self._init_feature_metadata()

    def _init_feature_metadata(self) -> None:
        if self.domain_type == "box":
            self.mean_feature_groups = []
            self.var_feature_groups = []
            for j in range(self.dim):
                dm = min(self.mean_max_deg, self.poly_tables[j].shape[1])
                dv = min(self.var_max_deg, self.poly_tables[j].shape[1])
                self.mean_feature_groups.extend([j] * dm)
                self.var_feature_groups.extend([j] * dv)
        elif self.domain_type == "profile":
            # DCT linear modes (0..d-1) + quadratic modes (0..k_quad-1) + linear coord fallback (0..d-1)
            self.k_quad = min(self.dim, 10)
            self.mean_feature_groups = (
                list(range(self.dim))
                + list(range(self.k_quad))
                + [self.dim + j for j in range(self.dim)]
            )
            self.var_feature_groups = list(range(self.dim)) + [self.dim + j for j in range(self.dim)]
        elif self.domain_type == "graph":
            # Graph Fourier linear + quadratic (first k_g modes) + local linear/quadratic coords
            self.k_g = min(self.dim, 16)
            self.mean_feature_groups = (
                list(range(self.k_g))  # linear graph modes
                + list(range(self.k_g))  # quadratic graph modes
                + [self.k_g + j for j in range(self.dim) for _ in range(min(2, self.poly_tables[j].shape[1]))]
            )
            self.var_feature_groups = list(range(self.k_g)) + [self.k_g + j for j in range(self.dim)]
        else:
            raise ValueError(f"Unsupported domain_type: {self.domain_type}")

    def _normalize_u(self, X_int: np.ndarray) -> np.ndarray:
        X = np.asarray(X_int, dtype=float)
        if X.ndim == 1:
            X = X[None, :]
        span = np.maximum((self.x_upper - self.x_lower).astype(float), 1.0)
        return np.clip((X - self.x_lower) / span, 0.0, 1.0)

    def mean_features(
        self,
        X_int: np.ndarray,
        interaction_pairs: Optional[Sequence[Tuple[int, int]]] = None,
    ) -> np.ndarray:
        """Return standardized zero-mean dictionary Psi_mu(X) WITHOUT intercept column."""
        X = np.asarray(X_int, dtype=int)
        if X.ndim == 1:
            X = X[None, :]
        idx = np.clip(X - self.x_lower[None, :], 0, self.n_levels[None, :] - 1)
        cols: List[np.ndarray] = []

        if self.domain_type == "box":
            for j in range(self.dim):
                dm = min(self.mean_max_deg, self.poly_tables[j].shape[1])
                cols.append(self.poly_tables[j][idx[:, j], :dm])
            if interaction_pairs:
                for a, b in interaction_pairs:
                    pa = self.poly_tables[a][idx[:, a], 0]
                    pb = self.poly_tables[b][idx[:, b], 0]
                    cols.append((pa * pb)[:, None])
            return np.hstack(cols)

        if self.domain_type == "profile":
            U = self._normalize_u(X)
            Z = (U - 0.5) * np.sqrt(12.0)  # unit variance under uniform [0, 1]
            C = dct(Z, type=2, norm="ortho", axis=1)  # orthonormal DCT-II modes, Var ~ 1
            C_quad = (C[:, : self.k_quad] ** 2 - 1.0) / np.sqrt(2.0)
            P1 = np.column_stack([self.poly_tables[j][idx[:, j], 0] for j in range(self.dim)])
            parts = [C, C_quad, P1]
            if interaction_pairs:
                for a, b in interaction_pairs:
                    if a < self.dim and b < self.dim:
                        parts.append((C[:, a] * C[:, b])[:, None])
            return np.hstack(parts)

        if self.domain_type == "graph":
            U = self._normalize_u(X)
            Z = (U - 0.5) * np.sqrt(12.0)
            if self.graph_eigvecs is not None:
                G = Z @ self.graph_eigvecs[:, : self.k_g]
            else:
                G = Z[:, : self.k_g]
            G_quad = (G ** 2 - 1.0) / np.sqrt(2.0)
            local = [
                self.poly_tables[j][idx[:, j], : min(2, self.poly_tables[j].shape[1])]
                for j in range(self.dim)
            ]
            return np.hstack([G, G_quad] + local)

        raise ValueError(self.domain_type)

    def var_features(self, X_int: np.ndarray) -> np.ndarray:
        """Return standardized variance dictionary Psi_v(X) WITHOUT intercept column."""
        X = np.asarray(X_int, dtype=int)
        if X.ndim == 1:
            X = X[None, :]
        idx = np.clip(X - self.x_lower[None, :], 0, self.n_levels[None, :] - 1)

        if self.domain_type == "box":
            cols = [
                self.poly_tables[j][idx[:, j], : min(self.var_max_deg, self.poly_tables[j].shape[1])]
                for j in range(self.dim)
            ]
            return np.hstack(cols)

        if self.domain_type == "profile":
            U = self._normalize_u(X)
            Z = (U - 0.5) * np.sqrt(12.0)
            C = dct(Z, type=2, norm="ortho", axis=1)
            P1 = np.column_stack([self.poly_tables[j][idx[:, j], 0] for j in range(self.dim)])
            return np.hstack([C, P1])

        if self.domain_type == "graph":
            U = self._normalize_u(X)
            Z = (U - 0.5) * np.sqrt(12.0)
            G = Z @ self.graph_eigvecs[:, : self.k_g] if self.graph_eigvecs is not None else Z[:, : self.k_g]
            P1 = np.column_stack([self.poly_tables[j][idx[:, j], 0] for j in range(self.dim)])
            return np.hstack([G, P1])

        raise ValueError(self.domain_type)

    def select_christoffel_anchors(
        self,
        m_anchors: int,
        rng: np.random.Generator,
        pool_size: int = 1600,
        ridge: float = 0.25,
    ) -> np.ndarray:
        """Greedy D-optimal / Christoffel-leverage selection of m_anchors integer designs.

        Maximizes sequential predictive leverage h_t(x) = psi(x)^T (H_t^T H_t + ridge I)^{-1} psi(x)
        using rank-1 Sherman-Morrison updates so the Stage-1 anchor design achieves high empirical
        restricted eigenvalue kappa_RE and low column coherence in O(pool_size * m_anchors * M).
        """
        # Generate stratified LHD candidate pool on the discrete grid
        U_pool = np.zeros((pool_size, self.dim), dtype=float)
        for j in range(self.dim):
            perm = rng.permutation(pool_size)
            U_pool[:, j] = (perm + rng.uniform(0.0, 1.0, size=pool_size)) / pool_size
        X_pool = np.clip(
            np.rint(self.x_lower + U_pool * (self.x_upper - self.x_lower)).astype(int),
            self.x_lower,
            self.x_upper,
        )
        X_pool = np.unique(X_pool, axis=0)
        if len(X_pool) <= m_anchors:
            return X_pool

        Psi = self.var_features(X_pool)
        # Augment with intercept
        H = np.hstack([np.ones((len(X_pool), 1), dtype=float), Psi])
        p = H.shape[1]

        # Maintain A_inv = (H_sel^T H_sel + ridge * I)^{-1}
        A_inv = np.eye(p, dtype=float) / ridge
        # Leverage score for each candidate: row-wise sum of (H @ A_inv) * H
        HA = H @ A_inv
        lev = np.sum(HA * H, axis=1)

        chosen: List[int] = []
        available = np.ones(len(X_pool), dtype=bool)
        for _ in range(m_anchors):
            scores = np.where(available, lev, -1.0)
            best = int(np.argmax(scores))
            chosen.append(best)
            available[best] = False

            # Rank-1 Sherman-Morrison update of A_inv and leverage scores
            h = H[best]
            Ah = A_inv @ h
            denom = 1.0 + float(np.dot(h, Ah))
            A_inv = A_inv - np.outer(Ah, Ah) / denom
            # Exact update of leverage vector in O(pool_size * p): lev_new = lev - (H @ Ah)^2 / denom
            proj = H @ Ah
            lev = np.maximum(lev - (proj * proj) / denom, 0.0)

        return X_pool[chosen]
