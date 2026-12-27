**P0-B and P1-D are repaired. All 69 tests passed with zero warnings.** Both pooled timing checks passed the strict 100-second limit, although wall time increased relative to Cycle 1.

### 1. Admission integration

Implemented conditional-location integration with shared boundary solves, adaptive refinement and analytic scale integration for degenerate or sufficiently narrow location distributions. Both endpoint solvers are preserved.

| Witness | Computed probability | Absolute error | Eligibility |
|---|---:|---:|---|
| V_A, λ=0.35 | 0.752423426235259 | 4.88e-12 | Eligible |
| V_A, λ=0.70 | 0.750530388913391 | 2.38e-12 | Eligible |
| V_B, λ=0.35 | 0.749767008692378 | 9.24e-12 | Ineligible |
| V_B, λ=0.70 | 0.749980568858500 | 2.57e-11 | Ineligible |
| Homo-Null-20 fitted site 0 | 0.751794374386323 | 5.51e-11 | Eligible |

**Maximum error was 5.52e-11. Zero eligibility disagreements across all five witnesses.**

### 2. Accounting validation

Both validators rejected both P1-D mutations.

| Mutation | `validate_v7_record` | `_validate_row` |
|---|---|---|
| Mirrored audit repeats changed from 0 to 1 | Rejected | Rejected |
| Balanced aggregate counts claiming zero sequential repeats | Rejected | Rejected |

Draw-1 interruption accounting also passed, excluding the undelivered second probe.

### 3. Mandatory verification

**Pytest** — exit `0`, zero warnings.

```text
======================== 69 passed in 89.19s (0:01:29) ========================
```

**B=800, seed 100, single-threaded BLAS** — exit `0`.

| Problem | Path A wall (s) | Path B wall (s) |
|---|---:|---:|
| ED-Staff-24 | 119.54957089998061 | 79.09386750002159 |
| Microgrid-BESS-24 | 62.587655399984214 | 89.21716419997392 |
| Het-RZDT2 | 28.552124800044112 | 23.614628100011032 |
| **Pooled mean** | **70.22978370000298** | **63.97521993333552** |
| Strict `<100 s` | **PASS** | **PASS** |
| Change from Cycle 1 | +3.73% | +18.06% |

All six runs delivered exactly 800 evaluations. Commitment and delivery histograms reconciled. Zero support failures occurred, with one rebuild interruption on Path A ED-Staff-24.

**Protected directories** — 14/14 present. `git diff --name-only HEAD -- <14 protected dirs>` returned empty output, exit `0`.

```text
V7_SOURCE_SHA256 = c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51
```

Only the three whitelisted files were modified. No server tasks, exports or Git commits were initiated.

### Remaining limitations

The adaptive quadrature satisfies every requested numerical regression. A universal error guarantee over every positive-definite covariance remains unproven. The measured timing regression is concentrated in Path B Microgrid candidate prediction, despite both pooled means passing the mandatory limit.