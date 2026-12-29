## Stage 1 · Cycle 2 — PASS

**All eight items closed.** The full warnings-as-errors suite passed, and core physical LOC remains below the 1,100-line limit.

### 1. Item-by-item closure

| Item | Fix and regression evidence | Result |
|---|---|---|
| P0-2 | Clean-history deterministic masks throughout mean fitting and prediction. Bitwise-identical threshold scores and DP eligibility across A/B/C. | PASS |
| P0-6 | Preserved all four projected nominations independently of incumbent axes. Recovered axis 4 at node 3. | PASS |
| NEW P0-A | Shared observation noise for mean-information planning. Identical planned variance at site B across both discretionary spreads. | PASS |
| NEW P0-B | Refreshed initial scales, bounded predictive margins and centered logistic ridge at `[0, -1.7]`. Microgrid recommendations recovered. | PASS |
| P1-1 | Tightened Schur and Woodbury acceptance. Maximum relative LODO variance error across seeds 100–104 was \(7.49\times10^{-14}\). | PASS |
| P1-2 | 64-node Hermite integration, exact IG CDF and support-adjusted shifted-lognormal integration. Both eligibility reversals corrected. | PASS |
| P1-7 | FixedStage now optimizes the same convex objective over paid sites with the corresponding restricted dual bound. | PASS |
| P0-3* / Raw | Preserved literal `[0,4,2]` when unflipped. Verified Raw evaluates exactly 12 isotropic candidates. | PASS |

The corrected quadrature probabilities are **0.750831891** for IG and **0.744677844** for Route B. The latter required integrating over the feasible Gaussian support to achieve the requested tolerance.

### 2. Mandatory verification

**Pytest exit code 0**

```text
94 passed in 165.60s (0:02:45)
```

| Core file | Physical LOC |
|---|---:|
| `__init__.py` | 5 |
| `mean_proposals.py` | 284 |
| `variance_event.py` | 344 |
| `acquisition_report.py` | 269 |
| `runner.py` | 195 |
| **Total** | **1,097 / 1,100** |

**Whitelist verified.** `git diff --name-only HEAD` contains only the three pre-existing workflow modifications. The package remains untracked as it was initially. No files outside the whitelist were edited, and no reserved-seed experiments were executed.

### 3. Single-threaded sanity checks

SCAP-A, seed 100, with 200 OOS draws for both engineering cases. Wall times exclude post-run evaluation.

| Problem | Budget | Wall time (s) | HV | CVR | U_cov | Recommendations |
|---|---:|---:|---:|---:|---:|---:|
| Het-RZDT2 | 800 | 45.972 | 0.964443 | 0.000000 | 0.535802 | 35 |
| HD-Nonlin-20 | 800 | 70.725 | 1.258389 | 0.136364 | 0.595343 | 22 |
| ED-Staff-24 | 300 | 7.855 | 0.488589 | 0.000000 | 0.210146 | 5 |
| Microgrid-BESS-24 | 500 | 18.037 | 0.029096 | 0.000000 | 0.019462 | 1 |

The combined N=800 runtime was **116.763 seconds**, within the existing 200-second limit.

The separate Microgrid regression with `n_oos=100` also passed, returning one feasible recommendation, HV 0.021694, \(U_{\rm cov}=0.014511\), and maximum absolute event margin 6.0.

**Stage-1 implementation closure is complete.** HD-Nonlin-20 retains three violations among 22 recommendations. These single-seed checks establish regression and runtime behavior. Stage 2 remains unlaunched.

