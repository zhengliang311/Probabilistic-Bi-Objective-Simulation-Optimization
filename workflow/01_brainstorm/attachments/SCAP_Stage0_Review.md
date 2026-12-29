# SCAP-HetKG at the design gate

**Independent research review  /  Operations Research, Simulation  /  29 December 2026**

**Decision.** Proceed to an isolated Stage 1 after amending the specification below. Hold the Slurm pilot until the mathematical and implementation checks pass. The current four theorems do not follow from the proposed solver. No new optimizer, simulation, or job was run for this review.

## The one claim worth testing

Can a paid pair of replications at one design improve the decision to report **other** designs, often enough to pay for the new sites forgone? The most interesting case is a variance direction that changes physical feasibility with almost no change in the objectives. The proposal needs a quantitative answer in units of feasible coverage per call.

**The strongest objection.** A flexible mean model, a better proposal generator and the archived report selector could explain every gain. The high-dimensional variance field may still be unidentified near the boundary. An asymptotic proof that eventually visits every site cannot establish that sharing variance information helps in 300 calls. The decisive control keeps the pair, its local update, proposals, mean update and report selector, and removes only the propagation of its variance information to other sites.

## Recommended design

1. Use a separate variance dictionary. Let the compressed likelihood nominate directions. Require fresh replication contrasts to support borrowing. Never turn a leave-one-design-out residual into another replication.
2. Start with **A**, a regularized cell variance estimate. Make **B** a finite-rank smooth log-variance challenger. Make **C** a jointly fitted leaf-and-smooth model. All three use the same contrast loss, feasible-event score, search and accounting. No route is declared the empirical winner.
3. Price new sites and repeat blocks with a **single finite-horizon coverage loss**. Use the convex bound in Section 6 for the lean build and the continuation comparison in Section 7 as a small-state audit. Call this an approximate coverage policy. Reserve “knowledge gradient” for an action score that actually integrates a future optimized decision.
4. Claim a finite-sample result for the paid archive and a separate fixed-lattice consistency result. State the coverage and distribution assumptions for extrapolation. Measure failures at each step from discovery to recommendation.

**Evidence boundary.** The attachment matches the blueprint at `5532159`. GitHub places it four commits after the Option 1 archive at `bdf8ebb`. I checked the archived manuscript, selector, benchmark definitions, baseline adapters and the supplied 30-page sibling. I did not reproduce historical performance, inspect confirmation records, or access seeds 300–319. Numerical examples below are deterministic calculations. Proposed defaults are prospective design choices.

# 1. What the variance data actually identify

For one output write $v_i=\sigma^2(x_i)$, $d_i=v_i/n_i$, $R_i=\bar Y_i-\hat\mu_{-i}$ and $s_i^2$ for the **latent** LODO variance. Suppress the output index. The history includes every previously observed response and all randomization used to select the next block.

## Three failures of the proposed update

**Scale and target.** Under a correctly specified Gaussian model at a fixed design, with fixed hyperparameters and counts, $R_i$ conditional on the other outcomes is $N(0,d_i+s_i^2)$. Thus $E(R_i^2-s_i^2)=d_i$. Multiplying by $n_i$ is necessary to target per-call variance. For a fixed unknown mean and an independent holdout, the conditional expectation instead equals $d_i+(\mu_i-\hat\mu_{-i})^2-s_i^2$. There is no general cancellation. Deleting a row after the search does not delete its influence on future design choices, hyperparameters, partitions or counts.

**Clipping.** With $s_i^2=d_i$ and $Z$ standard normal, the zero-floor estimate has expectation

$$
 d_i E(2Z^2-1)_+
 =d_i\{2\bar\Phi(1/\sqrt 2)+2\sqrt2\,\phi(1/\sqrt 2)\}
 =1.3582827\,d_i .
$$

A positive floor increases it further. A constant reliability weight does nothing to this bias in a homogeneous weighted average. Data-dependent weights and estimated parents can introduce additional dependence. Even a signed correction has ideal variance $2(v_i+n_i s_i^2)^2$ after rescaling. Precision weighting would involve $n_i s_i^2/v_i$, and the different LODO errors are correlated. Clipping once after pooling onto an interval containing the truth is nonexpansive, unlike clipping each summand.

**Stopping.** At an iid $N(0,1)$ site stop at two observations when $|Z|>1$, where $Z=(Y_1-Y_2)/\sqrt 2$, and otherwise take a third. The third orthogonal contrast is independent standard normal. Hence

$$
 E S_{\rm stop}^2
 =1+\tfrac12 E[(Z^2-1){\bf1}_{|Z|>1}]
 =1+\phi(1)=1.241971 .
$$

Reversing the rule reverses the bias. This refutes the fixed-count conditional chi-square argument. Sample variance can still be consistent along a subsequence whose site count diverges. A deliberately selected old singleton and a fresh draw are also unsafe as a fresh contrast. Conditional on the old value $y$, their half squared difference has mean $[v+(y-\mu)^2]/2$.

**Information budget.** Six triplicates supply 12 pure-error degrees of freedom. With six required on each side, the tree can split at most once and only at balance. Four triplicates or six pairs cannot split at all. At six Gaussian degrees of freedom the relative standard deviation of a pure variance estimate is 57.7%. A fixed minimum is a numerical guard. Consistency needs growing information.

# 2. A common experiment for A, B and C

## Pay for a contrast before observing either endpoint

At block $b$, choose site $x_b$ and size $r_b$ before seeing the block. Simulate conditionally independent replications. Keep all observations for the mean and exceedance event. For variance use only the **within-block** SSE $T_b$ with $k_b=r_b-1$. A singleton pays for no contrast. For $r_b=2$, $T_b=(Y_{b1}-Y_{b2})^2/2$. Conditional on the past, $E T_b=k_b v(x_b)$ for finite variance and $T_b/v(x_b)\sim\chi^2_{k_b}$ for Gaussian draws with positive variance. Common scenarios across algorithms are fine. A shared scenario within the pair changes the estimand.

For $\eta=\log v$ fit a common criterion on these blocks

$$
 \ell(\eta)=\tfrac12\sum_b [k_b\eta(x_b)+T_b e^{-\eta(x_b)}]+\mathcal R(\eta).
$$

The data term is the Gaussian contrast negative log likelihood up to constants. For arbitrary noise of finite positive variance its conditional expected derivative vanishes at the true log variance. Its convexity makes small fits easy. Conditional unbiasedness of the score does not make the fitted nonlinear estimator unbiased. Retain exact zeros in $T_b$. A genuinely deterministic output is a separate zero-noise case.

## The three parameterizations

**A / primary reference.** For a leaf $C$, let $k_C=\sum_{b:x_b\in C}k_b$ and $T_C=\sum_{b:x_b\in C}T_b$. Use

$$
 \tilde v_C=\frac{T_C+\kappa m_C}{k_C+\kappa},\qquad
 \mathcal R_C=\tfrac\kappa2(\eta_C+m_C e^{-\eta_C}).
$$

For fixed $m_C>0$ this also equals the posterior mean under a contrast-only inverse-gamma prior with shape $1+\kappa/2$ and scale $\kappa m_C/2$, density proportional to $v^{-a-1}e^{-b/v}$. For the practical fit take a fixed weak pseudo-count, e.g. $\kappa=2$, and a pooled root scale from initial contrasts, or an explicitly regularized parent. If derived from the data, call it shrinkage. Do not multiply a parent posterior by the same evidence again. Empty leaves back off and get no precision credit.

**B / smooth challenger.** Replace leaf indicators by a small fixed feature map on selected axes, including linear terms and a low-rank Matérn approximation, with a penalized intercept and ridge penalty on the remainder. Use damped Newton iterations. This is a finite-rank GP mode, with optional Laplace covariance. The pure exponential synthetic fields strongly favor its linear component. A coherent full latent GP with joint covariance likelihood is a useful larger comparator. Laplace, quadrature and empirical hyperparameters remain approximations.

**C / conditional challenger.** Fit $\eta(x)=a_{C(x)}+b^\top[\psi(x)-\bar\psi_{C(x)}]$ in one objective, with A's penalty and B's ridge. Center at the contrast-weighted cell mean feature. Drop singular columns. This makes the fitted residual mean zero in each supported cell. A sequential fit that treats the same-data cell estimate as a known prior understates uncertainty. Compare C to **both** parents before accepting the extra degrees of freedom.

# 3. Finding the variance-only directions

## Use the full likelihood for ranking, once

Let $K$ include a proper prior on the mean coefficients, $C=K+\mathrm{diag}(d_i)$, $P=C^{-1}$, $a=P(\bar y-m)$ and $S_i$ be the **all-site** SSE. For conditionally independent Gaussian replications the compressed negative log likelihood, up to constants independent of the model parameters, is

$$
 \tfrac12\{\log|C|+(\bar y-m)^\top P(\bar y-m)+
       \textstyle\sum_i[(n_i-1)\log v_i+S_i/v_i]\}.
$$

This follows by separating orthogonal within-site contrasts and the sample mean, with a count-dependent Jacobian. With ignorable predictable sampling the likelihood kernel of the observed path still factors this way. Conditioning on the final design as if externally fixed is a different operation. A flat trend requires the restricted projector and determinant adjustment for REML. A REML difference across changing fixed-effect spaces is not a Bayes factor.

The exact fixed-model LODO residual and total predictive variance are $a_i/P_{ii}$ and $1/P_{ii}$. Subtract $d_i$ for latent variance. Differentiating the log likelihood in $\log v_i$ gives the score and fixed-design expected information

$$
 s_i=\tfrac12[S_i/v_i-(n_i-1)+d_i(a_i^2-P_{ii})],\quad
 I=\tfrac12\{\mathrm{diag}(n_i-1)+D(P\circ P)D\},\quad D=\mathrm{diag}(d_i).
$$

The final score term is $d_i P_{ii}[(a_i/\sqrt{P_{ii}})^2-1]/2$. The likelihood supplies the attenuation and cross-site information. Adding separate LODO pseudo-observations duplicates evidence. The all-site score nominates directions only. The contrast fit in Section 2 is a separate estimator.

## One search statistic and one safeguard

Construct a fixed union of scaled box linear/quadratic columns, ordered cosine modes and fixed split indicators. Standardize with respect to a declared reference design. Deduplicate equivalent columns. Keep mean and noise maps separate for each output. For candidate $h$ remove the current nuisance span $Z$ using $h_\perp=h-Z(Z^\top I Z)^\dagger Z^\top I h$. Rank nondegenerate candidates by

$$
   (h_\perp^\top s)^2/(h_\perp^\top I h_\perp).
$$

Include the intercept in $Z$. If estimating other covariance parameters, use the full score-information nuisance projection for a formal score test. Here the statistic only proposes an axis or cut. Revisit excluded axes at fixed epochs. A common four-to-six-dimensional union is unjustified. Keep raw moves available in every search. A direction may drive variance alone. A useful deployment test varies that coordinate with the mean-active context held fixed.

**No guarantee of recovery from marginal scores.** A binary XOR variance surface is invisible in every one-dimensional population split under balanced independent inputs. To claim recovery require a nonzero conditional score gap, sampled overlap, concentration after multiplicity and a detectable split at every required node. Otherwise report observed discovery and retain a full-space sampling path.


# 4. Split evidence and a realistic power calculation

## The benchmark is more informative than its description

The constraint log-variance coefficients read directly from the synthetic definitions are as follows. Indices are zero-based. Each standard-deviation exponent is doubled.

- **HD-Sparse-20.** The additional axes $(5,6)$ have coefficients $(2.6,-1.8)$. Axes $(0,1)$ also enter the variance. Mean tails start at 7.
- **HD-Sparse-50.** The additional axes $(6,7)$ have coefficients $(2.7,-1.9)$. Axes $(0,2)$ also enter the variance. The main mean coordinates span 0 through 5 and the weak tail starts at 8.
- **HD-Nonlin-20.** The additional axes $(5,6)$ have coefficients $(2.7,-1.9)$. The kink and sinusoid are in the constraint **mean**. Its variance is log-linear. This case primarily tests resistance to spurious heteroscedasticity from poor mean fitting.

Use these facts in the evaluator only. With six independent Gaussian degrees of freedom per side, two ideal matched endpoints and variance ratio $R$, a two-sided level $a$ comparison has power

$$
 \Pr(F_{6,6}>c_a/R)+\Pr(F_{6,6}<1/(c_aR)),\qquad c_a=F^{-1}_{6,6}(1-a/2).
$$

For $R=e^{1.9}$ power is 0.565 at 5% for one nominated comparison and 0.063 at $0.05/50$. For $R=e^{2.7}$ it is 0.861 and 0.263. These are fixed-design illustrations, not power predictions for an adaptive tree. Mixed contexts further complicate detection. Measure sign and held-out decision response after forcing matched variance-only changes. Report rank even on runs that never split.

## A defensible opening rule

For a cheap operational rule rank cuts by the reduction in contrast loss with $\min(k_L,k_R)\ge6$ and at least two distinct sites per side. Use a finite, priced dictionary of cut locations. Require positive forward improvement against the unsplit forecast on fresh blocks before deploying a split. For instance, freeze the two fits at nomination and compare cumulative $\ell_{\rm root}-\ell_{\rm split}$ on the next predeclared panel with support on both sides. Rebuild at scheduled epochs only. This rule is a predictive screen. It can be underpowered and has no level guarantee.

For a **Gaussian null guarantee**, replace that gate with the following test. After nomination, start fresh. Let $Q$ be a proper joint predictive density of future independent Gaussian contrasts, for example separate inverse-gamma mixtures on each side. For observed prefix $z_{1:l}$ let $E_l=Q(z_{1:l})/\sup_{v>0}L_v(z_{1:l})$ under the constant-variance null. Under the true $v_0$, $E_l\le Q/L_{v_0}$, a nonnegative mean-one likelihood-ratio martingale. Ville's inequality gives crossing probability at most $\delta_j$ at $1/\delta_j$. Allow predictable designs and spend $\sum_j\delta_j\le\delta$ across tests. Account for all outputs. An integrated likelihood is not BIC. Neither a BIC cutoff nor an estimated smooth amplitude ensures zero false fits. For a common null guarantee use the same gate for B against a proper smooth alternative as well. For non-Gaussian data use valid moment bounds or call the split exploratory.

# 5. The physical constraint and the report score

Keep four quantities distinct. Write $\theta(x)=\Pr(G>\tau\mid x)$, $F(x)={\bf1}_{\theta(x)\le\alpha}$, $p(x)=\Pr(F=1\mid\mathcal D)$ under a declared model, and $\beta=0.25$ for the failed-area exchange rate. A posterior predictive exceedance is $E(\theta\mid\mathcal D)$. These objects answer different questions. For example a posterior concentrated at $\theta=.04$ gives $p=1$. Equal mass at .01 and .07 gives the same predictive exceedance but $p=.5$, reversing the DP admission decision.

## Gaussian working model

Given variance $v$, let the conditional latent mean be $N(m(v),s^2(v))$ and $z=\Phi^{-1}(1-\alpha)$. Use

$$
 \bar\theta_G=E_v\bar\Phi\!\left(\frac{\tau-m(v)}{\sqrt{v+s^2(v)}}\right),
 \qquad p_G=E_v\Phi\!\left(\frac{\tau-m(v)-z\sqrt v}{s(v)}\right).
$$

At zero $s$ use the inclusive feasibility indicator. A Student predictive distribution is exact when $\mu\mid v\sim N(m,v/k)$ and $v\sim IG(a,b)$, giving $t_{2a}$ with scale $\sqrt{(b/a)(1+1/k)}$. An additive independent GP variance $s^2$ does not scale with $v$. Even under conjugacy the predictive tail is not $p_G$. A cheap modular approximation freezes $m,s$ and integrates the fitted scale distribution using its own quadrature, with a high-order comparison. Five Hermite nodes are a numerical choice for a Gaussian log scale. They do not integrate an inverse-gamma law directly.

## Operational working model

Make an exceedance expert estimate $\theta$ **at the design**, not the unconditional frequency over a heterogeneous leaf. One lean choice is ridge logistic regression of $B={\bf1}_{G>\tau}$ on an intercept and the pre-observation standardized margin $(\tau-\hat\mu_3)/\hat\sigma_3$, with the same fixed low-dimensional covariates for all routes. Freeze each training row before the block, use a proper prior to handle separation and evaluate the current feature at prediction. A Gaussian coefficient approximation yields $p_T=\Phi((\operatorname{logit}\alpha-m_{\rm logit})/s_{\rm logit})$. Propagate feature uncertainty by joint scenarios or mark it as omitted. Never enter $B$ as independent evidence in a second likelihood for the same $G$.

For expert forecasts of **single-call** exceedance, start at equal weights, predict before seeing the response and update by its Bernoulli likelihood. Then $L_{\rm mix}=-\log[(e^{-L_G}+e^{-L_T})/2]\le\min L_j+\log2$. Score forecasts must be positive or handled with a common declared convention. A weighted $p_G,p_T$ is a working score. The log bound does not guarantee zero Gaussian bias, conditional calibration, or a posterior martingale. Track boundary loss and false admission separately. For all routes add the direct site guard in Section 11.

**Scale check.** At a single prespecified site with zero observed exceedances the one-sided 95% binomial upper bound is $1-.05^{1/n}$. It first falls to 5% at 59 calls. Adaptive selection and simultaneous verification require additional control. A few repeats are refinement. They do not independently certify a 5% constraint.


# 6. A finite-horizon coverage allocation bound

## The failure of separate scores

In general $E[\Delta H\,{\bf1}_F]$ differs from $E[\Delta H]\Pr(F)$. Even the joint expectation misses displaced reports, boundary learning elsewhere, the charge on false coverage and the cost of future visits. Giving each opening the full remaining horizon cannot allocate that horizon jointly. The required verification effort is random and unbounded near equality under a strict confidence rule. A favorable-looking front can be obsolete tomorrow. Adding site and cell value of information can pay twice for one signal.

## A bound with one budget and one terminal loss

Freeze a finite two-dimensional planning slate $D$, fixed rectangles $R_i$ of area $A_i$, the full strict-antichain family and a coherent joint distribution of feasibility labels $F_i$. Write $H_F(D)$ for feasible union area. The chosen plan $n$ is open loop conditional on current history. It pays for actions $a$ of cost $c_a$, with $\sum c_an_a\le H$ remaining calls. $O(n)$ is the already paid archive plus sites opened at least once, restricted to $D$. Let $p'_i$ be exact posterior feasibility after the plan. Choose $\hat S$ by the archived DP on $O(n)$ at $p'$.

**Proposition.** Under those assumptions the expected loss obeys

$$
 E[H_F(D)-U_{\rm cov}(\hat S,F)]\ \le\
 D_{\rm miss}(n)+\frac1\beta\sum_{i\in O(n)} A_i E[p'_i(1-p'_i)],
 \qquad D_{\rm miss}=E[H_F(D)-H_F(O(n))].
$$

**Proof.** Conditional on future data, success at any covered target is at least the maximum feasibility marginal there. Thus expected realized utility of the selected report is at least $W^*_{O(n)}(p')$. At binary $F$, $W^*_{O(n)}(F)=H_F(O(n))$, since the feasible nondominated subset preserves the union. For any fixed family closed under deletion, optimize positive-part densities and delete ineligible members. Changing $p'$ to $F$ increases the optimum by at most $\beta^{-1}\sum A_i(F_i-p'_i)_+$, by evaluating the maximizer at $F$ and bounding the change of the maximum pointwise. The conditional expectation of $(F_i-p'_i)_+$ equals $p'_i(1-p'_i)$. Add the missed union and average. No site independence is used. The first term counts an uncovered target once. The second is a deliberately conservative sum that can overprice highly overlapping uncertain sites.

**Exact discovery term.** For target $u$ and a draw of $F$, let $J(u,F)$ be all feasible covering sites. If it is nonempty and no member is paid, charge $(1-\sum_{i\in J} b_i(n))_+$, where $b_i$ counts planned opening-capable blocks at $i$. Otherwise charge zero. Integrating over $u$ and averaging over $F$ gives exactly $D_{\rm miss}$ for integer plans and a convex extension for fractional plans. Use shared draws and target cells on a small slate. A cheaper upper bound is $\sum_{i\ {\rm new}} A_i p_i(1-b_i)_+$. It loses the overlap correction.

# 6A. Compute the bound and audit its scope

## Why this leads to a convex planning problem

Suppose the latent physical margins are $g_i=h_i^\top w+d_i^0$, feasible if $g_i\le0$. In a frozen linear Gaussian experiment $w$ has positive definite precision $\Lambda$, and independent action blocks add deterministic information $I_a\succeq0$. Define

$$
 v_i(n)=h_i^\top(\Lambda+\textstyle\sum_a n_a I_a)^{-1}h_i,\quad
 z_i=-E[g_i]/\sqrt{v_i(0)},\qquad \rho_i=1-v_i(n)/v_i(0).
$$

For $v_i(0)>0$, conditionally independent posterior copies of $g_i$ have unconditional correlation $\rho_i$. Hence

$$
 E[p'_i(1-p'_i)]=\Phi(z_i)-\Phi_2(z_i,z_i;\rho_i)
 \le \frac{e^{-z_i^2/2}}{2\pi}\arccos\rho_i
 \le \frac{e^{-z_i^2/2}}4\sqrt{v_i(n)/v_i(0)} .
$$

Integrate the derivative of the bivariate normal CDF from $\rho_i$ to 1. Its exponential factor is $\exp[-z_i^2/(1+\rho)]\le e^{-z_i^2/2}$. For the last inequality use $\arccos(1-r)=2\arcsin\sqrt{r/2}$ and the chord on $[0,1/\sqrt2]$. A known margin contributes zero.

Extend the risk sum to **all** of $D$ to remove the opening indicator. Minimize

$$
 J(n)=D_{\rm miss}(n)+\frac1{4\beta}\sum_{i\in D}
       A_i e^{-z_i^2/2}\sqrt{v_i(n)/v_i(0)}
$$

under the single budget. Convexity follows from $\sqrt{h^\top M^{-1}h}=\sup_{u\ne0}|h^\top u|/\sqrt{u^\top M u}$. The budget multiplier is the common price of one call. A shared precision update affects all rows by one matrix inverse. There is no extra bonus for belonging to a boundary cell.

## A lean implementation

On a small slate, greedily add the affordable block giving the largest reduction per call, starting from mandatory draws. Compare to a retained feasible plan on the same slate. For separable decreasing convex costs and unit counts the exchange argument gives exact integer optimality by sorting diminishing benefits. With shared information or unequal costs, report $g^\top n-\min_{y\in\mathcal B}g^\top y$ for a subgradient $g$ and the relaxed budget set $\mathcal B$. Convexity bounds excess over the relaxed optimum by this gap. For an empirical objective this certifies the empirical problem only.

Execute one funded opening first if any, otherwise the highest-value funded repeat. Break ties deterministically. Replan after the block. A planned pair is indivisible. The proposition concerns executing the stated open-loop plan. Replanning and updating the slate do not inherit it automatically. Section 7 gives a continuation safeguard.

# 7. A second architecture and the model gap

## Equal-budget continuation comparison

Take a small menu of **executable** first actions. Include the current action of an incumbent policy $\pi_0$ defined on every reachable state. For example use the actual matched FixedStage schedule, with a specified tie rule and insufficient-budget fallback. Compare opening a discovery candidate, taking a singleton repeat, and buying a fresh variance pair. Each action is followed by $\pi_0$ through the remaining horizon. Let $V_H^0(s)$ denote expected terminal utility of the incumbent, with $V_0^0$ the same report rule for everyone. Score

$$
 Q_H^0(s,a)=E_s[V_{H-c_a}^0(S')],\qquad
 a^*=\arg\max_{a:\ c_a\le H}Q_H^0(s,a).
$$

A one-step deviation plus a fixed continuation avoids branching over future choices. It is a rollout form of approximate KG when the terminal payoff is the optimized value of the report under the stated belief. Use realized $U_{\rm cov}$ in coherent latent scenarios for a utility comparison. Optimizing expected terminal $W^*$ alone guarantees only that surrogate objective.

**Proof and limits.** Since the incumbent action is in the menu, its exact $Q$ equals $V_H^0$. At each deviation the expected next incumbent value is at least the current one. Tower iteration proves weak expected improvement in the common generative model. Uniform conditional error $\varepsilon_j$ in all menu values costs at most $2\varepsilon_j$ per decision in the telescoping bound. Alternatively deviate only if a simultaneous lower bound exceeds the incumbent upper bound. For bounded returns of range $R$, $K$ fixed actions and $L$ independent scenario paths per action, a conditional Hoeffding radius is $R\sqrt{\log(2K/\delta_j)/(2L)}$. Common draws across actions are allowed. Spend across epochs. For a high-probability confidence event, bound the probability of a bad comparison separately or include expected failure costs $R\sum_j\delta_j$. Do not condition the whole future trajectory on future confidence events.

Retaining just an open-loop suffix gives the same comparison to that plan, not to an adaptive FixedStage policy. Under simulator mismatch add a bound on the conditional action-value error or restrict the claim to the model. Moving geometry can be included in a coherent rollout simulator. It cannot be justified by applying a fixed-geometry martingale theorem.

## Which to build

Use Section 6A for all routes and Section 7A for an integrated KG comparison if retaining that label. For a Gaussian margin $g=\mu_3+z\sigma_3-\tau$ the tangent in $(\mu_3,\log v)$ is $(1,z\sigma_3/2)$. An $r$-call Gaussian block gives local expected mean information $r/v$ and contrast log-scale information $(r-1)/2$ before applying feature loadings. Log chi-square noise and nonlinear margins make this a local approximation. For an event model use one Bernoulli information update, or average model-specific losses. Do not add the information of $G$ and its own indicator. Compare the local ranking with coupled updates of objectives and feasibility on saved dev states. A moving, refitted solver has no general dominance theorem.


# 7A. How to keep a genuine KG comparison lean

## A two-call test with an explicit approximation error

If the KG identity is essential, retain a fixed continuation $b$ for the next $H-2$ calls from the Section 6A plan. Compare the following two-call prefixes on the same compact slate. Buy a fresh pair, open two different sites, or open one and repeat another once. At $H=1$ use a single feasible call. Keep continuation sites and costs executable for every prefix, treating a later visit to an already opened site as a repeat. Reoptimize the report after conditioning on the joint observations. Use the same low-dimensional normal factors or independent scenario batches for every prefix. The score is

$$
  \mathrm{KG}_{H,b}(a)=E_t[W^*_{t+H}\mid a,b]-W^*_t .
$$

The subtraction is common. A fair comparison includes the original prefix. In the linear Gaussian approximation draw the future posterior means directly. If $w$ has current covariance $\Sigma$ and the plan ends at covariance $\Sigma_a$, then the future posterior mean has conditional distribution $N(E_t w,\Sigma-\Sigma_a)$ by Gaussian conditioning. This integrates all $H$ calls without building a tree or drawing $H$ synthetic responses per scenario. Forecast $p'_i$ from the conditional Gaussian margin and $\Sigma_a$. Draw objective factors jointly if moving geometry is part of the chosen surrogate.

**Implementation choice.** Start with the Section 6A allocation and compare just its funded first block and the best opposite-type block on a saved-state audit. For a solver advertised as KG, deploy the integrated comparison at prespecified epochs, with identical rules for all routes and a costed fallback to the incumbent when the numerical comparison is unresolved. Charge the runtime to the solver. An audit alone does not turn an allocation bound into KG.

## A measurable audit of planning error

Let $J_a$ be the exact conditional expected utility of a given plan in a declared reference experiment. Let $\tilde J_a$ be its fast approximant. If $|J_a-\tilde J_a|\le e$ over the finite menu, maximizing $\tilde J$ loses at most $2e$ to the best member, by adding and subtracting the two estimates. The guarantee is within the slate. State how $e$ was assessed.

A practical same-state test computes the difference between coupled and restricted **realized** returns on held-out scenarios, bounded in $[-cA/\beta,A]$ for a box of area $A$. A simultaneous mean-difference radius is $(2A/\beta)\sqrt{\log(2K/\delta)/(2L)}$ for $K$ plans and $L$ independent paired draws. Use a separate evaluation batch if plans were proposed from scenarios. A very wide radius means inconclusive evidence. Randomized quasi-Monte Carlo nodes within one scramble are not independent replicates. For unknown simulator mismatch the bound only describes the reference experiment. Report deterministic slate misses, posterior-model drift and statistical integration error separately.

A practical falsifier is a persistent reversal of the opening-versus-pair ranking under full joint reoptimization. The local Gaussian approximation may fail hardest at the very clamping or queueing regime the paper claims to solve.


# 8. Discovery is a separate mathematical problem

## A deterministic test on Het-RZDT2

In the frozen code the normalized decision coordinates are $u_j=x_j/100$, $j=0,\ldots,4$. The objective means are $u_0$ and $g-u_0^2/g$ with $g=1+(9/4)\sum_{j>0}u_j$. Decreasing every nuisance coordinate to zero improves the second objective and weakly improves feasibility. At this edge the chance margin is

$$
 -(u_0-.5)^2+.04+\Phi^{-1}(.95)\, .015\, e^{2(1-u_0)} .
$$

Checking 101 grid levels gives two feasible Pareto components, $x_0=0,\ldots,4$ and $78,\ldots,100$. The raw oracle area at reference $(1.2,1.5)$ is 0.974393. The best left-only and right-only HV ratios are 0.617687 and 0.598521. The two extreme endpoints alone give **0.821024**. Thus the reported 0.8313 mean cannot diagnose universal literal loss of one island. Nor does finding both ends solve the coverage problem.

The exact Pareto edge occupies $28/101^5=2.66\times10^{-9}$ of the box. Including all feasible off-front designs, counting the $(x_0,x_2)$ combinations gives left mass $84/10201$ and right mass $2104/10201$. Even 30 independent uniform calls have only about 22% probability of a left-feasible point. A pool of proposals and paid visits have different laws.

## Search rule without island labels

On a generic box, include extreme levels, faces, space-filling points and low-dimensional moves around the current trade-offs. Use a single randomized scalarization direction on the objective simplex or a cycling grid of directions. Generate candidates by a cheap coordinate sweep for a lower confidence scalarization, including raw endpoint moves and projected ordered moves. Keep a second list of straddling neighbors, changing variance-only axes as well as mean axes. Deduplicate integers after rounding. Use fixed positive mass for independent full-box sampling. No access to component cuts, objective formulas, true active axes or hidden ordering.

Periodically **pay** for discovery independently of the acquisition. A concrete schedule is a fresh pair at calendar thresholds $j^2$ after initialization, using a fixed half uniform-box and half structural discovery mixture. Spend a due block before optional actions and reserve its two calls in all plans. Crossed thresholds queue once. Skip only an incomplete last block. For general lattices use a sampler with positive mass at every admissible design. A uniform sampler on a rounded projection can miss entire fibers.

**Discovery bound.** For deterministic lower bounds $\pi_{bj}$ on conditional probability of visiting target region $j$ at the $b$th funded block given no previous hit, its miss probability is at most $\prod_b(1-\pi_{bj})\le e^{-\sum_b\pi_{bj}}$ by induction. Union bound over components. For adaptive random probabilities a deterministic cumulative lower bound or a separate martingale argument is required. For a singleton on a $10^{60}$ box the guarantee is practically empty. A useful short-budget claim requires positive **basin** mass and a bound on the quality reached inside it. Across $N$-specific runs choose optional site streams as prefixes from a common iid stream per site, and mandatory pair streams separately from independent iid pairs. Each component then obeys a prefix strong law even when horizons change the actions.

# 9. Theorem 1 — mean estimation after compression

## Statement

Fix a reference probability measure $Q$ on the lattice. For computational work a fixed quadrature distribution is acceptable if called the reference. For basis matrix $B$ with full $Q$-rank, identify the projection coefficient $(B^\top QB)^{-1} B^\top Q f$. Conditioning a residual Gaussian vector with covariance $K$ on $B^\top Q\zeta=0$ gives

$$
 K^\perp=K-KQB(B^\top QKQB)^\dagger B^\top QK .
$$

Use the equivalent cross-kernel formula on quadrature nodes. The covariance is positive semidefinite and $B^\top Q\zeta=0$ almost surely under this prior. This is a population decomposition. It gives neither unbiased ridge coefficients nor a well-conditioned adaptive design. Continuous Legendre polynomials need discrete recentering, and DCT orthogonality across coordinates is distinct from orthogonality under a distribution of profiles. Whiten or reduce the reference Gram matrix first.

For a countable family of fixed total kernels $j$ with mass $\rho_j>0$, $\sum\rho_j\le1$, use feature $\varphi_j$ including the trend. Assume for each claimed model

$$
 f(x)=\langle w_j,\varphi_j(x)\rangle+r_j(x),\quad
 \|w_j\|\le B_j,\qquad \|r_j\|_\infty\le b_j .
$$

For predictable sites and conditionally centered $R$-sub-Gaussian noise, set $V=\lambda I+\sum_{s\le t}\varphi_s\varphi_s^\top$, $d_j(x)=\|\varphi_j(x)\|_{V^{-1}}$, with $\lambda>0$. Let $\check f_j$ be the ridge predictor using all calls. With probability at least $1-\delta$, for all such $j,t,x$,

$$
 |f(x)-\check f_j(x)|\le b_j+d_j(x)
 \left[\sqrt{\lambda} B_j+R\sqrt{\log\det(I+K_{j,t}/\lambda)+2\log(1/(\delta\rho_j))}
 +b_j\sqrt t\right].
$$

## Proof and implementation conditions

Apply the Gaussian-mixture self-normalized martingale inequality to the feature-noise sum, union over models and use Cauchy–Schwarz. The regularization residual gives $\sqrt\lambda B_j$. The feature operator whitened by $V^{-1/2}$ is a contraction, so the misspecification vector contributes at most $b_j\sqrt t$. Add the test residual. On a finite lattice the span is finite, even if enormous.

For a retrospectively weighted EB predictor $\hat f$, add the observed $|\hat f-\check f_j|$ to the bound or prove an analogous result for predictable whitening. Refitting continuous ARD parameters needs more than substituting them in a fixed-kernel formula. The log determinant reflects trend rank and residual complexity. It need not be small. Orthogonality is optional for prediction and cannot prove compression is accurate.

**Cost.** Section 3's aggregation is algebraically exact under its Gaussian assumptions. A dense factorization and general inverse diagonal cost $O(m^3)$ using standard arithmetic. With precision cached, extracting all LODO quantities costs at most $O(m^2)$. Refitting after each deletion is different. No exact Gaussian sufficient-statistic claim applies to arbitrary tails or correlated replications.

# 10. Theorem 2 — adaptive variance concentration

## Simultaneous statement

Use predictable fresh blocks as in Section 2. Predeclare a countable family of possible cells with masses $\pi_C>0$, $\sum_C\pi_C\le1$, including all axes, transforms, split paths and cut locations that may be reused on past data. For a newly learned arbitrary map, freeze it and start a fresh epoch with separate error spending. Assume conditionally independent Gaussian noises with $0\le v(x)\le V$. Set $k=k_C>0$, $L=\log(\pi^2 k^2/(3\delta\pi_C))$. With probability at least $1-\delta$ simultaneously for all times, admissible cells and $x\in C$,

$$
 |\tilde v_C-v(x)|\le
 \frac{k\,\mathrm{osc}_C(v)+2V(\sqrt{kL}+L)+\kappa |m_C-v(x)|}{k+\kappa}.
$$

Here $\mathrm{osc}_C(v)=\sup_{u,w\in C}|v(u)-v(w)|$. A bounded, data-dependent shrinkage center is allowed because its error is explicit. For a Lipschitz approximation $v=f\circ\Pi+r$ the oscillation is at most $\mathrm{Lip}(f)\operatorname{diam}(\Pi C)+2\|r\|_\infty$. For a jump crossing a cell, keep the jump. Small width on the wrong coordinates proves nothing.

## Proof

Conditional log mgfs of $\pm(T_b-k_bv_b)$ are at most $k_b\lambda^2V^2/(1-2\lambda V)$ for $0<\lambda<1/(2V)$. Multiply the exponential supermartingale increments only on visits to a fixed cell. Stop at the first cumulative degree count $k$ if reached. Chernoff optimization gives the stated two-sided radius with error $2e^{-L}$. A count reached after a jump is handled at its actual value. Sum over $k,C$ and apply the triangle inequality. Split $\delta$ again across outputs. Neither the selected leaf count nor treating stopped sample variances as chi-square yields this proof.

**Non-Gaussian extension.** For independent pairs $D=(Y-Y')^2/2$ with outputs in a known range of length $M$, replace the numerator deviation by $(M^2/2)\sqrt{kL/2}$. If only $E[D^2\mid\mathrm{past}]\le B$ is known, for each target count $k$ form the mean of the first $k$ pair contrasts clipped above at $u=\sqrt{Bk/L}$. Its deviation from the average conditional variance is at most $\sqrt{2BL/k}+2uL/(3k)+B/u$ by bounded-increment Bernstein and truncation bias. Use the same count union. This is an alternate robust estimator. It requires a valid moment envelope. Shifted exponential squared contrasts do not have a positive mgf.

**Consistency.** Uniform convergence requires vanishing maximum oscillation, $\max_C L_C/k_C\to0$ and vanishing relative shrinkage over every required cell, including previously empty cells. A single simultaneous event for arbitrary $\delta$ yields almost-sure convergence if these conditions hold almost surely. A greedy split need not satisfy them. A fixed-depth tree cannot generally do so. The honest fallback appears next.


# 10A. What can be guaranteed for all three routes

## A vanishing guard that can actually be implemented

For a finite lattice give each distinct site an index $j$ at first arrival before its first outcome. Give it mass $6/(\pi^2 j^2)$ or use fixed site masses. After entry, the future stream at that design has the simulator law. Simultaneous prefix bounds for each stream remain valid under selection and revisiting. Use budgets summing to $\delta$ across all claimed events.

**When valid radii exist**, intersect simultaneous site and cell intervals for $v(x)$ and project the working A, B or C estimate onto the result. Include the known oscillation allowance for borrowed intervals. Do not include an interval borrowed on the strength of a fitted smoothness coefficient alone. On the coverage event the projected error is bounded by both the raw error and the interval diameter. An unobserved, unsupported site has a trivial interval. Log and diagnose empty intersections and use the site fallback. This proves a common property of the protected estimators. It does not prove consistency of an unrestricted Laplace GP.

**When only finite moments are credible**, a simpler asymptotic guard is sufficient. At a site with $k$ fresh pair contrasts $D_b$ use

$$
 \hat v(x)=\frac{k\,\bar D_x+\kappa_s v_{\rm shared}(x)}{k+\kappa_s}.
$$

The corresponding mean guard blends the sample mean with a bounded working predictor using $n$ and $\kappa_s$. A fixed finite $\kappa_s>0$ is enough, e.g. 16 for the pilot. Bound the **working** outputs on a declared finite scale or use a clip growing slower than $k$ or $n$ respectively. At $k=0$ return the working estimate. At supported sites use a weighted sum of valid error bounds, or the observed discrepancy from the direct estimate plus a valid radius. Finite moments alone do not supply a numerical radius. For the site variance blend use the nested stream of mandatory pairs for the almost-sure proof. The strong law applies on divergence. Double use in this blend precludes an exact posterior claim. To use all fresh blocks in that proof, also verify a strong law for the pooled stream across horizons.

## The rate that is actually available

In a regular $r$-dimensional support with balanced cells, Lipschitz field, correct coordinates, $K$ **pure-error degrees of freedom**, and log complexity $L$, optimize the bound

$$
 L_v h + O\!\left(\sqrt{L/(Kh^r)}+L/(Kh^r)\right).
$$

Up to constants this gives $h\asymp(L/K)^{1/(r+2)}$ and $M\asymp(K/L)^{r/(r+2)}$. This is a bias–variance balance. It is not a minimax lower bound, a rate for a discontinuous field, or a theorem with $K=N$. With only order $\sqrt N$ mandatory degrees of freedom the exponent in $N$ can halve. Finite lattices eventually saturate. The score-optimal tree may never refine a low-probability cell.

**Identification limit.** Two simulators equal on every visited design can assign different variances or entirely different tails to an unvisited fiber. Without a structural assumption, even infinite replication elsewhere cannot distinguish them. Report support, unobserved cells, effective rank, compression residuals and boundary errors separately.

# 11. Theorem 3 — feasibility and the selector

## A classification theorem with the right units

Let $g(x)=\mu_3(x)+z\sigma_3(x)-\tau$ under Gaussian noise. Suppose simultaneous mean and variance errors are bounded by $e_\mu,e_v$. Then

$$
 |\hat g-g|\le e_\mu+|z|\sqrt{e_v}.
$$

When both standard deviations exceed $s_0>0$, replace the last term by $|z|e_v/(2s_0)$. These follow by taking the difference of square roots. Outside this band the plug-in sign is correct. A posterior threshold $p\ge c$ introduces an additional offset. For a normal margin belief of mean $\hat g$ and standard deviation $s_g$, the admission rule is $\hat g+\Phi^{-1}(c)s_g\le0$. Include that offset. For more general beliefs require explicit tail control of the margin posterior. Neither the variance bound nor predictive log loss supplies it.

For a known non-Gaussian location-scale family replace $z$ by the physical quantile, adding the scale-weighted quantile error if estimated. At 95% the shifted exponential uses $1.995732$, versus $1.644854$ for a Gaussian of the same mean and variance. Equal moments can imply opposite decisions. At atoms use the strict exceedance event, with equality at the physical threshold allowed.

## Distribution-free site guard

For site $j$ at its $n$th observation let $\hat\theta_{jn}$ be the observed exceedance frequency. For site mass $w_j$ and a separate error allocation $\delta_B$, put

$$
 b_{jn}=\sqrt{\log(\pi^2n^2/(3\delta_B w_j))/(2n)}.
$$

Hoeffding and a prefix union imply simultaneous coverage of all site rates under the sampled law. Set the working score to 1 if $\hat\theta+b\le\alpha$, to 0 if $\hat\theta-b>\alpha$, and otherwise keep the working score. An unresolved admission is model-based. Use a tighter Bernoulli confidence sequence if needed. This override breaks posterior coherence. Report the number of unresolved admissions. For an OOS law with known uniform shift $d_\theta$, widen by $d_\theta$. Without it no OOS guarantee follows.

## Which result is inherited

For $\beta=.25$, $c=1-\beta$, the realized score is $U=(H_+-cH)/\beta$. For fixed feasible-event marginals and fixed geometry the worst-case score integrates the maximum covering density $(p_i-c)/\beta$ over the union. A common uniform random variable with nested successes attains this lower envelope simultaneously. Deleting negative densities permits a positive-part representation of the **optimum**. It is convex with change bounded by $\beta^{-1}\sum A_i|\Delta p_i|$. Jensen gives nonnegative information value only under a martingale update on fixed geometry and a fixed underlying report family. The archive already proves these results.

**Repository constraint.** The DP requires strict trade-offs, coordinates below $(1,1)$ and $p_i\ge.75$. It applies no lower clipping. A dominated safer point can replace its dominator. They cannot coexist. The archived moving-geometry example has expected value change $-0.06$ for arbitrarily small perturbations. This alone rules out the proposed blanket nonnegative KG claim.

# 12. Theorem 4 — finite-budget frontier error

## A deterministic inequality for the actual DP

Let $D$ be all distinct paid designs, $F$ the true feasible subset of the full lattice and $H^*=H(F)$. Scale objectives and the reference consistently. Suppose true and estimated rectangles are in a fixed box of widths $L_1,L_2$, with area $A$, and the maximum coordinate error over $D$ after any tie processing is $e$. Empty rectangles contribute zero. Let $S$ be an eligible strict-antichain report within $\xi$ of the optimum at the estimated geometry on $D$. Charge any archive truncation in $\xi$. For $0\le\eta\le\beta$ define

$$
 C=\{i\in D\cap F:p_i\ge1-\eta\},\quad
 B=\{i\in D\setminus F:p_i\ge c\}.
$$

Writing $\widehat H$ for area on estimated coordinates, the following holds pathwise

$$
\begin{aligned}
 H^*-H(S\cap F)\ \le\ &
  \underbrace{H^*-H(D\cap F)}_{\text{unvisited feasible coverage}}
  +\underbrace{H(D\cap F)-H(C)}_{\text{low-confidence feasible coverage}}\\
 &+2(L_1+L_2)e+\eta A/\beta+\widehat H(B)+\xi .
\end{aligned}
$$

**Proof.** An estimated nondominated representative subset of $C$ with positive rectangles preserves its estimated union and forms a legal witness with density at least $1-\eta/\beta$. Thus $W(S;p)\ge(1-\eta/\beta)\widehat H(C)-\xi$. Conversely $W(S;p)\le\widehat H(S\cap F)+\widehat H(B)$ by eligibility and density at most one. For any fixed subset, changing every corner by at most $e$ changes its union area by at most $(L_1+L_2)e$. Sandwich the increasing union between translations and bound the horizontal and vertical losses by strips, or shift one axis at a time. Substitute twice. This argument never requires continuity of the optimized antichain across moving coordinates.

The incidence of $B$ and loss from $C$ localize to unresolved boundary sites under the Section 11 guard with $\eta=0$ on its good event. A sharper version replaces $\widehat H(B)$ with $\widehat H(S\cap B)$ in the proof. The mean error uses Section 9 with compression and refit costs. Given $S\ne\varnothing$, CVR equals $|S\cap B|/|S|$. An arbitrarily small failed area may represent many sites. No uniform small-CVR result follows solely from an area inequality.

**What is and is not priced.** The exact area-unit utility shortfall is

$$
 H^*-U(S,F)=[H^*-H(S\cap F)]+\frac c\beta[H(S)-H(S\cap F)].
$$

The discovery term can be bounded by Section 8 under basin assumptions. If regions $j$ correspond to true front vectors and any hit gives a feasible vector within $a$ in both coordinates, a hit in every region implies discovery loss at most $(L_1+L_2)a$. No arbitrary shrinking “allocation gap” is assumed. Section 6 controls a different, conditional expectation on a planning slate.

# 12A. From area to GD, IGD and almost-sure recovery

## A finite-set conversion and a counterexample

Use distinct feasible Pareto objective vectors $P$, each strictly inside the reference corner $r$. For each $z\in P$ define

$$
 d_z=\min\left\{\min_j(r_j-z_j),\
   \min_{y\in\mu(F),\,y\ne z}\max_j(y_j-z_j)\right\}>0 .
$$

Use $+\infty$ for an empty inner minimum. The half-open squares $z+[0,d_z)^2$ are disjoint up to null sets. Only vector $z$ among feasible vectors covers targets in its square. If $\Delta_H=H^*-H(S\cap F)$ and $M$ denotes omitted vectors, then $\sum_{z\in M}d_z^2\le\Delta_H$. For nonempty feasible output and mean nearest-neighbor Euclidean IGD, with objective diameter $D_f$,

$$
 \mathrm{IGD}\le D_f \min\{1,\Delta_H/(|P|\min_z d_z^2)\}.
$$

The constant can be poor. The bound concerns the exact finite front in the same coordinates. Fixed approximate reference sets and OOS plug-in evaluations have separate errors.

GD does not follow. With feasible vectors $(0,0),(0,1/2)$, estimated vectors $(\epsilon,0),(0,1/2)$ can both be selected. Feasible HV is exact while GD of the two returned designs is $1/4$. Pruning by true dominance inside an evaluator would hide this. For the reported-design metric, if all true Pareto vectors are included and the estimated order preserves dominance and ties, no dominated output can coexist with its Pareto dominator. Otherwise the finite bound $D_f$ times the fraction of returned feasible designs lacking a correctly ordered, returned Pareto dominator (excluding true Pareto points) applies. Empty outputs require a declared convention.

## Almost-sure theorem for the guarded policy

Fix a finite, nonempty-feasible lattice and a single stationary simulation law, independent site streams with finite second moments, no site exactly at the chance threshold, and no report cap. Assume all Pareto vectors lie strictly inside $r$. Couple budget-specific runs through common site streams and the **same** divergent sequence of mandatory full-support pair draws. Every site count and fresh-pair count then diverge almost surely, even under unconnected horizon-specific optional choices. An independent triangular array needs a summable probability argument for almost-sure recovery.

Use the bounded blends of Section 10A, the Section 11 guard, and the full DP with $\xi_N\to0$. For ties sort each estimated coordinate separately, merge adjacent gaps at most $\tau_N$ and use common cluster representatives. For example $\tau_N=c_0(\min_{i\in D} n_i)^{-1/4}$ with fixed $c_0>0$ works with finite variance and a bounded blend by the iid iterated-logarithm rate. Eventually every site has appeared, true equalities coalesce, and unequal levels separate. The guard eventually gives binary truth by the strong law. Section 12 then gives vanishing loss, so eventually every Pareto vector appears by the square bound. Strict trade-offs exclude extras. HV tends to $H^*$, GD, IGD and CVR to zero almost surely.

Equality requires separate handling. An indifference slack such as admitting when $\hat\theta\le\alpha+n^{-1/4}$ after a declared switch gives eventual inclusive classification, with a finite-sample relaxation. Keep the separation assumption in the default version.


# 13. Separation and the hostile-referee test

## What the adjacent papers already own

**Source-scored structural initial designs.** The supplied 30-page paper studies one objective and an ordered policy profile. Its abstract and pp. 2, 6 and 10 describe ranking a 64-profile library from two source tasks with three replications per profile, 384 source calls. Ten target points are selected before target outcomes, with a replaceable search backend and fresh verifier. On p. 25 the authors explicitly say that factor-HVD improved variance diagnostics without improving decision or verification outcomes. They refer to EC.3. The supplement itself is absent from the attachment, so this review verifies the main paper's statement only.

Here the target task supplies every training outcome. No library rankings, source tasks, front-end transfer guarantee or independent deployment certificate are required. Ordered cosine features and the physical chance constraint remain shared ingredients. Using the same transform is insufficient for novelty. Keep initial designs common across SCAP arms and include the order-permuted control. Make the negative HVD finding the motivation for measuring decision changes.

**Option 1 at bdf8ebb.** The archived paper already owns the multiplicity identity, characterization, sharp marginal envelope, fixed-geometry convexity and martingale argument, truncation analysis, strict-antichain DP and archived comparisons, including a coupled one-step decision audit. It expressly limits its evidence to offline states and reports. Removing the old score is necessary hygiene. Repackaging its selection theorem as Theorem 3 would duplicate the substantive contribution.

The distinct candidate contribution is the sequential experiment that identifies useful variance directions, prices shared information and closes the loop from paid blocks to recommendation errors. Section 6 gives a candidate allocation theorem. Section 12 connects visited-set loss to the deployed selector at estimated coordinates. Attribute reused work transparently according to its release status. Keep the unpublished precursor as internal context. Resolve attribution of any substantive intellectual contributions before submission.

## What would change my decision

**The primary threat is failure of causal attribution.** If a solver with the identical search and report rule but no cross-design variance updates performs just as well, the central claim fails even after an external win. A global improvement in log-variance RMSE alone would repeat the sibling's negative result.

Use three independent contrasts. First, on identical pre-block states predict how the pair changes other sites' $p_i$, admissions and coverage. Compare full propagation with blocking only the new cross-site noise update while retaining mean conditioning and local evidence. Second, score forecasts on future outcomes or evaluator-only truth that was not used to nominate the block. Third, run the matched policies in closed loop on coupled simulation streams. A static replay cannot recover the counterfactual future search path.

**Prior art.** Exact replicate compression, orthogonal GPs, heteroscedastic exploration and replication, stochastic-kriging multiobjective search with extra allocation, and hypervolume KG all have precedents. The 2019 replication-or-exploration paper targets global emulation. Do not characterize all GP-based comparators as inherently homoscedastic. The relevant question is whether the matched sequential test shows a benefit specific to a physical chance boundary under a coverage objective.

# 14. Stage 1 implementation contract

**Proposed lean variant.** The following choices are design defaults for falsification. None was estimated from new runs. They deliberately replace full continuous ARD optimization, repeated REML-Laplace fits and exact nested rollout. Freeze them or record amendments before the first dev job. Maintain the frozen directories read-only.

## Core budget of about 880 lines

1. **Mean and proposal model, about 230 lines.** Aggregate counts, means, all-site SSE, exceedances and separate precommitted block SSE. Use a fixed small mean dictionary with intercept, discrete box and cosine features. Use a proper trend prior and a fixed projected residual kernel or its declared finite-rank approximation under a frozen reference design. Use a small fixed kernel menu, periodic factor rebuilds and intervening low-rank updates. Score LODO with cached precision. Handle deterministic channels separately. On ED the first output is deterministic staffing cost. Use its observed value at visited sites, a mean surrogate elsewhere and numerical jitter only for solves.
2. **Variance and event model, about 255 lines.** Maintain the contrast likelihood and one active list per output, e.g. four noise axes plus a single proposed replacement. Use grid quartiles and a median cut, depth at most two in A and C. Require six actual contrast degrees and two sites per side, then forward evidence. For B and C include linear features and at most 12 fixed smooth features. Fit the event expert and contrast parameters at block epochs, with warm starts. Keep the Section 10A site blend and Section 11 guard. Set the same floors in dimensionless units for all stochastic channels.
3. **Acquisition and report, about 260 lines.** Generate 1,536 cheap candidates split evenly between global and neighborhood proposals. Screen by scalarized objective improvement and boundary uncertainty. Reserve a quota for structural discovery independent of $p$. On a small slate of up to 16 openings and 16 paid candidates, apply Section 6A. Include important substitutes using deletion losses or aggregate coverage. A variance pair can be at an existing or new site. At termination run the unmodified DP on the full paid archive, with tie processing and eligibility. Store per-call report inputs for exact replay.
4. **Runner, about 135 lines.** One shared action/cost ledger, paired randomness, seed allowlist, frozen imports, error receipts and a separate evaluator. A planner with pending pair commitment may update per-call diagnostic reports but cannot change the second action. Count candidate generation, factor updates, scoring, reporting and logging in wall time. Count post-run OOS simulation separately.

## Default operating schedule

Initialize with six dispersed triplicates and 12 other distinct singleton sites, 30 calls total. Use the square-index discovery schedule starting at $j=6$ and the same mandatory pairs across all comparable arms. Refresh screening every 16 paid calls at the next block boundary. A provisional split is compared to its frozen parent on the next 16 contrast degrees, requiring support on both sides. Revert to the parent on failure or inadequate evidence. This is the predictive version of Section 4. Record the fraction of budgets that never have enough evidence. At 300 the mandatory schedule alone gives 12 initial plus 12 later contrast degrees. If nomination occurs after initialization, the 16-degree forward screen needs at least four additional degrees. Log this bottleneck. Keep full rollout outside the core. If retaining KG, budget Section 7A inside the acquisition module. If the 950-line cap or time limit fails, reduce approximation complexity or stop. Do not conceal logic in the runner.

# 15. Stage 1 tests that must precede the lease

## Statistical and numerical checks

- **Full and aggregated likelihoods.** Compare values including the count constant, gradients, predictions, total versus latent LODO variance, and brute-force whole-site deletion at fixed parameters. Test one replicate, unequal counts, collinear columns and exact zeros. Check the cell and log-scale derivatives by finite differences. Require relative or scaled absolute tolerances fixed before execution, e.g. $10^{-8}$ for well-conditioned double precision fixtures.
- **Bias and support.** Recover Section 1's two constants. Show that an adaptively revisited singleton supplies zero fresh degrees, a committed pair one and a triplicate two. Repeat the same examples with heterogeneity, a null variance and a deliberately misspecified mean. Include an XOR or an unsampled fiber as an expected failure of naive screening. An empty or low-support cell must never receive fictitious precision.
- **Tail semantics.** Check the conjugate special case against the Student law. Compare the additive-variance mixture to independent numerical integration, including a threshold atom, skewed noise and equal-moment opposite feasibility. Verify the prequential identity by direct product in log space, the site guard at equality and vanishing variance, and no same-response leakage. ED uses $\log(\mathrm{p90}+0.05)$ with threshold $\log(0.75+0.05)$. Microgrid's 3.10 MW droop onset is distinct from the 3.65 MW event.
- **Selector.** Enumerate all subsets of tiny archives, verify strict antichains, ties, $p=c$, empty and negative-coordinate cases, all deletions and dominant replacements. For points $(0,0),(.5,.5)$ and $p=(.8,1)$ the legal optimum is .25. Unrestricted joint coverage is .40. Verify $U_{\rm excl}-U_{\rm cov}=3B_{\ge2}$ on realized reports.
- **Policy.** Test a one-call horizon, one last affordable pair, singleton versus pair and two sites sharing the same variance cell. Verify Section 6 by exact label enumeration or quadrature on tiny coherent examples. Check the bivariate expression at correlations 0 and 1. Compare the relaxed bound, feasible rounded cost, and exact best integer plan for tiny horizons. Include an incumbent-continuation case and a moving-geometry counterexample. No silent negative-gain clipping or frozen-competitor guarantee.

## Execution checks

Require `pytest -W error`, no unresolved critical audit finding, bitwise reproducible action receipts in the locked environment, and exact $N$ charged calls. Verify unchanged hashes of frozen modules. Test a **synthetic fixture** at $N=800$ locally with single-threaded numerical libraries, including a high-eligibility archive. Log p50 and worst wall times, factor rebuilds, peak memory, selector size, retries and numerical fallbacks. Require the declared local limit below 200 seconds with all mandatory solver work included. Check a solver-only bill and an end-to-end bill separately. Never infer whole-run feasibility from one 300-site DP timing.

**Stop before compute** if any run can access oracle coordinates, reference fronts, OOS arrays, seed-dependent model rules or simulator distribution labels via the solver API. Run the dev harness with an explicit 100–104 allowlist and reject everything else before any data lookup. Keep the policy blind to all evaluator-only trajectories.


# 16. Stage 2 — make the dev pilot falsifiable

## Lock the comparison before scheduling

The Section 2.2 display lists **16** distinct problem-budget cells despite the 17-cell heading. The Stage 2 panel has 18. Section 2.2 has stricter aspirations than Section 6 in some cells. Preserve Section 6 as the hard go/no-go contract and tabulate Section 2.2 separately. Audit primary receipts before relying on any historical number. Archived development utilities include the exclusive score. Historical $U$ cannot be compared to new $U_{\rm cov}$ without rescoring the same reports. Option 1 Section 6 explicitly documents the mismatch.

Run ED, Microgrid, Het-RZDT2, HD-Nonlin-20, HD-Skewed-20 and Homo-Null-20 at 300, 500 and 800 calls on each of 100–104. With A/B/C plus five ablations this is **720 runs** and **384,000** optimizer calls. Six complete comparator arms add 540 runs and 288,000 calls if no usable receipts exist. The full total would be 1,260 runs and 672,000 calls before any incremental controls or evaluation. These counts assume one shared set of five ablations for the provisional winner.

Use the first round of three routes to select a provisional winner by **one** preregistered rule. Then run the five ablations of that implementation with the same 90 cells each. If the winner fails, do not substitute a runner-up without declaring another development round and running its matched controls. Reuse a historical receipt only when budget, complete report, seed, evaluation scenarios, conventions and code match. Missing trajectories cannot be reconstructed from endpoints. For a horizon policy, 300 and 500 are separate runs, never prefixes of 800.

## Mechanism checks that the six cases omit

Run a cheap, common **diagnostic** track on Sparse-20 and Sparse-50 and the ordered/permuted spectral pair, limited to the same five seeds. Use fixed paid prefixes shared across estimators for an inference comparison, then finalist-only 300-call runs if executing a closed-loop check. That optional extra panel costs 20 full runs or 6,000 calls, excluding separately generated prefixes. Without it, defer the generalization claims to Stage 3. Do not quietly count the extra cases in the six-case primary gate.

- Lock the number of inspected ranks, cut grid and time points. Record top-four recall of both extra axes, their signs on matched contrasts, and the regret of a feasible choice made after varying one estimated variance coordinate. In a fixed mean context, changing a variance-only axis should move the chance assessment in the right direction without shifting the true objectives.
- Compare the mean-screen-only subset against the dual screen on identical prefixes. On the nonlinear case record spurious attribution to the mean kink. On the null record split frequency, amplitude, prediction loss and downstream HV. On the permuted case a large DCT preference without independent benefit is a failure of model selection.
- Record the count and mass of affected **other** designs for each pair. Keep a counterfactual local-only update with identical mean conditioning. Compare held-out Brier loss for feasibility labels and prequential log loss for single draws separately. If the update changes no useful other-site decision, flag the central mechanism as unsupported regardless of final rank.

# 17. The comparisons that could kill the paper

## Decompose the two observed failures

**Het-RZDT2.** Log first proposal, first inclusion on the planning slate, first actual paid point, first feasible point, first near-front point and terminal retained feasible coverage separately by component. Report within-component IGD, largest uncovered front segment and the fraction of calls spent repeating each component. Measure distance to the exact component in normalized objective units. Predefine the tolerance, e.g. 0.02, and present the continuous distances too. An island label belongs in the evaluator only. An opening that never reaches the shortlist is a different failure from an opening killed by the selector.

**ED and Microgrid.** Log when a repeat is purchased, future report membership, resulting change in other sites' scores, changes in feasible area and CVR, and the amount and timing of information purchased. “Later dropped” is not automatically “wasted”. Compare the same pair with its cross-site variance effect disabled. Test the action ranking using saved states with a small coupled continuation including all competitors. Avoid interpreting one selected extreme state as a population result.

## Required arms and two focused diagnostics

- **Hom** shares the global noise scale. Keep the same proposal, physical event and selection machinery. Define how the common asymptotic site safeguard operates in the ablation.
- **Raw-NoComp** removes the active-map restriction. Keep search effort and smoothing capacity matched and log effective rank. Keep the raw competitor computationally viable.
- **ZeroRep** spends each call at a new design. Specify a legal common-prior or marginal-likelihood fallback. It cannot inherit replication consistency. Also compare on a shared initial prefix with no subsequent optional repeats to distinguish initialization from sequential value.
- **FixedStage** keeps matched initial support and the same information and terminal machinery, but reserves a prespecified final fraction, e.g. 10%, for discretionary repeat calls, in addition to common mandatory pairs. Preserve an exact historical FixedStage comparator if making claims about it. A fixed discretionary budget with two different timings isolates deferral.
- **Tan-ObjOnly-KG** changes only the acquisition to the declared objective-only criterion. Maintain common feasibility reporting and global support. Describe it publicly as an objective-only ablation.
- **No cross-site variance update** is the decisive additional control. At minimum replay every nominated pair on identical prefixes. A focused closed-loop arm on ED, Microgrid and HD-Nonlin at 300 and 800 costs 30 runs or 16,500 calls. Keep local changes and the common mean update, freeze off-site variance propagation from discretionary pairs, and maintain a separate frozen copy for subsequent model refits.
- **Oracle noise on saved synthetic states** distinguishes estimation from allocation failure. It is evaluator-only and never eligible to win. Rescore identical reports under both utilities. Also apply the same DP to matched stored archives when predictions exist. This separates policy effects from a terminal-rule change.

**Stop condition.** No published claim of a cross-site mechanism if the shared update does not beat its matched control on the declared decision endpoint, even if it improves log-variance loss. No claim that deferral solved inversion if the time-matched control does as well with less machinery. Simplify and retest on dev only.

# 18. Gates, evaluation and launch decision

## Freeze the decision rule

Use paired seed results, unconditional means, medians, every paired difference, failure and abstention rates. As a proposed deterministic rule, filter on the pre-ablation parts of G1–G4 as in Section 18A, select the survivor with the highest mean within-cell rank score on realized $U_{\rm cov}$ across the 18 cells (best gets the largest score, ties average), break ties by fewer fitted components then time, and apply G5 to that finalist. If none qualifies, stop. Keep the full five-metric dominance matrix. This selection rule is a recommendation, not a retrospective reading of the blueprint.

- **G1.** At 800 require ED mean HV at least 0.62 and CVR at most 0.12, Microgrid HV at least 0.017 and CVR at most 0.10. Require positive Microgrid $U_{\rm cov}$ at 300. In those operational comparisons require improvement over the five external adapters and no loss against SHetKG and FixedStage using the preregistered comparison vector.
- **G2.** Het-RZDT2 mean HV ratios at least .94 and .97 at 300 and 800 respectively. Require CVR at most .02 and both feasible components in all five terminal reports at those budgets. Also report 500.
- **G3.** First or tied on HV, GD and IGD on the four specified cases, at each budget if using the strict interpretation. **G4.** On Homo-Null require $HV\ge .995\,HV_{\rm Hom}$ and higher rescored $U_{\rm cov}$ than BoTorch. A performance tie alone does not establish no overfitting.
- **G5.** Predefine the cell set, metric directions and practical tie margins before spending. For literal dominance use zero margins except numerical tolerance, orient all five metrics consistently, and declare a loss on any required component a gate failure. Also record a stricter scientific check requiring positive evidence for each retained mechanism on its prespecified diagnostic. An unresolved difference is not equivalence.

## Evaluation integrity

Score the complete returned set for CVR with empty coded 1 as in Option 1. Freeze how feasible filtering, dominance pruning, distances and empty sets are handled. The low-level GD/IGD functions return infinity for empty fronts. Do not drop empty runs. Distinguish raw operational area, normalized score area and synthetic HV ratios. Treat the spectral reference as approximate. Use fixed evaluator-only reference fronts rather than rebuilding them from the competing arms without disclosure.

At 1,000 independent OOS draws a true violation rate .055 passes the plug-in cutoff of at most 50 violations about 27.0% of the time. Report uncertainty near the cutoff and preserve scenario pairing. The Microgrid training and OOS pools are disjoint. A simulator-law theorem is not a theorem for the OOS pool. Repeated dev evaluation can tune to this pool even with sealed solver seeds.

**Launch only after Stage 1 passes.** Run through the specified Slurm lease only. Five pairs give a minimum exact two-sided signed-rank $p$ of .0625 without ties. Treat this as model selection. Lock the later comparison family, paired estimator, tie handling and Holm plan before any unsealing. Require Stage 3 full-suite evidence, solver and configuration hashes, proof review and both sign-offs. There is no authorization here to open 300–319.


# 18A. A minimal preregistration sheet

**Status.** Proposed operational definitions for underspecified comparisons. The thresholds here are prospective design judgments. They can be amended before the development code and run matrix are frozen.

## Pass, fail or inconclusive

1. **Dominance.** Compare the seed means of $(HV,-GD,-IGD,-CVR,U_{\rm cov})$. Use componentwise noninferiority with at least one strict improvement for “beat”, and componentwise noninferiority for “match”. Use $10^{-10}$ in normalized units solely to handle floating-point ties. Freeze units separately for physical metrics. Count empty reports and infinities explicitly. A pair of infinite distances is an unresolved comparison, never a success.
2. **Sequence.** Use G1 numeric and external/SHetKG conditions, G2, G3 against available methods, and G4 against BoTorch to shortlist. Select by the rank rule in Section 18. Then repeat all gates including the selected route's matched FixedStage and Hom and the other three ablations. G5 uses all 18 cells. Failure means hold the flagship claim. A useful narrower result can still be described as such.
3. **Mechanism.** For the focused propagation control, form within-seed differences in $U_{\rm cov}$ against local-only under common evaluation, averaging the two budgets within each operational problem. Require a positive mean and at least four of five positive seed differences **on each** operational problem for a positive pilot signal. Also require held-out other-site boundary Brier improvement on the prespecified synthetic panel. If gains occur only through the report postprocessor, or only in global variance prediction, do not attribute them to shared information. This extra test is a screen, not a significance result.
4. **Inversion.** Log the total repeat budget and timing. Compare a matched fixed quota with early versus deferred repeats using that quota. Report dominance against actual FixedStage separately. The mechanism remains unproven if the favorable contrast disappears after matching the quota. If A and C never split and B collapses to a constant, stop route selection and report lack of information.
5. **Sensitivity.** Display the five leave-one-seed-out rankings. A switch of winner is instability, not additional independent evidence. Never tune a new rank aggregator after seeing the panel. These gates are deliberately demanding. Five seed pairs cannot establish equality.

## Minimal receipts

Persist a run key with solver, baseline, benchmark, configuration and environment hashes, budget, seed and RNG-stream identifiers. Each paid call records site, block commitment, cost, proposal source, chosen action, prior scores, slate size, actual observation, all fitted-model versions, exact paid archive membership and pending commitments. Preserve enough state to derive the five per-iteration metrics offline without online access to the reference or OOS data. Audit incomplete states and driver failures separately from abstention. A missing report is not an empty report.

Cache operational OOS evaluations by design and scenario-bank identifier after the run. Never feed them back. Report distinct evaluation calls and CPU time even when shared across trajectories. An unchanged comparator without reconstructible interim reports can support a matched endpoint comparison only. If the trajectory contract is mandatory, mark the missing path as a pre-launch blocker or supply a verified read-only reporting wrapper.


# Evidence and reading guide

## Primary materials checked

The [pinned repository](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5532159579cff1ff73c2c520fb8cdcd63212b073) and [archive](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/bdf8ebb99fe496948df3b8d53d1c4f6e96956a36) are the scope of the code and manuscript checks. The history attachment supplies the negative results. It is not a run ledger. The blueprint, Section 2.2, is a target sheet until independently rescored.

- [Synthetic definitions](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/benchmarks/synthetic_suite.py) lines 86–93, 104–210, 265–315, 337–398 and 421–431. See [metric routines](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/phase0_tan_errata/problems.py) lines 169–205.
- [Emergency department](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/engineering_cases/ed_staffing_24.py) lines 120–184 and [Microgrid](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py) lines 130–169 and 201–246. The latter uses a disjoint pool of 183 calendar days with additional stochasticity. A set of 1,000 scenarios is not 1,000 distinct calendar days.
- [Coverage implementation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py) lines 64–118 and 186–236. [Baseline adapters](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5532159579cff1ff73c2c520fb8cdcd63212b073/s_hetmoo_2026/baselines/sota_baselines.py) lines 1–52 explicitly qualify how published methods are adapted.
- Archived [formulation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/bdf8ebb99fe496948df3b8d53d1c4f6e96956a36/s_hetmoo_2026/paper/or_option1_structural_20261228/sections/sec3_formulation.tex), [fixed-geometry theorem and counterexample](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/bdf8ebb99fe496948df3b8d53d1c4f6e96956a36/s_hetmoo_2026/paper/or_option1_structural_20261228/sections/sec5_remedy_dp.tex), and [offline studies](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/bdf8ebb99fe496948df3b8d53d1c4f6e96956a36/s_hetmoo_2026/paper/or_option1_structural_20261228/sections/sec6_experiments.tex), especially lines 12–14, 33–38, 85–97 and 153–155 of the last source.
- Supplied sibling, *Source-Scored Structural Initial Designs for Chance-Constrained Optimization of Ordered Policy Profiles*, pp. 1–2, 6, 10 and 25. The supplied history ends at Phase IV. I used the blueprint and archived paper for later phases.

## Selected public precedents

1. Binois, Gramacy and Ludkovski. [Practical heteroskedastic Gaussian process modeling for large simulation experiments](https://arxiv.org/abs/1611.05902). Exact compression through replication and latent noise modeling.
2. Binois, Huang, Gramacy and Ludkovski. [Replication or exploration? Sequential design for stochastic simulation experiments](https://arxiv.org/abs/1710.03206). Lookahead design for global surrogate prediction.
3. Plumlee and Joseph. [Orthogonal Gaussian process models](https://www3.stat.sinica.edu.tw/sstest/j28n2/j28n23/j28n23.html). Orthogonality with respect to the mean space.
4. Chowdhury and Gopalan. [On kernelized multi-armed bandits](https://proceedings.mlr.press/v70/chowdhury17a.html). Self-normalization under adaptive queries.
5. Howard, Ramdas, McAuliffe and Sekhon. [Time-uniform, nonparametric, nonasymptotic confidence sequences](https://arxiv.org/abs/1810.08240). Time-uniform concentration and exponential supermartingales.
6. Rojas Gonzalez, Jalali and Van Nieuwenhuyse. [A multiobjective stochastic simulation optimization algorithm](https://doi.org/10.1016/j.ejor.2019.12.014). Stochastic kriging and allocation to competing designs.
7. Daulton, Balandat and Bakshy. [Hypervolume knowledge gradient](https://proceedings.mlr.press/v202/daulton23a.html). Lookahead value of information for a finite Pareto recommendation.

These references identify relevant precedents without claiming an exhaustive priority search. The finite-slate allocation inequality and the frontier decomposition in this review are derivations for the proposed design. They have not been formally verified or tested in the solver.

