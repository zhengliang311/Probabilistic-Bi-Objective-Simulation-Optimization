# FH-HetKG · Round 15 independent architectural verdict

**28 December 2026 · Decision on development seeds 100–104 · `direction_refuted` for the standalone flagship**

[Commit 8ff2332](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/8ff23328b9a5dff7b8943cacbc4c832352191bbc) · [Roadmap and stop rule](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/ROADMAP.md) · [Dossier](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/05_plan_fidelity_and_integrity_audit.md) · [Gate report](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/hpc_summary/V7_2_MECH_GATE_REPORT.md) · [Seed rows](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/hpc_summary/v7_2_mech_runs.csv) · [Factorial CSV](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/hpc_summary/v7_2_mech_factorial.csv)

## 1. What the stop rule settles

The proposition at risk was that one standalone finite-horizon policy could justify operational within-site recourse, close the two operational deficits and protect disconnected-front recovery. Its declared survival condition failed. **Stop architecture expansion now.** Preserve the negative evidence. Seek a separate mandate for an isolated parent-based decision experiment. Do not promote an arm retrospectively, expand to the synthetic sentinels, or open confirmation.

The decision is decisive for the program. A Snell optimum still has mathematical content. Its fixed coupled scenarios, signal bins, local reports and frozen outside options define a smaller experiment. Adaptive stopping weakly dominates deterministic durations inside that experiment when policy classes nest. The realized optimization changes the next jobs, GP, data collected and final admissibility. An inner-model ordering supplies no ordering of these policies without bounds on model and continuation error.

Earlier versions varied the design and reused these same seeds. They are a history of unsuccessful attempts at joint closure. Counting independent replications of the same hypothesis would overstate the evidence. v5 Stop actually posted ED-800 HV .616104, CVR .06460 and U .262338. v7 SingleH posted MG-800 HV .017840, with worse CVR .10 and U .010758 than the parent. The evidence rejects the flagship promise. Individual component wins remain informative.

### Scope of verification

The three uploads match the pinned copies. I checked 65 manifest source entries and the six-file source binding `e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645`. The v7.2 tests reproduced 51/51 with warnings treated as errors. The [certificate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/hpc_summary/MERGE_CERT_v7_2_mech.json) records 24/24 new and 34/34 frozen valid receipts. I reconstructed 102 five-seed groups, rational equal-seed CVR, 198 paired and 18 factorial contrasts including signed ranks, Holm adjustments and operational seed deletions. The certified panel contains 330 new and 180 frozen results. Its correct formal state is **G1–G4 WITHHELD, G5 PENDING**.

The compact data do not contain complete decision histories, every HPC shard or response-level fit attribution. The 31/194, 93/224 and step-409 traces below are dossier evidence. I did not independently replay them or inspect every cluster receipt. This review used source tests and mathematical fixtures. No new panel, confirmation run, repository edit or submission was made.

## 2. What failed and why

Entries are HV / CVR / utility. Operational HV uses strict held-out feasibility. Synthetic HV is a ratio. CVR averages per-seed fractions. The simulation’s 5% chance constraint and the fraction of falsely recommended sites measure different quantities.

| Cell | SHetKG | R | S | Best v7.2 HV |
|---|---|---|---|---|
| ED 300 | .527865 / .378 / .20890 | .288744 / .414 / .00694 | .461087 / .100 / .19822 | S .461087 |
| ED 800 | .615489 / .151 / .25569 | .482157 / .159 / .20080 | .545458 / .156 / .22073 | R-Gauss .570268 |
| MG 300 | .005679 / .440 / −.00080 | .005078 / .514 / −.00795 | .001636 / .900 / −.01259 | R-Hom .012277 |
| MG 800 | .017144 / .040 / .01141 | .012935 / .300 / .00852 | .008249 / .257 / −.00138 | R-Gauss .013302 |
| RZ 300 | .831307 / .007 / .44811 | .900978 / 0 / .48773 | .575753 / 0 / .31167 | RewardOnly .981411 |
| RZ 800 | .912482 / .008 / .49308 | .911210 / .023 / .49267 | .746547 / 0 / .40413 | RewardOnly .993273 |

### 2.1 Recourse fails for different reasons on each cell

[Analyzer, `_contrast`, `_recourse` and `_gates`](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/analyze_v7_2_dev_on_hpc.py) · [Optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v7_2/optimizer_v7_2.py) · [Allocation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v7_2/allocation_v7_2.py)

R minus each control must have higher HV and utility, no higher CVR, strictly positive minimum leave-one-seed-out utility difference and zero R runs with no admission.

| B=800 | ΔHV | ΔCVR | ΔU | min LOO ΔU | Actual failed predicates |
|---|---:|---:|---:|---:|---|
| ED vs Commit | +.045833 | +.003175 | +.029817 | −.003083 | CVR, LOO |
| ED vs OneDraw | +.000217 | −.125031 | −.003993 | −.053744 | U, LOO |
| MG vs Commit | +.003550 | +.100000 | +.006345 | +.002968 | CVR, one fallback |
| MG vs OneDraw | +.006252 | −.242857 | +.012475 | +.002234 | one fallback only |

ED has zero terminal fallbacks for R. Both MG contrasts pass the LOO utility test. **MG seed 100** returned a successful fallback with HV .0138641, U .00927365, certified U zero. On **102** both recommendations violated, HV zero and U −.00065160. A rescue must address abstention and false admission. Recoding a fallback would change the trial.

Commit compares the best fixed-duration rate on frozen jobs. OneDraw computes the adaptive root and forces one draw before replanning. The second tests persistence after choosing that kind of root. A separately optimized one-step KG is a different control. S has no matched recourse controls here. All four misses reject the operational headline while leaving evidence of value on MG versus OneDraw. R-OneDraw also attained .9923 and 5/5 islands on RZ-800.

### 2.2 The island improvement comes mainly from fewer catastrophic misses

Let A, B, C, D denote Control, PriceOnly, RewardOnly and R. Report is $[(C-A)+(D-B)]/2$, rate is $[(B-A)+(D-C)]/2$, interaction is $D-B-C+A$. Transfer decisions need the two simple effects.

| HV | Report with integer price | Report with rate price | Report main | Interaction |
|---|---:|---:|---:|---:|
| ED 300 | −.196624 | −.162886 | −.179755 | +.033738 |
| ED 800 | −.057105 | −.045776 | −.051440 | +.011329 |
| MG 300 | −.005398 | +.000140 | −.002629 | +.005538 |
| MG 800 | −.001112 | +.005013 | +.001951 | +.006125 |
| RZ 300 | +.241332 | +.079828 | +.160580 | −.161505 |
| RZ 800 | +.163510 | +.002315 | +.082912 | −.161195 |

ED-300 also sees +.415476 CVR and −.243492 U from the report factor. MG-800 has a small positive mean HV effect alongside +.175 CVR and negative mean utility effect. The rate price almost erases the RZ-800 report benefit. The report path changes the transition integration along with the payoff. The factorial identifies a deployed package. It cannot isolate a pure reward mechanism.

| RewardOnly minus SHetKG HV | s100 | s101 | s102 | s103 | s104 |
|---|---:|---:|---:|---:|---:|
| RZ 300 | +.39119 | +.39826 | −.01695 | −.00492 | −.01705 |
| RZ 800 | +.40162 | +.00683 | +.00389 | −.00770 | −.00069 |

At 300 the three parent-success seeds average .994622 under SHetKG and .981646 under RewardOnly. At 800 the four successes average .993816 and .994399. Seed 100 alone contributes .080325 of the .080791 mean advantage. This descriptive decomposition conditions on parent success. It cannot estimate treatment effects in a future subgroup. RewardOnly has 5/5 two-island recovery and zero CVR at both budgets, but only 4/5 reach .99 at 800. Each report main effect has five positive signs, two-sided signed-rank $p=.0625$, within-cell Holm $p=.1875$. These refer to factorial contrasts. RewardOnly wins 2/5 and 3/5 against the parent.

### 2.3 Empty fronts and quadrature error are separate problems

When C is empty, its deletion alternative D is empty. Only the empty set and singleton j remain after purchase. For in-box singleton area A (zero outside), feasibility F and $p_n=P(F=1\mid n)$,

$$
V(n)=[E(A(4F-3)\mid n)]_+
=[4E(A\mid n)(p_n-.75)+4\operatorname{Cov}(A,F\mid n)]_+.
$$

A paid job subtracts its pre-purchase optimum. If no positive-mass node is both feasible and in-box, the singleton value is zero. The converse fails. In a two-state model with constant positive area and per-draw likelihood ratio at most M in favor of feasibility, prior odds times $\max(1,M)^h\le3$ prevent every crossing. With $p=.1,M=1.5,h=8$, $1.5^8/9\approx 2.848<3$. Even infinite quadrature resolution gives zero information value. Such a site may still inform nearby sites or a later horizon.

Independent objectives and constraint-only observations imply zero covariance under a product law. Finite scenario pairing can introduce artificial covariance. [`_scenario_plan`](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v7_2/surrogate_v7_2.py) uses the same 16 latent input rows per active expert at L=32, including antithetic pairing. These are not 32 independent Bernoulli trials. The audit samples at most five milestones per run, counts two null roots as agreement and does not measure regret. Report-arm cell means range from **.32 to .76**. Both winning RewardOnly RZ cells have .52. Low agreement merits a common-reference regret audit but cannot identify bias or its direction.

`no_switch` counts job-level zeros. A uniform tie draw needs an all-zero decision. Scheduled recovery audits are separate. The dossier reports 31/194 and 93/224 tie draws on ED-300 seed 101 for R and R-Gauss and delayed ED-800 eligibility to step 409 for R in one trace. This is a credible failure mode. R-Gauss nevertheless did better on the cited seed. More scenarios alone cannot cure a bounded likelihood ratio.

### 2.4 Search and deterministic fitting

[`_pool`, `_oblique` and `_openings`](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v7_2/optimizer_v7_2.py) include coordinate and spectral directions, oblique combinations, multiple scales, crossover, uniform proposals and four polish origins. A DC move can change every hour. RZ has five decision dimensions with a two-coordinate front projection. The [parent](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v2/optimizer_v2.py) has 1,600 proposals, ARD mutations, oblique and collective moves and three polish origins. Its higher useful search coverage is plausible. The literal single-ray explanation is inaccurate.

| B=800 mean unique designs | Parent | R | S | PriceOnly | R-Gauss |
|---|---:|---:|---:|---:|---:|
| ED | 759.8 | 648.8 | 531.8 | 583.6 | 710.0 |
| MG | 738.8 | 620.0 | 321.0 | 368.2 | 669.6 |

ED S and PriceOnly beat R on HV with fewer uniques. MG-800 R-Gauss gains HV and CVR over R but loses U (.00621 vs .00852). R-Hom loses all three against R there. MG-300 R-Hom leads all methods. ED-800 R-Hom and R-Gauss improve HV and U over R while worsening CVR. The ED-300 seed 101 staffing comparison is consistent with better placement. Its 173 eligible sites describe the trajectory, not immediate calibration. Compare generator coverage on identical frozen states with a common acquisition, equal size first and then 640 versus 1,600. Do not impose a 95% unique quota.

[ED cost](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/engineering_cases/ed_staffing_24.py) is $(w^\top x+.15\sum_h|x_{h+1}-x_h|)/220$ with cyclic indexing. It is deterministic and piecewise affine. Rejecting a globally affine exact fit can be correct. [`fit_kernel`](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v7_2/surrogate_v7_2.py) minimizes the objective over finite qualified phases with projected residual at most $10^{-3}$. A single qualified phase suffices. If none qualify it uses starting parameters with protection against an unsupported pure linear endpoint. Reconditioning still occurs. Across new runs I counted 586 fit nonconvergences, 69 fixed fallbacks exclusively on ED-800, 12 rebuild interruptions and 12 inference exceptions, zero support failures and zero unresolved admissions. R’s five ED-800 counts are [1,2,1,2,2]. These counts sum over responses and banks including fits that need not drive a deployed prediction. They cannot assign all 69 to Obj-1 or prove causation. MG-800 and ED-300 fail without any such events. Log response, basis, selected bank, residual, fallback reason and first changed action. Retain black-box equality detection. Never feed the benchmark formula to the optimizer.



## 3. Strategic comparison

| Option | What it buys | Decisive limitation | Disposition |
|---|---|---|---|
| A. Parent-based decision rule | Preserves an operationally credible search and conditioning control. Tests whether a better terminal decision changes exploration. | Proxy error, tail adaptation, speed and transfer are unproved. | Best new research bet after a signed fork. |
| B. Repair v7.2 | Continuous discovery, more diverse candidate sets, cleaner diagnostics and better quadrature could each help. | No lower bound reaches any requested benchmark number. The pricing interaction remains large. | Reject as a further flagship iteration. |
| C. Stop and escalate | Honors the declared survival criterion and protects confirmation. | Gives up immediate expansion. | Execute as the decision now. A, failure-boundary work or archival closure require a deliberate choice. |

**Why no proof for B is available.** A coverage guarantee for candidate generation says nothing about which candidate wins an inaccurate ranking. Even exact ranking in a local working experiment does not guarantee the true acquisition order. Two simulation laws can agree on every observation in a positive-probability finite history and reverse feasibility or reward at unobserved designs. A policy taking the same actions on that history cannot guarantee both a missing-island discovery and strict dominance over a policy that sampled elsewhere. For fixed known benchmark instances the empirical inequalities are decidable by replay or stronger instance assumptions. They are not consequences of a better KKT residual, a larger action set or an EFI tie rule. ED-300 and MG-800 already exclude one proposed explanation. RZ-800 shows that even favorable report information need not survive pricing.

**Why A is a hypothesis.** I recomputed the parent’s strict wins from the [frozen 17-cell results](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/hpc_summary/v6_dev_summary.csv). The included `parent_records15.csv` gives every comparison to the strongest external in each metric. The six common cells agree with the current frozen panel to published precision.

| SHetKG versus all five externals | Strict wins |
|---|---:|
| HV | 13/17 |
| Utility | 10/17 |
| CVR | 11/17 |
| All three on the same cell | 7/17 |

ED-800 is a narrow loss to BoTorch in HV (.615489 vs .617603) and U (.255693 vs .258328) with much better CVR (.150794 vs .544444). On MG-300 the parent’s U is negative and MORBO-c attains +.002112. On null 300/500 BoTorch’s U is .516159/.524091 vs .501057/.509287. Solving the RZ failures alone would leave all these weaknesses. Strictly better CVR against an external with zero CVR is impossible. Any universal claim must specify strict HV and U with weak CVR where zero makes strict improvement impossible, separately from the unmodified gates.

### Three things the parent should not donate

1. [`select_bayes_optimal_frontier`](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v2/voi_kg.py) filters and computes a mean Pareto front. With reference (1,1), $A=(.1,.1),p_A=.76$ dominates $B=(.2,.2),p_B=1$. Among singleton reports, A is worth $.81(4\cdot.76-3)=.0324$, B is worth $.64$. The pinned function keeps A and returns proxy .6156. Its scalar admission derivation does not prove optimal report selection. Keep dominated alternatives in the eligible archive.
2. The parent [already uses the bivariate-normal positive part](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v2/voi_kg.py). That identity alone has no new contribution here. Its fixed 16-node numerical implementation misses a relevant near-singular case. At $q=0,t=.75,\rho=.99999$, $z=-.0030164324864$, it returns .49856887994 for the joint CDF versus .49853051207 by Owen’s T and independent adaptive integration. The error is $3.84\,10^{-5}$. This refutes a uniform accuracy claim. No link to the historical losses was established.
3. The parent’s dynamic reference, discovery trigger at maximum feasibility below .5, repeat conditions $p\ge.15,n<12$, .05 attractiveness adjustment, coupled search/simulation random stream and trace-triggered refits all affect the executed policy. Preserve them only in the frozen replay control. New arms use one physical reference, passive tracing, the same proposal and fitting schedule and separate random streams where the comparison protocol permits. Report any resulting difference from the historical control.

## 4. Recommended Path A experiment

**Working title** *The value of replacing a risky Pareto recommendation*. The decision is which site to buy once when a new site could replace a rectangular portion of the current report or an incumbent could lose its certification. The proposed contribution is an all-deletions oracle plus a threshold-correct analytic switch value and a computable restriction bound. This is a new hypothesis about report decisions. A novelty claim against the literature requires a separate prior-art review.

### Freeze the common backbone

Use an isolated sibling. Import the frozen v2 design representation, normalization by fixed physical spans, search operator and Woodbury–REML structure through a small adapter. Keep the parent’s paid initialization and six pure-error pairs, 1,600 proposals, three polish origins, shared candidate and repeat comparisons, the parent’s 15/25 refit cadence and basis competition for the identification experiment. Preserve scheduled audits and empirical safeguard if claiming lattice recovery. Charge them in every new arm, and count all refits and terminal work. No problem labels, island coordinates, timing-triggered policy changes, fixed replication quota or simulator-internal features.

Use $\beta=.25$, $c=1-\beta=.75$. Maintain distinct simulation chance level $\alpha=.05$ where specified. Normalize the supplied physical references to (1,1) using one fixed positive affine scaling per objective. Multiply areas back by the fixed scale product to report physical U. No padded improvements. The current output is always recomputed on paid sites. A no-admission fallback is scored and flagged by the frozen evaluator.

### Theorem 1. Crossing compression and predictable aggregation

For the constraint observation put $z=(\mu-\tau)e^{-T(h)/2}$, $z_\alpha=\Phi^{-1}(\alpha)$, $s=e^{\kappa/2}$ and $g=z_\alpha+s(z-z_\alpha+b)$. Exceedance probability is $\Phi(g)$, hence feasibility is exactly $z+b\le z_\alpha$. For the tilted endpoint multiply the base normal density on each side of the threshold by the ratio of tilted to base side probabilities. For a site with $E$ exceedances, the log-likelihood correction is

$$
 E\log\frac{\Phi(g)}{\Phi(z)}+(n-E)\log\frac{\Phi(-g)}{\Phi(-z)} .
$$

The two sides integrate to one together. The Gaussian term needs only $n,\bar y,\mathrm{SSE}$. The Jacobian for $a=sb$ is $s$. Given an endpoint Gaussian working posterior, condition on h, set $u=e^{-T(h)/2}$, and integrate

$$
 \pi_T=E_h\Phi\!\left(
 \frac{z_\alpha-u(m_\mu-\tau)-m_b}
 {\sqrt{u^2 C_{\mu\mu}+2u C_{\mu b}+C_{bb}}}\right).
$$

Use conditional means and covariance at h, a deterministic inequality at zero variance, and the Gaussian endpoint with $b=0,s=1$. This is one-dimensional classification **conditional on the fitted law**. The underlying fit is approximate. A normal base location in the tilted site likelihood is generally different from the tilted observation mean. Updating it by fitting an uncorrected Gaussian mean to the same observations and then multiplying the full likelihood again would double-count the data. Use the REML kernel as a prior/empirical-Bayes structure and one normalized site likelihood per endpoint. Implement by replacing the base Gaussian site factor with its corrected factor, or adding only the displayed likelihood ratio to the existing Gaussian log density. Verify the complete batch objective on small archives. Keep endpoint-specific location updates. In particular, positive predictive copula log-score on ED and MG in the v7.2 Joint comparison did not guarantee an optimal acquired design. Joint trailed Joint0 on MG-800 (.0097 vs .0111 HV and .413 vs .180 CVR). Keep this as evidence for testing the signal approximation offline.

For endpoints $m\in\{G,T\}$ with initial weights 1/2, predict the next exceedance bit before observing it. Multiply weights by its endpoint probability and normalize once. Then

$$
 \prod_t \bar p_t(I_t)=\tfrac12\sum_m\prod_t p_{m,t}(I_t),
 \qquad L_{\rm agg}\le\min_m L_m+\log 2.
$$

This follows by telescoping on any adaptively selected sequence with positive predictive support. It compares experts on the deployed history. It implies neither correct posterior admission at selected sites nor improvement in held-out HV, U or CVR. Mix probabilities before the nonlinear choice. Preserve expert identities for any joint law. v7.2 demonstrated numerical tractability, with no unresolved admissions and a maximum new-run time of 303.61 s. It did not run a matched old-tail versus new-tail timing or accuracy experiment.

### Theorem 2. Robust report value and all single-site deletions

For fixed predicted objectives define the rectangle $R_i=[x_i,1]\times[y_i,1]$ inside the physical reference. A point outside the reference has empty rectangle. For truth flags $F_i$ the utility is

$$
 U(S)=\left|\bigcup_{i\in S:F_i=1}R_i\right|
 -\frac{1-\beta}{\beta}\sum_{i\in S:F_i=0}
 \left|R_i\setminus\bigcup_{j\in S\setminus\{i\}}R_j\right|.
$$

At a location with one cover i the expected density is $(p_i-c)/\beta$. At two or more covers it is the probability at least one is feasible. With only marginals known the sharp **simultaneous** lower value there is $\max_i p_i$. All lower bounds are attained at once by $F_i=1\{U_0\le p_i\}$ with a shared uniform $U_0$. This proof requires fixed geometry. It does not justify replacing uncertain objective coordinates by posterior means in true expected utility.

Restrict admissible reports to strictly increasing x, decreasing y antichains among *all* paid, in-box sites with $p_i\ge c$. Retain alternatives dominated by a site outside the chosen path. Sort and break ties deterministically. With predecessor i, current j and successor k, put $y_{\rm start}=1$, $x_{\rm end}=1$. The conservative strip charge is

$$
 L(i,j,k)=(x_k-x_j)\left[(y_i-y_j)(p_j-c)/\beta
                 +(1-y_i)\max(p_i,p_j)\right].
$$

The second term uses the two latest covering sites. The first is exactly exclusive. Replacing the maximum by 1 gives an upper strip. Denote their path totals by $L_2,H_2$. Then for every path

$$
 L_2\le U_{\rm worst}\le E[U]\le H_2.
$$

The first inequality can be strict with three or more covers. For the returned maximizer C of $L_2$, $\max H_2-L_2(C)$ bounds regret in the fixed eligible antichain class for any coherent dependence. An even sharper returned value is available by integrating the maximum over all covers. Calling the two-cover optimum the exact global Bayes utility would be wrong. The current [v7.2 DP](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v7_2/allocation_v7_2.py) additionally shortlists. The proposed DP omits that restriction.

**All-deletions lemma.** On the ordered pair graph define

$$
 D(j,k)=\max_{i\prec j}\{D(i,j)+L(i,j,k)\},\qquad
 H(i,j)=\max_{j\prec k}\{L(i,j,k)+H(j,k)\}.
$$

Use zero start and end charges and include the empty path. Here $\prec$ requires both strict objective orders. For any archive index r, the exact optimal score omitting r is

$$
 d_r=\max_{i<r<j,\ (i,j)\ {\rm valid}}\{D(i,j)+H(i,j)\}.
$$

Include both sentinels and their empty edge. Every avoiding path crosses the missing index in exactly one consecutive pair. Its prefix and suffix meet at that pair without double charging. Conversely concatenation at the pair gives a valid avoiding path. Apply each pair value as a range maximum on integer indices $i+1,\ldots,j-1$. An unpaid or already ineligible site has $d_r=L_2(C)$.

For fixed j the forward transition is a maximum of lines with intercept $D(i,j)$ and slope given by the bracket in L, queried at $x_k-x_j$. The backward transition is a maximum of lines with intercept $H(j,k)$ and slope $x_k-x_j$ queried at the bracket. Sorting and upper hull queries plus the range updates cost $O(m^2\log m)$ time, $O(m^2)$ space for m eligible sites. Keep witnesses for both sweeps. This replaces a separate full solve for each paid deletion. Test the optimized hull implementation against the cubic recurrence before any experiment. The attached exact enumeration verifies the recurrence and all-deletions identity, not a future hull implementation.



### Theorem 3. A threshold-correct switch value for a single purchase decision

**The proposed policy.** Let $V=L_2(C)$. At site j the safe alternative is the best paid report excluding j, worth $d_j$ from Theorem 2. If j is unpaid or ineligible then $d_j=V$. Freeze every other site's geometry and marginal admission probability during the local experiment. Price the same prospective sample sizes $b\in\{1,2,4,8\}$ for openings and repeats, with $b$ no larger than the budget remaining before the next mandatory audit or horizon. Execute **one** call on the maximizer of signed gain per call, then refit or recondition and replan. This is a receding-index policy with no within-episode stopping claim. Log b and delivered calls separately. Compare against actually committing the selected b.

**Working experiment, specified in advance.** Use the model admission $p$ after the common safeguard. Let $Q$ be the endpoint-mixture latent exceedance probability and $\bar Q=E Q$. Define

$$
 \lambda=\frac{\operatorname{Var}(Q)}{\bar Q(1-\bar Q)},\qquad
 \rho_b^2=\frac{b\lambda}{1+(b-1)\lambda}.
$$

These are scalar moments under the current law, including between-expert variance. Compute $E Q,E Q^2$ from the joint pre-observation law, mixing the moments before taking the variance. Condition on $(h,\kappa)$ for T and on h for G. If the conditional exceedance probit is $N(m,v)$, put $a=m/\sqrt{1+v}$. Its conditional first and second probability moments are $\Phi(a)$ and $\Phi_2(a,a;v/(1+v))$, obtained with two independent standard normal thresholds. The latter also equals $\Phi(a)-2T_{\rm Owen}(a,1/\sqrt{1+2v})$. Thus the tilted predictive moments still require two outer dimensions even though admission needs one. Use the same endpoint quadrature as the exceedance forecast, check near-boundary cancellation, and defer expensive moments until a site survives the area upper bound. For a degenerate event use no information. Under an exchangeable Bernoulli sample conditional on Q, the formula is the squared correlation between Q and the sample fraction when both are nondegenerate. It follows by total variance. **It is a working bridge** when used for the Gaussian rank signal below. It need not equal the squared correlation of the probit crossing margin and a physical observation. A mismatch must be measured. This bridge deliberately separates a one-dimensional planning signal from the full daily data used to recondition.

Set $q=\Phi^{-1}(p)$ and, for $Z\sim N(0,1)$, use

$$
 P'=\Phi\big((q+\rho_b Z)/\sqrt{1-\rho_b^2}\big).
$$

This is a coherent scalar experiment with $E P'=p$. Use constant p for $\rho=0$, a Bernoulli(p) posterior for $\rho=1$ and exact degenerate limits at $p=0,1$. If empirical clipping changes p the experiment is still defined with that p. It does not model future clipping exactly. In parallel let $(X,Y)$ be independent Gaussian updated objective means at j, independent of Z, with current means and variances $v_k^2/(v_k+\nu_k/b)$, where $v_k$ is latent GP variance and $\nu_k$ is per-call noise variance. This follows from scalar Gaussian conditioning. Zero latent variance gives a point mass. A noise-free unknown coordinate is learned in one draw. The independence and frozen-other-sites assumptions are falsifiable, particularly for ED waiting time and its constraint.

**Minimal report choice.** Partition the possible updated objectives at every x and y breakpoint of $C\setminus\{j\}$ and the physical reference. On each order cell R, the available switch inserts j into $C\setminus\{j\}$, deleting its comparable members, so both the insertion and the outside option are valid antichains. This permits replacing a dominating but risky point. Exclude outside-box insertions. Use strict comparisons, deal with exact ties as their own cells, and never pay for j twice. Remove any point tied with j on either axis to keep the path strict. The empty outside path is always available at value zero. The set of remaining points is fixed within an order cell. The local decision observes the cell and $P'$, with no information about within-cell position. The terminal reporter after real data always solves the full eligible DP again.

For a cell define $B_R(p')=E[L_2(\text{inserted path})\mid R,p']$. Coordinates enter the charge only through $1,X,Y,XY$. The conditional integral is exact via truncated normal means. In one dimension

$$
 w=\Phi(u)-\Phi(l),\qquad
 E[X\mathbf1_R]=\mu w+\sigma[\phi(l)-\phi(u)]
$$

for standardized endpoints $l,u$. Use products for independent axes and exact atom masses at zero variance. Only the adjacent strips involve $p'$ through its own exclusive rate and maxima with the previous and next p. Hence $B_R$ is increasing in the weak sense, convex and piecewise affine with at most two internal neighbor knots. At $c=.75$ put

$$
 g_R(p')=d_j+\mathbf1\{p'\ge c\}[B_R(p')-d_j]_+ .
$$

For an outside cell use $g_R=d_j$. The frozen eligibility rule can create an upward jump $J_R=[B_R(c)-d_j]_+$. With $s_R$ the right derivative of the excess at c, sort knots above c and any crossing of $d_j$ to obtain

$$
 g_R(x)=d_j+J_R\mathbf1\{x\ge c\}
 +s_R(x-c)_+ +\sum_{\ell}\Delta s_{R\ell}(x-t_{R\ell})_+ .
$$

The identity follows by matching values at c and slopes between consecutive knots. Use cancellation-safe evaluation when the intersection meets a knot. The number of terms is bounded independently of archive size per order cell.

For $0<\rho<1$, $0<t<1$, let $z_t=(q-\sqrt{1-\rho^2}\Phi^{-1}(t))/\rho$. Direct conditioning of two standard normals gives

$$
 T(t)=P(P'\ge t)=\Phi(z_t),\qquad
 K(t)=E(P'-t)_+=\Phi_2(q,z_t;\rho)-t\Phi(z_t).
$$

Indeed $P'\ge t$ iff $Z\ge-z_t$. Multiplying by $P'$ under this event is a bivariate-normal joint probability. At $\rho=0$ use $(\mathbf1\{p\ge t\},(p-t)_+)$ and at $\rho=1$ use $(p,p(1-t))$. For the proposed score,

$$
 I_{jb}=\frac{d_j-V+\sum_R w_R
  [J_RT(c)+s_R K(c)+\sum_\ell\Delta s_{R\ell}K(t_{R\ell})]}{b}.
$$

Subtract the common paid optimum V exactly once. In particular **retain $d_j-V$**. At zero innovation a paid incumbent reproduces C, a paid alternative cannot exceed the global eligible optimum, and the net value is zero. A new site can have positive access value even without information. A currently empty C gives precisely $E[(1-X)_+(1-Y)_+]K(c)/(\beta b)$. Under $0<p<1$, $\rho>0$ and positive expected in-box area this is strictly positive without sampling a rare success. A practical near-zero score requires log-domain tails, numerical error tracking and refined integration before declaring equality. True zero ties on an empty front use the greatest expected gain in best feasibility margin as a lexicographic secondary decision. For example use the expected positive part of the updated probit margin above the best current finite probit, with the usual univariate normal EI formula. If all margins are degenerate, use the registered full-support exploration order. Never use this tie rule to replace a small positive score.

**A numerical certificate for pruning.** In a fixed inserted antichain deleting j leaves a paid path worth at most $d_j$. At each location outside j’s rectangle, the two latest covering points remain the same. Inside it the lower density lies between 0 and 1 for eligible sites. Consequently

$$
 I_{jb}\le [d_j-V+T(c)\,E(1-X)_+(1-Y)_+]/b .
$$

The expected area denotes the expectation of the product. Rank by this inexpensive upper bound, evaluate exact cell scores until no remaining upper endpoint can beat the selected lower endpoint, and return a numerical tie set if unresolved. Bound comparison needs outward-safe evaluation. The same deletion argument gives a bound for a full post-observation two-cover reoptimization. A lower-limited menu incurs at most the difference between the best full upper bound and selected feasible score in this experiment. This may be loose. Log its width. Distinguish omitted proposals, omitted report actions, and numerical uncertainty. The bound cannot certify ungenerated lattice points. With k current report points, each job-size takes $O((k+1)^2)$ cells after prefix-summing unchanged strips, because order fixes the contiguous deletion interval and only boundary strips change. Cheap bounds cost $O(Q|\mathcal B|)$ after prediction for Q jobs. The worst case still evaluates every job.

**Why the jump term matters.** Consider $(.1,.5)$ at $p_A=.75$ and $(.5,.1)$ at $p_B=.90$. B alone is worth $.45\cdot.6=.27$. Both have exclusive areas .20 and overlap .25. Together the robust value is $.20(0+.6)+.25(.9)=.345$. Just below .75, A is forbidden. At the cutoff an arbitrarily weak Gaussian update of A with fixed geometry gives limiting expected change $-.075/2=-.0375$ as $\rho\downarrow0$ through positive values. For exactly zero information there is no change. The exterior eligibility rule makes the jump real. Never clip a forced-deletion loss to zero. If a model instead allows ignoring observations and retaining a subsequently ineligible incumbent, its action set and theorem have changed.

**What remains exact.** The formula is exact for the stated order-cell, single-site, marginal robust scoring experiment. Its value can change with updated mean geometry even if no identities change. It is not the posterior expected true fixed-report martingale from v7.2. With an unrestricted fixed menu, constant objective law and a binary sufficient crossing F, the coherent expected-utility alternative is the upper envelope of affine lines $a_S+b_S p$, giving positive-part terms only. More generally, putting $\ell_S(P')=E[E(U_S\mid F)\mid Y_{\rm obs}]$, one has for the same post menu and current baseline

$$
 |V_{\rm true}-V_{\rm binary}|
 \le E\max_S |E(U_S\mid Y_{\rm obs})-\ell_S(P')|
 \le \sqrt{\sum_S E\operatorname{Var}(U_S\mid F)}.
$$

Use the Lipschitz property of max and conditional Jensen. This last bound concerns binary compression of coherent payoffs. It does **not** cover the robust surrogate, changing geometry or the working signal law. For those, explicitly measure the lost actions and same-state regret. If all true and approximate job scores differ by at most $\epsilon$, their maximizing decisions lose at most $2\epsilon$ in that reference model. These distinctions prevent a false global optimality claim.

### Theorem 4. Recovery conditional on the sampling and reporting rule

Preserve v7.2’s charged, unbounded, sublinear independent full-support audit subsequence. For a finite lattice, each design is then sampled infinitely often almost surely. Assume conditional independent replications at each design, integrable responses, a positive feasibility margin off the chance threshold and positive geometric gaps sufficient to identify the physical Pareto set. Use a shrinking empirical guard projecting fitted means toward sample means and marking sites feasible or infeasible once the empirical violation rate is separated from $\alpha$ by a vanishing radius. Allow repeated visits and no permanent elimination. By the strong law and finiteness, predictions converge uniformly, feasibility becomes correct and eligible probabilities must converge to 1 for every truly feasible site. The guard must enforce this last condition, not just eligibility. Pair charges converge to ordinary HV. On the finite family of antichains the objective converges uniformly, so the achieved physical HV converges to optimal feasible HV. Exact identity recovery also needs uniqueness or an agreed tie convention. If the sampling law differs from the OOS law this is a training-law result. Neither a fixed validation sample nor an uncorrected shift yields an OOS guarantee. Removing the audits or guard loses this proof.

A useful finite-budget accounting identity is to telescope through the true optimal lattice report, best true paid report, best among admitted paid reports, and the returned report. Search loss, admission loss and selection loss are separately nonnegative for nested feasible classes evaluated by true utility. Within the admitted class a uniform surrogate error $\epsilon$ plus optimization residual $\delta$ bounds selection loss by $2\epsilon+\delta$. Add a separate two-sided uniform shift/validation term when comparing evaluation laws. The identity does not bound search loss without additional assumptions.


## 5. Runtime is a falsifiable engineering claim

The pooled B=800 v7.2 means were 160.1 s for R, 116.6 for S, 90.84 for Control. R’s reported kernel optimization, candidate prediction and allocation consumed 56.5, 42.9 and 25.1 s respectively, with scenario construction 11.6 s. Timers can nest. Deleting the scenario constructor by itself would still miss 100 s. These are v7.2 timers. The parent’s full cost distribution must be measured directly.

The pinned [conditioning code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/s_hetmoo_v2/woodbury_reml.py) uses $C=K+\operatorname{diag}(e^{\eta_i}/n_i+\epsilon)$, $W=C^{-1}$. For fixed hyperparameters, normalization, jitter and basis, change only the replication count at i. Define $\delta=e^{\eta_i}[(n_i+1)^{-1}-n_i^{-1}]$. The exact update is

$$
 W'=W-\frac{\delta W_{:i} W_{i:}}{1+\delta W_{ii}}.
$$

For an appended row with covariance k and diagonal d, $a=Wk$, $s=d-k^\top a$, the four inverse blocks are $W+aa^\top/s,-a/s,-a^\top/s,1/s$. Implement via stable triangular solves and Cholesky append/downdate. Recompute GLS intercept, residuals and affected variance-field terms. Reject unsafe denominators, check residuals and rebuild on changed hyperparameters, global likelihood curvature, basis, scaling or jitter. These formulas reduce a pure edit from cubic to quadratic. Refitting and dense prediction retain their own cost.

In particular $a=W\mathbf1$, $D=\mathbf1^\top a$, $C=LL^\top$ give the universal-kriging variance

$$
 v(x)=k_{xx}+(1-k^\top a)^2/D-\|L^{-1}k\|^2.
$$

A prefix of the squared norm yields an upper bound. Use it only where followed by a proved monotone bound. For instance the one-dimensional in-box area increases with objective posterior standard deviation at fixed mean. Using $T(c)\le1$ in the preceding pruning inequality gives an inexpensive preliminary score bound. Do not infer a monotone effect on tail probabilities or KG. Candidate cross-kernels and posterior means still cost work. Conservatively refine sufficient candidates to determine all three polish origins and the winning action, including near ties.

The parent’s training shortcut uses $\lambda=e^\eta/n$ where the dense GP prediction algebra uses $\lambda+\epsilon$. The exact mean at training points is $\bar y-(\lambda+\epsilon)P\bar y$ in standardized coordinates with $P=W-aa^\top/D$ and diagonal multiplication understood. The latent variance is $(\lambda+\epsilon)-(\lambda+\epsilon)^2 P_{ii}$ before floors. The deterministic fixture found a legacy mean difference up to $1.16\,10^{-5}$. Preserve the legacy behavior in the identity control. Treat any correction as a separately recorded policy change common to new arms.

| Local mathematical fixture, m=720, one response | Baseline | Updated |
|---|---:|---:|
| Repeat update | 39.06 ms | 4.98 ms |
| Append | 39.30 ms | 6.23 ms |
| Variance given cached cross-kernel | 32.85 ms | .58 ms for an upper bound only |
| 1,600 new mean and variance predictions | 64.16 ms | unaccelerated reference |

Max absolute discrepancy for matched formulas was $1.09\,10^{-12}$. These are synthetic matrix microbenchmarks and exclude search, tail fitting and simulator time. At the historical 713.975 s mean, 5× gives 142.8 s and 8× gives 89.25 s. Even free edits require over 85.99% removable time for 100 s. With 8× acceleration in only one component, its share would need to exceed 98.28%. A target below 60 s requires roughly 11.9× overall. **The requested speed is unverified.** Instrument the on-cluster control before committing to the panel. Stop if unavoidable measured work alone exceeds budget. No speed claim from uncharged preprocessing, a reduced proposal set or an altered fit calendar.

## 6. Signed fork and falsification protocol

The following thresholds are proposed decisions for a new charter. They do not revise past results. Use one source hash, paid simulator calls, exact common counters, the existing held-out evaluator, no cross-seed model selection, no automatic promotion and only seeds 100–104. A non-stopping paper cannot inherit a successful Snell-recourse label. Preserve the original comparison to committed execution as an extra test and give it its correct new interpretation. If the existing mandate requires the exact old Snell and OneDraw claim, terminate under C. A policy executing one draw is already its own OneDraw arm.

### Stage A0 · before any new performance panel

1. Replay the unmodified parent with passive instrumentation, then the cache-only equivalent on identical histories. Hash observations, candidates, ranks, report IDs, schedules and first divergent step. Require all discrete decisions identical outside certified numerical ties, all ties resolved by the same order, no unexplained divergence, and matched equations within $10^{-9}$ on well-conditioned tests. Rebuild on failed conditioning checks. Distinguish dense-identity corrections from caching. Do not claim common random numbers for nonidentical actions solely because seed labels match.
2. Enumerate antichains and all single-site deletions for small archives. Test starts, ends, empty menu, duplicate coordinates, singleton break-even, ties, a safer dominated option, overlapping triples, old-site replacement and out-of-reference sites. Require both DP sweeps, range maxima and witnesses to agree with enumeration. Include the .075 jump and −.0375 limit in regression tests. Check $p=0,1$, $\rho=0,1$, near-singular cases, zero noise and zero variance. Compare the analytic switch to independent high-accuracy integration with absolute error below $10^{-9}$ on well-conditioned normalized fixtures. Include rare-event **ordering** and high-precision tail checks. Require no false candidate pruning, including polish origins.
3. At fixed fractions 0, .25, .50, .75 and .95 of post-initialization budget, compare both generators on shared frozen states. Separately compare the analytic choice to a high-resolution reference using the same available action set, with coupled predictive updates of other sites and full DP recomputation. Predeclare the reference seeds for numerical integration only, double resolution and use independent scrambles. Log absolute best-minus-chosen loss, top-two margin, ties and probability of admission. An exact root-ID match is secondary. Suggested veto if the lower confidence bound on mean lost gain exceeds 10% of mean positive reference gain in any operational cell. If the denominator is indistinguishable from zero, inspect absolute regret and report nonidentification. Do not infer a certificate from an unconverged reference.
4. Profile end-to-end including the forecast second moment and both endpoint updates. Count refit, solve, cross-kernel, tail, DP, polish, simulation and terminal time with exclusive scopes. Adopt no reduced geometry purely for timing. If the measured lower bound already violates 100 s, stop here.

### Stage A1 · minimum informative panel

Six cells ED/MG/RZ × {300,800}, five paired seeds. One prespecified flagship. Share the physical reporter, search geometry, initial and audit schedule, horizons, passive trace, noise streams and tie order. The two factors are the observation-law package and the policy used to price candidate reports. No best-of-cell choice.

| Arm | Surrogate tail | Acquisition |
|---|---|---|
| A00 | Parent SECTP | Scalar exclusive-area control |
| A10 | Crossing G/T | Scalar exclusive-area control |
| A01 | Parent SECTP | Threshold-correct report switch |
| **A11** | **Crossing G/T** | **Threshold-correct report switch** |
| A11-Commit | A11 | Identical winner and b, buy b before replanning |

For the scalar control use the parent’s exclusive/marginal area $\Delta$ and Gaussian preposterior EHVI with the **same** $p,\rho_b$ per tail row. Repeat score $\Delta[K(c)-(p-c)_+]/(\beta b)$, opening score $\operatorname{EHVI}_b K(c)/(\beta b)$. Use the same empty-report tie handling and the same two-cover terminal reporter. This isolates the acquisition change. A00 remains different from frozen SHetKG. For the SECTP row use the same moment functional of its predictive exceedance law. If the legacy adapter cannot expose that law, declare the factor a complete surrogate-plus-signal package and freeze the legacy batch correlation. Do not attribute that contrast solely to the tail. Offline rescore identical archives with both terminal selectors to isolate direct report effects.

This costs 120 factorial runs plus 10 Commit runs on the two B=800 operational cells, **130 new policy runs**. Reuse 180 frozen results as references after verifying bindings. A0 profiling/replays have their own disclosed ledger. Do not add a v7.3, separate prices, FirstSign, joint-copula, Risk01, TwoSite or scenario-count winner search. Keep the old method as a frozen negative comparison. A11-Commit is an execution control, not a second flagship.

**Go only if all of the following hold.** Compare unrounded data. The table lists useful approximate cutoffs including the additional utility requirement on MG-300. The primary G1 test uses parent and same-build FixedStage at each operational budget and the five individual external comparisons at 800. The other conditions below are additional screening conditions.

| Cell | HV | U | CVR |
|---|---:|---:|---:|
| ED 300 | ≥.52786474 | >.20890349 | <.37777778 |
| ED 800 | >.61760256 | >.25832843 | <.15079365 |
| MG 300 | ≥.00567853 | >.00211190 | <.44 |
| MG 800 | ≥.01714441 | >.011412998 | <.04000000 |
| RZ 300 | ≥.98 | >.50052422 | 0 |
| RZ 800 | ≥.99 | >.49804382 | 0 |

- Require strict **unrounded** mean HV improvement over the parent at both B=800 operational cells for the new superiority claim. Also require positive mean HV and U versus matched Commit there, CVR no higher, all five leave-one-out U differences positive versus Commit and parent, and zero full-arm terminal fallbacks throughout the operational screen. A gain from one lucky fallback does not qualify. Use full U for the formal contrasts and separately disclose fallback-zeroed U.
- Require 5/5 strict island recovery at both budgets. Report counts above .95 and .99. For the historically parent-success seeds, require mean paired HV loss no larger than .01 at each budget. This is a disclosed additional dev diagnostic chosen after reviewing misses. It cannot be a blind subgroup. Require positive RZ utility difference A11 minus A10 at both budgets and no negative operational U difference against A10 at 800. Without these the evidence does not support the switch mechanism even if A11 beats a historical comparator.
- Require A11 pooled B=800 mean below 100 s, record p95 and every run above 250 s, and no support failure, unresolved admission, unaccounted fallback or incomplete receipt. Report the 60 s stretch honestly. If A11 fails, freeze the failed fork. Do not substitute A01, A10 or a benchmark-dependent policy.

### Stage A2 · only after survival

Run the three B=500 synthetic sentinels, then complete the full registered matrix if still viable. Keep an identical build. Evaluate the same historical G1–G5 inequalities and count each cell only once. A changed build requires a fresh matched matrix.

- **G1** requires 22/22. Across six operational cells meet or exceed the HV and strictly improve both U and CVR against each of SHetKG and same-build FixedStage. At 800 strictly beat all five externals on HV and U with no higher CVR. ED-500 parent thresholds are .57578797, .23124703, .17186813 and MG-500 thresholds .01309605, .00808184, .15333333. Enforce the additional matched commitment check above. [The code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/8ff23328b9a5dff7b8943cacbc4c832352191bbc/s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/analyze_v7_2_dev_on_hpc.py) reports recourse separately from `_gates`. Preserve both in the decision.
- **G2** requires mean HV above the maximum of .92, parent, SAASBO and same-build Hom at all three budgets, with the additional 5/5 island test. The frozen external floors are .93059084/.92539423/.92445765. Require at least .98 at B=500 for the proposed stronger program.
- **G3** retains Hom, Gauss, Unrep and FixedStage on all 17 cells plus NoBasis on the three ED and two Spectral cells. That is $4\cdot17+5=73$ ablation pairs. Require zero joint HV/U inversions, 6/6 operational HV and U wins over Hom, 8/8 strict HV and CVR wins over Gauss on skewed and operational cells, null absolute HV gap below .01 versus Hom with exact rational CVR at most 1/100 at both budgets, and physical spectral log-variance RMSE at most .35/.33. A zero-CVR tie fails a strict inequality and must be reported as such.
- **G4** retains below 150 s and at least 4× historical speed, plus the stronger pooled below-100-s test. **G5** requires complete receipts, exact CVR, calendar conservation, numerical and resolution checks, protected-tree integrity, independent read-only audit, Tier-2 review and signed release. Preserve the dev-only allowlist. Prior inspected seeds 200–219 are never fresh. Keep 300–319 sealed.
- **Universal-superiority language** needs an additional 17/17 table against each parent and external on HV and U with weak CVR, using raw precision and a prespecified claim. The original gates alone cannot establish this. In particular the stronger null utility targets against BoTorch are .51615858 and .52409127. Do not use five adaptive dev seeds for a confirmatory significance claim.

## 7. Proof and evidence status

The accompanying archive contains the independent audit, per-cell external thresholds, two parent probes, a SymPy check and six kernel-checked Lean lemmas on integer-scaled finite payoffs. Exact enumeration covered 2,187 archives, 75,087 admissible paths and 13,122 deletion queries. The Lean lemmas address hinges, a two-state report switch, strip slack, decision bounds and the forced-eligibility loss. The full algorithm, fast hull implementation, Gaussian identities and asymptotic argument have not been mechanically verified as a system. Theorem statements above specify the assumptions and proof route for that work. No Path A benchmark win or speedup has been demonstrated.

**Disposition.** Submit the stop-loss brief for a decision now. If the user elects the new research question, run A0 before spending a full panel. If a new charter is declined, archive the direction or study failure boundaries using the frozen evidence. The confirmation split is unnecessary for a negative mechanism report.

