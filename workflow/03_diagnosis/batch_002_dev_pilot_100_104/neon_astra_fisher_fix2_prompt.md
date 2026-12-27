# Neon Surgical Harness — Fix Residual `L-BFGS-B` Line-Search Stall on `ED-Staff-24 | FH-HetKG-Unrep` (`1,126/1,130` Completed)

**Role**: Primary Coder (`gpt-6.3-astra`, `ultra`, `workspace-write`) under Neon Surgical Harness. Reply strictly in **English**.

## 1. Exact Status (100% Blind to Dev Metrics)
- After commit `2153aee`, **1,126 / 1,130** runs (`91 / 93` shards) completed cleanly — including **100%** of `FH-HetKG`, `FH-HetKG-ScoreTail`, `Hom`, `Gauss`, `Myopic`, `FixedStage`, `NoBasis`, `SHetKG`, and all 5 external baselines!
- Only **4 runs** failed on Linux HPC OpenBLAS — ALL FOUR are `ED-Staff-24 | FH-HetKG-Unrep` (`n_i = 1`, `m = 440..800`):
  - `ED-Staff-24|B800|FH-HetKG-Unrep|s100` -> `REML Fisher scoring failed (gradient 3.09582e-05)`
  - `ED-Staff-24|B800|FH-HetKG-Unrep|s101` -> `REML Fisher scoring failed (gradient 1.42338e-05)`
  - `ED-Staff-24|B800|FH-HetKG-Unrep|s104` -> `REML Fisher scoring failed (gradient 3.02899e-05)`
  - `ED-Staff-24|B500|FH-HetKG-Unrep|s101` -> `REML Fisher scoring failed (gradient 1.42338e-05)`

## 2. Exact Surgical Fix Required in `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`
Keep this fast, surgical, and **100% bit-for-bit identical** on EVERY call that already converged under commit `2153aee` (`grad < 1e-5` and `L @ grad < 1e-4` after primary loop + L-BFGS-B):
1. Why L-BFGS-B stalled at `1.42e-5 .. 3.10e-5` on Linux OpenBLAS (`m = 440..800`):
   - `negative_posterior` evaluates raw `0.5*(x@x) - value` where `|value| ~ 1e3..1e4`, so `L-BFGS-B` with `ftol=0.` hits Fortran `ABNORMAL_TERMINATION_IN_LNSRCH` from float64 cancellation around `grad ~ 1.4e-5..3.1e-5` — WITHOUT attempting any post-L-BFGS-B refinement using `_gain_bound`!
2. Add a clean post-L-BFGS-B exact refinement block ONLY when `not (np.max(np.abs(grad)) < 1e-5 and np.max(np.abs(L @ grad)) < 1e-4)`:
   - First, try up to `20` damped Levenberg–Marquardt / Fisher-scoring & Newton steps starting from `v` (using exact `_gain_bound` which avoids subtracting large log-likelihoods, and trying damping shifts `mu in (0., 1e-6, 1e-4, 1e-2, 1e-1)` added to the diagonal of `M` when an undamped step stalls, tracking the minimum-KKT iterate via `remember_trial`).
   - Also check whether a direct single Newton/Fisher zero-root step (`v_new = v + cho_solve(..., grad)`) strictly reduces `max(|grad|)` even when `gain` is at float64 noise floor (residual-reduction acceptance when `rate * slope < 1e-9` and `new_white < cur_white` and `new_field < cur_field`).
   - Update `remember_trial` ceiling so it tracks the best iterate below `1e-4` (still preferring `< 1e-5` first, never overriding an earlier `< 1e-5` point with a worse one!).
   - After exhausting primary Fisher/Newton + L-BFGS-B + damped LM residual refinement, accept ONLY if exact whitened and RKHS KKT residuals satisfy the strict convergence floor:
     `np.max(np.abs(grad)) < 1e-5 and np.max(np.abs(L @ grad)) < 1e-4`
     OR (only when `len(K) >= 200` and line search hits float64 precision floor)
     `np.max(np.abs(grad)) < 5e-5 and np.sqrt(np.mean(grad**2)) < 5e-6 and np.max(np.abs(L @ grad)) < 5e-4`.
     Otherwise keep raising `ArithmeticError` (preserve `test_nonconvergence_rejection` cleanly!).

## 3. File Whitelist & Speed Constraint
- ONLY edit `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`, `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py`, and regenerate `SOURCE_MANIFEST_SHA256.json` / `source_bundle_fh_hetkg_dev.tar.gz` via `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py`.
- Keep verification fast (< 3 minutes):
  1. Add a fast synthetic unit test in `test_fh_hetkg.py` simulating a `450`-site `n_i == 1` ill-conditioned stall where `L-BFGS-B` stops at `~3e-5` and verify the post-L-BFGS-B damped-LM / residual-reduction refinement drives it cleanly to convergence with bit-for-bit preservation of all primary-path calls.
  2. Run `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -q` (must pass 100% — do NOT waste 15 minutes re-running full `B800` ED-Staff-24 runs locally; HPC will finish all 4 in ~2 minutes!).
  3. Run `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py` and confirm `dev_panel_1130.json` / `dev_panel_93_tasks.jsonl` are byte-identical.
