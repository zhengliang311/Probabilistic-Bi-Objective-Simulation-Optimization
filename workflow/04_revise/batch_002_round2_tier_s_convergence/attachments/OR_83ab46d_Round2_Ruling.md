# Round 2 independent soundness ruling

**Operations Research · Simulation**

*Risk-Penalized Pareto Recommendations in Simulation Optimization: Continuity, Information Value, and Exact All-Deletions Optimization*

**Minor revision.** The structural contribution survives. The new characterization gives a necessary and sufficient condition for continuity and identifies when uniqueness follows. Study 1 now separates proxy repricing, pair availability and report reoptimization. I would require two local mathematical corrections before acceptance. One is a surviving inconsistency between the main theorem and EC A.3. The other is a new qualification and rounding problem in the Study 1 bound. Neither changes a headline sign or requires new simulation.

I count one issue per independent repair. P0 means that a central conclusion requires substantive new work. P1 means a displayed or load-bearing assertion requires correction before acceptance. P2 means a local scope, verification or reporting correction. The size of the repair determines the editorial recommendation. All seven items below can be closed with the existing proofs and evidence.

## 1. Disposition of all Round 1 items

| Original item | Round 2 disposition | Evidence and residual edit |
|---|---|---|
| P1-1 | Substantially resolved | §§1, 3, 6.1 now specify what failure means, distinguish physical and posterior risk, and identify internal historical pricing. The ex-ante assignment gives the score a decision interpretation. Qualify the remaining generalizations in §§2–3 under P2-A. |
| P1-2 | Core resolved | Fixed-menu control, paid-only access, the three-action comparison, shrinking margins and absolute loss are correct. Corollary 3 bounds error in expected gains. See P2-C for the summary language. |
| P1-3 | Partially resolved | Equations (3.13)–(3.15), (6.2)–(6.3) and the coupled transition work. The new bound needs the same witness on both sides, a definition of the contrast and outward rounding. See P1-B. |
| P1-4 | Resolved in §6.2 | Earlier selection, fresh named comparisons and fresh full-menu summaries can be reconciled separately. Self-comparison has been removed. Carry this distinction into §7 under P2-E. |
| P1-5 | Benchmark scope resolved | Binary64 pre-normalization is a defensible interface contract for the reported benchmark. The historical routine retains the mixed-precision failure. Correct the cutoff and test claims under P2-D. |
| P1-6 | Resolved | The 28.4-fold number is a whole-implementation timing. The twelve timed inputs bypassed the hull. The separate dense checks exercised it. |
| P2-1 | Main text repaired | The absolute persistence conditions and finite-area domination are now correct in Corollary 1. EC A.1 still repeats the earlier unrestricted direction claim. See P2-B. |
| P2-2 | Partially resolved | The quantifiers, duplicate qualification, dimension extension and main family subscript are sound. EC A.3 retains a false equality, escalated to P1-A below. |
| P2-3 | Resolved mathematically | The inside and outside inductions, strict edges, sentinels, complexity and traceback are sufficient. A unique price-locked witness requires more detail than an arbitrary optimizer. See P1-B. |
| P2-4 | Mathematical and formal scope resolved | The prequential argument and counts check. The finite Lean scope is appropriately limited. Correct the description of numerical tests under P2-D. |
| P2-5 | Core resolved | The CVR convention, interaction identity, zero-denominator guard and nondominated comparison are correct. The microgrid mean-sign sentence still needs a utility qualifier under P2-E. |

The two insertions in §6.2 shift the sensitivity inequality and the nondominated bound to **(6.4) and (6.5)**. The revision log still uses their old numbers. References here follow the revised source.

## 2. Required P1 repairs

### P1-A · EC A.3, equation (A.4), source lines 1214–1225

Equation (5.4) defines $W^*$ using strict planar antichains. Theorem 1(iii) correctly switches to $W^*_{\mathcal F}$ for arbitrary downward-closed $\mathcal F$. EC (A.4) equates the first optimum to the second. This fails on Example 1 itself. With $\mathcal F=2^{\mathcal A}$, the left side is $0.6400$ and the right side is $0.64+0.04(0.81-0.64)=0.6468$. Conversely, $\mathcal F=\{\emptyset\}$ makes the right side zero. This is a surviving proof defect. The theorem is true.

**Replace the reduction paragraph with the following argument.** Let $E(p)=\{i:p_i\ge c,\ x_i<1,\ y_i<1\}$. For every fixed downward-closed family containing the empty report, define

$$
W_{\mathcal F}^*(p)=\max_{S\in\mathcal F,\ S\subseteq E(p)}W(S;p).
$$

For any $S\in\mathcal F$, take $S_+=\{i\in S\cap E(p):q_i>0\}$. Downward closure gives $S_+\in\mathcal F$. Its ordinary value is the positive-part integral of $S$, since sites with empty rectangles never cover targets and nonpositive heights contribute nothing to that integral. Conversely every eligible report has identical ordinary and positive-part values. Maximizing proves (A.4) with $W_{\mathcal F}^*$ throughout. Use conditional Jensen given the pre-action history, with the geometry and family fixed given that history. Recover $W^*$ only by specializing the family. Positive $q_i$ alone does not imply in-box eligibility.

### P1-B · §6.2, line 682, EC B.2 and C.2

This is the **new P1**. The prose indicates a locked report, but $d(S)\le W^*-N(S^*_{L_2})$ is false for an arbitrary $S$. For $\beta=1/4$, take the strict chain

$$
f=((0,1/2),(1/2,2/5),(3/4,3/10)),\qquad p=(1,3/4,3/4).
$$

Every $L_2$ optimum has $N=1/2=W^*$. The full triple has $W=1/2$, $N=3/8$, $L_2=39/80$ and $d=1/8$. Thus the printed right side can be zero while the left side is positive. This also supplies one direction of the claimed nonordering of $L_2$ and $W$. The threshold twins supply the other.

**Replacement derivation.** At each state $z$, use the very same selected legacy optimizer $S_z$ in

$$
d_z=W(S_z;z)-N(S_z;z),\qquad
0\le d_z\le U_z=W^*(z)-N(S_z;z).
$$

Define $C(X)=\overline X_A-\overline X_B/2-X_0/2$, using the stored 1,024-point level averaged over 16 scrambles. Let $R_{\rm sharp}=V_{\rm excl}-W$ on these reports. This notation separates the reimbursement from the generic pricing-rule subscript $R$ in (6.3). Then

$$
-\tfrac12(\overline U_B+U_0)\le C(d)\le\overline U_A,\qquad
C(R_{\rm sharp})=\widehat\Delta_{\rm old}-\widehat\Delta_{\rm lock}-cC(d),\qquad
C(W_{\rm locked})=\widehat\Delta_{\rm lock}+C(d).
$$

All figures below are in $10^{-6}$ units except percentages. Reconstruct post-state mean bounds as $\overline U_a=U_0+b_a(\widehat g_W(a)-\widehat g_{\rm lock}(a))$. I obtain $(U_0,\overline U_A,\overline U_B)=(69.732347,182.668488,305.227542)$.

| Quantity | Endpoints before reporting, approximately | Valid two-decimal enclosure |
|---|---:|---:|
| $C(d)$ | $[-187.479945,182.668488]$ | $[-187.48,182.67]$ |
| $C(R_{\rm sharp})$ | $[301.115840,578.727165]$ | **$[301.11,578.73]$** |
| $C(W_{\rm locked})$ | $[-247.317836,122.830596]$ | **$[-247.32,122.84]$** |

The printed $301.12$ rounds the lower bound up. The printed $122.83$ rounds the upper bound down. Neither inward rounding is warranted by this calculation. The unrounded lower bound divided by the legacy contrast is $79.6014555\%$, so “at least $79.60\%$” survives. These are deterministic bounds from the saved sample averages, conditional on the common draws and correct optimizers. They carry no population or QMC integration coverage guarantee. Locked $W$ has unresolved sign. Reoptimized $W$ has a directly estimated negative contrast.

**Witness specification.** A deterministic optimum matters even in exact arithmetic. At $\beta=1/4$, take $(0,1/2),(1/2,0),(0,0)$ with probabilities $(3/4,3/4,51/64)$. The first pair and the last singleton tie under $L_2$ at $3/16$ and have neutral prices $0$ and $3/16$. In EC C.2 state which pre-state witness is read, how terminal and predecessor ties are resolved, and how equal hull values at different slopes are handled. The pinned pre-state uses stored `witness_ids` when present. The post-draw routine reprices the reference solution's indices. The direct branch takes first maxima, whereas the hull search takes the right-hand line at an intersection. This distinction matters for witness reproducibility. Optimum and deletion values are invariant to the tie choice.

**Optional existing-data refinement.** For seed 100 at 227 calls the selector ledger records legacy IDs $(207,205,128,209)$ and $W=0.0014843393590714036$. The snapshot writer stores the same optimizer's indices by construction. If the actual locked IDs match that row, $d_0=22.696442$ in the above units. Fixing it sharpens the outward enclosures to $[309.62,561.09]$ and $[-223.80,111.49]$, respectively. The sign conclusion is unchanged. Do not infer witness identity solely from equality of optimal scores. The looser bounds suffice.

## 3. Independent mathematical audit and remaining P2 edits

### P2-A · Decision model, positioning and scope

The opening contract now makes the target-level loss meaningful. Removing failed design $i$ removes precisely its uniquely covered region. Summing over failed $i$ yields $B_1$, so (4.4) is exact pathwise for arbitrary finite reports including duplicates, ties, empty reports and negative coordinates. The bonus is nonnegative, strictly positive exactly when $\beta<1$ and $B_{\ge2}>0$. A fixed report with $\nu$ coverers earns $(1+\gamma_\nu)\max p_i-\gamma_\nu$ under the common uniform coupling, which minimizes the success probability simultaneously on every covered cell. Each function and any fixed finite menu maximum are continuous and convex. The threshold gate is an additional institutional assumption. It is essential to the discontinuity example.

Ex-ante assignment without cross-target capacities earns $q_i$ at each assigned target under every compatible dependence law. Choose a measurable highest-$p_i$ coverer, with a fixed tie order. This gives the same expected value as the worst-case ex-post recourse value. Under a specific other joint law, recourse can be strictly better. No equality of realized payoffs is implied.

The revised HSSP row and §2.3 distinguish cardinality selection from reoptimization after exclusions. Keep the common-threshold interpretation, lifting and envelope machinery as prior ingredients. The strongest contributions are the continuity characterization and the constrained all-deletions output. Cardinality-constrained 3D hardness alone does not establish hardness for the manuscript's higher-dimensional antichain problem. In §7 specify that the open question concerns **efficient** exact all-deletions algorithms. Enumeration already gives exact algorithms. The continuity construction extends to $d\ge2$ under usual Pareto incomparability. If strict distinctness is needed on every axis, use small distinct auxiliary coordinates preserving the opposite first two orders.

**Edits.** In §§2.1, 2.3 and 3.2 replace universal reporting claims by “we require a strict trade-off display in this application.” Narrow “almost universally” and “remained unexamined” to the cited formulations. Historical internal prices do not establish widespread external adoption. In the abstract state the fixed-menu convexity control explicitly. It currently states compulsory requalification and the fixed-geometry result for $W$, leaving that separate control implicit. In §5.2 replace “exact causal attribution” with “conditional exclusion contrasts.”

### P2-B · Strip geometry, limits and endpoint language

In §3.3, line 239, the actual coverers in strip $\ell$ at height $y$ are $\{i_j:j\le\ell,\ y_{i_j}\le y\}$ almost everywhere. On the upper part the last two always cover, and earlier sites enter at their own thresholds. For example the first point of $(0,1/2),(1/4,1/4),(1/2,0)$ does not cover the third strip at height $3/8$. Restrict the two-site equality to strict pairs in the defined geometry.

Equations (3.13)–(3.15) pass. On singleton cells both truncations are exact. On the other cells let $M$ be the largest covering $q$ and $T$ the largest of the last two. The losses are $M-T$ under $W$ and $\beta(M-T)$ under sharp exclusive pricing. Integration gives $d=W-N\ge0$, $V_{\rm excl}-L_2=\beta d$ and $R_{\rm sharp}=L_2-N-cd$. Strict reduction at $d>0$ also needs $\beta<1$. At $\beta=1$, both reimbursement differences vanish.

Corollary 1 is now correct. At common fixed $p<1$ the premium is $\lambda(1-p)I$. With $p_2\in(c,1)$ the entering site's exclusive value is zero and its overlap increment is $J=I(p_2-q_2)$. The innovation cutoff tends to zero, and dominated convergence with finite union area yields $-J/2$. The $H$ and $2H$ bounds handle negative coordinates. Repeat fixed $p\in[c,1)$ and $\liminf I>0$ in EC A.1 line 1126. Strict incomparability by itself allows $(1-2t,1-t),(1-t,1-2t)$ with $I=t^2\to0$.

Proposition 2 and Corollary 2 pass. On the equal-cost paid-only menu, repeating $A$ has the same $O(r)$ gain locally and jointly. Opening $D$ buys access worth $\eta\sqrt r+O(r)$. Under perfect coupling both cutoffs tend to one. Under vanishing correlation, the opening and paid cutoffs tend to zero and one. With both sites eligible, the pair weakly beats singleton $i$ by $(\eta-I)q_j+I(\max(p_i,p_j)-q_i)\ge0$. This verifies the asymmetric branch as well. The intermediate singleton gain vanishes, leaving $cI\Phi(-1)\simeq0.019039$ in either construction. Thus the absolute loss stays positive and the relative regret tends to one. There is no fixed-margin or arbitrary-policy impossibility. Write $z^*(r,r)$ in EC A.2 lines 1169 and 1173 and replace “any exact single-site policy” with “every maximizer of this frozen criterion.”

### Theorem 1(i) and (ii) · Pass

**Sufficiency.** Simultaneously remove all subthreshold and empty sites. Where no eligible site remains, the previous density is at most $(m-c)/\beta<0$ on nonempty cells. Else the maximum marginal stays fixed and a nondecreasing charge can only fall. Downward closure permits the reduced report. The optimum therefore equals a finite maximum of fixed-report continuous convex functions.

**Necessity.** For any descent $\gamma_{k-1}>\gamma_k$, use exactly $k$ strictly incomparable near-coincident rectangles. The all-old intersection inside the entrant approaches area $1/4$ while each lower multiplicity area is $O(\epsilon)$. Finite charges give $\Delta_\gamma=\sum_\nu(\gamma_\nu-\gamma_{\nu+1})A_\nu>0$ for small enough $\epsilon$. Fix this geometry first. Every old point has positive exclusive area, hence the full old report uniquely maximizes at $p_*=1$ and continues to maximize for some $p_*<1$ sufficiently close to one. At admission the full report gains $(1-p_*)\Delta_\gamma>0$. This candidate lower bound proves a jump irrespective of which newly admissible report actually wins. In EC A.3 line 1242 say each cell payoff **changes** by its signed increment. Individual increments can be negative.

**Exact first discount.** With $\gamma_1=\cdots=\gamma_{k-1}=\lambda>\gamma_k$ on the isolated instance every proper subset at entry receives ordinary single-charge pricing, and the entrant has zero height. No proper subset beats the old optimum. The unique additional term is $(\lambda-\gamma_k)(1-p_*)I$, giving the exact jump and limiting $-J_k/2$. The stated quantifier over every finite size and geometry, a common archive-independent sequence and $0<\beta<1$ is sufficient. Fixed size or a cap can conceal later descents. Nonlocal prices fall outside the class. Uniqueness depends on restricting the class to nonincreasing charges.

**Lifting.** For eligible reports a vertical section has length $\max q_i$, including zero heights. A duplicate with identical coordinates and shared outcome leaves pathwise coverage unchanged. For arbitrary joint laws, matching marginals alone ensures invariance of the worst-case value, while realized feasible union can change. Replacing a duplicate preserves feasibility and value up to relabeling.

### P2-C · Corollary 3 and the moving-geometry example

With the same post-action archive, family, geometry, own-site update and baseline, the Lipschitz bound applies pointwise. Subtracting the gains leaves only competing updates and divides by $b_a$. The first bound needs no martingale assumption. In the second bound an independent copy $Z'$ gives

$$
E|P_i'(Z)-p_i|
\le E|P_i'(Z)-P_i'(Z')|
\le \frac{|a_i|}{\sqrt{2\pi(1-a_i^2)}}E|Z-Z'|
=\frac{\sqrt 2}{\pi}\frac{|a_i|}{\sqrt{1-a_i^2}}.
$$

The Gaussian marginal identity follows by introducing an independent standard normal $Y$ and observing that $\sqrt{1-a_i^2}Y-a_i Z$ is standard normal. Endpoints $p_i=0,1$ are constant by extension. Negative loadings work. A strict gap greater than $e_a+e_{a'}$ certifies the ordering. Any local maximizer has absolute regret at most $e_{a^*}+e_{a_{\rm loc}}\le2\max e_a$, even with ties. Relative regret needs a positive denominator bounded away from zero.

At the moving-coordinate example the two post values are $0.52+1.5\epsilon$ and $0.40-0.5\epsilon$. Their average is exactly $0.06$ below the initial value. This disproves general moving-geometry Jensen. To illustrate failure of the local bound explicitly, make the mover a competitor frozen only by the local rule, set all marginal changes to zero and cost to one. Then $e_a=0$ and the gain discrepancy is $0.06$. If both rules share the same realized random geometry, one can still apply the inequality conditionally with random areas inside the expectation.

**Edits.** Theorem 1 assumes $\beta<1$ whereas Corollary 3 includes $1$. State that parts (ii)–(iii) hold at $1$ by the same proof. In the abstract, §§1, 5.1 and 7 replace “finite-sample screening certificate” with “nonasymptotic bound on error in expected per-call gain from freezing competitors at fixed geometry.” An ordering based on two numerical estimates would also need bounds on both integration errors. Study 1 updates geometry and does not obtain this guarantee.

### Theorem 2, Algorithm 1, EC A.4 and Algorithm C.1 · Pass

For $W$, any pivot assignment lower-bounds actual coverage. Choosing a highest-weight point of an optimal strict report attains equality. Its two subchains are independent on their clipped regions. Thus (5.10)–(5.11) hold in both directions. For the outside recurrence, contraction of the last parent and its sibling gives the upper bound on every context. Grafting an attaining sibling onto an attaining parent gives attainability of each update. It is the **assigned tree sum** that is propagated. Arbitrary pivots need not reproduce the true integral.

To delete sorted index $u$, a tree omitting $u$ has exactly one empty leaf straddling that index. The path to this leaf uses sorted indices even where a coordinate tie makes $u$ geometrically inadmissible. A maximum-weight decomposition of an optimal omission attains its exact integral. Conversely any attaining empty-leaf context omits $u$ and its assigned value is no larger than its actual feasible coverage. This proves (5.12)–(5.14). Tied pivots, zero scores, and stopping at a zero optimum are harmless. The outside loop must still consider all admissible pivots. The algorithms do. For clarity say “a tree on the full sorted archive omits $u$ iff …” at line 537, and “up to null boundaries” for closed rectangles in the open sentinel box in EC A.4.

For $L_2$, let $s_{ij}$ be the incoming strip density and $w_{j\ell}=x_\ell-x_j$. The sole new strip at middle site $j$ contributes $s_{ij}w_{j\ell}$ for $i\prec j\prec\ell$. Consequently $F[j,\ell]=\max_i(F[i,j]+s_{ij}w_{j\ell})$ and $B[i,j]=\max_\ell(B[j,\ell]+s_{ij}w_{j\ell})$. The common edge glues disjoint strips meeting at $x_b$, so $M[0,b]=B[0,b]$, $M[a,m+1]=F[a,m+1]$ and $M[0,m+1]=0$. Strict edges, equal-slope maximum intercepts, and the unique straddling edge give all deletions. For $N$ replace the overlap maximum by $\max(q_i,q_j)$. Retaining $q_i=0$ is essential under $L_2$ because two threshold sites can earn $cI$ when $c>0$. Empty input, singletons, ineligible sites and negative coordinates are covered. No uniqueness of maximizers is needed for values.

The full time bounds are $O(n+m^3)$ and $O(n+m^2\log(m+1))$, with $O(n+m^2)$ total storage. For both, deletion restricts a fixed family with unchanged retained-report scores. Pair forbidding (5.15) takes one maximum. A substitute group requires the group-deleted solve or its cached value. These are co-availability contrasts. Re-estimating a posterior after removing data would violate the fixed-score assumption.

### P2-D · EC B.1–B.2 and precision scope

The finite scope stated for the four Lean declarations is appropriate. The characterization, weak limits, general $\beta$ bounds, complete DP induction, complexity, and empirical claims are outside that scope. No independent Lean compilation is claimed here.

- Under binary64 round-to-nearest, ties-to-even, the predecessor of $1$ is $1-2^{-53}$. Positive represented $\beta$ gives $\mathrm{fl}(1-\beta)=1$ for $\beta\le 2^{-54}\simeq5.5511\times10^{-17}$. The cutoff “$\beta\le10^{-16}$” at line 1345 is false. On a unit rectangle with $p=1$, the reference returns $1.1102230246251565$ at $10^{-16}$ and zero at $10^{-17}$. A computed $c<1$ alone is insufficient for accuracy.
- The mixed scalar probe still yields legacy $0.5062500247$ versus zero after promotion of the same represented value. Normalize before arithmetic and restrict the numerical assurance to the tested cases. No change to the historical solver is required for the $\beta=0.25$ benchmark.
- On $f=((0,0.1),(0.7,0))$, $F=(0,1)$ and $\beta=10^{-6}$ the direct shared area is zero but the reported bonus is $1.1641532182693481\times10^{-10}$. Label the smaller residual as one observed fixture. In any new audit report $\lambda B_{\ge2}$ from direct integration and the arithmetic residual separately.
- Line 1342 conflates the exact dyadic checks and a tolerance test. All 871 pair queries passed the $10^{-12}$ tolerance. In my replay 389 differed bitwise, with maximum absolute gap $2.220446049250313\times10^{-16}$. Line 1339 should describe integration of the piecewise two-site optimum checked against the DP at eight innovation points. The code does not run the DP at each quadrature node. Rational evaluation of $-J_k/2$ checks the coefficient. Dominated convergence supplies the limit.

### P2-E · Empirical accounting and claim boundaries

**Operational data and prequential evidence.** The pinned modules agree with the two physical thresholds, the reference corners $(1.55,1.50)$ and $(1.30,1.15)$, and $\alpha=0.05$. ED uses a monotone transformation of the daily 90th-percentile wait. Microgrid uses daily peak hourly feeder import. In the CAISO CSV, all 8,784 hour rows partition into 183 even-index training days and 183 odd-index evaluation days, each with 24 hours. A thousand OOS draws resample the evaluation pool. OOS labels remain plug-in estimates. The four report strata reconcile to 2,899, with 110 mechanism records for each of the two operational cases and Het-RZDT2.

Equation (6.1) is a telescoping likelihood identity under predictable, normalized forecasts and positive mixture likelihood on observed prefixes. I recovered 765, 771 and 765 fits and 764, 770 and 764 post-initialization scored calls for MG, Het-RZDT2 and ED. The logs give $L_T-L_G=-42.1530,-4.3848,-2.1672$ nats. Use “reduced by 42.15, 4.38 and 2.17 nats” or state the signed differences. The bit is an observed exceedance. Log-loss improvement does not establish calibration of design-level posterior feasibility.

**Study 1.** The archived earlier five-state level gives $10.198483\%$ pooled loss, $50.785393\%$ selected-state loss and $89.870146\%$ of summed loss. Its entropy tag was 3. The new integrations use tag 99. The fresh legacy two-action gap is $50.68\%$ of action A's gain. The 512-point rule is nested in the 1,024-point rule. The paired scramble is the inferential unit. The named and full-menu evaluations use common draws and should not be sold as independent replication.

| Pricing or restriction | Fresh contrast in $10^{-6}$ | Nominal one-sided 95% endpoint |
|---|---:|---:|
| Legacy $L_2$ | 378.279314 | lower 377.199022 |
| Pair forbidden | −21.843116 | upper −20.897959 |
| Locked neutral | −59.837892 | upper −57.940136 |
| Reoptimized neutral | −64.587518 | upper −64.395693 |
| Reoptimized $W$ | −64.649348 | upper −64.460623 |

The noncanceling baseline is $-V(s)/2$. Moving to locked neutral changes the post term by $-1475.351518$ and the baseline by $+1037.234312$, net $-438.117206$. Dividing by total movement $-442.928663$ gives $98.913717\%$. This is **path-specific**. The paired Fieller lower endpoints for percentages removed agree to reported precision. Pair exclusion removes ordinary complementarity too, and measures a different intervention.

In EC C.2 write $s_{jb,o}=v_{j,o}/\sqrt{v_{j,o}+\sigma^2_{j,o}/b}$ with the zero-denominator convention. It is the ex-ante standard deviation of an updated mean. The paid-site coefficient $C_{ij,o}/\sqrt{v_{j,o}+\sigma^2_{j,o}/b}$ agrees with the snapshot construction, which sets the self-covariance to $v_{j,o}$. Include opening pre-means, admissions and the common innovation convention. Repeats replace one row, openings append one. The pinned nominal $b=2$ choice executes one call before replanning. In line 641 use “previously selected horizon” to avoid suggesting two executed calls.

The stored $W$ and $N$ lists have the same top 20. Action 5266 leads, 5284 is second, 678 ranks 97 and local 5265 ranks 14 under $W$. The held-out horizon losses are $2.44692\%$ and $2.44032\%$. Both choices sample the same next site. In §7 split the sentence about 98.91% and rank 97. The latter comes from full-menu reoptimization. No full-menu rank under locked repricing or pair prohibition has been established.

**Studies 2 and 3.** I recovered 289/720 primary and 875/2,899 overall, eight primary mean crossings, four production and ten development contrast reversals, and the identical ten Holm rejections. The paired interaction is the difference in bonuses. The separate signed-rank tests do not test that interaction. The exact conditional calculation requires fair independent signs given absolute differences. Equation (6.4) follows from $h-\lambda e>0>h-\lambda(e+b)$, including the new guards. The three reported ED intervals reproduce. In §6.3 line 767 write “all six planned means under $U_{\rm cov}$ are negative.” At microgrid budget 500 the $U_{\rm excl}$ means for MORBO-c and SHetKG are positive at $0.00143689$ and $0.00048360$.

At initial ED, Mean-Pareto and $L_2$ select $\{4,6,13,21\}$ while $W$ selects $\{4,21,25\}$. Only the strictly safer dominated site 25 enters. Since $\{4,21\}$ is a subset of the old report, the gain from adding 25 to that retained pair is **at least $0.00612137$** by monotonicity. This strengthens the size comparison. It does not prove every optimal report requires a dominated design. At microgrid $f=0.75$, the seven-site nondominated witness gives $W^*-W_{\rm ND}\le7.0057861244\ldots\times10^{-9}<7.01\times10^{-9}$, at most $0.000256568\%$ of the total improvement. Use $\simeq$ for the rounded value in (6.5). This is a one-state upper bound. The 36 safer selections are site-checkpoint incidences.

## 4. Evidence and final convergence

The manuscript of record was the attached Round 2 source, SHA-256 `a6bd83acb02d2ba4493d74d83d0b3d3363f0e441cc8d2464630f973e444216de`. I compared it with the earlier source, Round 1 rubric and revision log. I used [commit 83ab46d](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361) as the evidence pin. The revised paper and `verify_first_discount_rational.py` were not retrievable at the paper path given in the log. I cannot attest to that script's exit status or the final supplementary bundle. This is separate from agreement of independent calculations.

I reran the Round 1 program against the two pinned Python solvers and matched all nine compact JSON ledgers to the pin. It reproduced 10,912 small archive-price cases and 31,680 deletions per objective, the eight Gaussian gain checks, the Study 1 endpoints, and the stored comparison summaries. Zero of the twelve timing inputs exercised a hull. The separate 24-chain exercise covered 2,988 hull calls and 4,112 deletion comparisons without discrepancy. I verified the attribution of the archived 28.4-fold ratio. I did not rebenchmark the hardware.

The companion `OR_83ab46d_Round2_Checks.py` adds exact rational enumeration at $k=2,\ldots,8$, six descent-after-surcharge tests, 2,048 nondecreasing-schedule cases, truncation and moving-geometry checks, 35 numerical Gaussian probes, precision tests, and independent reconstruction from the earlier five-state and forecast logs. Run `python -B OR_83ab46d_Round2_Checks.py PATH_TO_TRUSTED_CHECKOUT` with NumPy and SciPy. Without a path it runs just the synthetic mathematics checks. Finite checks supplement the arguments above. No fresh simulator trajectories, full-menu reintegration, per-seed reconstruction, Lean build or full Python/C suite are claimed.

**Source trail**

- [Earlier five-state microgrid record and forecast logs](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/83ab46def81301214a965ff372ac8d255e7dd361/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/hpc_stageA0_p6_outputs) and [nine compact evidence files](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification).
- [Snapshot construction](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/stageA0_verify.py), [offline interventions](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py), [legacy transitions](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py), [coverage engine](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py) and [numerical checks](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/structural_theorems.py).
- [ED and microgrid simulator definitions](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/engineering_cases) and [CAISO data](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/data/caiso_2024/caiso_2024_hourly_sp15.csv).
- [Kuhn et al. on planar HSSP](https://pubmed.ncbi.nlm.nih.gov/26135717/) and [Bringmann, Cabello and Emmerich on cardinality-constrained anchored boxes](https://arxiv.org/abs/1803.00849).

**Editorial ruling.** A structural Simulation paper is defensible on this evidence. The claim that the exclusive rule is used widely still has no demonstrated basis. The empirical record supports sensitivity of conditional decisions and saved scores. It does not show improvement from deploying a new sequential policy. I would decide the next version by checking these local corrections, without requiring a new simulation campaign or modifications to frozen solver directories. The audit goal is complete. Unconditional acceptance remains pending.

```yaml
P0_count: 0
P1_count: 2
P2_count: 5
new_direction_proposed: false
disagreement_status: minor
goal_achieved: true
verdict: minor_revision
```
