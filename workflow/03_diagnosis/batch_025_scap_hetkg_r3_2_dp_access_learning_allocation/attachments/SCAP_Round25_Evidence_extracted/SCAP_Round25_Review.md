# SCAP-HetKG Round 25 | Independent Simulation Area audit

30 December 2026 · Development seeds 100–104 only · No Slurm jobs · No confirmation runs

**Hold Linux Slurm Gate A.** Both original DP4c policies pass five of six cell tests on this Linux host. The additional horizon-endpoint policy repairs RZDT2, but no tested policy meets the release conditions. I am withholding the release diff. The most useful finding is that an efficient paid alternative appeared on all 341 late slates of three weak histories and never reached direct action comparison. The diagnosis requires both a nomination test and a longer-horizon valuation.

## 1. Evidence and accounting

I checked the two attachments against [the Round 25 folder at fd00c45](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/fd00c45eb2d2fe981772808fa677ccf02fa0206d/workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation). Both matched byte for byte. The GitHub comparison from c41900a has 112 changed files confined to the workflow. I used a local reconstruction of the relevant repository files and independently compared the five Python modules and Lean source with [042b1ef](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/042b1ef16bca389867afbfdc20df479ea1ab57a9/s_hetmoo_2026/s_hetmoo_scap). Core hash c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2. I made no changes to the pinned solver or remote branch.

The four committed experiment JSONs have 150 + 270 + 55 + 55 = 530 unique scored runs, 275,000 calls and 180,831 recorded plans. They include 380 Full, 90 NoCross and 60 NoSplit trajectories. All 13,496 recorded NoCross discretionary-pair diagnostics show zero off-site variance change. Each NoSplit run has zero accepted splits and retains four slopes per channel. This verifies ledger consistency within its recorded fields. It cannot independently attest to unrecorded cluster activity. The 54,497-plan minimum of $-6.51\times10^{-19}$ concerns the first 150 runs. The minimum over the 530 is $-3.47\times10^{-18}$.

**Fresh execution.** Linux x86-64, glibc 2.41, CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, both OpenBLAS libraries 0.3.30 SkylakeX with one thread. I used the repository's source generators, held the simulator streams and banks fixed, enabled warnings as errors and wrote fresh independent result rows. Engineered cases use the same post-trajectory OOS convention, 1,000 draws per reported design. This is a local replay on the requested package versions. The actual Slurm binary environment and time per run remain unverified. Workers shared a throttled host, so these times should not support speed claims.

The new ledger contains **155 scored trajectories**. I ran all six Full cells for the original c32 and c64, all 25 matched controls for c64 and all five RZDT2 histories for j64. The j64 build already violates the physical-line condition by two lines and fails RZDT2. I also tested eight experimental variants, using RZDT2 as the first screen. This count includes each unique fresh policy–cell–mode–seed result once. Additional fixed-action assays, 12 prefix replays and instrumented repeats on three histories carry no extra evidentiary weight as independent seeds.

### Recomputed contrasts from the committed trajectories

| Policy | Generated LOC | Gate A cells | $D_X$ | Minimum LOSO | $D_P$ | Minimum LOSO |
|---|---:|---:|---:|---:|---:|---:|
| DP4c_Union_K2 | 1,099 | 5/6 | .011891 | .009071 | .001183 | **−.000220** |
| DP4c_K2_64Anti | 1,099 | 5/6 | .029333 | .024868 | .003582 | .001409 |
| DP4j_SplitNom_64Anti | **1,102** | 5/6 | .024654 | .012773 | .013209 | .002228 |

All comparisons use the arithmetic mean over seeds and the designated cells, with each leave-one-out fold dropping the same seed across all cells. At 64 draws the three individual $D_X$ means are .014587, .021277 and .052134. The actual individual minimum folds are **.008779, .014158 and .035637**. The 64-draw $D_P$ seed vector is (.002761, .002780, .000094, 0, .012276). Seed 104 accounts for 68.5% of the net across the five entries. For DP4j the share from seed 103 is 86.5%, two pooled seed contrasts are negative, and Spectral alone has minimum $D_P=-.000275$. Aggregate positivity and broad stability are different claims.

NoCross removes discretionary contrast transfer, retaining site means, local variance evidence and the inherited common information. The future log-variance covariance is diagonalized for learning. The discovery draws still use the shared dependence. NoSplit retains slopes and suppresses split screening from initialization. The contrasts estimate total effects of changing policies on this fixed development panel. They include the induced changes in future locations, refreshes, decisions and report composition. A matched seed provides a useful coupling. Multiple later decisions change after a split, so the effect of an individual decision remains unidentified. No statistical confirmation follows from selecting among 16 arms on the same five IDs. Six arms have complete panels.

## 2. Linux replication

| Cell | c32 Linux | c64 Linux |
|---|---:|---:|
| Microgrid 800 | Pass · U 0.007892, 4/5 positive, CVR 0.20000 | Pass · U 0.010940, 5/5 positive, CVR 0.00000 |
| RZDT2 300 | Pass · rep 0.969245, 5/5 dual, CVR 0.00000 | **Fail** · rep 0.852076, 4/5 dual, CVR 0.03399 |
| Nonlin 500 | **Fail** · arch 0.979109, CVR 0.06667 | Pass · arch 0.986307, CVR 0.06742 |
| Spectral 500 | Pass · arch 0.967528, U 0.520640, CVR 0.02737 | Pass · arch 0.967680, U 0.518248, CVR 0.00564 |
| Null 800 | Pass · U 0.530155, 0 split(s), CVR 0.00000 | Pass · U 0.528686, 0 split(s), CVR 0.00000 |
| ED 300 | Pass · U 0.177823, 5/5 positive, CVR 0.06154 | Pass · U 0.172490, 5/5 positive, CVR 0.00000 |

All original c64 Microgrid, ED and Null reports retained zero CVR. The two HD cells retained eight constraint splits in total. One Nonlin run has CVR .29167, while the mean passes. The original c32 differs from its committed Full metrics on 8 of 30 rows and c64 on 5 of 30, using a $10^{-10}$ comparison tolerance on utility, HV, CVR and archive HV. This tolerance is used only to describe drift. Every original j64 RZ metric matches within it. That arm reaches .849735 and 4/5 dual. The 32-draw failure on Nonlin and the 64-draw failure on RZDT2 survive the change of platform.

### Fresh c64 paired controls

| Utility effect | Linux mean | Minimum LOSO | Seeds 100, 101, 102, 103, 104 |
|---|---:|---:|---|
| DX MG | +0.014415 | +0.008779 | +0.03696, +0.00046, +0.01184, +0.00375, +0.01906 |
| DX NL | +0.018628 | +0.010847 | -0.01285, +0.03809, +0.04975, +0.00412, +0.01402 |
| DX SP | +0.052175 | +0.035688 | +0.01685, +0.01265, +0.00477, +0.11812, +0.10849 |
| DX pooled | +0.028406 | +0.023710 | +0.01365, +0.01706, +0.02212, +0.04200, +0.04719 |
| DP NL | +0.004656 | -0.001175 | -0.00523, +0.00000, +0.00053, +0.00000, +0.02798 |
| DP SP | +0.000604 | -0.000488 | +0.00497, +0.00182, -0.00034, +0.00000, -0.00343 |
| DP pooled | +0.002630 | +0.000218 | -0.00013, +0.00091, +0.00009, +0.00000, +0.01228 |

Eight of the 55 c64 rows changed numerically, including three controls. All 2,318 logged NoCross pair checks again showed zero off-site drift. With $\Delta$ denoting Full minus control, the identity $\Delta U=\Delta\text{discovered}-\Delta\text{omission}-\Delta\text{charge}$ holds for all matched HD rows. For Spectral against NoCross the three contributions are $+.005173,+.012828,+.034174$. Roughly 65.5% of the gain comes from a smaller charge for infeasible coverage. Nonlin's largest contribution is $+.011392$ from reduced omission. This supports a claim about the utility of learning shared variance in decisions on these histories.

The partition result is much more fragile. Seed 104 contributes **93.36%** of the pooled net $D_P$ on Linux. One seed is negative and one exactly zero. Each HD cell separately has a negative worst deletion fold, even though the pooled minimum clears zero. The pooled gate passes as specified. An assertion of stable gains from partitioning across individual problems is premature. The NoSplit rows with no split in Full have identical block counts and utility. The observed partition effect concerns the entire downstream path after activating a split.

The code's cell tests are conjunctive. Microgrid needs positive mean utility, CVR at most .25 and at least four positive HVs. RZDT2 needs mean reported HVr at least .960 and at least four dual reports. Nonlin and Spectral require mean archive HVr of .980 and .955 respectively, with CVR at most .10. Null requires CVR at most .10 and zero splits on every channel. ED needs mean utility at least .15 and five positive HVs. Numerical decisions use unrounded values. A zero-size report counts as CVR one. A dual report requires each side to add positive feasible area.

## 3. What the DP result establishes

**The value recurrence is sound.** A maximum-density pivot of an optimal strict antichain resolves the middle rectangle. Its two residual strips are independent strict subproblems for this valuation. Conversely each combined pivot construction yields a lower bound on the value of that chain. Equality follows by induction. Filtering columns over the union of eligible draws is safe with the per-draw gate still active. Geometric ties remain incompatible. The proof supplement gives the recurrence and domain.

I independently enumerated strict antichains on 672 draws over 28 geometries with ties, negative corners, threshold neighbors, empty sets and points beyond the reference. Maximum error against both solvers was $2.78\times10^{-16}$. Explicit cell backups agreed with both nomination scopes on 810 cases to $2.78\times10^{-16}$. Twenty-four funded plans and 720 feasible alternatives satisfied the supporting-plane check. Direct rank-one and rank-two learned covariances matched up to $3.33\times10^{-16}$.

The original 3,392 draw-level checks comprised 320 synthetic draws plus two disagreement actions per fork at two depths and 64 common draws. My extended replay matched all 12 fork signatures and compared **every one of the 772 actions at both depths on all 64 draws**, or 98,816 values. The maximum absolute discrepancy from the existing full solver was zero. The largest change in a sampled action score relative to the committed platform was $2.36\times10^{-9}$ or less. The separate original 320-draw fixture also returned zero discrepancy.

I reproduced mean sampled KG₁ regret .002363734 for DP1_union, .005768638 for O1_exact, .006026736 for O2_exact and .006656923 for O2_all. The original five-state probe selected **access**. Its twelve-state regret was .016242313. The 12 selected disagreements come from six cell–seed pairs. These are informative comparisons conditional on disagreement, without an out-of-sample oracle guarantee. The F2 follow-through count is one of 23. That measures actual reuse at the next optional block and does not value the option to replan.

**The revelation formula is a local proxy.** It is exact for a frozen witness and a per-cell winner contest. The maximum discrepancy from exact one-label information in the recorded 386 sites is .333172. The proxy and the union-discovery term can credit the same fresh opportunity. For a single fresh unit rectangle with $p=.6$ they sum in expectation to $1.2$. Design deduplication must precede the winner contest. Independent tie copies can change aggregate mass. The appropriate geometric ceiling is the union area, which can exceed one for negative coordinates.

**The cost and horizon audit changes interpretation.** Both c policies take the highest proxy gain per call for each paid status and cost. The greedy leader ordinarily duplicates one of the four winners. All 449 logged comparisons in the three independently traced c64 histories have at most four distinct nominees. DP4j instead nominates paid choices using paid-only weights with no discovery credit. Its all-slate leader can add a fifth distinct entrant.

The original 32-draw c harness evaluates two identical blocks at all horizons and divides by $r$, including when $2r>H$. The common factor two usually cancels in ranking, except for the fallback threshold. The endgame information is still infeasible. The same single-block denominator affects how the audit's KG₄ values should be interpreted. Divide them by four for a per-call comparison. The 64-draw c and j harnesses correctly use $k=\min(2,\lfloor H/r\rfloor)$ for eligible actions and divide by $kr$. In the deterministic comparison fixtures 12 of 44 c32 scored plans exceeded the remaining horizon. There were zero such prices for c64 and j64. This concerns forecasts, with actual execution charges reconciling.

The KG estimator uses 16 or 32 independent antithetic pairs. It reoptimizes the exact **paid-slate** value conditional on each simulated margin vector. It does not integrate the full solver dynamics, recompute the objective geometry, anticipate a tree split, or execute both priced blocks. Computation of the score conditional on a draw is exact. Its expectation is sampled. Changing random consumption in this implementation also changes later proposals.

## 4. RZDT2 has three distinct failures

### 4.1 The physical model reverses the asserted direction

The [generator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/fd00c45eb2d2fe981772808fa677ccf02fa0206d/s_hetmoo_2026/benchmarks/synthetic_suite.py#L86-L94) gives

$$
\mu_G=.04-(u_1-.5)^2,\qquad \sigma_G=.015\exp(2(1-u_1)+.5u_3).
$$

The variance ratio at the left and right endpoints holding $u_3$ fixed is $e^4=54.598$. The left side is **noisier**. At $u_3=0$ its endpoint chance margin is about $-.0277$, versus $-.1853$ on the right. The true log variance is affine in $u_1,u_3$. Seed 104 retained both active axes in its unsplit constraint model. Parameter error and adaptive data concentration remain possible.

Setting coordinates two through five to zero weakly improves both objectives and feasibility at any first coordinate. On this slice the feasible first-coordinate indices are 0–4 and 78–100. Exact front HV is .974393. The right-only HVr ceiling is .598521. The seed 104 value .587270 is near this ceiling.

### 4.2 The mean gate cannot be fixed at one seed

The archived c64 seed values are (.858592, .970742, .896359, .953611, .587270). To pass with only the last value changed would require **1.120697**. Even setting that value to one gives .935861. Using the actual archive ceiling gives .934384 approximately. On Linux c64 the same perfect replacement gives only **.934622**. For j64 a perfect seed 101 alone gives .934550. In the 80 recorded RZ histories, 28 of 67 without constraint splits already reach .96 individually, and 3 of 13 with a constraint split fall short. These observations refute necessity and sufficiency. They do not estimate an effect conditional on splitting.

### 4.3 What happened at the paid site

At seed 104, design 35 is $(0,0,0,0,16)$ on the integer grid. Its $n=19$ includes **nine** within-block contrast degrees. The forecast uses $(T_i+16v_{\rm shared})/(K_i+16)$, so the shared variance weight is $16/25=.64$. The weight $16/35$ belongs to the mean blend.

| Terminal quantity | Local replay |
|---|---:|
| Constraint truth / sample mean / fitted mean | −.21000 / −.20210 / −.19829 |
| Fitted mean SE | .02554 |
| True / ordinary sample SD | .11084 / .11585 |
| Shared / blended fitted SD | .14598 / .13362 |
| Gaussian integrated feasibility / final feasibility | .25212 / .24025 |
| Stress odds / critical value | 1.05043 / 1.66743 |
| Plug-in blended variance, holding fitted mean | .18598 |
| True mean alone, retaining variance quadrature | .36054 |
| True point variance alone, retaining fitted mean | .71964 |
| Both true values, retaining fitted mean SE and stress mixture | .85077 |

The truth substitutions were made only after optimization to diagnose the frozen state. Substituting a point variance removes dispersion in the variance integral, so compare the .71964 with the .18598 plug-in figure as well. There is moderate variance inflation and a consequential mean error. Correcting either alone in this calculation leaves the score below .75. The 0/19 event count gives probability $.95^{19}=.37735$ at the violation boundary under a fixed design. The one-sided 95% fixed-sample exact upper endpoint is .14587. Neither calculation provides a post-selection coverage guarantee.

### 4.4 Nomination, allocation and geometry

From 100 paid calls onward, c64 seed 104 had 107 optional decisions. Design 35 appeared in the slate 98 times and entered **zero** direct comparisons. The all-zero design 23 appeared 107 times and was also never nominated. At least one left action scored above $10^{-12}$ on 70 decisions. Ten left actions were chosen, seven of them pairs. In 35 of the final 51 decisions from call 200, a left action still scored positively and two left pairs were taken. A claim that every left action had zero KG would miss both the filtering stage and cross-site gains.

For a fixed action and margin let $d=K_{ii}-K'_{ii}>0$. The conditional probability of crossing eligibility in the planning model is

$$
\Phi\left(\frac{\Phi^{-1}(p_i)\sqrt{K_{ii}}-\Phi^{-1}(.75)\sqrt{K'_{ii}}}{\sqrt d}\right).
$$

This can be tiny. At $p_i=.24025$ and $d/K_{ii}=.1$ it is about $10^{-5}$. A zero sample is plausible. Eligibility is only one step toward positive incremental report value. Other sites' correlations can also produce nonzero KG.

On seed 100 the left was chosen 113 times out of 125 late decisions, and on 102 it was chosen 95 times out of 109. Seed 100's site 47 already had $p=.82398$. The DP preferred 44 with $p=.97634$. Seed 102's exact all-zero design 18 appeared in 109 late slates and never entered the KG menu. A response that increases left pair volume indiscriminately is poorly targeted.

There is a sharp geometry bound. With the entire true right front and just one left point at $u_1=0$ and $s=\sum_{j>1}u_j$, the best attainable HVr is

$$
.5985213358+.78\, [ .5-2.25s ]_+/.974393.
$$

This is only .710591 for site 35, .872692 for seed 100's selected site 44 and .926726 for seed 102's selected site 52. An all-zero left point instead permits .998771. An efficient left representative has much higher value than an arbitrary left admission.

**Frozen post-run score interventions.** Holding all other scores and the coalesced geometry fixed, I set one previously observed, truly feasible site's score to one, re-solved the full report and evaluated it against the synthetic truth. The empirical switching score below is the infimum giving a strict gain above $10^{-12}$ in the frozen DP value, computed by bisection. All solver calls were complete before these interventions.

| Seed and site | Late slate appearances | Late menu appearances | Current score | Switching score | HVr with score one |
|---|---:|---:|---:|---:|---:|
| 100 · 18 | 125 | 0 | .33331 | .75000 | .986287 |
| 100 · 47 | 28 | 8 | .82398 | .91656 | .968045 |
| 102 · 18 | 109 | 0 | .41045 | .75000 | .970251 |
| 104 · 23 | 107 | 0 | .14968 | .75000 | .987519 |
| 104 · 35 | 98 | 0 | .24025 | .75000 | .699340 |
| 104 · 37 | 107 | 29 | .15577 | .75000 | .982467 |

The same efficient design appears as site 18, 18 and 23 on the three histories. It was present on **341 of 341** late slates and **zero** direct menus. The three single-site interventions on this design would lift the local five-seed mean from .852076 to .972444. This is a diagnostic for where information might matter. It uses perfect information, leaves other scores unchanged and pays no acquisition cost. No solver sees a site ID or that coordinate as a special case. Site 37 on seed 104 illustrates the second filter. It reached 29 late menus and was chosen zero times.

### 4.5 What a different nomination could actually buy

Keeping all other margins fixed, a site can be priced even when omitted from the live menu. I cloned the c64 comparison RNG before the actual choice and used its identical draws to price the diagnostic site. I verified that the original choices and best prices reproduced exactly. The diagnostic never affected the history. The three sites were identified retrospectively and are unsuitable as policy inputs.

| Seed | Pair eligible states since call 100 | Highest unselected paid $I_i$ | Highest unweighted upside | Pair KG₂ wins | Pair at $\lfloor H/2\rfloor$ wins |
|---|---:|---:|---:|---:|---:|
| 100 | 125 | 0 | 125 | 21 | 27 |
| 102 | 108 | 0 | 108 | 1 | 19 |
| 104 | 106 | 0 | 101 | 0 | 19 |

A win requires the price per call to beat the original menu maximum and reach $10^{-12}$. The last two columns force a hypothetical price for the diagnostic site, irrespective of its nomination. They are counts on the original histories. Once an intervention changes the first action, the later states need not occur. They cannot be added as utility.

This separates two filters. Probability-weighting the nomination effectively vetoes this high-upside option. Even if nominated, it only beats the live menu on 22 of 339 pair-eligible steps at the short price. On seed 104 its two-block pair score is positive on 62 of 106 opportunities but wins none. A tail probability can thus matter greatly to ranking even when the estimated score is positive.

## 5. Controlled design tests

All new variants inherit the c64 generator, paid prequential odds, the variance estimator, all split channels, structural proposal rules and the terminal .75 eligibility rule. Each changes the planner globally without supplying problem identities, analytical outputs, oracle indices, evaluation bank values or per-case parameters. They use no new budget caps or replication quotas. The diagnostics target the observed failure on a reused development sample. I stopped further screening after a decisive cell failure in a scheduled set. Only the scheduled tests in the evidence are scored. Unrun cells remain unknown.

| Linux RZDT2 | LOC | Archive | Report | Dual | CVR | G splits | s104 report |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original c64 | 1099 | 0.98282 | 0.852076 | 4/5 | 0.03399 | 0 | 0.58727 |
| Interval two | 1097 | 0.98775 | 0.885919 | 4/5 | 0.00000 | 1 | 0.99037 |
| Separate streams | 1098 | 0.97905 | 0.858851 | 4/5 | 0.00000 | 0 | 0.98325 |
| Funded multiplicity | 1097 | 0.98341 | 0.803495 | 3/5 | 0.00000 | 2 | 0.55402 |
| Leader bridge | 1100 | 0.98566 | 0.933526 | 5/5 | 0.05217 | 0 | 0.97495 |
| Feasible 32 | 1097 | 0.97879 | 0.969245 | 5/5 | 0.00000 | 2 | 0.96486 |
| Paid challenger 32 | 1100 | 0.98063 | 0.963631 | 5/5 | 0.04000 | 3 | 0.96437 |
| Paid challenger 64 | 1100 | 0.98741 | 0.950069 | 5/5 | 0.02500 | 1 | 0.98946 |
| Upside endpoint 64 | 1100 | 0.98047 | 0.973784 | 5/5 | 0.04589 | 1 | 0.98928 |

1. **Interval two** uses the original per-optional-step counter. Even steps start at zero and adjudicate by c64. Odd steps execute the first greedy action. This retains the one-step proxy leader, and it changes subsequent consumption of the common proposal RNG. It cures 104 but loses 101. It does not implement a true long-horizon exchange.
2. **Separate streams** retains the proposal generator and spawns independent discovery and comparison streams. This is preferable for attribution of changes in Monte Carlo sample size. It also loses 101. Stream separation has no anti-starvation theorem.
3. **Funded multiplicity** prices $k_h=\max\{1,\#_\pi(h)\}$ copies of each nominee from the full feasible greedy plan $\pi$. A nonfunded alternative can always afford one block because the menu enforces $r_h\le H$. This is genuinely horizon-sensitive, with materially worse results.
4. **Leader bridge** retains c64 and reprices its funded leader at the actual multiplicity when the short score is nonpositive and more than two blocks were funded. It gets five dual reports. This version is sensitive to the numerical sign at zero and fails the mean.
5. **Feasible 32** prices only $k_h=\min(2,\lfloor H/r_h\rfloor)$ and divides by $k_h r_h$. It exactly preserves the observed RZ mean while Nonlin archive HVr remains .979109. Repairing the horizon alone does not buy the required discovery.
6. **Unselected paid challenger** computes, for the paid slate and current optimal witness $S$,

$$
B_i=V(P,p^{i=1})-V(P,p),\qquad i\in P\setminus S.
$$

For these sites $V(P,p^{i=0})=V(P,p)$. Therefore $p_iB_i$ is the exact one-label frozen information. Append the pair at the positive maximizer to the menu whenever a pair is affordable. One vectorized call over the paid probability array with each diagonal entry replaced by one suffices. Price the challenger by the same short Gaussian experiment as every other candidate. The 64-draw variant gains roughly .098 in mean RZ HVr over c64 but falls short of .96. The 32-draw variant clears RZ, then misses **ED** at .144501 utility despite 5/5 positive reports, and **Nonlin** at .977868 archive HVr with .05310 CVR. Its paid slate is nonempty by construction. A standalone zero-paid use would require a guard.
7. **Upside with a horizon endpoint** uses the same $B_i$ with the probability factor omitted only for nomination, preserving the probabilistic valuation. If $H\ge2$, price the challenger pair at $k=\lfloor H/2\rfloor$ using the same draws. Retain the greater price when the standard menu already priced this pair. This is an open-loop endpoint with per-call normalization and one executed block. The possible lengths are fixed before simulation. The policy has no interface to the diagnostic site identities. This **1,100-line** version passed RZDT2 with .973784 reported HVr and 5/5 dual. It improved all five realized RZ reports, but mean CVR increased from .03399 to .04589. Seed 104 reached .989276 with zero splits and CVR .18182. Nonlin also passed, with .986813 archive HVr, .609966 utility, .03571 CVR and three constraint splits. **ED failed both conditions** with .142874 utility, 4/5 positive and .34343 CVR. On ED seed 102 the new rule paid for 81 distinct sites, spent 165 calls on discretionary repeats and returned an empty report. Original c64 paid for 90 sites, spent 151 calls on repeats and reported one design. This is evidence of an opportunity cost. The changed trajectories do not isolate its cause.

## 6. Recommendation before further compute

**Keep c64 as the reference and the upside rule as a diagnostic.** The strongest objection is that a search over policies on five reused random-number streams can generate attractive point estimates with no stable allocation principle. Replicating the same seed on a second platform tests portability, not generalization. No single failure is excused by a positive average elsewhere. A per-case switch between the successful arms would also consume the diagnostic information as an input. The current evidence warrants one prespecified falsification experiment, without a cluster lease.

**Use a common continuation.** At a frozen history with horizon $H$, let $a$ be the ordinary short-price leader and $b$ the maximum-upside unselected paid pair if affordable. For each first block $h\in\{a,b\}$, construct a deterministic feasible completion $n_h=e_h+\pi_h(H-r_h)$ using the same greedy marginal rule initialized with $e_h$. Use the same draws for both completions. Compare
$$
\widehat{\Delta}_{b,a}=\frac{1}{B}\sum_{j=1}^{B}\big[V(P\cup O(n_b),p'_{b,j})-V(P\cup O(n_a),p'_{a,j})\big],
$$
where $O(n)$ contains all new sites opened by that completion. Keep the geometry, covariance, and posterior approximation fixed exactly as for the short KG. Execute only the first block, retaining $a$ on ties. Count any idle residual explicitly with zero gain. When the two completions have the same counts, the difference must vanish under a common canonical covariance factor. This test compares equal remaining budgets and makes opportunity cost observable. It still values open-loop completions. A comparison is uninformative when the greedy completion always absorbs either first block. Log this degeneracy rate. Use either a separate comparison stream after choosing $a$, or bounds simultaneous over all possible leaders when draws are reused. This is a future design, with runtime and generator line count unverified.

First measure the fraction of histories where the challenger changes the completion, the opportunity cost in fresh sites, the paired price difference and the first paid report lost or gained on fixed ED and RZDT2 histories. Predeclare one version before new trajectories, then run the two failure cells as a stop screen. Only survivors justify a complete matched Gate A replay and new controls. Keep all diagnostic site identities and OOS truth outside the policy. A policy must earn its own contrasts.

For numerical portability, pin Python, NumPy, SciPy, both BLAS builds, thread counts, CPU dispatch, compiler and source hashes. Save the exact initial design and generator states. Record the slate of integer designs in canonical order, the QR rank and pivot permutation, basis, projected score numerators and denominators, selected axes, refresh call index, panel memberships, signed test slack, report IDs, planning covariance spectrum, comparison menu and signed price gaps. Diff the first discrepancy before divergent trajectories. The reported ED axis 18 to 24 event occurred on an earlier trajectory. It does not establish the cause of every divergence here.

A stable sort only resolves exact ties. For nomination, remove exact duplicate columns and exact aliases first. When forward error intervals for projected scores overlap, recompute that comparison in a deterministic higher-precision reference or fall back to a documented canonical representative of an unresolved equivalence class. Preserve integer-design and action-cost keys. A tolerance-based pairwise comparator can be nontransitive. Keep the physical feasibility test, .75 eligibility and gate inequalities unchanged. Explicitly version any change in tie handling, covariance factorization or RNG indexing and rerun matched arms. The rank-two representation in the proof supplement preserves each action's marginal Gaussian experiment, although it generally changes common-random-number coupling.

The baseline tests directly reference the old residual history and previous signatures of Event.observe, Plan and Plan.compare. Port those fixtures to assert the new behavior while retaining the protected solver, budget and guard invariants. The proof supplement identifies the scope of each theorem and the change to the comparison error bound. The Lean file matches the build hash, with 16 printed targets. This review did not run a new Lean kernel check or the complete pytest suite. No claim of 16 new policy proofs follows from source identity.

**Release boundary.** Require the same physical source hash, at most 1,100 lines, six of six cells, at least one HD constraint split, no Null split, the fixed-action NoCross test, and both pooled means and all their seed-deletion folds strictly positive on one Linux panel. Keep the bank, budgets and development IDs fixed. There is no rounding exception, no borrowing an ablation from another policy, and no inference from a Windows contrast to a changed Linux path. Keep confirmation IDs sealed.
