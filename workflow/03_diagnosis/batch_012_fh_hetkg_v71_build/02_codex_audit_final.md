# Independent Final Pre-Pilot Verification Audit — FH-HetKG v7.1

**VERDICT — `NEEDS_FIX`**

**Phase-1 dispatch — `HOLD`**

All three original Cycle-1 failure families pass their specified reproduction cases. However, fresh independent perturbations exposed six decision-changing numerical failures across the three existing P0 categories and one newly identified P0.

The build integrity checks passed. The ordinary-scale exact integer comparison introduced in Cycle 2 is mathematically sound, including the three reported seed-100 trajectory changes. The remaining failures arise elsewhere in the calculation.

## 1. Build integrity and independent execution

| Verification | Result |
|---|---:|
| Git HEAD | `4a79f95c74815caa861194b67f4a91bd6ab85750` |
| `git diff --stat HEAD` | Empty |
| Protected directories modified | **0/16** |
| Frozen dependency hashes | **55/55 matched** |
| Independent pytest | **143/143 passed** |
| Pytest failures | **0** |
| Pytest warnings | **0** |
| Pytest exit code | **0** |
| Pytest duration | 29.10 s |
| Distinct identification runs | 360 |
| Identification cells | 9 |
| Methods per cell | 8 |
| Identification shards | 24 × 15 |
| Confirmation seeds executed during audit | **0** |
| Runtime source SHA-256 | **Exact match** |

I independently reconstructed the combined digest from the six Python source and test files, including sorted relative filenames and their individual SHA-256 digests.

```text
3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134
```

The verbose test command was executed with `PYTHONPATH=s_hetmoo_2026`, bytecode writing disabled, pytest caching disabled and single-threaded numerical libraries.

```text
============================ 143 passed in 29.10s =============================
```

The working tree retains 39 untracked entries, including the nine v7.1 files and four previously documented historical source archives. The tracked diff remained empty through the final check.

## 2. Cycle-1 witness closure

### P0-08 — Original scaled stopping witnesses

**Original witnesses PASS.**

The independent probes exercised `stopping_plan`, `stopping_values` and all four FirstSign branches.

| Objective mean | Objective variance | Horizons | Result |
|---|---:|---|---|
| `[1.07, .35]` | `.0001` | 2, 4, 8 | PASS |
| `[1.08, .35]` | `.0001` | 2, 4, 8 | PASS |
| `[1.7, .35]` | `.01` | 2, 4, 8 | PASS |
| `[1.7, .35]` | `.0001` | 2, 4, 8 | PASS |
| Three additional mean/variance perturbations | Various | 2, 4, 8 | PASS |

For the original `1.07` witness:

- `log_shift = −34.422677604491774`
- `log_Q = −34.42561039945472`
- Full and `stopping_values` first-layer masks were `[True, True, True, True]`.
- All 16 FirstSign first-layer decisions correctly stopped.

Additional probes introduced strictly positive objective learning, verifying that genuine improvements still induce continuation.

The overflow-risk tests used synthetic admission factors `1e-306`, `1e-310` and `2e-316`, with both constant and increasing objective areas. All 18 cases returned finite root values and bounds without overflow or invalid arithmetic.

Across these controlled tests, **44,040 interior stopping decisions passed**.

### P0-10 — Original paid-area witnesses

**Original witnesses PASS.**

All three witnesses were independently exercised at \(h=H=1,2,8\), including the `.01` variance case at horizon eight.

| Paid variance | Second mean | Paid first-draw gain | Expected job | Commit / Full / FirstSign |
|---:|---:|---:|---:|---|
| `9e-5` | `.35` | `log_G = −263171.28074885` | 0 | 0 / 0 / 0 |
| `0` | `.77` | Exactly zero | 0 | 0 / 0 / 0 |
| `.01` | `.35` | `8.946363362802045e−23` | 1 | 1 / 1 / 1 |

**All 27 selection checks passed.** Paid gain curves were nondecreasing, and the selected LP upper bounds covered the corresponding root values.

Independent multi-point integration covered a four-member Pareto front, eight admitted and dominated site configurations, mixed zero-variance coordinates, three depths and six noise-to-variance ratios.

| Quantity | Maximum absolute error |
|---|---:|
| Unconditional objective gains | `3.56e−17` |
| Unconditional objective steps | `3.04e−18` |
| Four-branch signed levels | `1.11e−16` |
| Four-branch signed steps | `2.51e−17` |

These 1,200 scalar comparisons establish good ordinary-scale accuracy. The close-interval signed calculations nevertheless exhibit consequential relative error, detailed in Section 3.

The separate paid-screen comparison passed **56/56 ordinary rankings**, including probabilities immediately above and below `.75`, and probabilities approaching one.

Both API contracts remain intact:

- `_paid_gains` retains its original nine positional arguments.
- `FiniteTables.detail` retains the seven-element tuple `(f, sd, front, pos, fac, ref, area)`.

### P0-12 — Original subnormal root witnesses

**Original witnesses PASS.**

| Opening means, first coordinate | \(h=H\) | Selected job in all three modes | Verified `log_Q` |
|---|---:|---:|---:|
| `1.3822, 1.3825` | 2 | 0 | −744.5310997382951 |
| `1.376, 1.377` | 1 | 0 | −721.2696715042160 |
| `1.376, 1.377` | 2 | 0 | −721.2468879048818 |
| `1.376, 1.377` | 3 | 0 | −721.2468879048818 |
| `1.376, 1.377` | 8 | 0 | −721.2468879048818 |

For the original two-draw failure, `stopping_values` now gives:

```text
Opening 0    −744.5310997382951
Opening 1    −744.5310997382951
Paid job 2   −744.8065133242018
```

The previous erroneous paid-root advantage is eliminated.

Additional independent tail checks included:

- Deep underflow at `log_Q = −4998.191092371304`.
- A positive subnormal paid gain of `3.3093e−320` correctly defeating both openings.
- Nine log-only static non-ties with relative losses between `1.42e−14` and `1.90e−14`.
- An ordinary-scale strict non-tie with relative loss approximately `9.99e−15`.

The 21 tail cases agreed with the high-precision Gaussian reference within `1.82e−12` in log value. The close non-ties preserved the genuine strict improvements.

## 3. Remaining blocking findings

All six failures below were reproduced through the existing allocation interfaces. The source references refer to [allocation_v7_1.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py>).

The snippets use `T` for the existing test module and `A` for the allocation module.

### P0-08 — A single inaccurate row disables stable stopping for the entire menu

**Lines 1047, 1354–1355.**

The scaled martingale decomposition works for isolated accurate rows. Its eligibility decision currently uses the maximum martingale residual across the entire menu.

Minimal reproduction:

```python
a = T._menu(0., np.eye(2)*.001, m=-1.75)
b = T._menu(0., np.eye(2)*.0001, m=-1.646)
d = tuple(np.concatenate([u, v]) for u, v in zip(a, b))
d[0][:] = [[1.15, .35], [1.08, .35]]
d[1][:] = .0001
d[2][:] = 0.
t = T._open(d, 8)
```

| Quantity | Row 0 | Row 1 |
|---|---:|---:|
| Maximum martingale residual | `5.55e−16` | `1.355e−13` |
| Minimum posterior admission | .971828 | .116849 |
| Maximum posterior admission | .997059 | .574476 |
| Positive reward possible | Yes | No |

The common `log_shift` is `−123.89595632234324`.

Row 0 has exhausted objective learning after one noiseless observation. Its posterior admission always remains above the cutoff. Row 1 supplies no positive outside value.

Every subsequent purchase therefore has zero expected incremental value.

| Decision | Expected | Actual |
|---|---|---|
| Full first layer | T T T T | **F F F F** |
| `stopping_values` first layer, row 0 | T T T T | **F F F F** |
| FirstSign branches 0 and 1 | All stop | **All continue** |

I counted **213 false Full continuations and 426 false FirstSign continuations** across the interior states.

The second row's residual disables the stable calculation for the accurate first row. Using the first row's own residual in an isolated in-memory diagnostic restores the correct stopping decisions.

**Required repair:** Determine martingale-decomposition eligibility separately for each job. Preserve the direct calculation for genuinely inconsistent rows.

### P0-10 — Narrow Pareto strips still reverse paid-site ranking

**Lines 456–459, 485–493, 543–548.**

The Abel decomposition removes the original subtraction of two complete areas. Its internal strip differences still subtract nearly equal, independently rounded logarithmic positive parts.

The project already exercises strips of width `2**-44` in its regression suite.

Minimal reproduction:

```python
e = 2.**-44
d = T._menu(0., np.eye(2)*.001, m=-2.6, rows=4)

d[0][:] = [
    [.1, .5],
    [.6, .5-e],
    [.61, .31],
    [.80, .15],
]
d[1][:] = [
    [0., 0.],
    [0., 0.],
    [.0002, .0002],
    [0., .0009417848030885285],
]
d[2][:] = d[1]

ids = A.select_two_cover_frontier(d[0], d[3]).indices
t = A.build_tables(1, 1, d, None, ids)
```

The actual frontier selector admits all four sites.

Independent 100-digit direct Gaussian strip integration gives:

| Paid job | Independent gain | Computed gain |
|---|---:|---:|
| 2 | **4.735936192201175e−17** | 4.734641209647927e−17 |
| 3 | 4.735000001509116e−17 | **4.735000001509233e−17** |

Job 2's gain is underestimated by approximately **0.02734%**.

| Selection | Expected | Actual |
|---|---:|---:|
| `_screen` best paid site | 2 | **3** |
| Commit | 2 | **3** |
| Full | 2 | **3** |
| FirstSign | 2 | **3** |

The reversal also reproduces with a wider `2**-16` strip and strictly positive objective variances.

**Required repair:** Evaluate unresolved narrow strip differences directly through the corresponding Gaussian CDF integral, retaining the exact deterministic-width calculation. Apply this consistently to the objective-gain and paid-screen calculations.

### P0-10 — Close signed steps can reverse FirstSign continuation

**Lines 421–434, 470–473.**

The unconditional `_tail_steps` implementation has a dedicated close-interval integral. The signed calculation uses reflected tail levels followed by `_logdiff`, even when the standard deviations are extremely close.

Minimal paid-site reproduction:

```python
old = T._menu(0., np.eye(2)*.001, m=-2.6)
new = T._menu(0., np.eye(2)*.001, m=-2.6)

old[1][:] = [.04, 0.]
new[0][:] = [1.2861063349394664, .15]
new[1][:] = [.0025, 0.]
old[2][:] = new[2][:] = [4e-8, 0.]

t = A.build_tables(2, 2, old, new, [0], first_sign=True)
p = A.first_sign_plan(t, 2)
```

The paid site's first two standard deviations are approximately `0.199999900000075` and `0.19999995000001874`.

For the positive first-objective sign, the independently integrated conditional increment is

\[
2(0.65)\int_a^b
\phi(0.8/s)
\Phi\!\left(
\frac{0.8a}{s\sqrt{s^2-a^2}}
\right)\,ds.
\]

| Quantity | Value |
|---|---:|
| Independent signed increment | `8.69890269323187e−12` |
| Opening opportunity cost | `8.69890269907744e−12` |
| Computed signed increment | `8.698902703327796e−12` |

The true increment is below the opportunity cost. The computed increment exceeds it.

```text
Expected sign_masks[2:, 1:5]
[[True, True, True, True],
 [True, True, True, True]]

Actual
[[False, False, False, False],
 [False, False, False, False]]
```

This produces eight incorrect continuation decisions. An independent opening-only configuration also reproduces the failure.

**Required repair:** Integrate the conditional positive-part derivative over unresolved close standard-deviation intervals, with the appropriate sign conditioning.

### P0-12 — Mathematically flat opening curves acquire artificial gains

**Lines 246–277, 1566–1582.**

Combining two of the requested scaled witnesses exposes a failure absent from the isolated tests.

```python
d = T._menu(0., np.eye(2)*.001, m=-1.75, rows=2)
d[0][:, 0] = [1.07, 1.08]
d[1][:] = .0001
d[2][:] = 0.
t = T._open(d, 4)
```

The first observation exhausts objective learning. Every posterior remains above the admission cutoff. Both opening gain curves must therefore be constant for every duration \(b\ge1\).

The computed first opening curve instead begins:

```text
G[0, 1] = 0.9945114011985046
G[0, 2] = 0.9945114011985116
G[0, 3] = 0.9945114011985046
G[0, 4] = 0.9945114011985116
```

Independent re-integration at each depth creates a false gain of approximately `7e−15`.

| Result | Expected | Actual |
|---|---|---|
| Static blocks | `[1, 1]` with free slack | **`[2, 1]`** |
| Commit job | 0 | 0 |
| Full job | 0 | **1** |
| FirstSign job | 0 | **1** |

The same failure occurs at horizon eight.

An ordinary-scale reproduction uses three openings with means `[[.9, 0.], [.8, 0.], [.6, 0.]]`, zero objective variance and noise, and the same constraint law at \(h=H=4\).

All three true roots equal `0.6850763012948392`. Job 2 has the largest deletion loss. Commit selects job 2, while Full and FirstSign incorrectly select job 1.

The exact integer comparison faithfully compares its supplied gains. The inconsistency has already entered those gains through `_forward`.

**Required repair:** Preserve mathematically zero opening increments exactly when objective learning has ceased and the admission reward remains linear on the reachable subtree. Retain strict comparison of genuinely different values.

### P0-12 — Commit still compares rounded ordinary-scale deletion values

**Lines 1518–1532.**

The adaptive static-root refinement correctly reconstructs exact integer totals. Commit continues to use the initial rounded deletion table whenever subnormal reconstruction was unnecessary.

Minimal reproduction:

```python
d = T._menu(0., np.zeros((2, 2)), m=-2.6, rows=4)
d[0][:] = [[.7, 0.], [.9, 0.], [.8, 0.], [.7, 0.]]
d[1][:] = d[2][:] = 0.
t = T._open(d, 4)
```

Jobs 0 and 3 have identical objective and constraint laws. Both have the largest deletion loss. The fixed site key must select job 0.

Independent rational portfolio enumeration confirms that every root is exactly equal.

| Quantity | Job 0 | Job 3 |
|---|---:|---:|
| Rounded deletion outside value | .5999999999999998 | .5999999999999996 |
| Exact deletion outside value | Equal | Equal |

```text
Expected Commit / Full / FirstSign    0 / 0 / 0
Actual                                3 / 0 / 0
```

A second configuration with four distinct gains produces a strict deletion-loss difference of approximately `2.22e−16`, or `2.22e−13` relative to the deletion loss. Commit merges the two deletion values and chooses the inferior job.

**Required repair:** Use the same exact deletion comparison for Commit when ordinary-scale deletion values are unresolved.

### P0-15 — New finding: compounded transition underflow destroys attainable continuation value

**Lines 253–277, 1403–1410, 1436–1459, 1482–1485.**

This failure is independent of the positive-reward equality issue.

Minimal reproduction:

```python
d = T._menu(0., np.eye(2)*.001, m=-1.655)
d[0][:] = [1.08, .35]
d[1][:] = .0001
d[2][:] = 0.
t = T._open(d, 4)
```

The existing automatic posterior-edge refinement produces a reachable positive-reward state only after four observations in the deepest safe bin.

| Depth | State index | Posterior admission |
|---:|---:|---:|
| 0 | 0 | .59742773 |
| 1 | 1 | .24153241 |
| 2 | 5 | .40207350 |
| 3 | 15 | .58683341 |
| 4 | 35 | .75000017 |

The four relevant log transition probabilities are approximately:

```text
−504.135047
−501.549765
−501.417961
−501.285188
```

Each individual transition probability is representable as a normal floating-point number. Their product underflows.

There is only one rewarding terminal history. Consequently, its exact log value under the frozen experiment is directly obtainable by summation:

\[
\log Q =
\sum_{n\in\{0,1,5,15\}}\log P_{n,3}
+\log L_{35}
=-2064.7368600410546.
\]

| Calculation | Log value |
|---|---:|
| Independent path summation | −2064.7368600410546 |
| Static `log_G[0,4]` | −2064.7368600410546 |
| Commit | −2064.7368600410546 |
| Full | **−∞** |
| FirstSign | **−∞** |
| `stopping_values` | **−∞** |

The correct Full stopping mask along the three interior states is `[False, False, False]`. The implementation returns `[True, True, False]`.

The failure also reproduces at horizon eight and with ordinary in-box objectives and positive observation noise.

`_forward` retains the compounded probability in log coordinates. `_surplus` decides whether log recursion is necessary by inspecting individual probabilities and rewards, missing this cumulative underflow.

The resulting adaptive value falls below the attainable static value. It can also incorrectly activate the optimizer's zero-value exploration fallback.

**Required repair:** Extend the logarithmic continuation calculation to rows exposed to compounded transition underflow. Preserve finite log reachability throughout backward induction and root averaging.

## 4. Previously closed findings — non-regression

All eleven previously closed P0s and both requested P1s passed representative independent checks.

| Finding | Independent result |
|---|---|
| P0-01 Gaussian narrow transition | PASS |
| P0-02 Full-tilt endpoint continuity | PASS |
| P0-03 Correlated mixed tilt | PASS |
| P0-04 Rank-one admission | PASS |
| P0-05 Canonical PSD invariance | PASS |
| P0-06 Joint indefiniteness rejection | PASS |
| P0-07 Singular strata and martingale | PASS |
| P0-09 Shifted outside invariance | PASS |
| P0-11 FirstSign signed averaging | PASS |
| P0-13 Point-mass omission bound | PASS |
| P0-14 Calendar trace consistency | PASS |
| P1-02 Omission mean reconciliation | PASS |
| P1-03 Matched prescreen diagnostic | PASS |

### Admission and covariance

Independent adaptive integration and scalar crossing calculations reproduced the four original admission classifications.

| Witness | Computed probability | Decision |
|---|---:|---|
| P0-01 | .749994262203 | Reject |
| P0-02 | .751000000000 | Admit |
| P0-03 | .756539738310 | Admit |
| P0-04 | .747871345993 | Reject |

All twelve original and perturbed admission checks agreed with the independent reference, with maximum absolute error `3.78e−15` and zero unresolved admissions.

Additional results:

- Maximum PSD rotation or sign-flip discrepancy was `1.61e−15`.
- All three materially indefinite joint covariance probes were rejected.
- Singular-support tests preserved both probability strata, with maximum martingale error `1.56e−15`.
- All 36 shifted-outside and strict-improvement comparisons passed.
- FirstSign recovered `log_Q = −812.2063549968199` on the original signed-averaging witness.
- The point-mass marginal upper probability was exactly one, with omission bound `.52`.

### Accounting and prescreen diagnostics

Fresh seed-101, budget-60 receipts for Full and FirstSign passed both validators before mutation.

| Mutation group | Rejected / tested |
|---|---:|
| Full calendar contradictions | 122/122 |
| FirstSign calendar contradictions | 106/106 |
| Omission mean contradictions | 24/24 |

A separate ED-Staff-24 seed-102 run at budget 45 reproduced all three milestone diagnostics from independently evaluated proposal pools.

Disabling the diagnostic preserved the decision trace, all 26 discretionary decision records and the audit events.

The historical v7 P1-01 prefix-replay discrepancy remains excluded from this audit's counts.

## 5. Seed-100 trajectory differences

**The Cycle-2 exact static-tie comparison is mathematically sound on the three reported search histories.**

I independently replayed the final implementation locally through the three reported decisions, using the original budget-800 configurations and seed 100. I reconstructed the outside portfolios with exact rational arithmetic over the supplied binary gains.

| Problem | Draw | H | Exact tied roots | Rounded choice | Cycle-2 choice | Independent choice |
|---|---:|---:|---:|---:|---:|---:|
| ED-Staff-24 | 81 | 4 | 4 | 4 | 7 | **7** |
| Microgrid-BESS-24 | 37 | 8 | 8 | 5 | 2 | **2** |
| Het-RZDT2 | 31 | 8 | 8 | 5 | 0 | **0** |

All competing continuation surpluses were exactly zero in these three decisions. The static portfolio totals were exactly equal under rational enumeration.

| Problem | Previous deletion loss | Corrected deletion loss |
|---|---:|---:|
| ED-Staff-24 | .007551210 | **.059451452** |
| Microgrid-BESS-24 | .001716977 | **.003618440** |
| Het-RZDT2 | .207667503 | **.234698877** |

The corrected choices implement the prescribed largest-deletion-loss rule.

The appropriate response to the residual numerical findings is to repair the upstream gain calculations and Commit comparison while preserving this exact static-tie rule.

### Interpretation of the reported performance changes

The [Cycle-2 repair report](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/codex_v71_cycle2_repair_report.md>) records the following single-seed outcomes.

| Problem | HV, Cycle 1 → 2 | CVR, Cycle 1 → 2 | \(u_\beta\), Cycle 1 → 2 |
|---|---:|---:|---:|
| ED-Staff-24 | .451055 → .602653 | 9.09% → 16.67% | .079898 → .259206 |
| Microgrid-BESS-24 | .012415 → .014374 | 0% → 0% | .008304 → .009614 |
| Het-RZDT2 | .992376 → .574507 | 0% → 0% | .537202 → .310998 |

The ED constraint-violation increase and Het-RZDT2 deterioration are genuine adverse observations in that report. They do not establish a systematic performance regression or invalidate the corrected deletion rule.

Empirical performance belongs to the prespecified **five-seed Phase-1 identification panel, seeds 100–104**.

## 6. Limitations and dispatch recommendation

The audit independently reproduced the three reported seed-100 prefix decisions. The complete budget-800 terminal metrics above come from the repair report.

All twenty confirmation-seed inputs were rejected by the development seed guard. The local source, identification configuration and available execution records showed no v7.1 confirmation execution. Remote execution history was outside this local read-only audit.

No files were modified, bundles exported, commits created or HPC jobs launched.

**Hold Phase-1 dispatch.** Repair the six demonstrated numerical failure mechanisms and retain their minimal witnesses as regression tests. The admission, covariance, accounting, existing omission and prescreen diagnostic repairs require no changes on the evidence obtained here.

## Final structured summary

| Field | Result |
|---|---|
| **VERDICT** | **NEEDS_FIX** |
| **P0 Count** | **4 — P0-08, P0-10, P0-12, P0-15 (new)** |
| **P1 Count** | **0** |
| **P2 Count** | **0** |
| **V71_SOURCE_SHA256** | `3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134` |
| **Phase-1 dispatch** | **HOLD** |