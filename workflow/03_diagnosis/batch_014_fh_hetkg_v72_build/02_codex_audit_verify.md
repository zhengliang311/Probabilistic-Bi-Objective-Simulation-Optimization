# Independent Cycle-1 Re-Audit — FH-HetKG v7.2

**VERDICT — PASS**  
**Phase-1 Mechanism Panel dispatch — CLEARED**

All seven original findings are closed under the specified pre-pilot verification criteria. I found **no remaining P0 or P1 defects**. One additional minor numerical accuracy finding emerged during extended copula verification.

The most important result is that the current implementation completed a fresh, full Het-RZDT2 Route R trajectory at **B=800, seed 100**, with **zero fictitious positive selections among 532 decisions**. This includes 72 genuinely positive selections below \(10^{-10}\).

The corrected upper-reference convention is present in the inspected source and agrees with the frozen physical utility definition.

---

## 1. Audit execution and build integrity

### 1.1 Source identity

| Item | Independently verified result |
|---|---|
| Base HEAD | `cbda16d47c2b4a1e4cb3776eac383f3b37d9638e` |
| `git diff --stat HEAD` | Empty |
| Staged diff against HEAD | Empty |
| Protected directories with tracked modifications | **0/18** |
| Frozen dependencies matched | **55/55** |
| v7.2 package Python files | 6 |
| v7.2 cluster Python files | 4 |
| Source digest agreement | **Exact** |
| Confirmation experiments executed during audit | **0** |
| Files edited or exported | **0** |
| HPC submissions | **0** |

The independently reconstructed six-file source digest is

```text
e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645
```

I calculated this digest directly from the current six package files using the registered serialization convention. It agrees exactly with the worker constant, the in-memory mechanism manifest and the genuine Route R worker record.

The digest differs from `cbaf2d55...`, recorded in the Cycle-1 repair report. The current digest identifies the subsequent upper-reference-aligned implementation.

All ten v7.2 Python files remain untracked. The five older untracked cluster archives remain present and predate this build. Both protected v7.1 directories have empty tracked diffs.

An initial Git invocation reported apparent deletions in older OR-v7 and OR-v10 result directories. Independent filesystem inspection established that all 62 referenced files exist. Subsequent ordinary Git inspection and inspection with index preloading disabled both returned empty diffs and exit code zero.

### 1.2 Independent pytest execution

I executed the requested command with single-threaded numerical libraries, `PYTHONPATH=s_hetmoo_2026`, bytecode generation disabled and pytest cache writes disabled.

```text
pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v
```

Actual terminal result:

```text
============================= 51 passed in 19.19s =============================
```

| Property | Result |
|---|---:|
| Collected | 51 |
| Passed | **51** |
| Failed | 0 |
| Errors | 0 |
| Warnings | 0 |
| Exit code | **0** |

The suite ran under Python 3.13.12 and pytest 9.0.3. No missing external fixture prevented execution.

The ten additional Cycle-1 regression cases, counting parametrizations, passed alongside the original suite.

### 1.3 Frozen dependencies and mechanism manifest

I independently retrieved the frozen dependency registry from the specified Git HEAD and compared its 55 registered dependency digests against current file contents. Every dependency matched.

I then constructed the mechanism panel entirely in memory and compared its experiment identities against an independently specified Cartesian product.

| Property | Verified result |
|---|---:|
| Problems | 3 |
| Budgets | 300, 800 |
| Problem-budget cells | 6 |
| Mechanism arms | 11 |
| Development seeds | 100–104 |
| Runs per seed | 66 |
| Generated items | **330** |
| Unique experiment identities | **330** |
| Unique item keys | **330** |
| Missing identities | 0 |
| Unexpected identities | 0 |
| Slurm shards | **24** |
| Shards containing 14 runs | 18 |
| Shards containing 13 runs | 6 |
| Workers per shard | 4 |
| Missing or overlapping indices | 0 |

Every production shard permits exactly the following six nodes.

```text
slurm_node001
slurm_node002
slurm_node003
slurm_node004
slurm_node005
slurm_node006
```

All 330 items have the registered OOS configuration and trace settings. The separate single-item canary is excluded from the production panel.

The registered mechanism arms agree with `workflow/ROADMAP.md`.

- `R`, `RewardOnly`, `PriceOnly`, `Control`
- `S`, `R-Joint`, `R-Joint0`
- `R-Commit`, `R-OneDraw`, `R-Gauss`, `R-Hom`

The expansion-arm registry also retains all six additional variants.

### 1.4 Seed isolation and acquisition integrity

Both seed-validation entry points rejected every confirmation seed.

| Guard | Rejected confirmation seeds |
|---|---:|
| `optimizer_v7_2.check_seed` | 20/20 |
| `runner_v7_2.check_seed` | 20/20 |

The generated manifests contain only development seeds 100–104. All genuine optimizer executions conducted during this audit used development seed 100.

Source inspection found no acquisition-time benchmark-name branching, analytic benchmark oracle access, hard-coded island coordinates or operational OOS evaluation in the acquisition implementation.

The synthetic truth and operational held-out evaluation paths remain downstream of optimizer termination in `runner_v7_2.py:401–446`.

---

## 2. P0-01 — Physical report utility canonical equivalence

**Status — CLOSED**

**Relevant implementation**

- `allocation_v7_2.py:1566–1613`
- `allocation_v7_2.py:1742–1764`
- `allocation_v7_2.py:1767–1846`
- Frozen `s_hetmoo_v3/fh_chv_kg.py:37–52,103–110`

### 2.1 Mathematical equivalence

The registered physical utility is

\[
U_\beta(S;\ell)
=
HV(F_\ell(S))
-
\frac{1-\beta}{\beta}
\sum_{i\in S\setminus F_\ell(S)}
\left[
HV(S)-HV(S\setminus\{i\})
\right].
\]

The frozen evaluator admits an objective rectangle whenever both coordinates are strictly below the upper reference point.

The current implementation uses

```python
inside = (x < 1.) & (y < 1.)
```

There is no lower-coordinate restriction.

The canonical-front construction sorts by increasing first objective and then increasing second objective. A site enters the frontier exactly when it decreases the running minimum of the second objective.

This construction applies throughout the finite-coordinate domain

\[
(x,y)\in(-\infty,1)^2.
\]

For the penalty component, the implementation reconstructs the frontier after deleting each eligible infeasible contributor and directly integrates its exclusive rectangle.

Consequently:

- Negative normalized coordinates retain their physical rectangle.
- Dominated insertions introduce no additional feasible-HV strip boundaries.
- Dominated sites remain available when deleting their dominator exposes them.
- Duplicate objective coordinates have zero individual exclusive area.
- The accumulation order is determined by objective coordinates.

The mathematical equivalence holds independently of the sign of either coordinate. The direct exclusive-area calculation also avoids the cancellation inherent in subtracting two nearly equal full hypervolumes.

### 2.2 Independent exact-arithmetic verification

I implemented an independent integer-arithmetic reference calculation in memory.

Each binary64 coordinate was converted to its exact integer ratio and scaled to a common binary denominator. A vertical sweep maintained the best feasible ordinate and the two best unrestricted ordinates. The exclusive infeasible contribution was then integrated using exact integers.

This calculation uses a different geometric construction from the production deletion-front implementation.

| Independent experiment | Reports | Maximum discrepancy from frozen v3 | Permutation failures |
|---|---:|---:|---:|
| Exhaustive three-site dyadic configurations | 67,488 | **0** | 0 |
| Random five-site configurations | 2,048 | \(3.109\times10^{-15}\) | 0 |
| Random nineteen-site configurations | 2,048 | \(5.107\times10^{-15}\) | 0 |
| **Total** | **71,584** | **\(5.107\times10^{-15}\)** | **0** |

The exhaustive configurations included negative coordinates, reference-boundary coordinates, coordinates above the reference, duplicates and every feasibility assignment.

All 67,488 dyadic reports agreed exactly with both the frozen evaluator and independent integer arithmetic.

Across the additional random configurations, the maximum discrepancy between production utility and the exact-arithmetic reference was \(1.776\times10^{-15}\).

The residual differences against the frozen implementation are ordinary floating-point evaluation differences. The eligibility rule and physical utility formula agree.

### 2.3 Negative-coordinate regression

The requested negative-coordinate witness passed directly.

| Coordinate | Feasibility | Current utility | Frozen utility |
|---|---|---:|---:|
| \((-0.1,0.3)\) | Infeasible | **−2.31** | **−2.31** |
| \((-0.1,0.3)\) | Feasible | 0.77 | 0.77 |

For the infeasible singleton,

\[
U_{0.25}
=
-3(1-(-0.1))(1-0.3)
=
-2.31.
\]

The lower-bound discrepancy identified in the Cycle-1 repair report is resolved.

### 2.4 Dominated insertions, duplicates and deletion exposure

For

\[
C=\{(0.2,0.3)\},\qquad j=(0.8,0.9),
\]

the independently reproduced results were:

| Report | Utility | One-draw gain | Two-draw gain | Adaptive rate |
|---|---:|---:|---:|---:|
| \(C\) | 0.5599999999999999 | — | — | — |
| \(C\cup\{j\}\), feasible \(j\) | 0.5599999999999999 | 0 | 0 | **0** |
| \(C\cup\{j\}\), infeasible \(j\) | 0.5599999999999999 | 0 | 0 | **0** |

The two representations now produce identical binary64 utilities.

Additional deletion and duplicate witnesses passed.

| Configuration | Result |
|---|---:|
| Infeasible singleton \((0.2,0.3)\) | −1.6799999999999997 |
| Both sites infeasible, dominated site exposed after deletion | −1.62 |
| Duplicate infeasible objective coordinates | 0 |
| Duplicate coordinates with one feasible member | 0.5599999999999999 |

The deletion-exposure result confirms that canonicalization preserves physically meaningful dominated sites.

### 2.5 Genuine tiny switching gains

I constructed the tiny-switch experiment using physical objective coordinates and calculated its utility through `report_utility`.

With

\[
\epsilon=2^{-48},
\]

the scenario-dependent utility differences were exactly

\[
+\epsilon,\quad-\epsilon.
\]

Using prior probabilities \(0.6\) and \(0.4\) and perfectly informative observations, the analytical information value is

\[
0.4\epsilon
=
1.4210854715202005\times10^{-15}.
\]

| Quantity | Independent result |
|---|---:|
| One-draw gain | \(1.4210854715202005\times10^{-15}\) |
| Two-draw gain | \(1.4210854715202005\times10^{-15}\) |
| Adaptive rate | \(1.4210854715202005\times10^{-15}\) |
| Error against analytical value | **0** |

The repair preserves genuine small gains without imposing a blanket positive-rate tolerance.

### 2.6 Full Het-RZDT2 Route R verification

I executed a fresh registered Route R worker locally with the following configuration.

| Parameter | Value |
|---|---|
| Problem | Het-RZDT2 |
| Budget | 800 |
| Seed | 100 |
| Method | `FH-HetKG-R` |
| Production scenarios | 32 |
| Milestone resolution | 64 |
| BLAS threads | 1 |

For each positive selection, I intercepted the actual frozen scenario draws, report library and paid-report availability before the worker proceeded.

For the selected job, I independently computed the exact physical utility of every distinct available report in every positive-mass scenario.

The zero-gain witness was

\[
\exists S_0\in\mathcal R_j(0)
\quad\text{such that}\quad
U_\beta(S_0;\ell)
=
\max_{S\in\mathcal R_j(1)}U_\beta(S;\ell)
\quad\forall\ell.
\]

A paid report satisfying this condition remains optimal after every possible Bayesian update. Its attainable information gain is exactly zero.

#### Actual trajectory results

| Diagnostic | Independently measured result |
|---|---:|
| Search evaluations | **800** |
| Unique sites | 317 |
| Replications | 483 |
| Scheduled audits | 23 |
| Acquisition decisions | **532** |
| Positive selections | **356** |
| Zero-rate exploration decisions | 176 |
| Positive selections below \(10^{-10}\) | 72 |
| Positive-selection scenarios examined | 11,392 |
| Exact report-utility evaluations | 64,416 |
| Positive selections involving eligible negative-coordinate draws | 161 |
| Maximum utility error against exact arithmetic | \(2.22045\times10^{-16}\) |
| Fictitious positive selections | **0** |
| Instrumented versus recorded decision mismatches | **0** |
| Inference exceptions | 0 |
| Support failures | 0 |
| Unresolved admissions | 0 |
| Terminal recommendations | 26 |
| Truly feasible recommendations | 26 |
| Terminal \(U_\beta\) | 0.5333722222222221 |
| Worker record validation | **Passed** |

The smallest retained positive rate was approximately \(3.9741\times10^{-131}\).

The decisive comparison is:

| Implementation | Decisions | Proven fictitious positive selections |
|---|---:|---:|
| Original implementation, previous audit | 439 | 107 |
| Current upper-reference-aligned implementation, fresh independent run | 532 | **0** |

The fresh trajectory has a different decision history from both the original implementation and the intermediate lower-bounded repair. The current result establishes **0/356 positive selections with the original zero-gain witness**, equivalent to **0/532 total decisions**.

**P0-01 is closed.**

---

## 3. P0-02 — Paid-site terminal and checkpoint calendar binding

**Status — CLOSED**

**Relevant implementation**

- `runner_v7_2.py:159–259`
- `runner_v7_2.py:305–322`
- `analyze_v7_2_dev_on_hpc.py:63–78`

### 3.1 Calendar reconstruction

The worker now maintains both the chronological site-identity dictionary and the first physical payment step associated with each coordinate.

For every terminal or checkpoint recommendation set, the validator requires:

\[
|\operatorname{unique}(X_{\mathrm{rec}})|
=
|X_{\mathrm{rec}}|
=
n_{\mathrm{rec}},
\]

and

\[
t_{\mathrm{first}}(x)\le t_{\mathrm{report}}
\quad\forall x\in X_{\mathrm{rec}}.
\]

The implementation reconstructs payment order through initialization, scheduled audits and ordinary acquisition episodes.

The checkpoint schedule is separately compared with the registered evaluation protocol.

### 3.2 Genuine-record mutation tests

Seven genuine worker records were generated and JSON-round-tripped entirely in memory.

The controls included traced and untraced operational workers and a traced Het-RZDT2 worker with multiple terminal recommendations.

All seven unmodified controls passed both validation entry points.

For coordinate substitutions, OOS totals were reconciled where necessary so that an unrelated accounting discrepancy could not conceal a failed chronological membership check.

| Mutation | Cases | Worker rejected | Analyzer rejected |
|---|---:|---:|---:|
| Unpaid terminal coordinate | 6 | 6 | 6 |
| Duplicate terminal coordinate, preserving `n_rec` | 1 | 1 | 1 |
| Unpaid checkpoint coordinate | 15 | 15 | 15 |
| Future-paid coordinate at an earlier checkpoint | 15 | 15 | 15 |
| Duplicate checkpoint coordinate | 4 | 4 | 4 |
| **Total** | **41** | **41** | **41** |

The future-payment tests covered actual checkpoints at evaluation counts 12, 19, 26, 34 and 41.

The genuine traced Het-RZDT2 record had eight terminal recommendations, allowing duplicate-coordinate substitution without changing recommendation cardinality.

**Rejection rate — 100% at both validation entry points.**

The existing calendar regression tests covering site identity, episode delivery, released capacity and audit timing also passed.

**P0-02 is closed.**

---

## 4. P0-03 — OOS physical accounting and strict feasibility consistency

**Status — CLOSED**

**Relevant implementation**

- `runner_v7_2.py:129–156`
- `runner_v7_2.py:305–359`
- `analyze_v7_2_dev_on_hpc.py:63–92`
- Frozen `s_hetmoo_v3/runner_v3.py:131–159`

### 4.1 Physical cost accounting

For untraced operational records, the implementation enforces

\[
N_{\mathrm{OOS}}
=
N_{\mathrm{OOS,final}}
=
n_{\mathrm{rec}}n_{\mathrm{OOS}},
\]

and

\[
N_{\mathrm{physical}}
=
B+N_{\mathrm{OOS}}.
\]

For traced records, it reconstructs the deduplicated union of terminal and checkpoint recommendations.

\[
N_{\mathrm{OOS}}
=
n_{\mathrm{OOS}}
\left|
X_{\mathrm{final}}
\cup
\bigcup_t X_t
\right|.
\]

This agrees with the frozen evaluator, which evaluates each distinct recommended design once using the common held-out scenario stream.

The three genuine traced operational controls produced the following counts.

| Worker | Final OOS evaluations | Union OOS evaluations |
|---|---:|---:|
| Microgrid R-Joint | 1,000 | 4,000 |
| Microgrid R-Joint0 | 1,000 | 4,000 |
| ED-Staff R | 1,000 | 3,000 |

All three valid records passed.

### 4.2 Strict feasibility

Both operational problems have \(\alpha=0.05\).

The worker now verifies

\[
n_{\mathrm{feas,strict}}
=
\sum_{i=1}^{n_{\mathrm{rec}}}
\mathbf 1\{\widehat p_{\mathrm{viol},i}\le 0.05\},
\]

\[
n_{\mathrm{OOS,viol}}
=
n_{\mathrm{rec}}-n_{\mathrm{feas,strict}},
\]

and, for a nonempty recommendation set,

\[
\left|
\mathrm{CVR}_{\mathrm{strict}}
-
\frac{n_{\mathrm{OOS,viol}}}{n_{\mathrm{rec}}}
\right|
\le 10^{-12}.
\]

All six independent controls with violation probability exactly equal to 0.05 were accepted as strictly feasible.

### 4.3 Genuine operational-record mutations

The six genuine operational controls covered both simulator families, fitted and fixed-zero copula variants, and traced and untraced evaluation.

Each used B=48, development seed 100 and 1,000 held-out draws per design.

| Mutation | Cases | Worker rejected | Analyzer rejected |
|---|---:|---:|---:|
| `oos_evals = 0` | 6 | 6 | 6 |
| Zero OOS count with compensating physical total | 6 | 6 | 6 |
| `oos_final_evals = 0` | 6 | 6 | 6 |
| Incorrect `total_physical_evals` | 6 | 6 | 6 |
| Incorrect union count with compensating total | 6 | 6 | 6 |
| Probability crossing the strict feasibility boundary | 6 | 6 | 6 |
| Incorrect strict feasible count | 6 | 6 | 6 |
| Incorrect integer violation count | 6 | 6 | 6 |
| Incorrect strict CVR | 6 | 6 | 6 |
| Jointly altered counts and CVR contradicting probabilities | 6 | 6 | 6 |
| **Total** | **60** | **60** | **60** |

**Rejection rate — 100% at both validation entry points.**

The historical comparator branch of the analyzer independently rejected **30/30** applicable mutations on the untraced operational controls.

The bound analyzer invokes the worker's shared record validator. Its historical branch invokes the shared budget and CVR checks while preserving a supplied integer violation count.

The exact rational seed-level CVR aggregation regression also passed.

**P0-03 is closed.**

---

## 5. P1-01 — Balanced antithetic common Sobol net

**Status — CLOSED**

**Relevant implementation**

- `surrogate_v7_2.py:2095–2175`
- `allocation_v7_2.py:1806–1846`

### 5.1 Expert-conditional balance

The corrected two-expert construction uses the same antithetic Gaussian net under both active experts.

For \(L=2K\),

\[
Z_G=Z_T=Z,
\]

where the rows of \(Z\) occur in pairs \(z,-z\).

The scenario weights are

\[
w_{G,\ell}=\frac{w_G}{K},
\qquad
w_{T,\ell}=\frac{w_T}{K}.
\]

Therefore,

\[
\sum_{\ell\in G}w_\ell=w_G,
\qquad
\sum_{\ell\in T}w_\ell=w_T,
\]

and every Gaussian coordinate has zero conditional mean under each expert.

I independently reconstructed the scrambled antithetic net on the first actual Het-RZDT2 B=800, seed-100 Route R menu, containing 12 distinct sites.

| Diagnostic | L=32 | L=64 |
|---|---:|---:|
| Gaussian coordinates examined | 1,024 | 1,024 |
| Rows per active expert | 16 | 32 |
| Maximum absolute conditional mean under G | **0.0** | **0.0** |
| Maximum absolute conditional mean under T | **0.0** | **0.0** |
| Common net identical across experts | Yes | Yes |
| Expert mass preserved | Yes | Yes |
| Objective draws identical across experts | Yes | Yes |

The measured means satisfy the requested \(10^{-13}\) bound exactly.

Five additional active expert-weight pairs were checked, including \((0.03,0.97)\), \((0.99999,0.00001)\) and \((0.375,0.625)\).

The single-active-expert branch correctly uses the full antithetic net under the registered \(10^{-12}\) cutoff.

### 5.2 Cross-site posterior feature coupling

The production drawing rule retains the shared posterior feature construction,

\[
f_i^{(\ell)}
=
m_i+W_i Z_{\mathrm{shared}}^{(\ell)}
+\sqrt{d_i}\,\epsilon_i^{(\ell)}.
\]

The shared coefficient draw is reused across sites. Distinct site-specific residuals represent the FITC residual component.

The tilted constraint endpoint additionally uses its shared nuisance draw and the corresponding regression adjustment.

Independent reconstruction produced:

| Verification | Maximum discrepancy |
|---|---:|
| Cross-site objective sample covariance | \(1.70\times10^{-17}\) |
| Constraint latent location and scale | \(8.89\times10^{-16}\) |
| Repeated-site draw equality | 0 |
| Site-order permutation discrepancy | 0 |

The current report, alternative report and retained candidate jobs are evaluated on one common scenario construction.

The original expert-index aliasing defect is eliminated.

### 5.3 Remaining resolution sensitivity

The fresh full Route R trajectory recorded five frozen-menu comparisons.

| Evaluation step | L=32 and L=64 selected the same root |
|---:|---|
| 31 | Yes |
| 80 | No |
| 401 | No |
| 601 | Yes |
| 798 | Yes |

Root agreement was **3/5**.

The independent balance and covariance checks establish that the original conditional-mean and cross-site coupling defects are absent. Finite-scenario resolution remains an empirical concern for the mechanism panel.

The current evidence does not establish that every remaining root disagreement is a near-tie.

**P1-01 is closed.**

---

## 6. P1-02 — Incremental copula fitting

**Status — CLOSED for the specified 720-update runtime and terminal-accuracy criteria**

**Relevant implementation**

- `allocation_v7_2.py:1627–1712`
- `optimizer_v7_2.py:677–684`

### 6.1 Incremental likelihood and refinement

For completed eligible first symbols, the fitted objective is

\[
\mathcal L_E(\rho)
=
\sum_{e=1}^{E}
\log\left[
\sum_{\ell=1}^{L}
w_{e,\ell}
p_{e,\ell}(z_e;\rho)
\right].
\]

The implementation maintains 39 cumulative likelihood values over

\[
\rho_k=-0.95+0.05k,\qquad k=0,\ldots,38.
\]

Each update evaluates only the new episode's contribution.

The refinement uses the likelihood score in Fisher coordinates,

\[
\eta=\operatorname{atanh}(\rho),
\]

with a local quadratic interpolation constrained by the integrated likelihood change over the winning interval.

The full-history array reconstruction and repeated full-history optimization responsible for the previous runtime finding have been removed.

### 6.2 Independent accuracy and runtime measurements

The principal independent comparison used a bivariate Gaussian CDF implementation based on `scipy.special.owens_t` and full-history bounded `minimize_scalar`.

The original controlled fixture and a separate unequal-weight fixture both passed.

| Diagnostic | L=32, seed 514 | L=64, independent seed 9231 |
|---|---:|---:|
| Completed updates | 720 | 720 |
| Incremental fitting time | **0.2773104 s** | **0.4123200 s** |
| Average update time | 0.3852 ms | 0.5727 ms |
| Absolute correlation error | \(5.163\times10^{-6}\) | \(3.844\times10^{-6}\) |
| Absolute total log-likelihood error | \(1.453\times10^{-9}\) | \(7.968\times10^{-10}\) |
| Required correlation error | \(<10^{-3}\) | \(<10^{-3}\) |
| Required likelihood error | \(<10^{-4}\) | \(<10^{-4}\) |
| Required elapsed time | \(<2\) s | \(<2\) s |
| Result | **PASS** | **PASS** |

For the original L=32 fixture, the independently measured estimates were

\[
\widehat\rho_{\mathrm{incremental}}
=
0.20826957279846603,
\]

\[
\widehat\rho_{\mathrm{full}}
=
0.2082747355273177.
\]

The maximum independently measured discrepancy across all 39 cumulative grid values was \(1.592\times10^{-12}\).

Two additional 720-update experiments using positively correlated generated symbols also satisfied both accuracy thresholds.

| Generating correlation | Elapsed time | Absolute correlation error | Absolute log-likelihood error |
|---:|---:|---:|---:|
| 0.890 | 0.2459 s | \(2.883\times10^{-5}\) | \(6.153\times10^{-8}\) |
| 0.925 | 0.2503 s | \(5.425\times10^{-5}\) | \(2.356\times10^{-7}\) |

The original quadratic runtime bottleneck is resolved.

### 6.3 Strict first-draw prequential causality

The source and execution traces agree on the update order.

1. Construct the predictive experiment using the previously fitted correlation.
2. Observe the first physical draw of the selected episode.
3. Score that symbol using the preceding correlation.
4. Add the completed first-symbol contribution to the cumulative likelihood.
5. Refine the correlation for subsequent episodes.

Additional episode draws do not contribute additional copula training observations. Exploration and scheduled audit draws are excluded.

| Genuine optimizer check | Eligible first symbols | Eligible physical draws | Fitted updates |
|---|---:|---:|---:|
| Microgrid B=64 R-Joint | 41 | 45 | 41 |
| Het-RZDT2 B=80 R-Joint | 45 | 60 | 45 |
| Microgrid B=800 R-Joint | 636 | 736 | 636 |

The B=800 Microgrid run additionally contained five exploration episodes and 23 scheduled audits.

Its independently reconstructed cumulative prequential score agreed within \(1.42\times10^{-14}\).

The R-Joint0 control retained exactly zero fitted history, zero correlation and zero copula log-score gain.

No future-outcome leakage or episode-length weighting bias was identified.

### 6.4 Registered-budget accuracy

Additional genuine mechanism configurations were executed locally using development seed 100.

| Problem | Budget | First symbols | Incremental terminal \(\rho_c\) | Full-history optimum | Absolute error |
|---|---:|---:|---:|---:|---:|
| ED-Staff-24 | 300 | 193 | 0.95 | 0.95 | 0 |
| Microgrid-BESS-24 | 300 | 252 | 0.95 | 0.95 | 0 |
| Het-RZDT2 | 300 | 172 | −0.1237717012 | −0.1237718161 | \(1.149\times10^{-7}\) |
| Microgrid-BESS-24 | 800 | 636 | 0.95 | 0.95 | 0 |

The registered B=300 Het-RZDT2 experiment also permitted 123 interior-prefix comparisons. The largest absolute correlation discrepancy was \(1.659\times10^{-5}\).

For ED-Staff-24 B=300, the largest discrepancy among the two interior-prefix estimates was \(4.206\times10^{-4}\).

Microgrid B=800 required **0.589178 seconds** of cumulative fitting time including instrumentation. Its terminal likelihood matched the endpoint-inclusive full-history optimum exactly.

**The original P1-02 runtime defect is closed.** An additional short-history interpolation limitation is recorded in Section 8.

---

## 7. P2-01 and P2-02 — Numerical edge corrections

### 7.1 P2-01 — Singular deterministic-scale crossing

**Status — CLOSED**

**Relevant implementation**

- `surrogate_v7_2.py:1425–1436`
- `allocation_v7_2.py:724–732`

The independent singular-support experiment used

\[
u=1.125,\qquad b=z_\alpha,
\]

with the rank-one loading

\[
(1,0,-1.125,0).
\]

The innovations cancel exactly in the feasibility margin,

\[
u(\mu-\tau)+b-z_\alpha=0.
\]

Under the registered weak feasibility inequality, the corresponding admission probability is one.

| Diagnostic | Verified result |
|---|---:|
| Scalar admission probability | **1.0** |
| Log complement | \(-\infty\) |
| Total feasible atom mass | **1.0** |
| Total infeasible atom mass | **0.0** |
| Finite feasible atoms | 12 |
| Finite infeasible atoms | 0 |

Moving the cancelling offset one representable increment above the equality returned 0.0. Moving it below returned 1.0.

The scalar admission calculation and atom construction now agree on the deterministic singular case.

### 7.2 P2-02 — Subnormal RewardOnly fallback

**Status — CLOSED**

**Relevant implementation**

- `allocation_v7_2.py:1365–1397`
- `allocation_v7_2.py:1757–1764`

The corrected log-domain branch retains child-wise report switching contrasts before probability weighting.

For a report that remains optimal throughout the count experiment,

\[
\Delta_{\mathrm{switch}}=0
\]

at every child. This property is preserved when a symbol probability underflows in ordinary binary64 arithmetic.

I independently tested two never-switch utility configurations at horizons three and eight with

\[
\log P=-790.
\]

| Diagnostic | H=3 | H=8 |
|---|---:|---:|
| Ordinary binary64 symbol probability | 0 | 0 |
| Maximum absolute fixed gain | **0.0** | **0.0** |
| RewardOnly integer-planning gain | **0.0** | **0.0** |
| Log acquisition value | \(-\infty\) | \(-\infty\) |

The previous spurious gain of approximately \(4.17\times10^{-17}\) was eliminated.

**Both original P2 findings are closed.**

---

## 8. Additional finding and audit limitations

### P2-03 — Short-history copula interpolation can exceed the terminal correlation tolerance

**Severity — P2, non-blocking**

**Location — `allocation_v7_2.py:1695–1712`**

The extended copula audit identified a minor qualification to an unrestricted per-update accuracy claim.

On a genuine Microgrid-BESS-24 B=64, seed-100 R-Joint trajectory, three of 41 intermediate fitted correlations exceeded the \(10^{-3}\) correlation-error threshold.

The largest discrepancy occurred after the sixteenth eligible first symbol.

| Quantity | Value |
|---|---:|
| Incremental correlation | 0.88859420 |
| Full-history optimum | 0.89135923 |
| Absolute correlation difference | **0.00276503** |
| Absolute log-likelihood difference | \(1.13\times10^{-6}\) |

The affected prefixes were 16–18. I independently repriced the three subsequent menus using the full-history estimates.

| Decision comparison | Result |
|---|---:|
| Affected menus repriced | 3 |
| Selected jobs changed | **0** |
| Stopping-mask decisions changed | **0** |

The discrepancy occurs in a short integration budget outside the registered mechanism panel. All controlled 720-update tests and all independently examined registered terminal estimates satisfied the requested accuracy tolerances.

The consequence is limited to the precision claim for individual intermediate estimates. There is currently no demonstrated mechanism-decision consequence.

I recommend retaining this witness as a numerical regression case if future work requires a uniform per-update correlation guarantee. It does not justify reinstating full-history fitting or delaying Phase 1.

### Other limitations

- **Scenario resolution.** The fresh Route R trajectory exhibited 3/5 agreement between L=32 and L=64. The original expert-aliasing defect is closed. Five milestone comparisons cannot establish general decision stability.
- **Historical trajectory.** The independent full run examined the current upper-reference-aligned policy. I did not reconstruct all 439 historical frozen menus from the superseded implementation.
- **Confirmation isolation.** No confirmation experiment was executed during this audit. Both guards rejected all 20 prohibited seeds, and the inspected manifests contain only development seeds. No remote execution history was queried.
- **Scientific validation.** This audit establishes implementation readiness within the requested scope. The 330-run mechanism panel, paired scientific comparisons and subsequent confirmation criteria remain unevaluated.

---

## 9. Final disposition

| Original finding | Independent disposition |
|---|---|
| P0-01 — Physical report equivalence | **CLOSED** |
| P0-02 — Paid-site and checkpoint binding | **CLOSED** |
| P0-03 — OOS accounting and strict feasibility | **CLOSED** |
| P1-01 — Expert-conditional Sobol aliasing | **CLOSED** |
| P1-02 — Quadratic copula-fitting bottleneck | **CLOSED** |
| P2-01 — Singular crossing inconsistency | **CLOSED** |
| P2-02 — Subnormal RewardOnly false gain | **CLOSED** |
| Additional P2-03 — Short-history copula interpolation | Minor, non-blocking |

The three original blocking defects have been independently reproduced in their corrected forms and passed the relevant regression checks.

The current build is **cleared for the Phase-1 Mechanism Panel**. The verified source digest below identifies the implementation covered by this decision.

No bundle was exported, no files were changed, no commit or push was performed, and no HPC task was submitted.

## Final structured summary

| Required field | Verified result |
|---|---|
| **VERDICT** | **PASS** |
| **P0 Count** | **0** |
| **P1 Count** | **0** |
| **P2 Count** | **1 — P2-03** |
| **V72_SOURCE_SHA256** | `e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645` |
| **Phase-1 Mechanism Panel dispatch** | **CLEARED** |