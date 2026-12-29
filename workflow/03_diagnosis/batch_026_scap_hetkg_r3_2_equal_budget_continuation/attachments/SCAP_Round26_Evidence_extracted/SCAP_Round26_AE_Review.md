# SCAP-HetKG Round 26 | Simulation Area review

30 December 2026 · Independent Linux audit · Development seeds 100–104 · No lease

**Ruling. Keep the original Part 2 failure. Preserve ContQ as a comparator.** I recommend a separate descriptive assessment of the frozen version if the project will use it to evaluate the scientific value of shared variance estimation. I would register that assessment before testing a new live policy. Keep the formal Part 3, Gate B, Slurm and confirmation closed.

The central finding is a distinction between finding a site, making its feasibility score high enough, and choosing it from the eligible set. On the ten fresh runs, the largest RZDT2 allocation shift occurred during short KG comparison. Nearly all the loss from the paid archive to the report arose before final antichain selection. The combined evidence changes what a repair should target.

## 1. Evidence and integrity

I checked the [Round 26 folder](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/51f29c17c7338f53e5195f217f884769c864f23b/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation), its two scripts, the committed Part 2 JSON, all three attached reports, the [recorded design](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/51f29c17c7338f53e5195f217f884769c864f23b/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/01_part2_predeclaration.md), and [roadmap §5](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/51f29c17c7338f53e5195f217f884769c864f23b/workflow/ROADMAP.md#L162). The three supplied reports match the GitHub files. The comparison from fd00c45 has 219 paths, all in workflow. The five source modules and Lean file agree byte for byte with the copies checked against 042b1ef in the previous review. I made no changes to the branch or pinned solver.

The [commit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/51f29c17c7338f53e5195f217f884769c864f23b) introduces the declaration and results together. The declaration has a date. Its specification matches the candidate. I cannot establish the before-run timestamp independently from that commit. The raw Part 1 JSON referenced in the report is also absent from the changes. I reconstructed the diagnostics from the Linux histories. Neither point is evidence of misconduct. For the next protocol, publish the candidate hash, test, environment and stopping rule in a separate prior commit or timestamped immutable receipt, then preserve the raw rows.

### 1.1 What was executed

The evidence is from Linux x86-64, CPython 3.12.16, NumPy 2.3.5, SciPy 1.17.0, OpenBLAS 0.3.30 SkylakeX, one BLAS thread per worker, assertions enabled, Python warnings treated as errors. This was a local reconstruction of the relevant repository files. I used four workers. Timings under instrumentation are unsuitable for a speed comparison.

- I called the original Part 1 replay on ten same-platform c64 records. I also rechecked the three targeted histories with extra counts of singles and pairs. These observations are repeated diagnostics on the same histories.
- I called the original Part 2 run_one on exactly ten Full tasks, with read-only observers. I explicitly bypassed the saved-results and automatic continuation logic in lines 350–404 of [run_part2_contq.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/51f29c17c7338f53e5195f217f884769c864f23b/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/run_part2_contq.py). These are fresh evaluations, with 300 calls each. Budget conservation, the mandated schedule and post-run evaluator were retained. The standard B=46 preflight and intervention fixtures are diagnostics outside the ten scored rows.
- A subsequent playback consumed the already recorded responses in order. Every original action, cost and terminal probability was reproduced before any alternative was priced. The alternative made no live choices. No ContQ Part 3 trajectories were submitted, no Slurm jobs were submitted, and no confirmation data were accessed.
- I compared the historical R2 values and the six external methods using the [R2 development summary](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/51f29c17c7338f53e5195f217f884769c864f23b/workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/stage2a_r2_results/stage2a_r2_summary.json). No baseline was rerun. A GitHub snapshot alone cannot attest to unrecorded activity elsewhere.

### 1.2 Source and random-number fidelity

| In-memory file | Physical lines |
|---|---:|
| runner.py | 186 |
| acquisition_report.py | 299 |
| variance_event.py | 340 |
| mean_proposals.py | 270 |
| __init__.py | 5 |
| Total | **1,100** |

ContQ manifest **5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909**. I reproduced compilation of the generated source. The complexity claim concerns the five generated modules under the Round 25 whitespace convention. The harness, diagnostics and source generator are excluded. The 1,099 figure in the motivation was a projection.

The label uses the maximum positive unweighted endpoint improvement on unselected paid sites, with lexicographic integer-design ties and a guard for zero paid sites. Prefix updates consume both the actual mean precision and pair contrast precision. Both completions spend exactly H discretionary calls. A pair costs two. The challenger gets $k=\max(1,\lfloor H/4\rfloor)$ pairs if affordable. It spends $2k$ calls, which need not be exactly half of H. For H=2 it spends the whole horizon. The algorithm executes just one block. Its termination threshold remains .75 and the comparison tolerance is $10^{-12}$.

I independently reproduced 18/18 smoke completions, 10 forced prefixes, 5 child draw blocks, the twin-count identity and the seven fixed-action NoCross checks. In all ten scored paths the child state tracked a separate generator initialized from the same seed hierarchy. Every continuation left the parent generator state unchanged. Every nondegenerate difference reproduced on the shadow child, and equal-count ties drew nothing. The short menu scores also reproduced on copied parent draws. The comparison does not consume extra parent draws. Once a different action changes a trajectory, future slates, dimensions and draw consumption can change. There is no guarantee of a persistent common parent path across algorithms.

Two limits matter. First, the NoCross fixture forces choices and checks a controlled change in discretionary pair spread. It cannot establish the sign of the causal policy contrast or cover every endogenous choice. Second, the exact DP is a numerical valuation of frozen geometry, admission and a specified Gaussian experiment on a slate. It does not anticipate updates in proposals, fitted objectives, slopes, trees or stress odds. The original gradient bound applies to the unforced greedy objective only. No fresh Lean or full pytest run was made.

## 2. Part 1 reproduced with an operational correction

[run_part1_diagnostic.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/51f29c17c7338f53e5195f217f884769c864f23b/workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/exp_cont/run_part1_diagnostic.py) uses a separate generator keyed by seed and optional step. The same 32 vectors and negatives reprice all completions at that state. The seed key omits the cell, and the live stream skips noncomparisons and ties. Consequently Part 1 estimates properties of that design on fixed histories, with no draw-by-draw prediction of Part 2.

| Diagnostic | Committed panel | Independent Linux |
|---|---:|---:|
| Optional decisions | 1,582 | 1,581 |
| Pair-affordable | 1,574 | 1,573 |
| Positive upside | 1,549 | 1,548 |
| Exact-cost completions | 9,294 | 9,288 |
| Paired comparisons | 7,745 | 7,740 |
| Equal-count comparisons | 950 | 947 |
| Maximum absolute gap on equal counts | 0 | 0 |

The ten Linux records matched their own c64 references exactly in all non-time fields. RZDT2 seed 103 changes materially relative to the committed c64 platform. Minor continuous telemetry differences also occur for ED. The different decision count is consistent with this history change. No duplicate slate entries were observed.

| Linux fixed-history result | ED | RZDT2 |
|---|---:|---:|
| One pair, positive differences | 231/812 | 203/736 |
| Q, positive differences | 41/812 | 216/736 |
| Q, positive despite identical first actions | 0 | 11 |
| Q, different first actions and positive difference | 41/804 | 205/713 |
| Q, positive above two paired SE on different actions | 0/804 | 17/713 |
| Q, mean difference over all nominated states | −.005083 | −.000840 |
| Q, mean net fresh openings displaced | .860 | .918 |

The logged positive-Δ rate is a valid comparison of planned completions. It includes $a=b$ if the rest of the completion differs. Part 2 explicitly skips $a=b$. The ratio using switchable states is 5.64 on Linux. The diagnostic separation survives. The 5.89 headline uses all nominated states on the committed platform. Differences in eligibility measure a marginal simulated score crossing .75. They do not imply strict-DP inclusion, coverage gain or physical feasibility.

I would retire my previous one-pair proposal for these low-probability challengers. **On all 334 late origin-nominated comparisons on seeds 100, 102 and 104, the forced pair was followed by zero additional pairs and zero singles at the same design.** The low marginal priority is sufficient to produce abandonment on these histories. The effect is local to these comparisons. The generic greedy algorithm can and does revisit some other forced nominees.

The excess draw-level eligibility was .342 percentage points for one pair and 7.873 for Q. Q had 109 positive differences, 88 on seed 100. All 12 that exceeded two paired SE came from seed 100. The mean Q difference on those 334 states was still −.000951. These facts support testing the mechanism. They do not select a generally optimal horizon share. Q was selected after several diagnostic comparisons. Its prefix fraction is a design choice even though it was fixed before the documented trajectory test.

With frozen plans, define $Y_j$ as the average of the two antithetic value differences from normal vector $j$ and its negative. The reported SE uses the 32 independent pair averages correctly under the working model. For union area $A$, each $Y_j\in[-A,A]$. Conditional on the state and plans, Hoeffding gives
$$
\Pr(|\bar Y-E\bar Y|\ge t)\le 2\exp[-32t^2/(2A^2)].
$$
The two alternatives intentionally share draws. The $2\,SE$ indicator is descriptive. Decision histories are serially dependent. Only five development seeds underpin these counts. Multiplicity and reuse of the same histories preclude confirmatory significance claims.

## 3. Part 2 and the practical meaning of the miss

| Seed | ED utility | RZDT2 paid feasible HVr | RZDT2 eligible feasible HVr | RZDT2 report HVr | RZDT2 repeat calls |
|---|---:|---:|---:|---:|---:|
| 100 | 0.256404 | 0.990834 | 0.939988 | 0.939988 | 210 |
| 101 | 0.130840 | 0.989813 | 0.944936 | 0.944936 | 202 |
| 102 | 0.230168 | 0.976194 | 0.938469 | 0.938469 | 202 |
| 103 | 0.184336 | 0.985254 | 0.979020 | 0.978167 | 183 |
| 104 | 0.153361 | 0.991830 | 0.991132 | 0.991132 | 191 |
| **Mean** | **.191022** | **.986785** | **.958709** | **.958538** | **197.6** |

All 10 utility and HVr results matched the pushed values within $1.12\times10^{-16}$. The largest non-time telemetry discrepancy was $5.92\times10^{-12}$ or less. All discrete outcomes agreed. ED had five positive reports and mean CVR .040. RZDT2 had five dual reports and mean CVR .031765. The exact RZDT2 mean was .9585384312230064. Its shortfall was .0014615687769936, or .14616 percentage points. The correct published result remains **one of two cells passed**.

| Policy | ED U | RZDT2 U | RZDT2 HVr | RZDT2 repeat calls |
|---|---:|---:|---:|---:|
| Best of six external methods by mean U, SAASBO-cMOO | .164613 | .483686 | .930591 | — |
| R2 SCAP-C, historical | .193640 | .520594 | .964137 | 79.6 |
| c64, Linux | .172490 | .459635 | .852076 | 137.8 |
| Upside endpoint, Linux | .142874 | .524878 | .973784 | 183.0 |
| ContQ, Linux | .191022 | .517206 | .958538 | 197.6 |

ContQ beats the six external comparators in point estimates on both cells. R2 SCAP-C has slightly higher mean utility in both. Differences in versions and platform prevent attributing the R2 contrast to replication count. Its telemetry records 33.8 KG comparisons per RZDT2 run, compared with 152.6 short decisions for ContQ. Numerous other differences remain.

**Use the right reference.** ContQ gains .105224 HVr against committed c64 and .106462 against Linux c64. Of the Linux gain, .003960 comes from additional feasible archive coverage and .102502 from shrinking the archive-to-report gap. The latter is 96.28% of the gain. Seed 104 supplies 75.87% of the net Linux improvement. The paired RZDT2 HVr gain remains positive on every leave-one-seed-out fold, with minimum +.032112. The absolute ContQ mean over those folds spans .950390 to .963556, with three of five at or above .960. These are sensitivity checks on the same five seeds.

ED gains .018532 over c64, winning three of five paired utility differences. Its mean utility remains at least .174676 under deletion of one seed, but the minimum paired gain over c64 is −.013854. The operational evidence does not support a general dominance claim.

### 3.1 Separating discovery, eligibility and selection

In post-run evaluation only, let $F$ be the truly feasible set, $D$ the paid archive, $E$ the paid sites with score at least .75 and $S$ the selected report. For each collection $T$ write $H_T=HV(T\cap F)/HV^\star$. Since $S\subseteq E\subseteq D$,

$$
1-H_S=(1-H_D)+(H_D-H_E)+(H_E-H_S).
$$

| Mean loss on RZDT2 | HVr | Interpretation |
|---|---:|---|
| Discovery | .013215 | True front coverage absent from the archive |
| Eligibility | .028076 | Paid feasible coverage excluded by current scores |
| Selection | .000171 | Remaining loss from the eligible set to the report |
| Total | .041462 | Difference from the feasible reference |

The last term includes fitted-objective and decision effects. It is not a numerical DP error. The eligibility term accounts for **99.40% of the archive-to-report gap**. This does not imply that making the rule more permissive would improve utility. It ignores the infeasible designs such a change might admit. Keep .75 unchanged. The reported miss equals 5.17% of existing omitted feasible area, an accounting comparison without a cost-free recovery guarantee.

### 3.2 The key correction to the forensic narrative

The coordinates below are post-run truth checks only. For seed 100 the first reported right design had first coordinate 83. Three exact right-axis alternatives had already been visited.

| First coordinate, remaining coordinates zero | Site | Paid calls | Terminal score | Paid slate appearances | Short-menu appearances | Upside nominations |
|---|---:|---:|---:|---:|---:|---:|
| 79 | 31 | 1 | .18584 | 90 | 1 | 0 |
| 81 | 26 | 5 | .57895 | 124 | 4 | 0 |
| 82 | 45 | 1 | .71590 | 24 | 0 | 0 |
| 0 | 18 | 34 | .29523 | 155 | 3 | 143 |

For seed 101 the exact 78 and 79 designs were also paid, with scores .52025 and .65447. For seed 102 the exact 79 and 82 designs both passed and were reported. Seed 100's entire discovery deficit is only .009166. A right-side discovery deficit of .025 would contradict the archive ceiling. Missing a right-axis representative **from the report** is compatible with the observed values.

As an upper-information diagnostic, I re-solved the terminal problem after setting just one observed site's score to one. At seed 100, site 31 alone changes the feasible HVr from .939988 to .966532. The origin alone gives .959154. These substitutions were outside the solver. They ignore acquisition costs and yield no implementable performance prediction. Admitting all already paid true right-side sites to the feasible union would gain .032755 on seed 100, .008158 on seed 101 and zero on 102. The corresponding left-only gains are .019250, .037190 and .037725. The gains can overlap. The mechanism differs across seeds.

## 4. Where the repeat calls originate

There are 30 initialization calls and 24 mandatory calls per run, leaving 246 optional calls. On RZDT2, 988 of the 1,230 optional calls went to repeats, or 80.33%. The 54, 60 and 57 unique sites on the first three seeds correspond to 24, 30 and 27 discretionary openings beyond the initial and mandatory locations. The all-seed mean is 63.8 unique.

| First-action selector on the very same states | RZDT2 paid | ED paid |
|---|---:|---:|
| Initial greedy plan | 119/763 | 41/868 |
| Short c64 comparison | 573/763 | 373/868 |
| Actual ContQ | 594/763 | 402/868 |

The transition from greedy to short is the major change. On 468 RZDT2 decisions the greedy leader was fresh and short KG chose a paid site. Only 14 went in the opposite direction. The continuation can replace the leader by a paid pair only. It has no way to restore a discarded fresh alternative.

Exactly 71 of 689 checked RZDT2 comparisons switched, over 763 decisions in all. There were 45 same-action skips and eight identical-count tests. On ED the figures were 37 of 857 checked over 868 decisions. The RZDT2 switches displaced 10 fresh singles, 11 fresh pairs, 16 paid singles, and 34 paid pairs. Therefore the same-state increment in repeat costs was
$$
2(10+11)+16=58.
$$
The sum of the short leaders' repeat costs on these states was 930, versus 988 executed. Of the 988, **846** came from short leaders retained without reversal and 142 from changed actions. These are two compatible decompositions. Replacing an already planned pair by another pair consumes two repeat calls but adds zero instantaneous repeat cost. Average repeat calls differ from standalone Linux c64 by 59.8 per run. Only 11.6 of that difference appear as direct same-state cost changes. The remainder reflects the altered histories and number of decisions, without identification of a counterfactual causal path.

### 4.1 Assessing whether incumbents were already eligible

Classify each optional repeat by its score immediately before the block. Count the whole block at that score. A design is currently dominated here if an eligible paid slate member weakly improves both fitted objectives and strictly improves at least one.

| Seed and site | Terminal calls | Optional repeats | Repeats when eligible | Repeats while in the current report | Repeats while dominated by this test |
|---|---:|---:|---:|---:|---:|
| 100 · 23 | 68 | 66 | 26 | 26 | 0 |
| 100 · 40 | 43 | 41 | 25 | 23 | 0 |
| 100 · 36 | 30 | 28 | 20 | 20 | 0 |
| 101 · 47 | 38 | 36 | 31 | 29 | 0 |
| 101 · 54 | 32 | 30 | 29 | 29 | 0 |
| 101 · 34 | 30 | 29 | 11 | 11 | 8 |
| 102 · 49 | 51 | 49 | 22 | 14 | 0 |
| 102 · 34 | 40 | 39 | 10 | 0 | 0 |
| 102 · 43 | 33 | 32 | 5 | 5 | 0 |

The concentrations are real. On seed 100 the three sites accounted for 135 optional repeat calls, 71 while eligible. On seed 102 the respective numbers were 120 and 37. Across all five runs only 407 of 988 repeat calls began eligible, 373 began in the report, and 16 met the current slate dominance test. A true terminal dominance relation, a noisy posterior ranking and simultaneous eligibility are different events. With equal true first coordinate, site 40 weakly improves the first objective and strictly improves the second relative to site 23. The online policy lacks that truth.

The origin has genuine finite-sample uncertainty. On seeds 100–102 the sample sizes are 34, 44, 30, while within-block contrast degrees are 17, 20, 15. Under the local blend their shared variance weights are 16/33, 16/36 and 16/31. The ordinary sample SD cannot by itself explain the integrated feasibility forecast. Seed 104 had sample SD .12191 above truth .11084 yet scored .98447, aided by its favorable sample mean −.23551. The policy also integrates fitted mean uncertainty, log-variance uncertainty and any stress correction. No inference from these adaptively stopped sample SDs establishes systematic variance bias.

### 4.2 Why the algorithm produces the pattern

1. **Proxy ownership.** An incumbent covering a large cell without backup has local revelation mass $p_i-(4p_i-3)=3(1-p_i)$ for $p_i\ge.75$. At .88 this is .36, however little direct two-block report improvement remains. Its covariance links can also yield legitimate information about other sites. The nominee is the best proxy within its class. It is not an exhaustive search of actions for the exact KG.
2. **Access diluted by the pricing horizon.** With $P$ the paid slate and $P_h$ the accessible set after opening the target, the expected short price has numerator
$$
[V(P_h,p)-V(P,p)]+[E\,V(P_h,p')-V(P_h,p)].
$$
The first term is earned once. Dividing the sum by $kr_h$ when $k=2$ prices the new site as if it had to consume the second block. Replanning after the first block can forgo that second purchase. The scoring model updates only chance margins, keeping objective geometry fixed. A fresh observation may be valuable for its future objective fit and for generating neighbors, which this price does not capture. A high nominal discovery score can thus lose to repeated near-boundary information.
3. **Asymmetric reconsideration.** The only independent challenger is the single highest unweighted paid endpoint. An extreme low-probability site may occupy the nomination for many steps. In the seed 100 table this is directly observable. Scoring the leader against that one site at longer depth cannot recover the whole range of promising right-side designs.
4. **Receding-horizon inconsistency.** A completed plan paying for many pairs can win, yet the next comparison restarts. Its funded tail does not bind the next choice. This is a useful forecast, without a guarantee of actual certification or monotone terminal performance.

The exact DP acts downstream of these effects. Relaxing the admission cutoff or introducing an island quota would bypass the intended comparison.

## 5. Path A | One equal-budget competition with endogenous depth

**Status.** A concrete research candidate is supplied as R26_PathA.py in the bundle. It uses no benchmark identifiers, new free horizon fraction, paid-call quota, feasibility relaxation, truth or OOS input. It preserves the three split channels and the existing threshold. The inherited 64-draw numerical resolution and comparison tolerance remain. The exact generated source occupies 1,100 physical lines, with manifest **9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328**. This is a separate in-memory prototype. I would not merge it or claim six-cell preservation.

### 5.1 Depth from the value function

Retain all first-block c64 nominees, the original greedy leader and the maximum-upside unselected paid pair. Give every candidate a full greedy completion after one forced block. Also evaluate an endogenous longer prefix of the challenger within the same comparison. The resulting shortlist replaces the short-winner veto and the separate Q comparison.

For an unselected paid site $i$ let $B_i=V(P,p^{i=1})-V(P,p)>0$ and $A_i$ be the area of its rectangle. Fix all other marginals and set $W_i(u)=V(P,p^{i=u})-V(P,p)$. For the current strict report with cell density $[4p-3]_+$,
$$
[B_i-4A_i(1-u)]_+\ \le W_i(u)\le B_i[4u-3]_+.
$$
Indeed the old witness remains available. No value is gained at $u\le.75$. Monotonicity and the $4A_i$ coordinate Lipschitz constant give the lower bound. The upper bound follows from convexity on the chord from .75 to 1. The value is convex because for fixed geometry one can maximize over all chains with individual negative densities replaced by zero and drop any zero contributors. This argument is for frozen other marginals only.

Under the working Gaussian model the residual marginal variance after k pairs at i is
$$
s_k^2=\frac{M_{ii}}{1+2kM_{ii}/\nu_i}
   +t_i^2\frac{L_{ii}}{1+kL_{ii}/2},\qquad
p_k(z)=\Phi\!\left(\frac{\sqrt{s_0^2-s_k^2}\,z-g_i}{s_k}\right).
$$
The formula follows from the rank-one precision updates for the mean and log variance. The implemented planning model has positive mean jitter. Evaluate $k=1,\ldots,\lfloor H/2\rfloor$ when a pair is affordable. With $J=64$ inherited from comparison resolution, choose the smallest maximizer of
$$
\frac{1}{2kJ}\sum_{j=1}^{J-1}
\left[B_i-4A_i\{1-p_k(\Phi^{-1}(j/J))\}\right]_+.
$$
The sum divided by J is a lower Riemann sum for the expected scalar lower envelope, using zero at the left endpoint. Monotonicity bounds its integration error by $B_i/J$. This bound does not control the approximation gap to the true correlated value. When all sampled lower bounds vanish, the prototype includes the full feasible endpoint alongside the one-pair prefix. That fallback is an explicit design decision. It can be common on rare events and is not a claim about the optimal depth. Evaluating every feasible k in this one-dimensional proxy costs $O(JH)$. Only one extra completed allocation is priced for depth.

### 5.2 Decision changes and common cost

Let $S$ be the current paid witness. For each positive-density coverage cell divide its area among tied top owners in $S$. Set $\lambda_i$ to four times i's total assigned area. An opened set $P'\supseteq P$ always has the option of retaining the chain and dropping members with negative density. Consequently
$$
R(P',p')=V(P',p')-\lambda^\top(p'-.75)\ge 0,\qquad
\lambda^\top(p-.75)=V(P,p).
$$
The centering term is affine. Under coherent Gaussian marginals $E p'=p$, its expectation is the same baseline for every plan. In the implementation, inverse-normal clipping may shift that baseline slightly, still identically across actions in exact arithmetic. Positive-semidefinite factorization and roundoff require numerical checks. With no owner or decision change and the same affine face, the centered value is zero draw by draw. The antithetic probability average by itself lacks this property because the inverse-link update is nonlinear. Centering does not guarantee smaller variance in every state.

For each prefix, spend its actual cost and complete to H with the common greedy rule. Compare the Monte Carlo mean of $R$ on one independent block of 32 normals and their negatives shared by the entire menu. Use the same canonical count-based covariance root and exact inside valuation. All denominators H are identical. Break near ties in favor of the initial greedy first action, then integer design and cost and prefix length. Execute one block. The proxy used to select k never sees these scoring draws. Conditional simultaneous bounds must cover every candidate in this finite menu. The legacy convex certificate remains attached to the initial unforced plan. No Bellman or policy-improvement theorem is claimed.

### 5.3 Results of fixed-state tests

The prototype passed the inherited fixed-action NoCross fixture. Independent numerical checks covered 400 menus, 1,470 feasible completions, 3,840 support-plane evaluations, 6,464 endpoint bound evaluations and 192 scalar covariance checks. Maximum affine anchor error was $1.11\times 10^{-16}$.

For all 1,631 recorded decisions I priced the prototype after exact playback. It used the original first-stage state and a fresh child stream independent of current scoring inputs under the specified pseudorandom model. These are **alternative first choices on old histories**. No alternative prefix was deployed. In particular, sums of hypothetical costs across old histories are not new budget-feasible trajectories.

| Fixed-state statistic | RZDT2 | ED |
|---|---:|---:|
| Original short paid first actions | 573/763 | 373/868 |
| Short menu with centering alone, matched original draws | 558/763 | 365/868 |
| Original executed ContQ paid first actions | 594/763 | 402/868 |
| Path A paid first actions | **337/763** | **435/868** |
| Original paid to alternative fresh | 323 | 205 |
| Original fresh to alternative paid | 66 | 238 |
| Alternative prices / duplicate count vectors | 4,411 / 886 | 5,134 / 801 |
| Winning multiset also generated by another first action | 189 | 144 |
| Longer b prefix strictly beat its one-pair version and won | 95 | 37 |

The paid-choice change survives removing the tied winning multisets. The RZDT2 comparison becomes 445 to 295 of 574. ED becomes 326 to 423 of 724. Centering by itself accounts for relatively little movement. On RZDT2 the origin was the available paid challenger 444 times, with 68 corresponding pair choices under ContQ and 69 under the alternative. On ED the alternative adopted its generic challenger 171 times compared with 44 under ContQ. The selected long depth hit the full affordable endpoint in 468/734 RZDT2 and 666/864 ED nominations, including cases with just one affordable pair. The lower approximation can be conservative. Long-prefix value can also include gains from other designs. **The direction is promising on RZDT2 and risky on ED.** No guarantee of ED utility at least .17, Microgrid delivery, nonlinear discovery, spectral recovery, Null control or positive matched contrasts follows. The one-upside nomination bottleneck may persist even if paid share falls.

A fresh test of A should be registered once. Use ED first with the proposed .17 research requirement and five positive reports, then RZDT2 with the original .960 and four dual requirement. Record the performance, threshold-crossing decomposition, full-depth frequency and exact-count tie rate. If either fails, stop. If both pass, require a fresh matched complete panel, positive pooled $D_X,D_P$ with all seed-deletion folds positive, at least one HD constraint split, zero Null splits and all existing cell rules. No contrast may be transferred from c64 or ContQ. Do not use the five IDs to choose another prefix fraction or tune an endpoint fallback.

## 6. Path B | Keep the gate and separate the scientific question

**Yes to a separate descriptive profile, no to reopening Round 26 Part 3.** If the only decision is permission to release, the value of those 45 runs is zero under the existing rules. If the decision is whether the ContQ architecture deserves to remain a scientific comparator, the evidence has value. The mechanism changed enough to affect variance learning and split opportunities. The old c64 partition premium was concentrated in one seed.

A defensible protocol follows.

1. Mark the original Round 26 outcome immutable. Record a prospective roadmap amendment describing the new estimand as the total effect of shared discretionary variance information and adaptive splitting under unchanged ContQ on a reused five-seed panel. Preserve the original predeclaration and 1/2 result. Record that the new study was authorized after observing the failure.
2. Freeze the ContQ manifest, seed set, environments, bank IDs, six cell rules and all comparators. Use the ten Linux records from this audit only with matching provenance and runtime. Otherwise replay the full 55 together. The 45 incremental runs are four Full cells times five, three NoCross cells times five and two NoSplit cells times five. No Slurm or confirmation access is needed. Keep the original flag and ledger unchanged, and separate the descriptive driver from the conditional runner.
3. Use a separate analysis driver and immutable output folder. The stock prepare routine accepts a cached manifest and does not establish execution-platform identity. Its Gate A comparator uses the committed c64 records. Use all 55 same-platform Linux c64 rows for a Linux comparison and keep Windows as a separate sensitivity exercise. Record action hashes, first divergence, source and numerical environment per row.
4. Compute $d_{X,s}$ by averaging Full minus NoCross utility over Microgrid, Nonlin and Spectral. Compute $d_{P,s}$ over Nonlin and Spectral against NoSplit. Include every seed, including zero-split histories. Report means, the five paired values, same-seed-deletion folds, per-cell effects and contributions from discovery, omission and charge where identifiable. NoCross tests discretionary transfer with inherited information retained. NoSplit tests the whole trajectory effect of enabling partitioning with slopes intact. Neither is a conditional effect of one particular split.
5. Publish every result, including failures. Regardless of the outcome, the original policy's maximum descriptive Gate A score is 5/6 on this Linux panel. Positive findings support mechanism development only. They cannot trigger a cluster lease or turn a predeclared failure into a pass.

**Editorial treatment.** The .001462 miss is small on the HVr scale and decision-relevant by contract. RZDT2 leave-one-out values straddle .960. Neither five reused seeds nor their dependent folds demonstrate population equivalence, inferiority or noninferiority. If the scientific target is practical competitiveness against R2 or the external methods, establish a meaningful utility-based estimand and a prospectively justified margin on independent data before testing it. Do not derive that margin from this miss.

## 7. Dual-model convergence declaration

| Field | Assessment |
|---|---|
| P0 | 0 blocking code, leakage or ledger defects established within the audited scope. The failed performance gate remains binding. |
| P1 | 3 issues. Correct the discovery and eligibility attribution. Address the short-pricing imbalance and one-way nomination. Separate any later profiling protocol from the original failure and preserve pre-run provenance. |
| P2 | 2 issues. Report switchable denominators and marginal eligibility accurately. Retain complete Part 1 telemetry, platform-specific references and explicit measured LOC. |
| new_direction_proposed | yes |
| disagreement_status | minor |
| goal_achieved | no |
| verdict | strategic_fork |

I agree with the execution stop. I disagree with the claim that the principal right-axis representatives were never visited. I would use the descriptive profile to establish the transfer and partition evidence first, and treat Path A as a single subsequent falsification candidate. Neither architecture qualifies for release.
