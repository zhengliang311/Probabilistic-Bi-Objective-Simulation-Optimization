# Independent Read-Only Confirmation Re-Audit — Round 8 (`FH-HetKG` v6 Build)

## Audit Scope
You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any repository files. Re-verify the updated `FH-HetKG` v6 build (`V6_SOURCE_SHA256 = 6c15ec09fcb9fc143916a977fc2c76e2bdc082174c2cc824f98753a5f79216c1`) against the previous audit report (`workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/02_codex_audit.md`) and updated build report (`workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md`).

## Mandatory Re-Verification Checklist
1. Confirm **P0-A** (rare-event conditional recourse log-domain scale preservation, log-valued diagnostics, and rival preservation on `allocation_v6.py`) is fully resolved with ZERO regressions.
2. Confirm **P0-B** (exact log-domain `chance_and_event_probability` + `ndtri_exp` extreme probit margins on `surrogate_v6.py`, no `[1e-15, 1-1e-15]` ranking collapse) is fully resolved with ZERO regressions.
3. Confirm **P0-C** (fail-closed `DEV_SEEDS = range(100, 105)` enforcement at `FHHetKGOptimizer.run(seed)` BEFORE RNG construction, matching `runner_v6.py`) is fully resolved.
4. Confirm **P1-B** (`_log_positive_part` smooth monotone asymptotic tail join `< 1e-10`) and **P1-C** (`first_eligible_step_mean` `B+1` censoring in `analyze_v6_dev_on_hpc.py`) are resolved cleanly.
5. Independently verify ZERO diff in all 12 protected directories, independently recompute `V6_SOURCE_SHA256 = 6c15ec09fcb9fc143916a977fc2c76e2bdc082174c2cc824f98753a5f79216c1` + 65/65 manifest hashes + 705 items / 45 Slurm shards (`slurm_node001..slurm_node006`), and run `pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` (confirming 50/50 pass, 0 warnings).

## Output Format (English Only)
Return:
- `Verdict: PASS` or `FAIL`
- `P0 Count: <N>`
- `P1 Count: <N>`
- `P2 Count: <N>`
- Concise line-cited verification table, exact pytest output, and confirmed `V6_SOURCE_SHA256`.
