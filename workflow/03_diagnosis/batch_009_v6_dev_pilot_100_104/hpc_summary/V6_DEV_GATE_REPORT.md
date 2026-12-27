# FH-HetKG v6 development results

1,215 runs across 17 cells and 15 methods, paired on seeds 100 through 104. Operational HV uses strict OOS feasibility. Synthetic HV uses the analytic ratio. Operational distances and ratios use one pooled feasible front per problem.
- ED-Staff-24 pooled HV 0.704543196 from 225 runs and 21 nondominated points.
- Microgrid-BESS-24 pooled HV 0.029166936 from 210 runs and 4 nondominated points.

## G1  Operational comparisons  FAIL

Against SHetKG and FixedStage require higher utility, lower CVR and at least equal HV. Against each external method at B=800 require higher HV and utility with no increase in CVR.
Passed 9/22 comparisons. Failed 13. Unresolved HV matches 0.
- Failed on ED-Staff-24 B=300 vs FH-HetKG-FixedStage (HV -0.15669, U -0.26185, CVR +0.29556)
- Failed on ED-Staff-24 B=300 vs SHetKG (HV -0.31089, U -0.31906, CVR +0.022222)
- Failed on ED-Staff-24 B=500 vs FH-HetKG-FixedStage (HV -0.13598, U -0.11062, CVR +0.043492)
- Failed on ED-Staff-24 B=500 vs SHetKG (HV -0.22407, U -0.13711, CVR +0.1948)
- Failed on ED-Staff-24 B=800 vs BoTorch-qLogNEHVI (HV -0.17861, U -0.081292, CVR -0.31944)
- Failed on ED-Staff-24 B=800 vs FH-HetKG-FixedStage (HV -0.034158, U -0.020709, CVR +0.050397)
- Failed on ED-Staff-24 B=800 vs SAASBO-cMOO (HV -0.11244, U -0.053684, CVR -0.33246)
- Failed on ED-Staff-24 B=800 vs SHetKG (HV -0.1765, U -0.078657, CVR +0.074206)
- Failed on Microgrid-BESS-24 B=300 vs FH-HetKG-FixedStage (HV -0.0014946, U -0.020845, CVR +0.22667)
- Failed on Microgrid-BESS-24 B=300 vs SHetKG (HV +0.00084365, U -0.016585, CVR +0.30667)
- Failed on Microgrid-BESS-24 B=500 vs FH-HetKG-FixedStage (HV +0.00071457, U +0.00052836, CVR +0.066667)
- Failed on Microgrid-BESS-24 B=500 vs SHetKG (HV -0.0018631, U -0.00057925, CVR +0.18)
- Failed on Microgrid-BESS-24 B=800 vs SHetKG (HV -0.0038041, U -0.0027041, CVR +0.05)

## G2  Disconnected front  FAIL

Het-RZDT2 must exceed 92% and beat SAASBO, SHetKG and Hom. Both islands must appear on the truly feasible nondominated returned front inside the physical reference to count as recovered.
- B=300 FAIL with mean HV 66.956754% (SAASBO-cMOO 93.059084%, SHetKG 83.130708%, FH-HetKG-Hom 89.858556%). Mean ≥.95 False, ≥.99 False. Seeds ≥.95 1/5, ≥.99 1/5, both islands 1/5.
- B=500 FAIL with mean HV 74.991943% (SAASBO-cMOO 92.539423%, SHetKG 91.223049%, FH-HetKG-Hom 90.343656%). Mean ≥.95 False, ≥.99 False. Seeds ≥.95 2/5, ≥.99 2/5, both islands 2/5.
- B=800 FAIL with mean HV 74.889660% (SAASBO-cMOO 92.445765%, SHetKG 91.248192%, FH-HetKG-Hom 90.647952%). Mean ≥.95 False, ≥.99 False. Seeds ≥.95 2/5, ≥.99 2/5, both islands 2/5.

## G3  Ablations, null control and strict Gauss comparison  FAIL

Joint ablation wins in HV and utility occurred in 36/73 cells. The null control requires an absolute HV gap below 1% and CVR at most 1%. Only the flagship's Gauss comparison enters G3. The original G3 criteria give FAIL.
- Homo-Null-20 B=300 absolute HV gap 0.9786%, CVR 0.0000%.
- Homo-Null-20 B=500 absolute HV gap 0.3562%, CVR 0.0000%.
- FH-HetKG strictly beats Gauss in HV and CVR on 4/8 cells. Misses include ED-Staff-24 B=300, Microgrid-BESS-24 B=300, Microgrid-BESS-24 B=500, HD-Skewed-20 B=500.
- FH-HetKG-Commit strictly beats Gauss in HV and CVR on 2/8 cells. Misses include ED-Staff-24 B=300, ED-Staff-24 B=500, Microgrid-BESS-24 B=300, Microgrid-BESS-24 B=500, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- FH-HetKG-AlwaysTilt strictly beats Gauss in HV and CVR on 3/8 cells. Misses include ED-Staff-24 B=300, ED-Staff-24 B=500, Microgrid-BESS-24 B=300, Microgrid-BESS-24 B=500, Microgrid-BESS-24 B=800.
- FH-HetKG-OptAnchor strictly beats Gauss in HV and CVR on 4/8 cells. Misses include Microgrid-BESS-24 B=500, Microgrid-BESS-24 B=800, HD-Skewed-20 B=300, HD-Skewed-20 B=500.
- HD-Spectral-30 physical logvar3_rmse at B=300 was 0.23570326 (target ≤.35) and at B=500 was 0.27115015 (target ≤.33). PASS.
- FH-HetKG beats Hom in HV and utility on 1/6 operational cells. Misses include ED-Staff-24 B=500, ED-Staff-24 B=800, Microgrid-BESS-24 B=300, Microgrid-BESS-24 B=500, Microgrid-BESS-24 B=800.
- Joint inversion on ED-Staff-24 B=300 vs FH-HetKG-FixedStage
- Joint inversion on ED-Staff-24 B=300 vs FH-HetKG-Gauss
- Joint inversion on ED-Staff-24 B=300 vs FH-HetKG-Unrep
- Joint inversion on ED-Staff-24 B=500 vs FH-HetKG-FixedStage
- Joint inversion on ED-Staff-24 B=500 vs FH-HetKG-Hom
- Joint inversion on ED-Staff-24 B=800 vs FH-HetKG-FixedStage
- Joint inversion on ED-Staff-24 B=800 vs FH-HetKG-Hom
- Joint inversion on Microgrid-BESS-24 B=300 vs FH-HetKG-FixedStage
- Joint inversion on Microgrid-BESS-24 B=300 vs FH-HetKG-Gauss
- Joint inversion on Microgrid-BESS-24 B=300 vs FH-HetKG-Hom
- Joint inversion on Microgrid-BESS-24 B=300 vs FH-HetKG-Unrep
- Joint inversion on Microgrid-BESS-24 B=500 vs FH-HetKG-Hom
- Joint inversion on Microgrid-BESS-24 B=500 vs FH-HetKG-Unrep
- Joint inversion on Microgrid-BESS-24 B=800 vs FH-HetKG-Hom
- Joint inversion on Microgrid-BESS-24 B=800 vs FH-HetKG-Unrep
- Joint inversion on Het-RZDT2 B=300 vs FH-HetKG-FixedStage
- Joint inversion on Het-RZDT2 B=300 vs FH-HetKG-Gauss
- Joint inversion on Het-RZDT2 B=300 vs FH-HetKG-Hom
- Joint inversion on Het-RZDT2 B=500 vs FH-HetKG-Gauss
- Joint inversion on Het-RZDT2 B=500 vs FH-HetKG-Hom
- Joint inversion on Het-RZDT2 B=800 vs FH-HetKG-FixedStage
- Joint inversion on Het-RZDT2 B=800 vs FH-HetKG-Gauss
- Joint inversion on Het-RZDT2 B=800 vs FH-HetKG-Hom
- Joint inversion on Het-RZDT2 B=800 vs FH-HetKG-Unrep
- Joint inversion on HD-Nonlin-20 B=300 vs FH-HetKG-FixedStage
- Joint inversion on HD-Nonlin-20 B=500 vs FH-HetKG-FixedStage
- Joint inversion on HD-Skewed-20 B=500 vs FH-HetKG-FixedStage
- Joint inversion on HD-Skewed-20 B=500 vs FH-HetKG-Gauss
- Joint inversion on HD-Spectral-30 B=300 vs FH-HetKG-FixedStage
- Joint inversion on HD-Spectral-30 B=300 vs FH-HetKG-Gauss
- Joint inversion on HD-Spectral-30 B=500 vs FH-HetKG-FixedStage
- Joint inversion on HD-Spectral-30 B=500 vs FH-HetKG-Gauss
- Joint inversion on HD-Spectral-30 B=500 vs FH-HetKG-Unrep
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-Gauss
- Joint inversion on Homo-Null-20 B=300 vs FH-HetKG-Hom
- Joint inversion on Homo-Null-20 B=500 vs FH-HetKG-Hom

## G4  Timing  PASS

Across 15 matched B=800 runs, FH-HetKG averaged 73.6637 s and SHetKG averaged 713.9749 s (9.6924x). Require under 150 s and at least 4x speedup. The tighter under-100 s target gives PASS.

## G5  Receipts and independent review  PENDING

All 1,215 runs and required receipts are complete. Confirmation still requires the independent read-only Codex audit and 6.3 Astra Pro Tier-2 sign-off on source `7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`.

## Development diagnostics

Each row averages five paired seeds. Certified utility assigns zero to fallback recommendations. The branch gap concerns the realized continuation.

| Cell | Method | HV | CVR | u_beta | u_beta_certified | Fallbacks | Static LP gap | Branch LP gap | Omission bound | Resizes | Tilt switches | logvar3_rmse | Wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 B=300 | FH-HetKG | 0.2169707 | 0.4 | -0.1101578 | -0.03921266 | 2/5 | 9.33203e-06 | 2.05235e-05 | 0.00252503 | 83.0 | 1.8 | — | 29.8680 |
| ED-Staff-24 B=300 | FH-HetKG-Commit | 0.1409099 | 0.825 | -0.1768453 | 0.05101954 | 3/5 | 1.53559e-05 | — | 0 | 0.0 | 0.8 | — | 17.2739 |
| ED-Staff-24 B=300 | FH-HetKG-AlwaysTilt | 0.2225047 | 0.5 | -0.1096957 | 0.09454061 | 2/5 | 5.0347e-06 | 7.54548e-06 | 0.00181195 | 89.4 | 1.0 | — | 29.5003 |
| ED-Staff-24 B=300 | FH-HetKG-OptAnchor | 0.4863019 | 0.1555556 | 0.2021653 | 0.1206369 | 2/5 | 3.53906e-06 | 5.87765e-06 | 0.00219042 | 53.0 | 1.4 | — | 34.1285 |
| ED-Staff-24 B=500 | FH-HetKG | 0.3517205 | 0.3666667 | 0.0941354 | 0.1479451 | 1/5 | 5.10905e-06 | 1.10349e-05 | 0.00164855 | 96.2 | 1.8 | — | 84.8911 |
| ED-Staff-24 B=500 | FH-HetKG-Commit | 0.3138684 | 0.1598291 | 0.1308458 | 0.1308458 | 0/5 | 7.62319e-06 | — | 0 | 0.0 | 0.8 | — | 43.5990 |
| ED-Staff-24 B=500 | FH-HetKG-AlwaysTilt | 0.2365768 | 0.4333333 | 0.02870007 | 0.09686534 | 1/5 | 3.26902e-06 | 4.90763e-06 | 0.00142507 | 116.6 | 1.0 | — | 53.5690 |
| ED-Staff-24 B=500 | FH-HetKG-OptAnchor | 0.5417744 | 0.1166667 | 0.2330063 | 0.2330063 | 0/5 | 2.0859e-06 | 3.09439e-06 | 0.001485 | 58.4 | 1.8 | — | 65.8518 |
| ED-Staff-24 B=800 | FH-HetKG | 0.4389931 | 0.225 | 0.1770366 | 0.1770366 | 0/5 | 2.70205e-06 | 5.85383e-06 | 0.00116634 | 108.8 | 1.8 | — | 106.0502 |
| ED-Staff-24 B=800 | FH-HetKG-Commit | 0.3273669 | 0.3357143 | 0.1366207 | 0.1366207 | 0/5 | 3.59527e-06 | — | 0 | 0.0 | 0.8 | — | 83.7805 |
| ED-Staff-24 B=800 | FH-HetKG-AlwaysTilt | 0.3252182 | 0.3333333 | 0.04551356 | 0.1383803 | 1/5 | 1.65483e-06 | 2.42014e-06 | 0.000901245 | 139.8 | 1.0 | — | 92.2089 |
| ED-Staff-24 B=800 | FH-HetKG-OptAnchor | 0.5553091 | 0.07142857 | 0.2374008 | 0.2374008 | 0/5 | 1.10411e-06 | 1.63354e-06 | 0.00102058 | 59.8 | 2.2 | — | 118.5201 |
| Microgrid-BESS-24 B=300 | FH-HetKG | 0.00652218 | 0.7466667 | -0.01738778 | 0.002299528 | 2/5 | 1.63027e-06 | 2.38956e-06 | 0.00170026 | 65.4 | 1.8 | — | 28.7483 |
| Microgrid-BESS-24 B=300 | FH-HetKG-Commit | 0.007487671 | 0.5333333 | 0.002800748 | 0.004900424 | 2/5 | 1.29034e-06 | — | 0 | 0.0 | 2.0 | — | 19.1262 |
| Microgrid-BESS-24 B=300 | FH-HetKG-AlwaysTilt | 0.0068365 | 0.5866667 | -0.008492742 | 0.001380677 | 2/5 | 1.74901e-06 | 1.89943e-06 | 0.00222882 | 62.0 | 1.0 | — | 22.8359 |
| Microgrid-BESS-24 B=300 | FH-HetKG-OptAnchor | 0.01067475 | 0.2 | 0.006943557 | 0.005473893 | 1/5 | 1.69078e-06 | 2.76394e-06 | 0.00176278 | 61.8 | 3.4 | — | 32.7018 |
| Microgrid-BESS-24 B=500 | FH-HetKG | 0.01123293 | 0.3333333 | 0.007502592 | 0.007502592 | 1/5 | 1.10326e-06 | 1.47307e-06 | 0.00119965 | 105.0 | 2.2 | — | 59.3646 |
| Microgrid-BESS-24 B=500 | FH-HetKG-Commit | 0.01114538 | 0.25 | 0.003662821 | 0.007210104 | 2/5 | 7.89018e-07 | — | 0 | 0.0 | 2.0 | — | 34.3645 |
| Microgrid-BESS-24 B=500 | FH-HetKG-AlwaysTilt | 0.006005666 | 0.4 | -0.005856251 | 0.004017168 | 2/5 | 1.22419e-06 | 1.32728e-06 | 0.00159939 | 106.0 | 1.0 | — | 44.4541 |
| Microgrid-BESS-24 B=500 | FH-HetKG-OptAnchor | 0.01109072 | 0.3 | 0.002401812 | 0.007418539 | 1/5 | 1.31721e-06 | 2.08835e-06 | 0.00142351 | 112.6 | 3.6 | — | 47.6427 |
| Microgrid-BESS-24 B=800 | FH-HetKG | 0.01334035 | 0.09 | 0.008708926 | 0.008708926 | 0/5 | 8.19419e-07 | 1.04454e-06 | 0.000852387 | 153.2 | 2.2 | — | 67.9586 |
| Microgrid-BESS-24 B=800 | FH-HetKG-Commit | 0.01325069 | 0.2 | 0.005333106 | 0.00886334 | 1/5 | 6.20013e-07 | — | 0 | 0.0 | 2.0 | — | 62.3587 |
| Microgrid-BESS-24 B=800 | FH-HetKG-AlwaysTilt | 0.009409786 | 0.2666667 | 0.006294171 | 0.005622355 | 2/5 | 9.36623e-07 | 1.00356e-06 | 0.00115512 | 160.6 | 1.0 | — | 57.4232 |
| Microgrid-BESS-24 B=800 | FH-HetKG-OptAnchor | 0.01034797 | 0.4 | 0.002286743 | 0.002286743 | 0/5 | 1.23523e-06 | 1.84321e-06 | 0.00101933 | 168.8 | 3.6 | — | 59.3026 |
| Het-RZDT2 B=300 | FH-HetKG | 0.6695675 | 0.007407407 | 0.3606965 | 0.3606965 | 0/5 | 2.37359e-06 | 1.30621e-06 | 0.00107361 | 34.6 | 0.8 | 0.41722292 | 18.5552 |
| Het-RZDT2 B=300 | FH-HetKG-Commit | 0.9114056 | 0.06005893 | 0.4931356 | 0.4931356 | 0/5 | 3.12517e-06 | — | 0 | 0.0 | 0.8 | 0.40514237 | 14.4101 |
| Het-RZDT2 B=300 | FH-HetKG-AlwaysTilt | 0.7509467 | 0.01052632 | 0.4065096 | 0.4065096 | 0/5 | 9.07977e-06 | 9.46187e-06 | 0.00219837 | 42.6 | 1.0 | 0.41328911 | 14.9895 |
| Het-RZDT2 B=300 | FH-HetKG-OptAnchor | 0.9085432 | 0 | 0.4918212 | 0.4918212 | 0/5 | 1.88809e-06 | 1.17913e-06 | 0.00147775 | 38.6 | 0.6 | 0.44532843 | 10.6190 |
| Het-RZDT2 B=500 | FH-HetKG | 0.7499194 | 0 | 0.4059535 | 0.4059535 | 0/5 | 1.43065e-06 | 7.57786e-07 | 0.000643384 | 66.0 | 0.8 | 0.37666429 | 35.6055 |
| Het-RZDT2 B=500 | FH-HetKG-Commit | 0.9127654 | 0 | 0.4941068 | 0.4941068 | 0/5 | 1.86848e-06 | — | 0 | 0.0 | 1.4 | 0.39307179 | 22.2084 |
| Het-RZDT2 B=500 | FH-HetKG-AlwaysTilt | 0.8325377 | 0.00952381 | 0.4506772 | 0.4506772 | 0/5 | 6.72963e-06 | 7.14572e-06 | 0.00165344 | 70.8 | 1.0 | 0.51602268 | 31.8201 |
| Het-RZDT2 B=500 | FH-HetKG-OptAnchor | 0.9919787 | 0 | 0.5369873 | 0.5369873 | 0/5 | 1.22729e-06 | 7.85391e-07 | 0.00102878 | 67.2 | 0.6 | 0.47953401 | 26.2731 |
| Het-RZDT2 B=800 | FH-HetKG | 0.7488966 | 0.01304348 | 0.4053998 | 0.4053998 | 0/5 | 9.56977e-07 | 5.0862e-07 | 0.000546552 | 104.8 | 0.8 | 0.42796524 | 46.9822 |
| Het-RZDT2 B=800 | FH-HetKG-Commit | 0.9126673 | 0.02926829 | 0.493845 | 0.493845 | 0/5 | 1.33683e-06 | — | 0 | 0.0 | 1.6 | 0.31407173 | 38.1958 |
| Het-RZDT2 B=800 | FH-HetKG-AlwaysTilt | 0.8323542 | 0.00952381 | 0.4505778 | 0.4505778 | 0/5 | 4.51643e-06 | 4.90194e-06 | 0.00106739 | 106.8 | 1.0 | 0.32657859 | 40.8816 |
| Het-RZDT2 B=800 | FH-HetKG-OptAnchor | 0.9915994 | 0 | 0.5367819 | 0.5367819 | 0/5 | 7.26597e-07 | 4.62861e-07 | 0.000570994 | 112.4 | 1.0 | 0.39350410 | 63.3350 |
| HD-Nonlin-20 B=300 | FH-HetKG | 0.9700981 | 0.01538462 | 0.5920958 | 0.5920958 | 0/5 | 2.87015e-08 | 9.1726e-09 | 0.000910337 | 16.2 | 2.2 | 1.00320633 | 38.5412 |
| HD-Nonlin-20 B=300 | FH-HetKG-Commit | 0.9772595 | 0.01290323 | 0.6086521 | 0.6086521 | 0/5 | 4.27728e-09 | — | 0 | 0.0 | 1.8 | 0.80758929 | 36.3846 |
| HD-Nonlin-20 B=300 | FH-HetKG-AlwaysTilt | 0.9780623 | 0.006451613 | 0.5999056 | 0.5999056 | 0/5 | 1.01351e-08 | 1.29341e-08 | 0.000837919 | 12.4 | 1.0 | 0.57408661 | 45.7576 |
| HD-Nonlin-20 B=300 | FH-HetKG-OptAnchor | 0.9771554 | 0.01583851 | 0.6057329 | 0.6057329 | 0/5 | 1.64038e-09 | 1.79807e-09 | 0.00077461 | 14.2 | 2.2 | 0.64489237 | 53.2626 |
| HD-Nonlin-20 B=500 | FH-HetKG | 0.988704 | 0.01394231 | 0.6157728 | 0.6157728 | 0/5 | 7.00105e-08 | 2.62814e-08 | 0.000667725 | 38.6 | 2.2 | 0.62456087 | 70.3303 |
| HD-Nonlin-20 B=500 | FH-HetKG-Commit | 0.9889589 | 0 | 0.6159386 | 0.6159386 | 0/5 | 3.27617e-08 | — | 0 | 0.0 | 2.0 | 0.70295469 | 65.6716 |
| HD-Nonlin-20 B=500 | FH-HetKG-AlwaysTilt | 0.9850249 | 0 | 0.6134885 | 0.6134885 | 0/5 | 5.90351e-09 | 7.25844e-09 | 0.000630631 | 22.0 | 1.0 | 0.57448659 | 94.6153 |
| HD-Nonlin-20 B=500 | FH-HetKG-OptAnchor | 0.9825998 | 0.006896552 | 0.6119781 | 0.6119781 | 0/5 | 7.67327e-09 | 1.34653e-08 | 0.00059462 | 32.2 | 2.2 | 0.54092064 | 91.2814 |
| HD-Skewed-20 B=300 | FH-HetKG | 0.9554247 | 0 | 0.5649987 | 0.5649987 | 0/5 | 1.19381e-09 | 5.10943e-09 | 0.00137198 | 12.6 | 2.8 | 0.89867710 | 41.0342 |
| HD-Skewed-20 B=300 | FH-HetKG-Commit | 0.9501912 | 0.04715601 | 0.5356989 | 0.5356989 | 0/5 | 1.71085e-08 | — | 0 | 0.0 | 2.0 | 1.17310625 | 31.3029 |
| HD-Skewed-20 B=300 | FH-HetKG-AlwaysTilt | 0.9679038 | 0.01678322 | 0.5723784 | 0.5723784 | 0/5 | 7.25284e-09 | 8.61818e-09 | 0.00117672 | 16.2 | 1.0 | 0.98189479 | 46.7217 |
| HD-Skewed-20 B=300 | FH-HetKG-OptAnchor | 0.9385015 | 0.01800766 | 0.554991 | 0.554991 | 0/5 | 3.89435e-09 | 4.12962e-19 | 0.0012744 | 11.6 | 1.8 | 1.09280231 | 49.9840 |
| HD-Skewed-20 B=500 | FH-HetKG | 0.9681685 | 0.01851852 | 0.5608639 | 0.5608639 | 0/5 | 1.24017e-07 | 8.41105e-08 | 0.00103608 | 40.2 | 3.8 | 0.80726052 | 79.4205 |
| HD-Skewed-20 B=500 | FH-HetKG-Commit | 0.9832232 | 0.04285714 | 0.5813809 | 0.5813809 | 0/5 | 8.98869e-08 | — | 0 | 0.0 | 2.2 | 0.81030818 | 74.0693 |
| HD-Skewed-20 B=500 | FH-HetKG-AlwaysTilt | 0.976231 | 0 | 0.5773027 | 0.5773027 | 0/5 | 1.27264e-07 | 7.78849e-08 | 0.000903959 | 42.4 | 1.0 | 0.77148488 | 58.5711 |
| HD-Skewed-20 B=500 | FH-HetKG-OptAnchor | 0.9723364 | 0.01481481 | 0.5749996 | 0.5749996 | 0/5 | 1.51557e-08 | 1.32721e-08 | 0.00097183 | 38.4 | 2.0 | 0.73004358 | 62.2183 |
| HD-Spectral-30 B=300 | FH-HetKG | 0.9316736 | 0 | 0.5050315 | 0.5050315 | 0/5 | 5.93452e-19 | 1.15756e-06 | 0.00104328 | 7.6 | 2.0 | 0.23570326 | 43.8223 |
| HD-Spectral-30 B=300 | FH-HetKG-Commit | 0.9491537 | 0.01501926 | 0.5128111 | 0.5128111 | 0/5 | 4.2125e-19 | — | 0 | 0.0 | 1.6 | 0.40077370 | 39.3051 |
| HD-Spectral-30 B=300 | FH-HetKG-AlwaysTilt | 0.9269028 | 0 | 0.5024454 | 0.5024454 | 0/5 | 7.63325e-07 | 8.36601e-07 | 0.000736823 | 10.8 | 1.0 | 0.28106412 | 45.6656 |
| HD-Spectral-30 B=300 | FH-HetKG-OptAnchor | 0.9371433 | 0 | 0.5079964 | 0.5079964 | 0/5 | 7.28144e-07 | 2.44076e-19 | 0.000500537 | 6.8 | 2.0 | 0.45996260 | 52.0553 |
| HD-Spectral-30 B=500 | FH-HetKG | 0.9414489 | 0.004878049 | 0.5037592 | 0.5037592 | 0/5 | 1.08389e-08 | 6.41908e-07 | 0.000681054 | 16.6 | 2.2 | 0.27115015 | 86.2405 |
| HD-Spectral-30 B=500 | FH-HetKG-Commit | 0.9472983 | 0.004651163 | 0.5101953 | 0.5101953 | 0/5 | 1.76325e-09 | — | 0 | 0.0 | 2.0 | 0.32658907 | 70.3864 |
| HD-Spectral-30 B=500 | FH-HetKG-AlwaysTilt | 0.9556928 | 0.009090909 | 0.5145525 | 0.5145525 | 0/5 | 4.08459e-07 | 4.40484e-07 | 0.000534035 | 17.6 | 1.0 | 0.26728196 | 95.6923 |
| HD-Spectral-30 B=500 | FH-HetKG-OptAnchor | 0.9517851 | 0.004444444 | 0.5159333 | 0.5159333 | 0/5 | 4.05811e-07 | 6.80179e-09 | 0.00046574 | 13.8 | 3.0 | 0.33478637 | 78.9496 |
| Homo-Null-20 B=300 | FH-HetKG | 0.9369577 | 0 | 0.5178231 | 0.5178231 | 0/5 | 6.88571e-09 | 5.9332e-10 | 0.00120544 | 10.2 | 2.8 | 0.12023583 | 41.8432 |
| Homo-Null-20 B=300 | FH-HetKG-Commit | 0.9131416 | 0 | 0.5046608 | 0.5046608 | 0/5 | 1.21504e-08 | — | 0 | 0.0 | 2.0 | 0.09316899 | 31.7481 |
| Homo-Null-20 B=300 | FH-HetKG-AlwaysTilt | 0.9431539 | 0 | 0.5212476 | 0.5212476 | 0/5 | 9.22648e-09 | 1.27407e-09 | 0.00121198 | 8.0 | 1.0 | 0.08958249 | 34.2546 |
| Homo-Null-20 B=300 | FH-HetKG-OptAnchor | 0.946221 | 0 | 0.5229426 | 0.5229426 | 0/5 | 1.95236e-08 | 3.32097e-19 | 0.00121681 | 12.6 | 1.6 | 0.05119436 | 22.2902 |
| Homo-Null-20 B=500 | FH-HetKG | 0.9520641 | 0 | 0.5261719 | 0.5261719 | 0/5 | 8.42156e-09 | 3.36264e-10 | 0.000939342 | 22.6 | 2.8 | 0.06389157 | 56.5313 |
| Homo-Null-20 B=500 | FH-HetKG-Commit | 0.9381697 | 0.007407407 | 0.5124539 | 0.5124539 | 0/5 | 1.47799e-08 | — | 0 | 0.0 | 3.2 | 0.08921222 | 69.2658 |
| Homo-Null-20 B=500 | FH-HetKG-AlwaysTilt | 0.9549915 | 0 | 0.5277898 | 0.5277898 | 0/5 | 7.62467e-09 | 3.783e-09 | 0.000944584 | 22.0 | 1.0 | 0.12569878 | 83.5949 |
| Homo-Null-20 B=500 | FH-HetKG-OptAnchor | 0.9570167 | 0.01428571 | 0.5235908 | 0.5235908 | 0/5 | 5.79593e-08 | 4.64214e-08 | 0.00100617 | 39.2 | 1.8 | 0.10497522 | 83.3106 |

HD-Skewed-20 at B=500 changed from the previous development values by -0.01421648 HV, +0.01851852 CVR and -0.02007812 utility.

## Limitations

The exact paired signed-rank tests use Holm adjustment within problem, budget and metric. Five paired seeds cannot establish equivalence. Empty feasible fronts do not contribute to distances. Source audits and confirmation remain separate.
