# Protocol A · Untuned Path A falsification

**STOP at A1a** after 5 scored histories. All comparisons used the unrounded five-seed means.

ED utility was 0.0261646754089926 with 4/5 positive reports. A1a (≥ .17 and 5/5) **FAIL**. Official ED cell (≥ .15 and 5/5) **FAIL**.

A1b and A2 were withheld. Path A D_X and D_P are unmeasured.

## Sequential screen


| Cell | Method | Mean U | HV or HVr | Arch | CVR | Positive | Dual | G |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ED | Path A | 0.0261646754089926 | 0.2900575650706656 | — | 0.24 | 4 | — | 0 |
| ED | Windows c64 | 0.17249037985131102 | 0.4010401331542981 | — | 0.0 | 5 | — | 0 |
| ED | ContQ | 0.19102193083877578 | 0.46484780051579216 | — | 0.039999999999999994 | 5 | — | 0 |

### ED

Paid first actions numbered 385 of 720. Full depth was selected in 545/716 (76.12%) nominations, including 429 with all lower bounds zero. Duplicate count vectors accounted for 523/4240 (12.33%) prices. The winning counts allowed another first action in 106 decisions.

Across menus with distinct first actions, 571/720 choices differed from the greedy leader. The paid challenger won 129/716 times when nominated with a distinct first action.

| Seed | U | HV or HVr | Arch | CVR | Size | Pos | Dual | G | Eligible | Unique | Repeat calls | Seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 0.17272020827421142 | 0.41468316583284137 | — | 0.19999999999999996 | 5 | 1 | — | 0 | 13 | 100 | 125 | 9.707849800004624 |
| 101 | 0.13171385064675045 | 0.30623470275369497 | — | 0.0 | 1 | 1 | — | 0 | 3 | 95 | 142 | 10.516492099966854 |
| 102 | 0.09365437473750621 | 0.21774642126470187 | — | 0.0 | 1 | 1 | — | 0 | 5 | 105 | 130 | 10.902438799967058 |
| 103 | 0.2200531335492859 | 0.5116235355020897 | — | 0.0 | 9 | 1 | — | 0 | 28 | 93 | 145 | 10.99472129996866 |
| 104 | -0.487318190162791 | 0.0 | — | 1.0 | 2 | 0 | — | 0 | 4 | 92 | 142 | 10.472603500005789 |

The lowest U was -0.487318190162791 on seed 104 and the highest was 0.2200531335492859 on seed 103.
Seed 104 had zero feasible HV. Its 4 eligible sites yielded a report of size 2 with CVR 1.0. The highest terminal probability was 0.9467578312867974.

## Allocation by run

Full depth includes the single-pair case. Ties count prices beyond the first occurrence of each exact allocation vector within a menu. Paid and fresh count executed discretionary blocks.

| Cell | Mode | Seed | Paid | Fresh | Full depth / calls | Zero bound | Ties / prices | Switch / possible | Challenger / possible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ED | Full | 100 | 68 | 70 | 108/137 (78.83%) | 87 | 83/807 (10.29%) | 118/138 (85.51%) | 23/137 (16.79%) |
| ED | Full | 101 | 81 | 65 | 113/145 (77.93%) | 84 | 99/865 (11.45%) | 110/146 (75.34%) | 21/145 (14.48%) |
| ED | Full | 102 | 78 | 75 | 113/152 (74.34%) | 83 | 162/905 (17.90%) | 106/153 (69.28%) | 23/152 (15.13%) |
| ED | Full | 103 | 79 | 63 | 120/141 (85.11%) | 113 | 108/827 (13.06%) | 119/142 (83.80%) | 34/141 (24.11%) |
| ED | Full | 104 | 79 | 62 | 91/141 (64.54%) | 62 | 71/836 (8.49%) | 118/141 (83.69%) | 28/141 (19.86%) |

## Preflight

Fixed-action NoCross passed 7/7 checks with pair spreads 11 and 15. All 39 completions spent exactly H calls at B = 46, RZDT2 seed 100. The maximum anchor error was 2.7755575615628914e-17 over 8 checks (< 1e-12). The minimum of 2496 centered scores was -5.551115123125783e-17 (≥ −1e-10). All 8 antithetic blocks matched an independent copy of the spawned child stream. Comparison left the parent RNG unchanged.

## Execution record

Manifest SHA-256 `9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328`. Physical source length 1100. Windows Python 3.13.12, NumPy 2.4.3, SciPy 1.17.1. Five local workers with OMP, MKL, OpenBLAS and NumExpr limited to one thread each. Bytecode disabled. No Slurm jobs or confirmation seeds.

Each new row records its environment, manifest and SHA-256 of the compact ASCII JSON array of ordered [integer design, block cost] pairs, including scheduled blocks. Engineering scores use the original 1,000-draw evaluation banks. The Windows c64 comparison comes from Round 25 exp_dp_r2_refinement/dp4c_64anti_results.json. That file supplies the recorded scores without a separate environment dictionary.
