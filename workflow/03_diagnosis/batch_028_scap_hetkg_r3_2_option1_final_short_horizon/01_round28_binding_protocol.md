# Round 28 Binding Pre-Run Protocol: Final Pure Short-Horizon Falsification (`R28_Option1`)

- **Registration Date**: 2026-12-30 (committed and pushed together with the **COMPLETE FROZEN RUNNER `exp_option1/run_r28_option1.py`** in an **output-free pre-run commit** with **ZERO** scored benchmark trajectories!)
- **Loop / Round**: Code Hub (`loop_e1f64c734c`), Round 28 (`batch_028_scap_hetkg_r3_2_option1_final_short_horizon`)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Single Frozen Candidate**: `R28_Option1` loaded verbatim from `batch_027/attachments/SCAP_Round27_Evidence_extracted/R28_Option1.py`:
  - **5-File Core Physical LOC**: **`1,096 / 1,100`** (`runner.py: 186`, `acquisition_report.py: 295`, `variance_event.py: 340`, `mean_proposals.py: 270`, `__init__.py: 5`).
  - **LF-Normalized Core Manifest SHA-256**: **`fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b`** (verified by assertion before execution).
  - **Mechanism**: Retain `c64` (`DP4c_K2_64Anti`, 64 antithetic draws, all 3 split channels, `.75` threshold, ZERO continuation), add probability-weighted unselected paid nominee $J_i = p_i[V(P,p^{i=1}) - V(P,p)]$ (`H >= 2`, `J_i > 1e-12`, canonical `tuple(X[i])` tie-break), and apply the access-sensitive 1-block rule $k_i = 1$ iff $i \notin P$ and immediate coverage access $A_i = V(P \cup \{i\}, p) - V(P,p) > 10^{-12}$, else $k_i = \min(2, \lfloor H/r_i\rfloor)$.
- **Primary Local Pre-Slurm Platform & Isolation**:
  - Designated local platform (no WSL2 on host; Slurm lease strictly held until local 6/6 pass + independent audit): Windows x86-64, CPython 3.13.12, NumPy 2.4.3, SciPy 1.17.1, `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `ProcessPoolExecutor(max_workers=5)`, same-platform baseline = Windows `c64` (`batch_025/exp_dp_r2_refinement/dp4c_64anti_results.json`).
  - Ordered development seeds: **`[100, 101, 102, 103, 104]`** ONLY. **0 Slurm jobs**, confirmation seeds **`300..319` 100% SEALED**.
- **Idempotent Resume Rule (No Discretionary Reruns)**:
  - Each unique `(arm, cell, mode, seed)` task is persisted atomically upon completion to `exp_option1/r28_option1_results.json` with its exact `manifest_sha256`, environment metadata, and `action_seq_sha256`. On infrastructure interruption, re-running the frozen runner skips already-completed identical `(arm, cell, mode, seed)` keys and never overwrites or reruns finished trajectories.

---

## Binding Sequential Stop-Loss Criteria (Unrounded, Zero Exceptions)

1. **Preflight (Runs in `--preflight-only` before freeze commit AND before Stage 1)**:
   - Exact manifest `fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b`, `total_loc == 1096 <= 1100`, `R28_Option1.checks()` (`18` menu fixtures + `130` full comparisons + `0.0` unselected zero error), fixed-action `NoCross` invariance `7/7 PASS`, and `B=46` budget-conservation smoke check.
2. **Stage 1 (`ED-Staff-24 B=300`, `5` runs, `s100..104`) — FIRST**:
   - Require unrounded **`mean(u_cov) >= 0.170`** AND **`pos_hv == 5/5`** (also report official Gate A `0.150` separately).
   - **HARD STOP**: On failure, withhold Stages 2 and 3 immediately (`stage1_passed = False`, `stage2_executed = False`, `stage3_executed = False`).
3. **Stage 2 (`Het-RZDT2 B=300`, `5` runs, `s100..104`) — SECOND (ONLY if Stage 1 Passes)**:
   - Require unrounded **`mean(hv_disp) >= 0.960`** AND **`dual >= 4/5`**.
   - Report per-seed HVr, both islands, exact 3-way coverage-loss decomposition `1 - H_S = (1 - H_D) + (H_D - H_E) + (H_E - H_S)`, and counterfactual nominee-deletion telemetry.
   - **HARD STOP**: On failure, withhold Stage 3 immediately (`stage2_passed = False`, `stage3_executed = False`).
4. **Stage 3 (Remaining `45` Matched Gate A + Control Histories — ONLY if Stages 1 & 2 Pass `2/2`)**:
   - `20` Full runs (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`), `15` `NoCrossSiteVar` runs (`MG, NL, SP`), `10` slope-preserving `NoSplit` runs (`NL, SP`).
   - Require ALL unchanged Gate A hurdles:
     - `Microgrid-800`: `U > 0`, `pos_hv >= 4/5`, `CVR <= 0.25`;
     - `Nonlin-500`: `Arch >= 0.980`, `CVR <= 0.10`;
     - `Spectral-500`: `Arch >= 0.955`, `CVR <= 0.10`;
     - `Null-800`: `CVR <= 0.10`, **`0` splits across ALL 3 channels**;
     - `>= 1` HD constraint-channel (`G`) split across the 10 Gaussian HD runs;
     - `0` off-site `NoCross` drift across all logged pair checks;
     - Positive pooled `D_X` with positive `min LOSO`;
     - Positive pooled `D_P` with positive `min LOSO` (all zero-split runs retained and matching `NoSplit` path identically);
     - `1,096 <= 1,100` core physical LOC.
5. **Required Per-Decision Explanatory Telemetry (Read-Only Observer, Zero Live RNG Perturbation)**:
   - Per run: `action_seq_sha256`, total decisions, fallback count, menu size stats, positive-access fresh entries (`A_i > 1e-12` priced at `k=1`), nominee duplication (whether paid-label nominee was already in the 4-class menu), chosen depth distribution (`k=1` vs `k=2`), first-action class counts (`fresh_1`, `fresh_2`, `paid_1`, `paid_2`), repeat calls, fresh pairs, unique sites, and exact counterfactual count of menus where deleting ONLY the extra paid-label nominee changes the first action!
6. **Binding Finality Clause**:
   - **If ALL 3 stages PASS**: Integrate `R28_Option1` into `s_hetmoo_2026/s_hetmoo_scap/`, update `test_scap_hetkg.py` & `THEORY_PROOFS_THEOREMS_1_TO_4.md`, pass full `pytest -W error` + `Lean 4.37.1` + independent `read-only` Codex audit (`P0 = 0`), then launch certified Linux Slurm-lease Gate A (`scheduleurm`, `slurm_node001..006`).
   - **If ANY stage FAILS**: **TERMINATE further iteration on dev seeds `100..104`!** Retain `c64` as the research baseline, archive `R28_Option1` as Negative Result `#60`, and transition to bounded-scope / stop-loss reassessment without any further nominee variants, horizon tweaks, or threshold relaxations.
