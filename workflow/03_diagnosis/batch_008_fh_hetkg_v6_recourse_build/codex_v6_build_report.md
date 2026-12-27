# FH-HetKG v6 | Round 8 local build

## Patched surrogate verification

The standardized kernel fit now uses weak log-normal priors on both amplitudes. All Gaussian states integrate location uncertainty in the variance score and Fisher information. The location update retains its conditional precision. Tilted updates are unchanged.

### Tests and build

`pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` exited 0 with zero warnings. Bytecode writes, pytest caching and external plugin autoload were disabled. The new tests checked both kernel losses against penalized REML, every gradient component against central differences (absolute error < 1e-8), recovery from log amplitudes of −12 on standardized 24D noise, and the marginal score, Fisher information and delivered covariance of both Gaussian constraint states (maximum covariance error < 1e-12).

```text
...........................................                              [100%]
43 passed in 21.68s
```

`python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` exited 0.

```text
dev_panel_705.json contains 705 runs in 45 shards (dev_panel_45_tasks.jsonl)
dev_canary_1_task.jsonl contains one separate canary for Microgrid-BESS-24|B300|FH-HetKG|s100
SOURCE_MANIFEST_SHA256.json created, 56/56 frozen dependency hashes match
V6_SOURCE_SHA256 = 16fbeed6b2c01ed80e82702a71e2a435f524eb22f22ccd27f76778afa0eafa91
```

The on-disk panel, source manifest, shard intervals and separate canary were read back successfully.

```text
Readback: 705 distinct runs, 45 disjoint shards, 56/56 frozen entries, matching v6 source ID
Canary: Microgrid-BESS-24|B300|FH-HetKG|s100
```

### B=800 timing and Microgrid eligibility

All five FH-HetKG runs completed 800 calls locally in sequence with one BLAS thread and 640 proposals before polish. Wall time includes simulation through optimizer return. The three seed-100 runs averaged **43.916 s**, below the 100 s target. Both previously starved Microgrid seeds admitted designs. Seed 101 first reached eligibility at call 460 and seed 103 at call 36. The five runs recorded zero inference exceptions and 11 nonconverged fit phases. The diagnostic command exited 0.

```text
{"python": "3.13.12", "numpy": "2.4.3", "scipy": "1.17.1", "blas": [{"internal_api": "openblas", "version": "0.3.31.dev", "num_threads": 1}, {"internal_api": "openblas", "version": "0.3.30", "num_threads": 1}]}
V6_SOURCE_SHA256 = 16fbeed6b2c01ed80e82702a71e2a435f524eb22f22ccd27f76778afa0eafa91
{"problem": "ED-Staff-24", "B": 800, "seed": 100, "arm": "FH-HetKG", "wall_time_sec": 46.416369200043846, "first_eligible_step": 290, "n_eligible": 70, "n_admitted": 8, "inference_exception_count": 0, "fit_nonconverged_count": 7}
{"problem": "Microgrid-BESS-24", "B": 800, "seed": 100, "arm": "FH-HetKG", "wall_time_sec": 49.50110860000132, "first_eligible_step": 36, "n_eligible": 229, "n_admitted": 6, "inference_exception_count": 0, "fit_nonconverged_count": 1}
{"problem": "Het-RZDT2", "B": 800, "seed": 100, "arm": "FH-HetKG", "wall_time_sec": 35.830317299987655, "first_eligible_step": 31, "n_eligible": 145, "n_admitted": 32, "inference_exception_count": 0, "fit_nonconverged_count": 0}
Pooled B800 mean (s) 43.91593170001094
{"problem": "Microgrid-BESS-24", "B": 800, "seed": 101, "arm": "FH-HetKG", "wall_time_sec": 27.239058499981184, "first_eligible_step": 460, "n_eligible": 14, "n_admitted": 1, "inference_exception_count": 0, "fit_nonconverged_count": 2}
{"problem": "Microgrid-BESS-24", "B": 800, "seed": 103, "arm": "FH-HetKG", "wall_time_sec": 40.89080279995687, "first_eligible_step": 36, "n_eligible": 137, "n_admitted": 2, "inference_exception_count": 0, "fit_nonconverged_count": 1}
```

### Scope and workspace

These are training-time checks. The B=500 diagnostics below belong to the earlier build. No OOS evaluation, cluster submission, commit or push was performed for this patch.

Across all 12 protected directories, `git status --short --untracked-files=all` matched the pre-patch status. Only the three pre-existing untracked bundles appeared. The tracked diff against HEAD was empty.

```text
?? s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/source_bundle_fh_hetkg_v5_dev.tar.gz
Protected status exit 0
Protected tracked diff exit 0
```

---

# Archived pre-patch results for 98e7dcf468

The remainder of this report records the original Round 8 build before the two surrogate fixes.

Development seeds 100–104. Local optimizer runs used the physical reference and 640 proposals before polish. The three timing runs ran serially with one BLAS thread. Each other diagnostic used one BLAS thread per local process. The six B=800 runs ended at optimizer return. The fourteen synthetic B=500 runs used the frozen post-selection evaluator, including its 1,000-site physical variance diagnostic. No operational OOS evaluation was run.

## Build and tests

`pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` exited 0 with zero warnings. Bytecode writes, pytest cache and external pytest plugin autoload were disabled.

```text
........................................                                 [100%]
40 passed in 39.47s
```

`python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` exited 0.

```text
dev_panel_705.json contains 705 runs in 45 shards (dev_panel_45_tasks.jsonl)
dev_canary_1_task.jsonl contains one separate canary for Microgrid-BESS-24|B300|FH-HetKG|s100
SOURCE_MANIFEST_SHA256.json created, 56/56 frozen dependency hashes match
V6_SOURCE_SHA256 = 98e7dcf468f6a5f0a6934262d6e0c833db4c1cc5cc8c5c6d49d5b754698adf47
```

An independent readback of the written panel, source manifest, frozen source list and task intervals exited 0.

```text
Verified 6 source modules, 56 frozen dependencies, 17 cells, 705 distinct keys, 45 disjoint shards
Seeds {100: 141, 101: 141, 102: 141, 103: 141, 104: 141}
Methods {'FH-HetKG': 85, 'FH-HetKG-AlwaysTilt': 85, 'FH-HetKG-Commit': 85, 'FH-HetKG-FixedStage': 85, 'FH-HetKG-Gauss': 85, 'FH-HetKG-Hom': 85, 'FH-HetKG-NoBasis': 25, 'FH-HetKG-OptAnchor': 85, 'FH-HetKG-Unrep': 85}
Canary Microgrid-BESS-24|B300|FH-HetKG|s100 ['slurm_node001']
Environment {"python": "3.13.12", "numpy": "2.4.3", "scipy": "1.17.1", "blas": [{"internal_api": "openblas", "version": "0.3.31.dev", "num_threads": 1}, {"internal_api": "openblas", "version": "0.3.30", "num_threads": 1}]}
```

## Timing at B=800, seed 100

The pooled mean of 49.701713 s meets the local target of less than 100 s. Times are optimizer wall seconds including simulation. The unqualified-phase lines describe the retained basis. Run counters include both banks during selection.

```text
{"python": "3.13.12", "numpy": "2.4.3", "scipy": "1.17.1", "blas": [{"internal_api": "openblas", "version": "0.3.31.dev", "num_threads": 1}, {"internal_api": "openblas", "version": "0.3.30", "num_threads": 1}]}
Unqualified phases (retained frame) ED-Staff-24 {'ard': 13}
{"problem": "ED-Staff-24", "B": 800, "seed": 100, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 15, "tail_switch_count": 3, "nonmonotone_rho_count": 0, "wall_time_sec": 85.70475089998217, "wall_breakdown": {"rebuild": 26.600076200033072, "online_update": 4.256033600366209, "candidate_pred": 40.025040399690624, "allocation": 14.014290100079961, "simulation": 0.6495780998957343, "terminal": 0.013352999987546355, "other": 0.14637949992902577}, "first_eligible_step": 69, "n_seq_rep": 133, "n_eligible": 339, "early_abandon_count": 597, "entry_count": 1, "exit_count": 0}
Unqualified phases (retained frame) Microgrid-BESS-24 {}
{"problem": "Microgrid-BESS-24", "B": 800, "seed": 100, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 0, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "wall_time_sec": 35.32946020003874, "wall_breakdown": {"rebuild": 11.673013200052083, "online_update": 3.92988420027541, "candidate_pred": 15.823707499715965, "allocation": 3.7232631993829273, "simulation": 0.10413499973947182, "terminal": 0.00483589997747913, "other": 0.07062120089540258}, "first_eligible_step": 36, "n_seq_rep": 474, "n_eligible": 1, "early_abandon_count": 282, "entry_count": 7, "exit_count": 6}
Unqualified phases (retained frame) Het-RZDT2 {}
{"problem": "Het-RZDT2", "B": 800, "seed": 100, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 0, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "wall_time_sec": 28.070928299974184, "wall_breakdown": {"rebuild": 4.980029999860562, "online_update": 3.532343201106414, "candidate_pred": 14.83483589917887, "allocation": 4.605089399265125, "simulation": 0.06268340046517551, "terminal": 0.009668699989560992, "other": 0.04627770010847598}, "first_eligible_step": 31, "n_seq_rep": 606, "n_eligible": 114, "early_abandon_count": 220, "entry_count": 1, "exit_count": 0}
Pooled B800 mean (s) 49.7017131333317
```


## Starvation at B=800

ED seed 103 entered at call 54. Neither Microgrid seed ever entered, despite hundreds of repeats. Eligibility is observed at reviews including the terminal report. A null first step means never eligible. Abandonment counts probes stopped at one call with a longer reservation.

```text
{"problem": "ED-Staff-24", "B": 800, "seed": 103, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 14, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "wall_time_sec": 111.97403440001654, "wall_breakdown": {"rebuild": 44.02662639983464, "online_update": 6.4974941003602, "candidate_pred": 45.69286619935883, "allocation": 14.54305299965199, "simulation": 0.9474236002424732, "terminal": 0.018829899956472218, "other": 0.24774120061192662}, "first_eligible_step": 54, "n_seq_rep": 157, "n_eligible": 429, "early_abandon_count": 552, "entry_count": 4, "exit_count": 3}
{"problem": "Microgrid-BESS-24", "B": 800, "seed": 101, "arm": "FH-HetKG", "inference_exception_count": 8, "fit_nonconverged_count": 3, "tail_switch_count": 2, "nonmonotone_rho_count": 0, "wall_time_sec": 26.343680099991616, "wall_breakdown": {"rebuild": 9.614519599999767, "online_update": 6.157621699152514, "candidate_pred": 9.364935600664467, "allocation": 0.987648801819887, "simulation": 0.1679295003414154, "terminal": 0.001965500006917864, "other": 0.049059398006647825}, "first_eligible_step": null, "n_seq_rep": 553, "n_eligible": 0, "early_abandon_count": 109, "entry_count": 0, "exit_count": 0}
{"problem": "Microgrid-BESS-24", "B": 800, "seed": 103, "arm": "FH-HetKG", "inference_exception_count": 4, "fit_nonconverged_count": 8, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "wall_time_sec": 28.35642079997342, "wall_breakdown": {"rebuild": 10.6538744000718, "online_update": 5.116701200429816, "candidate_pred": 11.241394999844488, "allocation": 1.1609073010622524, "simulation": 0.13430210010847077, "terminal": 0.0054076999658718705, "other": 0.04383309849072248}, "first_eligible_step": null, "n_seq_rep": 516, "n_eligible": 0, "early_abandon_count": 136, "entry_count": 0, "exit_count": 0}
```

## HD-Spectral-30 at B=500

The physical log-variance RMSE averaged **0.7432802087968371** for FH-HetKG and **0.3664165033613561** for OptAnchor. Both exceed 0.33. Both arms selected the spectral frame on 5/5 seeds. The flagship selected no constraint slopes on seeds 102 and 103, where the largest errors occurred. The third entry of each trend vector describes the constraint. With empty slope support the trace over that subspace is zero.

```text
{"problem": "HD-Spectral-30", "B": 500, "seed": 100, "arm": "FH-HetKG", "inference_exception_count": 1, "fit_nonconverged_count": 1, "tail_switch_count": 3, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 57, "logvar3_rmse": 0.4080532066831297, "trend_info_R_b": [0.0, 0.0048338693559439715, 0.0285310696482559], "trend_ntrend": [0, 2, 5]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 101, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 0, "tail_switch_count": 3, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 72, "logvar3_rmse": 0.49952648283291345, "trend_info_R_b": [0.00038524986659639235, 0.0, 0.00985725370706008], "trend_ntrend": [1, 0, 3]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 102, "arm": "FH-HetKG", "inference_exception_count": 12, "fit_nonconverged_count": 9, "tail_switch_count": 3, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 63, "logvar3_rmse": 1.2303593258483185, "trend_info_R_b": [0.0005267449471259987, 0.0, 0.0], "trend_ntrend": [1, 0, 0]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 103, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 1, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 72, "logvar3_rmse": 1.402744756579603, "trend_info_R_b": [0.0005890007508766273, 0.0, 0.0], "trend_ntrend": [1, 0, 0]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 104, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 0, "tail_switch_count": 2, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 61, "logvar3_rmse": 0.1757172720402213, "trend_info_R_b": [0.03494993183675907, 0.0, 0.010440984023089812], "trend_ntrend": [6, 0, 3]}
```


```text
{"problem": "HD-Spectral-30", "B": 500, "seed": 100, "arm": "FH-HetKG-OptAnchor", "inference_exception_count": 4, "fit_nonconverged_count": 3, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 22, "logvar3_rmse": 0.11695449469664661, "trend_info_R_b": [0.0, 0.001204719015932462, 0.006300652705344633], "trend_ntrend": [0, 1, 3]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 101, "arm": "FH-HetKG-OptAnchor", "inference_exception_count": 0, "fit_nonconverged_count": 0, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 72, "logvar3_rmse": 0.7763117047418998, "trend_info_R_b": [0.006793121086601172, 0.020371062670114896, 0.021226703345056483], "trend_ntrend": [2, 2, 4]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 102, "arm": "FH-HetKG-OptAnchor", "inference_exception_count": 4, "fit_nonconverged_count": 1, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 28, "logvar3_rmse": 0.34557645429907496, "trend_info_R_b": [0.0, 0.005862217175434828, 0.006055869786149205], "trend_ntrend": [0, 1, 3]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 103, "arm": "FH-HetKG-OptAnchor", "inference_exception_count": 1, "fit_nonconverged_count": 1, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 70, "logvar3_rmse": 0.18004445508605774, "trend_info_R_b": [0.008044739284234577, 0.00954588021229992, 0.007747522341779377], "trend_ntrend": [2, 2, 3]}
{"problem": "HD-Spectral-30", "B": 500, "seed": 104, "arm": "FH-HetKG-OptAnchor", "inference_exception_count": 6, "fit_nonconverged_count": 1, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "basis_locked": "spectral", "basis_new_sites_count": 57, "logvar3_rmse": 0.4131954079831013, "trend_info_R_b": [0.0, 0.0, 0.009495305925497272], "trend_ntrend": [0, 0, 3]}
```

## Tail selection at B=500, seed 100

All four final laws used tilt. AlwaysTilt kept tilt active with negative cumulative score differences. The policies generated their own sampling histories.

```text
{"problem": "Homo-Null-20", "B": 500, "seed": 100, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 1, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "prequential_D_tail": 0.018405576265118958, "active_tail_final": true, "hv_ratio": 0.9465170043899471, "cvr": 0.0}
{"problem": "Homo-Null-20", "B": 500, "seed": 100, "arm": "FH-HetKG-AlwaysTilt", "inference_exception_count": 0, "fit_nonconverged_count": 1, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "prequential_D_tail": -0.05316468280042483, "active_tail_final": true, "hv_ratio": 0.9363254890706607, "cvr": 0.0}
{"problem": "HD-Skewed-20", "B": 500, "seed": 100, "arm": "FH-HetKG", "inference_exception_count": 0, "fit_nonconverged_count": 7, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "prequential_D_tail": 0.22806288263371957, "active_tail_final": true, "hv_ratio": 0.9671789328744604, "cvr": 0.0}
{"problem": "HD-Skewed-20", "B": 500, "seed": 100, "arm": "FH-HetKG-AlwaysTilt", "inference_exception_count": 0, "fit_nonconverged_count": 9, "tail_switch_count": 1, "nonmonotone_rho_count": 0, "prequential_D_tail": -0.019120057804720533, "active_tail_final": true, "hv_ratio": 0.9652118089147402, "cvr": 0.0}
```

The five local diagnostic commands exited 0 with **20/20 distinct requested runs** at full budget. They recorded 40 inference exceptions across eight runs, 75 nonconverged fit phases across 15 runs and zero nonmonotone resolution increments.

## Implementation choices and limitations

- With a favorable innovation entering as `+rho Z`, admission requires `Z > -t`. The rare-option integral therefore starts at `-t`. A direct integral test includes near-unit resolution. The analytic static term is retained. Only the flexibility increment uses 27 weighted scenarios. The LP certificate applies to the realized branch of the frozen, separable portfolio.
- The initial development run stopped on an unqualified constant-variance refit. A failed refit now retains the prior qualified level and refactors on all observations. L-BFGS-B restarts measure loss relative to the restart point and restore the original objective for reporting. The KKT thresholds are unchanged.
- Before integrating location uncertainty, ED seed 100 had 414 state rollbacks and took 151.3791734 s. The first observed standardized residual was 0.82739 at location variance 0.42999 and noise variance 0.00000792. For objective responses only, the Gaussian variance score and its Fisher information now use the marginal innovation variance `V_mu + exp(T(h))`. The Gaussian location factor keeps conditional precision `exp(-T(h))`. The joint constraint site uses the full conditional likelihood. All reported timing and diagnostic rows above use this revision.
- Inference exceptions count individual state rollbacks, including shadow states. They retain the observation and trigger refitting at the job boundary. Nonconvergence counts refer to unresolved fit phases. Neither counter is a count of failed runs.
- The B=800 eligibility observations are training-time diagnostics. The paired 705 + 510 analysis, G1–G4 decisions and independent G5 reviews are pending. The development tasks were generated locally. No remote submission, confirmation simulation, commit or push occurred.

## Workspace isolation

The protected tracked diff against HEAD exited 0 across all twelve protected directories. The first three untracked archives and the pre-existing workflow entries were present before work began. Only the two v6 directories and this build report were added. The whitelist excludes a new tarball.

`git status --short` exited 0.

```text
?? s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/source_bundle_fh_hetkg_v5_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/
?? s_hetmoo_2026/s_hetmoo_v6/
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
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/
?? workflow/PROJECT_STATE.md
?? workflow/loop_active.json
?? workflow/loop_state_code.json
?? workflow/relay_config.json
```

Protected diff exit and expanded status for the two new directories and this report follow.

```text
Protected tracked diff exit 0
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/SOURCE_MANIFEST_SHA256.json
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/analyze_v6_dev_on_hpc.py
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/dev_canary_1_task.jsonl
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/dev_panel_45_tasks.jsonl
?? s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/manifests/dev_panel_705.json
?? s_hetmoo_2026/s_hetmoo_v6/__init__.py
?? s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py
?? s_hetmoo_2026/s_hetmoo_v6/optimizer_v6.py
?? s_hetmoo_2026/s_hetmoo_v6/runner_v6.py
?? s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py
?? s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py
?? workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md
```

## Round 8 P0-fix verification

`pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` exited 0 with zero warnings.

```text
..................................................                       [100%]
50 passed in 23.43s
```

- **P0-A** All three probes committed eight draws and released zero. Independent positive integrals matched the log gains for durations 2–8 within 1e-8. The neutral log value and LP upper bound were both −18520.823240. A second test preserved a rival lost on the static scale and correctly released seven draws.
- **P0-B** The Gaussian fixture recovered margins −10.98669 and −9.11950 and selected site 4. Both tails and deterministic endpoints passed.
- **P0-C** The public optimizer rejected off-panel seeds, including 300–319, before RNG construction or simulation. The whitelist excluded `runner_v6.py`, so a regression checks that its existing range and the optimizer range agree.
- **P1-B** The portfolio preferred 1.2999999 over 1.3000001. The five-term truncation erred by 1.073e-10 at −25. Including the next term kept the join monotone and the relative change below 1e-10.
- **P1-C** The B=300 fixture gave 240.4 with censoring and 200.0 among eligible runs.

`python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` exited 0 with 56/56 frozen dependencies matching. Readback confirmed the source ID, 705 distinct runs, 45 disjoint shards and the separate canary at index 241.

```text
V6_SOURCE_SHA256 = 6c15ec09fcb9fc143916a977fc2c76e2bdc082174c2cc824f98753a5f79216c1
```

Across all 12 protected directories, `git diff --exit-code 2ff08e5` exited 0 for 89 tracked files. Before and after the patch, status showed only the same three pre-existing untracked archives. No pilot dispatch, commit or push occurred.

## Round 8 final P0-A closure

Empty-front probes with zero baseline now compare gains in log space regardless of the static shift. For the audit probe `Z = (0, 0, -2.5)` at static value 0.2532811005 and shift 0, the continuation committed **8 draws and released 0**. Both `log_value` and `log_upper` matched independent quadrature at -811.7878670376494. The rival retained its log gain of -18375.614878. Separate tests confirmed preservation of a positive rival alongside a representable outside option and both logs equal to `-inf` on an all-zero branch.

`pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` exited 0 with **53 passed in 23.41s, 0 warnings**. The local builder exited 0 with 56/56 frozen dependencies matching. Readback confirmed matching source IDs, 705 distinct runs, 45 disjoint shards and the separate canary at index 241. All 12 protected directories retained their original status and the tracked diff against `2ff08e5` was empty.

`V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`
