# Independent forensic audit — FH-HetKG v7.1

**VERDICT — `NEEDS_FIX`**

**Hold the 360-run Phase-1 Slurm pilot.** The supplied test suite passes, but independent adversarial probes established 14 blocking findings. Several change admission classifications, selected jobs or delivered episode lengths. Others invalidate numerical certificates or permit inconsistent accounting records.

I inspected the nine specified files against the three authoritative specifications. All additional probes ran locally in memory. No project files were edited, no bundles were exported, and no Slurm jobs or confirmation experiments were submitted.

## 1. Build integrity and independent execution

| Check | Verified result |
|---|---|
| Git HEAD | `4a79f95c74815caa861194b67f4a91bd6ab85750` |
| `git diff --stat HEAD` | Empty |
| Tracked modifications across the 16 protected directories | **0** |
| New v7.1 source files | 9, all currently untracked |
| Independent pytest | **93 passed in 26.05 s**, zero warnings |
| Identification manifest | **360 distinct runs** |
| Identification shards | **24 × 15 runs** |
| Frozen dependencies | **55/55 matched** |
| Intended source set | 55 frozen + 9 new = **64 files** |
| Development panel | 1,130 runs across 60 shards |
| BLAS | Single-threaded |
| Unauthorized seed execution | None |

The initial and final Git status also contain four untracked source archives in earlier cluster snapshot directories. They were present before this audit. The tracked tree is clean, while the working directory contains those archives and the nine new source files.

The identification builder correctly refuses export until the nine new files are Git-tracked.

### Independent pytest output

I disabled bytecode writing and pytest's cache provider to preserve the read-only workspace.

```text
........................................................................ [ 77%]
.....................                                                    [100%]
93 passed in 26.05s
```

Passing these tests does not establish the additional invariants below.

## 2. P0 — Blocking findings

Source references below use the following abbreviations.

- **A** — [allocation_v7_1.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py>)
- **S** — [surrogate_v7_1.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/surrogate_v7_1.py>)
- **O** — [optimizer_v7_1.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/optimizer_v7_1.py>)
- **R** — [runner_v7_1.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/runner_v7_1.py>)
- **T** — [test_fh_hetkg_v7_1.py](<E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py>)

### P0-01 through P0-04 — Incorrect admission classifications

These four numerical failures independently reverse the required \(0.75\) admission decision.

All use \(h_{\text{latent}}=0\), \(\tau=0\), \(\theta=(0,0)\), and \(z_\alpha=\Phi^{-1}(0.05)\). Covariance coordinates are ordered as \((\mu,h,a,\kappa)\), with the Gaussian case using the first two.

| ID | Minimal input | v7.1 probability | Independent reference | Error |
|---|---|---:|---:|---|
| P0-01 | Gaussian, \(\lambda=0,\ \mu=-3.17103,\ V=\operatorname{diag}(1.2^2,1.5^2)\) | 0.750002476 | 0.749994262 | False admission |
| P0-02 | Full tilt, \(\lambda=1,\ \mu=-1.9522976163057721,\ V=\operatorname{diag}(.05^2,.5^2,.05^2,.2^2)\) | 0.742167807 | 0.751000000 | False rejection |
| P0-03 | Mixed tilt, \(\lambda=.7,\ \mu=-2.15,\ s_\mu=.35,\ s_a=.5,\ \rho_{\mu a}=.99\), remaining variances zero | 0.747664060 | 0.756539738 | False rejection |
| P0-04 | Mixed tilt, \(\lambda=.7,\ \mu=-1.753,\ V=dd^\top,\ d=(.05,.05,.1,.1)\) | 0.763970605 | 0.747871346 | False admission |

**P0-01 — S:1260–1314, 1396–1406, 1781–1783.** The 64-point Gaussian integration misses a sufficiently narrow transition. Independent adaptive integration of

\[
E_Z\left[\Phi\left(
\frac{z_\alpha \sigma(1.5Z)+3.17103}{1.2}
\right)\right]
\]

gives \(0.7499942622026976\). The implementation reports zero unresolved admissions.

**P0-02 — S:1424–1472, 1599–1600.** The full-tilt endpoint terminates at insufficient quadrature resolution. Independent conditioning on \(h,\kappa\), followed by adaptive integration and 48- and 96-point Hermite cross-checks, gives \(0.751\).

The discontinuity is particularly revealing.

```text
lambda = 0.999999999    pi = 0.7510000000004532
lambda = 1.000000000    pi = 0.7421678074742157
```

The exact endpoint also reports zero unresolved admissions.

**P0-03 — S:1746–1777, 2182–2201.** The mixed-rule comparison detects persistent disagreement and increments the unresolved counter. It still deploys the incorrect probability. Independent conditional-offset adaptive integration gives \(0.7565397383098871\).

**P0-04 — S:1487–1496, 1716–1723.** The rank-one covariance produces a spurious conditional offset standard deviation of \(3.72529\times10^{-9}\). This bypasses the dedicated singular-support solver. Direct scalar crossing gives \(Z=0.6678062006410491\) and probability \(0.7478713459929323\). The existing support solver itself agrees when called directly.

**Required repair:** Refine unresolved threshold decisions in the Gaussian and full-tilt endpoint paths, resolve persistent mixed-rule disagreements before using them for admission, and determine conditional degeneracy consistently with the covariance support.

### P0-05 — Canonical PSD rotation invariance still fails

**A:619–636, S:20–31.**

All eight eigenvector sign flips passed. Ordinary repeated-eigenvalue rotations also passed. The singular conditional-location case fails.

Minimal covariance:

\[
V=
\begin{pmatrix}
.75&.5&.5&.5\\
.5&1&0&0\\
.5&0&1&0\\
.5&0&0&1
\end{pmatrix}.
\]

Use `T._menu(.35, V, m=-2.)`, then rotate the nuisance eigenvectors using the twelfth QR matrix generated by `np.random.default_rng(102).standard_normal((3,3))`.

| Quantity | Maximum absolute change |
|---|---:|
| \(\pi\) | \(6.19\times10^{-8}\) |
| \(P\) | \(2.44\times10^{-8}\) |
| \(G(1{:}8)\) | \(3.48\times10^{-9}\) |

The required tolerance is \(10^{-13}\).

The exact Schur remainder is zero. Rotation creates a computed remainder of six machine epsilons, exceeding the four-epsilon cutoff. Taking its square root changes the finite observation experiment.

**Required repair:** Determine conditional support from a consistent rank-revealing factorization before forming the location quantiles.

### P0-06 — Materially indefinite joint covariance can be accepted

**A:619–625, S:20–31.**

Minimal reproduction:

```python
V = np.diag([0., .1, 0., 0.])
V[0, 2:] = V[2:, 0] = 9e-8

A.constraint_atoms(V[None], T._menu(.35)[-1])
```

The minimum eigenvalue is \(-1.2727922061\times10^{-7}\), below the specified rejection threshold of \(-10^{-7}\). The function accepts the covariance and returns normalized atoms.

The nuisance block passes its PSD test. Each individual range-consistency error also passes independently, despite the joint covariance violating the threshold.

**Required repair:** Apply the material-indefiniteness criterion to the complete joint covariance.

### P0-07 — Singular support loses probability mass and breaks the posterior martingale

**A:642–678, 804–837, 879–884.**

Minimal reproduction:

```python
d = np.array([.35, 0., .19, 0.])
data = T._menu(.7, np.outer(d, d), m=-2.6)
data[1][:] = 0.
tab = A.build_tables(8, 8, data, None, [0])
```

Observed results:

| Quantity | Value |
|---|---:|
| Integrated prior admission | 0.973338004803 |
| Total atom weight | 0.973338004803 |
| All four first-draw posterior admissions | 1.0 |
| Posterior martingale error | **0.026661995197** |
| Paid \(G(1)\) | 0.055456950010 |

The finite nuisance nodes miss the entire infeasible stratum. Calibration cannot restore a stratum containing no finite-weight atom.

The requested martingale-shortcut challenge also exposed a direct mismatch. Changing only `m` to `-4.95` gives:

```text
martingale_error     6.251843487348197e-11
shortcut G(1)        0
direct E[L1] - L0    1.300384244729003e-10
```

The discrepancy passes the current `1e-10` eligibility test for the shortcut.

**Required repair:** Preserve both positive-probability strata on singular supports and establish agreement between the calibrated root and the actual transition experiment before applying the shortcut.

### P0-08 — Positive-reward equality can trigger false continuation

**A:1168–1172, 1185–1195.**

The zero-reward subtree guard works. Positive-reward ties remain numerically incorrect.

Use one atom, \(h=H=2\), zero outside value, constant reward \(L=.4\), and

\[
P=(1,1,1,29)/32.
\]

These probabilities sum exactly to one in binary arithmetic. The computed continuation is `0.4000000000000001`.

```text
Expected first-layer stop mask    [True, True, True, True]
Actual first-layer stop mask      [False, False, False, False]
```

The ordinary `build_tables` path also reproduces the defect:

```python
d = T._menu(0., np.zeros((2, 2)), m=-1.71)
d[1][:] = .01
d[2][:] = 0.
tab = T._open(d, 2)
A.stopping_plan(tab, 2).stop_mask[1:5]
```

Result:

```text
[False, False, False, True]
```

A separate log-domain witness with constant reward \(0.72\), uniform transitions and a rival with `log_G(1) = -901.139434` produces four false continuations despite a strictly positive opportunity cost.

**Required repair:** Resolve uncertain continuation comparisons using centered reward increments or higher-precision evaluation. Preserve genuine strict improvements.

### P0-09 — Adding an outside constant changes log-domain stopping

**A:1121–1148.**

Use a two-step experiment with uniform transitions, zero first-step reward, terminal reward \(2^{-59}\), and

\[
F(c)=c\,2^{-58}.
\]

Supply both the linear outside curve and its logarithm to `stopping_values`. Then add \(1/64\) to every outside value.

| Outside curve | Linear decision | Log-domain decision |
|---|---|---|
| Original | Stop | Stop |
| Shifted | Stop | **Continue** |

The increments of the shifted binary linear array remain exactly \(2^{-58}\). Its rounded logarithms become identical and `log_delta` becomes `-inf`.

The native portfolio reconstruction successfully handled the separate hidden-price probes. The explicitly supplied shifted-curve interface violates the requested invariance.

**Required repair:** Preserve recoverable positive marginal prices when the logarithms coincide, including shifted outside curves.

### P0-10 — Paid-root cancellation reverses the selected job

**A:1174–1176, 1240–1249.**

Minimal reproduction using the supplied menu helper:

```python
old = T._menu(0., np.eye(2)*.001, m=-1.71)
old[1][:] = 0.
old[2][:] = .01

new = T._menu(0., np.eye(2)*.001, m=-2.)
new[0][:] = [2., .15]
new[1][:] = .01
new[2][:] = 0.

tab = A.build_tables(1, 1, old, new, [0])
```

| Quantity | Result |
|---|---:|
| Opening static gain | \(1.50125848\times10^{-26}\) |
| Paid static gain | 0 |
| Static allocation | `[1, 0]` |
| Full selected job | **1**, paid |
| FirstSign selected job | **1**, paid |
| Reported adaptive value | \(5.55111512\times10^{-17}\) |
| Both reported LP gaps | 0 |

With one call available, static and adaptive selection must agree. Recomputing \(E[L_1]-L_0\) loses the stable paid gain already calculated in `G`.

I also reproduced a strict root improvement discarded by the 32-epsilon tie band at A:1244. The computed job values were `0.1496033551505363` and `0.1496033551505355`. The implementation selected the lower-valued job.

**Required repair:** Compute root values from stable gains and continuation surpluses, and refine close comparisons before applying deletion-loss tie-breaking.

### P0-11 — FirstSign discards negative branch contributions in log-root selection

**A:1176, 1225–1232, 1245–1249.**

Reuse P0-10 with three changes.

```python
old = T._menu(0., np.eye(2)*.001, m=-1.75)
old[1][:] = .0001
old[2][:] = .01
new[0][:] = [5., .15]
```

The horizon remains one call.

```text
Static log_G       [-812.2063549968199, -inf]
Static allocation  [1, 0]

Full               job 0, log_Q = -812.2063549968199
FirstSign          job 1, log_Q =   -8.0763626431605
FirstSign          Q_value = 0
```

The paid site's four signed conditional net values are approximately:

```text
+0.001127265
-0.000117167
+0.000115933
-0.001126031
```

Their arithmetic mean is numerically zero. Taking `_log(q)` separately converts the negative contributions to `-inf`. The subsequent log average consequently includes only positive branch values.

This contradicts the matched-experiment requirement even when no conditional stopping decision exists.

**Required repair:** Average the signed net values correctly before taking logarithms, or use the common unconditional static gain plus nonnegative branchwise continuation surpluses.

### P0-12 — Extreme objective gaps produce inconsistent static gains and LP bounds

**A:329–338, 398–415, 874–884, 1110–1118, 1248–1266.**

Use a paid incumbent from `T._menu(0., np.eye(2)*.001, m=-2.6)` with zero objective movement. Add two openings with means

```python
[[1.376, .15], [1.377, .15]]
```

and objective variances `[.0001, 0.]`, zero observation noise, \(h=H=1\).

| Opening | Linear `G(1)` | `exp(log_G(1))` |
|---|---:|---:|
| 0 | \(5.70902\times10^{-314}\) | \(5.70902\times10^{-314}\) |
| 1 | \(1.87386\times10^{-312}\) | \(1.31565\times10^{-315}\) |

For opening 1, the linear strip calculation loses the negative Gaussian-CDF term. The resulting gain is inflated by approximately **1,424 times**.

The returned plan then reports:

```text
Q_value     1.873863575334e-312
lp_upper    5.709021802500e-314
LP gap      0
```

The reported upper bound is below the reported selected value. Clipping the gap to zero conceals the contradiction.

**Required repair:** Use the stable tail calculation consistently for linear rewards, static gains, restored portfolio values and LP certificates.

### P0-13 — Complete omission bound can be zero after discarding the best opening

**A:457–504, O:371–382.**

The top-\(H\) aggregation correctly combines prescreen and `_retain` omissions. The marginal upper bound fails on a supported degenerate Gaussian input.

Use the following point mass:

```text
V        zeros((4, 4))
lambda   1
a        0.3
kappa   -0.6
h        0
tau      0
mu      -2.0497098112011014
```

The inclusive admission test returns probability one. `_marginal_upper` returns zero.

For deterministic objectives \(f=(.2,.35)\), this gives:

```text
Exact one-call gain       0.52
Prescreen omission bound  0
```

I then exercised `_openings` with a controlled six-opening pool using this law.

| Quantity | Observed |
|---|---:|
| Best unscreened gain | 0.52000 |
| Best retained gain | 0.49815 |
| Actual loss | **0.02185** |
| Logged omission bound | **0** |

The two equivalent boundary calculations round differently at zero conditional variance.

**Required repair:** Evaluate inclusive point-mass boundaries consistently and use the permitted conservative upper probability of one whenever the numerical boundary is unresolved.

### P0-14 — Calendar validator accepts contradictory delivered episodes

**R:219–233, O:635–649, 655–680.**

I captured valid receipts from both supplied end-to-end smoke tests using `Het-RZDT2`, budget 60, seed 100.

The first sequential episode begins at step 15 and delivers eight draws.

Each of the following independent mutations passed both `validate_accounting` and `validate_v71_record`:

```python
action = row["extra"]["decision_trace"][0]

action["delivered_block"] = 9
```

```python
action["committed_block"] = 9
```

```python
action["draws"][0]["rebuild"] = True
```

The final mutation records a rebuild after the first draw while retaining seven subsequent draws in the same frozen episode.

The optimizer terminates a forced-interruption episode immediately. The validator checks the length of the draw list and one direction of interruption consistency, leaving contradictory trace fields accepted.

**Required repair:** Reconcile both recorded block lengths against the calendar and reject pre-terminal rebuilds inside a delivered episode.

---

## 3. P1 — Non-blocking findings

### P1-01 — The pinned 473-row prefix verification is incomplete

**T:185–223.**

I reran the prefix test with output capture disabled.

```text
Local v7 retained 472 rows. Menu count differences
[('Het-RZDT2', 103, 21, 20)]

1 passed in 9.45s
```

The test verifies that the archived metadata totals 473 rows. It only asserts that the local replay produces 20 menus, allowing the missing row to pass.

The exact 473-row verification requested by Tier-W §9 remains incomplete on this installation.

### P1-02 — Omission-bound summary is not reconciled against decisions

**R:257–267.**

Changing `omission_bound_mean` in both the top-level record and `extra` by the same amount passes validation with all per-decision bounds unchanged.

The selected and global LP means already receive the appropriate independent recomputation. Apply the same treatment to the omission mean.

### P1-03 — Matched unscreened diagnostic remains missing

**O:330–382, 535–542, 734–781.**

The implementation records proposal, retention and positive-support counts, as well as the aggregate omission bound.

I found no matched unscreened-pool evaluation at the pilot, basis-lock and terminal reviews that would establish exact top-set recall or same-history action changes as requested by Tier-W §§8–9.

This limits the ability to diagnose the screening explanation during identification.

## 4. P2 — Advisory

### P2-01 — Seed and source validation belong to the outer validator

`validate_accounting` alone accepts a changed source digest and a confirmation seed. `validate_v71_record` rejects both, as does the complete analysis validation path.

This distinction matters for the requested mutation test. The complete worker validation protects the registered identities. Accounting-only calls provide narrower verification.

## 5. Independently verified correct components

### Anti-cheating and seed isolation

- No benchmark-name-dependent search policy was found in the optimizer, allocation or surrogate implementation.
- Hidden truth is accessed in the post-selection evaluation path.
- No prohibited unpublished precursor references or retired `TwoSite` implementation were found in the nine files.
- `check_seed` correctly accepts the permitted integer types and rejects booleans, floats, strings, arrays, `np.timedelta64`, out-of-range seeds and every confirmation seed from 300 through 319.
- The eight identification variants have the specified individual configuration changes.

### Analytic objectives and targeted constraint counts

Independent numerical probes established:

| Verification | Maximum absolute error |
|---|---:|
| Posterior-mean displacement variance | \(1.11\times10^{-16}\) |
| Explicit deletion versus integrated geometry, 3,440 row-duration comparisons | \(1.11\times10^{-16}\) |
| Four-sign average versus 1B | \(2.22\times10^{-16}\) |
| Signed explicit-deletion comparison | \(2.22\times10^{-16}\) |
| Owen's-\(T\) conditional positive parts, 84 quadrature cases | \(1.33\times10^{-15}\) |

The regular geometry tests covered empty and singleton fronts, endpoints, internal members, duplicate coordinates with distinct identities, dominated rows, zero objective variance, noiseless observations and narrow strips.

Across 180 additional ordinary finite-law rows, including 90 targeted re-splits:

- Raw cutoffs remained ordered and fixed.
- Maximum bin normalization error was \(8.88\times10^{-16}\).
- Maximum posterior martingale error was \(4.61\times10^{-15}\).
- Maximum direct-versus-static gain error was \(1.13\times10^{-15}\).

The singular and extreme-tail exceptions are documented above.

### Centered stopping and LP certificates

The independent solver comparison covered 64 random menus, horizons \(h=1,\ldots,8\), both \(H=h\) and \(H=2h\), 16 FirstSign cases, negative gains, free slack, exhaustive integer portfolios, ordered observation trees and 1,836 independent HiGHS LP solves.

| Check | Result |
|---|---|
| Selected-job and global LP gap maximum error | \(3.27\times10^{-16}\) |
| Zero-reward decisions checked, including terminal masks | 60,256 |
| False continuations on those zero-reward subtrees | **0** |
| Live comparison states correctly continued | 896/896 |
| Archived Microgrid zero-reward prefixes | 56/56 passed |
| Recombining count states at \(h=8\) | 495 |
| Ordered-tree nodes at \(h=8\) | 87,381 |
| Filtration witness | \(0.200000<0.224802<0.235195\) |

The generated-portfolio hidden-price tests at log rewards around \(-730\), \(-800\) and \(-1540\) also passed.

The centered architecture is mathematically appropriate. The remaining failures concern numerical decisions and consistency at the identified boundaries.

### FirstSign execution and opening retention

I instrumented both supplied end-to-end smoke tests.

| Measurement | Full | FirstSign |
|---|---:|---:|
| Decision episodes | 17 | 18 |
| Opening candidates examined | 11,487 | 12,151 |
| Exact surviving openings | 185 | 196 |
| Maximum observed martingale error | \(1.22\times10^{-15}\) | \(1.22\times10^{-15}\) |

Every surviving opening received exact `predict_menu` evaluation before table construction. The protected opening and paid-incumbent identities were retained.

FirstSign exercised all four branches with counts **7, 3, 6, 2**. Raw draw-one innovation signs reproduced the saved branch choices. Subsequent assimilation did not mutate the captured masks.

The following also passed:

- Identical Full and DoubleH menus and static gains on matched prefixes.
- Retention width \(h+2\), independent of outside capacity.
- Exact full-pool prediction in JointScreen.
- RMS rectangle bounds for FirstSign.
- Combined top-\(H\) omission accounting on ordinary inputs.
- Explicit signed recursion under reward scaling and log-only outside rivals.

### Surrogate inference

| Check | Independent result |
|---|---|
| Dense quadratic-form versus linear-time null variance | Maximum error \(3.80\times10^{-19}\) |
| Moment-shrinkage and deployable Gaussian comparison | Passed 6,000 gate comparisons |
| RawTilt isolation | Correct |
| Prequential forecast mutation | No lookahead detected |
| Fixed-cavity Gaussian block score and Fisher, \(b=1,\ldots,8\) | Maximum error \(1.33\times10^{-15}\) |
| Gaussian posterior prefix replacement | Maximum error \(4.44\times10^{-16}\) |
| Site change, episode reset and rebuild reset | Passed |
| Tilted assimilation gradient | Maximum error \(4.70\times10^{-11}\) |
| Kernel derivative versus finite differences | Maximum tested error \(2.2\times10^{-9}\) |
| Affine, nonlinear deterministic and noisy-linear support | Correctly distinguished |
| Selected projected KKT residuals | All below \(10^{-3}\) |

No overlapping Gaussian-block contribution or corrupted tilted update was observed.

The three mandatory P1-E witnesses independently passed.

| Witness | Computed probability | Classification |
|---|---:|---|
| N | 0.750001101148 | Admit |
| D | 0.748138297861 | Reject |
| P | 0.749593253390 | Reject |

Independent high-order integration agreed within \(6.1\times10^{-15}\). The shipped prior admission fixtures, regular covariance ranks 0–4 and additional stiffness extremes also passed. The additional misclassifications in P0-01 through P0-04 establish why those successful fixtures are insufficient for approval.

### Calendar accounting and cluster construction

Balanced inflated and deflated distinct-site counts, inconsistent IDs and coordinates, wrong opening flags, missing scheduled audit information, incorrect release counts and interruption claims lacking a final rebuild were rejected.

The remaining trace inconsistency is P0-14.

The identification builder correctly generated:

- Nine specified cells × eight arms × five development seeds.
- 24 contiguous shards of 15 items.
- Exclusive allowlist `slurm_node001` through `slurm_node006`.
- Four CPUs, 4,096 MB RAM, zero VRAM, staging skipped, automatic retries disabled.
- A one-item canary on `slurm_node001`, using `Microgrid-BESS-24|B300|FH-HetKG|s100`.
- The requested remote working and result directories.

Both identification and development report-generation paths assembled successfully using synthetic in-memory records. No actual HPC results were merged or evaluated.

## 6. Required next step

Repair the blocking numerical and accounting defects before leasing Phase 1. The highest scientific priority is admission classification and preservation of the finite-law martingale, followed by stopping decisions and certificate consistency.

Retain the current eight-arm matrix, frozen benchmarks, development seeds and confirmation isolation. The new counterexamples should become regression tests before repeating the independent audit.

The pooled \(B=800\) runtime target and scientific performance remain unverified in this audit. I did not initiate the larger timing experiments or the identification panel.

---

## Final structured summary

| Field | Result |
|---|---|
| `VERDICT` | **`NEEDS_FIX`** |
| `P0 Count` | **14** |
| `P1 Count` | **3** |
| `P2 Count` | **1** |
| Independent pytest | **93/93 passed** |
| Protected tracked modifications | **0** |
| Frozen dependency verification | **55/55** |
| Identification grid | **360/360 constructed in memory** |
| Slurm shards | **24/24 verified** |
| Phase-1 dispatch | **HOLD** |
| Confirmation seeds executed | **0** |

**Exact P0 list**

1. Gaussian endpoint false admission.
2. Full-tilt endpoint false rejection.
3. Correlated mixed-tilt false rejection.
4. Singular mixed-tilt false admission.
5. Repeated-eigenspace rotation instability.
6. Materially indefinite joint covariance acceptance.
7. Lost atom mass and posterior martingale failure.
8. Positive-reward false continuation.
9. Shifted log-outside invariance failure.
10. Paid-root cancellation and incorrect root selection.
11. FirstSign negative branch loss in log averaging.
12. Inconsistent extreme-tail gains and LP certificates.
13. Invalid prescreen omission bound.
14. Contradictory episode-trace acceptance.

**`V71_SOURCE_SHA256` — independently recomputed and verified**

```text
9256b225bf23a0b9fa264d32ce2e29bf17abbcf9cce8bb9f8ac12d1e7d88b88f
```

This digest identifies the six audited package files, including the test module. It does not constitute approval of the build.

