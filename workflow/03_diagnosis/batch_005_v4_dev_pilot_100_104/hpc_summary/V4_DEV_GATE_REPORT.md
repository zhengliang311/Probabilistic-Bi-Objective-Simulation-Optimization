# FH-HetKG v4 development results

1,215 runs across 17 cells and 15 methods, paired on seeds 100 through 104. Operational HV uses strict OOS feasibility. Synthetic HV uses the analytic ratio. Operational distances and ratios use one pooled feasible front per problem.
- ED-Staff-24 pooled HV 0.706146602 from 225 runs and 24 nondominated points.
- Microgrid-BESS-24 pooled HV 0.0298352424 from 210 runs and 5 nondominated points.

## G1  Operational comparisons  FAIL

Against SHetKG and FixedStage require higher utility, lower CVR and at least equal HV. Against each external method at B=800 require higher HV and utility with no increase in CVR.
Failed 13 of 22 comparisons. Unresolved HV matches 1.
- Failed on ED-Staff-24 B=300 vs SHetKG (HV -0.085112, U -0.022535, CVR -0.33492)
- Failed on ED-Staff-24 B=500 vs FH-HetKG-FixedStage (HV -0.071844, U -0.018516, CVR -0.06)
- Failed on ED-Staff-24 B=500 vs SHetKG (HV -0.15411, U -0.060072, CVR -0.038535)
- Failed on ED-Staff-24 B=800 vs BoTorch-qLogNEHVI (HV -0.19693, U -0.083426, CVR -0.2899)
- Failed on ED-Staff-24 B=800 vs SAASBO-cMOO (HV -0.13075, U -0.055818, CVR -0.30291)
- Failed on ED-Staff-24 B=800 vs SHetKG (HV -0.19481, U -0.080791, CVR +0.10375)
- Failed on Microgrid-BESS-24 B=300 vs SHetKG (HV -0.0021761, U +0.0031452, CVR +0.19333)
- Failed on Microgrid-BESS-24 B=500 vs FH-HetKG-FixedStage (HV -0.0014193, U +0.0017542, CVR +0)
- Failed on Microgrid-BESS-24 B=500 vs SHetKG (HV -0.0090341, U -0.0053648, CVR +0.44667)
- Failed on Microgrid-BESS-24 B=800 vs BoTorch-qLogNEHVI (HV -0.00032405, U -0.00049653, CVR +0.10714)
- Failed on Microgrid-BESS-24 B=800 vs FH-HetKG-FixedStage (HV -0.0027373, U -0.0036852, CVR +0.48333)
- Failed on Microgrid-BESS-24 B=800 vs SHetKG (HV -0.007617, U -0.0068944, CVR +0.47667)
- Failed on Microgrid-BESS-24 B=800 vs SK-MOO-MOCBA (HV +0.0031757, U +0.0038225, CVR +0.076667)
- Review ED-Staff-24 B=800 vs FH-HetKG-FixedStage (HV -0.0023634, U +0.11357, CVR -0.087677)

## G2  Disconnected front  FAIL

Het-RZDT2 must exceed 92% and beat SAASBO, SHetKG and Hom.
- B=300 mean HV 90.7981%, strongest rival FH-HetKG-Hom at 94.7694%.
- B=500 mean HV 99.0377%, strongest rival FH-HetKG-Hom at 95.9578%.
- B=800 mean HV 99.0107%, strongest rival FH-HetKG-Hom at 96.5897%.

## G3  Ablations, null control and strict Gauss comparison  FAIL

Joint ablation wins in HV and utility occurred in 25/73 cells. The null control requires an absolute HV gap below 1% and CVR at most 1%. Only the flagship's Gauss comparison enters G3.
- Homo-Null-20 B=300 absolute HV gap 1.2477%, CVR 0.0000%.
- Homo-Null-20 B=500 absolute HV gap 0.0474%, CVR 1.0000%.
- FH-HetKG strictly beats Gauss in HV and CVR on 4/8 cells. Misses include ED-Staff-24 B=800, Microgrid-BESS-24 B=300, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- FH-HetKG-Ord strictly beats Gauss in HV and CVR on 2/8 cells. Misses include ED-Staff-24 B=300, ED-Staff-24 B=500, ED-Staff-24 B=800, Microgrid-BESS-24 B=300, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- FH-HetKG-Risk01 strictly beats Gauss in HV and CVR on 2/8 cells. Misses include ED-Staff-24 B=300, ED-Staff-24 B=500, ED-Staff-24 B=800, Microgrid-BESS-24 B=300, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- Joint inversion on ED-Staff-24 B=300 vs FH-HetKG-Hom
- Joint inversion on ED-Staff-24 B=500 vs FH-HetKG-FixedStage
- Joint inversion on ED-Staff-24 B=500 vs FH-HetKG-Hom
- Joint inversion on ED-Staff-24 B=500 vs FH-HetKG-NoBasis
- Joint inversion on ED-Staff-24 B=800 vs FH-HetKG-Gauss
- Joint inversion on ED-Staff-24 B=800 vs FH-HetKG-Hom
- Joint inversion on ED-Staff-24 B=800 vs FH-HetKG-NoBasis
- Joint inversion on Microgrid-BESS-24 B=300 vs FH-HetKG-Unrep
- Joint inversion on Microgrid-BESS-24 B=500 vs FH-HetKG-Hom
- Joint inversion on Microgrid-BESS-24 B=800 vs FH-HetKG-FixedStage
- Joint inversion on Microgrid-BESS-24 B=800 vs FH-HetKG-Hom
- Joint inversion on Het-RZDT2 B=300 vs FH-HetKG-Gauss
- Joint inversion on Het-RZDT2 B=300 vs FH-HetKG-Hom
- Joint inversion on Het-RZDT2 B=500 vs FH-HetKG-Gauss
- Joint inversion on Het-RZDT2 B=800 vs FH-HetKG-Gauss
- Joint inversion on HD-Nonlin-20 B=300 vs FH-HetKG-FixedStage
- Joint inversion on HD-Nonlin-20 B=500 vs FH-HetKG-Gauss
- Joint inversion on HD-Skewed-20 B=500 vs FH-HetKG-FixedStage
- Joint inversion on HD-Skewed-20 B=500 vs FH-HetKG-Gauss
- Joint inversion on HD-Skewed-20 B=500 vs FH-HetKG-Unrep
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-FixedStage
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-Gauss
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-Hom
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-Unrep
- Joint inversion on Homo-Null-20 B=500 vs FH-HetKG-Gauss

## G4  Timing  PASS

Across 15 matched B=800 runs, FH-HetKG averaged 113.8745 s and SHetKG averaged 713.9749 s (6.2698x). Require under 150 s and at least 4x speedup.

## Paired challengers

Differences subtract Ord or Risk01 from the unconstrained flagship. Positive HV and utility and negative CVR favor the flagship. The last columns separate Risk01 exclusions by the cap from runs without eligible designs inside the reference box.

| Cell | HV vs Ord | U vs Ord | CVR vs Ord | HV vs Risk01 | U vs Risk01 | CVR vs Risk01 | Cap excluded all | None eligible |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 B=300 | +0.19113 | +0.14561 | -0.32637 | +0.21006 | +0.18973 | -0.15714 | 2/5 | 1/5 |
| ED-Staff-24 B=500 | +0.10694 | +0.14315 | -0.20889 | +0.10582 | +0.12927 | -0.066667 | 3/5 | 0/5 |
| ED-Staff-24 B=800 | +0.11147 | +0.1672 | -0.35901 | -0.016919 | +0.11791 | +0.0045455 | 0/5 | 1/5 |
| Microgrid-BESS-24 B=300 | -0.001706 | +0.00039874 | +0.061905 | +0.0013121 | +0.0039601 | -0.16667 | 1/5 | 4/5 |
| Microgrid-BESS-24 B=500 | -0.0058726 | -0.001981 | +0.2 | +0.0014251 | +0.0082458 | -0.2 | 2/5 | 3/5 |
| Microgrid-BESS-24 B=800 | -0.0020914 | +0.0012305 | +0.18333 | +0.0039072 | +0.00075924 | +0.41667 | 1/5 | 0/5 |
| Het-RZDT2 B=300 | -0.065595 | -0.035509 | +0 | +0.16565 | +0.089671 | +0 | 0/5 | 0/5 |
| Het-RZDT2 B=500 | -0.0010135 | -0.0018382 | +0.028266 | +0.16746 | +0.088627 | +0.05354 | 0/5 | 0/5 |
| Het-RZDT2 B=800 | -0.0021895 | -0.0014034 | +0.015385 | +0.16219 | +0.089255 | +0.0058608 | 0/5 | 0/5 |
| HD-Nonlin-20 B=300 | +0.01071 | +0.0069537 | -0.037457 | +0.012715 | +0.0077315 | +0.020778 | 0/5 | 0/5 |
| HD-Nonlin-20 B=500 | +0.036908 | +0.037691 | -0.11199 | -0.0062165 | -0.014075 | +0.012727 | 0/5 | 0/5 |
| HD-Skewed-20 B=300 | +0.022849 | +0.013512 | +0 | +0.013874 | +0.027538 | -0.026877 | 0/5 | 0/5 |
| HD-Skewed-20 B=500 | +0.028939 | +0.029649 | -0.080558 | +0.0051624 | -0.0080216 | +0.024694 | 0/5 | 0/5 |
| HD-Spectral-30 B=300 | +0.011998 | +0.016196 | -0.067341 | +0.025487 | +0.017057 | -0.018596 | 0/5 | 0/5 |
| HD-Spectral-30 B=500 | +0.013794 | +0.015464 | -0.05119 | -0.0063514 | -0.0017153 | -0.0091827 | 0/5 | 0/5 |
| Homo-Null-20 B=300 | +0.00026956 | +0.0019161 | -0.023529 | +0.013259 | +0.013912 | -0.01 | 0/5 | 0/5 |
| Homo-Null-20 B=500 | +0.0046975 | +0.016471 | -0.0067832 | +0.0059478 | +0.0026382 | +0.00047619 | 0/5 | 0/5 |

## Limitations

The exact paired signed-rank tests use Holm adjustment within problem, budget and metric. Five paired seeds cannot establish equivalence. Empty feasible fronts do not contribute to distances. Source audits and confirmation remain separate.
