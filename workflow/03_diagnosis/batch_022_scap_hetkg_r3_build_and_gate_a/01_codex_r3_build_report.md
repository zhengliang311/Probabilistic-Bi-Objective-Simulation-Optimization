## Round 22 — Build and verification report

**Both R3 source bundles are built and verified.** The full pytest suite passed, including all 16 Lean proofs. Exactly nine whitelisted repository files changed during this round.

One contract exception remains. Both supplied standalone checkers exit `1` under native Windows Python because their digest calculation uses Windows path separators. Both **unmodified** checkers subsequently exited `0` under local POSIX Python with warnings treated as errors.

### 1. Core source verification

| Verification | R3-Immediate | R3-Horizon |
|---|---:|---:|
| Patch application | PASS | PASS |
| Reverse application check | PASS | PASS |
| Physical core LOC | 1,099 | 1,100 |
| Required SHA-256 | MATCH | MATCH |
| Standalone POSIX checks | Exit 0 | Exit 0 |
| Native Windows standalone checks | Exit 1 | Exit 1 |

**Immediate SHA-256**
```text
c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2
```

**Horizon SHA-256**
```text
ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b
```

Immediate was applied verbatim in the repository. Horizon was applied separately to sources exported from `80ed5dd`, preserving LF line endings.

### 2. Standalone deterministic checks

The supplied scripts use `x.relative_to(base)` when constructing their digest inputs. Native Windows produces backslashes. The canonical `scap_source_sha256()` uses forward slashes.

Both native commands failed at line 26 with `AssertionError`. I preserved the scripts and their assertions unchanged.

The successful executions used local POSIX Python 3.13.2 through Pyodide, with `PYTHONWARNINGS=error` and assertions enabled.

**Immediate output**

```text
R3 core LOC 1099 source digest matched
relative shrinkage bound and empty-cell fallback passed
channel fits, null and forward split fixtures passed
first-action horizon witness passed
first action, equal-cost exchange, common scenarios, exact isolated values [0.32240529040996563, 0.12500000000000006, 2.8096509508956445e-08]
ABC fixed-sample log loss, local-only spread isolation, plan anchors and action checks passed
extreme margin, zero-noise threshold and forecast clipping passed
rounded panel df [12, 4] 2 log e 11.83231 two-child GLR 38.777714
rounded panel df [10, 6] 2 log e -2.645063 two-child GLR 1.495969
early crossing, one spending charge, and whole-block expiry passed
Hv marginal and bitset boundary passed
hybrid units, mixture uncertainty, one-sided empirical tail and clean streams passed
18 artificial end-to-end route/control cases and two deterministic reruns passed
```

**Horizon output** passed the same checks, with these variant-specific lines.

```text
R3 core LOC 1100 source digest matched
first-action horizon witness passed
funded deletion priority, common suffix, equal-cost exchange, common scenarios, exact isolated values [0.32240529040996563, 0.12500000000000006, 2.8096509508956445e-08]
18 artificial end-to-end route/control cases and two deterministic reruns passed
```

Both POSIX executions exited `0`.

### 3. Full pytest and Lean verification

```powershell
pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py
```

Final output:

```text
collected 127 items

s_hetmoo_2026\s_hetmoo_scap\test_scap_hetkg.py ......................... [ 19%]
........................................................................ [ 76%]
..........................N=800 Het-RZDT2 12.551s, HD-Nonlin-20 35.260s, combined 47.834s
...                                            [ 99%]
s_hetmoo_2026\s_hetmoo_scap\lean\test_lean_scap.py .                     [100%]

======================= 127 passed in 76.16s (0:01:16) ========================
```

**Exit code `0`. Zero warnings.**

| N=800 single-thread check | Runtime | Evaluations |
|---|---:|---:|
| Het-RZDT2 | 12.551 s | 800 |
| HD-Nonlin-20 | 35.260 s | 800 |
| Combined | **47.834 s** | 1,600 |

Both runs passed finite-metric, budget, thread-count and slate-size assertions.

Lean version:

```text
Lean (version 4.37.1, x86_64-w64-windows-gnu, commit 6be762c4573d467cf3159beda61a8e74cc269a36, Release)
```

**16/16 Lean theorem checks passed**, including the dependency audit, with zero warnings and no `sorry`. The Lean sources remain unchanged.

### 4. Gate A and Gate B verification

Both planner variants passed in-memory manifest generation and analyzer integration checks.

| Panel | Runs | Shards | Paid calls |
|---|---:|---:|---:|
| Gate A Immediate | 50 | 10 | 29,000 |
| Gate A Horizon | 50 | 10 | 29,000 |
| Stage-2A-R3 Immediate | 200 | 40 | 104,000 |
| Stage-2A-R3 Horizon | 200 | 40 | 104,000 |

Verified both separate Microgrid canaries, planner-specific directories, exact Gate B phase names, five-node allowlists and development seed identities.

All three legacy phases generated identical manifests and task JSONL to the original builder when supplied with the same source.

**Final integrated synthetic verification output**

```text
gate_a_r3_imm 6 cells 50 rows 10 receipts (in memory)
Full - NoCross, 15 pairs +0.020000, 20 pairs -0.085000
P1-02 rejected wrong byte count and wrong row tag
stage2a_r3_imm: 200 runs -> 40 shards; src_sha=c5efcf8c48ef
stage2a_r3 20 cells 200 rows 40 receipts (in memory)
SCAP-A wins 17 pruning ceiling 17 inversions 0 min LOSO 0.403879 OUTCOMES ONLY PASS
SCAP-C wins 17 pruning ceiling 17 inversions 0 min LOSO 0.403879 OUTCOMES ONLY PASS
SCAP_R3_Gate.py synthetic schema PASS

gate_a_r3_hor 6 cells 50 rows 10 receipts (in memory)
Full - NoCross, 15 pairs +0.020000, 20 pairs -0.085000
P1-02 rejected wrong byte count and wrong row tag
stage2a_r3_hor: 200 runs -> 40 shards; src_sha=ea6bdfb99f22
stage2a_r3 20 cells 200 rows 40 receipts (in memory)
SCAP-A wins 17 pruning ceiling 17 inversions 0 min LOSO 0.403879 OUTCOMES ONLY PASS
SCAP-C wins 17 pruning ceiling 17 inversions 0 min LOSO 0.403879 OUTCOMES ONLY PASS
SCAP_R3_Horizon_Gate.py synthetic schema PASS
```

Exit code `0`. These are synthetic interface and decision-rule tests. No scientific Gate A or Gate B outcome has been established.

### 5. Verified scratch bundles

Directory:

```text
C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\
```

| Bundle | Exact bytes | Files | Internal core SHA |
|---|---:|---:|---|
| [source_bundle_scap_r3_imm.tar.gz](<C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_imm.tar.gz>) | 474,940 | 43 | MATCH |
| [source_bundle_scap_r3_hor.tar.gz](<C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_hor.tar.gz>) | 469,021 | 43 | MATCH |

Both archives were reopened and their core digests recomputed directly from compressed members. Both contain the corresponding Gate A and canary manifests, updated cluster scripts and required runtime inputs. Historical results and stale launch manifests were excluded.

Cleanup confirmed:

```text
tmp_r3_horizon_verify exists=False
tmp_scap_local_py_022 exists=False
```

No generated manifests, task JSONL or mock result files were left in the repository.

### 6. Exact Git verification

The starting checkout already contained two modified workflow files and nine untracked entries. These were preserved.

The comparison against the initial status identified exactly nine new modified paths, with zero additional paths outside the whitelist.

**`git status --short`**

```text
 M s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/analyze_scap_dev_on_hpc.py
 M s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/build_stage2_pilot.py
 M s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/run_scap_shard.py
 M s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md
 M s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py
 M s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py
 M s_hetmoo_2026/s_hetmoo_scap/runner.py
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
?? workflow/03_diagnosis/batch_022_scap_hetkg_r3_build_and_gate_a/
```

**`git diff --stat`**

```text
 .../analyze_scap_dev_on_hpc.py                     |  97 ++++++-
 .../scap_hetkg_dev_20261229/build_stage2_pilot.py  | 146 ++++++----
 .../scap_hetkg_dev_20261229/run_scap_shard.py      |  13 +
 .../s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md | 279 +++++++++++--------
 s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py  |  53 ++--
 s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py      |  23 +-
 s_hetmoo_2026/s_hetmoo_scap/runner.py              |   2 +-
 s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py     | 297 ++++++++++++++++-----
 s_hetmoo_2026/s_hetmoo_scap/variance_event.py      |  81 +++---
 workflow/loop_active.json                          |   2 +-
 workflow/loop_state_code.json                      |  54 +++-
 11 files changed, 724 insertions(+), 323 deletions(-)
```

**Whitelist-only diff**

```text
9 files changed, 674 insertions(+), 317 deletions(-)
```

`git diff --check` and the final Immediate reverse-application check both exited `0`.

No changes were introduced to `__init__.py`, `lean/`, the 24 protected directories, `ROADMAP.md`, workflow state files or batches 019–021.

### 7. Findings for Neon's independent audit

- **Microgrid adverse regression.** SCAP-A, N=500, seed 100, `n_oos=100` produced an empty terminal report, HV `0`, utility `0` and CVR `1`. On the identical final archive, maximum in-box Gaussian feasibility was `0.9999999981`, while maximum stressed feasibility was `0.1946997432`. The migrated test explicitly preserves this adverse result and verifies the Gaussian opportunity.
- **Constraint-channel attribution.** The frozen runner exposes aggregate accepted splits. The analyzer reports the requested six outcomes and paired contrasts, while leaving the separate constraint-channel crossing requirement unresolved.
- **Standalone checker portability.** Native Windows execution remains blocked by the supplied path-dependent digest assertion. The unchanged scripts passed under POSIX Python.

The theorem document has been updated for R3, including the mixture variance, PSD lift, Ville domination argument, empirical stress, planner comparison and source traceability.

**No commit, push, cluster submission or confirmation experiment was performed.** Both bundles are available for Neon's independent read-only audit.