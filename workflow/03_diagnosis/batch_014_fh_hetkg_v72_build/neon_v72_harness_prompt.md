# Neon Surgical Harness — Build `FH-HetKG v7.2` (Shared 1D Chance-Crossing Two-Expert Aggregation + Report-Switching `Route R` Flagship vs Structural `Route S` Challenger)

You are executing the **Round 14 build** for `FH-HetKG v7.2` in repository `e:\从Dell移动到X1\科研同行\谭真\OR投稿` (base commit `cbda16d`, branch `codex/shetmoo-stage3-20261124`).

Read the full authoritative mathematical & engineering design in:
- `workflow/ROADMAP.md` (v7.2 north star)
- `workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/attachments/FH_HetKG_v7_2_Round13.md` (exact formulas, theorem contracts, scenario/copula/pricing specs, and runtime budget)
- `workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/attachments/FH_HetKG_R13_Diagnostics_extracted/RateKernel.py` (reference Dinkelbach fractional Snell kernel)
- `s_hetmoo_2026/s_hetmoo_v7_1/` & `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/` (frozen read-only reference for API conventions, frozen dependency hashing, and Slurm JSONL format)

## 1. Strict File Whitelist & Zero-Drift Anti-Cheating Contract

- **Create ONLY these 10 new files + 1 build report** (do NOT edit ANY existing file anywhere in the repo!):
  1. `s_hetmoo_2026/s_hetmoo_v7_2/__init__.py`
  2. `s_hetmoo_2026/s_hetmoo_v7_2/surrogate_v7_2.py`
  3. `s_hetmoo_2026/s_hetmoo_v7_2/allocation_v7_2.py`
  4. `s_hetmoo_2026/s_hetmoo_v7_2/optimizer_v7_2.py`
  5. `s_hetmoo_2026/s_hetmoo_v7_2/runner_v7_2.py`
  6. `s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py`
  7. `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/build_v7_2_mech_pilot.py`
  8. `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/build_v7_2_synth_pilot.py`
  9. `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/build_v7_2_dev_pilot.py`
  10. `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/analyze_v7_2_dev_on_hpc.py`
  11. Report output: `workflow/03_diagnosis/batch_014_fh_hetkg_v72_build/codex_v72_build_report.md`
- **Hard Bans**:
  - `git diff --stat HEAD` MUST remain completely empty (`0/18` protected directories touched, including `s_hetmoo_v7_1/` and `cluster/fh_hetkg_v7_1_dev_20261227/`).
  - ZERO benchmark-name branching, ZERO hard-coded staffing formulas / island coordinates / OOS labels / universal replication caps / padded references.
  - ZERO unpublished Tan precursor citations, comparators, or imports.
  - ZERO confirmation-seed (`300..319`) runs; enforce strict `DEV_SEEDS = [100, 101, 102, 103, 104]` guard in `optimizer_v7_2.py` and `runner_v7_2.py` (rejecting all 20 confirmation seeds!).
  - ZERO bundle exports (`.tar.gz`), ZERO git commits, ZERO HPC/Slurm job submissions during this build step.
  - ZERO external missing test fixtures (do NOT rely on `refined.json` from prior archive; `test_fh_hetkg_v7_2.py` MUST be 100% self-contained and pass under `pytest -W error` with 0 warnings!).

---

## 2. Exact Mathematical & Architectural Specifications

### 2.1 `surrogate_v7_2.py` — 1D Chance-Crossing Tail Model, Prequential Two-Expert Aggregation & Cached Incremental GP Algebra

1. **Retain Proven v7.1 Mean/Variance Core + Add Performance Optimizations (Target Pooled `B=800` `< 75 s`, Stretch `< 60 s`)**:
   - Keep the conditioned convex-weight kernel $K = A[(1-w)K_{5/2} + w XX^\top/(dc)]$, black-box noiseless objective equality detection, affine support check (`linear_out_of_support_count`), sparse $L_1$ + rank-24 Sobol-orthogonalized variance field, fixed-episode-start cavity information (`P1-A`), tail-neutral basis lock, and response-free `minimax` anchor design.
   - **Mandatory Runtime Optimizations**:
     - Cache fixed-feature matrices, cross-products, and Cholesky factorizations between hyperparameter fits.
     - For a frozen feature row $b$ and site precision increment $\Delta w$ during online updates, apply incremental rank-1 precision updates $\Delta w\,b b^\top$ and corresponding weighted-response vector updates (with PSD / factorization integrity check; trigger clean rebuild whenever features, basis, hyperparameters, or PSD check fail).
     - Batch candidate projections and avoid per-site Python `scipy.integrate.quad` loops on normal sites.
     - Keep separate detailed timing hooks so `optimizer_v7_2.py` records `rebuild`, `kernel_opt`, `var_fit`, `tail_fit`, `candidate_pred`, `scenario_build`, `allocation`, `online_update`, `simulation`, `terminal`.

2. **1D Chance-Crossing Tail Parameterization (Eliminates `_mixed_admission` 3D `96^3` Blow-Up Forever!)**:
   - Reparameterize the full tilted endpoint using $s = e^{\kappa/2} > 0$, $b = a / s$, so:
     $$z = (\mu - \tau) e^{-T(h)/2}, \qquad g = z_\alpha + s(z - z_\alpha + b), \qquad p_{\rm exc} = \Phi(g), \qquad p_{\rm exc} \le \alpha \iff z + b \le z_\alpha.$$
   - Normalized observation density (using log-CDFs in both tails):
     $$p(y) = \phi_{\mu, \sigma}(y) \left(\frac{\Phi(g)}{\Phi(z)}\right)^I \left(\frac{\Phi(-g)}{\Phi(-z)}\right)^{1-I}, \qquad I = \mathbf{1}\{y > \tau\}, \quad \sigma = e^{T(h)/2}.$$
     Keep exact sufficient-statistic compression $(n_i, \bar{y}_i, \mathrm{SSE}_i, E_i)$ at fixed parameters.
   - Fit directly in $(\mu, h, b, \kappa)$ using the exact transformed prior $p(b, \kappa) = s\,p_{\rm old}(sb, \kappa)$ (including the exact $+\kappa/2$ log-Jacobian term in the objective AND exact analytical gradients w.r.t. $(b, \kappa)$, verified by finite differences in pytest!).
   - **1D Scalar Admission Integral over $h$ ONLY** (`kappa` drops out of classification!):
     - Condition the joint Gaussian $(\mu, h, b, \kappa)$ on $h$ via PSD square-root loadings (to avoid Schur cancellation!). Let $m_\mu(h), m_b(h)$ and $2\times 2$ conditional covariance $C$ be the conditional moments of $(\mu, b) \mid h$, and $u(h) = e^{-T(h)/2}$.
     - Write $d(h) = u(h)(m_\mu(h) - \tau) + m_b(h)$ and $v(h) = u(h)^2 C_{\mu\mu} + 2 u(h) C_{\mu b} + C_{bb} \ge 0$ (evaluated via PSD square-root dot product $\|R [u, 1]^\top\|^2$ so $v(h) \ge 0$ identically!).
     - Admission probability:
       $$\pi_T = \mathbb{E}_h\!\left[\Phi\!\left(\frac{z_\alpha - d(h)}{\sqrt{v(h)}}\right)\right]$$
       (inclusive indicator $\mathbf{1}\{d(h) \le z_\alpha\}$ when $v(h) = 0$; exact deterministic-$h$ closed form when $V_{hh} = 0$; exact singular-support handling).
     - Evaluate via fast vectorized 1D Gauss-Hermite + adaptive interval subdivision near crossings (`0.75` boundary); whenever an error interval straddles `0.75`, run rigorous outward-rounded 1D interval-arithmetic subdivision on standardized normal probability intervals (accounting for tail mass) until classification resolves or explicitly increment `admission_unresolved_count`!
     - **NO interior third refit (`0 < lam < 1`) and NO 3D tensor quadrature anywhere!**

3. **Prequential Two-Expert Aggregation (Gaussian $G$ + Crossing-Tilted $T$)**:
   - Maintain **ONLY two deployable endpoint models**: Gaussian $G$ (`b=0, kappa=0`) and Crossing-Tilted $T$.
   - Initialize equal weights $w_{G, 0} = w_{T, 0} = 0.5$ (for `Gauss` ablation fix $w_G \equiv 1, w_T \equiv 0$).
   - Before each observation $Y_{3, t}$ at site $x_t$, compute each model's **integrated predictable exceedance probability** $p_{m, t}(1) = \mathbb{E}_m[\Phi(g)]$ (and $p_{m, t}(0) = 1 - p_{m, t}(1)$) — **NEVER** use admission $\pi_m$! (For $G$, $p_{G, t}(1) = \mathbb{E}_{\mu, h}[\Phi(z)]$ is a 1D integral over $h$; for $T$, $p_{T, t}(1) = \mathbb{E}_{\mu, h, b, \kappa}[\Phi(g)]$ is evaluated cleanly at the single observed site $x_t$ once per step!).
   - After observing $I_t = \mathbf{1}\{Y_{3, t} > \tau\}$, update strictly prequentially:
     $$w_{m, t+1} = \frac{w_{m, t} p_{m, t}(I_t)}{\sum_l w_{l, t} p_{l, t}(I_t)}$$
     (stored in log-space to avoid underflow, with safe floor ONLY against exact `0/0` NaN, verifying exact telescoping identity $L_{\rm agg} \le \min(L_G, L_T) + \log 2$!). Also monitor the existing CDF score in parallel purely as a logged diagnostic (do NOT use it as a second selector).
   - **Coherent Shared Latent Model Index**:
     - Marginal admission: $\pi = w_G \pi_G + w_T \pi_T$.
     - Joint pair failure probability (for two-cover terminal selector): $P(i, j \text{ both fail}) = w_G P_G(i, j \text{ both fail}) + w_T P_T(i, j \text{ both fail})$!
     - Count-experiment atoms: concatenate canonical symmetric PSD atoms of $G$ (log-weight $\log w_G + \log w_{G, \ell}$) and $T$ (log-weight $\log w_T + \log w_{T, \ell}$), updating them by the frozen bin likelihood and maximizing acquisition **ONCE after mixing**!
   - **Coupled Posterior Scenario Generator** (for Route R!):
     - Provide a clean method on the model triplet `(obj0, obj1, tail)` to draw $L$ deterministically stratified coupled posterior scenarios (`n_scenarios = 32` default, configurable for `L=64/128` checks) across a frozen site matrix `U_all` (current report $C$, alternative $D$, and all retained candidate jobs $j$):
       - Shared latent model index $m_\ell \in \{G, T\}$ allocating scenario mass strictly proportional to $(w_G, w_T)$ (stratified across $G$ and $T$ whenever both have positive weight, e.g. $L_G = \text{round}(w_G L)$ or exact weighted stratification so every scenario carries exact weight $w_\ell$ with $\sum_\ell w_\ell = 1$ and $\sum_{\ell: m_\ell=G} w_\ell = w_G$!).
       - Shared posterior GP draws across ALL sites in `U_all` for objective 0 (using Cholesky/SVD of posterior covariance across `U_all`, or exact low-rank feature posterior draws + residual diagonal), objective 1, and constraint $(\mu, h, b, \kappa)$ (exact shared feature-space posterior + local residual so spatial correlation between $C$, $D$, and every job $j$ is preserved!).
       - From each scenario $\ell$ and each site $i \in U_{\rm all}$: exact latent objectives $(f_{1, \ell i}, f_{2, \ell i})$ (normalized by `ref`), exact latent feasibility $c_{\ell i} = \mathbf{1}\{z_{\ell i} + b_{\ell i} \le z_\alpha\}$ (with $b_{\ell i} = 0$ on $G$-scenarios), and exact emission parameters $(\mu_{\ell i}, \sigma_{\ell i}, b_{\ell i}, \kappa_{\ell i}, f_{2, \ell i}, \nu_{2, i})$ so bin emission probabilities $p_{\ell k}$ for job $j$ are exact!
       - Also support exact per-job constraint bin probabilities on the shared scenario ensemble, ensuring no scenario emits `NaN` or negative probabilities!
   - **Fix `_safe_quantile` Overflow Warning**: Check candidate Newton step against the directional bracket in log-space BEFORE division, and handle zero error / zero density / singular support explicitly so `warnings.simplefilter("error")` passes with ZERO warnings!

---

### 2.2 `allocation_v7_2.py` — Shared Joint Screen, Route R (Report-Switching KG + Dinkelbach Price $\rho^*$), Route S (Single Obj-2 Sign), and 2×2 Factorial Controls

1. **Shared Discovery & Exact Pre-Polish Joint Retention**:
   - Keep 640 proposals, projected integer lines, and 4 polish origins.
   - Evaluate exact full-model `predict_menu` on the raw pool **BEFORE** choosing the 4 polish seeds; polish once; rank paid and fresh sites **jointly** (`screen_mode="joint"`).
   - Carry forward ALL Cycle-1/Cycle-2 numerical hardening from `allocation_v7_1.py` PLUS close BOTH deferred Round-12 P1s:
     - **Per-row** martingale residual eligibility mask in `_local_increments` (do not let one high-residual row disable stable martingale decomposition on accurate rows!).
     - Exact flat-opening preservation in `_forward` (when objective noise is zero and all reachable states stay on one side of `1 - beta`) AND exact integer deletion comparison for `Commit` whenever ordinary-scale deletion values are near-tied!

2. **Route R — Report-Switching Knowledge Gradient & Symmetric Adaptive Opportunity Pricing ($\rho^*$)**:
   - **Frozen Local Report Library**:
     - Let $C$ = current paid report indices (from `select_two_cover_frontier`).
     - Let $D$ = alternative paid report maximizing the current two-cover lower strip score after removing $C$'s largest exclusive physical-HV contributor (chosen once by physical geometry; empty if $C$ is empty).
     - For each retained job $j$ (paid or unopened):
       - Base reports always available at $t = 0$: deduplicated $\{\emptyset, C, D, C \setminus \{j\}\}$.
       - Post-purchase insertions: $\{C \cup \{j\}, D \cup \{j\}, \{j\}\}$ (with deterministic dominated-point cleanup per fixed site set using current predicted means? Keep fixed site-ID sets frozen at the review; `U_\beta(S; \ell)` automatically computes exact physical HV of the feasible nondominated subset of $S$ in scenario $\ell$ and exact exclusive deletion penalty of every infeasible member $i \in S \setminus F_\ell$, matching `fh_chv_kg.py` verbatim!).
       - If $j$ is **paid**: $\mathcal{R}_j(0) = \mathcal{R}_j^+$ (all deduplicated reports available at $t = 0$).
       - If $j$ is **unopened**: $\mathcal{R}_j(0) = \{\emptyset, C, D\}$ (cannot report an unpaid site!), and $\mathcal{R}_j(n) = \mathcal{R}_j^+$ for all $|n| \ge 1$.
     - Compute exact physical realized utility $u_{\ell S} = U_\beta(S; \ell)$ for every distinct report $S$ across all $L$ scenarios once per review!
   - **Count-State Beliefs & Report Envelope (Log-Domain Safe!)**:
     - For each job $j$ and scenario $\ell$, compute exact 4-symbol emission probabilities $p_{j, \ell, k}$:
       - Default `obs_code="constraint4"`: targeted 4 constraint bins (`exceed`, `high_safe`, `mid_safe`, `deep_safe`, using `_safe_quantile` + `_posterior_edge` targeted admission re-split when needed, matching v7.1's `PartitionSpec`!).
       - Challenger `obs_code="joint_copula"`: 4 joint symbols crossing $I = \mathbf{1}\{Y_3 > \tau\}$ and $M = \mathbf{1}\{Y_2 > m_{2, 0}\}$ (where $m_{2, 0}$ is frozen at episode start!). For scenario $\ell$, $a_\ell = \Pr(I=0 \mid \ell)$, $b_\ell = \Pr(M=0 \mid \ell)$ from fitted marginals; Gaussian copula $p_{00} = \Phi_2(\Phi^{-1}(a_\ell), \Phi^{-1}(b_\ell); \rho_c)$ (handling $a_\ell \in \{0, 1\}$ or $b_\ell \in \{0, 1\}$ by exact marginal limits!), $p_{01} = a_\ell - p_{00}$, $p_{10} = b_\ell - p_{00}$, $p_{11} = 1 - a_\ell - b_\ell + p_{00}$. Fit scalar $\rho_c \in [-0.95, 0.95]$ strictly prequentially by joint-symbol log-score on completed **first-draw** training histories (integrated over latent scenarios, never future outcomes!) for `FH-HetKG-R-Joint`, and fix $\rho_c = 0.0$ for nested control `FH-HetKG-R-Joint0`!
     - Contract log-likelihoods cleanly over `COUNT_GRIDS[h]` ($N \le 495$) in log-domain (`log_w + log_p @ N.T`, stabilized per state `n`, handling `-inf * 0 = 0` identically to `_posterior`!) to get posterior weights $w_{j, \ell}(n)$, transition kernels $P_{j, k}(n)$, and report envelopes:
       $$V_j(n) = \max_{S \in \mathcal{R}_j(n)} \sum_\ell w_{j, \ell}(n) u_{\ell S}, \qquad V_j(0) = \max_{S \in \mathcal{R}_j(0)} \sum_\ell w_\ell u_{\ell S}.$$
     - *Zero-Illusion Property*: Verify in tests that whenever one report $S^*$ is optimal at every node, $\mathbb{E}[V_j(N_T)] - V_j(0) = 0$ identically!
   - **Dinkelbach / Fractional Snell Adaptive Price Solver (`solve_rate_stopping`)**:
     - Following `RateKernel.py` (with full log-domain safety, bracket safeguard, and exact stopping on tie `R - rho * E <= V_j(n)`):
       - Initialize $\rho = \max_{j, 1 \le b \le h} (\mathbb{E}[V_j(N_b)] - V_j(0)) / b$.
       - If $\rho \le 0$ and $Z(0) \le 0$: return zero-certified-value exploration flag cleanly!
       - Iterate backward induction computing `(W_j(n; rho), D_j(n; rho))` across all $J$ jobs simultaneously in vectorized NumPy (`~5–10 ms`!), compute $G_j = W_j(0) - V_j(0)$, $D_j = D_j(0) \in [1, h]$, $Z_j(\rho) = G_j - \rho D_j$, $j^* = \arg\max_j Z_j(\rho)$ (tie-break deterministically by fixed `site_keys`!).
       - Maintain bracket `[lo, hi]` (`lo = max(lo, G[j*]/D[j*])`, `hi = min(hi, rho + max(0, Z[j*]))` since slopes $\in [-h, -1]$ gives $|\rho - \rho^*| \le |Z(\rho)|$!), stop when $|Z(\rho)| \le 10^{-12} \max(1, \rho)$ (or exact bracket convergence), returning exact `rate = rho*`, `fixed_rate`, `residual = Z(rho*)`, `dinkelbach_iters`, `job = j*`, `stop_mask`, and an LP dual verifier helper for tests!
   - **Clean 2×2 Factorial + Challengers Support**:
     - `payoff="report"` vs `payoff="geometric"` (existing v7.1 geometric local reward $L_j(n)$),
     - `pricing="rate"` (Dinkelbach $\rho^*$) vs `pricing="integer"` (exact v7.1 `SingleH` integer deletion portfolio $F_{-j}(c)$) vs `pricing="commit"` (fixed-duration commitment maximizing $g_j(b)/b$ for report payoff, or static integer portfolio for geometric),
     - `single_obj2_sign=True` (**Route S**: exact single objective-2 first-draw sign $B_\pm(u, t)$ with correlation $\rho_t = v / (s_t \sqrt{v + \nu})$ and exact zero/unit correlation limits; objective 1 integrated analytically; no mark when $v_2 == 0$!),
     - `force_one_draw=True` (`FH-HetKG-R-OneDraw`: executes exact Route R root selection, buys 1 draw, forces immediate replan!).

---

### 2.3 `optimizer_v7_2.py`, `runner_v7_2.py`, Builders & HPC Analyzer

1. **Registered 11 Arms for Mechanism Identification Panel (`FH_HETKG_V72_VARIANTS`)**:
   - `FH-HetKG-R`: Report-switching + Dinkelbach rate $\rho^*$ + 4 constraint bins (Flagship!)
   - `FH-HetKG-RewardOnly`: Report-switching + `SingleH` integer deletion portfolio + 4 constraint bins
   - `FH-HetKG-PriceOnly`: Geometric payoff + Dinkelbach rate $\rho^*$ + 4 constraint bins
   - `FH-HetKG-Control`: Geometric payoff + `SingleH` integer deletion portfolio + 4 constraint bins (shared v7.2 law & exact joint screen)
   - `FH-HetKG-S`: Route S — Geometric payoff + `SingleH` integer deletion portfolio + single obj-2 first-draw sign
   - `FH-HetKG-R-Joint`: Route R + 4-symbol $(I, M)$ Gaussian copula (prequentially fitted $\rho_c$)
   - `FH-HetKG-R-Joint0`: Route R + 4-symbol $(I, M)$ code with fixed $\rho_c = 0.0$
   - `FH-HetKG-R-Commit`: Route R report payoff + fixed-duration commitment ($b^* = \arg\max_b g_j(b)/b$)
   - `FH-HetKG-R-OneDraw`: Route R + force 1 draw then replan
   - `FH-HetKG-R-Gauss`: Route R with Gaussian-only endpoint ($w_G \equiv 1$)
   - `FH-HetKG-R-Hom`: Route R with homoscedastic constraint variance
   *(Also register standard Stage-2E ablations `FH-HetKG-R-Unrep`, `FH-HetKG-R-FixedStage`, `FH-HetKG-R-NoBasis`, and `FH-HetKG-S-Commit`, `FH-HetKG-S-Gauss`, `FH-HetKG-S-Hom` so `build_v7_2_synth_pilot.py` and `build_v7_2_dev_pilot.py` work seamlessly without code changes!)*

2. **Exact Telemetry & Validators (`runner_v7_2.py` & `analyze_v7_2_dev_on_hpc.py`)**:
   - Compute `V72_SOURCE_SHA256` over the 6 `s_hetmoo_v7_2/*.py` files and bind to every record and receipt.
   - Log exact raw CVR counts (`n_oos_viol`, `n_rec`) so `analyze_v7_2_dev_on_hpc.py` reports BOTH float `cvr_mean` AND exact `Fraction` mean of per-seed fractions (`cvr_exact_num`, `cvr_exact_den`, fixing the binary64 `0.010000000000000009` Null rounding!).
   - Log detailed wall breakdown (`rebuild`, `kernel_opt`, `var_fit`, `tail_fit`, `candidate_pred`, `scenario_build`, `allocation`, `online_update`, `simulation`, `terminal`), two-expert weight telemetry (`w_T_final`, `w_T_history`, `expert_logloss_G`, `expert_logloss_T`, `expert_logloss_agg`), copula telemetry (`copula_rho_final`, `copula_logscore_gain`), Dinkelbach telemetry (`price_residual_max`, `dinkelbach_iters_mean`, `rate_mean`), scenario stability audit at milestones (`L=32` vs `L=64` root agreement rate — zero RNG drift when disabled!), RZDT2 island retention diagnostics (`left_last_lost_step`, `left_retained`), and predictive finite-sample calibration (`expected_oos_pass_prob_mean`).
   - Preserve exact calendar-order accounting validator (`P1-D2`), seed firewall (`DEV_SEEDS = 100..104` rejecting all 20 confirmation seeds `300..319`), and `55+` frozen dependency SHA-256 verification.
   - **Slurm Builders (`slurm_node001..slurm_node006` ONLY!)**:
     - `build_v7_2_mech_pilot.py`: 6 cells (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2` × `{300, 800}`) × 11 arms × 5 dev seeds = **330 runs**, 24 LPT Slurm shards (`cpu=4, ram_mb=4096`) + 1-item canary (`slurm_node001`).
     - `build_v7_2_synth_pilot.py`: remaining 3 synthetic cells (`HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20` `B=500`) for configurable `--methods` (default: top candidates + controls).
     - `build_v7_2_dev_pilot.py`: full 17-cell Stage-2E dev expansion.
     - `analyze_v7_2_dev_on_hpc.py`: supports `--phase mech`, `--phase synth`, `--phase ident`, `--phase dev`, automatically merging with frozen comparators in `/home/zhengliang01/fh_hetkg_dev_20261227_results/dev_panel`, reporting 2×2 factorial contrasts, Route R vs Route S vs `Commit` vs `OneDraw` vs `Gauss` vs `Hom` vs `SHetKG`/`SAASBO`, LOO stability on operational cells, exact rational CVR, and full timing quantiles (`mean`, `median`, `p95`, `max`, flagging any `> 250 s` run).

---

## 3. Comprehensive Self-Contained Test Suite (`test_fh_hetkg_v7_2.py`) — MUST Pass Under `pytest -W error`!

Include thorough, fast, self-contained tests covering ALL of Astra Pro's §6 verification requirements:
1. **1D Chance-Crossing Tail Model**:
   - Normalized side densities integrate to `1.0`; compressed `(n, ybar, sse, n_exc)` likelihood matches raw-observation likelihood to `< 1e-13`;
   - Exact Jacobian prior gradient w.r.t. `(b, kappa)` matches central finite differences to `< 1e-6`;
   - 1D scalar admission $\pi_T$ matches independent 2D/3D nested `scipy.integrate.quad` across normal, strongly correlated, steep-tail, singular-support, and deterministic-$h$ cases (including crossing `0.75` and verifying outward-rounded interval fallback);
   - Gaussian reduction ($b=0, \kappa=0$) reproduces exact Gaussian admission to `< 1e-14`.
2. **Prequential Two-Expert Aggregation & Shared Latent Model Index**:
   - Causality test: perturbing future outcomes NEVER changes prior forecasts or weights;
   - Exact telescoping identity: $L_{\rm agg} \le \min(L_G, L_T) + \log 2$ verified on adaptive sequences;
   - Coherent shared latent index: $\pi = w_G \pi_G + w_T \pi_T$, pair failure probability $= w_G P_G + w_T P_T$, and concatenated count atoms preserve exact martingale property `<= 1e-13`.
3. **Cached Incremental GP Algebra & `_safe_quantile`**:
   - Incremental rank-1 precision update matches full fresh Cholesky solve to `< 1e-11` on repeated updates and triggers rebuild on PSD failure;
   - `_safe_quantile` reproduces `-37.96927270070454` on the two-component extreme-tail fixture with **ZERO warnings** under `warnings.simplefilter("error")`.
4. **Route R — Report-Switching Payoff, Coupled Scenarios, Copula & Dinkelbach Rate Solver**:
   - Exact physical utility `U_\beta(S; ell)` matches `fh_chv_kg.py` on paid self-deletion, infeasible exclusive penalties, and strict `(1, 1)` reference;
   - **Zero-illusion martingale test**: single always-retained optimal report yields **exact `0.0`** expected information gain (whereas geometric proxy yields `+0.03509353`!);
   - **Positive report-switching value test**: two-report crossing yields strictly positive gain, and unopened site cannot be reported at $t = 0$ (`V_j(0)` excludes unpaid insertions);
   - **Dinkelbach solver exactness**: exhaust all stopping masks on small trees ($h = 2, 3$), verify exact match on the 2-draw option-premium witness (`adaptive_rate = 0.21774193548387094` vs `static_rate = 0.180000`), verify LP dual inequality certificate, exact equality with static under uninformative observations, stopping on ties, and `max_residual <= 1e-12`;
   - **4-symbol copula test**: exact marginal sums (`p00+p01 == a_l`, `p00+p10 == b_l`), atomic boundary limits $a_\ell, b_\ell \in \{0, 1\}$, and causal prequential $\rho_c$ fit.
5. **Route S (Single Obj-2 Sign) & Deferred Round-12 P1 Closure**:
   - Single obj-2 signed positive parts $B_\pm(u, t)$ average to unconditional $B(u, t)$ to `< 1e-13`, handle $\rho_t \in \{0, 1\}$ and deterministic $v_2 = 0$;
   - Per-row martingale mask test (inaccurate row 1 with residual `1.35e-13` does NOT disable exact stopping on accurate row 0!);
   - Flat opening curve & `Commit` identical-job exact integer tie-breaking tests;
   - Calendar accounting validator, exact rational CVR `Fraction(1, 100) <= Fraction(1, 100)`, scenario stability diagnostic zero-RNG-drift toggle, and dev seed firewall rejecting all 20 confirmation seeds `300..319`.

## 4. Required Verification & Deliverable (`codex_v72_build_report.md`)

1. Run `pytest -W error s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v` (with `PYTHONPATH=s_hetmoo_2026`, `PYTHONDONTWRITEBYTECODE=1`, single-threaded BLAS) — MUST pass 100% with **0 warnings**.
2. Run a local single-seed `s=100` `B=800` timing & sanity benchmark across `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2` for BOTH **`FH-HetKG-R`** and **`FH-HetKG-S`** (verifying valid accounting, 0 support failures, 0 unresolved admissions, exact wall-time breakdown, and pooled `B=800` timing well below `100 s`, aiming for `<= 75 s`!).
3. Dry-run `build_v7_2_mech_pilot.py` in memory / verify item count (`330` runs, 6 cells, 11 arms, 24 Slurm shards on `slurm_node001..slurm_node006`), frozen dependency hashes, and print `V72_SOURCE_SHA256` (do NOT write `.tar.gz` or commit).
4. Verify `git diff --stat HEAD` is completely empty (`0/18` protected dirs touched).
5. Write your complete English build & verification report to `workflow/03_diagnosis/batch_014_fh_hetkg_v72_build/codex_v72_build_report.md`.
