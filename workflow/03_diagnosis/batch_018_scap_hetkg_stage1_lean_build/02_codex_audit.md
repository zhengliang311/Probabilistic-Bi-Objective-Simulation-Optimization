# Independent Tier-L Forensic Audit — `batch_018`

**Verdict — FAIL · 8 P0 findings · 7 P1 findings · Hold Stage 2**

The fresh-contrast likelihood, compressed Gaussian likelihood, prequential scoring identity and core convex allocation mathematics are sound. The principal failures concern the continuation comparison, experimental isolation, deterministic-channel handling and fidelity to the approved model specification.

All findings below reference the permitted files. I made no edits and launched no experiments or scheduler jobs.

## 1. P0 — Blocking defects

### P0-1. The production solver API exposes evaluator-only information

**Location** — `runner.py:45–59,145–166`, `mean_proposals.py:10–12`  
**Contract** — §15, line 517.

`run_single_experiment()` passes the complete benchmark object into `optimize()`. That same object exposes `reference_front()`, `true_means()`, `is_truly_feasible()` or `evaluate_oos()`.

The restricted `BlackBox` exists only in `test_scap_hetkg.py:502–518`.

I found no actual oracle call in the acquisition or fitting logic. Nevertheless, the production API violates the explicit prohibition on solver access to evaluator-only information.

**Minimal fix** — Pass a restricted problem interface containing only the approved public design, constraint, normalization and simulation operations. Retain the original problem object exclusively in the evaluator.

### P0-2. `NoCrossSiteVar` still transmits discretionary variance information through the event expert

**Location** — `runner.py:73–76,94,98–116`, `variance_event.py:208–235,261–288`  
**Contract** — §13, lines 482–484.

The auxiliary screening archive correctly excludes discretionary pairs. The shared event model creates another transmission path:

\[
T_A^{\mathrm{pair}}
\longrightarrow \hat\sigma_A
\longrightarrow \text{future event feature at }A
\longrightarrow (\hat\beta,L_G,L_T)
\longrightarrow p_B.
\]

I reproduced this with fixed mean predictions, latent standard deviations and identical exceedance indicators. Only the pair spread at site A changed, followed by a singleton revisit.

| Quantity | Pair \( -10\pm0.5 \) | Pair \( -10\pm9 \) |
|---|---:|---:|
| Subsequent standardized margin at A | 10.134234 | 3.248931 |
| Estimated variance at B | 1.000000 | 1.000000 |
| Feasibility score at B | 0.74988205 | 0.75011681 |
| DP eligibility at B | No | Yes |

The reported `cross_site_var_updates` diagnostic misses this pathway because it measures direct variance predictions before the later event update.

**Minimal fix** — Train the shared event coefficients and mixture weights using forecasts constructed from the clean variance history. Preserve local variance corrections for the affected design and retain the common mean conditioning.

### P0-3. `Plan.compare()` can discard the funded incumbent and select an inferior continuation

**Location** — `acquisition_report.py:168–201`  
**Contract** — §7A, lines 248–256.

When the first action is a singleton, the implementation removes another singleton and optimizes its replacement. If the remaining plan contains only pairs, it cancels an entire pair and constructs a new continuation.

Consequently, the object called `original` need not contain the original allocation.

**Reproduced using the existing `tiny_plan()` fixture**, `greedy(11)`, RNG seed 11 and incumbent value 0.15.

| Plan | Integrated KG |
|---|---:|
| Actual funded incumbent `[0,4,5,3,4,5]` | **0.12016245** |
| Reconstructed “original” `[0,2,4,5,3,4,2]` | 0.11437514 |
| Selected alternative `[3,4,5,3,4,2]` | 0.11724501 |

The selected alternative loses approximately **0.00291744** against the actual incumbent on identical normal draws.

The existing test at `test_scap_hetkg.py:456–483` verifies equal reconstructed suffixes but overlooks preservation of the original allocation.

**Minimal fix** — Preserve both original singleton identities or the original pair. Retain the incumbent whenever extracting a legal two-call prefix would require breaking a committed pair.

### P0-4. `Plan.greedy()` violates funded-opening priority

**Location** — `acquisition_report.py:153–157,269–277`  
**Contract** — §6A, line 220.

```python
if first < m and fresh:
```

This condition allows a paid-site pair to execute ahead of an already funded opening.

I reproduced `greedy(3) → [3, 0]` using two sites with

\[
f=((0,.98),(.5,0)),\quad
g=(-10,0),\quad M=10^{-6}I,\quad L=.5I,
\]

unit observation noise, tangent \(\Phi^{-1}(.95)/2\), and only site 1 previously paid.

Action 3 is a paid-site pair. Action 0 is a funded opening.

**Minimal fix**

```python
first = max(fresh or plan, key=initial.__getitem__)
```

Apply the integrated KG comparison subsequently at its prescribed epochs.

### P0-5. Deterministic-channel identification is incorrect

**Location** — `mean_proposals.py:35–38,109,178–181`, `variance_event.py:187–196,208–235`  
**Contract** — §§2, 14, particularly line 494.

There are two complementary failures.

- **ZeroRep on ED.** With no replication blocks, the deterministic flag never becomes true. The known deterministic staffing cost receives the common unit-variance prior and is smoothed even at visited designs.
- **Stochastic outputs with repeated zeros.** Four constant blocks trigger deterministic classification. Later contradictory singleton observations cannot revoke that classification.

In a six-triplicate fixture followed by a differing singleton, I obtained

\[
S_i=0.75,\qquad k_i=2,\qquad T_i=0,
\]

yet the channel remained deterministic, with zero predictive standard deviation and zero variance quadrature nodes throughout the archive.

**Minimal fix** — Represent known deterministic outputs explicitly through public problem metadata. For inferred deterministic channels, revoke the classification upon positive all-site SSE without granting additional fresh contrast degrees of freedom.

### P0-6. Production nomination omits the current nuisance span

**Location** — `variance_event.py:21–33,198–201`  
**Contract** — §3, lines 105–111.

`nominate()` implements the correct information-weighted projection, but the production caller never supplies `Z`. Every refresh therefore projects only the intercept, including after accepted variance splits.

I reproduced this on the five-dimensional binary cube with a previously fitted split on coordinate 0 and paired contrasts

\[
T(x)=\exp\{(x-.5)^\top(3,.5,.4,.3,.2)\}.
\]

| Nomination | Selected axes |
|---|---|
| Production implementation | `[0,1,2,3]` |
| Current leaf span projected out | `[1,2,3,4]` |

An already fitted direction displaces an unexplained variance direction.

The test at `test_scap_hetkg.py:143–156` supplies `Z` manually and consequently misses this integration defect.

**Minimal fix** — Pass the current variance design on the appropriate screening archive into the nuisance projection. Maintain incumbents separately from replacement nominations.

### P0-7. Routes B and C implement a different smooth variance dictionary

**Location** — `variance_event.py:117–146`  
**Contract** — §2, lines 77–79.

The approved smooth challenger specifies linear features and a low-rank Matérn approximation. The implementation uses

```python
np.exp(-2 * cdist(x, ANCHORS[:, :x.shape[1]], "sqeuclidean"))
```

These are squared-exponential radial basis functions. They produce a different regularized variance model, including different extrapolation and smoothness behavior.

The contrast objective itself remains correct.

**Minimal fix** — Implement the approved finite-rank Matérn features using the existing anchors, or explicitly approve the squared-exponential substitution before freezing the comparison.

### P0-8. Oracle dominance pruning conceals returned-design GD errors

**Location** — `runner.py:168–177`  
**Contract** — §12A, line 457.

The evaluator computes both distance metrics using the true nondominated subset `nd`.

The contract supplies an exact counterexample. Suppose the returned feasible objective vectors are

\[
\{(0,0),(0,.5)\},
\]

with reference front \(\{(0,0)\}\).

- Returned-design GD is \(0.25\).
- GD after oracle dominance pruning is \(0\).

Thus a genuine recommendation error disappears during evaluation.

**Minimal fix** — Compute returned-design GD on the complete feasible report `f`. Keep nondominated filtering for HV and separately identify any front-only distance metrics.

## 2. P1 — Substantive numerical and modeling weaknesses

| ID | Location | Verified impact and minimal fix |
|---|---|---|
| **P1-1** | `mean_proposals.py:122–148` | **Unstable precision bordering.** A clustered deterministic five-dimensional fixture produced a negative Schur complement and negative LODO variance. Rebuild the factorization when the border is numerically unreliable. |
| **P1-2** | `variance_event.py:11–12,98–100,224–245` | **Insufficient tail quadrature accuracy.** Seven Hermite nodes can reverse feasibility eligibility. Increase integration accuracy near steep feasibility transitions and use an independent high-order reference. |
| **P1-3** | `acquisition_report.py:198–201` | **Unresolved KG comparisons.** The `1e-12` tolerance addresses floating-point ties only. Use paired scenario differences and retain the incumbent when the comparison is statistically unresolved. |
| **P1-4** | `acquisition_report.py:78–84,257–263` | **NoCrossSiteVar changes the current joint discovery model.** Diagonalizing \(L\) before generating feasibility labels changes \(D_{\rm miss}\) before purchasing any pair. Preserve the current joint discovery distribution and isolate the future variance-update restriction. |
| **P1-5** | `mean_proposals.py:66,85–92,163–169,229–232` | **Profile-level blindness.** Dropping the constant cosine mode makes trend screening invariant to a uniform staffing-profile shift. Include the profile mean or constant cosine mode in the fixed dictionary. |
| **P1-6** | `acquisition_report.py:252–254` | **ObjOnlyKG is unit-dependent.** Taking the maximum of raw objective KGs makes the selected action sensitive to measurement units. Normalize each objective KG by its corresponding reference scale. |
| **P1-7** | `runner.py:67–72`, `acquisition_report.py:239–245` | **FixedStage timing is confounded.** Mandatory pairs consume the final 10% window, and candidate selection also changes. Reserve discretionary repeat calls separately and retain matched acquisition machinery if estimating the effect of deferral. |

### Numerical evidence for P1-1

I compared cached precision matrices with fresh inversions across new sites, revisits, variance changes and deterministic-status transitions.

| Fixture | Maximum relative entrywise precision discrepancy |
|---|---:|
| Regular \(d=20\) | \(5.7\times10^{-15}\) |
| Regular \(d=50\) | \(1.5\times10^{-14}\) |
| Clustered deterministic \(d=5\) | Lost positive definiteness |

For the clustered fixture, I used the normal initialization schedule with seed 100, deterministic output \(y=\sum_j u_j\), followed by three adjacent sites \((0,\ldots,0),(1,0,\ldots,0),(2,0,\ldots,0)\) on a 0–100 lattice.

At call 33:

- Cached Schur complement \(=-7.09812\times10^{-9}\).
- Fresh-solve Schur complement \(=+5.88969\times10^{-10}\).
- Minimum cached precision diagonal \(=-4.31102\times10^8\).

The algebraic rank-one and bordering formulas are correct. Explicit inverse accumulation is the numerical weakness. Changes in `v` or deterministic status do trigger the appropriate rebuild logic.

### Numerical evidence for P1-2

Independent adaptive integration gave the following Gaussian feasibility probabilities.

| Variance model | Implemented \(p_G\) | Reference \(p_G\) |
|---|---:|---:|
| B, log-scale SD 1.04114 | 0.744619 | **0.825663** |
| C, log-scale SD 0.81619 | 0.745343 | **0.798529** |
| A, \(IG(2,1)\) | 0.749150 | **0.750023** |

All three examples cross the 0.75 eligibility boundary.

The B/C fixture used six triplicates with \(k_b=T_b=2\), four selected coordinates, unit root scale, and a query at the upper corner. The respective margins were 2.70 and 2.34 with latent SD 0.2. The IG fixture used margin 1.68 and latent SD 0.05.

`ig_nodes()` uses the correct inverse-gamma quantile transformation. Finite-order integration accuracy is the concern.

### Additional quantified impacts

- **KG uncertainty.** On `tiny_plan().greedy(2)` with RNG seed 11, the comparison switches to a pair for an estimated advantage of 0.016574 with paired standard error 0.015812.
- **ObjOnlyKG.** A two-objective fixture switches selected sites when the second objective is expressed in units twice as large, with its covariance and noise scaled consistently.
- **FixedStage.** The nominal final 10% window leaves respectively 28, 48 and 76 discretionary repeat calls at budgets 300, 500 and 800 after mandatory discovery.

## 3. Mathematics and integrity checks that passed

| Audit item | Finding |
|---|---|
| Fresh-block accounting | **Correct.** Revisited singletons contribute zero fresh df. Pairs and triplicates contribute exactly 1 and 2. Within-block SSE remains separate from pooled site SSE. |
| Contrast likelihood | **Correct.** Value, gradient and Hessian match §2, including the \(\kappa=2\) cell penalty and unit smooth ridge. |
| Route C centering | **Correct.** Contrast-weighted cell centering and pivoted QR remove unsupported smooth directions. |
| Compressed Gaussian likelihood | **Correct.** Includes the count-dependent \(\log n_i\) contribution. |
| Orthogonality and LODO | **Correct algebraically.** Reference whitening, projected residual kernel, \(a_i/P_{ii}\), \(1/P_{ii}\) and latent subtraction are consistent. |
| `score_info()` | **Correct.** Both score and Fisher information match the compressed model. |
| Tail semantics | **Correct.** Predictive exceedance and posterior feasibility are separated, including threshold equality and zero-scale handling. |
| Multi-draw prequential scoring | **Correct.** `rows[0]` and `forecasts[0]` are computed before simulation and remain frozen throughout the committed block. |
| Hoeffding guard | **Correct.** Arrival masses, prefix spending and inclusive/strict inequalities match §11. |
| `Plan.value()` and `gradient()` | **Correct.** Mean information, contrast information, discovery loss and subgradient scaling agree with §6A. |
| Risk coefficient and margin sign | **Correct.** \(1/(4\beta)=1\) at \(\beta=.25\). The feasibility sign is correct; the risk weight is even in \(z\). |
| `discovery()` | **Correct within the supported slate.** At most 32 sites are supplied, so the signed 64-bit mask cannot overflow in this policy. |
| `Plan.kg()` | **Correct conditional integration for a supplied plan.** Uses posterior-mean covariance reduction and reoptimizes the DP in every scenario. |
| `objective_kg()` | **Correct scalar minimization KG.** The lower-envelope integration has the proper sign. |
| Confirmation-seed exclusion | **Correct.** Both public entry points check the development allowlist before problem lookup. All 300–319 values were rejected by the isolated guard, including explicitly expanded caller allowlists. |

In particular, the multi-draw mixture identity remains valid because the expert forecasts are frozen while their mixture weights update after each draw:

\[
L_{\mathrm{mix}}
=
-\log\left(\frac{e^{-L_G}+e^{-L_T}}{2}\right)
\leq \min(L_G,L_T)+\log 2.
\]

I found no same-response leakage in that calculation.

## 4. High-dimensional mean model and ablation interpretation

The mean residual kernel is isotropic, with length scales proportional to \(\sqrt d\). The implementation also includes a whitened linear/quadratic trend, so describing the entire mean estimator as an isotropic GP would be inaccurate.

**The available evidence does not establish that isotropy caused the cited HD-Nonlin-20 CVR of 22.2%.** Sparse nonlinear mean misspecification is plausible, particularly because proposal screening relies on the trend alone. Establishing causality requires matched prediction evidence unavailable within the permitted files.

For the ablations:

- **Hom** correctly suppresses shared heteroscedastic structure while retaining the common site safeguard.
- **Raw** removes the compressed mean trend and switches to full GP screening. It retains variance-axis nomination. Its comparison consequently combines changes in mean representation and screening.
- **ZeroRep** correctly disables fresh replication, subject to P0-5.
- **FixedStage** enforces its calendar-based opening/repeat separation, subject to P1-7.
- **ObjOnlyKG** implements valid scalar objective KG, subject to P1-6.
- **NoCrossSiteVar** correctly excludes discretionary contrasts from shared variance fitting and auxiliary score nomination, and suppresses off-diagonal planning variance updates. P0-2 and P1-4 prevent a clean causal interpretation.

## 5. Verification scope

- Inspected all eight authorized files.
- Executed **27 isolated fixture cases successfully** with warnings treated as errors, including 10 using an in-memory synthetic box substitute.
- Independently reproduced the allocation reversal, negative precision update, event-mediated propagation, incorrect deterministic classification and quadrature discrepancies.
- Verified that tracked `coverage_dp.py` has zero Git diff against `5532159`, which is also the current HEAD.
- The complete pytest invocation was withheld because its collection and execution import benchmark and engineering modules outside the permitted inspection list. Full-suite runtime and N=800 acceptance therefore remain unverified.
- Repository-wide historical immutability of the remaining frozen directories cannot be certified from the eight-file scope. No files were modified during this audit.

## Final decision

**FAIL — Stage 2 should remain on hold.**

The most consequential corrections are the incumbent-preserving continuation comparison, isolation of discretionary variance propagation, deterministic-channel handling and solver–evaluator separation. These affect the validity of the central scientific comparison even if the current implementation subsequently achieves strong empirical performance.