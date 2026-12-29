# Round 16 · RPR-HetKG Pass 6

**Local A11 averaged 127.89 s at B=800, down 2.07% from Pass 5. B=300 averaged 31.66 s, up 21.39%.** At B=800, ED and MG saved 2.93 and 9.81 s. RZ took 4.63 s longer. Prediction and acquisition still averaged 43.00 and 28.93 s.

## Local profiles

Six sequential Windows runs exited 0 with Python 3.13.12 and one BLAS thread. Each ran `stageA0_verify.py --stage profile --problem NAME --seed 100` with `--quick` for B=300. Times are seconds. [Pass 4](codex_v8_pass4_report.md) and [Pass 5](codex_v8_pass5_report.md) are historical local runs. Component times and unique sites refer to Pass 6.

| Problem | B | Pass 4 | Pass 5 | Pass 6 | Kernel fit | Prediction | Acquisition | Recondition | DP | Unique |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 | 300 | 35.395 | 28.322 | 45.919 | 6.13 | 14.00 | 16.13 | 1.25 | 0.95 | 294 |
| Microgrid-BESS-24 | 300 | 53.341 | 35.157 | 33.512 | 2.78 | 12.88 | 11.64 | 0.89 | 0.93 | 275 |
| Het-RZDT2 | 300 | 27.171 | 14.758 | 15.544 | 0.69 | 5.03 | 6.83 | 0.36 | 0.38 | 101 |
| ED-Staff-24 | 800 | 269.072 | 205.767 | 202.837 | 42.46 | 59.67 | 36.09 | 15.69 | 9.19 | 793 |
| Microgrid-BESS-24 | 800 | 212.442 | 144.561 | 134.749 | 16.62 | 54.02 | 32.57 | 8.23 | 5.06 | 587 |
| Het-RZDT2 | 800 | 81.642 | 41.458 | 46.087 | 2.90 | 15.30 | 18.14 | 1.23 | 1.84 | 205 |

All 2,991 decisions generated 1,600 proposals and used three distinct origins. All 3,102 tail fits converged, eight on retry. Paid totals, 105 audits, timer sums and pruning counts reconciled. Zero cache rebuilds or terminal fallbacks occurred. The 15/25 refit cadence, basis competition, horizons 1/2/4/8 and empirical safeguard are unchanged.

## Live computation

- Fused GLS products, in-place rank-one updates, triangular REML score updates and contiguous gradient dots keep all five arms in Python/NumPy/SciPy. At 483 sites and 128 rows, full triangular variance completion took 1.16 ms versus 1.31 ms split and 1.94 ms dense. The tiled kernel now uses a smaller working set. Poincaré bounds already share moment nodes with exact pricing. Both objectives remain necessary because the predictive variance floor is positive and log scores can distinguish tiny gains.
- The two-chord screen reuses probits and both outer hinges. On a 17-point synthetic front with 1,600 openings and four horizons, the 90th-percentile floor cut hinge terms from 8,822 to 4,680. Surviving four-chord bounds matched bit for bit. The median floor saved only 5.5%.
- Sparse DP compares the maximum possible union area through each vertex with a feasible path after its worst single deletion. On a synthetic 400-site archive with 17 optimal sites, the median fell from 38.745 to 2.912 ms over 18 alternating pairs. Stable direct transitions resolved a one-ulp tie discrepancy. Lower, upper and deletion errors versus cubic were zero across 2,187 archives and the 200/400/600-site fixtures.

## Offline A0.3b

Only offline reference draws load the native solver. Inlined sorting, double comparisons with near-tie extended precision, contiguous incoming edges and restricted hull queries cut median time from **5.390 to 0.680 ms/draw**. A prefix can gain at most the remaining union area. Dropping prefixes strictly below a feasible witness after adding that bound cut the median to **0.073 ms/draw**. Five rotating trials used MinGW GCC 5.3 on 768 local ED fraction-4 draws from three actions. All 768 matched Python exactly, including 35 with 483 eligible sites. Maximum absolute error across 2,649 additional fixture draws was 2.22 × 10⁻¹⁶.

`regret-shard` accepts half-open `--action-start` and `--action-end` intervals, defaulting to the full menu. The same Sobol normals serve each action tile. The five-fraction quick test checked every estimate at both resolutions against monolithic `reference()` bit for bit, with full menus and a 2 × 2 grid. Missing, overlapping, out-of-range and inconsistent tiles failed.

## Verification and limitations

**82 passed, zero warnings, exit 0 in 163.41 s** with temporary GCC on PATH and `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py`. Both native and forced Python paths ran. Projection and fit comparisons passed at 1e-11 and 1e-7. All three B=80 A0.1 parent replays matched. Exhaustive comparisons found zero false prunes across 208 random menus, four fitted 96-site cases and the tested real pools.

**0/20 protected directories changed.** The scoped `git diff --stat HEAD` was empty. Five historical untracked bundles remain. The v8 source directory itself is untracked in this checkout.

Single runs include variable host load and trajectory differences. Some offline development overlapped profiling. Local ED fraction 4 had 753 paid and 486 eligible sites, versus 726 and 483 in the [Slurm metadata](hpc_stageA0_p5_outputs/A0_3b_snap_ED_B800.jsonl). Native timings exclude posterior construction, scheduling and merge. The last measured Slurm mean is **105.46 s for Pass 5**. No jobs were submitted. The next measurement is a same-node Pass 6 A0.4 run and a timed high-resolution tile from the archived ED snapshot. The <100 s gate, <95 s target and 15-minute turnaround remain unverified.
