# Research Roadmap: Lean Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG`) for *Operations Research*

## 1. Verbatim Provenance & Ground-Truth Anchors

- **Repository & Active Branch**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Local Path: `e:\从Dell移动到X1\科研同行\谭真\OR投稿`
  - Active Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Frozen Precursor Snapshots: `c682a03` (`OR-v14` `SHetKG`, 6,560-run results on `200..219`), `cb47fc5` (full local archive snapshot).
- **Original Conception & Genesis Docs**:
  - [workflow/ORIGIN_GENESIS.md](ORIGIN_GENESIS.md)
  - [reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md](../reviews/codex_history_archive_20261227/DEEP_AUDIT_AND_LEAN_REDESIGN_PROPOSAL_20261227.md)
  - [s_hetmoo_2026/OR_v14_SHetKG_Breakthrough_and_Audit_Report.md](../s_hetmoo_2026/OR_v14_SHetKG_Breakthrough_and_Audit_Report.md)
  - Profile-space inspiration figures: `reviews/codex_history_archive_20261227/external_referenced_docs/微信图片_20260810075939_10882_65.png`, `微信图片_20260810075940_10883_65.png`.
  - **Unpublished Precursor Exclusion Rule**: Tan's unpublished Word drafts (`Section1and2/3and4/5and6(20221021)-Tan.docx`) are strictly internal writing/style reference only; ZERO citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), or experimental results from them may enter the final manuscript or Electronic Companion.
- **Frozen Benchmarks, Operational Simulators & External Comparators (100% Untouched — ZERO Edits Permitted)**:
  - Synthetic 10-problem suite (`s_hetmoo_2026/benchmarks/synthetic_suite.py`): `Het-RZDT1` ($d=5$), `Het-RZDT2` ($d=5$, disconnected two-island feasible PF), `Het-RZDT5-Smooth` ($d=5$), `HD-Sparse-20`, `HD-Sparse-50`, `HD-Nonlin-20`, `HD-Spectral-30` (DCT-ordered), `HD-Spectral-30-Permuted` (anti-overfit permutation control), `HD-Skewed-20` (non-Gaussian right-skewed constraint), `Homo-Null-20` (homoscedastic null control).
  - Real 24D operational simulators:
    - `ED-Staff-24` (`s_hetmoo_2026/engineering_cases/ed_staffing_24.py`): 24-hour Emergency Department nurse/physician shift staffing discrete-event queueing simulator ($\tau=0.75$ hr p90 wait, $\alpha=0.05$, nonlinear congestion heteroscedasticity & right-skewed wait times).
    - `Microgrid-BESS-24` (`s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`): 24-hour commercial microgrid battery dispatch simulator ($\tau=3.65$ MW feeder peak, $\alpha=0.05$, CAISO 2024 price spikes + 3.10 MW inverter droop clamping).
  - Five faithful published external comparators (`s_hetmoo_2026/baselines/sota_baselines.py` — NEVER simplify or modify!):
    1. `BoTorch-qLogNEHVI` (Daulton et al. 2021, *NeurIPS*; Ament et al. 2023, *NeurIPS*): exact noisy multi-objective LogNEHVI GP with feasibility weighting.
    2. `MORBO-c` (Daulton et al. 2022, *NeurIPS*): multi-trust-region high-dimensional constrained multi-objective BO.
    3. `SAASBO-cMOO` (Eriksson & Jankowiak 2021, *UAI*): sparse axis-aligned subspace Bayesian optimization adapted to constrained bi-objective SO.
    4. `hetGP-cParEGO` (Binois, Gramacy & Ludkovski 2018, *JCGS*): latent heteroscedastic GP with constrained ParEGO scalarization.
    5. `SK-MOO-MOCBA` (Ankenman, Nelson & Staum 2010, *OR*; Lee et al. 2010, *IIE Trans.*): stochastic kriging with MOCBA replication allocation.
  - Prior-version parent baseline (`s_hetmoo_2026/s_hetmoo_v2/`): frozen `SHetKG` (`OR-v14`, commit `389dfc3` / `c682a03`).
- **Compute Infrastructure (Slurm-Lease Only!)**:
  - `scheduleurm` Slurm-lease CPU nodes: `slurm_node001` through `slurm_node006` (6 × 96 physical cores = 576 cores, 192 GB RAM/node, `slurm_lease: true`, `slurm_lease_max_lease_cpus: 48` per node, routing via `scheduleurm-311linux`, shared `/home/zhengliang01/scheduleurm_work/.slurm_leases` broker using agent Python `/home/zhengliang01/scheduleurm_work/paper_b_runtime_20261016/bin/python`, task execution venv `/home/zhengliang01/shetmoo_venv/bin/python`).
  - **Hard Rule**: Dispatch ALL HPC compute tasks strictly to `slurm_node001..slurm_node006` via `scheduleurm` Slurm leases; NEVER use direct sudo/non-slurm `node001..007`; aggregate remotely and pull compact summaries only.

---

## 2. Scientific Problem & Lean Architectural Redesign (`FH-HetKG`, `s_hetmoo_v3/`)

### Core Thesis
Eliminate the 15 bolted-on engineering heuristics of `OR-v14` (`3,807 LOC`) and replace them with **ONE unified compressed probabilistic model** and **ONE finite-horizon Bellman deferral decision law** (~600–800 LOC core) backed by genuine *Operations Research* convergence and finite-horizon optimality theorems:

1. **Component 1 — Unified Compressed Joint Heteroscedastic GP (`joint_hetgp.py`)**:
   - Exact $t \to m$ sufficient-statistic Woodbury REML ($n_i, \bar{y}_{i,k}, \mathrm{SSE}_{i,k}$) with structured **Additive + ARD Matérn-5/2** mean GP $f_k \sim \mathcal{GP}(\mu_{k,0}, K_{f,k})$ AND **nonparametric shared-subspace GP log-variance field** $\eta_k = \log \sigma_k^2 \sim \mathcal{GP}(\eta_{k,0}, \tau_{\eta,k}^2 K_{\eta,k})$.
   - Fit $\boldsymbol{\eta}_k \in \mathbb{R}^m$ via exact **REML–Laplace penalized likelihood** combining unbiased within-design pure error $(n_i-1)\eta_{i,k} + \mathrm{SSE}_{i,k} e^{-\eta_{i,k}}$ with exact leave-one-out GP residuals, solved in 5–8 damped Newton–IRLS steps yielding analytic posterior covariance $\mathbf{V}_{\eta,k} = (\mathbf{K}_{\eta,k}^{-1} + \mathbf{W}_k)^{-1}$.
   - **Automatic Occam Shrinkage**: Select $(\tau_{\eta,k}^2, \text{basis} \in \{\text{box}, \text{DCT-II}\})$ (with spectral competition enabled for $d \ge 8$) strictly via **exact joint REML–Laplace marginal likelihood** (single unified Bayes factor combining REML likelihood, latent log-variance prior penalty, and Laplace determinant) — automatically collapses $\tau_{\eta,k}^2 \to 0$ on `Homo-Null-20` and captures nonlinear queueing/clamping heteroscedasticity on `ED-Staff-24` and `Microgrid-BESS-24` WITHOUT Huber clips, Rao screening, Quasi-eBIC, kurtosis caps, $d>8$ linear truncations, or Sobolev tests!
2. **Component 2 — Single Strictly Concave Binomial-Probit Tail GP (`tail_gp.py`)**:
   - Physical exceedance probability $p(x) = \Pr_\xi(G(x,\xi) > \tau) = \Phi\bigl(z_0(x) + \delta(x)\bigr)$ with $\delta \sim \mathcal{GP}(0, \sigma_0^2 \mathbf{1}\mathbf{1}^\top + \tau_\delta^2 K_\delta)$ trained on LODO-attenuated exceedance counts $(E_i, n_i)$ via strictly concave Newton–Raphson + Laplace marginal likelihood shrinkage (ZERO $\Delta_q$, ZERO James–Stein Bahadur, ZERO 1D MAP, ZERO hardcoded `0.50` BMA).
   - *Competing Hypothesis H2a vs H2b (to be tested cleanly on dev seeds `100..104`)*:
     - **H2a (Pure Binomial-Probit Tail GP)**: Uses only exact binary exceedances $(E_i, n_i)$ with kernel $\sigma_0^2 \mathbf{1}\mathbf{1}^\top + \tau_\delta^2 K_\delta$.
     - **H2b (Continuous+Binary Tail-Score Probit GP)**: Initializes the zero-mean prior shift with an exact parameter-free Cornish–Fisher / standardized-residual score sufficient statistic if binary counts alone are too sparse at $N=300$ on `HD-Skewed-20` ($\alpha=0.05$).
3. **Component 3 — Finite-Horizon Deferral & Certification-Capacity `FH-cHV-KG` (`fh_chv_kg.py`)**:
   - Scale-invariant Bayesian Chance-Certified Hypervolume Utility $U_\beta(\widehat{\mathcal{P}})$ ($\beta = 0.25$, uniform admission threshold $P_{\mathrm{feas}}^{(t)}(x) \ge 1 - \beta$).
   - **Horizon-Aware Exploration (`KG_exp`)**: With remaining budget $H_t = B - t$, an unobserved design $x \notin \mathcal{U}_t$ can receive up to $b = \min(b_{\max}, H_t)$ certification steps over the remaining horizon ($b_{\max} = 8$): when $H_t > b_{\max}$ (abundant horizon slack), its exploration value uses the exact multi-step Theorem 2(c) limit $\mathrm{EHVI}_t(x)\cdot P_{\mathrm{feas}}^{(t)}(x)$ (**eliminates the `Het-RZDT2` single-island trap!**); when $H_t \le b_{\max}$, it evaluates exact finite-horizon `KG_exp(x; rho^{(H_t)}, beta)` cleanly down to 1-step at $H_t = 1$.
   - **Deferral-Optimal Frontier Certification (`KG_rep`)**: Computes the exact adaptive certification demand $N_{\mathrm{cert}}(\mathcal{A}_t) = \min\bigl(\sum_{i \in \mathcal{A}_t} b_i^*,\; \lfloor \gamma_{\max} B \rfloor\bigr)$ ($\gamma_{\max} = 0.25$ anti-starvation ceiling) required to resolve the currently active frontier $\mathcal{A}_t$ (both admitted risky boundary points and high-marginal-HV near-feasible points).
     - When slack budget remains ($H_t > N_{\mathrm{cert}}(\mathcal{A}_t)$): exploration dominates (replications fire only for compact initial pure-error seeding or when immediate `KG_rep` strictly exceeds horizon-aware exploration -> eliminates mid-run obsolescence waste!).
     - When certification binds ($H_t \le N_{\mathrm{cert}}(\mathcal{A}_t)$): directly allocate each remaining evaluation to $\arg\max_{x_i \in \mathcal{A}_t} \mathrm{KG}_{\mathrm{rep}}(x_i; 1)$ whenever positive (exact Bayesian multi-objective chance-certification OCBA -> beats `FixedStage` on both `ED-Staff-24` and `Microgrid-BESS-24` AND beats it on low-noise synthetics where $N_{\mathrm{cert}}$ is tiny!).
   - **Terminal Recommendation Symmetry**: For symmetric cross-method evaluation against all 5 untouched external comparators and parent `SHetKG`, if zero designs pass internal certification (`n_admitted == 0`), return the single safest observed design (`argmax(q)`) as the operational recommendation while explicitly logging `n_admitted` and strict `u_beta_certified` (identically `0.0` when `n_admitted == 0`).
   - **Wall-Time Target**: Fast rank-1 conditioning + clean vectorized candidate search so $N=800$ synthetic wall time drops from `1,385 s` (`OR-v14`) to **`< 250 s`**.

---

## 3. Strict Dev / Confirmation Isolation & Hard Go/No-Go Acceptance Gates

- **Dev Split (Design & Hypothesis Selection ONLY)**: Seeds **`100..104`** (5 seeds).
- **Inspected Legacy Split (NEVER Reused as Untouched!)**: Seeds `200..219` (already inspected for `OR-v14` `SHetKG`).
- **Frozen Blind Confirmation Split (Touched ONCE After SHA-256 Freeze + Tier-1 & Tier-2 Audits!)**: Brand-new untouched seeds **`300..319`** (20 seeds) across all 12 problems × 3 budgets (`300, 500, 800`) × (Full `FH-HetKG` + 5 untouched external baselines + 5 internal ablations).

### Stage-2 Dev Hard Go/No-Go Gates (All Evaluated on Same Frozen `HEAD`, Dev Seeds `100..104`)
Before ANY confirmation launch on `300..319`, `FH-HetKG` MUST pass **ALL 5 gates simultaneously** on the full baseline + parent (`SHetKG` `v2`) + ablation matrix:
1. **G1 (Beat Parent `SHetKG` & `FixedStage` on Operational Cases)**: On `ED-Staff-24` and `Microgrid-BESS-24` ($N=300, 500, 800$), `FH-HetKG` achieves higher or statistically matching OOS HV & strictly higher $U_\beta$ / lower CVR than BOTH parent `SHetKG` AND `FH-HetKG-FixedStage`, AND beats all 5 external baselines (including `BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`) at $N=800$!
2. **G2 (Break the `Het-RZDT2` Trap)**: On `Het-RZDT2` ($N=300, 500, 800$), `FH-HetKG` exceeds `92%` HV (up from `83–85%`), beating `SAASBO-cMOO`, parent `SHetKG`, AND `FH-HetKG-Hom`.
3. **G3 (Zero Ablation Inversion)**: Across the full dev panel (`Het-RZDT2`, `ED-Staff-24`, `Microgrid-BESS-24`, `HD-Nonlin-20`, `HD-Skewed-20`, `Homo-Null-20`, `HD-Spectral-30`), NO single-flag internal ablation (`Hom`, `Gauss`, `Unrep`, `FixedStage`, `NoBasis`) beats `FH-HetKG` in overall multi-metric quality ($U_\beta$ and HV) on its target regime, and `Homo-Null-20` shows automatic Occam shrinkage (`< 1%` HV gap vs `Hom`, CVR $\le 1\%$).
4. **G4 (Lean Complexity & Speed)**: Core solver (`joint_hetgp.py` + `tail_gp.py` + `fh_chv_kg.py` + `optimizer_v3.py`) has ZERO ad-hoc threshold cascades and runs `N=800` in `< 300 s` mean wall time (at least `4×` faster than `OR-v14` `SHetKG`).
5. **G5 (Zero Cheating & Exact Theory Alignment)**: Passes independent `read-only` Codex forensic audit + ChatGPT Web `6.3 Astra Pro` Plan-Fidelity review before `300..319` confirmation.

---

## 4. Target *Operations Research* Theory & Publication Plan (Post-Confirmation)
1. **Theorem 1**: Exact $t \to m$ Woodbury–Laplace joint heteroscedastic GP compression and finite-sample posterior concentration (scaling with effective information gain $\gamma_N$, not $|\mathcal{X}| = L^d$).
2. **Theorem 2**: Bayes-optimal certification under scale-invariant $U_\beta$, exact closed-form bivariate-normal `KG_rep`, and multi-step $\rho \to 1^-$ limit identity (`Lean 4` machine-checked).
3. **Theorem 3 (Flagship OR Contribution)**: Finite-Horizon Deferral Dominance & Certification-Capacity Optimality Theorem (proving strict obsolescence waste of premature mid-run replication and optimality of horizon-aware deferral).
4. **Theorem 4**: Almost-sure Pareto recovery ($\mathrm{HV}\to\mathrm{HV}^*$, $\mathrm{GD}\to 0$, $\mathrm{IGD}\to 0$, $\mathrm{CVR}\to 0$) and finite-sample simple-regret decomposition.
5. **Manuscript & EC**: Upon `code_stage_complete`, hand off to `paper-writing-relay` anchored to published *Operations Research* benchmarks in `E:\从Dell移动到X1\OR-JOC文献` (Ankenman 2010, Salemi 2019, Wang 2025).
