## Cycle 1 repair results

**All four P0 fixes, P1-B, P1-C and the K=4 partition are implemented. All 62 tests passed with zero warnings. Both controllers met the pooled timing target of 70 seconds.**

**Over-replication improved on HD-Skewed-20 but remains unresolved on Het-RZDT2.** The original binary constraint-information bottleneck is removed. The measured allocation behavior still requires further investigation.

### 1. Repair verification

| Finding | Result | Verification |
|---|---|---|
| P0-A | PASS | Raw-unit quadrature replay within `1e-15`, including singleton deletion and selected Het-RZDT2 jobs |
| P0-B | PASS | All eight specified adversarial probabilities within `6e-10`, zero eligibility disagreements |
| P0-C | PASS | All listed record mutations rejected by both validators |
| P0-D | PASS | `np.timedelta64(100,"ns")` rejected at all three interfaces |
| P1-B | PASS | Positive Schur remainders for both steep-tilt witnesses |
| P1-C | PASS | Degenerate tilted atoms have consistent feasibility labels and calibrated masses |
| K=4 Path A | PASS | 495 states, 87,381 ordered tree nodes, exact stopping agreement |
| K=4 Path B | PASS | 2,240 exhaustive branch comparisons within `1e-12` |

The fitted AlwaysTilt admission probability corrected from `0.751734252065` to **`0.740728561333`**, correctly excluding the site at the 0.75 threshold.

The rare-tail log probability was `-873.3260090006593`.

An additional broad-location intermediate-tilt regression caught a separate eligibility crossing. Adaptive one-dimensional integration for fixed scale and slope corrected it to `0.7500586643284484`.

### 2. Mandatory pytest

```powershell
pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v
```

```text
collecting ... collected 62 items
======================== 62 passed in 74.72s (0:01:14) ========================
```

Exit code `0`. **Zero warnings.** All 12 optimizer variants passed.

### 3. Six-problem sanity check — B=300, seed 100

All twelve runs completed exactly 300 paid evaluations. Every run recorded zero support failures and zero rebuild interruptions.

Operational problems used 1,000 OOS scenarios and strict OOS HV/CVR. Synthetic problems used analytical HV ratios and CVR.

#### FH-HetKG — Path A

| Problem | HV | CVR | U_beta | n_seq_rep | n_unique | fe | lam | det | RMSE | Wall (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| ED-Staff-24 | 0.533900 | 0.333333 | 0.180040 | 42 | 252 | 91 | 1.000000 | T/F | — | 34.8517 |
| Microgrid-BESS-24 | 0.009395 | 0.500000 | −0.012695 | 98 | 196 | 36 | 0.000000 | F/F | — | 21.0931 |
| Het-RZDT2 | 0.986082 | 0 | 0.533795 | **231** | 63 | 31 | 1.000000 | F/F | 0.436218 | 10.2352 |
| HD-Spectral-30 | 0.935527 | 0 | 0.507120 | 92 | 202 | 42 | 0.401576 | F/F | 0.206165 | 64.3592 |
| HD-Skewed-20 | 0.837295 | 0 | 0.495142 | **175** | 119 | 32 | 0.000000 | F/F | 1.625585 | 16.8320 |
| Homo-Null-20 | 0.925841 | 0 | 0.511679 | 152 | 142 | 32 | 1.000000 | F/F | 0.201953 | 19.3189 |

#### FH-HetKG-TwoSite — Path B

| Problem | HV | CVR | U_beta | n_seq_rep | n_unique | fe | lam | det | RMSE | Wall (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| ED-Staff-24 | 0.535518 | 0 | 0.230330 | 87 | 207 | 94 | 1.000000 | T/F | — | 21.9174 |
| Microgrid-BESS-24 | 0.006235 | 0.500000 | 0.004170 | 100 | 194 | 36 | 0.999190 | F/F | — | 28.2476 |
| Het-RZDT2 | 0.554081 | 0 | 0.299940 | **236** | 58 | 37 | 1.000000 | F/F | 0.465654 | 6.1834 |
| HD-Spectral-30 | 0.804967 | 0 | 0.436348 | 52 | 242 | 42 | 0.661116 | F/F | 0.157857 | 54.8785 |
| HD-Skewed-20 | 0.938285 | 0 | 0.554863 | **127** | 167 | 32 | 0.716309 | F/F | 1.759418 | 22.5016 |
| Homo-Null-20 | 0.916764 | 0 | 0.506663 | 83 | 211 | 32 | 1.000000 | F/F | 0.168426 | 29.2143 |

`fe` denotes first eligible step. `det` lists the deterministic-mode indicators for objectives 1 and 2. RMSE denotes constraint log-variance RMSE.

#### Replication diagnosis

| Problem | Reported K=3 nrep | K=4 Path A sequential repeats | K=4 Path B sequential repeats |
|---|---:|---:|---:|
| HD-Skewed-20 | 206 | 175 | 127 |
| Het-RZDT2 | 240 | 231 | 236 |

Neither controller produced a six-or-more-draw episode containing exclusively bin 1 on either problem.

The remaining Het-RZDT2 concentration has two distinct sources.

- **Path A** spent 42 repeats continuing newly opened sites and 189 repeats revisiting previously paid sites.
- **Path B** spent 196 evaluations on planned suffixes, accounting for most of its 236 sequential repeats.

Path A retained excellent Het-RZDT2 HV at `0.9860821609065592`. Path B reached only `0.5540810552944155`.

The K=4 information improvement alone is insufficient to resolve this allocation behavior.

### 4. Mandatory pooled timing — B=800, seed 100

Single-threaded BLAS, sequential execution, Windows 11, Python 3.13.12, NumPy 2.4.3, SciPy 1.17.1, OpenBLAS Haswell.

| Problem | Path A wall (s) | Path B wall (s) |
|---|---:|---:|
| ED-Staff-24 | 112.3107805000036 | 76.78177750000032 |
| Microgrid-BESS-24 | 64.33175269997446 | 64.59662809997099 |
| Het-RZDT2 | 26.479169900005218 | 21.191231599950697 |
| **Pooled mean** | **67.7072343666611** | **54.189879066640664** |
| Strict `<100 s` | **PASS** | **PASS** |
| Target `≤70 s` | **PASS** | **PASS** |

All six runs completed exactly 800 paid evaluations. All commitment and delivery histograms reconciled. There were zero support failures and one rebuild interruption on Path A ED-Staff-24.

Timing command exited `0`.

### 5. Pilot builders and protected directories

Both requested builders exited `0`.

```text
ident_panel_360.json: 360 runs, 9 cells, 24 Slurm shards
SOURCE_MANIFEST_SHA256.json: 55/55 frozen dependency hashes match, 55 tracked files, 9 v7 files pending tracking
V7_SOURCE_SHA256 = cc7b2f60e9c660e3030521696fad346d8ff11f03015db5f41edcd950b3afe9c8
In-memory build only. No files written.
```

```text
dev_panel_960.json: 960 runs, 17 cells, 60 Slurm shards
SOURCE_MANIFEST_SHA256.json: 55/55 frozen dependency hashes match, 55 tracked files, 9 v7 files pending tracking
V7_SOURCE_SHA256 = cc7b2f60e9c660e3030521696fad346d8ff11f03015db5f41edcd950b3afe9c8
In-memory build only. No files written.
```

**Protected-directory verification passed.** All 14 directories exist. `git diff --name-only HEAD -- <14 protected dirs>` returned empty output, exit `0`. The three pre-existing untracked source bundles remain untouched.

Only six whitelisted files were edited.

- `surrogate_v7.py`
- `allocation_v7.py`
- `optimizer_v7.py`
- `runner_v7.py`
- `test_fh_hetkg_v7.py`
- `analyze_v7_dev_on_hpc.py`

### 6. Remaining limitation and next decision

The requested numerical witnesses and implementation regressions pass. General intermediate-tilt integration with uncertain scale and slope remains a finite quadrature approximation.

**The next scientific issue is Het-RZDT2 replication concentration**, particularly Path A's repeated selection of existing sites and Path B's long committed suffixes. I recommend diagnosing their continuation values against fresh-opening alternatives before dispatching the identification panel.

No replication caps, benchmark-specific rules, or additional policy modifications were introduced. No server tasks, confirmation seeds, exports or Git commits were initiated.

