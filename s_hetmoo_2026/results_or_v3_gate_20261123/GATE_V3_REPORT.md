# Stage-3 Gate Verification Summary (OR-v3, 2026-11-23)
- Verified items: `270 / 270` (`sha256=869bf6688c779602`)

## Gate A: Operational Case Studies (Strict 5% Primary Criterion, n_oos=1000)

### ED-Staff-24 (N = 500, 5 seeds)
| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| BoTorch-qLogNEHVI | 0.5233 | 0.5645 | 48.7% | 5.25% | 6.8 | - | - |
| GaussPlugin-S-HetMOO | 0.5070 | 0.5398 | 30.0% | 4.21% | 7.6 | 1.645 | 0.767 |
| Pooled-S-MOO | 0.5139 | 0.5154 | 26.3% | 3.69% | 9.4 | 1.683 | 0.000 |
| R1-ZeroRep-S-HetMOO | 0.6091 | 0.6243 | 26.4% | 3.92% | 16.6 | 1.706 | 0.680 |
| S-HetMOO | 0.4487 | 0.4606 | 29.5% | 4.00% | 7.6 | 1.660 | 0.577 |
| Tan-GPR-KG-Fixed | 0.1228 | 0.2169 | 87.4% | 29.03% | 8.0 | - | - |
| hetGP-cParEGO | 0.4221 | 0.4221 | 20.0% | 18.68% | 4.6 | - | - |

### Microgrid-BESS-24 (N = 500, 5 seeds)
| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GaussPlugin-S-HetMOO | 0.0000 | 0.0031 | 100.0% | 13.41% | 2.0 | 1.645 | 0.581 |
| Pooled-S-MOO | 0.0182 | 0.0182 | 0.0% | 2.33% | 1.6 | 2.002 | 0.000 |
| R1-ZeroRep-S-HetMOO | 0.0064 | 0.0064 | 61.4% | 9.96% | 5.4 | 2.042 | 0.510 |
| S-HetMOO | 0.0046 | 0.0063 | 80.0% | 8.83% | 1.4 | 2.046 | 0.959 |
| Tan-GPR-KG-Fixed | 0.0009 | 0.0009 | 96.7% | 14.71% | 3.2 | - | - |
| hetGP-cParEGO | 0.0014 | 0.0014 | 94.7% | 14.80% | 15.8 | - | - |

### Microgrid-BESS-24 (N = 800, 5 seeds)
| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GaussPlugin-S-HetMOO | 0.0073 | 0.0073 | 30.0% | 6.69% | 1.4 | 1.645 | 0.774 |
| Pooled-S-MOO | 0.0162 | 0.0162 | 0.0% | 3.06% | 1.0 | 2.034 | 0.000 |
| R1-ZeroRep-S-HetMOO | 0.0182 | 0.0182 | 2.7% | 2.37% | 29.0 | 1.901 | 0.850 |
| S-HetMOO | 0.0121 | 0.0138 | 33.3% | 5.35% | 1.6 | 2.100 | 0.764 |
| Tan-GPR-KG-Fixed | 0.0034 | 0.0039 | 96.4% | 14.64% | 5.8 | - | - |
| hetGP-cParEGO | 0.0000 | 0.0000 | 100.0% | 15.53% | 17.4 | - | - |

## Gate B: Synthetic Diagnostic Benchmarks (5 seeds)

### HD-Nonlin-20 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 93.25% | 3.11% | 1.4275 | 26.6 | 0.000 |
| R1-ZeroRep-S-HetMOO | 95.78% | 2.78% | 1.2655 | 40.2 | 0.850 |
| S-HetMOO | 95.53% | 1.54% | 0.6442 | 24.0 | 0.991 |
| hetGP-cParEGO | 94.57% | 11.92% | 1.0891 | 39.0 | - |

### HD-Skewed-20 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 87.36% | 11.63% | 1.3600 | 23.4 | 0.000 |
| R1-ZeroRep-S-HetMOO | 92.59% | 1.43% | 0.5513 | 80.4 | 0.850 |
| S-HetMOO | 88.73% | 9.45% | 1.0051 | 19.0 | 0.976 |
| hetGP-cParEGO | 91.20% | 7.59% | 1.0791 | 38.0 | - |

### HD-Sparse-50 (N = 300, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 85.58% | 3.64% | 1.4137 | 12.4 | 0.000 |
| R1-ZeroRep-S-HetMOO | 90.64% | 1.78% | 0.8330 | 29.0 | 0.850 |
| S-HetMOO | 89.81% | 1.18% | 1.4782 | 18.0 | 0.978 |
| hetGP-cParEGO | 90.07% | 2.86% | 1.2394 | 24.0 | - |

### HD-Sparse-50 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 88.91% | 0.00% | 1.4151 | 22.8 | 0.000 |
| R1-ZeroRep-S-HetMOO | 95.18% | 0.00% | 0.7812 | 90.2 | 0.850 |
| S-HetMOO | 91.68% | 1.72% | 0.9505 | 23.4 | 0.978 |
| hetGP-cParEGO | 91.34% | 5.92% | 1.2206 | 33.6 | - |

### HD-Sparse-50 (N = 800, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 88.93% | 2.65% | 1.3733 | 40.2 | 0.000 |
| R1-ZeroRep-S-HetMOO | 94.96% | 0.00% | 0.4465 | 131.4 | 0.850 |
| S-HetMOO | 94.75% | 1.74% | 0.8666 | 58.8 | 0.995 |
| hetGP-cParEGO | 90.12% | 2.62% | 1.2631 | 35.6 | - |

### Het-RZDT2 (N = 300, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 91.38% | 1.33% | 1.3683 | 13.0 | 0.000 |
| R1-ZeroRep-S-HetMOO | 89.93% | 1.33% | 0.6087 | 21.6 | 0.850 |
| S-HetMOO | 82.28% | 7.00% | 0.6288 | 10.2 | 0.992 |
| Tan-GPR-KG-Fixed | 61.66% | 4.62% | 1.6894 | 9.2 | - |

### Het-RZDT2 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 72.76% | 7.86% | 1.5969 | 11.6 | 0.000 |
| R1-ZeroRep-S-HetMOO | 98.32% | 0.00% | 0.4080 | 24.0 | 0.850 |
| S-HetMOO | 98.47% | 5.59% | 0.5016 | 17.6 | 0.996 |
| Tan-GPR-KG-Fixed | 66.31% | 5.54% | 1.6721 | 14.2 | - |

### Het-RZDT2 (N = 800, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 80.28% | 10.03% | 1.4624 | 28.2 | 0.000 |
| R1-ZeroRep-S-HetMOO | 98.33% | 0.54% | 0.3889 | 33.4 | 0.850 |
| S-HetMOO | 99.31% | 3.19% | 0.4220 | 24.4 | 0.998 |
| Tan-GPR-KG-Fixed | 67.72% | 5.07% | 1.6701 | 18.6 | - |

### Homo-Null-20 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 92.67% | 0.51% | 0.0555 | 43.8 | 0.000 |
| R1-ZeroRep-S-HetMOO | 95.11% | 2.75% | 0.0604 | 130.2 | 0.000 |
| S-HetMOO | 93.70% | 3.07% | 0.2598 | 13.8 | 0.190 |
