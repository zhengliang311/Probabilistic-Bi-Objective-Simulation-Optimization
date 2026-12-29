# SCAP-HetKG STAGE2A HPC Verified Summary

- **Source SHA-256**: `06f7ffe6bd7d62651ae49135b3cf9ed6dd63df5d2b5393713ade898117979aa6`
- **Merge Certificate**: `complete=True` (`300/300` items, `60/60` expected shards valid, errors=0)
- **HV Display Units**: Physical feasible HV for operational cases, reference HV ratio for synthetic cases

## 1. Competing-Route Summary (Dev Seeds 100..104)

| Route | Mean $U_{\mathrm{cov}}$ | Ops Mean $U_{\mathrm{cov}}$ | Mean CVR | Mean Rank (1=best) | Beats Best of All 6 Frozen Baselines ($U_{\mathrm{cov}}$) | Mean Wall (s) | Max Wall (s) |
| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| `SCAP-A` | +0.37564 | +0.10640 | 0.2244 | 1.80 | **6/17** | 47.3 | 176.5 |
| `SCAP-B` | +0.37629 | +0.10313 | 0.2464 | 1.95 | **4/17** | 51.9 | 183.4 |
| `SCAP-C` | +0.37663 | +0.06544 | 0.2226 | 2.25 | **5/17** | 55.4 | 235.5 |

## 2. Per-Cell Breakdown vs Frozen Baselines (`fh_dev.json`)

| Cell | SCAP-A | SCAP-B | SCAP-C | Best Frozen Base ($U_{\mathrm{cov}}$) | SHetKG ($U_{\mathrm{cov}}$) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `ED-Staff-24 B=300` | +0.1364 (HV=0.455, CVR=0.23) | +0.1399 (HV=0.463, CVR=0.19) | +0.0027 (HV=0.370, CVR=0.27) | +0.1646 (`SAASBO-cMOO`) | +0.1077 (HV=0.528, CVR=0.38) |
| `ED-Staff-24 B=500` | +0.2366 (HV=0.550, CVR=0.00) | +0.2235 (HV=0.533, CVR=0.03) | +0.1538 (HV=0.463, CVR=0.26) | +0.2287 (`SAASBO-cMOO`) | +0.2011 (HV=0.576, CVR=0.17) |
| `ED-Staff-24 B=800` | +0.2518 (HV=0.594, CVR=0.03) | +0.2500 (HV=0.581, CVR=0.02) | +0.2390 (HV=0.632, CVR=0.06) | +0.2557 (`SHetKG`) | +0.2557 (HV=0.615, CVR=0.15) |
| `HD-Nonlin-20 B=300` | +0.5419 (HVr=0.919, CVR=0.15) | +0.5368 (HVr=0.920, CVR=0.17) | +0.5262 (HVr=0.924, CVR=0.12) | +0.6086 (`SHetKG`) | +0.6086 (HV=0.977, CVR=0.01) |
| `HD-Nonlin-20 B=500` | +0.5493 (HVr=0.936, CVR=0.14) | +0.5809 (HVr=0.954, CVR=0.17) | +0.5486 (HVr=0.941, CVR=0.13) | +0.6139 (`SHetKG`) | +0.6139 (HV=0.986, CVR=0.01) |
| `HD-Nonlin-20 B=800` | +0.5372 (HVr=0.932, CVR=0.20) | +0.5094 (HVr=0.921, CVR=0.17) | +0.5864 (HVr=0.958, CVR=0.18) | *(no frozen baseline cell)* | — |
| `HD-Skewed-20 B=300` | +0.4966 (HVr=0.909, CVR=0.16) | +0.4920 (HVr=0.921, CVR=0.28) | +0.4836 (HVr=0.907, CVR=0.19) | +0.5311 (`SHetKG`) | +0.5311 (HV=0.947, CVR=0.05) |
| `HD-Skewed-20 B=500` | +0.5241 (HVr=0.925, CVR=0.20) | +0.4782 (HVr=0.905, CVR=0.19) | +0.5202 (HVr=0.935, CVR=0.21) | +0.5496 (`BoTorch-qLogNEHVI`) | +0.5382 (HV=0.960, CVR=0.06) |
| `HD-Skewed-20 B=800` | +0.4700 (HVr=0.912, CVR=0.23) | +0.5315 (HVr=0.935, CVR=0.21) | +0.5614 (HVr=0.955, CVR=0.11) | *(no frozen baseline cell)* | — |
| `HD-Spectral-30 B=300` | +0.3407 (HVr=0.689, CVR=0.41) | +0.3500 (HVr=0.678, CVR=0.28) | +0.4177 (HVr=0.859, CVR=0.14) | +0.5120 (`SHetKG`) | +0.5120 (HV=0.945, CVR=0.01) |
| `HD-Spectral-30 B=500` | +0.4013 (HVr=0.810, CVR=0.11) | +0.4488 (HVr=0.884, CVR=0.16) | +0.4908 (HVr=0.908, CVR=0.04) | +0.5168 (`SHetKG`) | +0.5168 (HV=0.958, CVR=0.01) |
| `Het-RZDT2 B=300` | +0.5266 (HVr=0.973, CVR=0.00) | +0.4908 (HVr=0.908, CVR=0.01) | +0.5284 (HVr=0.976, CVR=0.00) | +0.4837 (`SAASBO-cMOO`) | +0.4481 (HV=0.831, CVR=0.01) |
| `Het-RZDT2 B=500` | +0.5314 (HVr=0.982, CVR=0.00) | +0.5337 (HVr=0.987, CVR=0.02) | +0.5302 (HVr=0.979, CVR=0.00) | +0.4926 (`SHetKG`) | +0.4926 (HV=0.912, CVR=0.01) |
| `Het-RZDT2 B=800` | +0.5364 (HVr=0.992, CVR=0.01) | +0.5355 (HVr=0.992, CVR=0.02) | +0.5328 (HVr=0.989, CVR=0.02) | +0.4931 (`SHetKG`) | +0.4931 (HV=0.912, CVR=0.01) |
| `Homo-Null-20 B=300` | +0.4577 (HVr=0.933, CVR=0.08) | +0.4612 (HVr=0.918, CVR=0.18) | +0.4845 (HVr=0.926, CVR=0.07) | +0.5015 (`hetGP-cParEGO`) | +0.4832 (HV=0.943, CVR=0.07) |
| `Homo-Null-20 B=500` | +0.4574 (HVr=0.941, CVR=0.19) | +0.4779 (HVr=0.940, CVR=0.13) | +0.4626 (HVr=0.940, CVR=0.11) | +0.5199 (`BoTorch-qLogNEHVI`) | +0.5093 (HV=0.950, CVR=0.03) |
| `Homo-Null-20 B=800` | +0.5038 (HVr=0.958, CVR=0.08) | +0.4804 (HVr=0.946, CVR=0.10) | +0.4666 (HVr=0.938, CVR=0.13) | *(no frozen baseline cell)* | — |
| `Microgrid-BESS-24 B=300` | +0.0000 (HV=0.000, CVR=1.00) | +0.0022 (HV=0.003, CVR=0.80) | +0.0000 (HV=0.000, CVR=1.00) | -0.0004 (`SAASBO-cMOO`) | -0.0059 (HV=0.006, CVR=0.44) |
| `Microgrid-BESS-24 B=500` | +0.0074 (HV=0.012, CVR=0.47) | +0.0000 (HV=0.000, CVR=1.00) | +0.0061 (HV=0.009, CVR=0.60) | +0.0054 (`SHetKG`) | +0.0054 (HV=0.013, CVR=0.15) |
| `Microgrid-BESS-24 B=800` | +0.0062 (HV=0.010, CVR=0.80) | +0.0032 (HV=0.005, CVR=0.80) | -0.0089 (HV=0.005, CVR=0.80) | +0.0114 (`SHetKG`) | +0.0114 (HV=0.017, CVR=0.04) |
