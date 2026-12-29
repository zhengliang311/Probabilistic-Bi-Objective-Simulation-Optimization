Implemented all five optimizations in `s_hetmoo_v8/`.

**Verification passed. The B=800 runtime target remains unmet.**

| Problem | Pass 2 B=300 | Pass 3 B=300 | Pass 3 B=800 |
|---|---:|---:|---:|
| Microgrid-BESS-24 | 51.64 s | 49.49 s | 261.56 s |
| ED-Staff-24 | 57.02 s | 46.22 s | 342.69 s |
| Het-RZDT2 | 39.20 s | 29.78 s | 106.19 s |
| **Mean** | **49.29 s** | **41.83 s** | **236.81 s** |

Microgrid B=300 was repeated after competing CPU workers finished. Both runs produced identical pruning counts.

### Verification

- **61/61 tests passed**, zero warnings.
- Zero false prunes across 208 random menus and captured real pools for all four arms.
- All 3,102 recorded tail fits converged, with zero cache fallbacks.
- **0/20 protected directories modified.**
- All six requested profiles completed with exit code 0.

The implementation includes an additional proved convex-envelope refinement and outward rounding for the Poincaré bound near extreme probabilities. Exact Owen’s T scoring remains unchanged. Large-fit REML evidence differed by up to \(1.15\times10^{-8}\) in the tested fixture, within the requested tolerance.

The next bottlenecks are dense GP prediction and ED kernel/variance fitting. Further switch pruning alone cannot achieve the target.

[Full quantitative report](./workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_perf_pass3_report.md)

All work remained local. The pooled Slurm gate remains unverified.

