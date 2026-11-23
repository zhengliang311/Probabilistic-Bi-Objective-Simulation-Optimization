"""
Complete Three-Stage S-HetMOO Optimizer (Structured Heteroscedastic Multi-Objective
Chance-Constrained Simulation Optimization) for finite budgets N in {300, 500, 800}.

Three-Stage Budget Architecture:
  - Stage 1 (~18-20% budget): Christoffel / D-optimal leverage anchor points x r0=3
    replications -> strictly zero-mean-contamination pure-error log-variance identification,
    homoscedastic null test, and initial sparse subspace compression.
  - Stage 2 (~68-70% budget): Compressed active-subspace discrete multi-trust-region
    Explore-Replicate sequential optimization (exact 2D box-decomposition EHVI x 7-point
    Gauss-Hermite dual-uncertainty P_feas vs Woodbury rank-1 grey-zone replication).
  - Stage 3 (~10-12% budget): Heteroscedastic OCBA-Feasibility finalist confirmation over
    at most q=8 predicted Pareto finalists, eliminating false acceptances without blowing
    the budget on 4,096 external binomial draws.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from benchmarks.synthetic_suite import HetDiscreteMOOProblem
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from .acquisition import DiscreteTrustRegionBank, select_next_explore_or_replicate
from .skeleton import StructuralSkeleton
from .surrogate import StructuredHetSurrogate


@dataclass
class SHetMOOConfig:
    total_budget: int = 500
    stage1_frac: float = 0.19          # ~96 evals (32 x 3) at N=500
    stage1_reps: int = 3               # r0 = 3 micro-replications per anchor
    stage3_frac: float = 0.12          # ~60 evals for finalist OCBA at N=500
    n_trust_regions: int = 4
    rescreen_every: int = 15           # re-screen sparse active support + GP MLL every 15 steps
    max_finalists: int = 8
    terminal_pfeas_thresh: float = 0.72  # conservative terminal admission threshold
    use_heteroscedastic: bool = True
    use_tail_calibration: bool = True
    allow_adaptive_replicate: bool = True
    use_stage3_ocba: bool = True
    use_structural_skeleton: bool = True
    oracle_variance: bool = False      # diagnostic upper-bound ablation only
    max_var_terms: int = 6
    max_mean_terms: int = 10
    max_subspace_dims: int = 8
    replicate_boost: float = 1.0
    global_explore_prob: float = 0.0   # optional epsilon-global safeguard for asymptotic Theorem 3(iii)


@dataclass
class SHetMOOResult:
    method_name: str
    problem_name: str
    seed: int
    total_budget: int
    total_evals: int
    wall_time_sec: float
    avg_decision_ms: float
    recommended_x: np.ndarray           # shape (Q, d)
    n_unique_designs: int
    n_stage1_evals: int
    n_stage2_new: int
    n_stage2_rep: int
    n_stage3_ocba: int
    calibrated_q: float
    shrinkage_rho3: float
    active_dims: List[int]
    surrogate: StructuredHetSurrogate = field(repr=False)


class SHetMOOOptimizer:
    def __init__(
        self,
        problem: HetDiscreteMOOProblem,
        config: Optional[SHetMOOConfig] = None,
        graph_adj: Optional[np.ndarray] = None,
        method_name: str = "S-HetMOO",
    ):
        self.problem = problem
        self.cfg = config or SHetMOOConfig()
        self.method_name = method_name

        domain_type = problem.domain_type if self.cfg.use_structural_skeleton else "box"
        self.skeleton = StructuralSkeleton(
            dim=problem.dim,
            x_lower=problem.x_lower,
            x_upper=problem.x_upper,
            domain_type=domain_type,
            graph_adj=graph_adj,
        )
        oracle_fn = problem.true_stds if self.cfg.oracle_variance else None
        self.surrogate = StructuredHetSurrogate(
            skeleton=self.skeleton,
            alpha=problem.alpha,
            use_heteroscedastic=self.cfg.use_heteroscedastic,
            use_tail_calibration=self.cfg.use_tail_calibration,
            oracle_std_fn=oracle_fn,
            max_var_terms=self.cfg.max_var_terms,
            max_mean_terms=self.cfg.max_mean_terms,
            max_subspace_dims=self.cfg.max_subspace_dims,
        )
        self.tr_bank = DiscreteTrustRegionBank(
            dim=problem.dim,
            x_lower=problem.x_lower,
            x_upper=problem.x_upper,
            n_regions=self.cfg.n_trust_regions,
        )

    def _select_finalists(self, tau_e: float, ref_point: Tuple[float, float]) -> List[int]:
        """Select up to max_finalists diverse predicted-Pareto designs for Stage-3 OCBA."""
        X_obs = self.surrogate._X_arr
        mu_obs, var_mu_obs, eta_obs, var_eta_obs = self.surrogate.predict_all(X_obs)
        log_p_feas = self.surrogate.predict_log_chance_feasibility(
            mu_obs[:, 2], var_mu_obs[:, 2], eta_obs[:, 2], var_eta_obs[:, 2], tau_e=tau_e
        )
        p_feas = np.clip(np.exp(np.clip(log_p_feas, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)
        # Candidate finalists: reasonably feasible (P_feas >= 0.40) and non-dominated (or near front)
        cand_mask = p_feas >= 0.40
        if not np.any(cand_mask):
            # Underflow-free fallback: top-q highest log P_feas designs
            order = np.argsort(-log_p_feas)
            return [int(i) for i in order[: self.cfg.max_finalists]]

        cand_idx = np.where(cand_mask)[0]
        F_cand = mu_obs[cand_idx, :2]
        nd_mask = pareto_nondominated_mask(F_cand)
        nd_idx = cand_idx[nd_mask]

        # If more than max_finalists, pick evenly spaced along f1 (endpoints + interior spread)
        if len(nd_idx) > self.cfg.max_finalists:
            order = np.argsort(mu_obs[nd_idx, 0])
            nd_sorted = nd_idx[order]
            picks = np.unique(np.rint(np.linspace(0, len(nd_sorted) - 1, self.cfg.max_finalists)).astype(int))
            return [int(nd_sorted[p]) for p in picks]

        # If fewer than max_finalists, pad with second-layer non-dominated high-P_feas points
        selected = [int(i) for i in nd_idx]
        if len(selected) < self.cfg.max_finalists:
            rem = [int(i) for i in cand_idx if int(i) not in set(selected)]
            if rem:
                F_rem = mu_obs[rem, :2]
                nd2 = pareto_nondominated_mask(F_rem)
                extra = [rem[j] for j in np.where(nd2)[0]]
                # Sort extras by highest P_feas
                extra.sort(key=lambda idx: -p_feas[idx])
                selected.extend(extra[: (self.cfg.max_finalists - len(selected))])
        return selected

    def _recommend_final_front(self, tau_e: float) -> np.ndarray:
        """Extract final non-dominated Pareto set passing terminal probability confidence."""
        X_obs = self.surrogate._X_arr
        n_obs = self.surrogate._n_arr
        mu_obs, var_mu_obs, eta_obs, var_eta_obs = self.surrogate.predict_all(X_obs)
        log_p_feas = self.surrogate.predict_log_chance_feasibility(
            mu_obs[:, 2], var_mu_obs[:, 2], eta_obs[:, 2], var_eta_obs[:, 2], tau_e=tau_e
        )
        p_feas = np.clip(np.exp(np.clip(log_p_feas, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)
        # Prefer designs passing terminal confidence threshold; require stricter certainty for
        # unverified singletons (n_obs == 1) whenever Stage-3 OCBA verified candidates exist!
        if self.cfg.use_stage3_ocba and np.any((n_obs >= 2) & (p_feas >= self.cfg.terminal_pfeas_thresh)):
            singleton_thresh = max(self.cfg.terminal_pfeas_thresh + 0.12, 0.86)
            admit = ((n_obs >= 2) & (p_feas >= self.cfg.terminal_pfeas_thresh)) | (
                (n_obs == 1) & (p_feas >= singleton_thresh)
            )
        else:
            admit = p_feas >= self.cfg.terminal_pfeas_thresh
        if not np.any(admit):
            admit = p_feas >= 0.50
        if not np.any(admit):
            # Underflow-free conservative fallback: single safest observed point
            best_safe = int(np.argmax(log_p_feas + 1e-3 * np.minimum(n_obs, 5)))
            return X_obs[best_safe : best_safe + 1].copy()

        X_adm = X_obs[admit]
        F_adm = mu_obs[admit, :2]
        nd = pareto_nondominated_mask(F_adm)
        X_pf = X_adm[nd]
        F_pf = F_adm[nd]
        order = np.argsort(F_pf[:, 0])
        return X_pf[order].copy()

    def run(self, seed: int, initial_designs: Optional[np.ndarray] = None) -> SHetMOOResult:
        t_wall0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        N_tot = int(self.cfg.total_budget)

        # Compute exact stage budgets summing strictly to N_tot
        if self.cfg.stage1_reps >= 2:
            m_anchors = max(12, int(round((N_tot * self.cfg.stage1_frac) / self.cfg.stage1_reps)))
            n_stage1 = min(m_anchors * self.cfg.stage1_reps, int(0.35 * N_tot))
            m_anchors = n_stage1 // self.cfg.stage1_reps
            n_stage1 = m_anchors * self.cfg.stage1_reps
        else:
            # r0 = 1 ablation (for Gate G1 direct comparison against zero-replication!)
            m_anchors = max(20, int(round(N_tot * self.cfg.stage1_frac)))
            n_stage1 = m_anchors

        n_stage3 = int(round(N_tot * self.cfg.stage3_frac)) if self.cfg.use_stage3_ocba else 0
        n_stage2 = max(0, N_tot - n_stage1 - n_stage3)

        # =====================================================================
        # STAGE 1: Christoffel / D-Optimal Leverage Micro-Replication Anchors
        # =====================================================================
        anchors = self.skeleton.select_christoffel_anchors(m_anchors=m_anchors, rng=rng)
        if initial_designs is not None and len(initial_designs) > 0:
            init_arr = np.atleast_2d(np.asarray(initial_designs, dtype=int))
            n_init = min(len(init_arr), m_anchors)
            # Replace first n_init anchors with known incumbent(s) while preserving exact Stage-1 budget
            anchors = np.vstack([init_arr[:n_init], anchors[: m_anchors - n_init]])
        for x_a in anchors:
            for _ in range(self.cfg.stage1_reps):
                y = self.problem.simulate(x_a, rng)
                self.surrogate.add_observation(x_a, y)

        self.surrogate.fit(rescreen=True)
        prev_hv = 0.0

        # =====================================================================
        # STAGE 2: Compressed Trust-Region Explore-Replicate Main Loop
        # =====================================================================
        n_s2_new = 0
        n_s2_rep = 0
        decision_times: List[float] = []

        for step in range(1, n_stage2 + 1):
            t_dec0 = time.perf_counter()

            # Update trust region centers & adaptive radii
            X_obs = self.surrogate._X_arr
            mu_obs, var_mu_obs, eta_obs, var_eta_obs = self.surrogate.predict_all(X_obs)
            log_p_feas_obs = self.surrogate.predict_log_chance_feasibility(
                mu_obs[:, 2], var_mu_obs[:, 2], eta_obs[:, 2], var_eta_obs[:, 2],
                tau_e=self.problem.tau_e,
            )
            p_feas_obs = np.clip(np.exp(np.clip(log_p_feas_obs, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)
            feas_hi = p_feas_obs >= 0.60
            cur_hv = (
                compute_hv_2d(mu_obs[feas_hi, :2], self.problem.hv_ref) if np.any(feas_hi) else 0.0
            )
            hv_improved = cur_hv > prev_hv + 1e-4
            prev_hv = max(prev_hv, cur_hv)

            self.tr_bank.update_centers_and_radii(
                X_unique=X_obs,
                mu_m=mu_obs,
                p_feas=p_feas_obs,
                hv_improved=hv_improved,
                log_p_feas=log_p_feas_obs,
            )

            # Unified Explore-vs-Replicate decision (with optional epsilon-global safeguard)
            if self.cfg.global_explore_prob > 0.0 and rng.random() < self.cfg.global_explore_prob:
                x_next = np.array(
                    [rng.integers(int(self.problem.x_lower[j]), int(self.problem.x_upper[j]) + 1) for j in range(self.problem.dim)],
                    dtype=int,
                )
                is_rep = tuple(x_next.tolist()) in self.surrogate.key_to_idx
            else:
                x_next, is_rep, _ = select_next_explore_or_replicate(
                    surrogate=self.surrogate,
                    tr_bank=self.tr_bank,
                    tau_e=self.problem.tau_e,
                    ref_point=self.problem.hv_ref,
                    rng=rng,
                    allow_adaptive_replicate=self.cfg.allow_adaptive_replicate,
                    replicate_boost=self.cfg.replicate_boost,
                )
            decision_times.append(time.perf_counter() - t_dec0)

            y = self.problem.simulate(x_next, rng)
            self.surrogate.add_observation(x_next, y)
            if is_rep:
                n_s2_rep += 1
            else:
                n_s2_new += 1

            # Refit surrogate (full sparse re-screen periodically, fast GP/var refresh every step)
            do_rescreen = (step % self.cfg.rescreen_every == 0) or (step == n_stage2)
            self.surrogate.fit(rescreen=do_rescreen)

        # =====================================================================
        # STAGE 3: Finalist Heteroscedastic OCBA-Feasibility Confirmation
        # =====================================================================
        n_s3_used = 0
        if n_stage3 > 0:
            finalists = self._select_finalists(self.problem.tau_e, self.problem.hv_ref)
            for s3_step in range(n_stage3):
                if not finalists:
                    break
                # Evaluate current margin & SE on finalists
                X_fin = self.surrogate._X_arr[finalists]
                n_fin = self.surrogate._n_arr[finalists]
                mu_f, var_mu_f, eta_f, var_eta_f = self.surrogate.predict_all(X_fin)
                sig3_f = np.exp(0.5 * eta_f[:, 2])
                q_c = self.surrogate.calibrated_q

                # Estimated chance margin c_hat = mu3 + q * sigma3 - tau_e
                margin_f = mu_f[:, 2] + q_c * sig3_f - self.problem.tau_e
                # Combined SE of c_hat from both mu3 and eta3 uncertainty (delta method)
                se_c = np.sqrt(
                    np.maximum(var_mu_f[:, 2], 1e-10)
                    + (0.5 * q_c * sig3_f) ** 2 * np.maximum(var_eta_f[:, 2], 1e-10)
                )
                # OCBA-Feasibility priority: highest boundary uncertainty SE(c) / (|c| + eps),
                # with bonus for finalists still having n_i == 1 (unlocking pure-error variance!)
                snr_ratio = se_c / (np.abs(margin_f) + 0.025)
                # Slight priority for designs with fewer reps so every finalist gets verified
                priority = snr_ratio * np.where(n_fin == 1, 1.8, 1.0) / np.sqrt(np.maximum(n_fin, 1))
                pick_local = int(np.argmax(priority))
                pick_global = finalists[pick_local]

                x_pick = self.surrogate._X_arr[pick_global]
                y = self.problem.simulate(x_pick, rng)
                self.surrogate.add_observation(x_pick, y)
                n_s3_used += 1

                # Refresh every 5 OCBA steps and at the very end
                if (s3_step + 1) % 5 == 0 or (s3_step + 1) == n_stage3:
                    self.surrogate.fit(rescreen=False)
                    # Prune clearly infeasible finalists (P_feas < 0.05 with n >= 4) so budget goes to viable ones
                    if len(finalists) > 2:
                        X_f2 = self.surrogate._X_arr[finalists]
                        n_f2 = self.surrogate._n_arr[finalists]
                        m2, vm2, e2, ve2 = self.surrogate.predict_all(X_f2)
                        pf2 = self.surrogate.predict_chance_feasibility(
                            m2[:, 2], vm2[:, 2], e2[:, 2], ve2[:, 2], tau_e=self.problem.tau_e
                        )
                        kept = [f for f, p, cnt in zip(finalists, pf2, n_f2) if not (p < 0.05 and cnt >= 4)]
                        if kept:
                            finalists = kept

            # Final full refit after Stage 3
            self.surrogate.fit(rescreen=True)

        rec_x = self._recommend_final_front(self.problem.tau_e)
        wall_sec = time.perf_counter() - t_wall0
        avg_dec_ms = 1000.0 * float(np.mean(decision_times)) if decision_times else 0.0
        rho3 = self.surrogate.var_models[2].shrinkage_rho if self.surrogate.var_models[2] is not None else 0.0

        return SHetMOOResult(
            method_name=self.method_name,
            problem_name=self.problem.name,
            seed=seed,
            total_budget=N_tot,
            total_evals=self.surrogate.total_evals,
            wall_time_sec=wall_sec,
            avg_decision_ms=avg_dec_ms,
            recommended_x=rec_x,
            n_unique_designs=len(self.surrogate.X_unique),
            n_stage1_evals=n_stage1,
            n_stage2_new=n_s2_new,
            n_stage2_rep=n_s2_rep,
            n_stage3_ocba=n_s3_used,
            calibrated_q=self.surrogate.calibrated_q,
            shrinkage_rho3=rho3,
            active_dims=list(self.surrogate.active_coord_dims),
            surrogate=self.surrogate,
        )
