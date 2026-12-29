# Independent Read-Only Re-Audit (P0-Clearance Confirmation) — Round 16: `RPR-HetKG` (`s_hetmoo_v8/`)

You are an independent `read-only` forensic auditor (`gpt-6.3-astra @ ultra`). Your sole job is to verify whether ALL 4 P0 defects (`P0-1..P0-4`) and 3 accepted P1 findings (`P1-1, P1-2, P1-4`) from `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit.md` have been completely resolved without introducing any new P0 defect or protected-tree drift.

## Checklist
1. Read `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit.md` and `codex_v8_p0_fix_report.md`.
2. Independently verify each of the 4 P0 fixes and 3 P1 fixes in source code AND reproduce every original counterexample directly via `python -B -c`:
   - `P0-1`: `pareto_dp_v8.py` strict `y` ordering on `f=[[0.10,0.10],[0.50,0.30-0.20],[0.08,0.09]], p=[0.80,0.80,0.98]` (`d_2 == 0.432`, witness `[0,1]`).
   - `P0-2`: `surrogate_v8.py` reflected far-tail variance & separated log-score clipping on row 6331 (`m=-39.3540847021, v=19.9174163525 -> rho_1 ≈ 0.41538925`) AND `a=(8.6, 9.2), v=(9, 16)` (Opening 2 wins under both SECTP and Crossing G, AND `rho_ub >= rho_exact` across `|a| in [0, 25]`).
   - `P0-3`: `analytic_switch_v8.py` exact tail hinge on nonempty front (`(0.8,0.8), p=0.9` vs two `(0.2,0.2), p=0.5, rho=(0.07,0.075)` -> Opening 2 wins under BOTH switch & scalar, `prune=True/False`) AND `bvnorm_cdf_exact(-9, 0, 1) ≈ 1.1285884e-19`.
   - `P0-4`: `stageA0_verify.py` signed denominator identification on alternating `±1e-4` zero-mean noise -> `identified=False`, `decision="unidentified"`, AND genuine positive control still vetoes.
   - `P1-1`: `restriction_bound` >= full-DP omitted gain (`0.006196`) on the audit counterexample.
   - `P1-2`: `parent_equivalence` checks both discrete identity AND numerical equivalence (`<= 1e-9`) on BOTH opening and repeat scores.
   - `P1-4`: degenerate empty-front tie (`p=0.4, rho=0`) selects an unvisited opening (`site_id >= n_paid`), not paid site 0.
3. Verify `git diff --stat HEAD` is empty across all 20 protected directories, all 5 live arms remain 100% pure Python/NumPy/SciPy, and dev-only seed isolation (`100..104`) remains intact.
4. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` and confirm 100% PASS with 0 warnings.

Output a crisp English verdict: **`PASS (P0 = 0)`** or **`BLOCKED (P0 = N)`**, with exact verified evidence for every item.
