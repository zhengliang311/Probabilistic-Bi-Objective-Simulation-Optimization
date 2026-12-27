# Independent Read-Only Forensic Audit — FH-HetKG v7

**Verdict: FAIL**

Four blocking findings remain. The most consequential are an execution-versus-planning partition mismatch and an admission integration error that changes eligibility on an actual fitted development state.

| Classification | Count |
|---|---:|
| P0 — Blocking | **4** |
| P1 — Important non-blocking | **3** |
| P2 — Minor | **2** |

## 1. Audit scope and execution

I inspected all nine Python files across the two requested directories, examined the Round-9 mathematical specifications and verification witnesses, executed the entire test suite, and ran independent in-memory numerical and accounting probes.

| Item | Verified result |
|---|---|
| Repository HEAD | `5865618b7cfdc79cda472fe8cc6243f77a5500f4` |
| v7 source SHA-256 | `304c77a459a266c7b5ad7b3c352a55681c2ecbe238444c82b81524412c6b2647` |
| Python | 3.13.12 |
| NumPy / SciPy | 2.4.3 / 1.17.1 |
| pytest 9.0.3, Haswell OpenBLAS | **40 passed, 0 warnings, 58.90 s**, exit 0 |
| pytest 9.0.3, Sandybridge OpenBLAS | **40 passed, 0 warnings, 36.69 s**, exit 0 |
| Repository writes | **None** |
| Server operations | **None** |
| Confirmation-seed simulations | **None** |

Bytecode generation and pytest's cache provider were disabled. All adversarial probes used in-memory Python execution.

---

# 2. P0 — Blocking findings

## P0-A — Objective partition probabilities disagree with execution

**Round-9 P0-01 remains open.**

**Source:** [allocation_v7.py](s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py), lines 138–148, 187–205, 640–652 and 806–813.

### Root cause

Planning computes objective improvement through

```python
improve = _improvement(x, y, front, pos)
```

This evaluates the full front and adds the rectangle uncovered by deleting the incumbent.

Execution constructs the explicitly reduced front and evaluates

```python
area = _improvement(x, y2, self.front)
return 1 if area > self.split else 2
```

The two algebraically equivalent calculations have different floating-point evaluation orders. Raw-unit conversion can introduce additional rounding.

Because the planning experiment uses a finite quadrature distribution and selects its median from those nodes, a cutoff tie carries **positive probability mass**.

### Independent numerical witness

I constructed a singleton incumbent with

- \(f=(0.7,0.7)\)
- Objective variances and observation noise variances both \((0.01,0.01)\)
- Physical reference \((1.2,1.5)\)
- Constraint location \(-2\), location variance \(0.05\), scale variance \(0.3\)
- \(h=8,\ H=16\)

For the normalized objective observation

\[
(0.6353385078128937,\;0.782237382246932),
\]

the results were

| Quantity | Value |
|---|---:|
| Frozen split | 0.07940964113240423 |
| Planning improvement | 0.07940964113240423 |
| Execution improvement | 0.07940964113240424 |
| Planning bin | **2** |
| Execution bin | **1** |

Replaying every objective quadrature node through `PartitionSpec.bin` produced

\[
P_{1,\mathrm{planned}}=0.4680952889055572,
\]

\[
P_{1,\mathrm{executed}}=0.5264832920064123.
\]

**Absolute probability discrepancy: 0.0583880031.**

The discrepancy also occurs with a unit reference.

### Reproduction on actual selected optimizer jobs

Independent instrumentation found the same defect on selected development jobs.

| Het-RZDT2, B=60, seed 100 | Stored \(P_1\) | Replayed \(P_1\) | Absolute error |
|---|---:|---:|---:|
| Path A, step 46, `[80,0,0,0,1]` | 0.4825746031 | 0.4955118298 | 0.0129372267 |
| Path B, step 37, `[27,0,0,0,0]` | 0.4588374851 | 0.4877547611 | 0.0289172759 |

Repricing those frozen splits changed the corresponding decision values.

| Controller | Original Q | Repriced Q |
|---|---:|---:|
| Path A | 0.0017357691 | 0.0017365230 |
| Path B | 0.0079772138 | 0.0079752921 |

The selected jobs remained unchanged in these two examples. The claimed common partition identity nevertheless fails.

**Required correction:** Price the finite objective observation nodes with the identical raw-unit classification arithmetic used during execution, including incumbent deletion and cutoff equality.

---

## P0-B — Admission integration still crosses the 0.75 eligibility threshold incorrectly

**Round-9 P1-02 fails the required accuracy and changes a core decision.**

**Source:** [surrogate_v7.py](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py), lines 1062–1175 and 1543–1556.

The tilted admission calculation uses three quadrature nodes per tilt coordinate and ten location nodes. These fixed orders fail on supported posterior distributions.

### Positive-definite counterexample

Consider

\[
\mu=-1.8,\quad h=a=\kappa=\tau=0,\quad
\lambda=1,\quad \alpha=0.05,
\]

\[
V=\operatorname{diag}(0.01,0.01,0.25,0.04).
\]

I independently conditioned on \(h,\kappa\), integrated the remaining Gaussian location-offset pair analytically, and evaluated the resulting two-dimensional integral using nested `scipy.integrate.quad`.

| Calculation | Admission probability | Eligible |
|---|---:|---|
| v7 `_admission` | **0.754014285349** | Yes |
| Independent integration | **0.619699688627** | No |

Absolute error is **0.134314596723**. The independent quadrature's reported numerical error was \(1.74\times10^{-13}\).

The covariance is positive definite with minimum eigenvalue 0.01.

### Actual fitted development-state counterexample

I intercepted the pre-observation states of `FH-HetKG-AlwaysTilt` on Het-RZDT2, budget 60, seed 100.

One fitted state had

\[
(\mu,h,a,\kappa)=
(-4.23062333,\;1.19656312,\;0.48236091,\;-0.46793455),
\]

with standardized threshold \(0.6521308740\).

| Calculation | Admission probability |
|---|---:|
| v7 | **0.751734252065** |
| Independent 32-node integration | 0.740728561916 |
| Independent 64-node integration | 0.740728561916 |
| Independent 100-node integration | 0.740728561916 |
| Nested adaptive quadrature | **0.740728561916** |

This is an erroneous admission on a fitted state. Its covariance minimum eigenvalue was approximately 0.05188.

Four threshold disagreements occurred among 128 inspected near-threshold state evaluations in this diagnostic run. These observations are correlated and do not constitute a population error-rate estimate.

### Additional adversarial cases

| Case | v7 | Independent reference | Absolute error |
|---|---:|---:|---:|
| Uncertain offset, \(\lambda=0.5\) | 0.7931356092 | 0.6959950470 | 0.0971405622 |
| Uncertain offset, \(\lambda=1\) | 0.7931347499 | 0.6196041182 | 0.1735306317 |
| Correlated offset-location, \(\lambda=1\) | 0.8211423550 | 0.7027485366 | 0.1183938184 |
| Gaussian, \(\rho=0.95\) | 0.6322141010 | 0.6284468455 | 0.0037672555 |
| Gaussian, \(\rho=-0.95\) | 0.8136726455 | 0.8137219916 | 0.0000493461 |
| Rank-deficient Gaussian, \(\rho=-1\) | 0.9022962929 | 0.8364986638 | 0.0657976291 |

Rare-tail integration also retains finite logarithms while losing accuracy. At \(\mu=4,\ v=0.01,\ v_h=0.5\), the calculated log probability was \(-874.365919\), compared with independently scaled quadrature at \(-873.326009\).

**Required correction:** Resolve the remaining uncertain tilt and correlated Gaussian integrals with adequate conditional integration and numerical refinement around the admission boundary. Add the fitted-state counterexample to the numerical tests.

---

## P0-C — Accounting validation accepts impossible interrupted episodes

**Execution accounting passed the interruption probes. Record validation remains incomplete.**

**Source:** [runner_v7.py](s_hetmoo_2026/s_hetmoo_v7/runner_v7.py), lines 134–168, and [analyze_v7_dev_on_hpc.py](s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/analyze_v7_dev_on_hpc.py), lines 36–84.

The problematic condition is

```python
or (not interrupted and
    (len(suffix) != p or p + sum(suffix) != b))
```

An interruption disables reconciliation between the suffix and the number of delivered observations.

### Concrete counterexample

A valid, forcibly interrupted two-site episode produced

| Field | Recorded value |
|---|---|
| Probes | 2 |
| Reserved | 16 |
| Committed | 4 |
| Delivered | 4 |
| Released | 12 |
| Bins | `[1,1,1,1]` |
| Planned suffix | `[7,7]` |
| Rebuild interruption | `True` |

I independently modified the in-memory record and passed it through the actual analyzer's `_validate_row`.

| Mutation | Analyzer result |
|---|---|
| Original interrupted record | Accepted correctly |
| Replace suffix with `[]` | **Incorrectly accepted** |
| Replace suffix with `[0,0]` | **Incorrectly accepted** |
| `n_replications=-1`, `n_unique_designs=61` | **Incorrectly accepted** |
| `total_physical_evals=0` | **Incorrectly accepted** |
| `n_audit_repeats=65` with two audits | **Incorrectly accepted** |
| `n_seq_rep=65` for budget 60 | **Incorrectly accepted** |
| Remove a delivered bin | Rejected correctly |
| Increase released capacity by one | Rejected correctly |
| Violate fractional LP bound | Rejected correctly |
| Change source SHA-256 | Rejected correctly |

Four paid observations cannot arise from two probes followed by an empty continuation.

The analyzer presently accepts such a record into its valid-result population.

**Required correction:** Reconcile interrupted episodes according to their interruption point.

- An interruption during the probe stage retains an empty suffix.
- An interruption during continuation requires a complete planned suffix satisfying \(b\le p+\sum_i k_i\le r\).
- Reconcile sequential, replication, audit and physical-evaluation counts with the existing budget information.

---

## P0-D — NumPy duration objects bypass the non-integer seed guard

**Source:** [optimizer_v7.py:357](s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L357) and [runner_v7.py:50](s_hetmoo_2026/s_hetmoo_v7/runner_v7.py#L50).

Both implementations accept `np.integer`. NumPy also classifies a `timedelta64` scalar as an integer subtype.

The independent probe used

```python
seed = np.timedelta64(100, "ns")
```

Observed behavior:

| Check | Result |
|---|---|
| `isinstance(seed, np.integer)` | `True` |
| `int(seed)` | `100` |
| NumPy dtype kind | `m` |
| Optimizer reached `SeedSequence` | **Yes** |
| Runner reached problem construction | **Yes** |
| `shard_binding` accepted seed | **Yes** |
| Actual runner execution | **16 evaluations** |
| Recorded seed | `100` |

Both the generated `SeedSequence` state and the resulting RNG stream matched integer seed 100.

This violates the explicitly requested rejection of non-integer inputs at the public Python interfaces. No confirmation seed became accessible through this witness.

**Required correction:** Accept Python integers excluding booleans, and NumPy scalar integers whose dtype kind is `i` or `u`.

---

# 3. P1 — Important non-blocking findings

## P1-A — Online repeated scale information differs from the exact Gaussian block identity

**Source:** [surrogate_v7.py:445–447](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L445) and [lines 973–985](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L973).

The analytic helper correctly implements

\[
J_{hh}(b)=\frac12T'(h)^2
\left[b-1+(1+bv/\sigma^2)^{-2}\right].
\]

Its maximum discrepancy against independently constructed dense covariance traces was \(4.45\times10^{-15}\).

However, production `assimilate` accumulates marginal one-draw information at successively updated location variances.

I constructed a real `State` with \(h=0,\ v=4\sigma^2\) and selected observations keeping the scale parameter constant to approximately \(2\times10^{-16}\).

| Draws | Accumulated online precision gain | Exact block Fisher |
|---:|---:|---:|
| 1 | 0.01999596 | 0.01999596 |
| 2 | 0.17428578 | 0.50607061 |
| 8 | **2.14410029** | **3.49975215** |

The analytic regression test passes. Exact recovery of the eight-draw block information by the online filter has not been established.

The finite count experiment separately updates its scale-containing atoms. This finding concerns the continuous online filter and the scope of its exactness claim.

## P1-B — Steep-tilt Fisher integration can produce an invalid Schur remainder

**Source:** [surrogate_v7.py:498–522](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L498) and [lines 964–1002](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L964).

For a Gaussian latent location with variance \(v\), the information in an observation about the location mean cannot exceed \(1/v\). The computed marginal Fisher occasionally violates this inequality.

With \(\tau=0,\alpha=0.05,\lambda=1\):

| \((m,v,h,a,\kappa)\) | \(1-vI_{\mu\mu}\) | Update |
|---|---:|---|
| `(-2,4,-13,-1,4)` | \(-2.3218\times10^{-7}\) | Rejected |
| `(-1,1,-11,-1,-2)` | \(-5.5947\times10^{-5}\) | Rejected |
| `(-1.6,4,0,0,2)` | 0.16315017 | Accepted |
| `(-1.6,10⁶,0,0,3)` | \(9.9968\times10^{-7}\) | Accepted |

**Atomic rollback is correct.** Both rejected updates preserved all eight inspected arrays exactly, including the location coefficients, slope, cross terms, precision, natural parameters, Cholesky factor and nuisance posterior. Each recorded one inference exception and requested a rebuild.

For valid positive remainders, independent dense Schur reconstruction over successive observations agreed within \(4.45\times10^{-16}\).

The remaining issue is quadrature accuracy under steep tilts.

## P1-C — Degenerate tilted constraint atoms can receive incorrect feasibility labels

**Source:** [allocation_v7.py:509–546](s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py#L509).

For

\[
\mu=-2.1,\quad h=\tau=a=\kappa=0,\quad
\lambda=1,\quad V=\operatorname{diag}(0,0,.05,.04),
\]

the missing-stratum fallback produced 24 atoms.

All their individually recomputed event probabilities were between 0.005771 and 0.046734, below \(\alpha=0.05\).

Nevertheless, the stored feasibility labels assigned **\(1/36\) of total mass to infeasibility**.

The fallback attempts to recover the missing tail through scale truncation even when scale variance is zero and the remaining uncertainty comes from tilt coefficients.

This is a degenerate-input defect. I did not observe an exactly zero location-and-scale covariance in a fitted pilot state.

---

# 4. P2 — Minor findings

## P2-A — `_choose_lambda` contains an explicit small-value truncation

**Source:** [surrogate_v7.py:1296–1306](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1296).

The implemented selector snaps coefficients at or below \(10^{-6}\) to zero and treats denominators at or below \(10^{-12}\) as uninformative.

| Numerator | Denominator | Exact clipped ratio | Implemented |
|---:|---:|---:|---:|
| 0.35 | 1 | 0.35 | 0.35 |
| \(10^{-7}\) | 1 | \(10^{-7}\) | 0 |
| \(4\times10^{-13}\) | \(8\times10^{-13}\) | 0.5 | 0 |

The small-coefficient truncation is explicitly covered by the existing test suite. The roadmap's exact least-squares formula should acknowledge this numerical convention.

## P2-B — Extremely unequal log gains can still produce a continuation tie at H=16

The requested singleton regression at \(H=8\) passes completely.

Extending the same witness to \(H=16\) reveals a smaller residual precision issue. The incumbent's remaining positive continuation has log value approximately \(-934.3634\), while the complementary rival has log value \(-793.8731\).

The relative incremental value is approximately \(9.68\times10^{-62}\).

Floating-point `logaddexp` rounds their sum to the larger term. Path A stops the incumbent after one ordinary observation, and Path B selects a zero suffix, despite sufficient capacity for the additional positive continuation.

The original rival survives, and the aggregate reported value is unaffected at machine precision. This is a minor residual ordering limitation.

---

# 5. Mandatory checklist — Independent verification

## 5.1 Protected directory isolation — PASS

Executed `git diff --name-only HEAD -- ...` against all 14 specified directories.

| Protected group | Directories | Tracked changes |
|---|---:|---:|
| `benchmarks`, `engineering_cases`, `baselines`, `phase0_tan_errata`, `data` | 5 | 0 |
| `s_hetmoo_v2` through `s_hetmoo_v6` | 5 | 0 |
| Original, v4, v5 and v6 cluster development directories | 4 | 0 |
| **Total** | **14** | **0** |

All directories exist. Git exited 0 with exactly zero changed paths.

Three pre-existing untracked source bundles were visible in the original, v4 and v5 cluster directories. They were untouched.

## 5.2 Seed isolation — PARTIAL

Both modules declare `DEV_SEEDS = range(100, 105)`.

Independent instrumentation replaced RNG initialization and problem construction with failure sentinels.

| Input category | Optimizer | Runner |
|---|---|---|
| Python booleans | Rejected | Rejected |
| NumPy boolean | Rejected | Rejected |
| Float, NumPy float, string, `None`, array | Rejected | Rejected |
| 99 and 105 | Rejected | Rejected |
| Every integer 300–319 | Rejected | Rejected |
| Integers 100–104 | Accepted | Accepted |
| NumPy signed/unsigned integer 100–104 | Accepted | Accepted |
| NumPy duration 100 ns | **Accepted incorrectly** | **Accepted incorrectly** |

All 30 ordinary invalid inputs were rejected with zero calls to the instrumented RNG or problem-construction functions.

P0-D prevents unconditional seed-guard certification.

## 5.3 Anti-cheating and physical-reference purity — PASS

Direct source inspection established the following.

| Requirement | Result |
|---|---|
| Padded-HV acquisition rewards | Zero |
| Benchmark-name branching in the three core modules | Zero |
| Explicit island or region labels in those modules | Zero |
| Hidden analytical objective formulas | Zero |
| Unpublished Tan precursor citations in v7 sources | Zero |
| Monotone \(Z=\Phi^{-1}(1-F_-(Y))\) continuation shortcut | Zero |
| Strict physical-reference eligibility | Verified |
| Hidden truth and OOS access confined to evaluation | Verified |

`optimizer_v7.py:411–417` records generic first-coordinate levels. The benchmark-specific interpretation occurs after optimizer completion in `runner_v7.py:219–224`.

Independent physical-area probes returned zero improvement for every tested point on or outside the reference boundary. The inherited evaluation helpers also enforce strict physical-box filtering.

### Deterministic-objective mode — PASS

[optimizer_v7.py:384–387](s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L384) enables deterministic detection for the two objectives. [ConstraintModel](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1533) explicitly disables it.

Independent probes established:

| Condition | Observed behavior |
|---|---|
| All singleton observations, SSE zero | Noisy GP |
| Positive duplicate degrees of freedom, exact zero SSE | Deterministic GP |
| Paid-site interpolation error | Exactly zero |
| Paid-site observation and epistemic variance | Exactly zero |
| Unobserved-site epistemic variance | Positive |
| Later \(10^{-9}\) contrast | Immediate rebuild requested |
| Refit with SSE \(6.67\times10^{-19}\) | Noisy GP restored |
| Constraint with positive degrees of freedom and zero SSE | Noisy model retained |

A separate end-to-end contrast injection triggered the actual deterministic-to-noisy transition during a two-site episode. It rebuilt correctly and completed all 60 evaluations.

## 5.4 Common finite experiment and portfolio mathematics — PARTIAL

### Frozen-kernel calculations

The internal count-state dynamic programs agree with independent enumeration.

| Independent verification | Maximum absolute error | Result |
|---|---:|---|
| Forced-duration tower identities | \(1.50\times10^{-15}\) | PASS |
| Conditional-curve reconstruction | \(8.26\times10^{-16}\) | PASS |
| Path A vs full ordered tree | \(6.94\times10^{-18}\) | PASS |
| Path B branch values vs exhaustive enumeration | \(1.39\times10^{-17}\) | PASS |
| Path B expected Q | \(5.56\times10^{-17}\) | PASS |
| Path B LP vs independent linear programming | \(3.06\times10^{-16}\) | PASS |

The independent probes covered \(h=8\), horizons 8, 12 and 16, and tilt weights 0, 0.35 and 1.

The count grid contains exactly 165 states and represents 9,841 ordered tree nodes.

For Path A, the sup-norm LP inequality held. One nonzero example gave

\[
1.329\times10^{-7}
\le
7.001\times10^{-6}.
\]

For Path B, all 198 independently enumerated single-site and paired-probe outcome branches satisfied the residual integer optimum and one-fractional-job LP bound.

### Execution partition equivalence

| Partition | Independent result |
|---|---|
| `constraint` | Maximum discrepancy \(6.67\times10^{-16}\) |
| `entry` | Maximum discrepancy \(1.34\times10^{-15}\) |
| `objective` | **FAIL — P0-A** |

Constraint and entry checks covered non-unit objective references, nonzero constraint offsets, non-unit standardization, ordinary and joint entry refinements, threshold equality, and strictly interior objective corners.

The frozen-kernel recursions are mathematically correct on their supplied tables. P0-A prevents certification that execution delivers the identical finite experiment.

## 5.5 Zero-tilt marginal limit and compressed likelihood — PASS with P1 qualifications

Independent probes used 48 fixtures and included observations exactly at the event threshold.

| Test | Maximum discrepancy |
|---|---:|
| Gaussian marginal score vs \(\lambda=0,10^{-14}\) | \(1.93\times10^{-14}\) |
| Gaussian marginal Fisher vs \(\lambda=0,10^{-14}\) | \(6.17\times10^{-15}\) |
| Marginal score vs finite differences at \(\lambda=0.35\) | \(5.20\times10^{-11}\) |
| Gaussian block helper vs dense trace | \(4.45\times10^{-15}\) |

Compressed sufficient-statistic likelihood was independently compared with the sum of individual observation log densities.

| \(\lambda\) | Maximum absolute log-likelihood error |
|---:|---:|
| 0 | \(7.11\times10^{-15}\) |
| 0.35 | \(1.43\times10^{-14}\) |
| 1 | \(1.43\times10^{-14}\) |

The normalized likelihood and zero-tilt marginal limit pass. P1-A and P1-B describe the remaining online-information and quadrature limitations.

## 5.6 Original admission witnesses — PASS

I independently reconstructed the states specified in `v7_proj.py` and `FH_HetKG_v7_Site_Checks.py`, including the delivered post-observation states.

| Witness | v7 probability | Independent quadrature |
|---|---:|---:|
| `v7_proj`, \((-1.65,10^{-6},0.5)\) | 0.503580884576 | 0.503580884576 |
| Site 1, before observation | 0.589640189139 | 0.589640189139 |
| Site 1, after \(y=-3.8\) | 0.243130138529 | 0.243130138529 |
| Site 2, before observation | 0.733463534847 | 0.733463534847 |
| Site 2, after \(y=-4.1\) | 0.399969961217 | 0.399969961217 |
| Reciprocal narrow-scale witness | 0.785969893220 | 0.785969893220 |

All original witnesses satisfy the requested \(10^{-6}\) tolerance.

Additional checks passed for Gaussian \(v=0\), \(v_h=0\), simultaneous point masses, fixed tilted parameters with positive and negative critical boundaries, and narrow-scale uncertainty.

For the fixed-scale rare-tail witness \(\mu=50,v=1\), the computed \(\log\pi=-1338.45495054\) matched the independent reference.

**Overall P1-02 status remains FAIL** because the adversarial and fitted-state counterexamples in P0-B exceed the accuracy requirement.

## 5.7 Kernel parameterization and gradient accuracy — PASS

**Source:** [surrogate_v7.py:129–192](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L129) and [lines 227–384](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L227).

The implementation uses the required total-signal convex mixture, fixed inducing pivots, explicit endpoint models and QR linear representation.

Independent finite differences covered \(w=0,0.5,1\), noisy and deterministic modes, and rank-deficient matrices of dimensions

\[
(m,d)\in\{(19,6),(8,12),(113,5)\}.
\]

| Test | Worst error |
|---|---:|
| Noisy fitted objective, normalized gradient error | \(5.42\times10^{-9}\) |
| Deterministic fitted objective, normalized gradient error | \(1.64\times10^{-8}\) |
| Linear boundary off-span covariance, \(m<d\) | \(8.9\times10^{-16}\) |

Endpoint checks used their identifiable free coordinates. The linear boundary preserves uncertainty outside the observed span.

## 5.8 Minimax anchors and continuous tilt — PASS with P2 qualification

`minimax_anchors`, [optimizer_v7.py:155–171](s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L155), uses only input geometry and the projection measure.

The same independent fixture repeatedly selected

```text
[17, 18, 16, 13, 10, 2]
```

The minimax decision and canonical tie behavior agreed with independently evaluated criteria.

Instrumentation of [prequential_score_step](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1467) confirmed that both shadow forecasts used the same pre-observation state and local posterior.

| Verification | Result |
|---|---|
| Independent numerator discrepancy | 0 |
| Independent denominator discrepancy | 0 |
| Deployed refit at \(\lambda=0.35\) | Separate tilted state |
| Live shadow | \(\lambda=1\) |
| Refit at \(\lambda=0\) | Exact active Gaussian state |
| Compressed statistics and event counts used | Verified |

P2-A records the small-value clipping convention.

## 5.9 Singleton zero-baseline rival — PASS at the original witness

I independently constructed the nonempty singleton front with exact \(\pi=0.75\), zero baseline, and a competing revealing probability \(10^{-345}\), which lies below the representable positive binary64 range.

At \(h=H=8\):

| Controller | Selected job | Blocks | \(\log Q\) |
|---|---:|---|---:|
| `stopping_plan` | 1 | `[0,8]` | −793.873063289531 |
| `two_site_plan` | 1 | `[0,8]` | −793.873063289531 |
| `commit` | 1 | `[0,8]` | −793.873063289531 |

Additional checks confirmed

- Both ordinary baselines were exactly zero.
- All 16 positive-duration log gains remained finite despite ordinary gains underflowing to zero.
- The seven-draw rival retained log value \(-794.00659468\).
- After a mandatory ordinary probe of the incumbent, Path A correctly stopped and Path B assigned it zero additional draws.
- The preferred rival received seven additional draws after its ordinary probe.

The original Round-9 P2-01 witness is closed. P2-B describes the separate extended-horizon rounding limitation.

## 5.10 Manifest hygiene and portability — PARTIAL

Inspected:

- [build_v7_ident_pilot.py](s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_ident_pilot.py)
- [build_v7_dev_pilot.py](s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/build_v7_dev_pilot.py)
- [analyze_v7_dev_on_hpc.py](s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/analyze_v7_dev_on_hpc.py)

### Panel reconstruction

| Property | Identification | Development |
|---|---:|---:|
| Unique run identities | 360 | 960 |
| Problem-budget cells | 9 | 17 |
| Methods | 8 | 12 |
| Shards | 24 | 60 |
| Workers per regular shard | 4 | 4 |
| Seeds | 100–104 | 100–104 |

The historical comparison manifest selected 510 runs requiring 56 original receipts.

### Source verification

| Check | Result |
|---|---|
| Frozen dependency hashes | **55/55 match** |
| Frozen dependencies Git-tracked | **55/55** |
| Six v7 source files bound to aggregate SHA-256 | PASS |
| Three cluster scripts checked by analyzer | PASS |
| Tampered frozen dependency | Rejected |
| Tampered cluster script | Rejected |
| Tampered v7 source binding | Rejected |
| Tampered aggregate source ID | Rejected |
| `ed24_pilot_summary.json` opened | **Zero accesses** |

The analyzer independently reread all 55 frozen dependencies and all three cluster scripts. The source-manifest check preserved the identification panel's 360 expected identities.

All nine new v7 files are currently untracked. The builder correctly withholds export until they are tracked.

The numerical tests contain analytical witness constants and recomputed references. I found no brittle hard-coded fitted posterior coefficients comparable to the previous portability defect. Both tested OpenBLAS kernels passed the suite.

P0-C prevents full accounting-validation certification.

---

# 6. Mid-episode interruption audit

**Source:** [optimizer_v7.py:450–620](s_hetmoo_2026/s_hetmoo_v7/optimizer_v7.py#L450).

I independently injected support failures and forced rebuilds into actual two-site episodes on Het-RZDT2, budget 60, seed 100.

The first episode started at step 15 with two probes and 16 reserved draws.

| Trigger | Draw | Reserved | Committed | Delivered | Released | Bins | Stored suffix | Validation |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Uninterrupted | 16 | 16 | 16 | 16 | 0 | 16 | `[7,7]` | PASS |
| Support failure | 1 | 16 | 1 | 1 | 15 | 1 | `[]` | PASS |
| Forced rebuild | 1 | 16 | 1 | 1 | 15 | 1 | `[]` | PASS |
| Support failure | 2 | 16 | 2 | 2 | 14 | 2 | `[]` | PASS |
| Forced rebuild | 2 | 16 | 2 | 2 | 14 | 2 | `[]` | PASS |
| Support failure | 4 | 16 | 4 | 4 | 12 | 4 | `[7,7]` | PASS |
| Forced rebuild | 4 | 16 | 4 | 4 | 12 | 4 | `[7,7]` | PASS |
| Deterministic-mode reversal | 3 | 16 | 3 | 3 | 13 | 3 | `[7,7]` | PASS |

Every interrupted run rebuilt immediately and began its next decision at the correct paid step.

All runs reconciled to

\[
14\text{ initial}+44\text{ episode draws}+2\text{ audits}=60.
\]

I also reconstructed the delivered coordinate sequence and recomputed each recorded bin from its paid raw observation. Those checks passed.

### Interpretation of the suffix field

An interruption on draw 1 clears the queue before evaluating probe 2. No unobserved probe is charged, and no continuation is resolved.

An interruption during the suffix preserves the originally planned suffix. For example, after four delivered draws with two initial probes, `[7,7]` records the original plan, while the physically delivered suffix is `[2,0]`.

The execution logic correctly adjusts commitment, delivery and released capacity. The stored suffix represents the plan, so it cannot independently be interpreted as delivered suffix counts.

**Conclusion:** I found no execution-time accounting crash or unpaid simulation in these probes. The blocking defect lies in the validator's acceptance of impossible interrupted records.

---

# 7. Final assessment

The finite-state stopping recursion, integer portfolio arithmetic, branchwise LP calculations, normalized compressed likelihood, deterministic-objective model, kernel gradients and ordinary interruption handling provide substantial verified progress.

The two mathematical blockers directly affect the scientific interpretation of the algorithm. The objective partition discrepancy breaks correspondence between the priced observation experiment and its execution. The tilted admission discrepancy generates incorrect eligibility decisions on fitted development states.

The remaining two blockers concern record acceptance and the strict public seed-type contract.

**I recommend withholding v7 identification and development dispatch until all four P0 findings are corrected.** The highest-priority regression tests are the raw objective-node replay, the fitted tilted admission witness, interrupted-suffix corruption, and NumPy duration rejection.

### Limitations

This audit establishes local source and numerical findings. It does not establish Linux/HPC portability, full-panel performance, historical shard completeness or scientific acceptance. No remote experiments were submitted, no repository files were modified, and no confirmation seeds were simulated.

---

# Verdict: FAIL

**P0 Count: 4**  
**P1 Count: 3**  
**P2 Count: 2**

