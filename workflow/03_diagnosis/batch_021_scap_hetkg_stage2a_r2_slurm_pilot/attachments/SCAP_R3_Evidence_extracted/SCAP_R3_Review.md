# SCAP-HetKG Stage-2A-R2 | Independent review and R3 protocol

**Operations Research, Simulation Area · 29 December 2026 · Development evidence only**

## Decision and scope

**Hold Stage-2B and confirmation.** The original gate reproduces. R2 is a useful successful repair of the R1 scheduling defect and a failed advancement attempt. The next experiment must establish increased feasible coverage, reduced failed-only area and an effect attributable to discretionary variance learning.

**Recommendation after local experiments.** Shortlist standardized C for a small matched test. The horizon version beat its NoCross control in five selected cases, but the mean difference against a matched unsplit model was only +.00031. Its Microgrid CVR reached .75. Immediate C had lower selected-case CVR and a less consistent effect of discretionary sharing. The selective evidence warrants a small falsification, with no full lease or claim of 13 wins yet.

I compared the attached data with the [pinned tree](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/864bdb4c394757f5fbadde2b644191a04db2eddc). The build-to-HEAD comparison changes no core file. I recomputed the five-file hash by the repository's sorted path and digest rule and obtained 36db81197412d0e56523f8d84195d1e405158bcb2c89909e933b22e8a2f70247. The dossier, summary and report match GitHub byte for byte. The 200 dev records reproduce all 40 cell-route means of utility, raw and displayed HV and CVR. All 102 comparable frozen baseline records agree with the R1 summary. The merge certificate reports 200/200, 40/40 and no errors. Raw remote shard receipts were not independently re-merged. The R1-C CVR and maximum time in the original summary are .22263 and 235.51 s, which differ from the retrospective table.

R2-A improves mean utility by .0182905 over R1-A, with positive changes in 13/20 cell means and 52 wins, 47 losses and one tie in the 100 paired problem-budget-seed results. The five seed-block changes are +.01776, +.03398, −.00575, +.02905 and +.01641. Dropping any one seed yields a gain of at least .014368. Against R2-C, A wins 15/20 cells and 58/100 paired runs with one tie. Its mean advantage is .009611 and minimum leave-one-ID-out advantage .005240. The quoted −.000661 is C2 against A1. With five repeatedly examined seed IDs, leave-one-ID-out results measure sensitivity and do not establish significance.

## 1. A useful bound before looking at the solver

Let $h=HV_{\rm feasible}/(r_1 r_2)$ be the normalized feasible coverage of the reported set, and $b$ the additional normalized area covered only by infeasible rectangles. Let $h_D$ be the feasible coverage of all paid designs. At the fixed loss ratio, $U=h-3b$. For any reference coverage $h_*$,

$$
h_*-U=(h_*-h_D)+(h_D-h)+3b.
$$

The first term is a discovery shortfall when the reference is an upper bound. The second combines omission, estimated objective errors and report selection. The third is a failed-area charge. All terms must use the same units. A single external baseline mean is a comparator, and may be below $h_D$.

**Pruning bound.** Hold all reported feasible rectangles fixed. Even perfect removal of every infeasible recommendation yields only $h$. This gives **11/17** possible positive-service wins for A and **8/17** for C. The six A cells that still miss the best baseline are Nonlin 300 and 500, Skewed 300, Spectral 300 and 500, and Microgrid 800. Reaching 13 or 15 wins requires recovering additional feasible area in at least two or four of these six, even if all other cells are won. This bound uses all 200 records. It differs from the oracle over the entire paid archive.

With $d$ the displayed HV or HV ratio, $\kappa=h/d$ and $B_6$ the strongest frozen mean utility, the condition for winning is $d>(B_6+3b)/\kappa$. The supplied CSV calculates this separately for both routes.

| A cell | R2 displayed HV | Required with zero failed area | Required with R2 failed area |
|---|---:|---:|---:|
| Nonlin 300 | .929 | .97710 | .99360 |
| Nonlin 500 | .947 | .98574 | 1.04545 |
| Spectral 300 | .867 | .94453 | .99331 |
| Spectral 500 | .875 | .95332 | 1.01177 |
| Homo-Null 500 | .951 | .94070 | .99997 |
| Microgrid 800, physical | .01140 | .01706 | .02748 |

A .98 Nonlin-500 HV ratio cannot win that cell even with no failed area. The Spectral reference is a high-precision approximation. Treat a ratio above one there as a warning to check the reference, rather than a logical contradiction. On Homo-Null, the 800 minus 300 change in utility equals +.00437 in feasible coverage and −.04983 from greater failed-area cost. On Microgrid it is −.00176 in coverage and −.00252 from greater failed-area cost.

## 2. Independent intervention checks

I replayed six published R2 development cases locally, feeding the unchanged solver only the black-box interface. All six terminal utilities, displayed HVs and CVRs matched within $10^{-8}$. I evaluated truth or the existing OOS bank only after each run closed. The archived replay script reproduces the interventions. The planner never receives these results.

The **cap** column reruns the exact full-archive DP with $\min(p,p_G)$ on frozen geometry. The **mix-G** column uses the R3 mean-risk variance below and recomputes Gaussian admission on the frozen R2 fit. These are report-only interventions. They cannot measure acquisition feedback or the R3 policy.

| Run | Report / paid-oracle HV | False positives before → cap | U before | U cap | U mix-G |
|---|---:|---:|---:|---:|---:|
| Nonlin A 500/103 | .92993 / .94487 | 22 → 22 | .50335 | .50312 | .50312 |
| Spectral A 500/100 | .85341 / .88178 | 47 → 28 | .45295 | .45295 | .45295 |
| Spectral C 500/100 | .88366 / .89099 | 83 → 52 | .47766 | .47152 | .47284 |
| Skewed A 500/100 | .94928 / .95454 | 20 → 10 | .56137 | .50613 | .50624 |
| Homo-Null A 800/104 | .94245 / .96439 | 9 → 9 | .42736 | .42736 | .45487 |
| Microgrid A 800/102 | 0 / .01291 physical | 51 → 51 | −.02849 | −.02849 | −.02849 |

**No cap-only intervention improved utility on these six histories.** On Skewed, cutting the false-positive count in half cost .05523 utility. The original report already had CVR zero. The cap changed which designs the optimizer selected and raised CVR to .10. On Spectral A eliminating 19 false positives had no effect on the realized metrics. An archive classification error and a failed coverage rectangle are different events. A one-sided stress model must earn its place in end-to-end tests.

### 2.1 Scale-fragile e-values

The [R2 screen](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_scap/variance_event.py#L165-L184) freezes the alternative in absolute units while maximizing the constant null on the panel. This gives a real power problem. Using the displayed rounded sufficient statistics with recovered side degrees gives the following twice-log statistics.

| Panel | Side degrees | Fixed | Proper scale mixture | Unrestricted two-child maximum |
|---|---|---:|---:|---:|
| Spectral 101 first | 12, 4 | −372.30 | **11.8323** | 38.7777 |
| Nonlin 100 first | 10, 6 | −156.22 | −2.6451 | **1.4960** |

The first threshold is $2\log120=9.5750$. No mixture of constant child variances can exceed the unrestricted two-child maximum on that same completed panel. For equal degrees and observed ratio $r$, this maximum is $K\log((1+r)/(2\sqrt r))$. At $K=16$ even the maximum needs $r>11.149$. At observed $r=2.6$ about 88 balanced degrees are needed. This is an observed-data power ceiling. Prospective power requires a sampling model.

At budget 300 mean constraint contrast degrees for A equal 12 plus the number of pairs. They are 33.4 Nonlin, 39.2 Spectral, 46.2 Skewed, 51.8 Microgrid, 99.4 ED and 134.4 RZDT2. At Microgrid-800 they reach 181.6. The lack of splits there cannot generally be attributed to low total degrees. Nomination, the side distribution, shape, contrast law and repeated tests also matter.

### 2.2 Direction of the probit correction

At shift zero, the negative log likelihood derivative for a binary exceedance $Y$ is
$$
r\phi(h)\frac{\Phi(h)-Y}{\Phi(h)\Phi(-h)}.
$$
Inflating variance moves $h$ toward zero. This raises predicted exceedance below the physical threshold and lowers it above. A global negative estimate can reflect mean bias, selection of sites, variance errors or skew. It is not an estimate of physical skewness. My R2 shift allowed a one-call predictive advantage to relax a design constraint. The frozen interventions above show why merely reversing that choice can also fail.

### 2.3 The HD discovery gap

The [proposal sweep](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py#L246-L284) ignores constraint risk, combines independently selected coordinate increments and draws half of local centers from an unconstrained frontier. The [slate screen](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py#L200-L252) separates boundary closeness from cost. Residual GP predictions arrive after truncation. Interleaving retains at least eight report sites if eight are available, possibly more when lists overlap. The full terminal DP is uncapped.

There is a second distortion. Conditional on a common label draw, let $P_s\subset P$ be paid slate and paid archive, and $R$ denote feasible covered regions. The spurious discovery credit for fresh set $S$ from omitting paid sites is exactly
$$
|(R(S)\cap R(P))\setminus R(P_s)|\ge0 .
$$
That identity uses the same geometry and labels in both calculations. R3 reduces this exposure but still omits some paid designs.

The [SHetKG search](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_v2/optimizer_v2.py#L440-L687) combines admitted, safest and unconstrained parents, multi-axis or mode moves, polishing, full posterior candidate scoring, expected feasibility improvement and an EHVI-based value across batch sizes. Its [paid branch](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_v2/optimizer_v2.py#L786-L870) scores the whole observed set. Its [variance fit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_v2/woodbury_reml.py#L644-L785) standardizes a box or spectral dictionary and uses all-site restricted likelihood information. Before clipping and model selection, the constraint log-variance laws of Nonlin and Spectral lie in that dictionary. R2 uses score information for nomination but fresh contrasts only for fitting. These are several simultaneous substantive differences. The observed .041 and .076 gaps compare individual archives to external means. Identifying each source's causal contribution requires matched states and equal search effort.

### 2.4 Mean uncertainty

At the pinned Homo-Null reference all 41 columns including the intercept survive. The true constraint mean lies in this trend span. A scalar posterior standard deviation below the site's raw SE is expected with pooling. The fit uses shrinkage, empirically chosen kernels and a blended center with unblended GP uncertainty. Selective errors and the reproduced 1.8863 absolute standardized error p90 motivate auditing this combination. They do not prove that an extra length scale or profiled signal MLE is the remedy.

A particularly useful test requires no oracle. For a predictable block $r\ge2$, site mean forecast $m$, forecast spread $s$, and within-block SSE $T$, record
$$
D=(\bar G-m)^2-T/[r(r-1)]-s^2 .
$$
Under A1, $E[D\mid\mathcal F_{\rm pre}]=(\mu-m)^2-s^2$. For a pair this is $(G_1-m)(G_2-m)-s^2$. Stratify by pre-block paid status, mandatory status, and pre-block admission score. Never truncate negative values, condition on eventual reporting or send this diagnostic back into the fitted variance. It assesses risk averaged over the sampled states.

### 2.5 Microgrid

The 800/102 trajectory used **163** optional revisit calls, not the cell mean of 250. With 591 distinct sites the accounting ceiling is $800-591-12-23=174$, before any opening-pair extras. I recovered 22 OOS-feasible paid sites. On the two terminal recommendations I obtained the following independent diagnostic after freezing the solver. It uses 2,000 fresh draws per design from the training law with common random numbers across designs, and the existing 1,000-draw OOS bank.

| Site | n, E | Predicted mean | Training mean / SD | Estimated training exceedance | OOS | Report p |
|---|---|---:|---:|---:|---:|---:|
| 350 | 2, 0 | 2.8882 | 3.1533 / .5167 | .1855 | .191 | .99539 |
| 295 | 6, 0 | 2.9748 | 3.2302 / .4557 | .1855 | .191 | .97485 |

The issue already exists under the training law. The means are underestimated by about .26 and the reported pooled .274 noise scale is too small. A Gaussian margin made with even these diagnostic training moments rejects both sites. The data do not require a distribution-shift explanation or a bimodal simulator law. At fixed $n=2,6$ and $\theta=.191$, zero events occur with probabilities .6545 and .2803. Even a fixed-sample 95% one-sided binomial bound with zero failures needs 59 draws to reach .05. These fixed-count calculations have no sequential coverage guarantee. The [simulator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L104-L195) contains physical clamping, random surges and a maximum over time. A filtered tail expert alone cannot repair both moment errors. The separate training and OOS laws still prevent transferring a general safety guarantee.


## 3. Two implementable R3 architectures

Both diffs apply to the same pinned R2 commit. Use exactly one. They change four Python files including one line of the runner. The problem classes, seed enforcement, action costs, initial design, square-clock schedule, evaluation, Pareto DP and Lean files are unchanged. All model inputs come through the black-box interface or paid, completed observations. The proposal law uses the declared input geometry. All thresholds used to judge performance are external to optimization.

| Candidate | Planner | Core lines | Five-file source digest |
|---|---|---:|---|
| R3 immediate | First funded action and equal-cost immediate KG | 1,099 | c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2 |
| R3 horizon | Full allocation deletion priority and matched common continuation | 1,100 | ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b |

Each supports two distinct variance hypotheses. A is the parsimonious step-function benchmark. C is a within-leaf linear log-variance model. Historical B remains available for compatibility. The new C is a different scientific model from R2-C. Name it explicitly when comparing generations.

### 3.1 Both architectures use a forward test with a proper scale mixture

A proposal fixes the node, split and positive side forecasts $v_b$ before any test blocks. Let $k_b=r_b-1$ and $T_b$ be the completed block's SSE. Include only fresh blocks in this node. At each eligible prefix, up through the first whole block taking $K=\sum k_b$ to at least 16, use $T=\sum T_b$ and

$$
2\log E=2\log\!\left\{\frac1{7}\sum_{c\in\{4^{-3},\ldots,4^3\}}
\exp\left[\frac{K(1+\log(T/K)-\log c)-\sum k_b\log v_b-\sum T_b/(cv_b)}{2}\right]\right\}.
$$

The set means seven powers of four. Evaluate by log-sum-exp. For zero total take no rejection. Require both sides and $2\log E>2\log[3j(j+1)/.05]$ for per-channel panel index $j=1,2,\ldots$. A crossing spends one panel, as does expiry. A repeated refresh never starts another test on the old observations. A pending node can still stall later nominations.

**Proof.** At a positive constant Gaussian null variance $s$, the density of $T_b$ is $f_{s,k_b}$, that of $s\chi^2_{k_b}$. For fixed $c$, the product of the predictable ratios $f_{cv_b,k_b}(T_b)/f_{s,k_b}(T_b)$ over these blocks is a nonnegative martingale in completed-block time. Off-node blocks give factor one. Its proper mixture is also a martingale. Replacing the null denominator by its panel supremum makes the displayed statistic pointwise dominated by that martingale at every prefix. Ville's inequality bounds any crossing conditional on nomination by $.05/[3j(j+1)]$. Sum over tested true nulls and all outputs. The zero-variance null never crosses. This proof permits adaptive choices of sites, including choices based on earlier SSE. It does not extend to variance-changing conditional laws within a claimed null, to outcome-selected block sizes or to arbitrary non-Gaussian outputs. A common change of measurement units cancels exactly. Power under a true shift of panel scale still depends on grid support.

Neither this argument nor integration over scales validates replacing the numerator by a post-panel MLE. Under mere finite second moments, an unrestricted equal-variance null can approximate a heterogeneous alternative by adding rare symmetric outliers to the quieter laws to equalize all variances. In $N$ calls the change in path probability can be coupled to at most $N\epsilon$. Uniformly powerful distribution-free testing against that null is impossible. Label operational splits exploratory. With a genuine known range one can instead use predictable bounded-contrast confidence sequences, dividing error over cells and times, and split on disjoint child intervals. Do not infer a range from the same panel.

### 3.2 A versus C

For each leaf $l$, keep $m_l=2Ru_l/(R+u_l)$, $u_l=\max(T_l/K_l,10^{-12})$, pooled root $R$ and empty-leaf fallback $R$. A uses $(T_l+2m_l)/(K_l+2)$ and the R2 inverse-gamma quadrature. Selection and reuse of empirical centers make these working distributions.

For C remove the anchor kernel from the smooth variance component. On the same at-most-four nominated coordinates, use $z=\sqrt{12}(U-.5)$ for raw coordinates and $\sqrt{12d}(U_{\rm mode}-.5)$ for normalized DCT coordinates. Both have unit variance under the independent continuous uniform-box reference. Center within each leaf by contrast degrees, then remove linear aliases by pivoted QR. Fit $\eta_b=a_{l(b)}+\tilde z_b^\top b_s$ by minimizing

$$
\tfrac12\sum_b(k_b\eta_b+T_be^{-\eta_b})
+\tfrac12\|b_s\|_2^2+\sum_l(a_l+m_le^{-a_l}).
$$

For positive centers the Hessian is a positive-semidefinite Gram term plus diagonal entries $m_l e^{-a_l}$ and ones. The penalty is coercive even at zero totals. There is a unique minimizer. C supplies a gradient before the first split and an intercept change after a split, with no separate length-scale search. Its four-axis limit still excludes some interactions. R2's raw spectral coordinate has variance $1/(12d)$ on this reference. At $d=30,K=32$ its expected direct Gaussian information before nuisance projection is only $K/(24d)=.0444$ against unit ridge. The corresponding standardized figure is 16. This calculation concerns the linear columns, not the full kernel fit or an observed information guarantee.

### 3.3 Mean risk and admission

For paid nondeterministic constraint responses use $w=16/(n+16)$, $d=\hat v_{\rm shared,site}/n$, fixed-fit latent GP variance $s_0^2$, and bounded GP center $g$. Retain the center $m=wg+(1-w)\bar G$ and replace the spread by

$$
s^2=w s_0^2+(1-w)d+w(1-w)(g-\bar G)^2.
$$

This is exactly the second central moment of a two-component working mixture. It is not a confidence sequence or the sampling variance of a weighted sum of dependent estimators. For planning, project the original covariance to $M_0\succeq0$, then use $M=M_0+\operatorname{diag}([s_i^2-M_{0,ii}]_++10^{-24})$. This maintains PSD and never lowers a marginal. The objective channels are unchanged.

Replace the signed probit shift with a one-sided stress score. Before each block freeze $(m,d_*)$, $d_*=\max(10^{-6},\sqrt{\hat v+s^2})$. Only singletons with valid pre-block features contribute innovations $R_j=(G_j-m_j)/d_{*,j}$ to the sorted sample. Omitting all multireplicate blocks avoids directly recycling pair spread into a shared tail fit. Both experts still score every call with the feature frozen for its block. With $M_R$ past innovations, $z=\Phi^{-1}(1-\alpha)$ and no-data fallback $q=z$,

$$
q=\max(z,\min(6,R_{(\lceil(1-\alpha)M_R\rceil)})),\qquad
\bar\theta_T=\frac{\bar\theta_G+\#\{j:R_j>(\tau-m)/d_*\}}{1+M_R}.
$$

At zero total scale use the Gaussian event forecast. The forecasts are clipped to $[10^{-12},1-10^{-12}]$. Weights are proportional to exponentials of negative cumulative Bernoulli log losses. With working quadrature over $V$, use

$$
p_a=\mathbb E_V\Phi((\tau-m-a\sqrt V)/s),\quad
\tilde p=p_z+w_T\{\min(p_z,p_q)-p_z\},\qquad z_{\rm plan}=z+w_T(q-z).
$$

Handle zero spread by the weak margin inequality. Keep the original direct site guard last. In NoCrossSiteVar, the forecast and innovation rows use the clean variance stream. The plan uses the guarded score as the marginal anchor and $\tfrac12 z_{\rm plan}\sqrt{\hat v}$ as a local loading. Predictive innovations combine mean error, noise and selection. Their order statistic estimates a working predictive stress, with no distribution-free sitewise guarantee. In particular, a good forecast weight can coexist with poor admissions. The one-sided restriction excludes genuinely lighter tails. This is a falsifiable design decision.

### 3.4 Constraint-aware discovery

Use report sites for local parents, backed by the 16 highest scores if the report is empty, and retain boundary parents. Score snapped coordinate trials with

$$
\log\max(10^{-12},w^\top(r-\mu_f+s_f))+\log\Phi((\tau-\mu_g-z_{\rm plan}\hat\sigma)/\max(s_g,10^{-10})),
$$

where $w$ is a random simplex direction divided coordinatewise by the reference $r$. Re-evaluate the combined move. For a normalized optimistic corner $l=(\mu_f-s_f)/r$ and strict front sorted by increasing first coordinate, compute the exact extra area
$$
\Delta H(l)=\sum_{j=0}^m [x_{j+1}-\max(x_j,l_1)]_+[y_j-l_2]_+,
\quad x_0=-\infty,\ y_0=1,\ x_{m+1}=1 .
$$

Take up to 64 by cheap feasibility times this area, then rerank with full GP and event scores times recomputed area. Keep four random early-pool candidates when available and fill to 16. Order paid designs by the existing report deletion ordering followed by closeness to .75. Keep up to $\min(47,\max(16,|S|+4))$ paid sites. The maximum is 63 sites because signed 64-bit masks must remain positive. The full report remains uncapped. This screen approximates improvement at optimistic corners. It does not integrate over uncertain geometry. The coordinate sweep still combines independently chosen moves, and the trend-only top 64 can still miss an important residual. Log the fraction of full-GP top-16 retained on occasional frozen states before increasing the shortlist.

### 3.5 What the planner actually optimizes

A subtle defect is easy to miss. In a freshly generated greedy plan with at least two calls, the first block maximizes the initial per-call benefit. Moving the funded maximum of that same initial score to the front leaves it there. The immediate comparison uses just that block and an equal-cost opposite-payment action. **Conditional on identical state, slate and draws, the immediate policy is effectively independent of $H$ for $H\ge2$.** R2's retained-plan substitution was an exception. The 1,099-line implementation removes that substitution. It still calculates the full allocation and its gap, but that does not justify claiming a horizon-sensitive first action.

The alternative 1,100-line implementation uses the frozen planning objective $J$ from Proposition 1. For the funded multiset $\pi$ and block cost $r(a)$, choose

$$
a_0\in\arg\max_{a\in\pi}\frac{J(\pi\setminus\{a\})-J(\pi)}{r(a)}.
$$

Remove one occurrence. This measures how much loss comes back if that purchase disappears. Write $\sigma=\pi\setminus\{a_0\}$. On comparison steps find the opposite-payment action of the same cost minimizing $J(\sigma+[a])$. Compare the two *complete* plans on common independent Gaussian draws, recomputing $W^*$ for their opened sets. The suffix is fixed before those draws. Execute just the winning first block. This changes priority and the comparison without a tree, a new fitted parameter, or a reserved last stage. Order invariance of $J$ preserves the original allocation gap before exchange. Neither that gap nor the common-suffix estimate bounds actual receding-horizon regret. A long common suffix can wash out differences, and the larger solves can be expensive. Use this as the challenger if horizon dependence is a scientific requirement.


The checks include a fixed two-site instance with one fresh sliver and one paid rectangle. On identical draws I obtained action 3 (paid pair) for the immediate variant at every $H=2,\ldots,15$. The horizon variant chose 3 at $2,\ldots,8$ and 0 (fresh singleton) at $9,\ldots,15$. This demonstrates sensitivity. Performance remains empirical.

## 4. Proof obligations and boundaries

Use the [pinned theorem document](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md) and [Lean source](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/864bdb4c394757f5fbadde2b644191a04db2eddc/s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean). The four principal statements can be retained with their existing hypotheses. The implementation appendix and parts of the analytical proofs need revision. No kernel proof establishes a guarantee about this Python optimizer as a whole.

**Theorem 1.** Predictability of the block choice, conditional site likelihood, Welford compression, reference projection, fixed-hyperparameter inverse-diagonal deletion identities and the mean center are unchanged. Preserve the fitted-minus-fixed comparator discrepancy in (1). A fixed-fit leave-one-site-out prediction is not cross-validation of an adaptively selected kernel and partition. Prove the mixture variance by the law of total variance under the stated *working* mixture. Never use it as a frequentist radius. The covariance increment is positive semidefinite by construction.

**Theorem 2.** Replace the single likelihood-ratio crossing argument by Section 3.1. Keep the uniform concentration event over the entire predetermined raw/DCT, threshold and path family, including all reused cells and site singletons. With $\ell=\log(\pi^2 K^2/(3\delta_v\pi_l))$, oscillation $\omega_l$ and Gaussian variance envelope $V_{\max}$ the untruncated A error is bounded by
$$
\frac{K\omega_l+2V_{\max}(\sqrt{K\ell}+\ell)+2|m_l-v(x)|}{K+2}.
$$
For C add the absolute discrepancy between the fitted shared prediction and that A comparator. The C convexity result alone cannot make this term vanish. Shared variance consistency requires vanishing oscillation, concentration and model discrepancy. The actual fixed depth, four axes and 16-degree panel do not ensure these. At a site with $k$ contrast degrees the site blend error is bounded by
$$
\frac{k}{k+16}|\bar D_i-v_i|+\frac{16}{k+16}|v_{{\rm sh},i}-v_i|.
$$
Growing mandatory pair counts, bounded sharing and direct contrast laws supply the separate finite-lattice route to consistency. For adaptive optional blocks under coupled horizons, preassign independent streams per site and block size or prove a summable uniform deviation bound under Gaussian/bounded hypotheses. Ordinary prefix SLLN for means alone does not justify regrouping a stream adaptively into contrasts across different horizons. The T4 frontier argument does not need this extra variance claim. Treat the tiny-SSE detector separately from known deterministic channels.

**Theorem 3.** Equation (7) still describes the physical Gaussian margin with fixed $z$. For the stress margin add $|q-z|\sqrt{\hat v}$ if comparing against that physical margin. The indicator is strictly $G>\tau$. Pair and triple predictions are fixed before the first response. Updating the mixing weights from the clipped event probabilities still telescopes exactly to $\log 2-\log(e^{-L_G}+e^{-L_T})$. No ex-post residual enters a forecast it is scored against. Remove the signed-probit posterior, inverse-Mills and Laplace interpretation from the R3 proof. Replace it by the empirical stress definition and the elementary inequality $\tilde p\le p_z$ before the guard. Site rank is assigned before the first response. Summing the fixed-prefix Hoeffding errors with weights $6/(\pi^2 j^2)$ over ranks and $6/(\pi^2 n^2)$ over counts still controls all **overrides**. Unresolved model admissions remain unprotected. For example the radius at rank 1, $n=800,\delta=.05$ exceeds .10. No zero-event history at these budgets can trigger a positive override at $\alpha=.05$.

**Propositions 1 and 2.** Conditional on the generated slate, the anchored marginal is the clipped guarded score under the affine proxy. Use positive observation noise, PSD matrices and independent blocks as in A4. The diagonal correction and new tangent preserve these properties. For the local-only variant distinguish its correlated discovery draws from the diagonal learning covariance. Give no single joint-law interpretation to that hybrid. Freeze the candidate pair and suffix before the 32 paired comparison draws. A finite-scenario guarantee requires a multiplicity allowance over comparisons. Switching at $10^{-12}$ gives no such guarantee by itself. Remove retained-tail claims. The exact discovery integral and any greedy gap pertain to the frozen slate and the preswitch plan.

**Theorem 4.** Leave (21)–(22), the uncapped DP, strict-antichain eligibility, coalescing and square-clock mandatory sampling intact. For a fixed finite box, even mandatory indices supply order $\sqrt N$ independent full-support draws. Under common streams the minimum visit count eventually diverges. Prefix SLLNs imply exact binary overrides eventually if $\min_i|\theta_i-\alpha|>0$. With finite second moments, the two-stream iterated-logarithm rate and bounded GP center give a uniform error $o(n_{\min}^{-1/4})$. The shrinking tie tolerance then preserves weak orders, including equal coordinates. Interior finite-front exclusive squares force all distinct Pareto vectors to occur once the area error tends to zero and DP error vanishes. Strict antichains exclude extra dominated vectors. This supplies eventual exact feasible HV and zero returned GD, IGD and CVR for the sampled law and exact front. It excludes ZeroRep, approximate external reference fronts and a different OOS law. Area alone does not bound unpruned GD.

**Budget monotonicity.** True feasible paid-archive HV is nondecreasing on one nested trajectory with fixed truth. The realized reported utility can decrease after any additional call. Under coherent exact posterior marginals and fixed geometry, $W^*$ is convex in the marginals because each report integrates pointwise maxima of affine densities and the outer maximum preserves convexity. Conditional Jensen and the continuing availability of old reports yield nondecreasing conditional expected optimized score. Eligibility at the cutoff is harmless because removing a negative-density site improves or preserves its report. Fitted geometry, calibration, reoptimized design choices, separate horizons and realized labels prevent transferring this result to the requested empirical curve. Never use an OOS best-checkpoint envelope.

**Lean release checks.** The two diffs leave the same 16 printed axiom targets intact. Re-run the repository's Lean 4.37.1 check and dependency audit, confirm no sorry and update the traceability table. The scaled identities for the mixture-independent compression, shrinkage, site blend, margin, guard, optimization gap and DP still have the same inputs. Ville domination, likelihood calculations, conditional sampling arguments, numerical quadrature, solver execution, the new risk model and score calibration remain analytical or empirical. I did not run Lean or the complete pytest suite in this environment. R2's 116 tests and 16 proofs are historical build results. Migrate tests for the signed shift, feature-row semantics, C anchors, early split timing and retained-plan API. Preserve old test expectations for unchanged functionality. Add explicit tests for both new prefixes, full-support scheduling, and the no-leakage contract. A clean deterministic script is necessary but insufficient for promotion.


## 5. Local development results and the decisive counterfactual

I ran six original R2 replays, followed by 33 candidate/control trajectories locally. The latter include 15 full policies, 15 matched NoCrossSiteVar runs and three NoSplit runs. The first six full cases were chosen from R2 diagnostics. I added the other four C cases and controls after seeing those six, then evaluated the horizon challenger on the same five C cases. These results are exploratory, selected and dependent. They have no status as Slurm receipts or as estimates of 17-cell win rates. Neither ED nor RZDT2 was rerun. All optimizations used seeds 100, 102, 103 or 104. No confirmation results were accessed. The 33 trajectories cost 20,100 local optimization calls, excluding post-run evaluation. No HPC jobs were submitted.

| Case | R2 A | Immediate A | R2 C | Immediate C | Horizon C | Horizon C NoCross | Horizon C NoSplit |
|---|---:|---:|---:|---:|---:|---:|---:|
| Nonlin 500/103 | .50335 | .41267 | .54134 | .51966 | .55277 | .37533 | .55277* |
| Spectral 500/100 | .45295 | .48462 | .47766 | .52105 | .52026 | .50462 | .52156 |
| Skewed 500/100 | .56137 | .52920 | .48167 | .56043 | .55944 | .45944 | .55658 |
| Homo-Null 800/104 | .42736 | .45064 | .43760 | .52738 | .53159 | .49695 | .53159* |
| Microgrid 800/102 | −.02849 | .01542 | .01205 | .01075 | .00549 | −.01174 | .00549* |

All entries are realized utility. Asterisked values follow by pathwise identity. When no split is ever accepted, the screen only updates the test counter and pending proposal. It uses no RNG and neither field affects the actions or fits before a crossing. By induction, disabling it leaves that trajectory unchanged. I reran every selected crossing trajectory with the screen disabled and all other updates enabled. This intervention also preserves cross-site updating under the unsplit model.

| Selected-case average | Full minus same-route R2 | Full minus NoCross | Full minus NoSplit | Constraint crossings, runs | Mean CVR |
|---|---:|---:|---:|---:|---:|
| Immediate A | −.00480 | −.00482 | .00000 | 0/5 | .1300 |
| Immediate C | +.03779 | +.02106 | +.00239 | 1/5 | .0582 |
| Horizon C | +.04384 | +.06899 | +.00031 | 2/5 | .1711 |

**R3-A has a real failure mode.** Nonlin-500 archive HVr rose from .94487 to .96241, but report HVr fell from .92993 to .92463 and CVR rose from .2083 to .375. A better archive did not recover utility. The two A policies with and without discretionary cross-site variance access gave identical terminal metrics here. On the null, the A control beat full by .09426. On Microgrid, A recovered physical HV .02305, CVR zero, with no split.

**The strongest positive result is on Spectral.** Immediate C visited only 225 distinct sites, versus 392 for R2-C. Its archive moved from .89099 to .96262 and report HVr from .88366 to .96122. Its final $q=z$, so active upward stress is unnecessary at the endpoint. Immediate C gives .52105 utility, its NoCross control .37980 and its unsplit control .50910. The full-minus-NoCross difference is .14125, of which the full-minus-NoSplit contrast is .01195. The latter is an order-dependent contrast, not a mediation proportion.

**The key counterexample is the same case under the horizon policy.** Full C reaches .95977 HVr and zero CVR. Removing splitting improves it to .96217 and zero CVR. Utility changes by −.001302 for full minus unsplit. On Skewed the split effect is +.002855 under a non-Gaussian simulator. On the other three it is identically zero. The five positive NoCross contrasts under horizon C therefore provide weak evidence for a partition-specific claim. On Nonlin the NoCross effect changes from −.07179 to +.17744 across planners. This large variation demands matched comparisons by planner. The null's positive .03463 effect can arise from shared scale estimation and policy feedback.

**The operational warning is material.** Microgrid horizon C had 324 direct propagation events, no split, $q=2.501$ and $w_T\simeq3.1\times10^{-17}$. The resulting physical HV was .01478, utility .00549 and CVR .75. Immediate C had $q=2.734$, $w_T$ essentially one, HV .01607 and CVR zero. Thus even with a one-sided expert the learning policy can concentrate on histories that drive the tail weight to nearly zero. The planner changes the data on which the tail model is scored. This comparison alone cannot isolate the weights. Compare expert cumulative loss contributions on the predeclared admission boundary against the rest of the archive, and rerun both endpoints under frozen Gaussian and pure-stress scores before changing the loss.

**Editorial recommendation.** Keep R2-A as the incumbent external yardstick. Lead the next small falsification with immediate C, with A as the parsimonious route and horizon C as the competing policy. A horizon-specific paper needs the latter or another demonstrated horizon effect. The immediate model has the better observed service profile, while the horizon policy has stronger exposure to the variance-learning intervention. Neither is ready for Stage-2B. No route may be switched by problem or budget. If a single policy earns wins but the unsplit control ties it, reframe around continuous variance sharing or stop the partition claim.

## 6. Decision contract

The following thresholds are proposed research decisions. The outcome gate for the immediate variant was specified before the local candidate runs. The horizon gate copies it with the corresponding source digest. The diagnostic and causal thresholds below are new proposals informed by development results. Freeze them before any further runs. None is a test of statistical significance.

### 6.1 Before a full lease

1. **Build.** Apply one clean diff to the exact pinned SHA. Verify the digest and all physical lines. Reconcile the one-line runner change with the new manifest. Preserve all seed restrictions, accounting, frozen baselines and evaluator hashes. Run the corresponding standalone script, updated production tests with warnings as errors including $N=800$, Lean 4.37.1, and an independent review. Require zero critical defects. Fail on any mismatch. Do not reuse the old R2 run identifier or launch manifest.
2. **Short falsification.** For each fixed planner run C on Nonlin-500, Spectral-500, Homo-Null-800, Microgrid-800, ED-300 and RZDT2-300 across 100–104. This is 30 full records per planner. For the first four cells also run NoCrossSiteVar, 20 controls per planner. Run unsplit on each trajectory with any accepted split and verify the equal-path induction with at least one zero-split replay per planner. These are development screens. Keep the same simulator streams, equal paid costs and common OOS bank. Do not count local probes as certified records.
3. **Early stop.** Require mean paid-archive HVr at least .980 on Nonlin and .955 on Spectral, mean CVR at most .10 on each HD and null cell, Microgrid service at least 4/5 with mean utility positive and CVR at most .25, ED-300 mean utility at least .15 with service 5/5, RZDT2-300 HVr at least .96 and dual-island service in at least 4/5. Require at least one constraint split on the ten Gaussian heterogeneous HD histories and positive mean full-minus-NoCross utility across the three heterogeneous cells with controls. A failure stops that policy before the large pilot. Passing is a resource decision. If both pass, choose the greater minimum leave-one-seed-out gain versus R2-A across the six cells, with immediate C as the exact-tie rule. Never splice policies across cells.
4. **Diagnostic attribution.** At fixed states retain the candidate pool, shortlisted and funded designs. After sealing the trajectory, score oracle feasible marginal area at each stage. Compare the current cheap screen against full-GP scoring of the same pool, then the alternative proposal generator at matched candidate count. Record mean-risk $D$, technical split records by output and node, outside-slate overlap, paid-front inclusion, calls, crossing times, losses and overrides. An active-axis nomination, an objective split and a constraint split are separate events.

### 6.2 Stage-2A-R3 outcome gate

Use one fixed planner on routes A and C for 20 cells × five seeds, giving 200 records, 40 five-record shards and 104,000 paid calls. Use a newly pinned, dev-only launcher and recompute the raw certificates. Any reused screen record would require a prospectively identical manifest and receipt. For simplicity keep a separate full run. The scripts verify summary invariants and outcomes. They cannot certify the remote raw ledger or replace an independent merger.

| Requirement | Proposed decision rule |
|---|---|
| Competitive service | For a **single** route require at least 13 of 17 comparable cells, 15 as the stretch goal. A win needs mean $U>\max(0,\max_b\bar U_b)$ and positive feasible HV on at least three seeds. Exclude the three cells without all six baselines from this count only. |
| Cell floors | All original CSV utility, CVR, service and downside requirements. Raise Nonlin HVr floors to .96, .98, .98 and both Spectral floors to .96. Never round before comparison. A floor alone never counts as a win. |
| Robustness | Strictly positive minimum leave-one-seed-out mean gain over R2-A across the 20 cells. Retain at least 4/5 dual-island runs at each RZDT2 budget. |
| Monotonicity | Zero downward steps exceeding $10^{-12}$ across all 13 adjacent standalone mean-utility comparisons. Also report nested highest-budget checkpoints at all available budgets with the same labels. Require nondecreasing nested archive HV and flag any nested mean-utility decline. No interpolation for Spectral-800. |
| Reliability | No more than two accepted splits across 15 null runs, at least one non-null split, maximum log-mixture identity residual below $10^{-9}$, mean wall at most 90 seconds and maximum 300 on comparable hardware. Count all crossings separately by output. |

**Additional mechanism condition beyond the scripts.** Among the 25 Gaussian Nonlin/Spectral runs per route require constraint-channel crossings on at least 5 distinct histories, at least one in each family. Record both-sided support and a positive aggregate improvement in subsequent contrast prediction versus the unsplit fit on identical histories. At the next predeclared same-node fresh block use $\ell(k,T,v)=(k\log v+T/v)/2$ before observing it. Score both predictors on the same block, use only strictly post-crossing observations and report the number of unevaluable crossings. Require at least five evaluable histories. For non-Gaussian families report this as a quasi-score, with no Gaussian type-I claim. A total split count driven by RZDT2 or an objective channel fails this mechanism check. Multiple outputs and all runs do not share one global .05 guarantee.

### 6.3 Stage-2B causal test

The strongest hostile-referee objection is that the paper could sell improved candidate generation, common scale pooling and linear variance smoothing as evidence for adaptive partitioning. The selected horizon results illustrate exactly that possibility.

For a locked route use the original five controls Hom, Raw, ZeroRep, FixedStage and ObjOnlyKG plus NoCrossSiteVar. Add a *diagnostic* unsplit C, with the same standardized centered slopes, root updates, pair eligibility, axis refresh, acquisition and report. Disable the acceptance operation alone. The existing Hom flag forces the A root-only form even under a C label. It cannot isolate the partition's contribution in C.

Define $D_X=U_{\rm full}-U_{\rm NoCross}$ and $D_P=U_{\rm full}-U_{\rm unsplit}$. The first intervention removes the discretionary contrast stream from shared learning, changes shared nuisance fits and restricts how pairs propagate in planning. It leaves mandatory and initial cross-site learning and local information available. Thus it measures the total effect of that access policy. Check perturbations of a pair's spread holding site mean, count, exceedance bits and chosen actions fixed. Require all other-site shared outputs invariant for the control and zero logged propagation. Run a separate fixed-action replay for direct fit effects. Full policy differences include changed future actions and sampled sites.

For a concrete development decision, equal-weight the 11 cells in Nonlin, Spectral, Skewed and Microgrid, then the five paired IDs. Require $\bar D_X\ge .010$, all leave-one-ID-out means positive and at least 7/11 positive cell means. Require no mean loss greater than .005 on Homo-Null and no operational service collapse under the same floors. For a partition-specific claim additionally require $\bar D_P\ge .003$ on the five Gaussian heterogeneous HD cells, positive leave-one-ID-out means and positive post-crossing score evidence. Include zero-crossing histories in these contrasts. If only the first contrast passes, retain the broader sharing result and withdraw the partition premium. These effect-size cutoffs are proposed practical screens. Five reused IDs do not support a confirmatory p-value, and leave-one-ID-out stability does not correct adaptive development selection. Keep 300–319 sealed.

## 7. Reproduction and provenance

The accompanying archive includes both mutually exclusive diffs, paired check scripts and outputs, hash-bound outcome gates, a negative control, R2 pruning ceilings, per-case R3 evidence, original replay and intervention scripts, and individual run summaries. It contains no source checkout, supplied attachments or confirmation data. Use the original certified summary and targets CSV from this request. The raw case files are local JSON summaries rather than full action ledgers. The experiments used Python 3.12.16, NumPy 2.3.5 and SciPy 1.17.0. Local elapsed times under concurrent execution are unsuitable for lease comparisons.

Both diffs passed clean application and reverse checks on separate copies. Both check scripts passed under warnings-as-errors, including hash and LOC, likelihood and mixture fixtures, early-crossing accounting, GP risk, PSD and anchor checks, bit 62, clean-stream perturbations, equal-cost common draws, 18 end-to-end artificial cases and deterministic replay. The historical R2 negative control fails both new gates. The scripts require a repository root with the pinned dependencies. See the archive README for the exact commands.
