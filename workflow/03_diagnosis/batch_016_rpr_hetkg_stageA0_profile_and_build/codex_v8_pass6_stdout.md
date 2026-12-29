Implemented Pass 6 within the seven-file whitelist. **82 tests passed, zero warnings, and 0/20 protected directories changed.**

### Live A11 performance

Local single-threaded benchmarks, seed 100, in seconds.

| Problem | Budget | Pass 4 | Pass 5 | Pass 6 |
|---|---:|---:|---:|---:|
| ED-Staff-24 | 300 | 35.40 | 28.32 | 45.92 |
| Microgrid-BESS-24 | 300 | 53.34 | 35.16 | 33.51 |
| Het-RZDT2 | 300 | 27.17 | 14.76 | 15.54 |
| ED-Staff-24 | 800 | 269.07 | 205.77 | 202.84 |
| Microgrid-BESS-24 | 800 | 212.44 | 144.56 | 134.75 |
| Het-RZDT2 | 800 | 81.64 | 41.46 | 46.09 |
| **Mean B=800** | | **187.72** | **130.60** | **127.89** |

B=800 improved by 2.07%. B=300 regressed by 21.39%.

### Offline A0.3b

- **74× faster** on 768 local ED fraction-4 draws, from 5.390 to 0.073 ms/draw.
- Maximum numerical error of **2.22 × 10⁻¹⁶** across 2,649 additional fixtures.
- Action-range sharding implemented. The 2×2 tiled merge matched monolithic estimates bit for bit.

All five live arms remain pure Python/NumPy/SciPy. All 2,991 decisions preserved 1,600 proposals and three distinct origins. Parent replay passed, all 3,102 tail fits converged, and exhaustive comparisons found zero false prunes.

**Slurm acceptance remains unverified.** The latest measured Slurm mean is still 105.46 s from Pass 5. No remote jobs were submitted. The offline speedup uses local draws and excludes posterior construction and scheduling overhead.

[Full Pass 6 report](workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass6_report.md)