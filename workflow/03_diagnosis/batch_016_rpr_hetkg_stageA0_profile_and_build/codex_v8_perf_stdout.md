Implemented the five optimization areas within the whitelist. **All 44 tests passed with zero warnings and zero false prunes.** All 20 protected directories remain unchanged.

### Performance results

| Benchmark | Before | After |
|---|---:|---:|
| Microgrid B=300 | 151.38 s | **51.64 s** |
| ED-Staff B=300 | — | 57.02 s |
| Het-RZDT2 B=300 | — | 39.20 s |
| Microgrid tail fitting | 10.44 s | 0.74 s |
| Pareto DP, 600 sites | 95.40 ms | 13.52 ms |

Microgrid achieved a **2.93× speedup** with 90.69% pruning. The 1,600-proposal geometry, three polish origins, refit calendar and basis competition were preserved.

**The runtime targets remain unmet.** At the 120-second local cap, ED reached 405/800 calls and Microgrid reached 442/800. Pooled Slurm performance remains unverified.

I corrected a counterexample in the proposed strip bound and retained parent arithmetic for numerically sensitive REML searches. Same-state decision equivalence passed, although the tighter solver changed the adaptive trajectory.

[Full quantitative performance report](./workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_report.md)