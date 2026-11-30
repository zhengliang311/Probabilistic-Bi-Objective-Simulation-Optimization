"""
Exact discrete stochastic bi-objective chance-constrained test problems from
Tan's original manuscript (Draft_1017-Bao.docx, Section 5.1 & Appendix B) and
Multiobj-KG_Tan/sim_func.m, including the forensic correction of RZDT5 from Fig. 1(c).

All three problems have:
  - Minimize E[g_1(x, xi)] and E[g_2(x, xi)]
  - Subject to Pr(g_3(x, xi) <= tau_e) >= 1 - alpha   (alpha = 0.05)
  - Independent additive white Gaussian noise xi_i ~ N(0, 0.05^2), i = 1, 2, 3.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import numpy as np
from scipy.stats import norm


Z_095 = float(norm.ppf(0.95))  # 1.6448536269514722


@dataclass(frozen=True)
class DiscreteBiObjProblem:
    name: str
    dim: int
    x_lower: np.ndarray  # integer lower bounds, shape (d,)
    x_upper: np.ndarray  # integer upper bounds, shape (d,)
    tau_e: float
    alpha: float
    stdev: np.ndarray  # true noise std for (f1, f2, g3), shape (3,)
    hv_ref: Tuple[float, float]
    word_table1_igd: float | None
    word_table1_tpos: int | None
    notes: str

    def normalize(self, x_int: np.ndarray) -> np.ndarray:
        """Map integer decision vector(s) x_int in [x_L, x_U] to u in [0, 1]^d."""
        return (np.asarray(x_int, dtype=float) - self.x_lower) / (self.x_upper - self.x_lower)

    def denormalize_to_int(self, u: np.ndarray) -> np.ndarray:
        """Map normalized u in [0, 1]^d to rounded & clipped integer grid coordinates."""
        u_clip = np.clip(np.asarray(u, dtype=float), 0.0, 1.0)
        x_int = np.rint(self.x_lower + u_clip * (self.x_upper - self.x_lower)).astype(int)
        return np.clip(x_int, self.x_lower.astype(int), self.x_upper.astype(int))

    def snap_normalized(self, u: np.ndarray) -> np.ndarray:
        """Snap arbitrary u in [0, 1]^d to exact normalized discrete grid values."""
        return self.normalize(self.denormalize_to_int(u))

    def true_means(self, x_int: np.ndarray) -> np.ndarray:
        """Evaluate noise-free (mu1, mu2, mu3) for integer vector(s) x_int.
        Accepts shape (d,) -> returns (3,), or shape (K, d) -> returns (K, 3).
        """
        x = np.asarray(x_int, dtype=float)
        single = x.ndim == 1
        if single:
            x = x[None, :]

        if self.name == "RZDT1":
            u = x / 100.0
            f1 = u[:, 0]
            g = 1.0 + (9.0 / (self.dim - 1)) * np.sum(u[:, 1:], axis=1)
            f2 = g * (1.0 - np.sqrt(np.clip(f1 / g, 0.0, None)))
            f3 = -((u[:, 0] - 0.5) ** 2) + 0.04
        elif self.name == "RZDT2":
            u = x / 100.0
            f1 = u[:, 0]
            g = 1.0 + (9.0 / (self.dim - 1)) * np.sum(u[:, 1:], axis=1)
            f2 = g * (1.0 - (f1 / g) ** 2)
            f3 = -((u[:, 0] - 0.5) ** 2) + 0.04
        elif self.name in ("RZDT5_fig1c", "RZDT5_fig1c_tau004"):
            # Verified pixel-by-pixel from Draft_1017-Bao.docx Fig. 1(c) (image3.jpeg):
            # f1 in [0, 0.40] (13 red circles, step 1/30), f2(0,0)=1.0, f2(12,0)=1/1.4=0.7143,
            # vertical green stars at f1=0 lie on 1.0, 1.2, 1.4, ..., 5.0 (step 0.2 = 1/5).
            f1 = x[:, 0] / 30.0
            f2 = (1.0 + np.sum(x[:, 1:] / 5.0, axis=1)) / (1.0 + x[:, 0] / 30.0)
            f3 = x[:, 0] / 30.0 - 0.5
        elif self.name == "RZDT5_appB_typo":
            # Literal Appendix B formula containing the manuscript typo (singular 4/(x1+1) at x1=0)
            f1 = x[:, 0] / 30.0
            f2 = np.sum(x[:, 1:] / 5.0 + 1.0, axis=1) / (x[:, 0] + 1.0)
            f3 = x[:, 0] / 30.0 - 0.5
        else:
            raise ValueError(f"Unknown problem: {self.name}")

        out = np.column_stack([f1, f2, f3])
        return out[0] if single else out

    def simulate(self, x_int: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        """One noisy simulation call y = mu(x) + N(0, diag(stdev^2))."""
        mu = self.true_means(x_int)
        noise = rng.normal(loc=0.0, scale=self.stdev, size=mu.shape)
        return mu + noise

    def true_violation_prob(self, x_int: np.ndarray) -> np.ndarray:
        """Exact Pr(g_3(x, xi) > tau_e) under Gaussian noise."""
        mu = self.true_means(x_int)
        mu3 = mu[..., 2]
        return norm.sf(self.tau_e, loc=mu3, scale=self.stdev[2])

    def is_truly_feasible(self, x_int: np.ndarray) -> np.ndarray:
        """Exact chance constraint feasibility: mu3(x) + z_{1-alpha} * sigma3 <= tau_e."""
        mu = self.true_means(x_int)
        mu3 = mu[..., 2]
        z_crit = norm.ppf(1.0 - self.alpha)
        return (mu3 + z_crit * self.stdev[2]) <= self.tau_e + 1e-12

    def exact_tpos(self) -> Tuple[np.ndarray, np.ndarray]:
        """Return exact discrete True Pareto Optimal Set (X_tpos, F_tpos).

        For all three RZDT problems, every Pareto-optimal solution strictly has
        x_2 = ... = x_d = 0 (since f2 strictly increases in x_{2..d} while f1, f3
        depend only on x_1). Thus exact enumeration over x_1 is provably exact.
        """
        x1_vals = np.arange(int(self.x_lower[0]), int(self.x_upper[0]) + 1, dtype=int)
        X_cand = np.zeros((len(x1_vals), self.dim), dtype=int)
        X_cand[:, 0] = x1_vals
        feas = self.is_truly_feasible(X_cand)
        X_feas = X_cand[feas]
        F_feas = self.true_means(X_feas)[:, :2]
        nd_mask = pareto_nondominated_mask(F_feas)
        X_pf = X_feas[nd_mask]
        F_pf = F_feas[nd_mask]
        order = np.argsort(F_pf[:, 0])
        return X_pf[order], F_pf[order]


def pareto_nondominated_mask(objs: np.ndarray, tol: float = 1e-12) -> np.ndarray:
    """Exact O(n log n) non-dominated mask for 2D minimization (handles ties/duplicates)."""
    objs = np.asarray(objs, dtype=float)
    n = len(objs)
    if n == 0:
        return np.zeros(0, dtype=bool)
    if objs.shape[1] == 2:
        order = np.lexsort((objs[:, 1], objs[:, 0]))
        mask = np.zeros(n, dtype=bool)
        min_f2_strict = np.inf
        curr_f1 = -np.inf
        min_f2_curr = np.inf
        for idx in order:
            f1 = objs[idx, 0]
            f2 = objs[idx, 1]
            if f1 > curr_f1 + tol:
                if min_f2_curr < min_f2_strict:
                    min_f2_strict = min_f2_curr
                curr_f1 = f1
                min_f2_curr = f2
            if f2 < min_f2_strict - tol and f2 <= min_f2_curr + tol:
                mask[idx] = True
                if f2 < min_f2_curr:
                    min_f2_curr = f2
        return mask

    mask = np.ones(n, dtype=bool)
    for i in range(n):
        if not mask[i]:
            continue
        le = np.all(objs <= objs[i] + tol, axis=1)
        lt = np.any(objs < objs[i] - tol, axis=1)
        dominators = le & lt
        dominators[i] = False
        if np.any(dominators):
            mask[i] = False
    return mask


def compute_igd(pred_front: np.ndarray, true_front: np.ndarray) -> float:
    """Inverted Generational Distance: mean_{z in true_front} min_{p in pred_front} ||z - p||_2."""
    if pred_front.size == 0 or true_front.size == 0:
        return float("inf")
    diffs = true_front[:, None, :] - pred_front[None, :, :]
    dists = np.linalg.norm(diffs, axis=2)
    return float(np.mean(np.min(dists, axis=1)))


def compute_gd(pred_front: np.ndarray, true_front: np.ndarray) -> float:
    """Generational Distance: mean_{p in pred_front} min_{z in true_front} ||p - z||_2."""
    if pred_front.size == 0 or true_front.size == 0:
        return float("inf")
    diffs = pred_front[:, None, :] - true_front[None, :, :]
    dists = np.linalg.norm(diffs, axis=2)
    return float(np.mean(np.min(dists, axis=1)))


def compute_hv_2d(front: np.ndarray, ref_point: Tuple[float, float]) -> float:
    """Exact 2D hypervolume dominated by `front` with respect to `ref_point` (minimization)."""
    if front.size == 0:
        return 0.0
    ref = np.asarray(ref_point, dtype=float)
    valid = np.all(front < ref, axis=1)
    pts = front[valid]
    if len(pts) == 0:
        return 0.0
    nd = pts[pareto_nondominated_mask(pts)]
    order = np.argsort(nd[:, 0])
    nd = nd[order]
    hv = 0.0
    prev_y = ref[1]
    for f1, f2 in nd:
        if f2 < prev_y:
            hv += (ref[0] - f1) * (prev_y - f2)
            prev_y = f2
    return float(hv)


def build_phase0_problems() -> dict[str, DiscreteBiObjProblem]:
    """Construct all Phase 0 verification problems."""
    return {
        "RZDT1": DiscreteBiObjProblem(
            name="RZDT1",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.full(5, 100, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            stdev=np.full(3, 0.05, dtype=float),
            hv_ref=(1.2, 1.5),
            word_table1_igd=0.055,
            word_table1_tpos=32,
            notes="Exact Word Appendix B & sim_func.m (tau_e=0 with +0.04 shift <=> tau_e=-0.04).",
        ),
        "RZDT2": DiscreteBiObjProblem(
            name="RZDT2",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.full(5, 100, dtype=int),
            tau_e=0.0,
            alpha=0.05,
            stdev=np.full(3, 0.05, dtype=float),
            hv_ref=(1.2, 1.5),
            word_table1_igd=0.103,
            word_table1_tpos=32,
            notes="Exact Word Appendix B & sim_func.m; disconnected front x1 in {0..15} U {85..100}.",
        ),
        "RZDT5_fig1c": DiscreteBiObjProblem(
            name="RZDT5_fig1c",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.array([30, 5, 5, 5, 5], dtype=int),
            tau_e=0.0,
            alpha=0.05,
            stdev=np.full(3, 0.05, dtype=float),
            hv_ref=(1.2, 1.5),
            word_table1_igd=0.005,
            word_table1_tpos=13,
            notes="Forensic true formula verified from Draft_1017-Bao.docx Fig. 1(c) (13 TPOS).",
        ),
        "RZDT5_fig1c_tau004": DiscreteBiObjProblem(
            name="RZDT5_fig1c_tau004",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.array([30, 5, 5, 5, 5], dtype=int),
            tau_e=-0.04,
            alpha=0.05,
            stdev=np.full(3, 0.05, dtype=float),
            hv_ref=(1.2, 1.5),
            word_table1_igd=0.005,
            word_table1_tpos=12,
            notes="Fig. 1(c) true formula with tau_e=-0.04 matching Word Table 1 #TPOS=12.",
        ),
        "RZDT5_appB_typo": DiscreteBiObjProblem(
            name="RZDT5_appB_typo",
            dim=5,
            x_lower=np.zeros(5, dtype=int),
            x_upper=np.array([30, 5, 5, 5, 5], dtype=int),
            tau_e=0.0,
            alpha=0.05,
            stdev=np.full(3, 0.05, dtype=float),
            hv_ref=(1.2, 5.0),
            word_table1_igd=None,
            word_table1_tpos=13,
            notes="Diagnostic control: literal Appendix B typo formula 4/(x1+1) copied by legacy code.",
        ),
    }
