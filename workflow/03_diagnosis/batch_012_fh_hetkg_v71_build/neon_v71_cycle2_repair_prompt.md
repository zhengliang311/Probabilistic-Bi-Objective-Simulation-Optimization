# Neon Surgical Harness — FH-HetKG v7.1 Cycle-2 Repair (Close Final 3 Allocation P0s)

You are executing **Cycle 2** (final surgical repair cycle) for `FH-HetKG v7.1` in repository `e:\从Dell移动到X1\科研同行\谭真\OR投稿`.

Independent Cycle-1 re-audit (`workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/02_codex_audit_verify.md`) verified that **11/14 P0s + both P1s (`P1-02`, `P1-03`) are 100% CLOSED**, `113/113` pytest pass with 0 warnings, and `0/16` protected directories were modified. ONLY **three blocking numerical defects** remain — all inside a single file (`s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py`): **`P0-08`**, **`P0-10`**, and **`P0-12`**.

## 1. Strict File Whitelist & Anti-Drift Contract

- **Allowed edits ONLY** (do NOT edit any other file in the repository):
  1. `s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py`
  2. `s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py`
  3. Report output ONLY: `workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/codex_v71_cycle2_repair_report.md`
- **Hard bans**:
  - ZERO modifications to any tracked file (`git diff --stat HEAD` MUST remain completely empty!).
  - ZERO modifications to the other 7 untracked v7.1 files (`surrogate_v7_1.py`, `optimizer_v7_1.py`, `runner_v7_1.py`, `__init__.py`, `build_v7_1_*.py`, `analyze_v7_1_dev_on_hpc.py`).
  - ZERO bundle exports (`.tar.gz`), ZERO git commits, ZERO HPC/Slurm submissions, ZERO confirmation-seed (`300..319`) runs.
  - Preserve full backwards compatibility of `FiniteTables.detail` (keep as 7-tuple `(f, sd, front, pos, fac, ref, area)` because tests unpack it) and `_paid_gains(...)` positional signature (any new parameters MUST be optional keyword/default args so existing direct unit tests keep passing).

## 2. Exact Mathematical Specifications for the 3 Remaining P0s

### Fix 1 — `P0-08`: Preserve Stable Martingale Increment Decomposition When `log_shift != 0`

**Root cause** (`allocation_v7_1.py` lines 1226–1236, 1350, 1389):
- When `t.log_shift != 0` (e.g. `d[0]=[1.07, .35], d[1]=.0001, d[2]=0, log_shift=-34.42`), both `stopping_values()` and `_plan()` pass `areas = None`, which disables the exact martingale increment decomposition in `_local_increments()` and falls back to `t.L[:, children] - t.L[:, :n, None]`. Floating-point roundoff in `E[L_child] - L_parent` creates spurious positive continuation increments (`stop_mask[1:5] = [False, False, False, False]` instead of `[True, True, True, True]`).

**Required repair**:
1. Store `log_area` on `FiniteTables` (e.g. an optional field `log_area: np.ndarray | None = None`, populated in `build_tables`, leaving `detail` as the existing 7-tuple). Also store/pass exact step objective-area increments (see Fix 2 below).
2. In `stopping_values()` and `_plan()`, do **NOT** disable `areas` when `t.log_shift != 0`. Instead construct consistently scaled areas in the table's shifted units:
   - When `t.log_shift == 0`: `scaled_areas = t.detail[-1]`.
   - When `t.log_shift != 0`: compute `scaled_areas = np.exp(t.log_area - t.log_shift)` (when `t.log_area is not None`, else `t.detail[-1] * np.exp(-t.log_shift)`).
   - **Overflow safety guard**: If for any row `j`, `(t.log_area[j] - t.log_shift).max() > 700.` (possible if `area` is `O(1)` while `fac` is ultra-tiny like `1e-310`), do NOT let `exp(log_area - shift)` overflow to `inf` (which would create `0 * inf = NaN` in `cross * area`). For any such overflow-risk row, compute `local` / `change` safely in log-space (`exp(log_P + log_area + log(cross/beta) - shift)`) or fall back safely only for rows where `scaled_area` is non-finite. For all normal scaled rows (like `log_shift = -34.42`, `log_area = -34.42`, where `log_area - shift = 0.0`), `scaled_areas` is `O(1)` and exact.
3. Verify that on `d = _menu(0., np.eye(2)*.001, m=-1.75)` with `d[0][:] = [1.07, .35]` (and `[1.08, .35]`, `[1.7, .35]` with supported variances), `d[1][:] = .0001`, `d[2][:] = 0.`, `t = _open(d, 2)`:
   - `stopping_plan(t, 2).stop_mask[1:5]` is `[True, True, True, True]`,
   - `stopping_values(t, 2, ...)[2][0, 1:5]` is `[True, True, True, True]`,
   - `first_sign_plan(t, 2).sign_masks[:, 1:5]` is all `True`.

---

### Fix 2 — `P0-10`: Exact Cancellation-Free Objective-Area Increments (Both Static Paid Gains & Dynamic Step Increments, Including `first_sign`)

**Root cause** (`allocation_v7_1.py` lines 394–404, 444–446, 910–912, 945–948, 1235, 1378–1383):
- Subtracting two `O(0.52)` areas (`area[ids, b] - area[ids, 0]`, or `np.diff(areas, axis=1)` at depth `t -> t+1`, or `np.diff(exp(sign_area_logs), axis=-1)` in `first_sign`, or `area * pi - delta * fac` in `_screen`) produces catastrophic cancellation:
  1. `old[1] = 9e-5, noise = .01` (`h = 1, 2`): `0.5200000000000001 - 0.52 = 8.59e-17` beats genuine opening `1.50e-26` (true paid gain `< exp(-263156)`). At `h = 2`, `G[1]` even becomes non-monotone `[8.59e-17, 0.0]`, and `first_sign` suffers `±4.44e-16` sign-area diff cancellation!
  2. `old[1] = 0.0, f2 = 0.77, noise = .01` (`h = 1, 2`): mathematically zero gain becomes `2.15e-17` because `_area(..., sd=0)` and `_improvement(...)` round differently by 1 ULP!
  3. `old[1] = .01, noise = .01` (`h = 1, 2`): genuine gain `8.946363363e-23` cancels to `0.0` against `0.52`, selecting the inferior opening `1.50e-26` (and at `h = 2`, `first_sign` gets spurious `6.45e-17` from `sign_area` cancellation!).

**Exact Mathematical Derivation (Zero Cancellation, Strictly Nonnegative)**:
Let a site have mean $(f_1, f_2)$ and frontier with self removed `path = np.delete(front, pos, axis=0) if pos >= 0 else front`, with edges $x_0 < x_1 < \dots < x_M = 1$ (`right = np.r_[path[:, 0], 1.]`) and $1 = y_0 > y_1 > \dots > y_M$ (`top = np.r_[1., path[:, 1]]`).

1. **Unconditional positive-part increment** $\delta B(g, s', s) := B(g, s') - B(g, s) \ge 0$ for any $s' \ge s \ge 0$:
   - By the identity $B(g, s) - B(-g, s) = g$ (independent of $s$!):
     $$B(g, s') - B(g, s) \equiv B(-|g|, s') - B(-|g|, s) \ge 0.$$
   - When $s' \le s$: identically `0.0` (`log = -inf`).
   - When $s = 0$ and $s' > 0$:
     $$\log \delta B(g, s', 0) = \text{\_log\_positive\_part}(-|g|, s')$$
     (exact to `< 1e-15` relative all the way to `log = -1e10`, zero baseline subtraction!).
   - When $s' > s > 0$:
     $$\log \delta B(g, s', s) = \text{\_logdiff}\bigl(\text{\_log\_positive\_part}(-|g|, s'),\; \text{\_log\_positive\_part}(-|g|, s)\bigr)$$
     and if $(s' - s) / s' < 10^{-4}$ (where the two log values are very close), evaluate $\int_s^{s'} \phi(|g|/u)\,du$ directly via 4-point Gauss-Legendre on $[s, s']$ in log-space (`_sum_log` over `log(w_q) + log(s'-s) - 0.5*(g/u_q)^2 - _LOG_SQRT_2PI`), which has `< 1e-15` relative error with ZERO subtraction!

2. **Exact Abel-summation area increment** $\Delta \bar{A}(f; s', s) := \bar{A}(f, s_1', s_2') - \bar{A}(f, s_1, s_2) \ge 0$ for any $s_1' \ge s_1 \ge 0$, $s_2' \ge s_2 \ge 0$:
   Split into two strictly nonnegative sums via Abel summation by parts:
   $$\Delta \bar{A}(f; s', s) = \underbrace{\sum_{k=0}^{M} \delta B(x_k - f_1, s_1', s_1) \cdot D_k(f_2, s_2')}_{\text{(I) }\ge\, 0} \;+\; \underbrace{\sum_{k=0}^{M} W_k(f_1, s_1) \cdot \delta B(y_k - f_2, s_2', s_2)}_{\text{(II) }\ge\, 0}$$
   where:
   - $W_k(f_1, s_1) = B(x_k - f_1, s_1) - B(x_{k-1} - f_1, s_1) \ge 0$ (with $B_{-1} \equiv 0$; when $s_1 = 0$, $W_0 = \max(x_0 - f_1, 0)$ and $W_k = \text{clip}(x_k - f_1, 0, x_k - x_{k-1})$ directly without cancellation; in log-space use `_log_positive_part` + `_logdiff`),
   - $D_k(f_2, s_2') = B(y_k - f_2, s_2') - B(y_{k+1} - f_2, s_2') \ge 0$ for $k < M$ and $D_M(f_2, s_2') = B(y_M - f_2, s_2') \ge 0$ (vertical strip heights — exact transpose of $W_k$ with `top` reversed; in log-space use `_log_positive_part` + `_logdiff`).
   Compute `log_delta_area` in log-space (`_sum_log` over all $2(M+1)$ strictly nonnegative log-terms) and `delta_area = np.exp(log_delta_area)`. Note:
   - When $s' = s$ (e.g. `v = 0` or `noise = 0` for $t \ge 1$): `log_delta_area = -inf`, `delta_area = 0.0` BIT-FOR-BIT EXACT!
   - When `v = 9e-5, noise = .01`: `log_delta_area < -263000`, `delta_area = 0.0`!
   - When `v = .01, noise = .01`: `delta_area` recovers `8.946363363e-23` to 15+ significant digits!

3. **Apply consistently to ALL FOUR places where area differences appear**:
   - **(a) `_paid_gains` (static paid gains $b = 1 \dots h$ vs $b = 0$)**:
     Pass exact `log_diff_area` (and `log_area`, `log_P`) via optional keyword args to `_paid_gains`. Compute BOTH terms of paid gain in log-space as well as shifted linear space:
     - `log_G_paid[i, b] = np.logaddexp(log_diff_area[i, b-1] + _log(factor[i]), log_area[i, b] + log_delta[i, b])` (computing `log_delta` in log-space whenever linear `delta < tiny` or always via `log_mass`),
     - `G[ids, b] = np.exp(log_G[ids, b] - shift)` (or linear sum when well above `tiny` and matching `log_G`).
     - Ensure `G[ids, b]` is guaranteed nondecreasing in `b`, zero iff mathematically zero, and accurate down to subnormal / log-only scales (`exp(-1e6)`).
   - **(b) `_local_increments` (dynamic depth $t \to t+1$ objective change for $t = 1 \dots h-1$)**:
     Replace `np.diff(areas, axis=1)[:, depth]` with exact cancellation-free step increments `step_diff_area` (scaled by `exp(-t.log_shift)`) computed via the same Abel helper for $(s^{(t)}, s^{(t+1)})$!
     - When `sd[:, t+1] == sd[:, t]` (e.g. `noise == 0` or `v == 0`), `step_diff_area == 0.0` identically!
     - When `old[1] = 9e-5, h = 2`: `step_diff_area == 0.0` (no spurious `1e-16` continuation)!
     - When `old[1] = .01, h = 2`: `step_diff_area` recovers exact `O(1e-23)` continuation increment!
   - **(c) `first_sign` sign-conditioned step increments ($t \to t+1$ for $t = 1 \dots h-1$)**:
     Apply the exact signed reflection identity! Since $X_t = s_1 Z_1 + \sqrt{s_t^2 - s_1^2} W$ with $W \perp Z_1$, $\mathbb{E}[g + X_t \mid S_1] = g \pm s_1\sqrt{2/\pi}$ is **independent of $t$**! Therefore, for $g > 0$ and $s' \ge s \ge s_1$:
     $$B^{\text{lower}}(g, s', s_1) - B^{\text{lower}}(g, s, s_1) \equiv B^{\text{upper}}(-g, s', s_1) - B^{\text{upper}}(-g, s, s_1) \ge 0,$$
     $$B^{\text{upper}}(g, s', s_1) - B^{\text{upper}}(g, s, s_1) \equiv B^{\text{lower}}(-g, s', s_1) - B^{\text{lower}}(-g, s, s_1) \ge 0.$$
     So for any $g > 0$, evaluate the two sign-conditioned positive parts at $-g < 0$ (swapping branch index `0 <-> 1`) before taking `_logdiff`! Combine with the exact same Abel telescope $(I) + (II)$ for each of the 4 sign combinations `(s1_branch, s2_branch)` so `first_sign` step increments are strictly $\ge 0$ and completely free of `±4.44e-16` cancellation!
     *(Also check: in `_surplus`, if a paid row `L0 > 0` has tiny `step_diff_area` / `change` and tiny `d`, make sure `change` and `d` are compared accurately without linear underflow corrupting `net > 0`!)*
   - **(d) `_screen` (paid candidate pre-screen, lines 442–446)**:
     Avoid `area * pi - base * fac` cancellation on paid sites! Since `area = base + diff_area`, rewrite:
     $$\text{area} \cdot \pi - \text{base} \cdot \text{fac} = \text{diff\_area} \cdot \pi + \text{base} \cdot \begin{cases} \pi, & \pi < 1-\beta \\ \frac{(1-\beta)(1-\pi)}{\beta}, & \pi \ge 1-\beta \end{cases}$$
     where BOTH terms are strictly nonnegative (use exact `diff_area` or log-space when tiny)!

---

### Fix 3 — `P0-12`: Consistent Accurate `log_outside` for Paid Roots & Exact Subnormal Root Tie-Breaking

**Root cause** (`allocation_v7_1.py` lines 1332–1342, 1396–1409):
1. In `_roots()`:
   ```python
   zero = t.L0 == 0.
   log_root = _log(root)+t.log_shift if log_outside is None else log_outside[:, H-1]
   log_q[zero] = np.logaddexp(log_root[zero],
                              np.logaddexp(t.log_G[zero, 1], log_extra[zero]))
   ```
   For paid roots (`L0 > 0`), `_roots()` fell back to `_log(q) + t.log_shift` where `q = outside[:, H-1] + G[:, 1] + extra` uses the **rounded subnormal linear float** `outside[:, H-1]` (e.g. `exp(-744.8065)` rounds up to `2**-1074` whose log is `-744.44007 > -744.53110`), while opening roots (`L0 == 0`) used the accurate `log_outside[:, H-1]`. Thus paid job 2 beat the genuine two-opening portfolio (`h = H = 2`), forfeiting 24.07% gain, and also broke deletion-loss tie-breaking at `h = H = 3` and `8` (`-721.2468879048254` vs `-721.2468879048818`)!
2. Furthermore, in `_plan()` (line 1407):
   ```python
   else:
       ids = np.flatnonzero(log_q == log_q.max())
   ```
   In the subnormal/log-only regime (`peak <= tiny`), comparing raw float `log_q == log_q.max()` is fragile to 1–2 ULP rounding differences between `as_log(units_a + units_b)` (paid zero-gain job) and `logaddexp(as_log(units_b), log_G[a, 1])` (opening job) — even when mathematically they represent the EXACT same total `G[0, 1] + G[1, 1]`!

**Required repair**:
1. In `_roots()`: use accurate `log_root = _log(root) + t.log_shift if log_outside is None else log_outside[:, H-1]` for **ALL nonnegative roots** (`nonneg = (t.L0 == 0.) | (t.G[:, 1] >= 0.)`), NOT just `t.L0 == 0.`:
   ```python
   log_root = _log(root) + t.log_shift if log_outside is None else log_outside[:, H-1]
   nonneg = (t.L0 == 0.) | (t.G[:, 1] >= 0.)
   log_q[nonneg] = np.logaddexp(log_root[nonneg],
                                np.logaddexp(t.log_G[nonneg, 1], log_extra[nonneg]))
   ```
   *(Verify: when `t.L0 > 0` and `t.G[:, 1] >= 0`, `q = root + G[:, 1] + extra` is a sum of nonnegative terms, so `logaddexp(log_root, logaddexp(log_G[:, 1], log_extra))` is exact for BOTH zero-gain paid jobs and positive-gain paid jobs! When `t.G[i, 1] < 0` in synthetic non-martingale tables, leave the linear branch.)*
2. In `_plan()` (subnormal/log-only selection branch when `peak <= np.finfo(float).tiny`):
   Resolve near-ties **accurately without 1-ULP `logaddexp` vs `as_log` drift AND without a loose band that could merge distinct values**:
   - Have `_precise_prices(t, H)` (or a helper) make exact integer `units` and `outside_int` available when `logs is not None` (or compare on an anchor-shifted float64 scale `anchor = log_q.max()`).
   - Specifically, when `peak <= tiny` and `np.isfinite(log_q).any()`:
     - Find candidate near-tied indices `cand = np.flatnonzero(np.isfinite(log_q) & (log_q.max() - log_q <= 1e-11 * max(1., abs(log_q.max()))))`.
     - If `len(cand) > 1`:
       - If all `cand` have `log_extra[i] == -inf` (pure static sum `outside[i, H-1] + G[i, 1]`) and exact integer `units` / `outside_int` from `_precise_prices` are available, compare exact Python integers `exact_val[i] = outside_int[i, H-1] + units[i, 1]` directly (`ids = cand[exact_val == exact_val.max()]`)! Exact ties (`h = H = 3, 8`) are **bit-for-bit identical** regardless of magnitude (`-721`, `-744`, `-50000`), while even a `1e-14` relative strict improvement is strictly distinguished!
       - If any `i in cand` has finite `log_extra[i]`: shift all terms `(log_root[i], t.log_G[i, 1], log_extra[i])` by `anchor = log_q.max()` into normal `O(1)` float64 and compare via `fsum` against the shifted static baseline (same exact discipline as lines 1400–1405 in the linear branch!).
   - Also check `log_Q` reported in `StoppingPlan`: for `commit` mode and for `stopping`/`first_sign` modes, confirm `log_Q` matches independent high-precision calculation and `lp_upper >= Q_value`!

## 3. Required Regression Tests (`test_fh_hetkg_v7_1.py`)

Add explicit, self-contained tests covering ALL audit counterexamples and perturbations:
1. **`P0-08` scaled constant-area stopping**:
   - `d[0][:] = [1.07, .35]`, `[1.08, .35]`, `[1.7, .35]` (with supported variances so `log_shift < -27`, `noise = 0`), verifying `stopping_plan(t, 2).stop_mask[1:5].all()`, `stopping_values(...)[2][0, 1:5].all()`, and `first_sign_plan(t, 2).sign_masks[:, 1:5].all()`.
   - Also test an overflow-guard synthetic case where `area = O(1)` and `fac ~ 1e-310` (`log_area - shift > 700`) verifying no `NaN`/`inf` and correct stopping.
2. **`P0-10` cancellation-free paid area increments**:
   - Witness A (`old[1] = 9e-5`, `noise = .01`) at `h = H = 1, 2, 8`: `G[1]` nondecreasing and `< 1e-100` (actually `0.0`), Commit/Full/FirstSign ALL pick `job = 0`.
   - Witness B (`old[1] = 0.0`, `f2 = 0.77`, `noise = .01`) at `h = H = 1, 2, 8`: `G[1] == 0.0`, `log_G[1, 1:] == -inf`, Commit/Full/FirstSign ALL pick `job = 0`.
   - Witness C (`old[1] = .01`, `noise = .01`) at `h = H = 1, 2`: `G[1, 1]` matches independent quadrature `8.946363363e-23` within `1e-10` relative, strictly beats opening `1.501e-26`, and Commit/Full/FirstSign ALL pick `job = 1`!
   - Multi-point Pareto front (`len(front) >= 3`, both admitted `pos >= 0` and dominated `pos == -1`) verifying Abel increment matches independent 2D Gaussian quadrature for both `0 -> s` and `s_1 -> s_2` (both unconditional and 4-branch `first_sign`)!
3. **`P0-12` subnormal paid root & tie-breaking**:
   - Witness A (`h = H = 2`, `new[0] = [[1.3822, .15], [1.3825, .15]]`): Commit/Full/FirstSign ALL pick `job = 0` with `abs(plan.log_Q - (-744.531099738295)) < 1e-10` (NOT paid `job = 2`).
   - Witness B (`h = H = 1, 2, 3, 8`, `new[0] = [[1.376, .15], [1.377, .15]]`): Commit/Full/FirstSign ALL pick `job = 0` (proper deletion-loss tie-breaking) with `lp_upper >= Q_value` and exact `log_Q`!
   - Witness C (deep underflow `log_G ~ -5000` at `h = H = 3` with zero-gain paid job + two openings, AND positive tiny paid job competing with openings): Commit/Full/FirstSign all agree with exact reference!

## 4. Verification Commands & Deliverable

Run ALL of the following and record exact outputs in `workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/codex_v71_cycle2_repair_report.md`:
1. `pytest s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -v` (with `PYTHONPATH=s_hetmoo_2026`) — MUST pass 100% with 0 warnings.
2. Quick runtime & sanity check: run single-seed `s=100` `FH-HetKG` `B=800` across `ED-Stochastic`, `Microgrid-BESS-24`, `Het-RZDT2` and confirm pooled wall time stays well below `100 s` and no regression in `HV`/`CVR`/`u_beta` vs Cycle 1 (`~55 s`).
3. Compute the new `V71_SOURCE_SHA256` (using the exact hashing function in `build_v7_1_ident_pilot.py`, without exporting any bundle or writing manifest files yet).
4. Verify `git diff --stat HEAD` is completely empty and list `git status --short` confirming ONLY the expected untracked files exist.

Write your final concise English report to `workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/codex_v71_cycle2_repair_report.md`.
