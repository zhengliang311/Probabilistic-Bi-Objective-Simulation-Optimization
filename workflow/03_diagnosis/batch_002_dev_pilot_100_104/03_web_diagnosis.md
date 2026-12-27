05_plan_fidelity_and_integrity_audit(20261227-083414).md文档ROADMAP(5).md文档ORIGIN_GENESIS(1).md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: aeff15a972ee28bd43940cc3a8070e486753f3bc | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/aeff15a972ee28bd43940cc3a8070e486753f3bc]

Please reply strictly in English. This is our first Tier-W milestone and failure-diagnosis review for our lean *Operations Research* redesign `FH-HetKG` (`s_hetmoo_2026/s_hetmoo_v3/`, commit `aeff15a`, public repo `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`, branch `codex/shetmoo-stage3-20261124`).

All three attached Markdown files (`05_plan_fidelity_and_integrity_audit.md`, `ROADMAP.md`, `ORIGIN_GENESIS.md`) give the complete self-contained history, frozen baselines, 1,127/1,130 dev-seed (`100..104`) empirical matrix, and local root-cause telemetry. Blind confirmation split `300..319` remains 100% untouched.

Summary of the paradoxical Stage-2 dev pilot result:
- **Big Breakthrough**: On disconnected `Het-RZDT2` (`B=800`), our finite-horizon deferral (`FH-HetKG`) shattered the two-island trap: **`HV = 0.9961`, `GD = 0.001`, `IGD = 0.004`, `CVR = 0.014`, `U_beta = 0.5392`** (5/5 seeds finding both islands), crushing `Myopic` (`0.7511`, `+24.5 pp`), parent `SHetKG` (`0.9125`, `+8.4 pp`), `SAASBO-cMOO` (`0.9245`), and `BoTorch` (`0.8316`).
- **Clear Failures (Gates G1, G3, G4 FAIL)**: `FH-HetKG` lost heavily to parent `SHetKG` (`v2`) on BOTH 24D operational cases (`ED-Staff-24 B=800` `0.4787` vs `0.6155`; `Microgrid-BESS-24 B=800` `0.00558 / CVR 0.422` vs `0.01714 / CVR 0.040`) and `HD-Spectral-30` (`0.9055` vs `0.9579`); suffered severe ablation inversions (`Gauss` beat `FH-HetKG` on BOTH HV and CVR on `HD-Skewed-20`, `Homo-Null-20`, and `HD-Spectral-30`; `Unrep` beat `FH-HetKG` on `ED-Staff-24`); collapsed `tau_eta3 = 0.00` on 10/10 runs of `ED-Staff-24` (`B=500, 800`); and averaged `423.7 s` at `B=800` (vs `< 300 s` target).

Please do NOT recommend reverting to `v2`'s 3,807-LOC / 15-heuristic kitchen sink, and do NOT propose relaxing our hard Gates G1–G5. Instead, perform a rigorous mathematical and algorithmic analysis answering Section 5 of `05_plan_fidelity_and_integrity_audit.md`:
1. Verify and sharpen our 5 root-cause attributions against the exact equations and code in `s_hetmoo_2026/s_hetmoo_v3/` (`joint_hetgp.py`, `tail_gp.py`, `fh_chv_kg.py`, `optimizer_v3.py`), flagging any hidden mathematical bug or modeling flaw we missed.
2. Propose **at least 2 distinct, concrete, lean, publication-grade *Operations Research* breakthrough paths** (with exact equations, complexity, theoretical Theorem 1–4 preservation, and explicit trade-offs) addressing all 4 coupled components: (a) nonparametric variance GP Occam prior & fast conditioning (`< 150 s` at `B=800`), (b) unified non-Gaussian tail calibration that strictly beats `Gauss` on BOTH right-skewed (`HD-Skewed-20`, `ED-Staff-24`) AND clamped (`Microgrid-BESS-24`) constraints while achieving `CVR <= 1%` on `Homo-Null-20`, (c) finite-horizon deferral & frontier certification demand balancing `Het-RZDT2` exploration with operational certification, and (d) minimal principled 24D/30D discrete candidate search, dynamic reference handling, and basis locking.
3. Recommend which single architectural route (plus 1 competing hypothesis to test cleanly on `100..104`) gives the highest probability of decisively passing ALL 5 gates G1–G5 while keeping the method lean and theoretically sharp for *Operations Research*.
4. End with the structured Dual-Model Convergence Declaration (`P0`/`P1`/`P2` issues, `new_direction_proposed`, `disagreement_status`, `goal_achieved`, `verdict`).

# Tier-W Round 1 — FH-HetKG milestone review

**Verdict: strategic_fork — retain the finite-horizon research direction, redesign the statistical and certification foundations, and keep confirmation closed.**

I verified the implementation at aeff15a972ee28bd43940cc3a8070e486753f3bc. The [comparison with the pilot revision 11a95fc](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/compare/11a95fcb6177603ee3768cef5e03bcef71b3bd44...aeff15a972ee28bd43940cc3a8070e486753f3bc) contains only the added diagnosis dossier. All four solver modules, the runner and the tests are byte-identical.

I prepared two deliverables.

- **FH_HetKG_TierW_Review.md** — Full mathematical review, source-level findings, two alternative architectures, derivations, theorem repairs, complexity analysis and development experiment specification.
- **FH_HetKG_TierW_Checks.py** — Reproducible deterministic checks against the pinned source, including counterexamples and a prototype risk-constrained terminal optimizer. All checks passed.

No benchmark simulations, HPC jobs or confirmation seeds were used. I independently checked the mathematical identities and counterexamples. The reported pilot means remain dossier evidence because the underlying remote run records were unavailable for independent aggregation.

---

# 1. Executive assessment

The Het-RZDT2 result deserves preservation. It establishes that the redesigned solver can discover and retain both disconnected regions under the available budget.

However, **the most consequential findings concern Theorems 2 and 3**. The current implementation contains two mathematical counterexamples that prevent the proposed optimality claims from surviving a rigorous *Operations Research* review.

| Gate | Independent ruling | Principal reason |
| --- | --- | --- |
| G1 | **FAIL** | Substantial operational losses in HV, utility and feasibility |
| G2 | **FAIL overall** | Pass at 800, failure at 300 and 500 |
| G3 | **FAIL** | Joint HV–utility inversions and excessive null CVR |
| G4 | **FAIL** | 423.7 seconds and 1.685× speedup |
| G5 | **BLOCKED** | Incorrect global optimality claims and incomplete experimental receipts |

All five original gates should remain unchanged.

## The island breakthrough is stronger than the aggregate suggests

I independently reconstructed the exact Het-RZDT2 reference front from the [frozen synthetic generator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/benchmarks/synthetic_suite.py#L86-L93).

| Analytic quantity | Result |
| --- | --- |
| True raw HV | 0.974393 |
| Maximum left-island-only HV ratio | 61.7687% |
| Maximum right-island-only HV ratio | 59.8521% |
| Five-seed ceiling with one island miss | **92.3537%** |
| Best possible ratio with seven returned designs | 99.1962% |
| Best possible ratio with ten returned designs | 99.5673% |

Consequently, the reported 99.61% mean establishes that **all five returned fronts reached both islands**.

It also establishes two important design requirements.

- One missed island makes beating the reported Hom results at 300 and 500 mathematically impossible.
- Even with perfect information, reaching 99.61% in an individual run requires at least eleven appropriately positioned designs.

The next architecture must preserve both discovery and frontier cardinality.

The causal attribution to deferral remains incomplete. FixedStage achieved 99.36%, Gauss achieved 99.38%, and Hom achieved 99.24% at 800. These are important competing explanations.

---

# 2. Verification of the five root causes

## 2.1 Operational search and basis instability — substantially supported

Several diagnoses need correction against [optimizer_v3.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py#L64-L119).

- Mutation already samples logarithmically distributed radii.
- The first GP fit starts isotropically and permits 35 iterations. Subsequent warm fits permit 12.
- basis_rate measures spectral occupancy across refits. It does not measure the number of basis switches.
- Nondegenerate Gaussian EHVI can remain positive outside the reference rectangle.

The demonstrated weaknesses are missing smooth initialization, ineffective discrete spectral mutations after rounding, absence of systematic local polishing, repeated representation competition and insufficient separation of representation quality from proposal quality.

**My recommendation** is one projected coordinate-line search in physical and spectral coordinates, a fixed predictive basis-selection prefix, and one subsequent basis lock.

A particularly important diagnostic is the percentage of proposed spectral moves that round back to their parents.

## 2.2 Variance Occam penalty — genuine defect, incomplete causal identification

The conditional Gaussian compression and analytic REML score are correct. My independent numerical checks agree with the uncompressed likelihood.

The problematic penalty actually appears at [joint_hetgp.py lines 347–348](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L337-L356).

$$
S(\psi)=\frac18\sum_{\psi_j>0}
\log^2\left(\frac{\psi_j}{\sqrt{6/d}}\right).
$$

At $d=24$, one inactive coordinate with $\psi_j=0.01$ costs **1.913 nats**. Fifteen such coordinates cost approximately 28.7 nats.

There is an additional discontinuity. The penalty diverges as a positive relevance approaches zero and disappears when it reaches exactly zero.

Three further defects matter.

1. The implementation maximizes individual prior-weighted amplitude scores instead of integrating composite alternative evidence.
2. The returned Fisher determinant provides an approximate evidence criterion.
3. Selecting $\tau_\eta=0$ also eliminates uncertainty in the estimated common noise level.

The third defect is particularly relevant to Homo-Null-20.

For ED at 800, six initial repeated anchors plus approximately six sequential repetitions provide only **twelve pure-error degrees of freedom**.

Before concluding that the screen caused the collapse, compute

$$
D_*=\max_a(e_a+S)-\ell_0,
$$

where $e_a$ is the current penalized alternative score.

The screen directly causes a null selection precisely when

$$
0<D_*\le S.
$$

This matched-history diagnostic should precede any new variance-policy experiment.

## 2.3 Tail calibration — a deeper structural failure

Your proposed explanation based on negative discrepancy is incomplete.

For HD-Skewed-20, the physical standardized noise is

$$
\epsilon\sim\operatorname{Exp}(1)-1.
$$

Writing $z=(\mu-\tau)/\sigma$, the true exceedance probability for $z<1$ is

$$
p(z)=e^{z-1}.
$$

Therefore, the correct probit discrepancy is

$$
\delta_*(z)=\Phi^{-1}(e^{z-1})-z.
$$

My checks give

| Location | True discrepancy |
| --- | --- |
| $z=0$ | −0.337475 |
| Physical 5% violation boundary | **+0.350879** |

**The correct discrepancy changes sign.**

A globally nonnegative tail correction would introduce another modeling error. The negative average shift reported at 180 evaluations cannot establish whether the model is optimistic at the operational decision boundary.

Additional findings include the following.

- ED uses the transformed response $\log(p90+0.05)$.
- Microgrid's 3.10 MW droop threshold permits saturation and exceedances beyond 3.65 MW.
- H2b applies the global positive residual shift even to its nominal null component.
- The leave-one-draw-out calculation retains variance and hyperparameter estimates informed by the deleted observation.
- The projected information credits continuous and binary information extracted from the same underlying response without a coherent joint likelihood.

The mixture projection is also consequential. A deterministic example using null weight 0.877 produced

| Calculation | Posterior feasibility |
| --- | --- |
| Component-wise integration | 0.811145 |
| Current Gaussian moment projection | 0.719196 |

The approximation reverses admission in this example.

## 2.4 Certification demand — confirmed P0 mathematical defect

I evaluated the actual [certification-demand function](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L159-L176) on a valid, single-site Gaussian state.

Take

$$
\Delta HV=1,\qquad q=0,\qquad
\frac{s_\mu^2}{\sigma^2}=0.075,
$$

with known variance and zero tail discrepancy.

Then

$$
\rho_b^2=\frac{0.075b}{1+0.075b}.
$$

The implemented cumulative KG generates the following marginal values.

| Additional draw | Marginal KG |
| --- | --- |
| 1 | 0.000736 |
| 2 | 0.006570 |
| 3 | 0.010876 |
| 4 | 0.012310 |
| 5 | 0.012453 |
| 6 | 0.012069 |
| 7 | 0.011480 |
| 8 | 0.010830 |

Because the first marginal falls below 0.001, the implementation returns

$$
\boxed{N_{\mathrm{cert}}=0}
$$

despite

$$
\boxed{KG_{\mathrm{rep}}(8)=0.077324}.
$$

This counterexample requires neither heteroscedasticity nor GP misspecification.

**The prefix stopping rule incorrectly assumes diminishing marginal information value.** Certification can require several observations before crossing an economically meaningful decision boundary.

This is a fundamental reason to redesign the allocator.

## 2.5 Runtime — confirmed, with additional bottlenecks

The computational diagnosis is directionally correct. However, recondition already bypasses variance Laplace when the selected amplitude is zero.

Other substantial costs include dense tail-GP Newton iterations, posterior variance calculations with multiple right-hand sides, $O(Cm^2)$ candidate prediction and repeated competing-basis fits.

At the reported parent runtime,

$$
714/4=178.5\text{ seconds}.
$$

Thus G4 effectively requires at most 178.5 seconds under the current parent measurement.

To achieve your tighter 150-second target by accelerating one component fivefold, that component must originally consume more than **80.75%** of wall time.

The complete computation requires restructuring.

---

# 3. Additional P0 finding — the current utility theorem is false

This is the most serious theoretical issue.

The [implemented realized utility](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L81-L110) evaluates feasible union HV and penalizes infeasible exclusive contributions.

Consider two designs under reference $(1,1)$.

| Design | Objectives | Posterior feasibility |
| --- | --- | --- |
| A | (0.10, 0.10) | 0.76 |
| B | (0.20, 0.20) | 1.00 |

Both satisfy the existing admission threshold.

The current Pareto filter retains A because its predicted objectives dominate B.

However,

$$
E[U_\beta(\{A\})]
=0.81(4\times0.76-3)
=0.0324,
$$

whereas

$$
E[U_\beta(\{B\})]=0.64.
$$

The supposedly Bayes-optimal decision loses approximately 95% of the achievable expected utility in this example.

The local admission identity remains valid for an isolated positive-area contribution. The global set-optimality claim must be replaced.

### Constructive replacement

I derived an exact two-dimensional coverage identity in the attached review, together with a computable lower and upper bound using adjacent frontier designs.

The resulting terminal optimization admits a pair-state dynamic program with $O(K^3)$ time and $O(K^2)$ memory at fixed risk price.

I also implemented a risk-constrained prototype and compared it with exhaustive enumeration under correlated feasibility failures.

| Quantity | Result |
| --- | --- |
| Computable lower bound | 0.48743227 |
| Utility of selected set | **0.48768187** |
| Exhaustive optimum | **0.48768187** |
| Computable upper bound | 0.48822100 |

This offers a more promising mathematical contribution than the original universal admission theorem.

---

# 4. Two lean architectural paths

## Route A — Normalized threshold likelihood and finite-budget block allocation

**Recommended flagship architecture.**

### A1. Sparse nonparametric variance GP

Use a genuine spike-and-slab field

$$
\eta_k(x)=a_k+I_k\tau_k u_k(x),
\qquad I_k\sim\operatorname{Bernoulli}(1/2).
$$

Retain uncertainty in $a_k$ even when $I_k=0$.

For sparse relevance, use

$$
w_j=\frac{\xi_j^2}{\sum_\ell\xi_\ell^2},
\qquad \xi_j\sim N(0,1),
$$

and an additive-plus-interaction Matérn covariance.

This induces a sparse-support Dirichlet prior without the existing divergent penalty against small relevance.

Use predictive likelihood accumulated before observing each subsequent outcome to discriminate common-scale and spatial-field hypotheses.

For speed, use a nested inducing-feature representation with rank $r$, rank-one online conditioning and geometric global rebuilds.

- Online conditioning costs $O(r^2)$.
- Candidate posterior prediction costs $O(Cr^2)$, excluding feature construction.
- A fixed-feature Fisher rebuild costs $O(J(mr^2+r^3))$.

Low-rank GP inference and replicated heteroscedastic GP compression have established foundations. The proposed contribution should concentrate on their integration with finite-budget decision theory. [arxiv.org](https://arxiv.org/abs/1611.05902?utm_source=chatgpt.com)

### A2. One likelihood for the continuous response and exceedance

Define

$$
z=\frac{\mu-\tau}{\sigma},
\qquad s=2\mathbf1\{y>\tau\}-1,
$$

and

$$
g=z+I_\delta
\left[a+(e^\kappa-1)(z-z_\alpha)+u_\delta(x)\right].
$$

Use the normalized density

$$
\boxed{
f(y\mid x)=
\phi_\sigma(y-\mu)
\frac{\Phi(sg)}{\Phi(sz)}
}
$$

This gives three particularly attractive properties.

1. Its exceedance probability is exactly $\Phi(g)$.
2. Its Gaussian null is recovered exactly when the discrepancy switches off.
3. The continuous measurement and exceedance event contribute through one normalized likelihood.

The sufficient statistics become

$$
(n_i,\bar y_i,SSE_i,E_i).
$$

The signed slope and spatial discrepancy allow corrections in either direction.

A material modeling qualification is that $\mu,\sigma^2$ become base Gaussian parameters. Physical moments must be recovered from the tilted distribution. The report derives those transformations and the corresponding one-observation Fisher information.

### A3. Whole-block certification capacity

Replace threshold-based demand with the frozen certification value function

$$
F_0(h)=0,
$$

$$
\boxed{
F_j(h)=
\max_{0\le b\le h}
\left\{
F_{j-1}(h-b)+K_j(b)
\right\}.
}
$$

For a prospective opening $x$, let $E_x(b)$ denote its matched finite-resolution value after $b$ draws.

Open a new design if

$$
\boxed{
\max_{x,b\le H}
\left[
E_x(b)-F_k(H)+F_k(H-b)
\right]>0.
}
$$

This directly prices the certification capacity consumed by exploration.

It can preserve Het-RZDT2 exploration when incumbent certification value is nearly flat and recognize high-value operational verification blocks even when their first marginal is tiny.

A dyadic block grid reduces the planning cost to approximately

$$
O((kH+M)\log H),
$$

where $k$ is the existing option count and $M$ the shortlisted opening count.

The full-grid recurrence is exact for the specified frozen separable planning problem. The rolling GP policy remains an approximation.

### A4. Minimal search architecture

Retain four mechanisms.

- Joint box and smooth-profile initialization.
- One predictive basis-selection prefix and subsequent lock.
- Projected coordinate-line moves in physical and spectral directions with one polish pass.
- A temporary search reference when no eligible in-box point exists.

The official evaluation reference remains frozen.

---

## Route B — Ordered-chance distribution model and adaptive rollout

The competing conceptual path estimates the conditional distribution through ordered intervals containing the physical threshold.

Define

$$
P(G\le t_j\mid x)=\Phi(H_j(x)),
$$

with strictly increasing transformed cutpoints and a nested Gaussian null.

The categorical likelihood is

$$
\ell=
\sum_{i,j}n_{ij}
\log\left[
\Phi(H_j(x_i))-\Phi(H_{j-1}(x_i))
\right].
$$

This handles concentrated probability mass and locally varying skew without relying on a Gaussian within-side density.

Its alternative allocation rule uses a restricted adaptive rollout,

$$
Q_H(a)=
E_{Y\mid a,\mathcal D}
\left[
\widetilde V_{H-1}
(\mathcal D\cup\{a,Y\})
\right].
$$

This can capture the information that operational replication transfers to unexplored regions.

Conditional transformation models and efficient nonmyopic rollout provide relevant methodological precedents. [arxiv.org](https://arxiv.org/abs/1201.5786?utm_source=chatgpt.com)

| Dimension | Route A | Route B |
| --- | --- | --- |
| Continuous information retention | Strong | Lower |
| Within-side distribution robustness | Moderate | Stronger |
| Sparse-event efficiency | More promising | Greater sample demand |
| Cross-site information | Approximate | Explicit rollout |
| Runtime exposure | Lower | Higher |
| Theoretical emphasis | Capacity and deferral | Adaptive information value |
| Recommendation | **Flagship** | Competing hypothesis |

Neither architecture can honestly be guaranteed to beat Gauss or achieve the requested runtime before implementation and development testing.

---

# 5. Preserving Theorems 1–4

The theorem program is salvageable with carefully specified claims.

| Theorem | Recommended replacement |
| --- | --- |
| **1** | Exact compressed likelihood under the specified observation law, followed by information-gain confidence bounds with explicit approximation error |
| **2** | Exact set-coverage utility identity, two-cover approximation certificate and isolated-cell $\Phi_2$ knowledge gradient |
| **3** | Conditional deferral dominance, certification-capacity optimality and the competing value of information from premature replication |
| **4** | Almost-sure finite-lattice Pareto recovery under sufficient sampling, feasibility separation, consistent inference and an explicit finite-budget loss decomposition |

The information-gain concentration argument must observe the assumptions underlying self-normalized kernel regression bounds. Adaptive Laplace fitting does not automatically inherit them. [proceedings.mlr.press](https://proceedings.mlr.press/v70/chowdhury17a?utm_source=chatgpt.com)

## Theorem 3 should become the flagship contribution

For fixed exploration experiment $Z$ and verification plan $a$, define

$$
D=
E_Z\max_a W(a,Z)
-\max_a E_ZW(a,Z).
$$

Under order-invariant observations, fixed costs and no feedback from verification into exploration,

$$
\boxed{D\ge0.}
$$

Strict improvement occurs when no single precommitted verification plan remains optimal almost surely.

For two alternative plans with difference $X$,

$$
\boxed{
D=\frac{E|X|-|EX|}{2}.
}
$$

This quantifies the value of avoiding obsolete certification.

However, an early repeat can also identify the most promising exploration region. With one productive region among three equally likely regions, a perfectly informative repeat followed by exploration earns one, whereas exploration first earns at most $2/3$.

The stronger research question is therefore

$$
\boxed{
V_{\mathrm{explore\ first}}
-
V_{\mathrm{replicate\ first}}
=D-I,
}
$$

where $I$ measures the benefit of redirecting exploration using verification information.

**That is the theoretical direction I would prioritize for an OR submission.** It explains why deferral can succeed spectacularly on disconnected benchmarks and fail on operational problems with stronger information coupling.

---

# 6. Recommended development experiment

Implement Route A and conduct **one clean competing hypothesis test**.

| Component | A — recommended | B — challenger |
| --- | --- | --- |
| Constraint likelihood | Signed normalized threshold tilt | Ordered interval probabilities |
| Variance kernel | Identical | Identical |
| Basis lock | Identical | Identical |
| Candidate generator | Identical | Identical |
| Certification allocator | Identical | Identical |
| Terminal utility and risk | Identical | Identical |

For the initial comparison, change only the constraint likelihood.

I additionally recommend an internal reporting-risk constraint

$$
\frac{1}{|S|}
\sum_{i\in S}(1-\pi_i)\le0.01,
$$

while retaining the existing admission floor and scored utility. Under a calibrated posterior this targets expected CVR directly. It introduces a genuine risk of reduced HV, which must be measured. Empty certified sets must retain the existing fallback and its complete scoring consequences.

The development evaluation should explicitly distinguish whether an island was never proposed, proposed but never sampled, sampled but subsequently rejected, or displaced during terminal selection.

Finally, the [pinned development analyzer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py#L202-L285) defines G3 inversions through joint HV and utility superiority. Several reported HV–CVR comparisons require the missing utility contrasts before formal classification. The null CVR failure independently establishes G3 failure.

The complete 1,130-run accounting and both independent audits remain mandatory before confirmation.

---

# 7. Dual-Model Convergence Declaration

YAML

`P0:
  - P0-01: Global Bayes-optimal frontier admission is mathematically false.
  - P0-02: Certification prefix truncation discards valuable verification blocks.
  - P0-03: Unrestricted deferral dominance and exact posterior claims are unsupported.
  - P0-04: Incomplete development receipts and failed gates block confirmation.

P1:
  - P1-01: Replace anti-sparse variance scoring and retain common-scale uncertainty.
  - P1-02: Unify continuous and binary tail information in one likelihood.
  - P1-03: Correct finite-resolution allocation and objective-learning asymmetry.
  - P1-04: Stabilize discrete search, initialization, reference and basis selection.
  - P1-05: Eliminate dense per-draw inference across all statistical channels.

P2:
  - P2-01: Correct diagnostic attribution and source-line discrepancies.
  - P2-02: Separate pooled operational metrics from analytic reference metrics.
  - P2-03: Require matched-history mechanism telemetry and complete paired records.

new_direction_proposed: yes

recommended_route: Route A
competing_hypothesis: Ordered interval likelihood under identical Route A allocation

disagreement_status: >
  Partial agreement on observed failures and the value of preserving discovery.
  Substantive disagreement with the asserted causal completeness,
  global admission optimality and unrestricted deferral theorem.

goal_achieved: no
confirmation_300_319: blocked
verdict: strategic_fork`

FH_HetKG_TierW_Review.mdFH_HetKG_TierW_Checks.py

ChatGPT 可能会出错。请核查重要信息。
