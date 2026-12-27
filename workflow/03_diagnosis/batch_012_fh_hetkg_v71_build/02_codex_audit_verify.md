# Independent Cycle-1 re-audit — FH-HetKG v7.1

**VERDICT — `NEEDS_FIX`**

All 14 original P0 counterexamples now pass in their original form. However, independent perturbations exposed **three remaining blocking numerical defects** that change actual stopping decisions or selected jobs.

Both requested P1 repairs pass. I found no evidence of cheating, oracle leakage or protected-directory modifications.

## 1. Build integrity and independent execution

| Check | Verified result |
|---|---:|
| `git diff --stat HEAD` | Empty |
| Protected directories modified | **0/16** |
| Frozen dependency hashes | **55/55** |
| Independent pytest | **113/113 passed** |
| Warnings | **0** |
| Pytest exit code | 0 |
| Test duration | 31.86 s |
| Distinct identification runs | 360 |
| Identification cells | 9 |
| Slurm shards | 24 × 15 |
| Runtime source SHA-256 | Exact match |
| Confirmation seeds executed | 0 |

The nine v7.1 files remain untracked. The four previously documented untracked archives remain present in earlier cluster directories.

## 2. Remaining P0 defects

All three findings occur in [allocation_v7_1.py](s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py).

### P0-08 — Scaled positive-reward equality still triggers false continuation

**Lines 1226–1236, 1350, 1389.**

Minimal reproduction using the supplied test helpers:

```python
d = T._menu(0., np.eye(2)*.001, m=-1.75)
d[0][:] = [1.07, .35]
d[1][:] = .0001
d[2][:] = 0.
t = T._open(d, 2)
A.stopping_plan(t, 2).stop_mask[1:5]
```

| Quantity | Result |
|---|---:|
| `log_shift` | −34.4226776045 |
| Area after draw 1 | 1.1442119075643223e−15 |
| Area after draw 2 | 1.1442119075643223e−15 |
| Minimum posterior admission | 0.9915603644 |
| Martingale error | 2.22e−16 |
| Expected stop mask | `[True, True, True, True]` |
| Actual Full stop mask | **`[False, False, False, False]`** |

The observation noise is zero, so the first purchase exhausts objective learning. Every posterior remains above the admission cutoff, where the reward is linear in posterior probability. The expected continuation increment is therefore exactly zero.

The implementation disables the stable martingale decomposition whenever `log_shift` is nonzero. Floating-point errors then create positive continuation increments on all four branches.

The failure also reproduces at objective means `1.08` and `1.7` with corresponding supported variances.

**Required repair:** Preserve the stable conditional increment decomposition under reward scaling. Supplying consistently scaled areas independently restored all four correct stopping decisions.

### P0-10 — Paid-area cancellation still reverses the winning job

**Lines 394–404, 910–912, 945–948.**

Repeat the original P0-10 witness with just one change:

```python
old[1][:] = 9e-5
```

Keep observation noise `.01`, the original opening and `h = H = 1`.

| Quantity | Result |
|---|---:|
| Paid baseline area | 0.52 |
| Computed future area | 0.5200000000000001 |
| Computed paid gain | **8.593998675e−17** |
| Genuine opening gain | 1.501258478e−26 |
| Correct job | 0 |
| Commit / Full / FirstSign | **1 / 1 / 1** |

Independent Gaussian tail evaluation bounds the true paid gain below `exp(-263156)`. The apparent paid advantage comes entirely from subtracting two rounded areas.

A second reproduction retains **exactly zero paid objective variance** and changes only the incumbent's second objective mean to `.77`. The mathematically zero paid gain becomes `2.148499669e−17`, again reversing all three selections.

The reverse error also occurs. With paid variance `.01`, the true gain is `8.946363363e−23`, but the implementation returns zero and selects the inferior opening.

**Required repair:** Compute the paid objective-area increment directly using stable Gaussian positive-part differences. The repaired root recursion currently inherits a corrupted static gain.

### P0-12 — Rounded subnormal outside values reverse root selection

**Lines 1335–1341, 1406–1408.**

Reuse the original P0-12 incumbent and opening variances, changing only the horizon and opening means:

```python
h = H = 2
new[0][:] = [[1.3822, .15],
             [1.3825, .15]]
```

Independent scaled Gaussian quadrature reproduced the following values.

| Quantity | Log value |
|---|---:|
| Opening 0 gain | −744.806513324202 |
| Opening 1 gain | −745.955129362191 |
| Correct two-opening portfolio | **−744.531099738295** |
| Correct paid-first portfolio | −744.806513324202 |
| Reported paid-first root | **−744.440071921381** |

Commit correctly funds `[1, 1, 0]`. Both Full and FirstSign select **job 2**, the zero-gain incumbent.

This forfeits **24.0742% of the available expected gain** in the frozen experiment.

The paid-root path takes the logarithm of a rounded subnormal linear outside value. The zero-baseline opening paths retain the accurate logarithmic outside value. Comparing these inconsistent representations reverses the decision.

The original P0-12 means also reproduce incorrect deletion-loss tie-breaking at `h = H = 3` and `8`.

**Required repair:** Preserve accurate logarithmic outside values for paid roots as well, including zero-gain paid jobs.

## 3. Complete repair assessment

| Finding | Independent result |
|---|---|
| P0-01 Gaussian narrow transition | PASS |
| P0-02 Full-tilt endpoint continuity | PASS |
| P0-03 Correlated mixed tilt | PASS |
| P0-04 Rank-one admission | PASS |
| P0-05 Canonical PSD invariance | PASS |
| P0-06 Joint indefiniteness rejection | PASS |
| P0-07 Singular strata and martingale | PASS |
| P0-08 Positive-reward stopping | **OPEN** |
| P0-09 Shifted outside invariance | PASS |
| P0-10 Paid-root selection | **OPEN** |
| P0-11 FirstSign signed averaging | PASS |
| P0-12 Extreme-tail consistency | **OPEN** |
| P0-13 Point-mass omission bound | PASS |
| P0-14 Calendar trace contradictions | PASS |
| P1-02 Omission mean reconciliation | PASS |
| P1-03 Matched prescreen diagnostic | PASS |

### Admission accuracy

| Witness | Computed probability | Decision |
|---|---:|---|
| P0-01 | 0.749994262203 | Reject |
| P0-02 | 0.751000000000 | Admit |
| P0-03 | 0.756539738310 | Admit |
| P0-04 | 0.747871345993 | Reject |
| P1-E N | 0.750001101148 | Admit |
| P1-E D | 0.748138297861 | Reject |
| P1-E P | 0.749593253390 | Reject |

All 123 admission probes agreed with independent classifications, with zero unresolved cases. The four original P0 witnesses agreed within `3.9e−15`. Full-tilt endpoint continuity error was `4.55e−13`.

All 15 previous admission fixtures and their additional location perturbations passed.

### Covariance, stopping and omission checks

- Maximum PSD rotation discrepancy across the tested singular covariances was `3.28e−15`. All eight sign flips were invariant.
- All four materially indefinite covariance probes were rejected, including the original minimum eigenvalue `−1.272792206e−7`.
- Both singular strata retained positive mass. Maximum martingale error across 12 original and perturbed cases was `1.67e−15`.
- All 54 shifted-price and strict-improvement probes passed.
- FirstSign correctly recovered the original signed-branch root `log_Q = −812.206354996820`.
- The original extreme-tail gains matched `exp(log_G)` down to `1.31565138e−315`, with `lp_upper >= Q_value`.
- The point-mass marginal upper probability was exactly `1.0`. The logged omission bound was `0.52`, covering the observed loss of `0.02185`.

### Accounting and prescreen telemetry

Both validators rejected **120/120 mutation checks** across Full and FirstSign receipts, including contradictory block lengths, premature rebuilds and inconsistent omission summaries.

All 10 milestone reviews matched independent full-pool predictions. Disabling diagnostics preserved all four tested search trajectories and proposal RNG streams across 77 discretionary reviews.

The recorded `action_margin_diff` measures the change in the best exact opening-screen score. This satisfies the lightweight Cycle-1 diagnostic specification.

## 4. Recommendation

**Hold Phase-1 dispatch.** Repair the three remaining allocation defects and retain their counterexamples as regression tests. The admission, covariance, omission and accounting repairs are satisfactory.

The earlier P1-01 prefix-replay discrepancy remains outside this explicitly requested repair scope and is excluded from the counts below. No project files were edited, bundles exported, or server jobs submitted.

## Final structured summary

| Field | Result |
|---|---|
| **VERDICT** | **NEEDS_FIX** |
| **P0 Count** | **3 — P0-08, P0-10, P0-12** |
| **P1 Count** | **0** |
| **P2 Count** | **0** |
| **V71_SOURCE_SHA256** | **VERIFIED** |
| **Phase-1 dispatch** | **HOLD** |

`10b44aa6deeb00d26454abde500f4186a834764be4ea3fa35541ba350276c`