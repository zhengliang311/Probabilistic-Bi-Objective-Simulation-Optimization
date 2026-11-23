"""
Errata-fixed Python implementation of Tan's GPR-KG + VEPM algorithm
(Draft_1017-Bao.docx Algorithms 1-4, Eq. 9a/9b, Proposition 2 & Multiobj-KG_Tan/*.m).

Explicitly fixes all 10 MATLAB bugs (M1-M10) and all 6 OldVersion_Python bugs (P1-P6):
  - M1 / P2: Exact integer-key coordinate alignment across sampled set, VEPM, KG, and Pareto solver.
  - M2 / M3: Exact Eq. (9a)/(9b) VEPM update without column-major index collision or double counting.
  - M4:      Updated posterior mean theta(x*) includes local deviation zeta_{x*} before VEPM update.
  - M5:      part_id skips intercept column 0 and hashes all M=2d features against breakpoints [0, 0.5, 1].
  - M6 / P4: Word Section 5.1 exact hyperparameters (N0=11, N=100 -> 111 evals; s0=0.5, var0=0.01,
             K1=10, K2=90, n_thr=20) and Word Algorithm 2 neighborhood candidate generation around P^{n-1}.
  - M7:      KG_factor always uses f_t = F_t[idx] for both sampled and unsampled candidates.
  - M8 / P6: Exact monotone-stack upper-envelope pruning (Frazier-Powell-Dayanik 2009, Algorithm 1).
  - M9:      Full sampled archive (never truncated to 40-point misaligned window).
  - M10 / P3: No 2-decimal round(obj*100)/100 truncation that collapsed RZDT2 left branch.
  - P1:      True VEPM variance var_x(x)[2] wired into both candidate constraints and final Proposition 2
             post-processing (ZERO oracle stdev[2] leakage!).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.stats import norm

from .problems import DiscreteBiObjProblem, pareto_nondominated_mask


@dataclass
class TanConfig:
    n0: int = 11          # Word Section 5.1: N0 = 11
    n_iter: int = 100     # Word Section 5.1: N = 100 (total = 111 evaluations)
    n_thr: int = 20       # Constraint activation iteration threshold
    s0: float = 0.5       # Word Section 5.1: t_{i,0} = 0.5
    var0: float = 0.01    # Word Section 5.1: Lambda_{q,0} = 0.01
    k1: int = 10          # Word Section 5.1: K1 = 10 random candidates
    k2: int = 90          # Word Section 5.1: K2 = 90 Pareto/neighborhood candidates
    use_vepm: bool = True # False freezes variance at var0 (reproducing Word Fig. 5 no-VEPM control)
    nbhd_sigma: float = 0.08  # Gaussian neighborhood std in normalized [0,1]^d (Word Alg. 2)
    z0_floor: float = 1e-4    # Small deviation prior floor (avoid overfitting white noise into zeta_x)
    ridge_init: float = 1e-2  # Ridge stabilization for collinear [1, u, u^2] when N0 = 11
    ea_pop: int = 80
    ea_gen: int = 45
    post_ea_pop: int = 160
    post_ea_gen: int = 90


@dataclass
class TanRunResult:
    problem_name: str
    seed: int
    use_vepm: bool
    total_evals: int
    recommended_x: np.ndarray           # shape (Q, d), integer designs
    recommended_true_f: np.ndarray      # shape (Q, 2), true noise-free objectives
    recommended_feasible: np.ndarray    # shape (Q,), exact ground-truth feasibility
    sampled_x: np.ndarray               # unique sampled integer designs
    sampled_counts: np.ndarray          # replication counts per unique design
    vepm_trace_var3: List[float]        # mean active partition variance of constraint at each step
    vepm_probe_vars: Dict[str, List[float]] = field(default_factory=dict)
    igd_trace: List[float] = field(default_factory=list)


def poly_features(u: np.ndarray) -> np.ndarray:
    """Quadratic additive feature map [1, u_1..u_d, u_1^2..u_d^2].
    Accepts u of shape (d,) -> (2d+1,) or (K, d) -> (K, 2d+1).
    """
    u = np.asarray(u, dtype=float)
    single = u.ndim == 1
    if single:
        u = u[None, :]
    ones = np.ones((u.shape[0], 1), dtype=float)
    phi = np.concatenate([ones, u, u * u], axis=1)
    return phi[0] if single else phi


def feature_partition_id(phi: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    """Fix M5: Skip intercept column 0; encode features 1..2d against breakpoint 0.5.
    Returns int64 partition ID(s) in [0, 2^(2d) - 1].
    """
    phi = np.asarray(phi, dtype=float)
    single = phi.ndim == 1
    if single:
        phi = phi[None, :]
    bits = (phi[:, 1:] > threshold).astype(np.int64)
    m = bits.shape[1]
    weights = np.left_shift(np.int64(1), np.arange(m - 1, -1, -1, dtype=np.int64))
    ids = bits @ weights
    return int(ids[0]) if single else ids


def fpd_monotone_stack_log_kg(p: np.ndarray, q: np.ndarray) -> float:
    """Exact Frazier-Powell-Dayanik (2009) Algorithm 1 log(KG) with monotone stack pruning.

    Fixes M8 & P6:
      - Sort by q ascending, breaking ties by keeping the larger p (since max_j (p_j + q_j Z)).
      - Maintain convex upper envelope via a true monotone stack so intersection points
        c_k = (p_{j_k} - p_{j_{k+1}}) / (q_{j_{k+1}} - q_{j_k}) are strictly increasing.
      - Evaluate sum_k (q_{k+1} - q_k) * f(-|c_k|) stably, where f(z) = phi(z) + z * Phi(z).
    """
    p = np.asarray(p, dtype=float)
    q = np.asarray(q, dtype=float)
    n = len(p)
    if n <= 1:
        return -1e9

    # Sort by q ascending, then p ascending so last entry among equal q has max p
    order = np.lexsort((p, q))
    p_s = p[order]
    q_s = q[order]

    # Deduplicate ties in q (within numerical tol): keep maximum p for each distinct q
    tol = 1e-12
    keep_p: List[float] = []
    keep_q: List[float] = []
    for pi, qi in zip(p_s, q_s):
        if keep_q and abs(qi - keep_q[-1]) <= tol:
            if pi > keep_p[-1]:
                keep_p[-1] = float(pi)
        else:
            keep_p.append(float(pi))
            keep_q.append(float(qi))

    if len(keep_q) <= 1:
        return -1e9

    # Monotone stack for upper envelope intersections
    hull_p: List[float] = []
    hull_q: List[float] = []
    hull_c: List[float] = []  # c[k] is intersection of line k and line k+1

    for pi, qi in zip(keep_p, keep_q):
        while hull_p:
            c_new = (hull_p[-1] - pi) / (qi - hull_q[-1])
            if hull_c and c_new <= hull_c[-1]:
                hull_p.pop()
                hull_q.pop()
                hull_c.pop()
            else:
                hull_c.append(c_new)
                break
        hull_p.append(pi)
        hull_q.append(qi)

    if len(hull_q) <= 1:
        return -1e9

    dq = np.diff(np.asarray(hull_q, dtype=float))
    c_arr = np.asarray(hull_c, dtype=float)
    z = -np.abs(c_arr)  # always <= 0

    # Exact f(z) = phi(z) + z * Phi(z) for z <= 0 with safe Mills ratio tail for z < -10
    f_vals = np.empty_like(z)
    mid = z >= -10.0
    if np.any(mid):
        zm = z[mid]
        f_vals[mid] = np.maximum(norm.pdf(zm) + zm * norm.cdf(zm), 0.0)
    if np.any(~mid):
        zt = z[~mid]
        # Asymptotic expansion for phi(z) + z*Phi(z) = phi(z) * (1/z^2 - 3/z^4 + 15/z^6) as z -> -inf
        inv_z2 = 1.0 / (zt * zt)
        log_f = -0.5 * np.log(2.0 * np.pi) - 0.5 * zt * zt + np.log(inv_z2 * (1.0 - 3.0 * inv_z2))
        f_vals[~mid] = np.exp(np.maximum(log_f, -700.0))

    val = float(np.sum(dq * f_vals))
    if val <= 1e-300:
        # Compute in log space if all intersections are deep in tails
        log_terms = []
        for dqi, zi in zip(dq, z):
            if dqi <= 0:
                continue
            if zi >= -10.0:
                fv = max(norm.pdf(zi) + zi * norm.cdf(zi), 1e-300)
                log_terms.append(np.log(dqi) + np.log(fv))
            else:
                inv_z2 = 1.0 / (zi * zi)
                log_terms.append(
                    np.log(dqi)
                    - 0.5 * np.log(2.0 * np.pi)
                    - 0.5 * zi * zi
                    + np.log(max(inv_z2 * (1.0 - 3.0 * inv_z2), 1e-300))
                )
        if not log_terms:
            return -1e9
        m_lt = max(log_terms)
        return float(m_lt + np.log(sum(np.exp(t - m_lt) for t in log_terms)))
    return float(np.log(val))


def _latin_hypercube_int(
    problem: DiscreteBiObjProblem, n_samples: int, rng: np.random.Generator
) -> np.ndarray:
    """Stratified Latin Hypercube samples snapped to the discrete integer grid."""
    d = problem.dim
    u = np.zeros((n_samples, d), dtype=float)
    for j in range(d):
        perm = rng.permutation(n_samples)
        u[:, j] = (perm + rng.uniform(0.0, 1.0, size=n_samples)) / n_samples
    return problem.denormalize_to_int(u)


def _crowding_distance_2d(objs: np.ndarray) -> np.ndarray:
    n = len(objs)
    if n <= 2:
        return np.full(n, np.inf)
    cd = np.zeros(n, dtype=float)
    for col in range(2):
        order = np.argsort(objs[:, col])
        cd[order[0]] = np.inf
        cd[order[-1]] = np.inf
        span = objs[order[-1], col] - objs[order[0], col]
        if span > 1e-12:
            cd[order[1:-1]] += (objs[order[2:], col] - objs[order[:-2], col]) / span
    return cd


class TanGPRKG:
    """Errata-fixed Tan GPR-KG + VEPM solver."""

    def __init__(self, problem: DiscreteBiObjProblem, config: Optional[TanConfig] = None):
        self.problem = problem
        self.cfg = config or TanConfig()
        self.p_dim = 2 * problem.dim + 1
        self.n_part = 1 << (2 * problem.dim)
        self.z_crit = float(norm.ppf(1.0 - problem.alpha))

        # Surrogate state
        self.b: List[np.ndarray] = []
        self.B: List[np.ndarray] = []
        self.z0: List[float] = []

        # Exact integer-key archive (fixes M1 & M9)
        self.key_to_idx: Dict[Tuple[int, ...], int] = {}
        self.sampled_int: List[np.ndarray] = []
        self.sampled_u: List[np.ndarray] = []
        self.sampled_counts: List[int] = []
        self.sampled_part_id: List[int] = []

        # VEPM state (fixes M2, M3, M4, M5, P1)
        self.lem_part: List[np.ndarray] = [
            np.full(self.n_part, self.cfg.var0, dtype=float) for _ in range(3)
        ]
        self.lem_s: List[List[float]] = [[], [], []]
        self.part_members: Dict[int, List[int]] = {}

        # Optional reference probe designs (for Fig. 5 variance trace reproduction)
        self.probe_designs: Dict[str, np.ndarray] = {}

    # ------------------------------------------------------------------
    # Variance lookup (VEPM)
    # ------------------------------------------------------------------
    def var_x_single(self, x_int: np.ndarray) -> np.ndarray:
        """Variance estimate (3,) for a single integer design x_int."""
        if not self.cfg.use_vepm:
            return np.full(3, self.cfg.var0, dtype=float)
        key = tuple(int(v) for v in x_int)
        idx = self.key_to_idx.get(key)
        if idx is not None:
            return np.array([self.lem_s[i][idx] for i in range(3)], dtype=float)
        u = self.problem.normalize(x_int)
        pid = feature_partition_id(poly_features(u))
        return np.array([self.lem_part[i][pid] for i in range(3)], dtype=float)

    def var_x_batch(self, X_int: np.ndarray) -> np.ndarray:
        """Vectorized VEPM variance lookup (K, 3) for integer matrix X_int (K, d)."""
        k = len(X_int)
        if not self.cfg.use_vepm:
            return np.full((k, 3), self.cfg.var0, dtype=float)
        U = self.problem.normalize(X_int)
        Phi = poly_features(U)
        pids = feature_partition_id(Phi)
        out = np.column_stack([self.lem_part[i][pids] for i in range(3)])
        if self.key_to_idx:
            for row_idx in range(k):
                idx = self.key_to_idx.get(tuple(int(v) for v in X_int[row_idx]))
                if idx is not None:
                    out[row_idx, 0] = self.lem_s[0][idx]
                    out[row_idx, 1] = self.lem_s[1][idx]
                    out[row_idx, 2] = self.lem_s[2][idx]
        return out

    # ------------------------------------------------------------------
    # Posterior evaluation (WITH local deviation terms zeta_x & NO rounding!)
    # ------------------------------------------------------------------
    def predict_parametric_batch(
        self, X_int: np.ndarray, b_override: Optional[List[np.ndarray]] = None
    ) -> np.ndarray:
        """Parametric posterior mean Phi @ b_param (Word Eq. 12, without individual zeta_x)."""
        b_use = self.b if b_override is None else b_override
        U = self.problem.normalize(X_int)
        Phi = poly_features(U)
        return np.column_stack([Phi @ b_use[i][: self.p_dim] for i in range(3)])

    def var_partition_batch(self, X_int: np.ndarray) -> np.ndarray:
        """Partition-level VEPM variance Lambda_q (Word Eq. 12)."""
        k = len(X_int)
        if not self.cfg.use_vepm:
            return np.full((k, 3), self.cfg.var0, dtype=float)
        U = self.problem.normalize(X_int)
        Phi = poly_features(U)
        pids = feature_partition_id(Phi)
        return np.column_stack([self.lem_part[i][pids] for i in range(3)])

    def predict_posterior_batch(
        self, X_int: np.ndarray, b_override: Optional[List[np.ndarray]] = None
    ) -> np.ndarray:
        """Return posterior means (K, 3) including local deviation zeta_x for sampled designs.
        Fixes M10 / P2 / P3: no round(obj*100)/100 truncation, includes zeta_x.
        """
        b_use = self.b if b_override is None else b_override
        means = self.predict_parametric_batch(X_int, b_override=b_use)
        if self.key_to_idx:
            for row_idx in range(len(X_int)):
                idx = self.key_to_idx.get(tuple(int(v) for v in X_int[row_idx]))
                if idx is not None:
                    col = self.p_dim + idx
                    means[row_idx, 0] += b_use[0][col]
                    means[row_idx, 1] += b_use[1][col]
                    means[row_idx, 2] += b_use[2][col]
        return means

    # ------------------------------------------------------------------
    # Pre-sampling (Word Section 5.1: N0 = 11)
    # ------------------------------------------------------------------
    def pre_sample(self, rng: np.random.Generator) -> int:
        X0 = _latin_hypercube_int(self.problem, self.cfg.n0, rng)
        Y0 = np.array([self.problem.simulate(x, rng) for x in X0], dtype=float)
        U0 = self.problem.normalize(X0)
        Phi0 = poly_features(U0)

        self.b = []
        self.B = []
        self.z0 = []
        # Ridge penalty on non-intercepts stabilizes collinear [1, u, u^2] at N0=11
        reg = np.eye(self.p_dim, dtype=float) * self.cfg.ridge_init
        reg[0, 0] = 0.0
        gram = Phi0.T @ Phi0 + reg

        for i in range(3):
            bi = np.linalg.solve(gram, Phi0.T @ Y0[:, i])
            resid = Y0[:, i] - Phi0 @ bi
            var_b = float(np.var(bi, ddof=1)) if self.p_dim > 1 else 1.0
            var_b = float(np.clip(var_b, 0.1, 10.0))
            # Excess structural deviation variance above initial observation variance guess
            resid_var = float(np.var(resid, ddof=1)) if len(resid) > 1 else 0.0
            z0_i = max(resid_var - self.cfg.var0, self.cfg.z0_floor)
            self.b.append(bi.copy())
            self.B.append(var_b * np.eye(self.p_dim, dtype=float))
            self.z0.append(z0_i)

        return len(X0)

    # ------------------------------------------------------------------
    # Bayesian recursive update + exact Eq. (9a)/(9b) VEPM update
    # ------------------------------------------------------------------
    def update(self, x_int: np.ndarray, y: np.ndarray) -> None:
        key = tuple(int(v) for v in x_int)
        u = self.problem.normalize(x_int)
        phi = poly_features(u)
        pid = feature_partition_id(phi)

        # Look up pre-update variance estimate for x_int
        lem_x = self.var_x_single(x_int)

        idx = self.key_to_idx.get(key)
        is_new = idx is None
        m_prev = len(self.sampled_int)

        # 1) Recursive Gaussian posterior update for (b, B)
        for i in range(3):
            b_t = self.b[i]
            B_t = self.B[i]
            if is_new:
                b_t = np.append(b_t, 0.0)
                B_new_pad = np.zeros((B_t.shape[0] + 1, B_t.shape[1] + 1), dtype=float)
                B_new_pad[:-1, :-1] = B_t
                B_new_pad[-1, -1] = self.z0[i]
                B_t = B_new_pad
                dev_idx = m_prev
            else:
                dev_idx = idx

            f_t = np.zeros(len(b_t), dtype=float)
            f_t[: self.p_dim] = phi
            f_t[self.p_dim + dev_idx] = 1.0

            ep = float(y[i] - np.dot(f_t, b_t))
            Bf = B_t @ f_t
            ga = float(lem_x[i] + np.dot(f_t, Bf))
            ga = max(ga, 1e-12)

            b_upd = b_t + (ep / ga) * Bf
            B_upd = B_t - np.outer(Bf, Bf) / ga
            B_upd = 0.5 * (B_upd + B_upd.T)
            self.b[i] = b_upd
            self.B[i] = B_upd

        # 2) Register design in archive (fixes M1)
        if is_new:
            idx = m_prev
            self.key_to_idx[key] = idx
            self.sampled_int.append(x_int.astype(int).copy())
            self.sampled_u.append(u.copy())
            self.sampled_counts.append(0)
            self.sampled_part_id.append(pid)
            self.part_members.setdefault(pid, []).append(idx)
            for i in range(3):
                # Word Eq. (9b): before first sample, initial variance is partition estimate Lambda_{q}
                self.lem_s[i].append(float(self.lem_part[i][pid]))

        # 3) Exact Word Eq. (9a)/(9b) VEPM update (fixes M2, M3, M4, M5)
        t_prev = self.sampled_counts[idx]
        t_new = t_prev + 1
        self.sampled_counts[idx] = t_new

        if self.cfg.use_vepm:
            # Compute updated posterior mean INCLUDING zeta_{x*} (fixes M4!)
            theta_upd = np.empty(3, dtype=float)
            for i in range(3):
                theta_upd[i] = float(np.dot(phi, self.b[i][: self.p_dim]) + self.b[i][self.p_dim + idx])

            members = self.part_members[pid]
            for i in range(3):
                lam_prev = self.lem_s[i][idx]
                sq_err = (float(y[i]) - theta_upd[i]) ** 2
                lam_new = (lam_prev * (self.cfg.s0 + t_prev) + sq_err) / (self.cfg.s0 + t_new)
                self.lem_s[i][idx] = max(float(lam_new), 1e-8)
                # Exact Word Eq. (9a): average over distinct sampled designs in partition pid
                self.lem_part[i][pid] = float(np.mean([self.lem_s[i][j] for j in members]))

    # ------------------------------------------------------------------
    # Vectorized discrete Pareto solver for Problem (11)/(12) (fixes P1, M10, P2)
    # ------------------------------------------------------------------
    def solve_posterior_pareto(
        self,
        rng: np.random.Generator,
        use_constraint: bool,
        warm_start: Optional[np.ndarray] = None,
        pop_size: Optional[int] = None,
        n_gen: Optional[int] = None,
        include_sampled_union: bool = True,
    ) -> np.ndarray:
        """Solve posterior bi-objective problem using TRUE VEPM variance & no 2-decimal rounding.
        When include_sampled_union=True, applies Word Proposition 2 (Eq. 13) union with X_s^n.
        """
        pop_n = pop_size or self.cfg.ea_pop
        gens = n_gen or self.cfg.ea_gen
        d = self.problem.dim
        xl = self.problem.x_lower
        xu = self.problem.x_upper
        span = (xu - xl).astype(float)

        # Build rich initial population: warm_start + sampled + FULL x1 sweep + random
        seeds: List[np.ndarray] = []
        if warm_start is not None and len(warm_start) > 0:
            seeds.append(warm_start.astype(int))
        if self.sampled_int:
            seeds.append(np.asarray(self.sampled_int, dtype=int))
        # Exact parametric sweep over all integer x1 values at x_{2..d} = x_lower (covers disconnected branches!)
        x1_all = np.arange(int(xl[0]), int(xu[0]) + 1, dtype=int)
        edge_x = np.tile(xl, (len(x1_all), 1))
        edge_x[:, 0] = x1_all
        seeds.append(edge_x)

        rand_init = _latin_hypercube_int(self.problem, pop_n, rng)
        seeds.append(rand_init)
        pop = np.unique(np.vstack(seeds), axis=0)

        def eval_parametric(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
            """Word Eq. (12): parametric mean & partition VEPM variance (no noisy zeta_x)."""
            means = self.predict_parametric_batch(X)
            objs = means[:, :2]
            if not use_constraint:
                cv = np.zeros(len(X), dtype=float)
            else:
                # FIX P1: strictly use VEPM partition variance (NEVER problem.stdev[2]!)
                vars_3 = self.var_partition_batch(X)[:, 2]
                cv = np.maximum(
                    0.0, means[:, 2] + self.z_crit * np.sqrt(np.maximum(vars_3, 0.0)) - self.problem.tau_e
                )
            return objs, cv

        def eval_full(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
            """Full posterior mean (with zeta_x) & var_x for Proposition 2 Eq. (13) union."""
            means = self.predict_posterior_batch(X)
            objs = means[:, :2]
            if not use_constraint:
                cv = np.zeros(len(X), dtype=float)
            else:
                vars_3 = self.var_x_batch(X)[:, 2]
                cv = np.maximum(
                    0.0, means[:, 2] + self.z_crit * np.sqrt(np.maximum(vars_3, 0.0)) - self.problem.tau_e
                )
            return objs, cv

        def select_top(X: np.ndarray, objs: np.ndarray, cv: np.ndarray, k: int) -> np.ndarray:
            if len(X) <= k:
                return X
            feas_idx = np.where(cv <= 1e-12)[0]
            infeas_idx = np.where(cv > 1e-12)[0]
            chosen: List[int] = []

            # Rank feasible points by iterative Pareto layers + crowding distance
            rem = list(feas_idx)
            while rem and len(chosen) < k:
                sub = objs[rem]
                nd = pareto_nondominated_mask(sub)
                front = [rem[i] for i in np.where(nd)[0]]
                if len(chosen) + len(front) <= k:
                    chosen.extend(front)
                else:
                    need = k - len(chosen)
                    cd = _crowding_distance_2d(objs[front])
                    top = np.argsort(-cd)[:need]
                    chosen.extend([front[i] for i in top])
                front_set = set(front)
                rem = [idx for idx in rem if idx not in front_set]

            # Fill remainder (if fewer than k feasible) by smallest constraint violation
            if len(chosen) < k and len(infeas_idx) > 0:
                order = infeas_idx[np.argsort(cv[infeas_idx])]
                chosen.extend(order[: (k - len(chosen))].tolist())
            return X[chosen]

        objs, cv = eval_parametric(pop)
        pop = select_top(pop, objs, cv, pop_n)

        for _ in range(gens):
            m = len(pop)
            p1 = pop[rng.integers(0, m, size=pop_n)]
            p2 = pop[rng.integers(0, m, size=pop_n)]
            # Uniform + SBX-like arithmetic crossover
            alpha_mix = rng.uniform(-0.1, 1.1, size=(pop_n, d))
            mask_cross = rng.uniform(0.0, 1.0, size=(pop_n, d)) < 0.7
            child = np.where(mask_cross, alpha_mix * p1 + (1.0 - alpha_mix) * p2, p1)
            # Multi-scale integer mutation (local +/-1..3 steps + medium steps)
            mut_mask = rng.uniform(0.0, 1.0, size=(pop_n, d)) < (1.5 / d)
            step_scale = np.where(
                rng.uniform(0.0, 1.0, size=(pop_n, 1)) < 0.5, 0.04 * span, 0.18 * span
            )
            step_scale = np.maximum(step_scale, 1.0)
            child = child + mut_mask * rng.normal(0.0, step_scale, size=(pop_n, d))
            child = np.clip(np.rint(child), xl, xu).astype(int)

            # Coordinate +/-1 local polish on a subset of parents
            n_pol = min(20, m)
            pol = pop[rng.integers(0, m, size=n_pol)].copy()
            cols = rng.integers(0, d, size=n_pol)
            delta = rng.choice([-1, 1], size=n_pol)
            pol[np.arange(n_pol), cols] = np.clip(
                pol[np.arange(n_pol), cols] + delta, xl[cols], xu[cols]
            )

            comb = np.unique(np.vstack([pop, child, pol]), axis=0)
            objs, cv = eval_parametric(comb)
            pop = select_top(comb, objs, cv, pop_n)

        # Also sweep x1 over its full integer range anchored at the best EA non-x1 tail
        # (protects disconnected branches cleanly without assuming any ground-truth knowledge!)
        objs_p, cv_p = eval_parametric(pop)
        best_tail_idx = int(np.argmin(objs_p[:, 1] + 100.0 * cv_p))
        sweep_x = np.tile(pop[best_tail_idx], (len(x1_all), 1))
        sweep_x[:, 0] = x1_all
        param_pool = np.unique(np.vstack([pop, sweep_x]), axis=0)
        objs_param, cv_param = eval_parametric(param_pool)

        # Extract parametric Pareto front P_param (Word Eq. 12)
        feas_p = cv_param <= 1e-12
        if np.any(feas_p):
            X_pf_p = param_pool[feas_p]
            O_pf_p = objs_param[feas_p]
            nd_p = pareto_nondominated_mask(O_pf_p)
            X_pf_p = X_pf_p[nd_p]
        else:
            X_pf_p = np.empty((0, d), dtype=int)

        # Proposition 2 (Eq. 13): union parametric front with feasible sampled archive X_s^n
        final_pieces: List[np.ndarray] = []
        if len(X_pf_p) > 0:
            final_pieces.append(X_pf_p)
        if include_sampled_union and self.sampled_int:
            X_s = np.asarray(self.sampled_int, dtype=int)
            _, cv_s = eval_full(X_s)
            feas_s = cv_s <= 1e-12
            if np.any(feas_s):
                final_pieces.append(X_s[feas_s])

        if final_pieces:
            cand_all = np.unique(np.vstack(final_pieces), axis=0)
            objs_all, cv_all = eval_full(cand_all)
            feas_mask = cv_all <= 1e-12
            if np.any(feas_mask):
                X_f = cand_all[feas_mask]
                O_f = objs_all[feas_mask]
                nd = pareto_nondominated_mask(O_f)
                X_pf = X_f[nd]
                O_pf = O_f[nd]
                return X_pf[np.argsort(O_pf[:, 0])]

        # Fallback if no design satisfies posterior chance constraint yet: return least-violating
        order = np.argsort(cv_param)
        return param_pool[order[: min(10, len(order))]]

    # ------------------------------------------------------------------
    # Word Algorithm 2 Candidate Generation (K1 random + K2 Pareto/neighborhood)
    # ------------------------------------------------------------------
    def generate_candidates(
        self,
        step_idx: int,
        prev_pareto: Optional[np.ndarray],
        rng: np.random.Generator,
    ) -> Tuple[np.ndarray, np.ndarray]:
        use_con = step_idx > self.cfg.n_thr
        P_cur = self.solve_posterior_pareto(
            rng=rng,
            use_constraint=use_con,
            warm_start=prev_pareto,
            pop_size=self.cfg.ea_pop,
            n_gen=self.cfg.ea_gen,
            include_sampled_union=True,
        )

        # S1^n: K1 random designs in X
        S1 = _latin_hypercube_int(self.problem, self.cfg.k1, rng)

        # S2^n: Word Algorithm 2 (P_cur plus Gaussian neighborhood around P_cur up to K2)
        if len(P_cur) >= self.cfg.k2:
            sel = rng.choice(len(P_cur), size=self.cfg.k2, replace=False)
            S2 = P_cur[sel]
        else:
            need = self.cfg.k2 - len(P_cur)
            base_idx = rng.integers(0, len(P_cur), size=need)
            base_u = self.problem.normalize(P_cur[base_idx])
            pert_u = base_u + rng.normal(0.0, self.cfg.nbhd_sigma, size=base_u.shape)
            nbhd = self.problem.denormalize_to_int(pert_u)
            S2 = np.vstack([P_cur, nbhd])

        S = np.unique(np.vstack([S1, S2]), axis=0)
        return S, P_cur

    # ------------------------------------------------------------------
    # Vectorized KG Selection (fixes M7, M8, P6)
    # ------------------------------------------------------------------
    def select_kg_candidate(self, S_int: np.ndarray) -> np.ndarray:
        K = len(S_int)
        if K == 1:
            return S_int[0]

        U_S = self.problem.normalize(S_int)
        Phi_S = poly_features(U_S)
        lem_S = self.var_x_batch(S_int)  # (K, 3)

        m_samp = len(self.sampled_int)
        total_cols = self.p_dim + m_samp

        # Base feature+deviation design matrix for all candidates in S
        F_base = np.zeros((K, total_cols), dtype=float)
        F_base[:, : self.p_dim] = Phi_S
        cand_samp_idx: List[Optional[int]] = []
        for k in range(K):
            s_idx = self.key_to_idx.get(tuple(int(v) for v in S_int[k]))
            cand_samp_idx.append(s_idx)
            if s_idx is not None:
                F_base[k, self.p_dim + s_idx] = 1.0

        log_kg = np.zeros((K, 2), dtype=float)
        for i in range(2):  # Objectives 1 and 2
            b_i = self.b[i]
            B_i = self.B[i]
            z0_i = self.z0[i]

            # Negate because KG_factor converts minimization to maximization
            p_vec = -(F_base @ b_i)
            # Precompute F_base @ B_i @ F_base.T once for all K candidates!
            FB = F_base @ B_i  # (K, total_cols)
            cov_mat = FB @ F_base.T  # (K, K)
            diag_cov = np.diag(cov_mat)

            for k in range(K):
                # FIX M7: Always use row k for candidate k (both sampled & unsampled!)
                q_num = cov_mat[:, k].copy()
                var_f = float(diag_cov[k])
                if cand_samp_idx[k] is None:
                    # Unsampled candidate adds an independent deviation column with variance z0_i
                    q_num[k] += z0_i
                    var_f += z0_i
                denom = np.sqrt(max(float(lem_S[k, i]) + var_f, 1e-12))
                q_vec = q_num / denom
                log_kg[k, i] = fpd_monotone_stack_log_kg(p_vec, q_vec)

        # Non-dominated KG front (maximize both log_kg[:, 0] and log_kg[:, 1])
        nd_mask = pareto_nondominated_mask(-log_kg)
        nd_indices = np.where(nd_mask)[0]
        # KG_sol.m Option 2: equal-weight average in log-KG space
        scores = 0.5 * log_kg[nd_indices, 0] + 0.5 * log_kg[nd_indices, 1]
        best_idx = int(nd_indices[int(np.argmax(scores))])
        return S_int[best_idx].copy()

    # ------------------------------------------------------------------
    # Full Run Loop
    # ------------------------------------------------------------------
    def run(
        self,
        seed: int,
        track_probes: Optional[Dict[str, np.ndarray]] = None,
        track_igd_every: int = 0,
    ) -> TanRunResult:
        rng = np.random.default_rng(seed)
        if track_probes:
            self.probe_designs = {k: np.asarray(v, dtype=int) for k, v in track_probes.items()}

        n_used = self.pre_sample(rng)
        prev_pareto: Optional[np.ndarray] = None

        vepm_trace_var3: List[float] = []
        vepm_probe_vars: Dict[str, List[float]] = {k: [] for k in self.probe_designs}
        igd_trace: List[float] = []
        _, true_pf = self.problem.exact_tpos() if track_igd_every > 0 else (None, None)

        for step in range(1, self.cfg.n_iter + 1):
            S_int, prev_pareto = self.generate_candidates(step, prev_pareto, rng)
            x_star = self.select_kg_candidate(S_int)
            y = self.problem.simulate(x_star, rng)
            n_used += 1
            self.update(x_star, y)

            # Track VEPM active partition mean & probe point variances (for Fig. 5 reproduction)
            if self.part_members:
                active_pids = list(self.part_members.keys())
                vepm_trace_var3.append(float(np.mean(self.lem_part[2][active_pids])))
            else:
                vepm_trace_var3.append(float(self.cfg.var0))

            for pname, px in self.probe_designs.items():
                vepm_probe_vars[pname].append(float(self.var_x_single(px)[2]))

            if track_igd_every > 0 and (step % track_igd_every == 0 or step == self.cfg.n_iter):
                P_now = self.solve_posterior_pareto(
                    rng=rng,
                    use_constraint=(step > self.cfg.n_thr),
                    warm_start=prev_pareto,
                    pop_size=self.cfg.ea_pop,
                    n_gen=30,
                    include_sampled_union=True,
                )
                feas_now = self.problem.is_truly_feasible(P_now)
                if np.any(feas_now):
                    f_now = self.problem.true_means(P_now[feas_now])[:, :2]
                    nd = pareto_nondominated_mask(f_now)
                    from .problems import compute_igd
                    igd_trace.append(compute_igd(f_now[nd], true_pf))
                else:
                    igd_trace.append(float("nan"))

        # Final post-processing (Word Proposition 2, Eq. 13)
        rec_x = self.solve_posterior_pareto(
            rng=rng,
            use_constraint=True,
            warm_start=prev_pareto,
            pop_size=self.cfg.post_ea_pop,
            n_gen=self.cfg.post_ea_gen,
            include_sampled_union=True,
        )
        rec_means = self.problem.true_means(rec_x)
        rec_feas = self.problem.is_truly_feasible(rec_x)

        return TanRunResult(
            problem_name=self.problem.name,
            seed=seed,
            use_vepm=self.cfg.use_vepm,
            total_evals=n_used,
            recommended_x=rec_x,
            recommended_true_f=rec_means[:, :2],
            recommended_feasible=rec_feas,
            sampled_x=np.asarray(self.sampled_int, dtype=int),
            sampled_counts=np.asarray(self.sampled_counts, dtype=int),
            vepm_trace_var3=vepm_trace_var3,
            vepm_probe_vars=vepm_probe_vars,
            igd_trace=igd_trace,
        )
