# SCAP-HetKG R2 Now local development smoke

14 single-threaded runs, 5,400 online calls, 147.69 s end to end. Operational evaluation used the runner’s paired 1,000-draw banks. Accepted splits totalled 0 over 3 null runs and 2 over 11 non-null runs.

Utility rose in 8 pairs, fell in 5 and tied in 1. CVR fell in 9/14 pairs, including 3/3 null pairs.

## Paired terminal outcomes

Each entry gives R1 → R2 (R2 minus R1) for the same cell, route and seed in the [R1 summary](../batch_019_scap_hetkg_stage2a_competing_routes/stage2a_results/stage2a_summary.json). HV is physical for ED and Microgrid. The other rows use the feasible HV ratio. Empty reports have CVR 1.

| Cell / route and seed | U_cov | HV or HVr | CVR |
|---|---:|---:|---:|
| Homo-Null-20 500 / A100 | 0.468856 → 0.516900 (+0.048044) | 0.945051 → 0.952224 (+0.007173) | 0.187500 → 0.083333 (-0.104167) |
| Homo-Null-20 500 / A101 | 0.433213 → 0.449180 (+0.015966) | 0.935911 → 0.945728 (+0.009817) | 0.250000 → 0.055556 (-0.194444) |
| Homo-Null-20 500 / C100 | 0.436915 → 0.429949 (-0.006966) | 0.944227 → 0.936479 (-0.007749) | 0.142857 → 0.105263 (-0.037594) |
| HD-Nonlin-20 300 / A100 | 0.557138 → 0.585200 (+0.028062) | 0.950203 → 0.939605 (-0.010599) | 0.153846 → 0.000000 (-0.153846) |
| HD-Nonlin-20 300 / A101 | 0.562100 → 0.574653 (+0.012553) | 0.916285 → 0.961702 (+0.045416) | 0.083333 → 0.090909 (+0.007576) |
| HD-Nonlin-20 300 / C100 | 0.594032 → 0.579818 (-0.014214) | 0.953785 → 0.930962 (-0.022823) | 0.083333 → 0.000000 (-0.083333) |
| HD-Spectral-30 300 / A100 | 0.382627 → 0.453984 (+0.071357) | 0.845445 → 0.853676 (+0.008231) | 0.428571 → 0.400000 (-0.028571) |
| HD-Spectral-30 300 / A101 | 0.000000 → 0.502098 (+0.502098) | 0.000000 → 0.926262 (+0.926262) | 1.000000 → 0.000000 (-1.000000) |
| HD-Spectral-30 300 / C100 | 0.490131 → 0.478404 (-0.011727) | 0.904186 → 0.884958 (-0.019228) | 0.000000 → 0.142857 (+0.142857) |
| ED-Staff-24 300 / A100 | 0.167164 → 0.196377 (+0.029213) | 0.388657 → 0.456577 (+0.067919) | 0.000000 → 0.142857 (+0.142857) |
| ED-Staff-24 300 / C103 | -0.782108 → 0.204440 (+0.986548) | 0.000000 → 0.475322 (+0.475322) | 1.000000 → 0.000000 (-1.000000) |
| Microgrid-BESS-24 500 / A100 | 0.015534 → 0.003787 (-0.011748) | 0.023224 → 0.020728 (-0.002496) | 0.000000 → 0.250000 (+0.250000) |
| Microgrid-BESS-24 500 / A101 | 0.000000 → -0.006200 (-0.006200) | 0.000000 → 0.015542 (+0.015542) | 1.000000 → 0.750000 (-0.250000) |
| Microgrid-BESS-24 500 / C101 | 0.000000 → 0.000000 (+0.000000) | 0.000000 → 0.000000 (+0.000000) | 1.000000 → 1.000000 (+0.000000) |

## R2 mechanism observations

Report size is n_rep. Repeat actions and calls exclude initialization and mandatory blocks. Funded repeats count comparison steps before KG. Singleton failures use terminal feasibility and one simulator visit across all blocks. Wall time excludes evaluation.

| Cell / route and seed | n_rep | Splits | Repeat actions | Repeat calls | Funded repeats | KG compares | KG flips | Infeasible singletons | Mixture error | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Homo-Null-20 500 / A100 | 12 | 0 | 66 | 98 | 14 | 88 | 38 | 1 | 2.842e-14 | 12.689 |
| Homo-Null-20 500 / A101 | 18 | 0 | 74 | 82 | 11 | 101 | 48 | 1 | 5.684e-14 | 16.190 |
| Homo-Null-20 500 / C100 | 19 | 0 | 49 | 80 | 9 | 72 | 26 | 0 | 0.000e+00 | 13.349 |
| HD-Nonlin-20 300 / A100 | 21 | 0 | 27 | 32 | 2 | 57 | 18 | 0 | 1.421e-14 | 8.121 |
| HD-Nonlin-20 300 / A101 | 22 | 0 | 40 | 43 | 1 | 60 | 27 | 1 | 1.279e-13 | 7.580 |
| HD-Nonlin-20 300 / C100 | 12 | 1 | 31 | 46 | 2 | 50 | 18 | 0 | 1.279e-13 | 7.928 |
| HD-Spectral-30 300 / A100 | 10 | 0 | 43 | 49 | 9 | 58 | 29 | 3 | 0.000e+00 | 6.090 |
| HD-Spectral-30 300 / A101 | 35 | 1 | 52 | 73 | 17 | 51 | 27 | 0 | 1.279e-13 | 5.589 |
| HD-Spectral-30 300 / C100 | 21 | 0 | 36 | 39 | 5 | 58 | 32 | 2 | 0.000e+00 | 8.588 |
| ED-Staff-24 300 / A100 | 7 | 0 | 49 | 87 | 13 | 42 | 19 | 0 | 5.684e-14 | 3.694 |
| ED-Staff-24 300 / C103 | 2 | 0 | 33 | 62 | 8 | 39 | 11 | 0 | 7.105e-14 | 4.184 |
| Microgrid-BESS-24 500 / A100 | 4 | 0 | 84 | 140 | 14 | 81 | 35 | 0 | 2.842e-14 | 9.687 |
| Microgrid-BESS-24 500 / A101 | 8 | 0 | 99 | 108 | 15 | 105 | 62 | 4 | 1.705e-13 | 14.411 |
| Microgrid-BESS-24 500 / C101 | 0 | 0 | 106 | 172 | 25 | 84 | 29 | 0 | 3.979e-13 | 11.210 |

## Paired quiet-quartile constraint variance

After each trajectory, rank distinct sites by physical constraint variance then arrival ID. Take the first ⌈n/4⌉ and compare median absolute log variance ratios. Both fits share the R2 terminal blocks, partition, axes, clipping and 16-df site blend. The arithmetic fit uses the pooled root. C refits the residual coefficients on the same basis. A single leaf makes the two centers identical when the floor is inactive.

| Cell / route and seed | Quiet / visited | Constraint leaves | Floor hits | Arithmetic | Harmonic | Reduction |
|---|---:|---:|---:|---:|---:|---:|
| HD-Nonlin-20 300 / A100 | 58/231 | 1 | 0 | 4.040541 | 4.040541 | +0.00% |
| HD-Nonlin-20 300 / A101 | 58/229 | 1 | 0 | 2.838278 | 2.838278 | +0.00% |
| HD-Nonlin-20 300 / C100 | 50/198 | 1 | 0 | 0.512600 | 0.512600 | +0.00% |
| HD-Spectral-30 300 / A100 | 54/216 | 1 | 0 | 3.860123 | 3.860123 | +0.00% |
| HD-Spectral-30 300 / A101 | 46/182 | 2 | 0 | 4.891379 | 2.819054 | +42.37% |
| HD-Spectral-30 300 / C100 | 57/225 | 1 | 0 | 2.396531 | 2.396531 | +0.00% |

- HD-Nonlin-20, A seeds 100 and 101, median 3.439410 → 3.439410, reduction +0.00%. The 50% smoke target was missed.
- HD-Spectral-30, A seeds 100 and 101, median 4.375751 → 3.339589, reduction +23.68%. The 50% smoke target was missed.

## Scope

The pinned R1 summary supplies per-seed utility, raw and displayed HV, and CVR. It gives only cell means for splits and report size. The variance comparison changes the center on the same R2 archives. The five-seed mechanism test on archived R1 states and the 200-run pilot remain separate.
