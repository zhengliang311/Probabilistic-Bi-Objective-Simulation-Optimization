# Risk-penalized Pareto recommendations in simulation optimization

**Independent referee panel and associate editor’s decision**  
*Operations Research* · Simulation · Anonymous manuscript and Electronic Companion

**Decision — Major revision.** The unit of loss is a promised performance target. Once that is explicit, the paper has a genuine question for simulation researchers. Can a reporting rule make almost uninformative measurements consequential solely because eligibility must be reassessed? The answer is yes. The constructive result that merits the most space is the optimization of reliability-weighted coverage under a planar reporting restriction, with all deletion values obtained together.

The numerical values I could check largely agree. Two issues prevent publication in the current form. The stated operational events differ from those simulated, and a reader cannot reconstruct the principal acquisition experiment from the paper. Both are repairable using the existing studies.

## Basis of review

I treated the supplied 1,559-line expanded source as the submission. Its SHA-256 is `729d439f4d73802e415aa7b1ad7d2b4e34ca9643c742907b0a64759833ce0a95`. The [pinned revision](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361) records the transition from computational work to writing. It establishes a code and evidence reference. I could not establish byte identity between the submitted source and a manuscript at that revision. The line references below refer to the attachment, and the implementation links refer to the pinned revision.

I checked the analytical arguments in EC A, inspected the finite Lean statements, compared the two Python solvers with an independent integer-grid enumeration, integrated the Gaussian examples, and reconciled the expanded empirical tables with available summaries and saved scramble vectors. I did not rebuild Lean, rerun all original tests, regenerate trajectories, repeat the full-menu integrations, or inspect every individual report. The five figure captions and their reported quantities were available. The separate figure PDFs and final page layout were outside the text attachment. The prior-art comparison addresses the closest results I could identify.

## Referee 1 · Simulation theory and combinatorial optimization

**Major revision.** I would preserve the core theorems. The sharpest mathematical objection concerns which value functions have been characterized. Several headline formulations omit the distinction between a fixed report and an optimal report under compulsory eligibility.

### Proposition 1 and Corollary 1 · §4.1, (4.1)–(4.7), EC A.1, L1034–1085

**Proposition 1 is sound.** The exclusive sets of distinct failed sites are disjoint and their union is precisely the singly failed region. This proves the pathwise identity with no independence assumption. It covers empty reports, zero-area rectangles, duplicates, and dominated sites. At $\beta=1$ the difference vanishes. L291 should say “nonnegative.” L304 overreaches twice. Deleting a site preserves coverage of the shared target only, and a third, feasible coverer would preclude failure there.

**Corollary 1(i) needs a local qualification.** The common-outcome pair earns $qE+pI$ and the premium is $\lambda(1-p)I$. Fix $p<1$ and require a positive limiting overlap. Otherwise $(1-2\epsilon,1-\epsilon)$ and $(1-\epsilon,1-2\epsilon)$ remain strictly incomparable, converge to each other, and have $I=\epsilon^2$. The absolute premium tends to zero. The identity itself is valid. Example 1 is a different demonstration. The safer dominated design can replace its dominator, but the two cannot be jointly recommended.

**Corollary 1(ii) is sound.** For $p_1<c$, design 2 alone is optimal. At $c$ the added exclusive density is zero and the overlap density rises from $q_2$ to $p_2$. This yields $J=\lambda I(1-p_2)$, and the normal threshold converges to zero. The right-hand value is continuous at entry. Dominated convergence gives $-J/2$. Bound the optimized score by $H(\{1,2\})$ in L1072 and L1081. The paper allows negative coordinates, so unit bounds do not follow merely from $x_i,y_i<1$. The update is symmetric in the Gaussian innovation, not generally in probability space.

**Interpretation.** Equality at the cutoff and mandatory requalification are substantive assumptions. The singleton computation (3.9) rationalizes a cutoff, but does not derive a ban on subthreshold members of a larger report. If a decision maker can always ignore the information and retain the old action in a fixed decision problem, an extra signal cannot reduce optimal expected payoff. Continuity of the decision rule is unnecessary for that argument. Here the report itself can become unavailable. “Expected change under compulsory requalification” states what is negative. Explain why the planner is bound to requalify.

### Proposition 2 and Corollary 2 · §4.2, (4.8)–(4.16), EC A.2, L1090–1133

**The construction works.** State the complete equal-cost menu as repeat A, open B, or open D. Only evaluated designs may be reported. Opening D confers access to a new candidate whose prior already clears the threshold. That is why $\eta\sqrt r$ can lead its gain even when there is little learning. Call the criterion a one-step reporting gain, reserving pure information value for the fixed-menu case.

For independent standard normals $U,Z$, the probit update obeys

$$
\mathbb E P'=\Pr\{\sqrt{1-a^2}U-aZ\le\Phi^{-1}(p)\}=p.
$$

Use the continuous endpoint convention for $p=0,1$. The assumed loading range already excludes fully revealing updates. For latent prior distance $\delta=z_c-\Phi^{-1}(p)$ and $a>0$, the standardized threshold is

$$
z^*(a,\delta)=\delta/a-z_ca/(1+\sqrt{1-a^2}).
$$

This general form avoids reusing the specialized last term in (A.3) at L1117. For Proposition 2 the two entrants have cutoff tending to 1. For Corollary 2 they have cutoffs tending to 0 and 1, respectively. Once both enter, the pair weakly beats either singleton because the exclusive densities are nonnegative and $\max(P_A',P_B')\ge\max(q_A',q_B')$. The joint gain tends to $0.12\Phi(-1)=0.01903863$, whereas the best local action has coupled gain tending to zero. The absolute loss thus stays positive under this particular score. This is stronger than a ratio with vanishing denominator.

| Figure 2(b) setting | $r$ | Independent quadrature of relative loss |
|---|---:|---:|
| Perfect latent correlation | $10^{-3}$ | 60.20125% |
| Perfect latent correlation | $10^{-6}$ | 98.73941% |
| Correlation $r$ | $10^{-3}$ | 60.31305% |
| Correlation $r$ | $10^{-4}$ | 87.39966% |

Use $1-G^{\rm joint}_{a_{\rm local}}/\max_a G^{\rm joint}_a$ for a positive optimum. The simplified ratio (4.14) holds when B is best. At $r=0.01$ in the vanishing-correlation numerical series, D earns 0.024 and B about 0.019877, so regret is zero. The stored series handles this correctly. No finding here implies large losses at fixed positive margins, for arbitrary single-site heuristics, or under $W$ in the same example. The Gaussian model describes how the marginal vector changes. The adversarial coupling used to score that vector need not be the posterior joint law of feasibility. This is a robust terminal criterion under a working transition.

### Theorem 1 · §5.1, (5.1)–(5.6), EC A.3, L1138–1172

**First discount.** With $\nu=|C_S(t)|$ and $m=\max_{i\in C_S(t)}p_i$, the fixed-report density is $(1+\gamma_\nu)m-\gamma_\nu$. Common thresholding realizes the lower bound simultaneously. This density is convex and continuous in $p$ for every fixed nonnegative charge schedule. The maximum over a fixed finite menu is also continuous. Consequently, any statement of uniqueness lacking the mandatory, probability-dependent eligibility condition is false.

For the necessity argument, take an archive consisting of just the $k$ designs. Every proper subset has the original constant charge. At $p_k=c$, deleting site $k$ from any proper subset leaves that subset’s value unchanged, and the other sites earn at most $V_-$. Only the full report obtains the $k$-fold discount, giving exactly $(\lambda-\gamma_k)(1-p_*)I$. This also supplies the negative half-jump. “Every finite geometry” must range over arbitrarily large archive sizes. A maximum report size $K$ cannot identify any charge beyond $K$.

**Lifting and convexity.** At each covered point the union has vertical section $[1-\max q_i,1]$ for eligible sites. Its length proves (5.4), including zero heights. The lifting does not impose the planar report constraint. The two-design example correctly gives 0.6468 unrestricted versus 0.6400 constrained. Duplicate invariance concerns a utility evaluated on general collections, since literal duplicates cannot form a strict report. The positive-part reduction is valid because the geometric family is downward closed. Maxima of affine densities, integration and maximization over this fixed family give convexity, the area-weighted bound and Jensen. Write $W^*_{\mathcal F}$ when moving beyond (5.3).

**A boundary case worth adding to the paper.** Study 1 changes coordinates. For $\beta=1/4$ take

$$
(x_1,y_1,q_1)=(0.2,0.2,0.5),\qquad
(x_2,y_2,q_2)=(0.2-\epsilon,0.5,1),\quad 0<\epsilon<0.05.
$$

The optimal pair has value $0.52+0.5\epsilon$. Move only $x_2$ to $0.2-3\epsilon$ or $0.2+\epsilon$ with equal probability. The update preserves its mean. The first outcome gives the pair value $0.52+1.5\epsilon$. In the second, design 1 dominates design 2 geometrically, the pair becomes inadmissible, and the better singleton has value $0.40-0.5\epsilon$. The expected change is **$-0.06$** for every such $\epsilon$. The prior geometries approach a tie as the signals weaken. This does not contradict Theorem 1(iii). It demonstrates the separate discontinuity produced by the reporting constraint. It is also a reason to avoid promising a general cure for negative information value.

**A useful implication of the existing proof.** When local and joint calculations share the same fixed post-action geometry and menu, differ only in frozen probabilities, and use a common pre-value, (5.5) implies

$$
|g_W^{\rm joint}(j,b)-g_W^{\rm local}(j,b)|
\le \frac{1}{\beta b}\sum_{i\ne j}|R_i|\,\mathbb E|P_i'-p_i|.
$$

A local winner whose margins exceed the sum of the respective error bounds is also the joint winner. This is an absolute guarantee, and does not cover the moving coordinates used in the microgrid experiment. It gives readers a direct connection from the negative example to the constructive result. The continuity characterization itself extends immediately to higher dimensions by adjoining identical interior coordinates to the planar construction and replacing area by volume. The open question at L792 concerns efficient optimization without the planar order.

### Theorem 2 · §5.2, (5.7)–(5.12), EC A.4 and C

**Inside and outside recursions.** I find no missing maximum-density state. An arbitrary pivot assignment underprices or exactly prices its rectangle. A maximum-density pivot of an optimal report attains equality, and its left and lower subreports occupy independent clipped regions. This gives the two inequalities needed for (5.8). The equality of the open-root integral and the closed-rectangle integral holds up to null boundary faces (L1183). Transitivity of the strict order makes child concatenation valid, including on archives with coordinate ties.

The outside table maximizes the sum of assigned weights over valid trees with a specified empty leaf. It need not equal exact coverage for every particular tree. One obtains a child context by combining its parent context, pivot, and optimal sibling. Conversely every such context has this decomposition. Leaves are gaps in the sorted indices. A site omitted by a report lies in exactly one gap even when coordinates tie. Choosing highest-density pivots for a deletion-optimal report gives one inequality in (5.11), and every valid tree’s assigned sum is at most the value of an eligible report omitting the site, giving the reverse. This is the part of the proof to emphasize.

**Two-witness recurrence.** The edge fixes the information needed by the next strip. $F[a,b]$ counts strips through the end of the strip of $a$, and $B[a,b]$ starts at $x_b$. Hence $F+B$ neither omits nor counts a strip twice. The best edge spanning $u$ yields its deletion optimum. A common sentinel edge permits abstention. Slopes are not generally monotone in archive order. Sorting by slope and sorting queries at each middle site suffice. For equal slopes retain a maximal intercept and a deterministic witness. Initialize all $M$ to $-\infty$, assign legal edges, and leave $M[0,m+1]=0$. Specify an empty backtrace if $j^*=0$. These details repair EC C without changing the bound.

**Costs.** With $m$ eligible sites the two stated arithmetic bounds are valid, with quadratic working memory. For the literal interfaces that read $n$ items and return $n$ answers use $O(n+m^3)$ and $O(n+m^2\log(m+1))$ time with $O(n)$ output space. Handle $m=0,1$ directly. There are two sweeps. A pair prohibition is the union of the reports omitting either member, so it costs one comparison once the deletion optima exist. Group prohibition requires the additional restricted optimum $d_G$. All restrictions must keep scores and the original report family fixed. Deleting both sites would answer a different question.

**Independent implementation check.** On 1,200 small archives with ties, negative and out-of-reference coordinates, cutoff equalities, and $\beta\in\{1/16,1/4,1/2,1\}$, integer-grid enumeration evaluated 21,633 legal reports including abstentions. Both solvers matched their optima and witnesses, 5,400 individual deletion values and 14,400 pair prohibitions per objective. Eight longer 165-site chains exercised 864 hull calls and matched the cubic two-witness routine. These independent finite tests leave general floating-point correctness open.

**Prequential bound, L1206–1212.** The mixture likelihood telescopes for predictable, normalized forecasts with positive likelihood on the observed prefixes. Give $w_{e,t-1}$ in the forecast formula and state the positivity convention. The $\log 2$ inequality is a comparison to the better fixed expert on that same sequence. Even two badly calibrated predictors satisfy it.


**Keep the scores separate.** For eligible reports, $L_2\le V_{\rm excl}$ and the neutral two-witness rule defined below satisfies $L_2^0\le W$. There is no general ordering of $L_2$ and $W$. At $\beta=1/4$, the three sites $(.1,.3),(.2,.2),(.3,.1)$ with probabilities $(1,.75,.75)$ give $L_2=.56$, $W=.63$, $V_{\rm excl}=.6825$ on the full report. An overlapping pair with equal probabilities strictly below one gives the opposite comparison between $L_2$ and $W$. The paper should say which value each approximation bounds.

## Referee 2 · Experimental design, attribution and scope

**Major revision.** The experiments can support a methods paper about how reporting rules affect decisions. Their strongest evidence is a controlled calculation at an observed state and a directly measured exposure to a particular scoring difference. The evidence does not rank prospective search policies. I would keep the paper offline.

### 1. Define the physical events and the observation law · §§1, 3, 6.1, Table 2, L64, 567–593

The description of the chance events conflicts with the [problem constructor](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v2/runner_v2.py#L64-L68) and the simulators. This affects what every operational feasibility label means.

| Case | Event whose probability is bounded by 0.05 | Reference before area normalization |
|---|---|---|
| [ED-Staff-24](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L118-L183) | Daily 90th percentile of patient waiting time exceeds 45 minutes. The increasing log transform preserves the event. | $(1.55,1.50)$ |
| [Microgrid-BESS-24](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L193-L245) | The largest hourly grid import in the day exceeds 3.65 MW. | $(1.30,1.15)$ |

The ED objective uses mean waiting time. The chance constraint uses a within-day quantile. A feeder can exceed its limit while serving every load. Replace the regulatory, overcrowding and loss-of-load descriptions throughout. The microgrid draws from disjoint pools of 183 training and 183 evaluation days from 2024. Distinguish model uncertainty, evaluation noise and differences between those finite populations. In particular, 1,000 evaluation draws do not supply 1,000 distinct calendar days.

Write the operational score as $U_R(\widehat f,\widehat F)$ with $\widehat F_i=\mathbf1\{\widehat v_i\le .05\}$. Describe the [production setting](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/cluster/shetkg_prod_20261226/build_and_pack_prod.py#L114-L124), shared scenarios across designs, rounding, equality convention, and reference scaling. Pointwise feasibility in the model, the surrogate probability of feasibility and this plug-in label are three different objects. The algebra remains exact on the labels. The labels can still be wrong.

**The inventory needs one corrected table.** The [mechanism rows](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/v72_mech.csv) comprise 110 reports each for ED, microgrid and Het-RZDT2. L569 calls all three synthetic. The 33 distinct method/variant labels refer to the pooled set. The six planned production methods and eight ablation labels give 14 in that source.

| Saved stratum | Shared failure above $10^{-12}$ | Reports | Frequency |
|---|---:|---:|---:|
| Six planned production methods | 289 | 720 | 40.1% |
| Other production variants | 197 | 720 | 27.4% |
| Development | 328 | 1,129 | 29.1% |
| Mechanism | 61 | 330 | 18.5% |
| All available | 875 | 2,899 | 30.2% |

Of 8,020 planned records, 5,120 synthetic production records lack the report needed for this analysis, and one development record is absent. Identify the missing ED record as FH-HetKG-Unrep at $N=800$, seed 100. Do not imply 8,020 completed trajectories or present the 2,899 as a random sample of them. The missingness is structured by experiment. ED accounts for 141/360 planned operational cases and microgrid for 148/360. Treat the primary 720 as a balanced, finite comparison and the rest as separate descriptive evidence.

**Forecast diagnostic.** Equation (6.1) is correct with the prefix convention above. The [tail forecast](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py#L913-L925) scores a noisy threshold crossing $\mathbf1\{G>\tau\}$, whereas $p_i$ is the probability that the underlying rate clears the chance constraint. Show the link through the [surrogate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/surrogate_v8.py#L924-L932) or present the forecast comparison only as an input diagnostic. EC D.1 should distinguish 765 + 771 + 765 = 2,301 fits from the 2,298 scored predictions. A final fit need not forecast another observation. My D.1 check covers arithmetic and the fitting sequence, without refitting the experts.

### 2. Specify the intervention before reporting it · §4.2 (4.8), §6.2, Table 3, Figure 3, L598–640

The manuscript never gives the operational definition of $g$ or the locked and neutral scores. Equation (4.8) alone cannot generate the experimental posterior states. This omission affects the conclusion because the actions have different prices and the antichain family changes with the coordinates. The following is a compact specification reconstructed from the [transition](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L59-L91), [attribution calculation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L135-L184), [menu comparison](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L220-L238) and [neutral valuation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py#L258-L270).

Let $s$ contain the evaluated designs, their two objective means, feasibility probabilities and the fitted transition parameters. At call 227, the generated menu prices $212+1{,}567$ evaluated or new sites at $b\in\{1,2,4\}$, yielding 5,337 actions. It is a complete enumeration of this candidate menu. The original policy executes one call and replans. For $a=(j,b)$, use

$$
g_R(a\mid s)=\frac{\mathbb E_Z[V_R(s'_a(Z))]-V_R(s)}{b}.
$$

- Draw three independent standard normal coordinates, using the same innovations for paired comparisons. For objective $\ell$ and paid site $i$, use $f'_{i\ell}=f_{i\ell}+C_{ij\ell} Z_\ell/\sqrt{v_{j\ell}+\sigma^2_{j\ell}/b}$. Here $C$ is the fitted objective covariance, $v$ the latent variance and $\sigma^2$ the per-replication noise variance. Set the slope to zero for a zero denominator. For an opening, add the candidate mean plus the stored standard deviation of its updated mean times $Z_\ell$. A repeat updates its existing row only.
- Update probabilities by (4.8) with $Z_3$ and the fitted site loadings. Specify how the probit correlations and shrinkage coefficients are computed in the [stored transition](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/stageA0_verify.py#L195-L225). Recompute eligibility and strict order after the update. The single-site calculation freezes both coordinates and probabilities at every other paid site. Both variants fully reoptimize reports.
- Replace $\max(p_i,p_{i-1})$ by $\max(q_i,q_{i-1})$ on the overlapping segment of (3.12) to define $L_2^0$, with zero sentinel contribution. Maximize $L_2$, $L_2^0$ or $W$ over admissible reports for their respective rules. For locked repricing use $V_{\rm lock}(s)=L_2^0(S^*_{L_2}(s);s)$, applying the same definition before and after each draw. Specify how an optimizing witness is chosen in a tie. This locks the witness across prices within a given state. It allows it to change across states.

**Why the baseline matters.** Write $A=(226,1)$ and $B=(1755,2)$. Then

$$
\Delta_R=\mathbb E[V_R(s'_A)-V_R(s'_B)/2]-V_R(s)/2.
$$

The baseline values in $10^{-6}$ are 3,536.112 for the original score, 1,461.643 for locked repricing and 1,531.375 for both reoptimized neutral and coverage rules. From original to locked, the post-update term changes by $-1{,}475.352$ and the baseline term by $+1{,}037.234$. Their sum is $-438.117$ up to rounding. The [saved scramble vectors](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/attribution_mg.json) implement this correctly. Inferring the experiment from the figure alone would invite a quantitatively serious error.

| Rule | Estimated contrast in $10^{-6}$ per call | Nominal one-sided 95% bound | Interpretation |
|---|---:|---:|---|
| Original $L_2$ | +378.279 | lower +377.199 | Named pair of actions |
| Original, joint report of 226 and 211 prohibited | −21.843 | upper −20.898 | Separate change of admissible reports |
| Original witnesses at neutral prices | −59.838 | upper −57.940 | Pure repricing at fixed witnesses within each state |
| Reoptimized $L_2^0$ | −64.588 | upper −64.396 | Allow substitution |
| Reoptimized $W$ | −64.649 | upper −64.461 | All covering designs enter the maximum |

**Two distinct experiments.** Site 226 is absent before sampling and after opening 1755. With unchanged prices and $P_{226,211}(s'_A)=V(s'_A)-\max(d_{226},d_{211})$, the identity at L627 is

$$
\Delta_{\rm forbid}=\Delta_{\rm old}-\mathbb E[P_{226,211}(s'_A)]/b_A.
$$

The expectation and cost convert a draw-specific value into an acquisition difference. The prohibition removes every reason to choose both sites together, including legitimate distinct coverage. It measures the value of coavailability. For a pricing claim, lead with locked repricing. The successive changes along the pricing path are $-438.117$, $-4.750$ and $-0.062$ in the displayed units. Locked repricing accounts for **98.91%** of the total change along this particular path. The 105.77% in the prohibition row is the decrement divided by the positive starting gap. It expresses overshoot past zero. These percentages answer different questions and cannot be added. The numerical equality with a larger prohibition is sample-specific.

**Selection and integration.** The state was selected for its 89.87% share of summed absolute loss in a [five-checkpoint diagnostic](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/hpc_stageA0_p6_outputs/A0_3b_merged_MG_B800.json). It did not maximize fractional loss. The 609-call checkpoint had about 93.10% fractional loss on a smaller scale. Keep the prior 50.79% state estimate and 10.20% pooled figure separate from the fresh 50.68% named comparison. The original coupled rank of 226 comes from the prior menu. The fresh original-price comparison covers two actions. The two fresh full menus cover $L_2^0$ and $W$. Fresh randomizations reduce numerical dependence on the earlier integration, while the chosen state remains selected.

The scramble is the numerical replication unit. I recovered the displayed paired bounds and Fieller limits using the saved 16 scramble averages and positive denominator checks. Describe the Student approximation, pairing and directions in the companion. The first 512 points are nested within 1,024. Nominal bounds reflect integration uncertainty conditional on the fitted state, with no adjustment for searching states, pairs or interventions.

**Rank and replication horizon.** The [full-menu results](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/full_menu_MG_frac1_ranks.json) put $(1755,2)$ first, $(1755,1)$ fourteenth and $(226,1)$ ninety-seventh under coverage. The runner-up $(1761,2)$ is only $7.97\times10^{-7}$ behind, about 0.187%. The 8/8 comparison of $(1755,2)$ to itself is identically zero by design. Delete the apparent confirmation. If the underlying vectors permit, choose a distinct competitor on the first half, freeze both and report their paired difference on the second half. This still cannot certify a maximum over 5,337 expectations.

The informative held-out comparison gives 2.358% with a 2.152% lower bound at 512 points, and 2.447% with a 2.380% lower bound at 1,024. The local and coupled rules select the **same next site** and different priced horizons. Because the policy [replans after a call](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py#L947-L993), this is neither a realized operational loss nor evidence for a different next observation. It combines objective and probability spillovers. Isolating only one channel requires holding the other fixed.

### 3. Separate frequency, sign and ranking · §6.3, Table 4, Figure 4, EC D.3 and D.5

**Frequency.** The denominator of 40.1% is 720. The 30.2% figure pools disparate experimental designs. The reported pathwise difference in a given cell is a mathematical identity once its outcomes are known. Its empirical content lies in how much failed area overlaps. Keep both the frequency and the area. State whether the latter is conditional on positive area. In Table 4 the means are unconditional. The [scoring routine](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L398-L439) defines CVR as the mean of within-report fractions of infeasible sites, with value one for an empty report. Show empty-report counts or use a separate abstention column. Calling this conventional CVR without defining it is misleading.

**Sign.** Eight of 36 cell means cross zero, three ED and five microgrid. An unconditional score decrement applies to every method under the same formula, but its size is highly asymmetric. At ED $N=300$ the means range from 0.00248 to 0.28217. Remove “symmetrically” at L696. Equation (6.2) is useful. State $h>0$ first. If $h=0$ no strictly positive exclusive mean is possible and a denominator can vanish. If $b=0$ the interval is empty. I get the common ED qLogNEHVI interval $(0.23543686,0.25423623)$. The $N=500$ case lies close to its endpoint. This tests alternative evaluation prices on the same reports. It says nothing about reports one would generate under another risk tolerance.

**Rank.** In the [production means](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/shetkg_prod.csv), the sample leader among the six changes in two of six problem–budget combinations. Both are microgrid. MORBO-c gives way to SAASBO-cMOO at 300 and SHetKG at 500. The highest new means are about $-0.003605$ and $-0.002011$. Empty reporting has score zero. Reporting a new winner without that outside option would obscure the decision. These are descriptive maxima.

The 4/30 production and 10/85 [development](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/fh_dev.json) sign reversals concern SHetKG versus a comparator. They do not enumerate all pairs. EC D.3 prints the 30 production rows only. State where the remaining 85 reside. The exact same ten production comparisons reject after the stated within-family Holm correction under each score. At five nonzero pairs the two-sided minimum is 0.0625. The exact signed-rank calculation relies on conditional sign symmetry and concerns a paired distributional shift. It supplies no test of a change in the mean effect or of equivalence. If using inferential language for method sensitivity, estimate the paired quantity for each common seed

$$
(U_{\rm excl,A}-U_{\rm excl,C})-(U_{\rm cov,A}-U_{\rm cov,C})
=\lambda(B_{\ge2,A}-B_{\ge2,C}).
$$

Report paired uncertainty for this quantity with a stated target population and family. Retain seed blocks across repeated budgets. Otherwise keep the comparisons descriptive. The aggregate files suffice to reconcile counts and published summaries, without permitting independent reconstruction of the sign permutations from all raw pairs.

**Most useful sensitivity.** Hold objective estimates fixed and recompute the shared-area counts, eight crossings and four production direction changes at evaluation cutoffs 0.04, 0.05 and 0.06 on the saved rates, if available. Also report how many sites lie close to 0.05. The two alternative cutoffs are suggestions for a stress test, not estimated confidence limits. They alter the operational label, whereas (6.2) alters its price. If the individual records cannot be released, supply a small table of these aggregates or restrict the target explicitly to the recorded labels. No new simulation is needed.

### 4. Identify the source of selector improvements · §6.4, (6.3), Table 5, Figure 5, EC D.2 and D.4

The [15 snapshots](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/terminal_selectors.json) cover seed 100 on three trajectories, each observed at five checkpoints through 95% of the post-initialization budget. They are correlated interim states. A terminal decision rule can be applied at each of them, but they are not 15 terminal runs. Within an archive, $W^*$ must weakly beat any other admissible report under $W$. An empirical finding must therefore explain the size and source of a difference or its cost in report length.

| Comparison under $W$ | Strict wins for $W^*$ | Ties | Cases in which $W^*$ uses more sites |
|---|---:|---:|---:|
| Pruned Mean-Pareto | 13 | 2 | 12 |
| $L_2$ | 12 | 3 | 7 |

The [Mean-Pareto rule](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v2/voi_kg.py#L358-L382) repeatedly deletes a minimum exclusive-area site below $10^{-4}$ until none qualifies or only one remains. Give the scale of this rule relative to the microgrid area. Show the unpruned eligible nondominated value $W_{\rm ND}$ at each checkpoint. With distinct planar sites, monotonicity allows using the whole nondominated set. For coincident coordinates retain one highest-reliability representative. Then decompose

$$
W^*-W(S_{\rm MP})=(W^*-W_{\rm ND})+(W_{\rm ND}-W(S_{\rm MP})).
$$

The first term measures the additional value allowed by the larger reporting family. The second isolates pruning. Compare at the same report size on small archives or give a size–value curve. Counting selections that happen to be safer does not identify their incremental contribution.

- **Microgrid, 25%.** The reported $W$ values order $L_2$ below Mean-Pareto below the optimizer. To attribute the first difference to overlap prices, score the optimal neutral two-witness report too. Avoid attributing intent to an optimizer.
- **Microgrid, 75%.** The seven-site $L_2$ witness has $\mathrm{dom}_e=0$ in D.2. The main table reports only $\mathrm{dom}_s=0$, which by itself cannot rule out dominated sites. Insert the needed count. Then $0\le W^*-W_{\rm ND}\le 7.0057862\times10^{-9}<7.01\times10^{-9}$. Use an inequality for the rounded endpoint of (6.3). Nearly the entire factor of 3.74 reflects the removal of pruning, with eight sites versus one. At 95% this witness has six dominated sites, so the argument cannot be carried over.
- **ED, initial state.** The most informative small case is absent from Table 5. The new selector improves $0.181539873$ to $0.187661244$ while shrinking the report from four to three and selecting one safer dominated site. List the six eligible designs and their probabilities in the companion. This is a direct bridge to Example 1 and much less susceptible to a report-size explanation.

**Runtime.** The 28.4-fold ratio compares two implementations on one dense chain. The [fast routine](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py#L57-L185) also uses direct evaluations and pruning. The timing does not isolate the convex hull trick. Specify the CPU, software, thread settings, initialization, allocation, work included and repeated warm timings with a median and spread if making performance claims. Keep $m=600$ marked unmeasured for $W$. Report total integration work separately from a single solve. Explain the 634.23 ms for 467 sites and the 87.4 million coupled solves per objective as different tasks. The asymptotic result stands independently.

## Referee 3 · Research contribution, exposition and fit

**Major revision.** The paper could appeal to a broad Simulation readership if the first page makes the decision compelling. The current first page announces too many findings before demonstrating why a practitioner should care about the particular loss rule.

### The strongest skeptical argument

An analyst invents an exclusive penalty, blocks all individually unattractive sites by fiat, shows that the resulting rule behaves badly, then chooses a monotone score and wins under that very score. A reader familiar with coverage functions can reasonably ask why this exercise requires a paper. The fact that existing algorithms produced the saved reports does not establish that they proposed or optimized the disputed loss.

The answer has three parts. State a credible contract for a report, articulate why individual eligibility is binding after every update, and show exactly which selection problem remains nontrivial after the target is priced coherently. If an existing decision process actually uses the exclusive score, document it. Otherwise call it a plausible comparator motivated by marginal hypervolume contribution. Present the strongest result as a characterization within a specified class and a method for obtaining reoptimized deletion values. That argument survives even if a reader would never adopt the original score.

### Prior art and Table 1 · §2, L109–154

Replace most of the “No” entries with distinctions a reader could verify. The three central comparisons are the decision set, loss, and computational output. A single-column guarantee that puts “Lean 4” alongside asymptotic rates is not useful.

| Neighbor | Established ingredient | Defensible incremental claim |
|---|---|---|
| [Daulton et al. 2023, §4, (4)–(5)](https://proceedings.mlr.press/v202/daulton23a/daulton23a.pdf) | Lookahead using an optimized finite set and posterior-mean hypervolume | Compulsory eligibility and a penalized terminal report, with a counterexample for a particular local approximation |
| [Lovász extension, common-threshold construction and Lemma 4](https://theory.stanford.edu/~jvondrak/CS369P/lec17.pdf) | The convex closure of submodular coverage evaluates the least expected covered area over couplings with specified marginals | A first-discount construction for the changing report menu and its algorithmic consequences |
| [Bringmann, Friedrich and Klitzke 2014, Theorem 1 and §3](https://people.mpi-inf.mpg.de/~kbringma/paper/2014GECCO.pdf) and [Kuhn et al. 2016](https://pubmed.ncbi.nlm.nih.gov/26135717/) | Exact cardinality-constrained 2D subset selection, including upper-envelope acceleration and a Monge formulation | A different two-witness edge state, two directional recurrences and simultaneous reoptimized deletions |
| [Bringmann, Cabello and Emmerich, SoCG 2017](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SoCG.2017.22) | Hardness for general 3D volume selection with a cardinality constraint | A tractable restriction defined by strict comparability in a two-coordinate projection, without that cardinality cap |
| [Goodman 1999](https://aclanthology.org/J99-4004/) | Standard inside and outside computations over decompositions | Highest-weight pivot exactness and the index-gap representation of every omitted site |

These are comparisons of specific results. They do not certify global priority. Table 1’s “Fixed-set” entry for 2D HSSP obscures genuine subset optimization. Say “one cardinality-constrained optimum.” Do not claim all deletions are needed for any lookahead calculation. A direct reoptimization after each draw needs a root value. The deletion vector makes many exclusion queries inexpensive at that state.

### Narrative and mathematical exposition

1. **Title, abstract and §1.** Start with one target that two individually plausible schedules both fail to provide. Specify who bears the loss and why either feasible schedule would suffice. Follow with one paragraph of results and one numerical example. Cut the second contribution list or the parallel overview, and eliminate the long roadmap. Separate the rejection of a particular scoring convention from the approximation error in a coupled transition.
2. **§§2–3.** Explain the two probability levels by asking two questions. How often does the simulated day violate the physical requirement? Given the data, how probable is it that this rate is acceptable? Then motivate $\beta$ as a price choice and give the additional individual eligibility assumption. Explain that abstention is allowed. A geometrically dominated plan can replace a dominator, but cannot accompany it in the strict report. “Backup” frequently suggests both can be offered together.
3. **§§3–4.** Introduce a strip diagram immediately before (3.12). State why the first segment earns $q$ and the overlapping segment uses $p$. Introduce the one-step menu and its payoff before (4.8). Tell readers that the two-site construction makes the lower bound exact. Otherwise they may suspect the counterexample is an approximation artifact.
4. **§5.** Give the fixed-report density, then the optimized-value characterization, then the lifting example. Move the higher-dimensional observation to the theorem discussion. Explain why an arbitrary pivot gives a lower value, why a highest pivot is exact, and why a site missing from a tree is represented by a gap. Give one line of intuition before each recurrence.
5. **§6.** Keep the study-design table. Put the physical events and the definition of $g$ ahead of the first results. Collect the sampling details and the scope of uncertainty once per study. Move the expert mixture to D.1. Show the 720 planned reports before the broader inventory. Use the initial ED and 75% microgrid cases to illustrate two different mechanisms.
6. **§7 and EC.** End with a decision rule for target-level loss and a precise statement of what remains unknown about adaptive sampling. Put verification conventions and rounding residuals in EC B. The finite [Lean declarations](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean) establish subclaims. The mathematical arguments establish the remaining analytical statements. The [numerical tests](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py) check particular inputs. L1238 conflates all three. The 51 distinct citation keys have matching entries in the expanded source. That check does not verify all bibliographic metadata.

### Proposed abstract

A planner recommends a set of simulated designs to meet a range of performance targets. A target fails when none of the recommended designs covering it satisfies a chance constraint. Penalizing only the exclusive area of each infeasible design leaves shared failures uncharged. When every design must qualify individually after each observation, this discount can make an arbitrarily weak signal reduce expected optimal report value. Among nonincreasing charges indexed by coverage multiplicity, a constant charge alone guarantees continuity of the optimum on every fixed finite geometry. We give an exact cubic-time algorithm for the optimal two-objective report and all single-design deletions, and an $O(m^2\log m)$ algorithm for a two-witness lower bound on the exclusive score with $m$ eligible designs. Shared failures occurred in 289 of 720 reports from six methods on two operational simulators. At one selected microgrid checkpoint, changing overlap prices reversed the estimated ordering of two sampling actions. These comparisons describe decisions at recorded states. The effect on subsequent search remains open.

## Associate editor · Decision and revision contract

**Major revision, unanimous.** A rejection would discount two potentially publishable insights, the first-discount construction and the deletion algorithms. A minor revision would leave an incorrect account of what the examples constrained and an underspecified main experiment. An offline methods paper is viable if it states a defensible decision problem and treats the archived comparisons as evidence of mechanism and magnitude. I do not require a new optimizer, confirmation seeds or a closed-loop campaign.

Each row below is one editorial issue. The line edits implement these groups, so their count is separate.

| Priority | Required revision | What would close it |
|---|---|---|
| P0.1 | Reconcile operational events and report provenance | One consistent specification of the two physical events, normalization, evaluation labels, training/evaluation populations and corrected inventory in §§1, 3, 6 and the EC |
| P0.2 | Define the Study 1 estimand and state transition | A reader can reconstruct every Table 3 row, including both baselines, from the mathematical description and stored state |
| P1.1 | Qualify the continuity result and repair EC A | Mandatory eligibility, optimized value, specified charge class, nonvanishing overlap condition, correct domination bound and general Gaussian threshold |
| P1.2 | Separate scoring assumptions from posterior dynamics | Access versus learning, fixed versus changing geometry, scope of the local counterexample and distinction between a crossing and feasibility |
| P1.3 | Establish the operational motivation and position the novelty | A defensible reporting contract, clear status of the comparator, revised Table 1 and narrower algorithmic priority claims |
| P1.4 | Align the attribution and ranking claims with the calculations | Separate joint availability and pricing, report the expected decrement, identify the original and fresh menus, remove the self-comparison as evidence |
| P1.5 | Give the dual-score comparison the right statistical target | Show denominators, price and label sensitivity where available, CVR conventions and descriptive versus inferential comparisons |
| P1.6 | Explain where the terminal score gains come from | Give the unpruned benchmark, report-size comparison and the correct dominated-site certificate, or narrow the empirical claims accordingly |
| P1.7 | Complete the algorithm and computation specification | Full-interface costs, equal-slope and empty-state conventions, group restriction cost, timing scope and distinction between valuation and integration |
| P2.1 | Remove repeated introductions and procedural disclaimers | One motivation and one short statement of scope at the point of use |
| P2.2 | Standardize terminology | Consistent symbols for realized utility, robust score, optimized score, acquisition and report size |
| P2.3 | Improve tables, captions and references | Units, denominators, displayed precision, comparator families and descriptive literature labels |
| P2.4 | Separate formal and numerical evidence | Short reproducibility statement, finite theorem scope and residual treatment in EC B |

## Mode A2 · Use of the accompanying line edits

The companion **OR_Line_Edits.md** gives 177 exact, source-checked quotations or equation and table excerpts, each with a location, diagnosis and proposed edit. It covers §§1–7, references, EC A–D, all five figures, ten tables and two algorithm captions. These are stylistic and scientific judgments about the text. They cannot establish authorship. Apply the scientific changes first. Many defensive clauses become unnecessary once the estimands and report families are defined.

**OR_Independent_Checks.py** records the independent calculations. Run it against the pinned checkout and optionally the expanded manuscript as described in its header. It reads the archived summaries, imports the two solver modules, checks published values and constructs independent test cases. It does not require live simulation.

The convergence flag measures readiness of the current manuscript for publication. The review itself is complete.

```yaml
P0_count: 2
P1_count: 7
P2_count: 4
new_direction_proposed: false
disagreement_status: none
goal_achieved: false
verdict: major_revision
```
