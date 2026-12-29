# Independent Read-Only Forensic Audit — SCAP-HetKG Stage-2A-R3 (`SCAP_R3.patch` + Isolated `SCAP_R3_Horizon.patch` Bundle)

You are an independent, fresh `read-only` forensic auditor (`gpt-6.3-astra @ ultra`) verifying the Round 22 R3 working tree and both scratch bundles before commit/push and before launching Gate A dual-planner short falsification on pure Slurm lease (dev seeds `100..104` only).

Reply strictly in **English**. Inspect the actual files, `git diff`, and scratch `.tar.gz` members on disk; do NOT modify any file, run simulations, or submit cluster jobs.

## Audit Checklist (Verify Every Item with Exact Evidence)
1. **Exact Patch Fidelity, Core LOC & SHA-256 (Immediate & Horizon)**:
   - Confirm `s_hetmoo_2026/s_hetmoo_scap/{variance_event.py, mean_proposals.py, acquisition_report.py, runner.py}` matches `workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3.patch` verbatim (`1,099 <= 1,100` core physical LOC, 5-file core SHA-256 `== c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`).
   - Confirm `__init__.py` and `lean/*` have **0 diff**.
   - Inspect both scratch bundles (`C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_imm.tar.gz` and `source_bundle_scap_r3_hor.tar.gz`) directly in Python `tarfile`: verify their internal 5-file core SHA-256 matches `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2` (Immediate) and `ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b` (Horizon), and verify both contain the updated cluster scripts and valid Gate A manifests!
2. **Zero Protected Edits & Zero Cheating / Leakage**:
   - Confirm **0 tracked diff** across all 24 frozen/protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v8/`, `s_hetmoo_cov/`, `cluster/fh_hetkg*`, `cluster/rpr_hetkg*`, `paper/`) and batches 019–021.
   - Confirm strict dev seed allowlist (`100..104`, rejecting `300..319`) across solver, tests, cluster scripts, and both scratch bundles.
   - Confirm zero hidden simulator calls or OOS leakage in `run_scap_shard.py` (`archive_oracle_hv` must run closed-form synthetic evaluation ONLY when `hv_ratio is not None`, never invoking `evaluate_oos`!).
3. **Cluster Pipeline, Gate A & Gate B Schema Integrity (`build_stage2_pilot.py`, `run_scap_shard.py`, `analyze_scap_dev_on_hpc.py`)**:
   - Verify `gate_a_r3` builds exact `50` unique runs (`SCAP-C` 6 cells + `SCAP-C-NoCrossSiteVar` 4 cells × 5 dev seeds) in `10` five-run shards + `1`-run canary (`Microgrid-BESS-24|B300|SCAP-C|s100`) targeting `SLURM_NODES` (`slurm_node001, 002, 004, 005, 006`) and planner-specific `source_r3_imm` / `source_r3_hor` remote dirs.
   - Verify `stage2a_r3` builds `200` runs (`40` shards, `phase="stage2a_r3"`) 100% compatible with unmodified `SCAP_R3_Gate.py` & `SCAP_R3_Horizon_Gate.py`.
   - Verify `P1-02` fix (`jsonl_bytes` + row `shard_tag` verification) in `analyze_scap_dev_on_hpc.py` and confirm Gate A contrast calculations (`Full - NoCrossSiteVar`) handle matched pairs accurately without crashing on R1/R2 summaries.
4. **Tests & Proofs Alignment (`test_scap_hetkg.py`, `THEORY_PROOFS_THEOREMS_1_TO_4.md`)**:
   - Verify no real invariant was weakened in `test_scap_hetkg.py` (including `NoCrossSiteVar` bitwise isolation across A/B/C and preservation of adverse Microgrid finding).
   - Spot-check `THEORY_PROOFS_THEOREMS_1_TO_4.md` for mathematical accuracy (Ville proper scale-mixture martingale proof, working mixture variance, one-sided empirical stress, standardized C units, post-R3 line numbers).
5. **Verdict**:
   - Classify any findings strictly into `P0` (blocking bugs/cheating/bundle mismatch before Gate A), `P1` (non-blocking minor issues), or `P2` (advisory scientific risks to monitor).
   - Conclude with exact `P0_COUNT = <N>` and `AUDIT_VERDICT = PASS | FAIL`.
