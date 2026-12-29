# SCAP-HetKG Round 24 | Independent decision and mechanism audit

**Decision on 30 December 2026 — hold the Slurm gate.** Preserve Immediate C, the .75 admission threshold, the existing e-test spending rule, the slope-preserving control, the zero-propagation intervention and the current six outcome criteria. Use CombinedAdaptive as the empirical reference. P4 is the strongest partition comparator on this panel. The evidence does not authorize combining the winning cells of different policies.

## 1. What was verified

I compared [042b1ef](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/042b1ef16bca389867afbfdc20df479ea1ab57a9) and [c41900a](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/c41900a46b522efaa5ac76b61a3eada4a0ccec10) through GitHub. No changed path in the comparison is under s_hetmoo_2026. The five-file LF source digest is c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2. All three supplied reports matched the committed copies byte for byte. I checked the [solver sources](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/042b1ef16bca389867afbfdc20df479ea1ab57a9/s_hetmoo_2026/s_hetmoo_scap) and the [Batch 024 harnesses](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/c41900a46b522efaa5ac76b61a3eada4a0ccec10/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics). The large single-line Exp A event JSON did not transfer through the connector. My Exp A assessment uses its script and report. I did not rescore its 2,969 bits.

Three audit qualifications matter for a paper.

* **Run accounting.** The four B/C JSONs contain 355 + 150 + 110 + 10 = 625 unique arm–cell–mode–ID records, comprising 375 Full, 210 NoCross and 40 NoSplit. The A script schedules 20 frozen histories and 60 closed-loop rows, with 10 of those rows reused. This gives 70 nominal main optimizer executions in A and 695 summing across A/B/C, before auxiliary probes and any inter-experiment reuse. The master count of 680 needs a manifest reconciled by execution ID, configuration digest and parent ID. It is not a count of independent samples. I did not infer a seed breach from this discrepancy.
* **Panel shape.** All six ownership-by-exchange combinations are available on Nonlin, Microgrid and RZDT2. P2 was pruned before Spectral, ED and Null. Five combinations have six-cell outcomes, and only four have the two-cell NoSplit panel. No full $F1\times M1\times$ ownership factorial was run. Keep missing cells missing. The latest tables use controls on three heterogeneous cells. A full release screen should restore the original matched null control too.
* **Tail evidence.** M0 earns .256098 versus .281168 nats per eligible bit for M1. These are stress-expert forecasts with the target site left out of the **tail update**, conditional on an existing GP and policy history. Microgrid contributes 2,547 of 2,969 bits. The maximum .062959 is the largest signed decrease in the M1 critical value, holding the mixture weight fixed. It is not a two-sided refit of the GP, calibration, mixture and actions. Nine unchanged reports out of ten are strong evidence against a single upward contaminant explaining the two empties. They do not establish transportability. With the same F1, F2 and O1_exact allocation rules, replacing M0 with M1 moves ED utility from about −.147 to +.198. Preserve M1 for controlled allocation experiments. Keep log loss and utility separate.

## 2. What the ownership score actually optimizes

Let $P$ be paid slate IDs, $V$ the entire slate, $S^*$ the DP-selected paid antichain and $C$ an elementary cell of area $a_C$. Write $\pi^D_{iC}$ for the equal shares of sites attaining the highest feasibility probability among members of $D$ covering $C$. Set all shares to zero on an uncovered cell. Define

$$
A_i^D=\sum_C a_C \pi^D_{iC},\qquad
w_i^D=c A_i^D e^{-z_i^2/2}/s_i,
\quad z_i=g_i/s_i,\quad
s_i^2=M_{ii}+t_i^2 L_{ii}.
$$

The implementation uses zero weight at zero spread and clips probabilities in the Gaussian embedding. O1 uses $D=P$, O2 uses $D=V$. Each cell's information weight is assigned once over its corresponding union. The current code permits negative objective coordinates. A union need not be bounded by one in general.

For fixed geometry and a fixed report $S$, the sharp score integrates the maximum covered density $q_i=(p_i-.75)/.25$, with zero for uncovered cells. At stable maximizers $A_i^S/.25$ is its derivative in $p_i$. Under $p_i=\Phi(-g_i/s_i)$, holding $s_i$ fixed, the absolute margin derivative gives $c=1/(.25\sqrt{2\pi})=1.59576912$. Equal shares at true ties give a subgradient. Sharing within a numerical band is an approximation. The forecast-spread factor in the planning objective is a local proxy. The coefficient alone does not make it an exact value of information.

In particular, neither O1 nor O2 generally differentiates $W^*$. O1 uses all paid slate rectangles, including currently ineligible ones, and O2 additionally prices unpaid options. Consider a paid design at $(0,0)$ with density .1 and one at $(.5,.5)$ with density 1. They cannot both be selected by the strict-antichain DP. $W^*=.25$ while the cellwise maximum integrates to .325. The first design has ownership .75, yet its local derivative in the optimized score is zero. Conversely, pricing only the current optimal report can strand an undiscovered or just-ineligible island.

For a purchase at $j$ of cost $r=1,2$, let $\nu_j$ be observation noise and define

$$
d_{ijr}=\frac{M_{ij}^2}{M_{jj}+\nu_j/r}
+\mathbf1_{\{r=2\}}\frac{t_i^2L_{ij}^2}{2+L_{jj}},\qquad
G_{jr}^{D}=\frac{D_j}{r}+\frac1r\sum_i w_i^D\left(s_i-\sqrt{[s_i^2-d_{ijr}]_+}\right).
$$

Here $D_j$ is the remaining sampled discovery mass. These are finite reductions at the allocation state. The code's gradient is used for its supporting-plane gap. An unpaid $j$ can have substantial value under O1 **even when $D_j=0$**, because it predicts paid margins through $M_{ij}$ and $L_{ij}$. Under O2 the same site can gain information credit on new territory and displace a paid owner on overlap. Discovery does not change on a fixed state when only ownership changes. Conversely a new site's information can be valuable before admission. Neither suppressing all of it nor always treating its rectangle as a current recommendation is a dominance argument.

For two actions $a,b$ at fixed state and scope, the score difference is $\Delta D+c\Delta R$ using per-call terms. The coefficient changes the winner exactly when $-\Delta D/\Delta R$ lies between the two coefficients, subject to the tie rule. Changing scope changes $\Delta R$ itself. On the same O2 geometry, switching to unit scale reduces the information term by 37.33% relative to exact scale. It leaves the discovery term untouched.

## 3. The empirical separation

Hold F1, M1 and F2 fixed. First vary only scope, then only scale. These are five-seed, within-platform means recomputed from the committed records.

| Quantity | Paid, exact | All, exact | All, unit |
|---|---:|---:|---:|
| Microgrid utility | .005663 | .006464 | .011513 |
| Microgrid CVR | .300 | .400 | .000 |
| Microgrid distinct sites | 221.4 | 215.4 | 261.4 |
| RZDT2 archived HVr | .989352 | .976293 | .987076 |
| RZDT2 reported HVr | .972684 | .949481 | .865224 |
| RZDT2 repeat calls | 172.8 | 148.2 | 124.8 |
| ED utility | .197700 | .148370 | .070900 |
| ED repeat calls | 119.2 | 87.4 | 79.4 |
| Spectral utility | .519856 | .519298 | .522579 |
| Nonlin archive | .976423 | .974498 | .976186 |
| Nonlin CVR | .018526 | .070762 | .110965 |

The ownership-only step worsens Microgrid CVR. Its recovery occurs on the scale step. The second RZDT2 step **improves** archived HVr by .010783 while increasing omitted HVr by .095040, yielding a .084257 loss in the report. This strongly implicates certification and retention. The ED pattern is consistent with loss of revisit value, though the optimization histories also change. Spectral performs well in all three. Switching F2 on at exact versus unit O2 changes the utility treatment effect by +.144742 on ED and −.014072 on Microgrid. The two choices interact.

The 15 initial Base-state probes illuminate duplication. O1_exact and O2_exact agree on 14 of 15 original actions, and unit O1 and O2 agree on all 15. The duplicate perturbation flips 2/13 in-budget Base targets, or 4/15 including two replacements, and zero ownership actions. Those probes alone cannot explain the different trajectories.

### New first-decision replays

I ran 12 Linux common-history comparisons using the original harness. Each replays a reference policy and prices the alternative at every prior optional decision on the same slate and copied draws, stopping at the first different executed action. Prices are computed before that action. This identifies a local causal change in the decision rule. It does not attribute all subsequent terminal utility to that decision.

| State | Change | First different purchase | Mechanism |
|---|---|---|---|
| RZDT2 102, 31 calls | Paid → all, exact | Paid pair → new pair | Both have zero discovery. Paid ownership falls from .30466 to .01297. The two per-call scores reverse from .103768 versus .103036 to .103508 versus .104332. |
| Nonlin 103, 30 calls | Paid → all, exact | New singleton 5 → new singleton 9 | O1 prefers .19021 discovery to .17214. O2 adds .28705 versus .49062 in new-site information credit. |
| Microgrid 102, 48 calls | Paid → all, exact | Paid pair → new pair | The competing pair gains ownership on the existing overlap. No extra union area is needed for the reversal. |
| Microgrid 102, 56 calls | All, exact → unit | New singleton 13 → new singleton 2 | Both alternatives see identical ownership and draws. Per-call scores .010093 versus .008788 become .006771 versus .007417. |
| ED 102, 30 calls | Paid → all, exact | New singleton → pair at that same site | KG exchanges the paid incumbent in O1. O2 directly funds the new pair. |
| Nonlin 103, 179 calls | Original exchange → F2 at O2 unit | New pair → singleton at that same site | Both fund paid pair 30. Both exchanges prefer site 5. Different menus commit different block sizes. |

The common-state Nonlin comparison is particularly important. The original pair scores .000273596 under 32 common draws. F2's two singles score .000460368, whereas the opposite-payment pair omitted from F2 scores .000732346. The implementation executes only the first block of the two-single plan. The second observation is uncommitted and may move after replanning. The new menu trades away a direct contrast and changes the refit, sampling schedule, split eligibility and subsequent distribution of the archive. This is a real opportunity cost under the surrogate. It is not an estimate of the terminal penalty.


## 4. Nonlin | The universal stall claim fails

P3_O2, with F1, M1 and the original immediate exchange, reaches .983023 archived HVr at CVR .039. The single-factor .984225, .9840 and .9886 come from M0 histories. In each case other parts of the architecture differ from the combined arm. Even the best single-effect contrasts cannot be added across evolving histories.

| Ownership | Original exchange | F2 | Change in distinct sites | Change in archive |
|---|---:|---:|---:|---:|
| O1_exact | .979875 | .976423 | −10.8 | −.003452 |
| O2 | .983023 | .976186 | +8.6 | −.006837 |
| O2_exact | .976666 | .974498 | +9.2 | −.002168 |

Average the matched changes in the last column across ownership rules and seeds. The result is −.004153. Seed 103 contributes **94.45% of the net loss**. The four-ID sensitivity result is −.000288. All six arms exceed .9815 when deleting that ID. Every gate decision must retain it.

At unit O2, 103 falls from .985371 to .951709 with only three fewer distinct sites. At exact O2 it loses .012229 while visiting **31 more**. Adding O1_exact to the adaptive F1+F2 model, in contrast, improves average Nonlin archive by .006235 despite losing 60 sites. Changing M0 to M1 with F1, F2 and O1_exact fixed reduces archive by .003277 but improves CVR by .1140. A blanket increase in opening frequency cannot resolve this.

F1 reprioritizes the **paid slate**, so it changes which alternatives compete for a cell and the covariance rows through which new observations can affect old sites. M1 alters both ranking and signal strength. Probabilities affect $p\Delta HV$, boundary anchors, the active owner and $g$. The interpolated critical value also enters the directional sweep and $t_i=\tfrac12 z_{\rm plan}\sqrt{\hat v_i}$. A variance update can change the preferred mean-kernel menu, rankings, available contrasts and later acquisition states. The data identify these routes in code. Estimating the three-way interaction needs the missing controlled arms. On 103 I would log the first pool losing a valuable design, then the short list, funded action and terminal retention. Score true feasible improvements only after the trajectory is closed. Do not train the policy on those labels.

## 5. Partition premium | The largest effects come from reporting

On a common area scale let $h_D$ be the archive's feasible coverage, $h$ the report's feasible coverage and $b$ the coverage attributable only to infeasible recommendations. Then $U=h-3b$ and
$$
D_P=\Delta h_D-\Delta(h_D-h)-3\Delta b.
$$
Positive omission and charge columns below mean savings. These quantities are normalized area, not HVr.

| Arm | Discovery | Omission saved | Charge saved | Full − NoSplit | Minimum ID deletion |
|---|---:|---:|---:|---:|---:|
| CombinedAdaptive | +.000931 | −.001101 | −.004571 | −.004741 | −.009193 |
| F2_O2_exact | +.000588 | −.000196 | −.003780 | −.003389 | −.006711 |
| F2_O2 | −.000150 | +.001446 | +.002041 | +.003337 | +.000337 |
| P4_O2_exact | +.000252 | +.003371 | +.007326 | +.010950 | +.001823 |

The 40 NoSplit rows retain [4,4,4] slopes. On all 23 zero-crossing histories the checked summary outcomes and allocation counts agree exactly. Across 210 NoCross records I found zero logged cross updates. The NoCross analysis identifies the total effect of discretionary variance propagation, including its effect on the policy. It does not identify the incremental value of splitting.

* **Objective 2 only, Nonlin 102.** CombinedAdaptive gains .004904 in discovery, loses .015592 in omission and .047289 in failed-only charge, net −.057978. Its archive rises from .98871 to .99658, CVR from 0 to .04. The same seed and split-count vector under F2_O2_exact yield **+.019208** on the committed histories. Equal counts do not imply equal split tests, thresholds, training sets or continuations.
* **Constraint only.** P4 Nonlin 101 gains .094917, of which .073083 is saved charge. This one run supplies 86.69% of the pooled net gain. CombinedAdaptive Spectral 101 gains .026128, mainly from .022910 saved omission. Constraint splits also lose .017662 under CombinedAdaptive and .045506 under F2_O2_exact on Nonlin 100.
* **Mixed channels.** P4 Nonlin 102 has [0,1,1]. Its .010086 is a joint effect. F2_O2's smaller premium owes 91.91% of its net gain to seed 100 across the two cells. Positive leave-one-ID-out means are useful stability checks on five repeatedly examined IDs. They do not support a confirmatory inference after selection.

The causal path for an objective split is concrete. It changes the cell intercept and centered C slopes, the noise diagonal $\hat v_2/n$, and potentially the fitted mean scale and residual menu. This moves objective geometry, coalescence, the DP incumbent, paid deletion order and the next $p\Delta HV$ ranking. The owner can change discontinuously. Under a forced common history, separate constraint fits need not change at that instant. Later sites and bits can change, and the changed objective channel can alter frontier recommendations without changing the underlying physical feasibility. There is no justification for suppressing an entire output based on one bad trajectory.


### Controlled Linux channel check

I used the same pre-specified test spending for each enabled output. Disabled channels keep root variance fits, axis refresh and smooth slopes, but never accept splits. No budget was transferred to another channel. Outcomes use the same local environment on each side. A split count records what happened after the intervention, rather than defining the treatment.

| P4 Nonlin 102 | Accepted [f1,f2,G] | U | Archive HVr | CVR |
|---|---|---:|---:|---:|
| No splits | [0,0,0] | .600930 | .988486 | .074074 |
| Constraint only | [0,0,0] | .600930 | .988486 | .074074 |
| Objectives only | [0,1,0] | .613451 | .986467 | .000000 |
| All | [0,1,1] | .610701 | .984423 | .000000 |

Enabling objectives gains .012521 without G. Enabling G alone has zero effect here, with identical action sequences. Enabling G given objectives costs .002750. The difference-in-differences is −.002750. The objective-2 split occurs at 123 paid calls. The first differing action begins after 124 calls. G crosses only on the objective-enabled path, at 363, and the next purchase differs immediately. The Linux joint effect is +.009771 versus +.010086 on the original platform. Mixing a Linux Full run with a Windows control would answer a different question.

Two independent Full/NoSplit replays of the other policies on this same Linux seed retain the opposing signs. Under CombinedAdaptive the objective-2 split crosses at 83 calls, the first differing action begins at 86, and utility changes by −.057978. Under F2_O2_exact it crosses at 123 calls, actions first diverge at 124, and utility changes by +.019462. Both split the same zero-based compressed axis 1 at .5. The timing and archive state differ. The paid-only solver had already selected a different opening at 31 calls in the ownership comparison. This rejects a story in which the objective-2 indicator alone determines the failure.

**Recommendation.** Keep all outputs eligible. Use the four switches prospectively on the same ten histories for the surviving architecture, including histories with zero splits. Log the first split, the first action change, and the next predeclared same-node contrast log score $(k\log v+T/v)/2$ for both fits on exactly the same new block. Report the number with no evaluable next contrast. For a direct estimand, force the common actions and compare predictions. For a policy estimand, allow divergence. Both questions are legitimate. Do not condition the latter on the event of an observed favorable crossing.

## 6. Three implementable R3.2 designs tested locally

All three use Immediate C, F1, M1, the original Gaussian log-variance information, original compulsory schedule, original solver menu sizes and the exact .75 threshold. There is no added quota, adjustable cap, case dispatch or external label in the policy. Variants A and B use the exact-scale coefficient and retain F2. Define $a=\max(0,\max_{i\in V:C\subset R_i}q_i)$ and $b=\max(0,\max_{i\in P:C\subset R_i}q_i)$ with zero for empty maxima. Sum the following shares times area over cells.

**A. Share by strength of the current paid claim.** Use $b\pi^P+(1-b)\pi^V$, with $\pi$ based on raw $p$ even when below admission. A secure paid claim retains ownership. Weak paid claims admit competition. This conserves the whole union. It is a frozen interpolation, not the derivative obtained by differentiating $b$ as well. It proved too permissive on disputed cells.

**B. Price the option to open.** Average an opening opportunity cost uniformly over the normalized density interval $[0,1]$. This is an explicit modeling assumption, not an estimate from these benchmarks. The potential is

$$
\Psi(a,b)=\int_0^1\max(b,a-t)\,dt=b+\tfrac12(a-b)^2
=\max_{0\le u\le1}\{b+u(a-b)-u^2/2\}.
$$

The optimizing $u=a-b$ gives the frozen subgradient shares $(1-u)\pi^P+u\pi^V$, using zero share when the corresponding positive-part maximum is strictly inactive and choosing the active paid branch at equality. Each candidate in the supremum is convex in the underlying probabilities. Exact ties allow splitting. The policy is economical and clears Nonlin, but cells with every $p<.75$ receive no information weight. A paid site at .748 can have nonzero learning value and zero derivative here. This mechanism explains why a purely first-order relaxation is dangerous. The experiment does not prove that every miss arises through it.

**C. Retain both equal-cost challenges.** Keep O1_exact. For a funded pair $j$, define
$$
k=\arg\min_{i\text{ opposite payment}}J([i_2]),\quad
a=\arg\min_{i\text{ opposite payment}}J([i_1]),\quad
b=\arg\min_iJ([a_1,i_1]).
$$
On the same 32 draws compare $[j_2],[k_2],[a_1,b_1]$ every fourth optional step, retaining the incumbent on a numerical tie. Use the original singleton comparison otherwise. Execute the first block and replan. Including both challengers weakly improves the *sample maximum on that fixed state*. It does not improve a Monte Carlo estimate out of sample by theorem, and it does not commit the second singleton. The ED and RZDT2 failures rule it out for release.

### Falsification results

All entries below are new **local** five-ID Full screens, in Linux Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 with one numerical thread per worker. A and B each used 20 cases. C used ten. The original Immediate display units were read after trajectory closure. Operational evaluation used the existing development OOS banks. This is a targeted screen of 50 Full records, distinct from a certified Gate A.

| Design | Nonlin archive / CVR | Microgrid service / CVR | RZDT2 archive → report / dual | ED U / service |
|---|---|---|---|---|
| A | .970335 / .03472 | 4/5 / .29524 | .976859 → .931185 / 5 | .093553 / 3 |
| B | .982350 / .04029 | 0/5 / 1.00000 | .989296 → .709196 / 2 | .081722 / 3 |
| C | Unrun | Unrun | .976287 → .817950 / 4 | .133230 / 3 |

All three fail both ED and RZDT2. This makes 6/6 impossible regardless of remaining outcomes. Spectral, Null and the two full contrast panels were not run for failed designs. No success on those metrics is implied. The decision rule therefore withholds the unified diff. The evidence package includes measurements and reproducible diagnostics, without a production solver or lease manifest.

### The analytical boundary

* **Theorems 1 and 2.** Keep the fitted means, fresh contrast distributions, nomination and reveal filtration, site shrinkage and discrepancy conditions. The planned site and block size are chosen before observations. Selection through the acquisition policy does not convert non-Gaussian noise into a Gaussian null. Preserve the per-test error spend and the limits on uniform shared-fit consistency.
* **Theorem 3.** Keep the R3.1 predictable M1 calibration amendment, frozen block probabilities, clipping, guard and log-mixture identity. An empirical gain on held-out bits gives no finite-budget service theorem.
* **Planning.** Conditional on frozen history, nonnegative fixed weights preserve the convex supporting-plane calculation for $J$. The integer gap remains a pre-exchange diagnostic. Overlap-aware weights need a new risk interpretation. A full-rectangle global upper bound cannot be inherited merely by decreasing coefficients. The sharp envelope derivative is local to a fixed active report. Multi-action Monte Carlo comparisons require a simultaneous error bound to claim high-probability selection quality.
* **Theorem 4.** The finite-lattice coupled-stream argument, full-support mandatory clock, diminishing mean blend, direct event override, tie coalescence and full final DP are unchanged. Retain separation, moment, reference and solver-error assumptions. There is no finite-budget monotonicity guarantee.
* **Implementation.** Each experimental five-file core had exactly 1,100 physical lines after removing redundant blank lines. The Lean file is byte-identical with 16 axiom-report targets. I ran 50 deterministic geometry, cost and gap probes per implementation and the fixed-action pair-spread intervention with zero off-site changes. The intervention holds the action history, site means, counts and event bits fixed. A local $p_i$ change can still move another site's **allocation weight** under joint ownership. Do not promise invariant future decisions. Lean and pytest were unavailable here. No new kernel or complete regression pass is claimed.


## 7. Numerical reproducibility before another lease

**A tie is a hypothesis until the first action is identified.** The Windows report has 39/45 historical agreements. Its Spectral reference-divisor discrepancy can shift HVr by $1.30\times10^{-7}$ with identical raw metrics. That accounts for an evaluation difference within a check, not the large historical utility changes.

I instrumented the unchanged R3 policy on ED 104 under Linux using single-threaded OpenBLAS 0.3.30 with SkylakeX and Nehalem kernels. Numerical hashes for the probabilities and both covariances differed at the first optional decision. The first greedy maxima were 4.751017424960317 and 4.751017424960268. The runner produced **identical purchases at all 161 optional decisions** and $U=.2876204912$ on both. An observation hash also differed at 143 calls. This example separates arithmetic drift from an action change. It does not establish why the historical Windows ED value was .268631.

1. **Freeze a canonical reference.** Specify Python build, wheels and hashes, BLAS/LAPACK implementation and target, CPU dispatch, data files, evaluator, HV divisor and all seed streams. Limit thread counts before numerical imports. Rerun the unchanged historical controls first. Freeze any numerical redesign as a new build.
2. **Give identities a total order.** Deduplicate exact integer designs before scoring, assigning scenarios and sharing cells. Key remaining exact ties by the integer design tuple, cost, then stable archive ID. Keep chronological rank for the confidence guard. Sort indices, mapped back to the original IDs. Do not change the guard's arrival index. Repeating one tied row without collapsing duplicates can turn its group's aggregate share from one half to two thirds when another nonidentical row ties. The collapse in the 15 probes does not prove arbitrary replication invariance.
3. **Separate ambiguity from gate decisions.** For scoring where a justified numerical enclosure $[\ell_i,u_i]$ is available, refine all contenders with $u_i\ge\max_j\ell_j$ using fixed-order summation and a canonical higher-accuracy reference. If still unresolved, select the lexicographically smallest eligible key by a documented rule. Avoid nontransitive pairwise approximate equality. A fixed decimal grid can introduce new ties and grid-boundary reversals. Require a new frozen specification for any policy change. Never loosen $p\ge.75$, the e-value crossing, the physical event or the final Gate A comparison. For an uncertain threshold result use the reference calculation.
4. **Control the source of drift.** Trace basis rank and projector, pivot order in rank-revealing QR, kernel likelihood menu, cell nominations, coalesced levels, DP report, slate membership, action gap, common draws, KG scores and the per-site sample stream. A stable final argmax cannot undo a changed slate. In a future version use separate, deterministically keyed streams for proposals, discovery and KG to prevent changed array dimensions from moving subsequent random numbers. Keep the same draws within a comparison. This changes historical paths and requires renewed controls.
5. **Stop at the first discrete mismatch.** Use the supplied drift script on both machines. Compare input state, first numerical disagreement and first actual purchase separately. Freeze and replay the disputed candidate set and normals before attributing a cause. Verify same-build exact discrete decisions and ledger hashes, then document cross-platform sensitivity. Keep all paired effects within one platform.

## 8. What to try next

**My next zero-lease diagnostic would price access and learning with the terminal DP itself.** Before tuning another ownership mixture, work on fixed existing slates. Let $V(P)$ be the exact sharp optimum over paid designs. Write $V_j(u)$ for the optimum after making $j$ available and setting its marginal to $u$, holding geometry and other marginals fixed. For a paid design it is already available. Define

$$
A_j=V_j(p_j)-V(P),\qquad
I_j=p_j V_j(1)+(1-p_j)V_j(0)-V_j(p_j).
$$

Then $A_j\ge0$ by availability, with equality for a paid design, and $I_j\ge0$ by convexity of the fixed-geometry optimum as a function of the marginal. The fixed-report envelope is convex, and the maximum over the fixed family of strict antichains is convex. Their sum is the exact one-label revelation gain in this frozen-marginal experiment. It is not the value of a noisy call or a coherent correlated posterior update. Under an empty report it gives $I_j=p_j|R_j|$ below admission for a single useful site. That positive learning value directly diagnoses B's dead zone. Do not sum these values across sites as an overlap-free bound.

I computed these values at all 12 disagreement states and verified that the extra evaluations leave the first disagreements unchanged. At the Microgrid 102 scale switch, the exact-scale opening has $p=.8273$, $A=.004010$, $I=.010220$. The unit-scale alternative has $p=.5378$, $A=0$, $I=.027337$. At the RZDT2 102 scope switch **both have zero immediate access**, but their information terms are .171216 and .163735. Both are missed by an inactive positive-density derivative. At the ED 102 scope switch and Nonlin 103 F2 switch the same design receives different block sizes. Label revelation alone cannot rank these. Compare actual one-block information to this benchmark and log whether F2's priced second single is ever purchased. This calculation uses only observable prediction inputs. If a new allocation surrogate follows, preserve joint coverage under overlap and prove the relationship to the target before claiming a risk bound. The design problem is now the relationship between access, information and the executable report. The failures give little support for another global scale change.

**Release condition.** One locked policy must pass all original cells with unrounded means, positive three-cell Full−NoCross and positive two-cell Full−NoSplit using every matched ID. Retain the minimum deletion, active constraint crossing, zero-propagation, null, full-suite, Lean and independent-audit checks. Broader effects on the 11 heterogeneous and five Gaussian HD cells remain Stage-2B questions. No confirmation record was accessed. No lease, repository edit or push was made.
