# Stage-3 Gate Verification Summary (OR-v3, 2026-11-23)
- Verified items: `195 / 195` (`sha256=fb43bc643338d1a7`)

## Gate A: Operational Case Studies (Strict 5% Primary Criterion, n_oos=1000)

### ED-Staff-24 (N = 500, 5 seeds)
| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GaussPlugin-S-HetMOO | 0.4403 | 0.4625 | 27.5% | 4.33% | 7.4 | 1.645 | 0.569 |
| Pooled-S-MOO | 0.5315 | 0.5489 | 25.2% | 3.89% | 11.4 | 1.671 | 0.000 |
| R1-ZeroRep-S-HetMOO | 0.6091 | 0.6243 | 26.4% | 3.92% | 16.6 | 1.706 | 0.680 |
| S-HetMOO | 0.5847 | 0.5847 | 13.3% | 4.09% | 7.0 | 1.723 | 0.762 |

### Microgrid-BESS-24 (N = 500, 5 seeds)
| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GaussPlugin-S-HetMOO | 0.0043 | 0.0053 | 80.0% | 8.72% | 1.2 | 1.645 | 0.584 |
| Pooled-S-MOO | 0.0139 | 0.0188 | 40.0% | 5.87% | 1.4 | 2.055 | 0.000 |
| R1-ZeroRep-S-HetMOO | 0.0064 | 0.0064 | 61.4% | 9.96% | 5.4 | 2.042 | 0.510 |
| S-HetMOO | 0.0050 | 0.0070 | 80.0% | 8.91% | 1.4 | 2.011 | 0.958 |

### Microgrid-BESS-24 (N = 800, 5 seeds)
| Method | Strict HV | Tol HV | Strict CVR | Mean Viol | n_rec | q_cal | rho3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GaussPlugin-S-HetMOO | 0.0089 | 0.0115 | 40.0% | 5.82% | 3.2 | 1.645 | 0.766 |
| Pooled-S-MOO | 0.0132 | 0.0170 | 26.7% | 4.26% | 1.4 | 1.947 | 0.000 |
| R1-ZeroRep-S-HetMOO | 0.0182 | 0.0182 | 2.7% | 2.37% | 29.0 | 1.901 | 0.850 |
| S-HetMOO | 0.0174 | 0.0174 | 30.0% | 4.43% | 2.2 | 1.749 | 0.966 |

## Gate B: Synthetic Diagnostic Benchmarks (5 seeds)

### HD-Nonlin-20 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 92.39% | 2.95% | 1.4470 | 30.8 | 0.000 |
| R1-ZeroRep-S-HetMOO | 95.78% | 2.78% | 1.2655 | 40.2 | 0.850 |
| S-HetMOO | 95.85% | 4.98% | 0.7314 | 42.0 | 0.985 |

### HD-Skewed-20 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 88.35% | 6.48% | 1.3136 | 28.2 | 0.000 |
| R1-ZeroRep-S-HetMOO | 92.59% | 1.43% | 0.5513 | 80.4 | 0.850 |
| S-HetMOO | 92.40% | 8.86% | 0.7899 | 18.4 | 0.973 |

### HD-Sparse-50 (N = 300, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 85.70% | 1.11% | 1.4393 | 17.0 | 0.000 |
| R1-ZeroRep-S-HetMOO | 90.64% | 1.78% | 0.8330 | 29.0 | 0.850 |
| S-HetMOO | 84.90% | 8.50% | 1.2082 | 14.0 | 0.965 |

### HD-Sparse-50 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 88.62% | 0.00% | 1.3999 | 66.6 | 0.000 |
| R1-ZeroRep-S-HetMOO | 95.18% | 0.00% | 0.7812 | 90.2 | 0.850 |
| S-HetMOO | 92.02% | 3.75% | 0.9751 | 21.0 | 0.979 |

### HD-Sparse-50 (N = 800, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 89.62% | 1.11% | 1.3598 | 27.4 | 0.000 |
| R1-ZeroRep-S-HetMOO | 94.96% | 0.00% | 0.4465 | 131.4 | 0.850 |
| S-HetMOO | 95.43% | 2.22% | 0.7699 | 21.8 | 0.991 |

### Het-RZDT2 (N = 300, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 92.56% | 10.54% | 1.2711 | 18.8 | 0.000 |
| R1-ZeroRep-S-HetMOO | 89.93% | 1.33% | 0.6087 | 21.6 | 0.850 |
| S-HetMOO | 85.08% | 8.55% | 0.6758 | 12.0 | 0.989 |

### Het-RZDT2 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 73.33% | 2.67% | 1.5675 | 19.2 | 0.000 |
| R1-ZeroRep-S-HetMOO | 98.32% | 0.00% | 0.4080 | 24.0 | 0.850 |
| S-HetMOO | 97.77% | 0.00% | 0.4473 | 19.8 | 0.996 |

### Het-RZDT2 (N = 800, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 80.34% | 10.23% | 1.4893 | 14.4 | 0.000 |
| R1-ZeroRep-S-HetMOO | 98.33% | 0.54% | 0.3889 | 33.4 | 0.850 |
| S-HetMOO | 97.84% | 0.00% | 0.4060 | 18.2 | 0.997 |

### Homo-Null-20 (N = 500, 5 seeds)
| Method | HV Ratio (%) | CVR (%) | logVar3 RMSE | n_rec | rho3 |
|---|---:|---:|---:|---:|---:|
| Pooled-S-MOO | 92.51% | 3.59% | 0.0421 | 35.8 | 0.000 |
| R1-ZeroRep-S-HetMOO | 95.11% | 2.75% | 0.0604 | 130.2 | 0.000 |
| S-HetMOO | 93.44% | 6.01% | 0.3042 | 26.8 | 0.565 |
