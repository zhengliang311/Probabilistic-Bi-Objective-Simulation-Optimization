# Independent Read-Only Tier-L Re-Audit Sign-Off — `batch_018`

You are performing a focused **`read-only` re-audit** of `s_hetmoo_2026/s_hetmoo_scap/` after Cycle-1 fixes targeting the 8 P0s and 7 P1s from `workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/02_codex_audit.md`.

Permitted files to inspect (read-only):
- `workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/02_codex_audit.md`
- `s_hetmoo_2026/s_hetmoo_scap/__init__.py`
- `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py`
- `s_hetmoo_2026/s_hetmoo_scap/variance_event.py`
- `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py`
- `s_hetmoo_2026/s_hetmoo_scap/runner.py`
- `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`

Verify point-by-point:
1. Are ALL 8 P0s (`P0-1`..`P0-8`) and ALL 7 P1s (`P1-1`..`P1-7`) cleanly resolved in code AND covered by non-trivial regression tests?
2. Did any of the Cycle-1 fixes inadvertently introduce a NEW P0 defect (especially check: (a) `BlackBoxProblem` wrapper completeness, (b) `NoCrossSiteVar` zero-leakage through `Event` AND `Plan`, (c) `Plan.compare` exact incumbent preservation, (d) deterministic-channel revocation & `ZeroRep` ED handling, (e) active-subspace kernel menu in `MeanModel` vs `Raw` ablation & `MeanModel.fit` refresh/border safety, (f) 21-node conditional Hermite quadrature accuracy & finite-rank Matérn-5/2 smooth basis, (g) `gd_feas` on complete feasible set)?
3. Check total core LOC (`<= 1,100`) and verify zero unauthorized file edits.

Output a crisp verdict table (`P0-1..P0-8`, `P1-1..P1-7`, any NEW P0/P1) and clear final decision: `PASS` (`P0 = 0`, authorize Stage 2 Slurm pilot) or `FAIL` (`P0 > 0`).
