# SCAP-HetKG Round 25 | Proof obligations and precise scope

This supplement addresses the generated allocation experiments at [fd00c45](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/fd00c45eb2d2fe981772808fa677ccf02fa0206d). Numbering refers to [the theory at 042b1ef](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/042b1ef16bca389867afbfdc20df479ea1ab57a9/s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md). It is a mathematical audit of the proposed policy changes. It does not certify an executable.

## 1. Exact value of the frozen report

Let $D$ contain distinct designs and $R_i=[x_i,1)\times[y_i,1)$, empty if either coordinate is at least 1. For $\beta=1/4$, a legal report is a strict antichain with $p_i\ge3/4$. Its score is the integral of the largest covering density $q_i=4p_i-3$, with empty maximum zero. Write $V(D,p)$ for its maximum. Equal objective levels can preclude co-selection even for distinct designs.

**Value recurrence.** Delete empty rectangles and sort the remaining corners by nondecreasing $x$. Add sentinel corners $(-\infty,1)$ and $(1,-\infty)$. For each draw let $T_{ab}$ be the best score in the box between compatible endpoints, bounded on the right by $x_b$ and above by $y_a$, using only internal compatible indices. Set impossible or empty interiors to zero. Then

$$
T_{ab}=\max\!\left\{0,\max_{\substack{a<k<b,\ x_a<x_k<x_b\\ y_a>y_k>y_b,\ q_k\ge0}}
[T_{ak}+q_k(x_b-x_k)(y_a-y_k)+T_{kb}]\right\}.
$$

For any pivot, combining the two optimal subchains yields a legal chain. Its integral is at least the candidate value because the three credited regions are disjoint. Conversely take a highest-density pivot of a nonempty optimal chain. This pivot settles the whole middle rectangle. Outside that rectangle only its left or right subchain can contribute on its corresponding strip. This upper bound gives equality by induction. Endpoints with equal coordinates never both enter. The computation shares the ordering and discards a column only if it is ineligible on every draw, checking eligibility again per draw. No independence across columns is required. Complexity is $O(Bm^3)$ arithmetic and $O(Bm^2)$ space for $B$ draws and $m$ retained sites. This proves the value returned by **inside**. It does not recover witnesses or deletion values. Use the original solver for those.

**Convexity and one-label information.** Equivalently allow every strict chain and use the nonnegative parts of all densities, since one can always delete ineligible members. For fixed geometry and a fixed chain the integrand is a maximum of affine maps and zero. Integration and finite maximization preserve convexity. Revealing just label $i$ at frozen other marginals has value

$$
I_i=p_i V(p^{i=1})+(1-p_i)V(p^{i=0})-V(p)\ge0.
$$

For an unpaid candidate, first enlarge $D$ by $i$ in all three terms. The access value is the resulting current score less the paid score. For a paid design outside a chosen maximizing witness, $V(p^{i=0})=V(p)$ by monotonicity and continued feasibility of that witness. Hence $I_i=p_i[V(p^{i=1})-V(p)]$. This equality motivates the additional paid nominee tested here. It requires no joint feasibility independence for the algebra. Interpretation as expected gain from learning a physical label with all other marginals fixed requires that particular information model.

## 2. What revelation charges

Freeze the paid maximizing set $S$. For a cell of area $a$ let $v$ be its best covering density and $b_i$ the best after deleting $i$ from $S$. For a candidate covering the cell, the perfect label wins density one if feasible and leaves $b_i$ otherwise. This gives

$$
r_i=p_i+(1-p_i)b_i-v,\qquad 0\le r_i\le 1-v.
$$

If deleting $i$ changes no maximum, $r_i=p_i(1-v)$. Otherwise $v=4p_i-3\le p_i$ and $b_i\ge0$. With the code's tie class $T$ within $10^{-12}$ of the largest eligible gain, allocate $a r_i/|T|$ to $i\in T$. The aggregate is the average tied gain times area. For exact ties it equals the maximum times area. Summing yields

$$
0\le\sum_i \widetilde I_i\le |\cup_i R_i|-V(S,p).
$$

There is no unit bound without lower bounds on coordinates. Canonicalize integer designs before computing the witness or backup. If multiple records represent the same design, divide its share only after this calculation. Tied distinct designs remain distinct. A reporting tie can change the witness and hence the weights.

**Two limits.** A paid $(0,0)$ at $p=.875$ occupies the unit square with density $.5$. An unpaid $(.5,.5)$ at $p=.8$ wins the overlap's local contest against the incumbent, $.4>.375$, receiving $.1$. Its own best possible score is $.25$. The paid incumbent dominates it geometrically, so all three strict DP values equal $.5$ and both access and information equal zero. Also, for a single fresh unit rectangle at $p=.6$, the initial revelation mass is $.6$ and expected missed-discovery mass is $.6$. Single charging holds separately within each term. No joint disjointness or bound on the actual loss follows from adding them.

## 3. The convex allocation certificate

Fix the slate, label samples, and weights $w_i=\widetilde I_i/s_i(0)$, setting the weight to zero at zero initial spread. In a Gaussian factor representation let $A(n)=I+\sum_h n_h B_h$ with $B_h\succeq0$ and $s_i(n)^2=d_i^\top A(n)^{-1}d_i$. A singular starting covariance can be represented on its range. The frozen continuous objective is

$$
J(n)=\sum_i w_i s_i(n)+\sum_C m_C\left[1-\sum_{h:\ i(h)\in C}n_h\right]_+,
$$

where $C$ is a draw-specific feasible covering set with no already paid cover and $m_C$ its averaged area. The hinge equals missed mass on integer counts. Along a line with matrix direction $D$, put $u=A^{-1/2}d_i$, $B=A^{-1/2} D A^{-1/2}$ and $s=\|u\|$. For $s>0$,

$$
s''=\frac{\|Bu\|^2}{s}-\frac{(u^\top Bu)^2}{4s^3}\ge0.
$$

Zero directions are constant. With a subgradient $g$ at funded counts $n$ and costs $r_h$, the open-loop gap is at most $g^\top n-H\min(0,\min_h g_h/r_h)$ for the unrestricted budget simplex. Restrict its support for repeated-only or distinct-opening controls as in the implementation. Check the inequality against alternative plans, since a nonnegative logged gap alone is insufficient.

Equation (13) of the baseline theory uses different weights. Keep its expected-loss envelope as a separate theoretical benchmark under its assumptions. Replacing its weights by revelation weights retains convexity and (14) for the new surrogate. The loss envelope fails for two paid, strictly comparable rectangles with a unit incumbent at $p=.75$ and a smaller candidate at $p=.75$. If both labels have the same marginal and the smaller one is feasible with positive probability when the larger fails, the current report value is zero. Expected feasible area exceeds $.75$ whereas the initial revelation sum is $.75$. Independent labels and the smaller rectangle of area $.25$ give $.796875$.

The gap pertains to the funded multiset before KG. Reordering the same multiset preserves its frozen terminal objective. Substituting a new block or replanning after one block has no such guarantee. In the patched greedy routine the first winner only sees $H$ through pair affordability. Interval two therefore does not make that winner sensitive to a long horizon.

## 4. Conditional Gaussian KG and comparison error

Let $h=(j,r)$ cost $r\in\{1,2\}$ and price $k$ copies, $c_h=kr\le H$. Price singles with mean precision $k/\nu_j$ and pairs with mean precision $2k/\nu_j$ and log-variance precision $k/2$. These are working Gaussian experiments. With mean covariance $M$, planning log-variance covariance $L$, and tangent vector $t$, the learned covariance has the rank-at-most-two representation

$$
K-K'_h=u_hu_h^\top+v_hv_h^\top,\quad
u_h=\frac{M_{:j}}{\sqrt{M_{jj}+\nu_j/(kr)}},\quad
v_h=\mathbf1_{\{r=2\}}\frac{t\odot L_{:j}}{\sqrt{L_{jj}+2/k}}.
$$

This follows by two rank-one inverse updates. In NoCross use the diagonalized planning $L$ on **both** sides. In the implementation the original covariance still generates discovery labels. For a standard normal vector $Z$, the frozen future mean is $g+(K-K'_h)^{1/2}Z$ and its residual marginal variance is $\operatorname{diag}K'_h$. Use the inclusive sign at zero residual variance. The block updates neither objective geometry nor the fitted tree, stress odds or future proposals. The proposal slate contains only part of the archive. Only the first block is executed.

With $b$ independent normal vectors and their negatives, let $Y_{hj}$ be the average of the two resulting report values. For union area $A$ and a fixed baseline $V$, estimate $G_h=(E Y_{hj}-V)/c_h$ by the centered sample mean divided by $c_h$. Conditional on the frozen menu of $m$ candidates and any prechosen lengths, Hoeffding and a union bound give simultaneously

$$
|\widehat G_h-G_h|\le \frac{A}{c_h}\sqrt{\frac{\log(2m/\delta)}{2b}}.
$$

For paired differences the range length is bounded by $A(1/c_h+1/c_\ell)$. Common random numbers across actions are allowed. A selected maximizer loses at most the sum of the two relevant radii on this menu, plus any numerical fallback slack if maximization is relaxed. The legacy fallback can choose an arbitrarily lower **sample** score when all scores are negative. Bound this by the observed difference from the maximum. For post-draw choice of an extra depth, union-bound over the full pre-draw set of possible depths and actions. For repeated steps spend summable error probabilities. This replaces (20) when prices differ. It says nothing about regret against unpriced actions.

For a coherent frozen baseline, expected information is nonnegative by convexity and marginal martingales. Clipping initial marginals before applying the inverse Gaussian CDF may perturb the anchor. By the density Lipschitz bound the value change from a maximum probability perturbation $\epsilon$ is at most $4A\epsilon$. Eigendecomposition truncation also needs a separate numerical budget. An observed zero in 32 or 64 simulations provides no theoretical impossibility result.

## 5. What survives from Theorems 1–4

**Theorem 1 — compressed mean.** Preserve the observation/decision filtration. The integer design and whole paid block must be selected before observing its first response. Adding a random comparison before the block does not affect the SSE/Welford identities or reference projection. Exact scalar likelihood claims require the fixed proper model, ignorable rule and the specified Gaussian noise assumptions. Model selection, empirical noise weighting and blending are working estimates. The pathwise projection identity establishes no calibration guarantee for them. Keep the self-normalized bound simultaneous over its predeclared dictionary and regularization choices, including a misspecification term. Keep the bounded GP blend with weight $16/(n_i+16)$, correct deterministic declarations and distinct mean and contrast counts.

**Theorem 2 — fresh contrasts.** For each block, $k_b=r_b-1$, $T_b$ is within-block SSE, and $E(T_b\mid\mathcal H_{b-})=k_b v(x_b)$. The site variance blend uses $K_i=\sum_{b:x_b=i} k_b$ and $T_i=\sum_{b:x_b=i}T_b$. With a bounded shared estimate $\bar v_i$,

$$
|\hat v_i-v_i|\le
\frac{|T_i-K_i v_i|+16|\bar v_i-v_i|}{K_i+16}.
$$

The exact $T_b/v(x_b)\sim\chi^2_{k_b}$ law requires independent Gaussian replications within that block. For a predetermined cell family union-bound over positive prior masses and times or use the existing confidence sequence, targeting the contrast-weighted cell average. Add the within-cell oscillation for pointwise extrapolation and the model approximation or shrinkage error for the fitted surface. Neither the log-linear slope fit nor acceptance of a split proves uniform consistency by itself. On a fixed finite lattice, divergent mandatory within-site contrasts, bounded shared working predictions and the contrast strong law suffice for uniform site-blend consistency. For heavy tails state the extra moment/range assumptions separately. Mean consistency requires no successful split.

On each predictable split nomination, freeze the node and positive side forecasts before any test observation. For a common Gaussian null scale $s$, the likelihood ratio based on predictable side and fresh block contrasts is a mean-one nonnegative martingale for each fixed scale multiplier. Integrating over the proper seven-point prior preserves that property. Replacing the denominator by its maximized null density gives a process dominated by the martingale. Ville controls prefixes despite adaptive block choices and termination at panel expiry. The spending weights $.05/[3j(j+1)]$ sum to $.05$ over channels and panels. Do not claim a distribution-free false split guarantee on operational noise. On a smooth heterogeneous surface this tests the common-variance null, not for a discontinuity or for the usefulness of a tree beyond retained slopes.

**Theorem 3 — direct decisions and predictive stress.** Replace the legacy singleton-residual paragraph by the actual rule. Initialize $B=A=1$ and $\rho=1$. Only a design paid before the block with clipped predictive Gaussian violation forecast $t\le\alpha$ contributes to $B\leftarrow B+Y$, $A\leftarrow A+t$ for event bit $Y$. Maintain $\rho=\max(1,B/A)$ and

$$
q=-\Phi^{-1}\!\left(\frac{\alpha}{1+(\rho-1)(1-\alpha)}\right).
$$

The second predictive bit forecast is $\rho t/(1+(\rho-1)t)$ on eligible blocks and $t$ otherwise. Freeze both forecasts before the block, keep the symmetric clip and update their mixture losses per observed bit. The telescoping identity $L_{\rm mix}=\log 2-\log(e^{-L_G}+e^{-L_T})$ is pathwise. It controls predictive log loss only. The design score combines the Gaussian feasibility score with its minimum against the stressed score before the guard. It need not equal a posterior probability under the physical law. For the override, use predictable site arrival ranks $j$, $w_j=6/(\pi j)^2$, and all deterministic prefix lengths $n$. The two-sided error spend $6\delta w_j/(\pi^2 n^2)$ gives exactly the implemented Hoeffding radius. A finite observed $p\ge.75$ is eligibility for a decision rule. It need not be a certificate from this bound.

**Theorem 4 — recovery.** Keep the exact terminal solver on every paid site. Fix a finite lattice with a nonempty feasible Pareto set, strict reference slack for each Pareto vector, positive feasibility separation, positive objective scales and finite second moments. Under the baseline geometry assumptions and $\eta\le\beta$, retain the pathwise bound

$$
H^\star-H(S\cap F)\le [H^\star-H(D\cap F)]+[H(D\cap F)-H(C)]
 +2(L_1+L_2)e+(\eta/\beta)A+\widehat H(B_{\rm bad})+\xi .
$$

Here $D$ is the paid archive, $C$ its truly feasible subset with $p\ge1-\eta$, $B_{\rm bad}$ its truly infeasible eligible subset, $e$ the uniform coalesced coordinate error on $D$, and $\xi$ the **terminal** DP optimization error. The first two terms separate discovery and confidence. No planning gap can replace either. The true utility adds the separate $3[H(S)-H(S\cap F)]$ shortfall charge. The report witness argument applies unchanged because the new experiment changes only how $D$ is acquired.

For a sequence of budgets couple independent per-site mandatory and optional streams across budgets, and a common infinite sequence for mandatory sites. Preserve the reserved square-time full-support draws. Every fixed site then has order $\sqrt N$ or more observations eventually almost surely. Finite-site prefix strong laws handle both arbitrarily stopped streams, even when histories are not nested across budgets. Correct binary guard labels eventually follow from separation. For each objective use the finite-variance iterated logarithm for the two prefixes and the bounded working mean blend. The error is eventually little-oh of $n_{\min}^{-1/4}$. The existing coalescing rule thus recovers ties and strict coordinate orders. With a sufficiently accurate full DP and a strict antichain, only true nondominated feasible representatives survive. This gives eventual exact HV, zero GD, IGD and CVR under the stated assumptions. Establish well-defined planning even after the whole lattice is paid. The proof excludes the no-repeat ablation at infeasible horizons and assumes $N$ can grow. It implies no finite-budget monotonicity, uniform recovery over growing spaces, or cost-effective lattice coverage at $N=300,500,800$.

## 6. Executable obligations before a release

* Leave all three channels eligible for splitting. Run the symmetric-spread fixed-action assay with site means, event bits and forecasts held fixed. In NoCross omit discretionary pair contrasts from the shared update, use the auxiliary screening archive, and retain local site evidence. The planning matrix is diagonal in its log-variance term while common means and the inherited discovery dependence remain. Intervention invariance is conditional on fixed actions. Different policies need not choose the same actions.
* Compare Full with NoSplit by disabling the forward split screen from initialization and preserving the slopes, base law, action classes and evaluator. Include runs with zero splits. Assert path identity before a first split under common random streams. A split on an objective can change the acquisition and hence all downstream data. These are total policy effects on the specified finite seed panel.
* Verify all charged calls, budget feasibility of every priced prefix, and geometry and label identity under deduplication. In the label experiment there is always a paid site after initialization. A standalone helper called with zero paid sites needs an explicit empty-set branch before constructing a zero-row scenario matrix.
* Keep the 16 printed Lean targets under their actual scopes. The file at the build has SHA-256 **23a9f48b5c09d4e31e357d95d73664d008cc67edfc6a2c02dcfe2dfa68e4b813**. The targets cover scaled identities, conditional inequalities and finite geometric arguments. They do not prove numerical Python equivalence, stochastic concentration, the new value recurrence, the tied revelation bound, the antithetic estimator or the optimizer's convergence from source. A source comparison alone cannot substitute for a fresh kernel run.
* New proof targets worth adding are the maximum-density pivot decomposition, the tie-class mass inequality, the unselected paid-label identity and the price-scaled paired comparison lemma. Update tests of the previous comparison signature, mandatory schedule, stress update, and all ablations. Run the whole warning-as-error suite and pinned Lean toolchain on the final source hash before any independent release audit.
