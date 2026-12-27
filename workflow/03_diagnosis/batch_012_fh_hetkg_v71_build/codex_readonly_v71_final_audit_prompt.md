# Independent Final Pre-Pilot Verification Audit — FH-HetKG v7.1 (Cycle 2 Closure)

You are running an independent, fresh **READ-ONLY** forensic audit of `FH-HetKG v7.1` in `e:\从Dell移动到X1\科研同行\谭真\OR投稿` after Cycle-2 repairs to `s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py` and `s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py`.

You MUST NOT modify any file, export bundles, commit/push, or launch HPC jobs. Output your complete audit report in English as your final response.

## Audit Scope

1. **Closure of the 3 Remaining Cycle-1 P0s (`02_codex_audit_verify.md` §2)** — test BOTH the exact Cycle-1 failure witnesses AND fresh independent adversarial perturbations:
   - **`P0-08` (Scaled positive-reward stopping when `log_shift != 0`)**:
     - Test `d[0]=[1.07,.35], d[1]=.0001, d[2]=0, m=-1.75` AND `[1.08,.35]`, `[1.7,.35]` (with supported variances so `log_shift < -27`), plus fresh perturbations (`h=2, 4, 8`), across `stopping_plan`, `stopping_values`, and `first_sign_plan`.
     - Test overflow-risk rows (`log_area - log_shift > 700`, e.g., `area = O(1)` and ultra-tiny `fac ~ 1e-310`) to ensure no `NaN`/`inf` and exact stopping decisions.
   - **`P0-10` (Cancellation-free paid area increments)**:
     - Test all 3 Cycle-1 witnesses (`old[1]=9e-5`; `old[1]=0.0, f2=0.77`; `old[1]=.01`) at `h = H = 1, 2, 8` across `commit`, `stopping`, and `first_sign`.
     - Independently verify `_objective_logs` (both unconditional `gains`/`steps` and 4-branch `signed` `levels`/`steps`) against independent numerical quadrature on multi-point Pareto fronts (`len(front) >= 3`, admitted `pos >= 0` AND dominated `pos == -1`, single-objective zero variance, close `curr - prev < 1e-4 * curr` step intervals).
     - Verify `_screen` paid-site ranking has no cancellation artifact near `pi >= 1 - beta` and preserves existing `_paid_gains` / `FiniteTables.detail` API contracts.
   - **`P0-12` (Subnormal paid roots & exact tie-breaking)**:
     - Test `h = H = 2` (`new[0] = [[1.3822, .15], [1.3825, .15]]`) and `h = H = 1, 2, 3, 8` (`new[0] = [[1.376, .15], [1.377, .15]]`) across `commit`, `stopping`, `first_sign`, and `stopping_values`.
     - Test fresh perturbations: deep underflow (`log_G ~ -5000`), paid job with small positive subnormal gain competing against openings, ordinary-scale exact static ties (`deletion[ids, H-1] + units[ids, 1]`), and close non-ties (`~1e-14` relative gap) verifying ties break by exact deletion loss while genuine strict improvements are NOT merged into ties!

2. **Non-Regression & Build Integrity**:
   - Run the full independent `pytest` suite (`PYTHONPATH=s_hetmoo_2026 pytest s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -v`) and verify 0 failures and 0 warnings.
   - Re-verify representative probes from the 11 previously closed P0s (`P0-01`..`P0-07`, `P0-09`, `P0-11`, `P0-13`, `P0-14`) and `P1-02`/`P1-03` to confirm zero regressions.
   - Verify `git diff --stat HEAD` is empty (`0/16` protected directories touched), `55/55` frozen dependency hashes match, `0` confirmation seeds (`300..319`) executed, and recompute `V71_SOURCE_SHA256` independently (compare to `3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134`).
   - Note explicitly on the Cycle-2 single-seed `s=100` trajectory difference reported in `codex_v71_cycle2_repair_report.md`: verify whether the tie-breaking change at ordinary scale (`_plan` lines 1575–1586) is mathematically sound (exact static-tie preservation rather than a bug) — empirical multi-seed performance belongs to the 5-seed Phase-1 identification panel (`seeds 100..104`), NOT single-seed `s=100`.

## Required Final Structured Summary Table

End your report with:
- **VERDICT**: `PASS` or `NEEDS_FIX`
- **P0 Count**: exact count and IDs (0 if PASS)
- **P1 Count**: exact count and IDs (excluding out-of-scope historical v7 `P1-01`)
- **P2 Count**: exact count
- **V71_SOURCE_SHA256**: exact verified hex digest
- **Phase-1 dispatch**: `CLEARED` (if P0 == 0) or `HOLD`
