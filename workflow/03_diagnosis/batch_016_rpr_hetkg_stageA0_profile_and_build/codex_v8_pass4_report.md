# Round 16 · RPR-HetKG Pass 4

**Local B=800 averaged 187.72 s, down 20.73% from 236.81 s. The <150 s target was missed by 37.72 s.** All three B=800 runs improved. B=300 averaged 38.64 s, including a 3.85 s regression on Microgrid (MG). At B=800, prediction and acquisition still averaged 64.12 and 45.69 s. ED kernel optimization and variance fitting alone took 94.36 s. RZ acquisition fell from 58.55 to 39.72 s.

## Local timings

Six sequential `stageA0_verify.py --stage profile --seed 100 --problem NAME` runs, adding `--quick` for B=300. Python 3.13.12 on Windows with one BLAS thread per run. All six exited 0. Paid counts, exclusive timers and tier counts reconcile. [Pass 2](codex_v8_perf_report.md) stopped early at B=800 on MG and ED. [Pass 3](codex_v8_perf_pass3_report.md) completed all six. ED denotes ED-Staff-24, MG Microgrid-BESS-24 and RZ Het-RZDT2.

| Cell | Pass 2 s | Pass 3 s | Pass 4 s | P4 − P3 s | Unique | Audits |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RZ 300 | 39.199 | 29.785 | 27.171 | -2.614 | 101 | 12 |
| MG 300 | 51.643 | 49.491 | 53.341 | 3.850 | 278 | 12 |
| ED 300 | 57.018 | 46.223 | 35.395 | -10.828 | 293 | 12 |
| RZ 800 | unavailable | 106.193 | 81.642 | -24.551 | 202 | 23 |
| MG 800 | 119.999 (442/800) | 261.555 | 212.442 | -49.113 | 627 | 23 |
| ED 800 | 120.013 (405/800) | 342.688 | 269.072 | -73.616 | 787 | 23 |

| Exclusive s | RZ 300 | MG 300 | ED 300 | RZ 800 | MG 800 | ED 800 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| kernel_opt | 1.048 | 2.941 | 5.660 | 3.962 | 28.654 | 67.000 |
| var_fit | 0.807 | 0.454 | 2.329 | 2.508 | 4.832 | 27.356 |
| tail_fit | 0.497 | 0.984 | 0.739 | 1.619 | 9.075 | 11.414 |
| recondition | 0.585 | 1.274 | 1.199 | 1.878 | 11.516 | 16.801 |
| candidate_gen | 1.115 | 2.300 | 1.756 | 2.692 | 6.030 | 5.754 |
| candidate_pred | 8.593 | 23.916 | 11.532 | 24.776 | 88.390 | 79.200 |
| dp_all_del | 0.591 | 0.671 | 0.878 | 2.708 | 8.755 | 11.317 |
| acquisition | 13.165 | 19.651 | 10.190 | 39.724 | 51.558 | 45.799 |
| polish | 0.271 | 0.382 | 0.315 | 0.616 | 0.974 | 1.025 |
| simulation | 0.035 | 0.057 | 0.276 | 0.075 | 0.136 | 0.820 |
| terminal | 0.00028 | 0.00092 | 0.00106 | 0.00035 | 0.00213 | 0.00187 |
| other | 0.465 | 0.710 | 0.521 | 1.085 | 2.520 | 2.584 |

## Pruning and numerical work

Shares use all site–horizon rows, counted at the first excluding tier. The tiers are prefix gain, prefix admission, exact admission with the Markov or binary bound, Poincaré probability, convex envelope and exact correlation. Exact includes closed-form empty-front prices.

| Cell | Rows | 1a % | 1b % | 2a % | 2b % | 2c % | 3 % | All % | Exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RZ 300 | 1157866 | 72.94 | 5.97 | 4.63 | 9.01 | 3.21 | 2.83 | 98.60 | 16158 |
| MG 300 | 1505782 | 29.72 | 11.45 | 14.40 | 14.10 | 25.01 | 1.46 | 96.13 | 58274 |
| ED 300 | 1334973 | 12.25 | 39.60 | 20.72 | 14.51 | 9.25 | 1.69 | 98.02 | 26473 |
| RZ 800 | 3764700 | 68.82 | 7.66 | 4.64 | 11.50 | 2.50 | 3.14 | 98.27 | 65262 |
| MG 800 | 5293168 | 16.52 | 12.39 | 29.98 | 22.11 | 15.04 | 1.71 | 97.76 | 118712 |
| ED 800 | 4852898 | 6.24 | 27.49 | 27.97 | 27.24 | 7.22 | 1.68 | 97.84 | 104936 |

Owen counts are scalar arguments. G, T and Aggregate are cumulative prequential log losses. All 3,102 tilted fits converged, ten after a retry for indefinite Newton curvature. Maximum final gradient was below 1e−9. There were zero cache rebuilds and zero terminal fallbacks.

| Cell | Owen moments | Owen CDF | Switch rows | Tail fits | Retries | G | T | Aggregate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RZ 300 | 1846020 | 904412 | 16026 | 271 | 0 | 52.672 | 47.939 | 48.623 |
| MG 300 | 4507580 | 4168688 | 58113 | 265 | 4 | 141.757 | 116.657 | 117.350 |
| ED 300 | 1741410 | 1231686 | 24576 | 265 | 0 | 69.654 | 72.825 | 70.306 |
| RZ 800 | 6436430 | 3417082 | 65130 | 771 | 0 | 113.823 | 109.452 | 110.133 |
| MG 800 | 9538210 | 9313456 | 118551 | 765 | 6 | 345.797 | 278.256 | 278.949 |
| ED 800 | 6181890 | 3628458 | 103039 | 765 | 0 | 174.515 | 169.403 | 170.090 |

## Implementation and checks

The 1,600 proposals precede deduplication. The third distinct raw opening sets the opening cutoff. Polish uses the same cascade against the overall leader, including ties. Empty survivors return negative infinity and leave the raw decision intact. Removing points enlarges uncovered area, so five points plus the full slack cap at the largest SD bound longer fronts. Exact-zero intervals are skipped. The 15/25 refits, basis competition, empirical safeguard and horizons 1, 2, 4 and 8 remain in place.

At five B=300 states per problem, all three seed/block schedules agreed on the winning site, horizon and origins. Mean within-state median ms over three rotating repeats, under concurrent development load, were as follows.

| Raw schedule | MG | ED | RZ |
|---|---:|---:|---:|
| 16 gain seeds, 256 | 208.20 | 122.16 | 74.08 |
| 16 gain seeds, 32→64→128→256 | 226.31 | 125.62 | 81.25 |
| 8 gain + 8 admission-aware, 32→64→128→256 | 232.13 | 129.43 | 92.89 |

The policy keeps 16 gain seeds and starts at 32 only for an initial third score ≤1e−12. Objective reconditioning uses diagonal and matrix-vector GLS. Constraint Fisher calculations scale the feature matrix. REML reuses kernel, projection and gradient buffers and the accepted inverse factor at unchanged noise parameters. Cross-kernel prediction uses tiles and triangular multiplication for large variance completions.

**74 passed, zero warnings, exit 0 in 144.56 s** with `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py`. No false prunes were observed on 208 random 1,600-opening menus, four fitted 96-site cases or the tested real raw and polish pools. Checks include the winner, horizon, three origins, scored rows within 1e−12 and fully screened polish. Projection and fit tolerances were 1e−11 and 1e−7. These checks compare fixed states. The six profiles did not exhaustively reprice every decision.

All three final seed-100 B=300 A0.1 replays exited 0 with identical decisions, zero rank inversions and zero rebuilds. MG, ED and RZ compared 2,204, 2,204 and 2,240 events with maximum opening-score errors of 9.33e−15, 6.53e−13 and 9.79e−13 respectively. **0/20 protected trees changed.** The scoped `git diff --stat HEAD` was empty and the test fixture found unchanged sizes and modification times. Five existing untracked historical bundles remain.

## Regret and Stage A1

`save-snapshots` writes five NPZ/JSON pairs per trajectory. `regret-shard` reads one NPZ and uses half-open scramble intervals with the original seed, 3, spent and scramble index. `merge-regret` requires all five fractions and each scramble exactly once. The batch DP stores draws contiguously. On 30-site chain and random fixtures the speedups were 3.78× and 3.49× with zero observed discrepancy against the prior loop.

A full quick RZ B=300 development run matched its independent monolithic replay across ten shards, five fractions and both levels. Relative losses were 17.17% and 13.85% at 8 and 16 draws. That run began before the final prediction tiling change. The final tests cover CLI parity on compact real states and the 512/1,024-draw, 16-scramble grid on a two-action fixture.

From the repository root, the following command exports the manifests and task specifications.

```powershell
python -B s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/build_v8_stageA1_pilot.py --output-dir s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228
```

Temporary exports verified 130 distinct runs, a separate ED-300 A11 s100 canary and 16 one-CPU Scheduleurm tasks restricted to Slurm nodes 001, 003, 004 and 005. The source check covered all eight v8 files and 65 frozen dependencies. The verified v8 source SHA-256 was `238e05c85b04f4f4d87a20aae7c4640f18105960925991d3f014744d7912584c`. A11-Commit already limits b before selection to the calls available before the next audit or budget end. It holds x through all b draws with a forecast and update for each.

The runner uses v7.2’s unmodified v3 `_oos_metrics` and `_synthetic_metrics` and v7.2 `island_metrics`. The named v2 `evaluate_recommended_set_mc` is absent. Both selectors use the same terminal archive and paired 1,000-scenario stream per distinct operational design. Operational HV uses strict held-out feasibility. RZ uses the analytic HV ratio with reference (1.2, 1.5). Comparisons use full utility and report fallback-zeroed utility separately.

## Limits and next decision

The local historical summary has 180 reference rows in 36 five-seed groups. HPC certification requires 16 new and 34 original frozen shard receipts. Missing receipts produced exit 1 and FAIL in a local test. The positive verdict fixture is synthetic. No A1 result is available. Section 6 also mentions same-build FixedStage, absent from the specified 310 runs.

The analyzer derives full-precision thresholds from the verified rows. BoTorch sets ED-800 HV and utility, MORBO sets MG-300 utility, and SAASBO sets RZ utility. Operational CVR cutoffs are 17/45, 19/126, 11/25 and 1/25 for ED-300, ED-800, MG-300 and MG-800. RZ s101 missed an island at B=300. The analyzer checks the 0.01 loss limit on both the named seeds 101–104 and observed parent successes (102–104 at 300 and 101–104 at 800).

The existing Slurm mean of 141.91 s belongs to Pass 3. No cluster jobs were submitted. Measure Pass 4 Slurm wall time and complete high-resolution A0.3b, including shard turnaround, before deciding whether to spend the A1 panel. A11 remains the sole flagship.
