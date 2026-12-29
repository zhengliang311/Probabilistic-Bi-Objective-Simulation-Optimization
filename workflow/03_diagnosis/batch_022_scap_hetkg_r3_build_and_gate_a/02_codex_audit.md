# Independent forensic audit — SCAP-HetKG Stage-2A-R3

**PASS for the Gate A development launch.** Both planner cores match their frozen patches exactly. I found no blocking implementation defect, unauthorized protected edit, simulator leakage, or runtime bundle mismatch.

Audited against Git HEAD `80ed5dd7d4852e9a34a1722ff953339f24a501ba`.

## 1. Patch fidelity and scratch bundles

I reconstructed both patches independently from Git HEAD in memory, checked every hunk against its original context, and compared the resulting bytes with the working tree and Python `tarfile` members.

| Verification | Immediate | Horizon |
|---|---:|---:|
| Exact patch reconstruction | PASS | PASS |
| Matching patch hunks | 20/20 | 22/22 |
| Physical core LOC | 1,099 | 1,100 |
| Core SHA-256 | MATCH | MATCH |
| Archive bytes | 474,940 | 469,021 |
| Unique archive files | 43 | 43 |
| Updated cluster scripts | 3/3 | 3/3 |
| Gate A and canary manifests | PASS | PASS |

**Immediate SHA-256**
```text
c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2
```

**Horizon SHA-256**
```text
ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b
```

Only `acquisition_report.py` differs between the two reconstructed cores. Both manifests contain the correct aggregate digest and all five individual file digests.

## 2. Protected files, seed isolation and leakage

| Check | Independent result |
|---|---|
| All 24 protected directories | Zero tracked diff |
| Batches 019–021 | Zero tracked diff |
| `__init__.py`, `lean/`, `ROADMAP.md` | Zero tracked diff |
| Staged changes | Zero |
| Whitelisted implementation changes | 9 files, +674/−317 |
| Development seed enforcement | PASS |
| Hidden simulator calls | None found |
| Additional operational OOS evaluation | None found |

The complete working tree also contains two modified workflow-state files and the previously reported untracked entries. These remain outside the nine-file implementation diff.

**Seed enforcement.** `runner.py:22,38–40,60,160` enforces the allowlist before optimization or problem lookup. I independently evaluated the isolated guard from both archives. It accepted exactly `100..104` among the checked values and rejected `99`, `105`, and every `300..319`, including attempted overrides. No confirmation experiment or confirmation data was accessed.

The worker checks seeds at `run_scap_shard.py:133–135,167–169`, and the analyzer checks them at `analyze_scap_dev_on_hpc.py:120–129`. All 85 frozen baseline contrasts in each bundle contain exactly the five development seeds.

**Oracle evaluation.** `run_scap_shard.py:38–45` correctly gates archive evaluation on `hv_ratio is not None`, deduplicates paid designs, and uses synthetic feasibility and true means. The worker contains no `simulate` or `evaluate_oos` call. The normal operational OOS evaluation remains after optimization at `runner.py:169–181`.

## 3. Gate A and Gate B pipeline

I regenerated manifests and task definitions entirely in memory using each archive's actual builder and core bytes.

| Panel | Unique runs | Shards | Planned paid calls |
|---|---:|---:|---:|
| Gate A Immediate | 50 | 10 | 29,000 |
| Gate A Horizon | 50 | 10 | 29,000 |
| Gate B Immediate | 200 | 40 | 104,000 |
| Gate B Horizon | 200 | 40 | 104,000 |

All expected identities, contiguous five-run shard assignments, and planner-specific directories matched.

- **Gate A** contains 30 full SCAP-C runs and 20 NoCrossSiteVar controls across the prescribed cells.
- **Canaries** each contain exactly `Microgrid-BESS-24|B300|SCAP-C|s100`.
- **Gate B** uses exactly `phase="stage2a_r3"` with SCAP-A and SCAP-C across 20 cells.
- **Node restrictions** match `slurm_node001`, `002`, `004`, `005`, and `006` on every generated task.

Evidence is in `build_stage2_pilot.py:20–42,99–111,158–194,244–294`.

### Analyzer and frozen-gate verification

Both frozen gate scripts are byte-identical to their original evidence ZIP members.

| In-memory interface check | Result |
|---|---|
| Correct receipt and row identities | PASS |
| Incorrect `jsonl_bytes` | Rejected |
| Incorrect row `shard_tag`, with matching payload digest | Rejected |
| Three heterogeneous cells, 15 paired differences | +0.020000 |
| Four controlled cells, 20 paired differences | −0.085000 |
| R1 reconstructed summary, 300 rows | PASS |
| R2 reconstructed summary, 200 rows | PASS |
| Both frozen gates, positive interface fixture | Exit 0 |
| Both frozen gates, R2-based negative control | Exit 1 as expected |

The P1-02 repair is effective at analyzer lines `97–103,120–130`. Gate A pairs explicitly by seed at `281–285,323–341`, and all six outcome thresholds match the frozen review.

The historical compatibility checks reproduced the archived metric means with zero discrepancy. Historical raw shard merges were not rerun.

## 4. Tests and mathematical proofs

**No substantive safety or accounting invariant was weakened in the working-tree tests.**

| Invariant | Source evidence |
|---|---|
| Proper scale mixture, GLR and spending | `test_scap_hetkg.py:203–277` |
| Empirical stress and prequential scoring | `330–417` |
| Adverse Microgrid regression | `420–449` |
| Exact HV, bit 62 and slate limits | `511–545` |
| Seed rejection | `808–816` |
| A/B/C clean-stream and bitwise isolation | `1002–1109,1635–1655` |
| Standardized C basis and positive Hessian | `1232–1254` |
| N=800 accounting and runtime bound | `1689–1722` |

The Microgrid test explicitly replaces the obsolete positive-service expectation with the observed adverse result for SCAP-A, B500, seed 100, `n_oos=100`. It requires an empty report, HV `0`, utility `0`, CVR `1`, and a viable Gaussian-only alternative on the same archive.

### Proof spot-checks

The revised [theorem document](<s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md>) is mathematically consistent with the inspected implementation.

| Result | Proof lines | Assessment |
|---|---|---|
| Working mixture variance and PSD lift | 153–163 | Correct |
| Standardized box and DCT units, weighted orthogonality | 244–246 | Correct |
| Seven-scale likelihood mixture and Ville bound | 248–274 | Correct |
| Singleton innovations and one-sided stress | 372–395 | Correct |
| Prequential mixture identity | 397–402 | Correct |
| Immediate/Horizon implementation references | 699–728 | Correct |

In particular, the split proof correctly distinguishes the genuine likelihood-ratio martingale from the fitted-null statistic that it dominates. The Gaussian qualification and per-run error spending are appropriate.

## 5. Findings and limitations

### P0 — Blocking

**None.**

### P1 — Non-blocking

**P1-01 — Horizon contains stale ancillary R2 files.**

Two Horizon archive members are byte-identical to R2 HEAD.

- `test_scap_hetkg.py` still references removed `Event.beta` and `Event.cov` fields at lines 300 and 313.
- `THEORY_PROOFS_THEOREMS_1_TO_4.md` still describes the calibrated probit expert at line 343.

This follows from the prescribed isolated R2 export procedure. Neither member participates in shard execution. The Horizon archive is suitable for runtime dispatch, but its embedded tests and theory cannot establish Horizon-specific R3 verification.

**P1-02 — Standalone checker portability.**

Both supplied checkers use native path separators at lines 25–26. I independently confirmed that Windows-style separator serialization produces different digests. The canonical cluster digest is correct. Preserve the frozen checkers and use their POSIX execution evidence.

### P2 — Scientific risks

**P2-01 — Constraint-channel attribution remains outstanding.** The worker retains aggregate accepted splits and variance axes. These cannot identify a constraint-channel crossing. Analyzer line 336 correctly acknowledges the missing evidence. The separate channel attribution and unsplit replays required by `SCAP_R3_Review.md:272–274` remain necessary before promotion.

**P2-02 — Baseline comparison counts differ from formal wins.** Analyzer lines 425–430 count utility improvements over the best baseline. The frozen gates additionally require positive utility and positive HV on at least three seeds. This distinction occurs in actual R1 data. Microgrid B300 SCAP-A had zero utility and zero positive-HV seeds but exceeded the best baseline of `−0.0003858574`. Use the frozen gate's formal win count for advancement decisions.

**P2-03 — Operational abstention remains a material risk.** Preserve the adverse Microgrid regression and apply the predeclared service thresholds independently to each planner.

## 6. Final verdict

**The audited runtime artifacts are ready for the planned dual-planner Gate A short falsification, subject to the project's existing pre-experiment checks.** Gate B advancement remains contingent on the actual Gate A outcomes and independent mechanism evidence.

This audit performed no file modifications, simulations, pytest or Lean executions, Git writes, remote operations, or cluster submissions. The interface checks used exclusively in-memory fixtures. No scientific outcome is inferred from those checks.

```text
P0_COUNT = 0
P1_COUNT = 2
P2_COUNT = 3
AUDIT_VERDICT = PASS
```

