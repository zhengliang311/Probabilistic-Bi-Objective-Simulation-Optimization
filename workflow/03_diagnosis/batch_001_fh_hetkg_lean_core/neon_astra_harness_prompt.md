# Neon Surgical Harness Contract — Round 1 (`batch_001_fh_hetkg_lean_core`)

**Role**: You are Codex (`gpt-6.3-astra`, `ultra`, `workspace-write`) implementing the lean, unified, *Operations Research*-grade **Finite-Horizon Heteroscedastic Multi-Objective Knowledge Gradient (`FH-HetKG`)** package under `s_hetmoo_2026/s_hetmoo_v3/`.

**Language**: Write all code, docstrings, comments, test output, and your final report strictly in **English**.

---

## 1. Strict File Whitelist & Anti-Drift Ban

- **ALLOWED TO CREATE / EDIT (ONLY under `s_hetmoo_2026/s_hetmoo_v3/`)**:
  1. `s_hetmoo_2026/s_hetmoo_v3/__init__.py`
  2. `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`
  3. `s_hetmoo_2026/s_hetmoo_v3/tail_gp.py`
  4. `s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py`
  5. `s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py`
  6. `s_hetmoo_2026/s_hetmoo_v3/runner_v3.py`
  7. `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py`
- **STRICTLY FORBIDDEN TO MODIFY**:
  - `s_hetmoo_2026/benchmarks/*`
  - `s_hetmoo_2026/engineering_cases/*`
  - `s_hetmoo_2026/baselines/*`
  - `s_hetmoo_2026/s_hetmoo_v2/*`
  - `s_hetmoo_2026/phase0_tan_errata/*`
  - Any existing `results_*` or `paper/` directory.
- **ZERO CHEATING / ZERO LEAKAGE**:
  - Never inspect benchmark names, domain metadata tags, or analytical truth inside the solver (`optimizer_v3.py`, `joint_hetgp.py`, `tail_gp.py`, `fh_chv_kg.py`).
  - Only use standard public problem interfaces: `problem.dim`, `problem.x_lower`, `problem.x_upper`, `problem.tau_e`, `problem.alpha`, `problem.hv_ref`, `problem.normalize(...)`, `problem.denormalize_to_int(...)`, `problem.simulate(x, rng)`.
  - ZERO hardcoded benchmark-specific branches, ZERO magic threshold cascades!

---

## 2. Clean Mathematical Architecture (Replace All 15 Ad-Hoc Heuristics of `v2`!)

Read `workflow/ROADMAP.md` and inspect `s_hetmoo_2026/s_hetmoo_v2/` (`woodbury_reml.py`, `tail_process.py`, `voi_kg.py`, `optimizer_v2.py`, `runner_v2.py`) ONLY to understand reusable interfaces and why `v2` had four concrete failure modes (`FixedStage > Full`, `Het-RZDT2` single-island trap, linear log-variance failure on nonlinear `ED-Staff-24`/`Microgrid-BESS-24`, and `1,385 s` wall time at `N=800`).

Build `s_hetmoo_v3/` cleanly from first principles with **3 lean core modules + 1 concise optimizer** (aim for crisp, readable, well-structured mathematical code — NO Huber clipping, NO forward Rao screening, NO Quasi-eBIC, NO kurtosis `4.5/2.0` caps, NO `d > 8` linear truncations, NO aggregate-level hacks, NO separate Sobolev LRT, NO arbitrary `0.50` BMA magic weight, NO 4-batch Chick–Frazier myopic loop!):

### Module 1: `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py` — Unified Compressed Woodbury–Laplace Joint Heteroscedastic GP
- **Orthogonal Basis Transform**: `box` ($z = u \in [0,1]^d$) vs `spectral` ($z = \mathrm{DCT\text{-}II}(u - 0.5)$, orthonormal). Basis competition uses **ONE exact REML marginal-likelihood Bayes factor** ($\sum_{k=0}^2 (\ell_{\mathrm{REML,spec}}^{(k)} - \ell_{\mathrm{REML,box}}^{(k)}) > 2.0$ nats) for $d \ge 8$ — zero separate Sobolev LRT!
- **Mean GP ($f_k \sim \mathcal{GP}(\mu_{k,0}, K_{f,k})$)**:
  - Kernel: $K_{f,k}(z, z') = \sigma_{f,k}^2 k_{\mathrm{M52}}(\|z - z'\|_{\boldsymbol{\phi}_k}) + \sigma_{\mathrm{lin},k}^2 (z-\bar{z})^\top(z'-\bar{z}) / d$ (full-$d$ ARD relevance weights $\boldsymbol{\phi}_k > 0$ with mild half-normal/log-normal shrinkage prior so irrelevant dimensions shrink cleanly to $\phi_{k,j} \to 0$).
  - Exact $t \to m$ compressed Woodbury REML using sufficient statistics $(n_i, \bar{y}_{i,k}, \mathrm{SSE}_{i,k})$:
    $$\mathbf{C}_k = \mathbf{K}_{f,k} + \operatorname{diag}\!\bigl(e^{\eta_{i,k}} / n_i\bigr) + \epsilon \mathbf{I}, \qquad \mathbf{P}_k = \mathbf{C}_k^{-1} - \frac{\mathbf{C}_k^{-1}\mathbf{1}\mathbf{1}^\top\mathbf{C}_k^{-1}}{\mathbf{1}^\top\mathbf{C}_k^{-1}\mathbf{1}},$$
    $$\ell_{\mathrm{REML}}(\boldsymbol{\theta}_k, \boldsymbol{\eta}_k) = -\frac{1}{2}\sum_{i=1}^m\bigl[(n_i-1)\eta_{i,k} + \mathrm{SSE}_{i,k} e^{-\eta_{i,k}}\bigr] - \frac{1}{2}\log|\mathbf{C}_k| - \frac{1}{2}\log(\mathbf{1}^\top\mathbf{C}_k^{-1}\mathbf{1}) - \frac{1}{2}\bar{\mathbf{y}}_k^\top\mathbf{P}_k\bar{\mathbf{y}}_k.$$
  - Exact analytic gradients for L-BFGS-B hyperparameter optimization (`maxiter <= 45`, warm-started across refits).
- **Nonparametric Latent Log-Variance GP ($\eta_k \sim \mathcal{GP}(\eta_{k,0}, \tau_{\eta,k}^2 K_{\eta,k})$)**:
  - Replaces the entire linear Huber/Rao/Quasi-eBIC pipeline in `v2`!
  - Given the current mean GP fit, extract exact Dubrule leave-one-out quantities at each unique design $i=1,\dots,m$:
    - $r_{i,\mathrm{LOO}} = (\mathbf{P}_k\bar{\mathbf{y}}_k)_i / P_{k,ii}$, total LOO variance $v_{i,\mathrm{tot}} = 1 / P_{k,ii}$, and epistemic mean-only LOO variance $v_{i,\mathrm{mean}} = \max(v_{i,\mathrm{tot}} - \lambda_i, 0)$ where $\lambda_i = e^{\eta_i}/n_i$.
  - Define the **exact coupled pure-error + LOO-marginalized log-likelihood** for the latent log-variance vector $\boldsymbol{\eta} \in \mathbb{R}^m$:
    $$\ell_{\mathrm{var}}(\boldsymbol{\eta}) = -\frac{1}{2}\sum_{i=1}^m\bigl[(n_i-1)\eta_i + \mathrm{SSE}_i e^{-\eta_i}\bigr] - \frac{1}{2}\sum_{i=1}^m\left[\log\!\bigl(v_{i,\mathrm{mean}} + e^{\eta_i}/n_i\bigr) + \frac{r_{i,\mathrm{LOO}}^2}{v_{i,\mathrm{mean}} + e^{\eta_i}/n_i}\right].$$
    *(Note: check carefully that when $v_{i,\mathrm{mean}} \gg e^{\eta_i}/n_i$, the leverage attenuation factor $\gamma_i = \frac{e^{\eta_i}/n_i}{v_{i,\mathrm{mean}} + e^{\eta_i}/n_i} \to 0$ automatically protects $\boldsymbol{\eta}$ from mean-misspecification contamination, while replicated points contribute exact unbiased pure-error weight $\frac{1}{2}(n_i-1)$!)*
  - Exact analytic gradient & positive-definite Fisher weight with respect to $\eta_i$:
    $$g_i(\eta_i) = \frac{1}{2}\bigl(\mathrm{SSE}_i e^{-\eta_i} - (n_i-1)\bigr) + \frac{1}{2}\gamma_i\!\left(\frac{r_{i,\mathrm{LOO}}^2}{v_{i,\mathrm{mean}} + e^{\eta_i}/n_i} - 1\right), \qquad W_i(\eta_i) = \frac{1}{2}(n_i-1) + \frac{1}{2}\gamma_i^2.$$
  - Solve the GP-penalized MAP $\hat{\boldsymbol{\eta}} = \arg\max_{\boldsymbol{\eta}} \ell_{\mathrm{var}}(\boldsymbol{\eta}) - \frac{1}{2}(\boldsymbol{\eta}-\eta_0\mathbf{1})^\top \mathbf{K}_\eta^{-1}(\boldsymbol{\eta}-\eta_0\mathbf{1})$ via damped Newton–IRLS (exact Woodbury/Rasmussen-Williams Laplace solver using $\mathbf{B} = \mathbf{I} + \mathbf{W}^{1/2}\mathbf{K}_\eta\mathbf{W}^{1/2}$, 5–10 steps, `< 2 ms`), yielding:
    - Exact Laplace log-marginal likelihood $\log \hat{p}(\mathcal{D} \mid \tau_\eta^2, \boldsymbol{\psi}, \eta_0) = \ell_{\mathrm{var}}(\hat{\boldsymbol{\eta}}) - \frac{1}{2}(\hat{\boldsymbol{\eta}}-\eta_0\mathbf{1})^\top\boldsymbol{\alpha}_\eta - \frac{1}{2}\log|\mathbf{B}|$;
    - Exact posterior mean and variance $\hat{\eta}(z_*), s_\eta^2(z_*)$ at any query $z_*$!
  - **Variance Kernel $K_\eta$ & Automatic Occam Homoscedasticity Collapse**:
    - IMPORTANT: Mean-active and variance-active coordinates can be disjoint (e.g., misaligned heteroscedasticity in `HD-Sparse` / `Het-RZDT`!). Therefore, let $K_\eta$ be a smooth ARD Matérn-5/2 kernel $\tau_\eta^2 k_{\mathrm{M52}}(\|z-z'\|_{\boldsymbol{\psi}})$ whose relevance weights $\boldsymbol{\psi}$ are initialized via a fast, completely principled 1-pass rank/correlation or marginal Laplace-evidence screen over $z_1,\dots,z_d$ (or L-BFGS-B optimization of $(\log \tau_\eta^2, \log \boldsymbol{\psi})$ on the exact Laplace log-marginal likelihood $\log \hat{p}$!), compared strictly against the exact homoscedastic null ($\tau_\eta^2 = 0$, $\eta \equiv \hat{\eta}_0$, where $\hat{\eta}_0$ maximizes $\ell_{\mathrm{var}}(\eta_0\mathbf{1})$ in 1D!).
    - **Occam's Razor / Exact Empirical Bayes Shrinkage**: Compute $\Delta_{\mathrm{het}} = \log \hat{p}_{\mathrm{het}} - \log \hat{p}_{\mathrm{null}}$ with a clean BIC-equivalent DOF penalty only if optimizing free lengthscales (or evaluate exact Laplace marginal likelihood with weak log-normal prior on $\log \tau_\eta^2$ and $\log \boldsymbol{\psi}$ so that on `Homo-Null-20`, $\tau_\eta^2 \to 0$ cleanly with near-zero false activation, while on `ED-Staff-24`, `Microgrid-BESS-24`, `HD-Sparse`, `HD-Nonlin`, `Het-RZDT1/2`, nonlinear and sparse variance fields are learned smoothly and accurately!).
    - Alternate 1–2 exact EM/coordinate passes: update mean GP given $\hat{\boldsymbol{\eta}}$, update $\hat{\boldsymbol{\eta}}$ given updated LOO residuals.
    - Deterministic-objective safety: if $\max_i \mathrm{SSE}_i = 0$ and residuals are near machine precision ($<10^{-10}$), clamp $\exp(\eta_k)$ smoothly to minimal jitter (e.g., $10^{-8}$) so `ED-Staff-24` deterministic labor cost ($k=0$) stays exact!
    - Also provide exact fast `recondition(model, U, n, ybar, sse)` (holding hyperparameters fixed and updating Cholesky + $\hat{\boldsymbol{\eta}}$ in `< 3 ms`) and `train_posteriors_and_lodo()` (exact LODO mean & variance for `tail_gp.py`).

### Module 2: `s_hetmoo_2026/s_hetmoo_v3/tail_gp.py` — Single Strictly Concave Semiparametric Probit Tail GP
- Models physical exceedance probability $p(x) = \Pr(G(x,\xi) > \tau) = \Phi(z_{\mathrm{base}}(x) + \delta(x))$, where $z_{\mathrm{base}}(x) = (\hat{\mu}_3(x) - \tau)/\hat{\sigma}_3(x)$.
- Uses exact Probit–Gaussian LODO attenuation convolution: for every individual draw $j=1,\dots,n_i$ at design $x_i$, $z_{ij}^{\mathrm{raw}} = (\mu_{3,-(i,j)} - \tau)/\sigma_3(x_i)$ and $c_i = \sigma_3(x_i) / \sqrt{\sigma_3^2(x_i) + v_{i,\mathrm{LODO}}}$, with exact strictly concave log-likelihood $\sum_{i,j} \log\Phi(s_{ij} c_i (z_{ij}^{\mathrm{raw}} + \delta_i))$ where $s_{ij} = 2 \mathbf{1}\{y_{3,ij} > \tau\} - 1$.
- Prior covariance in **ONE unified kernel**:
  $$K_{\mathrm{tail}}(z, z') = \sigma_0^2 + \tau_\delta^2 k_{\mathrm{M52}}\!\bigl(\|z - z'\|_{\boldsymbol{\phi}_3 / 1.5}\bigr)$$
  (where $\sigma_0^2$ absorbs global skewness shift like `HD-Skewed-20`, and $\tau_\delta^2 k_{\mathrm{M52}}$ absorbs spatially varying clamping like `Microgrid-BESS-24`!).
- Optimize $(\sigma_0^2, \tau_\delta^2)$ over a small clean canonical grid (including null $(0, 0)$) using **exact Laplace marginal likelihood** with clean Bayesian model averaging (uniform prior across null vs non-null — NO arbitrary nested heuristics!).
- **Support Competing Hypotheses H2a vs H2b via clean config flag `tail_mode`**:
  - `tail_mode="pure_binomial"` (**H2a**): Zero prior mean ($\mu_{\delta,0} = 0$), purely driven by the exact Binomial-Probit Laplace GP above!
  - `tail_mode="residual_score"` (**H2b**): Adds a single clean empirical-Bayes continuous LODO standardized-residual skewness shift $\hat{\mu}_{\delta,0} \ge 0$ (using exact positive-part empirical-quantile excess shrunk by its Bahadur SE, zero hand-tuned floors) as the prior mean of the same single Binomial-Probit Laplace GP!
  *(We will test BOTH H2a and H2b on dev seeds `100..104` in Stage 2 and keep the strictly better/simpler one.)*

### Module 3: `s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py` — Unified $U_\beta$, Closed-Form `KG_rep`, Exact 2D `EHVI`, and Finite-Horizon Deferral `FH-cHV-KG`
- Implement exact vectorized:
  1. `bvnorm_cdf(a, b, rho)`: 16-point Gauss–Legendre $\sin\theta$ Drezner–Wesolowsky quadrature (`< 1e-10` accuracy).
  2. `compute_ehvi_2d(mu1, sig1, mu2, sig2, pareto_f, ref_pt=(1.0, 1.0))`: exact Emmerich box-decomposition EHVI.
  3. `compute_kg_rep(delta_hv, q_feas, rho, beta_risk=0.25)`: exact closed-form bivariate-normal replication KG under scale-invariant $U_\beta$:
     $$\mathrm{KG}_{\mathrm{rep}}(x_i; \rho_i, \beta) = \frac{\Delta_i}{\beta}\Bigl[\Phi_2(z_i^*, q_i; \rho_i) - (1-\beta)\Phi(z_i^*) - \max(0, \Phi(q_i) - (1-\beta))\Bigr],$$
     $$z_i^* = \frac{q_i - \sqrt{1-\rho_i^2}\,\Phi^{-1}(1-\beta)}{\rho_i}.$$
  4. `compute_kg_exp(ehvi, q_feas, rho=None, beta_risk=0.25)`: when `rho=None` (multi-step limit $\rho \to 1^-$), returns exact `ehvi * Phi(q_feas)`; when `rho` is finite, evaluates the exact horizon-capped bivariate-normal expression.
  5. `select_bayes_optimal_frontier(f_norm, p_feas, beta_risk=0.25, ref_pt=(1.0, 1.0))`: exact Theorem 2(a) admission $P_{\mathrm{feas}} \ge 1 - \beta$ + Pareto non-dominance.
  6. `compute_certification_demand(delta_obs, q_feas, v_zeta, s2_3, sig2_3, s2_eta3, z_base, s2_delta, m_zeta, beta_risk, max_b=8, eps_cert=5e-4)`:
     - **THE KEY FINITE-HORIZON DEFERRAL ENGINE (Theorem 3)!**
     - For every observed design $x_i$ in the active frontier pool $\mathcal{A}_t$ (admitted points OR non-dominated near-feasible contenders with $\Delta_i > 10^{-3}$ and $P_{\mathrm{feas}}^{(t)}(x_i) \ge 0.15$), compute the exact projected marginal `KG_rep` after $b = 0, 1, \dots, b_{\max}$ additional replications (using exact rank-$b$ variance reduction of all three channels: mean $s_3^2$, log-variance $s_{\eta,3}^2$, and tail $s_\delta^2$).
     - Find the smallest $b_i^* \in \{0, \dots, b_{\max}\}$ such that the next marginal 1-step replication value drops below $\varepsilon_{\mathrm{cert}}$ (or $\mathrm{KG}_{\mathrm{rep}}(x_i; b=1) < \varepsilon_{\mathrm{cert}} \Rightarrow b_i^* = 0$).
     - Total adaptive certification capacity: $N_{\mathrm{cert}}(\mathcal{A}_t) = \min\bigl(\sum_{i \in \mathcal{A}_t} b_i^*,\; \lfloor 0.25 B \rfloor\bigr)$.
     - **Finite-Horizon Allocation Law** given remaining budget $H_t = B - t$:
       - **Exploration Slack ($H_t > N_{\mathrm{cert}}(\mathcal{A}_t)$)**:
         - Unobserved candidates $x \notin \mathcal{U}_t$ are scored by their **exact multi-step full-horizon value** $\mathrm{KG}_{\mathrm{exp}}^{(H_t)}(x) = \mathrm{EHVI}_t(x) \cdot P_{\mathrm{feas}}^{(t)}(x)$ (using $\tilde{s}_k(x) = s_k^2(x)/\sqrt{s_k^2(x)+\sigma_k^2(x)}$ — ZERO finite-$\rho$ suppression of undiscovered islands like `Het-RZDT2` Island 2!).
         - Observed designs are scored by exact **1-step** $\mathrm{KG}_{\mathrm{rep}}(x_i; \rho_i^{(1)}, \beta)$ (multiplied by no ad-hoc boost; replication fires early ONLY if it genuinely beats full-horizon exploration!).
       - **Binding Terminal Certification Window ($H_t \le N_{\mathrm{cert}}(\mathcal{A}_t)$)**:
         - Remaining budget is now strictly binding on certifying the active frontier!
         - Observed designs in $\mathcal{A}_t$ are scored by exact **1-step** $\mathrm{KG}_{\mathrm{rep}}(x_i; \rho_i^{(1)}, \beta)$ (plus if `adm_idx` is empty while plausible contenders exist, fall back cleanly to marginal `KG_rep` over top near-feasible contenders with $P_{\mathrm{feas}} \ge 0.15$!).
         - Unobserved candidates are scored by their **exact horizon-capped** $\mathrm{KG}_{\mathrm{exp}}(x; \rho_x^{(1)}, \beta)$ (which naturally vanishes for risky $n_i=1$ candidates that cannot be certified in remaining budget $H_t$!).
         - Pick $\arg\max$ between replication and exploration on identical normalized-HV utility units!
     - Also support clean single-flag ablations in `FHHetKGConfig`:
       - `horizon_mode`: `"finite_horizon"` (default `FH-HetKG`), `"myopic"` (time-blind baseline matching `v2` flaw), `"fixed_stage"` (rigid 17% init + 10% terminal stage ablation).
       - `use_heteroscedastic`: `True` / `False` (`FH-HetKG-Hom`).
       - `use_tail_gp`: `True` / `False` (`FH-HetKG-Gauss`).
       - `allow_replication`: `True` / `False` (`FH-HetKG-Unrep`).
       - `allow_spectral_basis`: `True` / `False` (`FH-HetKG-NoBasis`).
       - `tail_mode`: `"pure_binomial"` (H2a) vs `"residual_score"` (H2b).

### Module 4: `s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py` — Lean, Blazing-Fast Optimizer
- **Compact Initialization**: $m_{\mathrm{init}} = \min(\max(24, d + 6), \lfloor 0.14 B \rfloor)$ randomized Sobol designs (mapped to discrete lattice) + `6` maximin pure-error anchor replications (+6 evals, when `allow_replication=True`) so pure-error variance identification starts immediately on step 1 with minimal budget tax!
- **Fast Surrogate Cadence**: Full hyperparameter refit every `20` steps (when $m < 250$) or `35` steps (when $m \ge 250$), with exact `< 3 ms` fast Cholesky + Laplace reconditioning on intermediate steps.
- **Clean Vectorized Candidate Generator** (`n_candidates = 1000`):
  - 20% global Sobol/uniform discrete draws (guarantees asymptotic dense coverage for Theorem 4 almost-sure convergence!),
  - 60% ARD-weighted local perturbations around current Pareto + near-feasible parents (in active `box` or `spectral` basis),
  - 20% parent recombination/crossover.
  - Zero complex 4-stream ad-hoc mutation trees!
- **Speed Target**: Verify `N=800` on a 20D synthetic problem runs in **`< 150 s`** (at least `5×–9×` faster than `v2`!).

### Module 5: `s_hetmoo_2026/s_hetmoo_v3/runner_v3.py`
- Compatible with the exact same CLI / shard manifest format as `s_hetmoo_2026/s_hetmoo_v2/runner_v2.py` (supports `FH-HetKG`, all single-flag ablations, `FH-HetKG-PureBinTail`, `FH-HetKG-ScoreTail`, parent `SHetKG`, and all 5 untouched external comparators from `baselines/sota_baselines.py`).
- Atomic per-item checkpointing, `OMP_NUM_THREADS=1` / `MKL_NUM_THREADS=1` / `torch.set_num_threads(1)` single-thread worker isolation, exact OOS and analytical ground-truth evaluation (HV, CVR, GD, IGD, $U_\beta$, LV3 RMSE, wall time, replication counts, basis rate, `tau_eta3`).

---

## 3. Exact Verification Tests Required (`test_fh_hetkg.py`)

Implement and run `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -v` verifying:
1. **Exact Compressed Woodbury REML Match**: Compressed $m \times m$ REML matches naive full $N \times N$ REML to $< 10^{-9}$ with heterogeneous replications $n_i \in \{1,2,3,5\}$.
2. **Analytic Gradient Match**: Mean GP REML gradients AND Laplace log-variance GP gradients match central finite differences to $< 10^{-6}$.
3. **Automatic Homoscedasticity Occam Collapse**: On synthetic homoscedastic data ($d=20, m=80$), `JointHetGP` selects near-zero variance amplitude ($\tau_\eta \approx 0$) cleanly; on nonlinear heteroscedastic data (quadratic/queueing variance), `JointHetGP` recovers $\log\sigma^2(x)$ accurately with strictly lower LV RMSE than homoscedastic and linear variance models!
4. **Tail GP Strict Concavity & Optimality**: Probit–Gaussian LODO Newton–Raphson reaches gradient norm $< 10^{-8}$, collapses cleanly on Gaussian data, and shifts upward on right-skewed / clamped data.
5. **Exact Bivariate-Normal $\Phi_2$, 2D EHVI, & $\rho \to 1^-$ Identity**: `bvnorm_cdf` matches Monte Carlo/SciPy to $< 10^{-9}$; 2D `EHVI` matches 200k-sample MC; `compute_kg_exp(ehvi, q, rho=0.999999)` matches `ehvi * Phi(q)` to $< 10^{-5}$.
6. **Finite-Horizon Deferral Behavior**: Verify `compute_certification_demand` returns $N_{\mathrm{cert}} = 0$ on already-certified frontiers, returns positive $N_{\mathrm{cert}}$ on uncertain boundary frontiers, explores during slack ($H_t > N_{\mathrm{cert}}$), and switches smoothly to frontier certification as $H_t \le N_{\mathrm{cert}}$.
7. **End-to-End Fast Smoke & Speed Benchmark**: Run `FH-HetKG` on `Het-RZDT2` ($N=120$), `HD-Sparse-20` ($N=120$), and `ED-Staff-24` ($N=120$) — verify `total_evals == 120`, finite valid recommendations, zero NaNs, and wall time `< 15 s` each! Also benchmark one `HD-Sparse-20` `N=500` run and report exact wall time.

When complete, print a concise **English** report summarizing:
- Exact line counts (LOC) of every file in `s_hetmoo_2026/s_hetmoo_v3/`,
- Full pytest output & timing numbers,
- Any subtle mathematical/numerical edge cases encountered and how they were resolved cleanly.
