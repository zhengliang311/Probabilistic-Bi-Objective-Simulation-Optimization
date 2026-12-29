# SCAP-HetKG | Stage-2A forensic review and R2 verification protocol

**Decision for 29 December 2026 — hold Stage-2B.** Proceed to local R2 qualification. Run the immediate comparison on A and C only after the local checks below pass. A is the operational incumbent. C is the structural challenger. Do not choose by problem or budget. Keep B historical. The horizon patch is a competing design to be tested on common frozen states before the pilot, outside the live comparison. Both patches target the same R1 source and are mutually exclusive.

## Evidence boundary

I compared the supplied modules and dossier with [the pinned commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b). They match. The change from the audited build added the dossier, report, summary and certificate. The [batch summary](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b/workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/stage2a_results/stage2a_summary.json) reproduces the cell means of utility, both HV columns and CVR from 300 dev rows. The merge certificate reports 60 good shards and no errors. I have not reconstructed those receipts or replayed the uncommitted trajectory probes. The four forensic traces, latent ratios and sample-specific probabilities are dossier evidence. The three mechanisms are plausible contributors. The word "all" in the attribution is unsupported.

The reported A time of 47.30 seconds per run is supported by the summary. A 10–30× comparison needs matched machine, thread count, cost boundary, evaluator inclusion and baseline timing records. Treat the 16 checked algebra statements and passing Stage-1 suite as evidence for R1. The proposed changes have separate local checks. No benchmark simulation or cluster job was run, no remote edits were made, and no confirmation data were accessed.

## 1. Which results survive cross-examination?

| Claim | Check | Consequence |
|---|---|---|
| A won 6/17 | Numerically correct by mean utility. Microgrid-300 has zero mean report size, zero HV, zero utility and CVR 1 on every seed. The strongest baseline was negative. | A wins 5/17 under a positive-service rule. Record abstention separately from a nonempty, infeasible report. |
| A won ED-500 by +.2366 | .23657 is the utility level. The best frozen level was .22871. | The gain is .00786. Retain HV and downside checks. |
| A solved Microgrid | Positive HV on 0/5, 3/5, 2/5 at 300, 500, 800. Both positive-HV 800 runs have nonzero CVR. | The 500 highlights describe conditional success. They do not establish a reliable admission procedure. |
| C collapsed on ED-300 | C wins utility on three of five paired seeds. On 103, C has HV 0, CVR 1 and utility −.782108 versus A +.204801. Deleting the pair for sensitivity alone leaves means .19892 versus .11930. C also loses ED-500 on four of five. | Keep 103. Audit the failed area, with separate accounting for cross-site variance, mean, tail score and selected geometry. |
| C solved Spectral via smoothing | C beats A in utility on 8/10 paired cases. Seed 101 explains 94.3% of the 300 HV-ratio gain. Over the other four, mean HV ratios are .87287 and .86079. Seed 103 supplies about 78% of the 500 HV-ratio gain. | Failure avoidance is an important hypothesis. A causal estimate of residual smoothing requires common histories. |
| C is the overall winner | C−A is +.000987 overall, −.040952 on operations. Paired wins, losses and ties are 51, 41 and 8. Omitting each seed in turn changes the leading route among A, B and C. | No stable superiority ranking. The five seed IDs are blocks. The 100 pairs are descriptive and correlated. |

For ED use reference area $1.55(1.50)=2.325$. Write $h=HV_{\rm feasible}/2.325$, $b=H(S)-h$ in normalized space. Coverage gives $U=h-3b$ exactly. ED-300 yields $(h,b)=(.19572,.01977)$ for A and $(.15914,.05214)$ for C. Of the .13368 deficit, .03658 comes from less feasible area and .09710 from increased failed-only area, about 73%. Seed 103 alone has failed-only area .26070. A count-based CVR can conceal this severity. One should repeat this decomposition for every cell and compare normalized utility separately from physical HV.

### 1.1 Execution starvation

In [the planner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b/s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py#L104-L200), an opening anywhere in the funded plan displaces a paid first action. That rule would be much less problematic under commitment to the whole plan. Replanning restores the delaying condition after each block. I withdraw the earlier unconditional fresh-first recommendation.

The reported 94/94 counts are conditional on four selected traces and a pre-comparison event. They do not measure the fraction of all executed actions displaced. Record the unrestricted best gain, funded first action, selected challenger, comparison gain and executed action. Split counts of actions, simulator calls, unique sites, pairs and reported sites. The six initial triplicates imply an archive-wide maximum count of at least three in standard runs. The Microgrid maximum of two needs its subset identified. The A null mean CVRs are .08, .19, .08. Rising CVR with budget is not a general pattern.

At $\beta=.25$, $c=.75$, the risk factor $1/(4\beta)=1$ is already present. Discovery charges each uncovered target once per scenario. Its initial decrement belongs to an opening. The uncertainty bound sums over every slate site including overlapping rectangles and irrelevant candidates. It is a loose upper bound, so its discrete ordering can be poor. For one eligible rectangle the expected density is $4p-3$, only .12 at .78. Repricing risk by an additional factor of three has no derivation. R1 compares a pair against two singles, potentially from the same payment class. A previously paid challenger can also disappear when the first 16 entries all come from the existing report. Existing A mean report sizes include 21 at Nonlin-500 and 22.6 at Spectral-500.

For a single rectangle of unit area, let $z=\Phi^{-1}(p)$ and let $\rho$ be the fraction of latent variance explained by an action. The future probability in the frozen Gaussian experiment is
$$
p'(Z)=\Phi((z+\sqrt{\rho}Z)/\sqrt{1-\rho}),\qquad
I(p,\rho,d)=E[(4p'(Z)-3)_+]-d(4p-3)_+ ,
$$
where $d=1$ for a paid action. At $\rho=.5$ numerical integration gives .322405 for revisiting .78, .125000 for opening .50 and $2.81\,10^{-8}$ for opening .0008. These are isolated fixtures. Summing these values over overlapping rectangles would break the coverage objective.

### 1.2 Variance contamination and an approximation lower bound

Let $u=T/K$ be the leaf contrast average, $R$ the pooled root, $v_x$ the physical variance at a site. Before clipping and local blending,
$$
\tilde v_x/v_x=\frac{K}{K+2}\frac u{v_x}+\frac{2}{K+2}\frac R{v_x}.
$$
A root-only A fit has $u=R$. Changing the shrinkage center to a local mean in that case does nothing. At $K=6,u=v_x$, an 85-fold result requires $R/v_x=337$. At each checkpoint log $K,T,R,u/v_x,R/v_x$ and the final site blend $(T_i+16\tilde v_x)/(K_i+16)$, with truth confined to post-run evaluation. A large pooled-to-leaf term and within-leaf aliasing require different remedies. Route C has a further residual term. The 22.9-nat gap is cumulative predictive exceedance log loss on the presented trace. It measures neither a physical likelihood ratio for variances nor a causal effect on design classification.

**A lower bound specific to this implementation.** The [Nonlin generator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b/s_hetmoo_2026/benchmarks/synthetic_suite.py#L183-L211) has
$$
\log v_3=\text{constant}+2.5u_0+.9u_1+2.7u_5-1.9u_6
$$
on the 11-level grid. The initial log range is 8. Follow a child with the larger coordinate span at each of the two allowed splits. A first cut on an axis leaves span at least .5. Cutting that axis again loses at most .3 more on this grid. Distinct cuts lose at most $.5(2.7+2.5)=2.6$, repeated cuts at most $.8(2.7)=2.16$. Thus some leaf has log range at least 5.4. Every shared constant has worst multiplicative error at least $\exp(5.4/2)=14.88$ there, even with infinite data. The unused coordinates give many copies of the extrema. This bound concerns the whole lattice and the shared fit. It implies no particular median, frontier loss or impossibility for the local blend. It justifies a matched smooth challenger. Do not feed the benchmark coefficients or support into the optimizer.

**Fourth defect.** The current forward screen counts 16 new contrast degrees globally, potentially very few within the nominated node. Any positive directional gain can trigger an irreversible split. A accepts 2.2, 5.8, 8.0 splits out of nine possible on the known constant-variance Gaussian null. That is 80 accepted splits across 15 runs. C accepts 87. A good median variance ratio does not validate split selection. The smooth nomination rule can also retain the first three incumbent axes indefinitely. Record axis tenure before considering any further change.

### 1.3 Two different tail problems

R1 plans with $g=\mu+z_{1-\alpha}\sigma-\tau$. Its probability depends on both mean and log-variance uncertainty, so a standardized physical margin of 2 does not imply 98% confidence. The tail expert uses a predictive margin with denominator $\sqrt{v+s^2}$, clipped at six, and then uses primarily coefficient uncertainty to classify designs. At slope −.4 and intercept greater than −.5444, even the best clipped predictor exceeds $\operatorname{logit}(.05)=-2.9444$. Its design probability cannot reach .5, let alone .75. This arithmetic is conditional on that intercept. The actual intercept, covariance, expert weight and guard state must be logged.

Even a coherent belief $p=.0008$ has $P(p'\ge .75)\le .0008/.75$ by iterated expectations and Markov's inequality. Across 32 draws a union bound gives at most .0342 probability of even one such crossing for that site. Probability matching alone can lock both options into abstention. The current guard half-width at arrival index one and 800 visits is .1062, above .05. The guard cannot positively certify any site here. The admission score is model-based.

[Microgrid](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L221-L247) trains on 183 days and evaluates on a disjoint 183-day pool. The 43 sites are estimated feasible under the reported OOS probe. The runner ordinarily evaluates only the union of checkpoint reports. Preserve a separate receipt for that all-visited probe. At a .05 event rate and 1,000 independent conditional draws the binomial standard error is about .0069. Show sensitivity near the cutoff and retain the original labels for the primary score. Neither more replications nor a tail calibration theorem identifies a distribution shift without assumptions.

### 1.4 Mean calibration

Keep the kernel menu fixed for this experiment. At refresh the scale is the larger of the empirical dispersion of site averages and the noise-based floor. Inflating noise can change both signal scale and nugget. For centered $y$ and $C(a)=aK+D$ with fixed heteroscedastic $D$ and $P=C^{-1}$,
$$
2\ell'(a)=\operatorname{tr}(PK)-y^\top PKP y.
$$
The usual scalar closed form requires a common covariance scale. A numerical one-dimensional profile is possible, with no general guarantee of a unique interior optimum. The reported mean is $\bar m=(n\bar Y+16m_{\rm GP})/(n+16)$ while its quoted uncertainty remains the GP's. Relative to the fixed GP posterior, squared risk around that center is $s_{\rm GP}^2+(\bar m-m_{\rm GP})^2$. This is a risk diagnostic. Adding it to the covariance matrix by fiat has no posterior justification. If held-forward errors remain excessive after noise correction, compare the existing scale to a one-dimensional profile on the same histories before adding any kernels.

## 2. Two R2 designs with a common inference layer

The shared changes make the comparison interpretable. Neither design branches on a benchmark, budget cell, seed, estimated ground truth or reference front. All features come from the allowed problem interface and observed histories.

### 2.1 Bounded local influence with two pseudo-degrees

Use $R=\max(10^{-12},T_{\rm all}/K_{\rm all})$ where supported, otherwise the existing unit prior. For $K>0$ let $u_+=\max(T/K,10^{-12})$ and
$$
m=\frac{2Ru_+}{R+u_+},\qquad \tilde v=\frac{T+2m}{K+2}.
$$
Use $m=R$ for an empty cell. Compute this center at proposal and fitting time for each parent and child. It minimizes the sum of the two divergences $\mathrm{KL}(N(0,m)\Vert N(0,a))$ for $a=u_+,R$, by differentiating in $\log m$. It is an empirical center. It does not supply two independent observations. For $u\ge10^{-12}$,
$$
\left|\tilde v/u-1\right|\le2/(K+2).
$$
At $K=6,u=10^{-4},R=.05$, R1 gives .012575 and the replacement gives about .00012490. The factor relative to $u$ falls from 125.75 to 1.249. This bound is deterministic for the direct center effect. It gives no protection against an already polluted $u$ or a zero-contrast plateau. Log the floor-hit rate. A global geometric mean also permits arbitrarily large ratios and taking logs of individual contrasts introduces its own zero and small-degree issues.

For A keep the working inverse gamma in shape and inverse-scale-density convention, density proportional to $v^{-a-1}\exp(-b/v)$, with $a=1+(K+2)/2,\ b=(T+2m)/2$. Its mean is $\tilde v$. For B/C freeze the centers before optimizing. Write $X=[D,\Psi]$ for cell indicators and the existing smooth columns, $\eta=X(a,b)$. The loss is
$$
\frac12\sum_j(k_j\eta_j+T_j e^{-\eta_j})+\sum_c(a_c+m_c e^{-a_c})+\frac12\|b\|^2 .
$$
Its Hessian is $\frac12X^\top\operatorname{diag}(T_j e^{-\eta_j})X+\operatorname{diag}(m_c e^{-a_c},I)\succ0$. Coercivity follows from the positive cell penalties, quadratic ridge and nonnegative cell counts. On the compact starting sublevel the Hessian is uniformly positive and smooth. Armijo-damped Newton converges to the unique minimizer in exact arithmetic with unrestricted iterations. The finite loop limits remain test obligations. The A ratio bound does not extend to C's entire fitted surface. B has one intercept, so a pooled center is essentially unchanged.

**Forward split test.** Freeze the nominated child variances $v_j$ from past data. End the next panel at the first whole block bringing the node to at least 16 new degrees. Require both children. With $u_*=\sum T_j/\sum k_j$ across this panel, accept test number $l$ in this output only when $u_*>0$ and
$$
2\log E=\sum_j\left[k_j\log(u_*/v_j)+T_j(1/u_*-1/v_j)\right]
>2\log\{3l(l+1)/.05\},
$$
where the likelihood ratio is $\prod_j f_{v_j}(T_j)/\sup_{s>0}\prod_j f_s(T_j)$ under Gaussian fresh contrasts. Under any true common positive variance the denominator dominates the true likelihood. The corresponding likelihood ratio to truth is a nonnegative martingale on predictable visits to the node. Stopping and restricting to completed panels gives expectation at most one by truncation and Fatou. The all-zero null cannot pass. Conditional Markov and summation over outputs and attempts bound false splits of constant Gaussian nodes by .05 per run. No independence of the three outputs is needed. This controls a different error event from the guard. There is no such claim under general operational or shifted-exponential noise. The test may be underpowered and a pending sparse node can delay future nominations. Record the duration, exposure on each side and accepted splits on heterogeneous cases. A screen that silences the entire mechanism fails the contribution test.

### 2.2 A single calibrated shift with distinct forecasting and design roles

For a pre-block prediction let $s$ be the mean standard error, $v$ the working variance, $d=\max(10^{-6},\sqrt{v+s^2})$, $h=\operatorname{clip}((\mu-\tau)/d,-6,6)$ and $r=\sqrt v/d$. Use a single location shift $b$ in noise-standard-deviation units. Each response gives $y=2\mathbf1\{G>\tau\}-1$ and
$$
L(b)=b^2/2-\sum_j\log\Phi(y_j(h_j+r_j b)).
$$
The slope is fixed. Poorly determined means have small $r$. With $q_j=y_j(h_j+r_jb)$ and inverse Mills ratio $\lambda_j=\phi(q_j)/\Phi(q_j)$, the gradient is $b-\sum y_jr_j\lambda_j$, curvature $1+\sum r_j^2\lambda_j(\lambda_j+q_j)>0$. Use stable log CDFs. Let $\hat b$ be the mode and $C=L''(\hat b)^{-1}$. The prior placeholder for the first block has $r=0$ and the existing identical .5 forecasts.

The working one-call forecast is $\bar\theta_T=\Phi((h+r\hat b)/\sqrt{1+r^2 C})$, using the Gaussian forecast for a zero-noise channel. With existing variance quadrature $(V_l,w_l)$ use
$$
p_T=\sum_l w_l\Phi\!\left(\frac{\tau-\mu-(z_{1-\alpha}+\hat b)\sqrt{V_l}}{\sqrt{s^2+V_l C}}\right).
$$
A zero denominator uses the inclusive sign test. This is a location-shift calibration for one target quantile, with a plug-in forecasting feature and a Laplace approximation. It cannot learn arbitrary tail shape. It can absorb mean bias. Check shifted-exponential and operational tails separately. A favorable Bernoulli score does not validate the design probability.

Keep prequential likelihood weighting, forecast clipping, the guard, and the separation of shared versus local-only information. In NoCrossSiteVar the training rows, one-call forecasts used for weights, shared GP noise and screen use the clean stream. At the queried site its own local contrasts may change $p$. The shared GP can still propagate information from means and counts. A proper isolation fixture changes pair dispersion holding site means, counts, exceedance indicators and actions fixed.

### 2.3 A common planning experiment

Use the guarded report probabilities for paid sites and the same Event on new candidates. With expert weight $w_T$ set $z_*=\Phi^{-1}(1-\alpha)+w_T\hat b$, $t_i=z_*\sqrt{v_i}/2$. Let $M$ denote the PSD-projected mean covariance with tiny diagonal floor, $L$ the working log-variance covariance, and $D_t=\operatorname{diag}(t)$. Freeze
$$
K_g=M+D_t L D_t,\qquad
g_i=-\sqrt{K_{g,ii}}\Phi^{-1}(\operatorname{clip}(p_i,10^{-12},1-10^{-12})).
$$
This gives the correct current marginals up to clipping in an affine Gaussian experiment. The weighted shift is a tangent approximation, not an exact mixture quantile. The future model freezes expert weights, shift uncertainty, geometry and feature selection. Its updates are not the future nonlinear Event refits. The inherited NoCrossSiteVar control preserves joint discovery and diagonalizes only future variance learning. Any claim requiring one coherent joint law must treat that mixed control separately.

Interleave paid sites ordered by DP deletion loss and distance to .75, deduplicate, then truncate at 16. Anchor the local proposal boundary at .75. Use $|(\mu+z_*\sigma-\tau)/s+\Phi^{-1}(.75)|$ as the inexpensive trend screen for new sites. The full score replaces the screen on the selected slate. Leave the mandatory schedule, discovery sampling, full-archive terminal DP and mean models unchanged.

### 2.4 Execution alternatives

Keep the full $H$-call integer plan $\pi$ for the frozen objective $J$. Reorder its funded actions by initial decrease per call regardless of payment class. Let $a$ be first, $r(a)$ its cost and $d(a)$ its pre-action paid flag. Every fourth optional decision, including the first, use 32 fresh paired scenarios after selecting the challenger. With no challenger keep the funded plan. Use the same Gaussian vectors for both alternatives and switch on a positive paired mean above $10^{-12}$. This is a sample-average choice with no one-sided significance claim.

**Now, recommended for R2.** Select $b=\arg\min_{d(b)\ne d(a),\,r(b)=r(a)}J([b])$. Compare the two immediate experiments using
$$
\widehat Q(u)=\frac1{32}\sum_{\ell=1}^{32} W^*_{O([u])}(p'_{\ell,u})-W^*_{\rm paid}(p),\quad u=a,b .
$$
Execute the winner and retain the remainder provisionally. This asks whether acting now can change the report. It avoids giving a postponed repeat credit in both scenarios. The greedy plan decides block size, so this comparison alone cannot discover a superior opposite-cost block. It optimizes on the planning slate. The actual report uses the entire archive.

**Horizon, competing solution.** For $\pi=[a]\Vert S$ form the alternatives $[b]\Vert S$ with the opposite payment class and equal block cost. When the first two blocks are singletons also permit one opposite-class pair followed by $\pi_{3:}$. Take the candidate with the smallest full $J$, then compare it to $\pi$ with $\widehat Q$ evaluated on both entire plans. Every comparison has a common executable suffix after equal-cost prefixes. No funded pair is split. Execute the winning first block and replan. This keeps long-horizon information values. Many future actions in both plans may already resolve the same uncertainty. The comparison can then become nearly indifferent about doing the work now.

Both use the actual reoptimized coverage DP inside each scenario. Neither guarantees a revisit fraction or island recovery. Both retain the original pre-comparison gap for the funded plan only. To bound a changed plan under the same $J$, add $J(\pi')-J(\pi)$ to that gap or recompute the subgradient bound. A useful pre-pilot falsifier is to replay precisely the same logged states through both comparisons and measure tie rates, changed decisions, stability under independent scenario draws and whether the challenger was feasible under the remaining cost. Never use realized ground truth to select the next action.

## 3. Proof obligations

| Result | What carries over | Required qualification |
|---|---|---|
| Theorem 1 | Identical archive sufficient statistics, mean kernels, blend and fixed-comparator algebra. The allowed design remains predictable. | The RKHS comparison retains the fit discrepancy. The profiled GP, selected axes and blended mean do not inherit an exact fixed-prior posterior. |
| Theorem 2 | With $\kappa=2$, substitute the fitted $m$ in (4). The simultaneous event covers the predetermined cells and all degrees. The deterministic center term is $2\lvert m-v_x\rvert/(K+2)$. | For C retain the discrepancy of (5). Preserve the local 16-degree blend, deterministic-channel exceptions and clipping error. Shrinking cell oscillation is not guaranteed. Gaussian concentration does not follow from finite second moments alone. |
| Theorem 3 | Forecast rows stay predictable, both clipped expert likelihoods remain positive, the two-expert loss identity is $L_{\rm mix}=\log 2-\log(e^{-L_G}+e^{-L_T})$. The guard is unchanged. | Rework the logistic-specific exposition. Forecast regret is not an admission or tail-calibration guarantee. The original physical-margin result needs its own assumptions and an explicit tail-quantile error term. |
| Theorem 4 | Full-archive exact DP, geometry, coalescing, mandatory full support, independent streams and bounded blend are unchanged. The pathwise decomposition is unchanged. | Almost-sure recovery retains finite lattice, separation, coupled budgets, well-defined optional decisions and the original guard hypotheses. It says nothing about OOS shift or a rate at 300–800. ZeroRep is a finite-budget control. |
| Propositions 1 and 2 | Frozen convex loss and subgradient arguments survive. Gaussian conditioning and paired concentration use a fixed menu before scenario draws. | Generalize Proposition 2 from exactly two calls to equal-cost one- or two-call prefixes, with empty suffix allowed. The conditioning proof is identical. The finite-scenario radius remains $2A\sqrt{\log(2/\delta)/(2L)}$ at $L=32$. A positive sample mean is a decision rule, not a certificate. |

The [pinned theory](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8e285b9f2f7f047d5ecbf16b7ccf9c153efab46b/s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md) is the source for numbering and qualifications. Rebuild Lean and revise code-to-proof traceability. The patches change no Lean statements. The kernel checks do not by themselves validate the Python policy, new statistical models or their empirical consequences.

## 4. R2 development decision contract

These thresholds are my proposed development hurdles after seeing R1. They do not create a confirmation experiment. Freeze them before R2. A gate on utility is insufficient by itself because every route could benefit from the same policy repair.

### Before a lease

1. Select one patch. Use **Now** for both routes. Apply it only to an isolated checkout of the pin. Check physical core lines including blank lines, protected paths, the seed guard, block accounting, one-thread replay, the updated full warnings-as-errors suite, the long-budget test and the 16 Lean checks. Replace assertions specifically encoding fresh priority, the old continuation switch, the old feature rows and old panel criterion. Preserve invariants on partial blocks, zero/noiseless cases, exposure counts, budgets, DP and clean-stream isolation. Verify that manually constructed policy tests call report first because it binds the current Event to the fitted model.
2. Reconstruct the four reported traces on the exact R1 build using existing dev ledgers. Reconcile the Microgrid maximum-count scope and which sites were OOS evaluated. Count optional paid calls separately. Record paid candidates lost before pricing. Freeze histories and checkpoint IDs for paired diagnosis. If a claimed measurement cannot be reproduced, label it unverified.
3. Apply the fixed-input checks supplied here. On saved histories replay the R1 and replacement screens, then the fit holding the tree fixed, then Event holding the fit fixed, then both planners with common draws. This is a mechanism decomposition. Only fresh end-to-end runs estimate feedback effects. No additional world knowledge may enter proposals, fitting or stopping.

### Pilot design

Use the same 20 problem-budget cells, dev IDs 100–104, paired streams, OOS banks and 1,000 operational evaluation draws. Two routes times 20 cells times five IDs gives 200 runs in 40 five-seed shards and 104,000 online calls. Charge evaluation separately. No B rerun, per-cell switching or second live scheduler. Use the existing lease and receipt workflow. Freeze the code hash, dependency versions, draw counts, archive of outputs, stopping rule and comparison script before opening results.

### Outcome gates for each candidate

All cell constraints and the overall tests are conjunctive. The accompanying CSV contains all 20 unrounded thresholds. Display HV is physical for operational problems and the reference ratio for synthetic problems. CVR includes the empty-report convention.

| Family | Minimum mean utility for 300 / 500 / 800 | Minimum HV display | Maximum mean CVR | Positive-HV seeds |
|---|---|---|---|---|
| Het-RZDT2 | Strictly exceed best six each | .960 / .975 / .985 | .03 each | 5 / 5 / 5 |
| ED | .150 / .229 / .250 | .440 / .530 / .580 | .15 / .05 / .08 | 5 / 5 / 5 |
| Microgrid | .003 / .008 / strictly above best six at 800 | .005 / .012 / .017 | .50 / .30 / .25 | 3 / 4 / 4 |
| Nonlin | Gap rule | .940 / .950 / .950 | .10 each | All |
| Skewed | Gap rule | .920 / .940 / .940 | .10 each | All |
| Spectral | Gap rule | .890 / .920 / absent | .10 each | All |
| Homo-Null | Gap rule | .935 / .945 / .950 | .10 each | All |

For the eight matched HD and null cells, require $U_{R2}\ge U_{A1}+.60(B_6-U_{A1})_+$ with $B_6$ the largest of the six frozen mean utilities. In the three unmatched 800 cells require at least A's R1 value. Do not impute a baseline. No ED seed below −.05 and no Microgrid seed below −.01.

Require at least 12/17 matched wins, each with $U_{R2}>\max(0,B_6)$ and positive feasible HV on at least three seeds. Require a positive 20-cell paired mean improvement over A1 after removing each seed ID in turn, a mean wall time at most 90 s and maximum at most 300 s under matched hardware. Allow at most two accepted splits in total over the 15 null trajectories. On R1 the utility-and-service rule gives A five wins and C three. These gates reject both R1 routes. The summary script checks this subset only. It assumes the existing per-cell schema and a 40-shard R2 certificate, and verifies the pinned R1 file hash.

### Additional required mechanism and integrity gates

- **Integrity.** Complete 200/200 and 40/40, no silent failures or pending half-blocks, all online budgets exact, no protected edits, no evaluation calls until trajectory closure. Preserve the original seed allowlist. Recheck one-thread determinism and every new numerical corner. Any failure blocks advancement.
- **Revisit behavior.** On comparisons with both classes available, 100% must price opposite classes at equal total cost. No fresh-only priority reversals. On the four named traces, record the funded and executed repeat counts separately. Among the 11 HD and null cells, require at least eight with a strictly lower pooled number of infeasible singleton recommendations per run than R1 A, or zero for both if the reference count is zero. Check them against full-coverage floors. No enforced repeat percentage belongs in the solver.
- **Noise.** At Nonlin-300 and Spectral-300 evaluate on the same archived terminal A1 states for all five seeds. At each state fix the lowest quartile of physical constraint variance among distinct visited sites, ordered by variance then site ID. Compute the median absolute log ratio of site-blended variance to truth on that set. Require the median across seeds to fall by at least 50% in each family, with every nonfloor A leaf satisfying the center bound up to numerical tolerance. Use physical labels only after trajectories close. Track pooled and within-cell errors separately. Require nonzero accepted heterogeneity evidence on at least one non-null A trajectory before claiming a partition benefit.
- **Admission.** Require paid-slate absolute probability mismatch at most $10^{-8}$ against the clipped Event target. Verify the log-mixture identity to $10^{-9}$ on each completed trajectory, allowing documented machine-rounding scaling. Log $p_G,p_T,\bar\theta_G,\bar\theta_T$, weights, guard overrides, candidate maxima and zero-difference comparisons. At Microgrid-500 seed 101, separately diagnose the already-visited subset with the fixed OOS bank. An OOS label must never trigger sampling or change the threshold.
- **Discovery.** In addition to the RZDT2 HV and CVR constraints, require positive feasible contribution from both reference components in at least four of five seeds per budget. For evaluation only, separate the two sides at first objective .5 and require a strict HV loss on deleting each side from the feasible report. Report failed-only coverage for ED and the classified count of empty versus nonempty failed reports for Microgrid.

A single passing route advances. If both pass, retain A unless C improves mean utility by at least .005 over A across 20 cells, has a positive paired difference for every leave-one-ID-out aggregate, and loses at most .005 in mean operational utility. If neither passes, hold Stage-2B and identify the first failed mechanism. Keep alternative thresholds and any later scheduler trials explicitly exploratory.

Stage-2B should begin with NoCrossSiteVar, then Hom, Raw, ZeroRep, FixedStage and ObjOnlyKG matched on the same conditions. The hostile-referee question is whether the gain survives removal of discretionary cross-site variance propagation. If the matched control ties or wins on the heteroscedastic tasks, the evidence supports scheduling or event calibration and cannot substantiate a cross-site variance contribution. Do not present R2 as a test of that attribution.

## 5. Review artifacts and limits

Both unified diffs touch only variance_event.py, acquisition_report.py and mean_proposals.py. Now has 1,098 core lines, Horizon 1,100. I applied each in a scratch copy, checked reverse applicability and compared the resulting sources to the tested copies. SCAP_R2_Checks.py passed under warnings-as-errors for both variants on deterministic fixtures. It covers the relative bound, three channel fits, synthetic forward panels, the old delayed paid pair, equal-cost and common-draw checks, one-rectangle integration, frozen-history clean-stream isolation, log loss, planning marginals three short remaining horizons, extreme margins and the deterministic threshold. It does not run a benchmark. The original unmodified test suite is expected to have obsolete behavioral assertions. Neither full R2 certification nor a performance result is implied.

Run these from an isolated repository root with the supplied files present. Use only one patch at a time.

~~~sh
git apply --check SCAP_R2_Now.patch
git apply SCAP_R2_Now.patch
python -W error SCAP_R2_Checks.py now
~~~

For the alternative use SCAP_R2_Horizon.patch and the argument horizon on a clean copy. The gate's first argument is the pinned batch_019 stage2a_summary.json. With that file alone it prints R1 negative controls. Pass the R2 summary as the second argument to evaluate the proposed outcomes. The optional --csv argument creates a new target table. Manually verify the additional mechanism gates from the sealed development ledgers.
