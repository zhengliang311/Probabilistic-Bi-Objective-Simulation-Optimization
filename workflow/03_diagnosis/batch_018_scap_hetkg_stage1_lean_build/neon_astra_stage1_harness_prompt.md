# Neon Surgical Harness Contract — Stage 1 Lean `SCAP-HetKG` Implementation (`batch_018`)

You are implementing **Stage 1** of the **Structurally-Compressed Adaptive-Partition Heteroscedastic Knowledge Gradient (`SCAP-HetKG`)** framework inside a brand-new, strictly isolated package `s_hetmoo_2026/s_hetmoo_scap/`.

Read the authoritative Stage-0 mathematical specification first:
- `workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md` (Sections 1–15 — follow EVERY mathematical formula and safeguard faithfully!)
- `workflow/01_brainstorm/attachments/SCAP_Stage0_Checks.py`
- `s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py` (frozen exact single-charge coverage DP — import and reuse directly!)
- `s_hetmoo_2026/benchmarks/synthetic_suite.py`, `s_hetmoo_2026/engineering_cases/ed_staffing_24.py`, `s_hetmoo_2026/engineering_cases/microgrid_bess_24.py`, `s_hetmoo_2026/s_hetmoo_v2/runner_v2.py` (read-only reference for exact problem & OOS evaluator interfaces!)

---

## 1. Hard Boundaries & File Whitelist (ZERO Violations Permitted)

1. **Create ONLY files inside `s_hetmoo_2026/s_hetmoo_scap/`**:
   - `s_hetmoo_2026/s_hetmoo_scap/__init__.py`
   - `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py` (target ~230–260 LOC)
   - `s_hetmoo_2026/s_hetmoo_scap/variance_event.py` (target ~250–280 LOC)
   - `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py` (target ~260–290 LOC)
   - `s_hetmoo_2026/s_hetmoo_scap/runner.py` (target ~150–180 LOC)
   - `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` (comprehensive verification & timing suite)
2. **Core LOC Discipline**: Total non-blank / total LOC across the 4 core solver/runner modules (`mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, `runner.py`) must remain clean, readable, and compact (strictly `<= 1,100` total lines, aiming for `~900–950` lines; zero ad-hoc heuristics, zero hidden logic in runner).
3. **ZERO Edits to Any Existing/Frozen Directory**: Do NOT modify ANY file outside `s_hetmoo_2026/s_hetmoo_scap/` (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v8/`, `s_hetmoo_cov/`, `cluster/`, `paper/`, `workflow/`). Verify `git diff --name-only` is completely empty before finishing!
4. **Zero Oracle / Simulator-Internal Leakage**: Inside `mean_proposals.py`, `variance_event.py`, and `acquisition_report.py`, access ONLY black-box attributes `prob.dim`, `prob.x_lower`, `prob.x_upper`, `prob.tau_e`, `prob.alpha`, `prob.hv_ref`, `prob.domain_type`, `prob.normalize`, `prob.denormalize_to_int`, and `prob.simulate(x_int, rng)`. NEVER access `prob.name`, `true_means`, `true_stds`, `true_chance_margin`, `is_truly_feasible`, `reference_front`, `constraint_noise_dist`, `evaluate_oos`, or `perm_idx` inside the solver!
5. **Sealed Confirmation Seed Guard**: `runner.py` must enforce a default `allowed_seeds=(100, 101, 102, 103, 104)` allowlist and explicitly reject any seed in `300..319` (`ValueError`) before executing any simulation or data lookup.
6. **Single-Thread BLAS / Clean Warnings**: Set `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1` before importing NumPy/SciPy in `runner.py`. Everything must pass `pytest -W error` cleanly.

---

## 2. Exact Mathematical & Algorithmic Specification (`SCAP_Stage0_Review.md` §§1–15)

### Module 1: `mean_proposals.py` — Sufficient-Statistic Archive, Compressed Orthogonal Mean GP & Dynamic Proposals
1. **Archive with Strictly Separated Fresh-Block Contrasts**:
   - Store per unique site `i`: `x_int`, `u` (normalized in `[0,1]^d`), count `n_i`, sample mean `ybar[i, 3]`, all-site within-site SSE `S[i, 3]` (for compressed Gaussian likelihood & score nomination), exceedance count `E[i]` (`G > tau_e`), AND a separate precommitted fresh-block contrast ledger `blocks`: each entry `(site_idx, k_b, T_b[3], step_committed, is_mandatory, is_discretionary_pair)` where `k_b = r_b - 1` (`r_b=1` contributes NO contrast block / `k_b=0`; a precommitted fresh pair `r_b=2` contributes `k_b=1, T_b = 0.5*(Y1-Y2)^2`; a triplicate `r_b=3` contributes `k_b=2, T_b = sum((Y - mean)^2)`).
   - An adaptively revisited singleton (`r_b=1` at an already-visited site) MUST update `n_i, ybar_i, S_i, E_i`, and MUST add **0** fresh variance contrast degrees of freedom!
   - Preserve exact zeros in `T_b`; detect deterministic channels automatically (e.g., if `n_fresh_blocks >= 4` and `max(T_b[:, o]) <= 1e-18`, mark channel `o` deterministic: use exact observed value at visited sites + tiny jitter `1e-10` in Cholesky solves).
2. **Compressed Orthogonal Structural GP (`Plumlee & Joseph 2018` + `SCAP_Stage0_Review.md` §3, §9)**:
   - Construct a fixed reference probability measure `Q` (deterministic low-discrepancy reference grid `U_ref` of e.g. 64–96 points in `[0,1]^d`).
   - Support two outcome-free orthogonal structural dictionaries:
     - **Box dictionary**: intercept + standardized discrete linear & centered quadratic columns;
     - **Profile (DCT-II) dictionary**: intercept + exact orthonormal low-frequency DCT-II modes ($K = \min(8, d-1)$) + squares when `domain_type == "profile"` (or compared once via fixed-reference compressed marginal likelihood, disabled cleanly when `disable_compression=True` for `Raw-NoComp` ablation!).
   - Project residual Matérn-5/2 kernel $K$ strictly orthogonal to basis $B$ under reference measure $Q$:
     $$K^\perp(x, x') = K(x, x') - K(x, U_{\mathrm{ref}}) Q B (B^\top Q K_{\mathrm{ref}} Q B + 10^{-10} I)^{-1} B^\top Q K(U_{\mathrm{ref}}, x').$$
   - Select kernel hyperparameters from a **small fixed discrete menu** (e.g., 4–6 lengthscale/amplitude scales, NO fragile continuous L-BFGS ARD optimization -> 0 fit nonconvergences and fast wall time!) using exact compressed Gaussian negative log-likelihood (including the exact count-dependent constant!):
     $$\mathcal{L}_{\mathrm{full}} = \frac{1}{2}\left\{\log|C| + (\bar{y} - m)^\top P (\bar{y} - m) + \sum_i \bigl[(n_i - 1)\log v_i + S_i / v_i\bigr]\right\} + \text{const},$$
     where $C = K_{\mathrm{tot}} + \mathrm{diag}(d_i)$, $d_i = v_i / n_i$, $P = C^{-1}$, $a = P(\bar{y} - m)$ (with proper trend prior covariance $\tau_\theta^2 I$ folded into $K_{\mathrm{tot}} = \tau_\theta^2 B B^\top + K^\perp$).
   - Cache Cholesky/precision $P = C^{-1}$ to provide exact $O(m^2)$ LODO residual $a_i / P_{ii}$, total LODO variance $1 / P_{ii}$, and latent LODO variance $1 / P_{ii} - d_i$.
   - Apply Section 10A vanishing site mean blend at visited sites: $\hat{\mu}_{\mathrm{blend}}(x_i) = (n_i \bar{y}_i + \kappa_s \hat{\mu}_{\mathrm{gp}}(x_i))/(n_i + \kappa_s)$ (with $\kappa_s = 16.0$, returning pure GP prediction at unvisited sites).
3. **1,536-Candidate Dynamic Proposal Generator (`SCAP_Stage0_Review.md` §8, §14)**:
   - Generate ~1,536 deduplicated integer candidates per decision (vectorized, fast `< 15 ms`):
     - ~768 global/discovery proposals: extreme faces/corners (including all-low/all-high nuisance faces), Latin/Sobol box points, and cheap coordinate sweeps optimizing randomized objective-simplex lower-confidence scalarizations (including raw endpoint moves & ordered DCT moves);
     - ~768 local/boundary proposals: perturbations around current posterior Pareto frontier & chance-boundary straddling sites varying BOTH mean-active coordinates AND nominated variance-only coordinates!

### Module 2: `variance_event.py` — Common Contrast Likelihood, Score Nomination, Routes A/B/C & Operational Event Model
1. **Exact Compressed-Likelihood Variance Coordinate Nomination (`SCAP_Stage0_Review.md` §3)**:
   - Given current cached $(P, a, d_i, v_i, S_i, n_i)$ for output $o$, compute exact fixed-model log-variance score and information:
     $$s_i = \frac{1}{2}\!\left[\frac{S_i}{v_i} - (n_i - 1) + d_i(a_i^2 - P_{ii})\right], \qquad I = \frac{1}{2}\!\left\{\mathrm{diag}(n_i - 1) + D (P \circ P) D\right\}, \quad D = \mathrm{diag}(d_i).$$
   - Build a separate fixed candidate variance dictionary per output (scaled box linear/quadratic columns, DCT modes when `domain_type == "profile"`, and fixed quartile/median split indicators; remove nuisance span $Z$ containing intercept via $h_\perp = h - Z(Z^\top I Z)^\dagger Z^\top I h$) and rank nondegenerate columns by $(h_\perp^\top s)^2 / (h_\perp^\top I h_\perp)$.
   - Maintain top-$r_\sigma$ (default 4) nominated variance axes per output, refreshed every 16 paid calls at the next block boundary.
2. **Three Competing Routes on ONE Shared Convex Contrast Objective (`SCAP_Stage0_Review.md` §2)**:
   $$\ell(\eta) = \frac{1}{2}\sum_{b} \bigl[k_b \eta(x_b) + T_b e^{-\eta(x_b)}\bigr] + \mathcal{R}(\eta).$$
   - **`route="A"` (`CAP` — Regularized Adaptive Compressed Partition)**: Depth $\le 2$ binary tree over quartile/median cuts on nominated axes; candidate split requires $\min(k_L, k_R) \ge 6$ fresh contrast df and $\ge 2$ distinct sites per side, ranked by contrast-loss reduction; **forward fresh-block predictive screen** compares frozen split vs. frozen parent on the next 16 contrast degrees (requiring support on both sides) and reverts to parent if $\ell_{\mathrm{root}} - \ell_{\mathrm{split}} \le 0$. Leaf variance:
     $$\tilde{v}_C = \frac{T_C + \kappa m_C}{k_C + \kappa}, \qquad \kappa = 2.0,$$
     where $m_C$ is pooled root contrast scale (with exact Inv-Gamma shape $a_C = 1 + (k_C+\kappa)/2$, scale $b_C = (T_C + \kappa m_C)/2$ for quadrature uncertainty!).
   - **`route="B"` (`CSGP` — Finite-Rank Smooth Log-Variance)**: Intercept + linear terms + $\le 12$ smooth RBF/Matérn anchor features on top-4 nominated axes, ridge penalty on non-intercept weights, damped Newton minimization of $\ell(\eta)$ + exact Laplace posterior variance on $\eta(x)$!
   - **`route="C"` (`HP` — Joint Leaf + Centered Smooth Residual)**: $\eta(x) = a_{C(x)} + b^\top[\psi(x) - \bar{\psi}_{C(x)}]$ (contrast-weighted cell centering, dropping singular columns) fitted in ONE joint convex damped-Newton objective!
   - **Section 10A Vanishing Site Variance Blend**: At visited sites with $k_x$ fresh contrast df and mean contrast $\bar{D}_x = T_x / k_x$, blend $\hat{v}(x) = (k_x \bar{D}_x + \kappa_s v_{\mathrm{shared}}(x))/(k_x + \kappa_s)$ ($\kappa_s = 16.0$).
   - **Ablation Switches**:
     - `homoscedastic=True`: freeze $v_{\mathrm{shared}}(x) \equiv \tilde{v}_{\mathrm{root}}$ (still keeping identical proposals, mean GP, event safeguard, and terminal DP).
     - `no_cross_site_var_update=True` (**Decisive Hostile-Referee Control!**): When a discretionary pair is observed at site $x_b$, allow it to update site $x_b$'s own local variance blend $\hat{v}(x_b)$ and all mean/event updates, but **DO NOT include discretionary pairs in the cross-site shared variance model (`A/B/C`)** (shared variance uses only initial + mandatory contrast blocks, keeping a clean counterfactual comparison!).
3. **Clean Separation of Physical Event, Predictive Exceedance & Posterior Design Feasibility (`SCAP_Stage0_Review.md` §5, §11)**:
   - Given latent mean $(m_3(x), s_3(x))$ and scale uncertainty distribution over $v_3(x)$ (exact Inv-Gamma quantile quadrature for Route A; 7-point Gauss-Hermite for Routes B/C), compute BOTH:
     - Predictive single-draw exceedance: $\bar{\theta}_G(x) = \mathbb{E}_v[\bar{\Phi}((\tau - m_3(x))/\sqrt{v + s_3(x)^2})]$;
     - Posterior design feasibility probability: $p_G(x) = \mathbb{E}_v[\Phi((\tau - m_3(x) - z_{1-\alpha}\sqrt{v})/s_3(x))]$ (inclusive indicator at $s_3=0$).
   - **Prequential Operational Exceedance Expert (`T`)**: Ridge logistic regression of $B = \mathbb{I}\{G > \tau\}$ on intercept + frozen pre-observation standardized margin $(\tau - \hat{\mu}_3)/\hat{\sigma}_3$ (fitted strictly on past rows BEFORE each block; proper ridge prior preventing separation; Gaussian Laplace approx gives $p_T(x) = \Phi((\mathrm{logit}(\alpha) - m_{\mathrm{logit}})/s_{\mathrm{logit}})$ and predictive $\bar{\theta}_T(x)$). Update equal-prior expert weights sequentially BEFORE observing each draw so $L_{\mathrm{mix}} \le \min(L_G, L_T) + \log 2$ holds exactly!
   - **Section 11 Distribution-Free Site Guard**: At visited site $j$ with $n_j$ draws and exceedance fraction $\hat{\theta}_j$, radius $b_{jn} = \sqrt{\log(\pi^2 n_j^2 / (3 \delta_B w_j))/(2 n_j)}$ ($\delta_B = 0.05$, arrival-index mass $w_j = 6/(\pi^2 j^2)$): set $p = 1$ if $\hat{\theta}_j + b_{jn} \le \alpha$, $p = 0$ if $\hat{\theta}_j - b_{jn} > \alpha$, else use the working prequential probability $p_{\mathrm{mix}}(x)$.

### Module 3: `acquisition_report.py` — Finite-Horizon Coverage Allocation (Sec. 6A), Integrated Two-Call Continuation KG (Sec. 7A) & Exact Strict-Antichain DP
1. **Default Operating Schedule (`SCAP_Stage0_Review.md` §8, §14)**:
   - **Initialization (`30` calls)**: 6 dispersed space-filling triplicates (`6 × 3 = 18` calls -> 12 initial pure-error df) + 12 distinct space-filling singletons (`12` calls), identical for a given `(problem, seed)` across comparable arms! (In `ZeroRep` ablation: 30 distinct singletons.)
   - **Mandatory Paid Discovery Pairs**: At calendar thresholds $j^2$ starting $j=6$ (`36, 49, 64, 81, 100, ...`, reserving 2 calls whenever $H \ge 2$ and threshold crossed), execute 1 precommitted fresh pair alternating 50% uniform full-box / 50% structural discovery (skipped ONLY in `ZeroRep`, which uses 1-call mandatory singletons).
2. **Compact Planning Slate & Architecture I Convex Coverage-Loss Allocation (`SCAP_Stage0_Review.md` §6, §6A)**:
   - Normalize objectives to `[0, 1]` using fixed physical reference corner `hv_ref` and observed/known lower anchor so rectangles $R_i = [x_i, 1] \times [y_i, 1]$ have areas $A_i = (1 - x_i)_+ (1 - y_i)_+$.
   - Build compact slate `D` of up to 16 top unvisited candidates (balanced across: highest scalarized lower-confidence objective improvement + highest boundary uncertainty + structural discovery quota independent of $p$!) and up to 16 paid candidates (current `W^*` frontier + top deletion-loss / boundary-uncertain substitutes).
   - Construct frozen linear-Gaussian margin model $g_i = h_i^\top w + d_i^0$ with local tangent $(1, z_{1-\alpha}\sigma_{3,i}/2)$ combining mean feature vector and shared variance feature vector (from Route A/B/C!), current precision $\Lambda$, and per-action deterministic information matrices $I_a \succeq 0$ (`c_a=1` opening/repeat adds mean precision $1/v_i$; `c_a=2` fresh pair adds mean precision $2/v_i$ AND shared contrast log-scale precision $1/2$ along the site's variance feature vector — explicitly propagating variance precision to ALL other sites in `D`!).
   - Minimize the convex objective over remaining discretionary budget $H_{\mathrm{disc}}$:
     $$J(n) = D_{\mathrm{miss}}(n) + \frac{1}{4\beta}\sum_{i \in D} A_i e^{-z_i^2/2}\sqrt{\frac{v_i(n)}{v_i(0)}} \qquad \text{s.t. } \sum_a c_a n_a \le H_{\mathrm{disc}},$$
     using exact overlap-aware $D_{\mathrm{miss}}(n)$ over shared feasibility draws (or fast cell grid), greedily adding affordable blocks with largest reduction per call, and computing the exact convex relaxation subgradient gap $g^\top n - \min_{y \in \mathcal{B}} g^\top y$!
   - Execute one funded opening first if any (unless a fresh pair achieves higher per-call reduction or wins the integrated KG check below), else highest-value funded repeat/pair; a planned pair (`c_a=2`) is indivisible!
3. **Architecture II Integrated Two-Call Continuation KG Comparison (`SCAP_Stage0_Review.md` §7A)**:
   - At scheduled epochs (every `kg_compare_interval` discretionary decisions, default 4, when $H_{\mathrm{disc}} \ge 2$), compare the Section 6A funded first block against the best opposite-type two-call prefix (fresh pair vs. two openings vs. open+repeat) followed by the fixed $H_{\mathrm{disc}}-2$ continuation: draw $L=24$ common low-dimensional normal posterior-mean realizations $N(\mathbb{E}_t w, \Sigma - \Sigma_a)$, compute post-plan $p'_i$, and evaluate expected `solve_coverage_all_deletions` value $\mathrm{KG}_{H,b}(a) = \mathbb{E}_t[W^*_{t+H} \mid a, b] - W^*_t$! Pick the prefix with higher integrated KG (keeping incumbent on unresolved numerical tie).
4. **Ablation Modes inside Module 3**:
   - `fixed_stage=True`: identical init + mandatory pairs, spend discretionary exploration strictly on openings until final 10% of budget, then spend discretionary replications on frontier sites!
   - `obj_only_kg=True` (`Tan-ObjOnly-KG`): replace Section 6A/7A acquisition with classic objective-only correlated KG (`max(KG_1, KG_2)` / Pareto-KG on objectives 1 & 2, keeping identical proposals, variance model, and terminal DP!).
5. **Terminal Selector**:
   - Apply tie-coalescing ($\tau_N = 10^{-4} (\max(1, \min n_i))^{-1/4}$) on estimated objectives of all paid sites, call frozen `s_hetmoo_cov.coverage_dp.solve_coverage_all_deletions(f_norm, p_final, beta_risk=0.25)`, and return the exact strict-antichain recommendation set!

### Module 4: `runner.py` — Shared Runner, Strict Seed Allowlist & Full Trajectory/Cross-Site Receipts
- Support method names: `SCAP-A`, `SCAP-B`, `SCAP-C`, plus ablations `<route>-Hom`, `<route>-Raw`, `<route>-ZeroRep`, `<route>-FixedStage`, `<route>-ObjOnlyKG`, `<route>-NoCrossSiteVar`.
- Enforce `DEV_SEED_ALLOWLIST = (100, 101, 102, 103, 104)` (strictly rejecting `300..319`!).
- Record complete receipts: exact `total_evals == budget`, `hv`, `hv_ratio`, `gd_feas`, `igd_feas`, `cvr` (empty = `1.0`), `u_cov` & `u_excl` (via frozen `realized_utilities`), `wall_time_sec`, `n_unique`, `n_fresh_pairs`, `n_splits_accepted`, `cross_site_var_updates`, `conv_gap_mean`, `kg_flips`, and per-checkpoint trajectories!

---

## 3. Mandatory Verification Suite (`test_scap_hetkg.py`) — ALL 11 Stage-1 Gates MUST PASS!

Write comprehensive tests in `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` covering EVERY item of `SCAP_Stage0_Review.md` §15:
1. Full vs. compressed Gaussian likelihood (including count constant), gradients (vs finite differences `< 1e-8`), total vs latent LODO variance, and brute-force whole-site deletion (`< 1e-8`), including $n_i=1$, unequal counts, collinear columns, exact zeros.
2. Section 1 bias fixtures (`1.3582827` clamped LODO & `1.2419707` stopped $S^2$) + fresh-block accounting (revisited singleton adds `0` fresh df, committed pair adds `1`, triplicate adds `2`, deterministic channel handling).
3. Common contrast loss $\ell(\eta)$ finite-difference gradient check across Routes A, B, C + variance score nomination on a synthetic misaligned variance fixture + expected XOR invisibility fixture + empty/low-support leaf backoff.
4. Tail semantics: exact Student-$t$ conjugate check, additive-variance quadrature vs high-order `scipy.integrate.quad`, equal-moment opposite-feasibility check (Gaussian vs shifted Exp), prequential log-loss telescoping $L_{\mathrm{mix}} \le \min(L_G, L_T) + \log 2$, Hoeffding site guard at threshold, zero same-response leakage.
5. Strict-antichain DP exhaustive enumeration on tiny archives (including dominated replacement `(0,0),(.5,.5)` with `p=(.8,1)` -> `0.25` vs unrestricted `0.40`, ties, $p=c$, negative coords) and exact realized $U_{\mathrm{excl}} - U_{\mathrm{cov}} = 3 B_{\ge 2}$.
6. Section 6A convex coverage-loss bound (572 tiny coherent cases + Gaussian $\mathbb{E}[p'(1-p')] \le \frac{1}{4}e^{-z^2/2}\sqrt{v(n)/v(0)}$ quadrature), tiny-horizon integer comparison, convex subgradient gap $\ge 0$, shared-variance cross-site precision update, and Section 7A integrated two-call continuation KG test.
7. `NoCrossSiteVarianceUpdate` causal isolation test (verifying discretionary pair updates local site variance & mean, while leaving off-site shared variance untouched!).
8. Zero-oracle-leakage API test (running `SCAP-A/B/C` on a wrapper proxy object that raises `RuntimeError` if ANY forbidden attribute like `name`, `true_means`, `true_stds`, `reference_front`, `evaluate_oos`, `constraint_noise_dist` is ever accessed!).
9. Strict seed allowlist guard test (verifying seeds `300..319` are unconditionally rejected!).
10. Bitwise reproducibility test (two identical calls with same seed produce identical action receipts & recommendations) and exact `total_evals == budget` check across all 3 routes + all 6 ablations at small budget (`N=60`).
11. Single-threaded `N=800` synthetic runtime test (`OMP_NUM_THREADS=1`, `Het-RZDT2` and `HD-Nonlin-20` or `HD-Sparse-20` at `N=800`) asserting total wall time `< 200.0` seconds (and reporting exact breakdown!).

Run `pytest -W error -v s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`, verify core LOC count, and verify `git diff --name-only` is empty! Report exact test results, LOC breakdown, and `N=800` timing in your final summary.
