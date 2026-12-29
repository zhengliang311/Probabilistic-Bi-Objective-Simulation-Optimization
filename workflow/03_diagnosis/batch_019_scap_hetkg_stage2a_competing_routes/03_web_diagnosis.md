05_plan_fidelity_and_integrity_audit(20261229-135026).md文档mean_proposals.py代码variance_event.py代码acquisition_report.py代码

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b]

Continue our SCAP-HetKG thread (same repository https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization, branch codex/shetmoo-stage3-20261124, pushed HEAD 8e285b9; Stage-1 build 1d77876 passed independent read-only Codex audits P0=0/P1=0, 101+N=800 pytest -W error, and 16/16 Lean 4.37.1 kernel-checked theorems with 0 sorry).

We just completed the full 300/300 Stage-2A Slurm-lease competing-route pilot (SCAP-A vs SCAP-B vs SCAP-C across 20 cells x dev seeds 100..104; confirmation seeds 300..319 remain 100% sealed). Attached are the complete Tier-W Dossier (`05_plan_fidelity_and_integrity_audit.md`) with all 300-run metrics + forensic root-cause telemetry, alongside the three core solver modules (`mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, total package 1,099 LOC).

Headline reality check: SCAP-A already dominates Het-RZDT2 (HVr 0.973 -> 0.992, CVR 0.00-0.01), wins ED-Staff-24 B=500 (+0.2366, CVR=0.00) and Microgrid-BESS-24 B=300/500, and runs 10x-30x faster than baselines (47.3s mean), BUT only beats the best of all 6 frozen baselines on 6/17 cells, losing cleanly on HD-Nonlin-20, HD-Skewed-20, HD-Spectral-30, Homo-Null-20, and Microgrid-BESS-24 B=800.

Our read-only forensic probes uncovered three concrete root causes:
1. Revisit starvation (`0-13/500` revisit calls; `94/94 = 100%` fresh-opening preemption in `Plan.greedy` line 156 + structural opening bias -> winner's-curse `15-23%` CVR on `n=1` front sites even on homoscedastic Gaussian `Homo-Null-20`).
2. `14.6x-85.0x` variance overestimation in quiet feasible regions on `HD-Nonlin-20` and `4.2x-45.7x` on `HD-Spectral-30` from arithmetic-scale `2*root` shrinkage (ruining the GP nugget and causing a 23-nat Gaussian log-loss penalty on pure Gaussian `HD-Spectral-30`).
3. `Plan` vs `Event` tail-belief disconnect on heavy-tailed `Microgrid-BESS-24` (`43/406` truly feasible visited sites at `B=500 s=101`, `77%` at `n=1`, `p_max=0.0008`, while seeds that pass admission score `HV=0.023-0.026, U_cov=+0.016-0.017, CVR=0.00`).

Please reply in English with:
(1) Forensic critique of our 3 root causes and any 4th structural flaw you spot in the attached 3 Python files (e.g., MeanModel fixed scale/menu, SCAP-C's ED-Staff-24 B=300 collapse, Plan discovery vs risk scaling).
(2) At least TWO concrete, lean, mathematically principled, Theorem-1..4-preserving architectural solutions (strictly keeping core LOC <= 1,100, zero heuristic bloat, zero oracle leakage) with exact equations and minimal diffs across `variance_event.py`, `acquisition_report.py`, and `mean_proposals.py`, plus your explicit recommendation on Route A vs Route C (`CAP` vs `HP`).
(3) Concrete quantitative Go/No-Go gate for a Stage-2A-R2 verification pilot (seeds 100..104) before advancing to Stage-2B (`NoCrossSiteVar` + 5 matched ablations).

# SCAP-HetKG Stage-2A — Independent AE Ruling

**Verdict: CONDITIONAL_GO_STAGE_2A_R2 · HOLD_STAGE_2B**

I recommend retaining **SCAP-A as the operational incumbent and SCAP-C as the structural challenger**, with a common repair to variance estimation, tail calibration and acquisition. Retire B from the live competition for now.

Your forensic investigation has identified three genuine mechanisms. However, the evidence does not establish that they explain all eleven losing cells. I found an additional structural limitation that makes a pure CAP solution particularly difficult to defend as the universal winner.

I have prepared a full mathematical review, two alternative implementation patches, executable checks and a quantitative pilot gate.

| Deliverable | Purpose |
| --- | --- |
| SCAP_R2_Review.md | Complete AE report, derivations, theorem obligations and verification protocol |
| SCAP_R2_Now.patch | **Recommended architecture**, 1,098 core LOC |
| SCAP_R2_Horizon.patch | Competing integrated-horizon architecture, 1,100 core LOC |
| SCAP_R2_Checks.py | Executable mathematical and isolation checks |
| SCAP_R2_Gate.py | Automated development outcome gate |
| SCAP_R2_Targets.csv | Exact thresholds for all 20 cells |

Both patches modify only the three requested modules. I verified their application and reverse application against the pinned source and ran the supplied fixed-input checks under -W error. The patches are mutually exclusive.

---

## 1. Forensic reassessment

I verified the attached modules against [HEAD 8e285b9](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b) and recomputed the 60 route-cell means from the 300 seed-level records.

### 1.1 Four headline results require qualification

| Finding | Independent interpretation |
| --- | --- |
| A beats all six baselines on 6/17 cells | Mathematically correct under mean utility. Microgrid-300 consists of five empty reports. A has **5/17 positive-service wins**. |
| ED-500 achieves +0.2366 | This is the utility level. The improvement over the strongest baseline is +0.00786. |
| C improves Spectral-300 HVr by 0.1705 | Approximately **94.3% of that improvement** comes from avoiding A's zero-HV outcome on seed 101. |
| C collapses on ED-300 | C actually beats A on 3/5 seeds. Seed 103 produces an exceptionally destructive outcome of −0.782108. |

C's overall mean utility advantage over A is only **0.000987**, while its operational disadvantage is **0.040952**.

The five paired seeds do not establish a stable overall winner.

### 1.2 Root cause 1 — Revisit starvation is genuine

**Confirmed.** I also withdraw my earlier unconditional fresh-first recommendation.

The critical defect is the interaction between fresh-first execution and receding-horizon replanning. An opening anywhere in the funded plan can displace a repeat indefinitely.

However, removing the two offending lines addresses only the execution priority.

The existing planning objective is

$$
J(\mathbf n)=D_{\rm miss}(\mathbf n)
+\frac{1}{4\beta}
\sum_i A_i e^{-z_i^2/2}
\sqrt{\frac{v_i^g(\mathbf n)}{v_i^g(0)}}.
$$

With $\beta=.25$, the risk coefficient already equals one. The discovery implementation removes previously covered target mass correctly.

**I would reject multiplying the repeat value by another factor of three.** The mathematical issue is the looseness of the uncertainty bound and the acquisition menu.

In particular:

- The risk sum includes overlapping and ultimately irrelevant candidates.
- The current comparison distinguishes pairs from singleton combinations. It can entirely miss the opening-versus-revisit decision.
- The 16 paid planning slots can all be consumed by existing report members, excluding admission challengers.
- The reported convexity gap describes the funded plan before the KG intervention.

A simple analytical example makes the problem clear. For an isolated rectangle, let $\rho$ denote the fraction of latent variance resolved by an observation. Under the Gaussian planning experiment,

$$
p'(Z)=
\Phi\left(
\frac{\Phi^{-1}(p)+\sqrt{\rho}Z}
{\sqrt{1-\rho}}
\right).
$$

The exact expected incremental reporting value per unit area is

$$
I(p,\rho,d)=
E[(4p'(Z)-3)_+]-d(4p-3)_+,
$$

where $d=1$ for a previously paid site.

At $\rho=.5$, numerical integration gives:

| Candidate | Expected value per unit area |
| --- | --- |
| Revisit with $p=.78$ | **0.322405** |
| Opening with $p=.50$ | 0.125000 |
| Opening with $p=.0008$ | $2.81\times10^{-8}$ |

An uncertain admitted incumbent can therefore be substantially more valuable than an opening. The reoptimized coverage DP should determine this comparison.

### 1.3 Root cause 2 — Arithmetic shrinkage is only part of the problem

Write $u=T/K$ for the leaf contrast average and $R$ for the pooled root.

The existing estimator satisfies

$$
\frac{\tilde v_x}{v_x}
=
\frac{K}{K+2}\frac{u}{v_x}
+
\frac{2}{K+2}\frac{R}{v_x}.
$$

This separates two mechanisms:

1. Within-cell approximation error, $u/v_x$.
2. Contamination from the pooled root.

For a root-only A fit, $u=R$. Changing the shrinkage center to a local average makes no difference whatsoever.

More importantly, the [actual HD-Nonlin generator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b/s_hetmoo_2026/benchmarks/synthetic_suite.py#L183-L211) permits a useful impossibility result.

#### Proposition — CAP approximation floor on HD-Nonlin

The physical constraint log variance is

$$
\log v_3(x)=
C+2.5u_0+0.9u_1+2.7u_5-1.9u_6.
$$

Its total log range is 8.

The current depth-two tree can split at most two axes along any root-to-leaf path. Following the wider child on each split leaves a cell with log-variance range at least

$$
8-\frac{2.7+2.5}{2}=5.4.
$$

The same bound holds for repeated splits on the 11-level lattice, as detailed in the report.

Consequently, every shared constant estimator on that leaf satisfies

$$
\boxed{
\sup_{x\in C}
\max\left\{
\frac{\hat v_C}{v_x},
\frac{v_x}{\hat v_C}
\right\}
\ge e^{2.7}
\approx14.88.
}
$$

This holds even with infinite contrast data.

It is a worst-case whole-lattice result. It does not establish the observed median error or a corresponding frontier loss.

**Nevertheless, it is a decisive reason to retain Route C.**

### 1.4 Root cause 3 — The Event model itself can become admission-incompetent

The proposed Plan–Event alignment is necessary. Its success depends on repairing Event first.

With a clipped logistic predictor, slope $-.4$, and standardized margin bounded by six,

$$
\min_z(\beta_0-.4z)=\beta_0-2.4.
$$

Since

$$
\operatorname{logit}(.05)=-2.9444,
$$

whenever $\beta_0>-.5444$, the expert cannot even reach median feasibility under its current coefficient-based design classification.

Additional replication may fail to overcome this constraint.

There is another fundamental limitation. For a coherent posterior probability $p=.0008$,

$$
\Pr(p'\ge .75\mid\mathcal H_t)
\le\frac{.0008}{.75}
=0.001067.
$$

With 32 scenarios, the probability of observing even one crossing is at most approximately 3.4%.

Consequently, simply forcing Plan to copy this pessimistic probability can worsen starvation.

Also, the existing Hoeffding guard has half-width approximately 0.1062 even at the most favorable arrival index and 800 replications. It cannot positively certify a 5% chance constraint at these budgets.

The finite-budget admission procedure remains model-based.

### 1.5 Fourth structural defect — Irreversible false splitting

This is particularly concerning for the proposed partitioning contribution.

| Homo-Null | A accepted splits | C accepted splits |
| --- | --- | --- |
| 300 | 2.2 | 3.0 |
| 500 | 5.8 | 6.0 |
| 800 | **8.0** | **8.4** |

The maximum is nine.

The forward validation panel counts 16 contrast degrees globally, potentially very few inside the nominated node. Any positive forward gain can permanently accept a split.

A accepted **80 splits across 15 homoscedastic runs**.

A median variance ratio of 1.03 does not establish that the partition discovery mechanism is statistically reliable.

---

## 2. Recommended architectural repairs

Both supplied patches implement the following common inference layer.

### 2.1 Replace arithmetic shrinkage with bounded local influence

Define

$$
u_C=\max(T_C/K_C,10^{-12}),
\qquad
m_C=\frac{2Ru_C}{R+u_C}.
$$

Use the existing root fallback for an empty cell and set

$$
\boxed{
\tilde v_C=\frac{T_C+2m_C}{K_C+2}.
}
$$

The harmonic center minimizes the sum of the two reverse-direction Gaussian KL divergences from a common fitted variance to the local and pooled variances.

It provides the deterministic guarantee

$$
\left|\frac{\tilde v_C}{u_C}-1\right|
\le\frac{2}{K_C+2}
$$

whenever the local average exceeds the numerical floor.

For $K=6$, $u=10^{-4}$, $R=.05$:

| Estimator | Fitted variance | Inflation relative to local average |
| --- | --- | --- |
| Current | 0.012575 | 125.75× |
| Proposed | 0.00012490 | **1.249×** |

Apply the same center in split nomination and channel fitting.

For Route A, retain the closed-form working inverse-gamma distribution. For B/C, freeze the empirical centers before optimization and retain

$$
\mathcal L=
\frac12\sum_j
(k_j\eta_j+T_je^{-\eta_j})
+\sum_C(a_C+m_Ce^{-a_C})
+\frac12\|b\|^2.
$$

The Hessian remains strictly positive definite. Theorem 2 permits a data-dependent center, with its explicit center-error term retained.

The bound controls direct shrinkage contamination. Within-cell heterogeneity remains a separate error source.

### 2.2 Replace positive-gain split acceptance with forward likelihood evidence

Freeze nominated child forecasts $v_j$. Accumulate at least 16 additional contrast degrees **inside the nominated node**.

For the forward panel, let

$$
u_*=\frac{\sum_jT_j}{\sum_jk_j}.
$$

Accept the $l$-th test in an output only if both children appear and

$$
\sum_j
\left[
k_j\log\frac{u_*}{v_j}
+T_j\left(\frac1{u_*}-\frac1{v_j}\right)
\right]
>
2\log\frac{3l(l+1)}{.05}.
$$

Under a constant Gaussian variance null, the denominator uses the maximized null likelihood. It dominates the likelihood under the true common variance.

The resulting evidence ratio is bounded by a likelihood-ratio martingale. Allocating error across attempts and outputs provides run-level false-split control.

This is deliberately stringent. Its potential cost is lower power on moderate heterogeneity, which R2 must measure. The Gaussian false-split guarantee does not extend automatically to operational non-Gaussian noise.

### 2.3 Replace the free logistic slope with one calibrated probit shift

Let

$$
d=\max(10^{-6},\sqrt{v+s^2}),\qquad
h=\operatorname{clip}\left(\frac{\mu-\tau}{d},-6,6\right),
\qquad r=\frac{\sqrt v}{d}.
$$

Fit a scalar correction $b$ using frozen pre-block features:

$$
\hat b=\arg\min_b
\left\{
\frac12b^2-
\sum_j\log\Phi\big[y_j(h_j+r_jb)\big]
\right\},
$$

where $y_j\in\{-1,1\}$.

This is strictly convex. High mean uncertainty naturally reduces the influence of exploration observations through $r_j$.

Let $C$ be the inverse fitted curvature. With the existing variance quadrature, the design probability becomes

$$
p_T=
\sum_l w_l\Phi\left(
\frac{\tau-\mu-(z_{1-\alpha}+\hat b)\sqrt{V_l}}
{\sqrt{s^2+V_lC}}
\right).
$$

Preserve the separate one-call forecasts, prequential mixture weights and site guard.

This model estimates a correction at the target quantile. Its ability to handle arbitrary operational tail shapes remains an empirical question.

### 2.4 Unify the planning marginals

Use the actual Event probabilities on the planning slate.

With $w_T$ the current expert weight, define

$$
z_*=z_{1-\alpha}+w_T\hat b,\qquad
t_i=\frac12z_*\sqrt{v_i},
$$

$$
K_g=M+D_tLD_t,
$$

and anchor the Gaussian planning experiment through

$$
\boxed{
g_i=-\sqrt{K_{g,ii}}\,
\Phi^{-1}(p_i^{\rm Event}).
}
$$

Numerical clipping handles endpoints.

This reproduces the current Event marginals while retaining the tractable covariance-update machinery. The tangent and future updates remain approximations.

### 2.5 Two competing acquisition architectures

|  | Architecture I — Now | Architecture II — Horizon |
| --- | --- | --- |
| Horizon allocation | Existing full-horizon $J$ | Existing full-horizon $J$ |
| Execution | Highest funded initial gain per call | Same |
| Challenger | Best opposite payment class at equal block cost | Best opposite-class executable plan with common suffix |
| KG evaluation | Immediate post-action reoptimized DP | Integrated terminal reoptimized DP |
| Core LOC | **1,098** | **1,100** |
| Principal risk | Myopic comparison | Future actions can conceal the urgency of verification |
| Recommendation | **Primary R2 candidate** | Frozen-state challenger |

For the primary architecture, let $a$ be the funded first action. Select

$$
b=\arg\min_{\substack{d(b)\ne d(a)\\r(b)=r(a)}}J([b]).
$$

Compare the actions using common scenarios and

$$
\widehat Q(u)=
\frac1{32}\sum_{\ell=1}^{32}
W^*_{O([u])}(p'_{\ell,u})-W^*_{\rm paid}(p).
$$

Retain the existing comparison frequency of every fourth optional decision.

The opposite-class comparison directly tests whether a paid verification is preferable to an opening. Neither architecture imposes a replication quota.

### 2.6 MeanModel recommendation

**Do not enlarge the kernel menu in R2.**

For fixed heteroscedastic nugget $D$,

$$
C(a)=aK+D,
$$

the negative log-likelihood derivative is

$$
2\ell'(a)=
\operatorname{tr}(C^{-1}K)
-y^\top C^{-1}KC^{-1}y.
$$

The familiar closed-form signal-scale estimator generally does not apply.

There is also a separate uncertainty issue. The paid prediction blends the GP mean with the site average while retaining the GP standard deviation. Relative to the working GP posterior, the squared risk around the blended center is

$$
s_{\rm GP}^2+
(\bar m-m_{\rm GP})^2.
$$

Measure this discrepancy before introducing additional parameters.

The supplied patches change the proposal admission boundary from .50 to .75 and preserve the mean-model menu.

---

## 3. Theorem preservation

The proposed designs preserve the main proof architecture, subject to the following qualifications.

| Result | Status |
| --- | --- |
| Theorem 1 | Mean compression and fixed-comparator arguments unchanged. |
| Theorem 2 | Substitute the empirical harmonic center in the existing simultaneous bound. Retain approximation and fit discrepancies. |
| Theorem 3 | Predictable clipped forecasting and the $\log 2$ mixture-regret identity remain valid. Rewrite the logistic-specific exposition. |
| Theorem 4 | Full-archive DP, mandatory full-support sampling, coalescing, guard and bounded blend remain unchanged. |
| Proposition 1 | Convex planning objective unchanged. Its gap applies to the pre-comparison allocation. |
| Proposition 2 | Generalize the conditioning argument to equal-cost one- or two-call prefixes, permitting an empty suffix. |

The 16 existing Lean statements are untouched. Their previous verification does not establish correctness of the revised Python implementation or the new statistical assumptions.

The full R2 warnings-as-errors suite, revised behavioral tests, N=800 test and Lean rebuild remain required before the lease.

---

## 4. Stage-2A-R2 quantitative Go/No-Go gate

### Pilot design

Run **SCAP-A-R2 and SCAP-C-R2 using Architecture I**.

- 20 cells × 5 development seeds × 2 routes.
- **200 runs, 40 five-seed shards, 104,000 online simulation calls.**
- Identical development IDs 100–104.
- Existing operational OOS banks and 1,000 evaluation draws.
- Confirmation IDs 300–319 remain sealed.

### Mandatory outcome thresholds

These are my proposed development hurdles, selected after reviewing R1. Freeze them before running R2.

| Problem | Minimum HV/HVr at 300 / 500 / 800 | Maximum mean CVR |
| --- | --- | --- |
| Het-RZDT2 | .960 / .975 / .985 | .03 |
| HD-Nonlin | .940 / .950 / .950 | .10 |
| HD-Skewed | .920 / .940 / .940 | .10 |
| HD-Spectral | .890 / .920 / — | .10 |
| Homo-Null | .935 / .945 / .950 | .10 |
| ED-Staff | .440 / .530 / .580 | .15 / .05 / .08 |
| Microgrid | .005 / .012 / .017 | .50 / .30 / .25 |

Additionally:

- **At least 12/17 meaningful baseline wins**, requiring positive utility above the best frozen baseline and positive feasible HV on at least three seeds.
- Recover at least 60% of A's utility deficit in each matched HD and null cell.
- Microgrid must achieve positive feasible HV on at least 3/5, 4/5 and 4/5 seeds respectively.
- No ED seed below $U_{\rm cov}=-.05$.
- No Microgrid seed below $U_{\rm cov}=-.01$.
- Positive overall paired utility improvement over A1 under every leave-one-seed-out calculation.
- Mean runtime at most 90 seconds and maximum at most 300 seconds under comparable hardware.

### Mandatory mechanism thresholds

| Diagnostic | Pass criterion |
| --- | --- |
| Fresh-first override | Zero occurrences |
| Opposite-class comparison | 100% of available scheduled comparisons |
| Homo-Null false splitting | At most two accepted splits across all 15 runs per route |
| Quiet-region variance error | At least 50% reduction in median absolute log-ratio on matched Nonlin and Spectral diagnostic histories |
| Planning probability mismatch | At most $10^{-8}$ |
| Prequential mixture identity error | At most $10^{-9}$, subject to documented numerical scaling |
| Het-RZDT2 island preservation | Both components contribute on at least 4/5 seeds per budget |
| Integrity | 200/200 complete, 40/40 receipts, exact budgets and zero leakage |

The CSV and gate script provide the exact numerical outcome thresholds. The trajectory-level mechanism checks require separate ledger verification.

---

## 5. Final route decision and hostile-referee test

My preference remains **A as the default, C as the challenger**.

If both pass, promote C only when it additionally achieves:

- At least +0.005 mean utility improvement over A across all 20 cells.
- Positive paired improvement under every leave-one-seed-out calculation.
- Operational mean utility deterioration no greater than 0.005.

Otherwise retain A.

The strongest hostile-referee objection is now very specific:

> The observed improvement may arise entirely from better admission calibration and verification scheduling. The adaptive partition and cross-site variance learning may contribute little or even harm decisions.

This makes NoCrossSiteVar the decisive next experiment. If that matched control ties or beats the selected route on heteroscedastic tasks, the proposed cross-site variance contribution requires reconsideration even if overall performance improves.

**My recommended sequence is therefore**

1. Qualify  locally.
2. Reconstruct the four forensic development histories and verify the proposed mechanisms.
3. Freeze the R2 gate and launch the 200-run A/C pilot.
4. Advance exactly one passing route to Stage-2B.
5. Execute NoCrossSiteVar first, followed by the five remaining matched ablations.

I have not modified or pushed the repository, launched simulations, consumed HPC resources or accessed confirmation data. The supplied patches have passed the described deterministic checks, but their end-to-end statistical performance remains untested.

6 个文件

SCAP_R2_Review.mdSCAP_R2_Now.patchSCAP_R2_Horizon.patchSCAP_R2_Checks.pySCAP_R2_Gate.pySCAP_R2_Targets.csv
