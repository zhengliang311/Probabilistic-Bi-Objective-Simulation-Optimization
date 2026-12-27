# Neon Surgical Harness Contract — Build `FH-HetKG` v7.1 (`s_hetmoo_v7_1/` + `cluster/fh_hetkg_v7_1_dev_20261227/`)

Please reply in English.

You are implementing **FH-HetKG v7.1** from the verified Round-11 Tier-W architectural specification (`workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments/FH_HetKG_v7_1_TierW_Review.md`) and its verified local check scripts (`workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments/FH_HetKG_v7_1_Verification_extracted/verification/`), starting from the frozen v7 implementation in `s_hetmoo_2026/s_hetmoo_v7/` and `s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/`.

---

## 1. Strict File Whitelist & Zero-Drift Guardrails (NON-NEGOTIABLE)
- **Allowed New Files ONLY (9 files total)**:
  1. `s_hetmoo_2026/s_hetmoo_v7_1/__init__.py`
  2. `s_hetmoo_2026/s_hetmoo_v7_1/surrogate_v7_1.py`
  3. `s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py`
  4. `s_hetmoo_2026/s_hetmoo_v7_1/optimizer_v7_1.py`
  5. `s_hetmoo_2026/s_hetmoo_v7_1/runner_v7_1.py`
  6. `s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py`
  7. `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_ident_pilot.py`
  8. `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_dev_pilot.py`
  9. `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/analyze_v7_1_dev_on_hpc.py`
- **ZERO modifications** to ANY existing tracked file or ANY of the **16 protected directories**:
  `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `s_hetmoo_v6/`, `s_hetmoo_v7/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`, `cluster/fh_hetkg_v7_dev_20261227/`.
- **Do NOT** edit `workflow/` files, do NOT run `git commit`, do NOT export bundles with `--output-dir` (Neon will commit first and run `--output-dir` after audit).
- **Seed Isolation**: `DEV_SEEDS = range(100, 105)` ONLY. Strict `check_seed` accepts ONLY Python `int` (non-bool) and `np.integer` with `dtype.kind in ("i", "u")` inside `range(100, 105)`. Blind confirmation seeds `300..319` MUST be rejected with `ValueError` and NEVER run.
- **Zero Cheating / Zero Tan Precursor**: Zero benchmark-name branching, zero oracle leakage, zero unpublished Tan precursor citations/comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`). Keep all single-threaded BLAS limits (`threadpool_limits(limits=1, user_api="blas")`).

---

## 2. Exact Technical Specification (Read `FH_HetKG_v7_1_TierW_Review.md` §§2–9 & Verification Scripts Before Coding!)

### A. `allocation_v7_1.py` — Option 1B Analytic Objectives, Targeted 4-Bin Constraint Counts, Centered Stopping, `FirstSign` Challenger, Canonical PSD Square Root
1. **Canonical Symmetric PSD Square Root in `constraint_atoms`**:
   - Replace `vec * sqrt(var)` (`eigh` eigenvector factor) with the **canonical symmetric PSD square root** $R = U \Lambda_+^{1/2} U^\top$ (for $W = (h, a, \kappa)$ with fixed physical coordinate order) and consistent conditional location loading $\ell = \Sigma_{\mu W} R^\dagger$ using a shared backward-error numerical rank rule (`tol = eps * max(d, 1) * max(eig, 0)`). Reject materially indefinite covariances (`min_eig < -1e-7 * max(1, max_eig)`).
   - Must be invariant (`< 1e-13`) to all 8 eigenvector sign flips, repeated-eigenvalue rotations, and rank-deficient covariances (reproduce and pass `Orientation71.py` invariants).
2. **Option 1B Analytic Gaussian Objective Integration + Targeted 4-Bin Constraint Partition (`build_tables`)**:
   - Compute posterior-mean displacement variance $s_k^2(t) = \frac{t v_k^2}{\nu_k + t v_k}$ for $t = 1, \dots, h$, with $s_k(t) = \sqrt{v_k}$ for $t \ge 1$ when $\nu_k = 0, v_k > 0$, $s_k(t) = 0$ when $v_k = 0$, and $s_k(0) = 0$.
   - Compute exact strip-integrated incremental physical area $\bar{A}_{-j}(t)$ against the strict `(1, 1)` frozen Pareto staircase via `_area` (exact paid-incumbent self-deletion by identity once; exact `_log_positive_part` when front is empty or standardized gaps are very negative, guarding tiny strip differences and singleton zero-baseline deletion).
   - Build `K_c = 4` constraint-only bins (`exceed`, `high_safe`, `mid_safe`, `deep_safe`; `495` recombining count states at `h = 8`) initialized at safe predictive terciles (`1/3`, `2/3`).
   - **Mandatory Targeted Admission Re-Split**: For any menu row with `pi.max(1) <= 1 - beta` and finite prior admission log-probability (`isfinite(aux[:, 9])`), run `_posterior_edge` to find a qualifying safe cutoff $e < \tau$, preserve a distinct interior cutoff so $Y_3 \le e$ is a union of bins, and rebuild `pi, P, log_P` on those frozen raw cutoffs! Log exact zero-gain diagnostic categories (physical zero, atom support, bin loss, underflow) cleanly.
   - Terminal local reward: $L_j(n) = \bar{A}_{-j}(|n|) \frac{[\pi_j(n) - (1-\beta)]_+}{\beta}$ (and matching `log_L = log_area[:, grid.t] + log(fac)` with scaling shift when `max log_L < -27`). Baseline $L_{j0} = L_j(0)$ for paid sites, `0` for unopened sites.
   - **Stable Paid-Site Martingale Static Gain**: For paid rows (`L0 > 0`) when forward transitions satisfy the posterior martingale identity within `1e-10`, compute $G_j(b) = (\bar{A}_b - \bar{A}_0) r(p_0) + \bar{A}_b \Delta r_b$ where $\Delta r_b = \frac{1}{\beta} E[(1-\beta - \pi_b)_+]$ (for $p_0 \ge 1-\beta$) or $\frac{1}{\beta} E[(\pi_b - (1-\beta))_+]$ (for $p_0 < 1-\beta$), preventing cancellation on nearly-known incumbents.
3. **P0 Fix — Numerically Centered Integer Optimal Stopping + Global & Selected-Job LP Certification**:
   - **Default Horizon**: `horizon_mode = "single_job"` -> $H = h = \min(8, \text{calls to next hard boundary})$. `DoubleH` (`horizon_mode = "two_job"`) sets $H = \min(2h, \text{capacity})$ while keeping `h` and retention width `h + 2` strictly fixed!
   - **Centered Recursion**: Define $\delta_j(t) = F_{-j}(H - t) - F_{-j}(H - t - 1)$. Recurse bottom-up:
     $$W_j(n) = \max\left\{L_j(n),\ \sum_{k=0}^{3} P_k(n) W_j(n + e_k) - \delta_j(t)\right\}, \qquad W_j(n_h) = L_j(n_h)$$
     with stop on equality (`cont <= L_j(n)`).
   - **Mandatory Zero-Reward Subtree Guard (BOTH Linear & Log Domain!)**: Propagate bottom-up boolean `has_pos_desc[j, state]` (true iff at least one reachable strict descendant has `L > 0` / finite `log_L`). Any node with `not has_pos_desc` MUST set `stop = True` without propagating any outside value — guaranteeing **0 false continuations on zero-reward subtrees** (reproduce & pass the Microgrid 56-prefix witness and the two-job flat-tie witness!).
   - **Centered Log-Domain Recursion (`L0 == 0` underflow rows)**: Do NOT copy v7's uncentered `logaddexp`! Instead compute exact `log_delta` for $\delta_j(t) > 0$ (using stable log-difference / higher-precision fallback when two outside sums are near-equal) and compare `log_cont_W` vs `logaddexp(log_L, log_delta)` (stopping immediately whenever `not has_pos_desc` or `log_cont_W <= logaddexp(log_L, log_delta)`), and when continuing compute `log_cont_W + log1mexp(log_delta - log_cont_W)`.
   - Root value $Q_j = F_{-j}(H - 1) + \sum_k P_k(0) W_j(e_k) - L_{j0}$. Compare against static optimum $F_{\rm all}(H)$ (breaking ties by largest deletion loss $F_{\rm all}(H) - F_{-j}(H)$, then fixed site key, matching `Commit`).
   - **Exact Selected-Job & Global LP Certificates**: Run the same centered recursion separately with LP upper outside curves $\bar{F}_{-j}(c)$, restoring $\bar{F}_{-j}(H - 1)$ at the root to get $\bar{Q}_j$. Report BOTH `lp_upper_gap = max(0., \bar{Q}_{j^*} - Q_{j^*})` AND `global_lp_gap = max(0., max(\bar{F}_{\rm all}(H), max_j \bar{Q}_j) - Q_{j^*})`.
4. **Matched Challenger `FirstSign` (`alloc_mode = "first_sign"`) & Retire `TwoSite`**:
   - Permanently omit `two_site` / `TwoSitePlan` from `v7_1`!
   - Implement `first_sign_plan(tables, H)`: identical 4-bin constraint partition and identical static curves `G` & outside curves `F_{-j}`, revealing ONLY the signs of both first-draw objective innovations (`y_k / ref_k <= f_k` vs `> f_k`).
   - Compute exact univariate conditional positive parts $B^-(u, t)$ via `scipy.special.owens_t` (see `Hybrid71.py:sign_parts` and `FH_HetKG_v7_1_TierW_Review.md` §4), handling $\rho = 1$, extreme negative gaps cleanly (no rare-row fallback to constraint-only stopping! Compute scaled/log conditional branch expectations seamlessly when `log_shift != 0` or `log_outside is not None`), and full paid self-deletion difference `[B_1^s(x_{j+1}) - B_1^s(x_j)][B_2^{s'}(y_{j-1}) - B_2^{s'}(y_j)]`. Average of all 4 sign branches MUST equal 1B's $\bar{A}_{-j}(t)$ to `< 1e-11`!
   - Solve the 4 sign-conditioned centered stopping problems, average root values $\frac{1}{4}\sum_{s=0}^3 Q_j^{(s)}$ and LP upper bounds $\frac{1}{4}\sum_{s=0}^3 \bar{Q}_j^{(s)}$, and select the active branch `stop_mask` upon observing draw 1's objective innovation signs in `optimizer_v7_1.py`.
5. **Complete Omission Bound**:
   - For 1B, bound every omitted pool/menu site by $U_j = \bar{A}_j(h) \bar{\pi}_j$ (deducting paid baseline if paid), where $\bar{\pi}_j \le 1$ uses the exact necessary marginal upper bounds from $\Phi(z) \le \alpha/(1-\lambda)$ (when $1-\lambda > \alpha$) and $\Phi(z_T) \le \alpha/\lambda$ (when $\lambda > \alpha$) with conservative Gaussian integration (or `1.0` if unresolved). For `FirstSign`, use the conservative RMS rectangle bound $\prod_k \sqrt{(1-f_k)_+^2 + v_k}$. Total omission bound = sum of top $H$ nonnegative omitted bounds across ALL candidates omitted by BOTH prescreen AND `_retain`!

### B. `surrogate_v7_1.py` — Moment-Shrinkage Tilt, Conditioned Kernel Solver, `P1-E`, `P1-A`
1. **Hyperparameter-Free Proper-Score Moment Shrinkage (`RC-3`)**:
   - In `prequential_score_step`, accumulate exact predictable Gaussian-null numerator variance in $O(G)$ grid time (per candidate basis!):
     ```python
     d = w * (forecasts[j] - normal)
     V_inc = float(np.sum(d * d * normal + 2.0 * d * np.r_[0.0, np.cumsum(d * normal)[:-1]]) - (normal @ d) ** 2)
     self.null_var += max(0.0, V_inc)
     ```
   - In `_choose_lambda()`:
     - For `tail_mode == "raw_shrink_tilt"`: reproduce v7 raw `clip(num / den, 0., 1.)` (`> 1e-6`).
     - For `tail_mode == "shrink_tilt"` (default): let `A, B, V = self.num, self.den, self.null_var`. If `not self.steps or B <= 1e-12 or A <= 0. or A * A <= V`: return `0.`. Else `gamma = 1. - V / (A * A)`, `x = min(1., gamma * A / B)`, `C = self.D_tail - 2. * A + B`, `R = B * (1. / gamma - 1.)`, return `float(x)` ONLY if `C + 2. * A * x - (B + R) * x * x > 0.` else `0.`!
     - Also accumulate deployed prequential loss (`deployed_loss_sum`) separately for honest diagnostics.
2. **Conditioned Kernel Endpoint & Interior Mixture Solver (`RC-4`)**:
   - Keep black-box noiseless equality detection on objectives (`allow_deterministic=True` on objectives, `False` on constraint).
   - At noiseless `linear` endpoint: use centered rank-revealing SVD/QR with backward-error support test $\|r\|_2 \le 10 \cdot \epsilon_{\rm mach} \cdot \max(m, d) (\|y\|_2 + \|X\|_2 \|\hat{b}\|_2)$. If out of affine support (like ED's cyclic ramp cost), mark `linear_out_of_support = True` cleanly (do NOT count as an optimizer convergence failure!), while keeping the exact jitter-regularized scalar profiled amplitude on-support.
   - Use scalar profiled amplitude (`scipy.optimize.minimize_scalar` / Newton) at the linear endpoint (strictly convex in $\log A$ on support).
   - Retain all $d$ ARD length scales at $w = 0$ (`matern`). Warm-start interior `ard` from the qualified `matern` ARD coordinates (and a separate interior start if `matern` landed at a boundary), use physical bounded $w \in [0, 1]$ with improved L-BFGS-B budget (`100` / `120` on restart, centered restart offsets, `ftol=1e-10`), compute exact inward face derivative $\partial_w L = \frac{A}{2}\operatorname{tr}\{[P - (Py)(Py)^\top](K_L - \widetilde{K}_M)\}$ (with residual diagonal in $\widetilde{K}_M$), re-evaluate original projected KKT residual at `1e-3`, and log separate counters: `unqualified_interior_count`, `selected_fit_nonconverged_count`, `fixed_fallback_count`, `linear_out_of_support_count`.
3. **`P1-E` — Reciprocal Analytic-$a$ Admission Integration**:
   - Retain exact closed-form Gaussian ($\lambda = 0$) and full-tilt ($\lambda = 1$) paths.
   - For $0 < \lambda < 1$: implement reciprocal analytic integration over $a \mid u$, where $u = (\mu, h, \kappa)$, using full correlations ($m_{a|u} = m_a + \Sigma_{au}\Sigma_{uu}^+(u - m_u)$, $s_{a|u}^2 = \Sigma_{aa} - \Sigma_{au}\Sigma_{uu}^+\Sigma_{ua}$ with rank-revealing PSD factor on $\Sigma_{uu}$ and stable tails for $q = (\alpha - (1-\lambda)\Phi(z))/\lambda$ and $1 - q$, inclusive inequality when $s_{a|u} = 0$).
   - Select pivot (`mu` vs `a`) via unit-consistent directional width comparison at the crossing: $s_{a|u}\lambda\phi(z_T)$ vs $(s_{\mu|h,a,\kappa}/\sigma)[(1-\lambda)\phi(z) + \lambda b \phi(z_T)]$.
   - Whenever successive quadrature orders straddle `0.75` (or lie within `1e-3` of `0.75`), cross-check with the opposite orientation and higher orders (32/64/96); increment `admission_unresolved_count` on persistent disagreement.
   - Must classify ALL 3 `P1-E` witnesses accurately (`N -> 0.750001101`, `D -> 0.748138298`, `P -> 0.749593253`), ALL 15 prior/correlated states, and covariance ranks `0..4`!
4. **`P1-A` — Fixed-Episode-Start Gaussian Cavity Block Update**:
   - Implement exact Gaussian block score $s_h$ and block Fisher information $J_h = \frac{(T')^2}{2}\bigl[b - 1 + (S / (S + b v_{\rm cav}))^2\bigr]$ from a fixed episode-start cavity $(m_{\rm cav}, v_{\rm cav})$ (`U = S + b * v_cav`, `s_h = (T'/2) * (SSE_ep / S - (b - 1) + (S / U) * (b * (ybar_ep - m_cav)^2 / U - 1))`).
   - During a multi-draw episode on the same site `i` under Gaussian state (`not state.tail`), track the episode-start cavity and running `(b_ep, ybar_ep, sse_ep)` so each prefix `b = 1..8` replaces (via delta update against prior prefix `b-1` at fixed episode-start cavity, never double-counting overlapping blocks!) the exact Gaussian block contribution matching dense block covariance derivatives to `< 1e-12`. Reset episode cavity cleanly when site changes or on full rebuild. Preserve exact pre-draw scoring before post-draw assimilation and normalized tilt assimilation for non-Gaussian blocks!

### C. `optimizer_v7_1.py` & `runner_v7_1.py` — Separate Opening Retention, Fast Prescreen, `P1-D2` Calendar-Replay Accounting
1. **Variants (`FH_HETKG_V71_VARIANTS`)**:
   - **8 Phase-1 Identification Arms**:
     - `"FH-HetKG"`: `{}` (`alloc_mode="stopping"`, `horizon_mode="single_job"`, `screen_mode="separate_fast"`, `tail_mode="shrink_tilt"`, `anchor_mode="minimax"`, `use_heteroscedastic=True`, `use_tail_gp=True`, `allow_replication=True`, `allow_spectral_basis=True`)
     - `"FH-HetKG-FirstSign"`: `{"alloc_mode": "first_sign"}`
     - `"FH-HetKG-Commit"`: `{"alloc_mode": "commit"}`
     - `"FH-HetKG-DoubleH"`: `{"horizon_mode": "two_job"}`
     - `"FH-HetKG-JointScreen"`: `{"screen_mode": "joint"}`
     - `"FH-HetKG-RawTilt"`: `{"tail_mode": "raw_shrink_tilt"}`
     - `"FH-HetKG-Gauss"`: `{"use_tail_gp": False}`
     - `"FH-HetKG-Hom"`: `{"use_heteroscedastic": False}`
   - **Full-Panel Remaining Ablations (registered for Stage 2E)**:
     - `"FH-HetKG-Unrep"`, `"FH-HetKG-FixedStage"`, `"FH-HetKG-NoBasis"`, `"FH-HetKG-AlwaysTilt"`, `"FH-HetKG-Farthest"`, `"FH-HetKG-OptAnchor"`.
2. **Separate Opening Retention + Fast Prescreen (`screen_mode = "separate_fast"` vs `"joint"`)**:
   - In `"separate_fast"` (flagship): score opening pool and polish candidates via fast first-order Gaussian approximation at the fitted tilt center $\hat{\pi} = \Phi((\tau + \sigma z_* - \mu)/\sqrt{\operatorname{Var}(\mu - u h)})$ (matching `Smoke71.py:proposals`, computing exact omission bounds for ALL dropped pool candidates before dropping!), select top `h + 2` openings per duration (`h`, strictly independent of `H`!) union protected reserves (extremes + remote high-variance), recompute **exact full-model `predict_menu`** on EVERY surviving opening, and protect all surviving openings in `_retain` alongside paid incumbents!
   - In `"joint"` (`FH-HetKG-JointScreen`): restore v7's exact full-pool `predict_menu` + joint retention (`h + 2` per duration, independent of `H`) cleanly.
   - Ensure `DoubleH` keeps the EXACT same `h` and `h + 2` retention width as `Full` so `DoubleH` varies ONLY the outside capacity `H`!
3. **`P1-D2` — Exact Calendar-Order Site/Coordinate/Open-Flag Replay Validator (`runner_v7_1.py`)**:
   - Store `init_coords` (ordered unique initial coordinates), `audit_events` (`[{step, x, is_repeat}]`), and exact delivered `site_id`, `x`, `kind`, `delivered` in `extra`.
   - In `validate_accounting(record)`: replay every initial site, every audit, and every delivered episode in calendar order, reconstructing the exact first-visit `site_id <-> tuple(x)` bijection, checking every `kind == "open"` / `"replicate"` flag, `n_unique_designs`, `n_seq_rep`, `n_replications`, `n_audits`, `n_audit_repeats`, `released_capacity_total`, and rejecting BOTH inflated and deflated balanced-total mutations (must defeat the `Auxiliary71.py` fixture!).
   - Define `V71_SOURCE_SHA256` hashing the 6 `s_hetmoo_v7_1/*.py` files cleanly (mirroring `runner_v7.py`).

### D. Cluster Scripts (`s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/`)
- `build_v7_1_ident_pilot.py`: exports **360-run** Phase-1 manifest (`9` cells × **8 arms** [`FH-HetKG`, `FH-HetKG-FirstSign`, `FH-HetKG-Commit`, `FH-HetKG-DoubleH`, `FH-HetKG-JointScreen`, `FH-HetKG-RawTilt`, `FH-HetKG-Gauss`, `FH-HetKG-Hom`] × `5` dev seeds `100..104`) across **24 Slurm-lease shards** (`slurm_node001..slurm_node006`, `cpu=4`, `ram_mb=4096`, `vram=0`, `skip_launch_staging=true`, `max_auto_retry=0`) + 1-item canary (`slurm_node001`), remote cwd `/home/zhengliang01/scheduleurm_work/fh_hetkg_v7_1_dev_20261227/source`, remote results `/home/zhengliang01/fh_hetkg_v7_1_dev_20261227_results/ident_panel` (and `ident_canary`).
- `build_v7_1_dev_pilot.py`: exports full 17-cell dev panel manifest + 60 Slurm-lease shards + `SOURCE_MANIFEST_SHA256.json` (`55` frozen deps + `9` v7.1 files = `64` tracked files + `v71_source_sha256`).
- `analyze_v7_1_dev_on_hpc.py`: supports `--phase ident` and `--phase dev`, verifies `V71_SOURCE_SHA256` and `validate_accounting`, pools operational refs with frozen baselines cleanly, outputs `MERGE_CERT_v7_1_{phase}.json`, `v7_1_{phase}_summary.csv`, `v7_1_{phase}_vs_fh_hetkg.csv`, `V7_1_{PHASE}_GATE_REPORT.md` (including selected-job AND global LP gaps, kernel failure breakdown, admission unresolved counts, and Phase-1 targets).

---

## 3. Mandatory Verification Before Returning
Run ALL of the following and report exact stdout & timings:
1. `pytest s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -q` — MUST PASS 100% with 0 warnings covering ALL 7 verification groups from `FH_HetKG_v7_1_TierW_Review.md` §9 (including 640+ self-deletions `< 1e-15`, `FirstSign` sign-averaging `< 1e-11`, `495`-state vs `87,381`-node tree `< 1e-14`, filtration witness `0.200 < 0.224802 < 0.235195`, zero-reward subtree termination & constant-outside invariance & flat-tie witness, all 8 `Orientation71` sign flips + repeated-eigenvalue rotations `< 1e-13`, moment-shrinkage null variance `V` exactness, `P1-E` witnesses `N/D/P` + 15 prior states + ranks `0..4`, `P1-A` dense Gaussian block Fisher `b=1..8` `< 1e-12`, conditioned kernel finite-diff gradients & noiseless affine/out-of-span/noisy-linear checks, `P1-D2` calendar-replay validator defeating inflated & deflated mutations, strict seed guard, and end-to-end smoke runs of `FH-HetKG` & `FH-HetKG-FirstSign`).
2. `python -B s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_ident_pilot.py` (dry-run check without `--output-dir`) verifying 360 runs, 24 Slurm shards, `55/55` frozen deps, and `V71_SOURCE_SHA256`.
3. Single-threaded `B=800` timing & sanity probe on `ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2` (`seed=100`) for `FH-HetKG` (and `FH-HetKG-FirstSign` on `ED-Staff-24`), verifying pooled `B=800` wall time `< 100 s`, `0` support failures, `0` accounting errors, and reporting `HV`, `CVR`, `n_unique`, `n_seq_rep`, `lambda_final`, `selected_fit_nonconverged_count`, `global_lp_gap_mean`, and `wall_time_sec`.
4. `git status --short` confirming ZERO edits to any existing file or any of the 16 protected directories.
