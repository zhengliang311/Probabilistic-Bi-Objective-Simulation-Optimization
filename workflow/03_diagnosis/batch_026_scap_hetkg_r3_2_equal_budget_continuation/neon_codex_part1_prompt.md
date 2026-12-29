# Neon Surgical Harness Prompt — Round 26 Part 1: Fixed-History Equal-Budget Common-Continuation Diagnostic

## 1. Mission & Strict Scope (ZERO New Policy Trajectories, ZERO Core Solver Edits, ZERO Slurm Jobs)
We are executing **Part 1** of the prespecified falsification protocol from `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/attachments/SCAP_Round25_Review.md` (§6) inside Round 26 (`workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/`).

**HARD BOUNDARIES (MUST OBEY)**:
- **Allowed write directory ONLY**: `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/`
- **FORBIDDEN edits**: DO NOT modify ANY file under `s_hetmoo_2026/` or any previous batch directory (`batch_001..batch_025`) or `workflow/ROADMAP.md`. `git diff --stat s_hetmoo_2026/` MUST remain empty.
- **NO new policy trajectories in Part 1**: Replay ONLY the unmodified `DP4c_K2_64Anti` (`c64`) trajectories on the 10 frozen dev histories (`ED-Staff-24 B=300` seeds `100..104` and `Het-RZDT2 B=300` seeds `100..104`) and run read-only shadow diagnostics at each optional decision step without altering any executed action or RNG consumption of `c64`!
- **NO Slurm jobs, NO seeds outside `100..104`**, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`.

## 2. Reference Files to Inspect First
1. `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/exp_dp_r2_refinement/run_dp4c_64anti.py` (exact `c64` source generator `sources_64()`, `configure_64()`, `loc_64()`).
2. `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/attachments/SCAP_Round25_Evidence_extracted/alternatives25.py` (exact `upside64` unselected paid challenger nomination formula `win = inside(f[paid], np.maximum(u, np.eye(len(u)))) if len(u) else u`, `prize = np.where(selected[paid], 0., win - sol.value)`).
3. `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/attachments/SCAP_Round25_Review.md` (§4, §5, §6).

## 3. Exact Mathematical Specification of Part 1 Shadow Diagnostic

### 3.1 Verify Exact Replay Fidelity of `c64`
- Replay unmodified `c64` (`sources_64()`) on all 10 dev histories:
  - Cell 1: `Het-RZDT2` (`B=300`, `seeds 100..104`)
  - Cell 5: `ED-Staff-24` (`B=300`, `seeds 100..104`)
- Keep the shadow diagnostic RNG **100% isolated** from `c64`'s own `rng` (e.g., instantiate a separate deterministic `np.random.default_rng(seed * 1000003 + step)` per decision step) so that `c64`'s trajectory, actions, utility, HV, CVR, and splits match the committed `dp4c_64anti_results.json` to `< 1e-12` (assert this!).
- Also check and log whether the planning slate `X` ever contains duplicate integer designs on any of the 10 histories (`duplicate_slate_rows_count`).

### 3.2 Unselected Paid Challenger `b` & Deterministic Equal-Budget Completion `complete(H, prefix)`
At every optional decision step where `H >= 2`:
1. Let `a = best` be the exact action selected by unmodified `c64`'s `Plan.compare(plan, rng, current, X, H)` (`a in [0, 2m)` with cost `r_a = 1 + (a >= m)`).
2. Compute the unselected paid max-upside challenger `label` (using the exact `upside64` formula with canonical tie-breaking by `tuple(X[i])`):
   - `paid_idx = np.flatnonzero(paid)`
   - `u = p[paid]`
   - `win = inside(f[paid], np.maximum(u, np.eye(len(u)))) if len(u) else u`
   - `B_vals = np.where(selected[paid], 0.0, win - sol.value)` (where `selected` is `sol.indices` boolean mask on the slate, matching `revelation()`).
   - If `B_vals.max(initial=0.0) > 1e-12`, let `label = int(min(paid_idx[B_vals >= B_vals.max() - 1e-12], key=lambda i: (-B_vals[...], tuple(X[i]))))` (clean exact max with `tuple(X[i])` tie-break), and let `b = int(m + label)` (pair at `label`, cost `r_b = 2`).
   - Also compute the probability-weighted challenger `label_pw` maximizing `p[i] * B_i` for comparison.
3. Implement `Plan.complete(H, prefix)` cleanly:
   - Given a non-empty list `prefix` of actions with `used = sum(1 + (h >= m) for h in prefix) <= H`, start from fresh copies of `(self.M, self.L, self.paid, self.mass)` and apply EVERY action `h` in `prefix` sequentially (exact same Sherman-Morrison update to `M`, `L` if `h >= m`, and `opened`/`mass`/`disc` if `not opened[i]`).
   - Then run the EXACT SAME greedy loop as `Plan.greedy` for the remaining `left = H - used` calls!
   - Assert `sum(1 + (h >= m) for h in actions) == H` on every completion!
4. Build the leader's equal-budget completion:
   - `n_a = opt.complete(H, [a])` (cost `= H`).
5. Build FOUR parameter-free equal-budget challenger completions (ALL strictly cost `= H`):
   - **`Cont1_Exact`** (exact §6 Astra Pro formula): `n_b1 = opt.complete(H, [b])` (1 pair at `b` + greedy for `H - 2`).
   - **`Cont2_TwoPair`** (observational): `k2 = min(2, H // 2)`, `n_b2 = opt.complete(H, [b] * k2)` (`k2` pairs at `b` + greedy for `H - 2*k2`).
   - **`ContQ_QuarterH`** (observational): `kq = max(1, H // 4)`, `n_bq = opt.complete(H, [b] * kq)` (`kq` pairs at `b` + greedy for `H - 2*kq`).
   - **`ContH_FullCommit`** (observational): `kh = H // 2`, `n_bh = opt.complete(H, [b] * kh)` (`kh` pairs at `b` + greedy for `H % 2`).
   - Also record **`Cont1_ProbWeighted`** (`opt.complete(H, [m + label_pw])`) if `label_pw is not None`.
6. Evaluate paired differences on **identical independent 64-antithetic Gaussian draws** `normals_cont = np.vstack([z, -z])` (`z.shape == (32, m)` from the isolated shadow RNG) via exact canonical `root(K_plan - post)` and exact vectorized `inside()`:
   - For any completion `n_h`:
     - `M_h, L_h, open_h = opt.state(n_h)`
     - `post_h = M_h + L_h * np.outer(opt.t, opt.t)`
     - `future_h = opt.g + normals_cont @ root(opt.K_plan - post_h)`
     - `sd_h = np.sqrt(post_h.diagonal().clip(0))`
     - `p_h = np.where(sd_h > 0, ndtr(-future_h / np.where(sd_h > 0, sd_h, 1.0)), future_h <= 0)`
     - `vals_h = inside(opt.f[open_h], p_h[:, open_h])` (length 64)
     - Pairwise antithetic averages: `pair_diff = 0.5 * ((vals_b[:32] - vals_a[:32]) + (vals_b[32:] - vals_a[32:]))` (length 32).
     - `delta = float(pair_diff.mean())`, `se = float(pair_diff.std(ddof=1) / np.sqrt(32))`.
   - **MANDATORY DEGENERACY INVARIANT CHECK**: Compute multiset counts `cnt(n_h) = np.bincount(n_h, minlength=2*m)`. Whenever `np.array_equal(cnt(n_b), cnt(n_a))`, assert `abs(delta) == 0.0` (log `max_degenerate_abs_delta`, MUST be `0.0`!).
   - Also record:
     - `degen = bool(np.array_equal(cnt(n_b), cnt(n_a)))`
     - `a_eq_b = bool(a == b)`
     - `b_in_na_count = int(n_a.count(b))` and `b_in_nb_count = int(n_b.count(b))`
     - `fresh_opp_cost = int(open_a.sum() - open_b.sum())` (fresh sites opened by `n_a` minus fresh sites opened by `n_b`!)
     - `fresh_a = int((open_a & ~paid).sum())`, `fresh_b = int((open_b & ~paid).sum())`
     - `delta_pos = bool(delta > 1e-12)`, `delta_sig = bool(delta > max(1e-12, 2.0 * se))`
     - `first_report_b_enters`: fraction of the 64 simulated draws where site `label` is eligible (`p_b[:, label] >= 0.75`) under `n_b` vs under `n_a`!
     - `mean_elig_lost_on_na_only`: among sites opened by `n_a` and NOT by `n_b` (`open_a & ~open_b`), fraction of draws where at least one such site reaches `p >= 0.75`!
     - On `RZDT2`, flag whether `X[label]` equals `[0, 0, 0, 0, 0]` (`is_all_zero_left`) and whether `X[label][0] == 0` (`is_left_island`) — strictly for post-hoc diagnostic reporting, NEVER used by any rule!
     - On `ED`, record whether `sol.indices` is currently empty (`report_empty = (len(sol.indices) == 0)`), and stratify win rates and fresh-opening opportunity cost by `report_empty` and by seed (especially `ED s102`!).
7. **Timing & Projected Core LOC Check**:
   - Measure exact added wall-clock time per decision step for computing `n_a`, `n_b`, and the 2 extra `inside()` calls (and with fast-path skip when `cnt(n_b) == cnt(n_a)`).
   - Verify whether an actual 5-file core implementation of `c64` + separate comparison stream + equal-budget continuation (`Cont1_Exact`, `ContH_FullCommit`, or `max(Cont1, ContH)`) fits strictly within **`<= 1,100` physical lines** (compute exact line counts using `loc_64()` baseline!).

## 4. Required Deliverables (Inside `exp_cont/`)
1. `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/run_part1_diagnostic.py` — clean, deterministic, self-contained script (`OMP_NUM_THREADS=1`, parallel over the 10 histories with `ProcessPoolExecutor(max_workers=5)`).
2. `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part1_fixed_history_results.json` — full per-seed & aggregate telemetry (valid JSON, `allow_nan=False`).
3. `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part1_fixed_history_report.md` — concise, data-rich Markdown report with:
   - Exact replay fidelity check vs `dp4c_64anti_results.json` (`max |diff|`), duplicate slate check, and degenerate `max |delta| == 0.0` verification;
   - Side-by-side summary table comparing `Cont1_Exact`, `Cont2_TwoPair`, `ContQ_QuarterH`, `ContH_FullCommit`, and `Cont1_ProbWeighted` across `ED-Staff-24` (all 5 seeds + `s102` breakout + `report_empty` breakout) and `Het-RZDT2` (all 5 seeds + `s100/s102/s104` late states + all-zero left site breakout):
     - Degeneracy rate (`n_b == n_a`),
     - Mean & p90 fresh-opening opportunity cost `|O(n_a)| - |O(n_b)|`,
     - Win rate (`delta > 1e-12` and `delta > 2*SE`), mean positive `delta`, mean `delta`,
     - Site `b` eligibility gain (`P(p'_b >= .75)` under `n_b` vs `n_a`) vs foregone fresh-opening eligibility rate under `n_a \ n_b`;
   - Runtime overhead per 300-call run and exact projected 5-file core physical LOC (`<= 1,100` check);
   - Objective mechanical interpretation (NO trajectory runs yet — Part 2 awaits Neon predeclaration!).

Reply concisely in English with the key summary table, verified invariants, timing/LOC numbers, and file paths.
