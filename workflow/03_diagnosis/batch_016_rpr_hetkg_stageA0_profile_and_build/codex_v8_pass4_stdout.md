**Pass 4 is implemented and locally verified. The runtime target remains unmet.**

### Performance

All six single-threaded A11 profiles completed with exit 0.

| Problem | Budget | Pass 3 | Pass 4 |
|---|---:|---:|---:|
| ED-Staff-24 | 300 | 46.22 s | 35.40 s |
| Microgrid-BESS-24 | 300 | 49.49 s | 53.34 s |
| Het-RZDT2 | 300 | 29.79 s | 27.17 s |
| ED-Staff-24 | 800 | 342.69 s | 269.07 s |
| Microgrid-BESS-24 | 800 | 261.56 s | 212.44 s |
| Het-RZDT2 | 800 | 106.19 s | 81.64 s |
| **Pooled B=800** | | **236.81 s** | **187.72 s** |

The pooled improvement was **20.73%**, leaving 37.72 seconds above the local target.

### Verification

- **74 tests passed**, zero warnings.
- All three B=300 parent replays matched, with zero rank inversions, zero rebuilds and maximum score error below \(9.79\times10^{-13}\).
- Zero observed false prunes across the tested menus.
- All 3,102 tail fits converged. Zero cache rebuilds and terminal fallbacks.
- **0/20 protected directories modified.**

### Sharding and Stage A1

Deterministic snapshot, regret-shard and merge commands are implemented. The full quick RZ development comparison produced identical sharded and monolithic summaries. The batch DP achieved approximately 3.5–3.8× speedup on 30-site fixtures.

The Stage A1 builder verified 130 distinct runs, a separate canary and 16 Slurm-only tasks. The runner and analyzer enforce development seeds and preserve A11 as the sole flagship.

Two discrepancies were resolved explicitly. The runner uses the actual frozen v7.2 evaluation functions because the named v2 evaluator is absent. The analyzer checks both requested RZ seeds 101–104 and observed parent-success seeds, since seed 101 failed island recovery at B=300.

**No cluster jobs were submitted.** Pass 4 Slurm timing, high-resolution regret and the actual 310-run survival verdict remain unverified. The requested panel also lacks the same-build FixedStage comparator mentioned in §6.

[Complete Pass 4 report](E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass4_report.md)

[Stage A1 builder](E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/build_v8_stageA1_pilot.py) · [Gate analyzer](E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/analyze_v8_dev_on_hpc.py)

The next decision requires fresh Slurm profiling and complete high-resolution A0.3b evidence before launching Stage A1.

