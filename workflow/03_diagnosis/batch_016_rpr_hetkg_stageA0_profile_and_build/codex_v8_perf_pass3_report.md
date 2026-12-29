# Round 16 · A11 performance, Pass 3

**The local B=800 mean was 236.81 s. The target is below 100 s.** Microgrid-BESS-24 (MG) took 261.56 s, ED-Staff-24 (ED) 342.69 s and Het-RZDT2 (RZ) 106.19 s. Prediction and acquisition averaged 86.11 and 53.79 s. The other scopes already averaged 96.92 s. The next work should examine dense GP prediction on MG and ED alongside ED kernel and variance fitting (117.36 s on ED). On RZ, acquisition still accounts for 58.55 s.

## Exclusive wall times

All six local profiles exited 0 on Windows with Python 3.13.12, NumPy 2.4.3 and SciPy 1.17.1. Runs used `stageA0_verify.py --stage profile --seed 100 --problem NAME`, adding `--quick` for B=300. OpenBLAS, MKL and OMP each had one thread. The scope sums and paid counts reconcile for every run.

### B=300

| Exclusive s | MG P1 | MG P2 | MG P3 | ED P2 | ED P3 | RZ P2 | RZ P3 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| kernel_opt | 2.811 | 2.109 | 2.447 | 7.450 | 6.993 | 0.995 | 0.934 |
| var_fit | 0.380 | 0.255 | 0.291 | 2.435 | 2.742 | 0.675 | 0.705 |
| tail_fit | 10.436 | 0.743 | 0.851 | 0.750 | 0.954 | 0.447 | 0.444 |
| recondition | 1.334 | 1.345 | 1.495 | 1.706 | 2.114 | 0.677 | 0.678 |
| candidate_gen | 3.066 | 2.882 | 1.906 | 2.632 | 2.250 | 1.558 | 1.066 |
| candidate_pred | 67.243 | 24.759 | 23.717 | 22.306 | 16.651 | 11.911 | 8.732 |
| dp_all_del | 1.648 | 0.855 | 0.581 | 0.942 | 1.052 | 0.559 | 0.547 |
| acquisition | 63.789 | 17.937 | 17.274 | 17.797 | 12.062 | 21.773 | 16.073 |
| polish | 0.231 | 0.239 | 0.243 | 0.256 | 0.345 | 0.154 | 0.150 |
| simulation | 0.060 | 0.056 | 0.045 | 0.275 | 0.380 | 0.029 | 0.029 |
| terminal | 0.00044 | 0.00117 | 0.00079 | 0.00080 | 0.00170 | 0.00021 | 0.00022 |
| other | 0.381 | 0.462 | 0.639 | 0.468 | 0.679 | 0.421 | 0.428 |
| **Wall** | 151.378 | 51.643 | 49.491 | 57.018 | 46.223 | 39.199 | 29.785 |

The Pass 2 to Pass 3 speedups were 1.04×, 1.23× and 1.32× for MG, ED and RZ. Exact price counts fell from 140,090 to 66,489, 44,214 to 26,189 and 62,434 to 15,797, respectively.

### B=800

| Exclusive s | MG P2 442/800 | MG P3 | ED P2 405/800 | ED P3 | RZ P3 |
| --- | ---: | ---: | ---: | ---: | ---: |
| kernel_opt | 8.261 | 34.059 | 14.728 | 86.088 | 4.209 |
| var_fit | 0.876 | 4.939 | 4.270 | 31.274 | 2.643 |
| tail_fit | 2.271 | 9.687 | 1.931 | 13.069 | 1.642 |
| recondition | 4.288 | 19.717 | 4.526 | 29.869 | 2.712 |
| candidate_gen | 5.940 | 6.552 | 4.431 | 6.399 | 2.750 |
| candidate_pred | 59.010 | 117.359 | 44.731 | 111.793 | 29.170 |
| dp_all_del | 3.184 | 9.360 | 2.385 | 12.919 | 2.919 |
| acquisition | 34.635 | 56.157 | 41.227 | 46.654 | 58.554 |
| polish | 0.455 | 0.774 | 0.437 | 0.921 | 0.398 |
| simulation | 0.092 | 0.154 | 0.479 | 0.937 | 0.075 |
| terminal | 0.00000 | 0.00117 | 0.00000 | 0.00201 | 0.00083 |
| other | 0.985 | 2.797 | 0.868 | 2.763 | 1.121 |
| **Wall** | 119.999 | 261.555 | 120.013 | 342.688 | 106.193 |

The mean uses the three completed P3 runs. They each included 23 audits and 800 paid calls, with 627, 787 and 202 unique sites, respectively.

## Screening and exact work

Each percentage is the share of **all** site–horizon rows first excluded at that tier. The columns follow prefix gain (1a), prefix admission (1b), exact admission with the Markov or binary bound (2a), Poincaré admission (2b), the Poincaré convex envelope (2c) and pruning with exact correlation (3). Exact includes closed-form empty-front scores. Switch rows count only `_switch` evaluations. Owen totals count scalar arguments actually evaluated, excluding masked elements. Calls count vector invocations.

| Run | Rows | 1a | 1b | 2a | 2b | 2c | 3 | Exact |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MG 300 | 1,505,782 | 29.64% | 11.45% | 13.50% | 14.07% | 23.55% | 3.39% | 66,489 |
| ED 300 | 1,334,973 | 12.05% | 39.76% | 20.42% | 14.36% | 9.60% | 1.85% | 26,189 |
| RZ 300 | 1,157,866 | 72.69% | 5.95% | 4.21% | 8.73% | 2.77% | 4.27% | 15,797 |
| MG 800 | 5,293,168 | 16.45% | 12.44% | 28.24% | 22.06% | 14.15% | 4.10% | 134,973 |
| ED 800 | 4,852,898 | 6.11% | 27.61% | 27.65% | 26.02% | 9.15% | 1.74% | 83,079 |
| RZ 800 | 3,764,700 | 68.66% | 7.62% | 4.26% | 11.16% | 2.12% | 4.47% | 63,762 |

| Run | Owen moments | Owen CDF | Owen total | Owen calls | Switch rows | Switch calls | Tail fits | Retries |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MG 300 | 5,027,660 | 4,518,106 | 9,545,766 | 15,874 | 66,104 | 1,969 | 265 | 4 |
| ED 300 | 1,751,970 | 1,242,804 | 2,994,774 | 8,882 | 24,313 | 1,052 | 265 | 0 |
| RZ 300 | 2,252,030 | 926,756 | 3,178,786 | 8,798 | 15,557 | 1,086 | 271 | 0 |
| MG 800 | 12,847,450 | 10,253,906 | 23,101,356 | 41,194 | 134,588 | 4,958 | 765 | 6 |
| ED 800 | 5,305,740 | 3,652,872 | 8,958,612 | 29,088 | 81,203 | 3,576 | 765 | 0 |
| RZ 800 | 7,548,090 | 3,517,322 | 11,065,412 | 27,106 | 63,522 | 3,518 | 771 | 0 |

## What changed

Strip gains reuse axes shared across horizons. The 64-column prefix now covers all three GPs. For a negative conditional numerator the crossing bound uses interval maxima and takes the largest weighted sum over the possible Hermite rules and the continuous normal law. This covers a change of quadrature order as variance falls. Tiny experts contribute at most their weight in this screen. Exact admission still evaluates every positive weight. Paid sites cache first moments at order 10. Only seeds and survivors need Owen’s T for second moments in the raw and paid screens.

The switch uses the positive excess over each deletion value at 0.75 and 1. Splitting the chord at 0.9375 tightens the bound for survivors. Its two slopes satisfy $0 \le s_0 \le s_1$, giving $A_0 T(0.75)+s_0 K(0.75)+(s_1-s_0)K(0.9375)$. Both hinge coefficients are nonnegative. The subsequent exact site batches start at 32 sites and stop growing at 64. Repeats compete with the best paid or opening score. Openings compete with the third distinct origin. Scalar repeats retain their own marginal or exclusive area and put-call payoff.

## Verification

- `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` exited 0 with **61 passed, zero warnings in 112.95 s**. Zero false prunes on 52 random 1,600-opening menus per arm (208 total), four 96-site fitted cases and captured pools on all three problems for A00, A10, A01 and A11. Checks covered the winner, horizon, three distinct origins and priced scores including repeats within 1e−12 of exhaustive scoring.
- Tests cover 6,400 Gaussian inputs and four crossing mixtures, 64 adversarial front cases, both admission signs and shared strip axes. Box and spectral proposals and subsequent RNG states matched v2 exactly. The 1,600 proposals precede deduplication. All three B=80 parent replays matched. Horizons, 15/25 refits, basis competition, audits and safeguard are unchanged.
- All 3,102 recorded tail fits converged with zero cache fallbacks. Ten initial Newton attempts encountered indefinite curvature and converged on retry. Maximum final gradient was below 1e−9. **0/20 protected trees changed.** `git diff --stat HEAD` was empty for all 20, and pytest found no file size or modification-time changes. Five existing untracked source bundles remain.

## Limits and numerical details

- The [Pass 1](codex_v8_stageA0_build_report.md) record provides only MG B=300 and included five snapshots. [Pass 2](codex_v8_perf_report.md) has partial B=800 timings for MG and ED and no RZ B=800 timing. These local profiles do not establish the pooled Slurm result.
- MG B=300 initially took 85.519 s alongside four other active workers. The table uses a repeat after those workers finished. Both produced identical tier and special-function counts. Before the extra chord and batch tuning, a development run took 111.754 s with 110,600 switch rows under load.
- Near $q=1$, cancellation in the floating-point second moment understated the initial correlation bound by up to 1.45e−4 in testing. A small outward allowance now applies only to screening, capped at the Bernoulli bound. Exact scores retain Owen’s T. Deleting a sole incumbent can leave a positive outside option, so the empty-path area shortcut requires zero deletion value.
- For $m>64$ the cold and warm kernel fits use `dpotri`. Projection quantities agreed within 1e−11. At 72 sites the cold spectral fit differed by 1.15e−8 in REML evidence and 3.14e−8 in a log length-scale parameter. The large-fit test uses 1e−7, within the requested 1e−6 objective tolerance. Small fits retain 1e−8. Equivalence is on a fixed state. MG B=300 made 248 sequential openings versus 242 in Pass 2.
