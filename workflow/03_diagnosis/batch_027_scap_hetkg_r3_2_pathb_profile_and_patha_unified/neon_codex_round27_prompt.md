# Neon Surgical Harness Prompt — Round 27: Protocol B (`ContQ` Descriptive Profile) + Protocol A (Untuned Parameter-Free `Path A` Falsification)

## 1. Mission & Hard Boundaries (ZERO Core Solver Edits, ZERO Slurm Jobs, Strict Predeclared Execution Only)
Execute the two pre-run registered protocols committed in:
`workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/01_round27_predeclared_protocols.md`

**HARD BOUNDARIES (MUST OBEY)**:
- **Allowed write directories ONLY**:
  - `workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_pathb_contq_profile/`
  - `workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/exp_patha_unified/`
- **FORBIDDEN edits**: DO NOT modify ANY file under `s_hetmoo_2026/`, `batch_001..batch_026`, `workflow/ROADMAP.md`, or `01_round27_predeclared_protocols.md`! In particular, `batch_026/exp_cont/part2_contq_results.json` MUST remain byte-for-byte untouched! `git diff --stat s_hetmoo_2026/` MUST remain empty.
- **ZERO tuning / ZERO candidate edits**:
  - Protocol B MUST run exact unchanged `ContQ_HalfHorizon` (`sources_contq()` from `batch_026/exp_cont/run_part2_contq.py`) asserting `total_loc == 1100` AND manifest SHA-256 `== "5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909"`.
  - Protocol A MUST run exact unchanged `Path A` (`sources()` from `batch_026/attachments/SCAP_Round26_Evidence_extracted/R26_PathA.py`) asserting `total_loc == 1100` AND manifest SHA-256 `== "9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328"`.
- **Environment**: `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `ProcessPoolExecutor(max_workers=5)`, dev seeds `100..104` ONLY, `0` Slurm jobs, `0` confirmation seeds `300..319`.

## 2. Protocol B Implementation & Deliverables (`exp_pathb_contq_profile/`)
1. Write `exp_pathb_contq_profile/run_pathb_profile.py` (clean, resumable, idempotent; saves after each completed run to `pathb_contq_profile_results.json`).
2. Before running trajectories:
   - Assert exact `ContQ_HalfHorizon` `total_loc == 1100` and manifest SHA-256 `== "5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909"`.
   - Verify matching Python/NumPy/SciPy platform against `batch_026/exp_cont/part2_contq_results.json` so the 10 already-scored `ED + RZDT2` rows can be cleanly joined in the summary (read-only!) without re-running them.
3. Execute ONLY the **45 incremental runs**:
   - `20` Full runs: cells `0 (Microgrid-800)`, `2 (Nonlin-500)`, `3 (Spectral-500)`, `4 (Null-800)` × `seeds 100..104`.
   - `15` `NoCross` runs: cells `0, 2, 3` × `seeds 100..104`.
   - `10` slope-preserving `NoSplit` runs: cells `2, 3` × `seeds 100..104`.
4. Per-row instrumentation (strictly read-only observer; must NOT alter RNG or solver behavior!):
   - Record environment dict, manifest SHA-256, deterministic `action_seq_sha256` (hash of executed `(tuple(x_int), r)` sequence), `cont_checked`, `cont_degen`, `cont_flips`, and on synthetic cells (`Nonlin`, `Spectral`, `Null`) exact 3-way coverage-loss decomposition `1 - H_S = (1 - H_D) + (H_D - H_E) + (H_E - H_S)` (where `H_D`, `H_E`, `H_S` are normalized by the problem's exact reference HV).
5. Write `exp_pathb_contq_profile/pathb_contq_profile_report.md` summarizing:
   - Complete 6-cell descriptive profile vs same-platform Windows `c64` (`batch_025/exp_dp_r2_refinement/dp4c_64anti_results.json`), explicitly stating Round 26 Gate A remains permanently `<= 5/6` (non-releasing);
   - Exact `D_X` (`MG`, `NL`, `SP`, and 3-cell pooled: mean, 5-seed vector, all 5 LOSO folds / `min_loso`, `ΔU = Δdiscovered - Δomission - Δcharge` on HD cells, and `0` off-site drift across all `NoCross` pair checks);
   - Exact `D_P` (`NL`, `SP`, and 2-cell pooled: mean, 5-seed vector including zero-split seeds, all 5 LOSO folds / `min_loso`, max single-seed share, total HD G-splits, and exact path-identity check on zero-split runs!).

## 3. Protocol A Implementation & Deliverables (`exp_patha_unified/`)
Run Protocol A AFTER Protocol B completes (sequentially, zero CPU contention!).
1. Write `exp_patha_unified/run_patha_falsification.py` (clean, resumable, idempotent; saves after each completed run to `patha_unified_results.json`).
2. Load `R26_PathA.py` verbatim (add its parent dir to `sys.path`, call `sources()` and `config()`). Before any trajectories, run and assert:
   - `total_loc == 1100` AND manifest SHA-256 `== "9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328"`;
   - Fixed-action `NoCross` invariance PASS (`7/7`);
   - Quick `B=46` `s100` smoke check verifying: exact budget conservation `== H` on every completion, supporting-plane anchor error `< 1e-12`, centered score `>= -1e-10`, and isolated `self.cont` RNG stream.
3. **STRICT SEQUENTIAL STOP-SCREEN (ZERO ROUNDING)**:
   - **Stage A1a (`ED-Staff-24 B=300`, `5` runs, `seeds 100..104`) — RUN FIRST**:
     - Record per-seed `U`, `HV`, `CVR`, `size`, `pos_hv`, `unique`, `repeat_calls`, `paid_first_actions`, `full_depth_hits`, `depth_calls`, `exact_count_ties`, `menu_prices`, `action_seq_sha256`, `wall_sec`.
     - Check unrounded: `ed_pass = (mean(u_cov) >= 0.17) and (pos_hv == 5)`.
     - **IF `not ed_pass`: STOP IMMEDIATELY!** Do NOT run `Het-RZDT2` or Stage A2! Set `stage_a1a_passed = False`, `stage_a1b_executed = False`, `stage_a2_executed = False`, write forensic report and exit cleanly!
   - **Stage A1b (`Het-RZDT2 B=300`, `5` runs, `seeds 100..104`) — RUN ONLY IF `ed_pass == True`**:
     - Record exact 3-way coverage-loss decomposition `1 - H_S = (1 - H_D) + (H_D - H_E) + (H_E - H_S)`, `HVr`, `Arch`, `U`, `CVR`, `dual`, `splits_G`, `paid_first_actions`, `full_depth_hits / depth_calls`, `exact_count_ties`, `unique`, `repeat_calls`, `origin_p`, `origin_n`.
     - Check unrounded: `rz_pass = (mean(hv_disp) >= 0.960) and (dual >= 4)`.
     - **IF `not rz_pass`: STOP IMMEDIATELY!** Do NOT run Stage A2! Set `stage_a1b_passed = False`, `stage_a2_executed = False`, write forensic report and exit cleanly!
   - **Stage A2 (Complete 45-Run Matched Gate A + Controls) — RUN ONLY IF `ed_pass and rz_pass`**:
     - Run remaining `20` Full runs (`MG, NL, SP, Null`), `15` `NoCross` runs (`MG, NL, SP`), `10` `NoSplit` runs (`NL, SP`).
     - Compute full 6-cell Gate A table, `D_X` (pooled + per-cell + all LOSO folds + `0` off-site drift), `D_P` (pooled + per-cell + all LOSO folds + `>= 1` HD G-split + `0` Null splits + zero-split path identity), and side-by-side comparison vs Windows `c64` and `ContQ` (Protocol B)!
4. Write `exp_patha_unified/patha_unified_report.md` with complete tables, per-seed highlights, exact invariants, depth/tie/coverage-loss telemetry, and clear stop/pass verdict.

Reply concisely in English with BOTH Protocol B and Protocol A summary tables, exact `D_X` / `D_P` numbers, stop/pass verdicts, verified invariants, and file paths.
