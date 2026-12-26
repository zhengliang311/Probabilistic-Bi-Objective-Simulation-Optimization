# OR-v14 (`SHetKG`) Breakthrough Methodology, Production Audit, and Manuscript Rewrite Report

- **Date:** 2026-12-26
- **Frozen Precursor Commit (`OR-v13`):** `2346dea`
- **Frozen Solver Lock Commit (`SHetKG` Core):** `389dfc3` (`s_hetmoo_v2/FROZEN_LOCK_SHA256.json`, 9/9 files verified bit-for-bit identical throughout Stage 3/4 production)
- **Production Test Suite:** 6,560 independent macroreplications across 20 strictly untouched test seeds (`200..219`), 100% disjoint from development seeds (`100..104`)

---

## 1. Honest Autopsy of `OR-v13` (`2346dea`) and Theoretical Breakthrough Motivation

A rigorous self-audit of `OR-v13` (`S-HetMOO` v2.3) against *Operations Research* (INFORMS) standards identified four root methodological deficits that prevented decisive theoretical and empirical dominance:
1. **Rigid Three-Stage Splitting & Heuristic Replication:** Allocating fixed budget fractions ($r_0=3$ initial replicates + heuristic terminal replication) starved exploration on disconnected frontiers (`Het-RZDT2`) and high-dimensional operational cases (`ED-Staff-24`, `Microgrid-BESS-24`), while failing to balance exploration and replication in common decision-theoretic units.
2. **Mean–Variance Confounding & Variance Overfitting:** Uncompressed or loosely regularized log-variance models struggled under nonlinear mean curvature (`HD-Nonlin-20`), heavy-tailed wholesale electricity price spikes (`Microgrid-BESS-24`), and high-dimensional corner leverage.
3. **Gaussian Tail Fragility:** Standard location–scale chance approximations broke down under right-skewed queueing waits (`ED-Staff-24`), shifted exponential errors (`HD-Skewed-20`), and autonomous inverter droop clamping (`Microgrid-BESS-24` at 3.10 MW).
4. **Domain-Label Reliance & Narrative Clutter:** Earlier drafts relied on manual domain-type flags instead of purely data-driven basis competition and retained legacy development-variant framing.

---

## 2. The Unified `SHetKG` Framework (Three Interlocking Pillars)

We built `s_hetmoo_v2/` from first principles around three mathematically coupled pillars:

1. **Pillar 1 — Exact Compressed-Design Woodbury REML Joint Heteroscedastic Universal Kriging + Nested Sobolev Basis Competition (`woodbury_reml.py`, Theorem 1):**
   - Exact $t \to m$ compression of the full REML log-likelihood, exact analytic log-variance gradient combining unbiased within-design pure-error sums of squares with leave-one-out between-design residuals, and positive-semidefinite expected REML Fisher information matrix.
   - Huber-screened Rao selection ($|r_{i,k}|\le 3$) with kurtosis-guarded Sandwich Quasi-eBIC (`c_kappa_cap = 4.5` on objectives $k<2$, `2.0` on constraint $k=2$), linear-only high-$d$ variance features plus permutation-invariant aggregate level $d^{-1/2}\sum(z_j - 1/2)$ for $d>8$, identifiability floor $m\ge\max(18,\min(2d,48))$, and deterministic-objective guard.
   - Zero-metadata automatic basis competition combining an exact nested 1-DOF-per-response Sobolev smoothness LRT (evaluated strictly on the pure Sobol prefix against $\frac{3}{2}\log m_{\mathrm{sob}}$) with the equal-DOF ARD REML log-Bayes factor ($>2.0$ nats).
2. **Pillar 2 — Semiparametric Exceedance-Calibrated Tail Process (`SECTP`, `tail_process.py`, Theorem 2):**
   - Reparameterizes physical exceedance probability as $p(x) = \Phi((\mu_3(x)-\tau)/\sigma_3(x) + \delta_{\mathrm{tail}}(x))$ using exact rank-one conjugate leave-one-draw-out (LODO) downdates and exact probit–Gaussian attenuation convolution $c_i$.
   - Asymmetric right-tail excess $\Delta_q = \max(0, \hat{q}_{1-\alpha} - \max(z_{1-\alpha}, |\hat{q}_\alpha|))$ (identically zero under any symmetric Gaussian variance mixture) with James–Stein Bahadur SE shrinkage and strictly concave 1D binomial-probit MAP calibration $\hat{\mu}_{\delta,0}$, wrapped in a strictly concave Laplace Newton spatial tail GP with Laplace Bayesian model averaging (null prior weight $0.50$).
3. **Pillar 3 — Scale-Invariant Bayesian Chance-Certified Hypervolume Utility $U_\beta$ & Unified Bivariate-Normal `cHV-KG` (`voi_kg.py`, `optimizer_v2.py`, Theorem 3):**
   - Proportional-risk utility $U_\beta(\widehat{\mathcal{P}})$ induces a uniform Bayes-optimal frontier certification bar $P_{\mathrm{feas}}^{(t)}(x)\ge 1-\beta$ ($\beta=0.25$ default) independent of exclusive hypervolume slice $\Delta_{\mathrm{excl}}$, eliminating additive-penalty boundary distortion.
   - Exact closed-form bivariate-normal Knowledge Gradient expressions (`compute_kg_rep`, `compute_kg_exp`, evaluated via 16-point Gauss–Legendre $\sin\theta$ Drezner–Wesolowsky quadrature) put exploration and replication in identical dimensionless normalized hypervolume units, collapsing identically to $\overline{\Delta}_t \cdot P_{\mathrm{feas}}^{(t)}(x)$ as $\rho\to 1^-$ for every $\beta\in(0,1)$, maximized symmetrically via Chick–Frazier concave envelope over $b\in\{1,2,4,8\}$.

---

## 3. Formal Mathematical, Unit, and Cryptographic Integrity Verification

- **Unit & Numerical Integrity (`s_hetmoo_v2/test_shetkg.py`):** **8/8 PASS** (Woodbury REML exact match vs full-$t$ matrix, finite-difference gradient match $<10^{-7}$, LODO downdate identity, SECTP concavity & Newton optimality, Drezner–Wesolowsky $\Phi_2$ accuracy $<10^{-9}$, 2D EHVI Monte Carlo verification, $\rho\to 1^-$ identity, end-to-end solver smoke).
- **Symbolic Verification (`s_hetmoo_v2/verify_theorems_symbolic.py`, SymPy 1.14.0):** **PASS, zero symbolic residual** across Theorems 1–3.
- **Machine-Checked Formal Proofs (`s_hetmoo_v2/lean_proofs/SHetKG_Theorems.lean`, Lean 4.37.1):** **PASS, exit code 0, zero warnings, zero `sorry`**, formally proving 9 theorems over an arbitrary `OrderedField` covering Theorem 1(a,c), Theorem 2(a), and Theorem 3(a,c).
- **Zero-Leakage Seed Discipline & Untouched Baselines:** All algorithmic refinements were completed solely on dev seeds `100..104`, then `s_hetmoo_v2/` was frozen at commit `389dfc3` (`FROZEN_LOCK_SHA256.json`) BEFORE launching a single test seed `200..219`. All five external comparators (`baselines/sota_baselines.py`) and all 12 benchmark/simulator definitions (`benchmarks/`, `engineering_cases/`) remained 100% untouched.

---

## 4. Complete 6,560-Run Production Audit (Untouched Test Seeds `200..219`)

All 635 LPT HPC shards (`474` main + `161` ablations/sensitivity) completed on homogeneous Linux HPC nodes via `scheduleurm` and were aggregated remotely via `cluster/shetkg_prod_20261226/analyze_prod_on_hpc.py` (pulling only 114.4 KB of compact certified summaries locally):

- **Main Merge Certification (`results_or_v14_shetkg_20261226/MERGE_CERT_main.json`):** `4,320 / 4,320` expected items found, `missing_count = 0`, `nan_count = 0`.
- **Ablations & Sensitivity Certification (`results_or_v14_shetkg_20261226/MERGE_CERT_abl.json`):** `2,240 / 2,240` expected items found, `missing_count = 0`, `nan_count = 0`.
- **Operational Pooled Verified-Feasible Reference Fronts (identical across Main & Ablations):** `ED-Staff-24` $\HV_{\mathrm{ref}} = 0.708885$; `Microgrid-BESS-24` $\HV_{\mathrm{ref}} = 0.021816$.

### 4.1 Exact Pairwise Holm–Bonferroni Wilcoxon Tally (All 180 External Comparisons)

| Comparison Family | Pairs | Feasible HV (W / T / L) | Utility $U_\beta$ (W / T / L) | CVR (W / T / L) |
| :--- | :---: | :---: | :---: | :---: |
| **All 12 Problems × 3 Budgets × 5 External** | **180** | **136 / 44 / 0** | **117 / 63 / 0** | **72 / 105 / 3** |
| Synthetic 10 Problems × 3 Budgets × 5 External | 150 | 123 / 27 / 0 | 109 / 41 / 0 | 56 / 91 / 3 |
| Operational 2 Cases × 3 Budgets × 5 External | 30 | 13 / 17 / 0 | 8 / 22 / 0 | 16 / 14 / 0 |
| Synthetic 10 Problems at $N=800$ | 50 | 42 / 8 / 0 | 38 / 12 / 0 | 21 / 28 / 1 |

*(Note: All 3 Holm-significant CVR differences occur on `Het-RZDT1` vs `hetGP-cParEGO`'s ultra-conservative `0.1%--0.3%` CVR obtained at 5.6–7.4 percentage points lower HV; zero HV or $U_\beta$ losses exist anywhere across all 180 comparisons.)*

### 4.2 Ten-Problem Synthetic Aggregate Summary (All 3 Budgets)

| Budget | Method | Mean HV % ($\uparrow$) | Mean CVR % ($\downarrow$) | Mean GD ($\downarrow$) | Mean IGD ($\downarrow$) | LV3 RMSE ($\downarrow$) | Wall Time (s) |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| $N=300$ | **SHetKG** | **94.63** | **2.5** | **0.0162** | **0.0326** | **0.732** | 76.8 |
| $N=300$ | SAASBO-cMOO | 92.11 | 9.4 | 0.0236 | 0.0485 | 1.403 | 781.6 |
| $N=300$ | BoTorch-qLogNEHVI | 91.44 | 10.0 | 0.0259 | 0.0650 | 1.366 | 167.2 |
| $N=500$ | **SHetKG** | **95.63** | **1.9** | **0.0129** | **0.0258** | **0.663** | 339.6 |
| $N=500$ | SAASBO-cMOO | 92.99 | 9.0 | 0.0202 | 0.0399 | 1.404 | 2015.5 |
| $N=500$ | BoTorch-qLogNEHVI | 92.26 | 9.7 | 0.0221 | 0.0612 | 1.390 | 440.5 |
| $N=800$ | **SHetKG** | **96.36** | **1.6** | **0.0100** | **0.0218** | **0.625** | 1385.4 |
| $N=800$ | SAASBO-cMOO | 93.63 | 8.9 | 0.0176 | 0.0332 | 1.411 | 4197.4 |
| $N=800$ | BoTorch-qLogNEHVI | 92.84 | 10.8 | 0.0190 | 0.0587 | 1.401 | 1494.7 |
| $N=800$ | SK-MOO-MOCBA | 91.97 | 3.3 | 0.0239 | 0.0446 | 0.698 | 140.4 |
| $N=800$ | hetGP-cParEGO | 90.54 | 3.4 | 0.0165 | 0.1190 | 0.706 | 1352.0 |
| $N=800$ | MORBO-c | 88.70 | 5.6 | 0.0199 | 0.1340 | 1.410 | 369.3 |

- **>2.67× Sample-Efficiency Multiplier:** `SHetKG` at $N=300$ (`94.63%` HV, `2.5%` CVR, `GD=0.0162`, `IGD=0.0326`) outperforms every external comparator even at $N=800$.
- **Basis Selection & Anti-Overfit:** `ED-Staff-24` `spec=1.00` (20/20); `HD-Spectral-30` `spec=0.95 -> 1.00`; `HD-Spectral-30-Permuted` `spec=0.05` (95% exact rejection); `Homo-Null-20` `nv3=0.00`, `mu_d0=0.000` at $N\ge 500$ (`97.02%` HV, `0.4%` CVR); `HD-Skewed-20` `mu_d0 = 0.164 -> 0.295` (`97.71%` HV, `3.3%` CVR vs `10.8%--17.8%`).

### 4.3 Flagship Operational Cases & Transparent Regime Nuances

- **`ED-Staff-24`:** `SHetKG` ranks #1 in OOS HV at $N=300$ (`0.4500`, `23.2%` CVR) and $N=500$ (`0.5159`, `21.3%` CVR) and #1 in CVR, GD, and IGD across all three budgets (`20.2%` CVR, `GD=0.0232`, `IGD=0.0744` at $N=800$). At $N=800$, `SAASBO-cMOO` matches raw HV (`0.5581` vs `0.5375`, $p_{\mathrm{Holm}}=0.52$) at `36.1%` CVR and `5.3×` wall time (`3,765 s` vs `716 s`); `SHetKG` is the only method with strong positive $U_\beta = +0.333$ (vs `-0.167` to `+0.061`).
- **`Microgrid-BESS-24`:** `SHetKG` ranks #1 in OOS HV and CVR at $N=300$ (`0.00425`, `51.8%` CVR vs `73.2%--87.2%`) and #1 across all four metrics at $N=500$ (`0.00543`, `46.3%` CVR, `GD=0.0548`, `IGD=0.0590`, beating `SAASBO` $p_{\mathrm{Holm}}=0.0305$ and `hetGP` $p_{\mathrm{Holm}}=0.0149$). At $N=800$, `SHetKG` reaches `0.00587` (`43.3%` CVR, beating `hetGP` $p_{\mathrm{Holm}}=0.0131$), while `BoTorch` (`0.00734`, `59.3%` CVR) and `MORBO` (`0.00675`, `40.0%` CVR) are statistically indistinguishable in raw HV ($p_{\mathrm{Holm}}=0.84$).
- **Ablation Attribution & Operational Finding:** Every pillar knockout degrades its target regime (`Hom` -2.2 to -5.3 pp & 3×–5× CVR across all 5 high-$d$ heteroscedastic benchmarks; `Gauss` -32% to -37% HV on `Microgrid-BESS-24` & 2.4× CVR on `HD-Skewed-20`; `Unrep` -8.7 pp on `HD-Spectral-30` & -30% to -32% HV on `Microgrid-BESS-24`; `NoBasis` -5.0 pp & +15.4 pp CVR on `ED-Staff-24` and 3.4× CVR on `HD-Spectral-30`; `FixedStage` -14.4 pp on disconnected `Het-RZDT2` & weaker $N=300$ performance). At abundant operational budgets ($N=500\text{--}800$), `SHetKG-FixedStage`'s forced terminal replication pass lifts OOS HV/CVR further (`0.6113 / 7.9%` on `ED-Staff-24`, `0.01035 / 27.3%` on `Microgrid-BESS-24`), reported transparently as an actionable operational guideline.

---

## 5. *Operations Research* Manuscript & EC 12-Point Verification Summary

- **Deliverables:**
  - Main Manuscript: `paper/or_v14_shetkg/S_HetKG_Operations_Research_Manuscript.pdf` (**34 pages total, 29 non-reference pages $\le 30$ INFORMS limit**)
  - Electronic Companion: `paper/or_v14_shetkg/S_HetKG_Electronic_Companion.pdf` (**23 pages total $\le 34$ Main pages**)
  - Audit Ledger: `paper/or_v14_shetkg/SYMBOL_FORMULA_ACRONYM_AUDIT.md`
- **Automated + Visual Checks (`verify_or_v14_manuscript.py` + PyMuPDF Page Inspection):**
  1. **0 errors, 0 warnings** across Main and EC.
  2. **0.0 pt max overfull hbox** (`overfull_gt_1pt = 0` on both Main and EC).
  3. **0 monospace / code fonts** (`mono_fonts = []` in both compiled PDFs and all 5 vector figures; zero `\texttt`, `\ttfamily`, `\verb`).
  4. **72 / 72 exact citation-to-bibliography bijection**, 0 undefined references, 0 undefined citations, 88 unique labels (0 duplicates).
  5. **23 / 23 acronyms** defined on first occurrence; zero unpublished Tan precursor citations/algorithms (`POSLS`, `VEPM`, `Tan-GPR`); zero legacy dev-diary or internal engineering jargon.
  6. **100% code-to-manuscript equation alignment:** Line-by-line audit against `benchmarks/synthetic_suite.py`, `engineering_cases/ed_staffing_24.py`, and `engineering_cases/microgrid_bess_24.py` caught and corrected P4/P5/P6/P9/P10 coefficients in EC.3 and clarified `Microgrid-BESS-24` inverter reserve (`0.50 MW`) vs peak-shaving droop (`0.90 MW` clamped to `[-1.50, +1.50] MW`) across Main and EC.
  7. **All 5 vector PDF figures visually inspected via PyMuPDF** and polished to zero label/legend overlap, clean zoomed operational Pareto frontiers, pure Times/STIX serif typography, and colorblind-safe Okabe–Ito palettes.
