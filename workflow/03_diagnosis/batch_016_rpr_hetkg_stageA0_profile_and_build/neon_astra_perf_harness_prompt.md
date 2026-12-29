# Neon Surgical Harness Contract — Round 16 (Pass 2): Mathematically Equivalent Acceleration of `s_hetmoo_v8` to Meet `< 100 s` Pooled `B=800` Target (ZERO Approximations, ZERO Protected-Dir Edits)

Your Round-16 Stage A0 build passed 36/36 `pytest -W error` tests, 2,187 exhaustive archives, 0 false prunes, and 3.92% quick same-state regret. However, `A11` took `151.38 s` at `B=300` on Microgrid (`67.2 s` Prediction + `63.8 s` Acquisition + `10.4 s` Tail fit), and our real Slurm `B=800` parent profiles (`workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/hpc_profiles/parent_B800_*.json`) show that unmodified `fit_kernel_reml + fit_var_given_kernel` alone takes `123.0 s` on `ED-Staff-24 B=800` (`365.0 s` total), `222.6 s` on `Microgrid-BESS-24 B=800`, and `691.7 s` (`479.3 s` in old `select_frontier`) on `Het-RZDT2 B=800`.

Your mission is to apply **FIVE 100% mathematically equivalent, zero-cheating optimizations** strictly inside `s_hetmoo_2026/s_hetmoo_v8/` so `A11` preserves the **EXACT SAME 1,600-proposal geometry, 3 polish origins, 15/25 refit calendar, basis competition, and exact Theorem 1–4 mathematics**, while cutting `Microgrid B=300` `A11` wall time from `151.4 s` down to **`< 15–20 s`** and targeting **`< 100 s` pooled `B=800` mean** on Slurm hardware!

Reply strictly in **English**. Write a concise before/after report to `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_report.md`.

---

## 1. File Whitelist & Zero-Touch Ban
- **EDIT ONLY**: `s_hetmoo_2026/s_hetmoo_v8/{surrogate_v8.py,analytic_switch_v8.py,optimizer_v8.py,pareto_dp_v8.py,stageA0_verify.py,test_rpr_hetkg_v8.py}` and `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_report.md`.
- **ZERO edits** to ALL 20 protected directories (including `s_hetmoo_v2/`!).
- **ZERO approximations / ZERO cheating**: Keep 1,600 proposals, 3 polish origins, 15/25 refit cadence, exact Theorem 1–4 math, and **ZERO false prunes** (prove every new pruning bound mathematically AND test 0 false prunes on 50+ random and real menus in `pytest`!).

---

## 2. Five Required Mathematically Equivalent Optimizations

### Optimization 1: Exact Tight Front-Aware Strip-Gain Upper Bound + 3-Tier Zero-False-Prune Cascade (`analytic_switch_v8.py` & `optimizer_v8.py`)
Currently `optimizer_v8.py` line 408 and `analytic_switch_v8.py` line 419 bound every opening by `expected_area(f, sd) = E[(1-X)_+(1-Y)_+]`, completely ignoring the existing Pareto front `C`! Consequently 64% of rows (962,131 out of 1,505,630!) fail to prune and trigger `CrossingTailModel._moments` (40M `owens_t` calls!) and `_switch`!

Replace this loose bound with the **100% mathematically proven Front-Aware Strip-Gain Upper Bound**:
- When `C` is non-empty (`front = f[C]` sorted increasing $x$, decreasing $y$, with existing $L_2(C)$ strip densities `height_s` on $[x_s, x_{s+1}]$ and strip slack `slack_s = max(0, (1 - y_s) - height_s)`):
  - For ANY opening realization $(X, Y) \in (-\infty, 1)^2$ and ANY $p' \in [c, 1]$, inserting $(X, Y)$ into $C$ leaves every strip strictly left of $X$ unchanged, gains at most density `1` on the newly dominated region $\Delta_{\rm HV}(X, Y; C)$, and gains at most `slack_s` per unit width on strips $s$ overlapping $[X, 1]$:
    $$L_2(S(X, Y)) - L_2(C) \le \Delta_{\rm HV}(X, Y; C) + \sum_{s \in C} \text{slack}_s \cdot \left[(x_{s+1} - X)_+ - (x_s - X)_+\right] \cdot \mathbf{1}\{Y < 1\}.$$
  - **Monotone Prefix-Norm Bound (for Tier 1 using variance upper bound `v_ub`)**:
    - Because $\Delta_{\rm HV}(x, y; C)$ is convex in $x$ and convex in $y$, $\operatorname{EHVI}(m, s; C)$ is **proved monotone nondecreasing** in $(s_1, s_2)$.
    - Because $(x_{s+1} - X)_+$ is convex in $X$, $\sum_s \text{slack}_s \cdot \mathbb{E}[(x_{s+1} - X)_+]$ is **proved monotone nondecreasing** in $s_1$, and `total_slack = HV(C) - L_2(C)` is a constant upper cap!
    - Therefore, for any opening $j \notin C$ with prefix-norm variance upper bound `s_ub >= s_exact`:
      $$E_{\rm gain}^{\rm mono}(j, b) = \min\!\left(\text{expected\_area}(m, s_{\rm ub}),\; \operatorname{EHVI}(m, s_{\rm ub}; C) + \min\!\left(\operatorname{HV}(C) - L_2(C),\; \sum_{s \in C} \text{slack}_s \cdot \mathbb{E}[(x_{s+1} - X_{\rm ub})_+]\right)\right)$$
      is **100% PROVED MONOTONE INCREASING in `s_ub` AND $\ge$ exact excess**!
    - For exact `s_exact` (Tier 2 & Tier 3), you may use the even tighter exact expectation:
      $$E_{\rm gain}^{\rm exact}(j, b) = \min\!\left(\text{expected\_area}(m, s),\; \operatorname{EHVI}(m, s; C) + \Phi\!\left(\frac{1 - m_y}{s_y}\right) \sum_{s \in C} \text{slack}_s \cdot \max\!\left(0, \mathbb{E}[(x_{s+1} - X)_+] - \mathbb{E}[(x_s - X)_+]\right)\right)$$
      (verified carefully for every opening $j \notin C$ — and for paid incumbents $j \in C$, compute with $C_{-j}$ or retain $d_j - V + T(c) \cdot \text{expected\_area}$ since paid incumbents are few!).
- **Exact Markov Tail Bound BEFORE Calling `owens_t` (`second=True`)**:
  - For ANY $\rho \in [0, 1]$, since $P' \in [0, 1]$ and $\mathbb{E}[P'] = \pi$, Markov's inequality gives $T(c) = P(P' \ge c) \le \min(1, \pi / c)$ **EXACTLY**!
- **Implement the 3-Tier Certified Zero-False-Prune Cascade in `optimizer_v8._choose` (and `analytic_switch_v8.score_menu_with_pruning`)**:
  1. **Tier 1 (Prefix-Norm Objective Screen)**: Compute `f, v_ub` (`prefix_r=64`, sharing a single `transform_basis(u)` call!) -> compute `U1(j) = max_b E_gain_mono(j, b) / b` for all 1,600 openings. Price paid incumbents + top-16 openings by `U1` -> obtain `threshold` (3rd-best distinct opening score & overall best score). **PRUNE every opening with `U1 + 1e-12 < threshold - 1e-12`**!
  2. **Tier 2 (Exact `v1, v2` + Fast 1D Admission `pi` ONLY, `second=False`, ZERO `owens_t`!)**: ONLY on Tier-1 survivors, compute exact `v1, v2` and `tail_model.predict(u_surv, second=False)` (1D `pi` ONLY!) -> apply **exact Markov bound** `U2(j) = max_b (min(1.0, pi_j / c) * E_gain_exact(j, b)) / b` -> **PRUNE every survivor with `U2 + 1e-12 < threshold - 1e-12`**!
  3. **Tier 3 (Exact `second=True` Moments + Exact `score_menu_with_pruning` with Tight `T(c) * E_gain_exact` Bound)**: ONLY on Tier-2 survivors, compute `_moments(second=True)` (deferring `owens_t` until this tiny set!) and run `score_menu_with_pruning`!
  - **CRITICAL EDGE CASE**: When `C` is empty (`len(front) == 0`), `E_gain` equals `expected_area`, and if `threshold <= 0` (e.g. underflow log-domain ordering or tie-breaking), do NOT prune any candidate that could tie at `0` (fall back safely to exact `second=True` on all candidates with positive `expected_area` or non-underflow log bound so empty-front log-domain ordering is 100% preserved!).
  - **Verify in `pytest`**: Prove **0 false prunes** (exact identical winner, score, and top-3 polish origins vs unpruned full-1600 evaluation) across both random menus AND real `ED`/`MG`/`RZ` menus (empty AND non-empty fronts)!

### Optimization 2: Exact LAPACK `dpotri` + Fast REML Primitives Inside `surrogate_v8.py` (Cutting `ED-800` Refit Time `123 s -> ~40 s`!)
- Without modifying `s_hetmoo_v2/woodbury_reml.py`, implement an exact-equivalence accelerated copy of `_reml_primitives`, `_reml_fast_diag`, `_fit_kernel_reml`, `_fit_var_given_kernel`, `fit_woodbury_reml_model`, and `select_basis_by_reml_evidence` inside `s_hetmoo_v8/surrogate_v8.py`!
- Key mathematically identical BLAS/LAPACK accelerations:
  1. Replace `L_inv = solve_triangular(L, I); C_inv = L_inv.T @ L_inv` with **`scipy.linalg.lapack.dpotri(L, lower=1)`** (symmetrizing the lower triangle cleanly — ~3× faster single LAPACK call!) wherever full `C_inv` is needed (`_reml_primitives`)!
  2. In `_reml_fast_diag` (called 300× in `_fit_var_given_kernel`!): `dpotri` or `dtrtri` gives `diag(C^{-1})` directly without Python loops/copies; cache `ones = np.ones(m)` and reuse preallocated buffers cleanly!
  3. In `_matern52_and_derivs`: compute `Zw @ Zw.T` once via BLAS `dsyrk` / matmul; reuse `K` across all `_fit_var_given_kernel` calls (already passed in!).
  4. Verify in `pytest` that `fast_fit_woodbury_reml_model` matches `s_hetmoo_v2.woodbury_reml.fit_woodbury_reml_model` on `log_sf2`, `log_slin2`, `log_phi`, `beta_eta`, `sel_var_cols`, and `ell_reml` to **`<= 1e-8`** (and test `CacheOnlyParentReplay` equivalence still 100% identical!).

### Optimization 3: Fast Exact `CrossingTailModel.fit` (Cutting `10.4 s -> ~1.5 s` at `B=300`!)
Look at `surrogate_v8.py` lines 422–495:
- `CrossingTailModel.fit` currently calls `L-BFGS-B` (`maxiter=200`) + full whitening retry on **EVERY SINGLE STEP** (`252` times at `B=300`, `764` times at `B=800`), computing dense `R = (np.diag(d) - np.outer(d, d) * P) * ...` every step!
- Make it **5–10× faster** with the **EXACT SAME mathematical optimum**:
  1. Avoid `np.outer(d, d) * P` and `np.diag(d)` allocations: compute `s_vec = d * gp.y_scale / sd`; `R = -(s_vec[:, None] * P) * s_vec[None, :]`; `R.flat[::m+1] += (d * (gp.y_scale / sd)**2)`.
  2. Solve the smooth `(m + 2)`-variable penalized log-posterior via **damped Newton-Raphson** (using the exact analytic Hessian `I + W_z R` + `(b, kappa)` 2×2 block via Cholesky — converges to `< 1e-9` gradient norm in **4–7 iterations**, `< 2 ms` instead of 40–200 L-BFGS evaluations!), keeping the whitened L-BFGS-B fallback ONLY if Newton ever encounters non-descent or indefinite curvature!
  3. Verify in `pytest` that the Newton solver finds the **EXACT SAME stationary point** (`cost` within `1e-10`, `max|grad| < 1e-7`, `fit_nonconverged_count == 0`) as the original L-BFGS-B solver!

### Optimization 4: Contiguous `L_inv_T` & Shared `transform_basis` in `CachedWoodburyGP` + `optimizer_v8.py`
- Maintain `self.L_inv_T = np.ascontiguousarray(self.L_inv.T)` (updated in-place on `_repeat`/`_append` or refreshed once per edit) so `k @ self.L_inv_T` uses contiguous BLAS `dgemm` with ZERO copies!
- Cache `Z_cand = transform_basis(u, basis_type)` ONCE per candidate pool and pass `Z` directly into `_objectives` and `tail_model.predict` so 24D DCT-II is computed **1 time** instead of 9 times per step!
- In `CrossingTailModel._moments`: when `len(U)` is small (after Tier-2 pruning, typically 10–60 sites!), also skip `owens_t` on degenerate cells (`v <= 1e-14` -> `first**2`, `|a| > 10` -> exact tail) and avoid redundant `(Q, 10, 10)` work whenever `w_T == 0` or `w_G == 0`!

### Optimization 5: Fast Vectorized `pareto_dp_v8.py` Check (Bonus Cleanliness)
- Ensure `solve_robust_pareto_all_deletions` runs in **`< 5–15 ms`** at `m = 600` (currently `95 ms` at `m = 600` due to Python inner loops; vectorizing or tightening the hull loop makes 764 steps at `B=800` take `< 2–4 s` total instead of `~30 s`!). Must still pass ALL **2,187 archives / 75,087 paths / 13,122 deletion queries** identically!

---

## 3. Mandatory Verification & Benchmark Before Finishing
1. Run `pytest -W error s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — MUST be 100% PASS, 0 warnings (add unit tests for: new front-aware strip-gain bound monotonicity & 0 false prunes on 50+ menus, Markov tail bound exactness, `dpotri` REML equivalence `<= 1e-8`, Newton `CrossingTailModel.fit` equivalence `<= 1e-10`, and `A11` decision equivalence before vs after pruning!).
2. Run a local timing benchmark on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2` at `B=300` (seed `100`, single OpenBLAS thread) AND `ED-Staff-24` / `Microgrid-BESS-24` at `B=800` (seed `100`, single thread) if fast (`< 120 s` each!) — printing exact exclusive-scope breakdowns (`kernel_opt`, `var_fit`, `tail_fit`, `recondition`, `candidate_gen`, `candidate_pred`, `dp_all_del`, `acquisition`, `polish`, `simulation`, `terminal`, `other`), pruning rates (Tier 1 / Tier 2 / Tier 3), and confirming zero protected-directory diffs!
3. Write the concise quantitative before/after summary to `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_report.md`.
