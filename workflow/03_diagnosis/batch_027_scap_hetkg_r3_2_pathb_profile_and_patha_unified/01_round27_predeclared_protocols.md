# Round 27 Pre-Run Registered Protocols: Protocol B (`ContQ` Descriptive Profile) & Protocol A (Parameter-Free `Path A` Falsification)

- **Registration Timestamp**: 2026-12-30 (committed and pushed in a dedicated **PRE-RUN COMMIT** containing ZERO Round 27 trajectory outputs, resolving Round 26 P1 provenance!)
- **Loop / Round**: Code Hub (`loop_e1f64c734c`), Round 27 (`batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified`)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Compute & Isolation Policy**: Local CPU (`OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `ProcessPoolExecutor(max_workers=5)`), dev seeds `100..104` ONLY, **0 Slurm lease jobs**, confirmation seeds **`300..319` 100% SEALED**.

---

## Protocol B — Separate Descriptive Profile of Frozen `ContQ_HalfHorizon` (Non-Releasing)

- **Authorization & Immutability**: Authorized post-failure per `batch_026/attachments/SCAP_Round26_AE_Review.md` §6. Round 26 Part 2 remains permanently **`1/2 FAIL`** (`ED PASS +.191022`, `RZDT2 FAIL 0.95853843 < 0.960`); original `batch_026/exp_cont/part2_contq_results.json` (`part2_passed=false`, `part3_executed=false`) MUST NOT be modified.
- **Frozen Candidate & Manifest**: Unchanged `ContQ_HalfHorizon` from `batch_026/exp_cont/run_part2_contq.py`, exact **1,100 physical lines**, manifest SHA-256 **`5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909`** (verified by assertion before execution).
- **Estimand**: Total policy effect of shared discretionary variance information ($D_X$, Full minus `NoCrossSiteVar` on `{MG, NL, SP}`) and adaptive partitioning ($D_P$, Full minus slope-preserving `NoSplit` on `{NL, SP}`, including all zero-split runs) plus full 4-cell behavior (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`) under unchanged `ContQ` on reused dev seeds `100..104`, compared against same-platform Windows `c64` (`batch_025/exp_dp_r2_refinement/dp4c_64anti_results.json`).
- **Scheduled Runs (`45` incremental runs in `exp_pathb_contq_profile/`)**:
  - `20` Full runs (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800` × `s100..104`),
  - `15` `NoCrossSiteVar` runs (`Microgrid-800`, `Nonlin-500`, `Spectral-500` × `s100..104`),
  - `10` slope-preserving `NoSplit` runs (`Nonlin-500`, `Spectral-500` × `s100..104`).
- **Binding Non-Release Clause**: Every result (including failures) is published verbatim. Maximum descriptive Gate A score remains **`5/6`**; this descriptive profile CANNOT authorize release, solver merge, or a Slurm lease.

---

## Protocol A — Single Untuned Falsification of Parameter-Free `Path A` (`R26_PathA.py`)

- **Frozen Candidate & Manifest**: Unaltered `Path A` unified equal-budget architecture with analytical $4A_i$-Lipschitz lower-bound depth $k_i^\star$ and supporting-plane control variate $R(P',p') = V(P',p') - \lambda^\top(p'-.75) \ge 0$, loaded verbatim from `batch_026/attachments/SCAP_Round26_Evidence_extracted/R26_PathA.py`. Exact **1,100 physical lines**, manifest SHA-256 **`9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328`**, fixed-action `NoCross` invariance **7/7 PASS** (all verified by assertion before any trajectory). ZERO edits, ZERO tuning on dev seeds `100..104`.
- **Output Directory**: `exp_patha_unified/` (strictly separate from Protocol B).
- **Strict Sequential Stop-Screen (Zero Rounding)**:
  1. **Stage A1a (`ED-Staff-24 B=300`, `5` runs, `s100..104`) — RUN FIRST**:
     - Unrounded pass hurdle (`SCAP_Round26_AE_Review.md` §5.3): **`mean(u_cov) >= 0.17`** AND **`pos_hv == 5/5`** (also report official Gate A `>= 0.15` bar for transparency).
     - **HARD STOP**: If `mean(u_cov) < 0.17` OR `pos_hv < 5`, **STOP IMMEDIATELY** — withhold `RZDT2` and all Stage A2 runs!
  2. **Stage A1b (`Het-RZDT2 B=300`, `5` runs, `s100..104`) — RUN ONLY IF STAGE A1a PASSES**:
     - Unrounded pass hurdle: **`mean(hv_disp) >= 0.960`** AND **`dual >= 4/5`**.
     - **HARD STOP**: If `mean(hv_disp) < 0.960` OR `dual < 4`, **STOP IMMEDIATELY** — withhold all Stage A2 runs!
  3. **Stage A2 (Complete Matched Gate A + Controls, `45` runs) — RUN ONLY IF BOTH A1a AND A1b PASS (`2/2`)**:
     - `20` remaining Full runs (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`),
     - `15` `NoCrossSiteVar` runs (`Microgrid-800`, `Nonlin-500`, `Spectral-500`),
     - `10` slope-preserving `NoSplit` runs (`Nonlin-500`, `Spectral-500`).
     - Full release qualification hurdle (local pre-audit before any Linux Slurm Gate A): `6/6` Gate A cells + `ED >= 0.17` + pooled `D_X > 0 (min LOSO > 0)` + pooled `D_P > 0 (min LOSO > 0)` + `>= 1` HD G-split + `0` Null splits + `0` off-site `NoCross` drift + `<= 1,100` core LOC.
- **Required Diagnostic Telemetry**: Per-run environment & action-sequence SHA-256, exact 3-way coverage-loss decomposition `1 - H_S = (1 - H_D) + (H_D - H_E) + (H_E - H_S)` on synthetic cells, full-depth `H//2` fallback rate, exact-count tie rate, paid vs fresh first-action counts, and switchable denominators.
