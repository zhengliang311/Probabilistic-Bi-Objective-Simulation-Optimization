# Neon Surgical Harness Prompt — Round 24 Experiment C: Pruned R3.2 Synthesis Screen (`F1 + Ownership + Adaptive Odds`, Pruning Harmful `F2`) + `NoSplit` Diagnostic

## Context & Exact Hypothesis
Round 24 Experiment B (`workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_b_ownership_ablation/exp_b_report.md`) proved two decisive empirical facts:
1. **`F1` (`p * added_hv` paid slate) + Frozen Elementary-Cell Ownership (`O1_exact`) + `Adaptive Odds` (`Event`)** jumped Gate A from `1/6` (Base) and `2/6` (R3.1 Adaptive) to **`4/6` PASS** (`Het-RZDT2`: `HVr = 0.9727, 5/5 dual`; `HD-Spectral-30`: `U = 0.5199, Arch = 0.9683, CVR = 0.0158, 4 G-splits`; `ED-Staff-24`: `U = 0.1977, 5/5 pos`; `Homo-Null-20`: `U = 0.5256, CVR = 0.0083, 0 splits`; pooled 3-cell `Full - NoCross = +0.0189, min LOSO = +0.0109`).
2. **HOWEVER, `F2` (equal-cost pair-vs-2-singles KG) was INCLUDED in `CombinedAdaptive`, even though the One-Factor Ablation proved `F2` ALONE HURT `HD-Nonlin-20` (`U: 0.5667 -> 0.5455`, reversing `Full - NoCross` to `-0.0319`) and `HD-Spectral-30` (`U: 0.5137 -> 0.5071`), and caused `31–75` KG flips/run that starved exploration on `Nonlin-500` (`uniq = 255..263`, `Arch = 0.9764 < 0.980`) and `Microgrid-800` (`uniq = 194..258`, `s102` empty -> `CVR = 0.30 > 0.25`)!** Meanwhile, `F1` alone hit `Nonlin Arch = 0.9842`, `O1` alone hit `Nonlin Arch = 0.9840`, and `O2_exact` alone hit `Nonlin Arch = 0.9886`!

## Objective
Test the **pruned, leaner R3.2 synthesis (`F1 + Frozen Elementary-Cell Ownership + R3.1 Adaptive Odds`, WITHOUT `F2` — retaining R3's clean original same-block `compare()`)** across the 4 clean ownership variants (`O1`, `O1_exact`, `O2`, `O2_exact`), plus the matched slope-preserving **`NoSplit`** diagnostic on the top candidate(s).

## Strict File Whitelist & Hard Constraints
- **ONLY create/edit files inside**:
  `workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_c_pruned_r32_screen/`
  (specifically `run_exp_c.py`, `exp_c_results.json`, `exp_c_report.md`).
- **ZERO edits** to `s_hetmoo_2026/s_hetmoo_scap/` or ANY other repository directory (`git diff --stat s_hetmoo_2026/` MUST remain empty!). Apply all overrides cleanly in memory inside `run_exp_c.py`.
- **Dev seeds `100..104` ONLY**. NEVER touch confirmation seeds `300..319`.
- **ZERO cheating**: No problem branching, no tuned caps, no threshold relaxation (`0.75` fixed), no pair quotas, no rounding of near-misses.
- Set `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, and use `ProcessPoolExecutor(max_workers=5)`.
- Reuse the exact same `ownership_area`, evaluation helpers, and HV reference divisors from `exp_b_ownership_ablation/run_exp_b.py` (for 100% apples-to-apples comparison!).

## Exact Experimental Protocol (2-Stage Fast Screen)

### Four Pruned Candidates (`NO F2`: keep R3 original `Plan.compare` verbatim, drop redundant `initial` sort in `Plan.greedy` as in `SCAP_R3_1.patch`, keep `SCAP_R3_1.patch` `F1` paid slate and `SCAP_R3_1.patch` `Event` adaptive odds):
1. **`P1_O1`**: `F1 + O1_paid_only (scale = 1.0) + Adaptive Event` (no `F2`)
2. **`P2_O1_exact`**: `F1 + O1_paid_only (scale = 1/(0.25*sqrt(2*pi))) + Adaptive Event` (no `F2`)
3. **`P3_O2`**: `F1 + O2_all_slate (scale = 1.0) + Adaptive Event` (no `F2`)
4. **`P4_O2_exact`**: `F1 + O2_all_slate (scale = 1/(0.25*sqrt(2*pi))) + Adaptive Event` (no `F2`)

### Stage 1 — Fast Decisive 3-Cell Filter (`seeds 100..104`)
Run ALL FOUR (`P1..P4`) on the 3 decisive cells (`4 × 25 = 100` runs):
- `HD-Nonlin-20 B=500` (`Full` + `NoCross`),
- `Microgrid-BESS-24 B=800` (`Full` + `NoCross`),
- `Het-RZDT2 B=300` (`Full`).

### Stage 2 — Complete 6-Cell Gate A Scorecard + `NoSplit` Partition Diagnostic (`seeds 100..104`)
For EVERY candidate among `P1..P4` that passes at least 2/3 Stage-1 cells (and at minimum the top 2 candidates ranked by Gate A Stage-1 cells passed, then 3-cell `U_cov` + positive `Full - NoCross`), run the remaining 3 Gate A cells:
- `HD-Spectral-30 B=500` (`Full` + `NoCross`),
- `Homo-Null-20 B=800` (`Full`),
- `ED-Staff-24 B=300` (`Full`),
PLUS **matched slope-preserving `NoSplit` replay** (`Variance._screen` disabled so smooth linear-tree `SCAP-C` fits global slopes without splitting!) on ALL 10 Gaussian HD Full runs (`HD-Nonlin-20 B=500` `s100..104` and `HD-Spectral-30 B=500` `s100..104`) for the #1 candidate so we see the exact partition premium `D_P = U_full - U_unsplit` right now!

### Exact Unrounded Gate A Criteria (Same Frozen Rules as `SCAP_R3_1_Review.md` §5):
- `HD-Nonlin-20 B=500`: `Arch HVr >= 0.980`, `CVR <= 0.10`
- `HD-Spectral-30 B=500`: `Arch HVr >= 0.955`, `CVR <= 0.10`
- `Het-RZDT2 B=300`: `Rep HVr >= 0.960`, `dual >= 4/5` (track `5/5`)
- `Homo-Null-20 B=800`: `CVR <= 0.10`, `splits == 0`
- `ED-Staff-24 B=300`: `U >= 0.15`, `pos_hv == 5/5`
- `Microgrid-BESS-24 B=800`: `U > 0`, `pos_hv >= 4/5`, `CVR <= 0.25`
- **Causal & Split Requirements**: Pooled 3-cell (`Nonlin + Spectral + Microgrid`) `Full - NoCross > 0` with `min LOSO > 0`, `NoCross` `cross == 0`, `>= 1` constraint-channel split across the 10 Gaussian HD Full runs.
- Also report exact estimated core physical LOC if the winning pruned candidate were applied to `s_hetmoo_scap/` (must be `<= 1,100`!).

## Deliverable Format (`exp_c_report.md` & `exp_c_results.json`)
Write a concise, razor-sharp English technical report in `exp_c_report.md` with:
1. Headline Gate A Pass/Fail scorecard (`P1..P4` vs `Base`, `R3.1 Adaptive`, `CombinedAdaptive (+F2)`).
2. Stage 1 & Stage 2 full metric tables (`U_cov`, `HV`/`HVr`, `Arch`, `CVR`, `Pos`, `Dual`, `G-splits`, `Pairs`, `Unique`, `Repeats`, `KG_flips`, `Seconds`, `Full - NoCross`, `Min LOSO`).
3. Per-seed breakdown of the #1 candidate across all 6 Gate A cells (explicitly flagging any remaining miss or near-miss without rounding!).
4. Matched slope-preserving `NoSplit` partition contrast (`Full - NoSplit` on `Nonlin-500` & `Spectral-500`, including splitting vs non-splitting seeds).
5. Exact `NoCrossSiteVar` invariance check & estimated 5-file core physical LOC (`<= 1,100`).

Reply in English with exact summary numbers and confirm `git diff --stat s_hetmoo_2026/` is empty!
