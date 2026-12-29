## Round 20 result

**Implementation and deterministic qualification passed. The empirical smoke qualification remains incomplete.** Both noise-reduction targets were missed, and Microgrid admission remains unreliable.

All ten authorized files are implemented. The three core changes match `SCAP_R2_Now.patch` verbatim. No cluster jobs were submitted, no confirmation experiments or data were accessed, and no commit or push was performed.

**Deliverables**

- [Local smoke report](./workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_report.md)
- [Reproducible smoke script](./workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_and_mechanism.py)
- [Updated mathematical proofs](./s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md)
- [Updated regression suite](./s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py)

The smoke deliverables are in:

`E:\从Dell移动到X1\科研同行\谭真\OR投稿\workflow\03_diagnosis\batch_020_scap_hetkg_stage2a_r2_now_build\`

## 1. Qualification results

| Verification | Result |
|---|---|
| Patch application and exact diff comparison | PASS |
| Physical core LOC | **1,098 / 1,100** |
| Deterministic R2 checks | PASS, exit 0 |
| Full warnings-as-errors suite | **116/116 passed**, exit 0 |
| Lean 4.37.1 declarations | **16/16 passed** |
| N=800 combined runtime | **78.265 s**, below 200 s |
| R2 manifest and canary | PASS, in-memory generation |
| Unmodified R2 gate compatibility | PASS, synthetic summary |
| Local smoke execution | **14/14 completed**, 147.69 s |
| Null split suppression | **0 splits across 3 runs** |
| Non-null split activation | 2 splits across 11 runs |
| Quiet-quartile reduction ≥50% | **FAIL in both families** |

### Core LOC

The requested physical-line counting method produced:

```text
{'__init__.py': 5, 'mean_proposals.py': 284, 'variance_event.py': 362, 'acquisition_report.py': 252, 'runner.py': 195} 1098
```

Independent comparison against the supplied unified patch produced:

```text
Core changes equal the supplied unified diff: True
```

### Deterministic checks

```powershell
python -W error workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Checks.py now
```

Exact output:

```text
now core LOC 1098
relative shrinkage bound and empty-cell fallback passed
channel fits, null and forward split fixtures passed
first action, equal-cost exchange, common scenarios, exact isolated values [0.32240529040996563, 0.12500000000000006, 2.8096509508956445e-08]
ABC fixed-sample log loss, local-only spread isolation, plan anchors and action checks passed
extreme margin, zero-noise threshold and forecast clipping passed
exit=0
```

### Full pytest and Lean verification

```powershell
pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py
```

The final pytest output was:

```text
============================= slowest 5 durations =============================
78.33s call     s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py::test_n800_single_thread_runtime
32.39s call     s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py::test_lean_scap
8.73s call     s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py::test_microgrid_clamped_plateau_initialization_and_recommendations
2.58s call     s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py::test_all_ablations_common_schedule_and_costs[C]
2.57s call     s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py::test_high_eligibility_full_selector
======================= 116 passed in 137.33s (0:02:17) =======================
```

Exit code **0**, zero warnings.

| N=800 problem | Evaluations | Total time | HVr | CVR | U_cov |
|---|---:|---:|---:|---:|---:|
| Het-RZDT2 | 800 | 23.359 s | 0.968958 | 0.000000 | 0.524525 |
| HD-Nonlin-20 | 800 | 54.882 s | 0.944821 | 0.052632 | 0.574080 |

Exact timing output:

```text
N=800 end-to-end median, worst, combined wall seconds 39.12078309999197 54.88233679998666 78.26477969996631
```

The Lean executable reported:

```text
Lean (version 4.37.1, x86_64-w64-windows-gnu, commit 6be762c4573d467cf3159beda61a8e74cc269a36, Release)
```

The existing Lean test compiled the source and validated all 16 expected declarations and permitted dependencies.

## 2. Mathematical proofs

The revised proof document covers the harmonic KL minimizer, frozen-center convexity and coercivity, node-local martingale split test, calibrated probit expert, exact prequential mixture identity, unified planning marginals, and equal-cost immediate comparisons. The symbol tables and implementation references were updated.

Two mathematical qualifications are important.

- **Relative shrinkage.** The requested bound holds when \(T_C/K_C\ge10^{-12}\), as specified in the supplied review. Below that floor, the implementation floors the center calculation while retaining the raw contrast total. The revised proof gives the exact correction and a counterexample to the unrestricted bound.
- **Site guard.** The unchanged implementation uses a simultaneous Hoeffding bound. The proof describes the actual formula. An empirical-Bernstein designation would be mathematically inaccurate.

The new statistical arguments are analytical. The 16 existing Lean statements remain unchanged.

## 3. Cluster implementation and gate compatibility

The builder now supports `stage2a_r2` with:

- 20 cells × 2 routes × 5 development seeds = **200 runs**.
- **40 LPT shards**, exactly five runs each.
- Restricted `SLURM_NODES` assignments.
- The specified Microgrid B300 A100 canary.

The existing Stage-2A and Stage-2B builder outputs were compared against the original implementation in memory. Default and explicitly configured shard outputs matched.

The worker records all requested telemetry without additional simulator calls. The analyzer reports route-level and cell-level failed-only coverage, split counts, repeat behavior, mixture errors, operational report classifications, infeasible singletons and dual-island contributions.

The self-check generated an in-memory synthetic summary through the actual analyzer and executed the unmodified `SCAP_R2_Gate.py`.

```text
Stage-2A R2: 200 runs -> 40 shards; canary=1 run; src_sha=36db81197412
Synthetic schema check only
SCAP-A positive wins 17 of 17, min LOSO 0.420366 SUMMARY PASS ONLY
SCAP-C positive wins 17 of 17, min LOSO 0.420366 SUMMARY PASS ONLY
```

**Gate compatibility passed.** These are synthetic fixture outcomes. No pilot receipts, mock files, manifests or task files were persisted.

## 4. Local smoke results

The 14 requested trajectories completed using development seeds only, consuming **5,400 online simulator calls in 147.69 seconds**. Operational evaluations used the runner's standard 1,000-draw banks.

Utility improved in eight paired cases, declined in five and tied in one. CVR declined in nine cases.

### Paired terminal outcomes

Values are R1 → R2. HV is physical for operational cases and HVr for synthetic cases.

| Problem | Route/seed | U_cov | HV / HVr | CVR | R2 splits |
|---|---|---:|---:|---:|---:|
| Null 500 | A100 | .4689 → .5169 | .9451 → .9522 | .1875 → .0833 | 0 |
| Null 500 | A101 | .4332 → .4492 | .9359 → .9457 | .2500 → .0556 | 0 |
| Null 500 | C100 | .4369 → .4299 | .9442 → .9365 | .1429 → .1053 | 0 |
| Nonlin 300 | A100 | .5571 → .5852 | .9502 → .9396 | .1538 → .0000 | 0 |
| Nonlin 300 | A101 | .5621 → .5747 | .9163 → .9617 | .0833 → .0909 | 0 |
| Nonlin 300 | C100 | .5940 → .5798 | .9538 → .9310 | .0833 → .0000 | 1 |
| Spectral 300 | A100 | .3826 → .4540 | .8454 → .8537 | .4286 → .4000 | 0 |
| Spectral 300 | A101 | .0000 → .5021 | .0000 → .9263 | 1.0000 → .0000 | 1 |
| Spectral 300 | C100 | .4901 → .4784 | .9042 → .8850 | .0000 → .1429 | 0 |
| ED 300 | A100 | .1672 → .1964 | .3887 → .4566 | .0000 → .1429 | 0 |
| ED 300 | C103 | −.7821 → .2044 | .0000 → .4753 | 1.0000 → .0000 | 0 |
| Microgrid 500 | A100 | .0155 → .0038 | .0232 → .0207 | .0000 → .2500 | 0 |
| Microgrid 500 | A101 | .0000 → −.0062 | .0000 → .0155 | 1.0000 → .7500 | 0 |
| Microgrid 500 | C101 | .0000 → .0000 | .0000 → .0000 | 1.0000 → 1.0000 | 0 |

### Quiet-quartile variance diagnostic

Both estimators used identical terminal R2 archives, partitions, residual bases and site blends. The quiet quartile uses the lowest \(\lceil n/4\rceil\) physical constraint variances, with arrival ID breaking ties.

| Problem | Route/seed | Arithmetic error | Harmonic error | Reduction |
|---|---|---:|---:|---:|
| Nonlin | A100 | 4.040541 | 4.040541 | 0.00% |
| Nonlin | A101 | 2.838278 | 2.838278 | 0.00% |
| Nonlin | C100 | 0.512600 | 0.512600 | 0.00% |
| Spectral | A100 | 3.860123 | 3.860123 | 0.00% |
| Spectral | A101 | 4.891379 | 2.819054 | 42.37% |
| Spectral | C100 | 2.396531 | 2.396531 | 0.00% |

| Route A family median | Arithmetic | Harmonic | Reduction | Target |
|---|---:|---:|---:|---|
| Nonlin | 3.439410 | 3.439410 | **0.00%** | FAIL |
| Spectral | 4.375751 | 3.339589 | **23.68%** | FAIL |

Five of the six terminal constraint models retained a single leaf. On such a partition, the pooled and harmonic centers coincide. Only Spectral A101 exhibited a material center effect.

### Mechanism findings

- **Null suppression succeeded** on all three trajectories. CVR also decreased on all three.
- **Heterogeneity detection remained sparse.** Two accepted splits occurred across eleven non-null trajectories.
- **ED C103 recovered.** Utility increased by 0.986548, with two reported sites and zero CVR.
- **Spectral A101 recovered.** Utility increased by 0.502098 with zero CVR. Spectral A100 retained a CVR of 0.40.
- **Microgrid admission remains unresolved.** A101 returned eight sites, six of which were infeasible. C101 continued to abstain despite 106 optional repeat actions consuming 172 calls.
- **Mixture identity passed** across all trajectories. The maximum absolute discrepancy was \(3.979\times10^{-13}\).

The [full smoke report](./workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_report.md) includes every requested per-run mechanism diagnostic.

## 5. Git scope verification

The starting worktree already contained two modified workflow files, five untracked FH bundles, lock files and untracked workflow material. These were preserved.

The tracked diff check against `HEAD` for `runner.py`, `__init__.py`, Lean, the protected directory families, ROADMAP and batch 019 returned **exit 0 with no differences**. The scoped whitespace check also returned exit 0.

<details>
<summary>Exact git status --short output</summary>

```text
 M s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/analyze_scap_dev_on_hpc.py
 M s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/build_stage2_pilot.py
 M s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/run_scap_shard.py
 M s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md
 M s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py
 M s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py
 M s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py
 M s_hetmoo_2026/s_hetmoo_scap/variance_event.py
 M workflow/loop_active.json
 M workflow/loop_state_code.json
?? s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/source_bundle_fh_hetkg_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v5_dev_20261227/source_bundle_fh_hetkg_v5_dev.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/source_bundle_fh_hetkg_v7_1_ident.tar.gz
?? s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/source_bundle_fh_hetkg_v7_ident.tar.gz
?? workflow/.loop_state_code.lock
?? workflow/.loop_state_paper.lock
?? workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/attachments/FH_HetKG_R13_Diagnostics_extracted/aux/
?? workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/
```

The expanded batch-020 listing confirms the two new files alongside the three pre-existing prompt/report files.

</details>

<details>
<summary>Exact git diff --stat output</summary>

```text
 .../analyze_scap_dev_on_hpc.py                     | 109 +++++-
 .../scap_hetkg_dev_20261229/build_stage2_pilot.py  |  51 ++-
 .../scap_hetkg_dev_20261229/run_scap_shard.py      |  21 ++
 .../s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md | 304 +++++++++++------
 s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py  |  67 ++--
 s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py      |   2 +-
 s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py     | 364 +++++++++++++++++----
 s_hetmoo_2026/s_hetmoo_scap/variance_event.py      |  72 ++--
 workflow/loop_active.json                          |   2 +-
 workflow/loop_state_code.json                      | 152 ++++-----
 10 files changed, 801 insertions(+), 343 deletions(-)
```

The eight authorized tracked files account for 740 insertions and 250 deletions. The remaining two tracked differences were present before this task.

</details>

## 6. Decision

**Hold the pilot pending independent review.** Implementation, deterministic checks, runtime, Lean compilation and schema compatibility passed. The remaining scientific concern is whether the stringent split test leaves enough supported partitions for harmonic shrinkage to improve constraint-variance estimation. Microgrid also demonstrates that substantial repeat expenditure can coexist with unreliable admission.

The requested local comparisons used terminal R2 histories. The separate five-seed diagnostic on archived R1 histories remains unperformed. No pilot-level scientific acceptance is claimed.

