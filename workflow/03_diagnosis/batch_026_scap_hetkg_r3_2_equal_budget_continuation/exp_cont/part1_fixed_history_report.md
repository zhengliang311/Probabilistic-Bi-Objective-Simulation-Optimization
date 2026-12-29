# Round 26 Part 1 · Equal budgets on fixed c64 histories

**One forced pair changes the allocation on most decisions.** All five comparisons have negative mean Δ in both cells. Full commitment raises challenger eligibility most, but displaces the most fresh sites and has the lowest win rate.

## Replay and accounting

Both B = 300 cells, seeds 100–104. All 10 Full replays match every committed non-time field in `dp4c_64anti_results.json` (max |difference| = 0.0, tolerance < 10⁻¹²). All 1,582 optional actions executed the c64 choice at its stated cost. Duplicate integer slate rows = 0. Of 1,574 steps with H ≥ 2, 1,549 had positive upside (ED 812/812, RZDT2 737/762).

All 9,294 completions spent H calls. Of 7,745 paired comparisons, 950 matched by action counts. Independent evaluation of both sides gave max |Δ| = 0.0 on these ties. Each shadow used a separate generator after replay, seeded by 1000003 × seed + zero-based optional step. Each state shared 32 independent Gaussian vectors and their negatives across completions.

## Paired comparisons

**1** `Cont1_Exact` · **2** `Cont2_TwoPair` · **Q** `ContQ_QuarterH` · **H** `ContH_FullCommit` · **PW** `Cont1_ProbWeighted`.

N counts nominated steps, including equal-count ties. Δ is challenger minus leader in frozen report value. Cost is the leader’s fresh openings minus the challenger’s. Win requires Δ > 10⁻¹² and the second rate also requires Δ > 2 paired SE. Δ columns use 10⁻³ units, first among wins and then over all N. Eligibility is the fraction of draws with the nominated site at p′ ≥ .75 under each plan. Lost is the fraction with any eligible site opened only by the leader.

| State | Rule | N | Ties % | Cost mean / p90 | Win / >2SE % | Δ wins / all (×10⁻³) | Eligible a → b % | Gain pp | Lost % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 | 1 | 812 | 11.3 | 0.058 / 0 | 28.45 / 4.31 | 0.2609 / -0.1935 | 1.10 → 1.13 | +0.025 | 3.90 |
| ED-Staff-24 | 2 | 812 | 6.2 | 0.123 / 1 | 26.35 / 4.31 | 0.3425 / -0.3826 | 1.10 → 1.20 | +0.098 | 6.13 |
| ED-Staff-24 | Q | 812 | 0.2 | 0.860 / 2 | 5.05 / 0.00 | 1.5427 / -5.0829 | 1.10 → 2.46 | +1.357 | 25.26 |
| ED-Staff-24 | H | 812 | 0.0 | 6.778 / 11 | 0.74 / 0.00 | 2.6334 / -41.9859 | 1.10 → 2.90 | +1.791 | 62.04 |
| ED-Staff-24 | PW | 812 | 34.4 | 0.036 / 0 | 29.43 / 7.76 | 0.3610 / -0.0264 | 25.64 → 26.96 | +1.316 | 3.19 |
| Het-RZDT2 | 1 | 737 | 17.1 | 0.064 / 0 | 27.68 / 3.66 | 0.2093 / -0.1746 | 14.79 → 15.40 | +0.602 | 4.49 |
| Het-RZDT2 | 2 | 737 | 13.0 | 0.096 / 1 | 29.85 / 2.58 | 0.4309 / -0.1996 | 14.79 → 16.16 | +1.367 | 5.13 |
| Het-RZDT2 | Q | 737 | 1.8 | 0.919 / 2 | 29.72 / 2.44 | 3.2647 / -0.8412 | 14.79 → 22.00 | +7.202 | 27.10 |
| Het-RZDT2 | H | 737 | 0.3 | 4.664 / 10 | 6.78 / 0.95 | 1.9320 / -18.5282 | 14.79 → 23.96 | +9.167 | 57.89 |
| Het-RZDT2 | PW | 737 | 39.3 | 0.050 / 0 | 27.68 / 10.18 | 0.1690 / -0.0252 | 31.38 → 31.97 | +0.596 | 4.32 |

### ED-Staff-24

On s102 with an empty paid-slate report, one pair won 20/47 comparisons. Full commitment won 0/47 and displaced 5.85 openings on average. In these states full commitment turned positive leader value into zero on 31.65% of draws and zero into positive value on 3.32%. The corresponding one-pair rates were 0.20% and 0.13%.

| State | Rule | N | Ties % | Cost mean / p90 | Win / >2SE % | Δ wins / all (×10⁻³) | Eligible a → b % | Gain pp | Lost % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Empty | 1 | 235 | 19.6 | 0.030 / 0 | 35.32 / 3.40 | 0.3336 / -0.0995 | 1.72 → 1.70 | -0.020 | 2.06 |
| Empty | 2 | 235 | 13.2 | 0.055 / 1 | 37.87 / 3.40 | 0.4009 / -0.1485 | 1.72 → 1.77 | +0.047 | 2.20 |
| Empty | Q | 235 | 0.9 | 0.860 / 2 | 9.36 / 0.00 | 2.0165 / -5.1144 | 1.72 → 2.95 | +1.230 | 14.41 |
| Empty | H | 235 | 0.0 | 7.191 / 12 | 0.85 / 0.00 | 6.8150 / -71.4782 | 1.72 → 3.26 | +1.543 | 39.19 |
| Empty | PW | 235 | 40.0 | 0.034 / 0 | 27.66 / 4.68 | 0.5561 / +0.0576 | 18.68 → 19.11 | +0.426 | 2.08 |
| Nonempty | 1 | 577 | 8.0 | 0.069 / 1 | 25.65 / 4.68 | 0.2201 / -0.2317 | 0.85 → 0.90 | +0.043 | 4.65 |
| Nonempty | 2 | 577 | 3.3 | 0.151 / 1 | 21.66 / 4.68 | 0.3009 / -0.4779 | 0.85 → 0.97 | +0.119 | 7.73 |
| Nonempty | Q | 577 | 0.0 | 0.860 / 2 | 3.29 / 0.00 | 0.9941 / -5.0701 | 0.85 → 2.26 | +1.408 | 29.68 |
| Nonempty | H | 577 | 0.0 | 6.610 / 11 | 0.69 / 0.00 | 0.5427 / -29.9744 | 0.85 → 2.75 | +1.893 | 71.34 |
| Nonempty | PW | 577 | 32.1 | 0.036 / 0 | 30.16 / 9.01 | 0.2881 / -0.0607 | 28.48 → 30.16 | +1.679 | 3.64 |
| s102 | 1 | 155 | 7.1 | 0.058 / 0 | 37.42 / 9.68 | 0.2138 / -0.1857 | 2.94 → 2.99 | +0.050 | 2.46 |
| s102 | 2 | 155 | 3.2 | 0.129 / 1 | 32.90 / 8.39 | 0.3075 / -0.3595 | 2.94 → 3.06 | +0.121 | 3.84 |
| s102 | Q | 155 | 0.0 | 1.090 / 2 | 10.97 / 0.00 | 1.4936 / -4.9082 | 2.94 → 5.41 | +2.470 | 23.60 |
| s102 | H | 155 | 0.0 | 6.490 / 11 | 1.94 / 0.00 | 0.6713 / -39.3756 | 2.94 → 6.09 | +3.145 | 48.41 |
| s102 | PW | 155 | 36.8 | 0.032 / 0 | 29.68 / 12.26 | 0.4372 / +0.0009 | 38.63 → 39.68 | +1.048 | 2.06 |
| s102 empty | 1 | 47 | 8.5 | 0.021 / 0 | 42.55 / 8.51 | 0.2985 / -0.1346 | 1.73 → 1.63 | -0.100 | 1.63 |
| s102 empty | 2 | 47 | 6.4 | 0.000 / 0 | 38.30 / 8.51 | 0.3746 / -0.1614 | 1.73 → 1.73 | +0.000 | 1.99 |
| s102 empty | Q | 47 | 0.0 | 1.128 / 2 | 12.77 / 0.00 | 3.2024 / -5.0922 | 1.73 → 4.72 | +2.992 | 18.02 |
| s102 empty | H | 47 | 0.0 | 5.851 / 9.8 | 0.00 / 0.00 | — / -56.7302 | 1.73 → 5.12 | +3.391 | 33.08 |
| s102 empty | PW | 47 | 34.0 | 0.021 / 0 | 31.91 / 10.64 | 0.4889 / +0.0905 | 30.98 → 31.08 | +0.100 | 0.93 |

Win % / mean fresh openings displaced, by seed and current paid-slate report.

| Seed | Report | N | 1 | 2 | Q | H | PW |
|---|---|---:|---:|---:|---:|---:|---:|
| 100 | empty | 63 | 33.3 / 0.079 | 33.3 / 0.127 | 7.9 / 0.762 | 0.0 / 6.063 | 33.3 / 0.111 |
| 100 | nonempty | 98 | 23.5 / 0.112 | 18.4 / 0.163 | 0.0 / 0.735 | 0.0 / 7.541 | 28.6 / 0.092 |
| 101 | empty | 46 | 32.6 / 0.043 | 41.3 / 0.087 | 6.5 / 0.674 | 4.3 / 7.543 | 19.6 / -0.022 |
| 101 | nonempty | 127 | 27.6 / 0.079 | 17.3 / 0.142 | 0.8 / 0.866 | 0.8 / 5.732 | 26.8 / 0.008 |
| 102 | empty | 47 | 42.6 / 0.021 | 38.3 / 0.000 | 12.8 / 1.128 | 0.0 / 5.851 | 31.9 / 0.021 |
| 102 | nonempty | 108 | 35.2 / 0.074 | 30.6 / 0.185 | 10.2 / 1.074 | 2.8 / 6.769 | 28.7 / 0.037 |
| 103 | empty | 47 | 31.9 / -0.021 | 36.2 / -0.021 | 10.6 / 1.064 | 0.0 / 8.383 | 25.5 / -0.043 |
| 103 | nonempty | 119 | 29.4 / 0.059 | 26.1 / 0.143 | 5.0 / 0.824 | 0.0 / 6.958 | 37.8 / 0.059 |
| 104 | empty | 32 | 37.5 / 0.000 | 43.8 / 0.062 | 9.4 / 0.625 | 0.0 / 9.125 | 25.0 / 0.094 |
| 104 | nonempty | 125 | 13.6 / 0.032 | 16.8 / 0.128 | 0.8 / 0.800 | 0.0 / 6.304 | 28.8 / 0.000 |

### Het-RZDT2

Late follows Round 25 §4.5, with at least 100 calls spent and H ≥ 2. On seeds 100, 102 and 104, upside nominated the all-zero design on 334/339 late steps, probability weighting on 0/339. One pair changed counts on all 339 late steps. Of the 12 late Q wins above two SE, 12 came from s100. Rows marked zero condition on each rule’s own nomination.

On s104, one pair won 28/101 late comparisons at the all-zero design. In 24 wins, including 5 of 5 above two SE, the site never reached .75 on any draw under either completion. Those gains came from other sites in the optimized report.

| State | Rule | N | Ties % | Cost mean / p90 | Win / >2SE % | Δ wins / all (×10⁻³) | Eligible a → b % | Gain pp | Lost % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| s100 late | 1 | 125 | 0.0 | 0.088 / 1 | 30.40 / 0.80 | 0.3764 / -0.4496 | 0.00 → 0.85 | +0.850 | 2.16 |
| s100 late | 2 | 125 | 0.0 | 0.160 / 1 | 48.00 / 0.00 | 0.9076 / -0.2052 | 0.00 → 3.08 | +3.075 | 2.99 |
| s100 late | Q | 125 | 0.0 | 1.120 / 3 | 70.40 / 9.60 | 5.3991 / +2.9605 | 0.00 → 12.85 | +12.850 | 16.00 |
| s100 late | H | 125 | 0.0 | 2.912 / 5 | 13.60 / 3.20 | 4.2336 / -21.0370 | 0.00 → 15.54 | +15.538 | 32.32 |
| s100 late | PW | 125 | 32.8 | 0.040 / 0 | 25.60 / 11.20 | 0.2010 / -0.0749 | 31.11 → 31.77 | +0.662 | 2.09 |
| s102 late | 1 | 108 | 0.0 | 0.120 / 1 | 18.52 / 0.93 | 0.1407 / -0.4078 | 0.14 → 0.22 | +0.072 | 3.30 |
| s102 late | 2 | 108 | 0.0 | 0.148 / 1 | 12.04 / 0.00 | 0.1718 / -0.8698 | 0.14 → 0.69 | +0.550 | 3.52 |
| s102 late | Q | 108 | 0.0 | 0.546 / 2 | 10.19 / 0.00 | 2.0734 / -4.5806 | 0.14 → 8.29 | +8.145 | 8.00 |
| s102 late | H | 108 | 0.0 | 1.352 / 3 | 3.70 / 0.00 | 0.7120 / -25.6169 | 0.14 → 11.33 | +11.183 | 20.99 |
| s102 late | PW | 108 | 52.8 | 0.083 / 0 | 23.15 / 16.67 | 0.1614 / -0.0366 | 20.33 → 20.57 | +0.246 | 3.07 |
| s104 late | 1 | 106 | 0.0 | 0.104 / 1 | 27.36 / 4.72 | 0.0830 / -0.0711 | 0.07 → 0.07 | +0.000 | 3.32 |
| s104 late | 2 | 106 | 0.0 | 0.142 / 1 | 25.47 / 1.89 | 0.1125 / -0.1352 | 0.07 → 0.15 | +0.074 | 3.36 |
| s104 late | Q | 106 | 0.0 | 0.840 / 2 | 10.38 / 0.00 | 0.9124 / -1.8206 | 0.07 → 1.43 | +1.356 | 18.19 |
| s104 late | H | 106 | 0.0 | 6.179 / 10 | 8.49 / 0.00 | 1.4215 / -6.8796 | 0.07 → 2.18 | +2.108 | 58.37 |
| s104 late | PW | 106 | 28.3 | 0.094 / 1 | 33.96 / 12.26 | 0.1197 / +0.0109 | 1.98 → 1.99 | +0.015 | 3.32 |
| Three late | 1 | 339 | 0.0 | 0.103 / 1 | 25.66 / 2.06 | 0.2244 / -0.3179 | 0.07 → 0.41 | +0.336 | 2.89 |
| Three late | 2 | 339 | 0.0 | 0.150 / 1 | 29.50 / 0.59 | 0.5973 / -0.3950 | 0.07 → 1.40 | +1.332 | 3.27 |
| Three late | Q | 339 | 0.0 | 0.850 / 2 | 32.45 / 3.54 | 4.6179 / -0.9369 | 0.07 → 7.83 | +7.757 | 14.14 |
| Three late | H | 339 | 0.0 | 3.437 / 8 | 8.85 / 1.18 | 2.9204 / -18.0693 | 0.07 → 10.02 | +9.951 | 36.86 |
| Three late | PW | 339 | 37.8 | 0.071 / 1 | 27.43 / 13.27 | 0.1589 / -0.0358 | 18.57 → 18.89 | +0.327 | 2.78 |
| Three late zero | 1 | 334 | 0.0 | 0.096 / 1 | 25.75 / 2.10 | 0.2269 / -0.3227 | 0.07 → 0.41 | +0.342 | 2.93 |
| Three late zero | 2 | 334 | 0.0 | 0.141 / 1 | 29.64 / 0.60 | 0.6032 / -0.4010 | 0.07 → 1.42 | +1.352 | 3.32 |
| Three late zero | Q | 334 | 0.0 | 0.853 / 2 | 32.63 / 3.59 | 4.6602 / -0.9510 | 0.07 → 7.94 | +7.873 | 14.35 |
| Three late zero | H | 334 | 0.0 | 3.467 / 8 | 8.68 / 1.20 | 3.0208 / -18.3398 | 0.07 → 10.17 | +10.100 | 37.41 |
| Three late zero | PW | 0 | — | — | — | — | — | — | — |
| All seeds zero | 1 | 531 | 14.3 | 0.062 / 0 | 28.06 / 3.20 | 0.2332 / -0.2191 | 13.37 → 13.82 | +0.450 | 3.30 |
| All seeds zero | 2 | 531 | 12.8 | 0.094 / 1 | 31.26 / 2.26 | 0.5001 / -0.2504 | 13.37 → 14.61 | +1.239 | 3.43 |
| All seeds zero | Q | 531 | 2.3 | 0.904 / 3 | 34.65 / 2.82 | 3.5915 / -0.7052 | 13.37 → 20.57 | +7.200 | 18.19 |
| All seeds zero | H | 531 | 0.4 | 3.861 / 8 | 8.85 / 1.32 | 2.0433 / -18.3734 | 13.37 → 22.51 | +9.140 | 45.41 |
| All seeds zero | PW | 151 | 49.0 | 0.013 / 0 | 29.14 / 6.62 | 0.0804 / -0.0015 | 47.59 → 47.62 | +0.031 | 4.84 |

## Added wall time and physical lines

Measured with five local workers and one thread per BLAS and numerical library. Each standalone comparison includes the shared leader once. Skip sums measured stages through the count test on ties and the full comparison otherwise. Times exclude nomination, shown separately.

| Rule | Build a ms | Build b ms | Two inside calls ms | Full / skip ms per comparison | Full / skip s per 300 calls | ED skip s | RZ skip s |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 3.716 | 3.697 | 2.057 | 10.558 / 10.070 | 1.635 / 1.560 | 1.583 | 1.537 |
| 2 | 3.716 | 3.639 | 2.028 | 10.463 / 10.140 | 1.621 / 1.571 | 1.588 | 1.553 |
| Q | 3.716 | 2.400 | 1.958 | 9.135 / 9.106 | 1.415 / 1.411 | 1.399 | 1.422 |
| H | 3.716 | 0.909 | 1.539 | 7.208 / 7.205 | 1.117 / 1.116 | 1.082 | 1.151 |
| PW | 3.716 | 3.661 | 2.051 | 10.500 / 9.401 | 1.626 / 1.456 | 1.488 | 1.424 |

Mean per history was 5.794 s for c64 optimization and 4.449 s for all five shadows together, including 0.236 s for witness reconstruction and both nominations. The full local panel took 29.23 s.

| In-memory source | runner | acquisition_report | variance_event | mean_proposals | `__init__` | Total | ≤ 1,100 |
|---|---:|---:|---:|---:|---:|---:|---|
| `c64` | 186 | 277 | 340 | 291 | 5 | 1,099 | Yes |
| `Cont1_Exact` | 186 | 298 | 340 | 270 | 5 | 1,099 | Yes |
| `ContH_FullCommit` | 186 | 298 | 340 | 270 | 5 | 1,099 | Yes |
| `max(Cont1,ContH)` | 186 | 298 | 340 | 270 | 5 | 1,099 | Yes |

The baseline uses `loc_64()`. Each compile-only projection shares the greedy loop, simplifies the full-slate mask and isolates comparison draws. Each totals 1,120 before applying Round 25’s `compact()` to 21 blank lines in `mean_proposals.py`. No source was installed.

## Interpretation and limits

The one-pair comparison usually changes the completion while preserving most openings. On the three late RZDT2 histories, weighting by current probability removes the all-zero option. Longer commitments can improve its eligibility, but can also forgo more valuable opportunities elsewhere. Eligibility alone does not determine the optimized report.

The committed ledger contains action aggregates. Separate Linux traces agree on 448/449 recorded choices on RZDT2 seeds 100, 102 and 104.

These are dependent decisions on frozen development histories. The paired SE measures only draw variation at a state. Δ measures open-loop value under the planning model. Policy performance after changing a decision remains unknown. Part 2 awaits Neon predeclaration.
