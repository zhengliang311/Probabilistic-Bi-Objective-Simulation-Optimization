# Neon Surgical Harness Prompt — Round 16 Pass 5: Push Pure-Python/SciPy Slurm `B=800` Mean Cleanly `< 100 s` (`111.09 s -> < 92 s`) + Exact C Monotone-CHT Oracle for Offline `A0.3b` Regret

## 1. Current Verified State
- **Real Slurm Pass-4 `A0.4` `B=800` timings (1 BLAS thread)**:
  - `ED-Staff-24`: **`173.20 s`** (`kernel_opt 44.5`, `candidate_pred 40.0`, `acquisition 36.7`, `var_fit 17.7`, `recondition 10.6`, `dp_all_del 8.4`, `tail_fit 7.1`, `candidate_gen 5.3`)
  - `Microgrid-BESS-24`: **`109.46 s`** (`candidate_pred 37.9`, `acquisition 24.2`, `kernel_opt 20.0`, `recondition 6.7`, `candidate_gen 5.6`, `tail_fit 5.2`, `dp_all_del 4.4`, `var_fit 3.7`)
  - `Het-RZDT2`: **`50.61 s`** (`acquisition 22.5`, `candidate_pred 12.1`, `kernel_opt 3.6`, `var_fit 3.6`, `candidate_gen 2.6`, `dp_all_del 2.0`, `recondition 1.8`, `tail_fit 1.4`)
  - **Real Slurm Pooled Mean = `111.09 s`** (only **`11.09 s`** above the `< 100 s` hard Stage-A0 gate!).
- **Offline `A0.3b` Regret Bottleneck**:
  - Pure-Python `O(m^3)` `solve_robust_pareto_batch` takes `149 CPU-hours` per scramble on `ED frac4` (`n_eligible=483`).
  - A 20-second `gcc -O3` C test on HPC already cut `MG frac4` `105×` (`1040 ms -> 9.93 ms`, `max_err=8.7e-19`) and `RZ frac4` `10×` (`3.73 ms`, `max_err=5.6e-17`); replacing the inner `O(ma^3)` loop in C with the exact `O(ma^2 \log ma)` Monotone Convex-Hull Trick (CHT) will cut `ED frac4` another `~100×` so ALL 3 problems × 5 fractions × 16 scrambles finish in ~5 min on Slurm!

---

## 2. File Whitelist & Strict Fairness / Anti-Cheating Rules
- **Permitted edits ONLY inside `s_hetmoo_2026/s_hetmoo_v8/`** (`surrogate_v8.py`, `analytic_switch_v8.py`, `optimizer_v8.py`, `stageA0_verify.py`, `pareto_dp_v8.py`, `test_rpr_hetkg_v8.py`, and optional helper `_batch_dp_c_v8.py` strictly for offline `stageA0_verify.py`) plus report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass5_report.md`.
- **ZERO edits to ALL 20 protected directories**.
- **STRICT SCIENTIFIC FAIRNESS RULE (CRITICAL!)**:
  - **Live `RPRHetKGOptimizer` (`A00, A10, A01, A11, A11-Commit`) MUST REMAIN 100% PURE PYTHON / NUMPY / SCIPY** — DO NOT use custom C extensions in the live optimizer! Its runtime comparison against unmodified `SHetKG` (`s_hetmoo_v2`) and all 5 baselines must remain 100% apples-to-apples pure Python/NumPy/SciPy.
  - Use the exact `gcc -O3` C Monotone-CHT accelerator **STRICTLY inside the offline Stage-A0.3b verification oracle** (`stageA0_verify.py:_reference_draws`), with clean automatic fallback to pure-Python `solve_robust_pareto_batch` when `gcc` is unavailable (e.g. Windows), and verify `max_err <= 1e-12` against the Python oracle!
  - Preserve **exact 1,600 proposals**, **exact 3 distinct polish origins**, **exact 15/25 refit cadence & basis competition**, **exact horizons `{1,2,4,8}`**, **exact paid audits & safeguard**, and **`0` false prunes**!

---

## 3. Part A — Four Pure-Python/SciPy Exact Optimizations for Live `A11` (Target: `-20 to -30 s` on Slurm Pooled `B=800` Mean -> `< 90 s`!)

Based on Pass-4 `cProfile` (`ED 33.0 s` / `MG 41.1 s` local `B=300`):

### 1. Shared Linear Cross-Kernel + `dsyrk` / `dsymm` in REML (`_kernel`, `_matern52_and_derivs`, `_fit_kernel_reml`)
- In `CachedWoodburyGP._kernel(Z, K_lin=None, zc_sq=None)`:
  - All 3 GPs share the EXACT SAME `Z_train` and `z_center = Z_train.mean(axis=0)`!
  - Compute `zc = Z - gp0.z_center`, `K_lin = (zc @ gp0._zc.T) / gp0.dim`, and `zc_sq = np.sum(zc * zc, axis=1) / gp0.dim` **ONCE** per candidate pool (in `_screen` and `_score_explore_candidates`!) and pass `(K_lin, zc_sq)` into `gp[0], gp[1], gp[2]` — eliminates 2/3 of all linear cross-kernel matmuls and row-norm reductions!
- In `surrogate_v8.py:_matern52_and_derivs` (`ED kernel_opt` is `44.5 s` on Slurm!):
  - Use `scipy.linalg.blas.dsyrk(1.0, Zw, trans=0, lower=1)` to compute `Zw @ Zw.T` in half the FLOPs (mirror lower triangle into upper triangle!), and verify exact symmetry (`max_err <= 1e-13`)!
  - In `_fit_kernel_reml`: check if `W @ Z` can use contiguous `Z` and avoid temporary allocations; also check if `np.sqrt` + `np.exp` on the symmetric matrix `r2` can evaluate ONLY the lower triangle (`np.tril_indices(m)`) or if vectorized BLAS/NumPy on full matrix is faster on `m=500..750` — benchmark both and keep whichever is genuinely faster!

### 2. Adaptive `crossing_admission` Starting at `order=16` (Exact Same `1e-10` Accuracy!) + Far-Tail Short-Circuit
- Look at `surrogate_v8.py:crossing_admission`:
  - Currently `CrossingTailModel.predict` calls `crossing_admission(..., order=24)` which ALWAYS computes `rule(24)` AND `rule(12)` (`36` nodes × `2` experts = `72` nodes) before refining any point with `|pi_24 - pi_12| > 1e-10`.
  - Since `crossing_admission` ALREADY adaptively doubles `order -> 2*order -> 4*order -> 8*order -> quad` until consecutive rules agree within `1e-10`, starting at **`order=16`** (`16 + 8 = 24` nodes, then `32 -> 64 -> 128 -> 256 -> quad` automatically for any point where `|rule(16) - rule(8)| > 1e-10`!) produces the **EXACT SAME RESULT TO `< 1e-10`** in **33% less time** (`rule` was #2 on MG `3.59 s` and #4 on ED `1.23 s` at `B=300` -> `~6–8 s` saved on Slurm `B=800`!).
  - Verify in unit tests that `order=16` matches `order=48` / `quad` to `<= 1e-10` across all regular, near-atom, and extreme cases (keep `order=48` as the default parameter of standalone `crossing_admission(...)`, passing `order=16` in `CrossingTailModel.predict`!).
  - Also: inside `rule`, precompute `_shared_u` for `(16, 8)` ONCE across both `G` and `T` experts!

### 3. Exact Far-Tail Fast-Paths in `bvnorm_cdf_exact`, `K`, and `_exact_second` (Exact to `< 1e-16`!)
- **`bvnorm_cdf_exact(a, b, rho)`** (`#4` on MG `2.60 s`, `#6` on ED `1.07 s`):
  - Whenever `a < -8.5` or `b < -8.5`: `0 <= bvnorm(a, b, rho) <= min(ndtr(a), ndtr(b)) <= 9.5e-18` -> `0.0` (NO `owens_t`!).
  - Whenever `a > 8.5`: `|bvnorm(a, b, rho) - ndtr(b)| <= ndtr(-8.5) <= 9.5e-18` -> `pb` (NO `owens_t`!).
  - Whenever `b > 8.5`: `|bvnorm(a, b, rho) - ndtr(a)| <= 9.5e-18` -> `pa` (NO `owens_t`!).
  - Only run the `owens_t` path on `mid & (np.abs(a) <= 8.5) & (np.abs(b) <= 8.5)`!
- **`_interior_hinge(..., want_log=False)` (`K`, NOT `log_K`!)**:
  - When `want_log=False` and `z < -8.5`: `0 <= K(p, rho, t) <= (1 - t) * T(t) <= ndtr(-8.5) <= 9.5e-18`! Return `0.0` immediately without calling 32-point Gauss-Legendre `_tail_log_hinge` (`erfcx`)! (KEEP full `_tail_log_hinge` whenever `want_log=True` so rare-event log-domain ordering is 100% preserved!).
- **`_exact_second(a, v, first)`** (`#1` on MG `3.72 s`!):
  - Exclude `np.abs(a) > 8.5` from `active` because `first * (1 - first) < 1e-17` so `second == first**2` to machine precision without calling `owens_t`!
  - Verify all 3 far-tail fast-paths against full `owens_t` / `_tail_log_hinge` to `< 1e-16` in unit tests!

### 4. Tighter 4-Chord Convex Envelope in `insertion_endpoints` / `envelope_upper` + Paid-Site & Opening Pruning Efficiency
- Look at `codex_v8_pass4_report.md`: MG `B=800` still evaluated **`118,551` `_switch` rows** and **`9.54M` `Owen moments`**, and ED `B=800` evaluated **`103,039` `_switch` rows** and **`6.18M` `Owen moments`**!
- **Exact 4-Chord Convex Envelope on `[0.75, 1.0]`**:
  - Currently `insertion_endpoints(..., split=True)` evaluates the convex insertion excess at `3` knots: `0.75, 0.9375, 1.0` (2 chords).
  - Evaluating at `4` knots (`0.75, 0.84, 0.9375, 1.0`, or `0.75, 0.8125, 0.875, 0.9375, 1.0`) inside the **EXACT SAME `_insertion_cells` call** (reusing `wx, wy, mx, my, L, R`!) yields nonnegative slope increments $0 \le s_0 \le s_1 \le s_2 \le s_3$ (by convexity of $g_R(p') = [B_R(p') - d]_+$ on $[c, 1]$!), giving an exact upper bound:
    $$A_0 T(c) + s_0 K(c) + (s_1 - s_0) K(t_1) + (s_2 - s_1) K(t_2) + (s_3 - s_2) K(t_3).$$
  - Benchmark 2-chord vs 3-chord vs 4-chord on `MG B=300` and `ED B=300` (check total `candidate_pred + acquisition` wall time, NOT just row count — keep whichever genuinely minimizes total wall time while maintaining `0` false prunes!).
- **Also check `_ei` (`2.27 s` ED / `2.33 s` MG at `B=300`)**:
  - In `analytic_switch_v8.py:_ei(diff, sd)`: notice `np.where(sd > 0., ...)` evaluates BOTH `ndtr(z)` AND `exp(-0.5*z*z)` even on entries where `z < -9.0` (where `_ei < 1e-19`) or `z > 9.0` (where `_ei == diff` to `1e-18`), AND allocates temporary arrays! Check if `scipy.special.ndtr` + masked `exp` on `|z| <= 9.0` (exact to `< 1e-17`!) speeds up `_ei` on large `(1600, 36)` arrays — benchmark and keep only if genuinely faster AND exact to `1e-15`!

---

## 4. Part B — Exact `gcc -O3` C Monotone-CHT `solve_robust_pareto_batch` Strictly for Offline `stageA0_verify.py`
Implement an exact C-accelerated batch DP helper (e.g., `s_hetmoo_2026/s_hetmoo_v8/_batch_dp_c_v8.py`, called ONLY from `stageA0_verify.py:_reference_draws`, NEVER from `optimizer_v8.py`!):
1. **Exact Algorithm in C (`gcc -O3 -march=native -shared -fPIC`)**:
   - Compiles once on demand (with file-lock / atomic rename into a temp/cache directory keyed by SHA-256 of the C source so concurrent Slurm workers NEVER race on `.so` compilation!). Falls back cleanly to pure-Python `solve_robust_pareto_batch` if `gcc` is unavailable (e.g. Windows).
   - For each draw `s = 0..S-1`:
     1. Collect eligible in-box points (`p >= c, x < 1, y < 1`), sort by `(x asc, y desc, p desc)`.
     2. Compute feasible lower bound `best` from 4 exact feasible witnesses: (i) best singleton, (ii) baseline optimal front `witness_ids` filtered to currently eligible & strict antichain, (iii) ordinary union envelope antichain, (iv) high-`p` (`p >= 0.90`) greedy antichain.
     3. Branch-and-bound filter using exact union lost area `lost <= hv - best + 1e-12 * max(1, hv)` -> active subset `act[1..ma]`.
     4. **Exact `O(ma^2 \log ma)` Forward DP via Monotone Convex-Hull Trick (CHT)**:
        - For each `j = 1..ma`:
          - Collect all valid predecessors `i < j` with `D[i, j] > -inf`, `act[i].x < act[j].x`, `act[i].y > act[j].y`. Each defines a line $L_t(w) = a_t w + b_t$ with $a_t = (y_i - y_j)(p_j - c)/\beta + (1 - y_i)\max(p_i, p_j)$ and $b_t = D[i, j]$.
          - Sort lines by `(a_t asc, b_t desc)` (deduplicating equal slopes by keeping max `b_t`), build the upper convex hull stack in `O(n_pred)` (careful with collinear/near-parallel lines: use `(b2 - b1)*(a1 - a3) >= (b3 - b1)*(a1 - a2)` or exact intersection comparison with `1e-15` safety, or exact fallback to direct scan when `n_pred <= 16`!).
          - Sweep `k = j+1 .. ma+1` (where `w = act[k].x - act[j].x` is **strictly nondecreasing** in `k`!) with a single monotone hull pointer `ptr` in `O(ma)`!
        - `out[s] = max(best, max_{j=1..ma} D[j, ma+1])`.
2. **Pass `witness_ids = sol.indices`** in `stageA0_verify.py:_save_snapshots` / `_read_snapshot` (backward compatible with existing snapshots by computing `solve_robust_pareto_all_deletions(s.f, s.p).indices` on the fly once per snapshot if `witness_ids` is absent from `.npz`!).
3. **Mandatory Verification**:
   - In `test_rpr_hetkg_v8.py`: test the C Monotone-CHT solver (when `gcc` available; plus test the exact same Python reference CHT or fallback on Windows!) on random, tied-x, collinear-line, dominated-safe, empty, singleton, and 100-site fixtures -> **`max_err <= 1e-12`** against `solve_robust_pareto_batch`!

---

## 5. Mandatory Verification & Report
1. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings**!
2. Run all 6 local single-threaded `stageA0_verify.py --stage profile` benchmarks (`B=300` and `B=800` for `ED`, `MG`, `RZ`, `seed=100`) and verify Pass-4 -> Pass-5 wall-time reduction, zero nonconverged fits, zero cache rebuilds, zero fallbacks, and zero false prunes!
3. Verify **`0/20` protected directories** modified (`git diff --stat HEAD` empty across all 20 dirs).
4. Write concise quantitative report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass5_report.md`.

Reply in English. Be exact, fair, and zero-cheating.
