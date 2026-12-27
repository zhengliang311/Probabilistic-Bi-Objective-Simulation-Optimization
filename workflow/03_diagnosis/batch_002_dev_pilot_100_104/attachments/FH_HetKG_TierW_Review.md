# FH-HetKG | Tier-W milestone and failure diagnosis

**Decision on 27 December 2026 · Strategic fork · Confirmation remains closed**

**Recommended next experiment.** Retain the option to discover a new region before spending heavily on its current rival. Replace the present certification rule with a finite-budget allocation over whole blocks of draws. Fit one likelihood for each simulated outcome, including the event it implies. Optimize the reported set under the actual utility and a separate reporting-risk constraint. Test a single competing explanation for the tail failures on development seeds 100–104.

The strongest paper would establish **when delaying certification is valuable, how much capacity an opening consumes, and when information from a repeat justifies reversing the order**. A claim of universal deferral optimality is false. The operational pilots give strong reasons to address calibration and search together.

## 1. Scope and evidence

I compared [the two revisions](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/compare/11a95fcb6177603ee3768cef5e03bcef71b3bd44...aeff15a972ee28bd43940cc3a8070e486753f3bc). The review revision adds only the dossier. All four solver modules, runner and test file have identical Git blobs at both revisions. All three attachments match the review revision byte for byte. Sixteen retrieved files agree with the [source manifest](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/SOURCE_MANIFEST_SHA256.json). The synthetic suite, both operational simulators, comparator adapter and parent optimizer also match their Git blobs at `c682a03`. This is a targeted source check. It does not establish the runtime identity of each remote job.

I used no simulator calls, no HPC jobs, no unpublished precursor results and no blind seeds. The accompanying Python checks use pinned functions, deterministic counterexamples and the analytic synthetic reference. I did not reproduce the full test suite, fit a new policy, inspect raw shard records or time a candidate architecture. Unless explicitly derived here, empirical numbers are from the supplied development dossier. This distinction matters because the official [analyzer, lines 299–325](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py#L299-L325) withholds the report until the merge is complete.

### What each gate currently establishes

| Gate | Independent disposition | Decisive evidence or condition |
|---|---|---|
| G1 | Fail | At 800, ED loses to the parent by 0.1368 raw HV, 0.0565 utility and 4.5 percentage points of CVR. Microgrid loses by 0.01156 raw HV, 0.00768 utility and 38.2 points of CVR. ED also loses HV and utility to FixedStage. |
| G2 | Fail overall, pass at 800 on reported means | At 300 and 500 the required comparisons include Hom at 0.9925 and 0.9907. At 800 the margin over Hom is just 0.0037. |
| G3 | Fail independently of missing rows | Null CVR is 8.2% and 6.2%. At ED 500, Unrep beats Full in HV and utility, 0.5402 / 0.2309 versus 0.3838 / 0.1526. Microgrid 500 Hom also beats both metrics. ED 800 Unrep has only two runs. |
| G4 | Fail | 423.7 s versus 714.0 s gives 1.685×. At that parent time, the 4× condition binds at 178.5 s. The proposed engineering goal below 150 s is stricter. |
| G5 | Withhold | Exact set optimality and unrestricted deferral are contradicted below. The partial panel cannot provide a final receipt. I found no evidence of use of confirmation seeds in the reviewed development builder. |

The [actual gate implementation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py#L202-L285) treats lower operational mean HV against parent or FixedStage as review if the strict utility and CVR requirements pass. At 800, externals require higher HV and utility with no CVR increase. An internal inversion is **jointly higher HV and utility**. Higher HV and lower CVR alone are a diagnostic. The HD-Nonlin-20 500 row even has worse Gauss CVR, 0.030 versus 0.024. Synthetic utility contrasts absent from the compact table must come from paired records.

The [builder](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py#L22-L76) defines 17 cells, 13 common methods and NoBasis in five cells, hence 1,130 runs. All have `record_trace=False`. The runner produces operational raw HV and the analyzer [pools feasible fronts](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py#L127-L180) across budgets, methods and seeds for ratios and distances. Distances omit empty fronts. Require the interim aggregation code, pool denominator and `distance_n` before comparing them across revisions. The pinned script will not issue a complete 1,127-row report. Its exact two-sided signed-rank test has minimum attainable p-value $2/32=0.0625$ at five nonzero pairs, before Holm. Non-rejection cannot demonstrate equivalence. Use the existing mean and review rules unchanged.

### How much the island result establishes

The [fixed generator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/benchmarks/synthetic_suite.py#L86-L93) has $g=1+9\sum_{j>1}u_j/4$, $f_2=g-u_1^2/g$. Setting nuisance coordinates to zero weakly improves feasibility and decreases $f_2$ at fixed $u_1$. The exact grid front has $100u_1\in\{0,\ldots,4\}\cup\{78,\ldots,100\}$. The following are analytic ceilings, never policy inputs.

| Quantity | Value |
|---|---:|
| Entire raw HV | 0.974393 |
| Left-only and right-only maximum HV ratios | 0.617687 and 0.598521 |
| Best five-run mean with one single-island result | 0.923537 |
| Minimum individual ratio implied by a rounded 0.9961 mean | 0.98025 |
| Best attainable ratios with 7 and 8 returned points | 0.991962 and 0.993389 |
| Best attainable ratios with 10 and 11 returned points | 0.995673 and 0.996396 |

The cardinality calculation uses $D_1(j)=0$, $D_{k+1}(j)=\max_{i<j}\{D_k(i)+(x_j-x_i)(r_2-y_i)\}$ and the final strip to $r_1$. The 800 mean entails both islands in **every returned feasible set**. It does not identify which component caused that success. FixedStage already reaches 0.9936, Gauss 0.9938 and Hom 0.9924. A commitment to a tiny final list can fail G2 even with perfect calibration. One missed island makes either reported short-budget Hom result unbeatable. To distinguish search failure from certification failure, record whether a point in each region was proposed, sampled, eligible, and returned. Assign region labels only in the evaluator.

## 2. Reassessment of the five causes

### 2.1 Search and representation | plausible, partly misstated

[Optimizer lines 64–119](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py#L64-L119) use box Sobol initialization, six repeated anchors, global random candidates, crossover and ARD mutations with radius $W^{-U}$ for $U\sim U[0,1]$. This already spans scales. It lacks systematic lattice polishing and smooth initial coverage. A unit-norm spectral direction spreads its mass over many coordinates. A nominal one-grid-length step can therefore round to exactly the parent. Log pre- and post-rounding unique counts by proposal and basis, including the final fill, which does not deduplicate new extras against one another.

The [first mean fit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L390-L429) starts isotropically with a 35-iteration cap. Warm fits cap at 12. There is no separate isotropic optimization and no check on the returned optimizer status. The mean kernel is one ARD Matérn plus an isotropic linear kernel. The linear term and an isotropic radial kernel are invariant under an orthogonal transform. Spectral gains must come from anisotropy, variance modeling or proposal geometry. This is why a near-unit spectral selection rate alongside a NoBasis win deserves a crossed experiment.

[Refitting](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py#L218-L227) uses summed scores with a two-nat preference for box. `basis_rate` is the fraction of refits selecting spectral, not a switch count. The tail warm start is discarded at every scheduled refit. NoBasis changes both representation and proposals. A correlation between basis occupancy and HV is not an intervention on either mechanism.

[Admission](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L69-L86) requires both sufficient probability and objectives inside the reference. Zero admitted can mean no plausible feasibility, no in-box objective pair, or both. For independent nondegenerate Gaussian objectives, EHVI remains positive at finite means even outside the box. With normalized means $(1.1,0.4)$, standard deviations $(0.2,0.2)$ and an empty front it is 0.023739. Underflow or deterministic support can still produce zero. Log the fraction of genuinely zero or underflowed acquisitions and actual EFI calls before assigning blame.

### 2.2 Variance selection | real defect, unproved attribution

Let $D=\operatorname{diag}(\exp(\eta_i)/n_i)$, $C=K_f+D$, $h=C^{-1}\mathbf1$, $P=C^{-1}-hh^\top/(\mathbf1^\top h)$, $a=P\bar y$. Ignoring the stated jitter and a common constant, the [Gaussian REML code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L41-L99) correctly implements

$$
-2\ell_R=\log|C|+\log(\mathbf1^\top h)+\bar y^\top P\bar y+
\sum_i\{\log n_i+(n_i-1)\eta_i+SSE_i e^{-\eta_i}\}.
$$

$$
g_i=\tfrac12[SSE_i e^{-\eta_i}-(n_i-1)+D_{ii}(a_i^2-P_{ii})],\qquad
W=\tfrac12[\operatorname{diag}(n_i-1)+D(P\circ P)D].
$$

The raw and compressed likelihoods and finite-difference scores agree in the probe. $W$ is expected information. The [returned determinant](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L209-L216) uses $I+L^\top WL$, even when the search used observed curvature. A stationary mode plus this determinant yields a Fisher approximation. Neither ordinary observed-Hessian Laplace integration nor a Fisher approximation gives exact marginal likelihood in general.

At [lines 304–356](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L304-L356), the data determine a marginal linear/quadratic relevance score with only diagonal information, normalized to $\|\psi\|_2=\sqrt6$ in the nondegenerate case. The penalty is $S=\sum_{\psi_j>0}\log^2(\psi_j/\sqrt{6/d})/8$. At $d=24$, one $\psi_j=0.01$ costs 1.913 nats. As it tends to zero the cost diverges, then vanishes at exactly zero. Removing the penalty without paying for adaptive selection risks false activation on the null.

**Direct identification test.** Save each amplitude's penalized score $e_a$, the null $\ell_0$, and $S$ at the same history and basis. Set $D_*=\max_a(e_a+S)-\ell_0$. The screen directly changes a positive choice to null exactly when $0<D_*\le S$. If $D_*\le0$, deletion alone cannot help that fit. Also compute $\operatorname{logsumexp}_a(e_a)-\ell_0$. Maximizing one prior-weighted cell instead of summing the three understates composite support by up to $\log3$. Cross the two contrasts before allowing changed choices to alter the data path.

Further issues are coupled. Mean parameters are fit against a stale variance field plus a scalar shift, then noise is reprofiled with fixed mean parameters. The alternative inherits the null intercept. The mean regularizer used during fitting is absent from the reported basis score. The common noise level is treated as known when the field switches off [at prediction](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L447-L469). Even conditionally, an estimated common level contributes approximately $(\mathbf1^\top W\mathbf1+\text{prior precision})^{-1}$ to log-noise uncertainty before other nuisance adjustments. Exact agreement among a few repeats does not establish determinism for an atomic response. ED at 800 has about **12 total contrast degrees of freedom**, six initial plus six sequential. A zero terminal amplitude records a model choice. It does not establish homoscedasticity or inactivity at every refit.

### 2.3 Tail calibration | the central error is the estimand

Use $p=P(G>\tau\mid x)$, $F=\{p\le\alpha\}$, $\pi=P(F\mid\mathcal D)$, $q=\Phi^{-1}(\pi)$ and $z_\alpha=\Phi^{-1}(.05)$. Physical event frequency, posterior feasibility and the fraction of infeasible returned designs are different quantities.

For standardized shifted exponential noise, $z=(\mu-\tau)/\sigma$ gives $p=e^{z-1}$ for $z<1$ and 1 otherwise. Therefore

$$
\delta_*(z)=\Phi^{-1}(e^{z-1})-z,\qquad
\delta_*(0)=-0.337475,\qquad
\delta_*(1+\log .05)=+0.350879 .
$$

The correct sign changes with the margin. An overall negative shift at 180 draws does not establish optimism at the 5% boundary. At the true boundary the Gaussian plug-in gives about 2.30% violation. A uniformly nonnegative correction is also misspecified. [ED](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L118-L166) uses $\log(p90+0.05)$ with threshold $\log(0.80)$, and deterministic cost. [Microgrid](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L150-L195) can pile up at 3.10 MW, but the 0.90 MW response, inverter and stored energy can saturate. Violations above 3.65 remain possible. Its [train and OOS day pools](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L221-L244) are disjoint. Neither the sign of a shift nor transfer of training risk follows from clamping.

[H2a and H2b](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/tail_gp.py#L128-L160) use a product of draw-specific probit contributions. The Gaussian deletion formula is valid at fixed fitted parameters. The variance field and hyperparameters have seen the deleted draw, offsets differ across draws, and the terms share training data. This is a composite calibration criterion. A strictly concave conditional problem in the active latent coordinates is useful, but it cannot justify exact posterior odds. H2b adds a pooled positive-part quantile excess minus one asymptotic standard error even to the nominal null. It mixes locations and predictive uncertainty and reuses the same outcomes. A logged positive shift and its within-history effect are needed to verify the Microgrid story.

[Mixture moments](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/tail_gp.py#L95-L109) are correct. [The subsequent normal projection](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py#L134-L151) can change decisions in either direction. For a margin 0.10, base variance 0.01 and discrepancy distribution $0.877\delta_0+0.123N(0,0.16)$, component-wise $\pi=0.811145$ while moment matching gives 0.719196. This example reverses admission conservatively. The delta method also omits cross-covariances. At fixed working independence a cheap diagnostic is

$$
\pi=\sum_k w_k E_\eta\Phi\left(
\frac{\tau-m_\mu+(z_\alpha-m_{\delta k})e^{\eta/2}}
{\sqrt{v_\mu+v_{\delta k}e^\eta}}\right).
$$

Use one-dimensional quadrature on stored states. Compare classification switches with matched raw outcomes. The [correlation approximation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L140-L156) separately credits mean, noise and indicator information extracted from the same response. A deterministic indicator cannot independently add information to the likelihood of its underlying continuous draw. Its contribution must be conditional or part of one joint score.

Finally, at $n_{\rm OOS}=1000$ and true OOS $p=.05$, the probability of failing the strict empirical label is $P\{\mathrm{Bin}(1000,.05)>50\}=0.462471$. Keep that label unchanged. Report its sampling uncertainty separately. This explanation does not apply to the synthetic null, which uses exact truth.

### 2.4 Allocation | two mathematical failures precede tuning

**The scored set is different from a sum of local admission decisions.** For a fixed set $S$, [realized utility](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L81-L110) is

$$
U_\beta(S)=HV(S\cap F)-c\sum_{i\in S\setminus F}[HV(S)-HV(S\setminus\{i\})],\qquad c=(1-\beta)/\beta=3 .
$$

An overlap can be rescued by another feasible design, while the penalty is only for a failed design's exclusive region. With reference $(1,1)$ and independent feasibility probabilities 0.70 for $(.1,.2)$ and $(.2,.1)$, the rule returns empty and the pair has expected utility $0.64(1-.3^2)+.16(.7-3\cdot.3)=.5504$. If the 0.75 requirement is hard, take $(.1,.1)$ with 0.76 and $(.2,.2)$ with 1. Both qualify. The code keeps the former alone, worth $0.81(4\cdot.76-3)=.0324$. The latter alone is worth .64. Both alternatives are admissible one-point Pareto sets. Thus the global Bayes claim fails even under the hard filter.

**Demand can miss increasing marginal value.** In [the exact implemented demand routine](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L159-L176), take one active site with $\Delta=1$, $q=0$, $v_\mu/\sigma^2=.075$, known variance, no discrepancy, $z=z_\alpha$. Then $\rho_b^2=.075b/(1+.075b)$. The eight incremental option values are

$$
(.000736,\ .006570,\ .010876,\ .012310,\ .012453,\ .012069,\ .011480,\ .010830).
$$

The first is below .001, so the prefix rule reports **zero demand** despite $K(8)=.077324$. No crowding, tail misspecification or uncertainty about $\eta$ is needed. A marginal comparison at one draw cannot decide whether an indivisible block is worthwhile.

There are further [allocation asymmetries](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py#L122-L210). At $H>8$ the constraint gets perfect resolution, whereas an objective with latent variance $V$ and observation noise $\nu$ always gets posterior-mean displacement SD $V/\sqrt{V+\nu}$, even at shorter multi-draw horizons. The matched $b$-draw SD is $V/\sqrt{V+\nu/b}$. Replication values ignore objective learning, displacement of the frontier and information transferred to other sites. The active set filters plausible probability at .15 and uses different eligibility when binding. A zero-admission state can still have a large active set. Demand is capped at eight per site and $B/4$ overall. Binding is recomputed each draw, so it can release again. This is a receding policy with a perfect-information approximation. The optimizer does not solve the full Bellman equation.

The [test suite](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py#L372-L499) verifies useful identities and implementation behavior. The tail test uses 64 sites with 40 draws each, versus hundreds of singletons here. The horizon tests enforce the chosen switch. Neither is a test of global policy optimality. The [parent Lean file](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v2/lean_proofs/SHetKG_Theorems.lean#L570-L642) proves a local utility factorization and simplifies the expression **after** substituting the limiting probabilities. It does not establish convergence of the bivariate CDF, set optimality or the v3 allocation theorem.

### 2.5 Runtime | the proposed speedup has several dependencies

[Reconditioning](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py#L504-L556) skips variance Laplace when $\tau_\eta=0$. A null append already uses a bordered update. A repeat refactors, and a nonzero variance field refits its mode with dense likelihood and curvature work. [Tail Newton](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/aeff15a972ee28bd43940cc3a8070e486753f3bc/s_hetmoo_2026/s_hetmoo_v3/tail_gp.py#L41-L70) also factors a dense matrix at each iteration. Spatial tail training prediction and training log-variance uncertainty each solve with $m$ right-hand sides. Full objective prediction costs $O(Cm^2)$ for $C$ candidates. Every scheduled refit may train six response/basis combinations. The claimed 2,400 dense variance refits and a fivefold wall-time gain are unverified.

If one block is accelerated fivefold, its original share must exceed $(1-150/423.7)/.8=80.75\%$ to reach 150 s. Even eliminating it entirely requires over 64.60%. Measure the entire single-thread execution, including simulation and initialization as the runner does. Separate all fit, update, prediction, candidate, allocation and terminal work. Keep both absolute time and the paired parent ratio. The 800 mean uses three problems and 15 runs.

## 3. Common decision law for the redesign

### Terminal decision with auditable loss

Keep the reference, $\beta=.25$, strict feasibility, fallback and all scored metrics frozen. Retain $\pi_i\ge .75$ as an eligibility floor. I propose a **separate internal reporting-risk constraint**, used across problems without looking at their name,

$$
\sum_{i\in S}(0.99-\pi_i)\le0,\qquad S\ne\varnothing .
$$

For a calibrated posterior and the selected nonempty set, $E[\mathrm{CVR}\mid\mathcal D]=|S|^{-1}\sum_i(1-\pi_i)$ even with dependent events. This targets posterior expected error. It gives no unconditional five-seed guarantee. It can reduce HV, particularly in Microgrid. If no set passes, preserve the safest operational fallback, record zero certified utility, and include the fallback in every existing operational metric. Count cases where the additional constraint alone emptied the set. A policy winning by frequent abstention is a failed design. A fixed, unselected site with no violations would need 90 draws for a one-sided 99% binomial upper endpoint below .05. Eight give $1-.01^{1/8}=.43766$. The budget requires defensible sharing of information.

Here is a computationally useful **two-dimensional theorem candidate**. Let a legal antichain be sorted by increasing first objective $x_j$ and decreasing second objective $y_j$ in normalized coordinates, $y_0=x_{k+1}=1$, $d_j=x_{j+1}-x_j$. Coordinates are fixed in this lemma. Let $F_j$ denote feasibility and $I_j=F_j^c$. Then

$$
E U_\beta(S)=\sum_{j=1}^k d_j\left[
\sum_{\ell=1}^j (y_{\ell-1}-y_\ell)
\left(1-P\left(\bigcap_{i=\ell}^j I_i\right)\right)
-c(1-\pi_j)(y_{j-1}-y_j)\right].
$$

**Proof.** Each horizontal band within strip $j$ is covered by exactly indices $\ell,\ldots,j$. An exclusively owned band has $\ell=j$. Integrating coverage and the penalty gives the identity. For independent events the expected covered height satisfies $h_j=\pi_j(1-y_j)+(1-\pi_j)h_{j-1}$ with $h_0=0$. The checks compare this recurrence to enumeration on all 31 nonempty subsets of five points.

A useful lower bound credits the deepest two covering designs in each strip. Replace its expected height by

$$
\underline h_j=\pi_j(1-y_j)+P(I_j\cap F_{j-1})(1-y_{j-1}),
$$

omitting the second term at $j=1$. The total error is nonnegative and at most

$$
B_2(S)=\sum_{j\ge3}d_j(1-y_{j-2})P(I_j\cap I_{j-1}).
$$

Indeed earlier designs help only when both last designs fail. This bound uses pairwise probabilities and permits correlation. Under independence and pointwise eligibility .75, a uniform bound is $0.25^2$ times the bounding rectangle. For strong common shocks use the actual joint or a conservative upper bound, never the product by default.

The resulting lower-bound score depends on triples of consecutive designs. A longest-path dynamic program over ordered admissible pairs, with sentinel endpoints, adds strip $j$ when appending $j+1$. It costs $O(K^3)$ time and $O(K^2)$ memory for $K$ shortlisted points at a fixed risk price. For the hard risk constraint keep nondominated cost–reward labels, adding $.99-\pi_j$ once per selected point. Negative costs require keeping recoverable prefixes. With up to $L$ labels per pair, transitions cost $O(K^3L)$ before pruning and memory is $O(K^2L)$. Worst-case label counts can be exponential. A bounded implementation can round risk charges upward on a grid and allow a zero bin for exact zeros. This is conservative, can miss boundary-feasible sets and must log the rounding gap. Alternatively retain the best primal feasible label and the dual upper bound at a price. Do not silently declare integer strong duality.

**A computable accuracy certificate.** For $j\ge2$ add $(1-y_{j-1})P(I_j\cap I_{j-1})$ to the lower height to bound the strip from above. This upper height is just $\pi_j(1-y_j)+(1-\pi_j)(1-y_{j-1})$. When both last designs fail, all earlier feasible coverage has height at most $1-y_{j-1}$. Both bounds therefore use the same pair-state recursion. Run it twice. The difference between the optimized upper bound and any feasible lower bound certifies the loss over the fixed shortlist, including the unknown maximizing set. Use an exact or relaxed risk constraint for the upper program, never conservative cost rounding on that side. If joint probabilities are unavailable, replace $P(I_j\cap F_{j-1})$ in the lower program with $\max(0,\pi_{j-1}-\pi_j)$. This remains valid with arbitrary dependence.

The companion implements this calculation with risk labels. On seven synthetic coordinates with six weighted joint feasibility scenarios, the lower value is 0.48743227, the utility of the chosen set is 0.48768187, exhaustive maximization gives 0.48768187, and the upper value is 0.48822100. This is a deterministic small-instance check, not an empirical performance estimate.

For an exact constrained lower-bound maximizer $\hat S$ the expected-utility gap on that shortlist is at most $B_2(S^*)$, by sandwiching $S^*$ between its lower bound and that lower bound plus the omission. This supplies a rigorous replacement for the false universal threshold. Evaluate correlated Gaussian posterior draws of objectives only to audit rank reversals or rerank a small list of feasible finalists under the original utility. Fixed-coordinate guarantees do not automatically extend to noisy ranks. Keep high-confidence backups in the shortlist before Pareto pruning. Do not fill the list with dominated points to dilute CVR.

### Matched value of information and capacity

For local planning only, let $\Delta$ be a fixed exclusive cell area and $\lambda\ge0$ the price of one unit of reporting-risk overrun. With $c_0=1-\beta$, $c_R=.99$ define

$$
A=\Delta/\beta+\lambda,\qquad
t=(\Delta c_0/\beta+\lambda c_R)/A,\qquad
V(\pi)=A(\pi-t)_+.
$$

At $\lambda=0$ the original isolated-cell rule is exact. For an inexpensive online price solve the continuous fractional cell relaxation at each rebuild, then freeze the price for that epoch. First include all eligible positive-area cells with $\pi_i\ge c_R$. Against their total credit $\sum_i(\pi_i-c_R)_+$, sort the remaining eligible cells by $\Delta_i(\pi_i-c_0)/[\beta(c_R-\pi_i)]$. The marginal fractional cell gives the price, zero if capacity is slack. At zero credit choose the first excluded ratio if one exists. This follows from fractional knapsack. It is a planning approximation for the antichain problem. Exclude zero-area cells from this relaxation and solve the risk-constrained terminal problem separately. In the Gaussian experiment with rank-$b$ resolution $\rho$ and $0<\rho<1$ put

$$
u=(q-\sqrt{1-\rho^2}\Phi^{-1}(t))/\rho,\qquad
M_b=A[\Phi_2(u,q,\rho)-t\Phi(u)].
$$

This follows by writing the future feasibility probability as $\Phi((q+\rho Z)/\sqrt{1-\rho^2})$ and integrating over $Z\ge-u$. Use $M_0=V(\pi)$ for an existing cell and zero current value at a new site. Dominated convergence yields $M_\infty=A(1-t)\pi$. At zero price this is $\Delta\pi$. With a positive price, it is $(\Delta+\lambda(1-c_R))\pi$. The price is internal and never enters the scored utility.

Given local parameter covariance $V$, one-observation Fisher matrix $J$ and gradient $a=\nabla g$ of the probit risk, use

$$
V_b=(V^{-1}+bJ)^{-1},\qquad
\rho_b^2=1-\frac{a^\top V_b a}{a^\top V a}.
$$

This is an exact Gaussian linear experiment, an approximation for a fitted non-Gaussian likelihood. A degenerate known margin has zero learning value. Use the full one-draw score for $J$. For learned objectives use the analogous preposterior covariance $D_f(V-V_b)D_f^\top$ with $D_f$ the objective Jacobian. Under independence one may use analytic EHVI with matched $b$ for a new design. For existing designs update objective position against the frontier **excluding self** and subtract the current value. For correlated outputs integrate the local predicted change jointly on a bounded shortlist using common deterministic quadrature or common randomized nodes. Factoring those expectations is not exact. Keep the comparison tied to the same frozen reference, prices and horizon.

### Route A planning rule

Set $H=B-t_{\rm spent}$. Conditional on the current archive, assign nonoverlapping cells or declare the approximation from frozen exclusive and incremental areas. For an existing site define the cumulative gain $K_i(b)=M_{ib}-M_{i0}$ under fixed cells, with the matched objective extension just described. Let $E_x(b)$ be the gross value of a new option, counting its first draw within $b$. Define the optimal frozen certification curve by

$$
F_0(h)=0,\qquad
F_j(h)=\max_{b\in\mathcal B_j,\ b\le h}
\{F_{j-1}(h-b)+K_j(b)\},\quad 0\in\mathcal B_j .
$$

For $k$ existing sites the exact restricted decision with at most one fresh opening is

$$
\text{open if}\quad \max_{x,1\le b\le H}
\left[E_x(b)-\{F_k(H)-F_k(H-b)\}\right]>0.
$$

The term in braces is the forgone certification value of the entire block. Take one draw of the winning opening. Otherwise take one draw from an existing site in the optimal plan, prioritizing the largest loss if that site's block is forbidden. If no existing or new option has any positive value, draw from the full-support search stream, with the paid coverage rule in Section 6 taking precedence. Use the new posterior to replan. For a changing front this is a receding approximation. It need not allocate every later draw in the winning block. Log planned and delivered blocks and reversals to detect repeated postponement.

**Why this can preserve exploration.** When $F$ is nearly flat, a small but reachable remote-island option can beat the opportunity cost. When several noisy incumbent decisions are resolvable, the same cost can be large. Even the first eight draws in the counterexample are now visible. No fixed terminal percentage, active probability cutoff, prefix test or abrupt $H=8$ perfect-information switch is needed. An empty frontier has $F=0$ unless uncertain sites can credibly earn future value. Include such sites regardless of current admission. Never sum overlapping optimistic gains as exact utility.

**Complexity.** With $M$ shortlisted openings, a full grid costs $O(kH^2+MH)$ plus model integration. For production use $\mathcal B=\{0,1,2,4,\ldots,2^{\lfloor\log_2 H\rfloor},H\}$, giving $O((kH+M)\log H)$ and $O(kH)$ with backpointers. Use forward and backward tables for per-site exclusion. The recurrence is exact on the grid. A computable upper bound for unrestricted integer allocation charges the lower endpoint of each interval but credits its upper endpoint for nondecreasing curves, or the interval maximum if monotonicity fails. Subdivide consequential intervals by this gap. This removes the assumption of decreasing marginal KG. Capped lists and missing cross-site effects remain approximation terms.

## 4. Route A | One threshold likelihood and a finite-budget block decision

This is my recommendation. Its advantage in a budget of 300–800 is that a continuous measurement still identifies location and scale, and only the discrepancy relevant to the actual threshold consumes scarce event information.

### A1. Variance prior and conditioning

For each response scale, use $\eta_k(x)=a_k+I_k\tau_k u_k(x)$ with proper prior $a_k\sim N(a_{0k},s_{0k}^2)$, $P(I_k=0)=P(I_k=1)=1/2$, $\tau_k\mid I_k=1\sim\text{half-normal}(1)$ in log-variance units. Center $u_k$ on a fixed initialization measure to remove the intercept. A single nonparametric prior on transformed inputs $z$ is

$$
K_\eta(z,z')=\tfrac12\sum_j w_j k_{5/2}(|z_j-z'_j|/\ell)
+\tfrac12 k_{5/2}\!\left(\sqrt{\sum_j w_j(z_j-z'_j)^2}/\ell\right),
\qquad w_j=\frac{\xi_j^2}{\sum_l \xi_l^2},\quad \xi_j\sim N(0,1).
$$

Here $k_{5/2}(r)=(1+\sqrt5r+5r^2/3)\exp(-\sqrt5r)$. The induced Dirichlet$(1/2,\ldots,1/2)$ weights support sparse directions without a divergent penalty against small relevance. Use separate mean and variance relevance. Keep the mean's structured linear component. Use the same feature code in both bases. Optimize regularized latent coordinates or integrate them approximately, never maximize the singular Dirichlet density on the simplex. Bound numerical scales and report sensitivity. Use the initial design to set units and start predictive comparison only on subsequent draws. For an optimization implementation fix the radial norm of the relevance vector, whose scale is otherwise unidentifiable. A mode on the sphere alone has no automatic sparsity bonus. The stated sparse mass is a property of the integrated prior. Use quadrature, sampling or a bounded variational approximation to retain it, or label learned weights empirical Bayes and ablate their contribution.

One lean implementation fits two forecasts for each output's variance, common-scale and field, holding other active factors fixed within an epoch. Accumulate the paired **prequential** score
$$
D_t =\sum_{s>t_0}^t \log\frac{\hat p_{1,s-1}(Y_s\mid x_s)}{\hat p_{0,s-1}(Y_s\mid x_s)} .
$$
Use only information available before each outcome. At a scheduled update use the field for $D_t>0$ and the common level otherwise. For a mixed response score the appropriate conditional density or use the joint forecast with only that switch changed. The field is actually off when the null wins, and common-level uncertainty stays active. Score the tail null analogously. This is predictive model selection, not an exact posterior model probability. It cannot force ED activation. The falsifier is failure to improve predictive dispersion and chance-boundary error on new outcomes. If a deterministic cost is documented by the simulator interface it may use a degenerate channel. A black-box implementation should otherwise retain a small estimated noise component.

Approximate each kernel with a growing, nested set of $r$ inducing features $b(x)=K_{xZ}K_{ZZ}^{-1/2}$ and optionally an independent **site** residual $d(x)=K_{xx}-b(x)b(x)^\top$. The residual is shared across repeats at that site. Freezing features and scale parameters in an epoch yields a particularly simple Gaussian subroutine. With $B_f=[\mathbf1,b]$, $D_{ii}=e^{\eta_i}/n_i+d_i$, and $\Lambda=\operatorname{diag}(0,I)+B_f^\top D^{-1} B_f$,

$$
P=D^{-1}-D^{-1}B_f\Lambda^{-1}B_f^\top D^{-1},\qquad
\log|C|+\log(\mathbf1^\top C^{-1}\mathbf1)=\log|D|+\log|\Lambda|.
$$

Adding or changing one site's weight is rank one. Update the right-hand side by its change in weighted mean. A triangular update costs $O(r^2)$ per output. If retaining full kernels instead, a new point uses a bordered factor and a repeat a diagonal downdate by $\sigma_i^2/[n_i(n_i+1)]$ at fixed site variance, cost $O(m^2)$. Changing many noise levels invalidates those one-site formulas.

For non-Gaussian observations use one local quadratic likelihood site per new draw with score $s$ and positive curvature $J$, update precision by $B_x^\top J B_x$ and natural parameter by $B_x^\top(s+J\theta_x)$ for a local linear map $\theta_x=B_xw$. This is a Gaussian approximation. Rebuild from compressed data at geometric checkpoints and at the terminal decision, removing all old quadratic sites before the rebuild. A current repeat does not trigger a dense global mode solve. Monitor prediction differences against an exact dense conditional solve on small stored prefixes. Do not transfer the original KKT certificate to this online approximation.

### A2. Single non-Gaussian model that retains continuous data

Use a normalized threshold split. For a base Gaussian density $\phi_\sigma(y-\mu)$ for $G$, put $z=(\mu-\tau)/\sigma$, $s=2\mathbf1\{y>\tau\}-1$ and

$$
g=z+I_\delta\{a+(e^\kappa-1)(z-z_\alpha)+u_\delta(x)\},\qquad
f(y\mid x)=\phi_\sigma(y-\mu)\frac{\Phi(sg)}{\Phi(sz)}.
$$

Use a zero-mean, centered low-rank field for $u_\delta$ and shrink its amplitude, $a$ and $\kappa$ toward zero with proper priors. An initial design choice is SD 0.35 in probit units for the intercept and field amplitude prior and 0.5 for log slope, fixed across cases. Test prior-predictive dispersion before freezing. No sign constraint is imposed on the discrepancy. The slope is positive at fixed field. The common offset $a$ learns boundary displacement and the slope allows the sign to change across the margin. The global spike $I_\delta=0$ restores an actual Gaussian. A strong slope–field confounding diagnostic is the condition number after projecting the field off the fitted intercept and margin on the initialization design.

On each side, the base integral is $\Phi(sz)$, so the new integral is $\Phi(sg)$ and $p=\Phi(g)$. Each draw appears once. For site $i$ the exact log likelihood is

$$
\ell_{G,i}=\ell_{N,i}
+E_i\log\frac{\Phi(g_i)}{\Phi(z_i)}
+(n_i-E_i)\log\frac{\Phi(-g_i)}{\Phi(-z_i)} .
$$

Thus $(n,\bar G,SSE,E)$ suffices for this model. Evaluate the ratios on the log scale. At fixed base parameters it is a concave probit problem in the linear discrepancy predictor. The joint mode with learned scales, slope and kernel is not generally concave. Weakly populated sides may make the tilt unidentifiable. Compare out-of-prefix event log loss and continuous log density separately.

**Meaning of the variance.** $\mu,\sigma^2$ are Gaussian base location and scale. With $p_0=\Phi(z)$ and $d=\phi(z)(p-p_0)/[p_0(1-p_0)]$, the physical mean is $\mu+\sigma d$ and physical variance is $\sigma^2(1-zd-d^2)$. Return the log of the latter to the synthetic variance evaluator. Use stable truncated-normal moment formulas at extreme margins. A zero base-field amplitude need not imply constant physical variance when the tilt is active. Log both.

If modeling dependence is important, the same likelihood multiplies a three-variate Gaussian density by the same ratio. Use one regularized common correlation matrix $R$ in $\Sigma=D_\sigma R D_\sigma$. Site statistics become $(n,\bar Y,S,E)$ with scatter matrix $S=\sum(Y-\bar Y)(Y-\bar Y)^\top$. Then the two physical objectives are $m_{1:2}+\Sigma_{1:2,3}d/\sigma_3$. Equivalently parameterize the desired physical objective means directly and subtract this correction in the Gaussian base. A diagonal $R$ is the cheaper special case. For the initial route I would use a single regularized $R$ and physical-mean parameterization for all problems. ED wait and the ED event share a queue, and Microgrid outcomes share a day. Do not assume a product of EHVI and feasibility is exact there.

For a local parameter vector $\theta$, the correct information splits as

$$
J=\frac{\phi(g)^2}{\Phi(g)\Phi(-g)}\nabla g\nabla g^\top
+\sum_{s=\pm1}\Phi(sg)\operatorname{Cov}_{N}\big(\nabla_\theta\log f_N(Y)\mid s\big).
$$

This follows from conditioning the score on its event. When the tilt is identically zero this recovers ordinary Gaussian information. No extra independent Bernoulli update is added. Compute $\pi=P(g\le z_\alpha\mid\mathcal D)$ by local Gaussian projection or low-dimensional quadrature. With surviving uncertainty across hypotheses average **probabilities** over them. Do not collapse the mixture first.

**Trade-off.** The model learns the correct threshold probability in its specified family but assumes Gaussian shapes within the two sides. A point mass below the threshold can distort the base scale and hence the shrinkage target. An arbitrarily flexible tilt is also too expensive to learn on a few extreme events. This is precisely the question for the competing model in Section 5.

### A3. Search, reference and basis

Use one coordinate system for prediction per fitted model and a common set of physically valid integer proposals. No benchmark labels, true axes, oracle fronts, OOS scenarios or special island endpoints enter the solver.

1. **Initialization.** Keep the existing evaluation count, including six pure-error pairs in Full. Interleave scrambled box Sobol points with smooth profiles $u=\operatorname{clip}(\mathbf1/2+Q^\top\operatorname{diag}((1+j^2)^{-1/2})v,0,1)$, where $Q$ is orthonormal DCT-II and $v$ comes from centered Sobol coordinates. Normalize the smooth component to a Sobol-drawn physical amplitude before projection. Preserve a box-only stream in every dimension. Select initial pairs across the resulting joint design before observing outputs. The same initialization is used by the two tail competitors.
2. **Lock.** Use one predeclared prefix, for example the first twice-initial design length in evaluations, to compare cumulative one-step predictive log scores on the same sampled locations, with equal prior weights. Fit a tied-range model first, then warm-start regularized ARD and check projected gradient and line-search status. Lock the better representation once, with an explicit tie rule. This is a model-selection checkpoint, never a replication stage. Keep both sources of geometric moves available after the lock. A wrong early lock can be costly. Retain the ordered/permuted pair as a post-freeze control. No tuning from the blind permutation case.
3. **Lattice search.** Among the fixed candidate budget use global space-filling draws and one projected line search through objective extremes and high option-value parents. Directions are $e_j$ and $Q^\top e_j$. For $W=\operatorname{diag}(x_{\max}-x_{\min})$, a move is $x'=\Pi_\mathcal X(x+\operatorname{round}(a Wv))$. Use the first nonzero lattice breakpoint in each sign, one larger log-spaced step or a line endpoint, and select directions by posterior relevance. In particular $|a|>1/(2\|Wv\|_\infty)$ avoids a zero move before clipping. Polish the top candidates once in both frames. Deduplicate after clipping. Keep one full-support stream. Include both cost extremes and an unresolved remote option in the shortlist. No policy access to post hoc region labels.
4. **Reference.** If the eligible in-box set is empty, form an anchor $x_a$ with highest $\pi$ among observed sites, breaking ties by normalized distance to the box. In normalized coordinates use $r^a_j=\max(1,\hat f_j(x_a)+s_j)$, where $s_j$ is a fixed initialization scale such as the root mean square deviation of normalized objective observations with a positive numerical floor. Use this common temporary reference for both action classes in that decision. Return to $(1,1)$ once an eligible in-box set exists. Terminal utility and evaluation always use $(1,1)$. Report padding duration and how often a padded action would differ. This is an explicit search surrogate. Its value cannot be credited as scored utility.

To preserve the named NoBasis ablation, switch off all spectral use for that gate arm. A separate diagnostic can hold pools fixed while switching only the predictor and vice versa. The original FixedStage changes initialization to 17% of budget and repeats each initial site about three times. Unrep also changes initialization. Preserve both named comparisons and add a matched-prefix scheduling contrast before attributing differences to timing.

### A4. Complexity and feasibility target

Let $r$ be total active feature rank per small latent block, $C$ raw candidates, $M$ shortlisted openings, $k$ existing options and $J_0$ optimizer iterations per rebuild. With a fixed number of response blocks and quadrature nodes the online cost is $O(r^2+C(dr+r^2)+(kH+M)\log H)$ plus the cost of forming the local option curves and HV strips. For $P$ frontier points, analytic candidate EHVI adds $O(CP)$ and matched local curves cost $O((k+M)P\log H)$ for fixed-size observation blocks. A feature-space Fisher rebuild is $O(J_0(mr^2+r^3))$ for fixed features, plus feature generation and any outer ARD optimization. Geometric epochs make $\sum m_{\rm epoch}=O(B)$. Joint dense feature blocks can have large constants. A full dense model at those same epochs would still include $O(B^3)$ work. The proposed $O(r^2)$ updates apply only while the feature map is fixed.

For a first engineering profile try 48 mean and 12–16 scale/tail features per response, 512 raw candidates plus a bounded polish pass, and a small **action** shortlist. These are proposed compute settings, independent of problem name. Do not cap the returned front by the action shortlist. Compare doubled rank, larger pools and unrestricted integer blocks on cached small states. Log action disagreements and missing opportunities. Increase capacity only when the restricted approximation changes a material decision. At $B=800$, 150 seconds means 187.5 ms per paid draw including all refits and terminal work. A workable profiling budget is 45 s rebuild, 45 s candidate prediction, 30 s allocation, 15 s online conditioning, 15 s simulation and terminal overhead. It is a budget, not a performance forecast.

## 5. Route B | Ordered interval probabilities and a short adaptive rollout

This is a distinct alternative if coarse threshold information is reliable but the continuous law within each side is badly wrong. The principal trade is less parametric shape bias against more sample demand. It uses the same evaluator, physical lattice and isolated-cell identity.

### B1. Separate scale from the shape of the CDF

Use a coarsened response likelihood. Fix a small ordered set of finite cuts $t_1<\cdots<t_J$ including $\tau$. For example use three distinct initialization quartiles and the physical threshold, removing duplicates. When a cut equals an atom, assign equality to the interval on its left. Choose two distinct central anchors $u<v$ different from $\tau$. If necessary use two fixed offsets on the initialization scale to make the anchors distinct. Freeze cuts with initialization data and score future draws conditionally. If initialization observations determine the cuts, exclude their response likelihood from claims of exact fixed-cut inference or explicitly condition on the initialization process. The initial calls are still paid. For the clean A/B comparison use the same training prefix convention for both.

Write $P(G\le t_j\mid x)=\Phi(H_j(x))$, with outer values $-\infty,+\infty$. Set $H(u)=(u-\mu)/\sigma$, $H(v)=(v-\mu)/\sigma$. Moving outward from these anchors, use positive increments

$$
H_j-H_{j-1}=(t_j-t_{j-1})\exp[-\eta/2+h_j(x)],\qquad \sigma^2=e^\eta.
$$

Between the two anchors, normalize positive increments to sum to $(v-u)/\sigma$ and fix one relative log increment to zero for identification. This handles a threshold between the anchors. Let a single spike set all $h$ to zero. The slab uses centered Gaussian coefficients on shared low-rank inputs for the increments with a common proper scale. Then

$$
P_j=\Phi(H_j)-\Phi(H_{j-1}),\quad
\ell_G=\sum_{ij}n_{ij}\log P_j(x_i),\quad
g=-H(\tau),\quad
J_G=\sum_j \frac{\nabla P_j\nabla P_j^\top}{P_j}.
$$

$P_j$ includes both outer bins. Derivatives should use stable log-CDF differences. Each response contributes to one bin, including the threshold event. The model can represent extra mass in intervals around clamped responses and permits either direction of skew. The null is a coarsened Gaussian. A comparison to the continuous Gauss arm is still required. The anchor scale is not the true log variance of the uncoarsened response. A physical moment or RMSE claim requires an explicit within-bin distribution. For example, complete each interval with the base conditional truncated normal and use the total-variance identity. Report this imputation as a modeling assumption. Do not score invented continuous density as observed evidence. For two noisy objectives use the same Gaussian objective engines with a centered conditional bin effect if joint modeling is required. An objective–bin covariance fit uses only within-bin counts and first and second sums.

Use a fixed additive kernel $K_\eta=d^{-1}\sum_j k_{5/2}(z_j,z_j')$ with one global half-normal amplitude and a spike at zero. A sparse alternative uses the same projected weights as A for a controlled comparison. Fit using the categorical score, the same prequential null competition and feature updates. An additive variance GP reduces fitting cost but can miss congestion interactions. With $J$ fixed cutpoints and feature dimension $r$, one categorical score can be evaluated in $O(Jr)$, a dense Fisher update in $O(J^2r^2)$ using the per-cut sparse derivatives, or $O(J^3r^2)$ as a conservative unstructured bound. Epoch cost is $O(J_0[mJ^3 r^2+(Jr)^3])$ for an unstructured implementation. No per-draw $m^3$ is necessary.

### B2. Adaptive action and geometry

Obtain a small shortlist containing both repeats and new designs using the common frozen block calculation. Define $T(\mathcal D)$ as the constrained terminal value in Section 3 and $\widetilde V_h$ as the value of a declared base plan, terminal value plus its frozen continuation approximation, with $\widetilde V_0=T$. Score an action by

$$
Q_H(a)= E_{Y\mid a,\mathcal D}\left[\widetilde V_{H-1}(\mathcal D\cup\{a,Y\})\right].
$$

Sum the bin probabilities exactly. For objective responses use common quadrature draws conditional on the bin. Update the entire shortlisted posterior through feature-space rank updates and recompute the feasible set, including the possibility of a safer substitute. This one-step rollout can reward a repeat that identifies a new region. It avoids the incorrect presumption that all information stays local. Use the common action restriction for every fantasy and record the residual selection error. If $\widetilde V$ is the exact value of a given base policy and its action is included, exact greedy rollout weakly improves that policy by backward induction. An approximate frozen value has no such unconditional improvement guarantee. For $L$ actions, $J+1$ bins and $Q$ quadrature nodes, cost is $O(L(J+1)Q[\text{update}+\text{continuation evaluation}])$ per draw. Cache the common covariance projections. The 150-second constraint is more exposed than in A.

For a genuinely alternative search design, learn a convex sum $K_f=\omega K_{\rm box}+(1-\omega)K_{\rm DCT}$ on the same prefix using predictive log loss, then freeze $\omega$. This locks the geometry without a binary choice. Use a coordinate sweep of posterior acquisition in the joint physical and DCT directions with the same deduplication, global proposals and initialization as A. When no eligible point is inside the reference, minimize the expected positive normalized reference excess $\sum_j E[(f_j-1)_+]$ among plausible anchors, or use A's padded reference for matched comparisons. Keep the scored reference unchanged. The mixed representation consumes rank and can dilute a genuine spectral effect. A NoBasis run sets $\omega=1$ and suppresses spectral proposals.

### Which differences to test now

| Element | Route A production candidate | Route B full alternative | One competing hypothesis now |
|---|---|---|---|
| Tail observation | Normalized, signed threshold tilt | Ordered interval masses | Replace only A's constraint observation law with B's |
| Variance | Sparse additive and interaction slab | Additive slab | Keep A's kernel, scale budget and selection rule |
| Planning | Frozen certification curve and finite opening | Posterior rollout | Keep A's curve and identical action restriction |
| Geometry | Locked predictive winner and two-frame moves | Locked convex mixture and coordinate sweep | Keep A's basis, proposal generator and reference |
| Main risk | Misspecified conditional shape | Lost magnitude information and runtime | Measure paired transfer on both operational problems |

For the one-switch experiment, use the same objective model and dependence convention. One exact way to implement the common observation interface is to let the ordinal arm observe the bin and the continuous objectives. Its joint likelihood integrates the common Gaussian base over that bin, multiplied by $P_j/P_{N,j}$ where $P_{N,j}$ is the base marginal bin probability. The integral conditional on objectives is one Gaussian CDF difference. This keeps the common correlation parameterization, but correlated continuous objectives require retaining the individual objective pairs per bin for that integral. Its time is linear in total draws per feature rebuild. The exact compressed categorical likelihood applies to the constraint channel alone. With both arms using diagonal working dependence, the simple counts and Gaussian objective sufficient statistics suffice.

## 6. What can actually be proved

### Theorem 1 | Compression, identifiable scope and information gain

The orthogonal decomposition of replicates proves the Gaussian REML identity in Section 2. A's threshold factor adds one count per site to the Gaussian sufficient statistics. B's interval likelihood uses bin counts, conditional on the fixed cuts. Neither result makes the integrated non-Gaussian field posterior Gaussian. A site-level coarsening loses information about the full continuous law. If one uses a correlated ordinal likelihood as just described, state its extra storage cost. The exact algebra for a chosen feature kernel is separate from the approximation to the full kernel.

For a defensible finite-sample bound take a fixed feature vector $\varphi_s$ known before observation $s$, $V_t=\lambda I+\sum_{s\le t}\varphi_s\varphi_s^\top$, a target $f=\varphi^\top\theta$ with $\|\theta\|\le S$, and conditionally $R$-sub-Gaussian errors. A self-normalized inequality yields simultaneously

$$
|\hat f_t(x)-f(x)|\le
\|\varphi(x)\|_{V_t^{-1}}\left[\sqrt{\lambda}S+
R\sqrt{2(\gamma_t+\log(1/\delta))}\right],\qquad
\gamma_t=\tfrac12\log\det(V_t/\lambda).
$$

For predictable whitening use whitened features and a valid noise bound. For approximation errors $b_s$, add $|b(x)|+\|\varphi(x)\|_{V_t^{-1}}\|b_{1:t}\|_2$. A finite dictionary of prespecified feature maps permits a union bound, or learn the map on a prefix and restart the bound thereafter. This is a confidence statement for a regularized predictor, not a contraction theorem for adaptively refitted Laplace posteriors. It applies directly to a correctly represented bounded event regression with appropriate noise bound. It cannot be transferred to skewed unbounded observations, squared residuals or reused estimated weights without proof. Bound the optimization, feature and posterior-approximation errors separately. If the paper insists on the original unconditional joint-posterior statement, G5 stays closed.

### Theorem 2 | Set utility and local option value

Section 3 provides an exact coverage identity, a computable two-cover gap and an exact scalar $\Phi_2$ formula conditional on a Gaussian experiment. The local $1-\beta$ rule survives for a positive isolated cell and unpriced utility. The global rule must optimize over eligible sets. The two-cover bound is independent of Gaussian assumptions. Route A and B can share it. In a non-Gaussian rollout the exact conditional expectation replaces the scalar projection.

### Theorem 3 | Deferral value and its limit

For a fixed exploration experiment $E$ with signal $Z$ and a fixed verification budget, let $\mathcal A$ be the same finite feasible collection of verification plans before and after $Z$. Write $W(a,Z)$ for conditional expected terminal utility, including the plan's verification data and recommendation. Suppose precommitting cannot change the experiment, verification cannot redirect exploration, and the same observations can be executed later with the same law and cost. Then

$$
D=E_Z\max_{a\in\mathcal A}W(a,Z)
-\max_{a\in\mathcal A}E_ZW(a,Z)\ge0.
$$

The proof is pointwise maximization followed by expectation. Equality holds exactly when a single precommitted plan is optimal almost surely, assuming maxima exist. For two plans with difference $X=W(a,Z)-W(b,Z)$, $D=(E|X|-|EX|)/2$. This gives a measurable value of obsolescence and a strict condition, rather than a universal assertion. Under disjoint, separable frozen gains and block costs, the capacity recurrence follows by conditioning on the last block. The opening inequality then follows by comparing $F_k(H)$ with $\max_{x,b}[E_x(b)+F_k(H-b)]$.

A stronger test of the paper's central claim is to compare the deferral gain with the value of **changing the exploration decision after seeing a repeat**. Let $V_0$ be the best fixed-order, fixed-plan value over a common feasible Cartesian product of one exploration and one verification action. In the two-action experiment with order-invariant joint laws define $D=V_{E\to R}-V_0$ and $I=V_{R\to E}-V_0$, where the second action may depend on the first observation. The exact order advantage is $D-I$. Both terms are nonnegative and can be estimated on the same local posterior scenarios. The equality itself is simple. The research contribution would be a computable bound or reliable prediction of these terms under the real policy, including how the active frontier changes.

**Counterexample.** One of three regions chosen uniformly has payoff one. A repeat reveals which. Opening a region reveals only whether it is correct and the reward requires opening the correct one. With two calls, repeat first earns one. Opening first earns at most $2/3$ even if a second opening is allowed. A coupled GP can transmit just this kind of information. Thus neither a blanket delay theorem nor exact optimality of the rolling approximation follows. For either route, if a one-step continuation surrogate has uniform action-value error $\epsilon_h$ and the shortlist loses at most $\xi_h$ at horizon $h$, standard induction bounds cumulative performance loss by $\sum_h(2\epsilon_h+\xi_h)$. This is useful only with estimable error terms. Calibrate them on small exact problems.

### Theorem 4 | Recovery and finite-sample loss

On a finite lattice under stationary sampling with independent draws conditional on chosen sites, finite first moments, a nonempty feasible front, strict feasibility gaps $|p_x-\alpha|>0$ and separated objective comparisons, all sites must receive sufficient information. Global proposals alone do not imply sampling. One constructive sufficient safeguard is a full-support audit draw at square-numbered paid calls after initialization, drawing each integer coordinate uniformly with replacement. Use the same full-support subsequence as budgets grow. Count every such call in all applicable arms. It consumes $O(\sqrt B)$ draws and does not create a terminal stage. Deduct reserved future calls from $H$ when computing the discretionary capacity table. These calls may help estimation but are unavailable for planned blocks. Such an asymptotic device alone is practically powerless to find small islands at these budgets. Archive risk, variance-fit and timing effects. Do not silently insert it only for the asymptotic proof. An adapter forbidding repeats is an ablation outside this recovery theorem.

For finite-budget use, any coverage and consistency device must be present before the development gate run. A consistency safeguard is to project the working posterior for objectives and event probability onto shrinking empirical neighborhoods at each repeatedly observed site. For example, assume a valid finite uniform second-moment bound for each objective. Use site sample means and event proportions with radii proportional to $n_x^{-1/4}$ in fixed units, intersecting event intervals with $[0,1]$. Under finite variance the law of the iterated logarithm implies eventual coverage on the finite set. Keep uninformative neighborhoods before data and include this projection in terminal selection if claiming the theorem. Alternatively prove uniform contraction for the actual fitted law. Plain pointwise likelihood confidence is insufficient. With a boundary gap, the projected risk probabilities eventually become zero or one and fallback disappears. With separated objectives and positive exclusive areas, the true Pareto antichain uniquely maximizes full feasible HV up to equivalent designs. Use an exhaustive or vanishing-error terminal shortlist in the limit. Persistent pruning, ties or a fixed nonzero terminal approximation gap need separate treatment. For a global recovery claim, the reference must dominate the entire target front, or explicitly restrict the target to the reference box.

For a normalized rectangle with side lengths $L_1,L_2$, let $e$ bound coordinate errors, $R_{\rm miss}$ be true HV absent from the reachable candidate set, $R_{\rm cert}$ HV lost through false exclusions, $R_{\rm util}$ the HV cost of optimizing risk-adjusted utility instead of feasible HV on those options, and $R_{\rm solve}$ the terminal optimization gap in the same area units. Let $R_{\rm bad}$ bound area lost when erroneously accepted points fail. A useful telescoping bound is

$$
HV^*-HV(S\cap F)\le R_{\rm miss}+R_{\rm cert}
+2(L_1+L_2)e+R_{\rm util}+R_{\rm solve}+R_{\rm bad}.
$$

To make terms operational, define $A$ as sampled candidates surviving the search shortlist, $E$ as eligible sites and $\mathcal C$ as nonempty allowed reports from $A\cap E$. On the nonfallback event, take $R_{\rm miss}=HV^*-HV(A\cap F)$ and $R_{\rm cert}=HV(A\cap F)-\max_{S\in\mathcal C}HV(S\cap F)$. Write $\widehat H$ for plug-in HV of the full proposed set, $W$ for its risk-adjusted score and $S_W$ for an exact maximizer. Use $R_{\rm util}=\max_{\mathcal C}\widehat H-\widehat H(S_W)$, $R_{\rm solve}=[\widehat H(S_W)-\widehat H(S)]_+$ and $R_{\rm bad}=HV(S)-HV(S\cap F)$. The two plug-in replacements cost at most $(L_1+L_2)e$ each by translating the monotone dominated region and covering the exposed horizontal and vertical strips. Charge a full rectangle for fallback if necessary. This is a decomposition, not a nonvacuous rate by itself. Theorem 1 and search coverage assumptions must bound its terms. GD and IGD require separated front recovery. They do not follow from a small HV difference alone.

Microgrid's training-day law and OOS law differ by construction. For a target OOS theorem require equality or bounds such as $\sup_x|p^{\rm out}_x-p^{\rm train}_x|\le\epsilon_p$ and analogous objective bounds. Add these to the margins and error terms. With no transport assumption, two worlds can agree on all training observations and differ in OOS feasibility. There is no distribution-free confirmation guarantee.

## 7. Development experiment and decision rule

**First choice.** Route A is the better initial bet on all five gates. It keeps the low-noise discovery option, uses magnitude information when few binary violations are available, charges a block explicitly, and avoids a full posterior rollout per candidate. Its weakest point is the continuous base law within each side of the threshold. The single competing hypothesis is that coarsening into intervals removes enough within-side bias to offset the loss of magnitude information. Test that hypothesis by changing only the observation law, as specified in Section 5. Do not run the compound Route B policy as the first challenger. No empirical pass probability can be inferred from five design seeds.

### Predeclare the following sequence

1. **Reconcile the source and completion record.** Preserve the original partial pilot, including the failed KKT run and the two outstanding ED 800 Unrep rows. The pinned runner keeps failed keys recorded. A corrected numerical revision needs a new manifest identity and failure accounting. Do not select the two successful rows as a comparison. Document which deployed revision produced each retained record. No retired or blind split participates.
2. **Run deterministic controls before simulation.** Require raw/compressed likelihood and gradient checks, observed versus expected curvature telemetry, exact null nesting in the new likelihood, tilt normalization, stable atom-side handling, component-wise probability versus mixture projection, ordered-bin normalization, one- and two-site utility, correlated strip bounds, a rising-marginal counterexample, block DP versus enumeration, and stale versus rebuilt factors. The companion script covers a subset and is labeled accordingly. Add small exact Bellman cases where each order wins.
3. **Replay matched histories on 100–104.** The pilot manifest disabled ordinary traces. A summary cannot reconstruct latent states. Where full states do not exist, instrument the pinned policy on dev only under the specified Slurm lease. Use simulation and proposal RNG streams separated in new diagnostic runs, plus fixed common streams for quadrature. The old code uses one generator for simulator and pool draws. Paired seed labels alone do not enforce common training shocks. Keep existing protected competitors unchanged. Preserve their paired OOS scenario convention.
4. **Check mechanism before comparing policy.** Use the logs below. A change in a prediction on the same data identifies a direct numerical effect. A gain under a different search trajectory is a policy effect. Both are informative. Never use OOS feedback to update an online fit or select a design within a run.
5. **Run the one-switch challenger on all 17 development cells.** Compare both candidate policies to the matched Gauss arm. Use one common basis lock derived from the same prefix for the mechanistic comparison. Keep proposal-generation code, all budgets, null selection and terminal law identical. Once adaptive histories diverge, pools need not remain identical. For the final panel let the frozen policy's prespecified basis-selection rule operate normally. Record strict paired HV, $U_\beta$, CVR, empty-front counts, total repeats, full decision times and per-seed differences. Explicitly require the requested strict HV and CVR advantage over Gauss on Skewed, ED and Microgrid at their dev budgets. This is a separate requested success check. Do not substitute it for G3.
6. **Freeze one candidate and evaluate every gate together.** The pilot's named controls, all external methods, parent, budgets and seeds stay in place. Use a separately identified challenger and retain historical ScoreTail where required by the original manifest. No arm may silently inherit results computed under a changed policy. A winner on one surrogate diagnostic or a subset of cells cannot be promoted. Require unrounded gate calculations, all receipts, a source hash, numerical failure ledger, full timing on the prescribed hosts and both independent reviews. Keep 300–319 closed if any item fails.

| Explanation under test | Required telemetry | Finding that would change the decision |
|---|---|---|
| ED variance penalty | $D_*,S$, null and slab scores, selected amplitude by refit and basis, pure-error degrees of freedom, common-level uncertainty, next-response score | If $D_*\le0$ at the affected fits, removing the screen is insufficient. If activation increases without better dispersion prediction, reject activation as a target. |
| H2a versus H2b | Pre-draw margin, component probabilities, observed event, shift, scale and full prediction on identical sites. Use predeclared margin bands and separate the 5% neighborhood. | A negative global mean with well-calibrated boundary predictions disproves the simple sign story. A zero H2b shift during a failure weakens direct over-penalization as the mechanism. |
| Island misses | First candidate, first paid sample, first eligibility and terminal survival in each region, plus irreversible block waste | If reached early then discarded, fix selection or uncertainty. If never proposed, improve geometric coverage. If proposed but never sampled, examine finite opening values. |
| 24D search | Basis score sequence, switches, unique moves after rounding, eligible-anywhere versus eligible-in-box, padded choices, EFI incidence, within-history box/DCT score × box/DCT pool | Representation and proposal gains can have opposite signs. A stable but poor spectral fit cannot be cured by earlier locking alone. |
| Operational certification | Whole $K_i(b)$ curves, price, committed and delivered draws, objective and feasibility rank changes, fallback, false exclusions and marginal utility | Large block values with low first increments support the proposed capacity rule. Dominant information spillovers favor adaptive rollout. |
| Speed | Wall by subsystem, accepted rank, condition numbers, rebuild discrepancies, 15 matched 800 runs | Fail the engineering target if the measured mean is at least 150 s. Apply official G4 independently using its own 300 s and 4× criteria. |

For the strongest causal test, keep the initial design, candidate stream, reference and fitted histories fixed and cross only **finite versus perfect constraint resolution** with **current versus whole-block demand**. Run the resulting 2×2 first as a decision replay. A small live matched development contrast is justified only for the mechanisms that change actions. The existing Myopic comparison changes the horizon and removes the binding calculation, while FixedStage also changes the initial design. Their differences cannot by themselves isolate the deferral effect.

### Prior work and claim boundaries

[Replicated heteroskedastic GP inference](https://arxiv.org/abs/1611.05902) and [lookahead replication versus exploration](https://arxiv.org/abs/1710.03206) are established. [Inducing-variable GP approximations](https://proceedings.mlr.press/v5/titsias09a.html), [conditional transformation models](https://arxiv.org/abs/1201.5786), [kernelized confidence bounds](https://proceedings.mlr.press/v70/chowdhury17a.html) and [efficient rollout](https://proceedings.mlr.press/v124/lee20a.html) provide precedents with their own assumptions. These references support the positioning and do not prove the proposed composite algorithm. The present review makes no priority claim. Focus an Operations Research submission on the decision problem linking overlap, information and the finite cost of certifying a new option. An algebraic identity plus a fast GP would leave the central OR question open.

## 8. Dual-Model Convergence Declaration

```yaml
P0:
  - P0-01 The scored set utility contradicts global threshold optimality.
  - P0-02 Prefix demand loses valuable blocks and unrestricted deferral is false.
  - P0-03 Exact joint evidence, exact adaptive tail inference and full-policy recovery are unproved.
  - P0-04 The incomplete development panel and failed gates block confirmation.
P1:
  - P1-01 Repair sparse shrinkage and common-scale uncertainty, then verify predictive gain.
  - P1-02 Use one likelihood for the event and its measurement, and measure reporting risk.
  - P1-03 Separate search geometry, reference handling, initialization and scheduling effects.
  - P1-04 Eliminate dense per-draw work across all channels and time the entire policy.
P2:
  - P2-01 Reconcile aggregate labels, pooled-front denominators and per-seed telemetry.
  - P2-02 Correct line references, mechanism descriptions and proof-scope labels.
new_direction_proposed: yes
disagreement_status: "Partial agreement on observed outcomes. Causal attribution and global optimality remain unresolved or contradicted."
goal_achieved: no
verdict: strategic_fork
```
