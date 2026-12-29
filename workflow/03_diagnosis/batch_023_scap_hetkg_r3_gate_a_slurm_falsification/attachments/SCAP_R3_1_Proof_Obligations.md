# SCAP-HetKG R3.1 | Analytical amendments and verification requirements

**Status on 30 December 2026.** These are amendments for the Immediate planner and the adaptive odds patch. Its five-file digest is 68762d221669f60cd1933dea7434e446f4f1d52dffd8e371217716f1ff765665. The debiased log-pair and fixed-odds alternative is documented separately below. The patches are mutually exclusive. Both are experiments. Neither is a signed release.

Use the [pinned mathematical specification](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/042b1ef16bca389867afbfdc20df479ea1ab57a9/s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md) and the [Lean file](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/042b1ef16bca389867afbfdc20df479ea1ab57a9/s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean). Preserve A1–A5. Replace the singleton-order-statistic discussion and code annotations. The physical event remains strictly $G>\tau$ and the site feasibility inequality is weak.

## 1. Theorems 1 and 2

**Mean compression.** Neither patch changes the sufficient statistics, reference projection, fit, center blend, mean-risk variance, hyperparameter selection, or deletion formula. Sampling choices must remain predictable. Keep the discrepancy term in (1) for the fitted predictor. Conditional fixed-fit deletion identities and empirical prior selection answer different questions. The latent spread is a working mixture moment.

**Variance.** Preserve the nomination dictionary, prespecified cell weights, harmonic shrinkage, C standardization, cell centering and fresh-block test. Site and block size are fixed before the first simulation in each block. Conditional on the chosen site the panel SSE is $v_b\chi^2_{k_b}$ under A3. For a constant positive Gaussian null variance $s$, the forward product of alternative-over-$s$ densities is a nonnegative martingale conditional on nomination. The same holds after a proper fixed mixture over alternative scales. Dividing by the maximized common-scale likelihood can only decrease this statistic. Ville's bound plus $\sum_{o=1}^3\sum_{j\ge1}.05/[3j(j+1)]=.05$ covers all eligible looks in one run. A true deterministic node cannot pass a positive-total criterion. That statement does not justify every fitted split under general operational noise. No uniform type-I guarantee follows from finite response variance alone.

Preserve the adaptive-cell concentration event in (4) and the explicit shared-fit discrepancy in (5). A finite menu and fixed depth may leave a nonzero approximation error. Do not claim uniform consistency of the learned smooth extrapolation. With direct contrast degrees $k_i$ and bounded sharing, the site error is bounded by
$$
\frac{k_i}{k_i+16}|\bar D_i-v_i|+\frac{16}{k_i+16}|v_{{\rm sh},i}-v_i|.
$$
For convergence of the first term use an appropriate contrast strong law, for example independent streams indexed by site and block size on a coupled sequence, or summable fixed-budget bounds under the stronger tail assumptions. A response-prefix SLLN does not automatically cover adaptive regrouping into contrasts across budgets. Theorem 4 does not need a vanishing shared-fit error.

## 2. Theorem 3 replacement | Predictable odds calibration

Let $p$ be a clipped one-call predictive Gaussian exceedance probability and $Y$ the event bit. Define $D=1$ when the site had already been paid at the start of the block. Set
$$
I=D\,1\{p\le\alpha\},\quad
A_t=1+\sum_{s\le t} I_sY_s,\quad
B_t=1+\sum_{s\le t}I_sp_s,\quad
\kappa_t=\max(1,A_t/B_t).
$$
The same $p,D,I$ apply to the entire block. In particular the second call of an opening pair is still part of an opening. Only event bits and clean, frozen features enter these shared updates. The code can update the expert weights and sufficient statistics within a block because its forecasts remain fixed. A partial checkpoint is a report, not a new allocation decision.

For eligible future exposures define $T_\kappa(p)=\kappa p/[1+(\kappa-1)p]$. Both experts issue $p$ for $I=0$. For $I=1$ the stress expert issues $T_\kappa(p)$ with the *pre-block* multiplier. Both use the same numerical clip. The adjustment has a surrogate-loss derivation. Relative to the base forecast the one-bit log loss changes by
$$
\log[1+(\kappa-1)p]-Y\log\kappa
\le(\kappa-1)p-Y\log\kappa .
$$
Summing the upper bounds on eligible calls and adding $(\kappa-1)-\log\kappa$ gives $B_t(\kappa-1)-A_t\log\kappa$. Its second derivative is $A_t/\kappa^2>0$ and the constrained minimizer is the stated multiplier. This is a regularized, predictable working update. It is neither an exact Bernoulli MLE nor a consistency theorem for a physical tail. The bound is for the unclipped tilt of the base after clipping. For the actual clipped comparison a surprise gain cannot exceed $\log\kappa$ and a non-event cannot favor the tilt. With the one-count initialization, $\kappa_t\le 1+\sum I_sY_s\le 1+t$. No data-selected quantile cap is used.

The odds identity
$$
T_\kappa(u)\le\alpha
\quad\Longleftrightarrow\quad
u\le \frac{\alpha}{1+(\kappa-1)(1-\alpha)}
$$
motivates $q=-\Phi^{-1}(\alpha/[1+(\kappa-1)(1-\alpha)])\ge z$. At a given latent Gaussian mean and variance it is an exact sensitivity calculation. On uncertainty integration, $T_\kappa(E[u])$ generally differs from $E[T_\kappa(u)]$. The pilot scores predictive forecasts only in the paid, low-predicted-risk region and transports the resulting stress to all designs. This transport is a model assumption that can fail. In particular, evidence concentrated on a few bad sites may eliminate unrelated good sites. A design may be reclassified even though its own bit history has not changed.

Let $p_a$ denote the quadrature-based design probability using critical value $a$. Keep
$$
\tilde p=p_z+w_T\{\min(p_z,p_q)-p_z\},\qquad
z_{\rm plan}=z+w_T(q-z).
$$
The minimum protects $\tilde p\le p_z$ even with numerical integration error. Keep the guarded marginal anchor and the original $0.75$ cutoff. Equation (7) concerns the physical Gaussian margin. For the stressed margin add $|q-z|\sqrt{\hat v}$ to the error bound. The old order-statistic language in the Theorem 3 statement should become “one-sided working stress score.”

For the two clipped forecasts on each observed bit, write their cumulative products as $P_G,P_T$. The prequential mixture probability for that bit is the ratio of the new sum of products to the previous sum. Telescoping gives
$$
L_{\rm mix}=\log 2-\log(e^{-L_G}+e^{-L_T})\le\min(L_G,L_T)+\log 2 .
$$
Forecast adaptation and repeated fixed forecasts within a block are allowed. This identity supplies no guarantee for stress transport, feasibility of unresolved sites, or OOS calibration. Preserve the original direct guard proof, which spends its error by site arrival rank and count. The guard controls overrides only. It uses the sampled law. With .05 allocation, for example, a first-ranked zero-event site still has radius greater than .10 at 800 calls.

**NoCrossSiteVar intervention.** Hold the chosen blocks, counts, means and event bits fixed. For a discretionary pair alter its two outcomes symmetrically, preserving these values. The clean auxiliary archive excludes both discretionary responses. At fixed means and counts the mean kernel and trend inputs use the clean noise. Forecasts for loss and odds updates are recomputed with the clean variance. Thus no direct pair-spread dependence propagates to another site's score via the calibrator. Test the induction including periodic refresh, the deterministic-channel detector and intermediate checkpoints separately. A checkpoint after only the first response can legitimately differ. The focal site's local variance still changes. Policies can subsequently choose different sites. The intervention estimates a total policy effect and does not remove all sharing from mandatory or initialization blocks.

## 3. Propositions 1 and 2 | Paid screening and equal-cost prefixes

The planning slate first includes report sites by deletion priority. Other paid sites are ranked by $p_i\Delta H_i$, breaking ties by proximity to .75. Here $\Delta H_i$ is the additional area relative to the current report. This leaves the terminal full-archive optimization unchanged.

**Perfect-revelation lemma.** Assume fixed geometry, coherent current and updated feasibility marginals, exact current optimizer $S$, and a paid $i\notin S$. Reveal its binary label. Then
$$
E[W^*(p')]-W^*(p)\ge p_i\, |R_i\setminus\textstyle\bigcup_{j\in S}R_j|.
$$
On failure keep $S$ and remove negative-density members as necessary. On success the density of $i$ is one, the largest possible. If $i$ adds area, it has no weak dominator in the report. Insert it and delete dominated members, including order ties. This preserves or improves the previous density on the overlap and gains one on the additional area. Zero-increment cases need only the old report. The fixed-report score is an integral of maxima of affine densities, hence convex. Since $E[p']=p$, Jensen gives the result. For a $\xi$-suboptimal incumbent subtract $\xi$. This is a screening argument for perfect revelation, not a lower bound on the value of a noisy measurement. Marginals from the actual working model need not be coherent.

**Immediate execution.** Remove the redundant sorting of funded actions by initial score. For both costs affordable the first greedy block already maximizes that score. For one call only a singleton can be funded. With empty comparison suffix, the first block is horizon-insensitive for remaining horizons at least two, conditional on identical states and draws. The allocation gap in (14) pertains to the pre-exchange allocation. Retain the exact Fisher planning equations of R3 for the adaptive candidate.

For a funded singleton the challenger is the lowest-$J$ opposite-payment singleton. For a funded pair, choose that singleton $a$ first and then $b=\arg\min_j J([a,j])$ over all singleton actions. A repeated site is allowed. Two singleton purchases at one site give the same mean information as a pair and no direct block contrast. Freeze both complete prefixes before generating 32 common Gaussian draws. Compare $[i_{\rm pair}]$ against $[a,b]$ at cost two. If no opposite class exists skip the comparison. Reoptimize the same slate DP on each draw. Preserve the precomputed suffix when recording the funded plan and execute only its first block. If a singleton wins the remaining call returns to the discretionary budget. A future block may be chosen differently. The expected value statement applies to the priced open-loop prefixes under A4. It provides no guarantee of improvement after replanning.

The comparison is performed every fourth optional step. It does not force exploration or impose a cap. When the greedy incumbent is already a singleton no extra pair is priced in this implementation. The sampled switch threshold is numerical. Any uniform MC probability claim needs a menu-wise error allocation. No common-law interpretation should be attached to the mixed full-discovery and diagonal-learning NoCross proxy.

## 4. Fixed alternative only

The fixed candidate scores doubled odds at all previously paid sites, with identical forecasts on openings. Its $q=-\Phi^{-1}(\alpha/(2-\alpha))$ is approximately 1.9491 for $\alpha=.05$. The fixed factor is a declared sensitivity choice. It cannot capture differing tail severity across designs. Both clipped forecasts are formed from the same raw Gaussian probability, and no single bit can gain more than $\log 2$ in favor of stress.

For a Gaussian pair, $T=(G_1-G_2)^2/2=v\chi^2_1$. From $E[(\chi^2_1)^s]=2^s\Gamma(s+1/2)/\Gamma(1/2)$, the second log derivative at zero gives $\operatorname{Var}(\log T)=\psi_1(1/2)=\pi^2/2$. This motivates a Gaussian planning channel for centered log contrasts with common observation variance $R=\pi^2/2$ for positive noise. This is moment matching. The exact original Fisher information remains $1/2$. In the fixed proxy replace $n^p/2$ by $n^p/R$ in the log-covariance update, $1/2$ by $1/R$ on the variance derivative in (17), and both finite-update denominators by $R+L_{jj}$. Keep the pair's two-call cost and its mean information. The PSD and convexity arguments still apply with positive observation noise. The fitted likelihood, zero detector and forward e-test are unchanged. Non-Gaussian contrasts need not have this log moment. This comparator keeps the original opposite-payment comparison at fixed block size.

## 5. Theorem 4 and release boundary

The full paid report DP, geometry, exact guard, square-clock mandatory draws, cost accounting, bounded mean contribution and coalescing schedule are unchanged. The pathwise (21)–(22) and metric caveats are unchanged. For a finite lattice with a strictly interior nonempty true front, full-support mandatory sampling, separated site rates, common streams across budgets, well-defined optional decisions and vanishing DP error, all site counts diverge almost surely. Prefix laws and bounded sharing imply consistency of the mean center. The finite-variance iterated-logarithm rate eventually separates unequal coordinate levels at the existing tie tolerance. The site indicator laws and shrinking guard give eventually exact labels. Strict antichains and the positive exclusive squares then give eventual exact feasible HV and zero GD, IGD and CVR. Proof hypotheses exclude arbitrary distribution shift, independent uncoupled horizons and approximate reference-front errors. Neither monotonicity at 300/500/800 nor positive service at these budgets follows.

The Lean source has the same 16 axiom-report targets as the build. Neither diff changes that source. Existing integer identities cover the same interfaces. The new odds derivation, perfect-information lemma, prefix selection and Python behavior are analytical or empirical obligations. A release requires rechecking the pinned Lean 4.37.1 dependency report, no admitted proofs, migrated production tests under warnings-as-errors and the independent source audit. The local deterministic scripts do not establish kernel verification or replace the complete test suite.
