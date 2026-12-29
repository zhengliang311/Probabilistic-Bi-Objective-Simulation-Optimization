# Stage-1 Plan-Fidelity & Anti-Cheating Audit (`batch_018` · `HEAD ecc4678`)

- **Date**: 2026-12-29
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch / Pushed SHA**: `codex/shetmoo-stage3-20261124` (synced to `main`), `ecc46785393143ef3c51097e904055b6d9411a6c`
- **Core Package**: `s_hetmoo_2026/s_hetmoo_scap/` (`1,099 / 1,100` core physical LOC; `100/100 pytest -W error` in `147.68s`)
- **Purpose**: Pre-Stage-2A Pilot Fidelity & Anti-Cheating Gate (`seeds 100..104` dev split ONLY; blind confirmation `seeds 300..319` remain 100% sealed and API-blocked).

---

## 1. Stage-0 Contract Alignment (`EXACT` / `MODIFIED` / `DROPPED`)

| Contract Component (`03_stage0_triage_and_stage1_contract.md`) | Status | Implementation Evidence (`ecc4678`) |
| :--- | :--- | :--- |
| **1. Precommitted fresh-block contrast likelihood** across Routes A (`CAP`), B (`CSGP`), C (`HP`) | **`EXACT`** | `variance_event.py` (`contrast`, `_Channel`, `Variance.fit`): strictly convex $\ell(\eta)=\frac{1}{2}\sum_b[k_b\eta(x_b)+T_b e^{-\eta(x_b)}]+\mathcal{R}(\eta)$; verified exact gradients/Hessians (`test_contrast_gradient_and_curvature`). |
| **2. Separate per-output variance dictionaries + projected compressed-likelihood score nomination** | **`EXACT`** | `variance_event.py` (`score_info`, `nominate`, `Variance._nominate`, `_screen`): nuisance-projected score $(h_\perp^\top s)^2/(h_\perp^\top I h_\perp)$ with independent replacement shortlist (`self.nominated[o]`) preserved through `_propose()`; forward 16-df fresh-block screen. |
| **3. Architecture I Convex Finite-Horizon Coverage-Loss Allocation + Architecture II Integrated Two-Call Continuation KG** | **`EXACT`** | `acquisition_report.py` (`Plan`, `Policy`, `Schedule`): single-budget allocation pricing openings ($c=1$), repeats ($c=1$), and shared variance-learning pairs ($c=2$); paired-SE-gated two-call continuation KG on direct Gaussian posterior-mean draws $N(\mathbb{E}_t w, \Sigma - \Sigma_a)$; frozen exact strict-antichain DP `s_hetmoo_cov.coverage_dp.solve_coverage_all_deletions`. |
| **4. Prequential two-expert exceedance safeguard (`Gaussian` + `Ridge-Logistic`) + Section 11 Hoeffding site guard** | **`MODIFIED` (Good Drift — Numerical Bug Fix)** | `variance_event.py` (`Event`): centered strictly convex ridge prior on Gaussian baseline `b0 = [0, -1.7]` and bounded predictive standardized margin `clip((tau - mu)/max(sqrt(v + sd^2), 1e-6), -6, 6)` to eliminate clamped-plateau `z = 550,000` leverage blowup on `Microgrid-BESS-24`; preserves exact prequential mixture inequality $L_{\mathrm{mix}} \le \min(L_G, L_T) + \log 2$ to `1e-12`. |
| **5. Decisive causal control `NoCrossSiteVar` + all 5 matched ablations (`Hom`, `Raw`, `ZeroRep`, `FixedStage`, `ObjOnlyKG`)** | **`EXACT`** | Audited across 3 independent `read-only` Codex passes (`02_codex_audit.md`, `02_codex_audit_signoff.md`, `02_codex_audit_cycle2_signoff.md`) + `NEW P0-C` closure: bitwise-identical other-site mean, variance, event, kernel-selection, and planning statistics across routes A/B/C; unconfounded `FixedStage` using `Plan.greedy(..., repeats_only=True)`. |
| **6. Strict Black-Box API & Seed Isolation (`100..104` only)** | **`EXACT`** | `runner.py` (`BlackBoxProblem`, `check`): solver receives only approved public interface (`dim, x_lower, x_upper, tau_e, alpha, hv_ref, domain_type, normalize, denormalize_to_int, simulate, deterministic_channels`); `seeds 300..319` hard-rejected at API boundary; 0 bytes diff on all 22 frozen/protected directories. |

---

## 2. Mechanism Activation & Single-Seed Sanity Verification (`SCAP-A`, `seed=100`)

All core mechanisms fire nontrivially (`n_fresh_pairs > 0`, `cross_site_var_updates > 0`, `n_splits_accepted > 0`, `kg_flips > 0`):
- **`Het-RZDT2 B=800`**: `HV = 0.96444` (`HV_ratio ≈ 0.994`), `CVR = 0.000` (`0/35`), `U_cov = +0.5358`, `wall = 46.0s`.
- **`HD-Nonlin-20 B=800`**: `HV = 1.25839`, `CVR = 0.136` (`3/22`), `U_cov = +0.5953`, `wall = 70.7s`.
- **`ED-Staff-24 B=300`** (`n_oos=200`): `HV = 0.48859`, `CVR = 0.000`, `U_cov = +0.21015`, `wall = 7.9s` (compare frozen dev 5-seed means in `fh_dev.json`: `SAASBO +0.1646`, `SHetKG +0.1077`, `BoTorch -0.3397`).
- **`Microgrid-BESS-24 B=500`** (`n_oos=200`): `HV = 0.02910`, `CVR = 0.000`, `U_cov = +0.01946`, `wall = 18.0s` (compare frozen dev 5-seed means: `SHetKG B=500 +0.00542`, `SHetKG B=800 +0.01141`, `BoTorch B=500 -0.00209`).

Full 5-seed (`100..104`) apples-to-apples multi-route & full-baseline comparisons will be generated next in **Stage 2A** (`SCAP-A/B/C` × 20 cells × 5 dev seeds = 300 runs via `scheduleurm` Slurm lease) before any confirmation or freeze sign-off.
