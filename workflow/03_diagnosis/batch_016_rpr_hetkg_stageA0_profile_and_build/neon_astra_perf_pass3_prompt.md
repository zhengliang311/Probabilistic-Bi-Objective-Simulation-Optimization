# Neon Surgical Harness Prompt — Round 16 Pass 3: Exact Mathematically Equivalent Acceleration of `s_hetmoo_v8/` (Poincaré Bound + Convex Switch Envelope + Tier-1b Constraint Prefix)

## 1. Objective & Exact `cProfile` Diagnosis
Pass 2 achieved a 2.93× speedup on Microgrid `B=300` (`151.38 s -> 51.64 s`, `44/44` tests PASS, `0` false prunes), but `B=800` still exceeds the `< 100 s` Stage-A0 pooled wall-time gate because `candidate_pred` + `acquisition` still consume `83%` of wall time.

Exact `cProfile` of `A11` at `B=300` (`s=100`, 1 BLAS thread) pinpointed **5 exact hotspots** accounting for >65% of total runtime:
1. **`surrogate_v8.py:probit_moments` (`13.6 s` MG / `8.5 s` ED — #1 overall hotspot!)**:
   - `_paid()` calls `tail_model.predict(u, is_train=True, second=True)` (`owens_t` on `(m, 10, 10)`) on ALL `m` paid sites every step even when 90% of paid sites are pruned!
   - `_screen()` line 436 sets `size = len(pending)` after the first 64 sites, dumping hundreds of remaining sites at once into `from_fields(..., second=True)` (`owens_t` on `(N, 10, 10)`) BEFORE tightening `threshold` and BEFORE screening with $\rho_b$!
2. **`analytic_switch_v8.py:_cell_excess` & `bvnorm_cdf_exact` (`13.1 s` MG / `4.4 s` ED)**:
   - `140,090` exact `_switch` evaluations on MG `B=300` because `upper = (d - V + T(c) * area) / b` uses the loose step bound $T(c)$ instead of the exact convex envelope bound in $(T(c), K(c))$.
3. **`analytic_switch_v8.py:_ei` / `StripGain.__call__` (`7.5 s` ED / `4.3 s` MG) + `certain_insertion` (`4.2 s` ED / `2.2 s` MG)**:
   - On `ED-Staff-24`, Tier 1 (`gain` without constraint `pi`) only prunes `6.3%` because under-staffed infeasible proposals have cheap objective 0, forcing full `finish_variance` on `gp[0], gp[1], gp[2]` and 4-horizon `StripGain` (`3*(k+1)` `_ei` columns × 4 horizons, even when objective 0 is deterministic and `sx` is identical across all 4 horizons!).
4. **`surrogate_v8.py:crossing_admission -> rule` (`3.4 s` MG / `3.3 s` ED)**:
   - Called separately for `pg` and `pt` on the exact same `(h, vh)` (recomputing `exp(-.5*(h + sqrt(vh)*x))` 4× across `{G, T} × {order, order//2}`), and evaluates negligible experts even during upper-bound screening when `wg < 1e-12` or `wt < 1e-12`.
5. **Secondary easy wins**:
   - `s_hetmoo_v2/optimizer_v2.py:585` `<genexpr>` (`tuple(int(v) for v in row)` called 9.7M times -> `1.74 s` MG / `1.54 s` ED at `B=300`, `~8 s` at `B=800`).
   - `surrogate_v8.py:_fit_kernel_reml` calls legacy `reml._reml_primitives` (`1.90 s` ED B=300, `~15 s` ED B=800) whenever `bool(previous)` is True at `m > 64`.

---

## 2. Mandatory File Whitelist & Strict Anti-Drift / Zero-Cheating Rules
- **ONLY edit files inside `s_hetmoo_2026/s_hetmoo_v8/`** (`surrogate_v8.py`, `analytic_switch_v8.py`, `optimizer_v8.py`, `test_rpr_hetkg_v8.py`, and if helpful `pareto_dp_v8.py` / `stageA0_verify.py`) plus write report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_pass3_report.md`.
- **ZERO edits to ALL 20 protected directories** (`s_hetmoo_v2/`..`s_hetmoo_v7_2/`, `benchmarks/`, `engineering_cases/`, `baselines/`, `cluster/`, etc.).
- **STRICT MATHEMATICAL EQUIVALENCE (ZERO CHEATING!)**:
  - Preserve **exact 1,600 proposals**, **exact 3 distinct polish origins**, **exact 15/25 refit cadence & basis competition**, **exact horizons `b in {1,2,4,8}`**, **exact paid audits & safeguard**, and **exact same-state decision equivalence (`0` false prunes on winner, horizon, score, and top-3 distinct polish origins)**!
  - NEVER reduce `moment_order`, NEVER approximate `owens_t` in exact scoring, NEVER prune with an unproved bound! Every screening inequality below is mathematically proved; verify every single one with adversarial unit tests!

---

## 3. Five Mathematically Equivalent Optimizations to Implement

### Optimization 1 (Biggest Win — Slashes `probit_moments` by 10–20×): Exact Gaussian Poincaré Upper Bound `rho_ub` (ZERO `owens_t`) + Lazy Paid-Site `second=True` + Progressive Batching
1. **Theorem (Exact Gaussian Poincaré Variance Upper Bound)**:
   For any $Z \sim \mathcal{N}(m, v)$ with $v \ge 0$, since $\Phi'(z) = \phi(z)$, the Gaussian Poincaré inequality gives:
   $$\operatorname{Var}(\Phi(Z)) \le v \, \mathbb{E}[\phi(Z)^2] = \frac{v}{2\pi \sqrt{1 + 2v}} \exp\!\left(-\frac{m^2}{1 + 2v}\right),$$
   capped by $\min(\cdot, q_1(1 - q_1))$ where $q_1 = \Phi(m/\sqrt{1+v})$.
   - Across Gauss-Hermite nodes $k$ with weights $w_k$ and experts $e \in \{G, T\}$ with weights $w_e$:
     $$\mathbb{E}_{\rm ub}[Q^2] = \sum_e w_e \sum_k w_k \left(q_{1,e,k}^2 + \operatorname{Var}_{\rm ub}(\Phi(Z_{e,k}))\right) \ge \mathbb{E}[Q^2],$$
     while $\bar Q = \sum_e w_e \sum_k w_k q_{1,e,k}$ is **100% EXACT** using ONLY `ndtr` (ZERO `owens_t`!).
   - Therefore $\operatorname{Var}_{\rm ub}(Q) = \operatorname{clip}(\mathbb{E}_{\rm ub}[Q^2] - \bar Q^2, 0, \bar Q(1-\bar Q)) \ge \operatorname{Var}(Q)$, $\lambda_{\rm ub} = \operatorname{Var}_{\rm ub}(Q)/(\bar Q(1-\bar Q)) \ge \lambda$, and $\rho_{b,\rm ub} = \sqrt{b \lambda_{\rm ub} / (1 + (b-1)\lambda_{\rm ub})} \ge \rho_b$ **EXACTLY** for every $b \ge 1$!
   - **Important reuse**: In `CrossingTailModel`, implement a helper (e.g., `poincare_bounds(fields, active_only=True)`) that computes `experts` (`q1` via `ndtr` ONLY, ZERO `owens_t`), exact `qbar`, and `lam_ub` (plus caches the intermediate `zg, vg, gt, vt, g1, t1` if helpful so `from_fields` on survivors does not even redo `ndtr`!).
   - Note also: for `SECTPTailAdapter`, the exact same 1-line Poincaré bound applies to `(m, v)` without `owens_t`!
2. **Exact Monotonicity of $T$ and $K$ in $\rho$**:
   - For $p < c = 1 - \beta = 0.75$: $T(p, \rho, c)$ is strictly nondecreasing in $\rho \in [0, 1]$, so $T(p, \rho_b, c) \le T(p, \rho_{b,\rm ub}, c)$ (computed using ONLY `ndtr`, ZERO `owens_t`!). For $p \ge c$: $T(p, \rho_b, c) \le 1.0$.
   - For ALL $p \in [0, 1]$ and ALL $t \in (0, 1)$: $K(p, \rho, t) = \mathbb{E}[(P' - t)_+]$ is strictly nondecreasing in $\rho \in [0, 1]$ (convex order / Blackwell dominance), so $K(p, \rho_b, c) \le K(p, \rho_{b,\rm ub}, c)$!
3. **Lazy Paid-Site Second Moments (`_paid`)**:
   - In `_paid(spent, horizons)`: compute `tail = self.tail_model.predict(u, is_train=True, second=False)` (so `pi`, `qbar`, `m_zeta`, `experts`, and `fields` are exact with **ZERO `owens_t` calls**!).
   - In `_screen` (when pricing paid sites): compute `poincare_bounds` (ZERO `owens_t`) for all `m` paid sites, compute their upper bounds `(d_j - V + ...)/b`, and ONLY evaluate `from_fields(..., second=True)` (`owens_t`) on paid sites whose upper bound survives against the current best overall leader `best_score` (always include incumbents `s.solution.indices` or top-16 paid sites by Poincaré upper bound to seed the initial `best_score`!). Be careful: for `A00/A10` (`self.scalar=True`), paid sites have no forced deletion, and scalar repeat scores use `K(...)`, so verify scalar arms (`A00, A10`) also have `0` false prunes!
   - Also keep `menu_for(state, x_new, include_paid=True)` working identically for offline diagnostics (`stageA0_verify.py` calls `menu_for`!).
4. **Fix `_screen` Batching Bug (`size = len(pending)`)**:
   - NEVER jump from `size = 64` to `size = len(pending)`!
   - First screen `keep` with **Sub-tier 2b (Poincaré `T_ub`, ZERO `owens_t`)**: `T_ub(pi, rho_ub, c) * areas / h >= threshold - tol`.
   - Then screen Sub-tier 2b survivors with **Sub-tier 2c (Exact Convex Envelope Bound — Optimization 2 below!)** using `rho_ub`.
   - Finally, materialize exact `from_fields(..., second=True)` (`owens_t`) + exact `_switch` ONLY on Sub-tier 2c survivors in conservative progressive batches (e.g. `size = 32`, capped at `64`, re-tightening `threshold` and pruning remaining `pending` after every batch!).

### Optimization 2 (Slashes `_switch` / `bvnorm_cdf_exact` by 5–10×): Exact Convex Envelope Upper Bound $A_0 T(c) + \frac{A_1 - A_0}{\beta} K(c)$
- **Proof**: On every order cell $R$, $B_R(p')$ is convex and nondecreasing on $p' \in [c, 1]$, so $g_R(p') = [B_R(p') - d_j]_+$ is convex and nondecreasing on $[c, 1]$, with $0 \le g_R(c) \le g_R(1)$. By convexity on $[c, 1]$:
  $$g_R(p') \le g_R(c) + \frac{g_R(1) - g_R(c)}{\beta}(p' - c) \qquad \forall p' \in [c, 1].$$
  Taking expectation over $(R, P')$ (independent conditional on the site):
  $$\mathbb{E}\!\left[\mathbf{1}\{P' \ge c\} g_R(P')\right] \le A_0 \cdot T(c) + \frac{A_1 - A_0}{\beta} \cdot K(c),$$
  where $A_0 = \mathbb{E}_R[[B_R(c) - d_j]_+]$ and $A_1 = \mathbb{E}_R[[B_R(1) - d_j]_+]$ satisfy $0 \le A_0 \le A_1$!
  - Since $A_1 - A_0 \ge 0$, replacing $T(c)$ by $T_{\rm ub}$ and $K(c)$ by $K_{\rm ub}$ preserves the exact upper bound for BOTH opening sites (`d_j = V`) AND non-incumbent paid sites (`d_j = V`) AND incumbent paid sites (`front \setminus {j}`, `d_j`)!
  - **Empty front (`len(front) == 0`)**: $A_0 = 0, A_1 = \text{expected\_area}$, so the bound simplifies cleanly to $A_1 \cdot K_{\rm ub} / (\beta b)$ (which is **EXACT** at $\rho = \rho_b$!).
- **Implementation**:
  - Extend `certain_insertion` (or add `certain_insertion_bounds(front, prob, means, sds, beta=.25)`) to return BOTH `(A_0, A_1)` in a single pass reusing `wx, wy, mx, my, L, R`!
  - Double-check the exact formula for $B_R(c) - V$ (at $p' = c$, `(p' - c)/beta = 0`, `max(p_L, c) = p_L`, `max(c, p_R) = p_R` — verify against `_cell_excess` at `p'=c` to `1e-14` in unit tests, including fronts with dominated-point deletion where $A_0 > 0$!).
  - Use `(d_j - V + A_0 * T_ub + (A_1 - A_0) / beta * K_ub) / b + 1e-12` BOTH in Sub-tier 2c (with `rho_ub`, before `owens_t`) AND inside `score_menu_with_pruning` (with exact `rho`, before `_switch`)!
  - **Sparsity speedup inside `certain_insertion_bounds` & `_cell_excess`**: Notice for large `k = len(front)`, check if `wx` and `wy` can skip exact-zero intervals cleanly (only skip entries that are literally `0.0` — NEVER drop nonzero weights, so 100% exact!).

### Optimization 3 (Slashes `ED` `_ei` & `candidate_pred` by 3–5×): Exact Tier-1b Prefix Constraint Bound `pi_ub` + Shared-Axis `StripGain`
1. **Exact Tier-1b Prefix Constraint Admission Bound (`v_mu <= v_mu_prefix`)**:
   - Remember: in `_screen`, Tier 1a (`StripGain(f, sd_prefix)`) prunes `73%` of RZ and `33%` of MG BEFORE touching `gp[2]`, but only `6%` of ED because under-staffed infeasible designs look cheap!
   - On the Tier-1a survivors `keep1`, evaluate `gp[2]` with **`prefix_r = 64` ONLY** (`k @ Py`, `k @ _alpha`, and `proj = k[:, :64] @ L_inv_T[:64, :64]` — saving `~85%` of `gp[2]` matmul AND saving `finish_variance` on `gp[0], gp[1]` for all sites pruned by Tier 1b!).
   - **Exact Strict-Negative-Numerator Monotonicity Theorem**:
     For expert `G` ($v_b = 0$): whenever $\mu_G \ge \tau_e$, since $z_\alpha < 0$, $g_G(h) = z_\alpha - e^{-h/2}(\mu_G - \tau_e) < 0$ for EVERY $h \in \mathbb{R}$, so $\Phi(g_G(h)/(e^{-h/2}\sqrt{v_\mu}))$ is strictly increasing in $v_\mu$ pointwise -> replacing $v_\mu$ by $v_{\mu,\rm prefix} \ge v_\mu$ yields a smooth, exact upper bound $\pi_{G,\rm ub} \ge \pi_G$! For sites with $\mu_G < \tau_e$, simply set $\pi_{G,\rm ub} = 1.0$ (zero step-function quadrature risk!).
     For expert `T` ($v_b > 0$): whenever $\mu_T \ge \tau_e$ AND $z_\alpha - b \le 0$, $g_T(h) < 0$ for EVERY $h \in \mathbb{R}$, so replacing $v_\mu$ by $v_{\mu,\rm prefix}$ yields a smooth, exact upper bound $\pi_{T,\rm ub} \ge \pi_T$! Otherwise set $\pi_{T,\rm ub} = 1.0$ (or for `v_b > 0` wait: simple `1.0` fallback is 100% safe and already catches almost every infeasible ED/MG site!).
     For `SECTPTailAdapter`: whenever $z_\alpha - m \le 0$, increasing $v$ strictly increases $\pi$, so replacing $v_\mu$ by $v_{\mu,\rm prefix}$ gives exact $\pi_{\rm ub}$; otherwise $1.0$!
   - **Screening order**:
     1. Compute `gp[0], gp[1]` prefix (`r=64`) -> Tier 1a (`StripGain` prefix `/ b`). Keep `keep1`.
     2. On `keep1`, compute `gp[2]` prefix (`r=64`, caching `(k, r, v_prefix)` so survivors reuse `k` and NEVER recompute `gp[2]._kernel`!) -> compute `pi_ub` -> screen with `markov_admission(pi_ub) * bounds1[keep1] >= threshold - tol` (with `where(pi_ub < 0.75, pi_ub, markov)`). Keep `keep2`.
     3. ONLY on `keep2` (now tiny on ALL 3 problems — `~20%` on ED, `~35%` on MG, `~17%` on RZ!), call `finish_variance` on `gp[0], gp[1], gp[2]`!
2. **Eliminate Redundant `_ei` Calls in `StripGain`**:
   - Add a multi-horizon method (e.g., `gain.horizons(means, sds_3d, prefix=False)` where `sds_3d` has shape `(N, nh, 2)`):
     - If `sds_3d[:, :, 0]` is identical across horizons (as in `ED-Staff-24` where objective 0 is deterministic, or whenever `noise[:, 0] == 0`!), compute `_ei(self.x - means[:, :1], sx)` **ONCE** and broadcast across all `nh` horizons instead of 4×!
     - Even better: in `StripGain.__call__` / `horizons`, check if `expected_area` (`ex[:, -1] * ey[:, 0]`) or `hv + bonus` already falls below `floor` before evaluating the `self.ceiling` `_ei` block (1/3 fewer `_ei` calls on pruned rows!).

### Optimization 4 (Slashes `crossing_admission` by 3–4×): Shared `u = exp(...)` Across Experts & Tiny-Weight Bound
- In `CrossingTailModel`, compute `u24 = np.exp(-.5 * (h0 + np.sqrt(vh) * x24))` and `u12 = np.exp(-.5 * (h0 + np.sqrt(vh) * x12))` **ONCE** per batch and share them across both `G` and `T` experts (eliminates 50% of all `exp()` calls inside `crossing_admission`!).
- During **upper-bound screening ONLY** (`pi_ub` in Tier 1b): if `wg < 1e-12`, bound `wg * pg <= wg` without running `crossing_admission` for `G` (similarly if `wt < 1e-12`, bound `wt * pt <= wt`). On `exact` evaluations (Tier 2/3 survivors), keep exact evaluation whenever `w > 0` so exact admission probabilities are unchanged!

### Optimization 5 (Saves `~20–25 s` at `B=800`): Fast Exact Dedup + `dpotri` for `m > 64`
1. **Bit-for-bit identical `_generate_candidates` dedup**:
   - In `RPRHetKGOptimizer` (`optimizer_v8.py`), override `_generate_candidates` using the exact parent logic (identical RNG draw sequence and operations!) EXCEPT replace `keep = [i for i, row in enumerate(X_cand) if tuple(int(v) for v in row) not in self._key_to_idx]` with `seen = self._key_to_idx; keep = [i for i, row in enumerate(X_cand.tolist()) if tuple(row) not in seen]`.
   - Add a strict unit test verifying `np.array_equal` bit-for-bit identity against `parent.SHetKGOptimizer._generate_candidates` on both `"box"` and `"spectral"` bases!
2. **`dpotri` in `_fit_kernel_reml` for `m > 64`**:
   - In `surrogate_v8.py:_fit_kernel_reml` and `fit_woodbury_reml_model`: remove `anchor_projection=bool(previous)` and `anchor_projection=warm_hom is None` for `m > 64` so ALL large-`m` (`m > 64`) REML optimizations use LAPACK `dpotri` (`_reml_primitives`) instead of legacy `reml._reml_primitives` (`solve_triangular(L, I) + L_inv.T @ L_inv`)!
   - Keep `reml._reml_primitives` ONLY for `m <= 64` if needed for tiny fixtures, and verify in tests that `_reml_primitives` agrees with `reml._reml_primitives` to `<= 1e-11` on `ell, P, Py, C_inv`, and that `fit_woodbury_reml_model` agrees with `reml.fit_woodbury_reml_model` in objective/evidence within `1e-6` (remember `ParentReplayCached` calls `parent._fit_surrogates` directly, so `A0.1` parent replay equivalence remains 100% untouched!).

---

## 4. Mandatory Verification Suite & Local Benchmark Targets
1. **Add strict unit tests in `s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` covering EVERY new optimization**:
   - Gaussian Poincaré bound: `Var_ub >= Var_exact - 1e-14` and `rho_ub >= rho_exact - 1e-14` across 5,000+ random `(m, v)` and multi-expert `(G, T)` mixtures (including extreme tails, `v=0`, `w_g=0/1`).
   - Exact Convex Envelope bound: `0 <= A_0 <= A_1`, `A_0 == E_R[[B_R(c) - V]_+]` to `1e-12`, and `A_0 T(c) + (A_1 - A_0)/beta * K(c) >= exact_excess - 1e-12` across 50+ adversarial fronts (including dominated-point deletions where `A_0 > 0`, empty front, incumbents, `p=0,1`, `rho=0,1`, `rho=0.99999`).
   - Tier-1b Prefix Constraint bound: `pi_ub >= pi_exact - 1e-13` on both `CrossingTailModel` and `SECTPTailAdapter`, across `mu >= tau_e`, `mu < tau_e`, `z_a - b > 0`, `z_a - b <= 0`.
   - Zero false prunes across 50+ random 1,600-opening menus AND real captured pools from Microgrid, ED, and Het-RZDT2, for BOTH `A11` (`CrossingTailModel` + switch) AND `A01`, `A10`, `A00` (checking winner, horizon, exact score, AND all 3 distinct polish origins, plus paid sites!).
   - Bit-for-bit identical `_generate_candidates` output vs `parent.SHetKGOptimizer._generate_candidates` on `"box"` and `"spectral"`.
   - Full `pytest -W error s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings**!
2. **Run local wall-time benchmarks (`OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OMP_NUM_THREADS=1`)**:
   - Run `stageA0_verify.py --stage profile --quick --seed 100 --problem NAME` for `Microgrid-BESS-24`, `ED-Staff-24`, and `Het-RZDT2` (`B=300`).
   - Run FULL `B=800` `stageA0_verify.py --stage profile --seed 100 --problem NAME` for ALL THREE problems (`Microgrid-BESS-24`, `ED-Staff-24`, `Het-RZDT2`, without artificially killing at 120s — allow up to 180s if needed so we see exact completed `B=800` wall times and exclusive scope breakdowns!).
3. **Verify `0/20` protected directories modified** (`git diff --stat` empty on all 20 dirs).
4. **Write concise quantitative report** `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_pass3_report.md` with:
   - Before (Pass 1 -> Pass 2 -> Pass 3) exclusive-scope table for `B=300` and completed `B=800` on all 3 problems.
   - Tier-by-tier pruning rates (`1a prefix gain`, `1b prefix pi_ub`, `2a markov`, `2b Poincare T_ub`, `2c Poincare convex`, `3 exact switch`) and total `owens_t` / exact `_switch` counts.
   - Exact test results, zero false-prune verification, zero nonconverged fits, zero cache fallbacks, and protected-tree check.

Work systematically, keep all proofs airtight, and report honestly if any bound hits an edge case. Reply in English.
