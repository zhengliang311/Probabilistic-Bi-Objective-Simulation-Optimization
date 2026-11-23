> 当前执行已转入 [2026-11-23 修订研究方案](Research_Plan_Revision_20261123.md) 与 [统一执行管线](Unified_Pipeline_Revision_20261123.md)。以下为 18e9e2e 历史计划。

# S-HetMOO Master Research Plan & Execution Pipeline (Phases 0–5)

**Date**: 2026-11-19  
**Target Journal**: *Operations Research* (INFORMS)  
**Primary Budgets**: $N_{\text{total}} \in \{300, 500, 800\}$ real simulation evaluations  
**Constraint**: Zero edits to any legacy file outside `s_hetmoo_2026/`.

---

## Phase 0 (Week 1): Tan Original Errata Reproduction & Archive

### Deliverables
1. `phase0_tan_errata/problems.py`:
   - Exact discrete RZDT1, RZDT2 ($d=5$, $x_j \in \{0,\dots,100\}$, 32 TPOS).
   - Exact discrete RZDT5 Fig. 1(c) true formula ($g_2 = (1 + \sum_{t=2}^5 x_t/5)/(1 + x_1/30)$) with both $\tau=0$ (13 TPOS, matching Fig. 1(c)) and $\tau=-0.04$ (12 TPOS, matching Table 1 `#TPOS=12`), plus the Appendix B typo formula as diagnostic reference.
2. `phase0_tan_errata/tan_gpr_kg.py`:
   - Fixes **all 10 MATLAB bugs (M1–M10)** and **all 6 `OldVersion_Python` bugs (P1–P6)**:
     - Exact integer-key coordinate alignment (M1, P2).
     - Exact Eq. (9a)/(9b) VEPM update without linear-index collision, double counting, or missing $\zeta_x$ (M2, M3, M4).
     - Partition ID skipping intercept index 0 (M5).
     - Full-dimension posterior covariance sampling (M6) and Word Algorithm 2 candidate generation around $P^{n-1}$ ($K_1=10, K_2=90$, P4).
     - Correct `f_t` row indexing for sampled candidates (M7) and monotone-stack Frazier–Powell–Dayanik (2009) Alg. 1 KG upper envelope (M8, P6).
     - No 40-point window index misalignment (M9) and no 2-decimal `round*100/100` objective collapse (M10, P3).
     - Real VEPM variance wired into posterior constraints (NO oracle $\sigma_3=0.05$ leak, P1) and Proposition 2 union with feasible sampled solutions including $\zeta_x$ (P2).
     - Word Section 5.1 exact budget: $N_0=11, N=100$ (**111 evaluations total**), $s_0=0.5$, $\Lambda_0 = 0.01$, $n_{\text{thr}}=20$.
3. `phase0_tan_errata/test_phase0_errata.py`: Automated `pytest` verification for M1–M10 & P1–P6.
4. `phase0_tan_errata/run_phase0_repro.py`: 10-seed benchmark comparing `GPR-KG (With VEPM)` vs `GPR-KG (No VEPM, fixed var0=0.01)` across RZDT1, RZDT2, RZDT5-Fig.1c ($\tau=0$ & $\tau=-0.04$), and RZDT5-AppB-typo; outputs summary CSV/JSON/Markdown and verification figures reproducing Word Table 1, Fig. 1, and Fig. 5.

### Acceptance Criteria
- All pytest checks pass.
- Under 111 evaluations (10 seeds), `GPR-KG (With VEPM)` matches or surpasses Word Table 1 on RZDT1 (IGD $\le 0.055$), RZDT2 (IGD $\le 0.103$, both branches $x_1 \in [0,15]$ and $[85,100]$ recovered), and RZDT5-Fig.1c (IGD $\le 0.005$), and strictly beats `No VEPM` under `var0=0.01` (reproducing the true mechanism of Word Fig. 5).

---

## Phase 1 (Weeks 2–3): Synthetic Benchmark Suite, Legitimate SOTA Baselines & Engineering Case Studies

### 1.1 Eight Synthetic Discrete Heteroscedastic Benchmarks ($d = 5 \to 50$)
1. `Het-RZDT1` ($d=5$, smooth heteroscedasticity, constraint variance ratio $\ge 25\times$).
2. `Het-RZDT2` ($d=5$, disconnected feasible Pareto front + misaligned boundary heteroscedasticity, ratio $\ge 36\times$).
3. `Het-RZDT5-Smooth` ($d=5$, based on true Fig. 1(c) formula + strong input-dependent variance).
4. `HD-Sparse-20` ($d=20$, integer box $\{0..10\}^{20}$, $|\mathcal{X}| = 11^{20} \approx 6.7\times 10^{20}$, active $s_\mu \le 6, s_\sigma \le 4$ with partial support misalignment + weak dense tail).
5. `HD-Sparse-50` ($d=50$, integer box $\{0..10\}^{50}$, $|\mathcal{X}| = 11^{50} \approx 10^{52}$, sparse main effects + pairwise interactions + weak dense tail).
6. `HD-Spectral-30` ($d=30$, ordered discrete profile with low/mid-frequency DCT structure + mandatory **coordinate-permutation adversarial control**).
7. `HD-Skewed-20` ($d=20$, exact same mean & variance structure as Gaussian counterpart, but right-skewed shifted Gamma/Weibull constraint tail to test quantile calibration).
8. `Homo-Null-20` ($d=20$, strictly homoscedastic null control to guarantee zero overfitting degradation).

### 1.2 Legitimate Same-Budget SOTA Baselines (Zero Fallback Shortcuts)
1. `BoTorch-qLogNEHVI` (real BoTorch `SingleTaskGP` + `qLogNoisyExpectedHypervolumeImprovement` + feasibility weighting).
2. `MORBO-c` (multi-trust-region local GP MOO adapted to discrete integer box + chance constraint).
3. `hetGP-cParEGO` (heteroscedastic log-variance GP + Chebyshev scalarization + chance constraint).
4. `SAASBO-cMOO` (sparse axis-aligned subspace prior GP for high-dimensional MOO).
5. `Tan-GPR-KG-Fixed` (errata-fixed Tan algorithm from Phase 0, direct lineage comparison).
6. `Pooled-S-MOO` (ablation: `S-HetMOO` with homoscedastic pooled variance).
7. `Oracle-Var-S-MOO` (diagnostic upper bound with true $\sigma_k(x)$ known).

### 1.3 Engineering Case Studies (Addressing Decision 3)
Because the original Changsha VISSIM dataset is no longer available, we adopt a **primary + backup** engineering strategy:
- **Primary Engineering Case — Official Unmodified 45D RESCO v1.0 `ingolstadt21` (SUMO)**:
  - Verify official 45-phase TLS XML hash (fixing the legacy 44D vs 45D drift).
  - Replace completed-vehicles-only average with **fixed-departure-cohort full-horizon delay** (adding residual delay/queue penalty for uncompleted vehicles to eliminate selection bias) + **equity objective** (90th-percentile cohort delay or Gini/CVaR delay, avoiding Atkinson's zero-delay singularity) + **total system CO2 emissions chance constraint** ($\Pr(\text{CO2} \le \tau) \ge 0.95$).
  - Inject **genuine stochastic travel-demand perturbation** (random log-normal / truncated-normal O-D demand scaling factor + microscopic seed per evaluation) so heteroscedasticity arises authentically from traffic congestion phase transitions.
  - Extract intersection adjacency graph from public `ingolstadt21.net.xml` to construct the zero-leakage **Graph Laplacian structural prior**.
  - Evaluate final recommended fronts with 30 independent out-of-sample (OOS) demand scenarios.
- **Candidate Alternative / Secondary Engineering Case Studies (Fast, Reproducible, High *OR* Relevance)**:
  1. **Multi-Stage Supply Chain / Multi-Echelon Inventory Control (`MEIO-20 / 30`)**: Discrete base-stock / order-up-to levels across a 20–30 node supply network under correlated non-stationary stochastic demand & lead times; bi-objective = (expected holding + ordering cost, service-level unfairness across regions / worst-region fill-rate shortfall), chance constraint = $\Pr(\text{total backorder/stockout cost} \le \tau) \ge 1-\alpha$; network topology directly yields a **directed supply-graph Laplacian prior**, and variance scales heterogeneously with stockout regimes (right-skewed!). Zero external license, milliseconds per simulation, classic *OR* flagship domain!
  2. **Hospital Emergency Department / Multi-Shift Staffing & Bed Allocation (`ED-Staff-24`)**: Discrete hourly staffing levels over a 24-hour cyclic shift profile ($d=24$, ordered periodic DCT/Fourier prior!) in a non-homogeneous Poisson queueing network; bi-objective = (staffing cost, mean patient waiting time), chance constraint = $\Pr(\text{95th-percentile boarding / LWBS rate} \le \tau) \ge 1-\alpha$. Naturally exhibits extreme congestion-induced heteroscedasticity and heavy right-skewed tails!
  3. **Alternative RESCO SUMO Network (`cologne8` 8-intersection or `arterial4x4` 16-intersection)**: Faster SUMO runtime than `ingolstadt21` if rapid multi-seed ablation is needed alongside `ingolstadt21`.
  - **Recommendation**: Run `ingolstadt21` (45D SUMO) as our headline traffic engineering study (direct continuity with Tan's urban signal control motivation), and optionally include `ED-Staff-24` (ordered cyclic profile -> Fourier/DCT prior) or `MEIO-24` (supply graph -> Graph Laplacian prior) as a fast second OR application if `ingolstadt21` runtime/heteroscedasticity needs reinforcement!

---

## Phase 2 (Weeks 3–5): `S-HetMOO` Core Prototype & Four Causal Go/No-Go Gates

### Architecture (`s_hetmoo/`)
- `skeleton.py`: Domain-declared orthogonal discrete Legendre/Hahn polynomial dictionary $\Psi$, optional DCT-II spectral basis (ordered profiles), optional Graph Laplacian eigenbasis (networks), plus Christoffel/leverage score computation.
- `surrogate.py`:
  - Stage-1 pure-error log-variance regression (cross-output Group-ElasticNet / sparse selection on within-design sample variances $S_{k,i}^2$ with null-protected homoscedastic shrinkage) + joint `hetGP` log-variance field $\hat{\eta}_k(x), v_{\eta,k}(x)$.
  - Inverse-variance weighted sparse Bayesian linear trunk + active-subspace Matérn-5/2 residual GP using replicate-aggregated sufficient statistics $(n_i, \bar{y}_i, \text{SSE}_i)$ and exact Woodbury updates ($O(m^3)$, $m \le 400$).
- `calibration.py`: Cross-validated standardized residual shrinkage upper quantile $\hat{q}_{1-\alpha}$ + 7-point 1D Gauss–Hermite feasibility probability $P_{\text{feas}}(x)$ integrating over both $\mu_3(x)$ and $\eta_3(x)$ epistemic uncertainty.
- `acquisition.py`: Discrete multi-trust-region candidate generation ($M=4$ Pareto-direction regions in active subspace $\hat{S}_\mu \cup \hat{S}_\sigma$) + numerically stable $\log\text{EHVI}_{\text{noisy}}(x) + \log P_{\text{feas}}(x)$ for new points competing directly against Woodbury rank-1 expected decision-risk reduction for grey-zone replicates ($P_{\text{feas}} \in [0.15, 0.98]$), running in $< 0.5\text{s/step}$.
- `finalist_ocba.py`: Stage-3 (last 10–12% budget) heteroscedastic OCBA-Feasibility refinement over at most $q=6\text{–}8$ predicted Pareto finalists.

### Hard Causal Go/No-Go Gates (5 seeds, $<2$ min/run)
- **Gate G1 (Pure-Error Micro-Rep vs $r=1$)**: On `HD-Sparse-20` ($N=500$), constraint $\log\sigma^2$-RMSE drops $\ge 40\%$ vs $r=1$ prequential residuals; on `Homo-Null-20`, HV degradation $< 2\%$ vs Pooled.
- **Gate G2 (Structured Compression + Trust Regions vs Full-Space GP)**: On `HD-Sparse-50` ($N=500$), true feasible HV significantly beats `BoTorch-qLogNEHVI` and `Tan-GPR-KG-Fixed`, with decision time $< 0.5\text{s/step}$.
- **Gate G3 (Explore–Replicate + Finalist OCBA vs Fixed-Rep / No-Rep)**: Same surrogate; adaptive explore–replicate + Stage-3 OCBA achieves higher true feasible HV and lower finalist CVR.
- **Gate G4 (Non-Gaussian Tail Calibration & Adversarial Controls)**: On `HD-Skewed-20`, shrinkage residual quantile cuts false-acceptance CVR by $\ge 50\%$ vs Gaussian plug-in without collapsing HV; permutation/dense adversarial controls show honest, graceful degradation.

---

## Phase 3 (Weeks 5–7): 1-to-1 Matched *Operations Research* Theory
- **Theorem 1**: Predictable-design non-asymptotic recovery bounds for weighted sparse mean & micro-replicated pure-error log-variance (explicit dependence on $s_\mu, s_\sigma, \sigma_s, \kappa_{\text{RE}}, r_0$, plus quantitative Remark contrasting $r_0=1$ bias floor vs $r_0 \ge 2$ zero-contamination decoupling).
- **Theorem 2**: Chance-margin error propagation & non-Gaussian quantile calibration coverage bound.
- **Theorem 3**: Large-discrete feasible hypervolume simple regret decomposition scaling with $(s_\mu + s_\sigma)\log M$ instead of $|\mathcal{X}| = L^d$.
- **Proposition 4**: Closed-form SNR & leverage threshold where replicating a frontier grey-zone design strictly beats exploring a new point.

---

## Phase 4 (Weeks 7–10): Full Confirmation Experiments (300 / 500 / 800 Budgets)
- Synthetic main suite: 8 benchmarks $\times$ 3 budgets (`300, 500, 800`) $\times$ 7 methods $\times$ 20 independent seeds + 6-way component ablation; paired Wilcoxon + Holm-Bonferroni tests; infeasible recommendations strictly zero-credited in HV.
- Engineering suite: 45D RESCO v1.0 `ingolstadt21` (and secondary OR case if selected), 300/500/800 budgets, 5–10 seeds + 30 independent OOS demand evaluations per final front.

---

## Phase 5 (Weeks 10–12): Fresh *Operations Research* Manuscript & Replication Package
- Clean 30-page OPRE manuscript + $\le 30$-page EC, 200-word equation-free abstract, equation-free introduction, no footnotes, double-blind ready, with one-click reproducible repository.
