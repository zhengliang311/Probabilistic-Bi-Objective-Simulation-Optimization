# SCAP-HetKG GATE_A_R3_IMM HPC Verified Summary

- **Source SHA-256**: `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`
- **Merge Certificate**: `complete=True` (`50/50` items, `10/10` expected shards valid, errors=0)
- **HV Display Units**: Physical feasible HV for operational cases, reference HV ratio for synthetic cases

## 1. Gate A outcomes for SCAP-C

| Cell | Required | Observed | Outcome |
| :--- | :--- | :--- | :--- |
| HD-Nonlin-20 B=500 | Archive HVr ≥ 0.980, CVR ≤ 0.10 | Archive HVr 0.976645640590548, CVR 0.09213877909530084 | FAIL |
| HD-Spectral-30 B=500 | Archive HVr ≥ 0.955, CVR ≤ 0.10 | Archive HVr 0.9546277333430474, CVR 0.020512820512820506 | FAIL |
| Homo-Null-20 B=800 | CVR ≤ 0.10 | CVR 0.0125 | PASS |
| Microgrid-BESS-24 B=800 | U > 0, CVR ≤ 0.25, positive HV ≥ 4/5 | U 0.004771291185688791, CVR 0.4, positive HV 3/5 | FAIL |
| ED-Staff-24 B=300 | U ≥ 0.15, positive HV 5/5 | U 0.17840112114599116, positive HV 4/5 | FAIL |
| Het-RZDT2 B=300 | Report HVr ≥ 0.96, dual-island ≥ 4/5 | Report HVr 0.839193265577191, dual-island 4/5 | FAIL |

Mean paired U (SCAP-C minus SCAP-C-NoCrossSiteVar)

- Three heterogeneous cells (15 pairs) +0.0298593188586, required > 0 (PASS)
- All four controlled cells (20 pairs) +0.0303527370486

The constraint-channel split criterion requires separate evidence by output.

## 2. Per-Cell Breakdown vs Frozen Baselines (`fh_dev.json`)

| Cell | SCAP-C | SCAP-C-NoCrossSiteVar | Best Frozen Base ($U_{\mathrm{cov}}$) | SHetKG ($U_{\mathrm{cov}}$) |
| :--- | ---: | ---: | ---: | ---: |
| `ED-Staff-24 B=300` | +0.1784 (HV=0.415, CVR=0.20) | — | +0.1646 (`SAASBO-cMOO`) | +0.1077 (HV=0.528, CVR=0.38) |
| `HD-Nonlin-20 B=500` | +0.5667 (HVr=0.957, CVR=0.09) | +0.5581 (HVr=0.949, CVR=0.13) | +0.6139 (`SHetKG`) | +0.6139 (HV=0.986, CVR=0.01) |
| `HD-Spectral-30 B=500` | +0.5137 (HVr=0.948, CVR=0.02) | +0.4476 (HVr=0.906, CVR=0.11) | +0.5168 (`SHetKG`) | +0.5168 (HV=0.958, CVR=0.01) |
| `Het-RZDT2 B=300` | +0.4469 (HVr=0.839, CVR=0.08) | — | +0.4837 (`SAASBO-cMOO`) | +0.4481 (HV=0.831, CVR=0.01) |
| `Homo-Null-20 B=800` | +0.5113 (HVr=0.952, CVR=0.01) | +0.4794 (HVr=0.947, CVR=0.08) | *(no frozen baseline cell)* | — |
| `Microgrid-BESS-24 B=800` | +0.0048 (HV=0.007, CVR=0.40) | -0.0102 (HV=0.007, CVR=0.57) | +0.0114 (`SHetKG`) | +0.0114 (HV=0.017, CVR=0.04) |

## 3. Mechanism telemetry

Split counts separate Homo-Null-20 from all other runs. Repeat actions and calls, funded repeats, KG comparisons and synthetic infeasible singletons are means per applicable run.
Mean failed-only area b = (feasible HV / reference rectangle area − U_cov) / 3. Operational counts separate empty reports, nonempty reports with zero HV, and positive HV. Both islands must contribute strictly positive feasible HV on Het-RZDT2. A dash indicates unavailable or inapplicable measurements.

| Cell | Method | Runs | Splits null / other | Repeat actions / calls | Funded repeats | KG compares | Max mix error | b | Ops empty / zero / positive | Infeasible singletons | Dual-island runs | Mean paid-archive HVr | Max slate size |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | SCAP-C | 30 | 0 / 11 | 135.267 / 209.633 | 34.8333 | 85.4 | 9.09495e-13 | 0.00287252 | 3 / 0 / 7 | 0.25 | 4 | 0.965723 | 59 |
| All | SCAP-C-NoCrossSiteVar | 20 | 0 / 0 | 98 / 162.45 | 16.4 | 114.05 | 7.38964e-13 | 0.0112822 | 0 / 2 / 3 | 1.8 | — | 0.964783 | 56 |
| ED-Staff-24 B=300 | SCAP-C | 5 | 0 / 4 | 49.2 / 78.6 | 11 | 42.2 | 3.12639e-13 | -9.25186e-18 | 1 / 0 / 4 | — | — | — | 33 |
| HD-Nonlin-20 B=500 | SCAP-C | 5 | 0 / 2 | 97 / 127.4 | 22 | 98.2 | 1.7053e-13 | 0.00974043 | — / — / — | 1 | — | 0.976646 | 49 |
| HD-Nonlin-20 B=500 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 44.6 / 59.8 | 6.6 | 102.4 | 2.55795e-13 | 0.0109039 | — / — / — | 3.4 | — | 0.985908 | 56 |
| HD-Spectral-30 B=500 | SCAP-C | 5 | 0 / 2 | 139.6 / 205.6 | 43.8 | 80.8 | 1.84741e-13 | 9.94498e-06 | — / — / — | 0 | — | 0.954628 | 59 |
| HD-Spectral-30 B=500 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 83.4 / 134.6 | 13.2 | 87.2 | 2.84217e-13 | 0.014508 | — / — / — | 1.8 | — | 0.937972 | 55 |
| Het-RZDT2 B=300 | SCAP-C | 5 | 0 / 3 | 84.6 / 165.2 | 22.2 | 32.6 | 7.10543e-14 | 0.00245551 | — / — / — | 0 | 4 | 0.959476 | 35 |
| Homo-Null-20 B=800 | SCAP-C | 5 | 0 / 0 | 222.8 / 312.2 | 60 | 133.2 | 2.84217e-13 | 0.00502926 | — / — / — | 0 | — | 0.972144 | 46 |
| Homo-Null-20 B=800 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 85.4 / 137.2 | 10.4 | 131.6 | 7.38964e-13 | 0.0147271 | — / — / — | 0.2 | — | 0.97047 | 52 |
| Microgrid-BESS-24 B=800 | SCAP-C | 5 | 0 / 0 | 218.4 / 368.8 | 50 | 125.4 | 9.09495e-13 | -8.09538e-19 | 2 / 0 / 3 | — | — | — | 32 |
| Microgrid-BESS-24 B=800 | SCAP-C-NoCrossSiteVar | 5 | 0 / 0 | 178.6 / 318.2 | 35.4 | 135 | 1.7053e-13 | 0.00498966 | 0 / 2 / 3 | — | — | — | 32 |
