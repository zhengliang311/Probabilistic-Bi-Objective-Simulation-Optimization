# Neon Surgical Harness Prompt — Round 28 Phase 1: Build & Preflight-Verify Frozen Runner (`run_r28_option1.py`) ONLY (ZERO Benchmark Trajectories!)

## 1. Mission & Strict Scope (OUTPUT-FREE PRE-RUN FREEZE — DO NOT RUN BENCHMARK TRAJECTORIES!)
We are obeying `SCAP_Round27_AE_Review.md` §6 item 1: freeze and commit the **entire runner, scorer, controls, stop logic, and decision-audit telemetry** in an **output-free pre-run commit** BEFORE executing ANY benchmark trajectory!

**HARD BOUNDARIES (MUST OBEY)**:
- **Allowed write directory ONLY**: `workflow/03_diagnosis/batch_028_scap_hetkg_r3_2_option1_final_short_horizon/exp_option1/`
- **FORBIDDEN edits**: DO NOT modify ANY file under `s_hetmoo_2026/`, `batch_001..batch_027`, `workflow/ROADMAP.md`, or `01_round28_binding_protocol.md`. `git diff --stat s_hetmoo_2026/` MUST remain empty.
- **FORBIDDEN EXECUTION IN PHASE 1**: DO **NOT** run Stage 1 (`ED`), Stage 2 (`RZDT2`), or Stage 3 (`45` runs) during this Codex turn! ONLY run `python -B run_r28_option1.py --preflight-only` (which executes synthetic fixtures + fixed-action `NoCross` `7/7` + quick `B=46` smoke check and writes NO `r28_option1_results.json` or benchmark report!). Verify `exp_option1/` contains ONLY `.py` script(s) — ZERO `.json` or `.md` benchmark output files — when this turn finishes!

## 2. Exact Frozen Runner Specification (`exp_option1/run_r28_option1.py`)
Read `workflow/03_diagnosis/batch_028_scap_hetkg_r3_2_option1_final_short_horizon/01_round28_binding_protocol.md` and `workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/attachments/SCAP_Round27_Evidence_extracted/R28_Option1.py` first (and reuse the clean helper patterns from `batch_027/exp_pathb_contq_profile/round27.py` & `profile_report.py` without copying stale logic).

Build `exp_option1/run_r28_option1.py` (clean, self-contained, single or 2 small `.py` files inside `exp_option1/`) supporting:
- CLI flags:
  - `--preflight-only`: runs ONLY preflight invariants (manifest check, `R28_Option1.checks()`, fixed-action `NoCross` `7/7`, `B=46` smoke check verifying budget conservation, observer zero-perturbation check confirming identical `action_seq_sha256` with vs without observer!) and prints a JSON summary to stdout without writing benchmark result files.
  - Default (no flag): runs preflight first, then executes the strict sequential binding protocol (`Stage 1 ED` -> `Stage 2 RZDT2` -> `Stage 3 45 matched histories`), persisting atomically after each completed run to `r28_option1_results.json` and writing `r28_option1_report.md`!
- **Exact Candidate & Manifest Verification**:
  - Load `R28_Option1.py` verbatim (`os.environ["SCAP_ROOT"] = str(REPO_ROOT)`).
  - Assert `total_loc == 1096` (`<= 1100`) and manifest SHA-256 `== "fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b"`.
- **Exact Read-Only Decision Observer (`SCAP_Round27_AE_Review.md` §6 item 5)**:
  - Attach a strictly read-only observer around `Plan.compare` and `Policy.choose` (assert in `--preflight-only` on `B=46` that the observed run produces the **EXACT SAME `action_seq_sha256` and terminal `u_cov`** as the completely unobserved `R28_Option1.configure()` run — ZERO RNG perturbation!).
  - Log per run:
    - `action_seq_sha256` (SHA-256 of compact JSON array of ordered `[list(map(int, x_int)), int(r)]` including scheduled blocks),
    - `environment` dict (`platform`, `python`, `numpy`, `scipy`, `threads`, `workers`, `manifest_sha256`, `runner_sha256`),
    - `decisions`, `fallback`, `menu_prices_total`,
    - `paid_label_nominated`: count of decisions where the probability-weighted unselected paid nominee `J_i > 1e-12` was nominated,
    - `paid_label_novel`: count where `m + ids[j]` was NOT already in the 4-class + greedy menu (not duplicated),
    - `paid_label_chosen`: count where `best == m + ids[j]`,
    - `paid_label_counterfactual_flips`: exact count of menus where deleting ONLY the novel paid-label nominee (holding all other scores & tie order fixed!) changes the first action!
    - `pos_access_fresh_entries`: count of fresh menu entries with `A_i > 1e-12` where `k` switched from `2` to `1` (`k_eff == 1` when `min(2, H//r) == 2`),
    - `pos_access_fresh_menus`: count of menus having at least one such positive-access fresh entry,
    - `pos_access_fresh_chosen`: count of decisions where such a `k=1` positive-access fresh entry won the menu,
    - `chosen_k1`, `chosen_k2`, `chosen_fresh1`, `chosen_fresh2`, `chosen_paid1`, `chosen_paid2`, `repeat_calls`, `fresh_pairs`, `unique_sites`.
  - On ALL synthetic cells (`RZDT2`, `Nonlin`, `Spectral`, `Null`), compute exact 3-way coverage-loss decomposition `1 - H_S = (1 - H_D) + (H_D - H_E) + (H_E - H_S)` using exact unrounded `reference_front()` HV (while preserving the historical Gate A divisor for Gate A checks!).
- **Exact Binding Stop-Screen & Reporting Logic**:
  - **Stage 1 (`ED-Staff-24 B=300`, `seeds 100..104`)**: `stage1_passed = (mean(u_cov) >= 0.170) and (pos_hv == 5)` (also record `ed_official_015 = (mean(u_cov) >= 0.150) and (pos_hv == 5)`). If `not stage1_passed`, write `r28_option1_results.json` & `r28_option1_report.md` and EXIT cleanly without running Stage 2 or Stage 3!
  - **Stage 2 (`Het-RZDT2 B=300`, `seeds 100..104`)**: ONLY if `stage1_passed`. `stage2_passed = (mean(hv_disp) >= 0.960) and (dual >= 4)`. If `not stage2_passed`, write results & report and EXIT cleanly without running Stage 3!
  - **Stage 3 (Remaining `45` runs: `20` Full `MG, NL, SP, Null` + `15` `NoCross` + `10` `NoSplit`)**: ONLY if `stage1_passed and stage2_passed`. Compute ALL 6 cell gates, exact `D_X` (per-cell + pooled + all 5 LOSO folds + `Δdiscovered/Δomission/Δcharge` + `0` off-site drift), exact `D_P` (per-cell + pooled + all 5 LOSO folds + max single-seed share + HD G-splits + exact zero-split path identity check), and full comparison against same-platform Windows `c64` (`batch_025/exp_dp_r2_refinement/dp4c_64anti_results.json`)!
  - Idempotent resume: load existing `r28_option1_results.json` if present, assert matching manifest SHA-256, skip completed `(arm, cell, mode, seed)` tuples, write atomically via temp file + `os.replace`.

## 3. Required Preflight Verification Before Finishing Phase 1
Run:
```powershell
python -B workflow/03_diagnosis/batch_028_scap_hetkg_r3_2_option1_final_short_horizon/exp_option1/run_r28_option1.py --preflight-only
```
Verify:
1. Exit code `0`, `manifest == fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b`, `total_loc == 1096`;
2. `R28_Option1.checks()` PASS (`18` menu fixtures, `130` comparisons, `0.0` error);
3. Fixed-action `NoCross` invariance PASS (`7/7`);
4. `B=46` `s100` smoke check PASS (`observer_action_hash == raw_action_hash`, `observer_u_cov == raw_u_cov`, budget conservation `== 46`, decision audit keys populated and consistent);
5. `exp_option1/` contains ZERO `.json` or `.md` output files and `git diff --stat s_hetmoo_2026/` is empty!

Reply concisely in English with the preflight verification summary, exact runner file paths & SHA-256 hashes, and confirmation that ZERO benchmark trajectories were run.
