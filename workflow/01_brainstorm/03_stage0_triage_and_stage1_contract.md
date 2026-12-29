# Stage-0 Triage Decision & Finalized Stage-1 Contract (`SCAP-HetKG`)

- **Date**: 2026-12-29
- **Reviewed Artifact**: [02_web_blueprint_stress_test_gpt.md](02_web_blueprint_stress_test_gpt.md) + [SCAP_Stage0_Review.md](attachments/SCAP_Stage0_Review.md) (25 pp.) + [SCAP_Stage0_Checks.py](attachments/SCAP_Stage0_Checks.py) (`EXIT = 0`)
- **Area Editor Ruling**: `CONDITIONAL_GO_STAGE_1 · HOLD_STAGE_2` (Tan-inherited pivot = `GO`, A/B/C competition = `GO`, confirmation seeds `300..319` = `KEEP SEALED`).

---

## Neon Triage of All 5 Stage-0 Findings

| Stage-0 Finding | Neon Verdict | Adopted Architectural / Theoretical Upgrade |
| :--- | :--- | :--- |
| **1. Clamped LODO variance estimator has 3 structural flaws** (missing $n_i$ scale, `+35.83%` clipping bias, `+24.20%` adaptive-stopping bias) | **ACCEPT 100% (`TRUE_DEFECT`)** | Replace completely with **precommitted fresh-block within-block SSE contrasts** $(k_b = r_b - 1, T_b)$, fitting Routes A (`CAP`), B (`CSGP`), and C (`HP`) under ONE shared strictly convex contrast negative log-likelihood $\ell(\eta) = \frac{1}{2}\sum_b[k_b \eta(x_b) + T_b e^{-\eta(x_b)}] + \mathcal{R}(\eta)$. |
| **2. Single 4–6D combined compression map misses misaligned variance axes & 6 anchors lack screening power** | **ACCEPT 100% (`TRUE_DEFECT`)** | Maintain **separate per-output mean and variance dictionaries**. Nominate variance coordinates ONCE per epoch via the exact compressed Gaussian log-variance score $s_i = \frac{1}{2}[S_i/v_i - (n_i-1) + d_i(a_i^2 - P_{ii})]$, $I = \frac{1}{2}\{\mathrm{diag}(n_i-1) + D(P\circ P)D\}$, and nuisance-adjusted score $(h_\perp^\top s)^2/(h_\perp^\top I h_\perp)$; deploy splits only after fresh forward contrast evidence. Initialize with 6 dispersed triplicates + 12 singletons (30 calls) + square-index mandatory fresh pairs ($j^2, j \ge 6$). |
| **3. Separate unattenuated exploration + heuristic deferral cannot guarantee elimination of `Het-RZDT2` / `FixedStage` failures** | **ACCEPT 100% (`MAJOR_UPGRADE`)** | Adopt **Architecture I (Convex Finite-Horizon Coverage-Loss Allocation)** minimizing $J(n) = D_{\mathrm{miss}}(n) + \frac{1}{4\beta}\sum_{i \in D} A_i e^{-z_i^2/2}\sqrt{v_i(n)/v_i(0)}$ under single budget $\sum_a c_a n_a \le H$ (naturally pricing openings $c_a=1$, repeats $c_a=1$, and shared variance-learning pairs $c_a=2$ on one common scale!) + **Architecture II (Integrated Two-Call Continuation KG Comparison)** at prespecified epochs using direct Gaussian posterior-mean draws $N(\mathbb{E}_t w, \Sigma - \Sigma_a)$. |
| **4. Theorems 1–4 require exact separation of predictive exceedance vs posterior feasibility, time-uniform fresh-contrast concentration, and finite-budget DP decomposition** | **ACCEPT 100% (`MAJOR_UPGRADE`)** | Adopt the exact replacement Theorems 1–4: (T1) declared-reference orthogonal GP + self-normalized martingale ridge error; (T2) time-uniform exponential supermartingale fresh-contrast concentration + Section 10A vanishing site blend; (T3) exact separation of $\theta(x)$, $\bar{\theta}_G$, and $p_G(x)$ + ridge-logistic prequential event expert + Section 11 Hoeffding site guard; (T4) deterministic strict-antichain DP finite-budget error decomposition + finite-set IGD/GD conversion + coupled-stream almost-sure recovery on finite lattice. |
| **5. Hostile-referee causal-attribution kill-test (`NoCrossSiteVarianceUpdate`) + historical $U_{\mathrm{cov}}$ ledger reconciliation** | **ACCEPT 100% (`ESSENTIAL_GATE`)** | Add **`NoCrossSiteVarianceUpdate`** as a mandatory 6th ablation/causal control in Stage 1 & Stage 2; rescore historical dev baseline reports under $U_{\mathrm{cov}}$ before Stage 2 comparisons; keep strict seed allowlist `100..104` in dev runner (blocking `300..319` at API boundary). |

---

## Immediate Execution Next Step
- **Round 18 (`batch_018_scap_hetkg_stage1_lean_build`)**: Dispatch Stage-1 isolated implementation (`s_hetmoo_2026/s_hetmoo_scap/`, ~880–950 LOC core + complete `test_scap_hetkg.py`) to **Codex `gpt-6.3-astra @ ultra` (`workspace-write`)**, verify all 11 mandatory Stage-1 tests (`pytest -W error`) + single-threaded $N=800$ wall time `< 200s` + independent `read-only` Codex forensic audit (`P0 = 0`) + 0-bytes diff on all frozen directories -> then immediately launch **Stage 2 via `scheduleurm` Slurm lease (`slurm_node001..006`)**!
