# FH-HetKG v7.2 | Round 14 build and local verification

The build is local to `codex/shetmoo-stage3-20261124` at `cbda16d`. The six package files have `V72_SOURCE_SHA256` of `faacce700d17672723d4827c2e1f3d05cdda5bf9aed96bec0ed77d87963a6903`.

**Build verified locally.** All 41 tests passed with zero warnings. All six seed-100 records passed the calendar and numerical checks. Mean search time was 87.98 s overall, 115.32 s for R and 60.63 s for S. R missed the 100 s target and the combined mean exceeded 75 s. Both routes lost the left region on Het-RZDT2.

## Implementation

- Both routes score the full 640-proposal pool before selecting four polish origins, then rank paid and fresh designs jointly. The conditioned mean kernel, deterministic equality rule, minimax anchors, rank-24 variance residual field and episode-start Gaussian cavity use the existing refit calendar. Fixed-feature precision and weighted responses are updated together, with a rebuild from accumulated observations on a failed factor check.
- The two experts fit Gaussian and crossing-tilted laws. The transformed negative log prior includes the term `-kappa/2`. Conditioning on scale reduces admission to one dimension. A separate predictable exceedance forecast drives the log weights after the initial fit. The live history follows any basis change. Marginals, pair failures, count atoms and coupled scenarios mix at the level of a shared expert index.
- R freezes a matched report library for each retained root, evaluates realized physical utility once per distinct report and scenario, and centers each transition on the parent winner. An unchanged optimum earns exactly zero. The fractional Snell recursion prices a mandatory first draw. S uses the first sign of objective 2 and the integer deletion portfolio. The Hom control follows the prior shared homoscedastic configuration across responses. The 11 mechanism arms and six expansion arms include the two copula models, fixed-duration and one-draw controls.
- The worker binds the six-file source ID and resolved configuration to records and receipts. The analyzer joins the selected cohorts with the frozen panel, computes equal-seed rational CVR, factorial contrasts and operational leave-one-seed-out differences, and reports pooled timing quantiles.

## Local verification

The command `pytest -W error s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v` exited 0 with 41 passes in 7.39 s. It ran with `PYTHONPATH=s_hetmoo_2026`, bytecode and pytest cache writes disabled and one BLAS thread. It uses local analytical fixtures and simulated inputs. The two-draw witness returned adaptive rate 0.21774193548387094 and fixed rate 0.18. Exhaustive enumeration covered 16 and 16,384 continuation masks at horizons 2 and 3. The invariant-report witness returned 0 against a geometric increment of 0.03509353. The exact CVR example gave 1/100. Both guards rejected every seed from 300 through 319 before problem construction.

All 17 methods also passed a local 14-call Het-RZDT2 integration check through the worker, finite JSON serialization and analyzer record validation. These checks used seed 100.

The in-memory mechanism build matched all 55 frozen dependencies. Its 330 unique items cover six cells, eleven methods and five seeds. Eighteen shards contain 14 runs and six contain 13, with four workers and 4,096 MiB each on `slurm_node001` through `slurm_node006`. The separate one-item canary selects `Microgrid-BESS-24|B300|FH-HetKG-R|s100` on `slurm_node001`. The default synthetic build has 150 items and the two-method R/S subset has 30. The 17-cell development build has 1,385 new items, with NoBasis restricted to the original eligible cells.

## Single-seed B = 800 results

Each run used development seed 100 on Windows with an Intel Core Ultra 7 258V, Python 3.13.12, NumPy 2.4.3 and SciPy 1.17.1. The six runs executed consecutively with one BLAS thread and traces disabled. The worker checked the source and configuration binding, calendar-order visits, paid audits, reservations, releases, physical counts and CVR inputs. Each row spent exactly 800 search evaluations. Operational HV uses strict held-out feasibility on 1,000 draws per returned design. Synthetic HV is the analytic ratio. Violations count failed recommendations.

| Case | Unique + repeats | Episodes | Audits | Admitted | Violations / returned | HV | Utility | Predicted pass | OOS seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ED R | 739 + 61 | 704 | 23 | 13 | 1 / 13 | 0.683739 | 0.294081 | 0.90856 | 10.040 |
| Microgrid R | 761 + 39 | 727 | 23 | 1 | 0 / 1 | 0.017918 | 0.011985 | 0.90594 | 0.083 |
| RZDT2 R | 285 + 515 | 439 | 23 | 17 | 0 / 17 | 0.586071 | 0.317257 | 0.99065 | n/a |
| ED S | 492 + 308 | 473 | 23 | 12 | 0 / 12 | 0.620499 | 0.266881 | 0.96044 | 9.007 |
| Microgrid S | 300 + 500 | 358 | 23 | 1 | 0 / 1 | 0.006481 | 0.004335 | 0.87042 | 0.078 |
| RZDT2 S | 114 + 686 | 253 | 23 | 9 | 0 / 9 | 0.580975 | 0.314499 | 0.99757 | n/a |

Exclusive wall-clock seconds follow. Rebuild excludes its three timed fit components. Other accounts for uninstrumented search work. The search total excludes held-out evaluation.

| Component | ED R | Microgrid R | RZDT2 R | ED S | Microgrid S | RZDT2 S |
| --- | --- | --- | --- | --- | --- | --- |
| rebuild | 0.20730 | 0.24215 | 0.13007 | 0.15265 | 0.15727 | 0.08806 |
| kernel_opt | 96.61687 | 23.43865 | 10.90432 | 34.30653 | 8.85822 | 5.69945 |
| var_fit | 7.05549 | 9.90897 | 2.67317 | 6.02833 | 6.92315 | 2.10689 |
| tail_fit | 1.60641 | 1.40277 | 0.49932 | 1.11557 | 0.69885 | 0.25865 |
| candidate_pred | 32.34418 | 31.18368 | 27.32843 | 20.58750 | 16.14932 | 11.01070 |
| scenario_build | 9.64768 | 8.38620 | 6.30611 | 0.00000 | 0.00000 | 0.00000 |
| allocation | 20.45141 | 18.19338 | 16.46824 | 20.89555 | 12.62993 | 14.48257 |
| online_update | 6.24197 | 7.01195 | 6.05368 | 6.01622 | 6.53767 | 5.66775 |
| simulation | 0.69323 | 0.11865 | 0.06432 | 0.70983 | 0.13427 | 0.06625 |
| terminal | 0.08117 | 0.02430 | 0.07614 | 0.07015 | 0.01369 | 0.03664 |
| other | 0.24497 | 0.18614 | 0.17324 | 0.19691 | 0.16967 | 0.12873 |
| Total | 175.19067 | 100.09682 | 70.67705 | 90.07923 | 52.27204 | 39.54569 |

| Pool | n | Mean | Median | p95 | Maximum | Above 250 s |
| --- | --- | --- | --- | --- | --- | --- |
| R | 3 | 115.322 | 100.097 | 167.681 | 175.191 | 0 |
| S | 3 | 60.632 | 52.272 | 86.299 | 90.079 | 0 |
| Combined | 6 | 87.977 | 80.378 | 156.417 | 175.191 | 0 |

| Case | Rebuilds | Affine rejections | Selected fit failures | Fixed fallbacks | Interruptions | Support failures | Unresolved | Final T weight | G / T / aggregate loss |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ED R | 23 | 27 | 4 | 4 | 0 | 0 | 0 | 0.954897165 | 153.140 / 150.087 / 150.734 |
| Microgrid R | 23 | 0 | 0 | 0 | 0 | 0 | 0 | 0.992399323 | 254.934 / 250.062 / 250.747 |
| RZDT2 R | 21 | 0 | 0 | 0 | 0 | 0 | 0 | 0.283202783 | 171.061 / 171.990 / 171.421 |
| ED S | 20 | 23 | 0 | 0 | 0 | 0 | 0 | 0.907568808 | 151.254 / 148.970 / 149.566 |
| Microgrid S | 22 | 0 | 0 | 0 | 0 | 0 | 0 | 0.999999973 | 280.534 / 263.119 / 263.812 |
| RZDT2 S | 19 | 0 | 0 | 0 | 0 | 0 | 0 | 0.207316001 | 123.766 / 125.107 / 124.227 |

| R case | Mean rate | Mean iterations | Max absolute residual | Same root at 32 and 64 | Disagreement steps |
| --- | --- | --- | --- | --- | --- |
| ED R | 0.0068684 | 1.206 | 3.469e-18 | 3 / 5 | 97, 601 |
| Microgrid R | 0.0061037 | 1.039 | 4.337e-19 | 3 / 5 | 37, 401 |
| RZDT2 R | 0.0030222 | 2.474 | 5.126e-16 | 2 / 5 | 401, 601, 794 |

All 4,800 search calls were accounted for, with 23 scheduled audits per run. The exclusive timers summed to each recorded search time within 1e-9 s. All six log-loss totals met the two-expert bound. No run triggered an interval escalation, inference exception, unsupported observation, rebuild interruption or empty-report fallback. The singular equality fixture separately exercised unresolved interval reporting. ED rejected the affine endpoint on 27 component fits for R and 23 for S. Four R fits on ED used the fixed fallback. These counts refer to fitted components across both basis banks.

On this seed R returned larger strict areas and utilities than S on both operational problems. On ED it opened 247 more distinct sites and incurred one violation in 13 recommendations, compared with none in 12 for S. Microgrid returned one feasible design per route, with higher area on R. The RZDT2 paths last lost left-region admission at calls 385 for R and 140 for S. Neither terminal feasible front covered both regions despite zero violations in all 26 returned designs combined.

## Interpretation and limitations

- The first measurable runtime bottleneck is kernel optimization for ED on R. It consumed 96.62 seconds across the unchanged refit calendar. Candidate prediction cost 27–33 seconds per R run. Neither faster posterior updates nor the one-dimensional admission rule remove the cost of reoptimizing hyperparameters. Any reduction in refit frequency would change the statistical experiment and needs a separate cold-fit comparison.
- The 32- and 64-scenario R policies chose the same root at 8 of 15 reviews. The small pricing residual certifies the solution of each frozen scenario problem. It does not establish that the scenario resolution is adequate. The geometric portfolio's omitted-job and LP diagnostics are left unavailable for the report and rate policies.
- Pair dependence within each endpoint uses the crossing-margin Gaussian copula approximation. The endpoint mixture weights are shared across sites. Predictive pass is a deterministic 4,096-point Sobol average per endpoint of the conditional binomial pass probability at 1,000 draws. It measures the fitted training law. RZDT2 evaluation itself uses analytic feasibility. Fast quadrature uses numerical error estimates to trigger refinement. The outward enclosure is applied to unresolved threshold overlaps, with no formal error certificate for all fast-path probabilities.
- A preliminary worker attempted to call an inherited synthetic reference-front method on both operational simulators. Four early operational searches therefore yielded no valid record. After fixing evaluator dispatch, a subsequent local timing attempt was interrupted before its first record to preserve the deployed log-weight history across a spectral basis switch. Regression tests cover both fixes. The preliminary RZDT2 runs had HV ratios of 0.586071 for R and 0.580975 for S, both losing the left region. All tables above refer only to the completed final-source sequence.
- This is a local development check. No comparator results were retrieved or merged, and no full-panel, recourse or confirmation claim follows. Scenario sensitivity and island retention require examination on matched histories before promotion.

## Workspace

Only the six package files, four cluster scripts and this report were added. `git diff --stat HEAD` produced no output. The 18 protected directories retained their initial state, including pre-existing untracked archives. No bundle was created, no Git commit was made and no remote computation was submitted.
