# Round 15 Triage & Unanimous `direction_refuted` Strategic Fork Decision (`batch_015_v72_mech_pilot_100_104`)

- **Date**: 2026-12-28
- **Evaluated Code Commit**: `8251a68` (`V72_SOURCE_SHA256 = e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645`)
- **Reviewed Dossier Commit**: `8ff2332`
- **Web Reviewer**: ChatGPT Web `6.3 Astra Pro` (`max`, canonical reused thread `or-hetmoo-code-gpt`, `job_id = be0a86c755e54221`, 24m04s, `model_downgrade_suspected = false`)
- **Final Round-15 Verdict**: **`direction_refuted`** (`strategic_fork_required = true`, `blind_confirmation_authorized = false`)

---

## 1. Independent Local Verification by Neon (All 4 Reviewer Scripts Verified)

Neon independently executed all verification scripts in `attachments/FH_HetKG_R15_Checks_extracted/` against local repo `HEAD`:
1. **`ParentValueProbe.py` — VERIFIED**:
   - Confirmed counterexample to frozen `SHetKG` (`s_hetmoo_v2/voi_kg.py`) terminal selector `select_bayes_optimal_frontier`: with reference `(1,1)`, `A = (0.1, 0.1), p_A = 0.76` dominates `B = (0.2, 0.2), p_B = 1.0`, yet `U(A) = 0.0324` vs `U(B) = 0.6400`; pinned `SHetKG` keeps `A` (`proxy = 0.6156`).
   - Confirmed near-singular bivariate normal quadrature error `3.837e-5` in `s_hetmoo_v2/voi_kg.py` at `q=0, t=0.75, rho=0.99999` (`0.49856888` vs Owen/adaptive `0.49853051`).
   - Confirmed exact analytic threshold-correct report-switching expectation matching adaptive quadrature to `-2.08e-17` (`0.04533698133058414`).
2. **`Proof15.py` — VERIFIED**:
   - Confirmed all SymPy and rational identities (rank-1 repeat/append updates, threshold jump `0.075` and `-0.0375` limiting loss as `rho -> 0+` at `p = 0.75`).
   - Exhaustively verified all-deletions robust Pareto DP `d_r = max_{i<r<j} {D(i,j) + H(i,j)}` across **2,187 six-point archives, 13,122 deletion queries, and 75,087 paths** (`100% PASS`).
   - Confirmed Lean 4 kernel log (`lean.txt`: 6 finite payoff lemmas compiled with `hasErrors = false`).
3. **`Audit15.py` — VERIFIED**:
   - Reconstructed all 102 five-seed groups, 510 rows (330 new + 180 frozen), 198 paired contrasts, and 18 factorial contrasts with exact signed-rank tests, Holm corrections, and operational LOO deletions.
   - **Accepted Forensic Corrections to Round-15 Dossier**:
     - **Correction 1 (`_recourse` predicate)**: Verified in `analyze_v7_2_dev_on_hpc.py:349–357` that `_recourse` checks `n_admitted_zero_count == 0` (terminal zero admission), NOT kernel `fixed_fallback_count`. Thus `ED vs Commit` failed on CVR + LOO (`min LOO dU = -0.00308`), `ED vs OneDraw` failed on U + LOO (`-0.05374`), `MG vs Commit` failed on CVR + 1 zero-admission fallback (seed 100), and `MG vs OneDraw` **passed LOO utility** (`+0.00223`) and failed ONLY on seed 100's terminal zero-admission fallback. All 4 screens still fail, but the exact blockers are now corrected.
     - **Correction 2 (`RewardOnly` RZDT2 decomposition)**: On `Het-RZDT2 B=800`, recovering `s100` (`+0.40162`) contributes `99.4%` of the `+0.08079` mean HV gain over `SHetKG`; on `B=300`, `RewardOnly` loses slightly on all 3 seeds where `SHetKG` already found both islands (`-0.017, -0.005, -0.017`). Thus the gain is specifically **catastrophic-miss prevention**, not uniformly better frontier refinement.
     - **Correction 3 (Empty-report structural impossibility)**: Even at infinite scenario resolution `L -> inf`, a bounded per-draw likelihood ratio (e.g., `p=0.1, M=1.5, h=8 -> max odds 2.848 < 3`) yields exact zero switching value whenever `C` is empty.
     - **Correction 4 (24D pool & ED deterministic cost)**: `v7.2` already includes oblique, spectral, crossover, and multiscale proposals (not literally single-ray), and `ED` Obj-1 includes `0.15 * sum |x_{h+1} - x_h|` (piecewise affine, so rejecting globally affine fits can be valid); compact telemetry aggregates `fixed_fallback_count = 69` across responses/banks and does not isolate Obj-1 as sole cause.
     - **Correction 5 (`SHetKG` 17-cell record & runtime math)**: `SHetKG` strictly beats all 5 external baselines in `13/17` cells on HV, `10/17` on $U_\beta$, `11/17` on CVR, and `7/17` on all three simultaneously (narrowly trailing BoTorch on `ED-800` HV/U, MORBO-c on `MG-300` U, and BoTorch on `Homo-Null` U). Rank-1 Woodbury caching alone cannot promise 5–8× end-to-end speedup without full-pipeline profiling first (`ParentCacheProbe.py`: `68.6 -> 14.3 ms` repeat, `70.7 -> 16.0 ms` append, `1.80e-12` max error at `m=720`, plus `1.16e-5` legacy jitter discrepancy).

---

## 2. Unanimous Three-Way Disposition (`Neon` + `6.3 Astra Pro` + `510/510 Empirical Evidence`)

1. **RETIRE Standalone `FH-HetKG` (`v3–v7.2`) Operational Flagship (`direction_refuted`)**:
   - Pre-registered Stop Rule triggered cleanly: neither `Route R` nor `Route S` closed both operational deficits while protecting `Het-RZDT2`, all 4 operational recourse screens failed, and operational adaptive within-site stopping is **retired** as a manuscript headline claim.
   - **REJECT Path B (`v7.3` patch)**: No theoretical or empirical basis for another patch cycle on the failed count-grid / Snell-recourse chassis.
   - **DO NOT** run `build_v7_2_synth_pilot.py`, `build_v7_2_dev_pilot.py`, or blind confirmation `seeds 300..319` (`0` runs executed).
2. **ACTIVATE Path C (Formal `direction_refuted` + `--strategic-fork` Pause for User Sign-Off)** with **3 Concrete Options**:
   - **Option 1 (Recommended — New Bounded Research Charter: Path A, *"The Value of Replacing a Risky Pareto Recommendation"*)**:
     - Retire standalone `FH-HetKG v3–v7.2`; start from our own frozen `SHetKG` (`s_hetmoo_v2`) operational backbone (isolated new sibling package, 0 edits to frozen dirs) and graft ONLY 3 theorem-backed components:
       1. **Theorem 1**: 1D chance-crossing compression + prequential two-expert aggregation (`G/T`, exact $\log 2$ predictive regret).
       2. **Theorem 2**: Exact All-Deletions Robust Pareto Optimization (`d_r = max_{i<r<j} {D(i,j) + H(i,j)}` in $O(m^2 \log m)$ time, fixing the verified `0.0324` vs `0.6400` suboptimality of `SHetKG`'s legacy selector).
       3. **Theorem 3**: Threshold-Correct Analytic Report-Switching Valuation $I_{jb}$ with indicator jump term $J_R T(c)$ and certified pruning bound (eliminating `L=32` scenario variance and empty-report zero-support collapse; receding single-draw execution with no Snell-stopping claim).
     - Strict 2-stage discipline: **Stage A0** (exact cache equivalence + profiling against `< 100 s` target + exhaustive DP/jump/switch tests + frozen-state generator & common-reference regret checks) MUST pass before running **Stage A1** (only **130 runs**: 4-arm 2×2 factorial `{SECTP, Crossing} × {ScalarControl, AnalyticSwitch}` across 6 cells + `A11-Commit` execution control on `ED/MG B=800`). Single prespecified flagship **`A11`** with hard unrounded survival thresholds (`ED-800 HV > 0.617603, U > 0.258328, CVR < 0.150794`; `MG-800 HV > 0.017144, U > 0.011413, CVR < 0.040`; `RZDT2 5/5` both islands `>= 0.98 / >= 0.99, CVR = 0`; pooled `B=800 < 100 s`). If `A11` fails, stop cleanly without retrospective arm promotion.
   - **Option 2 (Failure-Boundary & Mechanism Study on Existing Frozen Evidence)**:
     - Zero new optimization architectures; synthesize the verified mathematical counterexamples (bounded-LR empty-front impossibility, forced-eligibility `-0.0375` discontinuity, parent frontier suboptimality, inner-model vs replanned Snell dominance breakdown) and the controlled 330-run factorial evidence into an honest failure-boundary / methodological critique paper (withdrawing operational-superiority claims).
   - **Option 3 (Archive & Stop)**:
     - Freeze all results, close the Code Loop via `loop_controller.py stop`, and halt compute allocation.
