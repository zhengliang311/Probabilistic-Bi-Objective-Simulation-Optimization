# Neon Surgical Harness Prompt — Round 16 Pass 6: Final Pure-Python Slurm `< 100 s` Push (`105.46 s -> < 95 s`) + Action-Sharded Fast C-CHT for 15-Min High-Res `A0.3b`

## 1. Current Real Slurm Evidence (`B=800`, 1 BLAS thread)
- **Pass-5 Real Slurm `A0.4` `B=800` timings**:
  - `ED-Staff-24`: `171.29 s` (`kernel_opt 42.9`, `candidate_pred 40.6`, `acquisition 35.0`, `var_fit 17.7`, `recondition 11.1`, `dp_all_del 8.4`, `tail_fit 7.2`, `candidate_gen 5.2`)
  - `Microgrid-BESS-24`: `101.43 s` (`candidate_pred 35.5`, `acquisition 22.8`, `kernel_opt 17.5`, `recondition 6.2`, `candidate_gen 5.3`, `tail_fit 4.8`, `dp_all_del 4.1`, `var_fit 3.5`)
  - `Het-RZDT2`: `43.65 s` (`acquisition 17.8`, `candidate_pred 11.0`, `kernel_opt 3.6`, `var_fit 3.5`, `candidate_gen 2.4`, `dp_all_del 1.8`, `recondition 1.6`, `tail_fit 1.2`)
  - **Real Slurm Pooled Mean = `105.46 s`** — literally **`5.46 s`** (`16.4 s` sum across the 3 problems!) above the `< 100 s` hard gate!
- **Offline `A0.3b` Timing Diagnosis on HPC**:
  - `MG` (`41–56 min/scramble`) and `RZ` (`12–28 min/scramble`) are already fast enough for 16-CPU sharding.
  - `ED frac4` (`ma_survive = 438`) took `7.20 ms/draw` (`521 min/scramble`) inside `_batch_dp_c_v8.py` because `libc qsort` (indirect callback) + x87 `long double` inside `hull`/`sweep` ran `438` times per draw!

---

## 2. File Whitelist & Strict Fairness / Zero-Cheating Rules
- **Permitted edits ONLY inside `s_hetmoo_2026/s_hetmoo_v8/`** (`surrogate_v8.py`, `analytic_switch_v8.py`, `optimizer_v8.py`, `pareto_dp_v8.py`, `_batch_dp_c_v8.py`, `stageA0_verify.py`, `test_rpr_hetkg_v8.py`) plus report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass6_report.md`.
- **ZERO edits to ALL 20 protected directories**.
- **STRICT SCIENTIFIC FAIRNESS**:
  - **ALL live optimizer arms (`A00, A10, A01, A11, A11-Commit`) MUST REMAIN 100% PURE PYTHON / NUMPY / SCIPY** (NO C extensions in live optimization!).
  - `_batch_dp_c_v8.py` is used **STRICTLY inside offline `stageA0_verify.py`**.
  - Preserve **exact 1,600 proposals**, **exact 3 distinct polish origins**, **exact 15/25 refit cadence & basis competition**, **exact horizons `{1,2,4,8}`**, **exact paid audits & safeguard**, **exact `A0.1` parent replay**, and **`0` false prunes**!

---

## 3. Part A — Four Clean Pure-Python/SciPy Cuts for Live `A11` (Target: `-10 to -15 s` on Slurm Mean -> `~90–95 s < 100 s`!)

### 1. `recondition` + `kernel_opt` BLAS Bandwidth Cuts (`surrogate_v8.py` — `-10 to -15 s` sum on ED+MG Slurm!)
- In `CachedWoodburyGP._refresh_gls`:
  - Fuse `K_train @ w` and `K_train @ Py` into a single `K_train @ np.column_stack((w, self.Py))` (reads `K_train` once instead of twice!).
  - Fuse `W.sum(axis=1)` and `W @ ybar_std` (when `not self.need_var_cov`) into `W @ np.column_stack((ones, self.ybar_std))` (reads `W` once instead of twice!).
  - In `_repeat(i, delta)`: avoid allocating a full `m×m` temporary `np.outer(w, w)` — use `scipy.linalg.blas.dsyr` or in-place row update!
- In `_fit_kernel_reml` (`obj_and_grad`):
  - Replace `np.multiply(W, matern, out=K); np.sum(K)` and `np.multiply(W, K_lin, out=K); np.sum(K)` with zero-copy `float(np.vdot(W, matern))` and `float(np.vdot(W, K_lin))` (BLAS `ddot`, zero `m×m` writes!).
  - Check `_reml_primitives`: avoid redundant full-matrix copies when mirroring `dpotri` output and computing `P` / `W = outer(Py, Py) - P` (reuse `_REMLWork` buffers cleanly!).
  - Verify `<= 1e-11` projection parity and `<= 1e-7` fit parity in tests.

### 2. Staged 2-Chord -> 4-Chord Convex Envelope + Precomputed Probits in `analytic_switch_v8.py` (`-10 to -15 s` sum on ED+MG+RZ Slurm!)
- **Staged chord evaluation in `envelope_upper`**:
  - Currently `envelope_upper` evaluates `K(p, rho, t)` (`bvnorm_cdf_exact` -> 2 `owens_t` calls!) at ALL 4 knots (`0.75, 0.8125, 0.875, 0.9375`) for every row surviving Tier 2b!
  - Instead, evaluate the **2-chord bound** (`0.75, 0.9375`) FIRST (only 2 `K` calls per row!). Immediately mark rows strictly `< floor - tol` as pruned, and ONLY evaluate the 2 intermediate knots (`0.8125, 0.875`) on the survivors! (Same exact 4-chord final bound, ~40–50% fewer `K` calls in screening!).
- **Precomputed `q = ndtri(p)` and `theta = ndtri(t)`**:
  - In `T`, `K`, `_cell_excess`, and `envelope_upper`, `ndtri(admission)` and `ndtri(strikes)` are recomputed repeatedly for the exact same `p` and fixed chord strikes (`0.75, 0.8125, 0.875, 0.9375`) and front probabilities `pp`! Pass/cache precomputed `q` and `theta` (especially for the fixed scalar strikes `0.75, 0.8125, 0.875, 0.9375`!) so `ndtri` is computed ONCE per site / front instead of 10+ times!

### 3. Pure-Python/NumPy Tightening of `pareto_dp_v8.py:_sparse_solution` (`-3 to -5 s` sum on ED+MG Slurm!)
- `dp_all_del` takes `8.36 s` on `ED` and `4.07 s` on `MG` (`14.2 s` sum across 3 problems).
- Profile `_sparse_solution` on a 400-site ED-like front (`m=400`, `front=17`) and tighten its inner pure-Python/NumPy overhead (e.g. local variable bindings, flat arrays instead of nested Python object/list allocations, skipping inactive edges early) WITHOUT changing a single mathematical result (`max_error == 0.0` vs cubic oracle across all 2,187 archives and `m=200, 600` fixtures!).

### 4. `candidate_pred` Micro-Cuts (`-6 to -10 s` sum on ED+MG Slurm!)
- Check `surrogate_v8.py:finish_variance` (`dtrmm` or tiled matmul) and `CrossingTailModel._moments` / `poincare_bounds`:
  - Verify `finish_variance` uses optimal BLAS (`k[rows] @ L_inv_T[:, r:]` — note `L_inv_T` is upper triangular, so `k[:, :r] @ L_inv_T[:r, r:] + k[:, r:] @ L_inv_T[r:, r:]` can use `dtrmm` on the `r:` block!). Benchmark and keep only if faster!
  - In `CachedWoodburyGP._kernel(Z, K_lin=...)`: verify we don't allocate extra `m×Q` temporaries (`k = r2 * FIVE_THIRDS + ...`), and check if computing `gp[0], gp[1]` means/variances sequentially or skipping `gp[1]._kernel` on rows where `gp[0]` already guarantees `ex_box == 0.0` (`v0 == 0` and `f0 >= 1.0`, or `ex_box < 1e-18`) is completely exact and saves work on ED!

---

## 4. Part B — Fast Inlined C-CHT (`5–8×` Faster on `ED frac4`) + Action-Range Sharding in `stageA0_verify.py`
1. **Accelerate `_batch_dp_c_v8.py` (offline `A0.3b` oracle ONLY)**:
   - Replace `libc qsort(lines, n, ...)` (slow indirect callback called `438` times per draw!) with a tiny **inlined iterative quicksort/introsort + insertion sort** directly on `Line` (and `Point`) in C — ZERO function pointer overhead!
   - Replace unconditional x87 `long double` arithmetic in `hull()` and `sweep` with **fast IEEE `double`** (`(x.b - y.b)*(z.a - y.a)` and `(lines[ptr+1].a - lines[ptr].a)*w`), invoking `long double` **ONLY when `fabs(lhs - rhs) <= 1e-12 * (fabs(lhs) + fabs(rhs) + 1e-30)`** (near-collinear / near-tie fallback)!
   - Also check: in `draw()`, if `j`'s best valid outgoing edge cannot possibly exist (`pts[j].x == 1.0` or no `k > j` with `pts[k].y < pts[j].y`), skip `hull`! And store `D` in row-major `[j][k]` or transposed `[k][j]` for contiguous cache access!
   - Verify **`max_err <= 1e-12`** (target `<= 1e-14`) against pure-Python `solve_robust_pareto_batch` across all fixtures including 483-site `ED frac4` draws!
2. **Add Action-Range Sharding to `stageA0_verify.py`**:
   - Add optional `--action-start INT` (default `0`) and `--action-end INT` (default `None` -> `n_actions`) to `--stage regret-shard`, storing `action_start` and `action_end` in the shard `.npz` metadata and computing `estimates` ONLY for `menu[action_start:action_end]` (using the **EXACT SAME** `normals` from `SeedSequence([seed, 3, spent, r])` so results are **BIT-FOR-BIT IDENTICAL** to full-action shards!).
   - Update `--stage merge-regret` so it seamlessly stitches BOTH `(scramble_start:scramble_end)` AND `(action_start:action_end)` tiles per fraction — strictly validating **100% exact non-overlapping coverage of `[0, scrambles) × [0, n_actions)`** for all 5 fractions (fail closed on any missing or overlapping tile!).
   - Add a unit test verifying `save-snapshots` + 2×2 `(scramble × action)` tiled shards + `merge-regret` matches monolithic `reference()` to `<= 1e-15`!

---

## 5. Mandatory Verification & Report
1. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings**!
2. Run all 6 local single-threaded `stageA0_verify.py --stage profile` benchmarks (`B=300` and `B=800` for `ED`, `MG`, `RZ`, `seed=100`) and report Pass 4 -> Pass 5 -> Pass 6 timings!
3. Verify **`0/20` protected directories** modified (`git diff --stat HEAD` empty across all 20 dirs).
4. Write `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass6_report.md`.

Reply in English. Be exact, fair, and zero-cheating.
