# FH-HetKG v7.2 · Cycle 1 repair

Base `cbda16d47c2b4a1e4cb3776eac383f3b37d9638e`  
V72_SOURCE_SHA256 `cbaf2d55fa827f97a935e9c29060abbe9e068670d17c0ae4ba35a7d974b5cdc0`

**All seven audit findings were repaired.** The original 107 fictitious positive selections fell to **0/439** on the same menus. The new Het-RZDT2 trajectories had **0/550** for R and **0/426** for R-Joint under the same test. Both retained both islands. Root agreement and Route R runtime remain concerns.

## What changed

**P0-01 · Physical utility.** Lexicographic sorting and strict running minima implement batched `pareto_indices`. Only canonical feasible front points define HV strips. Each infeasible candidate contributes the area of its rectangle below the canonical front of the other sites. Deletion starts from the full set so a previously dominated site can be exposed. Nonzero penalties accumulate in coordinate order. A paid report optimal in every scenario stays optimal at every count state. This last condition prevents an apparent switch when a rare strict advantage rounds to a posterior tie. No positive-rate cutoff is used.

**P0-02 and P0-03 · Records.** The worker reconstructs first visits and checks distinct, paid coordinates as of each reporting step. Traces retain checkpoint recommendations. Final OOS work is `n_rec × n_oos`. Total OOS work uses the union of designs across all reports, and physical work adds the search budget. Worker and analyzer reconcile strict counts at `p ≤ 0.05`, the violation count and CVR within absolute error `1e-12`. The historical comparator path preserves a supplied violation count. Tests mutate payments, duplicates, future sites, held-out totals, probabilities, counts and CVR.

**P1-01 · Coupled scenarios.** Both active experts share one antithetic scrambled Sobol net, with each expert receiving its own mass. A single active expert uses the full net. For L = 32 and 64, the maximum absolute conditional mean over all 1,024 coordinates was exactly zero. The tests also reconstruct the two-site feature covariance and check paired objective draws and expert masses.

**P1-02 · Copula and kernel.** Each eligible first symbol is scored with the preceding correlation. Its reflected Gaussian margins, symbol and log weights are retained. Only that episode updates the 39 integrated log likelihoods and their scores. A local three-point quadratic score interpolation in Fisher coordinates refines the grid winner. The grid reuses the frozen CDF quadrature angles. Kernel fitting reuses Matérn exponentials, gradient work buffers and scaled pivot coordinates. The original refit calendar and objective are unchanged.

**P2-01 and P2-02 · Singular and rare events.** Deterministic-scale admission uses the atom builder’s relative PSD tolerance. The cancelling support at `u = 1.125` gives probability 1 with no infeasible atom mass. RewardOnly preserves the child-wise report contrast before weighting it in log space. The never-switch case at log probability −790 now gives exactly zero, previously `4.173114132273354e-17` in the three-draw regression.

## Frozen menus and fresh decisions

The original in-memory source matched `faacce700d17672723d4827c2e1f3d05cdda5bf9aed96bec0ed77d87963a6903`. Replaying its Het-RZDT2 Route R policy reproduced 285 sites and 439 decisions. Each menu retained its original report sets, scenario draws, weights, symbol laws, horizon and tie keys. Every original selected rate reproduced exactly.

For each positive selection, an independent calculation scaled the binary64 coordinates to a common integer denominator and integrated rectangles with integer arithmetic. It checked whether a single paid report attained the maximum in every scenario, the audit’s zero-gain witness.

- Of 140 original positive rates below `1e-10`, 107 had this witness. All 107 corresponding jobs now have zero fixed gains. On these menus, 57 choices became exploration and 50 chose another positive job.
- Across all 439 repriced menus there were **0/439** such false selections, 381 positives and 58 explorations. Of the positives, 66 were below `1e-10`. The genuine switching regression retained a rate of `1.4210854715202005e-15`.
- The singleton `(0.2, 0.3)` and both feasibility assignments of the dominated insertion `(0.8, 0.9)` returned identical binary64 utility `0.5599999999999999`. Both fixed gains and the adaptive rate were exactly zero. Independent deletion arithmetic agreed exactly on 2,048 dyadic reports.
- The other 33 original small positive jobs all retained positive gains. On fresh R and R-Joint histories, respectively, **504 and 407** selected positive rates were checked, including 21 and 5 below `1e-10`. No selected positive job had a universally optimal paid report under either penalty convention.

### Why 57 explorations differ from the audit’s 65

The requested feasible front uses both objectives below 1. For an infeasible point, the requested penalty is zero outside `[0,1)²`. The frozen v3 evaluator uses only the upper reference point. For example, an infeasible singleton at (−0.1, 0.3) earns 0 under the requested rule and −2.31 under v3. In 237 of the 439 original menus, at least one infeasible draw had a negative coordinate and both objectives below 1.

A second in-memory replay changed only the lower bound on penalty eligibility. The upper-reference-only convention reproduced **65** explorations among the 107 affected decisions, versus **57** with the requested box. The two conventions changed the selected job or exploration outcome on **32/439** menus, including 11 of the original 107. The production acquisition uses the requested box. Terminal evaluation still uses the frozen evaluator.

## Nine local benchmarks

Each row used B = 800, development seed 100, trace collection off and a single BLAS thread on Windows (Python 3.13.12, NumPy 2.4.3, SciPy 1.17.1). The nine searches ran consecutively. Worker records passed finite JSON serialization, chronological payment checks and analyzer validation. RZ denotes Het-RZDT2, ED denotes ED-Staff-24 and MG denotes Microgrid-BESS-24. HV is the synthetic analytic ratio or strict operational held-out area with 1,000 draws per design. CVR reports violations over returned designs. The last column counts identical roots at five frozen-menu reviews. Route S uses geometric pricing inputs without posterior scenario sampling.

| Problem and arm | HV | CVR | Uβ | Unique / repeats | Episodes | Explore | 32/64 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RZ R | 0.9919088088687006 | 0/23 | 0.5369494444444445 | 416 / 384 | 550 | 46 | 4/5 |
| ED R | 0.675372584094842 | 0/10 | 0.29048283186874924 | 756 / 44 | 711 | 2 | 4/5 |
| MG R | 0.01722299017145571 | 2/8 | 0.010790844792417462 | 790 / 10 | 739 | 0 | 1/5 |
| RZ R-Joint | 0.9707558592235682 | 0/19 | 0.5254987299646835 | 317 / 483 | 426 | 19 | 1/5 |
| ED R-Joint | 0.4721830088220535 | 2/15 | 0.14895938677555123 | 677 / 123 | 682 | 7 | 3/5 |
| MG R-Joint | 0.014293186907513565 | 0/3 | 0.009560660138805067 | 645 / 155 | 641 | 5 | 2/5 |
| RZ S | 0.5809750275299596 | 0/9 | 0.31449888888888883 | 114 / 686 | 253 | 0 | — |
| ED S | 0.6204990559286424 | 0/12 | 0.26688131437791074 | 492 / 308 | 473 | 0 | — |
| MG S | 0.006480751470901464 | 0/1 | 0.004334950816656493 | 300 / 500 | 358 | 0 | — |

The nine records account for 7,200 search calls, including 23 scheduled audits per run, and 49,000 held-out calls. Each met the two-expert cumulative loss bound. There were no unsupported symbols or unresolved admissions.

On RZ, both report policies retained both islands. S again lost the left region. Against S, R produced higher HV and utility on both operational problems, with the same zero CVR on ED and a worse CVR on MG. R-Joint had lower HV and utility than R in all three cases. Its cumulative predictive log-score gain was −7.558 on RZ, +26.402 on ED and +43.895 on MG.

R’s 32/64 agreement increased from 8/15 to **9/15**. The changes by problem were 2→4 on RZ, 3→4 on ED and 3→1 on MG, each out of five. Disagreements occurred at RZ 401, ED 601 and MG 37, 97, 401 and 793. R-Joint agreed at **6/15**, differing at RZ 80, 402, 602 and 794, ED 37 and 401, and MG 37, 406 and 601.

## Copula accuracy and speed

The controlled L = 32 fixture used random generator seed 514, 720 pairs of 32 uniform margins in [0.05, 0.95], four equiprobable symbol labels and equal scenario weights. All updates took **0.2338845 s**, or **0.32484 ms** per update. The previous ~80 s was the audit’s extrapolation. The incremental fit returned ρ = 0.20826957279846603 versus 0.20827466373300105 for bounded full-history `minimize_scalar`. The absolute differences were `5.091e-6` in ρ and `1.453e-9` in total log likelihood. The maximum discrepancy across the 39 cumulative grid values was `1.364e-12`.

Each actual fit used exactly one first symbol per nonexploration episode. The table compares terminal estimates with full-history optimization including both endpoints and zero. Fit seconds are included in allocation.

| Problem | First symbols | Fit (s) | ρ fitted | ρ full | Abs. Δρ | Abs. Δ log L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RZ | 407 | 0.33569 | -0.189523347 | -0.189521290 | 2.056e-6 | 2.206e-11 |
| ED | 675 | 0.59028 | 0.950000000 | 0.950000000 | 0.000e+0 | 0.000e+0 |
| MG | 636 | 0.58806 | 0.950000000 | 0.950000000 | 0.000e+0 | 0.000e+0 |

## Search time

Times are exclusive wall seconds, rounded to milliseconds. The rebuild row excludes the three fitted components. Held-out evaluation follows search. Frozen-menu checks and reference copula optimizations ran after the respective search timers stopped.

| Seconds | RZ R | ED R | MG R | RZ R-Joint | ED R-Joint | MG R-Joint | RZ S | ED S | MG S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| rebuild | 0.131 | 0.210 | 0.236 | 0.136 | 0.233 | 0.231 | 0.090 | 0.171 | 0.156 |
| kernel_opt | 11.392 | 62.330 | 16.282 | 10.480 | 63.646 | 13.677 | 5.735 | 32.441 | 8.531 |
| var_fit | 3.143 | 8.629 | 9.947 | 3.008 | 7.106 | 9.871 | 2.064 | 6.152 | 7.000 |
| tail_fit | 0.602 | 1.724 | 1.409 | 0.564 | 1.709 | 1.224 | 0.243 | 1.148 | 0.691 |
| candidate_pred | 38.986 | 32.363 | 37.663 | 29.190 | 30.856 | 26.140 | 11.153 | 20.672 | 16.220 |
| scenario_build | 8.989 | 9.198 | 9.150 | 6.298 | 9.866 | 6.076 | 0.000 | 0.000 | 0.000 |
| allocation | 23.047 | 19.976 | 19.110 | 13.150 | 16.376 | 10.853 | 14.337 | 21.055 | 12.751 |
| online_update | 5.982 | 6.407 | 7.056 | 5.810 | 6.286 | 6.900 | 5.703 | 6.022 | 6.562 |
| simulation | 0.067 | 0.720 | 0.117 | 0.069 | 0.730 | 0.122 | 0.069 | 0.713 | 0.118 |
| terminal | 0.120 | 0.064 | 0.053 | 0.103 | 0.086 | 0.031 | 0.058 | 0.072 | 0.013 |
| other | 0.132 | 0.623 | 0.231 | 0.063 | 0.163 | 0.123 | 0.098 | 0.131 | 0.119 |
| **Search** | 92.591 | 142.244 | 101.254 | 68.870 | 137.057 | 75.248 | 39.550 | 88.578 | 52.163 |
| Held out | — | 7.519 | 0.614 | — | 11.572 | 0.221 | — | 8.992 | 0.076 |

Mean seconds were **112.030** for R, **93.725** for R-Joint and **60.097** for S. The R/S mean was 86.063 s. Across all nine, the mean was 88.617 s, median 88.578 s, interpolated p95 140.169 s and maximum 142.244 s. None exceeded 250 s.

ED R kernel optimization fell from 96.617 s in the original build to 62.330 s. On identical inputs, 64 kernel objective and gradient comparisons yielded zero difference, and two complete fits agreed exactly. Search trajectories changed, so the observed elapsed-time difference cannot be assigned entirely to caching.

## Verification and scope

`pytest -W error s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v` exited 0 with **51 passed, 0 warnings** in 18.78 s. The suite includes ten new cases counting parametrizations. It ran with `PYTHONPATH=s_hetmoo_2026`, one BLAS thread, bytecode disabled and pytest cache writes disabled.

Independent recomputation of the six-file source ID matched the worker and the in-memory mechanism builder. All **55/55** frozen dependencies matched. The Cartesian product contained **330 unique run identities and keys** across six problem-budget cells, eleven arms and seeds 100–104. The 24 shard ranges covered each index once, with 18 groups of 14 and six of 13. Each named four workers and only nodes 001–006. The separate canary was excluded.

`git diff --stat HEAD` returned no output. Protected directories with tracked changes were **0/18**. The five older untracked archives remained in place. Changes were confined to the six allowed Python files and this report. No bundle, commit, remote submission or confirmation-seed experiment was made.

## Limitations and next decision

- Removing expert aliasing left substantial resolution sensitivity. The seed-100 results measure the combined policy changes. The registered five-seed comparisons and scientific gates remain unevaluated.
- Route R exceeded its 100 s mean target. The controlled copula test met the 0.5 ms average goal, while whole updates interleaved with production searches averaged 0.825–0.925 ms. Each cumulative fit took less than one second.
- ED used two fixed fallbacks for R and one for R-Joint. ED R-Joint also recorded one inference exception and one episode interruption followed by a rebuild. All other runs had zero interruptions and inference exceptions. The aggregate counters do not identify the specific failed update.

The next review should consider the box convention and the remaining root instability before interpreting mechanism comparisons. The refit calendar, scientific criteria and seed split are unchanged.
