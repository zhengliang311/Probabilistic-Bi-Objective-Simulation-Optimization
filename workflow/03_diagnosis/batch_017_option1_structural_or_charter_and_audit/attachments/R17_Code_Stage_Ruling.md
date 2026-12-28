# Round 17 | Code-stage ruling and manuscript handoff

**28 December 2026 · Option 1 · Operations Research, Simulation**

**Decision — Freeze the audited implementation and begin drafting.** I sign off on the structural package, the one-state acquisition intervention, the saved-report audit and the 15-state terminal selection study. The original 15-state full-menu experiment is incomplete. Keep that difference visible in the project ledger. An unqualified declaration of complete delivery against the original roadmap would be inaccurate.

The [ratified direction in the Round 16 brief](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/RPR_HetKG_R16_Decision_Brief.md#L23-L28) supports the bounded structural paper. The [Round 17 implementation plan](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/workflow/ROADMAP.md#L69-L82) goes further and names all 15 full menus. The [dossier](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/workflow/03_diagnosis/batch_017_option1_structural_or_charter_and_audit/05_plan_fidelity_and_integrity_audit.md) discloses the reduction. Record acceptance of that change separately from the technical sign-off. The 14 unexecuted menus are unnecessary for the narrow causal claim below. They remain required for a claim about all 15 menus.

## 1. Evidence and reproducibility

| Check | Finding |
|---|---|
| Code revision | [0332810615c1dd4586634b850cac94d632e0a750](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/0332810615c1dd4586634b850cac94d632e0a750) |
| Dossier revision | [16effff32a47365f683106cb39fc30ee4dac0285](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/16effff32a47365f683106cb39fc30ee4dac0285) adds only the dossier. The seven sources and evidence agree across the two revisions. |
| Scope of Git comparison | The diff from `9595314` is confined to `s_hetmoo_cov`, the Round 17 workflow folder and the roadmap. There are no tracked changes in the protected trees in this comparison. |
| Attachment provenance | All three supplied copies agree byte-for-byte with the pinned versions. |
| Seven-file digest | `34e68a790a004d00b410a378e4b764267b4d003ec24b18b2f53b10d61eaa3ae2` reproduced. The hash input is the repository-relative path, one LF and the file bytes for each entry in dossier order. |
| Independent local tests | GCC 14.2 and Python fallback each passed 35 tests with warnings treated as errors. Each skipped the Lean kernel test. |
| Lean evidence | I inspected the proof statements. Local Lean 4.37.1 was unavailable. The 36/36 results, Clang execution and kernel dependency listing rely on the [supplied audit](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/workflow/03_diagnosis/batch_017_option1_structural_or_charter_and_audit/02_codex_audit_signoff.md). It names the pre-commit checkout `9595314` with the package then untracked. Preserve the original file manifest and logs with the replication release. |
| Offline audit | The companion script reproduces the digest, named-action arithmetic, Fieller inversions, selected held-out contrasts, aggregate utility identities, all 115 mean differences and within-family Holm adjustments, and the selector bounds below. |

No Stage A1, optimization simulation or blind confirmation was executed in this review. The archived sign-off provides the evidence about earlier HPC execution. The package makes no use of an unpublished comparator in these analyses. The frozen framework does carry historical helper imports through the problem factory and baseline module. Limit the exclusion statement to citations, comparators, datasets and results. A blanket claim of no transitive legacy imports would be incorrect.

The [committed evidence](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_cov/verification) includes all named pairwise scramble estimates, selected validation vectors, top ranks and tracked actions, selector reports and aggregate score tables. It does not include the complete numeric action arrays, 128 original shards, 15 original snapshot archives or all seed-level outcome records. Consequently, independent reconstruction of every action rank and raw signed-rank statistic requires the separate source archive. The companion script does not simulate missing evidence.

**Replication release.** Preserve the snapshot hashes and source/build key for each run, separate coupled and local arrays with resolution and scramble indices, ranked menus, anonymized paired seed-level scores and sufficient area statistics, identification of omitted reports, Lean output and exact compiler versions. A compressed array of per-action scramble means is sufficient to recompute rankings without recomputing every posterior draw. Use a clean build directory for each native compiler because [the native loader](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_cov/_coverage_dp_c.py#L104-L125) caches by source modification time. These are release requirements for independent replication, with no new simulation requirement.

## 2. The main numerical findings and their limits

### The named Microgrid intervention

For one frozen state at 227 calls, let $\Delta=g(226,1)-g(1755,2)$, in normalized area per call. The 16 scramble estimates give the following contrasts at 1,024 draws.

| Pricing or availability intervention | $\Delta$ in units of $10^{-6}$ | What changes |
|---|---:|---|
| Legacy $L_2$ | +378.279 | Reference |
| Legacy $L_2$ with joint inclusion of 226 and 211 prohibited | **−21.843** | Only report availability |
| Reprice locked legacy reports | −59.838 | Only overlap price, with matched pre-state repricing |
| Reoptimize neutral two-witness score | −64.588 | Overlap price and report choice |
| Reoptimize sharp all-cover $W$ | −64.649 | Also restore all covering witnesses |

**The second row is a useful additional result.** For each post-draw archive the value with joint inclusion prohibited is $\max(d_{226},d_{211})$. Site 226 is a new opening, absent from the initial report family and from the result of opening 1755. Consequently the paired contrast after forbidding the pair is exactly $\Delta_{\rm old}-P_{226,211}$ using the saved per-scramble pair decrement. The nominal one-sided 95% upper bound is $-2.08980\times10^{-5}$. Merely making that report pair unavailable reverses the named ranking under the legacy score. This is an additional analysis of saved vectors, not an independent validation run. Pair and cluster decrements agree to approximately $1.1\times10^{-19}$ on these vectors. This does not establish an identity on other archives or a full-menu result for the prohibition.

Define the removed fraction as $1-\Delta_{\rm new}/\Delta_{\rm old}$. Values above one signal reversal. Neutral and sharp pricing give 117.074% and 117.090%, with one-sided lower endpoints of 116.997% and 117.014%. They are signed ratios, not shares of total simulator performance. The near agreement of neutral and sharp results shows that, for this comparison, repricing the overlap drives almost all of the change. The registered legacy veto remains in the record.

**Suggested manuscript text**

> We selected the Microgrid state because it accounted for 89.87% of the earlier five-state reference loss. We held the archive, action menu and innovation law fixed and changed the rule for valuing or admitting reports. The experiment identifies a change in the conditional ranking at this state. It does not estimate the effect of deploying a different sequential policy.

> For both revised objectives, action 5266 ranked first among 5,337 evaluated site–horizon pairs. It was also the first-half challenger and the previously chosen action, so every held-out difference against that action was identically zero. The prior legacy winner ranked 97th. These are estimates on the specified menu and numerical design. They provide no simultaneous certificate that the exact integrated gain is greatest at action 5266.

The sharp runner-up trails by $7.97\times10^{-7}$, only 0.187% of the estimated best gain. The zero lower bound gives no upper bound on regret against an unobserved best action. Avoid the phrase “zero cluster displacement” unless the clusters were defined ex ante. The defensible claim is that the original choice regains the top estimated rank.

The neutral single-site experiment is independently optimized. It picks 5265, also at 1755, with $b=1$. The coupled experiment values $b=2$ more highly. On eight held-out scrambles the single-site choice loses 2.4469% under sharp pricing and 2.4403% under neutral pricing. The [actual A11 execution](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py#L969-L991) spends one draw and replans under either horizon. Only A11-Commit commits the entire batch. This is a difference in priced horizon with identical first site.

The 512 draws are nested in the 1,024 draws. The [selection and inference code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L278-L331) splits the 16 scrambles 8/8 for the menu contrast. The designated pair comparison uses all 16. The nominal one-sided Student/Fieller endpoints quantify numerical integration uncertainty conditional on the fitted state and choices. Round 16 already recorded a 256-draw analysis of this pair. State the tag and its relation to that pilot if known. This design is not independent confirmation across simulator seeds.

Keep the original 50.7854% legacy state loss separate from the 50.6795% fresh two-action estimate. The 10.1985% figure is the earlier five-state aggregate. None is a measured terminal HV reduction.

### The saved-report audit

| Data | Scored reports | Positive shared failure at the implemented tolerance | Stored legacy scores checked |
|---|---:|---:|---:|
| Production, six planned methods only | 720 | **289** | 0 |
| Production including ablations | 1,440 | 486 | 0 |
| Development | 1,129 | 328 | 1,129 |
| Mechanism | 330 | 61 | 330 |
| All three datasets, without double-counting the first row | 2,899 | 875 | 1,459 |

**Suggested manuscript text**

> Among 720 production reports from the six planned methods, 289 (40.1%) contained a region covered by multiple recommendations that all failed the saved out-of-sample test. The corresponding figures were 141 of 360 for emergency staffing and 148 of 360 for Microgrid. At the common evaluation price $\beta=0.25$, eight of 36 method-by-problem-by-budget means changed from positive to negative. These are descriptive counts on fixed recommendations.

> We used normalized objective coordinates and classified operational designs using the stored out-of-sample violation estimate and the physical threshold $\alpha=0.05$. These labels have sampling error. We evaluated the same saved reports under both rewards. No method was rerun, and we make no inference about a method's intent to exploit the scoring rule.

Use $B_{\ge2}>10^{-12}$ to describe the implemented positive-event threshold. The CVR is the mean of report-level infeasible proportions, with the empty report assigned one. The stored production objectives and violation estimates are rounded in the [parent runner](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_v2/runner_v2.py#L195-L216). Do not label them ground truth. Production has no saved `u_beta` field in these checks. The 1,459 matches apply to the two other datasets, with reported maximum discrepancy zero on HPC and $6.67\times10^{-15}$ on the independent Windows replay. Of 8,020 planned records across these archives, 5,120 synthetic production records lacked recommendations and a single development ablation was absent. The six-method production subset covers the two operational cases. The broader synthetic comparisons come from development.

**Inference.** The code pairs by seed, removes exact zero differences, uses a two-sided signed-rank sign distribution with average tied ranks, and adjusts five comparisons at a time within dataset, problem, budget and utility. State the conditional sign-symmetry assumption. The tests concern a signed-rank null, while the displayed direction changes concern sample means. Of 115 contrasts, 14 reversed their mean direction, four in production and ten in development. All four production reversals occurred on Microgrid. All 14 were nonsignificant under both rewards. The same ten production contrasts rejected under each reward. At five paired seeds the smallest attainable unadjusted two-sided p-value is $2/2^5=.0625$. The development significance comparison therefore cannot change at 5%. No equivalence claim or direct test of a method-by-reward interaction follows. Such a test would have to use paired changes in the bonus itself.

**Additional descriptive sensitivity.** The three positive-to-negative ED means for BoTorch-qLogNEHVI are sensitive to the chosen price. For a fixed report sample let $h=\overline H_+$, $e=\overline{B_1}$ and $b=\overline{B_{\ge2}}$. Opposite mean signs occur for

$$
\frac{e}{h+e}<\beta<\frac{e+b}{h+e+b}.
$$

Recover $h$ from the production physical HV mean divided by the product of the reference coordinates, $e=(h-\bar U_{\rm excl})/3$ and $b=(\bar U_{\rm excl}-\bar U_{\rm cov})/3$. The ED budget intervals are (.23544, .49634), (.05325, .25424) and (.06590, .27310). Their joint interval is only **(.23544, .25424)**. This is an arithmetic sensitivity check holding the saved reports and labels fixed. It does not change the frozen evaluation. Lead with the distribution of the failed area and show the zero crossings as illustrations. The SHetKG mean itself crosses zero on Microgrid at both 500 and 800 calls.


### Selection on identical archives

Compare three report generators using the same archive and the same coverage score. Include size beside value. The [parent selector](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_v2/voi_kg.py#L338-L388) filters for eligibility, removes mean-dominated points, and iteratively prunes exclusive areas below $10^{-4}$ while at least two points remain.

| MG fraction | Parent size / $W$ | Legacy $L_2$ size / $W$ | Sharp size / $W$ |
|---|---:|---:|---:|
| .25 | 2 / .001509329 | 4 / .001484339 | 3 / .001531375 |
| .75 | 1 / .000996050 | 7 / .003726630 | 8 / .003726637 |
| .95 | 2 / .002251697 | 8 / .004837468 | 11 / .004874867 |

**A bound that changes the interpretation.** Write $W_{\rm ND}$ for the best coverage attainable on only the unpruned, eligible, geometrically nondominated set. At .75 the legacy optimizer selected seven designs with **zero** eligible dominators. This is a feasible witness, so

$$
0\le W^*-W_{\rm ND}\le W^*-W(S_{L_2})
=7.00579\times10^{-9}.
$$

As a share of the full $W^*$ improvement over the parent this upper bound is **0.000257%**. Nearly all of the apparent 3.74-fold improvement is attainable using nondominated designs alone. At .25 the sharp optimizer itself contains no dominated sites. These results preclude using the headline ratios to quantify the value of retaining safer dominated sites. They do provide evidence that the parent filtering rule can discard valuable coverage.

For a decomposition on the original arrays, compute $W_{\rm ND}-W(S_{\rm parent})$ and $W^*-W_{\rm ND}$ separately, using the same strict tie convention. This needs only the 15 paid geometry/probability arrays. It is optional unless the paper claims an empirical effect specific to expanding the eligible archive. The 36 safer selections are site–snapshot incidences across three trajectories, not 36 independent or necessarily distinct sites. The reported reliabilities are model-based.

The recorded scaling file has `repeats=1`. Label the millisecond values single timings on the specified fixtures. The 32.7-fold ratio at $m=600$ compares two implementations of legacy $L_2$. The synthetic sharp solver timings end at $m=400$ and the separate ED snapshot has 467 eligible sites. These results support feasibility on the tested archives. Give analytical complexity proofs independently of these wall times.

## 3. Mathematical and proof boundaries

### What makes selection nontrivial

For eligible sites put $q_i=(p_i-c)/\beta\ge0$. In normalized coordinates there is an exact lifting identity

$$
W(S)=\mathrm{HV}_3\left(\{(x_i,y_i,1-q_i):i\in S\},(1,1,1)\right).
$$

Integrating vertical sections proves it. Without a restriction on the report, every eligible design can be included, since union volume is monotone. The optimization problem requires a strict antichain in the **original two objectives**. Justify it as a report of trade-offs in two performance measures, with reliability a qualification and valuation input. If the decision maker can use a reliability backup even when it is dominated in the other two measures, acknowledge the opportunity cost of this requirement.

For example, the two points $(.1,.1), p=.76$ and $(.2,.2), p=1$ have a best strict-antichain value .6400. Reporting both gives $.64+.04(.81-.64)=.6468$ if that restriction is removed. Hence the strict antichain is substantive and cannot be derived by invoking ordinary 3D nondominance.

Sharpness is over arbitrary joint laws with the given marginals and fixed geometry. The common-uniform coupling attains the simultaneous lower probabilities of at least one success. For a general fixed report the exact density can be negative on an ineligible singleton. For the optimum over strict antichains one may instead use the positive part, since deleting a nonpositive site preserves admissibility and cannot hurt the remaining coverage. That step matters for extending the finite proof to the optimal value.

**Suggested manuscript text**

> We fix the archive, objective rectangles, and a downward-closed family of geometric reports that includes abstention. Taking positive parts before optimizing is valid because nonpositive alternatives can be deleted. The resulting maximum of convex functions is convex and obeys the common area-weighted Lipschitz bound. For a martingale update of the marginal probabilities this yields nonnegative expected information value. The conclusion need not extend to updated geometry, changes in the feasible report family, or misspecified posterior updates.

The old utility also has a convex robust score for a fixed report with fixed geometry. The discontinuity comes from the interaction between eligibility tied to the updated probabilities and the overlap reward. The loss of $.0375$ is a limit under compulsory updating at the boundary. Free disposal of information with an unchanged decision set is a different experiment. The vanishing-correlation impossibility is a nonuniform counterexample for the specified frozen-other-sites rank experiment along a sequence approaching eligibility. It does not imply a fixed positive loss for each fixed archive, or failure of all lookahead policies. The RZ sensor value from Round 16 was computed under legacy pricing. Its numerical persistence under $W$ is untested here.

### Optional strengthening for the analytical manuscript

The following characterization is additional to the audited package. It sharpens the uniqueness claim by replacing a direct assumption of failure multiplicity invariance with a continuity requirement in a stated class.

**First-discount lemma.** Fix $0<c<1$. Let the local payoffs be zero for uncovered targets, one whenever any cover succeeds, and $-\gamma_k$ for $k$ covers all failing. Suppose $\gamma_1=c/(1-c)$ and $0\le\gamma_{k+1}\le\gamma_k$. Optimize the sharp marginal-only worst expectation over eligible strict antichains with abstention. Continuity in the marginals for every finite geometry holds if and only if all charges equal $\gamma_1$.

**Proof.** A common uniform variable makes the worst density at a point with $k$ covers equal to $m-\gamma_k(1-m)$, where $m$ is their largest marginal. If all charges are equal the positive-part argument proves continuity of the optimal value. Otherwise let $k$ be the first index with a strict discount. Choose exactly $k$ incomparable points with joint overlap $I>0$. Give the first $k-1$ probability $p_*>c$ and let the last probability rise to $c$ from below. Before entry, the full set of $k-1$ maximizes constant positive density on its union. At entry, the new site's exclusive area earns zero. All overlap of multiplicity below $k$ retains its former density. The joint overlap gains exactly $(\gamma_1-\gamma_k)(1-p_*)I>0$. No proper subset can earn this premium since its multiplicity is below $k$. Thus the optimum jumps. This proves necessity. A weak symmetric boundary signal gives the corresponding negative half-jump for this fixture.

The companion script checks first discounts at multiplicities 2 through 8 with exact rational arithmetic. The argument is analytical and has not been Lean-verified. It is a characterization within the specified nonincreasing class, with all report sizes available.

### Exact formal scope for the Electronic Companion

> The Lean development checks the scaled finite-cell partition identity, the redundancy and half-jump arithmetic, the finite weighted martingale and Lipschitz inequalities for a fixed list with positive-part density at $\beta=1/4$, and the pair-exclusion and pivot inequalities with equality for a highest-weight pivot. The Gaussian limit, acquisition counterexamples, extension to an optimized report family, attainment under arbitrary dependence, complete inside/outside induction, complexity bounds and executable implementations are justified separately.

See [StructuralOR.lean](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean) at the four theorem declarations. Pair exclusion uses optional maxima or an explicit zero-valued abstention. The DP proof must show both directions. Any pivot assignment gives a lower value for its selected report, and recursively choosing a highest-weight pivot realizes the true maximum density. For deletion, every tree omitting sorted site $r$ has an empty leaf interval that straddles $r$, and conversely. Explain strict coordinate ties and the sentinels. State $O(m^3)$ time and $O(m^2)$ space for sharp all-cover values and deletions. The faster $O(m^2\log m)$ solver optimizes the conservative last-two-witness score. It need not optimize the sharp legacy value on triple overlap.

The corrected roadmap now distinguishes the continuous limit from finite enumeration and uses 22 protected directories and the implemented $10^{-9}$ storage tolerance. Retain these corrections. The remaining small-$\beta$ floating residual in [coverage_dp.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py#L65-L93) is outside the frozen empirical setting. For an arbitrary-price API, return the directly measured bonus and a separate reconciliation residual. Do not assert exact nonnegativity of the floating implementation at every price.

## 4. Prior art and Section 6

The positioning is a combination of a report-specific risk model, a discontinuity and approximation theorem, and simultaneous **reoptimized** deletion values for an archive constrained in two projected coordinates. Avoid sweeping priority claims. The following are important comparison points.

- [Bringmann, Friedrich and Klitzke](https://doi.org/10.1145/2576768.2598276) and [Kuhn et al.](https://doi.org/10.1162/EVCO_a_00157) treat cardinality-constrained selection. Include Miguel M. Duarte in the latter's author list.
- Contrast the lifted problem with [Maximum Volume Subset Selection for Anchored Boxes](https://arxiv.org/abs/1803.00849) and [the survey of hypervolume problems and algorithms](https://doi.org/10.1145/3453474). Computing the contribution of a point to a fixed set and choosing a replacement report after that point disappears are different optimization tasks.
- For fixed $S$, the lower expected successful area is the convex closure of a submodular coverage function, equivalently its Lovász extension. See the [convex closure and Lovász extension discussion](https://theory.stanford.edu/~jvondrak/CS369P/lec17.pdf). The common-threshold coupling should be credited as standard machinery.
- [HVKG](https://proceedings.mlr.press/v202/daulton23a.html) is a one-step information acquisition with a different terminal value. Its general lookahead idea is prior art. [MORBO](https://proceedings.mlr.press/v180/daulton22a.html) is UAI 2022. Correct the [SAASBO](https://proceedings.mlr.press/v161/eriksson21a) authors to David Eriksson and Martin Jankowiak. Keep local constrained variants distinct from the published algorithms.
- Treat the two-expert log-loss guarantee as a supporting prediction result. Three observed streams do not establish calibrated recommendation probabilities or an end-to-end advantage.

**Suggested order for Section 6**

1. **Design and scope.** Give the three estimands, their sampling units and their evidence sources in a small table. State that the full menu was evaluated on one purposefully selected state.
2. **Does the payment rule change a decision?** Lead with the Microgrid sign reversal, especially the unchanged-price pair prohibition. Present the full-menu ranks next. State that the priced horizon changes while the next simulated site remains fixed.
3. **How often do shared failures matter?** Lead with 289/720, then show paired mean-score examples for ED and the adverse SHetKG Microgrid case. Explain the distinction between crossing zero and reversing a comparator contrast. Put full tables and tests in the EC.
4. **What can the decision maker compute?** Present the 15 fixed-archive outcomes with report sizes, the nondominated bound, and solver scaling. Explain the practical cost of the parent's exclusive-area filter.
5. **Scope and implications.** Explain when a failed target should be charged once, when unique responsibility may be the intended criterion, and what the experiments cannot establish about live deployment.

The paper can begin drafting within this scope. There is no need to reopen A1, modify the historical scorecards or touch any confirmation seed.

