# Neon Surgical Harness — Fix Pure Numerical Convergence Crash in `joint_hetgp.py:laplace_variance`

**Role**: Primary Coder (`gpt-6.3-astra`, `ultra`, `workspace-write`) under Neon Surgical Harness. Reply strictly in **English**.

## 1. Exact Problem Observed on Stage-2 Dev Pilot (`1,130` runs)
- `1,070 / 1,130` runs completed cleanly (including 100% of all 5 external baselines, 100% of `SHetKG`, and 100% of `FH-HetKG-Hom`).
- All `60` failures across `18` shards had the exact same single numerical exception in `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py:laplace_variance`:
  `ArithmeticError: REML Fisher scoring failed (gradient 5.3453e-07 .. 3.25623e-05)`.
- Representative failing items (dev seeds `100..104`):
  - `ED-Staff-24|B800|FH-HetKG-Unrep|s100` (`gradient 5.3453e-07` — note `grad < 1e-6` ALREADY held!)
  - `ED-Staff-24|B800|FH-HetKG-Unrep|s101` (`gradient 3.25623e-05`)
  - `Het-RZDT2|B800|FH-HetKG|s103` (`gradient 2.01346e-06`)
  - `Het-RZDT2|B800|FH-HetKG|s102` (`gradient 1.00752e-06`)

## 2. Root-Cause Diagnosis to Confirm & Fix Cleanly
Inspect `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py` (`laplace_variance`, lines 139–193) and reproduce at least two of the failing runs above (`Het-RZDT2|B800|FH-HetKG|s102` or `s103`, and `ED-Staff-24|B500|FH-HetKG-Unrep|s101` — do NOT print or inspect comparative dev scores against baselines; inspect ONLY the `laplace_variance` failure diagnostics!):
1. **No Fisher fallback when Newton line-search stalls**: When `iteration >= 1`, the code tries the observed-Hessian Newton direction (`observed`). If the line search exhausts `rate <= eps` (e.g., due to near-singularity or floating-point floor near the optimum), `else: break` immediately jumps to `raise ArithmeticError` without falling back to the strictly-SPD expected Fisher scoring step (`_curvature_factor(L, information)`) or whitened `L-BFGS-B` polish!
2. **Ill-conditioned `g - alpha` check at large `m`**: `alpha = solve_triangular(L, v, trans=1)` amplifies `1e-12` whitened rounding errors by `cond(L) ~ 1e5` when `K` has tiny eigenvalues (`1e-10 * tau2`) at `m = 400..800`. That caused `ED-Staff-24|B800|FH-HetKG-Unrep|s100` to fail even with `max(|L.T @ g - v|) = 5.345e-7 < 1e-6`! Note also that in `VarianceGP` (`_log_var`), verify whether `alpha` vs `L^{-1} k` has any instability when `cond(L)` is large, while preserving **bit-for-bit identical output** on all already-converged calls!

## 3. Strict Mathematical & Bit-For-Bit Preservation Requirements
1. **DO NOT change the model, prior, objective, hyperparameters, acquisition function, or any protected file.**
2. **Preserve exact bit-for-bit behavior on every call that ALREADY converges via the existing primary path**:
   - Keep the exact primary loop first; when `np.max(np.abs(grad)) < 1e-6`, `np.max(np.abs(g - alpha)) < 1e-5`, and `np.max(np.abs(L @ grad)) < 1e-5`, return immediately as before.
   - ONLY when the Newton step fails line search (or fails to give positive ascent slope), fall back in that iteration to the strictly-SPD **expected Fisher scoring** step (`_curvature_factor(L, information)`), and if the 100-iteration Fisher/Newton loop still has not met the strict check, run a whitened-coordinate `L-BFGS-B` polish maximizing the exact same penalized REML objective `ll(eta0 + L @ v) - 0.5 * (v @ v)` (using exact analytic gradient `L.T @ g - v`).
   - After Fisher/Newton + L-BFGS-B polish, accept the stationary point cleanly whenever the exact well-conditioned whitened & RKHS KKT residuals are converged (`np.max(np.abs(grad)) < 1e-5` and `np.max(np.abs(L @ grad)) < 1e-4`, or `< 1e-6` / `< 1e-5` when achievable), using `alpha = g` (or exact `solve_triangular(L, v, trans=1)` if `np.max(np.abs(g - alpha)) < 1e-5` — note that at exact stationarity $L^\top g = v \iff \alpha = g$ identically, and `alpha = g` avoids `1e5` condition-number blowup in `_log_var` when `L` is nearly singular!). Verify carefully that `test_joint_reml_mode_evidence_and_covariance` (which checks `max(|g - K^{-1}(eta - eta0)|) < 1e-5`, `max(|L.T @ g - v|) < 1e-6`, exact evidence to `1e-9`, and exact `predict_log_var` to `1e-9`) still passes with zero relaxation!
   - If the whitened gradient STILL exceeds `1e-4` after Newton + Fisher + L-BFGS-B, keep raising `ArithmeticError` (never silently return a non-converged mode!).

## 4. File Whitelist (Strict)
You may ONLY edit:
- `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`
- `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py`
- Regenerate `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/SOURCE_MANIFEST_SHA256.json` and `source_bundle_fh_hetkg_dev.tar.gz` by running `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py`.

**ZERO edits** to `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `tail_gp.py`, `fh_chv_kg.py`, `optimizer_v3.py`, `runner_v3.py`, `analyze_dev_on_hpc.py`, or `dev_panel_1130.json`!

## 5. Required Verification Before Returning
1. Add a focused regression test in `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py` covering an ill-conditioned large-$m$ `laplace_variance` solve (and Newton-stall Fisher/L-BFGS fallback), verifying finite evidence, SPD curvature, and converged whitened & RKHS KKT gradients.
2. Directly run the exact previously failing seeds locally (e.g., `Het-RZDT2|B800|FH-HetKG|s102`, `ED-Staff-24|B500|FH-HetKG-Unrep|s101`, `ED-Staff-24|B800|FH-HetKG-Unrep|s100`) and confirm all 3 finish cleanly with `total_evals == budget` and zero `ArithmeticError` (report only convergence status & wall time, no metric tuning).
3. Run `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -q` and confirm **100% PASS**.
4. Run `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py` and confirm `dev_panel_1130.json` and `dev_panel_93_tasks.jsonl` are unchanged (`git diff` only touches `joint_hetgp.py`, `test_fh_hetkg.py`, and `SOURCE_MANIFEST_SHA256.json`).
5. Report exact root cause found on the failing seeds, exact diff summary, test results, and runtime.
