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
from scipy.special import polygamma
from scipy.stats import binom

from benchmarks.synthetic_suite import HetDiscreteMOOProblem
from phase0_tan_errata.problems import compute_hv_2d, pareto_nondominated_mask
from .acquisition import DiscreteTrustRegionBank, select_next_explore_or_replicate
from .skeleton import StructuralSkeleton
from .surrogate import StructuredHetSurrogate


@dataclass
class SHetMOOConfig:
    total_budget: int = 500
    stage1_frac: float = 0.17          # bounded sparse core + spatial scouts (~51/85/110 at N=300/500/800)
    stage1_reps: int = 3               # r0 = 3 micro-replications per pure-error anchor
    stage3_frac: float = 0.10          # demand-driven finalist confirmation cap (~30/50/80 at N=300/500/800)
    n_trust_regions: int = 4
    rescreen_every: int = 15           # re-screen sparse active support + GP MLL every 15 steps
    max_finalists: int = 12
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
    record_trace: bool = False         # zero-leakage read-only iterative snapshot recording
    trace_checkpoints: Optional[Tuple[int, ...]] = None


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
    trace: List[Dict[str, Any]] = field(default_factory=list, repr=False)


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

    def _certified_feasibility(
        self, tau_e: float
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Compute hybrid empirical-surrogate log P_feas, P_feas, empirical exceedance gate,
        and bias-shrunk objective/constraint means across all observed designs.

        As replication count n_i grows, constraint mean and variance smoothly shrink from
        the global compressed surrogate toward the zero-approximation-bias within-design
        sample mean and EB-moderated sample variance, paired with a one-sided binomial
        exceedance veto against H0: p(x) <= alpha.
        """
        X_obs, n_obs, Y_obs, SSE_obs = self.surrogate._sync_arrays()
        mu_obs, var_mu_obs, eta_obs, var_eta_obs = self.surrogate.predict_all(X_obs)
        sig2_surr = np.exp(eta_obs[:, 2])

        # One-sided conservative empirical safeguard atop Universal Kriging posterior:
        # Universal Kriging mu_obs ALREADY conditions on Y_obs with exact noise variance
        # sigma^2(x_i)/n_i. Allowing lucky low draws (winner's curse / calm queueing days)
        # to pull mu3_hyb BELOW mu_obs or sig2_hyb BELOW sig2_surr double-counts optimistic
        # draws and causes false acceptances; moving ONLY UPWARD catches local surrogate
        # underestimation (mean misspecification or local variance spikes) cleanly even at n_i=2!
        w_emp = np.where(n_obs >= 2, n_obs / (n_obs + 4.0), 0.0)
        df_i = np.maximum(n_obs - 1, 1).astype(float)
        s2_within_mod = np.where(
            n_obs >= 2,
            (SSE_obs[:, 2] + 4.0 * sig2_surr) / (df_i + 4.0),
            sig2_surr,
        )
        mu3_emp_blend = (1.0 - w_emp) * mu_obs[:, 2] + w_emp * Y_obs[:, 2]
        mu3_hyb = np.maximum(mu_obs[:, 2], mu3_emp_blend)
        sig2_emp_blend = (1.0 - w_emp) * sig2_surr + w_emp * s2_within_mod
        sig2_hyb = np.maximum(np.maximum(sig2_surr, sig2_emp_blend), 1e-8)
        eta3_hyb = np.log(sig2_hyb)
        # Valid Cauchy-Schwarz convex variance upper bound for positively correlated (mu_obs, Y_obs):
        # Var((1-w) A + w B) <= (1-w) Var(A) + w Var(B) for any correlation in [-1, 1]!
        var_mu3_hyb = np.maximum(
            (1.0 - w_emp) * var_mu_obs[:, 2] + w_emp * (s2_within_mod / np.maximum(n_obs, 1)),
            1e-10,
        )
        # Smooth conjugate precision update combining spatial log-variance prior (including any
        # DerSimonian-Laird unexplained heterogeneity) with within-design pure-error Fisher info.
        prior_prec_eta = 1.0 / np.maximum(var_eta_obs[:, 2], 1e-6)
        within_prec_eta = np.where(
            n_obs >= 2,
            1.0 / np.maximum(polygamma(1, 0.5 * df_i), 1e-6),
            0.0,
        )
        var_eta3_hyb = np.clip(1.0 / (prior_prec_eta + within_prec_eta), 1e-5, 2.5)

        log_p_hyb = self.surrogate.predict_log_chance_feasibility(
            mu3_hyb, var_mu3_hyb, eta3_hyb, var_eta3_hyb, tau_e=tau_e
        )
        p_hyb = np.clip(np.exp(np.clip(log_p_hyb, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)

        # Direct physical exceedance veto:
        #   - n_i == 1: never recommend an unverified singleton whose sole observation violated tau_e
        #   - n_i >= 2: one-sided binomial survival Pr(Bin(n_i, alpha) >= k_i) >= 0.30
        #               (vetoes >=1 exceedance in <=7 runs or >=2 exceedances in <=21 runs!)
        k_exc = self.surrogate.exceedance_counts(tau_e)
        alpha = self.problem.alpha
        p_binom = np.where(k_exc == 0, 1.0, binom.sf(k_exc - 1, n_obs, alpha))
        emp_gate = np.where(
            n_obs == 1,
            k_exc == 0,
            (p_binom >= 0.30) & ((n_obs < 8) | ((k_exc / np.maximum(n_obs, 1)) <= alpha + 0.025)),
        )

        # Also shrink predicted objectives f1, f2 toward sample means on well-replicated designs
        w_obj = np.where(n_obs >= 4, n_obs / (n_obs + 6.0), 0.0)[:, None]
        mu_obj_hyb = (1.0 - w_obj) * mu_obs[:, :2] + w_obj * Y_obs[:, :2]
        return log_p_hyb, p_hyb, emp_gate, mu_obj_hyb

    def _select_finalists(
        self, tau_e: float, ref_point: Tuple[float, float], excluded: Optional[ set ] = None
    ) -> List[int]:
        """Select up to max_finalists diverse predicted-Pareto designs for Stage-3 confirmation."""
        X_obs = self.surrogate._X_arr
        log_p_feas, p_feas, emp_gate, mu_obj = self._certified_feasibility(tau_e)
        excl_mask = np.zeros(len(X_obs), dtype=bool)
        if excluded:
            for idx in excluded:
                if 0 <= idx < len(X_obs):
                    excl_mask[idx] = True

        # Candidate finalists: pass empirical gate and reasonably feasible (P_feas >= 0.35)
        cand_mask = (~excl_mask) & emp_gate & (p_feas >= 0.35)
        if not np.any(cand_mask):
            cand_mask = (~excl_mask) & (p_feas >= 0.25)
        if not np.any(cand_mask):
            valid_idx = np.where(~excl_mask)[0]
            if len(valid_idx) == 0:
                valid_idx = np.arange(len(X_obs))
            dedup_idx = self._dedup_objective_tie_indices(
                valid_idx, mu_obj, log_p_feas, self.surrogate._n_arr
            )
            order = dedup_idx[np.argsort(-log_p_feas[dedup_idx], kind="mergesort")]
            return [int(i) for i in order[: self.cfg.max_finalists]]

        cand_idx = np.where(cand_mask)[0]
        F_cand = mu_obj[cand_idx]
        nd_mask = pareto_nondominated_mask(F_cand)
        nd_idx = cand_idx[nd_mask]
        nd_idx = self._dedup_objective_tie_indices(
            nd_idx, mu_obj, log_p_feas, self.surrogate._n_arr
        )

        if len(nd_idx) > self.cfg.max_finalists:
            order = np.argsort(mu_obj[nd_idx, 0])
            nd_sorted = nd_idx[order]
            picks = np.unique(np.rint(np.linspace(0, len(nd_sorted) - 1, self.cfg.max_finalists)).astype(int))
            return [int(nd_sorted[p]) for p in picks]

        selected = [int(i) for i in nd_idx]
        if len(selected) < self.cfg.max_finalists:
            tie_tol = 1e-8
            selected_set = set(selected)
            sel_F = mu_obj[selected] if selected else np.empty((0, 2), dtype=float)
            rem = []
            for i in cand_idx:
                ii = int(i)
                if ii in selected_set:
                    continue
                if len(sel_F) > 0:
                    f_cur = mu_obj[ii]
                    if np.any(
                        (np.abs(sel_F[:, 0] - f_cur[0]) <= tie_tol)
                        & (np.abs(sel_F[:, 1] - f_cur[1]) <= tie_tol)
                    ):
                        continue
                rem.append(ii)
            if rem:
                F_rem = mu_obj[rem]
                nd2 = pareto_nondominated_mask(F_rem)
                extra_arr = np.asarray([rem[j] for j in np.where(nd2)[0]], dtype=int)
                extra_arr = self._dedup_objective_tie_indices(
                    extra_arr, mu_obj, log_p_feas, self.surrogate._n_arr, tol=tie_tol
                )
                extra = sorted([int(idx) for idx in extra_arr], key=lambda idx: -p_feas[idx])
                selected.extend(extra[: (self.cfg.max_finalists - len(selected))])
        return selected

    @staticmethod
    def _dedup_objective_tie_indices(
        indices: np.ndarray,
        mu_obj: np.ndarray,
        log_p_feas: np.ndarray,
        n_obs: np.ndarray,
        tol: float = 1e-8,
    ) -> np.ndarray:
        """Keep strictly one representative per exact predicted-objective tie equivalence class.

        Under compressed active-subspace surrogates, distinct designs sharing identical
        active coordinates yield bit-identical predicted (mu1, mu2). Retaining all ties
        inflates |A| arbitrarily (up to 400+ designs on a 15-point front). Among exact
        ties within `tol`, keep the single design with strongest in-sample certification
        (replicated first, then highest log_p_feas, then highest n_obs).
        """
        idx_arr = np.asarray(indices, dtype=int)
        if len(idx_arr) <= 1:
            return idx_arr
        # Sort by certification quality descending so the best representative claims its tie class first
        rank_keys = sorted(
            range(len(idx_arr)),
            key=lambda pos: (
                int(n_obs[idx_arr[pos]] >= 2),
                float(log_p_feas[idx_arr[pos]]),
                int(n_obs[idx_arr[pos]]),
                -int(idx_arr[pos]),
            ),
            reverse=True,
        )
        kept: List[int] = []
        kept_F: List[np.ndarray] = []
        for pos in rank_keys:
            gid = int(idx_arr[pos])
            f_cur = mu_obj[gid]
            is_tie = False
            for f_prev in kept_F:
                if abs(float(f_cur[0] - f_prev[0])) <= tol and abs(float(f_cur[1] - f_prev[1])) <= tol:
                    is_tie = True
                    break
            if not is_tie:
                kept.append(gid)
                kept_F.append(f_cur)
        kept_arr = np.asarray(kept, dtype=int)
        order = np.argsort(mu_obj[kept_arr, 0])
        return kept_arr[order]

    def _recommend_final_front(self, tau_e: float) -> np.ndarray:
        """Extract final non-dominated Pareto set passing hybrid empirical-surrogate certification."""
        X_obs = self.surrogate._X_arr
        n_obs = self.surrogate._n_arr
        log_p_feas, p_feas, emp_gate, mu_obj = self._certified_feasibility(tau_e)

        # Singletons already incur wider posterior variance var_mu3 (n_i=1) and must satisfy k_exc==0;
        # when Stage 3 is enabled and verified finalists exist, require a strict safety margin
        # (+0.16, capped at 0.88) so unconfirmed boundary singletons do not dominate verified finalists
        # while deeply safe interior singletons remain eligible for dense Pareto coverage.
        rep_cert = (n_obs >= 2) & emp_gate & (p_feas >= self.cfg.terminal_pfeas_thresh)
        if self.cfg.use_stage3_ocba and np.any(rep_cert):
            singleton_thresh = min(self.cfg.terminal_pfeas_thresh + 0.16, 0.88)
            admit = rep_cert | ((n_obs == 1) & emp_gate & (p_feas >= singleton_thresh))
        else:
            admit = emp_gate & (p_feas >= self.cfg.terminal_pfeas_thresh)

        if not np.any(admit):
            admit = emp_gate & (p_feas >= 0.50)
        if not np.any(admit):
            # Conservative fallback: safest empirically clean (or highest certified log P_feas) point
            clean_ids = np.where(emp_gate)[0]
            if len(clean_ids) > 0:
                best_safe = int(clean_ids[int(np.argmax(log_p_feas[clean_ids] + 0.02 * np.minimum(n_obs[clean_ids], 8)))])
            else:
                k_exc = self.surrogate.exceedance_counts(tau_e)
                emp_rate = k_exc / np.maximum(n_obs, 1)
                best_safe = int(np.argmin(emp_rate - 1e-3 * log_p_feas))
            return X_obs[best_safe : best_safe + 1].copy()

        adm_idx = np.where(admit)[0]
        F_adm = mu_obj[adm_idx]
        nd = pareto_nondominated_mask(F_adm)
        pf_idx = self._dedup_objective_tie_indices(
            adm_idx[nd], mu_obj, log_p_feas, n_obs
        )
        return X_obs[pf_idx].copy()

    def _build_trace_snapshot(
        self,
        stage: str,
        n_s2_new: int,
        n_s2_rep: int,
        n_s3_used: int,
        rec_x: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Purely read-only snapshot of current recommended front & surrogate diagnostics.

        Zero RNG calls, zero simulator calls, zero surrogate/TR mutations!
        """
        front_x = (
            rec_x.copy()
            if rec_x is not None
            else self._recommend_final_front(self.problem.tau_e)
        )
        rho3_now = (
            float(self.surrogate.var_models[2].shrinkage_rho)
            if self.surrogate.var_models[2] is not None
            else 0.0
        )
        return {
            "evals": int(self.surrogate.total_evals),
            "stage": stage,
            "n_unique": int(len(self.surrogate.X_unique)),
            "n_s2_new": int(n_s2_new),
            "n_s2_rep": int(n_s2_rep),
            "n_s3_used": int(n_s3_used),
            "rho3": rho3_now,
            "calibrated_q": float(self.surrogate.calibrated_q),
            "recommended_x": front_x,
        }

    def run(self, seed: int, initial_designs: Optional[np.ndarray] = None) -> SHetMOOResult:
        t_wall0 = time.perf_counter()
        rng = np.random.default_rng(seed)
        N_tot = int(self.cfg.total_budget)

        # Compute exact stage budgets summing strictly to N_tot:
        # Split-Plot Stage-1 Design: combine a bounded Christoffel Pure-Error Core (m_pe x r0 reps)
        # sized to sparse variance complexity with Space-Filling Leverage Scouts (m_scout x 1 rep).
        if self.cfg.stage1_reps >= 2:
            r0 = int(self.cfg.stage1_reps)
            s1_cap = 110 if self.cfg.stage1_frac <= 0.18 else int(0.35 * N_tot)
            n_stage1 = min(max(24, int(round(N_tot * self.cfg.stage1_frac))), s1_cap)
            m_pe = min(max(14, int(round(0.036 * N_tot))), 22)
            if m_pe * r0 > n_stage1:
                m_pe = max(4, n_stage1 // r0)
            m_scout = max(0, n_stage1 - m_pe * r0)
            rep_schedule = [r0] * m_pe + [1] * m_scout
            m_anchors_tot = len(rep_schedule)
        else:
            n_stage1 = min(max(24, int(round(N_tot * self.cfg.stage1_frac))), int(0.35 * N_tot))
            r0 = 1
            m_pe = 0
            m_scout = n_stage1
            rep_schedule = [1] * n_stage1
            m_anchors_tot = n_stage1

        n_stage3 = int(round(N_tot * self.cfg.stage3_frac)) if self.cfg.use_stage3_ocba else 0
        n_stage2 = max(0, N_tot - n_stage1 - n_stage3)

        trace_records: List[Dict[str, Any]] = []
        trace_eval_set: set = set()
        if self.cfg.record_trace:
            if self.cfg.trace_checkpoints is not None:
                trace_eval_set = {int(c) for c in self.cfg.trace_checkpoints if 0 < int(c) <= N_tot}
            else:
                step_grid = 50 if N_tot >= 200 else max(25, N_tot // 6)
                trace_eval_set = set(range(step_grid, N_tot, step_grid))
            trace_eval_set.add(n_stage1)
            if n_stage2 > 0:
                trace_eval_set.add(n_stage1 + n_stage2)
            trace_eval_set.add(N_tot)

        # =====================================================================
        # STAGE 1: Split-Plot Christoffel Pure-Error Core + Spatial Scouts
        # =====================================================================
        anchors = self.skeleton.select_christoffel_anchors(m_anchors=m_anchors_tot, rng=rng)
        if initial_designs is not None and len(initial_designs) > 0:
            init_arr = np.atleast_2d(np.asarray(initial_designs, dtype=int))
            n_init = min(len(init_arr), m_anchors_tot)
            anchors = np.vstack([init_arr[:n_init], anchors[: m_anchors_tot - n_init]])
        evals_s1 = 0
        for a_idx, x_a in enumerate(anchors):
            reps_here = rep_schedule[a_idx]
            for _ in range(reps_here):
                if evals_s1 >= n_stage1:
                    break
                y = self.problem.simulate(x_a, rng)
                self.surrogate.add_observation(x_a, y)
                evals_s1 += 1
        n_stage1 = evals_s1
        n_stage2 = max(0, N_tot - n_stage1 - n_stage3)

        self.surrogate.fit(rescreen=True)
        prev_hv = 0.0
        if self.cfg.record_trace and self.surrogate.total_evals in trace_eval_set:
            trace_records.append(self._build_trace_snapshot("stage1", 0, 0, 0))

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
            if self.cfg.record_trace and self.surrogate.total_evals in trace_eval_set:
                trace_records.append(self._build_trace_snapshot("stage2", n_s2_new, n_s2_rep, 0))

        # =====================================================================
        # STAGE 3: Closed-Loop Demand-Driven Binomial-Veto & OCBA Confirmation
        # =====================================================================
        n_s3_used = 0
        if n_stage3 > 0:
            vetoed: set = set()
            finalists = self._select_finalists(self.problem.tau_e, self.problem.hv_ref, excluded=vetoed)
            mid_rescreen_step = n_stage3 // 2 if n_stage3 >= 16 else -1
            s3_has_unfitted_obs = False
            for s3_step in range(n_stage3):
                do_mid_rescreen = (s3_step + 1 == mid_rescreen_step)
                if not finalists:
                    finalists = self._select_finalists(self.problem.tau_e, self.problem.hv_ref, excluded=vetoed)
                    if not finalists:
                        break
                # Evaluate hybrid margin & SE on active finalists
                # This synchronizes the observation arrays before taking finalist slices.
                _, p_all, emp_all, _ = self._certified_feasibility(self.problem.tau_e)
                n_all_cur = self.surrogate._n_arr
                k_all_cur = self.surrogate.exceedance_counts(self.problem.tau_e)

                # Demand-driven early return to Stage-2 exploration:
                # If all active finalists are already strongly verified (and Stage 2 was active),
                # first synchronize any unfitted Stage-3 observations on fixed support before
                # re-checking confirmation status and evaluating Stage-2 acquisition / rank-1 updates.
                if n_stage2 > 0:
                    def _is_confirmed(idx_f: int) -> bool:
                        nf = int(n_all_cur[idx_f])
                        kf = int(k_all_cur[idx_f])
                        pf = float(p_all[idx_f])
                        return (
                            (nf >= 2 and kf == 0 and pf >= 0.99)
                            or (nf >= 4 and kf == 0 and pf >= 0.92)
                            or (nf >= 10 and bool(emp_all[idx_f]) and pf >= 0.85)
                        )

                    if all(_is_confirmed(f) for f in finalists):
                        if s3_has_unfitted_obs:
                            self.surrogate.fit(rescreen=False)
                            s3_has_unfitted_obs = False
                            _, p_all, emp_all, _ = self._certified_feasibility(self.problem.tau_e)
                            n_all_cur = self.surrogate._n_arr
                            k_all_cur = self.surrogate.exceedance_counts(self.problem.tau_e)
                        if all(_is_confirmed(f) for f in finalists):
                            fresh_fin = self._select_finalists(
                                self.problem.tau_e, self.problem.hv_ref, excluded=vetoed
                            )
                            unconf_new = [f for f in fresh_fin if f not in finalists and not _is_confirmed(f)]
                            if unconf_new:
                                finalists = fresh_fin
                            else:
                                # Return spare confirmation step to Stage-2 frontier exploration!
                                X_obs = self.surrogate._X_arr
                                mu_obs, var_mu_obs, eta_obs, var_eta_obs = self.surrogate.predict_all(X_obs)
                                log_p_obs = self.surrogate.predict_log_chance_feasibility(
                                    mu_obs[:, 2], var_mu_obs[:, 2], eta_obs[:, 2], var_eta_obs[:, 2],
                                    tau_e=self.problem.tau_e,
                                )
                                p_obs = np.clip(np.exp(np.clip(log_p_obs, -60.0, 0.0)), 1e-12, 1.0 - 1e-12)
                                self.tr_bank.update_centers_and_radii(
                                    X_unique=X_obs, mu_m=mu_obs, p_feas=p_obs,
                                    hv_improved=False, log_p_feas=log_p_obs,
                                )
                                x_next, is_rep, _ = select_next_explore_or_replicate(
                                    surrogate=self.surrogate,
                                    tr_bank=self.tr_bank,
                                    tau_e=self.problem.tau_e,
                                    ref_point=self.problem.hv_ref,
                                    rng=rng,
                                    allow_adaptive_replicate=self.cfg.allow_adaptive_replicate,
                                    replicate_boost=self.cfg.replicate_boost,
                                )
                                y_exp = self.problem.simulate(x_next, rng)
                                self.surrogate.add_observation(x_next, y_exp)
                                if is_rep:
                                    n_s2_rep += 1
                                else:
                                    n_s2_new += 1
                                # Honor unified midpoint rescreen even on return-to-exploration steps
                                self.surrogate.fit(rescreen=do_mid_rescreen)
                                s3_has_unfitted_obs = False
                                finalists = self._select_finalists(
                                    self.problem.tau_e, self.problem.hv_ref, excluded=vetoed
                                )
                                continue

                X_fin = self.surrogate._X_arr[finalists]
                n_fin = self.surrogate._n_arr[finalists]
                p_fin = p_all[finalists]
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
                # OCBA-Feasibility priority: highest boundary uncertainty SE(c) / (|c| + eps).
                # Give borderline unconfirmed Pareto finalists (n_i == 1, p_feas < 0.96)
                # their first confirmation replicate (n=1 -> n=2) before concentrating reps
                # on already-replicated points, unlocking pure-error and binomial checks.
                snr_ratio = se_c / (np.abs(margin_f) + 0.025)
                under_rep_bonus = np.where(n_fin == 1, 2.2, np.where(n_fin < 4, 1.35, 1.0))
                already_cert_damp = np.where((n_fin >= 8) & (p_fin >= 0.90) & emp_all[finalists], 0.20, 1.0)
                priority = snr_ratio * under_rep_bonus * already_cert_damp / np.sqrt(np.maximum(n_fin, 1))
                unrep_borderline = [
                    idx for idx in range(len(finalists)) if n_fin[idx] == 1 and p_fin[idx] < 0.90
                ]
                if unrep_borderline:
                    pick_local = max(unrep_borderline, key=lambda idx: float(priority[idx]))
                else:
                    pick_local = int(np.argmax(priority))
                pick_global = finalists[pick_local]

                x_pick = self.surrogate._X_arr[pick_global]
                y = self.problem.simulate(x_pick, rng)
                self.surrogate.add_observation(x_pick, y)
                s3_has_unfitted_obs = True
                n_s3_used += 1

                # Immediate physical exceedance check on the sampled finalist
                k_now = int(self.surrogate.exceedance_counts(self.problem.tau_e)[pick_global])
                n_now = int(self.surrogate.counts[pick_global])
                p_bin_now = 1.0 if k_now == 0 else float(binom.sf(k_now - 1, n_now, self.problem.alpha))
                if n_now >= 2 and p_bin_now < 0.30:
                    vetoed.add(pick_global)
                    finalists = [f for f in finalists if f not in vetoed]

                # Refresh surrogate & dynamically sync Pareto finalists every 4 steps and at midpoint:
                # Full feature rescreen triggers unconditionally at midpoint (for n_stage3 >= 16)
                # and never after the final step, keeping mean feature columns fixed at termination.
                if (
                    do_mid_rescreen
                    or (s3_step + 1) % 4 == 0
                    or (s3_step + 1) == n_stage3
                    or len(finalists) < max(3, self.cfg.max_finalists // 3)
                ):
                    self.surrogate.fit(rescreen=do_mid_rescreen)
                    s3_has_unfitted_obs = False
                    _, pf2_all, emp2_all, _ = self._certified_feasibility(self.problem.tau_e)
                    n_all = self.surrogate._n_arr
                    for f in list(finalists):
                        if (not emp2_all[f]) or (pf2_all[f] < 0.15 and n_all[f] >= 3):
                            vetoed.add(f)
                    if (s3_step + 1) < n_stage3:
                        # Dynamically refresh active Pareto finalists to capture any newly
                        # promoted n=1 frontier singletons before Stage 3 ends!
                        finalists = self._select_finalists(
                            self.problem.tau_e, self.problem.hv_ref, excluded=vetoed
                        )
                    else:
                        finalists = [f for f in finalists if f not in vetoed]
                    if (
                        self.cfg.record_trace
                        and (do_mid_rescreen or self.surrogate.total_evals in trace_eval_set)
                        and self.surrogate.total_evals < N_tot
                    ):
                        trace_records.append(
                            self._build_trace_snapshot("stage3", n_s2_new, n_s2_rep, n_s3_used)
                        )

            # Final fixed-support GLS & variance update after Stage 3 (no feature-support jump!)
            self.surrogate.fit(rescreen=False)

        rec_x = self._recommend_final_front(self.problem.tau_e)
        if self.cfg.record_trace:
            if not trace_records or trace_records[-1]["evals"] != int(self.surrogate.total_evals):
                trace_records.append(
                    self._build_trace_snapshot("final", n_s2_new, n_s2_rep, n_s3_used, rec_x=rec_x)
                )
            else:
                trace_records[-1] = self._build_trace_snapshot(
                    "final", n_s2_new, n_s2_rep, n_s3_used, rec_x=rec_x
                )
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
            trace=trace_records,
        )
