# Neon Surgical Harness Prompt — Build `FH-HetKG` v5 (`s_hetmoo_v5/`) Closing All Round-5 P0/P1 Defects

## 0. Role, Context & Non-Negotiable Integrity Contract
You are implementing **`FH-HetKG` v5** in a brand-new isolated package `s_hetmoo_2026/s_hetmoo_v5/` plus its Slurm-lease cluster harness `s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/`, strictly following the Round-5 Tier-W review (`workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/attachments/FH_HetKG_v4_TierW_Review.md`), our Neon triage (`workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/04_triage_decision.md`), and `workflow/ROADMAP.md`.

### Hard File Whitelist & Protected-Directory Ban
- **ALLOWED to create/edit ONLY**:
  - `s_hetmoo_2026/s_hetmoo_v5/__init__.py`
  - `s_hetmoo_2026/s_hetmoo_v5/surrogate_v5.py`
  - `s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py`
  - `s_hetmoo_2026/s_hetmoo_v5/optimizer_v5.py`
  - `s_hetmoo_2026/s_hetmoo_v5/runner_v5.py`
  - `s_hetmoo_2026/s_hetmoo_v5/test_fh_hetkg_v5.py`
  - `s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/build_v5_dev_pilot.py`
  - `s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/analyze_v5_dev_on_hpc.py`
  - Generated manifest/task/hash artifacts inside `s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/`
- **STRICTLY FORBIDDEN (ZERO edits permitted!)**:
  - `s_hetmoo_2026/benchmarks/`
  - `s_hetmoo_2026/engineering_cases/`
  - `s_hetmoo_2026/baselines/`
  - `s_hetmoo_2026/s_hetmoo_v2/`
  - `s_hetmoo_2026/s_hetmoo_v3/`
  - `s_hetmoo_2026/s_hetmoo_v4/`
  - `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/`
  - `s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/`
- **ZERO Cheating / Anti-Drift Ban**:
  - NEVER access hidden truth, problem names, true spectral indices, island coordinates, or evaluator probes inside the optimizer or surrogate! Every modeling rule must be 100% domain-agnostic and work identically across all problems.
  - NEVER touch blind confirmation seeds `300..319`. All manifests and tests use ONLY dev seeds `100..104` (or synthetic unit-test fixtures).
  - NEVER weaken ablations (`Hom`, `Gauss`, `Unrep`, `Myopic`, `FixedStage`, `NoBasis`) — each must be an honest 1-flag knockout on the exact same v5 codebase.

---

## 1. Exact Mathematical & Algorithmic Architecture (`s_hetmoo_v5/`)

Read `workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/attachments/FH_HetKG_v4_TierW_Review.md` (§2–§7) and `s_hetmoo_2026/s_hetmoo_v4/` carefully first so every symbol, data flow, and edge case is exact.

### 1.1 `surrogate_v5.py` — Sparse-Trend + Orthogonalized Low-Rank Variance GP, Bounded Proper CDF Selection, Joint Variational Affine Tilt, and Consistent Online Filter

1. **Mean GP (Inducing-Feature FITC Woodbury REML)**:
   - Keep v4's fast rank-$r$ ($r = \min(m, 96)$) pivoted-Cholesky ARD Matérn-5/2 + linear mean kernel with FITC site residual $d_i$ and analytic-gradient L-BFGS-B `fit_kernel`.
   - Maintain explicit low-rank location posterior (`Sites` with exact $O(r^2)$ Cholesky rank-1 online update).

2. **Variance Field (`Option 1` — Fixes `P1-02` & `HD-Spectral-30` RMSE + `Microgrid` Clamping)**:
   - Work in prefix-standardized response units `(y - offset) / unit` and prefix-standardized transformed coordinates $z_x \in \mathbb{R}^d$ spanning ALL $d$ coordinates (box or locked DCT-II, zero problem-specific selection).
   - **Smooth Numerical Safety Link**:
     $$T(h) = l + \mathrm{softplus}(h - l) - \mathrm{softplus}(h - u), \qquad l = \log(10^{-6}),\quad u = \log(10^4)$$
     using numerically stable `softplus(t) = np.log1p(np.exp(-np.abs(t))) + np.maximum(t, 0.0)` and exact derivative $T'(h) = \sigma(h - l) - \sigma(h - u)$ in fitting, Fisher matrices, and `resolution()`. Log `link_sat_count` whenever $|h - l| < 0.25$ or $|u - h| < 0.25$ on predicted sites.
   - **Sparse Linear Trend + Prefix-Orthogonalized Rank-24 Matérn-5/2 Nonlinear Residual**:
     $$h(x) = a + z_x^\top b + \tau_v \bigl[P_\ell(x) - (1, z_x^\top) C_\ell\bigr] u, \qquad \eta(x) = T(h(x))$$
     - $P_\ell(x)$: rank $r_v = \min(m, 24)$ pivoted-Cholesky whitened isotropic Matérn-5/2 features on $z_x$ with **1 learned lengthscale $\ell$** (scaled to prefix median pairwise distance; warm-started 1D log-$\ell$ profile at rebuilds over a compact grid/Brent/L-BFGS step!).
     - $C_\ell$: least-squares projection (via `np.linalg.lstsq` / pseudoinverse) of $P_\ell(Z_{\mathrm{init}})$ onto `[1, Z_init]` on the fixed initial prefix design (independent of responses!) so the nonlinear residual is strictly orthogonal to the intercept + linear trend and never wastes rank re-learning linear slopes.
     - Priors (common across all problems, zero benchmark tuning): Gaussian on $a$ and $u \sim \mathcal{N}(0, I_{r_v})$, smooth sparse $L_1$ prior on $b$: $\lambda_b \sum_j (\sqrt{b_j^2 + \varepsilon^2} - \varepsilon)$ with $\varepsilon = 10^{-3}$ (and principled universal penalty $\lambda_b = \sqrt{2 \log(\max(d, 2))}$ or BIC-scaled $\sqrt{\log(m)\log(d)}$ so inactive coordinates shrink tightly on `Homo-Null-20` & `ED-Staff-24` while true linear trends like `HD-Spectral-30`'s `±8.41` are estimated with **RMSE $\le 0.35$, target $\le 0.333$ at `B=500`**!), and half-normal prior on $\tau_v \ge 0$ (plus explicit constant-scale null $b = \tau_v = 0$ retaining intercept posterior variance `var_a`!).
     - **Integrated Residual-Space REML Objective**: Optimize $(a, b, \tau_v u)$ via exact low-rank Woodbury REML (`-2 ell_R` using `C = B B^T + diag(exp(eta)/n + d_i)` + within-site `(n_i - 1) eta_i + sse_i exp(-eta_i)` + priors) so singletons contribute via spatial contrasts and location uncertainty is integrated out! Do NOT fit variance by regressing on noisy sample log-variances!
     - Never infer `deterministic` from accidental equal values on stochastic/clamped responses (like Microgrid's 3.10 MW droop plateau!) — use deterministic shortcut ONLY if `sse.sum() == 0` AND `df >= 4` AND the response is explicitly noiseless or keep a safe positive stochastic floor `l = log(1e-6)` (`P1-02` fix!).
     - Maintain explicit posterior covariance $P_h$ over active variance parameters `[a, b_active, u]` (using expected Fisher information with $T'(h)$ chain rule + prior Hessian; verify PD and finiteness, log non-convergence flag!).

3. **Bounded Proper Prequential CDF Selection (Replaces Unbounded Log-Score Switch — Fixes `P1-02`)**:
   - After initialization, freeze a probability measure $H$ in prefix-standardized response units:
     - **Constraint (`k = 2`)**: `0.5 * delta(tau_std) + 0.5 * Logistic(loc=0, scale=1)` approximated by a fixed 15-point symmetric quantile grid $t_q$ on the standard logistic CDF (`weights = 0.5 / 15`) plus exact atom at $\tau_{\mathrm{std}}$ (`weight = 0.5`).
     - **Objectives (`k = 0, 1`)**: fixed 15-point quantile grid on standard logistic CDF (`weights = 1 / 15`).
   - Proper prequential score: $S(F, y) = \sum_q w_q (F(t_q) - \mathbf{1}\{y \le t_q\})^2 \in [0, 1]$, where $F(t)$ is the exact pre-outcome predictive CDF integrating location & scale uncertainty (5-node GH quadrature).
   - Cumulative difference $D_t = \sum_{s \le t} [S(F_{0, s-}, Y_s) - S(F_{1, s-}, Y_s)]$: **every increment is strictly in `[-1, 1]`!**
   - **Single Predictable Active State (Fixes `P0-01`!)**:
     - Start on the prior-favored constant-scale null until the first scheduled comparison (`steps >= 12` or `spent >= lock`), then switch active branch at rebuilds to slab iff `D_t > 0` (ties -> null). Always keep a shadow null fit for updating `D_t` on pre-outcome forecasts, NEVER mix branch-optimized acquisition values!
     - Use the exact same bounded proper CDF score summed across the 3 responses to decide the single prefix basis lock (`box` vs `spectral`) at `lock = min(B // 3, max(2 * m0, 64))`!

4. **Normalized Affine Signed Tilt (`joint_tilt` Flagship vs `cut_tilt` 1-Switch Diagnostic — Fixes `P0-02`)**:
   - Law: $f(y \mid x) = \phi_\sigma(y - \mu) \frac{\Phi(s g)}{\Phi(s z)}$ with $z = (\mu - \tau)/\sigma$, $s = 2\mathbf{1}\{y > \tau\} - 1$, $g = z_\alpha + a_t + e^{\kappa/2}(z - z_\alpha)$, zero-centered Gaussian priors $a_t \sim \mathcal{N}(0, 0.75^2)$, $\kappa \sim \mathcal{N}(0, 0.60^2)$ (**NO spatial $u_\delta(x)$ field in v5!**).
   - When `use_tail_gp=False` (`FH-HetKG-Gauss`), fix $a_t = \kappa = 0$ identically (exact nested Gaussian null!).
   - **`tail_mode="joint_tilt"` (Route A Flagship)**:
     - Optimize ONE explicit Gaussian variational objective:
       $$\mathcal{J}(Q, h, a_t, \kappa) = \sum_{i=1}^m \mathbb{E}_{Q_i}\bigl[-\ell_i(\mu_i, \eta_i, g_i)\bigr] + \mathrm{KL}(Q \| P_\mu) + \mathcal{P}(h, a_t, \kappa)$$
       where $Q$ is the low-rank + diagonal-remainder Gaussian posterior over location, evaluated deterministically with 5-node scalar GH quadrature per site.
     - Alternate damped Newton/Fisher updates on $Q$ and on $(h, a_t, \kappa)$ (computing exact score & Fisher blocks with $T'(h)$ and $\partial_\kappa g = \frac{1}{2} r (z - z_\alpha)$ at every iterate!), checking strict descent on $\mathcal{J}$, PD covariance, and bounded iteration budget (recording `fit_nonconverged` if not converged; falling back cleanly to Gaussian pilot if invalid).
     - **Single Active Law**: No binary `w * tilt + (1-w) * gauss` mixture inside acquisition! Regularization shrinks $(a_t, \kappa) \to (0, 0)$ smoothly on Gaussian data (like `Homo-Null-20` & `Het-RZDT2`) and learns true boundary skew on `HD-Skewed-20`, `ED-Staff-24`, `Microgrid-BESS-24` without Jensen free-information inflation! Keep shadow Gaussian pre-outcome CDF score `D_tail` purely as a diagnostic metric!
   - **`tail_mode="cut_tilt"` (1-Switch Diagnostic)**:
     - Fit Gaussian location & scale using magnitude REML only, freeze them, and solve the strictly convex regularized probit optimization for $(a_t, r \ge 0.2)$ on frozen $z_i$ (`E_i log Phi(g_i) + (n_i - E_i) log Phi(-g_i) - 0.5*(lam_a a^2 + lam_r (r-1)^2)`).
     - Compute common-outcome acquisition resolution via small GH/Monte-Carlo variance matching (`v_move = Var_Y(pi_Y)` -> solve `Phi_2(q, q; rho^2) - pi^2 = v_move`!) so magnitude & cut updates are never double-counted as independent!

5. **Consistent Online Low-Rank Filter Updating ALL Credited Directions (`P0-01` & `P0-02` Closure!)**:
   - On every observation $(x, y)$ between rebuilds, update:
     1. Location `Sites` (`O(r^2)` Cholesky rank-1 update),
     2. Scale parameters `(h_coef, P_h)` (`O(p_h^2)` damped Fisher/Woodbury update using exact score `0.5 * ((y - mu)^2 / exp(eta) - 1) * T'(h)` + tilt scale correction when active, and Fisher `0.5 * T'(h)^2`),
     3. Tilt parameters `(theta_t, P_t)` (`O(2^2)` update using the **EXACT integrated attenuation** $D = 1 + r^2 h$ with $h = v_\mu / \sigma^2$, exact gradient $\partial_\kappa (g/\sqrt{D}) = \frac{r(z - z_\alpha)}{2\sqrt{D}} - \frac{g r^2 h}{2 D^{3/2}}$, and step-norm damping + line search!).
   - In `predict_chance(U)`: compute the exact joint local covariance $V_{\rm upd}$ over the **filter-updated** directions `(location_coef, scale_coef, tilt_coef)` and the separate un-updated orthogonal residual $v_\perp$ (any FITC/Nyström orthogonal remainder that the online filter does not update!).
   - In `resolution(V_upd, J, d, v_perp, b)`: compute
     $$P_b = V_{\rm upd} - V_{\rm upd} J^{1/2}(b^{-1} I + J^{1/2} V_{\rm upd} J^{1/2})^{-1} J^{1/2} V_{\rm upd}, \qquad \rho_b^2 = \mathrm{clip}\!\left(\frac{d^\top (V_{\rm upd} - P_b) d}{d^\top V_{\rm upd} d + v_\perp},\, 0,\, 1\right)$$
     Guarantees: (a) zero-information ($J=0$ or $V_{\rm upd}=0$) yields $\rho_b = 0$ and gain $= 0.0$ identically; (b) vanishing information yields vanishing gain continuously; (c) credited scale/tilt learning matches what the online filter actually updates!

---

### 1.2 `allocation_v5.py` — Route A Committed Portfolio DP, Route B Adaptive Stopping Index, and Uncapped Growing-Shortlist Two-Cover DP

1. **Uncapped Two-Cover Terminal Rule (Theorems 2 & 4)**:
   - Remove `max_exp_cvr` / `Risk01` completely from online allocation!
   - Growing shortlist cap: $K_B = \max(48, \lceil\sqrt{B}\rceil)$ capped by available eligible sites.
   - Support both posterior copula pair-failure probabilities AND optional dependence-robust Fréchet upper bound (`both_bad = np.minimum.outer(1 - p, 1 - p)`) to compute both `two_cover_gap` and `two_cover_gap_frechet`.
2. **Strict Physical Utility Contract**:
   - ALL acquisition gains $G_{jb}$, stopping payoffs $L(s)$, and terminal utilities are evaluated strictly against the frozen physical reference `(1, 1)` (**ZERO padded HV rewards**!).
3. **Route A (`alloc_mode="portfolio"`, Flagship — Fixes `P1-01`)**:
   - Executable window: $h = \min(H, 8, \text{calls\_before\_interruption})$ where interruptions are scheduled audit draws or basis lock.
   - Dense integer grid: $b \in \{1, 2, \dots, h\}$ (NO dyadic endpoint discontinuity!).
   - For every contender $i$ (new opening or existing site) and every $b = 1, \dots, h$:
     - Compute single-law local gain $G_{ib} = M(\Delta_i(b), q_i, \rho_{ib}, \beta) - \mathbf{1}_{i\ \text{obs}} v(\Delta_i(0), \pi_i, \beta)$ (strictly $\ge 0$ when properly computed on a single law!).
   - **Lossless Streaming Screen**: evaluate all candidates + polish + incumbents on $b = 1, \dots, h$ in vectorized chunks; retain the union of the top-$h$ distinct jobs at EVERY duration $b = 1, \dots, h$ (plus objective extremes and 2 remote reserves).
   - **Exact Multiple-Opening Integer Capacity DP**:
     $$F_j(c) = \max_{b \in \{0, 1, \dots, \min(c, h)\}} \{G_{jb} + F_{j-1}(c - b)\}, \qquad c = 0, \dots, h$$
     - Compute exact LP dual scarcity bound $U(\lambda^*) = \min_{\lambda \ge 0} [\lambda h + \sum_j \max_b \{G_{jb} - \lambda b\}]$ by checking all nonnegative breakpoints $\lambda = (G_{j b_2} - G_{j b_1})/(b_2 - b_1)$ (guaranteed exact over piecewise-linear convex $U(\lambda)$!). Log `lp_dual_gap = U(lambda*) - F_J(h)`!
     - Backtrack optimal portfolio. If both opening and repeat jobs enter, **choose an opening first** (preserving deferral option $D$); within type pick largest leave-one-job loss `F_J(h) - F_{-j}(h)`.
     - Return `Plan(kind, index, block=b_chosen, value=..., lp_dual_gap=..., dual_price=lambda_star)`.
     - **Empty Physical Eligible Set (Route A)**: Take **1 fresh physical-discovery draw** (`b = 1`) ranked by physical $b=1$ option gain against empty front (`front = empty`), tie-breaking ties at zero by smallest expected positive physical admissibility violation $\mathbb{E}[\sum_j (\hat{f}_j^+ - 1)_+/s_j + (0.75 - \pi^+)_+/0.75]$!
4. **Route B (`alloc_mode="stopping"`, 1-Switch Competing Allocation Challenger)**:
   - Window $h = \min(3, H, \text{calls\_before\_interruption})$.
   - On top-48 openings + top-24 incumbents (screened by deterministic rate $\max_{1 \le b \le h} G_{ib}/b$ plus reserves), build a vectorized 3-node scalar projected-margin Gauss-Hermite tree of depth $h$ (states: updated $(q, v_{\rm rem})$ along the 3-branch tree; terminal payoff $L(s) = \Delta(t_{\rm elapsed}) \cdot [ \Phi(q) - (1-\beta)]_+ / \beta$).
   - Solve $\lambda_i^*(h) = \sup_{1 \le T \le h} \mathbb{E}_i[L(s_T) - L(s_0)] / \mathbb{E}_i[T]$ via vectorized bisection on the forced-first continuation surplus $W_h^{\rm first}(s_0; \lambda) = -\lambda + \mathbb{E}[W_{h-1}(s_1; \lambda)] - L(s_0) = 0$!
   - Pick the site with largest $\lambda_i^*(h)$, execute **1 draw**, and reprice!
   - When physical eligible set is empty, allow replication ONLY on physically in-box observed sites ($\hat{f}_1 < 1, \hat{f}_2 < 1$) whose index strictly exceeds the best fresh-site index (ties -> fresh site).

---

### 1.3 `optimizer_v5.py` — Committed Block Execution, 2-Coord Oblique Search, T4 Safeguard & Chronological Traces

1. **Committed Execution for Route A**:
   - When Route A selects `Plan(kind, index, block=b)`, **commit and execute ALL `b` draws** at that chosen design (updating online filter after every single draw, recording pre/post trace entries, and triggering scheduled rebuild only at block boundary or `spent - last_t >= 45` / `m >= 1.25 * last_m`). Notice how executing `b` draws per portfolio decision also cuts full-pool candidate prediction calls dramatically -> keeping `B=800` mean wall time well `< 148 s`!
   - For `FH-HetKG-Unrep` (`allow_replication=False`): force `b = 1` openings only and `0` initial/sequential replications!
   - For `FH-HetKG-Myopic` (`alloc_mode="myopic"`): force `h = 1` (1-step opening vs 1-step repeat).
   - For `FH-HetKG-FixedStage` (`alloc_mode="fixed_stage"`): legacy 17% initial `r0 = 3` + pure exploration until final 10% budget forced replication.
2. **Search Geometry (`P1-04`)**:
   - Keep `n_candidates = 640` (protecting G4 `< 150 s` budget!).
   - Remove duplicate DC vector when DCT axes are present.
   - Replace half of the local ray quota with **2-coordinate ARD-weighted sparse oblique moves**: draw 2 distinct axes $(v_j, v_k)$ in a randomly selected physical/DCT frame proportional to projected ARD weights, form $v = \cos(\theta) v_j + \sin(\theta) v_k$ with random signs & angle, apply `projected_lines` with movable step $|a| > 1/(2\|w\|_\infty)$!
   - Replace $\pi \approx 0.5$ parents (`argsort(abs(q))[:4]`) with **$\pi \approx 0.75$ boundary parents** (`argsort(abs(pi - 0.75))[:4]`), alongside admitted front, objective extremes, and safest anchors!
   - When physical eligible set is empty, allow temporary `pad` ONLY to pick search parents (never inside acquisition rewards!).
3. **Production T4 Shrinking Empirical-Neighborhood Safeguard (`P1-03`)**:
   - At terminal selection (and checkpoints), apply the shrinking empirical-neighborhood safeguard with $r_n = 3.0 \sqrt{\log(n + 1)/n}$ for observed sites with $n \ge 5$:
     - Project predicted objective means $\hat{f}_{ij}$ into $[\bar{y}_{ij} - r_n s_{j}, \bar{y}_{ij} + r_n s_{j}]$ (fixed empirical scale $s_j$ from prefix).
     - Project $\pi_i$ into $[1 - r_n, 1]$ whenever empirical violation rate $\hat{p}_i + r_n < \alpha$, into $[0, r_n]$ whenever $\hat{p}_i - r_n > \alpha$, and leave unchanged otherwise (clamped to $[0, 1]$).
   - Grow terminal shortlist cap $K_B = \max(48, \lceil\sqrt{B}\rceil)$.
4. **Structured Telemetry & Chronological Traces (`P2-01`)**:
   - Record in `extra`: `tau_eta3`, `prequential_D_var3`, `prequential_D_tail`, `basis_locked`, `basis_delta_pred`, `n_seq_rep`, `n_eligible`, `n_admitted`, `no_eligible_in_box`, `two_cover_gap`, `two_cover_gap_frechet`, `lp_dual_gap_mean`, `link_sat_count`, `fit_nonconverged_count`, `first_eligible_step`, `planned_block_hist`, `delivered_block_hist`, `wall_breakdown`, `n_audits`, `n_audit_repeats`, `first_by_level`.
   - When `record_trace=True`, log compact chronological per-decision trace items (step, site_id, action, planned_block, delivered_block, pi, G, dual_price, pad_used).

---

### 1.4 `runner_v5.py` & `cluster/fh_hetkg_v5_dev_20261227/`
- Mirror `runner_v4.py`, `build_v4_dev_pilot.py`, and `analyze_v4_dev_on_hpc.py` cleanly for v5 (`V5_SOURCE_SHA256`, `FH-HetKG-v5-Dev-20261227`, `/home/zhengliang01/scheduleurm_work/fh_hetkg_v5_dev_20261227/source`, `/home/zhengliang01/fh_hetkg_v5_dev_20261227_results/dev_panel`, `allowed_nodes = ["slurm_node001", ..., "slurm_node006"]`).
- `FH_HETKG_V5_VARIANTS` = 9 methods (`FH-HetKG`, `FH-HetKG-Stop`, `FH-HetKG-Cut`, `FH-HetKG-Hom`, `FH-HetKG-Gauss`, `FH-HetKG-Unrep`, `FH-HetKG-Myopic`, `FH-HetKG-FixedStage`, `FH-HetKG-NoBasis`) -> exactly **705** dev runs (`seeds 100..104`) across 45 shards + 1 canary (`Microgrid-BESS-24|B300|FH-HetKG|s100` on `slurm_node001`).
- In `analyze_v5_dev_on_hpc.py`: enforce strict `complete` check across all 705 v5 runs + 510 frozen baseline runs (`1,215` total), evaluate ALL 5 unchanged gates G1–G5 AND print the extra v5 diagnostic table comparing `FH-HetKG` vs `FH-HetKG-Stop` vs `FH-HetKG-Cut`, `HD-Spectral-30` `logvar3_rmse` (vs `0.3335`), `ED`/`Microgrid` `u_beta_certified` vs ordinary `u_beta`, and `lp_dual_gap_mean`!

---

## 2. Mandatory Verification Suite & Local Diagnostics Before Finishing

1. **Comprehensive Unit & Mathematical Invariant Suite (`s_hetmoo_2026/s_hetmoo_v5/test_fh_hetkg_v5.py`)**:
   Must pass `pytest s_hetmoo_2026/s_hetmoo_v5/test_fh_hetkg_v5.py -q` with **0 failures, 0 warnings/NaNs**, explicitly testing ALL 12 mandatory properties:
   - (T1) Zero-information gain == `0.0` (exact!) and vanishing-information continuity (`gain -> 0` as `eps -> 0`, closing `P0-01`!).
   - (T2) Online filter agreement: credited resolution $\rho_1$ matches actual online location+scale+tilt posterior variance reduction on controlled Gaussian & tilted probes (`P0-01`!).
   - (T3) Exact online tilt attenuation $\sqrt{1 + r^2 h}$ and exact central-difference check on $\partial_\kappa (g / \sqrt{1 + r^2 h})$ (`P0-02`!).
   - (T4) Bounded proper CDF prequential score: every step increment in `[-1, 1]`, strictly proper excess loss $\ge 0$, plateau followed by extreme outlier produces bounded increment and finite positive-definite variance state (`P1-02`!).
   - (T5) Smooth variance link $T(h)$ bounds + exact derivative $T'(h)$ + linear spectral recovery test on a synthetic 30D linear-in-DCT log-variance function achieving `RMSE <= 0.35` (`P1-02`!).
   - (T6) Dense integer grid `H=127` eliminates the v4 dyadic endpoint cliff (`open 1` chosen, NOT `replicate 127`!).
   - (T7) Route A multiple-opening integer portfolio DP verified against brute-force enumeration AND exact LP dual certificate `0 <= U(lambda*) - F_J(h) <= max_j (max G_j - min G_j)` (`P1-01`!).
   - (T8) Route B adaptive stopping index verified on the exact two-call revelation tree (`lambda* = 1/3` vs fixed-block `1/4`, within `1e-6`) (`P1-01`!).
   - (T9) Empty physical front: Route A gives ZERO padded HV reward and takes fresh physical discovery; Route B allows in-box verification only when beating fresh rate (`P1-01`!).
   - (T10) Two-Cover DP exactness vs brute-force enumeration on correlated 4-site state + Fréchet upper bound validity + growing shortlist $K_B = \max(48, \lceil\sqrt{B}\rceil)$ (`P1-03`!).
   - (T11) Production T4 shrinking empirical-neighborhood safeguard consistency test as $n$ grows (`P1-03`!).
   - (T12) Smoke live runs (`B=120`) for ALL 9 variants + `runner_v5.py` SHA-256 & config validation + `build_v5_dev_pilot.py` bundle/manifest/45-shard verification (0 blind seeds, strictly `slurm_node001..006`)!

2. **Mandatory Local Empirical & Timing Sanity Verification (Single-Threaded, `seed=100` ONLY — Report Exact Numbers!)**:
   - Run `HD-Spectral-30 B=500 seed=100` (`FH-HetKG`) -> check **`logvar3_rmse`** (target `<= 0.35`!), `hv_ratio`, `wall_time_sec`.
   - Run `B=800 seed=100` (`FH-HetKG`) on `ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2` -> check single-threaded mean wall time **`< 148 s`** (G4 safety margin!), `oos_hv_strict`, `oos_cvr_strict`, `u_beta`, `n_replications`, `link_sat_count`, `fit_nonconverged_count`.
   - Run quick `B=300 seed=100` comparison (`FH-HetKG`, `FH-HetKG-Stop`, `FH-HetKG-Cut`, `FH-HetKG-Hom`, `FH-HetKG-Gauss`) on `ED-Staff-24`, `Microgrid-BESS-24`, `HD-Skewed-20`, `Homo-Null-20` -> verify zero NaNs, clean calibration, and no obvious regression before our full Slurm-lease pilot!
   - Confirm `git status` shows **0 modified files** in all protected directories!

Reply in English with a concise summary of created files, pytest output, exact local `HD-Spectral-30` RMSE & `B=800` timing/metric table, and `build_v5_dev_pilot.py` output.
