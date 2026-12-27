# Independent Read-Only Forensic Post-Build Audit — `FH-HetKG` v5 (`s_hetmoo_v5/`)

You are an independent **read-only** forensic auditor (`sandbox: read-only`). Do NOT edit any repository files. Inspect `s_hetmoo_2026/s_hetmoo_v5/` and `s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/` line-by-line and run deterministic Python verification probes (via `python -B -c ...` / `pytest -q`, without writing files to the repo) to check:

1. **Zero Cheating / Leakage / Protected-File Invariant**:
   - Confirm `git diff` has **0 edits** to `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`.
   - Confirm ZERO hidden truth, problem names, spectral mode indices, island coordinates, or evaluator probes leak into `surrogate_v5.py`, `allocation_v5.py`, or `optimizer_v5.py`.
   - Confirm all 6 ablations (`Hom`, `Gauss`, `Unrep`, `Myopic`, `FixedStage`, `NoBasis`) are honest 1-flag knockouts (never weakened).
   - Confirm `dev_panel_705.json`, `dev_panel_45_tasks.jsonl`, and `dev_canary_1_task.jsonl` use ONLY dev seeds `100..104`, strictly `slurm_node001..006`, and ZERO blind seeds `300..319`.

2. **Strict Closure of Round-5 `P0-01` & `P0-02`**:
   - **`P0-01`**: Verify NO component-wise Jensen mixture averaging exists inside acquisition; verify zero-information (`J=0` or `V_upd=0`) gives exact `0.0` gain and vanishing-information gives vanishing gain; verify `resolution()` ONLY credits directions that the online filter actually updates (location, scale, tilt — check the online filter in `surrogate_v5.py` carefully!).
   - **`P0-02`**: Verify online tilt update uses exact $\sqrt{1 + r^2 h}$ attenuation and exact $\partial_\kappa$ derivative; verify smooth variance link $T(h)$ + `T'(h)` are consistently applied in fitting, Fisher info, and resolution; verify bounded proper CDF prequential score increments are strictly in `[-1, 1]`.

3. **Forensic Investigation of Build-Report Anomalies (Check Severity — P0 vs P1 vs Benign!)**:
   - Why did `ED-Staff-24 B=800 s=100` report `link_sat_count = 9,715` and `fit_nonconverged = 40` (and `Microgrid B=800 s=100` report `fit_nonconverged = 13`)? Is `link_sat_count` simply the noiseless staffing-cost objective `y[0]` hitting `l = log(1e-6)`, or is the constraint variance hitting bounds? What caused `fit_nonconverged = 40` / `13` (tight iteration cap, broken gradient, line-search rejection, or non-PD Hessian)?
   - Check `joint_tilt` variational objective $\mathcal{J}$ and `cut_tilt` common-outcome variance matching (`v_move`) for any subtle bugs or martingale drift / NaN risks.
   - Check `Het-RZDT2 B=800` `Reps = 559` (is committed block execution behaving mathematically as designed, or is there an over-replication bug?).
   - Check `allocation_v5.py`: dense grid `b = 1..h`, lossless streaming screen, exact integer portfolio DP & LP dual bound, Route B stopping tree exactness, empty physical front behavior (ZERO padded HV rewards!), T4 shrinking empirical-neighborhood safeguard & growing shortlist $K_B$.
   - Check `runner_v5.py` and `analyze_v5_dev_on_hpc.py`: exact `V5_SOURCE_SHA256` binding, config-field validation on every record & receipt, fail-closed merge check on 705 v5 + 510 frozen records.

4. **Independent Test Run**:
   - Run `pytest -B s_hetmoo_2026/s_hetmoo_v5/test_fh_hetkg_v5.py -q` (or `python -B -m pytest ...`) and verify all tests pass cleanly.

Reply in English with a sharp, evidence-backed report structured as:
- **Verdict**: `PASS` (`P0 Count: 0`) or `FAIL` (`P0 Count: N`)
- **P0 Findings** (if any, with exact file:line & deterministic reproduction)
- **P1/P2 Findings** (concrete, actionable, no off-roadmap pedantry)
- **Checklist Table** covering items 1–4 above.
