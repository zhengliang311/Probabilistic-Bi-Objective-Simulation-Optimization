**All four P0s and three requested P1s are fixed.** P1-3 remains unchanged to preserve frozen v2 backbone parity.

### Verification

- **96/96 tests passed**, zero warnings, exit 0, 150.94 s.
- All seven audit counterexamples have explicit regression coverage.
- **0/20 protected directories modified.**
- All 801 tail fits converged, including one MG retry. Zero cache rebuilds and terminal fallbacks.

### B=300 runtime

Seed 100, one BLAS thread, sequential local profiles.

| Problem | Pass 6 | Fixed | Change |
|---|---:|---:|---:|
| ED | 45.919 s | 27.922 s | −39.19% |
| MG | 33.512 s | 20.451 s | −38.97% |
| RZ | 15.544 s | 13.232 s | −14.88% |
| **Mean** | **31.658 s** | **20.535 s** | **−35.14%** |

All three completed below their historical baselines. Single-run comparisons cannot isolate host-load variation.

The native solver and snapshot format remain unchanged. Local tiled and monolithic regret summaries matched. GCC was unavailable, so offline verification used Python. The 79 remote shards remain untouched.

**Local clearance passed. Stage A1 remains pending the outstanding Stage A0 evidence.**

[Full repair and verification report](</E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_p0_fix_report.md>)

