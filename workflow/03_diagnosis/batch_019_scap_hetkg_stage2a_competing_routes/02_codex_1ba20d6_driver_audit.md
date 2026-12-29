## 1. Verdict

**FAIL — 1 P0, 5 P1**

The original proposal-overlap defect is resolved, and all four requested theory corrections are present. However, the analyzer can falsely certify completion, and the combined N=800 runtime exceeded 200 seconds in both runs.

## 2. Verification table

| Checklist item | Result | Evidence |
|---|---|---|
| P0-1 — Proposal uniqueness | **PASS** | `mean_proposals.py:281–284` produces disjoint global and local index slices after deduplication. |
| P0-1 — Fewer than four unpaid designs | **PASS** | `acquisition_report.py:237–242` supports pools of size 0–3. The finite-lattice regression passed for the standard policy. |
| Exhaustion across ablations | **P1** | Opening-only policies still fail on an exhausted slate. |
| Core physical LOC ≤1,100 | **Conditional pass** | Both modified core files have zero net line change. The stated 1,099 remains unchanged if the original count is correct. |
| P0-2 — Nomination thresholds | **PASS** | Theory line 140 specifies denominator \(>10^{-12}\), axis maximum, score \(>10^{-14}\), and at most four axes. |
| P1-1 — Cell-rate qualification | **PASS** | Theory lines 241–247 specify positive Lipschitz constant, regular support, pre-saturation regime and four-leaf cap at V69. |
| P1-2 — Symbol collisions | **PASS** | Theory lines 20, 117–119, 265 and 275–278 resolve all three collisions. |
| P2 — Citation precision | **PASS** | Theory lines 548 and 555 include M130–134 and V15. |
| Lean verification | **PASS** | Exit 0, 1 passed in 7.72 s. All 16 expected dependency reports accepted. |
| Development seed isolation | **PASS within driver scope** | Builder, worker and analyzer allowlists equal `{100,101,102,103,104}`. Worker rejected 99 and 105. Analyzer rejected 105. |
| Stage-2A shard completeness | **PASS** | In-memory generation produced 20 cells × 3 routes × 5 seeds = 300 unique runs, 60 contiguous five-item shards, zero gaps or overlaps. |
| Slurm resources | **PASS** | Only nodes 001, 002, 004, 005 and 006 are eligible. CPU and thread limits equal one. |
| Source SHA-256 | **PASS** | Worker rejects a source mismatch before experiment execution. |
| Atomic writes and restart | **PASS** | Simulated interruption after two items resumed exactly three remaining items. Five unique rows, unchanged payload on subsequent retry. |
| Strict receipt verification | **P0** | Analyzer accepted incorrect shard partitioning and manifest-inconsistent rows. |
| HV metric alignment | **P1** | SCAP ratios and raw HV share the same display label. Frozen baseline units remain unverified. |
| Frozen baseline completeness | **P1** | One available baseline can be counted as beating all six. |
| Canary and incomplete analysis | **P1** | Canary produces undefined LOSO statistics. Partial merges can fail before certificate output. |
| Combined N=800 runtime | **P1** | Both executions exceeded 200 s. |

### Runtime evidence

| Execution | Het-RZDT2 | HD-Nonlin-20 | Combined wall | Exit |
|---|---:|---:|---:|---:|
| Initial | 91.08 s | 148.17 s | **239.35 s** | 1 |
| Isolated repeat | 97.58 s | 131.20 s | **228.85 s** | 1 |

Both executions passed the single-thread, 800-evaluation and 23-mandatory-block assertions. Both failed exclusively at `test_scap_hetkg.py:1421`.

The isolated execution exceeded the limit by **14.42%**.

## 3. Findings and minimal fixes

### P0 — Incorrect completion certification

**`analyze_scap_dev_on_hpc.py:23–83`**  
**`run_scap_shard.py:108–123`**

In-memory verification produced the following results.

| Input | Analyzer result |
|---|---|
| Correct 60-shard panel | `complete=True` |
| 30-shard partition against 60-shard manifest | `complete=True` |
| Incorrect receipt phase, range and completion count | `complete=True` |
| Row seed 101 under an item key specifying 100 | `complete=True` |
| Incorrect row source SHA or `n_oos` | `complete=True` |
| Modified payload without updated digest | Correctly rejected |

The worker also reused a cached `n_oos=1000` result after the manifest requested `n_oos=50`.

**Minimal fix:** Match every receipt against its manifest-defined shard, range, ordered keys and counts. Match each row's source, index, problem, budget, method, seed and `n_oos` against its expected item. Apply the same identity comparison before accepting cached rows.

### P1-1 — Opening-only exhaustion

**`acquisition_report.py:21–24,107–109,157,255–258`**

An exhausted opening-only slate reduces the horizon to zero, leaving `initial` undefined at line 157. The ZeroRep mandatory sampler can also loop indefinitely after exhaustion.

**Minimal fix:** Permit FixedStage to repeat when no openings remain. Explicitly reject infeasible ZeroRep budgets. Qualify the continuation statement at theory line 535 accordingly.

### P1-2 — Ambiguous HV units

**`analyze_scap_dev_on_hpc.py:98,121–127,137,227,234`**

The measured synthetic results demonstrate the distinction.

| Problem | Raw `hv` | `hv_ratio` | Displayed HV |
|---|---:|---:|---:|
| Het-RZDT2 | 0.964443 | 0.989788 | 0.989788 |
| HD-Nonlin-20 | 1.258389 | 0.971388 | 0.971388 |

The frozen baseline is displayed directly from `c["hv"]`. Its actual unit convention cannot be established from the permitted files.

**Minimal fix:** Explicitly distinguish raw HV from HV ratio and compare corresponding units. The current \(U_{\mathrm{cov}}\) rankings are unaffected by this display issue.

### P1-3 — Incomplete baseline comparisons

**`analyze_scap_dev_on_hpc.py:162–167,186,230–236`**

A simulated cell containing only SHetKG generated a `1/1` victory against the purported six baselines. Missing operational baselines were labeled `B=800 synth`.

**Minimal fix:** Require all six named baselines for the six-way comparison denominator. Report missing or partial baseline coverage accurately.

### P1-4 — Canary and incomplete-merge reporting

**`analyze_scap_dev_on_hpc.py:168–187,202–210,248–260`**

The single-seed canary produces `NaN` for LOSO omission of seed 100. A synthetic-only incomplete merge raises `TypeError` while formatting the missing operational mean.

**Minimal fix:** Write the merge certificate and exit 2 immediately when incomplete. Restrict full-panel ranking and LOSO statistics to complete Stage-2A panels.

### P1-5 — Runtime criterion violated

**`test_scap_hetkg.py:1394–1421`**

The isolated run spent approximately 97.22 seconds in acquisition and 91.40 seconds in reporting.

**Minimal fix:** Prioritize optimization of `acquisition_report.py:38–43,103–159,223–269`. Preserve the 200-second threshold. The available timing evidence does not establish a specific performance patch.

## Verification limitations

The permitted scope excludes `fh_dev.json`, `runner.py`, `variance_event.py` and three of the five core source files. Consequently, the frozen HV convention, independent API-level seed enforcement, variance implementation correspondence and absolute 1,099-line count remain independently unconfirmed.

No files were modified, no cluster jobs were submitted, and no seeds 300–319 were executed.