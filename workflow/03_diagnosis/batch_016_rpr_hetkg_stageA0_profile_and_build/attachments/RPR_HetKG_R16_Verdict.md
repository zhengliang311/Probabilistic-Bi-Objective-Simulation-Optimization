# Round 16 | The value of redundant Pareto recommendations

**RPR-HetKG · Stage A0 adjudication · 28 December 2026**  
Reviewed revision [921a37303ddf5a63961ac968d9984d27ef09ace0](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/921a37303ddf5a63961ac968d9984d27ef09ace0) on `codex/shetmoo-stage3-20261124`.

**Decision. Enforce the veto and freeze v8.** The MG result alone closes the registered path to A1. Preserve the implementation and the structural results. A stronger algorithm would have to value changes to other paid sites. Under the existing reward it would sometimes be rewarded for finding a redundant recommendation that fails in exactly the same circumstances. That is a poor operational target unless the decision maker genuinely only cares about uniquely attributable failures.

| Rank | Disposition | Decision boundary |
|---|---|---|
| 1 | End Option A at A0. Develop a structural paper. | No A1 runs. Prove the incentive, its acquisition consequence, a repair and its computational cost. Test the proposed MG attribution on frozen states. |
| 2 | Allow one separately authorized offline study of a coupled acquisition. | Keep the old utility, menus, fidelity and timing rules. Stop if the coupled score cannot be screened and computed within the original envelope. |
| 3 | Reject a waiver for the 130 runs. | A future diagnostic experiment can answer a different question. It cannot convert this A0 into a pass. |

## 1. What survived verification

The [charter](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/workflow/ROADMAP.md#L72-L100) requires a pass before A1. The [dossier](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/05_plan_fidelity_and_integrity_audit.md), [sign-off](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit_signoff.md) and [MG merge](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/hpc_stageA0_p6_outputs/A0_3b_merged_MG_B800.json) match the attachments. I checked the 11 published source hash prefixes and 65 frozen file hashes. The nine-file v8 digest reproduced as `4f1371848f260fb233c672ca25354ac952a154b2ca2150cc2dda0936c9e4122b`.

The independent team reported 111/111 passing tests. My separate warning-strict run passed 30 selected tests of the DP, analytic index, pruning, reference law and inference. The companion checks also verify algebra directly against the pinned functions. No simulation panel was launched. The dossier's replay summaries support A0.1 on the tested states. The independent implementation verdict P0 = 0 and the strategic veto answer different questions.

**Predictive result.** The final seed-100 profiles reproduce loss differences T minus G of −42.1530, −4.3848 and −2.1672 nats for MG, RZ and ED. With equal prior weights and predictable normalized expert probabilities, multiplying the mixture forecasts telescopes to
$$
L_{\rm mix}=-\log\!\left(\tfrac12 e^{-L_G}+\tfrac12 e^{-L_T}\right)
\le \min(L_G,L_T)+\log 2.
$$
This is the theorem. T winning three observed streams is empirical. Neither gives a guarantee for feasibility calibration among selected designs, utility or HV. The 2,301 converged fits are tail fits. Extending this to all kernel optimizations would overstate the audit. The dossier separately defers P1-3 for parity.

### Reconstructed action regret

For each stored state $s$ let $G_s$ be the full-grid maximum coupled gain and $C_s$ the coupled gain of the chosen action. The displayed point estimate is $\sum_s(G_s-C_s)/\sum_s(G_s)_+$. The [implementation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/stageA0_verify.py#L195-L361) uses a different, appropriate split for inference. The first eight scrambles select one challenger per state and freeze its positive-gain indicator. The last eight evaluate signed paired contrasts. All five states per problem were active. The 512 draws are nested in the 1,024 draws.

| Seed 100, B = 800 | 1,024 full grid | Held-out ratio | Reported lower endpoint | Initial share of gain | Omit initial state, sensitivity only | Registered result |
|---|---:|---:|---:|---:|---:|---|
| ED | 1.3519% | 1.3515% | 1.3483% | 95.27% | 28.57% | No veto detected |
| MG | 10.1985% | 10.1978% | **10.1423%** | 79.78% | 50.44% | **Veto** |
| RZ | 3.9839% | 4.0222% | 3.9244% | 94.18% | 68.48% | Unresolved |

The MG held-out mean contrast $\bar L-.10\bar G$ is $1.635513\times10^{-6}$, with reported lower bound $1.176008\times10^{-6}$. The lower ratio endpoint clears the boundary by **0.1423 percentage points**. At 512 it was already 10.1237%. Both resolutions agree and pass the stability check. The criterion is numerical and conditional on this trajectory. The nominal one-sided Student/Fieller construction with seven degrees of freedom supplies no interval over simulator seeds, future states or terminal performance. The split challenger estimates a selected action's contrast, not an unbiased estimate of the continuous best action.

The initial state has zero loss on all three problems. Its large weight makes the small pooled ED and RZ percentages misleading as descriptions of later decisions. Local losses at fractions .50, .75 and .95 are 61.16%, 55.68% and 127.37% on ED. The last chosen gain was negative. On RZ, fractions .25, .50 and .75 lose 98.61%, 100.03% and 95.63%. The pooled metric remains binding. Neither omitting the initial state nor dropping the troublesome MG state is an admissible gate change.

RZ changes challenger at .75 from 308 to 1400. At .50 the fine-grid overall winner is 264 while the selection-half challenger stays 259. The code tests the paired change in contrasts, $|\bar\delta|\le t_{.95,7}s_\delta/\sqrt{8}+10^{-12}$, plus agreement on the decision side. A challenger flip is neither necessary nor sufficient for instability. The RZ change is $3.838\times10^{-6}$ with `stable=false`. The compact evidence cannot isolate its source.

**Limits on reproduction.** The compact JSON supports the point estimates and threshold arithmetic. I did not find the raw held-out vectors, the 79 tile payloads or the four-mode state arrays in the pinned output directory. I could not independently estimate the Fieller covariance, rerun the four-mode attribution or establish byte-identical trajectories. The archived counters agree between the final profiles and snapshots, and the log scores agree to floating precision. ED T loss ends in `...40245` versus `...4024`. Preserve per-step action hashes and validation vectors for publication.

## 2. An exact result about the objective

Take normalized rectangles $R_i=[x_i,1]\times[y_i,1]$ with zero area outside the box, $c=1-\beta=.75$, and $\lambda=c/\beta=3$. Let $H$ be the union area of the report, $H_+$ the area covered by at least one feasible design, and $B_{\ge2}$ the area covered at least twice with **all** covering designs infeasible.

### Proposition 1. The exclusive penalty reimburses overlapping failures

The [frozen evaluator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py#L103-L110) has the pathwise identity
$$
\boxed{U_{\rm excl}=\frac{H_+-cH}{\beta}+\lambda B_{\ge2}.}
$$

**Proof.** The failed area $H-H_+$ partitions into singly covered failures and multiply covered failures. The sum of the hypervolume decrements of individually deleting failed designs is exactly the first part. Substitution proves the identity for every realization, including reordered or dominated recommendations. No probability model enters the proof.

For a fixed nonempty cover set $C$ the least possible probability of any success with marginals $p$ is $\max_{i\in C}p_i$. One uniform variable with $F_i=1\{U\le p_i\}$ attains it simultaneously on every cell. Write $q_i=(p_i-c)/\beta$. The sharp robust legacy density is $q_i$ on a singleton and $\max_{i\in C}p_i$ on overlap. The [v8 DP](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py#L266-L298) optimizes a conservative strip score $L_2$ using the last two witnesses for overlap. It is exact on an isolated pair. With three or more covers the maximum over the last two can be smaller than the maximum over all covers. Exact optimization of $L_2$ and evaluation of the sharp worst value on its returned path are distinct guarantees.

For a strict pair with overlap $I$, total exclusive area $E$, equal $p\ge c$ and identical success indicator, the expected legacy value and $L_2$ both equal
$$
qE+pI=q(E+I)+3(1-p)I .
$$
The excess persists as the geometric separation tends to zero. At $p=c$ each singleton is worth zero and the pair earns $.75 I$. Exact coincidence is disallowed by a strict antichain. Approaching it from an incomparable direction suffices.

For rounded MG means the areas are .00844872 and .00849728, with intersection .00843744. This covers 99.87% and 99.30% of the two rectangles. **Illustration only.** At common $p=.78$, the best singleton earns .00101967, the pair .00658974, and the same pair under a single charge for all failed coverage .00102103. This identifies an incentive. It does not estimate how often that posterior pair occurred.

### Corollary. The negative weak-signal limit comes from the same term

Hold a partner at $p_2>c$. As site 1 becomes eligible at $p_1=c$ its exclusive region earns zero. The jump over the partner alone is $I(p_2-q_2)=3I(1-p_2)$. In the [regression fixture](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py#L660-L677), $I=.25$ and $p_2=.90$, giving .075. For an incumbent exactly at threshold, an arbitrarily weak nonzero symmetric Gaussian signal drops it below threshold with probability tending to one half. The limiting change is $-.075/2=-.0375$ while a zero signal leaves the report unchanged. This is a discontinuous mandatory eligibility rule. Calling it a general negative value of freely discardable information would be incorrect.


## 3. The approximation can fail even with exact integration

In the coupled working law each response shares one innovation across sites. For objective $k$ and paid site $i$ the slope is $\ell_{ik}=K^k_{ij}/\sqrt{v_{jk}+\nu_{jk}/b}$ with the code's zero-denominator convention. For crossing probabilities,
$$
p'_i=\Phi\!\left(\frac{\Phi^{-1}(p_i)+a_i Z_3}{\sqrt{1-a_i^2}}\right),\qquad
a_i=\rho_{jb} r_{ij}.
$$
Here $r_{ij}$ is a [correlation of latent crossing margins](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/surrogate_v8.py#L1006-L1035). A reported .9804 gives neither a Bernoulli correlation nor a percentage of common feasibility. Positive loadings produce comonotone movements in the posterior probabilities as functions of $Z_3$. Comonotone physical successes are a separate construction for the sharp worst case. Likewise $p_{211}=.5414$ means currently ineligible. It does not establish true infeasibility.

The reference reoptimizes $L_2$ on the moved archive plus an opening, counting a repeat exactly once. This is a coupled working model on a finite menu, not a simulator oracle. Theorem 3 integrates a single-site experiment with specified insertion alternatives. Even unrestricted single-site reoptimization omits changes in paid alternatives. Its restriction error and its missing spatial information are different quantities.

### Proposition 2. Ranking regret can approach one

Consider a one-call menu with known objectives. Site $A=(.4,.6)$ is paid. $B=(.6,.4)$ and $D=(.2,.7)$ are openings. All areas equal $a=.24$ and $A,B$ overlap by $I=.16$. Let $A,B$ share the same latent feasibility signal. Site $D$ is independent. For small $r>0$ use the rank law with loading $r$ and set
$$
p_A=p_B=\Phi(\Phi^{-1}(c)-r),\qquad p_D=c+\beta\sqrt r.
$$
Only $A$ is paid and its baseline report is empty. Put $K=\mathbb E(P'_B-c)_+$ and $T=\Pr(P'_B\ge c)$. Then $K=O(r)$ by the bounded normal density and integrability of $|Z|$, and $T\to\Phi(-1)$ by solving the threshold inequality. Repeating $A$ or opening $B$ in isolation earns $aK/\beta=O(r)$. The value of $D$ is $a\sqrt r+O(r)$, so the single-site action is $D$.

Opening $B$ jointly moves $A$. Both enter together when eligible. Full reoptimization gives
$$
G_B^{\rm joint}=(2a-2I)K/\beta+I(cT+K)
\longrightarrow cI\Phi(-1)=.01903863047\ldots
$$
while $G_D$ is unchanged. Thus $1-G_D/G_B^{\rm joint}\to1$. This construction has no quadrature error, missing insertion alternative or pruning error. Any fixed positive overlap works, including arbitrarily close strict pairs. Perfect correlation can also be approached by nonsingular positive correlations. The result is a counterexample for the rank experiment. It does not assert that each parameter is generated by the MG simulator.

| $r$ | Local $B$ | Alternative $D$ | Coupled $B$ | Loss from choosing $D$ |
|---:|---:|---:|---:|---:|
| .001 | .00002543 | .00758947 | .01906961 | 60.20% |
| .0001 | .00000254 | .00240000 | .01904173 | 87.40% |
| .000001 | .0000000254 | .00024000 | .01903866 | 98.74% |

The companion witness checks the local curves against the pinned index and the two-site values against the original solver. Under a single penalty on all failed coverage the coupled $B$ value in this construction falls to $(2a-I)K/\beta=O(r)$. This removes the particular discontinuity. A site can still be valuable entirely through other sites.

**Stronger corollary. No fixed positive correlation cutoff is uniformly safe.** In the same family set $p_A=p_B=\Phi(\Phi^{-1}(c)-r^2)$ and the crossing-margin correlation between them to $r$ rather than one. Opening $B$ has its own loading $r$ and paid loading $r^2$. The two admission cutoffs in $Z$ tend to zero and one respectively. Whenever both enter, the overlap density tends to $c$. On draws where only one enters the singleton density tends to zero. Dominated convergence gives the same strictly positive limit $cI\Phi(-1)$ while the best local action is still $D$ and its value tends to zero. At $r=10^{-4}$ the paid loading is $10^{-8}$ and the fractional loss is 87.40% in the companion check. This is a nonuniform result over archives approaching the eligibility surface. It does not say that small correlations have large effects for fixed margins separated from the cutoff. An admissible screen needs the distance to the threshold as well as the loading.

### What the MG decomposition actually identifies

At .25 the 16-scramble gap is $.000746531-.000367402=.000379129$. This state accounts for 89.87% of the sum of MG losses. The following is the contrast of 226 minus 1755 from the **rounded scramble-0** table, in units of $10^{-6}$ per call.

| Full report reoptimization | No objective spill | Objective spill |
|---|---:|---:|
| No feasibility spill | −88.46 | −87.56 |
| Feasibility spill | +179.45 | +383.80 |

The change from −88.46 to +383.80 consists of +0.90 objective alone, +267.91 feasibility alone and **+203.45 interaction**. The interaction supplies 43.1% of the ranking swing. Under the single-site full DP, 1755 beats 226 by 44.74%. The analytic local values are about 2.5% and 4.3% below their full local values. Higher local integration accuracy cannot fix the priority. The four-mode experiment varies update laws. It never removes the exclusive bonus. A jointly selected pair on 105 of 227 conditional draws also need not be uniquely essential when alternatives tie.

**A falsifiable attribution experiment.** For a given draw let $V$ be the optimum and $d_i$ the value after deleting $i$. Forbidding *simultaneous* inclusion of $i,j$ has value $\max(d_i,d_j)$, because the remaining reports omit at least one. Thus $V-\max(d_i,d_j)$ is the exact incremental value of making the pair available, including substitutes. For a prespecified family $G$ of substitutes for $j$, forbidding the central site $i$ with any member yields $\max(d_i,V(\mathcal A\setminus G))$. Do not sum pair contributions. With 210 as an additional central substitute, forbid all cross-group pairs by taking the better of deleting either entire group.

For a separate pricing test hold the report family fixed. On each overlap strip with last-two maximum $m$, replace $m$ by $m-3(1-m)=(m-c)/\beta$, leaving the exclusive strips unchanged. This neutralizes precisely the redundancy premium in the two-witness model. Use the direct triple recurrence, without carrying over unproved sparsification. Evaluate both the locked reports and reoptimized reports with common innovations, subtract the corresponding pre-state value and divide by $b$. Compare the two named actions and remaximize over the full menu. Record displacement to other clusters. This diagnostic and the all-cover remedy below are separate from the charter metric.

A prospective definition of “dominant cause” would require a paired one-sided 95% lower bound above 50% for the fraction of the original .25 action gap removed by neutral pricing. Equivalently test the signed contrast $.5\Delta_{\rm old}-\Delta_{\rm neutral}>0$ with an identified positive original gap, where $\Delta$ is 226 minus 1755. Require rank reversal to claim it explains which action won. Use independent new numerical scrambles on the same stored state after freezing the test, with no simulator calls. Publish the full-menu residual either way. If the test fails, retain the theorem and withdraw the empirical dominance claim.

**Other mechanisms remain.** With one innovation the relative objective is $\delta+(\ell_j-\ell_i)Z$, instead of $\delta+\ell_j Z$. Equal slopes erase relative switching variation. This does not eliminate motion relative to the fixed physical reference. The MG chosen actions at .50 and .75 drop from 93.57 to 29.20 and 18.20 to .80 respectively in the same units, comparing full local with full coupled. Conversely RZ site 648 has virtually zero own value and about $2.71\times10^{-4}$ coupled gain through feasibility updates. A rule that excludes weak own-site candidates can miss the most informative measurement.


## 4. A constructive structural paper

A focused question is whether an optimal report should gain value when a second design adds no protection against failure. The answer depends on the actual loss. Unique blame justifies exclusive penalties. A decision maker who needs **at least one usable recommendation per covered target** bears losses on shared failures too.

### Proposition 3. Coverage with one charge per failed target

Assume area-additive local payoffs, zero for uncovered targets, one for any success, and the singleton cost $-\lambda$ for a covered failure, invariant to the number of failed covers. These conditions uniquely give
$$
U_{\rm cov}=\frac{H_+-cH}{\beta},\qquad
\inf_{\mathbb P:\ \Pr(F_i)=p_i}\mathbb E U_{\rm cov}(S)
=\int_{\cup R_i}\max_{i\in S:\ t\in R_i} q_i\,dt .
$$
The same uniform coupling proves sharpness simultaneously everywhere. Identical duplicate outcomes cannot raise the realized score. Genuine independent backup can improve realized performance. Marginal-only worst-case optimization cannot presume such independence. For two eligible alternatives at equal $p$, the incremental robust score over the first is exactly $q|R_2\setminus R_1|$. For unequal $p$ add at most $I|p_2-p_1|/\beta$ to the second site's weighted geometric increment. A close design with better reliability can still be valuable.

Keep fixed in-box geometry and maximize over strict antichains of eligible sites, including the empty report. This optimum $W(p)$ is also the maximum over all geometric antichains using the positive part of each maximum density. Below-threshold vertices can be deleted without hurting that expression or breaking an antichain. Each fixed-report expression is convex as an integral of maxima of affine functions and zero. Finite maximization preserves convexity. Moreover
$$
 |W(p)-W(\tilde p)|\le\frac1\beta\sum_i |R_i||p_i-\tilde p_i|.
$$
This follows by bounding pointwise changes and integrating. For any martingale update of the marginal vector on the same archive, Jensen gives $\mathbb E W(p')\ge W(p)$. This restores continuity through eligibility and rules out the forced-deletion loss under these hypotheses. Random changes to geometry, antichain order or the set of allowed reports require a separate argument.

### Proposition 4. Exact all-cover optimization and all deletions

The legacy result, [Theorem 2](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py), remains the faster $O(m^2\log m)$ all-deletions algorithm for $L_2$. Here is a separate constructive bound for the new sharp all-cover objective. Use sorted eligible sites, $a\prec b$ if $x_a<x_b$ and $y_a>y_b$, start sentinel $s=(-\infty,1)$ and terminal $t=(1,-\infty)$. Set
$$
w_{akb}=q_k(x_b-x_k)(y_a-y_k),\qquad
D(a,b)=\max\left(0,\max_{a\prec k\prec b}\{D(a,k)+w_{akb}+D(k,b)\}\right).
$$

**Inside proof.** Assign the overlap rectangle $[x_k,x_b]\times[y_k,y_a]$ to the pivot. Other selected sites can contribute additional disjoint area to its left and below. Any such decomposition charges a covering density bounded by the maximum at each point. For any fixed report, recursively taking a maximum-weight selected pivot attains that maximum everywhere. Hence the root value equals the optimum over reports.

**Outside proof.** Let $E(a,b)$ be the best external score with interval $(a,b)$ left empty. Initialize only $E(s,t)=0$, and propagate in decreasing gap order by taking maxima of
$$
E(a,k)\gets E(a,b)+w_{akb}+D(k,b),\qquad
E(k,b)\gets E(a,b)+w_{akb}+D(a,k).
$$
Every decomposition omitting sorted index $r$ has an empty leaf $(a,b)$ with $a<r<b$ in index order. Conversely such a leaf excludes $r$. Thus the deletion value is $\max_{a<r<b}E(a,b)$. The computation uses $O(m^3)$ arithmetic and $O(m^2)$ space, including a simple interval scan for each deletion. Handle ties by enforcing strict coordinates on every pivot, independently of index order. Deleting an already ineligible alternative leaves the optimum unchanged.

The supplied integer implementation agrees with grid integration and exhaustive subset enumeration over 2,187 archives, 73,629 legal reports and 13,122 deletions, including tied coordinates. This is a correctness check, with no runtime claim for live Bayesian optimization. The novelty of the recurrence relative to prior work still needs a dedicated literature review.

**Publication decision.** Lead with the pathwise identity, the coupled ranking counterexample, a choice of loss justified by operational semantics and the two exact optimization algorithms. Use the pinned MG state to test attribution and show the RZ sensor counterexample. Keep the prequential result as a controlled input. Move the earlier Snell and bounded-likelihood examples to an appendix if they illuminate the same decision problem. A collection of failed pilots alone is unlikely to meet the intended standard. Any counterexample to either exact solver or its deletion identity blocks the corresponding theorem claim. If the new loss lacks operational justification, present both preferences explicitly and drop any claim that one universally supersedes the other.

## 5. Runtime and a bounded second path

| B = 800, one seed | ED (s) | MG (s) | RZ (s) | Mean (s) |
|---|---:|---:|---:|---:|
| Unmodified parent, idle | 364.96 | 222.62 | 691.68 | 426.42 |
| Pass 5, idle | 171.29 | 101.43 | 43.65 | 105.46 |
| Final P0 = 0, contended | 306.82 | 211.74 | 302.33 | 273.63 |

Pass 5 is a measured 4.04-fold improvement for this sample. The aggregate target is a total below 300 seconds. Pass 5 needs more than 16.376 seconds saved in total, 5.18% overall or 12.22% of the ED and MG prediction plus acquisition scopes if all savings come from those scopes. ED's 101.23 seconds for three components cannot prove a lower bound above 300 seconds. Even the 164.68-second ED result alone leaves 135.32 seconds for the other two problems, below the combined Pass-5 time of 145.08 seconds.

Pass 5 and the final profiles have distinct workloads. For ED, MG and RZ respectively, unique designs change from (754, 569, 215) to (697, 607, 176). Exact evaluations change from (114819, 85476, 37854) to (92576, 120035, 57732). A0.3a coverage counts match the earlier profiles. Label the build for each comparison. These differences do not invalidate the separate parent replay checks.

Dividing the final three totals by the quoted simulation slowdowns gives 117.73 seconds on average. This sensitivity calculation and the dossier's 122-second estimate are both uncalibrated. A short simulation phase cannot measure CPU sharing, BLAS cache behavior and memory contention in the rest of the run. There is no certified final idle pass even at 150 seconds from these files alone. The 100-second target looks plausible enough for an engineering trial on the existing local policy, but too uncertain to promise, especially with extra coupling work.

**Two parity-preserving candidates.** At [the admission stage](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py#L782-L826), after completing the admission probability but before finishing the objective variance suffix, reapply the existing safe prefix bound multiplied by the tighter admission cap. Keep all ties and all three polish origins, preserving rejection certificates. Second, reuse identical [insertion-cell geometry](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/921a37303ddf5a63961ac968d9984d27ef09ace0/s_hetmoo_2026/s_hetmoo_v8/analytic_switch_v8.py#L343-L425) between endpoint bounds and exact prices for surviving rows with identical front, deletion value and predictive inputs. Time the saved work net of indexing and memory overhead. Neither optimization has been timed here. Neither local bound may prune a coupled action without a spillover bound.

**A credible Path 2 research test.** For a fixed draw let $d'_j$ be the new optimum after excluding $j$, $V'$ the new unrestricted optimum and $V$ the current value. Compute the signed gain
$$
bG_{jb}=\mathbb E[d'_j-V]+\mathbb E[V'-d'_j].
$$
The first term prices the measurement's effect on the paid archive. The second prices offering the queried site. With an opening the first term can dominate even if the second is zero. With an incumbent the first term can be negative. Do not clip either contribution to rescue an action.

One rigorous screening route compares **full local** and coupled reoptimization on the same innovation. Where eligibility and coordinate order are unchanged between them, define
$$
B(Z)=\sum_{i\text{ moved}} |R_i\triangle R'_i|
  +\beta^{-1}\sum_{i\text{ moved}} |R_i\cap R'_i|\,|p_i-p'_i|.
$$
Here “moved” includes changed probabilities on unchanged geometry. Outside the symmetric differences each fixed report has unchanged coverage identities and witness order. Its density changes by at most the displayed probability bound. Elsewhere both eligible densities are between zero and one. Maximizing over the same reports preserves the bound. Where the order or eligibility changes, bound by the larger union area of the two in-box archives. Integrate this envelope and add the separately certified local menu restriction error. A bound on expected absolute error divided by $b$ can safely exclude a row only when its upper score cannot meet the current lower score, accounting for ties. Numerical estimates of an expectation alone cannot provide a deterministic certificate.

For unresolved rows exploit the single shared crossing innovation. Conditional on the two objective draws, split at all nonzero-loading breakpoints
$$
z_i^*=(\sqrt{1-a_i^2}\Phi^{-1}(c)-\Phi^{-1}(p_i))/a_i .
$$
Handle degenerate endpoints directly, including negative loadings. Integrate the actual optimized value within each interval. Eligibility cuts alone leave witness swaps and changes of optimal report. For a rigorous implementation, enclose strip coefficients on boxes of the three innovations, split at geometry and eligibility boundaries, maximize lower and upper DP values, and bound truncated Gaussian tails by sums of rectangle areas. If enclosures stay loose, the method can be too expensive. This is an explicit reason to stop the experiment. A nearest-neighbor cap or reranking only the best local scores provides no such protection.

**Prospective stop conditions for a new charter.** First use deterministic fixtures, then existing snapshots only. Require no false rejections against exhaustive menus, analytic errors below $10^{-9}$ on matched fixtures, the original replay and audit conditions, and reproduction of the sensor and common-motion cases. If approved for a fresh A0, preserve the old evaluation and veto exactly. As an additional engineering requirement I would demand stable, identified, sub-10% point losses on all three problems with no veto. An unresolved RZ result is insufficient for that new claim. Freeze one build and time interleaved parent and challenger runs under reserved, matched CPU affinity, one BLAS thread, fixed proposal count and refit cadence. Include all live work and record every raw time plus workload counters. Require the unscaled pooled mean strictly below 100 seconds. Stop on any failure. No A1 unless the new charter is separately approved, A0 is passed and the independent audit succeeds.

**Governance.** Do not use a new utility to rescore the old gate. Keep the legacy 17-cell record intact. A future dual-utility paper must score all methods on the same saved reports and outcomes where available, or disclose any missing reports and rerun requirements. The cost of a 130-run experiment has no bearing on the validity of the gate. A newly approved diagnostics-only study could ask whether frozen-state regret predicts terminal loss, with no right to promote any arm, renew A1 or access confirmation seeds. The present decision is zero such runs.

