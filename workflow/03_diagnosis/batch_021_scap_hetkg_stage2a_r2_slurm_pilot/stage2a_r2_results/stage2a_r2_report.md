# SCAP-HetKG STAGE2A_R2 HPC Verified Summary

- **Source SHA-256**: `36db81197412d0e56523f8d84195d1e405158bcb2c89909e933b22e8a2f70247`
- **Merge Certificate**: `complete=True` (`200/200` items, `40/40` expected shards valid, errors=0)
- **HV Display Units**: Physical feasible HV for operational cases, reference HV ratio for synthetic cases

## 1. Competing-Route Summary (Dev Seeds 100..104)

| Route | Mean $U_{\mathrm{cov}}$ | Ops Mean $U_{\mathrm{cov}}$ | Mean CVR | Mean Rank (1=best) | Beats Best of All 6 Frozen Baselines ($U_{\mathrm{cov}}$) | Mean Wall (s) | Max Wall (s) |
| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| `SCAP-A` | +0.39393 | +0.11993 | 0.1452 | 1.25 | **7/17** | 32.1 | 235.1 |
| `SCAP-C` | +0.38432 | +0.10832 | 0.1650 | 1.75 | **5/17** | 33.8 | 205.4 |

## 2. Per-Cell Breakdown vs Frozen Baselines (`fh_dev.json`)

| Cell | SCAP-A | SCAP-C | Best Frozen Base ($U_{\mathrm{cov}}$) | SHetKG ($U_{\mathrm{cov}}$) |
| :--- | ---: | ---: | ---: | ---: |
| `ED-Staff-24 B=300` | +0.2124 (HV=0.494, CVR=0.10) | +0.1936 (HV=0.504, CVR=0.10) | +0.1646 (`SAASBO-cMOO`) | +0.1077 (HV=0.528, CVR=0.38) |
| `ED-Staff-24 B=500` | +0.2436 (HV=0.566, CVR=0.00) | +0.2176 (HV=0.506, CVR=0.00) | +0.2287 (`SAASBO-cMOO`) | +0.2011 (HV=0.576, CVR=0.17) |
| `ED-Staff-24 B=800` | +0.2547 (HV=0.610, CVR=0.04) | +0.2396 (HV=0.557, CVR=0.00) | +0.2557 (`SHetKG`) | +0.2557 (HV=0.615, CVR=0.15) |
| `HD-Nonlin-20 B=300` | +0.5684 (HVr=0.929, CVR=0.06) | +0.5405 (HVr=0.920, CVR=0.06) | +0.6086 (`SHetKG`) | +0.6086 (HV=0.977, CVR=0.01) |
| `HD-Nonlin-20 B=500` | +0.5524 (HVr=0.947, CVR=0.14) | +0.5785 (HVr=0.946, CVR=0.09) | +0.6139 (`SHetKG`) | +0.6139 (HV=0.986, CVR=0.01) |
| `HD-Nonlin-20 B=800` | +0.5849 (HVr=0.960, CVR=0.05) | +0.5403 (HVr=0.935, CVR=0.18) | *(no frozen baseline cell)* | — |
| `HD-Skewed-20 B=300` | +0.5010 (HVr=0.893, CVR=0.19) | +0.4864 (HVr=0.918, CVR=0.20) | +0.5311 (`SHetKG`) | +0.5311 (HV=0.947, CVR=0.05) |
| `HD-Skewed-20 B=500` | +0.5195 (HVr=0.933, CVR=0.14) | +0.4587 (HVr=0.918, CVR=0.27) | +0.5496 (`BoTorch-qLogNEHVI`) | +0.5382 (HV=0.960, CVR=0.06) |
| `HD-Skewed-20 B=800` | +0.5024 (HVr=0.932, CVR=0.13) | +0.4874 (HVr=0.924, CVR=0.25) | *(no frozen baseline cell)* | — |
| `HD-Spectral-30 B=300` | +0.4437 (HVr=0.867, CVR=0.25) | +0.4544 (HVr=0.880, CVR=0.12) | +0.5120 (`SHetKG`) | +0.5120 (HV=0.945, CVR=0.01) |
| `HD-Spectral-30 B=500` | +0.4425 (HVr=0.875, CVR=0.31) | +0.4625 (HVr=0.888, CVR=0.13) | +0.5168 (`SHetKG`) | +0.5168 (HV=0.958, CVR=0.01) |
| `Het-RZDT2 B=300` | +0.5209 (HVr=0.964, CVR=0.03) | +0.5206 (HVr=0.964, CVR=0.03) | +0.4837 (`SAASBO-cMOO`) | +0.4481 (HV=0.831, CVR=0.01) |
| `Het-RZDT2 B=500` | +0.5301 (HVr=0.979, CVR=0.00) | +0.5292 (HVr=0.980, CVR=0.02) | +0.4926 (`SHetKG`) | +0.4926 (HV=0.912, CVR=0.01) |
| `Het-RZDT2 B=800` | +0.5332 (HVr=0.987, CVR=0.03) | +0.5322 (HVr=0.986, CVR=0.03) | +0.4931 (`SHetKG`) | +0.4931 (HV=0.912, CVR=0.01) |
| `Homo-Null-20 B=300` | +0.5064 (HVr=0.942, CVR=0.03) | +0.4753 (HVr=0.928, CVR=0.09) | +0.5015 (`hetGP-cParEGO`) | +0.4832 (HV=0.943, CVR=0.07) |
| `Homo-Null-20 B=500` | +0.4927 (HVr=0.951, CVR=0.06) | +0.4644 (HVr=0.938, CVR=0.12) | +0.5199 (`BoTorch-qLogNEHVI`) | +0.5093 (HV=0.950, CVR=0.03) |
| `Homo-Null-20 B=800` | +0.4609 (HVr=0.949, CVR=0.09) | +0.5061 (HVr=0.945, CVR=0.04) | *(no frozen baseline cell)* | — |
| `Microgrid-BESS-24 B=300` | +0.0049 (HV=0.014, CVR=0.33) | +0.0073 (HV=0.011, CVR=0.35) | -0.0004 (`SAASBO-cMOO`) | -0.0059 (HV=0.006, CVR=0.44) |
| `Microgrid-BESS-24 B=500` | +0.0033 (HV=0.014, CVR=0.47) | -0.0010 (HV=0.009, CVR=0.68) | +0.0054 (`SHetKG`) | +0.0054 (HV=0.013, CVR=0.15) |
| `Microgrid-BESS-24 B=800` | +0.0007 (HV=0.011, CVR=0.47) | -0.0073 (HV=0.010, CVR=0.55) | +0.0114 (`SHetKG`) | +0.0114 (HV=0.017, CVR=0.04) |

## 3. Mechanism telemetry

Split counts separate Homo-Null-20 from all other runs. Repeat actions and calls, funded repeats, KG comparisons and synthetic infeasible singletons are means per applicable run.
Mean failed-only area b = (feasible HV / reference rectangle area − U_cov) / 3. Operational counts separate empty reports, nonempty reports with zero HV, and positive HV. Both islands must contribute strictly positive feasible HV on Het-RZDT2. A dash indicates unavailable or inapplicable measurements.

| Cell | Method | Runs | Splits null / other | Repeat actions / calls | Funded repeats | KG compares | Max mix error | b | Ops empty / zero / positive | Infeasible singletons | Dual-island runs |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | SCAP-A | 100 | 0 / 48 | 82.71 / 121.02 | 14.82 | 91.12 | 6.82121e-13 | 0.00607371 | 1 / 3 / 26 | 1.27143 | 15 |
| All | SCAP-C | 100 | 0 / 33 | 70.15 / 114.59 | 12.3 | 83.74 | 5.40012e-13 | 0.00803535 | 4 / 1 / 25 | 1.41429 | 15 |
| ED-Staff-24 B=300 | SCAP-A | 5 | 0 / 1 | 43.8 / 73 | 8.8 | 43 | 9.9476e-14 | -5.55112e-18 | 0 / 0 / 5 | — | — |
| ED-Staff-24 B=300 | SCAP-C | 5 | 0 / 2 | 34 / 61.6 | 5.8 | 39.4 | 9.9476e-14 | 0.0077525 | 0 / 0 / 5 | — | — |
| ED-Staff-24 B=500 | SCAP-A | 5 | 0 / 5 | 92.6 / 159.6 | 21.2 | 73.4 | 2.27374e-13 | -6.16298e-34 | 0 / 0 / 5 | — | — |
| ED-Staff-24 B=500 | SCAP-C | 5 | 0 / 4 | 78.2 / 145.4 | 16 | 66.8 | 1.13687e-13 | -8.32667e-18 | 0 / 0 / 5 | — | — |
| ED-Staff-24 B=800 | SCAP-A | 5 | 0 / 7 | 189.8 / 341 | 45 | 115.6 | 6.82121e-13 | 0.0025651 | 0 / 0 / 5 | — | — |
| ED-Staff-24 B=800 | SCAP-C | 5 | 0 / 7 | 156.4 / 293.4 | 36.2 | 107.8 | 1.42109e-13 | -9.25186e-18 | 0 / 0 / 5 | — | — |
| HD-Nonlin-20 B=300 | SCAP-A | 5 | 0 / 0 | 33 / 37 | 2.6 | 59.6 | 1.42109e-13 | 0.00342523 | — / — / — | 1 | — |
| HD-Nonlin-20 B=300 | SCAP-C | 5 | 0 / 2 | 28.2 / 37.8 | 2.2 | 55 | 1.13687e-13 | 0.0108176 | — / — / — | 1 | — |
| HD-Nonlin-20 B=500 | SCAP-A | 5 | 0 / 3 | 63.6 / 72.8 | 6.2 | 104 | 1.98952e-13 | 0.0123974 | — / — / — | 2.4 | — |
| HD-Nonlin-20 B=500 | SCAP-C | 5 | 0 / 2 | 59.8 / 81.2 | 7.8 | 93.2 | 1.98952e-13 | 0.00365113 | — / — / — | 0.8 | — |
| HD-Nonlin-20 B=800 | SCAP-A | 5 | 0 / 4 | 119.6 / 143.8 | 15.2 | 168.8 | 3.97904e-13 | 0.00427658 | — / — / — | 1.2 | — |
| HD-Nonlin-20 B=800 | SCAP-C | 5 | 0 / 3 | 110.4 / 144 | 18.2 | 154.8 | 5.40012e-13 | 0.0140139 | — / — / — | 1.6 | — |
| HD-Skewed-20 B=300 | SCAP-A | 5 | 0 / 1 | 39.2 / 49.2 | 5 | 56.4 | 5.68434e-14 | 0.00894053 | — / — / — | 0.8 | — |
| HD-Skewed-20 B=300 | SCAP-C | 5 | 0 / 1 | 25.2 / 33 | 2.8 | 53.2 | 9.9476e-14 | 0.0188581 | — / — / — | 2.2 | — |
| HD-Skewed-20 B=500 | SCAP-A | 5 | 0 / 2 | 75.2 / 95.4 | 11.8 | 96.4 | 1.27898e-13 | 0.0108402 | — / — / — | 1.2 | — |
| HD-Skewed-20 B=500 | SCAP-C | 5 | 0 / 3 | 54.2 / 74.2 | 7 | 92.6 | 1.98952e-13 | 0.0280252 | — / — / — | 3.8 | — |
| HD-Skewed-20 B=800 | SCAP-A | 5 | 0 / 3 | 132.8 / 172.8 | 20.8 | 156.6 | 3.12639e-13 | 0.016245 | — / — / — | 1.4 | — |
| HD-Skewed-20 B=800 | SCAP-C | 5 | 0 / 3 | 100.8 / 141.6 | 11.4 | 151 | 3.97904e-13 | 0.0195996 | — / — / — | 5.2 | — |
| HD-Spectral-30 B=300 | SCAP-A | 5 | 0 / 1 | 39.2 / 46.6 | 7 | 58.2 | 1.27898e-13 | 0.00881441 | — / — / — | 2.8 | — |
| HD-Spectral-30 B=300 | SCAP-C | 5 | 0 / 0 | 31.4 / 38.4 | 3 | 55.4 | 2.27374e-13 | 0.00753767 | — / — / — | 1.6 | — |
| HD-Spectral-30 B=500 | SCAP-A | 5 | 0 / 1 | 60.4 / 67.8 | 7.2 | 105.4 | 3.41061e-13 | 0.0105616 | — / — / — | 5.6 | — |
| HD-Spectral-30 B=500 | SCAP-C | 5 | 0 / 0 | 56.8 / 65.8 | 4 | 101.2 | 2.27374e-13 | 0.00625184 | — / — / — | 2.4 | — |
| Het-RZDT2 B=300 | SCAP-A | 5 | 0 / 6 | 45.4 / 86.2 | 11.2 | 34.4 | 2.41585e-13 | 0.000323013 | — / — / — | 0 | 5 |
| Het-RZDT2 B=300 | SCAP-C | 5 | 0 / 2 | 40.4 / 79.6 | 9 | 33.8 | 9.9476e-14 | 0.000440667 | — / — / — | 0 | 5 |
| Het-RZDT2 B=500 | SCAP-A | 5 | 0 / 6 | 74 / 141.6 | 18.6 | 60.2 | 2.84217e-13 | 0 | — / — / — | 0 | 5 |
| Het-RZDT2 B=500 | SCAP-C | 5 | 0 / 2 | 62.8 / 124.2 | 14.6 | 62.2 | 1.27898e-13 | 0.000364889 | — / — / — | 0 | 5 |
| Het-RZDT2 B=800 | SCAP-A | 5 | 0 / 6 | 104.4 / 201 | 26.4 | 105.2 | 3.41061e-13 | 0.000312287 | — / — / — | 0 | 5 |
| Het-RZDT2 B=800 | SCAP-C | 5 | 0 / 2 | 86.6 / 170.8 | 21.2 | 109.2 | 2.55795e-13 | 0.000548 | — / — / — | 0 | 5 |
| Homo-Null-20 B=300 | SCAP-A | 5 | 0 / 0 | 37.8 / 46.4 | 4.6 | 55.4 | 1.27898e-13 | 0.00465339 | — / — / — | 0.4 | — |
| Homo-Null-20 B=300 | SCAP-C | 5 | 0 / 0 | 26 / 37.6 | 2.6 | 48 | 1.56319e-13 | 0.0125479 | — / — / — | 0.2 | — |
| Homo-Null-20 B=500 | SCAP-A | 5 | 0 / 0 | 67.4 / 87.4 | 10.2 | 92.6 | 1.7053e-13 | 0.0109189 | — / — / — | 0.6 | — |
| Homo-Null-20 B=500 | SCAP-C | 5 | 0 / 0 | 54 / 80 | 6.6 | 82 | 1.7053e-13 | 0.0180358 | — / — / — | 0.6 | — |
| Homo-Null-20 B=800 | SCAP-A | 5 | 0 / 0 | 112 / 154 | 17.8 | 144.4 | 2.84217e-13 | 0.0212646 | — / — / — | 0.4 | — |
| Homo-Null-20 B=800 | SCAP-C | 5 | 0 / 0 | 94 / 156.2 | 13 | 122.6 | 3.41061e-13 | 0.00539704 | — / — / — | 0.4 | — |
| Microgrid-BESS-24 B=300 | SCAP-A | 5 | 0 / 0 | 54 / 68.4 | 9 | 55 | 1.7053e-13 | 0.00148421 | 0 / 1 / 4 | — | — |
| Microgrid-BESS-24 B=300 | SCAP-C | 5 | 0 / 0 | 45.8 / 72.8 | 8.6 | 48.4 | 2.27374e-13 | 3.7863e-07 | 1 / 0 / 4 | — | — |
| Microgrid-BESS-24 B=500 | SCAP-A | 5 | 0 / 1 | 95.4 / 126.4 | 15 | 93.2 | 2.27374e-13 | 0.00212816 | 0 / 1 / 4 | — | — |
| Microgrid-BESS-24 B=500 | SCAP-C | 5 | 0 / 0 | 90.2 / 153.8 | 19.4 | 78.2 | 3.41061e-13 | 0.00225801 | 2 / 0 / 3 | — | — |
| Microgrid-BESS-24 B=800 | SCAP-A | 5 | 0 / 1 | 174.6 / 250 | 32.8 | 144.6 | 6.25278e-13 | 0.00232355 | 1 / 1 / 3 | — | — |
| Microgrid-BESS-24 B=800 | SCAP-C | 5 | 0 / 0 | 167.8 / 300.4 | 36.6 | 120 | 5.11591e-13 | 0.0046069 | 1 / 1 / 3 | — | — |
