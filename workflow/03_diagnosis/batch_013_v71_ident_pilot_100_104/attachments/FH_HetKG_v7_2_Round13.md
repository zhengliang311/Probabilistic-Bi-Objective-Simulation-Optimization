# FH-HetKG v7.1 | Round 13 identification review and v7.2 design

**Decision — hold expansion.** Keep the hard gates and the sealed split. Fund one small comparison between a corrected stopping experiment and an allocation rule that prices changes to the final report. I favor the latter as the scientific direction. The data do not justify a claim of operational recourse value, a universal replication penalty, or a forecast of passing the gates.

## 1. Evidence and limits

I checked the three supplied files against [batch 013](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/05_plan_fidelity_and_integrity_audit.md), [the pinned source manifest](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/SOURCE_MANIFEST_SHA256.json), the code and the additional published summaries. The GitHub comparison from `438066a` to `c6cd8c3` contains one commit with seven dossier/results files and no algorithm changes. All 64 manifest file hashes matched. The [merge certificate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary/MERGE_CERT_v7_1_ident.json) records 360 valid v7.1 and 270 valid frozen runs, 24 and 46 valid receipts respectively, zero support failures and seven rebuild interruptions. I checked the 126 summary rows and 117 comparisons. I did not re-merge the underlying Slurm receipts. The historical v7-SingleH comparisons are extra history outside the 630.

The local suite gave **142 passes and one missing fixture** on the retrieved files, then **143 passes** with the historical `refined.json` restored in the temporary tree from the previous verification archive. Include that fixture or a reproducible fetch with a digest in future releases. The six previously triaged extremes remain separate from this empirical diagnosis. No public source changed. I ran only development searches on 100 through 104. Nothing here is a blind result.

**Official and scientific counts differ.** [The gate code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/analyze_v7_1_dev_on_hpc.py) and certificate give 14 MISSED, 4 MET. The four hits are ED300 vs Hom, MG300 vs Hom, and MG300/800 vs Gauss. The displayed Null result meets the written limits. The scorer forms `1 - float(feasible.mean())`. For example `(1 - 19/20)/5` exceeds 0.01 in binary64, whereas `0.05/5` rounds to 0.01. **The exact fractions can be inferred here.** The physical shortlist cap is 48, so each positive rate is at least 1/48. With five rates summing to approximately .05 there can be at most two positive rates. Enumerating those rational pairs, the published mean .01 and sample SD .02236068 uniquely imply the unordered vector (0,0,0,0,1/20), even allowing printing error of one part in a million. The equal-seed mean is exactly 1/100. The complement calculation yields .010000000000000009. Thus 13 substantive misses is defensible. Check the raw denominators on re-export and use exact rational arithmetic for the same mean of per-seed fractions. Do not pool denominators, add a tolerance or overwrite the historical status. G1–G4 remain withheld and G5 pending.

### What the nine cells actually say

| Cell | Full HV / CVR / utility | Primary diagnosis |
|---|---|---|
| ED300 | .31349 / .23429 / .12758 | Only 15 eligible, 3.4 admitted on average. Less severe CVR than parent, much less useful coverage. |
| ED800 | .40533 / .24000 / .14681 | Parent wins HV and utility on all five pairs. One failure cluster plus a broad coverage deficit. |
| MG300 | .01166 / .40000 / .00739 | Beats parent on averages, misses the historical target. Two fallbacks and a separate confident false front. |
| MG800 | .01004 / .44000 / .00113 | Two fallbacks, one bad singleton, one large penalty. FirstSign is the strongest balanced development result. |
| RZ300 | .73859 / 0 / .39982 | Both regions reached during search. Only two left-region terminal recoveries. Hom reaches five but CVR is .18129. |
| RZ800 | .91048 / .01000 / .49287 | One catastrophic seed, four two-island returns, only three ≥ .99. |
| Skew500 | .97179 / .00909 / .56433 | Clears HV and both Gaussian contrasts. Misses utility by .002279. RawTilt clears utility and misses HV. |
| Spectral500 | .95085 / .01978 / .51094 | All five spectral locks, RMSE .16273. HV misses by .006998. Even RawTilt .95782852 is below .95785. |
| Null500 | .93497 / .01000 / .51049 | Paired gap .00901634. Exact rate is at the limit. DoubleH .95762 / 0 is evidence against universal horizon dominance. |

The operational HV numbers are raw strict areas. Synthetic HV is a ratio. The utility scale uses the reference rectangle, **not** the pooled optimal front. For normalized objective vectors let H denote physical HV, F the feasible subset of S, and β = .25. The [realized score](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py) is

$$
U(S)=H(F)-3\sum_{i\in S\setminus F}\{H(S)-H(S\setminus\{i\})\}.
$$

Consequently an invalid exclusive rectangle can be very expensive, and CVR alone cannot recover this loss. Writing P for the penalty and R for the product of the two reference coordinates, the exact parent advantage decomposes as $(HV_p-HV_f)/R + (P_f-P_p)$. Values below use the published paired contrasts, rounded.

| Cell | Full HV wins/ties/losses | Strict coverage | Penalty contribution | Parent utility advantage |
|---|---:|---:|---:|---:|
| ED300 | 1/0/4 | +.092204 | −.010880 | +.081324 |
| ED800 | 0/0/5 | +.090392 | +.018489 | +.108881 |
| MG300 | 3/1/1 | −.003999 | −.004190 | −.008189 |
| MG800 | 2/0/3 | +.004749 | +.005530 | +.010279 |

At ED800 about 83% of the utility gap is lost feasible area. At MG800 about 54% is excess penalty. A false admission also deletes strict area. This is an accounting identity, not a causal decomposition. Five paired seeds cannot resolve small effects. Even five nonzero differences all of one sign have minimum two-sided exact sign-test p = .0625 before multiplicity.

## 2. Operational failure analysis

### ED and the danger of counting sites

The [parent optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v2/optimizer_v2.py) compares per-call replication KG over b in {1,2,4,8} with polished discovery, then spends one call and reconsiders. It uses a larger 1,600-candidate generator, a different discovery regime, fit and reporter. Already certain feasibility earns little verification KG at fixed area. In v7.1 an ongoing opening can consume eight draws while all other jobs are represented by frozen static alternatives. A truly new schedule also teaches the spatial model about other schedules. The current local calculation has no explicit cross-site decision credit for this. More distinct schedules expose more staffing profiles, and noiseless staffing cost is learned exactly on first visit. Neither fact identifies a universal optimal unique fraction.

ED300 parent 278.2 unique vs Full 158.2, or 92.7% vs 52.7%. ED800 parent 759.8 vs 456.4, or 95.0% vs 57.1%. JointScreen at ED800 gets 610.8 unique, 395.8 eligible and 8.8 admitted vs Full 222.8 eligible and 8.6 admitted. A similar-sized report covers far more valuable designs. Counterexamples to monotonicity include Commit at 154.6 unique and .4320 HV beating Full, Gauss at 446.6 and .5108, and Hom at 442.8 and .5089. At ED300 RawTilt changes unique count by only −1.2 and gains .12038 HV. Both sampling quality and calibration matter.

| ED800 seed | Full unique / admitted | Full HV / CVR | SHetKG HV | Joint HV | FirstSign HV | Commit HV |
|---|---:|---:|---:|---:|---:|---:|
| 100 | 411 / 10 | .5222 / .10 | .6284 | .5374 | .5117 | .4204 |
| 101 | 487 / 7 | .5265 / 0 | .6747 | .6578 | .5795 | .5492 |
| 102 | 451 / 9 | 0 / 1 | .6118 | .5800 | .5200 | .5255 |
| 103 | 366 / 7 | .3781 / 0 | .4686 | .5984 | .5405 | .5125 |
| 104 | 567 / 10 | .5998 / .10 | .6940 | .5737 | .4584 | .1524 |

Excluding 102 solely for influence analysis leaves parent +.1098, Joint +.0852, FirstSign +.0159 and Commit −.0980 HV. Seed 102 contributes .104 of the .1167 FirstSign mean advantage. On seed 100 Joint buys only +.0152 HV at CVR .545. No one arm resolves both errors.

**The 130 out-of-support records are a red herring.** The [ED simulator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/engineering_cases/ed_staffing_24.py) charges wages plus a cyclic absolute ramp penalty. This deterministic function is not globally affine. Rejecting the pure linear endpoint on a failed support test is correct. Full and Joint have the same 26/27/23/27/27 counts and very different outcomes. The selected-fit failure totals are 3 and 4 respectively. Trace the component, fallback time and change in predictions before blaming these. Mean prequential constraint variance gains are slightly negative on both ED and MG budgets (−.0185/−.0399 and −.2683/−.4303). The active variance choice already requires positive cumulative gain at a fit. These averages cannot tell us which component was active at one decision.

### What seed 102 does and does not prove

The [front export](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary/ops_recommended_fronts.txt) aligns with the sorted output of the [runner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v7_1/runner_v7_1.py). Its strict comparison uses 1,000 held-out scenarios per design. The underlying [scoring code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v3/runner_v3.py) restarts the same scenario stream across designs. The nine observed rates are estimates of q, the physical violation probability. The modeled $\pi=\Pr(q\le .05\mid D)$ is not the success probability of one day or the probability of passing this finite test.

| Report order | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| π | .859 | .771 | .862 | .882 | .927 | .955 | .988 | .994 | .994 |
| Held-out hits | 59 | 96 | 68 | 71 | 61 | 61 | 56 | 67 | 68 |
| One-sided binomial tail at .05 | .111 | 1.62e−9 | .00741 | .00233 | .0671 | .0671 | .210 | .0106 | .00741 |

All nine fail the frozen rule. The mean forecast is .9147 and the mean observed violation rate .06744. Within these nine, 71 and 96 survive a .05/9 one-sided diagnostic, subject to the post hoc choice of the seed. At q=.05 the probability of more than 50 hits is about .4625. Shared scenarios and similar staffing designs prohibit multiplying nine independent tail probabilities. Even allowing all posterior infeasible mass to give a hit count of at least 68, the .994 forecast gives an upper predictive probability of $.006+.994(.007408)\approx.01336$ under a matched iid validation law.

Across ED800 Full there are 11 strict failures in 43 recommendations vs 2.48 forecast *latent* failures. Outside 102, there are 2 in 34 vs 1.712. That contrast localizes the problem. For like-for-like calibration log both $\pi$ and $\int \Pr\{\mathrm{Bin}(1000,q)\le50\}\,dP(q\mid D)$, plus predictive count tails. Separate errors on exploration, repeated sites and selected reports. Report seed clusters. Use held-out evaluation only after freezing the searches.

The ED log transform preserves the event exactly. The empirical guard's radius $3\sqrt{\log(1+n)/n}$ is still .274 at n=800, so it cannot correct a .05 versus .068 discrepancy. Eight independent safe draws would give a fixed-sample one-sided 75% binomial upper limit of .159, even under ideal sampling. This illustration is no replacement for the Bayesian criterion. Operational transfer, model uncertainty and selection among similar designs are decisive. Seed 102 has final λ=.989, so excessive shrinkage to zero cannot be the general explanation.

### Microgrid lost two important trajectories

| MG800 seed | SingleH HV | Full HV / CVR | Full eligible / admitted | Final λ | FirstSign HV |
|---|---:|---:|---:|---:|---:|
| 100 | .0174 | .0159 / 0 | 33 / 2 | 1 | .0130 |
| 101 | .0141 | 0 / 1 | 1 / 1 | 0 | .0054 |
| 102 | .0134 | .0211 / .2 | 107 / 5 | 1 | .0248 |
| 103 | .0171 | .0132 / 0 | 0 / 0 | 0 | .0207 |
| 104 | .0273 | 0 / 1 | 0 / 0 | 1 | .0148 |

Seeds 101 and 104 lose .0414 combined, exceeding the entire five-seed loss of about .039. At 101 a singleton with π=.785 has 90 violations. At 103 a fallback with π=.001 has **10** and earns .0132 HV. At 104 a fallback with π=.620 has 61. Its utility −.0246 contributes −.00492 to the five-seed mean alone. All five saw an eligible design by call 71. Watch *exits*, not just initial entry. Full has 430.8 unique vs SingleH 340.0, while Joint has 327.0. More exploration did not preserve the previous gain.

At MG300, Full 101 is a fallback with 201 hits, 103 a successful fallback with 6, and 104 a **nonfallback** with π=(1,1,.999) and hits (124,124,144). The historical SingleH 103 row explicitly has `no_el=True` and π=.10 despite the dossier's zero-fallback table. Its .0093 HV is real under the raw metric. The registered no-fallback target still stands. At MG800 SingleH 101 includes a π rounded to 1 with 95 hits. Historical success already hid risk error. The [Microgrid simulator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py) separates 183 training and 183 held-out calendar days. Separate within-training predictive error from transport across day distributions. The evidence cannot isolate either by terminal λ. Preserve all published splits.


## 3. Reconciliation of the ablations

### Screening can preserve the best candidate and change the action

In [the optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v7_1/optimizer_v7_1.py), `_fast_proposals` linearizes the scale uncertainty with tilt fixed at its center. Its probability can differ even at λ=0. The best four of the raw pool determine the line-search origins. After polishing, all fast-selected openings become protected. JointScreen uses full-model scoring before polish and only protects extremes and remote points before joint ranking. [The allocator](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py) additionally keeps incumbents on the report, best alternatives and joint duration leaders. The screen ranks a bound-like score, roughly $\bar A_b\pi$ for a fresh site, not its Bellman value. One surviving peak says nothing about the runner-up, report changes or the outside portfolio.

The [forensic export](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary/forensic_autopsy.txt) says `top1_retained=0/125`. The dossier says `exact_top1_in_retained=125/125`. The code emits the latter key. A stale extractor is plausible. Require the key and a Boolean on every receipt before quoting either rate. The milestone `action_margin_diff` is just the difference of exponentiated peak screening scores on the already polished pool. It cannot certify root agreement.

**Local passive replay** used all 15 ED/MG/RZ B300 Full histories, every twelfth episode starting at the first with h=8, and cloned proposal RNG. It checked the baseline action against execution, rebuilt the exact opening screen and changed one stage at a time. All 15 route digests matched independent uninstrumented local Full searches. At standard audit milestones 40/40 retained top one. The denser sample found the following.

| Case | Checkpoints | Top one present | Raw top-four set changed | Full → exact separate | Exact separate → joint same pool | Joint → exact polish | End-to-end changed root |
|---|---:|---:|---:|---:|---:|---:|---:|
| ED | 36 | 35 | 6 | 2 | 1 | 3 | 5 |
| MG | 50 | 50 | 9 | 6 | 5 | 2 | 8 |
| RZ | 22 | 22 | 1 | 0 | 2 | 0 | 2 |

Steps are sequential and their counts need not add. The exact-separate counterfactual uses cached full-pool moments, so last-bit batch effects can also enter that contrast. **All 15 changed roots retained the exact top one. Only one changed between opening and repeat immediately.** The large final replication differences can therefore grow from different locations and subsequent learning. This also explains why Joint helps ED at both budgets yet hurts MG300 and Skew500. It changes where the process goes, with no general dominance. MG300 Joint has 4.2 admitted vs 1.4 for Full yet worse CVR .622 and negative utility. At MG800 its CVR improvement reverses if either 101 or 104 is omitted.

### FirstSign changes what is bought and what is learned

The signed solver averages four conditional continuation surpluses **before** root selection and follows the realized mask afterward. Its constraint posterior given a fixed bin path does not use the signs. Equiprobability follows from the frozen independent symmetric objective law with nondegenerate innovations. A degenerate innovation must have a single supported mark or identical conditional values. For ED, a new noiseless cost is learned on first visit, so a sign can change continuation even without residual dependence. The separate omission bound is diagnostic only. It cannot cause the ranking inversion.

On the same 108 local checkpoints FirstSign changes the chosen site 4/36 ED, 8/50 MG and 0/22 RZ. Commit changes 14/36, 3/50 and 8/22. Separate root changes from policy-mask changes on a forced common root. On published B800 rounded traces every leave-one-seed-out FirstSign minus Full mean is positive for HV and utility and reduces CVR on both operations. The smallest improvements are +.01588 HV, +.02338 utility and .050 CVR reduction on ED, and +.00343, +.00310 and .300 respectively on MG. ED HV nevertheless improves on only three seeds, and ED300 utility falls from .1276 to .0465. The result supports testing an information restriction. It does not identify the value of residual inference.

**New local test on 15 B800 Full histories.** These are fresh passive replays with the pinned dev guard and no validation draws. Their trajectories differ from Slurm. Here and below the sign means the first observation of **objective 2** exceeds the pre-draw mean. The instrument reads it without supplying it to the policy.

| Case | Unique | Initial + audit repeats | Extra calls on a fresh opening | Calls in previously paid jobs | First violations observed / predicted | Sign positive given violation / deepest safe |
|---|---:|---:|---:|---:|---:|---:|
| ED | 432.8 | 6 | 226.6 | 134.6 | 245 / 205.67 | 177/245 vs 264/578 |
| MG | 399.0 | 6 | 114.8 | 280.2 | 236 / 194.24 | 218/236 vs 80/359 |
| RZ | 90.8 | 6 | 68.4 | 634.8 | 30 / 36.21 | 20/30 vs 178/343 |

The four budget columns sum to 800. The last two columns aggregate episodes over five seeds. The ED split makes a cap on repeat launches a poorly targeted remedy. On MG a shared forecast error can be reinforced by return visits. The operational sign association is large, although it combines spatial transfer, residual dependence and biased forecast centers. It is not a within-site correlation estimate. The dossier's residual correlations motivate the test but cannot calibrate it.

I tested whether this sign adds information about the **second** bin on histories Full continued. With $g=(1,1/3,-1/3,-1)$ and the Full transition $P_k$, fit

$$
\tilde P_k\propto P_k\exp\{g_k[a+b\,g_{K_1}+c(2M-1)]\}.
$$

The same unit quadratic penalty is used with and without c, training on four whole seeds and scoring the fifth. Added log predictive score per second draw is **−.00216 ED (585), −.00328 MG (466), −.00184 RZ (820)**. This exploratory check gives no support to a simple sign-based correction of future constraint risk. It cannot evaluate unobserved continuations, more general coupling, or the value of objective information for choosing a report. A favorable waiting-time surprise on a favorable day may say little about the next day.

### RawTilt selects a shadow optimum at considerable cost

The [surrogate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/s_hetmoo_2026/s_hetmoo_v7_1/surrogate_v7_1.py) accumulates $A=\sum\langle T-N,I-N\rangle_w$, $B=\sum\|T-N\|_w^2$ on the *same tilted shadow*, with N formed by de-tilting it. For that interpolation the quadratic-score improvement over N is $2A\lambda-B\lambda^2$. Raw uses clipped A/B. Full requires $A>0,A^2>V$, multiplies by $1-V/A^2$ and additionally compares a penalized score with a separately fitted Gaussian. At interior λ the deployed state is fitted again. Its predictions need not equal $N+\lambda(T-N)$. V is a predictable null variance under the specified null, not an estimate of the deployed regret or a valid model-selection threshold under shift. The variance model and selected sites also change over time.

**Raw wins 5/9 in HV, 6/9 in raw utility, 7/9 in certified utility, 6/9 with lower CVR and one CVR tie.** It wins all three raw criteria strictly on five cells. In particular MG300 HV goes down and RZ800 drops to .82753. Treat the interior instability and the score mismatch separately.

The 5,631.49-second Raw RZ run spent 5,520.99 s in candidate prediction and 69.94 s in terminal work. That timer includes re-predicting paid sites at decision boundaries. `_mixed_admission` refines selectively from order 3 through 32, checks opposite pivots, escalates uncertain rows to 64 and 96 and can invoke nested adaptive integration. At 96 the nominal tensor has 884,736 entries. The actual trimmed full-axis rules in the supplied probe have 58,936 and 65,376 nodes. Neither terminal λ=.112 nor the timer identifies the precise count of escalations. Log row counts, order, pivot, unresolved mass and fallback time. The synthetic narrow eight-row example took .1445 s for mixed admission and .000098 s for a different one-dimensional law. This illustrates a cost mechanism, not an end-to-end speedup or identical probability.

### Commit and the two islands

[The forensic arrays](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary/forensic_autopsy.txt) give the following B800 HV in seed order.

| Arm | 100 | 101 | 102 | 103 | 104 | Both islands | HV ≥ .99 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Full | .5821 | .9973 | .9912 | .9921 | .9896 | 4 | 3 |
| Joint | .8604 | .9975 | .9703 | .9905 | .9890 | 5 | 2 |
| FirstSign | .5794 | .9889 | .5848 | .5793 | .9916 | 2 | 1 |
| Commit | .9913 | .9933 | .9911 | .9907 | .9923 | 5 | 5 |

Gauss has five two-island recoveries and four ≥.99. Without seed 100 the Joint and Commit advantages over Full become −.00573 and −.00070. FirstSign remains worse under every deletion. All eight arms proposed, shortlisted, positively valued, sampled, found eligible and admitted a left-region level on five of five seeds at **both** budgets. The code records each stage's first hit separately, possibly on different designs. Only `retained` is terminal, and the feasible nondominated two-island check is separate. Full loses left-region representation before the end on three B300 runs and one B800 run. A first-discovery story cannot explain this. Instrument last eligibility loss, report-path rejection, dominance, posterior reversal and time since last visit to each previously contributing rectangle, with regions assigned only by the evaluator.

Commit can fund a sufficiently long verification sequence through temporary bad readings. It also delays correcting a bad location. At ED300 its 77.2 unique designs, 0.8 admitted and two fallbacks expose that cost. At ED800 its raw utility exceeds Full by .03509 but certified utility is **.14573 vs .14681**. At MG800 deleting one seed can reverse the HV or utility contrast. Respect the registered rejection on the raw metric. The evidence rejects a reliable operational premium for **this deployed recourse policy**. Frozen-model optimal stopping and the broader potential for adaptation remain live.

## 4. A structural reason even a perfect DP can misprice information

For a fixed self-deleted staircase let $A(f)$ be incremental area. The implemented model sets $s_k^2(t)=t v_k^2/(\nu_k+t v_k)$, $\bar A_t=E[A(M_t)]$ for the future posterior mean $M_t$, and $r(\pi)=[\pi-(1-\beta)]_+/\beta$. Its calibrated paid-site identity is exact under its working law,

$$
G(b)=(\bar A_b-\bar A_0)r(\pi_0)+\bar A_b\{E r(\pi_b)-r(\pi_0)\}.
$$

Self-deletion is appropriate. There is a second subtlety worth logging. The code sets the baseline for every paid site from its local insertion score, including sites outside the returned report. A positive insertion score for a paid nonmember is an outside option in the proxy. It need not be utility currently realized by the two-cover reporter. Count these cases before attributing any empirical loss to them. The first term still rewards dispersion of a future estimate. For one always-safe paid site with current means (.99,0), an empty competing front and first-coordinate posterior-mean movement SD .1, the increment is

$$
.01\Phi(.1)+.1\phi(.1)-.01=.03509353.
$$

If the realized payoff is the latent site's area and it is always optimal to retain it, the information value is **zero** by iterated expectation. This is a mismatch of objectives, not faulty Gaussian integration. Conversely a measurement changing rankings at other sites can have real value even if the local site's score never crosses its admission threshold. An additive set of jobs can also each claim the same strip. A small LP gap certifies none of these approximations.

**One-change attempt to falsify this diagnosis.** On the original retained menu replace all $\bar A_t$, including the paid baseline, by $E[A(\Theta)]=\texttt{\_area}(f,\sqrt v,\ldots)$. This is the correct fixed-staircase latent-area factor if objectives are independent and one observes only constraint bins for stopping. It cannot value a switch between objective reports. Keep the pre-screen, outer refits and reporting. Thus original omission certificates do **not** transfer. Local matched B300 rollouts used all five dev seeds and the pinned post-search evaluator.

| Case | Mean unique, base → change | HV | CVR | Utility | Fallbacks |
|---|---:|---:|---:|---:|---:|
| ED | 155.2 → 173.0 | .33038 → .42326 | .2922 → .2238 | .12801 → .16567 | 0 → 0 |
| MG | 198.0 → 240.6 | .01271 → .00330 | .2000 → .4000 | .00793 → −.00337 | 2 → 3 |
| RZ | 65.4 → 85.6 | .74301 → .77680 | 0 → 0 | .40221 → .42050 | 0 → 0 |

ED gain is mostly seed 103. MG utility declines on **every seed**. In passive seed-102 comparisons, 3/12 ED, 24/32 MG and 8/50 RZ paid launches would become openings. Holding ED's original root fixed, just 1 of 94 fresh episodes would stop earlier, while 6 would continue past the observed stop. Prices and the value of prospective admission change together. Removing a positive curvature term cannot by itself set the correct budget split. These local trajectories and outputs are diagnostic, not another certified panel.


## 5. Two architectures and their common numerical foundation

I would change **one probability law** and **one comparison of jobs**, then stop adding machinery. The two routes below share the following implementation. None uses benchmark names, a known staffing formula, island coordinates, OOS labels, a fixed replication quota or a padded reference.

### Shared tail model — fit the crossing, integrate one dimension

Put $z=(\mu-\tau)e^{-T(h)/2}$, $z_\alpha=\Phi^{-1}(\alpha)$, $s=e^{\kappa/2}>0$. In the full tilted endpoint set $b=a/s$. Then

$$
g=z_\alpha+s(z-z_\alpha+b),\qquad
p_{\rm exc}=\Phi(g),\qquad p_{\rm exc}\le\alpha\iff z+b\le z_\alpha.
$$

Use the normalized observation density

$$
p(y)=\phi_{\mu,\sigma}(y)
\left({\Phi(g)\over\Phi(z)}\right)^{I}
\left({\Phi(-g)\over\Phi(-z)}\right)^{1-I},
\quad I=1\{y>\tau\},\quad \sigma=e^{T(h)/2}.
$$

Use log CDFs in both tails. At fixed parameters the likelihood still compresses to count, mean, SSE and exceedance count. Gradients of g in $(z,b,\kappa)$ are $(s,s,(g-z_\alpha)/2)$. Fit directly in these coordinates. For the original full-tilt prior use $p(b,\kappa)=s\,p_{\rm old}(s b,\kappa)$, including the log Jacobian. The finite-dimensional posterior approximation changes with coordinates. A Gaussian in $(\mu,h,a,\kappa)$ does not transform to a Gaussian in $(\mu,h,b,\kappa)$.

Condition that new joint Gaussian on h. Write $m,C$ for the conditional mean and covariance of $(\mu,b)$, $u=e^{-T(h)/2}$, $d=u(m_\mu-\tau)+m_b$, $v=u^2C_{\mu\mu}+2uC_{\mu b}+C_{bb}$. Admission becomes

$$
\pi_T=E_h\left[\Phi\left({z_\alpha-d\over\sqrt v}\right)\right].
$$

Use the inclusive indicator at zero variance, the deterministic h limit and PSD square-root dot products to avoid Schur cancellation. Integrate only h, with adaptive interval subdivision near crossings, tail error accounting and a reported unresolved state if the error interval straddles .75. Differences between two quadrature orders alone do not bound the error. For a rigorous fallback with outward-rounded arithmetic, standardize h, integrate over normal-probability intervals, bound d and v by interval arithmetic on each and add the omitted normal mass. Refine the largest contribution to uncertainty until classification or declared failure. For v identically zero, isolate roots or preserve the interval ambiguity. Keep κ in likelihood, emission probabilities and posterior draws. It disappears **only from classification given the other coordinates**. The included checks cover 5,967 full-law evaluations and three correlated integrals to floating-point precision. This is a new fit, not an exact drop-in transform of the old mixed posterior.

**Shrink predictions over two fitted laws.** Maintain the deployable Gaussian G and this crossing model T. For raw observations use predictive distributions $p_{m,t}(y)$ scored before the draw, initialized at equal weights. Update

$$
w_{m,t+1}={w_{m,t}p_{m,t}(y_t)\over\sum_l w_{l,t}p_{l,t}(y_t)} .
$$

A particularly lean choice uses only the single observed exceedance bit and each law's integrated Bernoulli forecast. I recommend that choice for identification. Use the actual predictable exceedance forecast, never π. The aggregate event log loss up to any time is at most the better cumulative expert loss plus $\log 2$, directly by telescoping the joint predictive mass. This holds for the two live experts on the **same** sequence, even under adaptive design. It does not guarantee chance calibration or outperform a different policy's data. With bit scoring the weights are predictive aggregation, not a full Bayesian posterior on raw data. Monitor sensitivity to early lock-in and the existing CDF score in parallel without a second selector.

At each review draw a **single shared latent model index** for an entire frozen scenario, or integrate it exactly. Then $\pi=\sum w_m\pi_m$ and the pair failure probability is $\sum w_m P_m(i,j\text{ both fail})$. Marginal variance includes between-model dispersion. Build the count experiment by concatenating weighted endpoint atoms and updating them by the frozen bin likelihood. Use one maximization after mixing. Reinitialize on the actual predictable weights only when replanning. This avoids both a third fit and the old interior tensor. Averaging expert-optimal acquisition values or replacing a mixture of latent laws with the event indicator of an averaged q would break the interpretation. Preserve the raw scoring order, the variance selection comparison and basis lock.

### Shared discovery

Keep 640 proposals, the current integer projection and four polish origins. Compute the full-model screening score on the raw pool **before** selecting the four, polish once and rank paid and fresh sites jointly by the same per-duration convention. Keep the existing deterministic protections, tie ordering and identical menu between matched policy comparisons. Cache shared moments and one-dimensional probabilities. Screen equality can also be obtained lazily by refining certified upper/lower score intervals until the top sets are separated, with full evaluation for unresolved ties. No decision is certified relative to an ungenerated point. Log actual root, duration, deletion table and action regret at matched replay states. For the replacement payoff, old scores can generate a common restricted menu but carry no omission guarantee for the new objective.

### Route S — structural repair of the existing finite portfolio

This is the **competing hypothesis**. Test whether fixing the law, polish and information timing is sufficient. Keep $H=h=\min(8,\text{remaining to a mandatory boundary})$, fixed objective integration and count grid. Use one first-draw sign of objective 2, the non-cost response in the ED representation, on all problems with positive predictive variance. It is a deliberately fixed low-cost test of the signed information channel. Use no mark if it is deterministic with zero predictive variance. Keep the original four-sign result as a historical control. For coordinate 2, with future posterior mean M and first response Y, define

$$
B_\pm(u,t)=E[(u-M_t)_+\mid \pm(Y_1-m)>0]
 =2\int_{-\infty}^{u}(u-x)\,\phi_{m,s_t}(x)
 \Phi\left(\pm{\rho_t(x-m)\over s_t\sqrt{1-\rho_t^2}}\right)dx ,
\quad \rho_t={v\over s_t\sqrt{v+\nu}} .
$$

Here $\operatorname{Cov}(M_t,Y_1)=v$ under the frozen Gaussian model. Use the analytic limiting branches at zero and unit correlation. If the latent variance is zero, the posterior mean is constant and both sign branches use its deterministic area. Insert these conditional positive parts in the same self-deleted strips. Their equally weighted mean recovers the original unsigned positive part. The other objective is integrated analytically. The assumed product law remains a limitation and a useful control. This tests whether **information about objective decisions alone** suffices.

For each job define $L_j(n,m)=\bar A_{j,m}(|n|)r(\pi_j(n))$ and subtract $L_{j0}$ only for paid jobs. Static gains $G_j(b)=E L_j(N_b,M)-L_{j0}$ use the pre-draw sign average. Compute the exact integer deletion portfolio

$$
F_{-j}(c)=\max_{\sum b_i\le c}\sum_{i\ne j} G_i(b_i),\quad b_i\in\{0,\ldots,h\},\quad G_i(0)=0.
$$

At depth t after the first draw let $\delta_j(t)=F_{-j}(H-t)-F_{-j}(H-t-1)$. Use centered continuation surplus

$$
S(n,m)=\left[\sum_k P_k(n)\{L(n+e_k,m)-L(n,m)+S(n+e_k,m)\}-\delta_j(t)\right]_+,
\quad S_h=0 .
$$

Choose the mandatory first action before seeing the sign by maximizing $F_{-j}(H-1)+G_j(1)+E[S(e_K,M)]$. Stop on ties. Keep zero-reward and subnormal safeguards. Implementation can reuse the signed integrals and static curves.

**Guarantee.** Backward induction is exact on the retained menu, declared law, information and one adaptive first job followed by static outside jobs. Every static portfolio with positive spend is available by forcing the first funded job's duration. The conditional expectation of a max dominates the max of conditional expectations. Substituting an upper deletion function shifts any stopped payoff by at most $\max_c(\bar F_{-j}-F_{-j})(c)$. This proves the corresponding LP envelope on that menu. A tighter optional omitted-root bound is $E L_h-L_{j0}\le\bar A_h\pi_0-L_{j0}$ under the product law, since the signed process after reveal is a submartingale, the area is separately convex, and $r(\pi)\le\pi$. Use the maximum over durations or an explicit envelope if monotonicity is lost numerically. Outside omitted jobs require a separate portfolio upper envelope. This is not a full-candidate certificate.

For J jobs and L atoms per job the main terms are $O(JL N+2J K N+JHh)$ with $K=4,N=\binom{h+4}4\le495$, using prefix/suffix tables and all-capacity convolution. It retains the frozen additive reward and the asymmetry between an adaptive first job and static competitors. If it wins all targeted contrasts, this is the smaller paper.

### Route R — buy information that changes the report, price every competing job symmetrically

**Recommended research route.** Its two separable changes are a utility over fixed possible reports and an adaptive gain per expected draw. This is a replacement for the local objective and its opportunity cost. It does not resurrect the two-site paired-probe heuristic.

**Finite decision problem.** At each review freeze scenarios $\ell=1,\ldots,L$ of latent site means and chance status, with probabilities $w_\ell$. Couple the paid frontier, possible challengers and each root using shared posterior feature draws. Include the model index. Use deterministic stratification of the Gaussian factor law with a fixed seed independent of outcomes. Start at 32 scenarios and test against 64 and 128 on fixed histories. A finite scenario approximation needs its own resolution study, especially for rare feasibility. Preserve feasible and infeasible mass by stratification for the sampled root where feasible. If using job-specific quadratures, compute a matched baseline for each and report disagreement with the common prior. Never insert observations of an unpaid site into the reporting universe.

Let C be the current paid report and D the alternative paid report maximizing the current lower strip score after removing the largest exclusive contributor, chosen once by physical geometry. For an empty C use the empty alternative. A minimal local report family includes empty, C, D and C with j removed if present. After purchasing j add the insertion of j into each of C and D and the singleton j. Remove duplicates by identity. Freeze these actions at the review, including any deterministic dominance cleanup. If j is paid its insertions are available at time zero. Use the **same paid library at zero for all roots** by including all paid versions in a common library, or compute the matched paid baseline per job with the same local alternatives at time zero and later. The latter is cheaper and is the proposed implementation. In that version interpret gains as local changes. C and its single-site competitors must sample common uncertainty to price substitutability. Larger libraries and the full terminal DP are checks of approximation error. This is an acquisition surrogate. Actual terminal eligibility, physical box, empirical guard and two-cover reporter stay frozen.

For every fixed report S calculate $u_{\ell S}=U_\beta(S;\ell)$ once using the physical reference and the exact exclusive deletion formula. Use latent feasibility in planning. Actual OOS finite-sample scores are still the registered evaluator. Given observation history n, write

$$
w_\ell(n)={w_\ell\prod_k p_{\ell k}^{n_k}\over\sum_r w_r\prod_k p_{rk}^{n_k}},\quad
P_k(n)=\sum_\ell w_\ell(n)p_{\ell k},\quad
V_j(n)=\max_{S\in\mathcal R_j(n)}\sum_\ell w_\ell(n)u_{\ell S}.
$$

Score $V_j(n)-V_j(0)$. Each fixed report's conditional utility is a martingale. The envelope is a submartingale when the feasible action set is fixed or expands on purchase. **Any unchanged optimal paid report has zero information gain in expectation.** A measurement at j that changes a choice between two other paid reports can now be valuable. Do not silently enforce fresh posterior eligibility at each hypothetical node and still invoke this proof. Such a shrinking action set requires a new stopping analysis. Audit discrepancy between the optimizing local report and the actual terminal rule at saved checkpoints.

**Observation law.** The first price comparison should use the existing four constraint bins on both sides. Then test one joint code of the same size for Route R. Let $I=1\{Y_3>\tau\}$ and $M=1\{Y_2>m_{2,0}\}$. Cross these into four symbols at every draw, with the threshold fixed at episode start. For scenario ℓ set $a_\ell=\Pr(I=0\mid\ell)$, $b_\ell=\Pr(M=0\mid\ell)$ from the fitted marginals. A Gaussian copula gives $p_{00}=\Phi_2(\Phi^{-1}a_\ell,\Phi^{-1}b_\ell;\rho_c)$, $p_{01}=a_\ell-p_{00}$, $p_{10}=b_\ell-p_{00}$, $p_{11}=1-a_\ell-b_\ell+p_{00}$. Handle atoms by exact marginal limits. Fit the single residual parameter by prequential joint-symbol log score on completed training histories only, with prediction integrated over latent scenarios, using first draws to avoid length weighting. Freeze it per episode. Use independent residuals as the nested control. This is a planning copula, not a claim of a joint compressed continuous-data likelihood. Recompute model-dependent tables when weights change. Four symbols keep 495 states but sacrifice safe-depth resolution. That is a serious RZ and Skew risk. Reject this code if it loses those cells or gives no incremental joint predictive score. It is never activated by benchmark identity.

For a higher-resolution check, reveal a single extra sign only with the first four-way constraint bin. Then carry the first pair $(k_1,m)$ and remaining counts n. Weights are proportional to $w_\ell p_{\ell k_1m}\prod_k p_{\ell k}^{n_k}$. The state count is $1+8\binom{h+3}4=2,641$ at h=8. Discarding the identity of the first bin is generally invalid. The included example gives .99083 vs .93204 for the same total counts and same mark. Use this only as a small reference calculation.

**Symmetric opportunity cost.** For each capped stopping rule $1\le T\le h$, let $g=E[V_j(N_T)]-V_j(0)$, $d=ET$. Choose

$$
\rho^*=\max_{j,T}{g\over d},\qquad
W_j(n;\rho)=\max\{V_j(n),\ \sum_kP_k(n)W_j(n+e_k;\rho)-\rho\},\quad W_h=V_h.
$$

The mandatory first-step residual is $Z(\rho)=\max_j\{\sum_kP_k(0)W_j(e_k;\rho)-\rho-V_j(0)\}$. This is a maximum of finitely many lines $g-\rho d$ of slope in $[-h,-1]$. It has a unique zero and $|\rho-\rho^*|\le |Z(\rho)|$. Start at the best fixed-duration ratio and update to g/d of the maximizing stopped job, carrying expected reward and duration in one backward pass. Exact arithmetic terminates over the finite family. In floating point use a bracket and report the residual. Choose stop on equal continuation value. With zero certified value preserve paid audits and a full-support tie rule. Execute only within the real calendar boundary, then replan.

The root maximization prices other *adaptive* jobs. It avoids treating an unused integer slot in a static deletion portfolio as a free call. Both a fresh site and a repeat can win. The ratio theorem is exact for the frozen efficiency objective and an additive regenerative problem with fresh copies of the opportunity set. There is no exact global finite-budget renewal claim for a changing GP. It weakly dominates fixed-duration ratios on identical jobs. Test the same report payoff with the old integer outside curve to isolate the price change.

**Cost and bounds.** Precompute path utilities and then contract a likelihood matrix against report columns, $O(JNL(K+D)+I J N K)$ for D local reports and I price iterations, excluding scenario construction and strip computations. Share likelihood terms across durations, use streamed job batches, and evaluate the common report once per scenario. If a retained-menu upper certificate is wanted, for fixed ρ the inequalities $W\ge V,\ W\ge PW_{\rm child}-\rho$ and the mandatory-root inequality $Z_j\le0$ for all j give an LP minimizing ρ. Feasibility certifies the upper bound. A realized policy ratio is a lower bound. An omitted root is bounded by $\sum_\ell w_\ell\max_{S\in\mathcal R_j^+}u_{\ell S}-V_j(0)$ since each job costs at least one. Compute it on the same finite law or explicitly restrict the claim to the menu. Original product-law omission bounds and static LP gaps do not transfer.

### Theorem contract for the manuscript

| [Roadmap claim](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/ROADMAP.md) | Route S | Route R |
|---|---|---|
| 1. Compression and separate confidence band | Endpoint likelihood compression survives. Keep ordered prequential scores and fixed-prefix band assumptions. | Same for marginal fits. Copula records need joint symbols and ordered forecasts. No automatic posterior coverage. |
| 2. Physical strip identity and certificate | Unchanged terminal DP. Model pair probabilities must be coherent. Use Fréchet for arbitrary dependence. | Same terminal DP. Local sample utilities are a planning approximation to the decision, not a new global guarantee. |
| 3. Stopping, prices and deferral | Same finite proof, now two signed branches. Matched D−I algebra requires the same experiment and baseline. | The finite Snell/ratio result replaces the original portfolio theorem. Keep integer theorem only for the matched control. Re-derive any deferral identity on that common experiment. |
| 4. Finite-lattice recovery | Preserve paid full-support audits, growing shortlist, shrinking guard, support, identifiability and strict-margin conditions. | Same. Separate training-to-validation shift and finite simulation error. No recovery promise for a different held-out distribution. |


## 6. Time, falsification and release decision

### Measured time versus engineering targets

Pooled B800 seconds over the three cells, using the [published table](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104/hpc_summary/v7_1_ident_summary.csv), including every slow run.

| Arm | Rebuild | Candidate prediction | Allocation | Online update | Wall |
|---|---:|---:|---:|---:|---:|
| Full | 47.50 | 26.13 | 17.15 | 8.72 | 100.46 |
| JointScreen | 52.88 | 58.42 | 18.96 | 8.92 | 140.21 |
| FirstSign | 54.60 | 27.38 | 32.72 | 8.44 | 124.12 |
| RawTilt | 44.37 | 430.90 | 15.33 | 9.16 | 505.39 |
| Commit | 23.58 | 16.63 | 10.28 | 7.02 | 58.28 |

Eliminating every candidate prediction would still leave Full at 74.33 s. ED alone spends 83.26 s rebuilding, Joint ED 104.4 and FirstSign ED 106.3. Online fit cost rises with distinct sites and the number of reviews. A cheap Commit run can reflect lost search. In the synthetic 500 cells the manifest requests optional traces, unlike the 800 cells. Profile on the same workers with identical output flags.

**Implementation budget.** Keep low-rank variance, lock and deterministic equality handling. Cache fixed-feature matrices, cross-products and factorizations between hyperparameter fits. For a frozen feature row b and site precision increment Δw update precision by $\Delta w\,bb^\top$ and the information vector by the corresponding change in weighted response, including downdates only when PSD checks pass. Rebuild on changed features, basis, hyperparameters or failed factor checks. Batch candidate projection, reuse shared posterior features, vectorize likelihood contractions, and avoid per-site Python quadrature. Separately time kernel optimization, factorization, variance fit, tilted fit and reporting. The old fixed full-refit schedule needs profiling. If it dominates, test one predeclared reduced schedule as a separate statistical change, with cold-fit comparisons and no dropped charged calls. Do not call stale predictions algebraically identical.

| Planning assumption | Rebuild | Candidate | Allocation | Online | Rest | Total |
|---|---:|---:|---:|---:|---:|---:|
| S, first acceptable prototype | 32 | 15 | 20 | 8 | 3 | 78 |
| R, first acceptable prototype | 32 | 15 | 13 | 8 | 3 | 71 |
| R, stretch | 24 | 12 | 11 | 8 | 3 | 58 |

These are **conditional engineering budgets**, not measured end-to-end predictions. There is no defensible unconditional sub-60 estimate yet. In 25 local toy menus per size, the R kernel with 495 states, 6 reports and 3–5 price iterations took median 8.26 ms for 24 jobs × 32 scenarios, 10.91 ms for 24 × 64 and 13.11 ms for 48 × 32. At 500 reviews the first is about 4.13 s. It excludes scenario construction, GP, copula, strip evaluation, rare paths and production safeguards. Budget the remaining time explicitly. Reject a runtime claim if the matched Slurm mean is ≥100 s. Flag any >250 s run for investigation and publish mean, median, p95 and maximum. Claim sub-60 only after timing the full panel.

One local MG104 Full replay warned at `_safe_quantile`. The Newton quotient can overflow on an almost-zero density. The bracket rejects infinity and bisects. A two-component fixture reproduced the warning and still gave the correct quantile −37.96927270. Check a candidate step against its directional bracket in log space **before** division. Treat zero error, zero density and singular support explicitly. Test under warnings-as-errors and check the returned mass residual or bracket width. No evidence links this warning to a certified failure.

### The smallest informative experiment

1. **Before search**, repair the audit extractor, confirm Null with raw counts, restore the test fixture, reconcile MG300 historical fallback metadata, and publish cohort and per-job IDs. Freeze a dev experiment manifest, scenario rule, objective units and all contrasts. Retain the v7.1 snapshots for diagnosis. No retrospective winner combination.
2. **Fixed-state checks.** On identical histories cross raw-pool ranking, exact separate vs joint retention and the stop mask. Compare first root, forced-root expected duration and log score, change to the outside price and first mismatch. Compare pre-draw endpoint predictions on the same history. Treat scores along diverged trajectories as policy outcomes. For R require stable first actions when doubling scenario resolution or publish that instability and withhold deployment. Measure current vs later loss of each useful report contributor without true labels in the optimizer.
3. **Mechanism panel.** Use ED300/800, MG300/800 and RZ300/800 × five seeds. Under the common law, menu and original four constraint bins, cross the old versus report payoff with integer versus rate allocation. This four-arm comparison isolates payoff, price and interaction. Add S with the single mark and R with joint four-symbol observations. Compare R joint against the same code with the copula correlation fixed at zero before claiming residual value. The tested first-mark and joint-symbol arms change different information sets. Do not subtract them to estimate a pure covariance effect. For a small-law bridge compare the old versus new law with the same screen and policy on shared histories. Run the two surviving candidates on all three remaining cells before promotion.
4. **Prune.** Retire TwoSite, DoubleH, unconstrained RawTilt and separate_fast from promotion. Keep the old exact-screen history as a diagnostic. Keep same-build Commit, Gauss, Hom and a force-one-draw-then-replan control. Commit optimizes deterministic duration under its own matched objective. The one-draw control uses the same root and horizon and replans after paying one. Keep original Unrep, FixedStage, NoBasis and all required external comparators for the registered gates. Report raw and certified utility, including valid OOS fallback wins. No broad promotion on a control-only or retrospective metric.
5. **Stop rule.** A recourse claim needs positive mean HV and utility against matched Commit on both B800 operational cells with no CVR increase, no reliance on a fallback and directionally stable paired utility under every one-seed deletion. This extra development screen does not relax a gate. If report/price improves but the one-draw control matches or beats adaptive stopping, drop recourse as the headline. If only calibration improves, retain the probability contribution and stop the dominance claim. If neither route closes both operational deficits while protecting RZ, pause architecture iteration before a larger panel.

### Cell-by-cell predictions and fixed tests

These are prospective directions, not fitted forecasts. Evaluate all thresholds on one arm.

| Cell | Route S expectation | Route R expectation and risk | Unchanged Phase-1 primary requirement |
|---|---|---|---|
| ED300 | Better polish, first responses shorten poor starts | Larger gain if fresh measurements change rankings. Weak common transfer can still starve entry. | HV ≥ .52786474, U > .20890349, CVR < .37777778 |
| ED800 | Should approach Joint with lower exposure to 102-like losses | Best test of opportunity cost, report substitution and spatial value | HV > .61760256, U > .25832843, CVR < .15079365 |
| MG300 | Biggest short-horizon screen risk | Most likely R failure if it buys cheap fresh sites without certifying any | HV ≥ .018291594, U ≥ .01223518, CVR = 0 |
| MG800 | Favorable FirstSign precedent | Price must allow long high-value certification. Demand recovery on 101 and 104 without sacrificing other seeds. | HV ≥ .017840402, U > .011412998, CVR < .04 |
| RZ300 | May improve without reliable retention | Report alternatives could preserve disappearing coverage. Joint symbols lose safe-depth detail. | HV > .93059084 and Hom, both islands 5/5 |
| RZ800 | Signed information has a serious regression risk | A durability test. Track every last loss of left coverage. | HV > .92445765 and Hom, both islands 5/5, high-coverage mean ≥ .99 |
| Skew500 | Both screen and mark previously hurt | Most vulnerable to event-only scoring and coarse safe bins | HV > .9682, U > .56661, higher HV and lower CVR vs Gauss |
| Spectral500 | Strong existing scale model should survive | Utility may improve independently of RMSE. Watch fewer informative repeats. | RMSE ≤ .33, HV ≥ .95785 |
| Null500 | Adaptive weights should avoid costly extra tilt | Tiny scenario gains can magnify estimation noise | Both absolute gaps < .01, CVR ≤ .01 |

All four operational cells also require no fallbacks, higher HV and U than matched Hom, and higher HV and lower CVR than matched Gauss. If an honest comparator reaches zero CVR, a strict lower-CVR requirement is unattainable in that comparison. Record the tie under the rule as written. The full [roadmap gates](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/c6cd8c31c68fa6fe3d058e5de0fa7c7351712ca9/workflow/ROADMAP.md) require additional methods, budgets and audits. Passing this experiment could only justify moving to them.

### Verification before promotion

- Check normalized side densities, compressed vs raw likelihood, Jacobian gradients, singular-support admission, Gaussian reduction, threshold equality and coupled model indices. Compare scalar integrals with independent nested integrals, including tails.
- Verify that changing a future outcome cannot change its forecast. Check the telescoping scoring identity and exact bin masses. Validate within-episode count beliefs against ordered paths with zero-probability symbols removed.
- Check paid self-deletion, duplicate coordinates and strict physical reference. Require zero latent information value on an unchanged optimum. Verify positive value on a two-report crossing and no free report of a fresh site.
- Exhaust all masks on small trees. Check constrained first action, ties, equality with static under uninformative observations, LP inequalities and price residual. The included two-draw example gives .217742 adaptive vs .180000 fixed gain per call, demonstrating that a genuine option premium can exist. It is no evidence of such a premium on ED.
- Preserve original raw-random-stream, paid audits, support diagnostics, rebuild interruption, reservation/commitment/delivery and seed firewalls. Measure omission separately from retained-menu LP error, probability error and rollout error.

**Bottom line.** A serious OR paper is possible around information that changes a constrained Pareto report, with a falsifiable value of deferral. The current empirical record does not support broad operational dominance. The matched development comparison should determine which mechanism deserves a larger test.
