# Round 2 · Risk-Penalized Pareto Recommendations in Simulation Optimization

**Operations Research · Simulation | Associate editor’s decision — Minor revision**

All three referees recommend minor revision. The full continuity characterization is a substantial improvement. The two Round 1 publication blockers are resolved. One substantive attribution issue and five localized corrections remain. I would handle these through an editorial check of the revised passages. No new search trajectory, held-out seed, or change to the frozen solver is needed.

This assessment uses the 1,667-line expanded manuscript, the revision log, and [the specified computational revision](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361). The attachment controls the wording. The commit records the transition from computation to writing and does not authenticate the text of the revision. References below use the revised source numbering. In particular, (6.2) and (6.3) now define the gain and contrast, (6.4) is the price sensitivity interval, and (6.5) is the nondominated bound.

## Decision on the Round 1 contract

| Original item | Round 2 determination |
|---|---|
| P0.1 · Events and inventory | **Closed.** §§1 and 6.1, Table 2 and §6.3 agree with the [ED](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/engineering_cases/ed_staffing_24.py#L118-L183) and [microgrid](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/engineering_cases/microgrid_bess_24.py#L193-L245) events, reference corners, evaluation labels, missingness and [CVR rule](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L398-L439). The four counts reproduce. |
| P0.2 · Acquisition estimand | **Closed as a scientific blocker.** (3.12)–(3.15), (6.2)–(6.3) and EC C.2 specify the score, cost, baseline, transition and witness. I reproduced all five Table 3 rows. The general tie description needs the local qualification below before claiming literal implementation fidelity. |
| P1.1 · Theorems and proofs | The strengthened iff and original first-discount jump hold. EC (A.4) still changes the report family without changing the optimum symbol. |
| P1.2 · Transition versus valuation | The working-law distinction and moving-coordinate example resolve the conceptual issue. The screening guarantee concerns exact expected gains. |
| P1.3 · Motivation and novelty | The contract, internal provenance and HSSP/CHT positioning are credible. State the institutional display restriction as an assumption. |
| P1.4 · Acquisition attribution | Provenance and removal of the self-comparison are satisfactory. The new outer bounds and the concluding attribution need the correction below. |
| P1.5 · Dual utility | The finite-archive scope, zero-crossing guard and interaction estimand are appropriate. One sentence still needs the score named explicitly. |
| P1.6 · Terminal selection | **Closed at the narrower scope.** The initial ED example excludes a gain from a larger report. The 75% microgrid witness establishes the pruning explanation there. Neither example identifies a general average causal effect of retaining dominated sites. |
| P1.7 · Complexity and timings | **Closed for the algorithms and timing claim.** The additional numerical boundary statement needs correction. |
| P2.1 · Pacing | Closed. No further length or structural revision requested. |
| P2.2 · Terms and notation | Substantially closed. Resolve the collision between the valuation-rule contrast and the reimbursement contrast. |
| P2.3 · Tables and captions | Closed for the supplied text and numbers. Separate rendered artwork was unavailable. |
| P2.4 · Formal verification | Closed on the separation of proof, finite formal statements and tests. The binary64 claim is addressed below. |

## Referee 1 · Theory and computation

**The strengthened result survives.** In EC A.3, deleting all ineligible sites under nondecreasing charges preserves the maximum marginal on a surviving cell and can only reduce its charge. A cell lost entirely had nonpositive value. This converts the optimization to a maximum over a fixed family. For necessity, the authors first fix a geometry where the last downward step dominates all earlier differences in charges. Only then do they choose $p_*$ close enough to one to make the first $k-1$ sites jointly optimal before entry. Reversing those choices could have spoiled the argument. The proof uses the correct order. The exact $J_k$ formula remains confined to the first discount in the nonincreasing subclass.

The ex-ante assignment interpretation holds without cross-target capacity constraints. Corollary 3's $\sqrt{2}/\pi$ constant follows from the independent-copy argument. The moving-coordinate loss of $0.06$ checks out. The outside-context induction and the two directional edge recurrences establish the deletion results.

**R2-P2.1 · EC A.3, (A.4), lines 1214–1225.** Theorem 1(iii) writes $W^*_{\mathcal F}$. The proof equates the antichain optimum $W^*$ of (5.4) with a maximum over an arbitrary downward-closed $\mathcal F$. Example 1 supplies a counterexample to the printed equality. Take $\mathcal F$ to be the power set. The right side is 0.6468 and the left side is 0.6400. Define

$$
W_{\mathcal F}^*(p)=\max\{W(S;p):S\in\mathcal F,\ S\subseteq E(p)\},
\qquad E(p)=\{i:p_i\ge c,\ x_i<1,\ y_i<1\}.
$$

Use that symbol through conditional Jensen, with $S_+=S\cap E(p)\cap\{i:q_i>0\}$. The proof then works verbatim, including the Lipschitz step at $\beta=1$ used by Corollary 3.

**R2-P2.2 · Scope of the screening and reporting claims.** The phrase “finite-sample screening certificate” in §§5.1 and 7 can be read as quantifying integration error. Equations (5.8)–(5.9) bound a difference of exact conditional expectations. An estimated local margin would also need error bounds on both local gain estimates to certify the comparison. No such guarantee is needed here. Use the replacement under Referee 3. At §4.2, line 424, Corollary 2 rules out a uniformly safe fixed positive correlation cutoff under $L_2$. It does not characterize every valid screening procedure.

## Referee 2 · Empirical interpretation

**R2-P1.1 · Define the sharp reimbursement contrast and keep the three comparisons separate.** The affected passages are §3.3 line 239, §6.2 line 682, EC B.2 line 1340 and §7 line 850. The last two designs cover the upper strip throughout. Earlier sites cover only the portions above their own objective thresholds. This explains why truncation matters even with the legacy witnesses held fixed.

Write $S_L(s)=S^*_{L_2}(s)$, $d_L(s)=W(S_L(s);s)-N(S_L(s);s)$ and $u(s)=W^*(s)-V_{\rm lock}(s)$. Then $0\le d_L(s)\le u(s)$. The current generic $d(S)\le W^*-N(S_L)$ is false for other reports. At $\beta=.25$, take $(x,y,p)=(.1,.1,1),(.2,.09,.75),(.3,.08,.75)$. Every legacy optimum gives $N(S_L)=W^*=.81$, yet the full three-site report has $d(S)=.63$. Equations (3.14)–(3.15) themselves are correct.

Use bars for the common-draw averages after actions $A$ and $B$, and subscript 0 for the pre-state. In the units of Table 3, $10^{-6}$ per call for contrasts, define

$$
X=\bar d_{L,A}-\frac{\bar d_{L,B}+d_{L,0}}2,\qquad
H=\widehat\Delta_{L_2}-\widehat\Delta_{\rm lock}=438.117206.
$$

The [saved means](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/attribution_mg.json) give $(u_0,\bar u_A,\bar u_B)=(69.732347,182.668488,305.227542)$ in area units scaled by $10^6$. Thus $-(\bar u_B+u_0)/2\le X\le\bar u_A$. By (3.15), the relevant quantities are

| Quantity | Reconstruction | Outer interval rounded outward |
|---|---|---|
| Sharp reimbursement on the legacy reports | $\widehat\Delta_{\rm reimb}=H-0.75X$ | $[301.11,578.73]$ |
| All-cover score on the same locked reports | $\widehat\Delta_{\rm locked\,W}=\widehat\Delta_{\rm lock}+X$ | $[-247.32,122.84]$ |

The unrounded endpoints are 301.115840 and 578.727165, and −247.317836 and 122.830596. The printed lower endpoint 301.12 and upper endpoint 122.83 round inward. The underlying lower bound is 79.60146% of the original gap. The reported 79.60% survives. These are deterministic enclosures for the recorded averages. They do not bound simulation or integration uncertainty.

The locked two-witness change accounts for $H/(\widehat\Delta_{L_2}-\widehat\Delta_W)=98.9137\%$ along the specified sequence. The sharp locked contrast still straddles zero. Reoptimized $W$ directly gives $-64.64935$. The [full-menu ranking](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/full_menu_MG_frac1_ranks.json) is a third calculation. The original designation $\Delta_R$ is already used in (6.3) for an arbitrary valuation rule, so give reimbursement its own subscript.

**R2-P2.3 · Study 1 execution and reproducibility, lines 641, 695 and 1401.** “191 adaptive calls” includes nine scheduled random audits at calls $36+k^2$ for $k=5,\ldots,13$. Use “191 post-initialization calls.” The [original policy](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py#L959-L993) priced $(1755,2)$ and simulated site 1755 once before replanning. Local and coupled evaluations use common innovations. Independence concerns the held-out scrambles relative to selection. The [attribution routine](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L135-L184) uses the stored pre-state witness when present and recomputes post-draw witnesses. Direct maximization takes the first maximizing predecessor in sorted order. At an exact envelope breakpoint the [hull search](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py#L21-L47) takes the higher slope. Distinguish those conventions. I found no evidence of a tie altering a reported gain.

**R2-P2.4 · Study 2, line 767.** “Where all sample means are negative” needs “under single-charge coverage.” At 500 calls the [exclusive means](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/verification/shetkg_prod.csv) for SHetKG and MORBO-c are +0.000484 and +0.001437. The two changes of sample leader stand.

**R2-P2.5 · EC B.2, line 1345.** The claimed binary64 cutoff $\beta\le10^{-16}$ is false. With round-to-nearest, ties-to-even, the cutoff for $1-\beta$ rounding to one is $0<\beta\le2^{-54}$. At $10^{-16}$ subtraction gives 0.9999999999999999 and the direct formula yields $q(1)\approx1.110223$. Therefore $c<1$ alone does not ensure accurate scaling. The benchmark $\beta=.25$ is unaffected.

## Referee 3 · Residual editorial check

The following substitutions address scientific scope. I recommend no additional general prose pass.

| Location and source phrase | Suggested replacement |
|---|---|
| §2.1 line 109, “almost universally” and “have remained unexamined” | “The formulations reviewed here do not price a failed target according to how many recommended designs cover it.” |
| §3.2 line 198, “Operational reporting conventions in bi-objective optimization require” | “We assume that the planner displays only pairwise incomparable schedules. A safer schedule may replace a design that dominates it geometrically.” |
| §4.2 line 424, “any rigorous correlation screen must account jointly” | “Under the two-witness exclusive score, a fixed positive cutoff on latent correlation alone cannot uniformly control regret.” |
| Abstract, §§1, 5.1 and 7, “finite-sample screening certificate” and variants | “With objective coordinates fixed, we bound the change in expected gain per call caused by freezing competing designs’ feasibility probabilities.” |
| §7 line 850, “accounts for $98.91\%$ … and moves the prior … leader” | “Repricing the two-witness overlap on the legacy reports accounted for 98.91% of the contrast shift along the specified sequence. In the separate full-menu optimization under single-charge coverage, the previous leader ranked 97th.” |

## Verification scope

The accompanying checks reproduce the displayed numerical rows of Tables 3–5 and D.2–D.5 from saved evidence and check D.1 arithmetic. They cover 21 exact rational schedule cases, 30 Gaussian bound calculations, 1,200 small enumerated archives and eight longer chains with 864 hull calls. Recreating the twelve published scaling inputs confirmed zero hull invocations and identical deletion arrays. These checks supplement the proofs. I did not rerun the simulator trajectories, all menu integrations, Lean or the authors’ separate 2,988-call stress fixture. No repository changes were made.

The counts below group related corrections once. The readiness flag refers to the present manuscript.

```yaml
P0_count: 0
P1_count: 1
P2_count: 5
new_direction_proposed: false
disagreement_status: none
goal_achieved: false
verdict: minor_revision
```
