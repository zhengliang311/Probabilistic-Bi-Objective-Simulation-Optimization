# Neon Surgical Harness — Build `FH-HetKG` v4 (`s_hetmoo_2026/s_hetmoo_v4/`: Route A Flagship + Route B1 Ordinal Challenger)

**Role**: Primary Coder (`gpt-6.3-astra`, `ultra`, `workspace-write`) under Neon Surgical Harness. Reply strictly in **English**.

## 1. Mission & Architectural North Star
Read `workflow/ROADMAP.md`, `workflow/03_diagnosis/batch_002_dev_pilot_100_104/04_triage_decision.md`, `workflow/03_diagnosis/batch_002_dev_pilot_100_104/attachments/FH_HetKG_TierW_Review.md`, and `workflow/03_diagnosis/batch_002_dev_pilot_100_104/attachments/FH_HetKG_TierW_Checks.py` FIRST to ensure 100% mathematical fidelity to every derived equation and counterexample.

Build a **clean, lean (~900–1,200 LOC core), mathematically airtight** new package `s_hetmoo_2026/s_hetmoo_v4/` implementing **Route A (`FH-HetKG` v4)** plus the exact **1-switch competing challenger Route B1 (`FH-HetKG-Ord`)** and **1% reporting-risk cap variant (`FH-HetKG-Risk01`)**, leaving `s_hetmoo_v3/` and ALL protected directories **100% untouched**.

Every single P0 & P1 defect from Round 2 (`R2-1..R2-4`, `P1-01..P1-04`) MUST be solved cleanly from first principles:
- **Zero ad-hoc heuristic cascades** (NO Huber clipping, NO Rao screening, NO Quasi-eBIC, NO kurtosis caps, NO $d>8$ linear variance truncations, NO Sobolev LRT, NO divergent `log(psi/sqrt(6/d))^2` penalty, NO uncoupled LODO binary-only tail GP, NO prefix-cutoff demand, NO greedy global $1-\beta$ admission).
- **Target runtime**: `< 120 s` mean wall time at `B=800` (single-threaded BLAS, including simulation & refits; strictly `< 150 s` on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2`!).

---

## 2. Exact Module Architecture & Mathematical Specification (`s_hetmoo_2026/s_hetmoo_v4/`)

### Module 1: `s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py` (Pillar 1 + Pillar 2)
1. **Basis Transform**: `transform_basis(U, basis)` supporting `"box"` (`U`) and `"spectral"` (`dct(U - 0.5, type=2, norm="ortho", axis=-1)`).
2. **Sparse Additive + Interaction Heteroscedastic GP with Rank-$r$ Inducing Features & Online Conditioning (`ResponseGP`)**:
   - Mean kernel: $K_f(z, z') = s_f^2 k_{5/2}(z, z'; \phi) + s_{\mathrm{lin}}^2 (z_c^\top z_c')/d$.
   - Hyperparameter fit: on initial fit & basis-lock fit, optimize a fast tied-range isotropic GP (`maxiter=25`) first, then warm-start regularized ARD (`maxiter=45`; `maxiter=20` on subsequent geometric rebuilds). Standardize `y` internally during optimization for numerical stability across vastly different objective scales (`Microgrid` vs `ED` vs synthetic).
   - **Nested Pivoted-Cholesky Inducing Features + FITC Site Residual**:
     - Select up to $r_f = \min(m, 96)$ inducing points via exact pivoted Cholesky of $K_f$ (so $m \le 96$ is **100% exact full GP**).
     - Feature map $b(x) = K_{xZ} K_{ZZ}^{-1/2} \in \mathbb{R}^{r_f}$, site residual $d_i = \max(K_{ii} - b_i^\top b_i, 0)$ (shared across replicates at site $i$!).
     - Compressed Woodbury precision with $B_f = [\mathbf{1}, b]$, $D_{ii} = e^{\eta_i}/n_i + d_i + \text{jitter}$, $\Lambda = \mathrm{diag}(0, I_{r_f}) + B_f^\top D^{-1} B_f$:
       $$P = D^{-1} - D^{-1} B_f \Lambda^{-1} B_f^\top D^{-1}, \qquad \log|C| + \log(\mathbf{1}^\top C^{-1} \mathbf{1}) = \log|D| + \log|\Lambda|.$$
     - **Online $O(r_f^2)$ conditioning** between geometric rebuilds (`m` crossing `round(1.25 * m_last)`): rank-1 Cholesky update of $\Lambda$ and weighted mean RHS when adding a new site or incrementing $n_i$ at fixed features/variance — **ZERO $O(m^3)$ solves per step, ZERO $O(C m^2)$ candidate predictions!**
   - **Spike-and-Slab Sparse Nonparametric Log-Variance GP (`P1-01`)**:
     - $\eta_k(x) = a_k + I_k \tau_k u_k(x)$, with proper prior $a_k \sim \mathcal{N}(a_{0k}, s_{0k}^2)$ and $\tau_k \mid I_k = 1 \sim \text{half-normal}(1)$.
     - **CRITICAL**: Always retain common-scale uncertainty $\mathrm{Var}(a_k \mid \mathcal{D}) = (\mathbf{1}^\top W_k \mathbf{1} + s_{0k}^{-2})^{-1}$ EVEN WHEN $I_k = 0$!
     - Sparse additive+interaction Matérn variance kernel:
       $$K_\eta(z, z') = \tfrac12 \sum_{j=1}^d w_j k_{5/2}(|z_j - z_j'|/\ell) + \tfrac12 k_{5/2}\!\left(\sqrt{\sum_{j=1}^d w_j (z_j - z_j')^2}/\ell\right), \quad w_j \ge 0,\; \sum_j w_j = 1.$$
       Compute normalized relevance weights $w_j$ cleanly without ANY divergent `log(w_j / sqrt(6/d))^2` penalty (e.g., nonnegative standardized linear+quadratic score energy raised to power 1 or regularized softmax/simplex weights with finite prior!).
     - Represent $u_k(x)$ with up to $r_v = \min(m, 32)$ pivoted-Cholesky features $B_v(x)$ centered on the initialization design (`u = B_v @ theta_v`, $\theta_v \sim \mathcal{N}(0, I_{r_v})$). Optimize the exact penalized compressed REML objective in $\mathbb{R}^{r_v+1}$ via damped Fisher scoring / L-BFGS-B (**always well-conditioned, `< 2 ms`, NEVER crashes at `m=800`!**).
     - **Paired Prequential Predictive Log-Score Selection ($D_{k, t}$)**:
       - At each post-init draw $(x_t, y_{t,k})$ BEFORE updating the model, compute the one-step predictive log-density $\log \hat{p}_{1, t-1}(y_{t,k} \mid x_t)$ under the heteroscedastic slab vs $\log \hat{p}_{0, t-1}(y_{t,k} \mid x_t)$ under the common-scale null and accumulate $D_{k, t} = \sum_{s > t_0}^t [\log \hat{p}_{1, s-1} - \log \hat{p}_{0, s-1}]$.
       - Select $I_k = 1$ when $D_{k, t} > 0$ (after at least 12 post-init draws; before that, fall back to exact Laplace evidence without any divergent screen penalty). When `use_heteroscedastic=False`, fix $I_k = 0$ (still keeping common-scale uncertainty in $a_k$!).
     - Handle exact noiseless deterministic responses cleanly (if $\sum (n_i - 1) \ge 4$ and $\mathrm{SSE} == 0$, keep tiny noise floor `1e-8` with `I_k = 0`).

3. **Unified Single-Likelihood Non-Gaussian Constraint Models (`ConstraintModel`, `P1-02`)**:
   Implement **both** competing constraint observation laws under ONE clean interface (`predict_chance(U)` returning `(pi_prob, q_margin, local_V, local_J, grad_g, phys_log_var)` and `prequential_score_step(x, y3)`):
   - **Mode A (`tail_mode="tilt"`, Route A2 Flagship — Normalized Signed Threshold-Tilt Likelihood)**:
     $$z = \frac{\mu - \tau}{\sigma}, \quad s = 2\mathbf{1}\{y > \tau\} - 1, \quad g = z + I_\delta\bigl[a + (e^\kappa - 1)(z - z_\alpha) + u_\delta(x)\bigr], \quad f(y \mid x) = \phi_\sigma(y - \mu)\frac{\Phi(s g)}{\Phi(s z)}.$$
     - Exact compressed site log-likelihood using ONLY $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$:
       $$\ell_{G, i} = \ell_{N, i} + E_i (\log\Phi(g_i) - \log\Phi(z_i)) + (n_i - E_i)(\log\Phi(-g_i) - \log\Phi(-z_i)).$$
     - Low-rank centered spatial discrepancy $u_\delta(x) = B_\delta(x)\theta_\delta$ ($r_\delta = \min(m, 32)$) with proper zero-centered priors (`sd_a = 0.35`, `sd_u = 0.35`, `sd_kappa = 0.50`).
     - Fit `(a, kappa, theta_delta)` at geometric rebuilds using exact analytic gradients (`log_ndtr` + `erfcx` inverse Mills ratio) and compute exact Laplace Hessian/covariance $V_\delta$ in $\mathbb{R}^{r_\delta + 2}$. Between rebuilds, apply $O(r_\delta^2)$ online quadratic likelihood update per draw.
     - **Component-Wise Probability Averaging (NO single-Gaussian mixture collapse!)**:
       Compute exact posterior/prequential weights $(w_0, w_1)$ between Gaussian null ($I_\delta = 0$) and tilted model ($I_\delta = 1$) from the paired prequential predictive log-density $\sum_{s > t_0}^t \log[f_{\mathrm{tilt}, s-1}(y_s \mid x_s) / \phi_{\sigma, s-1}(y_s - \mu_{s-1})]$ (with Laplace marginal likelihood stabilization during early prefix), and compute chance feasibility by **averaging component probabilities directly**:
       $$\pi(x) = w_0 \pi_{\mathrm{null}}(x) + w_1 \pi_{\mathrm{tilt}}(x), \qquad q(x) = \Phi^{-1}(\mathrm{clip}(\pi(x), 10^{-12}, 1 - 10^{-12})),$$
       where each component integrates $(\mu, \eta, \delta)$ via 5-point Gauss–Hermite quadrature over $\eta$ (fast vectorized `(N, 5)`!).
     - **Exact Coherent One-Draw Fisher Information Matrix $J$**:
       $$J(\theta) = \frac{\phi(g)^2}{\Phi(g)\Phi(-g)} \nabla g \nabla g^\top + \sum_{s \in \{-1, +1\}} \Phi(s g)\,\mathrm{Cov}_N(\nabla_\theta \log f_N(Y) \mid s)$$
       computed analytically via exact truncated-normal moments of $Y \mid (Y > \tau)$ and $Y \mid (Y \le \tau)$! Verify numerically that when $a = \kappa = u_\delta = 0$, $J$ equals the exact Gaussian Fisher matrix $\mathrm{diag}(1/\sigma^2, 1/2)$ to `< 1e-10`!
     - Physical variance for `logvar3_rmse` diagnostics: $\sigma_{\mathrm{phys}}^2 = \sigma^2(1 - z d - d^2)$ with $d = \phi(z)(\Phi(g) - \Phi(z))/[\Phi(z)\Phi(-z)]$ (stably computed via Mills ratios).
     - When `use_tail_gp=False` (`Gauss` ablation): force $I_\delta = 0$ identically ($w_0 = 1, w_1 = 0$).
   - **Mode B (`tail_mode="ordinal"`, Route B1 1-Switch Challenger `FH-HetKG-Ord`)**:
     - Freeze ordered finite cutpoints $t_1 < \dots < t_J$ from initialization (3 distinct initialization quartiles of $G$ plus physical threshold $\tau$, deduplicated; choose two distinct central anchors $u < v$ distinct from $\tau$).
     - Model $P(G \le t_j \mid x) = \Phi(H_j(x))$ with $H(u) = (u - \mu)/\sigma$, $H(v) = (v - \mu)/\sigma$, positive increments $H_j - H_{j-1} = (t_j - t_{j-1})\exp(-\eta/2 + h_j(x))$ (renormalized between $u$ and $v$ with one fixed relative increment = 0), centered low-rank GP $h_j(x)$ with spike at $h \equiv 0$, exact categorical likelihood $\sum_{i, j} n_{ij} \log[\Phi(H_j(x_i)) - \Phi(H_{j-1}(x_i))]$, exceedance index $g(x) = -H(\tau; x)$, exact categorical Fisher info $J_G = \sum_j (\nabla P_j \nabla P_j^\top)/P_j$, and prequential log-score weighting vs the coarsened Gaussian null!
     - Physical variance imputation (for `logvar3_rmse` only): conditional truncated-normal total-variance formula across bins.

### Module 2: `s_hetmoo_2026/s_hetmoo_v4/block_allocation.py` (Pillar 3: Exact Two-Cover DP + Whole-Block Knapsack DP)
1. **Exact `bvnorm_cdf`, `compute_ehvi_2d`, `realized_utility`, `compute_exclusive_and_marginal_hv`** (reuse verified high-precision implementations from `s_hetmoo_v3/fh_chv_kg.py`).
2. **Exact Two-Cover Terminal Set Optimizer (`select_two_cover_frontier`, fixes `P0-01`)**:
   - Inputs: normalized objectives `f_norm (m, 2)`, posterior feasibility probabilities `pi (m,)`, optional pairwise joint failure matrix `both_bad (m, m)` (computed cleanly from the GP posterior correlation of $g(x_i), g(x_j)$ via `bvnorm_cdf(-q_i, -q_j, corr_ij)` so correlated failures are handled accurately!), `beta_risk = 0.25`, `max_exp_cvr: float | None = None`.
   - Shortlist: all sites with `pi >= 1 - beta_risk` and `f_norm < (1, 1)`. Apply **exact dominance-with-safety pruning**: discard $j$ ONLY if there exists $i$ with $f_1(i) \le f_1(j)$, $f_2(i) \le f_2(j)$, AND $\pi_i \ge \pi_j$ (so safer backups like `(0.20, 0.20, 1.0)` NEVER get pruned by risky dominators `(0.10, 0.10, 0.76)`!). If still $> 48$ points, keep the top 48 by individual utility + boundary coverage.
   - Run exact pair-state DP (`O(K^3)`) computing BOTH the **two-cover lower bound** and **companion upper bound** (`upper=True`), matching `FH_HetKG_TierW_Checks.py:two_cover_dp` exactly!
   - When `max_exp_cvr is not None` (e.g., `0.01` for `FH-HetKG-Risk01`): enforce $\sum_{j \in S} (1 - \mathrm{max\_exp\_cvr} - \pi_j) \le 10^{-12}$ via nondominated `(cost, reward)` labels (with conservative upward rounding onto a 128-bin grid ONLY if a state exceeds 64 labels, keeping exact/relaxed labels on the upper bound!). If no nonempty set satisfies `max_exp_cvr`, return empty certified set (`n_admitted = 0`, `empty_risk_cap = True`) and let `optimizer_v4.py` apply the symmetric safest-design operational fallback with `u_beta_certified = 0.0`.
3. **Whole-Block Certification-Capacity Knapsack DP (`whole_block_plan`, fixes `P0-02`)**:
   - Dyadic block grid $\mathcal{B}(H) = \{0, 1, 2, 4, 8, 16, 32, H\} \cap [0, H]$ (deduplicated, sorted; capped at `b_max_site = min(H, 32)` per site).
   - For each candidate site (existing $i \in \{1,\dots,k\}$, $k \le 24$; shortlisted openings $x \in \{1,\dots,M\}$, $M \le 48$):
     - Local resolution $\rho_b = \sqrt{\mathrm{clip}(1 - (a^\top V_b a)/(a^\top V a), 0, 1)}$ where $V_b = (V^{-1} + b J)^{-1}$ using exact coherent one-draw Fisher matrix $J$ (with fractional-knapsack internal risk price $\lambda \ge 0$ when `max_exp_cvr is not None`, $\lambda = 0$ when `max_exp_cvr is None`).
     - Existing site cumulative curve $K_i(b) = M_i(b) - M_i(0)$ using exact $\Phi_2$ option value (with matched objective-uncertainty update against frontier excluding $i$ if $i$ is on the frontier, or nonoverlapping exclusive/marginal cell $\Delta_i$).
     - New opening matched $b$-draw gross value $E_x(b) = M_x(\mathrm{EHVI}_2(\mu_1, \tilde{\sigma}_1(b), \mu_2, \tilde{\sigma}_2(b), \mathcal{F}), q_x, \rho_x(b))$ where $\tilde{\sigma}_k(b) = V_k / \sqrt{V_k + \nu_k / b}$ (**exact matched $b$-draw objective learning!**).
   - Exact forward & backward knapsack DP tables $F_{\mathrm{fwd}}[j, h]$ and $F_{\mathrm{bwd}}[j, h]$ over $h \in \{0,\dots,H\}$ (vectorized in NumPy, `< 1 ms`!):
     - Open winning new design $(x^*, b^*)$ iff $\max_{x, b \in \mathcal{B}\setminus\{0\}} [E_x(b) - (F_k(H) - F_k(H - b))] > 0$!
     - Otherwise, if $F_k(H) > 0$, replicate the existing site $i^*$ maximizing single-site exclusion loss $F_k(H) - \max_{h_1+h_2=H}(F_{\mathrm{fwd}}[i-1, h_1] + F_{\mathrm{bwd}}[i+1, h_2])$!
     - Clean ablation modes:
       - `horizon_mode="myopic"`: restrict $\mathcal{B} = \{0, 1\}$ (pure 1-step myopic KG without multi-draw blocks!).
       - `horizon_mode="fixed_stage"`: 17% Stage-1 (`r0=3`) + pure exploration until final 10% Stage-3 forced replication.
       - `allow_replication=False` (`Unrep`): disable replication (`K_i \equiv 0`).

### Module 3: `s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py` (Pillar 4: Search, Basis Lock, Temp Ref, Audit Draws)
1. **Initialization**:
   - Compact `m_init = min(max(24, d + 6), int(0.14 * B))` + `6` maximin pure-error anchor pairs in Full.
   - When `allow_spectral_basis=True` and $d \ge 12$: interleave `~25%` smooth low-frequency DCT-II Sobol profiles ($u = \mathrm{clip}(0.5 + Q^\top \mathrm{diag}((1+j^2)^{-1/2}) v, 0, 1)$ scaled to Sobol physical amplitude) with `~75%` scrambled box Sobol points (preserving pure box coverage in every dimension; pure box only when `allow_spectral_basis=False`!).
2. **Single Predictive Basis Lock**:
   - For $d \ge 8$ and `allow_spectral_basis=True`: during the prefix up to `t_lock = min(B // 3, max(2 * m_init, 64))`, maintain both `box` and `spectral` surrogates and accumulate exact paired one-step predictive log-score on identical sampled observations; at `t_lock`, **lock the winning basis ONCE** (never flip-flopping afterwards!).
3. **Two-Frame Projected Coordinate-Line Search + Local Polish (`P1-03`)**:
   - `C = 640` candidates: `20%` global Sobol/random + `65%` projected coordinate-line moves along both physical (`e_j`) and spectral (`Q^T e_j`, when `allow_spectral_basis=True`) ARD-weighted directions with **guaranteed nonzero lattice step** $|a| > 1 / (2 \|W v\|_\infty)$ (first lattice breakpoint + log-spaced larger step) plus physical collective-shift moves + `15%` parent recombination.
   - Parents include selected frontier, objective extremes, top-$\pi$ feasible designs, and top uncertain near-feasible designs.
   - Always include both objective extremes AND at least 2 remote/distant high-uncertainty designs in the top $M = 48$ opening shortlist passed to `whole_block_plan` (so disconnected islands like `Het-RZDT2` are NEVER starved out of the shortlist!).
   - Run 1 fast coordinate/spectral local polish pass around the top-4 openings in both frames before final `whole_block_plan`!
4. **Temporary Search Reference ($r^a$)**:
   - If the eligible in-box set (`pi >= 0.75` and `f < (1, 1)`) is empty, anchor $x_a$ at the observed site with highest $\pi$ (ties broken by distance to `[0, 1]^2`), define temporary reference $r^a_j = \max(1.0, \hat{f}_j(x_a) + s_j)$ (fixed initialization scale $s_j$ with floor `0.15`), and normalize BOTH exploration and replication to $r^a$ for that step. Return immediately to `(1.0, 1.0)` once any eligible in-box point exists! Terminal selection and evaluation ALWAYS use `(1.0, 1.0)`.
5. **$O(\sqrt{B})$ Full-Support Audit Draws (Theorem 4 Constructive Coverage)**:
   - At square-numbered post-init steps `k^2` for `k >= 5` (`25, 36, 49, 64, ...`, deducting remaining future audit draws from discretionary horizon $H$!), draw a uniform full-support integer design (disabled only in `Unrep`? No, enabled across all sequential modes so the policy matches Theorem 4 honestly — only ~10 draws at $B=300$ and ~20 draws at $B=800$!).
6. **Geometric Epoch Rebuild Schedule**:
   - Trigger global hyperparameter + inducing-feature rebuild at init end, basis lock, `m` crossing `round(1.25 * m_last)` (capped at max 45 steps between rebuilds), and terminal step $t = B$ (~12–16 rebuilds over `B=800`). Between rebuilds, use strictly $O(r^2)$ online rank-1 updates!

### Module 4: `s_hetmoo_2026/s_hetmoo_v4/runner_v4.py` & `s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/`
- `runner_v4.py`: runs all 9 v4 variants (`FH-HetKG`, `FH-HetKG-Ord`, `FH-HetKG-Risk01`, `FH-HetKG-Hom`, `FH-HetKG-Gauss`, `FH-HetKG-Unrep`, `FH-HetKG-Myopic`, `FH-HetKG-FixedStage`, `FH-HetKG-NoBasis`) plus untouched comparators if invoked, logging exact `u_beta`, `u_beta_certified`, `tau_eta3`, `prequential_D_var3`, `prequential_D_tail`, `basis_locked`, `basis_delta_pred`, `n_seq_rep`, `n_admitted`, `empty_risk_cap`, `two_cover_gap`, `padded_ref_steps`, `wall_breakdown`, and exact `total_evals == budget`.
- `cluster/fh_hetkg_v4_dev_20261227/build_v4_dev_pilot.py`: packages the `705`-run v4 dev panel (`seeds 100..104`, 17 cells × 8 common v4 variants + `NoBasis` on `ED-Staff-24` and `HD-Spectral-30`) into LPT Slurm-lease shards strictly restricted to `slurm_node001..slurm_node006`, plus a 1-item canary (`Microgrid-BESS-24|B300|FH-HetKG|s100` on `slurm_node001`), plus `source_bundle_fh_hetkg_v4_dev.tar.gz` and `SOURCE_MANIFEST_SHA256.json`.
- `cluster/fh_hetkg_v4_dev_20261227/analyze_v4_dev_on_hpc.py`: requires 100% `.done.json` receipts on BOTH the v4 shards AND the frozen untouched baseline/parent shards (`/home/zhengliang01/fh_hetkg_dev_20261227_results/dev_panel`), merges all 15 methods (`9` v4 variants + `SHetKG` + `5` external baselines = `1,215` runs across 17 cells × 5 paired dev seeds `100..104`), computes pooled OOS operational fronts across ALL merged arms, evaluates **ALL Gates G1–G4 + Route A vs Route B1 (`Ord`) + `Risk01` vs unconstrained + Gauss strict dominance check**, and writes `MERGE_CERT_v4_dev.json`, `v4_dev_summary.csv`, `v4_dev_vs_fh_hetkg.csv`, and `V4_DEV_GATE_REPORT.md`!

---

## 3. Strict File Whitelist & Zero-Modification Guard
You may ONLY create/edit files inside:
- `s_hetmoo_2026/s_hetmoo_v4/` (new package: `__init__.py`, `surrogate_v4.py`, `block_allocation.py`, `optimizer_v4.py`, `runner_v4.py`, `test_fh_hetkg_v4.py`)
- `s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/` (new packager & analyzer)

**STRICTLY FORBIDDEN (ZERO lines modified!)**:
- `s_hetmoo_2026/benchmarks/`, `s_hetmoo_2026/engineering_cases/`, `s_hetmoo_2026/baselines/`, `s_hetmoo_2026/s_hetmoo_v2/`, `s_hetmoo_2026/s_hetmoo_v3/`, `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/`.

---

## 4. Mandatory Deterministic Verification & Timing Gate Before Returning
Write a comprehensive test suite `s_hetmoo_2026/s_hetmoo_v4/test_fh_hetkg_v4.py` and verify **100% PASS**:
1. **All deterministic mathematical checks from `FH_HetKG_TierW_Checks.py`**:
   - Two-cover DP counterexamples (`(0.10,0.10, 0.76)` vs `(0.20,0.20, 1.00)` selects `{B}` with `0.64`; correlated 7-point risk-constrained DP matches exhaustive optimum `0.48768187` with valid lower `0.48743227` and upper `0.48822100`; exact 31-subset strip identity!).
   - Whole-block knapsack DP counterexample (`Delta=1, q=0, s2/sig2=0.075` yields `F_1(8) = 0.077324 > 0` and allocates the block instead of returning 0; knapsack DP matches exhaustive enumeration!).
   - Route A2 threshold-tilt likelihood integrates to `1.0` to `< 1e-12`, exceedance prob equals `Phi(g)` to `< 1e-12`, compressed site likelihood equals sum of raw log-densities to `< 1e-12`, recovers exact Gaussian Fisher info when $I_\delta = 0$ to `< 1e-10`, and captures sign-reversing discrepancy on `Exp(1)-1` (`delta(0) < 0` and `delta(z_0.05) > 0`!).
   - Route B1 ordinal likelihood sums to `1.0`, matches exact categorical Fisher info, and nests coarsened Gaussian null when $h \equiv 0$.
   - Rank-$r$ Woodbury REML with $r = m$ matches exact uncompressed full-$N$ REML to `< 1e-9`; online $O(r^2)$ update matches fresh feature-space refactorization to `< 1e-9`; common-scale uncertainty remains strictly positive when $I_k = 0$.
   - Component-wise probability averaging matches exact mixture (`0.811145` vs distorted projection `0.719196`).
   - Two-frame spectral proposals achieve near-0% rounding-back-to-parent collisions!
2. **End-to-End Integration & Runtime Gate (`G4` Local Verification)**:
   - Run `FH-HetKG` (`tilt`), `FH-HetKG-Ord` (`ordinal`), and `FH-HetKG-Risk01` at `B=120` on `Het-RZDT2`, `ED-Staff-24`, `Microgrid-BESS-24`, `HD-Skewed-20`, `Homo-Null-20` verifying `total_evals == budget`, finite outputs, zero exceptions.
   - Run **timed `B=800` single-threaded benchmark** on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2` (`seed=100`, single thread BLAS!) and verify **mean `B=800` wall time is STRICTLY `< 150 s`** (target `< 120 s`!) — reporting exact subsystem timing breakdown (`rebuild`, `online_update`, `candidate_pred`, `allocation`, `simulation`, `terminal`).
3. Run `python s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/build_v4_dev_pilot.py` and confirm clean manifest (`705` runs), Slurm-only `allowed_nodes`, canary, and `SOURCE_MANIFEST_SHA256.json`.
4. Confirm `git status` shows **0 modified files** outside `s_hetmoo_v4/` and `cluster/fh_hetkg_v4_dev_20261227/`.
