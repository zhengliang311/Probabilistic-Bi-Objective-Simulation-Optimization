# SCAP-HetKG | Gate A decision and R3.1 research build

**30 December 2026 · Operations Research, Simulation Area · HOLD Gate B and Stage-2B**

Retain **Immediate SCAP-C** as the single research baseline. Keep Horizon as the frozen high-performance comparator. My recommended diagnostic diff is **SCAP_R3_1.patch**. It makes two assumptions testable within 1,099 core lines. The local results below rule it out for a full lease. The second implementation also fails. No policy in this review merits promotion. No recommendation uses case identity, hindsight labels, a tuned $q$ cap, a reduced .75 threshold or a hard pair quota.

## 1. Evidence and decision

I compared [build 042b1ef](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/042b1ef16bca389867afbfdc20df479ea1ab57a9) and [HEAD f56d77c](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/f56d77c2bc6631bf03a4029fb82ae50e85035937). The workflow changes leave the solver intact. The attached audit and two summaries match the repository copies. I checked the two source digests, certificate counts, dev IDs, method scope and all 100 summary records. I did not remerge remote shards or independently recertify raw receipts. Eight original Immediate local controls reproduced the published per-seed utility, displayed HV and CVR within $10^{-8}$. These include all five Microgrid histories, RZDT2 104, Nonlin 103 and ED 102.

| Evidence | Gate A cells | Mean Full − NoCross | Minimum leave-one-ID-out | Positive seed averages | Spectral share of net gain |
|---|---:|---:|---:|---:|---:|
| Original Immediate | 1/6 | +.029859 | +.019267 | 4/5 | 74% |
| Original Horizon | 3/6 | +.020721 | +.006330 | 3/5 | 67% |
| Fixed alternative, local | 2/6 | −.002775 | −.006754 | 2/5 | — |
| Adaptive, local | 0/4 completed full cells | +.014617 | +.005305 | 3/5 | 67% |

All four paired columns use the same three heterogeneous cells and all 15 pairs per design. Five positive overlapping leave-one-out means can coexist with adverse individual seeds. Removing Spectral gives +.011756, +.010115 and +.007183 for Immediate, Horizon and adaptive. The two original controls also yield large **homogeneous** gains of +.031833 and +.070512. Sharing can improve a common scale and alter allocations. None of these comparisons identifies a partition premium or completes Gate C.

Horizon has the best original Spectral, null and ED results. Its Spectral utility .516544 is numerically close to .5168. There is no equivalence test. The seven reported splits pool outputs. The zero infeasible-singleton telemetry is available on the four synthetic cells, covering 20 Full histories per planner. The operational fields are missing. Immediate supplies the cleaner equal-cost comparison, larger robust contrast, positive six-cell worst deletion against R2-A, and smaller shortfalls on the two discovery tests. Its first action at identical states and draws is effectively independent of the remaining budget once at least two calls are available. Do not claim a horizon advantage for it. A per-cell switch would invalidate the selection.

## 2. Microgrid | Score the right quantity

In **variance_event.py 325–362**, **runner.py 86–112**, and **acquisition_report.py 194–238**, the solver freezes a one-call Gaussian exceedance forecast $g$, then scores every event bit. Its empirical forecast is $(g+c)/(1+m)$ on positive spread, where $c$ counts past singleton innovations beyond the current threshold. Both forecasts receive the same numerical clip. If $c=0$ the empirical value is $g/(1+m)$. If $c>0$ the discrete contribution can be large even when $g$ is tiny. A single global quantile of that innovation pool then alters a **latent design-feasibility** calculation, the proposal screen and the margin tangent. Predictive log loss does not validate this transfer.

I decomposed $L_G-L_T$ using the exact frozen forecasts. The last two columns partition the same gain by a different criterion.

| Immediate seed | Total nats | New | Paid | Gaussian at clip | Count zero | Count positive |
|---|---:|---:|---:|---:|---:|---:|
| 100 | 81.962 | 21.274 | 60.688 | 0 | −5.154 | 87.115 |
| 103 | 27.191 | 7.089 | 20.102 | 0 | −.861 | 28.052 |

Paid pairs alone contribute +56.255 nats on 100. This refutes the specific 82-nat clipping account. It does not rule out coarse discreteness, near-extreme interior forecasts, or concentrating evidence on a few repeatedly visited sites. On 100 the 120 singleton residuals comprise 12 initial, 76 optional openings and 32 revisits. Six initial triples and 331 pairs account for the other 680 calls. A standardized forecast error includes trend error and prediction uncertainty. It need not have the physical noise distribution even with many singleton observations.

**Frozen terminal intervention.** I used the original Immediate states, retained the guard and DP, forced the indicated critical value at full weight, and evaluated the union of the resulting reports on the same 1,000-scenario development bank per seed after the trajectory ended. Empty reports have CVR one under the evaluator.

| All five archives | Positive HV | Mean utility | Mean CVR |
|---|---:|---:|---:|
| Actual | 3/5 | .004771 | .400000 |
| Gaussian only | 4/5 | .005343 | .456667 |
| $q=2$ | 4/5 | .005714 | .266667 |
| $q=2.2$ | 4/5 | .005788 | .266667 |

At 2, the reported +.014499 and +.005493 recoveries on 100 and 103 reproduce. At both 2 and 2.2, seed 101 has zero feasible HV and utility −.012832, and 104 has CVR one third. Replacing only the two empty reports while leaving the other three untouched gives the favorable arithmetic. A declared empty-report fallback would be a distinct rule. Its five-seed retrospective performance would not certify future risk. A universal cap, an empty-report exception chosen after inspection and a closed-loop rerun are three different experiments.

## 3. Allocation | Which call actually lost value?

In **variance_event.py 119–135, 264–272**, route C centers standardized features by cell and uses a fitted inverse Hessian. With $a_i=16\exp(x_i^\top\theta)/(T_i+16\exp(x_i^\top\theta))$, the planning covariance has entries $L_{ij}=a_i a_j x_i^\top\Sigma x_j$. Standardization with an unchanged coefficient prior changes the prior over functions. Ill-supported, high-leverage directions can move many sites. The size of $L$ alone is insufficient to diagnose excess spending.

In **acquisition_report.py 70–169**, the gradient is used to compute a relaxation gap after allocation. The live greedy comparison with $v_i=M_{ii}+t_i^2L_{ii}$ uses

$$
d_{ij}^{(1)}=\frac{M_{ij}^2}{M_{jj}+\nu_j},\quad
d_{ij}^{(2)}=\frac{M_{ij}^2}{M_{jj}+\nu_j/2}+\frac{t_i^2L_{ij}^2}{2+L_{jj}},\quad
S_{jr}=\frac{D_j+\sum_i w_i(\sqrt{v_i}-\sqrt{[v_i-d_{ij}^{(r)}]_+})}{r}.
$$

The pair already pays twice. Discovery $D_j$ counts each sampled newly covered cell once. Risk weights use the full rectangle at every design. Near-duplicate frontier sites can therefore multiply the apparent benefit of a shared update while adding almost no area. The old Immediate KG exchange compares only the same block size every fourth optional step. It cannot veto an expensive pair in favor of two singles. These are plausible mechanisms. Simultaneous policy changes are insufficient for a causal attribution to $L$.

**Nonlin.** Immediate averages 62.6 pairs, or 25.04% of calls. They comprise 17 mandatory pairs, 15.2 optional opening pairs and 30.4 repeat pairs. The remaining 66.6 repeat calls are singles. Horizon averages 177.2 pairs, or 70.88%. A repeat call and a call in a pair are overlapping categories. In normalized area, Immediate Full versus NoCross loses .005768 in discovered area, recovers .010855 in reduced feasible omission and .003490 in lower failed-only charge. Net gain is +.008577. The NoCross archive .9859 is a valuable counterexample to the search policy. It does not establish that removing repeats will improve utility.

**RZDT2.** Immediate 104 has 79 distinct sites, 27 feasible on the left, maximum left probability .74801975, archive .89130 and report .49073. The .95948 archive is the five-seed mean. Even perfect selection on those archives is below .960. Horizon has fewer pairs and repeats yet loses more area, with mean archive .96499 and report .76684. Achieving .96 on those states requires recovering approximately 97.48% of the missing area. In **mean_proposals.py 201–226 and 255–291** the paid center still blends the GP with the sample average using weight $16/(16+n)$ and includes disagreement in its spread. Proposals already use feasibility in the sweep and use both report and boundary anchors. Shrinking spread at a wrongly signed margin can make the error worse. A site close to .75 deserves a value-of-information check, with no relaxation of the decision threshold.

## 4. Two executable designs and one open question

Both use Immediate and preserve the original fitted mean and variance models. After front priority, fill the paid slate by $p_i\Delta H_i$ against the report, using distance to .75 for ties. This ranks the incremental area available under perfect label revelation. The proof conditions and its limitation for noisy sampling are in the analytical note.

**Adaptive | SCAP_R3_1.patch, 1,099 lines.** With a paid-before-block flag $D$, clipped exceedance probability $g$, event bit $Y$, and $I=D1\{g\le\alpha\}$, use the following predictable odds stress.

$$
\kappa=\max\left(1,\frac{1+\sum IY}{1+\sum Ig}\right),\quad
T_\kappa(g)=\frac{\kappa g}{1+(\kappa-1)g},\quad
q=-\Phi^{-1}\left(\frac{\alpha}{1+(\kappa-1)(1-\alpha)}\right).
$$

Issue $g$ for both experts outside the band and use $T_\kappa$ for the stress expert inside. Forecasts stay fixed for the block. All eligible pair bits contribute. The positive single-observation gain is bounded by $\log\kappa$. Keep Fisher information $1/2$. For a funded pair compare its KG against two singles at equal cost. First select the opposite payment class by minimum planning loss $J([a])$, then minimize $J([a,b])$ over any second singleton. Compare the two complete prefixes under 32 common draws, execute the first block, and replan. This removes the block-size lock at comparison times. It leaves a biased search over challengers.

**Fixed | SCAP_R3_1_Fixed.patch, 1,093 lines.** Use $\kappa=2$ on all paid forecasts, equal forecasts on openings and $q=1.949112$ at .05. Replace the planning observation variance 2 by $\operatorname{Var}(\log\chi_1^2)=\pi^2/2$ in the state, gradient and both rank-one updates. Keep the same-block exchange. This moment proxy has a transparent Gaussian derivation. It is a sensitivity analysis with a prespecified multiplier.

Neither design sends a raw member of a discretionary pair to the shared calibrator. A pair $m\pm d$ can keep its mean and both labels fixed while changing its first residual. That shortcut would compromise NoCross. Both designs retain clean shared forecasting and event bits. The scorer can still concentrate on one paid site and transport its error to all designs.

| Local Full result | Adaptive | Fixed |
|---|---:|---:|
| Microgrid service / utility / CVR | 3/5 / .00532 / .517 | 2/5 / −.01952 / .700 |
| RZDT2 dual / reported HVr / CVR | 5/5 / .94362 / .086 | 5/5 / .96161 / .000 |
| Nonlin archive / utility / CVR | .97334 / .57452 / .051 | .97125 / .56737 / .065 |
| Spectral archive / utility / CVR | .95499529 / .51324 / .01964 | .94813 / .48392 / .07216 |
| Null and ED | One probe each, no cell verdict | Null passes, ED fails |

The 37 adaptive replays cover the four complete Full cells above, all 15 heterogeneous controls, null 104 and ED 102. The 50 fixed cases comprise the complete local screen. All use IDs 100–104. The adaptive contrast is +.022319 on Microgrid, −.007953 on Nonlin and +.029485 on Spectral. The Microgrid control has negative mean utility. The positive contrast coexists with failed service. The adaptive Spectral archive misses .955 by .00000471 in this environment. It fails the literal comparison and should be treated as numerically fragile. Four of ten adaptive Gaussian heterogeneous histories have a constraint split. Neither candidate preserved the joint targets. The fixed RZDT2 recovery still uses 127.8 pairs and 183.6 repeat calls. Fewer pairs are neither a necessary diagnostic of recovery nor a sufficient one across these experiments.

**Next diagnostic before any lease.** On identical closed histories, separate paid-site predictive failures from transfer to unrelated sites. Compute leave-one-site-out odds
$\kappa_{-j}=\max(1,(A-\sum_{s:x_s=j}I_sY_s)/(B-\sum_{s:x_s=j}I_s g_s))$.
Log the largest change in $q$, the contributing site's pre-block risk and the identity of reports lost under transport. Evaluate on **all** five IDs and compare site-balanced and call-weighted score differences. The next candidate should first show improvement on future paid bits at sites excluded from the fit. Keep OOS for post-closure evaluation only.

On the same decision states, log the best pair, two singles, their separate mean, log-variance and discovery terms, and the change under duplicating an identical rectangle. A principled future allocation comparator assigns each elementary cell to the best paid density, with deterministic tie division. Its area weights sum to the union and are invariant in total to duplication. Freeze weights before planning to retain the convex gap. Check ties and equal prediction rows explicitly. This is an untested single-change experiment. Factor the tail, paid-slate and pair switches one at a time at matched states before estimating any policy effect. Do not tune a multiplier until the observed winners return.

## 5. Restart contract

1. **Local build first.** Use the exact build and one patch. Reconcile the modified Event interface, tests, digest, theory annotations and new dev manifest. Require the full warnings-as-errors suite including 800 calls, Lean 4.37.1 with all 16 dependency checks, independent audit and no protected changes. Current local evidence covers patch application and reversal, hash, LOC, deterministic scripts and 16 selected direct test executions. Neither pytest nor Lean is installed in this runtime. The unchanged Lean file has 16 axiom-report targets.
2. **Gate A.** Keep the six original hurdles. Require Microgrid $U>0$, service at least 4/5 and CVR at most .25. Require RZDT2 HVr at least .960 and dual service at least 4/5. Require Nonlin and Spectral archive HVr at least .980 and .955, respectively, and CVR at most .10 on both and null. Require ED $U\ge .15$ and 5/5 service. Track 5/5 dual and .985 Nonlin as stronger targets. Require positive three-cell mean contrast, clean controls, at least one constraint crossing in ten Gaussian HD histories, and the matched unsplit replay check. Keep the original Spectral .516544/.00625 and Immediate +.029859 as preservation targets. A rounded near miss remains a miss.
3. **Gate B only after a clean pass.** Freeze one planner, routes A and C, 20 cells, five development IDs, 200 fresh records, 40 shards. Retain the CSV thresholds and tightened HV floors. Require one route with at least 13/17 wins, target 15, no standalone utility declines over 13 adjacent comparisons, positive worst seed-deletion gain against R2-A, original runtime, dual, split and mixture checks. Audit nested checkpoints, raw receipts and constraint crossings separately. Require five distinct Gaussian HD histories with constraint crossings across both families and at least five evaluable histories with positive pooled post-crossing prediction gain on fresh blocks.
4. **Stage-2B.** For a locked route compare NoCross, Hom, Raw, ZeroRep, FixedStage and ObjOnlyKG. Add a slope-preserving unsplit diagnostic, including zero-crossing histories. Keep the 11-cell sharing hurdle of +.010, all seed-deletion means positive, at least 7/11 positive cell means, no null loss above .005 and operational floors. A partition claim additionally requires +.003 on the five Gaussian HD cells versus unsplit, positive seed-deletion means and fresh-block evidence. Keep confirmation IDs 300–319 sealed.

The evidence archive includes reproduction commands, all 95 local records, both mutually exclusive diffs, a separate adaptive test migration, deterministic checks and outcome readers. The readers do not launch jobs or certify raw ledgers. A changed candidate needs a prospectively frozen digest. No repo changes, pushes or cluster jobs were made.
