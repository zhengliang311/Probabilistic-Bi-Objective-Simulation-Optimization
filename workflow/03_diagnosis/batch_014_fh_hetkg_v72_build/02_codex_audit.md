# Independent Pre-Pilot Forensic Audit — FH-HetKG v7.2

**VERDICT — NEEDS_FIX**  
**Phase-1 Mechanism Panel dispatch — HOLD**

The implementation passes all 41 supplied tests. The principal surrogate mathematics, prequential aggregation, shared posterior feature construction, fractional stopping solver and Route S sign integration also passed independent verification.

However, I identified **three blocking defects**, including a violation of the zero-illusion property that materially changes acquisition decisions on the actual Het-RZDT2 development trajectory.

The most important result is that **107 of 439 Route R decisions on Het-RZDT2, B=800, seed 100 selected jobs whose exact information value was zero under their own frozen scenario experiments.** This is sufficient to invalidate the current mechanism comparison.

---

## 1. Audit execution and build integrity

### 1.1 Source identity

| Item | Independent result |
|---|---|
| Base HEAD | `cbda16d47c2b4a1e4cb3776eac383f3b37d9638e` |
| `git diff --stat HEAD` | Empty |
| Protected directories with tracked modifications | **0/18** |
| Frozen dependencies | **55/55 matched** |
| v7.2 package files | 6 |
| v7.2 cluster scripts | 4 |
| Source digest | **Exact match** |
| Confirmation seeds executed during audit | **0** |
| Files edited or exported | **0** |
| HPC submissions | **0** |

The independently reconstructed six-file SHA-256 digest is

```text
faacce700d17672723d4827c2e1f3d05cdda5bf9aed96bec0ed77d87963a6903
```

All ten v7.2 Python files remain untracked. Five older untracked cluster archives were present before the audit, including the v7.1 archive. Their timestamps precede the v7.2 build. Both protected v7.1 directories have empty tracked diffs.

### 1.2 Independent pytest execution

Executed the requested test command with single-threaded BLAS, `PYTHONPATH=s_hetmoo_2026`, bytecode disabled and pytest cache writes disabled.

```text
pytest -W error s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v

============================= 41 passed in 8.02s =============================
Exit code 0
```

- Failures — **0**
- Warnings — **0**
- Missing external fixtures — **0**

The supplied suite is operational and self-contained in the present checkout. Its principal coverage gap concerns numerical equivalence between different physical report representations.

### 1.3 Mechanism manifest

I ran the builder in memory and independently compared the generated identities against the Cartesian product specified in `workflow/ROADMAP.md`.

| Property | Verified result |
|---|---:|
| Problems | 3 |
| Budgets | 300, 800 |
| Cells | 6 |
| Arms | 11 |
| Development seeds | 100–104 |
| Unique experiment identities | **330/330** |
| Unique item keys | **330/330** |
| Slurm shards | 24 |
| Shards containing 14 runs | 18 |
| Shards containing 13 runs | 6 |
| Workers per shard | 4 |
| Missing or overlapping indices | 0 |

Every production shard permits exactly `slurm_node001` through `slurm_node006`.

The separate single-item canary is correctly excluded from the 330-run panel.

### 1.4 Anti-cheating and seed isolation

**Passed within the inspected source and execution records.**

I found no acquisition-time benchmark-name branching, hard-coded benchmark formulas, island coordinates, hidden-truth access, OOS outcome leakage, site-specific replication caps or Tan-derived search precursors.

Benchmark identification in the builders, problem construction, terminal evaluation and post-search island diagnostics is legitimate. Hidden synthetic truth and operational OOS evaluation occur after optimizer termination in `runner_v7_2.py:353–403`.

Both independent seed guards rejected **20/20** confirmation seeds before experiment construction. The manifests contain only seeds 100–104. No confirmation execution appeared in the inspected v7.2 records.

---

## 2. Blocking findings

### P0-01 — Numerically identical physical reports generate fictitious switching gains

**Files**

- `allocation_v7_2.py:1560–1582`
- `allocation_v7_2.py:1630–1673`
- `allocation_v7_2.py:1704–1712`
- `optimizer_v7_2.py:563–585`

**Severity — P0. Reproduced on an actual registered development problem.**

#### Mathematical cause

The physical utility formula is correct:

\[
U_\beta(S;\ell)=
HV(S_{\mathrm{feasible}};\ell)
-\frac{1-\beta}{\beta}
\sum_{i\in S_{\mathrm{infeasible}}}
\left[HV(S;\ell)-HV(S\setminus i;\ell)\right].
\]

The implementation evaluates this expression using vertical strips. A dominated insertion can introduce an additional strip boundary even when it changes neither feasible hypervolume nor exclusive deletion losses.

Consequently, mathematically identical reports can receive slightly different floating-point utilities.

A minimal independent example uses two feasible points:

\[
C=\{(0.2,0.3)\},\qquad j=(0.8,0.9).
\]

The new point is dominated. Both reports have exact utility \(0.56\).

| Report | Computed utility |
|---|---:|
| \(C\) | 0.5599999999999999 |
| \(C\cup\{j\}\) | 0.56 |

With 32 identical scenarios, uniform four-symbol emissions and horizon two, the production report calculation returned

\[
G(1)=G(2)=2.220446049250313\times10^{-16},
\]

with a positive acquisition rate.

The true gain is exactly zero.

The centered switching calculation correctly eliminates gains when the **computed maximizing report index remains unchanged**. Floating-point differences between equivalent reports can nevertheless induce a spurious change of maximizing index.

#### Actual development trajectory

I independently replayed Route R on Het-RZDT2, B=800, seed 100. At small positive-rate decisions, I reconstructed physical utilities directly from the frozen binary64 objective coordinates using exact integer arithmetic with a common binary denominator. I then checked whether a paid report dominated every available report scenario by scenario.

| Diagnostic | Result |
|---|---:|
| Total Route R decisions | 439 |
| Selected positive rates below \(10^{-10}\) | 140 |
| Selected jobs proven to have zero attainable gain | **107** |
| Decisions whose root or exploration outcome changed under recomputed utilities | **107** |
| Recomputed menus returning zero-rate exploration | **65** |

Representative cases:

| Search step | Reported positive rate | Exact selected-job gain |
|---:|---:|---:|
| 225 | \(3.6130\times10^{-17}\) | 0 |
| 355 | \(3.3919\times10^{-17}\) | 0 |
| 356 | \(3.3082\times10^{-17}\) | 0 |
| 601 | \(1.6174\times10^{-17}\) | 0 |

At all four displayed steps, the selected insertion was exactly equivalent to the paid report across the frozen scenarios.

This affects approximately **24.4% of the observed Route R decisions**. The optimizer interprets these positive rates as genuine acquisition opportunities and suppresses its zero-value exploration rule.

The numerical magnitudes alone would ordinarily justify P2. Their demonstrated effect on real decisions makes this **P0**.

#### Required correction

Make physically equivalent reports produce identical scenario utilities. Use a canonical representation of hypervolume strips and deletion contributions, preserving dominated points wherever they affect deletion losses.

Compute report contrasts with shared geometry wherever possible. Add regression tests covering dominated insertions, equivalent reports represented by different site sets, and zero-rate exploration.

Avoid imposing a blanket positive-gain tolerance. Genuine small gains also occurred on this trajectory.

---

### P0-02 — Terminal recommendations are not reconciled with the paid-site calendar

**Files**

- `runner_v7_2.py:142–238`
- `runner_v7_2.py:277–318`

**Severity — P0. Confirmed by mutation of genuine worker records.**

The validator reconstructs the complete sequence of paid site identities, opening events, replications and audits. It subsequently validates the length of `recommended_x`, without verifying that every recommendation belongs to that reconstructed site set.

I generated genuine in-memory Microgrid worker records for `R-Joint` and `R-Joint0`, using development seed 100 and a short B=48 integration budget.

I then independently mutated their terminal recommendation coordinates.

| Mutation | Worker/analyzer validation |
|---|---|
| Replace recommendation with a verified unpaid lattice site | **Accepted** |
| Duplicate a recommendation while preserving `n_rec` | **Accepted** |
| Change a paid episode site ID | Rejected |
| Change a scheduled audit date | Rejected |
| Change an audit repeat flag | Rejected |

The acquisition library itself correctly excludes unopened sites at time zero. The defect is in terminal record validation.

#### Required correction

Before discarding the reconstructed paid-site dictionary, verify that all terminal recommendation coordinates are distinct members of it. Use the same chronological membership rule for recorded checkpoint recommendations where those coordinates are available.

No additional hashing or simulation is required.

---

### P0-03 — OOS physical accounting and strict feasibility can contradict the stored observations

**Files**

- `runner_v7_2.py:129–139,313–318`
- `analyze_v7_2_dev_on_hpc.py:63–93`
- Frozen evaluator contract in `s_hetmoo_v3/runner_v3.py:131–158`

**Severity — P0. Confirmed end to end.**

The physical accounting validator checks

\[
N_{\mathrm{physical}}=B+N_{\mathrm{OOS}},
\]

but permits the stored OOS count itself to be incorrect.

One genuine Microgrid worker record contained:

| Field | Original value |
|---|---:|
| Search budget | 48 |
| Recommendations | 2 |
| OOS draws per recommendation | 1,000 |
| OOS evaluations | 2,000 |
| Total physical evaluations | 2,048 |
| Recorded violation probabilities | 0.085, 0.086 |
| Strictly feasible recommendations | 0 |

The following independent mutations all passed the worker and analyzer validators.

| Mutation | Result |
|---|---|
| Set `oos_evals=0` and `total_physical_evals=48` | **Accepted** |
| Set `oos_final_evals=0` | **Accepted** |
| Change a stored violation probability to 0.001 while retaining zero strict feasible recommendations | **Accepted** |

The last mutation is especially consequential because the downstream pooled operational reference uses the stored violation probabilities, whereas CVR aggregation uses the integer feasibility counts. An inconsistent record can therefore affect different metrics inconsistently.

#### Required correction

For the Phase-1 operational cells, which have no checkpoint traces, enforce

\[
N_{\mathrm{OOS}}
=N_{\mathrm{OOS,final}}
=n_{\mathrm{rec}}\,n_{\mathrm{OOS}}.
\]

Also verify

\[
n_{\mathrm{feas,strict}}
=\sum_i\mathbf 1\{\widehat p_{\mathrm{viol},i}\leq\alpha\}
\]

directly from the existing per-recommendation OOS probabilities.

For later traced experiments, preserve the frozen evaluator's deduplicated union-of-designs accounting.

These checks require no additional held-out draws.

---

## 3. Chance-crossing surrogate and prequential aggregation

### 3.1 Parameterization, density and prior

**Passed.**

The implementation in `surrogate_v7_2.py:548–596,965–1029` uses

\[
s=e^{\kappa/2},\quad b=a/s,\quad
g=z_\alpha+s(z-z_\alpha+b).
\]

Since \(s>0\),

\[
\Phi(g)\leq\alpha
\iff z+b\leq z_\alpha.
\]

The positive and negative side densities integrate respectively to \(\Phi(g)\) and \(\Phi(-g)\).

With prior precisions \(p_b,p_\kappa\), the implemented transformed negative log prior is

\[
J(b,\kappa)=
\frac12\left(p_be^\kappa b^2+p_\kappa\kappa^2-\kappa\right),
\]

with gradient

\[
\nabla J=
\begin{pmatrix}
p_be^\kappa b\\
\tfrac12p_be^\kappa b^2+p_\kappa\kappa-\tfrac12
\end{pmatrix}.
\]

The Jacobian contribution has the correct sign and magnitude.

Independent numerical results across 16 additional parameter configurations:

| Verification | Maximum absolute error |
|---|---:|
| Crossing transformation | \(3.33\times10^{-16}\) |
| Integrated total density | \(2.22\times10^{-16}\) |
| Integrated exceedance mass | \(1.11\times10^{-16}\) |
| Compressed versus raw likelihood | \(7.11\times10^{-15}\) |
| Transformed prior value | \(8.88\times10^{-16}\) |
| Prior analytical versus finite-difference gradient | \(3.49\times10^{-11}\) |
| Marginal score versus finite differences | \(1.83\times10^{-10}\) |

No practical-scale gradient defect was identified.

### 3.2 Scalar admission integral

**Passed at practical scales.**

The implementation conditions on \(h\) and evaluates

\[
\pi_T=
E_h\left[
\Phi\left(
\frac{z_\alpha-u(m_\mu-\tau)-m_b}
{\sqrt{u^2C_{\mu\mu}+2uC_{\mu b}+C_{bb}}}
\right)
\right].
\]

Independent nested quadrature covered correlated posteriors, steep transitions, thresholds at \(0.75\pm2\times10^{-8}\), rank-one supports and deterministic \(h\).

Maximum absolute admission discrepancy was **\(4.89\times10^{-14}\)** across these probes.

Changing \(\kappa\) while retaining the relevant \((\mu,h,b)\) law did not change admission. The old three-dimensional admission quadrature and interior mixed-law refit are absent.

The adaptive integration and outward interval fallback are implemented in `surrogate_v7_2.py:1392–1455,2155–2259`.

### 3.3 Prequential weights

**Passed.**

Forecasts are prepared before `p.simulate` in `optimizer_v7_2.py:627–636`. The observed response is assimilated afterwards.

The weight update uses the endpoint-integrated probability of the realized exceedance bit. Admission probabilities are not substituted for event forecasts.

Independent cloned sequences with a future perturbation produced identical forecasts and weights through the perturbation's prediction time.

The observed aggregate loss satisfied

\[
L_{\rm agg}
=-\log\left(\frac{e^{-L_G}+e^{-L_T}}2\right)
\leq \min(L_G,L_T)+\log 2
\]

with numerical telescoping discrepancy below \(5.22\times10^{-15}\).

Additional fitted-site forecast checks against independent integration produced maximum absolute errors of \(6.03\times10^{-13}\) for G and \(8.03\times10^{-15}\) for T.

Basis switching preserves the deployed expert history through the lock observation, as implemented in `optimizer_v7_2.py:656–668`.

### 3.4 Shared mixture and incremental algebra

**Passed.**

The marginal admission, endpoint pair failures and count atoms mix before acquisition optimization. Six independently integrated pair probabilities and 18 sets of 48 count atoms agreed with the implementation to within approximately \(3.34\times10^{-16}\).

The pair dependence remains the endpoint-specific Gaussian crossing-margin copula approximation described in the build report.

For 175 independent rank-one additions and downdates:

| Quantity | Maximum discrepancy against fresh factorization |
|---|---:|
| Cholesky factor | \(3.56\times10^{-14}\) |
| Regression coefficients | \(1.23\times10^{-15}\) |
| Mixed regression slopes | \(5.83\times10^{-16}\) |

An indefinite downdate was rejected without partially committing the update. The rebuild flag propagated through the optimizer's existing rebuild path.

`_safe_quantile` remained warning-free on the tested extreme-tail inputs, including standardized magnitudes up to 1,000.

---

## 4. Route R scenario coupling and root stability

### 4.1 Cross-site coupling

**The shared feature construction is correct.**

I inspected and independently reconstructed the draws in `surrogate_v7_2.py:2080–2152` at the initial frozen menus of all three development problems.

The implementation correctly:

- Deduplicates sites across \(C,D\) and all retained jobs.
- Shares each objective's posterior feature coefficients across sites.
- Draws separate FITC residuals only for distinct sites.
- Preserves deterministic paid objective values.
- Uses one model index per scenario across every constraint site.
- Shares the nuisance coefficients governing \(h,b,\kappa\).
- Applies the joint location regression on the same nuisance draw.

Independent reconstruction agreed within \(10^{-13}\) at \(L=32,64,512\).

There is no independent-posterior-per-site sampling bug.

### 4.2 P1-01 — Sobol interleaving aliases model membership with Gaussian coordinates

**File — `surrogate_v7_2.py:2080–2110`**

The scenario generator uses a fixed scrambled Sobol net. Endpoint masses are exact, but endpoint labels are assigned by deterministic interleaving of the Sobol row indices.

At the initial equal expert weights, G receives even rows and T receives odd rows. This assignment is correlated with the digital structure of the Sobol sequence.

I directly measured the second Gaussian feature coordinate:

| \(L\) | Mean under G | Mean under T | Coordinates confined to opposite signs, out of 1,024 |
|---:|---:|---:|---:|
| 32 | −0.82051 | +0.83841 | 63 |
| 64 | −0.79998 | +0.80820 | 34 |
| 128 | −0.79671 | +0.80080 | 18 |
| 512 | −0.79711 | +0.79706 | 6 |
| 2,048 | −0.79784 | +0.79782 | 1 |

The second coordinate remains completely sign-separated even at 2,048 scenarios.

This is avoidable quadrature aliasing. The intended common objective posterior has zero conditional innovation mean under either expert.

The effect is measurable in actual initial menus. At \(L=32\), the maximum absolute expert-conditional objective mean displacement reached approximately **0.676 posterior standard deviations on ED** and **0.669 on Microgrid**.

The implementation preserves model mass and cross-site coupling, while the conditional Gaussian integration within each model stratum requires improvement.

**Recommended correction.** Generate balanced Gaussian nets within each expert stratum, or replicate a common Gaussian net across experts with appropriate endpoint weights. Preserve the shared posterior feature construction and deterministic independence from simulator outcomes.

Simply increasing \(L\) does not fully resolve the current aliasing.

### 4.3 Independent reproduction of the 8/15 result

I replayed all three B=800 Route R searches using development seed 100, retaining the original action policy and evaluating additional resolutions on the same frozen menus.

| Problem | Unique sites reproduced | 32/64 agreement | Disagreement steps |
|---|---:|---:|---|
| ED-Staff-24 | 739 | 3/5 | 97, 601 |
| Microgrid-BESS-24 | 761 | 3/5 | 37, 401 |
| Het-RZDT2 | 285 | 2/5 | 401, 601, 794 |
| **Total** | | **8/15** | **7 disagreements** |

The build report is exactly reproducible on this diagnostic.

For each disagreement I independently computed the optimal rate for every retained job. The following percentages measure the loss from selecting the other resolution's preferred job under the indicated resolution.

| Problem / step | Loss of 64-root under 32 | Loss of 32-root under 64 |
|---|---:|---:|
| ED 97 | 4.63% | **18.62%** |
| ED 601 | **20.96%** | **16.87%** |
| Microgrid 37 | 3.25% | 1.49% |
| Microgrid 401 | **33.45%** | **36.03%** |

At Microgrid step 401, the 64-scenario winner also won at 128 and 512 scenarios. The 32-scenario winner was **44.43% below the best 512-scenario rate**.

The Het-RZDT2 disagreements have a different interpretation:

| Step | Best rate, L32 | Best rate, L64 |
|---:|---:|---:|
| 401 | \(4.54\times10^{-14}\) | \(1.61\times10^{-17}\) |
| 601 | \(1.62\times10^{-17}\) | \(8.26\times10^{-18}\) |
| 794 | \(1.54\times10^{-12}\) | \(7.43\times10^{-18}\) |

Exact physical reconstruction proved the selected L64 job had zero attainable gain at **all three** of these reviews. The L32 selection at step 601 was also spurious.

**Diagnosis.** The 8/15 result combines genuine near-ties, substantial finite-scenario integration instability and the physical-utility defect P0-01. It cannot be explained solely by close competitors. The Dinkelbach residual is an accurate certificate for the supplied finite decision problem, but provides no guarantee about the quality of the scenario approximation or the upstream utilities.

---

## 5. Frozen report library and fractional pricing

### 5.1 Current and alternative reports

**Passed, subject to P0-01.**

Independent enumeration produced the following results:

| Check | Result |
|---|---|
| Small current/alternative report problems | 150 verified |
| Largest exclusive contributor deletion | Correct |
| Paid and unopened library configurations | 1,280 verified |
| Unpaid insertion at time zero | None |
| Physical utility comparisons against frozen v3 | 3,000 cases |
| Maximum physical utility discrepancy | \(3.55\times10^{-15}\) |

The report library in `allocation_v7_2.py:1676–1731` correctly preserves site identity, removes duplicate report sets and uses matched paid baselines.

Dominated points are correctly retained when they affect exclusive deletion penalties. The remaining defect is the numerical equivalence problem demonstrated in P0-01.

### 5.2 Dinkelbach fractional Snell solver

**Passed.**

I verified the adaptive stopping calculation against independent exhaustive mask enumeration, including multiple competing jobs.

| Horizon | Continuation masks per job | Result |
|---:|---:|---|
| 2 | 16 | Passed |
| 3 | 16,384 | Passed |

Across additional randomized experiments, the maximum discrepancy from exhaustive optimization was \(2.22\times10^{-16}\).

The two-draw witness reproduced exactly:

| Quantity | Result |
|---|---:|
| Adaptive rate | 0.21774193548387094 |
| Fixed-duration rate | 0.18000000000000000 |
| Adaptive premium | 0.03774193548387094 |
| Expected adaptive duration | 1.24 |

The solver correctly implements the mandatory first draw, strict continuation inequality, stopping on exact ties, deterministic site-key selection and zero-probability symbol handling.

The LP verifier accepted the optimum and rejected a rate reduced by \(10^{-6}\) in the independent checks.

The fractional solver itself is not responsible for the reproduced fictitious gains.

---

## 6. Gaussian copula and Route S

### 6.1 Four-symbol copula

**Passed.**

Independent tests used six correlations from −0.95 to +0.95, including zero, arbitrary interior margins and all atomic boundary combinations.

| Property | Maximum error |
|---|---:|
| Total probability | \(2.22\times10^{-16}\) |
| First marginal | \(1.11\times10^{-16}\) |
| Second marginal | \(1.11\times10^{-16}\) |
| Negative mass | 0 |
| Atomic boundary limits | 0 |
| Bivariate CDF versus independent quadrature | \(2.22\times10^{-16}\) |

The symbol ordering agrees with the observed constraint exceedance and objective-2 sign.

### 6.2 Prequential copula fitting

**Passed.**

`optimizer_v7_2.py:676–686` updates the copula only on the first delivered symbol of a non-exploration episode.

A genuine short Microgrid integration run produced:

| Diagnostic | R-Joint | R-Joint0 |
|---|---:|---:|
| Eligible episodes | 13 | 11 |
| Delivered draws in eligible episodes | 26 | 20 |
| First-symbol update calls | 13 | 11 |
| Final correlation | 0.95 | 0.0 |
| Copula log-score gain | −0.178527 | 0.0 |

The independently reconstructed prequential log-score gain agreed within \(2\times10^{-16}\).

The fitted history contains one contribution per eligible episode. I found no episode-length weighting bias or future-outcome contamination. `Joint0` maintains exact zero correlation.

### 6.3 P1-02 — Repeated full-history copula fitting creates a material runtime bottleneck

**File — `allocation_v7_2.py:1606–1627`**

Every eligible first draw rebuilds arrays covering the complete prior history and performs a bounded scalar optimization whose objective repeatedly evaluates the bivariate Gaussian CDF over all historical scenarios.

For \(E\) eligible episodes, cumulative work is approximately quadratic in \(E\), with an additional factor proportional to \(L\).

A single-threaded, 32-scenario microbenchmark gave these median costs per update:

| History length | Median fit time |
|---:|---:|
| 32 | 0.0052 s |
| 160 | 0.0335 s |
| 360 | 0.1114 s |
| 720 | 0.2200 s |

These are controlled kernel timings. Full B=800 R-Joint runtime was not measured.

The existing build report already records Route R mean search time of 115.32 seconds, with ED kernel optimization alone consuming 96.62 seconds. The additional copula workload is material.

**Recommended correction.** Profile the full Joint arm and reduce repeated historical CDF evaluation while preserving the same first-draw training likelihood and prequential timing. Retain the existing statistical comparison.

### 6.4 Route S objective-2 sign

**Passed.**

The implemented posterior-mean movement standard deviation is

\[
s_t=\sqrt{\frac{tv^2}{tv+\nu}},
\]

and the first-draw correlation correctly reduces to

\[
\rho_t=\frac{s_1}{s_t}
=\frac{v}{s_t\sqrt{v+\nu}}.
\]

Across 1,152 independently integrated conditional positive-part values:

- Maximum absolute quadrature discrepancy — \(3.55\times10^{-15}\).
- Maximum discrepancy between the sign average and unconditional value — \(1.33\times10^{-15}\).

The deterministic and unit-correlation limits are correct.

I also ran a deterministic objective-2 lattice probe. Both selected zero-variance replication jobs correctly used `first_sign=None` and `sign_active=False`.

### 6.5 Factorial integrity and controls

**Passed.**

| Arm | Payoff | Pricing | Observation |
|---|---|---|---|
| Control | Geometric | Integer | Four constraint bins |
| PriceOnly | Geometric | Rate | Four constraint bins |
| RewardOnly | Report | Integer | Four constraint bins |
| R | Report | Rate | Four constraint bins |

All four configurations share the same surrogate, candidate generation and pre-polish screening implementation.

At the 15 frozen development reviews, I independently compared geometric and report construction using the same inputs. Retained site identities, bin boundaries and refinement flags matched exactly.

The per-row martingale fallback correctly isolates affected rows. Ordinary-scale integer commitment ties and the tested \(2^{-44}\) distinction were handled correctly.

A separate small-lattice integration check confirmed that OneDraw selected the same initial root, horizon and rate as R, then delivered exactly one draw per episode. Both R-Commit and S-Commit respected their selected fixed durations in uninterrupted episodes.

The Hom variants disable heteroscedastic fitting across all three response models, consistent with the inherited shared configuration. Their interpretation should reflect that scope.

---

## 7. Runner and analyzer integrity

### 7.1 Calendar accounting

The chronological replay logic is otherwise sound.

Independent mutation checks rejected altered episode dates, site identifiers, audit scheduling, first-visit flags, delivered counts, commitments, releases, invalid symbols, extra episodes and inconsistent aggregate counts.

An additional B=300 constructed ED record passed the original calendar replay and rejected all 21 tested calendar, identity and count mutations.

The two remaining terminal validation gaps are P0-02 and P0-03.

### 7.2 Exact rational CVR

**Passed.**

The analyzer correctly calculates

\[
\overline{\mathrm{CVR}}
=\frac1K\sum_{s=1}^{K}\frac{v_s}{n_s}
\]

using `Fraction` before conversion to floating-point output.

For five seeds with rates

\[
\frac13,\quad\frac35,\quad\frac07,\quad\frac1{11},\quad\frac4{13},
\]

the independently verified result was

\[
\boxed{\frac{2857}{10725}},
\]

where pooling the denominators would incorrectly produce \(3/13\).

The null-control boundary example returned exactly \(1/100\), avoiding the previous binary64 threshold reversal.

### 7.3 Arm registry

All 11 mechanism arms and six expansion arms match the registered architecture and Round 14 build specification.

| Phase | Registered suffixes |
|---|---|
| Mechanism | `R`, `RewardOnly`, `PriceOnly`, `Control`, `S`, `R-Joint`, `R-Joint0`, `R-Commit`, `R-OneDraw`, `R-Gauss`, `R-Hom` |
| Expansion | `R-Unrep`, `R-FixedStage`, `R-NoBasis`, `S-Commit`, `S-Gauss`, `S-Hom` |

The in-memory analysis structure also produced the expected 102 mechanism-plus-comparator cell-arm groups, 198 paired comparison rows and 18 factorial contrasts.

---

## 8. Minor findings

### P2-01 — Exactly singular deterministic-scale crossing inconsistency

`surrogate_v7_2.py:1254–1264,1415–1420`  
`allocation_v7_2.py:725–754`

For an artificially constructed exactly singular support with \(u=1.125\), \(b=z_\alpha\), and perfectly cancelling \(\mu,b\) innovations, the true crossing margin is deterministic equality.

PSD refactorization leaves a residual standard deviation of approximately \(3.14\times10^{-16}\). Admission returns 0.5 instead of 1, and the atom builder subsequently encounters an impossible side.

This is a synthetic singular-support discrepancy. Align the scalar admission zero-variance convention with the atom builder's existing convention.

### P2-02 — RewardOnly subnormal fallback can reintroduce a tiny false gain

`allocation_v7_2.py:1332–1393`

A synthetic never-switch experiment with exceedance log probability near −790 produced a spurious integer-planning gain of approximately \(4\times10^{-17}\). The fixed gains and Route R rate remained exactly zero.

The log-domain fallback reconstructs differences from absolute report levels instead of retaining the centered switching increments.

Across 515 actual B=300 RewardOnly menu evaluations on the three mechanism problems, one menu reached the subnormal branch. No affected never-switch row or selected-action change was observed.

This remains P2 under the requested severity discipline.

---

## 9. Required pre-dispatch disposition

The minimum corrective work is:

1. **Repair physical report equivalence.** Reproduce the dominated-insertion witness and eliminate the fictitious acquisition decisions identified on the Het-RZDT2 trajectory.
2. **Bind terminal recommendations to paid sites.** Reject unpaid and duplicate recommendations.
3. **Reconcile OOS observations, strict feasibility and physical evaluation counts.** Reject the demonstrated contradictory records.

After those corrections, rerun the warning-as-error suite and independent regression cases. The source digest must be recomputed because the current verified digest identifies the defective implementation.

The Sobol interleaving issue deserves correction before drawing scientific conclusions from the mechanism panel. It remains P1 because the shared cross-site posterior construction itself is intact. The copula runtime issue is likewise non-blocking under the supplied classification.

## 10. Audit limitations

This was a local, read-only audit. It included independent numerical evaluations, synthetic fixtures, worker-record mutations and development-seed replays. No full 330-run experiment, remote receipt collection, bundle export or confirmation experiment was performed.

The 107 affected Het-RZDT2 decisions were established by holding the original histories fixed. The corrected policy's subsequent trajectory and terminal HV remain unknown. The existing evidence does not establish whether correcting the defect will recover the missing island.

The absence of confirmation execution is supported by both active guards, the registered manifests and the inspected local records. Historical activity outside those records was not independently examined.

---

## Final structured summary

| Required field | Audit result |
|---|---|
| **VERDICT** | **NEEDS_FIX** |
| **P0 Count** | **3 — P0-01, P0-02, P0-03** |
| **P1 Count** | **2 — P1-01, P1-02** |
| **P2 Count** | **2 — P2-01, P2-02** |
| **V72_SOURCE_SHA256** | `faacce700d17672723d4827c2e1f3d05cdda5bf9aed96bec0ed77d87963a6903` |
| **Phase-1 Mechanism Panel dispatch** | **HOLD** |