TAN_COMPRESSED_PARTITION_HETKG_BLUEPRINT_20261229.md文档ORIGIN_GENESIS(3).md文档main(1).pdfPDF

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 5532159579cff1ff73c2c520fb8cdcd63212b073 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5532159579cff1ff73c2c520fb8cdcd63212b073]

You are serving as an *Operations Research* (INFORMS — Simulation Area) Area Editor and mathematical statistician stress-testing a **Stage-0 Competing-Routes Research Blueprint** BEFORE we write any new solver code or spend HPC budget.

Context & Attachments:
1. `TAN_COMPRESSED_PARTITION_HETKG_BLUEPRINT_20261229.md`: Complete blueprint for a user-mandated pivot away from the archived offline Option 1 structural paper (`bdf8ebb`) back to a **lean, theoretically rigorous, Tan-inherited heteroscedastic probabilistic bi-objective simulation optimization algorithm** (`SCAP-HetKG`) over huge discrete spaces ($|\mathcal{X}| \in [10^6, 10^{60}]$) at tight-to-moderate budgets ($N \in \{300, 500, 800\}$), explicitly leveraging **space compression & input-output structural priors** to solve: (i) rational space partitioning for heteroscedastic variance estimation, (ii) heteroscedastic chance-constraint handling, and (iii) convergence & finite-sample error analysis.
2. `ORIGIN_GENESIS.md`: Complete 12-month negative-result memory (`r=1` confounding, `OR-v14` `SHetKG` bloat + `FixedStage` inversion + `Het-RZDT2` island trap + linear log-variance failure on nonlinear operational noise, `FH-HetKG v7.2` Snell brittleness, and Option 1's $U_{\mathrm{excl}}$ overlap reimbursement discovery).
3. `main.pdf`: Sibling paper (*Source-Scored Structural Initial Designs for Chance-Constrained Optimization of Ordered Policy Profiles*, `SCOLHKG`) attached strictly so you can verify genuine non-overlap.

Please provide a deep, constructive, mathematically rigorous stress-test in **English** covering all 5 points in Section 7 of the blueprint:
1. **Route A (`CAP-HetKG`: Compressed-Space Adaptive-Partition Empirical-Bayes VEPM) vs. Route B (`CSGP-HetKG`: Compressed Smooth Log-Variance GP) vs. Route C (`HP-HetKG`: Hybrid Partition-Mean + Smooth-Residual)**: Rigorously critique our proposed debiased LODO + pure-error hierarchical cell variance estimator (clamping, sequential bias, consistency). Give the **mathematically cleanest, provably consistent, tight-budget-stable** specification for Module 2 across Routes A/B/C that avoids `OR-v14`'s 15 ad-hoc heuristics AND captures both smooth synthetic variance and sharp nonlinear operational variance (`ED-Staff-24`, `Microgrid-BESS-24`).
2. **Discovering Misaligned Variance Coordinates (`HD-Sparse-20/50`, `HD-Nonlin-20`) Without Bloat**: Propose the cleanest, theoretically grounded way for compression map $\Pi_t(x)$ to identify variance-active coordinates disjoint from mean-active coordinates using minimal pure-error + exact LODO / marginal likelihood information.
3. **Horizon-Aware Single-Charge Coverage KG & Breaking Both `Het-RZDT2` Trap and `FixedStage` Inversion**: Stress-test our Module 3 design (unattenuated full-horizon exploration + deferred frontier certification + boundary-cell variance refinement under single-charge coverage $U_{\mathrm{cov}}$ / $W^*$). Propose **at least 2 concrete architectural formulations** for the exploration–certification tradeoff that are simple, non-brittle (unlike `v7.2` Snell trees), and directly provable.
4. **Tightening Theorems 1–4 (Convergence & Finite-Sample Error Analysis)**: Identify every subtle mathematical gap or circularity in Theorems 1–4 (especially uniform variance consistency under adaptive compressed partitioning and almost-sure HV/GD/IGD/CVR convergence under finite-budget/asymptotic policies) and provide exact, airtight theorem statements and proof architectures suitable for *Operations Research*.
5. **Non-Overlap & Hostile-Referee Kill-Test**: Verify clear scientific separation from the attached sibling `main.pdf` (`SCOLHKG`) and our archived Option 1 work (`bdf8ebb`), identify the single strongest hostile-referee objection to this program, and specify the sharpest Stage-1/Stage-2 falsification checks on dev seeds `100..104` (keeping confirmation seeds `300..319` 100% sealed).

Conclude with a concise **Stage-1 Implementation Specification & Go/No-Go Checklist** so we can immediately build the clean ~750-900 LOC solver and launch our Stage-2 Slurm-lease falsification pilot on `seeds 100..104`.

# Stage 0 Area Editor ruling

**CONDITIONAL_GO_STAGE_1 · HOLD_STAGE_2**

I support returning to the Tan-inherited sequential optimization program. The central research question is strong enough for *Operations Research*, but the present blueprint contains several mathematical claims that would be vulnerable to an immediate major revision or rejection.

My recommendation is to preserve the three competing routes, replace their common variance-information foundation, and redesign the exploration–replication decision around a finite-horizon coverage-loss bound.

I have prepared a **25-page independent review** containing the derivations, counterexamples, replacement theorem statements, proof architectures, implementation specification and falsification protocol.

The deterministic verification script passed all checks, including 572 small coverage-decision cases and independent numerical integration of the proposed Gaussian allocation bound.

I verified the blueprint against [commit 5532159](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5532159579cff1ff73c2c520fb8cdcd63212b073), inspected the frozen benchmark definitions, coverage DP and archived Option 1 manuscript, and reviewed the supplied sibling paper. No solver implementation, simulation experiment, HPC job or confirmation-seed access occurred.

---

# 1. Routes A, B and C

## 1.1 The proposed LODO estimator must be replaced

There are three independent defects.

**First, the variance scale is incorrect.**

Under an ideally specified Gaussian model with fixed hyperparameters, write

$$
d_i=\frac{\sigma_i^2}{n_i},\qquad
R_i=\bar Y_i-\widehat\mu_{-i}.
$$

Then

$$
R_i\mid\mathcal D_{-i}\sim N(0,d_i+v_{-i}),
$$

and consequently

$$
\mathbb E[R_i^2-v_{-i}]=d_i.
$$

The proposed correction targets the variance of the sample mean. Multiplication by $n_i$ is necessary to recover per-replication variance.

**Second, clamping introduces substantial positive bias even under perfect model specification.**

Taking $v_{-i}=d_i$ and a zero floor gives

$$
\mathbb E[(R_i^2-v_{-i})_+]
=1.3582827\,d_i.
$$

The estimator is already inflated by **35.83%**. A positive floor increases the bias.

**Third, adaptive replication breaks the ordinary fixed-count argument.**

Consider iid standard normal observations. Stop after two observations when

$$
\left|(Y_1-Y_2)/\sqrt2\right|>1,
$$

and otherwise take a third observation. The expected stopped sample variance is exactly

$$
1+\phi(1)=1.2419707.
$$

Reversing the stopping rule reverses the bias.

These are structural failures. Adjusting the reliability exponent or adding another empirical shrinkage heuristic will not resolve them.

## 1.2 Recommended common variance engine

Commit to a replication block before observing any response in that block.

For block $b$, record its within-block SSE $T_b$ and degrees of freedom $k_b=r_b-1$. For a fresh pair,

$$
T_b=\frac{(Y_{b1}-Y_{b2})^2}{2}.
$$

Under conditionally independent simulation,

$$
\mathbb E[T_b\mid\mathcal F_{b-1}]
=k_b\sigma^2(x_b).
$$

This eliminates mean-model contamination even when the structural mean model is badly misspecified.

Use one common loss across all three routes, with $\eta=\log\sigma^2$,

$$
\boxed{
\mathcal L(\eta)=
\frac12\sum_b
\left[k_b\eta(x_b)+T_be^{-\eta(x_b)}\right]
+\mathcal R(\eta).
}
$$

It is the Gaussian contrast likelihood and remains a meaningful variance-targeting criterion under non-Gaussian noise with finite variance.

| Route | Recommended specification | Editorial assessment |
| --- | --- | --- |
| **A — CAP** | Regularized piecewise-constant variance on evidence-supported cells | Primary implementation |
| **B — CSGP** | Low-rank smooth log-variance model including linear terms | Essential challenger |
| **C — HP** | Jointly fitted leaf intercepts and within-leaf centered smooth residuals | Retain only with demonstrated incremental value |

For Route A, use the transparent estimator

$$
\boxed{
\widehat\sigma_C^2
=\frac{\sum_{b\in C}T_b+\kappa m_C}
{\sum_{b\in C}k_b+\kappa}.
}
$$

Here $m_C$ is a pooled or parent scale and $\kappa$ a small common pseudo-count. A data-derived parent makes this a regularized estimator. Avoid claiming exact hierarchical conjugacy when the parent reuses the same observations.

**My prior ranking is A for implementation simplicity, B for smooth synthetic variance, and C as the highest-risk challenger.** The empirical winner remains unknown.

Replication-aware likelihood compression and exploration–replication lookahead already have substantial precedent. The new paper needs to establish the decision value of heterogeneous variance sharing under the physical chance constraint. [tandfonline.com](https://www.tandfonline.com/doi/abs/10.1080/10618600.2018.1458625?utm_source=chatgpt.com)

---

# 2. Discovering misaligned variance coordinates

The pinned [synthetic benchmark source](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/benchmarks/synthetic_suite.py) reveals an important qualification.

| Benchmark | Additional variance-only axes | Constraint log-variance coefficients |
| --- | --- | --- |
| HD-Sparse-20 | 5, 6 | $2.6,-1.8$ |
| HD-Sparse-50 | 6, 7 | $2.7,-1.9$ |
| HD-Nonlin-20 | 5, 6 | $2.7,-1.9$ |

Other variance-active coordinates overlap with the mean structure. Sparse-50 also has six principal mean coordinates and a weak dense tail.

Consequently, a single combined four-to-six-dimensional compression map is overly restrictive.

### Recommended mechanism

Maintain separate mean and variance maps for each output. Use the full compressed Gaussian likelihood to **nominate** variance coordinates, with fresh contrasts providing evidence for their deployment.

For

$$
P=(K+\operatorname{diag}(d_i))^{-1},
\qquad
a=P(\bar y-m),
$$

the exact fixed-model log-variance score is

$$
s_i=\frac12\left[
\frac{\mathrm{SSE}_i}{\sigma_i^2}
-(n_i-1)
+d_i(a_i^2-P_{ii})
\right].
$$

The final term already contains the appropriately attenuated LODO information.

Rank candidate coordinate columns using the nuisance-adjusted likelihood score statistic detailed in Section 3 of the report. This replaces the collection of forward Rao, kurtosis, clipping and dimension-specific rules.

### The original anchor budget is insufficient for reliable screening

Six triplicates provide only 12 pure-error degrees of freedom. Under the proposed six-df minimum per child, the tree can make at most one balanced split.

I calculated the following idealized detection powers for Sparse-50 using matched endpoint comparisons and six degrees of freedom per side.

| Variance ratio | One nominated comparison | Screening 50 axes |
| --- | --- | --- |
| $e^{1.9}=6.69$ | 56.5% | 6.3% |
| $e^{2.7}=14.88$ | 86.1% | 26.3% |

These calculations support likelihood-based nomination followed by fresh confirmation. They also rule out a credible general sure-screening theorem from four to six anchors.

---

# 3. Horizon-aware coverage KG

The proposed unattenuated exploration value and certification deferral rule cannot guarantee elimination of either historical failure.

The cleanest replacement is to price discovery and uncertainty reduction against one remaining budget.

## Architecture I — Convex coverage-loss allocation

**This is my preferred new mathematical contribution.**

Freeze a finite planning slate, objective rectangles $R_i$, and a coherent feasibility-belief model. Let $O(n)$ denote designs paid for under an allocation plan $n$.

The following bound can be established for the archived strict-antichain coverage selector.

$$
\boxed{
\begin{aligned}
&\mathbb E[H_F(D)-U_{\rm cov}(\widehat S,F)]\\
&\quad\le D_{\rm miss}(n)
+\frac1\beta\sum_{i\in O(n)}
|R_i|\mathbb E[p'_i(1-p'_i)].
\end{aligned}
}
$$

The first term measures expected feasible coverage forgone through unopened designs. The second measures unresolved feasibility uncertainty after the planned observations.

For a frozen linear Gaussian margin model,

$$
v_i(n)=h_i^\top
\left(\Lambda+\sum_a n_a I_a\right)^{-1}h_i,
$$

the posterior uncertainty term admits the bound

$$
\mathbb E[p'_i(1-p'_i)]
\le
\frac14 e^{-z_i^2/2}
\sqrt{\frac{v_i(n)}{v_i(0)}}.
$$

This produces a convex continuous allocation problem with the single constraint

$$
\sum_a c_an_a\le H.
$$

A shared variance-learning block changes the information matrix for every relevant site. Its benefit therefore enters the acquisition naturally, without an additional cell-learning bonus.

The report supplies the proof, the overlap-aware discovery term, the integer-allocation qualification and a computable optimization-gap certificate.

## Architecture II — Equal-budget continuation KG

Retain an executable incumbent continuation, potentially the matched FixedStage policy, and compare alternative first actions followed by that continuation.

$$
Q_H^0(s,a)=
\mathbb E_s[V^0_{H-c_a}(S')].
$$

Including the incumbent action in the menu gives a direct policy-improvement argument under a coherent common model. Approximate action-value estimates with uniform errors $\varepsilon_j$ incur a cumulative comparison penalty bounded by $2\sum_j\varepsilon_j$.

For a lean implementation, compare two-call prefixes and integrate the future posterior mean distribution directly under the Gaussian approximation.

This preserves a genuine KG interpretation without rebuilding a Snell tree. Hypervolume KG itself is established prior art, so the distinction must come from the chance-constrained coverage objective and the shared-information allocation principle. [proceedings.mlr.press](https://proceedings.mlr.press/v202/daulton23a.html?utm_source=chatgpt.com)

**Important qualification.** Architecture I provides a bound-based allocation policy. If retaining the SCAP-HetKG name, I recommend actually deploying the integrated KG comparison from Section 7A of the review.

## A decisive Het-RZDT2 finding

Direct evaluation of the frozen analytical definitions gives:

| Quantity | Exact or calculated value |
| --- | --- |
| Left Pareto component | $x_0=0,\ldots,4$ |
| Right Pareto component | $x_0=78,\ldots,100$ |
| Oracle raw HV | 0.974393 |
| Best left-only HV ratio | 0.617687 |
| Best right-only HV ratio | 0.598521 |
| Two extreme endpoints alone | **0.821024** |

The historical 0.8313 HV therefore cannot establish universal literal one-island failure. Conversely, merely finding both extreme endpoints produces a surprisingly high score while missing much of the frontier.

Stage 2 must distinguish proposal generation, paid discovery, feasible discovery, near-front discovery and terminal retention for each component.

---

# 4. Theorems 1–4

All four require amendments. The report provides replacement statements and proof architectures in Sections 9–12A.

| Theorem | Principal defect | Required repair |
| --- | --- | --- |
| **T1** | Prior orthogonality does not imply unbiased adaptive estimation | Declare the reference measure, control kernel selection, regularization and compression misspecification |
| **T2** | Adaptive cells and stopped sampling invalidate naive chi-square concentration | Predictable contrasts, simultaneous concentration over candidate cells, explicit oscillation and shrinkage errors |
| **T3** | Predictive exceedance is confused with posterior feasibility | Separate the physical event, posterior admission probability and operational tail model |
| **T4** | Full-support proposals do not imply paid coverage, and HV alone cannot establish GD consistency | Mandatory paid exploration, direct site safeguards, tie handling, explicit discovery and classification losses |

### Replacement Theorem 2

For Gaussian fresh contrasts, bounded variance $v(x)\le V$, candidate-cell masses $\pi_C$, accumulated contrast degrees $k$, and

$$
L=\log\frac{\pi^2k^2}{3\delta\pi_C},
$$

one obtains simultaneously over times, admissible cells and $x\in C$,

$$
\boxed{
|\widehat v_C-v(x)|
\le
\frac{
k\,\operatorname{osc}_C(v)
+2V(\sqrt{kL}+L)
+\kappa|m_C-v(x)|
}{k+\kappa}.
}
$$

The proof uses predictable thinning of exponential supermartingales and a countable union over cells and accumulated information. This follows established time-uniform concentration principles. [arxiv.org](https://arxiv.org/abs/1810.08240?utm_source=chatgpt.com)

The relevant rate depends on the number of **pure-error degrees of freedom**, rather than automatically on total budget $N$.

### Replacement Theorem 3

A particularly consequential distinction is

$$
\underbrace{\mathbb E[\theta(x)\mid\mathcal D]}_{\text{predictive exceedance}}
\quad\text{versus}\quad
\underbrace{\Pr(\theta(x)\le\alpha\mid\mathcal D)}_{\text{design feasibility}}.
$$

A posterior concentrated at $\theta=.04$ and a posterior equally divided between .01 and .07 have the same predictive exceedance. Their feasibility probabilities are 1 and .5 respectively, reversing the DP admission decision.

The proposed general Student-$t$ formula is also incorrect when an independent additive GP mean variance is combined with inverse-gamma intrinsic variance.

Finally, the pinned Microgrid simulator draws from disjoint training and OOS day pools. A training-law consistency theorem does not establish OOS consistency without an additional distribution-shift assumption.

### Replacement Theorem 4

The report derives a deterministic inequality for the implemented strict-antichain selector,

$$
\begin{aligned}
H^*-H(S\cap F)
\le{}&
\underbrace{H^*-H(D\cap F)}_{\text{discovery loss}}\\
&+\underbrace{H(D\cap F)-H(C)}_{\text{confidence loss}}\\
&+2(L_1+L_2)e+\eta A/\beta\\
&+\widehat H(B)+\xi .
\end{aligned}
$$

The remaining terms account for objective estimation, score uncertainty, false admissions and optimization error.

I also supply a finite-set conversion from HV loss to IGD and a counterexample establishing why GD requires an additional order-preservation argument.

Almost-sure convergence of all four metrics is defensible on a fixed finite lattice under the specified mandatory replication, site-level safeguards, margin separation, tie processing and unrestricted terminal report conditions.

It gives no useful universal 300-call guarantee on an arbitrary $10^{60}$-point domain. Such a guarantee requires additional structural assumptions about discoverable near-optimal regions.

---

# 5. Non-overlap and hostile-referee kill-test

## Scientific separation

| Work | Primary contribution |
| --- | --- |
| SCOLHKG | Historical source-scored structural initialization |
| Archived Option 1 | Risk-utility characterization, fixed-geometry information value and exact reporting DP |
| Proposed SCAP-HetKG | Sequential identification and allocation of transferable variance information under physical chance constraints |

The sibling manuscript's distinction is genuine. Its page 25 explicitly reports that improved factor-HVD variance predictions failed to improve the downstream decision outcomes. That finding should directly motivate the new paper's mechanism tests.

The supplied sibling contains 30 pages. Its separately referenced EC.3 supplement was unavailable for independent inspection.

The [archived Option 1 paper](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/bdf8ebb99fe496948df3b8d53d1c4f6e96956a36/s_hetmoo_2026/paper/or_option1_structural_20261228) already establishes the coverage characterization and DP results. Those results must be treated as inherited foundations.

One implementation correction is essential. The frozen selector permits a geometrically dominated safer design to **replace** its dominator. It forbids their simultaneous inclusion in a strict-antichain report.

## The single strongest objection

> Your improvements could all come from the structural mean model, richer candidate generation and the new terminal selector. Where is the evidence that learning heteroscedastic variance at one design improves decisions at other designs sufficiently to justify sacrificing exploration calls?

I would make this the central hostile-referee test.

Add one targeted diagnostic beyond the five proposed ablations.

**NoCrossSiteVarianceUpdate**

Retain the same paid replication, local evidence, mean update, proposal mechanism and terminal selector. Disable only the propagation of new variance information to other sites.

Measure the resulting changes in other-site boundary calibration, admissions, coverage and ultimately closed-loop performance.

If this control matches the proposed solver, the central scientific contribution remains unsupported, irrespective of external benchmark rankings.

---

# 6. Stage 1 implementation specification and go/no-go checklist

## Recommended build

| Component | Approximate LOC |
| --- | --- |
| Compressed mean model and proposals | 230 |
| Common variance and event engine | 255 |
| Coverage allocation and KG comparison | 260 |
| Shared runner and receipts | 135 |
| **Total** | **880** |

These are prospective engineering estimates. Runtime and line-count feasibility remain unverified.

### Stage 1 mandatory gates

- Fresh-block variance accounting and analytical bias counterexamples pass.
- Full versus compressed Gaussian likelihood and brute-force LODO agree.
- A/B/C use one common contrast-information definition.
- Physical event, predictive probability and posterior feasibility are separated.
- Strict-antichain DP agrees with exhaustive small instances.
- Horizon allocation passes tiny-state integer and continuation comparisons.
- Mandatory paid exploration and asymptotic site safeguards are implemented.
- pytest -W error passes with zero unresolved P0 findings.
- Single-threaded $N=800$ runtime satisfies the 200-second limit.
- All frozen directories retain their original hashes.
- Development seeds are explicitly restricted to 100..104.

### Stage 2 authorization conditions

The proposed six-problem, three-budget, five-seed pilot implies the following workload.

| Scope | Runs | Optimization calls |
| --- | --- | --- |
| Three competing routes | 270 | 144,000 |
| Five matched finalist ablations | 450 | 240,000 |
| SHetKG and five external adapters, if reruns are necessary | 540 | 288,000 |
| **Total** | **1,260** | **672,000** |

OOS evaluation costs are additional.

Two corrections must precede scheduling.

1. The blueprint's 17-cell reference table actually lists 16 problem-budget cells. Stage 2 contains 18. Reconcile the benchmark ledger and rescore historical exclusive utilities under $U_{\rm cov}$.
2. Five paired seeds have a minimum attainable exact two-sided signed-rank $p$-value of 0.0625 without ties. Use Stage 2 for falsification and model selection. Preserve confirmation for the frozen solver.

I recommend retaining G1–G5 as demanding development gates, supplemented by the cross-site information test and the precise decision rules in the report.

---

## Final editorial decision

| Decision | Ruling |
| --- | --- |
| Tan-inherited sequential optimization pivot | **GO** |
| Original clamped LODO variance estimator | **REJECT** |
| Corrected A/B/C competition | **GO** |
| Original horizon-deferral formula | **REPLACE** |
| Revised four-theorem program | **CONDITIONAL GO** |
| Isolated Stage 1 build | **AUTHORIZE WITH AMENDMENTS** |
| Stage 2 Slurm pilot | **HOLD pending Stage 1** |
| Confirmation seeds 300..319 | **KEEP SEALED** |

The strongest version of this paper would establish **when learning noise at one design improves a chance-constrained Pareto decision elsewhere, how much that information is worth, and when purchasing it dominates another exploration call**.

That is the research question around which I would build SCAP-HetKG.

SCAP_Stage0_Review.pdfSCAP_Stage0_Review.mdSCAP_Stage0_Checks.py

ChatGPT 可能会出错。请核查重要信息。
