# FH-HetKG v5 development results

1,215 runs across 17 cells and 15 methods, paired on seeds 100 through 104. Operational HV uses strict OOS feasibility. Synthetic HV uses the analytic ratio. Operational distances and ratios use one pooled feasible front per problem.
- ED-Staff-24 pooled HV 0.706068363 from 225 runs and 42 nondominated points.
- Microgrid-BESS-24 pooled HV 0.0274142974 from 210 runs and 4 nondominated points.

## G1  Operational comparisons  FAIL

Against SHetKG and FixedStage require higher utility, lower CVR and at least equal HV. Against each external method at B=800 require higher HV and utility with no increase in CVR.
Failed 12 of 22 comparisons. Unresolved HV matches 0.
- Failed on ED-Staff-24 B=300 vs SHetKG (HV -0.11901, U -0.13462, CVR -0.17778)
- Failed on ED-Staff-24 B=500 vs FH-HetKG-FixedStage (HV +0.09544, U +0.038604, CVR +0.13158)
- Failed on ED-Staff-24 B=500 vs SHetKG (HV -0.023205, U -0.0019981, CVR +0.0097108)
- Failed on ED-Staff-24 B=800 vs BoTorch-qLogNEHVI (HV -0.039825, U -0.016752, CVR -0.44859)
- Failed on ED-Staff-24 B=800 vs SHetKG (HV -0.037712, U -0.014117, CVR -0.054942)
- Failed on Microgrid-BESS-24 B=300 vs SHetKG (HV -0.0018507, U +0.00226, CVR +0.21)
- Failed on Microgrid-BESS-24 B=500 vs SHetKG (HV -0.0066806, U -0.0065337, CVR +0.29667)
- Failed on Microgrid-BESS-24 B=800 vs BoTorch-qLogNEHVI (HV -0.0040636, U -0.0039332, CVR +0.07381)
- Failed on Microgrid-BESS-24 B=800 vs FH-HetKG-FixedStage (HV -0.0053785, U -0.0063872, CVR +0.083333)
- Failed on Microgrid-BESS-24 B=800 vs SHetKG (HV -0.011356, U -0.010331, CVR +0.44333)
- Failed on Microgrid-BESS-24 B=800 vs SK-MOO-MOCBA (HV -0.0005638, U +0.0003859, CVR +0.043333)
- Failed on Microgrid-BESS-24 B=800 vs hetGP-cParEGO (HV +0.00069226, U -0.0005258, CVR -0.18939)

## G2  Disconnected front  FAIL

Het-RZDT2 must exceed 92% and beat SAASBO, SHetKG and Hom.
- B=300 mean HV 90.5478%, strongest rival SAASBO-cMOO at 93.0591%.
- B=500 mean HV 97.3459%, strongest rival SAASBO-cMOO at 92.5394%.
- B=800 mean HV 98.9570%, strongest rival SAASBO-cMOO at 92.4458%.

## G3  Ablations, null control and strict Gauss comparison  FAIL

Joint ablation wins in HV and utility occurred in 9/73 cells. The null control requires an absolute HV gap below 1% and CVR at most 1%. Only the flagship's Gauss comparison enters G3.
- Homo-Null-20 B=300 absolute HV gap 0.2836%, CVR 0.0000%.
- Homo-Null-20 B=500 absolute HV gap 1.4195%, CVR 1.3393%.
- FH-HetKG strictly beats Gauss in HV and CVR on 6/8 cells. Misses include ED-Staff-24 B=300, ED-Staff-24 B=500.
- FH-HetKG-Stop strictly beats Gauss in HV and CVR on 5/8 cells. Misses include ED-Staff-24 B=300, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- FH-HetKG-Cut strictly beats Gauss in HV and CVR on 1/8 cells. Misses include ED-Staff-24 B=300, ED-Staff-24 B=500, ED-Staff-24 B=800, Microgrid-BESS-24 B=300, Microgrid-BESS-24 B=800, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- Joint inversion on ED-Staff-24 B=300 vs FH-HetKG-Gauss
- Joint inversion on Microgrid-BESS-24 B=800 vs FH-HetKG-FixedStage
- Joint inversion on HD-Spectral-30 B=300 vs FH-HetKG-Gauss
- Joint inversion on HD-Spectral-30 B=500 vs FH-HetKG-Gauss
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-FixedStage
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-Gauss
- Joint inversion on Homo-Null-20 B=500 vs FH-HetKG-FixedStage
- Joint inversion on Homo-Null-20 B=500 vs FH-HetKG-Gauss
- Joint inversion on Homo-Null-20 B=500 vs FH-HetKG-Hom

## G4  Timing  PASS

Across 15 matched B=800 runs, FH-HetKG averaged 77.1672 s and SHetKG averaged 713.9749 s (9.2523x). Require under 150 s and at least 4x speedup.

## G5  Receipts and independent review  PENDING

All 1,215 runs and required receipts are complete. Confirmation still requires the independent read-only Codex audit and 6.3 Astra Pro Tier-2 sign-off on source `06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b`.

## Development diagnostics

Each row averages five paired seeds. Certified utility assigns zero to fallback recommendations. Stop has no portfolio LP.

| Cell | Method | HV | CVR | u_beta | u_beta_certified | Fallbacks | lp_dual_gap_mean | logvar3_rmse | Wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 B=300 | FH-HetKG | 0.4088557 | 0.2 | 0.07428644 | 0.1758519 | 1/5 | 6.55877e-07 | — | 29.9860 |
| ED-Staff-24 B=300 | FH-HetKG-Stop | 0.4689671 | 0.2344828 | 0.04489105 | 0.1984035 | 1/5 | — | — | 37.4450 |
| ED-Staff-24 B=300 | FH-HetKG-Cut | 0.3874444 | 0.2705882 | 0.094429 | 0.1643293 | 1/5 | 8.85109e-07 | — | 45.1532 |
| ED-Staff-24 B=500 | FH-HetKG | 0.5525831 | 0.1815789 | 0.2292489 | 0.2292489 | 0/5 | 5.80985e-07 | — | 78.4738 |
| ED-Staff-24 B=500 | FH-HetKG-Stop | 0.5712615 | 0.07883333 | 0.2410021 | 0.2410021 | 0/5 | — | — | 54.8298 |
| ED-Staff-24 B=500 | FH-HetKG-Cut | 0.4879551 | 0.2124542 | 0.2056938 | 0.2056938 | 0/5 | 9.36589e-07 | — | 45.4157 |
| ED-Staff-24 B=800 | FH-HetKG | 0.5777771 | 0.09585137 | 0.2415763 | 0.2415763 | 0/5 | 4.79852e-07 | — | 113.9244 |
| ED-Staff-24 B=800 | FH-HetKG-Stop | 0.6161038 | 0.06459956 | 0.2623379 | 0.2623379 | 0/5 | — | — | 104.1305 |
| ED-Staff-24 B=800 | FH-HetKG-Cut | 0.5212164 | 0.1333333 | 0.2033281 | 0.2033281 | 0/5 | 6.50083e-07 | — | 131.1776 |
| Microgrid-BESS-24 B=300 | FH-HetKG | 0.003827788 | 0.65 | 0.001457565 | 0.002560393 | 4/5 | 4.58269e-10 | — | 31.1065 |
| Microgrid-BESS-24 B=300 | FH-HetKG-Stop | 0.00313689 | 0.8333333 | -0.002055312 | 0.002098254 | 4/5 | — | — | 29.1968 |
| Microgrid-BESS-24 B=300 | FH-HetKG-Cut | 0.00179628 | 0.8 | -0.002111719 | 0.001201525 | 4/5 | 1.30993e-08 | — | 19.1019 |
| Microgrid-BESS-24 B=500 | FH-HetKG | 0.006415412 | 0.45 | 0.001548145 | 0.002520355 | 4/5 | 3.31814e-08 | — | 61.8483 |
| Microgrid-BESS-24 B=500 | FH-HetKG-Stop | 0.005581628 | 0.6 | 0.001776384 | 0.002025047 | 4/5 | — | — | 46.1825 |
| Microgrid-BESS-24 B=500 | FH-HetKG-Cut | 0.002158545 | 0.8 | 0.001443843 | 0.001443843 | 4/5 | 1.00863e-08 | — | 81.8592 |
| Microgrid-BESS-24 B=800 | FH-HetKG | 0.005787914 | 0.4833333 | 0.001082009 | 0.002116626 | 3/5 | 1.94658e-08 | — | 80.6037 |
| Microgrid-BESS-24 B=800 | FH-HetKG-Stop | 0.007012713 | 0.6 | 0.002733632 | 0.004690778 | 3/5 | — | — | 86.9818 |
| Microgrid-BESS-24 B=800 | FH-HetKG-Cut | 0.002903151 | 0.8 | -0.005108005 | 0.001941907 | 4/5 | 5.86814e-09 | — | 124.4899 |
| Het-RZDT2 B=300 | FH-HetKG | 0.9054776 | 0 | 0.4901617 | 0.4901617 | 0/5 | 5.69116e-06 | 0.38511095 | 18.9465 |
| Het-RZDT2 B=300 | FH-HetKG-Stop | 0.668725 | 0 | 0.3620006 | 0.3620006 | 0/5 | — | 0.72045163 | 27.0422 |
| Het-RZDT2 B=300 | FH-HetKG-Cut | 0.7844506 | 0 | 0.4246462 | 0.4246462 | 0/5 | 4.7716e-06 | 0.53422889 | 16.9309 |
| Het-RZDT2 B=500 | FH-HetKG | 0.9734587 | 0 | 0.5269618 | 0.5269618 | 0/5 | 4.15565e-06 | 0.45186473 | 27.2670 |
| Het-RZDT2 B=500 | FH-HetKG-Stop | 0.7545135 | 0.07192982 | 0.4064557 | 0.4064557 | 0/5 | — | 0.71696552 | 50.9081 |
| Het-RZDT2 B=500 | FH-HetKG-Cut | 0.9883707 | 0 | 0.5350341 | 0.5350341 | 0/5 | 3.94433e-06 | 0.39727085 | 45.5646 |
| Het-RZDT2 B=800 | FH-HetKG | 0.9895701 | 0.03414634 | 0.5356834 | 0.5356834 | 0/5 | 3.09531e-06 | 0.38413340 | 36.9735 |
| Het-RZDT2 B=800 | FH-HetKG-Stop | 0.7626286 | 0 | 0.4128333 | 0.4128333 | 0/5 | — | 0.71421039 | 62.3293 |
| Het-RZDT2 B=800 | FH-HetKG-Cut | 0.9911619 | 0.015 | 0.5363115 | 0.5363115 | 0/5 | 2.66893e-06 | 0.42717419 | 53.5729 |
| HD-Nonlin-20 B=300 | FH-HetKG | 0.9821602 | 0.02105263 | 0.6116683 | 0.6116683 | 0/5 | 3.16111e-09 | 0.71696465 | 41.3578 |
| HD-Nonlin-20 B=300 | FH-HetKG-Stop | 0.9560433 | 0.06470588 | 0.5951352 | 0.5951352 | 0/5 | — | 0.94114073 | 38.7678 |
| HD-Nonlin-20 B=300 | FH-HetKG-Cut | 0.972925 | 0 | 0.6059525 | 0.6059525 | 0/5 | 4.7774e-09 | 0.65494851 | 38.8030 |
| HD-Nonlin-20 B=500 | FH-HetKG | 0.9879172 | 0 | 0.6152899 | 0.6152899 | 0/5 | 3.16517e-08 | 0.59583427 | 86.0586 |
| HD-Nonlin-20 B=500 | FH-HetKG-Stop | 0.9849838 | 0 | 0.6134629 | 0.6134629 | 0/5 | — | 0.62471866 | 69.3476 |
| HD-Nonlin-20 B=500 | FH-HetKG-Cut | 0.9898504 | 0.006666667 | 0.6164939 | 0.6164939 | 0/5 | 5.83618e-08 | 0.64756666 | 95.8188 |
| HD-Skewed-20 B=300 | FH-HetKG | 0.9575776 | 0.03355781 | 0.532382 | 0.532382 | 0/5 | 3.36407e-09 | 1.16971231 | 29.5028 |
| HD-Skewed-20 B=300 | FH-HetKG-Stop | 0.9102716 | 0.025 | 0.5214241 | 0.5214241 | 0/5 | — | 1.04386359 | 29.7168 |
| HD-Skewed-20 B=300 | FH-HetKG-Cut | 0.9324022 | 0.0173913 | 0.544162 | 0.544162 | 0/5 | 1.4422e-08 | 1.17198623 | 33.9119 |
| HD-Skewed-20 B=500 | FH-HetKG | 0.9823854 | 0 | 0.5809421 | 0.5809421 | 0/5 | 9.7185e-09 | 0.84237074 | 87.5870 |
| HD-Skewed-20 B=500 | FH-HetKG-Stop | 0.9538976 | 0.01320346 | 0.5450473 | 0.5450473 | 0/5 | — | 0.90957821 | 66.1048 |
| HD-Skewed-20 B=500 | FH-HetKG-Cut | 0.9579588 | 0.007142857 | 0.5525585 | 0.5525585 | 0/5 | 1.3132e-07 | 0.66945216 | 77.7621 |
| HD-Spectral-30 B=300 | FH-HetKG | 0.9280929 | 0.004347826 | 0.5029792 | 0.5029792 | 0/5 | 2.15927e-08 | 0.72738412 | 31.8194 |
| HD-Spectral-30 B=300 | FH-HetKG-Stop | 0.9398553 | 0.01028345 | 0.5037122 | 0.5037122 | 0/5 | — | 0.50362924 | 21.4134 |
| HD-Spectral-30 B=300 | FH-HetKG-Cut | 0.9337386 | 0 | 0.5061508 | 0.5061508 | 0/5 | 7.88386e-07 | 0.39601570 | 45.1200 |
| HD-Spectral-30 B=500 | FH-HetKG | 0.9401746 | 0.02578947 | 0.5013503 | 0.5013503 | 0/5 | 2.47006e-08 | 0.79440161 | 55.8897 |
| HD-Spectral-30 B=500 | FH-HetKG-Stop | 0.9483381 | 0.01409561 | 0.509218 | 0.509218 | 0/5 | — | 0.49338965 | 78.7763 |
| HD-Spectral-30 B=500 | FH-HetKG-Cut | 0.9406371 | 0 | 0.5098903 | 0.5098903 | 0/5 | 4.41035e-07 | 0.32573610 | 126.0179 |
| Homo-Null-20 B=300 | FH-HetKG | 0.9385011 | 0 | 0.5186761 | 0.5186761 | 0/5 | 4.15604e-08 | 0.10599368 | 19.8445 |
| Homo-Null-20 B=300 | FH-HetKG-Stop | 0.9367848 | 0 | 0.5177276 | 0.5177276 | 0/5 | — | 0.13425994 | 41.1723 |
| Homo-Null-20 B=300 | FH-HetKG-Cut | 0.9284205 | 0 | 0.5131049 | 0.5131049 | 0/5 | 5.22167e-19 | 0.22355277 | 35.5947 |
| Homo-Null-20 B=500 | FH-HetKG | 0.9407434 | 0.01339286 | 0.5084824 | 0.5084824 | 0/5 | 7.39854e-08 | 0.11123912 | 72.8782 |
| Homo-Null-20 B=500 | FH-HetKG-Stop | 0.9550835 | 0 | 0.5278406 | 0.5278406 | 0/5 | — | 0.09853145 | 62.7888 |
| Homo-Null-20 B=500 | FH-HetKG-Cut | 0.9443775 | 0.007407407 | 0.5203853 | 0.5203853 | 0/5 | 9.80842e-09 | 0.12089772 | 94.7896 |

### Additional design targets

- HD-Spectral-30 logvar3_rmse was 0.72738412 at B=300 and 0.79440161 at B=500. The two-budget 0.35 target is missed. At B=500 the difference from SHetKG (0.33349832, approximately 0.3335) is +0.46090329. The 0.333 target is missed.
- FH-HetKG beats Hom in HV and utility on 6/6 operational cells.

## Limitations

The exact paired signed-rank tests use Holm adjustment within problem, budget and metric. Five paired seeds cannot establish equivalence. Empty feasible fronts do not contribute to distances. Source audits and confirmation remain separate.
