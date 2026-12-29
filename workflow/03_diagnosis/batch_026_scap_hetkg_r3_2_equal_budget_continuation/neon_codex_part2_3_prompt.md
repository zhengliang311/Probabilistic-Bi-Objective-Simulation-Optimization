# Neon Surgical Harness Prompt — Round 26 Part 2 Stop-Screen & Conditional Part 3 Gate A (`ContQ_HalfHorizon`)

## 1. Mission & Strict Scope (ZERO Core Solver Edits, ZERO Slurm Jobs, Strict Predeclared Candidate Only)
Execute the predeclared candidate **`ContQ_HalfHorizon`** specified verbatim in:
`workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/01_part2_predeclaration.md`

**HARD BOUNDARIES (MUST OBEY)**:
- **Allowed write directory ONLY**: `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/`
- **FORBIDDEN edits**: DO NOT modify ANY file under `s_hetmoo_2026/`, `batch_001..batch_025`, `workflow/ROADMAP.md`, or `01_part2_predeclaration.md`. `git diff --stat s_hetmoo_2026/` MUST remain empty.
- **ONLY ONE CANDIDATE**: Implement and evaluate ONLY the exact predeclared `ContQ_HalfHorizon` (`k = max(1, H // 4)` pairs at max-upside unselected paid challenger `b` + greedy completion for `H - 2k`, vs leader completion `n_a = [a] + greedy(H - r_a)`, on isolated `self.cont = rng.spawn(1)[0]` 64-antithetic draws, tie-break `label` by `tuple(X[i])`, empty-paid guard, execute `[b]` iff `delta > 1e-12` else `[a]`). Do NOT test unpredeclared variants or retune `k`!
- **STRICT STOP-SCREEN**: Run **Part 2** (the 10 runs: `ED-Staff-24 B=300` + `Het-RZDT2 B=300`, `seeds 100..104`) FIRST.
  - Check exact unrounded pass criteria:
    - `ED-Staff-24 B=300`: `mean(u_cov) >= 0.15` AND `pos_hv == 5`
    - `Het-RZDT2 B=300`: `mean(hv_disp) >= 0.960` AND `dual >= 4`
  - **IF EITHER CELL FAILS**: STOP immediately after Part 2 (do NOT run Part 3's 45 runs!) and write a concise, forensic Part 2 report explaining per-seed outcomes, continuation flip counts, repeat vs unique-site counts, and exact failure cause.
  - **IF AND ONLY IF BOTH CELLS PASS (`2/2`)**: Automatically proceed to **Part 3** in the same script/turn: run the remaining 4 Gate A Full cells (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`, `20` runs) + `NoCrossSiteVar` (`MG, NL, SP`, `15` runs) + slope-preserving `NoSplit` (`NL, SP`, `10` runs) + fixed-action `NoCross` invariance check (`C.invariance`) + exact 5-file core physical LOC check (`<= 1,100`)!
- **Environment**: `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, `PYTHONDONTWRITEBYTECODE=1`, `ProcessPoolExecutor(max_workers=5)`, dev seeds `100..104` ONLY.

## 2. Exact Implementation Checks Before Running Trajectories
1. **Verify `sources_contq()` Builds Cleanly & `<= 1,100` Core Physical LOC**:
   - Compute exact 5-file physical LOC (`runner.py`, `acquisition_report.py`, `variance_event.py`, `mean_proposals.py`, `__init__.py`) and SHA-256 manifest (using the exact same `manifest()` formula as `alternatives25.py`). Assert `total_loc <= 1100` BEFORE running trajectories!
   - Keep `NoCrossSiteVar` (`local_only=True`) and `NoSplit` (`Variance._screen = lambda *args: None`) completely intact and faithful (note: inside `NoCross`, `self.L` is already diagonalized in `Plan.__init__`, so `complete()` and `kg()` automatically use diagonalized `L` on both sides!).
2. **Verify Exact Unit Invariants Before Trajectories**:
   - Degeneracy check: verify that when `cnt(n_a) == cnt(n_b)`, `delta == 0.0` identically (fast-path skip returns `a`).
   - Budget-conservation check: assert `sum(1 + (h >= m) for h in n_h) == H` for every completion built during a quick 1-seed smoke check (`B = 46`).
   - Empty-paid guard check: call `revelation` with `paid = np.zeros(3, dtype=bool)` and verify no crash (`label is None`).
   - Fixed-action `NoCross` invariance check (`C.invariance("ContQ_HalfHorizon")`) MUST PASS before/during verification!
   - Verify `cont_rng` (`self.cont = rng.spawn(1)[0]`) is isolated from `self.rng` and never touches `proposals`, `discovery`, or short `compare`.
   - Record per-run telemetry in `audit`: `decisions`, `fallback`, `cont_checked`, `cont_degen`, `cont_flips`, `unique_sites`, `repeat_calls` (from archive/plan).

## 3. Required Deliverables (Inside `exp_cont/`)
1. `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/run_part2_contq.py` — clean, idempotent, resumable script (saves after each completed run to `part2_contq_results.json`, enforces the hard Part 2 stop-screen before launching Part 3).
2. `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part2_contq_results.json` — full scored rows + metadata (`loc`, `manifest_sha256`, `invariance_passed`, `part2_passed`, `part3_executed`, `summary`).
3. `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/part2_contq_report.md` — comprehensive Markdown report showing:
   - Exact 5-file physical LOC table (`<= 1,100`), manifest SHA-256, unit invariants, and fixed-action `NoCross` invariance verdict;
   - Part 2 stop-screen table (`ED-Staff-24` and `Het-RZDT2`, all 5 per-seed rows side-by-side vs `c64` and `upside64` baselines, including `U`, `HVr`, `Arch`, `CVR`, `dual`, `splits_G`, `cont_flips / cont_checked`, `unique_sites`, `wall_sec`);
   - If Part 3 ran: complete 6-cell Gate A table + exact `D_X` (per-cell & 3-cell pooled with `min LOSO` and per-seed vector, `0` off-site drift check) + exact `D_P` (per-cell & 2-cell pooled with `min LOSO`, per-seed vector, `s104` share, and zero-split path identity check) + comparison against `c64` (`DP4c_K2_64Anti`)!

Reply concisely in English with the Part 2 (and Part 3 if passed) summary tables, per-seed highlights, LOC/invariance status, and deliverable paths.
