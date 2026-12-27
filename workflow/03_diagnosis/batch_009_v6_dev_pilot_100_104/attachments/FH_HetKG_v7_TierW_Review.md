# FH-HetKG v7 | Round 9 Tier-W review

**Stage-2D development pilot • 27 December 2026 • Decision — hold confirmation and build one stopping policy plus one controlled challenger**

The most promising paper is about the value of **retaining the right to stop a verification experiment** when the forgone alternatives have an integer capacity curve. The focus should stay on one physical decision and one simulation budget. The data rule out a simple choice among the existing four controllers. They also challenge my Round 7 recommendation to treat the first constraint observation as a monotone Gaussian feasibility innovation.

Use Path A first. Price repeated observations with a common finite observation experiment and an exact stopping recursion against the remaining portfolio. Path B gives competing designs a chance to be observed together before committing the remaining budget. Compare these with identical surrogates. Keep the v6 fixed geometry measure, prefix basis contest, Gaussian variance correction, certified reporting and audit schedule. Do not unlock confirmation on the strength of component successes.

## 1. Evidence, provenance and corrections

I compared [the audited build](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/87b067ae2e283aeee01feab2c3e095f3e4c9f606) to [the result commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5865618b7cfdc79cda472fe8cc6243f77a5500f4). The only six changes were the Round 9 dossier and results. The three supplied files match their committed counterparts byte for byte. The comparison with d6aa563 shows no changes to the stated protected source trees. All six v6 module hashes reproduce `7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`.

I verified **64 of the 65** manifest file hashes against available source. GitHub returns 404 for `engineering_cases/ed24_pilot_summary.json`. The [project ignore file](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/.gitignore) explicitly excludes it. The [builder](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py#L84) still reads it when rebuilding the source manifest. This explains why a clean checkout cannot reproduce that step. Archive the exact original bytes under their registered hash in the replication deposit. Do not regenerate a historical summary or edit the frozen manifest. This finding does not contradict the local/HPC receipt.

The [merge certificate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/hpc_summary/MERGE_CERT_v6_dev.json) reports 705 new and 510 frozen runs with 45 and 56 valid receipts. I checked all 705 planned identities, 141 per development seed, 243 populated method cells and all 226 paired mean contrasts against the published CSVs. The private raw run shards are absent from the pushed pilot dossier. I did not re-merge those shards or independently authenticate every reported seed trace. No repository edits, operational OOS simulations or confirmation runs were performed in this review. All new optimizer experiments were local v6 development diagnostics. The verification archive includes instructions, scripts, numerical witnesses and replay records. No v7 performance is claimed.

### 1.1 What the gates actually say

The [gate report](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/hpc_summary/V6_DEV_GATE_REPORT.md) and [analyzer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/analyze_v6_dev_on_hpc.py#L221) are authoritative for the registered comparisons. For diagnosis only, I also substituted each alternative's cell means into the same inequalities against the archived v6 controls.

| Controller | G1 passes / 22 | G2 passes / 3 | Inversions / 73 | Strict Gauss / 8 | Ops Hom / 6 | Spectral 300, 500 | Null 300, 500 | Pooled seconds |
|---|---:|---:|---:|---:|---:|---|---|---:|
| Full | 9 | 0 | 36 | 4 | 1 | pass, pass | pass, pass | 73.66 |
| Commit | 7 | 0 | 27 | 2 | 1 | fail, pass | fail, fail | 61.44 |
| AlwaysTilt | 6 | 0 | 34 | 3 | 1 | pass, pass | pass, pass | 63.50 |
| OptAnchor | 12 | 2 | 15 | 4 | 4 | fail, fail | pass, fail | 80.39 |

These cross-arm comparisons measure distance from existing controls. A v7 result must use its own honest ablations. The exact Full inversion counts are **11 FixedStage, 10 Hom, 9 Gauss, 6 Unrep and 0 NoBasis**. The dossier's 12/5 split between FixedStage and Unrep is incorrect. G1 fails 13, passes 9. G5 remains pending.

Even choosing the best of the four controllers separately in every cell, with hindsight, misses six necessary HV conditions. This is a diagnostic upper envelope, never a deployable algorithm.

| Cell | Best of four, mean HV | Necessary archived comparator |
|---|---:|---:|
| ED 300 | .486302 | ≥ .527865 |
| ED 500 | .541774 | ≥ .575788 |
| ED 800 | .555309 | > .617603 |
| Microgrid 500 | .011233 | ≥ .013096 |
| Microgrid 800 | .013340 | ≥ .017144 |
| RZDT2 300 | .911406 | > .930591 |

A successful seed and a five-seed gate are different estimands. The earlier v5 Stop ED result of .616104 also misses the external .617603 HV requirement. The v6 null gap at 300 has only .0214 percentage points of headroom. Do not round a pass into a safety margin.

### 1.2 Local replication and the independent review record

The original [final read-only audit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/02_codex_audit_final.md) says **FAIL, one P0**. The [PI triage](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/04_triage_decision.md) explicitly downgraded the remaining singleton case to P2. The accurate provenance is an effective PI pass after triage. My independent script reproduces the surviving case. An admitted singleton at .75 with zero baseline selects eight calls at log value −935.024 while a seven-call rival worth −795.051 warrants stopping after one. Its materiality for this pilot appears negligible. Reuse the empty-deletion log treatment when the deleted front is empty and baseline zero. Preserve all rival log curves until the branch is priced. Store log-scale values even if the initial shift was zero.

I ran the unmodified repository suite twice. Both runs returned **52/53**. The failure is [the fitted Gaussian rare-continuation fixture](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py#L542). Its static assertion expects .2532811005 within $10^{-9}$. Local Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 gave .253327364141. Python 3.13.5 with the manifest's NumPy 2.4.3, SciPy 1.17.1 and OpenBLAS versions gave .253327364466 on SkylakeX. The manifest specifies Python 3.13.12. With the latter local libraries and the Nehalem BLAS kernel the value was .253283249578. All checked branches still committed eight draws. Independent integration for each fitted state matched its branch log value within $2\times10^{-13}$. This supports a portability failure in a fitted fixture. It does not establish the cause of every change in an HPC trajectory.

Keep the tight rare-tail test with a serialized frozen local state. Independently test fitted stationarity and convergence by comparing the chosen branch against the integral recomputed for the **actual** state. Record BLAS architecture, dependency wheels, ordered prefix hashes, chosen pivot IDs, projected gradients and objective gaps. Compare the first divergent action on the same histories. Use deterministic tie-breaking in the resolution of numerically indistinguishable decisions. If a calculation is too uncertain to rank two actions, refine that calculation before relying on a tie.

## 2. ED and the Hom inversion

### 2.1 The amplitude accusation does not survive the clean intervention

The [mean kernel](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py#L121) is $s_f K_{5/2}+s_l XX^\top/d$ on centered inputs. These parameters are variance multipliers. A ratio of 41 between fitted $s_l$ values does not measure a 41-fold change in predicted linear effect. Over a smooth region the Matérn component can explain substantial linear variation. The fitted values also depend on pilot noise, standardization, pivots and length scales.

The penalty difference on the linear parameter alone between .076 and 3.119 is about .54 log units. The lower bound $-5.5$ on log $s_f$ already excludes the v5 near-zero field, independently of either prior. Both the isotropic start and ARD solver can select different likelihood modes. Reverting one coefficient is a weak causal test.

I replayed all five ED prefixes at 36 calls. Within each prefix, I held observations, kernel bounds, initial pivots, KKT rules and downstream fits fixed, changing only the indicated amplitude penalty. The initial active v6 law was the Gaussian null.

| Farthest-anchor prefix | Mean fitted constraint $s_l$ | Mean maximum in-box $\pi$ | Seeds with initial eligibility |
|---|---:|---:|---:|
| v6 | .06123 | .48466 | 1/5 |
| Remove linear penalty only | .0002035 | .48544 | 1/5 |
| Remove Matérn penalty only | .06142 | .48065 | 1/5 |
| Remove both penalties | 2.81288 | .13452 | 0/5 |
| Penalty only on log average kernel variance | 1.04530 | .45560 | 1/5 |
| v6 OptAnchor, different duplicate observations | .05849 | .57367 | 2/5 |

The two local numerical stacks agree closely on the main comparison. All five unpenalized linear coefficients reached the lower bound. Removing both penalties restores a large linear component while making the initial feasibility estimate less favorable on these histories. The direction of initial eligibility alone cannot establish calibration. I would retain the v6 prior as the reference and reject unconditional deletion. None of these tests estimates a percentage of the full HV loss attributable to each component.

The supplied single-prefix numerical values differ from mine. The [v5 summary](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/hpc_summary/v5_dev_summary.csv) gives ED 800 first eligibility 120.8. With seed 103 at 411 the other four average 48.25, inconsistent with all four being 36. The previous report's “by 68” is compatible. In v6 the five reported first-hit times average 154.4. No first-hit time measures retention.

### 2.2 Deterministic cost and excess confidence

[ED cost](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/engineering_cases/ed_staffing_24.py) is piecewise linear, with a weighted wage sum and a cyclic absolute ramp term. The pilot cannot assume the cost functional is available for unobserved sites. In [ResponseGP.fit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py#L986) exact zero SSE with positive residual degrees of freedom falls through to $a_0=\log(.25)$. The optimizer then fits an unnecessary noise field to a response whose new replicate has no variability. Conversely, widely varying wait times and the log of the daily p90 share a day. Across the 30 paid within-site differences in the five local prefixes the correlation was .824 with farthest anchors and .839 with OptAnchor. The acquisition's independence assumption is a material modeling choice.

Three distinctions matter.

- A failed ARD or pilot phase can fall back to a qualified nested model. The count is neither the number of invalid predictions nor the causal HV loss. Instrument phase, chosen fallback, active model, objective residual and predicted uncertainty by response and frame.
- At ED 800 the reported terminal constraint variance branch was null. The terminal count cannot identify the whole path. Hom disables all three variance fields. Separate objective-one, objective-two and constraint ablations on common histories before attributing dominance to the 8–14 selected objective-two coordinates.
- The reported $\pi=.811$–.989 is a probability of satisfying a latent chance constraint. The .055–.093 values are empirical violation rates. Compare $\pi$ with a feasibility label and the event forecast with a violation indicator. Near a true rate of .05 the standard error of 1,000 independent Bernoulli draws is about .0069. OOS scenarios are paired across designs, so eleven failed designs are not eleven independent calibration experiments. Keep the strict gate unchanged.

Replacing only ED 102's zero by the best observed Full seed .675 raises the 800 mean to .57399. It would take **more than .89305** on that seed alone to surpass BoTorch while other outcomes remain fixed. Fix the widespread loss as well as the catastrophe. In my second-stack ED 102 replay the model returned nine designs with 637 eligible, versus 11 and 340 in the dossier. Replacing only the first-probe margin by the delivered one changed **1/680** local continuation decisions. A 40-node terminal sensitivity check changed no eligibility decisions. A corrective mechanism focused only on quadrature or stopping will miss the underlying ED modeling question.


## 3. Why abandonment and overcommitment coexist

### 3.1 Entry, retention and initial information

For [RZDT2](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/benchmarks/synthetic_suite.py#L85) true feasibility requires
$$
.04-(u_0-.5)^2+1.644853627(.015)\exp\{2(1-u_0)+.5u_2\}\le0 .
$$
The .30/.70 cutoffs are roots of the mean. Of 10,201 coordinate pairs, only **84** qualify on the left and **2,104** on the right. The possible first levels are 0–4 and 78–100. Maximum left third-coordinate indices are 28, 22, 16, 10 and 3 respectively. The variance ratio $e^4=54.6$ is an endpoint comparison at matched $u_2$. The [runner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/runner_v6.py#L170) records first hits by region. One hit at 31 establishes neither a true feasible design nor permanent certification. Preserve the evaluator's strict terminal definition. No region labels enter v7.

My second-stack local B=800 replay for RZDT2 102 gives the following comparison. Truth was used for diagnosis only. Counts precede the last decision except for returned fronts and total draws.

| Quantity | Farthest | OptAnchor |
|---|---:|---:|
| First left admission | 31 | 31 |
| Left discretionary calls | 74 | 478 |
| Reviews with a left admission | 26/353 | 411/449 |
| Unique left sites | 14 | 52 |
| True feasible and in physical box | 11 | 49 |
| Of those also predicted in box | 10 | 49 |
| Of those also eligible | 0 | 49 |
| Maximum model feasibility among true in-box feasible | .3844 | .9986 |
| Returned true nondominated left, right | 0, 23 | 1, 22 |

This is direct evidence of a **retention and belief failure** on the reproduced trajectory. The high global variance score on a failed trajectory is endogenous to where the method sampled. It cannot identify calibration in a neglected part of the domain. My local 100 and 104 recovered regions the cluster had lost. The failure is sensitive to computation, but assigning it to BLAS alone requires a first-divergence trace.

In [initialization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/optimizer_v6.py#L109) six duplicates amount to **all six initial pure-error degrees of freedom** when the other pilot sites are distinct. The standardized contrast $(Y_1-Y_2)/\sqrt2$ carries Fisher information $1/2$ for Gaussian log variance. For feature $x$, prior coefficient covariance $C$ and design second moment $M$, a duplicate reduces integrated linear variance uncertainty by
$$
\Delta(x)=\frac{x^\top CMCx}{2+x^\top Cx}.
$$
This explains the rationale for `opt_var`. It optimizes a proxy under one geometry. It also changes the realized contrasts, response scaling, nugget, active variables, variance and tail scores, and every later observation. The improvement is real on the reported panel. Its attribution specifically to integrated variance reduction remains open.

**Do not promote OptAnchor wholesale.** Its Spectral errors are about .4600/.3348, its null 500 CVR is 1.429%, and its Microgrid 800 CVR averages .40. Even replacing a CVR of one on a single seed with zero leaves .20. The summaries cannot identify a causal event on OptAnchor 102. A local optimizer-only replay cannot recover its historical OOS labels. Inspect the original order of pilot contrasts, first false-admitted designs and subsequent rejected alternatives in archived traces. Avoid any seed-specific correction.

### 3.2 Price of the last seven calls

At $h=8$ a job given $b$ calls must beat the one-call alternative by the conditional price
$$
g_{jb}(Z)-g_{j1}(Z)\ \ge\ F_{-j}(7)-F_{-j}(8-b).
$$
This price can be large when one-call alternatives have value. It can also be nearly zero when the strongest rivals only pay at eight. The act of probing eliminates every other eight-call plan within that window. Thus a high-noise island competes against many short alternatives while competing long verification jobs can face very little remaining competition. A conditional price can be computed exactly for an inadequate opportunity set. Replenishing the pool after the job ends makes the discrepancy particularly important. This does not prove which trajectory a different window would generate.

Microgrid's 434.6 repeats at 800 decompose exactly into 6 initial duplicates, $543.6-312.4=231.2$ further draws on openings, and 197.4 draws on incumbents. Banning later visits leaves most of the problem. Unrep achieved .01404 with CVR .14286. Hom achieved .01587 with .275 CVR and **498.4 repeats**. A repeat cap has no demonstrated dominance.

| Local MG, B=800 | Eight-call jobs | Opening / repeat | Sole funded job already at eight | Empty front at decision |
|---|---:|---:|---:|---:|
| 101 | 66 | 41 / 25 | 64 | 32 |
| 103 | 69 | 67 / 2 | 68 | 68 |

These local histories had 580 and 555 repeats versus 574 and 471 in the dossier. Seed 100 had 33 eight-call jobs locally versus four on HPC. **Static demand is concentrated before recourse.** Substituting only the actual updated first margin for the projected one changes 4/208 and 10/191 local probe branches. At the same visited states their summed durations increase from 737 to 757 and 733 to 779. These sums are non-executable sensitivities. On left probes of RZDT2 102, the same intervention changes 8/29 decisions, six from stop to continue and two in reverse, increasing 73 to 95 calls. OptAnchor itself still shrank 29/69 long left proposals. By comparison Commit loses all three ED cells to Full. An abandonment count alone cannot distinguish prudent savings from lost certification.

[FixedStage](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/optimizer_v6.py) changes the initial design to approximately $\lfloor.17B/3\rfloor$ triplicated sites, uses one-call blocks and reserves a final replication period of roughly 10% with audit precedence. Its wins justify a matched comparison of initialized information, recourse and terminal allocation separately. They do not identify one-call sampling as the cause.

## 4. Three mathematical discrepancies in the decision calculation

### 4.1 The delivered probe contains scale news

[The optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/optimizer_v6.py#L485) maps a constraint observation to a favorable innovation $Z=\Phi^{-1}(1-F_-(Y))$ with numerical clipping. [The continuation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py#L473) uses
$$
q_1=(q+\rho_1 Z)/\sqrt{1-\rho_1^2}.
$$
At fixed initial state this is monotone in $-Y$. In the Gaussian [online filter](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py#L792) with latent location variance $v$ and $\sigma^2=\exp T(h)$ the marginal scale score is
$$
u_h=\tfrac12 T'(h)\frac{\sigma^2}{v+\sigma^2}
\left(\frac{(Y-m)^2}{v+\sigma^2}-1\right).
$$
An unusually low reading can raise inferred variance enough to reduce feasibility. No monotone transform can generally deliver that update. I withdraw the monotone shortcut from my Round 7 recommendation.

The supplied `v7_proj.py` uses $m=-1.6,h=0,V=\operatorname{diag}(.01,.5)$, $\tau=0,\alpha=.05$, unit area and outside value $.01c$. With standardized residual −3 the projected and site probabilities are .81148 and .01076, changing eight calls to one. At +1 the corresponding .22959 and .39170 change one to eight. Other projected quantities are held fixed. A second direct code witness in `FH_HetKG_v7_Site_Checks.py` compares .94923 projected with .23330 delivered and .24313 independently integrated. This is a mismatch between experiments even if covariance plumbing is correct.

A separate issue is repeated scale information. [Resolution](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py#L107) applies $bJ_1$. For fixed $h$, Gaussian noise and common random location, the block covariance is $\sigma^2I+v\mathbf1\mathbf1^\top$. Its eigenvalues immediately give
$$
J_{hh}(b)=\tfrac12 T'(h)^2\left[b-1+(1+bv/\sigma^2)^{-2}\right].
$$
There are $b-1$ pure contrasts. At $v/\sigma^2=4,b=8$ the marginal formula gives 3.49975 versus .15997 from $bJ_1$. This underestimation by itself cannot explain excess commitment. Use the identity as a Gaussian regression test. Do not add this information a second time to a joint filter that already learns location from the same draws.

At zero tilt the conditional joint site's scale score has mean $\frac12 T'v/\sigma^2$ under the location-integrated forecast, approximately 2 in the witness, while the marginal Gaussian score has zero mean. Conditional likelihoods legitimately condition on location. The problem is claiming equivalence after averaging over a different law. Require the marginal zero-tilt limit to match for both score and information. A fitted tilt with coefficient uncertainty is a different law even when its mean coefficients happen to be zero.

### 4.2 Numerical integration can change physical admission

[Five-node integration](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py#L850) encounters a near step when location is well known and scale is uncertain. At $m=-1.65,V=\operatorname{diag}(10^{-6},.5),h=0,\tau=0,\alpha=.05$ it gives **.766667 versus .503581**, crossing .75. For Gaussian $z_\alpha=\Phi^{-1}(\alpha)<0$, condition instead on $\mu<\tau$. Write $B=((\tau-\mu)/(-z_\alpha))^2$. For the bounded link with limits $L,U$ the event is
$$
h\le\log(B-e^L)-\log(1-Be^{-U}).
$$
Use exact zero and one outside the attainable range and integrate the conditional Gaussian CDF of $h\mid\mu$. Handle deterministic coordinates by their actual inequalities. For tilt, condition on the slope and offset and solve the corresponding monotone boundary in $h$ at each location, reversing the inequality where necessary. Split at sign changes. Refine until the numerical interval resolves .75 or flag it unresolved. A comparison of 5 and 40 nodes changed **zero** terminal decisions in the nine deep replays. This witness warrants repair but does not explain ED 102 on the evidence available.

### 4.3 A branch certificate is not an ex-ante quadrature certificate

For known unit area, $q=.1,\ \rho_b=\sqrt{30b/(1+30b)}$ and $F_{-j}(c)=.03c$, the continuous Gaussian conditional option is a submartingale in additional information. By nesting the signals, each conditional expected payoff is bounded by the eight-call conditional expectation. Consequently
$$
Q_j\le F_{-j}(7)+G_j(8)=.717243.
$$
[The code's three-node correction](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py#L521) yields **.907190**. Adaptive integration yields **.685566** and the static benchmark is .658380. This is a counterexample to exact continuous pricing, independent of platform. For local RZDT2 100, 3/382 ordinary probe estimates exceeded the applicable upper check by up to .000702. It was uncommon in the local histories. Neither clipping to the bound nor a valid realized branch LP gap certifies the integral.

**P0 scope.** The blocker concerns an exactness claim for the implemented continuous recourse value and its interpretation as the delivered experiment. The restricted algebraic theorem remains available. This is separate from receipt integrity, historical audit severity and the two v4 coherence fixes.

## 5. The tail decision is a forecasting problem

[The fitted banks](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py#L986) follow a predictably selected variance track. The tail score can change sign and the model is selected again at the terminal rebuild. A terminal tilt flag on every ED and Microgrid run says little about the law used to choose the first 100 designs. At 800 Full averages 1.8 and 2.2 reported switches respectively versus AlwaysTilt's 1 including activation. The fitted states, selected sites, location and variance estimates and resulting opportunity curves can differ permanently. A direct causal comparison requires evaluating both forecasts at each common history and then running closed loop.

For one grid indicator $I$, Gaussian and tilted CDF forecasts $N,T$ and true conditional CDF $P$, the Brier advantage is
$$
(I-N)^2-(I-T)^2=(P-N)^2-(P-T)^2+2(T-N)(I-P).
$$
The last term is a martingale difference for each predictable forecast pair. Skewness by itself guarantees no positive conditional advantage. On both **local** final-bank replays the cumulative drift of the tilt was positive despite the negative realized score. The synthetic truth was applied after forecasting only.

| Skewed 500, 468 draws | Realized | Predictable drift along sampled designs | Innovation | Event half of innovation |
|---|---:|---:|---:|---:|
| 103 | −.04519 | +.07155 | −.11673 | −.11361 |
| 104 | −.15403 | +.08279 | −.23682 | −.20297 |

The local scores differ from the reported HPC −.39 and −.02. These decompositions explain two local sign reversals. They are neither independent tests of a post-selected bank nor estimates of expected regret. AlwaysTilt wins only 3/8 strict comparisons overall. Keep it as a diagnostic.

## 6. Shared v7 inference and design

Both proposed paths use the same physics, design, law and candidate pool. Change only the class of recourse. All tuning choices below are development hypotheses. There are no problem-specific triggers, minimum replication quotas or benchmark labels.

**Kernel.** Use unit average diagonal on the fixed design measure for each component. For centered features $x$ set $c=E\|x\|^2/d$ and
$$
K=A\left[(1-w)K_{5/2}+w\,XX^\top/(dc)\right],\qquad \log A\sim N(0,9),\quad 0\le w\le1.
$$
Transfer the v6 Matérn amplitude floor to the standardized total signal and a separate numerical stabilization term. Include the two boundary models, use fixed pivot sets throughout a fit and compare qualified solutions on the same objective. Factor the linear part directly with QR and the residual with the existing fixed-rank map. Treat rank deficiency explicitly at the pure linear boundary. Use a proper declared weak prior on total signal. This controls total collapse and allows the linear component to dominate. It does not ensure improved ED prediction. Test against v6, as the total-prior prefix intervention alone was unimpressive. Keep the fixed-rank variance field, null competitor, KKT checks, basis contest and prefix lock. Record conditional uncertainty from selected coefficients. If doing model averaging, carry the between-model term $\sum_r w_r(m_r-\bar m)^2$ as well as within-model variance. Do not substitute a normal CDF at these two moments for a nonlinear mixture tail.

**Deterministic output.** For a declared deterministic simulator coordinate use a noiseless observation model, exact known values at paid sites, no variance process and zero learning reward for repeating that coordinate. New sites retain epistemic uncertainty. With only a black-box interface, an exact atom model can activate on positive duplicate degrees of freedom and all contrasts exactly zero under a continuous-noise alternative. Rebuild from raw sufficient statistics if a nonzero contrast appears. For discrete or clamped observations, ties can have positive probability under noise. Without a declaration, use a point mass versus the correct rounded/censored noise likelihood, or retain the noisy model. Never apply the continuous-atom inference indiscriminately to the constraint. No benchmark cost equation should be called for free.

**One continuous, normalized tail law.** Let $e=1\{y>\tau\}$, $z=(\mu-\tau)/\sigma$, $r=\exp(\kappa/2)$ and $g=z_\alpha+a+r(z-z_\alpha)$. Use
$$
p_\lambda=(1-\lambda)\Phi(z)+\lambda\Phi(g),\qquad
f_\lambda(y)=f_N(y;\mu,\sigma^2)
\frac{p_\lambda^{e}(1-p_\lambda)^{1-e}}{\Phi(z)^e\Phi(-z)^{1-e}}.
$$
Integrating each half-line proves normalization. Use log probabilities throughout. Under a common predictive latent state the full CDF is affine in $\lambda$. Maintain a live tilted shadow so that Gaussian operation never destroys the challenger. In that shadow compute both ends at the **same pre-observation latent state**. With the v6 threshold/grid weights $w_l$, $\Delta_{tl}=T_{tl}-N_{tl}$ and indicators $I_{tl}$, at a rebuild choose
$$
\lambda_t=\Pi_{[0,1]}\frac{\sum_{s<t,l}w_l\Delta_{sl}(I_{sl}-N_{sl})}
{\sum_{s<t,l}w_l\Delta_{sl}^2}.
$$
Choose zero for no identifying information. This is exact accumulated least squares for the frozen forecast stream. It does not minimize future regret after refitting. Separately fitted endpoints cannot be spliced into the same-state identity. Maintain independent Gaussian and tilt comparisons for scientific scoring. Refit the deployed law from compressed data at the chosen $\lambda$, hold it fixed within each decision, and log the actual forecast loss separately. At zero deploy the genuine Gaussian with no tilt uncertainty. Include refit costs. Strict superiority over Gauss is impossible to guarantee when the two laws agree or Gauss's CVR is already zero.

Use the law's derivatives, including $\nabla p_\lambda$, in score and information. A clean low-dimensional reference integrates uncertain location $\ell\sim N(m,v)$ conditionally on the other coordinates. With $R_\lambda=f_\lambda/f_N$,
$$
p(y\mid m,v,h,a,\kappa)=
\phi(y;m,v+\sigma^2)E_{\ell\mid y,N}R_\lambda(y,\ell).
$$
Use Gaussian conditional moments reweighted by $R_\lambda$ for location and its cross moments. Differentiate this same marginal for nuisance learning, or condition the full joint once. Never apply both updates to the same datum. At fixed $h,a,\kappa$ the tilted event average is $\Phi(g(m)/\sqrt{1+r^2v/\sigma^2})$. Preserve its scale derivative and the corresponding Gaussian denominator where used. This reference recovers the exact Gaussian scale factor at $\lambda=0$. Check independence assumptions with the paired residual diagnostics. For the primary comparison keep the product working likelihood and integrate outcomes jointly in the planning experiment. If correlation remains material, test a separate paired likelihood with an explicit new compression proof. A purchase always reveals all outputs on the same simulated day.

**Initial design.** Retain the farthest design as control. For an explicit response-free compromise, define $R(S)$ as the maximum distance from a pilot site to its nearest duplicate anchor and $A(S)=\operatorname{tr}(M(C_0^{-1}+\frac12\sum_{x\in S}xx^\top)^{-1})$ on the fixed feature map. Over the two six-site sets already produced by farthest and `opt_var`, minimize
$$
\max\{R(S)/\min_D R(D),\,A(S)/\min_D A(D)\}
$$
with a fixed lexicographic tie. Drop a constant criterion and treat a zero minimum by accepting only zero for that criterion. This is an exact finite minimax rule with no response feedback. It may often choose the same arm. Cross the two original sets with each allocator first. Reject this compromise if the proxy fails to predict retained certification or breaks either guard. Do not select anchors using a run's realized HV. Keep the 24D lattice proposals, fixed geometry, and physical $(1,1)$ reference unchanged for identification.

## 7. One frozen observation experiment, two policy classes

### 7.1 Common local tables

Keep the v6 window $h=\min(8,\text{remaining calls before the next hard boundary})$. Separate **per-job maximum** from **total capacity** in the implementation. For an explicit opportunity-cost sensitivity, also price total capacity $H=\min(2h,\text{calls to boundary})$ while keeping every job at most $h$. Two full jobs then fit whenever budget permits. For the flagship use this two-job window, including at ordinary replans. Retain $H=h$ as the matched horizon comparison. Do not let the extension buy phantom observations. The extra capacity is a declared finite policy class, not a proof that the true continuation lies in the window.

For each job on the frozen pool approximate the local latent law by a positive discrete measure $(\theta_\ell,w_\ell)$ with feasibility indicator $c_\ell=1\{p_\lambda(\theta_\ell)\le\alpha\}$ and objective means $f_\ell$. Stratify at the feasibility boundary, preserving integrated mass in both strata. Include physical-entry and rare-event cells and retain log weights. For a first numerical implementation use conditional quadrature within strata and compare doubled orders against smooth reference integrals. Do not erase an entire tail through a particle sample with no feasible members.

Freeze a three-outcome partition of each paid vector. One outcome is exceedance. Split the safe half at the pre-draw conditional median of the prospective physical improvement of the objective observation, breaking atoms predictably by an independent uniform draw with logged probability. For deterministic objectives, split the safe half by the conditional median of the constraint reading instead. Alternatively use one universally fixed split on the safe constraint reading as a loss-of-objective-information control. Let $a_{\ell k}$ be each bin probability under the same observation law. For sites where the physical improvement is identically zero or the median leaves no informative split, use the safe-reading split. The simulator supplies one vector, which is mapped to exactly that partition in execution. A single safe bin can hide variance news. Test refinement by splitting both sign cells at conditional magnitude medians and measuring branch disagreement. Exactness below is for the finite experiment.

With counts $n$ and $t=\sum n_k$, conditional independence across replications given the latent site gives
$$
w_\ell(n)\propto w_\ell\prod_k a_{\ell k}^{n_k},\quad
P_k(n)=\sum_\ell w_\ell(n)a_{\ell k},\quad
\pi(n)=\sum_\ell w_\ell(n)c_\ell .
$$
Zero-probability histories have no continuation in the model. An observed one is a model support failure requiring explicit logging and a rebuild. Let $A_{-j}(f)$ be incremental rectangle area against the frozen physical front excluding $j$. It is zero outside the physical box. Use the frozen local acquisition proxy
$$
L_j(n)=A_{-j}\!\left(\sum_\ell w_\ell(n)f_\ell\right)
\frac{[\pi(n)-(1-\beta)]_+}{\beta},\qquad
G_j(b)=E[L_j(n_b)]-L_{j0}.
$$
Take $L_{j0}=L_j(0)$ for a paid incumbent and zero for an unopened site. The zero-action row is always zero. Derive every fixed-duration curve and conditional row by the **same** forward probabilities. There is no conditional independence factorization of two separately averaged option values here. An empty front uses the exact physical rectangle. When all prospective values vanish, follow the schedule's full-support exploration tie rule with zero claimed gain. No artificial HV. Negative conditional changes for an incumbent remain in its row.

A coarse alphabet can accidentally assign zero entry value to a job with very small but positive continuous entry probability. For a zero row with positive continuous screen value, check whether a single bin of positive mass could cross both physical inequalities and the admission threshold after repeated observations. Refine the support using the posterior-admissible observation set as a separate bin, recomputing the whole table before choosing an action. If the check remains unresolved, label the approximation and measure the missed entry opportunity. Retain the exact zero-reward tie rule. The bin experiment is deliberately less informative than raw observations. Full raw outcomes update the production filter and prequential scores at every paid step. Inside the reserved job continuation uses the frozen counts only. Replan after stopping or executing a committed suffix. A forced filter reset must invalidate the branch certificate rather than silently changing its transition. Terminal reporting uses the full raw-data filter and the existing two-cover selector.

### 7.2 Path A, recommended — one active site's optimal stopping against the integer portfolio

Compute outside curves $F_{-j}(c)$ by the multiple-choice knapsack over all other frozen jobs, with at most one duration per job and slack allowed. The standard update is $F_i(c)=\max_{0\le b\le\min(c,h)}[G_i(b)+F_{i-1}(c-b)]$. At positive counts define
$$
S_j(n)=L_j(n)-L_{j0}+F_{-j}(H-t),\qquad
V_j(n)=\max\{S_j(n),\sum_kP_k(n)V_j(n+e_k)\}.
$$
At $t=h$ only stop is allowed. Buy a first draw at value $Q_j=\sum_kP_k(0)V_j(e_k)$. Compare all such values with the static optimum and execute the winning action. Use one canonical order for equal optima. Openings and incumbents face the same outside price. An unfavorable first result can still have valuable follow-up information. A favorable first result need no longer commit seven additional calls. A second full-length competitor survives the first probe when $H\ge h+1$.

**Proof.** Given the fixed experiment, counts are sufficient by the displayed likelihood. Backward induction exhausts stop and continue. A deterministic duration and any one-probe-then-commit policy are in this class. The best value including the static option therefore weakly dominates both *on these same tables*. This does not establish which job is selected on a new history or fewer repeats. Replacing outside values by their LP upper envelopes bounds the recursion above by monotonicity. The gap is at most $\max_c(\bar F_{-j}(c)-F_{-j}(c))$ by the sup-norm contraction bound with modulus one. If the price of rivals was underestimated because their own learning options were missing, Path A can still overcommit.

The supplied count test has $\binom{11}{3}=165$ states versus 9,841 ordered nodes. Static, one-probe and stopping values are .589461, .605684 and .679247, with upper bound .688165 and zero observed exhaustive discrepancy. These are illustrative values on one constructed experiment.

### 7.3 Path B, challenger — buy information on two competing sites

This tests a different explanation. A poor choice of which site to study may matter more than the number of observations taken before abandoning it. Buy a predeclared set $P$ of one or two distinct first observations, each costing one. Include static allocation in the comparison. Restrict to $|P|\le H$ and let
$$
g_{ib}(z)=E[L_i(n_b)-L_{i0}\mid Z_{i1}=z].
$$
Under a frozen product of independent site experiments,
$$
Q(P)=E\!\left[\max_{\substack{0\le k_i\le h-1\\ \sum k_i\le H-|P|}}
\left\{\sum_{i\in P}g_{i,1+k_i}(Z_i)
+F_{-P}\left(H-|P|-\sum_{i\in P} k_i\right)\right\}\right].
$$
On a branch charge $\sum_i g_{i1}$ once, add the incremental rows $g_{i,1+k}-g_{i1}$, and solve the residual integer problem. Freeze both selected sites before the first outcome. In the exact episode commit the maximizing suffix. A practical replan after the selected probes' suffixes must be labeled a rollout. If no suffix on those sites wins, the two probes have still been paid. Neither maximum may anticipate unobserved outcomes. This policy can probe an unfunded competitor before committing to a long block. Its weakness is paying a second draw that may add little, and it still lacks later stopping within a committed suffix. There is no general ordering between A and B.

For each conditional table the linear relaxation has one resource inequality and a simplex per job. An extreme solution has at most one fractional job. Dropping it to its zero-increment row loses at most that row's payoff range. Apply the bound to the **incremental** problem, keeping the mandatory probe value. The same finite node probabilities then propagate it to the expectation. The supplied enumeration matched the exact optimum in 1,600 small conditional branches to $8.89\times10^{-16}$, and allowing the second probe yielded a maximum improvement of .050079 on those generated tables. This tests the recursion, not an empirical effect size.

### 7.4 Computation and scope

For $J$ retained jobs, $L$ latent atoms and $K$ bins, Path A has $S=\binom{h+K}{K}$ states. Batched posterior tables cost $O(JSLK)$, the static and all single-deletion prices via prefix/suffix DP and convolution cost $O(JHh+JH^2)$, and backward stopping costs $O(JSK)$. Path B needs a table of forced durations after each first category and at most $K^2$ branches per pair. A simple exact implementation for $p$ probe candidates costs an additional $O(p^2[JHh+K^2h^2])$ with one outside DP per pair. Cache outside curves before quadrature. For $K=3,h=8$, each pair has nine branches each with at most 64 suffix pairs. Avoid any GP refit in those loops.

Keep the existing fast screen over the broad lattice pool as a proposal mechanism. For a lean first implementation form the union of the best $H+2$ provisional jobs for every duration with the current frontier and the best opening and incumbent by feasible potential. Recompute all curves on this union consistently. For Path B first consider all funded sites plus the best unfunded site by a finite information bound. One valid bound for any required probe is $E[\max_{t\le h}(L_j(n_t)-L_{j0})]+F_{-j}(H-1)$ on an imagined pre-sampled path, or the cheaper maximum over reachable states in place of that expectation. For pairs add both maxima and use the two-deletion outside value. Expand wherever an upper bound can exceed the incumbent if claiming exhaustive probe optimality. On **unchanged** curves retaining the best $H+2$ jobs per duration suffices for static pricing after two deletions because at most $H-1$ other jobs are occupied. It does not justify screening after a model change or pruning a job's adaptive value based only on its static gain. Report both omission and doubled-resolution audits. If either is unresolved, restrict the theorem to the retained finite menu.

The v6 mean is 73.6637 s over 15 runs. That leaves **26.3363 s** to the pooled 100 s target, about 35.5 ms per decision at 741 decisions if everything else were unchanged. ED alone already averages about 106 s. Budget the extra pooled time provisionally as 12 s for tables and DP, 8 s for inference and 6 s for refined integration. Vectorize with fixed count matrices, cached log kernels and contiguous arrays. Measure controller and end-to-end times on the original CPU configuration. If the budget is missed, remove redundant recomputations or reject the architecture. A smaller unmeasured shortlist does not certify the same opportunity set.

## 8. Theorem ledger

1. **T1, compression and inference.** At each fixed parameter and fixed $\lambda$ the log likelihood at a site is the Gaussian sufficient-statistic term in $(n,\bar y,\mathrm{SSE})$ plus $E\log(p_\lambda/\Phi(z))+(n-E)\log((1-p_\lambda)/\Phi(-z))$. This proves exact recompression for any refit at a common $\lambda$. It does not reconstruct an ordered history of predictable choices. Store those choices and grid accumulators separately. A deterministic atom uses an equality constraint. For the separate confidence result freeze the feature map on a prefix and begin the bound after lock. With predictable features, $\|w\|\le S$, ridge $\xi$, $V_t=\xi I+\sum x_sx_s^\top$, $\gamma_t=\tfrac12\log\det(V_t/\xi)$, misspecification $b$ and conditionally $R$-sub-Gaussian errors, the radius is
$$
|b(x)|+\|x\|_{V_t^{-1}}\left[\sqrt{\xi}S+R\sqrt{2(\gamma_t+\log(1/\delta))}+\|b_{1:t}\|_2\right].
$$
Use $R=1/2$ for centered event indicators. This is separate from nonlinear GP credible probabilities. Neither stopping policy changes predictability.

2. **T2, physical reporting.** Preserve [the v6 selector](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py#L50), $\beta=.25$, eligibility $\pi\ge.75$ and strict physical reference. For singleton coverage the density is $(\pi-1+\beta)/\beta$. For multiple coverage a valid upper bound on simultaneous failure of any covering pair gives a utility lower bound. Use $\min(1-\pi_i,1-\pi_j)$ for a dependence-robust bound conditional on the supplied marginals. Report $U^*-L_{\rm Fr}(\widehat S)$ evaluated on the path actually returned. The strip DP remains $O(K_{\rm front}^3)$ on its fixed shortlist. Neither a Gaussian copula approximation nor errors in estimated probabilities are covered by this optimization bound. The earlier scalar Gaussian option remains exact in its specified Gaussian submodel. The finite table expectation replaces that option elsewhere.

3. **T3, deferral.** In a matched order-invariant experiment with common terminal information, feasible action product and identical fixed benchmark $V_0$, the option values $D=V_{ER}-V_0$ and $I=V_{RE}-V_0$ are nonnegative because an adaptive policy may ignore information. Therefore $V_{ER}-V_{RE}=D-I$. When each estimated order value has absolute error at most $\epsilon$, declare a sign only at separation greater than $2\epsilon$. In both A and B the integer and LP results above are additional restricted policy results. They do not identify $D-I$ for unmatched menus. The proofs condition on a finite model, additive local gains, frozen outside opportunities and an exact episode. They do not prove optimality of the raw GP policy with cross-site learning, overlapping HV areas, approximate screening and replanning. Charge these errors or narrow the claim explicitly. If the paper requires the original continuous Gaussian information law verbatim, retain its lemma and verify it independently. Neither new finite experiment is mathematically identical to that continuous law.

4. **T4, consistency and loss.** Preserve paid independent full-support square-offset audits, no job crossing budget, lock or audit, the empirical safeguard, finite-pool exhaustion handling and growing $K_B=\max(48,\lceil\sqrt B\rceil)$. On a finite lattice with stationary sampling, finite first moments, strict feasibility and reference separation and suitably separated objective order, every site receives infinitely many draws, the empirical projections shrink to truth and all relevant sites eventually fit. This gives the original almost-sure conclusion up to ties. Neither policy can interrupt an audit. Keep the finite-budget decomposition
$$
H^*-H(S\cap F)\le R_{\rm miss}+R_{\rm cert}+2(L_1+L_2)e+
R_{\rm util}+R_{\rm solve}+R_{\rm bad}.
$$
Candidate loss, missed certification, coordinate error, risk penalty, approximate solution and falsely admitted area are separate. An LP gap only addresses part of the fifth term. Training-law convergence gives no distribution-shift result or error-free fixed-size OOS classification.

## 9. Development decision and falsification

**Proceed with A first.** The direct evidence favors retention and opportunity cost over a wholesale prior rollback. B is a clean challenger if buying an alternative matters more than repeated stopping. Both require the common forecast and integration fixes. Keep the method small by retaining just the winning controller after the development comparison.

1. **Numerical prerequisites.** Resolve all mathematical witnesses against the intended experiment. Require probability conservation, equality of planned and executed transitions in the finite tree, tower identities for every forced duration, nonnegative LP gaps within floating-point tolerance and no rare-tail deletion reversals. Check fitted and fixed-state tests separately. Record ordered designs, hardware, model flags, reset/fallback causes and raw hash bindings. Replicate the first divergent step across two builds on common prefixes before interpreting controller sensitivity.
2. **Identification.** Freeze common prefixes and random streams. Cross amplitude parameterization with the deterministic branch, then enable the three variance fields individually. Compare paid-site event Brier loss, continuous CDF loss, objective errors, eligible exits and false admissions. Use existing paired evaluation data only for labels. Reject a kernel rescue if it only changes $s_l$ or raw hit times. Cross both anchor sets with the same corrected one-probe control, A and B. Measure $H=h$ versus $H=2h$ separately on the same menus. Keep the two tail endpoints as diagnostics. Do not fit the score or the selector to OOS labels.
3. **Mechanism falsification.** In RZDT2 separate missing candidates, false exclusion, admission loss and reporting loss. Reject the retention explanation if matched richer information leaves feasible-left eligibility unchanged. In Microgrid track sole-funded static eights, share of charged openings and the actual value of displaced alternatives. Reject the horizon explanation if a second feasible full job rarely changes the outside price or changes actions without improving HV and CVR. Prefer B only if the paired improvement survives its extra draw cost and the unchanged gates. The switch explanation fails if continuous shrinkage improves the prequential diagnostic while worsening true gate outcomes.
4. **Promotion requires one frozen policy.** Run seeds 100–104 only with same-build ablations, identical budgets, certified-only reporting and all frozen parent and external controls. Preserve every individual v6 comparison won, verify G1 22/22, G2 above .92 and above SAASBO, parent and the contemporaneous Hom at every budget, actual two-region counts, G3 zero joint losses in 73, strict HV and CVR wins 8/8 against Gauss, and 6/6 operational HV and utility wins against Hom. Require both null gaps below 1% with CVR at most 1%, Spectral physical RMSE at most .35/.33 and the pooled target below 100 s in addition to G4's under 150 s and at least 4×. Report equality honestly. A zero-CVR Gauss comparator makes strict superiority impossible in that cell. Do not weaken Gauss or any ablation. Require the complete independent G5 sign-offs before any release. The five reused seeds establish neither equivalence nor blind generalization.

### Dual-Model Convergence Declaration

The counts below are this review's open issues. The P0 concerns the proposed scientific claim, not a new finding of data leakage. The old numerical singleton is tracked separately.

```yaml
p0_count: 1
p0:
  - "P0-01 Continuous recourse exactness and equivalence to the delivered site update are unsupported."
p1_count: 6
p1:
  - "P1-01 Repeated scale information and the marginal zero-tilt limit require a common experiment."
  - "P1-02 Admission integration can cross the physical eligibility threshold."
  - "P1-03 ED deterministic cost, trend and uncertainty calibration remain unresolved."
  - "P1-04 Anchor sensitivity, retention and displaced opportunities need matched tests."
  - "P1-05 Tail selection and strict Gauss superiority are unverified."
  - "P1-06 Source reconstruction, fitted fixture portability and trajectory divergence remain open."
p2_count: 2
p2:
  - "P2-01 Singleton deletion at zero baseline can underflow."
  - "P2-02 Correct the inversion split and distinguish first hits from retained certification."
new_direction_proposed: true
disagreement_status: "Partial agreement. The regressions are real. Prior-only, abandonment-only and unconditional OptAnchor or AlwaysTilt remedies are unsupported."
goal_achieved: false
verdict: HOLD_CONFIRMATION_PROCEED_V7_DEV_ONLY
blind_split: KEEP_300_319_SEALED
```

