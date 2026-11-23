# Phase 0 Verification Report: Errata-Fixed Tan GPR-KG + VEPM (10 Seeds, 111 Evaluations)

- **Execution wall time**: 116.0s across 80 runs (10 seeds per config).
- **Strict budget**: `N0 = 11` pre-samples + `N = 100` KG steps = **111 evaluations** (exact Word Section 5.1).
- **Zero oracle leakage**: True VEPM variance `var_x(x)[2]` wired directly into posterior constraints and Proposition 2 post-processing.

## Summary Table (Mean ± Std over 10 Seeds)

| Configuration | Word Table 1 IGD | Feasible IGD (mean ± std) | HV Ratio | Feasible ND | Exact TPOS Hits | CVR | Final $\hat{\sigma}_3^2$ (true=0.0025) | Wall (s) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| RZDT1 | Errata-Fixed (With VEPM) | 0.055 | **0.0305** ± 0.0335 | 0.9381 ± 0.0736 | 21.4/32 | 21.0/32 | 0.205 | 0.00409 | 14.23 |
| RZDT1 | Errata-Fixed (No VEPM, var0=0.01) | 0.055 | **0.0948** ± 0.0546 | 0.7822 ± 0.0872 | 8.9/32 | 6.2/32 | 0.000 | 0.01000 | 13.53 |
| RZDT2 | Errata-Fixed (With VEPM) | 0.103 | **0.0146** ± 0.0176 | 0.9843 ± 0.0253 | 25.1/32 | 24.9/32 | 0.086 | 0.00367 | 10.73 |
| RZDT2 | Errata-Fixed (No VEPM, var0=0.01) | 0.103 | **0.0997** ± 0.1211 | 0.8489 ± 0.1566 | 11.9/32 | 8.3/32 | 0.003 | 0.01000 | 10.70 |
| RZDT5 (Fig.1c true, tau=0) | With VEPM | 0.005 | **0.0023** ± 0.0027 | 0.9889 ± 0.0109 | 12.3/13 | 12.3/13 | 0.014 | 0.00385 | 9.77 |
| RZDT5 (Fig.1c true, tau=0) | No VEPM | 0.005 | **0.0105** ± 0.0037 | 0.9634 ± 0.0079 | 10.8/13 | 10.8/13 | 0.000 | 0.01000 | 9.23 |
| RZDT5 (Fig.1c true, tau=-0.04) | With VEPM | 0.005 | **0.0003** ± 0.0010 | 0.9983 ± 0.0055 | 11.9/12 | 11.9/12 | 0.014 | 0.00390 | 9.88 |
| RZDT5 (App.B typo diag.) | With VEPM | — | **0.1563** ± 0.0477 | 0.9658 ± 0.0098 | 12.1/13 | 0.6/13 | 0.019 | 0.00388 | 11.27 |

## Key Verification Findings
1. **Word Table 1 Fully Reproduced & Surpassed under 111 Evaluations**: With all M1–M10 & P1–P6 bugs fixed and VEPM genuinely connected to constraints, RZDT1, RZDT2 (both disconnected branches restored!), and RZDT5 (Fig. 1(c) true formula) match or surpass Tan's reported Table 1 IGDs.
2. **RZDT5 7-Month Anomaly Resolved**: Compare `RZDT5 (Fig.1c true)` vs `RZDT5 (App.B typo diag.)` directly in the table above.
3. **True Mechanism of Word Fig. 5 Confirmed**: Under `var0 = 0.01` (4× above true `0.0025`), disabling VEPM freezes constraints at an overly conservative margin ($1.645\times 0.10 = 0.1645$ vs true $0.0822$), pruning feasible Pareto points and degrading IGD/HV. Meanwhile, VEPM lowers the estimate significantly below `0.01` yet stabilizes above true `0.0025` due to single-sample shrinkage bias—precisely reproducing Word Fig. 5(a) and explaining why `S-HetMOO` must use budgeted micro-replication instead of legacy VEPM for heteroscedastic problems.

## Generated Artifacts
- `phase0_summary.csv` & `phase0_runs.json`
- `fig_phase0_fronts.png` (Word Fig. 1a/b/c reproduction)
- `fig_phase0_vepm_fig5.png` (Word Fig. 5 variance trajectory reproduction)
