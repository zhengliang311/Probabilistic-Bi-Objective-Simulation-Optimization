# Neon Surgical Harness Contract — Build `FH-HetKG` v7 (`s_hetmoo_v7/` + `cluster/fh_hetkg_v7_dev_20261227/`)

You are implementing **`FH-HetKG` v7** for our *Operations Research* submission in strictly isolated new directories, executing the Round-9 Tier-W architecture reviewed in `workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/attachments/FH_HetKG_v7_TierW_Review.md` and triaged in `workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/04_triage_decision.md`. Read those two documents plus `s_hetmoo_2026/s_hetmoo_v6/` before writing code.

## 1. Hard File Whitelist & Anti-Drift Rules (ZERO Exceptions)
- **CREATE / EDIT ONLY** inside:
  1. `s_hetmoo_2026/s_hetmoo_v7/` (`__init__.py`, `surrogate_v7.py`, `allocation_v7.py`, `optimizer_v7.py`, `runner_v7.py`, `test_fh_hetkg_v7.py`)
  2. `s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/` (`build_v7_ident_pilot.py`, `build_v7_dev_pilot.py`, `analyze_v7_dev_on_hpc.py`)
- **ZERO MODIFICATIONS** to ALL 14 protected directories:
  `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `s_hetmoo_v6/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`.
- **Strict Seed Isolation**: Enforce `DEV_SEEDS = range(100, 105)` (rejecting `bool`, non-int, and any seed outside `100..104`) at BOTH `FHHetKGOptimizer.run(seed)` and `runner_v7.py` BEFORE seeding RNGs or simulating. Never touch blind seeds `300..319`.
- **Zero Cheating / Zero Heuristics**: Strict physical `(1, 1)` reference everywhere (ZERO padded-HV rewards), ZERO benchmark-specific triggers/rules/cost-formulas, ZERO region labels in optimizer, ZERO unpublished Tan precursor references.
- **Reply strictly in English**.

---

## 2. Exact Mathematical & Engineering Specifications (Close Every P0, P1 & P2!)

### A. `s_hetmoo_v7/surrogate_v7.py` (Inference, Kernel, Deterministic Objective, Exact Admission & Continuous $\lambda$-Tilt)
1. **Total-Signal Convex-Weight Mean Kernel (`P1-03`)**:
   - On centered inputs $X$, compute $c = \frac{1}{d}\mathbb{E}_{\mathrm{proj}_U}\|x\|^2$ on the fixed response-free Sobol lattice measure `proj_U` (in the active basis, centered identically).
   - Parameterize:
     $$K = A\Bigl[(1 - w) K_{5/2}(\text{ARD}) + w \frac{XX^\top}{dc}\Bigr], \qquad \log A \sim \mathcal{N}(0, 9),\quad w \in [0, 1]$$
     (using bounded $\log A \in [-5.5, 4.0]$ to prevent total-signal collapse while allowing either $w \to 0$ or $w \to 1$ to dominate!).
   - Keep fixed pivot IDs throughout a fit, identical jitter/remainder convention in final factorization, projected KKT stationarity checks (`stationary_fit`), AND explicitly evaluate BOTH boundary models ($w = 0$ pure Matérn, $w = 1$ pure linear factored cleanly via QR handling rank deficiency) alongside interior $w \in (0, 1)$, selecting the lowest penalized REML objective among qualified fits!
2. **Black-Box Deterministic-Objective Branch (`P1-03`)**:
   - For objective responses ($k \in \{0, 1\}$, `allow_deterministic=True`, NEVER enabled on constraint `ConstraintModel`!):
   - Activate noiseless mode iff duplicate DoF $\sum_i (n_i - 1) > 0$ AND $\mathrm{SSE} \equiv 0$ (all paid duplicate contrasts exact zero).
   - In noiseless mode: exact GP interpolation at paid sites (`noise = 0.0`, numerical stabilization jitter `1e-10` only inside Cholesky, returning exact paid-site predictive variance `0.0` and `noise = 0.0` so repeating a paid deterministic coordinate has identically zero information gain while unobserved sites retain full epistemic GP variance), skip variance GP fitting (`pilot`/`slab`), and immediately revert to noisy GP + force rebuild from raw sufficient statistics if any later duplicate has nonzero SSE!
3. **Preserve Proven v6 Variance Field & Basis Lock**:
   - Retain v6's exact winning variance model: sparse $L_1$ linear trend + rank-24 `ResidualMap` orthogonalized on response-free Sobol lattice `proj_U`, smooth link $T(h) = l + \mathrm{softplus}(h - l) - \mathrm{softplus}(h - u)$, exact Gaussian marginal variance factor `fraction = sd^2 / (V[0,0,0] + sd^2)` on ALL pure Gaussian states, and tail-neutral first-visit extended prefix basis lock $L = \min(\lfloor B/3 \rfloor, t_0 + 2 m_0)$.
4. **Exact Conditional-on-Location Admission Integration (`P1-02` Closed)**:
   - Replace 5-node GH in `chance_log_and_event_probability`.
   - For pure Gaussian ($\lambda = 0$): condition on $\mu \sim \mathcal{N}(m, v_\mu)$ using 24-node Gauss-Hermite quadrature (handling $v_\mu = 0$ analytically as a point mass); for each $\mu < \tau$, set $B = ((\tau - \mu) / (-z_\alpha))^2$ and compute the exact closed-form link boundary:
     $$h_{\max}(\mu) = \log(B - e^L) - \log(1 - B e^{-U})$$
     (probability $0$ if $\mu \ge \tau$ or $B \le e^L$; probability $1$ if $B \ge e^U$; otherwise exact conditional Gaussian CDF $\Phi((h_{\max}(\mu) - m_{h|\mu}) / s_{h|\mu})$ where $m_{h|\mu} = h + \frac{V_{01}}{v_\mu}(\mu - m)$, $s_{h|\mu} = \sqrt{\max(0, V_{11} - V_{01}^2 / v_\mu)}$; exact step indicator if $s_{h|\mu} = 0$). Compute BOTH `log_pi` and `log_1m_pi` via `log_ndtr` + `logsumexp` so extreme margins preserve exact `q = ndtri_exp(...)`!
   - For $\lambda > 0$: condition on $(\mu, a, \kappa)$ (sufficiently accurate quadrature / stratified nodes) and at each $(\mu, a, \kappa)$ solve the exact monotone boundary $h_{\max}(\mu, a, \kappa)$ where $p_\lambda(\mu, h, a, \kappa) = \alpha$ (vectorized bracketed bisection/Newton, exact endpoints when $p_\lambda(L)$ or $p_\lambda(U)$ already crosses $\alpha$; note for $\mu < \tau$ and $r > 0$, both $\Phi(z(h))$ and $\Phi(g(h))$ are strictly increasing in $h$, so $p_\lambda(h)$ is strictly increasing in $h$ whenever $\mu < \tau$, while if $\mu \ge \tau$ then $z \ge 0$ and $g$ is decreasing in $h$ — handle sign changes cleanly!), then integrate the exact conditional Gaussian CDF of $h \mid (\mu, a, \kappa)$!
   - Must match `scipy.integrate.quad` to `< 1e-6` on BOTH `v7_proj.py` (`m=-1.65, vm=1e-6, vh=0.5 -> 0.503581`) and `FH_HetKG_v7_Site_Checks.py` (`m=-2.1, v=0.01, vh=0.6 -> 0.733464 < 0.75`), with ZERO `.75` threshold crossings!
5. **Single Continuous Normalized $\lambda$-Tilt Predictive Law (`P1-01`, `P1-05` Closed)**:
   - Define for $\lambda \in [0, 1]$, $e = \mathbf{1}\{y > \tau\}$, $z = (\mu - \tau)/\sigma$, $r = e^{\kappa/2}$, $g = z_\alpha + a + r(z - z_\alpha)$:
     $$p_\lambda = (1 - \lambda)\Phi(z) + \lambda\Phi(g), \qquad f_\lambda(y) = f_N(y; \mu, \sigma^2)\frac{p_\lambda^e (1 - p_\lambda)^{1-e}}{\Phi(z)^e \Phi(-z)^{1-e}}$$
   - Exact compressed sufficient-statistic log-likelihood at fixed $\lambda$: Gaussian $(n, \bar{y}, \mathrm{SSE})$ term plus $E \log(p_\lambda / \Phi(z)) + (n - E)\log((1 - p_\lambda) / \Phi(-z))$ (computed safely in log space via `logaddexp` and `log_ndtr`).
   - Support `tail_mode in ("shrink_tilt", "always_tilt", "switch_tilt")`. Default flagship mode = `"shrink_tilt"`:
     - Maintain independent Gaussian null/slab states PLUS a live tilted shadow ($\lambda = 1$) on the active variance track so Gaussian deployment never starves the tilt challenger.
     - At every prequential step, compute BOTH common-state endpoint CDF forecasts $N_{tl}$ ($\lambda = 0$) and $T_{tl}$ ($\lambda = 1$) from the **same pre-observation latent state** of the tilted shadow (using the exact v6 grid weights $w_l$ with half-mass at $\tau$), accumulating:
       `num += sum_l w_l * (T_l - N_l) * (I_l - N_l)` and `den += sum_l w_l * (T_l - N_l)^2`
       (plus continue logging independent Gaussian vs tilted prequential score `D_tail` separately for diagnostics!).
     - At scheduled rebuilds set $\lambda_t = \mathrm{clip}(\text{num} / \text{den}, 0.0, 1.0)$ if `den > 1e-12` and `steps > 0` else `0.0` (for `"always_tilt"` force $\lambda_t = 1.0$; for `"switch_tilt"` use `1.0` if `D_tail > 0` else `0.0`).
     - Refit the deployed state from raw compressed sufficient statistics `(n, mean, sse, events)` at fixed $\lambda_t$: if $\lambda_t \le 10^{-6}$, set $\lambda_t = 0.0$ and deploy the exact pure Gaussian state (ZERO tilt parameters!).
   - **Location-Integrated Marginal Online Update (`P1-01` Exact Zero-Tilt Limit!)**:
     - For $\lambda > 0$ online assimilation, evaluate the marginal density $p_\lambda(y \mid m, v, h, a, \kappa) = \phi(y; m, v + \sigma^2)\,\mathbb{E}_{\ell \mid y, N}[R_\lambda(y, \ell)]$ via vectorized Gauss-Hermite over $\ell \mid y, N \sim \mathcal{N}(m + \frac{v}{v+\sigma^2}(y - m), \frac{v\sigma^2}{v+\sigma^2})$ with exact analytical score and marginal Fisher information (computed identically via the same marginal likelihood!), so as $\lambda \to 0^+$ BOTH the score (`E[u_h] = 0` identically!) AND Fisher information recover the exact Gaussian marginal update seamlessly! Preserve atomic scratch-then-commit and rollback on numerical failure.
   - Expose helper `block_scale_information_gaussian(h, v, b)` returning $\frac{1}{2} T'(h)^2 [b - 1 + (1 + b v / \sigma^2)^{-2}]$ and test it directly.

---

### B. `s_hetmoo_v7/allocation_v7.py` (Common Frozen Finite Experiment, Path A Stopping Flagship & Path B Two-Site Challenger)
1. **Exact Theorem 2 Two-Cover Terminal Selector**: Retain v6's exact `select_two_cover_frontier` (strict `(1, 1)` physical reference, returned-path Fréchet gap `two_cover_gap_frechet = max(0., hi - robust_returned)`).
2. **Horizon Separation**:
   - Per-job maximum $h = \min(8, \text{payable calls before next audit, lock, or terminal boundary})$.
   - Total opportunity-pricing capacity $H = \min(2h, \text{calls to boundary})$ when `horizon_mode="two_job"` (default), or $H = h$ when `horizon_mode="single_job"`.
3. **Common Frozen Finite Observation Experiment (`P0-01` Closed)**:
   - **Pre-screen menu**: Use fast vectorized physical-reference screening over the candidate pool + existing sites to form the retained finite menu (union of top $H + 2$ provisional jobs per duration, all admitted frontier sites, best opening & incumbent by feasible potential, plus reserve extremes/remote sites; cap cleanly so runtime stays well under `< 100 s` pooled at `B=800`!).
   - **Stratified Discrete Latent Measure $(\theta_\ell, w_\ell)$ per Retained Job**:
     - Represent local latent constraint posterior $(\mu_{3\ell}, h_{3\ell}, a_\ell, \kappa_\ell)$ by a compact positive discrete measure ($L_c$ atoms, e.g. $L_c \approx 16\text{--}24$ stratified strictly across the feasibility boundary so $\sum_\ell w_\ell = 1$, $\sum_\ell w_\ell c_\ell = \pi$ to `< 1e-10`, preserving positive feasible & infeasible strata whenever $0 < \pi < 1$, and carrying log weights when $\pi$ or physical-entry probability is tiny!).
     - Represent local objective posterior $(f_{1\ell}, f_{2\ell})$ using exact conjugate Gaussian updating (or stratified atoms coupled cleanly via conditional independence given latent parameters, with exact point mass for deterministic objectives or zero posterior variance!).
     - **CRITICAL**: Must preserve exact multi-draw scale learning! Since each latent atom $\theta_\ell$ has its own $(\mu_{3\ell}, \sigma_{3\ell}, a_\ell, \kappa_\ell)$, observing $n = (n_0, n_1, n_2)$ category counts automatically updates posterior weights $w_\ell(n) \propto w_\ell \prod_k a_{\ell k}^{n_k}$ over BOTH location AND variance — NO monotone $Z$ shortcut and NO $b J_1$ underestimation!
   - **Frozen $K = 3$ Observation Partition** (shared identically between planning and execution!):
     - Bin 0: exceedance ($y_3 > \tau$).
     - Bins 1 & 2: safe half ($y_3 \le \tau$), split at the pre-draw conditional median $m_{\mathrm{split}}$ of prospective physical objective improvement $\Delta_{\mathrm{obj}}(y_1, y_2)$ (or, when objectives are deterministic / variance is zero / improvement split is degenerate, split the safe half at the pre-draw conditional median $y_3^*$ of the safe constraint reading $y_3 \mid y_3 \le \tau$!).
     - Rare-entry refinement guard: if a job has $G_j \equiv 0$ on the coarse 3-bin split yet positive continuous physical-entry potential, refine its safe split threshold to the posterior-admissible boundary (still $K=3$) and recompute its table before finalizing!
     - Store each job's frozen `PartitionSpec` (exact threshold(s) and tie-breaking rule) so `optimizer_v7.py` maps every realized simulator vector $y$ into the EXACT same bin $k \in \{0, 1, 2\}$!
   - **Exact Vectorized Recombining Count-State Table (`S = 165` states at `h = 8, K = 3`)**:
     - Precompute static combinatorics once for $h = 1..8, K = 3$: count vectors `N` of shape `(S, 3)`, draw depth `t = N.sum(1)`, child index lookup `CHILD[s, k]`, and multinomial coefficients.
     - For ALL retained jobs in ONE vectorized NumPy batch:
       - Compute posterior weights $w_{j,\ell}(n)$, predictive bin probabilities $P_{j,k}(n)$, posterior feasibility $\pi_j(n) = \sum_\ell w_{j,\ell}(n) c_{j,\ell}$, posterior objective mean $\bar{f}_j(n)$, and exact incremental physical rectangle area $A_{-j}(\bar{f}_j(n))$ (against frozen physical front excluding $j$; strict `(1, 1)` physical box; ZERO padded HV!).
       - Local physical utility $L_j(n) = A_{-j}(\bar{f}_j(n)) \frac{[\pi_j(n) - (1 - \beta)]_+}{\beta}$, with $L_{j0} = L_j(0)$ for paid incumbents and $0$ for fresh openings.
       - Compute exact fixed-duration curves $G_j(b) = \mathbb{E}[L_j(n_b)] - L_{j0}$ for $b = 1..h$ using the **EXACT same forward probabilities** $P_{j,k}(n)$ (guaranteeing tower identity $G_j(b) \equiv \text{forced-duration value at root}$ to `< 1e-13`!).
     - **Fix `P2-01` (Singleton Zero-Baseline Log Preservation)**: Whenever `len(front_minus_j) == 0` and `L0 == 0.0` (both empty front AND singleton incumbent deletion at exact $\pi = 1 - \beta$), compute in log domain with common shift and preserve rival log curves!
4. **Path A — Exact Adaptive Certification Stopping (`alloc_mode="stopping"`, Recommended Flagship)**:
   - Run prefix-suffix multiple-choice knapsack (MCKP) on capacity $c = 0..H$ (with per-job durations $0..h$) to obtain exact static value $F(H)$, all single-deletion outside curves $F_{-j}(c)$ ($c = 0..H$), and LP upper envelopes $\bar{F}_{-j}(c)$ (via fast $O(J h \log(Jh))$ concave hull dual!).
   - Run vectorized backward induction over the $S \le 165$ states for each job $j$:
     $$S_j(n) = L_j(n) - L_{j0} + F_{-j}(H - t), \qquad V_j(n) = \max\Bigl\{S_j(n),\ \sum_{k=0}^{K-1} P_{j,k}(n) V_j(n + e_k)\Bigr\}$$
     (at $t = h$, $V_j(n) = S_j(n)$), plus exact LP upper recursion $\bar{V}_j(n)$ replacing $F_{-j}$ by $\bar{F}_{-j}$.
   - Initial stopping value $Q_j = \sum_k P_{j,k}(0) V_j(e_k)$. Compare all $Q_j$ against static $F(H)$ (break ties deterministically via lexicographic site key). Return winning `StoppingPlan` with exact frozen `PartitionSpec`, `stop_mask` array over the $S$ states, `Q_value`, `F_static`, `lp_upper`, `lp_upper_gap = max(0., lp_upper - Q_value)` (must satisfy `lp_upper_gap <= max_c(F_bar - F) + 1e-12`!), and omission bound!
5. **Path B — Exact Two-Site Contingent Portfolio (`alloc_mode="two_site"`, Controlled Challenger)**:
   - On the IDENTICAL finite experiment tables (`G`, `P`, `L`), extract exact 1-probe conditional curves $g_{i, 1+k}(z) = \mathbb{E}[L_i(n_{1+k}) - L_{i0} \mid Z_{i1} = z]$ for $z \in \{0, 1, 2\}, k \in \{0, \dots, h-1\}$ via forward propagation from $n = e_z$!
   - Build candidate probe set (all static-funded jobs + top unfunded jobs by Path A finite stopping upper bound, capped cleanly e.g. $\le 10$ candidates so $\binom{10}{2} = 45$ pairs $\times 9$ branches stays blazing fast!).
   - For each singleton $P = \{i\}$ and pair $P = \{i_1, i_2\}$ ($|P| \le H$), compute exact outside curve $F_{-P}(c)$ ($c = 0..H-|P|$) and exact expectation over $K^{|P|}$ branches:
     $$Q(P) = \sum_{z \in \{0,1,2\}^{|P|}} \Bigl(\prod_{i \in P} P_{i, z_i}(0)\Bigr) \max_{\substack{0 \le k_i \le h-1 \\ \sum k_i \le H - |P|}} \Bigl\{\sum_{i \in P} g_{i, 1+k_i}(z_i) + F_{-P}\Bigl(H - |P| - \sum_i k_i\Bigr)\Bigr\}$$
     with exact residual incremental MCKP and 1-fractional-job LP dual certificate on each branch!
   - Return winning `TwoSitePlan` with frozen `PartitionSpec`s for $P$, exact conditional suffix resolver `resolve_two_site_continuation(plan, z_bins)`, `Q_value`, `F_static`, and branch LP certificate!
6. **Also Support `alloc_mode="commit"`** (static MCKP on the identical finite tables, executing the highest-deletion-loss funded job's static block) and **`alloc_mode="fixed_stage"`** (honest same-build ablation).

---

### C. `s_hetmoo_v7/optimizer_v7.py`, `runner_v7.py` & `cluster/fh_hetkg_v7_dev_20261227/`
1. **Execution Semantics**:
   - **Path A (`stopping`)**: Freeze `StoppingPlan` before draw 1. Execute draw 1 on winning site $j^*$, update raw production GP filter & prequential scores on full raw $y$, map $y$ via frozen `PartitionSpec` to bin $k \in \{0, 1, 2\}$, advance count $n \leftarrow n + e_k$. Stop episode after draw $t$ iff `stop_mask[n]` is True OR $t == h$ OR a zero-probability support failure / forced filter rebuild occurs (log `support_failure_count` / `rebuild_interrupt_count` explicitly!). Release $h - t$ reserved draws and replan!
   - **Path B (`two_site`)**: Freeze `TwoSitePlan` for $P$ ($|P| \in \{1, 2\}$). Execute draw 1 on each site in $P$ sequentially (updating raw GP filter on each raw $y$, mapping each $y$ via its frozen `PartitionSpec` to bin $z_i$). Resolve exact residual suffix durations $(k_i)_{i \in P}$ via `resolve_two_site_continuation(plan, z_bins)` (unless forced rebuild interrupts), execute remaining $k_i$ draws on each site in $P$, log rollout accounting cleanly, and replan!
   - **Strict Accounting**: Verify `committed == delivered`, `sum(delivered) + n_audits == B - t0`, zero jobs crossing audits/lock/budget, exact logging of `lambda_final`, `lambda_history`, `det_obj_active`, `stopping_lp_gap_mean`, `episode_len_hist`, `support_failure_count`, `H_horizon_mode`, `anchor_mode`, and full CPU/BLAS metadata!
2. **Anchor Modes (`P1-04`)**:
   - Implement `anchor_mode in ("farthest", "opt_var", "minimax")`:
     - `farthest`: existing farthest-point 6 anchors.
     - `opt_var`: existing sequential integrated log-variance reduction 6 anchors.
     - `minimax`: exact response-free finite minimax rule over the candidate 6-site sets produced by `farthest` and `opt_var`, minimizing $\max\{R(S)/\min_D R(D), A(S)/\min_D A(D)\}$ with deterministic lexicographic tie-breaking (where $R(S)$ is max distance from any pilot site to nearest anchor in $S$, and $A(S) = \mathrm{tr}(M(C_0^{-1} + \frac{1}{2}\sum_{x \in S} x x^\top)^{-1})$ summed over active frames on `proj_U`).
3. **Registered v7 Variants (`FH_HETKG_V7_VARIANTS`)**:
   - `FH-HetKG` (Flagship: `alloc_mode="stopping"`, `horizon_mode="two_job"`, `tail_mode="shrink_tilt"`, `anchor_mode="minimax"`)
   - `FH-HetKG-TwoSite` (Path B challenger: `alloc_mode="two_site"`, `horizon_mode="two_job"`, `tail_mode="shrink_tilt"`, `anchor_mode="minimax"`)
   - `FH-HetKG-SingleH` (`horizon_mode="single_job"`)
   - `FH-HetKG-Commit` (`alloc_mode="commit"`)
   - `FH-HetKG-AlwaysTilt` (`tail_mode="always_tilt"`)
   - `FH-HetKG-Farthest` (`anchor_mode="farthest"`)
   - `FH-HetKG-OptAnchor` (`anchor_mode="opt_var"`)
   - 5 required honest same-build ablations: `FH-HetKG-Hom`, `FH-HetKG-Gauss`, `FH-HetKG-Unrep`, `FH-HetKG-FixedStage`, `FH-HetKG-NoBasis`.
4. **Cluster Scripts (`s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/`)**:
   - **`build_v7_ident_pilot.py`**: Fast Phase-1 Slurm-lease identification panel (`seeds 100..104`, targeting `slurm_node001..slurm_node006`, LPT sharded into ~18–24 shards!) crossing `FH-HetKG`, `FH-HetKG-TwoSite`, `FH-HetKG-SingleH`, `FH-HetKG-Commit`, `FH-HetKG-Farthest`, `FH-HetKG-OptAnchor`, `FH-HetKG-Hom`, `FH-HetKG-Gauss` on `ED-Staff-24` (`B=300, 800`), `Microgrid-BESS-24` (`B=300, 800`), `Het-RZDT2` (`B=300, 800`), `HD-Spectral-30` (`B=500`), `HD-Skewed-20` (`B=500`), and `Homo-Null-20` (`B=500`) — so we can cleanly select the winning controller/anchor on dev BEFORE running the full 17-cell Stage-2E panel!
   - **`build_v7_dev_pilot.py` & `analyze_v7_dev_on_hpc.py`**: Full 17-cell Stage-2E Slurm-lease dev panel builder & certified remote merge analyzer (matching `v6`'s strict gate logic G1–G5 + Spectral `<= 0.35 / <= 0.33` + `< 100 s` pooled B=800 + exact inversion decomposition).
   - **Manifest Hygiene (`P1-06`)**: In `SOURCE_MANIFEST_SHA256.json`, hash ONLY tracked Git files (explicitly exclude gitignored `engineering_cases/ed24_pilot_summary.json`!), verify all 55 remaining frozen dependencies against `cluster/fh_hetkg_dev_20261227/SOURCE_MANIFEST_SHA256.json`, compute `V7_SOURCE_SHA256`, and record Python/NumPy/SciPy/BLAS/CPU info.

---

## 3. Mandatory Verification Before Returning
Run and report EXACT commands & outputs:
1. `pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v` — ALL tests MUST pass with **0 warnings** and **cross-platform portable assertions** (covering: `P0-01` Path A 165-state vs ordered tree `0.0` diff, tower identities, sup-norm LP bound; Path B 1,000+ branches vs brute-force `< 1e-12` + 1-fractional-job LP bound; `P1-01` zero-tilt marginal score `< 1e-10` + exact block scale info + sufficient-stat compression at $\lambda \in \{0, 0.35, 1\}$; `P1-02` exact admission `< 1e-6` vs `quad` on both `v7_proj` & `Site_Checks` witnesses; `P1-03` total-signal/weight kernel boundaries & deterministic-objective interpolation + auto-revert; `P1-04` minimax anchor tie-breaking; `P2-01` singleton zero-baseline deletion log preservation; `DEV_SEEDS` fail-closed guard rejecting `seed=300`; end-to-end accounting reconciliation across Path A, Path B, Commit, FixedStage, Hom, Gauss, Unrep, NoBasis).
2. Run `python -B s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_ident_pilot.py` and `python -B s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_dev_pilot.py` cleanly.
3. Run a local single-thread BLAS timing & sanity check (`OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`) on `ED-Staff-24 B=800 s=100`, `Microgrid-BESS-24 B=800 s=100`, and `Het-RZDT2 B=800 s=100` for `FH-HetKG` (Path A) and `FH-HetKG-TwoSite` (Path B) to confirm pooled `B=800` wall time is **`< 100 s`** (optimize vectorization if any run exceeds target!).
4. Run `git diff --name-only` and confirm **ZERO edits** to all 14 protected directories.
