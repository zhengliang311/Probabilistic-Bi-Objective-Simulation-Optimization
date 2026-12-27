# FH-HetKG v7.1 — Build complete

**All nine authorized files have been implemented. All 93 tests passed with zero warnings.** The identification manifest, frozen dependencies, accounting checks and pooled runtime target passed local verification.

| Verification | Result |
|---|---|
| Authorized new files | 9/9 |
| Existing tracked files modified | 0 |
| Protected directories modified | 0/16 |
| Pytest | 93 passed, 0 warnings |
| Identification panel | 360 runs, 24 shards |
| Full development panel | 1,130 runs, 60 shards |
| Frozen dependencies | 55/55 matched |
| Flagship B800 mean | **55.406 s** |
| Four-run B800 mean | **65.737 s** |
| Support failures | 0 |
| Accounting errors | 0 |
| Rebuild interruptions | 0 |

**Disposition — Ready for independent source audit.** No commit, bundle export, cluster submission or blind-seed execution occurred.

## 1. Implementation

The new source directories are:

- [s_hetmoo_v7_1](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/>)
- [fh_hetkg_v7_1_dev_20261227](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/>)

The implementation includes analytic objective integration, targeted four-bin admission refinement, canonical PSD factorization, centered integer and LP stopping, FirstSign conditioning, complete two-stage omission accounting, moment-shrinkage tilt, conditioned kernel fitting, reciprocal admission integration, fixed-cavity Gaussian updates and calendar-order delivery validation.

All 14 variants are registered. The full development manifest preserves the existing five-cell NoBasis scope.

**Final `V71_SOURCE_SHA256`**

```text
9256b225bf23a0b9fa264d32ce2e29bf17abbcf9cce8bb9f8ac12d1e7d88b88f
```

The final test suite, dry runs and timing probes used this same six-file source identity.

## 2. Numerical verification

All seven verification groups passed.

| Verification group | Result |
|---|---|
| Constraint partitions, posterior martingale, PSD orientation and singular support | PASS |
| 640 self-deletions, analytic areas and FirstSign averaging | PASS |
| 495-state DP versus 87,381 ordered nodes, integer and LP verification | PASS |
| 56 Microgrid prefixes, flat ties, subnormal rewards and hidden marginal prices | PASS |
| Moment shrinkage, admission witnesses, covariance ranks and Gaussian block updates | PASS |
| Kernel gradients, affine support, interpolation and projected KKT qualification | PASS |
| Calendar mutations, seed isolation, frozen masks, smoke runs and panel integrity | PASS |

The objective-information witness reproduced the required ordering:

\[
0.200000 < 0.224802 < 0.235195.
\]

The three P1-E threshold witnesses produced:

| Witness | Admission probability | Classification |
|---|---:|---|
| N | 0.750001101148 | Admit |
| D | 0.748138297861 | Reject |
| P | 0.749593253390 | Reject |

All 15 prior admission cases passed, including the original C1 and C2 correlated covariance fixtures recovered from the local audit history.

### Exact pytest stdout

```text
........................................................................ [ 77%]
.....................                                                    [100%]
93 passed in 21.72s
```

Process elapsed time was **22.459 s**, exit code `0`. Bytecode and pytest cache writes were disabled.

## 3. Final B800 timing and sanity probes

All four runs used seed `100` and single-threaded BLAS. Operational HV and CVR use the frozen 1,000-scenario held-out evaluator. Synthetic HV is the analytic reference ratio.

| Problem | Arm | HV | CVR | Unique | Sequential repeats | Final λ | Wall time |
|---|---|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 | Full | 0.607997 | 0 | 475 | 319 | 1 | 83.536 s |
| Microgrid-BESS-24 | Full | 0.014374 | 0 | 348 | 446 | 1 | 56.758 s |
| Het-RZDT2 | Full | 0.838503 | 0 | 130 | 664 | 0 | 25.923 s |
| ED-Staff-24 | FirstSign | 0.611226 | 0.090909 | 484 | 310 | 1 | 96.730 s |

| Problem / arm | Selected fit nonconverged | Fixed fallbacks | Global LP gap mean | Unresolved admission |
|---|---:|---:|---:|---:|
| ED Full | 0 | 0 | 1.777538e−05 | 0 |
| Microgrid Full | 0 | 0 | 7.229438e−07 | 0 |
| RZDT2 Full | 0 | 0 | 3.919948e−05 | 0 |
| ED FirstSign | 1 | 1 | 1.689338e−05 | 0 |

**Both pooled runtime measures passed the 100-second target.** Every individual final timing was also below 100 seconds.

<details>
<summary>Exact timing-probe stdout</summary>

```text
B=800 seed=100 BLAS=1 9256b225bf23a0b9fa264d32ce2e29bf17abbcf9cce8bb9f8ac12d1e7d88b88f
case arm HV CVR n_unique n_seq_rep lambda_final selected_fit_nonconverged_count global_lp_gap_mean wall_time_sec support_failures accounting_errors fixed_fallbacks admission_unresolved
ED-Staff-24 FH-HetKG-FirstSign 0.6112264870054264 0.09090909090909094 484 310 1.0 1 1.6893375505064786e-05 96.73048119997839 0 0 1 0
ED-Staff-24 FH-HetKG 0.6079966178541177 0.0 475 319 1.0 0 1.777537961565344e-05 83.5360741999466 0 0 0 0
Microgrid-BESS-24 FH-HetKG 0.014373668448994943 0.0 348 446 1.0 0 7.22943759291876e-07 56.75847239996074 0 0 0 0
Het-RZDT2 FH-HetKG 0.8385034994357738 0.0 130 664 0.0 0 3.919947585987421e-05 25.9225495000137 0 0 0 0
flagship mean 55.40569869997368 four-run mean 65.73689432497486
```

Exit code `0`.

</details>

## 4. Manifest dry runs

### Identification panel

```powershell
python -B s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_ident_pilot.py
```

Exact stdout:

```text
ident_panel_360.json: 360 runs, 9 cells, 24 Slurm shards
SOURCE_MANIFEST_SHA256.json: 55/55 frozen dependency hashes match, 55 tracked files, 9 v7.1 files pending tracking
V71_SOURCE_SHA256 = 9256b225bf23a0b9fa264d32ce2e29bf17abbcf9cce8bb9f8ac12d1e7d88b88f
{"blas": [{"architecture": "Haswell", "filepath": "D:\\miniconda3\\Lib\\site-packages\\numpy.libs\\libscipy_openblas64_-4bb64bb73b19ae7523581172b5c4a821.dll", "internal_api": "openblas", "num_threads": 1, "prefix": "libscipy_openblas", "threading_layer": "pthreads", "user_api": "blas", "version": "0.3.31.dev"}, {"architecture": "Haswell", "filepath": "D:\\miniconda3\\Lib\\site-packages\\scipy.libs\\libscipy_openblas-64eda39e79589aedb16f58e5547eb599.dll", "internal_api": "openblas", "num_threads": 1, "prefix": "libscipy_openblas", "threading_layer": "pthreads", "user_api": "blas", "version": "0.3.30"}], "cpu": {"affinity": null, "logical_cpus": 8, "machine": "AMD64", "model": "Intel64 Family 6 Model 189 Stepping 1, GenuineIntel"}, "numpy": "2.4.3", "platform": "Windows-11-10.0.26200-SP0", "python": "3.13.12", "scipy": "1.17.1"}
In-memory build only. No files written.
```

Elapsed **1.128 s**, exit code `0`.

The full development dry run also passed in **1.050 s**, producing 1,130 runs across 17 cells and 60 shards in memory.

The nine pending files are expected before Neon commits them. The export path requires all 64 source files to be tracked.

## 5. Remaining findings

Three findings should accompany the audit.

- **Historical menu reproduction.** The archived Linux verification contains 473 retained rows. Both available Windows Python environments reconstructed 472, with the single difference at Het-RZDT2 seed 103. All 472 locally reconstructed rows had finite log gains. Fourteen required underflow diagnostics. Maximum posterior martingale error was `2.88658e-15`. Exact reproduction of the remaining historical row is unverified.
- **Kernel convergence.** Additional conditioned starts eliminated the observed flagship fixed fallbacks. ED FirstSign retained one explicitly recorded fallback under the unchanged `1e-3` projected KKT criterion.
- **Scientific performance.** The three flagship seed-100 HV results fall below their respective Phase-1 targets. FirstSign improved ED HV by approximately 0.00323 while increasing CVR to 0.09091. The five-seed identification panel is needed to evaluate the registered comparisons.

## 6. Git integrity

`git diff --stat HEAD` returned no output. Explicit enumeration confirmed exactly nine files in the two new directories.

The pre-existing untracked archives and workflow entries remain unchanged.

<details>
<summary>Exact git status --short stdout</summary>

```text
?? s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/source_bundle_fh_hetkg_v5_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/
?? s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/source_bundle_fh_hetkg_v7_ident.tar.gz
?? s_hetmoo_2026/s_hetmoo_v7_1/
?? workflow/.loop_state_code.lock
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/dev_panel_resume_18_tasks.jsonl
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/dev_panel_resume_2_r4.jsonl
?? workflow/03_diagnosis/batch_002_dev_pilot_100_104/dev_panel_resume_2_tasks.jsonl
?? workflow/03_diagnosis/batch_003_fh_hetkg_route_a_v4/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_004_v4_pre_pilot_gate_clear/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_005_v4_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_006_fh_hetkg_v5_route_a_and_b/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_readonly_audit_prompt.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_readonly_final_prompt.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_readonly_reaudit_prompt.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_p0afix_stdout.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_p0fix_stdout.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_patch_stdout.md
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_stdout.md
?? workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/attachments/FH_HetKG_v7_Verification_extracted/
?? workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/00_round_prompt_injection.md
?? workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/03_web_diagnosis.md.meta.json
?? workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments/FH_HetKG_v7_1_Verification_extracted/
?? workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/
?? workflow/PROJECT_STATE.md
?? workflow/loop_active.json
?? workflow/loop_state_code.json
?? workflow/relay_config.json
```

Elapsed **0.546 s**, exit code `0`.

</details>

**Final status:** Implementation and local verification complete. The independent audit, Neon commit, export and subsequent identification dispatch remain pending. Blind confirmation seeds remain sealed.

