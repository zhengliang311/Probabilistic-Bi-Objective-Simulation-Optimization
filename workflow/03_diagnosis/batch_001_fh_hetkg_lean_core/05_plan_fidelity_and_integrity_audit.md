# Plan-Fidelity, Mechanism-Activation & Anti-Cheating Audit Dossier — Round 1 Pre-Pilot Gate (`batch_001_fh_hetkg_lean_core`)

- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Active Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Audited Code Commit**: `150cb39` (0 protected files modified; 56/56 HPC unpacked source files SHA-256 verified)
- **Tier-1 Post-Build Independent Audit**: `workflow/03_diagnosis/batch_001_fh_hetkg_lean_core/02_codex_audit_verify.md` (`Verdict: PASS`, `P0 Count: 0`, `27/27` unit/integration tests passed in `71.56 s`)
- **Stage Scope**: Pre-Pilot Gate prior to Stage-2 Dev-Seed (`100..104`, 1,130 runs across 93 Slurm-lease shards) empirical evaluation. Full 13/14-arm baseline comparison and ChatGPT Web `6.3 Astra Pro` milestone review will update this dossier immediately upon completion of the `100..104` dev pilot.

---

## 1. Itemized Plan-vs-Implementation Fidelity Table (`workflow/ROADMAP.md` §2–§3)

| Planned Component (`ROADMAP.md`) | Status | Exact Code Location & Verification Evidence |
| :--- | :--- | :--- |
| **1A. Exact $t \to m$ compressed Woodbury REML + Additive+ARD Matérn-5/2 mean GP** | **EXACT** | `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`: `reml_value_gradient`, `JointHetGP.fit`, `recondition`. Verified to `< 1e-9` against full $t \times t$ matrix REML and LODO deletion (`test_compressed_reml_and_draw_deletion`). |
| **1B. Nonparametric ARD GP log-variance field via exact penalized joint REML Fisher–Laplace** | **EXACT** | `joint_hetgp.py`: `variance_likelihood`, `_laplace_variance`. Exact penalized REML gradient norm verified at `3.64e-12`; SPD expected Fisher–Laplace curvature, exact covariance & marginal evidence verified to `< 7e-14` (`test_joint_reml_mode_evidence_and_covariance`, closed P0-1). |
| **1C. Unified joint REML–Laplace marginal evidence for `box` vs `DCT-II` spectral basis ($d \ge 8$) & automatic Occam null collapse** | **EXACT** | `joint_hetgp.py` + `optimizer_v3.py:_refit`. Compares exact `joint_evidence` across `box` vs `spectral` (`> 2` nats gain for $d \ge 8$, closed P0-2). Automatically collapses $\tau_\eta = 0$ on homoscedastic null and cuts held-out disjoint nonlinear variance RMSE by 83.7% (`0.2665` vs linear `1.6376`, `test_null_and_disjoint_nonlinear_variance`). |
| **2. Single strictly concave Binomial-Probit Tail GP (competing hypotheses H2a `pure_binomial` vs H2b `residual_score`)** | **EXACT** | `s_hetmoo_2026/s_hetmoo_v3/tail_gp.py`: `probit_likelihood`, `fit_tail_gp`. Exact analytic Hessian positivity ($W > 0$), gradient norm `< 1e-8`, Gaussian null shrinkage (`weight > 0.9`, `|shift| < 0.01`), positive skew detection under both H2a and H2b (`test_probit_concavity_and_tail_shifts`). |
| **3A. Scale-invariant $U_\beta$ ($\beta=0.25$), exact closed-form $\Phi_2$ `KG_rep`, 2D `EHVI`, multi-step $\rho \to 1^-$ identity** | **EXACT** | `s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py`: `bvnorm_cdf`, `compute_ehvi_2d`, `compute_kg_exp`, `compute_kg_rep`. Verified to `< 1e-10` vs adaptive quadrature and against 200,000 Monte Carlo draws (`test_bivariate_cdf_and_kg_limits`, `test_ehvi_against_200k_draws`). |
| **3B. Horizon-aware exploration (`b = min(8, H)` for $H \le 8$, limit `EHVI * P_feas` for $H > 8$) & binding frontier certification ($H \le N_{\mathrm{cert}}$)** | **EXACT** | `optimizer_v3.py`: `_allocation`, `_best_exploration`, `FHHetKGOptimizer.run`. Exhaustive match for every $H = 1, \dots, 10$; positive binding replication overrides exploration directly (`test_horizon_deferral`, `test_horizon_action`, `test_exact_exploration_maximum_and_ablations`, closed P0-4 & P0-5). |
| **3C. Anti-starvation cap $\lfloor 0.25 B \rfloor$ & scale-invariant `eps_cert = 1e-3 * hv_scale`** | **MODIFIED_OR_COMPROMISED (Good Drift, Synced in `ROADMAP.md` §2)** | `fh_chv_kg.py:compute_certification_demand` caps $N_{\mathrm{cert}} \le \lfloor 0.25 B \rfloor$ and scales $\varepsilon_{\mathrm{cert}}$ relative to `hv_scale` so tiny-HV operational cases (`Microgrid-BESS-24`, `HV ≈ 0.0146`) behave identically to unit-scale problems (`test_frontier_scale_invariant_certification`, P0-3). |
| **3D. Symmetric safest-design operational fallback when `n_admitted == 0` + strict `u_beta_certified` telemetry** | **MODIFIED_OR_COMPROMISED (Fairness Symmetry, Synced in `ROADMAP.md` §2)** | `optimizer_v3.py` & `runner_v3.py` match all 5 untouched external comparators and parent `SHetKG` on `recommended_x` while explicitly logging strict `u_beta_certified = 0.0` whenever `n_admitted == 0` (`test_certified_utility`, P0-6). |
| **4. Dev-pilot packager & HPC remote merge certifier enforcing 93 `.done.json` receipts** | **EXACT** | `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py`, `analyze_dev_on_hpc.py`. Strict `100..104` dev split (`1,130` runs across `93` Slurm-lease shards on `slurm_node001..006`); verified every missing/mismatched `.done.json` blocks `complete=True` (`test_panel_requires_matching_receipts`, closed P0-7). |
| **5. Stage-2 Dev-Seed (`100..104`) Empirical Evaluation & Tier-2 Web Review** | **DROPPED_OR_DEFERRED (Immediate Next Step)** | Pending Slurm-lease execution of `dev_canary_1_task.jsonl` and `dev_panel_93_tasks.jsonl`. Confirmation split (`300..319`) remains 100% untouched. |

- **Omissions Count (`DROPPED_OR_DEFERRED`)**: `1` (full dev empirical execution, launching immediately after this pre-pilot gate).
- **Compromises Count (`MODIFIED_OR_COMPROMISED`)**: `2` (both explicit, documented Good Drift safeguards in `ROADMAP.md` §2: anti-starvation $\gamma_{\max}=0.25$ cap + scale-invariant cutoff, and symmetric safest-design operational fallback paired with strict `u_beta_certified` logging).

---

## 2. Anti-Cheating, Leakage & Protected-File Integrity Verification

1. **Zero Protected-File Modifications (`git diff c682a03..150cb39`)**:
   - `s_hetmoo_2026/benchmarks/` — **0 lines changed**
   - `s_hetmoo_2026/engineering_cases/` — **0 lines changed**
   - `s_hetmoo_2026/baselines/` — **0 lines changed**
   - `s_hetmoo_2026/s_hetmoo_v2/` — **0 lines changed** (exact `FROZEN_LOCK_SHA256.json` verified inside `build_dev_pilot.py`)
2. **Strict Seed Split Isolation**:
   - Dev pilot manifest (`dev_panel_1130.json`) strictly restricts seeds to `100..104`.
   - Legacy inspected split (`200..219`) is NEVER reused as untouched.
   - Blind confirmation split (`300..319`) has **0 runs** executed or touched.
3. **Unpublished Precursor Exclusion**:
   - Zero citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental entries from Tan's unpublished draft exist anywhere in `s_hetmoo_v3/` or `dev_panel_1130.json`.
4. **HPC Staging Integrity**:
   - All `56/56` files unpacked at `/home/zhengliang01/scheduleurm_work/fh_hetkg_dev_20261227/source` verified exact SHA-256 match and clean Python imports (`SHA256_VERIFIED 56 IMPORTS_OK`).

---

## 3. Pre-Pilot Core Mechanism Activation Evidence (Commit `150cb39`)

Verified across `27/27` deterministic unit & integration tests (`pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -q`, `71.56 s`):
- **Nonparametric REML–Laplace variance field (`tau_eta > 0`)**: Activated cleanly on heteroscedastic synthetic & operational tests (`test_joint_reml_mode_evidence_and_covariance`, `test_null_and_disjoint_nonlinear_variance`), reducing held-out disjoint nonlinear log-variance RMSE from `1.6376` (linear) to `0.2665` (`-83.7%`), while collapsing cleanly to `tau_eta == 0` on homoscedastic null.
- **Unified Laplace-evidence basis selection (`box` vs `DCT-II`)**: Verified active for $d \ge 8$ (`test_basis_competition`).
- **Strictly concave Binomial-Probit Tail GP (H2a & H2b)**: Verified positive tail shift on right-skewed exponential & rectified-normal constraints (`shift.mean() > 0.1`, `grad_norm < 1e-8`) and automatic Gaussian null shrinkage (`weight > 0.9`, `|shift| < 0.01`).
- **Finite-Horizon Deferral & Binding Certification**: Verified horizon-consistent exploration (`H = 1..10`), binding frontier replication overriding exploration when $H \le N_{\mathrm{cert}}$, and scale-invariant certification at both `HV = 0.60` and `HV = 0.01` (`Microgrid-BESS-24` regime).
- **Runtime Efficiency**: `HD-Sparse-20` `N = 500` completed in `38.2 s`; `N = 800` in `160.1 s` (`8.6×` faster than `OR-v14` `SHetKG`).
- **Measured Pre-Pilot Core Mechanism Verification Count**: `27` passing assertions/tests covering all 3 pillars end-to-end (`5` live dev-seed `100` smoke runs across `Het-RZDT2`, `HD-Sparse-20`, `ED-Staff-24`, `Microgrid-BESS-24`). Full empirical activation telemetry (`tau_eta3`, `basis_rate`, `n_seq_rep`, `n_admitted`, `u_beta_certified`) across all `1,130` dev runs will be appended immediately after Stage-2 dev pilot completion.
