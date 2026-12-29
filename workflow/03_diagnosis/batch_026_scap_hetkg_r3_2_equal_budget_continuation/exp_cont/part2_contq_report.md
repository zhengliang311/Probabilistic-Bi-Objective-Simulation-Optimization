# Round 26 · ContQ_HalfHorizon

**Part 2 passed 1/2 cells.** Stopped after 10 runs. Part 3 was not launched.

## Stop-screen at B = 300

The decision uses unrounded means and counts over seeds 100–104.

| Cell | Mean | Count | Result |
| --- | --- | --- | --- |
| ED-Staff-24 | U = 0.19102193083877578, requires ≥ 0.15 | Positive HV = 5/5, requires 5 | PASS |
| Het-RZDT2 | HVr = 0.9585384312230064, requires ≥ 0.960 | Dual = 5/5, requires ≥4 | FAIL |

Mean reported HVr fell short by 0.001461568777. Mean archive HVr was 0.986785, a gap of 0.028247 between the feasible sites sampled and the final recommendations.


| Seed | ED U | c64 U | upside64 U | RZDT2 HVr | c64 HVr | upside64 HVr |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | 0.256404 | 0.108332 | 0.096922 | 0.939988 | 0.858592 | 0.930101 |
| 101 | 0.130840 | 0.240392 | 0.247539 | 0.944936 | 0.970742 | 0.980562 |
| 102 | 0.230168 | 0.190741 | 0.000000 | 0.938469 | 0.896359 | 0.982765 |
| 103 | 0.184336 | 0.100499 | 0.251036 | 0.978167 | 0.953611 | 0.986212 |
| 104 | 0.153361 | 0.222488 | 0.118874 | 0.991132 | 0.587270 | 0.989276 |
| Mean | 0.191022 | 0.172490 | 0.142874 | 0.958538 | 0.853315 | 0.973784 |

### ED-Staff-24

ContQ reversed the short-price choice 37 times in 857 comparisons. Equal-count ties accounted for 1 of these comparisons. The short comparison used the greedy fallback on 50 of 868 decisions.

On seed 102 ContQ reported 7 sites with CVR 0.000000. It spent 115 calls on repeats versus 151 for c64 and 165 for upside64. The three archives held 136, 90 and 81 distinct sites, respectively. The upside64 report was empty.

| Seed | Method | U | HVr | Arch | CVR | Size | Pos | Dual | G | Flips/checked | Unique sites | Repeat calls | Wall s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | ContQ | 0.256404 | 0.596140 | — | 0.000000 | 9 | 1 | — | 0 | 10/171 | 133 | 113 | 6.582 |
| 100 | c64 | 0.108332 | 0.251871 | — | 0.000000 | 2 | 1 | — | 0 | — | 105 | 131 | 8.031 |
| 100 | upside64 | 0.096922 | 0.349081 | — | 0.272727 | 11 | 1 | — | 0 | — | 140 | 108 | 39.141 |
| 101 | ContQ | 0.130840 | 0.304204 | — | 0.000000 | 5 | 1 | — | 0 | 4/164 | 120 | 121 | 5.989 |
| 101 | c64 | 0.240392 | 0.558912 | — | 0.000000 | 9 | 1 | — | 0 | — | 120 | 133 | 7.932 |
| 101 | upside64 | 0.247539 | 0.575529 | — | 0.000000 | 15 | 1 | — | 0 | — | 149 | 100 | 51.394 |
| 102 | ContQ | 0.230168 | 0.535140 | — | 0.000000 | 7 | 1 | — | 0 | 13/172 | 136 | 115 | 6.748 |
| 102 | c64 | 0.190741 | 0.443472 | — | 0.000000 | 1 | 1 | — | 0 | — | 90 | 151 | 8.301 |
| 102 | upside64 | 0.000000 | 0.000000 | — | 1.000000 | 0 | 0 | — | 0 | — | 81 | 165 | 31.592 |
| 103 | ContQ | 0.184336 | 0.532190 | — | 0.200000 | 5 | 1 | — | 0 | 5/191 | 132 | 120 | 6.851 |
| 103 | c64 | 0.100499 | 0.233659 | — | 0.000000 | 3 | 1 | — | 0 | — | 111 | 120 | 8.549 |
| 103 | upside64 | 0.251036 | 0.583660 | — | 0.111111 | 9 | 1 | — | 0 | — | 122 | 119 | 87.621 |
| 104 | ContQ | 0.153361 | 0.356565 | — | 0.000000 | 2 | 1 | — | 0 | 5/159 | 95 | 146 | 5.803 |
| 104 | c64 | 0.222488 | 0.517285 | — | 0.000000 | 7 | 1 | — | 0 | — | 110 | 127 | 7.909 |
| 104 | upside64 | 0.118874 | 0.299667 | — | 0.333333 | 3 | 1 | — | 0 | — | 89 | 151 | 30.862 |

### Het-RZDT2

ContQ reversed the short-price choice 71 times in 689 comparisons. Equal-count ties accounted for 8 of these comparisons. The short comparison used the greedy fallback on 11 of 763 decisions.

Both islands contributed on every seed. Seeds 100, 101, 102 had reported HVr below 0.960 despite archive HVr of at least 0.976194. Their combined deficit of 0.056606679 exceeded the other seeds’ combined surplus of 0.049298835. Only the five-seed mean enters the HVr test.

| Seed | Method | U | HVr | Arch | CVR | Size | Pos | Dual | G | Flips/checked | Unique sites | Repeat calls | Wall s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | ContQ | 0.508843 | 0.939988 | 0.990834 | 0.000000 | 7 | 1 | True | 0 | 16/154 | 54 | 210 | 6.577 |
| 100 | c64 | 0.464781 | 0.858592 | 0.993757 | 0.000000 | 9 | 1 | True | 0 | — | 57 | 201 | 5.639 |
| 100 | upside64 | 0.503491 | 0.930101 | 0.937522 | 0.000000 | 8 | 1 | True | 0 | — | 66 | 192 | 28.739 |
| 101 | ContQ | 0.505714 | 0.944936 | 0.989813 | 0.100000 | 10 | 1 | True | 0 | 9/142 | 60 | 202 | 6.918 |
| 101 | c64 | 0.520434 | 0.970742 | 0.977684 | 0.111111 | 9 | 1 | True | 0 | — | 104 | 121 | 6.140 |
| 101 | upside64 | 0.530807 | 0.980562 | 0.987949 | 0.000000 | 14 | 1 | True | 0 | — | 76 | 169 | 29.902 |
| 102 | ContQ | 0.508021 | 0.938469 | 0.976194 | 0.000000 | 6 | 1 | True | 0 | 16/144 | 57 | 202 | 6.284 |
| 102 | c64 | 0.485225 | 0.896359 | 0.983051 | 0.000000 | 5 | 1 | True | 0 | — | 73 | 168 | 5.526 |
| 102 | upside64 | 0.532000 | 0.982765 | 0.989826 | 0.000000 | 9 | 1 | True | 0 | — | 59 | 199 | 25.079 |
| 103 | ContQ | 0.526921 | 0.978167 | 0.985254 | 0.058824 | 17 | 1 | True | 0 | 9/124 | 80 | 183 | 6.345 |
| 103 | c64 | 0.513218 | 0.953611 | 0.967012 | 0.050000 | 20 | 1 | True | 0 | — | 106 | 146 | 6.968 |
| 103 | upside64 | 0.531276 | 0.986212 | 0.996564 | 0.047619 | 21 | 1 | True | 1 | — | 74 | 189 | 25.708 |
| 104 | ContQ | 0.536529 | 0.991132 | 0.991830 | 0.000000 | 11 | 1 | True | 0 | 21/125 | 68 | 191 | 5.657 |
| 104 | c64 | 0.317907 | 0.587270 | 0.992619 | 0.000000 | 12 | 1 | False | 0 | — | 144 | 54 | 6.553 |
| 104 | upside64 | 0.526818 | 0.989276 | 0.990506 | 0.181818 | 11 | 1 | True | 0 | — | 84 | 166 | 24.011 |

The all-zero design was sampled on every seed. Its final probability fell below the 0.75 eligibility threshold on seeds 100, 101, 102. Those runs spent 202–210 calls on repeats, and 41/41 flips chose left-side pairs. The histories show which sites were eligible, but cannot isolate the effect of any one flip.

| Seed | Arch − HVr | p at origin | Left flips | Left eligible | Left reported |
| --- | --- | --- | --- | --- | --- |
| 100 | 0.050845 | 0.295231 | 16 | 6 | 2 |
| 101 | 0.044877 | 0.459506 | 9 | 7 | 3 |
| 102 | 0.037725 | 0.350658 | 16 | 4 | 1 |
| 103 | 0.007087 | 0.998672 | 3 | 23 | 7 |
| 104 | 0.000698 | 0.984472 | 16 | 6 | 3 |

## Implementation checks

| In-memory core file | Physical lines |
| --- | --- |
| `runner.py` | 186 |
| `acquisition_report.py` | 299 |
| `variance_event.py` | 340 |
| `mean_proposals.py` | 270 |
| `__init__.py` | 5 |
| Total | 1,100 / 1,100 |

Manifest SHA-256 `5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909`, using the Round 25 alternatives25.py formula. The mean module uses Round 25 whitespace compaction. All five files compiled before execution.

- ContQ compared a leader prefix of one block with max(1, H // 4) pairs at the highest-upside unselected paid site. Both plans spent H calls using the same greedy completion. Only the first block was executed, switching for Δ > 1e−12.
- Equal-count plans [[2, 3], [3, 2]] gave Δ = 0.0. The leader was retained without drawing. The empty paid set returned no label and the coordinate tie chose site 1.
- Het-RZDT2, seed 100, B = 46 spent exactly H on 18/18 plans, including 10 forced completions. Only the spawned child drew the 5 continuation blocks of 32 normals and their negatives. Proposals, discovery and short prices used the parent stream.
- Fixed-action NoCross **PASS** on 7/7 checks at seed 100, B = 46. Pair spreads 11 and 15 changed target S from 244.0 to 452.0 with 15 matched reports and 13 subsequent forecasts.

## Reading the comparisons

U is coverage utility. HVr is the displayed report hypervolume (raw HV for ED). Arch is the archive ratio. G counts constraint splits. A dual report has strictly positive hypervolume contributions from both islands. Repeat calls count optional calls at previously paid sites. Unique sites count distinct archive locations. Dashes denote inapplicable fields.

The c64 rows come from Round 25 exp_dp_r2_refinement/dp4c_64anti_results.json, the local DP4c_K2_64Anti history used in Part 1. The upside64 rows come from the Linux rows25 archive. Wall times include host-specific effects. The archived Linux c64 result differs on Het-RZDT2 seed 103. Its mean HVr is 0.8520762977462681 versus 0.8533146417623184 locally.
