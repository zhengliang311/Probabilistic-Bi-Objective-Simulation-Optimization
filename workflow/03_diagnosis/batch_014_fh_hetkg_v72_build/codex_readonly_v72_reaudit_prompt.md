# Independent Cycle-1 Re-Audit — FH-HetKG v7.2 (Pre-Pilot Verification)

You are running an independent, fresh **READ-ONLY** verification audit of `FH-HetKG v7.2` in `e:\从Dell移动到X1\科研同行\谭真\OR投稿` (base `HEAD = cbda16d`) after Cycle-1 repairs (`codex_v72_cycle1_repair_report.md` plus upper-reference alignment in `allocation_v7_2.py:report_utility` removing `& (x >= 0.) & (y >= 0.)` so negative normalized scenario draws match frozen `fh_chv_kg.py` verbatim).

You MUST NOT modify any file, export bundles, commit/push, or launch HPC jobs. Output your full English verification report as your final response.

## Audit Scope & Severity Discipline

Verify closure of ALL 7 findings from `02_codex_audit.md` plus zero regressions:
1. **`P0-01` (Physical Report Utility Canonical Equivalence)**:
   - Independently verify `report_utility` matches frozen `fh_chv_kg.py` across ALL `(-inf, 1)^2` points including negative coordinates (e.g., `(-0.1, 0.3)` -> `-2.31`), dominated feasible & infeasible insertions (`C = {(0.2, 0.3)}` vs `C U {(0.8, 0.9)}`), duplicate coordinates, permutation invariance, AND genuine tiny switches (`eps = 2**-48`).
   - Independently verify on a real `Het-RZDT2 B=800 s=100` Route R check (or short/milestone check) that fictitious zero-gain positive selections are eliminated (`0` false positives where a paid report dominates every scenario).
2. **`P0-02` (Paid-Site Terminal & Checkpoint Calendar Binding)**:
   - Mutate genuine worker records with unpaid recommendation coordinates, duplicate recommendation coordinates, and future/unpaid checkpoint recommendations; confirm validator rejects 100%.
3. **`P0-03` (OOS Physical Evaluation & Strict Feasibility Consistency)**:
   - Mutate genuine operational records with `oos_evals = 0`, `oos_final_evals = 0`, wrong `total_physical_evals`, and `oos_viol_probs` contradicting `n_feas_strict` / `n_oos_viol` / `oos_cvr_strict`; confirm BOTH `runner_v7_2.py` AND `analyze_v7_2_dev_on_hpc.py` reject 100%.
4. **`P1-01` (Balanced Antithetic Common Sobol Net Across Experts)**:
   - Independently verify coupled scenario generator at `L = 32, 64` has zero expert-conditional coordinate mean (`< 1e-13` under BOTH `G` and `T` across all Gaussian coordinates), preserves exact expert weights `w_G, w_T`, and preserves cross-site posterior feature coupling.
5. **`P1-02` (Incremental Copula Fitting Speed & Accuracy)**:
   - Independently verify incremental 39-grid + Fisher quadratic refinement matches full-history `minimize_scalar` to `< 1e-3` in `rho_c` and `< 1e-4` in total log-likelihood, maintains strict first-draw prequential causality, and runs 720 updates in `< 2 s`.
6. **`P2-01` & `P2-02` (Singular Crossing & Subnormal `RewardOnly`)**:
   - Verify exact singular `u = 1.125` deterministic-scale crossing returns `1.0` consistent with atoms, and never-switch `RewardOnly` at log-prob `-790` returns exact `0.0`.
7. **Build Integrity, `pytest -W error`, & Zero Protected-Dir Edits**:
   - Independently run `pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v` (100% PASS, 0 warnings).
   - Independently verify `git diff --stat HEAD` is empty (`0/18` protected dirs touched), `55/55` frozen deps match, `330/330` mechanism manifest unique items across 24 Slurm shards (`slurm_node001..slurm_node006`), `0` confirmation seeds (`300..319`) executed, and print exact verified `V72_SOURCE_SHA256`.

Classify findings strictly (`P0` = real decision-changing/integrity bug at practical scales; `P1` = material non-blocking issue; `P2` = minor / extreme `< 1e-100` float64 trivia).

## Required Final Structured Summary Table

End your report with:
- **VERDICT**: `PASS` or `NEEDS_FIX`
- **P0 Count**: exact count and IDs (`0` if PASS)
- **P1 Count**: exact count and IDs
- **P2 Count**: exact count and IDs
- **V72_SOURCE_SHA256**: exact verified hex digest
- **Phase-1 Mechanism Panel dispatch**: `CLEARED` (if P0 == 0) or `HOLD`
