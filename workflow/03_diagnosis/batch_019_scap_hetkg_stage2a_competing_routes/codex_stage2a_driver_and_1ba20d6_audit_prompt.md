# Independent Read-Only Audit of `HEAD 1ba20d6` — `P0-1` Closure, Theory Audit Closure & Stage-2A Slurm Driver

You are an independent **read-only** forensic auditor (`gpt-6.3-astra`, effort `ultra`, `sandbox = read-only`).

## Strictly Permitted Scope
Inspect ONLY:
- `s_hetmoo_2026/s_hetmoo_scap/{mean_proposals.py, acquisition_report.py, test_scap_hetkg.py, THEORY_PROOFS_THEOREMS_1_TO_4.md}`
- `s_hetmoo_2026/s_hetmoo_scap/lean/{SCAPTheorems.lean, test_lean_scap.py}`
- `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/{build_stage2_pilot.py, run_scap_shard.py, analyze_scap_dev_on_hpc.py}`
- `workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/02_codex_theory_lean_audit.md`

You may run read-only `git diff ecc4678..1ba20d6 --stat`, `pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py -k "proposals_no_duplicates or n800"`, `pytest -W error s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py`, and pure in-memory sanity checks on the cluster scripts (no file writes, no cluster jobs, no seeds 300..319).

## Audit Checklist
1. **Theory/Code Audit Closure (`02_codex_theory_lean_audit.md`)**:
   - `P0-1`: Confirm `mean_proposals.py:284` (`idx[:min(split, 768)]` + `.astype(int)`) eliminates duplicate global/local slice overlap AND `acquisition_report.py:237` (`min(4, len(pool))`) cleanly handles `< 4` unpaid designs including finite-lattice exhaustion (`len(pool) == 0`). Verify core physical LOC remains `<= 1,100` (`1,099`).
   - `P0-2`, `P1-1`, `P1-2`, `P2`: Confirm `THEORY_PROOFS_THEOREMS_1_TO_4.md` accurately specifies the nomination thresholds (`>1e-12`, axis-max, `>1e-14`, `<=4`), qualifies the cell rate as pre-saturation (`V69` 4-leaf cap), resolves all 3 symbol collisions (`p_i^{post}/\tilde p_i/p_i^{grd}`, `\bar y^{(1)}/\bar y^{(2)}`, `\sigma_a/\sigma_b`), and cites `M130–134` and `V15`.
2. **Stage-2A Slurm Driver & Remote HPC Analyzer (`cluster/scap_hetkg_dev_20261229/`)**:
   - **Strict Seed Isolation**: Verify ONLY dev seeds `100..104` are ever generated or accepted (`300..319` blocked at API & analyzer).
   - **Shard Completeness & Zero Overlap**: Verify `build_stage2_pilot.py` packs all `300` runs into `60` disjoint contiguous `[start, end)` ranges covering indices `0..299` with zero duplicates/gaps, and uses ONLY `slurm_node001..006` (`cpu=1`, `OMP_NUM_THREADS=1`).
   - **Source SHA-256 & Receipt Integrity**: Verify `run_scap_shard.py` checks `scap_source_sha256` against manifest, writes atomically per item, resumes idempotently without duplicate rows, and writes SHA-256-sealed receipts verified strictly by `analyze_scap_dev_on_hpc.py`.
   - **Apples-to-Apples Baseline Metric Alignment**: Check `analyze_scap_dev_on_hpc.py` comparison against `fh_dev.json` (especially: check `hv` units on synthetic vs operational problems in `fh_dev.json` vs `hv_disp` in `analyze_scap_dev_on_hpc.py`! Flag any unit mismatch between raw `hv` and `hv_ratio`!).
   - **Runtime**: Run `pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py -k "proposals_no_duplicates or n800"` and confirm combined `N=800` wall time `< 200s`!

## Output Format (English, concise)
1. **Verdict**: `PASS — 0 P0, 0 P1` or `FAIL — <N> P0, <M> P1`.
2. **Verification Table** covering every checklist item above.
3. Exact file/line minimal fixes only if any defect is found.
