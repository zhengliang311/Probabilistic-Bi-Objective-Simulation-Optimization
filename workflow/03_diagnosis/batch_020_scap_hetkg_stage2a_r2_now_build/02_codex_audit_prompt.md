# Independent Read-Only Forensic Audit — SCAP-HetKG Stage-2A-R2 (`SCAP_R2_Now.patch`)

You are an independent, fresh `read-only` forensic auditor (`gpt-6.3-astra @ ultra`) verifying the Stage-2A-R2 working tree before commit/push and before launching the 200-run (40-shard) Stage-2A-R2 Slurm-lease pilot on dev seeds `100..104`.

Reply strictly in **English**. Inspect the actual files and `git diff` on disk; do NOT invent claims or propose broad new features outside this audit scope.

## Audit Checklist (Verify Every Item with Exact Evidence)
1. **Exact Patch Fidelity & Core LOC Cap**:
   - Confirm `git diff s_hetmoo_2026/s_hetmoo_scap/variance_event.py s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py` matches `workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Now.patch` verbatim (zero unauthorized additions/omissions).
   - Confirm physical core LOC of the 5 core files (`__init__.py`, `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, `runner.py`) is `<= 1100` (expected `1098`), and `runner.py`, `__init__.py`, `lean/*` have **0 diff**.
2. **Zero Protected Edits & Zero Cheating / Leakage**:
   - Confirm **0 tracked diff** in all 22 frozen/protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v8/`, `s_hetmoo_cov/`, `cluster/fh_hetkg*`, `cluster/rpr_hetkg*`, `paper/`).
   - Confirm **strict seed isolation** (`DEV_SEED_ALLOWLIST = (100, 101, 102, 103, 104)`, `300..319` rejected) across solver, tests, cluster scripts, and smoke script.
   - Confirm no problem-specific branches, ground-truth leakage, or hidden simulator calls entered `s_hetmoo_scap/` or `run_scap_shard.py`.
3. **Cluster Pipeline & Gate Schema Integrity (`build_stage2_pilot.py`, `run_scap_shard.py`, `analyze_scap_dev_on_hpc.py`)**:
   - Inspect all diffs in those 3 files for subtle bugs:
     - Does `stage2a_r2` produce exactly `200` unique items across `20` cells × `('SCAP-A', 'SCAP-C')` × `5` dev seeds packed into `40` contiguous LPT shards (5 runs/shard), plus a valid 1-item canary, strictly targeting `SLURM_NODES` (`slurm_node001, 002, 004, 005, 006`)?
     - Does `run_scap_shard.py` preserve resume identity checks, zero extra simulator calls, exact `recommended_visit_counts`, and valid `mix_loss_identity_err`?
     - Does `analyze_scap_dev_on_hpc.py` preserve strict receipt/row tamper checks, output a schema 100% accepted by `SCAP_R2_Gate.py`, compute `failed_only_area` using each problem's true `hv_ref`, compute `infeasible_singletons_per_run` and `Het-RZDT2` dual-island contribution accurately without mutating/crashing when optional fields are absent (e.g. R1 summaries)?
4. **Tests, Lean & Proofs Alignment (`test_scap_hetkg.py`, `THEORY_PROOFS_THEOREMS_1_TO_4.md`)**:
   - Verify no real invariant was weakened in `test_scap_hetkg.py` (only obsolete R1 behavior updated + genuine R2 coverage added, including `NoCrossSiteVar` bitwise isolation across A/B/C).
   - Spot-check `THEORY_PROOFS_THEOREMS_1_TO_4.md` for mathematical accuracy and exact post-R2 line-number traceability (no fabricated claims, no Empirical-Bernstein mislabeling of Hoeffding guard, accurate floor qualification on harmonic relative bound).
5. **Verdict**:
   - Classify any findings strictly into `P0` (blocking bugs/cheating/schema breakage before pilot), `P1` (non-blocking minor issues), or `P2` (advisory/scientific risks to watch in pilot results).
   - Conclude with an explicit `P0_COUNT = <N>` and `AUDIT_VERDICT = PASS | FAIL`.
