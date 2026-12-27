# Independent Pre-Pilot Forensic Code & Math Audit — FH-HetKG v7.2

You are running an independent, fresh **READ-ONLY** forensic audit of the newly built `FH-HetKG v7.2` package (`s_hetmoo_2026/s_hetmoo_v7_2/` and `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/`) in `e:\从Dell移动到X1\科研同行\谭真\OR投稿` (base `HEAD = cbda16d`).

You MUST NOT edit any file, export bundles, commit/push, or launch HPC jobs. Output your full English audit report as your final response.

## Audit Scope & Severity Discipline

Classify findings strictly into:
- **P0 (Blocking — must fix before 330-run Slurm Mechanism Panel)**: real mathematical bugs, causality/data-leakage/oracle/cheating errors, broken coupling or wrong gradients/integrals at practical scales, broken zero-illusion martingale / Dinkelbach optimality / copula marginals / accounting validators, protected-directory edits, or test failures/warnings.
- **P1 (Material non-blocking or important design/stability flaw)**: e.g., high scenario-sampling variance (`L=32` vs `L=64` root flips if caused by unnecessary Monte Carlo noise rather than genuine close ties), significant avoidable runtime bottlenecks, or edge-case numerical gaps.
- **P2 (Minor / cosmetic / ultra-extreme synthetic float64 trivia `< 1e-100` or `2**-44` contrived gaps)**: log concisely without blocking pilot dispatch.

## Specific Checks Required

1. **Build Integrity & Anti-Cheating**:
   - Confirm `git diff --stat HEAD` is empty (`0/18` protected directories touched, including `s_hetmoo_v7_1/` and `cluster/fh_hetkg_v7_1_dev_20261227/`).
   - Confirm ZERO benchmark-name branching, ZERO hard-coded problem formulas/island coords/OOS leakage/replication caps/Tan precursors, and ZERO confirmation seeds (`300..319`) executed (verify seed guard rejects all 20).
   - Independently run `pytest -W error s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v` (with `PYTHONPATH=s_hetmoo_2026`, `PYTHONDONTWRITEBYTECODE=1`, single-threaded BLAS) and verify 0 failures, 0 warnings, and zero dependency on missing external fixtures.
   - Independently verify `V72_SOURCE_SHA256` matches `faacce700d17672723d4827c2e1f3d05cdda5bf9aed96bec0ed77d87963a6903`, `55/55` frozen dependencies match, and `build_v7_2_mech_pilot.py` generates exactly `330` unique dev runs (`6 cells x 11 arms x 5 seeds`) across 24 Slurm shards targeting ONLY `slurm_node001..slurm_node006`.

2. **1D Chance-Crossing Tail Model & Prequential Two-Expert Aggregation (`surrogate_v7_2.py`)**:
   - Independently verify `b = a / exp(kappa/2)` parameterization, normalized side densities (sum to 1), compressed vs raw likelihood equality, and exact Jacobian prior `p(b, kappa) = s * p_old(s*b, kappa)` value + analytical gradient vs finite differences.
   - Independently verify 1D scalar admission `pi_T` against nested `scipy.integrate.quad` across correlated, steep-tail, near-0.75, singular, and deterministic-`h` probes (confirming NO 3D quadrature or interior mixed refit remains).
   - Independently verify prequential two-expert weights: strict causality (future outcome never affects past forecast/weight), uses integrated predictable exceedance probability `p_{m,t}(I_t)` (NOT admission `pi_m`), exact telescoping bound `L_agg <= min(L_G, L_T) + log 2`, basis-switch weight continuity, and coherent shared latent model index across `pi`, pair failure probabilities `P(i,j both fail)`, count atoms, and coupled scenarios.
   - Independently verify cached incremental rank-1 precision updates match fresh Cholesky solves and trigger clean rebuild on PSD check failure; verify `_safe_quantile` emits zero warnings on extreme tails.

3. **Route R (Report-Switching KG + Dinkelbach Rate Pricing + Copula) & Route S (`allocation_v7_2.py`, `optimizer_v7_2.py`)**:
   - **Coupled scenarios (`L=32` vs `L=64`)**: Inspect how scenarios are drawn! Are objectives 0, 1 and constraint `(mu, h, b, kappa)` truly coupled across `C`, `D`, and all retained jobs `j` using shared posterior feature draws and shared latent model index `m in {G, T}`? Diagnose WHY `codex_v72_build_report.md` saw `8/15` root agreement between `L=32` and `L=64` (is it genuine near-ties, or unstratified / noisy sampling, or an independent-noise bug across sites?).
   - **Frozen report library & physical utility**: Verify `C`, `D` (deleting largest exclusive contributor of `C`), paid vs unopened action sets (`R_j(0)` NEVER contains an unpaid site!), exact physical utility `U_beta(S; ell)` matching `fh_chv_kg.py` (including exclusive deletion penalties and dominated-point handling), and exact zero-illusion martingale property (`0.0` gain when optimal report never switches).
   - **Dinkelbach fractional Snell solver**: Verify against exhaustive stopping-mask enumeration on small trees (`h = 2, 3`), verify 2-draw adaptive premium (`0.217741935...` vs `0.18`), stopping on ties, log-domain safety for zero-probability bins, deterministic tie-breaking, and LP dual bound consistency.
   - **4-symbol copula (`FH-HetKG-R-Joint` vs `FH-HetKG-R-Joint0`)**: Verify exact marginal sums, atomic boundary limits `a_l, b_l in {0, 1}`, strict first-draw prequential causality of `rho_c` fitting (no future leak, no episode-length weighting bias!), and `rho_c == 0.0` identity for `Joint0`.
   - **Route S (`FH-HetKG-S`) & 2x2 Factorial Integrity**: Verify all 4 factorial arms (`Control`, `PriceOnly`, `RewardOnly`, `R`) share the EXACT same surrogate, exact pre-polish joint screen, and 4 constraint bins; verify Route S single obj-2 sign `B_pm(u, t)` correlation `rho_t = v / (s_t * sqrt(v + nu))` matches independent quadrature, averages to unconditional `B(u, t)`, and uses no mark when `v_2 == 0`; verify `OneDraw` and `Commit` controls are faithful; verify per-row martingale mask and `Commit` exact tie-breaking.

4. **Runner & Analyzer Integrity (`runner_v7_2.py`, `analyze_v7_2_dev_on_hpc.py`)**:
   - Verify calendar-order accounting validator rejects mutated receipts, exact rational `Fraction` CVR mean is computed from raw `(n_oos_viol, n_rec)` without pooling denominators, and all 11 mechanism arms + 6 expansion arms match `ROADMAP.md` v7.2.

## Required Final Structured Summary Table

End your report with:
- **VERDICT**: `PASS` or `NEEDS_FIX`
- **P0 Count**: exact count and IDs (`0` if PASS)
- **P1 Count**: exact count and IDs
- **P2 Count**: exact count and IDs
- **V72_SOURCE_SHA256**: exact verified hex digest
- **Phase-1 Mechanism Panel dispatch**: `CLEARED` (if P0 == 0) or `HOLD`
