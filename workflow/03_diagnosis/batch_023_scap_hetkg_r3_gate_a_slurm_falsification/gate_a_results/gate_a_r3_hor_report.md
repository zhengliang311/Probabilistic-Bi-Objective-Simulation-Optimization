# SCAP-HetKG GATE_A_R3_HOR HPC Verified Summary

- **Source SHA-256**: `ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b`
- **Merge Certificate**: `complete=True` (`50/50` items, `10/10` expected shards valid, errors=0)
- **HV Display Units**: Physical feasible HV for operational cases, reference HV ratio for synthetic cases

## 1. Gate A outcomes for SCAP-C

| Cell | Required | Observed | Outcome |
| :--- | :--- | :--- | :--- |
| HD-Nonlin-20 B=500 | Archive HVr ≥ 0.980, CVR ≤ 0.10 | Archive HVr 0.9626965141517355, CVR 0.04907407407407407 | FAIL |
| HD-Spectral-30 B=500 | Archive HVr ≥ 0.955, CVR ≤ 0.10 | Archive HVr 0.9596296251073378, CVR 0.00625 | PASS |
| Homo-Null-20 B=800 | CVR ≤ 0.10 | CVR 0.0 | PASS |
| Microgrid-BESS-24 B=800 | U > 0, CVR ≤ 0.25, positive HV ≥ 4/5 | U -0.006438130266870366, CVR 0.85, positive HV 2/5 | FAIL |
| ED-Staff-24 B=300 | U ≥ 0.15, positive HV 5/5 | U 0.18226883298225668, positive HV 5/5 | PASS |
| Het-RZDT2 B=300 | Report HVr ≥ 0.96, dual-island ≥ 4/5 | Report HVr 0.7668425026318756, dual-island 3/5 | FAIL |

Mean paired U (SCAP-C minus SCAP-C-NoCrossSiteVar)

- Three heterogeneous cells (15 pairs) +0.0207205149502, required > 0 (PASS)
- All four controlled cells (20 pairs) +0.033168289769

The constraint-channel split criterion requires separate evidence by output.

## 2. Per-Cell Breakdown vs Frozen Baselines (`fh_dev.json`)

| Cell | SCAP-C | SCAP-C-NoCrossSiteVar | Best Frozen Base ($U_{\mathrm{cov}}$) | SHetKG ($U_{\mathrm{cov}}$) |
| :--- | ---: | ---: | ---: | ---: |
| `ED-Staff-24 B=300` | +0.1823 (HV=0.561, CVR=0.13) | — | +0.1646 (`SAASBO-cMOO`) | +0.1077 (HV=0.528, CVR=0.38) |
| `HD-Nonlin-20 B=500` | +0.5726 (HVr=0.951, CVR=0.05) | +0.5501 (HVr=0.946, CVR=0.07) | +0.6139 (`SHetKG`) | +0.6139 (HV=0.986, CVR=0.01) |
| `HD-Spectral-30 B=500` | +0.5165 (HVr=0.953, CVR=0.01) | +0.4746 (HVr=0.922, CVR=0.12) | +0.5168 (`SHetKG`) | +0.5168 (HV=0.958, CVR=0.01) |
| `Het-RZDT2 B=300` | +0.4151 (HVr=0.767, CVR=0.00) | — | +0.4837 (`SAASBO-cMOO`) | +0.4481 (HV=0.831, CVR=0.01) |
| `Homo-Null-20 B=800` | +0.5328 (HVr=0.964, CVR=0.00) | +0.4623 (HVr=0.958, CVR=0.21) | *(no frozen baseline cell)* | — |
| `Microgrid-BESS-24 B=800` | -0.0064 (HV=0.006, CVR=0.85) | -0.0041 (HV=0.005, CVR=0.73) | +0.0114 (`SHetKG`) | +0.0114 (HV=0.017, CVR=0.04) |

## 3. Mechanism telemetry

Split counts separate Homo-Null-20 from all other runs. Repeat actions and calls, funded repeats, KG comparisons and synthetic infeasible singletons are means per applicable run.
Mean failed-only area b = (feasible HV / reference rectangle area − U_cov) / 3. Operational counts separate empty reports, nonempty reports with zero HV, and positive HV. Both islands must contribute strictly positive feasible HV on Het-RZDT2. A dash indicates unavailable or inapplicable measurements.

| Cell | Method | Runs | Splits null / other | Repeat actions / calls | Funded repeats | KG compares | Max mix error | b | Ops empty / zero / positive | Infeasible singletons | Dual-island runs | Mean paid-archive HVr | Max slate size |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | SCAP-C | 30 | 0 / 16 | 118.1 / 223.533 | 31.3667 | 65.5333 | 4.54747e-13 | 0.00495586 | 2 / 1 / 7 | 0 | 3 | 0.966676 | 63 |
| All | SCAP-C-NoCrossSiteVar | 20 | 0 / 0 | 118.8 / 223.85 | 25.85 | 87.3 | 2.27374e-13 | 0.0115544 | 1 / 2 / 2 | 0.866667 | — | 0.958589 | 60 |
| ED-Staff-24 B=300 | SCAP-C | 5 | 0 / 3 | 52.6 / 98.4 | 13.4 | 35.2 | 1.56319e-13 | 0.0196813 | 0 / 0 / 5 | — | — | — | 34 |
| HD-Nonlin-20 B=500 | SCAP-C | 5 | 0 / 1 | 97.6 / 173.4 | 25 | 69.4 | 1.7053e-13 | 0.00664858 | — / — / — | 0 | — | 0.962697 | 49 |
| HD-Nonlin-20 B=500 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 82.4 / 150.4 | 18 | 73 | 1.7053e-13 | 0.012941 | — / — / — | 1.2 | — | 0.962999 | 56 |
| HD-Spectral-30 B=500 | SCAP-C | 5 | 0 / 7 | 103.2 / 197.6 | 30 | 58.8 | 3.12639e-13 | 1.4803e-17 | — / — / — | 0 | — | 0.95963 | 63 |
| HD-Spectral-30 B=500 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 88.2 / 165.8 | 19.2 | 68 | 8.52651e-14 | 0.00847396 | — / — / — | 1.4 | — | 0.95046 | 60 |
| Het-RZDT2 B=300 | SCAP-C | 5 | 0 / 5 | 63.8 / 121.4 | 16.2 | 34.2 | 8.52651e-14 | 9.25186e-18 | — / — / — | 0 | 3 | 0.964987 | 33 |
| Homo-Null-20 B=800 | SCAP-C | 5 | 0 / 0 | 171.2 / 328.2 | 45.4 | 99.2 | 3.69482e-13 | 4.44089e-17 | — / — / — | 0 | — | 0.979392 | 42 |
| Homo-Null-20 B=800 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 162.8 / 315.6 | 40.8 | 98.8 | 2.27374e-13 | 0.0223577 | — / — / — | 0 | — | 0.962308 | 49 |
| Microgrid-BESS-24 B=800 | SCAP-C | 5 | 0 / 0 | 220.2 / 422.2 | 58.2 | 96.4 | 4.54747e-13 | 0.00340531 | 2 / 1 / 2 | — | — | — | 32 |
| Microgrid-BESS-24 B=800 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 141.8 / 263.6 | 25.4 | 109.4 | 2.27374e-13 | 0.00244507 | 1 / 2 / 2 | — | — | — | 32 |
