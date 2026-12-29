# Round 16 · RPR-HetKG Pass 5

**Local B=800 fell from 187.72 to 130.60 s (−30.43%). B=300 fell from 38.64 to 26.08 s (−32.50%).** The Slurm gate remains unverified.

Six sequential A11 profiles exited 0 on Windows, Python 3.13.12, one BLAS thread, using `stageA0_verify.py --stage profile --seed 100 --problem NAME` and `--quick` for B=300. Times are seconds. [Pass 4](codex_v8_pass4_report.md) supplies the historical local baseline.

| Problem | B | Pass 4 | Pass 5 | Kernel fit | Prediction | Acquisition | Switch rows | Owen moment terms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 | 300 | 35.395 | 28.322 | 4.62 | 9.02 | 8.19 | 24,458 | 1,731,920 |
| Microgrid-BESS-24 | 300 | 53.341 | 35.157 | 1.94 | 15.58 | 13.00 | 32,623 | 2,580,010 |
| Het-RZDT2 | 300 | 27.171 | 14.758 | 0.56 | 5.22 | 6.28 | 15,552 | 1,710,975 |
| ED-Staff-24 | 800 | 269.072 | 205.767 | 47.30 | 59.96 | 34.78 | 102,731 | 6,155,001 |
| Microgrid-BESS-24 | 800 | 212.442 | 144.561 | 19.24 | 57.49 | 33.81 | 90,005 | 7,385,275 |
| Het-RZDT2 | 800 | 81.642 | 41.458 | 2.77 | 13.59 | 16.68 | 56,462 | 5,516,406 |

All 2,991 decisions used 1,600 proposals before deduplication and three distinct origins. All 3,102 tilted fits converged, ten on retry. Zero cache rebuilds or terminal fallbacks occurred. The 105 paid audits, unique-site counts, 15/25 refits, basis competition, safeguard and horizons 1/2/4/8 were preserved.

## Timing decisions

- Raw and polish pools share linear terms across three GPs. At 500/625/750 sites, indexed triangular sqrt/exp took 3.29/5.55/8.09 ms versus 1.44/2.22/3.13 ms on full arrays. SYRK with 64-row strips cut the complete kernel and derivatives from 3.04/5.72/8.85 to 2.23/3.52/5.28 ms. At 750 sites, contiguous `W @ Z` took 1.18 ms versus 1.25 for SYMM.
- Both experts share orders 16/8, refining through 256 and quadrature. Standalone order remains 48. Near an atom, two even rules agreed at 0.5 instead of 0.49586639. Narrow transitions now use direct quadrature.
- Tail shortcuts preserve log pricing. On 1,600 × 36 arrays, masked EI cut 4.22 to 1.83 ms at 86% tail entries. At 2.5% the mask check cost 0.19 ms. Compaction requires over 25% outside ±9 SD.

**Four chords** minimized combined B=300 prediction and acquisition time. Development runs agreed on every selected action. Three rotating repeats at ten states per problem confirmed the combined advantage despite slower ED screening.

| Chords | MG s | ED s | Total s | MG mean of medians, ms | ED mean of medians, ms |
|---:|---:|---:|---:|---:|---:|
| 2 | 41.267 | 19.600 | 60.867 | 142.78 | 74.62 |
| 3 | 43.039 | 24.672 | 67.711 | 131.02 | 75.33 |
| 4 | 32.870 | 24.421 | 57.291 | 127.49 | 76.55 |

## Verification

**80 passed, zero warnings, exit 0 in 78.63 s** with `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py`. Zero false prunes observed across 208 random 1,600-opening menus, four fitted 96-site cases and tested real pools. Six additional ED/MG states matched exhaustive winners, horizons and origins across chord counts. Kernel symmetry, admission, tail and EI checks passed at 1e−13, 1e−10, 1e−16 and 1e−15.

All live arms remain Python/NumPy/SciPy. Only offline `_reference_draws` loads the C hull solver. Legacy snapshots reconstruct witnesses once. Temporary MinGW GCC 5.3 matched Python within **2.22e−16 on 111 fixture draws** and exactly on 24 additional 483-site draws. Three concurrent cold starts compiled one library. Four focused tests passed on both backends. The full suite used the Windows fallback.

**0/20 protected directories changed.** Scoped `git diff --stat HEAD` was empty and file sizes and modification times held. Five pre-existing untracked bundles remain.

## Limitations

Local times are single runs under variable load. Exhaustive repricing covered fixed states. No Slurm jobs were submitted. Pass 4 measured 111.09 s there. The Pass-5 <100 s gate, <92 s target and full A0.3b turnaround await cluster measurements.
