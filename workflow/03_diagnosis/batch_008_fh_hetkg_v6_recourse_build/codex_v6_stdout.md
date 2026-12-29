**FH-HetKG v6 is built and locally verified.** All 13 whitelisted files were created. Protected directories remain unchanged.

- **Pytest:** 40 passed, 0 warnings.
- **Build:** 705 runs, 45 shards, one canary, 56/56 frozen dependency hashes matched.
- **Smoke diagnostics:** 20/20 completed at full budget.

### Timing · B=800, seed 100

| Problem | Seconds |
|---|---:|
| ED-Staff-24 | 85.704751 |
| Microgrid-BESS-24 | 35.329460 |
| Het-RZDT2 | 28.070928 |
| **Pooled mean** | **49.701713** |

The local `<100 s` target passed.

### Starvation · B=800

| Problem | Seed | First eligible | Repeats | Eligible | Abandoned | Exceptions | Switches |
|---|---:|---:|---:|---:|---:|---:|---:|
| ED | 103 | 54 | 157 | 429 | 552 | 0 | 1 |
| Microgrid | 101 | Never | 553 | 0 | 109 | 8 | 2 |
| Microgrid | 103 | Never | 516 | 0 | 136 | 4 | 1 |

**Microgrid starvation persists.**

### Spectral · B=500

| Seed | Flagship RMSE | OptAnchor RMSE |
|---|---:|---:|
| 100 | 0.408053 | 0.116954 |
| 101 | 0.499526 | 0.776312 |
| 102 | 1.230359 | 0.345576 |
| 103 | 1.402745 | 0.180044 |
| 104 | 0.175717 | 0.413195 |
| **Mean** | **0.743280** | **0.366417** |

Both arms selected the spectral basis 5/5 times. Both missed the 0.33 target.

### Tail switch · B=500, seed 100

| Problem | Arm | D_tail | HV ratio | CVR |
|---|---|---:|---:|---:|
| Homo-Null | Flagship | 0.018406 | 0.946517 | 0 |
| Homo-Null | AlwaysTilt | −0.053165 | 0.936325 | 0 |
| HD-Skewed | Flagship | 0.228063 | 0.967179 | 0 |
| HD-Skewed | AlwaysTilt | −0.019120 | 0.965212 | 0 |

All four ended with tilt active and one switch.

The [full build report](workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md) contains verbatim outputs, timing breakdowns, trend diagnostics, 40 inference exceptions and 75 nonconverged fit phases. It also documents the corrected rare-integral boundary and Gaussian objective variance update.

**V6_SOURCE_SHA256**

`98e7dcf468f6a5f0a6934262d6e0c833db4c1cc5cc8c5c6d49d5b754698adf47`

No HPC submission, commit, or push occurred. Confirmation seeds remain sealed.

