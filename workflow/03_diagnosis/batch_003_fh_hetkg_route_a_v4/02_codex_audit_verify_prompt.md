# Tier-L Post-Build Confirmation Audit — Round 3 `FH-HetKG` v4 P0 Closure (`4b15295`)

**Role**: Independent `read-only` Forensic Auditor (`gpt-6.3-astra`, `ultra`). Reply strictly in **English**.

**Scope**: Independently verify that commit `4b15295` cleanly closes all 4 P0 findings (`P0-01`..`P0-04`) and the requested P1 findings (`P1-01, P1-02, P1-04, P1-05, P1-06, P1-07`) from `02_codex_audit.md` and `neon_astra_v4_p0_fix_prompt.md`, without introducing any new P0 bugs or protected-file edits.

Check directly against `4b15295`:
1. **`P0-01`**: Online tilt update in `surrogate_v4.py` uses observed probit curvature + location uncertainty attenuation + penalized-objective damping; `g = -8.2` unexpected exceedance stays bounded and non-decreasing.
2. **`P0-02`**: `predict_chance` + `whole_block_plan` combine Gaussian-null and alternative channels coherently by component weight `w`; when `w -> 0`, `whole_block_plan` and `opening_scores` match `use_tail_gp=False` to `< 1e-8`.
3. **`P0-03`**: `runner_v4.py` and `analyze_v4_dev_on_hpc.py` validate variant configs AND immutable `v4_source_sha256` across records, resumes, and `.done.json` receipts.
4. **`P0-04`**: `Ordinal.law` and `bin_logprob` are numerically stable without overflow/NaN at extreme `|H| = 40` and on live `ED-Staff-24` / `Microgrid-BESS-24` `B=300` runs.
5. **`P1-01, P1-02, P1-04, P1-05`**: Uncentered Nyström residual variance restored in `_eta` and `_field`; prequential tail scoring integrates location & tail uncertainty; `_shortlist` no longer prunes complementary backups (`(0.10,0.10), (0.11,0.20), (0.20,0.11)` selects `0.6432`); full dyadic horizon grid through `H`.
6. **Zero Cheating & Tests**: Zero modified files in protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `cluster/fh_hetkg_dev_20261227/`); `dev_panel_705.json` uses strictly dev seeds `100..104` and `slurm_node001..006`; `pytest s_hetmoo_2026/s_hetmoo_v4/test_fh_hetkg_v4.py -q` passes 100%.

Output strictly:
- **Verdict**: `PASS` (`P0 Count: 0`) or `FAIL` (`P0 Count: N` with exact `file:line`).
- Concise verification table for `P0-01`..`P0-04`, `P1-01`..`P1-07`, and protected-file / pytest status.
