# Round 16 · RPR-HetKG Stage A0

**Local verification passed. Keep Stage A1 closed.** On Microgrid-BESS-24 at B=300, A11 took **151.378 s** against **27.331 s** for SHetKG. Coupled-reference regret was **3.92%** on the finer quick grid. The first state accounted for 94.14% of the positive reference gain. The late-state losses and runtime warrant particular attention.

## Build and verification

On 28 December 2026, `pytest -W error s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` exited 0 with **36 passed, zero warnings in 161.81 s**. All 15 runs of the five new arms on ED-Staff-24, Microgrid-BESS-24 and Het-RZDT2 conserved 70 calls. All three B=80 parent replays matched. Runs used seed 100, with the development allowlist enforced before execution.

The seven v8 files retain the parent's paid initialization, six pure-error pairs, 1,600 proposals, three polish origins, 15/25-call refits and basis competition. The five arms use separate simulation, search and audit streams. Charged audits occur at $t_0+k^2$ starting at $k=5$. A11-Commit consumes its selected horizon, with a forecast and model update at every call. The others deliver one call. Traces are passive.

The 10 synthetic definitions have nonnegative true objective means. All 12 references are positive. Normalization by $f_k/R_k$ retains negative observations and predictions. Multiplication by $R_1R_2$ restores physical area. ED uses (1.55, 1.50), Microgrid (1.30, 1.15) and Het-RZDT2 **(1.2, 1.5)** as defined in the frozen suite.

- Both DP solvers matched independent enumeration on **2,187 archives, 75,087 paths and 13,122 deletions**, including witnesses. The safer dominated singleton wins 0.6400 against 0.0324.
- Across 729 CDF comparisons, maximum absolute error was $1.11\times10^{-16}$. At $(0,-0.0030164324864,0.99999)$ the parent gave 0.49856887993529464. Owen's T and adaptive integration both gave 0.4985305120680055.
- The eligibility jump was $0.345-0.270=0.075$. The signed index was zero at zero innovation and −0.03749999998885 at $\rho=10^{-10}$. The adaptive switch comparisons met $10^{-9}$ tolerance. High-precision integration confirmed underflow ordering.
- **Zero false prunes in 50 menus** spanning 47 random and three real menus, including all three polish origins. An early ED assertion compared duplicate raw and polish row IDs. The corrected cross-batch check requires identical coordinates, horizon and score within $10^{-12}$. Identical menus still require identical winner and origin rows.
- GP checks cover both edits, Fisher covariance, prefix variance bounds and both jitter conventions at 30, 120 and 300 sites. Tail checks cover normalized side probabilities, complete raw-data likelihood, conditional admission, mixture moments, prequential regret and preservation of the objective under whitening.

## Local timing

`python -B -W error -u s_hetmoo_2026/s_hetmoo_v8/stageA0_verify.py --quick` exited 0 on Windows with Python 3.13.12, NumPy 2.4.3, SciPy 1.17.1 and one OpenBLAS thread. The full diagnostic took approximately 52 minutes, including offline integration. Timed policy runs exclude the offline comparisons.

| Operation | Reference ms | Optimized ms | Ratio |
|---|---:|---:|---:|
| All deletions, 200 sites | 16.600 | 18.772 | 0.884× |
| All deletions, 600 sites | 207.534 | 95.398 | 2.175× |
| Repeat, 300 sites | 6.407 | 3.327 | 1.926× |
| Append, 300 sites | 6.701 | 2.359 | 2.840× |

Three-run DP medians used dense strict antichains with zero deletion discrepancy. Five-run cache medians used one conditioned response, excluding fixture preparation. The largest matched cache error was $3.78\times10^{-13}$ and the legacy mean difference reached $9.68\times10^{-6}$.

At B=300, seed 100 on Microgrid, the replay matched **2,204 events** with no opening-rank inversion or cache rebuild. The maximum opening-score difference was $1.07\times10^{-14}$. The parent and its cached replay each opened 218 unique sites and used 76 sequential repeats. The replay compares actual arrays in memory, including observations, proposals, polish origins, paid report IDs, refit schedule and delivered actions.

| Exclusive seconds | SHetKG | Cached replay | A11 |
|---|---:|---:|---:|
| Kernel optimization | 2.421 | 3.284 | 2.811 |
| Variance fit | 0.107 | 0.140 | 0.380 |
| Tail fit and update | 1.293 | 1.491 | 10.436 |
| Conditioning | 1.290 | 1.223 | 1.334 |
| Candidate generation | 2.375 | 2.995 | 3.066 |
| Prediction | 16.081 | 19.139 | 67.243 |
| All-deletions DP | — | — | 1.648 |
| Acquisition | 3.284 | 4.177 | 63.789 |
| Polish | 0.213 | 0.251 | 0.231 |
| Simulation | 0.039 | 0.055 | 0.060 |
| Terminal work outside child scopes | 0.020 | 0.032 | 0.00044 |
| Other | 0.209 | 0.236 | 0.381 |
| **Wall time** | **27.331** | **33.024** | **151.378** |

The two instrumented parent runs were sequential. Their end-to-end ratio was 0.828×. Conditioning accounted for 4.7% of the parent time, so even eliminating it would save only 1.29 s here.

A11 used 36 initialization calls, 237 sequential openings and 27 sequential repeats, including 12 charged audits. There were 252 decisions, 18 full fits including the terminal fit, 106 final eligible sites and four returned sites without fallback. Time includes 0.0053 s for five snapshots. **543,499 of 1,505,630** action rows were pruned (36.0978%), including 171,432 by the preliminary area bound. The remaining 962,131 were priced exactly. Prediction and acquisition took 131.032 s (86.56%), explaining most of the 5.54× runtime ratio.

The first local profile took 165.091 s with 38 nonconverged tilted fits. Its offline integration stopped after the first completed state. The revised fit retries a failed solve once in whitened coordinates with the same objective. In the fresh run all 31 first attempts reaching the iteration limit converged on retry. Maximum final absolute gradient component was $1.09\times10^{-4}$. GP cache rebuilds were zero. Across 264 sequential bits, $L_G=100.514354$, $L_T=89.050586$ and $L_{agg}=89.743722$. Excess over T was 0.693137 nats, within $\log 2$.

## Frozen-state evidence

The table gives best polished opening gain under common A11 pricing and normalized area per call. Parent 640 is an offline size control. The v7.2 generator includes its four-origin polish.

| Post-init fraction | Spent | v7.2 640 | Parent 640 | Parent 1,600 | Distinct raw parent openings |
|---:|---:|---:|---:|---:|---:|
| 0 | 36 | 0.00798106 | 0.00740501 | 0.00719169 | 1,529 |
| .25 | 102 | 0.00020204 | 0.00019958 | 0.00019574 | 1,513 |
| .50 | 168 | 0.00014417 | 0.00012630 | 0.00014190 | 1,522 |
| .75 | 234 | 0.00007929 | 0.00007357 | 0.00009020 | 1,562 |
| .95 | 287 | 0.00006017 | 0.00005540 | 0.00006202 | 1,546 |

The larger parent pool led v7.2 at the two latest states. The earlier three favored v7.2. These five comparisons describe one adaptive trajectory.

The reference propagates objective innovations by universal-kriging covariance and the rank signal by G/T crossing correlations. Every paid repeat and distinct opening, including screened proposals, enters the comparison. Each draw updates all paid sites and recomputes the full lower DP. The reference-only branch bound subtracts the union strictly southwest of a site from total union area. No path through the site covers that region. A branch can be skipped only when a feasible witness beats its upper bound.

| Spent | Actions | Best gain | Chosen gain | Loss | Top-two gap | Chosen admission probability |
|---:|---:|---:|---:|---:|---:|---:|
| 36 | 6,436 | 3.44925e−3 | 3.44925e−3 | 0 | 9.333e−5 | 0.99999993 |
| 102 | 6,612 | 9.00195e−5 | 8.48974e−5 | 5.12211e−6 | 5.122e−6 | 0.997366 |
| 168 | 6,928 | 6.53135e−5 | −2.93390e−6 | 6.82474e−5 | 5.596e−7 | 0.99999997 |
| 234 | 7,320 | 2.03883e−5 | −3.46073e−5 | 5.49957e−5 | 4.584e−7 | 0.988937 |
| 287 | 5,583 | 3.89905e−5 | 2.38449e−5 | 1.51456e−5 | 6.134e−6 | 0.999973 |

At the finer resolution all five numerical maximizers were unique. A11 matched one. At 168 and 234 calls, high admission probabilities coexisted with negative coupled gains. The local index freezes all other sites, so it misses the effect of updating their joint recommendation.

The quick pass used eight independent Sobol scrambles with nested 8 and 16 draws, totaling 4,208,512 action-draw pairs on the finer grid. Relative loss fell from 5.2978% to 3.9168% on doubling. Fine mean loss was $2.870216\times10^{-5}$ against mean positive gain $7.327931\times10^{-4}$. Four scrambles selected challengers and four evaluated them independently. The one-sided 95% Fieller lower bounds were 1.558% and 2.059%. The paired loss-minus-10%-gain lower bound was $-7.121\times10^{-5}$ on the finer grid. The quick result did not trigger the veto.

## Scope and limitations

- The tilted Gaussian fit uses the REML posterior plus one likelihood ratio, with a shared Fisher tilt block and numerical outer quadrature. The coupled Gaussian rank reference measures the effect of relaxing frozen-site and report restrictions within that working law. The bounds quantify scramble uncertainty on one trajectory. Formal operational comparisons remain open. The full CLI uses 16 scrambles at 512 and 1,024 draws.
- Three separately supplied `hpc_profiles/parent_B800_*.json` files record seed-100 parent times of 364.962 s for ED, 222.623 s for Microgrid and 691.679 s for Het-RZDT2. Each records 800 simulations and reconciles exclusive times within 5 microseconds. This build launched no remote work. Pooled A11 B=800 Slurm timing, the below-100-second decision and independent review remain outstanding. The immediate engineering question is whether prediction and switching can meet that budget with the full geometry and calendar.
- At HEAD `6323cae`, `git diff --name-only` listed only the existing `workflow/ROADMAP.md` edit. Its full diff matched the starting diff. The index was unchanged. All 20 protected trees had clean tracked status and unchanged file sizes and modification times during pytest, including five historical untracked source bundles. This task created seven v8 files and this report.
