paper_full_textonly(5).txt文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 83ab46def81301214a965ff372ac8d255e7dd361 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361]

You are acting as a senior, deeply skeptical, zero-context Referee #2 / Area Editor for *Operations Research* (INFORMS, Area of Review: Simulation) conducting an **independent blind Tier-S soundness & Kill-Argument stress-test** of the attached anonymous manuscript and Electronic Companion (`paper_full_textonly.txt`, containing full LaTeX source of Main Sections 1–7, References, and EC Appendices A–D with all tables expanded inline).

Please write a rigorous, unfiltered evaluation in English covering four parts:

### Part 1 — The 200-Word Hostile Kill-Argument
Write the **single strongest, most devastating ~200-word rejection paragraph** that a tough *Operations Research* Referee #2 or Area Editor could write to kill this submission. Target the most load-bearing vulnerabilities: potential strawman/tautology risk ("is exclusive-area penalty a real problem anyone cares about?"), novelty vs. classical Lovász extension / 2D-3D HSSP / Bringmann–Kuhn DP, the strictly offline empirical scope (no new closed-loop runs, single purposefully selected microgrid state in Study 1, zero Holm significance shifts in Study 2, 0.000257% dominated-design share in Study 3), or any logical gap in Propositions 1–2 / Corollaries 1–2 / Theorems 1–2.

### Part 2 — Deep Mathematical, Algorithmic & Logical Soundness Audit
Audit every theorem, proposition, corollary, proof (EC Appendix A), algorithm (Main Algorithm 1 & EC Algorithm C.1), and formal-verification boundary (EC Appendix B):
- Are there ANY hidden assumptions, edge-case failures (ties, negative coordinates, empty sets, zero weights, non-martingale or random-geometry caveats, non-uniqueness of maximizers), or unproved steps?
- Is the First-Discount Uniqueness Theorem genuinely airtight as stated (e.g., check the exact quantifier over "every finite normalized geometry", check $\beta \in (0, 1)$, check whether any non-monotone or non-local alternative undermines its force)?
- Is the inside-outside $O(m^3)$ DP proof (especially outside-pass extraction with coordinate ties and zero-weight eligible sites $q_k = 0$) 100% airtight? Check the $O(m^2\log m)$ CHT recurrence for $L_2$ carefully too (especially edge $(0, b)$ vs $(a, m+1)$ boundary terms and strict order $i \prec j \prec \ell$).
- Are there any overstated claims relative to the offline empirical evidence?

### Part 3 — Concrete Defense & Strengthening Blueprint
For EVERY attack in Parts 1–2, classify it honestly as:
- `TRUE_KILLER_FLAW` (fatal without substantive theoretical/empirical fix),
- `NEEDS_STRENGTHENING` (fixable cleanly via sharper framing, tighter theorem statement/remark, or clearer exposition without new simulations), or
- `ANSWERED_BUT_UNDEREMPHASIZED` (already true in the paper, just needs sharper upfront positioning so a hostile referee cannot misread it).
Provide exact section/equation/theorem remedies.

### Part 4 — Required Closing Convergence Block
```yaml
P0_count: <integer>
P1_count: <integer>
P2_count: <integer>
new_direction_proposed: <true|false>
disagreement_status: <none|minor|substantive>
goal_achieved: <true|false>
verdict: <reject|major_revision|minor_revision|accept>
```
Please be maximally rigorous and zero-fluff.

# Independent Tier-S referee report — *Operations Research*, Simulation

**Verdict: Major revision.** The mathematical core survives adversarial examination. The strongest rejection case concerns the operational motivation, the interpretation of the empirical interventions, and the distinction between theoretical algorithmic complexity and demonstrated computational acceleration.

I found **zero fatal theoretical defects, six P1 issues and five P2 issues**, including a reproducible numerical implementation defect and a previously unreported limitation of the solver scaling experiment.

The complete report contains the detailed proofs, counterexamples, implementation findings, and proposed strengthening results.

- OR_83ab46d_Referee_Report.md — complete 5,493-word referee report
- OR_83ab46d_Referee_Checks.py — independently executed mathematical, algorithmic and empirical checks

---

# Part 1 — The 200-word hostile kill-argument

The authors have shown how to repair a scoring convention whose operational importance they have yet to establish. The paper never shows that a cited external solver bills infeasible recommendations by exclusive contribution, and a rule for displaying two-dimensional trade-offs becomes a hard constraint precisely where unconstrained selection would be trivial. Even the headline negative value of information disappears for the authors’ entire penalty class once the reporting menu is fixed. The common-threshold valuation is classical, and the remaining algorithmic contribution must stand on the geometry of reoptimized deletions. Its advertised 28-fold speedup is particularly unpersuasive as evidence for convex-hull acceleration. My replay of all twelve timing inputs never entered the hull routine. The empirical centerpiece selects the checkpoint responsible for almost 90% of prior loss, prohibits a pair in a way that can also destroy ordinary coverage, then compares the selected challenger with itself on held-out draws. Repricing the same portfolios changes no Holm decision, and at most 0.000257% of the featured terminal improvement requires dominated designs. These facts leave a potentially interesting structural paper, but the manuscript has yet to establish why the decision problem deserves this machinery or which mechanism actually accounts for the reported improvement. I would decline the present submission.

---

# Part 2 — Deep mathematical, algorithmic and logical soundness audit

## 2.1 Independent verification

I treated the attached anonymous manuscript as the submission of record and checked the implementation and verification ledgers at [commit 83ab46def813](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361).

| Independent check | Result |
| --- | --- |
| Small archive–risk combinations exhaustively enumerated | 10,912 |
| Single-site deletion comparisons per objective | 31,680 |
| Discrepancies for either mathematical DP | **0** |
| Larger dense $L_2$ deletion comparisons against cubic solver | 4,112 |
| Actual hull calls compared against direct line maximization | 2,988 |
| Hull-query discrepancies | **0** |
| Gaussian impossibility configurations independently integrated | 8 |
| Maximum absolute gain discrepancy | $6.94\times10^{-18}$ |
| Operational production cells reconciled | 72/72 |
| Production and development Holm adjustments checked | 115/115 |
| Published scaling inputs invoking the hull routine in my replay | **0/12** |

The checks include duplicated coordinates, negative coordinates, excluded sites, zero-weight sites, empty reports and $\beta=1$.

I inspected the Lean declarations but could not independently compile Lean in this environment. I did not regenerate the 87.4-million-draw action menu, reconstruct unavailable raw seed-level differences, or run new simulations. The empirical verification uses the pinned compact ledgers and stored scramble-level outcomes.

## 2.2 Novelty and the strawman problem

**This is the greatest editorial risk.**

Three concepts are currently bundled together.

1. The decision maker incurs losses on promised performance targets.
2. Every recommended design must independently satisfy a posterior eligibility threshold.
3. The public portfolio must form a strict two-dimensional trade-off antichain.

The first is a defensible economic model. The second and third are additional institutional restrictions requiring independent justification.

The manuscript establishes genuine historical use of exclusive-area scoring within its own research program. The pinned ledgers contain 1,129 development and 330 mechanism records with previously stored exclusive utilities. Neither that evidence nor the rescoring of adapted published algorithms establishes external adoption of this penalty.

The closest published methods, including qNEHVI and HVKG, establish hypervolume-based improvement and lookahead principles. They do not establish the operational necessity of Equation (3.8). [papers.neurips.cc](https://papers.neurips.cc/paper/2021/hash/11704817e347269b7254e744b5e22dac-Abstract.html?utm_source=chatgpt.com)

### Novelty assessment

| Component | Referee assessment |
| --- | --- |
| Proposition 1 | Elementary accounting identity with useful consequences |
| Common-threshold worst-case expectation | Classical submodular convex-closure result |
| Three-dimensional lifting | Immediate vertical-section representation |
| First-discount characterization | Genuine structural contribution |
| Proposition 2 and Corollary 2 | Substantive counterexamples, particularly the nonvanishing absolute loss |
| Sharp $W$ interval decomposition and all-deletions recovery | Strongest algorithmic contribution |
| $L_2$ convex-hull acceleration | Problem-specific application of established machinery |
| Pair-forbidding identity | Elementary set decomposition, useful computational consequence |

The Lovász-extension connection is established theory. Bringmann, Friedrich and Klitzke already employ the convex hull trick for two-dimensional hypervolume subset selection. Kuhn et al. independently obtain a Monge shortest-path formulation. [theory.stanford.edu](https://theory.stanford.edu/~shaddin/papers/submodular_survey.pdf?utm_source=chatgpt.com#page=5)

The three-dimensional hardness result concerns cardinality-constrained anchored-box selection. It does not directly address the manuscript's projected-antichain optimization problem. [arxiv.org](https://arxiv.org/abs/1803.00849?utm_source=chatgpt.com)

I found no direct reduction of the manuscript's simultaneous reoptimized deletion problem to those cited algorithms. The novel claim should concentrate on that precise combination.

## 2.3 Proposition 1 and Corollary 1

### Proposition 1 — PASS

The pathwise decomposition is correct.

For an infeasible design, its exclusive contribution is exactly the measure of cells whose cover set consists of that design alone. These cells are pairwise disjoint. Consequently,

$$
\sum_{i:F_i=0}\left[H(S)-H(S\setminus\{i\})\right]=B_1(S).
$$

Substitution proves the claimed identity without probabilistic assumptions.

Empty portfolios, dominated designs, duplicate rectangles, negative coordinates and coordinate ties cause no difficulty. At $\beta=1$, the reimbursement vanishes.

### Corollary 1(i) — PASS WITH A LITERAL COUNTEREXAMPLE TO THE WORDING

The premium

$$
\lambda(1-p)I
$$

is exact. The assertion that it persists without attenuation along *any* incomparable approach is too strong.

Consider

$$
f_1=(1-2\epsilon,1-\epsilon),\qquad
f_2=(1-\epsilon,1-2\epsilon).
$$

These remain strictly incomparable, their separation tends to zero, and

$$
I=\epsilon^2\longrightarrow0.
$$

The absolute premium therefore vanishes.

Require convergence to a common positive-area rectangle, or explicitly assume $\liminf I>0$. The premium per unit overlap remains constant.

### Corollary 1(ii) — PASS AFTER A PROOF CORRECTION

The jump and weak-signal limit are correct:

$$
J=\lambda I(1-p_2),\qquad
\lim_{\rho\downarrow0}\mathbb E[\Delta L_2^*]
=-J/2.
$$

However, EC A.1 states that the value is bounded by 1 and the relevant difference by 2. These bounds conflict with Section 3's permitted negative coordinates.

Replace them by the finite bounds $H(\{1,2\})$ and $2H(\{1,2\})$. Dominated convergence then holds immediately.

### The deeper qualification

For every fixed report and every finite nonnegative multiplicity charge, the sharp cell density is

$$
(1+\gamma_\nu)\max_{i\in C(t)}p_i-\gamma_\nu.
$$

It is convex and continuous in $p$. Integration and maximization over a fixed finite reporting family preserve both properties.

**Therefore the negative weak-signal phenomenon requires the interaction between the discount and compulsory posterior-dependent eligibility.**

The authors acknowledge this in Section 4.1. It should govern the abstract and introduction as well. Otherwise, a decision-theory referee can legitimately object that the paper attributes a changing-action-set phenomenon entirely to the utility function.

## 2.4 Proposition 2 and Corollary 2 — PASS

I independently recovered both constructions.

Writing $z_c=\Phi^{-1}(c)$ and $d=z_c-\Phi^{-1}(p)$, the positive-loading admission threshold is

$$
z^*(a;d)=\frac{d}{a}
-\frac{z_ca}{1+\sqrt{1-a^2}}.
$$

For Proposition 2, the two admission thresholds converge to 1.

For Corollary 2, the opening and paid-site thresholds converge to 0 and 1 respectively. The intermediate region contributes vanishing expected utility. Joint admission contributes the limiting positive overlap payment.

Thus,

$$
G_B^{\mathrm{joint}}
\longrightarrow cI\Phi(-1)
=0.01903863047\ldots,
$$

whereas $G_D=O(\sqrt r)\to0$.

This is stronger than an artificial relative-regret example with a vanishing denominator. The absolute regret remains positive.

Three qualifications are essential.

- “Every exact single-site policy” must mean every maximizer of the specified frozen one-step criterion.
- Opening D includes the value of gaining access to a previously unpaid site. Its gain combines information acquisition and expansion of the available report family.
- The Gaussian learning law and the common-threshold worst-case pricing law serve different purposes.

The last distinction matters. With equal priors, a common-uniform least-favorable coupling implies $F_A=F_B$ almost surely. Their conditional probabilities must then remain equal under common conditioning. Corollary 2 deliberately gives them different posterior loadings.

The construction remains valid as a **working learning model followed by statewise robust repricing**. It does not establish a dynamically consistent Bayesian least-favorable prior.

## 2.5 Theorem 1 — PASS, with a stronger characterization available

### First-discount uniqueness

The proof is sound under the intended quantifier:

$$
\forall n<\infty,\quad
\forall\text{ finite geometries of size }n,\quad
V^*_\gamma(\cdot)\text{ is continuous}.
$$

The same charge sequence must apply across archive sizes.

Let $k$ be the first strict discount. Construct an archive of exactly $k$ incomparable sites with common positive overlap. Before admission, the $k-1$ existing sites have common positive density $q_*$.

At admission:

- The new exclusive area contributes zero.
- Every overlap of multiplicity below $k$ remains unchanged.
- The common intersection gains $(\lambda-\gamma_k)(1-p_*)I$.
- Every proper subset remains bounded by the old optimum.

This closes the potentially troublesome maximizer argument. No uniqueness of the optimal report is needed.

Two wording corrections remain.

1. An arbitrary larger archive containing such a chain can mask its jump through competing reports. Specify that the construction consists of the $k$ sites alone, or excludes all additional sites.
2. A single fixed archive cannot identify multiplicity charges beyond its maximum attainable chain length.

The restriction $0<\beta<1$ is correct. At $\beta=1$, the nonincreasing nonnegative class collapses to zero. At $\beta=0$, the normalization is undefined.

### A stronger result that materially improves the paper

I obtain the following extension.

> **For arbitrary finite nonnegative local multiplicity charges with $\gamma_1=\lambda$, universal continuity holds if and only if the charge sequence is nondecreasing.**

**Sufficiency.** Remove every subthreshold site simultaneously. Cells retaining eligible coverage keep their maximum marginal and weakly reduce their charge. Cells losing all coverage previously had nonpositive value. The eligible optimum therefore equals the unrestricted optimum over a fixed geometric family, establishing convexity and continuity.

**Necessity.** Suppose $\gamma_r>\gamma_{r+1}$. Construct $r+1$ distinct, nearly coincident incomparable rectangles approaching the same positive-area rectangle. Let $A_j$ denote the area of the entering rectangle covered by exactly $j$ old rectangles.

Then $A_r$ approaches a positive value, while $A_j\to0$ for $1\le j<r$.

After fixing a sufficiently close geometry, choose the old common marginal $p_*<1$ sufficiently near one. The full old chain remains uniquely optimal because every old design has positive exclusive area at probability one.

The gain from admitting the final site at $c$ is

$$
(1-p_*)\sum_{j=1}^{r}
(\gamma_j-\gamma_{j+1})A_j>0.
$$

Hence any downward step creates a discontinuity somewhere.

The manuscript's original uniqueness theorem follows by intersecting this characterization with its nonincreasing class.

This answers the nonmonotone objection directly. Increasing charges provide continuous alternatives outside the stated class. Nonlocal report-size costs can also preserve continuity.

### Lifting, convexity and martingale VoI

Parts (ii) and (iii) are correct.

The positive-part reduction requires downward closure, fixed geometry and the ability to remove zero or negative-density sites. A duplicate must share coordinates and feasibility outcome almost surely for realized redundancy invariance.

The Lipschitz bound and Jensen inequality then follow without independence or unique maximizers.

The random-geometry limitation is substantive. Consider one certain design initially at $(1/2,1/2)$. Move it equiprobably to

$$
(1/4,3/4)\quad\text{or}\quad(3/4,1/4).
$$

Both coordinates are martingales, yet expected coverage falls from $1/4$ to $3/16$.

Study 1 therefore cannot inherit the fixed-geometry nonnegative-VoI guarantee automatically.

Finally, Section 7 incorrectly describes extending the continuity characterization beyond two objectives as open. The sufficiency argument is dimension-independent. The necessity construction extends by extruding the rectangles into additional dimensions.

## 2.6 Theorem 2 and Algorithm 1 — PASS

The sharp inside-outside recurrence is correct.

### Inside decomposition

For any pivot tree representing a fixed report,

$$
\text{tree score}\le W(S).
$$

Recursively choosing any maximum-weight pivot from the selected subchain gives equality.

This establishes both directions of the inside recurrence. A pivot need not be the maximum-weight design among all archive candidates.

### Outside induction

The manuscript compresses the most important step into one sentence. Add the following reasoning.

For any tree with an empty designated leaf, contract its parent and sibling into an empty parent leaf. The removed score is the pivot contribution plus at most the sibling's inside optimum.

Conversely, take an attaining parent context and graft the pivot and an inside-optimal sibling onto it.

These operations prove both inequalities required for the outside recurrence.

Every omitted sorted index lies in exactly one empty leaf between consecutive selected indices. This is an index-order statement. The omitted site need not be geometrically insertable into that interval.

Consequently,

$$
d_u^W=\max_{a<u<b}E(a,b)
$$

is exact.

| Edge case | Assessment |
| --- | --- |
| Tied $x$ or $y$ | Strict coordinate checks exclude illegal coexistence |
| Duplicate sites | Distinct original IDs remain valid deletion queries |
| $q_k=0$ | Inside traceback may stop at zero |
| Zero-weight outside pivots | Must remain available, as Algorithm 1 does |
| Nonunique pivots | Any attaining pivot suffices |
| $m=0$ | Root value zero |
| $m=1$ | Deletion value zero |
| Negative coordinates | No lower clipping is needed |

The DP takes $O(m^3)$ arithmetic operations and $O(m^2)$ working storage. Include $O(n)$ input filtering and original-ID output handling when describing the complete archive interface.

## 2.7 EC Algorithm C.1 — PASS

For strict triples $i\prec j\prec\ell$, define

$$
s_{ij}=(y_i-y_j)q_j+(1-y_i)\max(p_i,p_j),
\qquad
w_{j\ell}=x_\ell-x_j.
$$

The forward and backward recurrences are correct:

$$
F[j,\ell]=\max_{i\prec j}
\{F[i,j]+s_{ij}w_{j\ell}\},
$$

$$
B[i,j]=\max_{\ell\succ j}
\{B[j,\ell]+s_{ij}w_{j\ell}\}.
$$

The shared edge permits concatenation without double counting.

Writing $t=m+1$, the required boundary terms are

| Edge | Correct value |
| --- | --- |
| $(0,b)$ | $M[0,b]=B[0,b]$ |
| $(a,t)$ | $M[a,t]=F[a,t]$ |
| $(0,t)$ | $M[0,t]=0$ |
| Invalid edge | $-\infty$ |

The algorithm's initialization supports all four.

Add explicit equal-slope handling, repeated-query handling, deterministic tie-breaking and traceback through the entire predecessor table.

The $O(m^2\log m)$ bound is correct. The optimized implementation's sorted-edge deletion sweep can itself require $O(m^2\log m)$, which remains within the total complexity.

**Never remove all zero-weight sites from legacy $L_2$.** Two eligible sites at $p=c$ can each have zero singleton value while jointly earning $cI$.

## 2.8 Two independently reproduced implementation findings

### Finding A — Mixed-precision eligibility defect

In the pinned [legacy solver](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py), consider

Python

`f = np.array([[0., .25], [.25, 0.]])
p = np.array([.899999985, .899999985])
beta = np.float32(.1)`

On NumPy 2.3.5, the scalar subtraction produces a different eligibility cutoff depending on promotion.

| Input | Cutoff | Legacy optimum |
| --- | --- | --- |
| np.float32(.1) | 0.8999999761581421 | 0.5062500247 |
| float(np.float32(.1)) | 0.8999999985098839 | 0 |

The fast, cubic and batch legacy implementations all exhibit this discrepancy.

At the more extreme $\beta=10^{-17}$, a certain unit-area singleton returns zero under the sharp implementation because $1-\beta$ rounds to one.

These are numerical implementation defects. I found no evidence that they affect the reported benchmark at $\beta=.25$.

### Finding B — The scaling experiment never exercises CHT

This is the most consequential computational finding.

I reconstructed the twelve published scaling inputs using the pinned generator and seed 1705, instrumented _hull, and replayed the optimized solver.

| Eligible sites | Dense-chain hull calls | Random-cloud hull calls |
| --- | --- | --- |
| 25 | 0 | 0 |
| 50 | 0 | 0 |
| 100 | 0 | 0 |
| 200 | 0 | 0 |
| 400 | 0 | 0 |
| 600 | 0 | 0 |

The implementation's pruning and small-transition fallback completely bypassed hull construction.

The observed $28.4\times$ speedup remains a valid comparison between the two implementations. It cannot establish the isolated contribution of convex-hull acceleration.

I separately forced the hull branch on 24 denser cases. All 2,988 hull evaluations agreed with direct maximization, and all 4,112 deletion values agreed with the cubic solver.

The theoretical algorithm survives. The experimental attribution needs correction.

## 2.9 Study 1 — The central empirical identification problem

I reproduced Table 3's contrasts and one-sided bounds from the stored scramble summaries.

| Intervention | Contrast, $10^{-6}$ per call |
| --- | --- |
| Legacy $L_2$ | +378.279 |
| Pair prohibited | −21.843 |
| Locked neutral repricing | −59.838 |
| Reoptimized neutral | −64.588 |
| Reoptimized $W$ | −64.649 |

The conditional ranking reversal is real.

### Pair prohibition does not isolate reimbursement

Theorem 2(iii) gives

$$
P_{ij}=V-\max(d_i,d_j)
=\min(V-d_i,V-d_j).
$$

Take two certain designs at $(0,.5)$ and $(.5,0)$. Their full value is .75, and each deletion is worth .5.

Thus $P_{ij}=.25$ despite zero failure reimbursement.

Pair prohibition establishes dependence on joint availability. It cannot independently establish the size of the failure rebate.

### The missing identity

Let $N(S)$ denote neutral $L_2$, and define

$$
d(S)=W(S)-N(S)\ge0.
$$

For the same eligible report, I obtain the exact identities

$$
V_{\rm excl}(S)-L_2(S)=\beta d(S),
$$

$$
\boxed{
V_{\rm excl}(S)-W(S)
=L_2(S)-N(S)-c\,d(S).
}
$$

The locked two-witness repricing difference includes truncation error.

Furthermore, close agreement between reoptimized neutral $L_2$ and reoptimized $W$ does not bound the discrepancy on the legacy-selected reports.

### A quantitative defense already available from the frozen ledger

Using the archived pre-state prices and action gains, I derived bounds on the discrepancy before and after each action.

Assuming the logged pre-state witness is legacy-optimal, the sharp reimbursement contribution to the named acquisition contrast satisfies

$$
\boxed{
301.12\le\widehat{\Delta}_{R}\le578.73
}
$$

in units of $10^{-6}$ per call.

The lower endpoint represents **79.60% of the original estimated legacy gap**.

This is meaningful evidence for a substantial accounting effect. However, the corresponding outer bounds on exact locked all-cover repricing are

$$
-247.32\le
\widehat{\Delta}_{W,\mathrm{locked}}
\le122.83.
$$

The sign remains unresolved by these summaries alone. These are deterministic bounds on the recorded grid, not confidence intervals.

The complete derivation is in the attached report.

## 2.10 Studies 2–3 and formal verification

### Study 2

All headline accounting counts reconcile.

- 289/720 planned production reports contain shared failures.
- 875/2,899 saved reports contain shared failures.
- Eight of 36 planned production cell means cross zero.
- Four production and ten development contrasts reverse mean direction.
- The same ten production contrasts reject under both utilities.

The unchanged Holm rejection set establishes neither equivalence nor absence of a utility-by-method interaction.

The direct interaction estimand is

$$
\Delta_{\rm excl}-\Delta_{\rm cov}
=\lambda(B_{\ge2,A}-B_{\ge2,B}).
$$

Additionally, Equation (6.2) requires a separate treatment when $h=e=0$. The left endpoint otherwise becomes undefined.

### Study 3

The $0.000257\%$ upper bound is correct and appropriately calculated for the specified snapshot.

The stronger available analysis is to compute the entire unpruned eligible nondominated frontier, retaining the most reliable representative of exact coordinate duplicates. Monotonicity makes scoring this frontier sufficient to recover $W_{\rm ND}$.

Then report separately

$$
W^*-W_{\rm ND}
\quad\text{and}\quad
W_{\rm ND}-W(S_{\rm pruned})
$$

for every snapshot.

This cleanly separates the value of dominated replacements from recovery of coverage lost through pruning.

### EC Appendix B

The four declarations in [StructuralOR.lean](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/83ab46def81301214a965ff372ac8d255e7dd361/s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean) support the limited finite statements described in the enumerated list.

They do not establish the Gaussian limits, general uniqueness characterization, complete inside-outside induction, CHT implementation or complexity guarantees.

The sentence following the list overstates what deterministic tests establish. Replace it with an explicit distinction between kernel-checked finite lemmas, analytical proofs and numerical cross-checks.

The prequential bound is valid given predictable normalized expert forecasts and positive mixture likelihood along observed prefixes. The scored event is a single simulator exceedance. The bound does not establish calibration of the posterior probability that the underlying design satisfies its chance constraint.

---

# Part 3 — Concrete defense and strengthening blueprint

## TRUE_KILLER_FLAW

**None for the structural paper as scoped.**

A submission claiming closed-loop optimization superiority would require substantive new evidence. The current manuscript explicitly disclaims that claim. I would not require a new closed-loop campaign for the structural contribution.

## NEEDS_STRENGTHENING

### P1 — Six material revision requirements

| ID | Location | Required remedy |
| --- | --- | --- |
| P1-1 | Abstract, §§1–3, Table 1 | Establish the decision maker's loss model, qualification requirement and strict reporting restriction. Identify the historical metric as internally established unless external adoption is documented. |
| P1-2 | §§4–5, §7 | Add fixed-menu convexity as the control case. Distinguish compulsory requalification, Gaussian learning, robust repricing and archive expansion. |
| P1-3 | §3.3, §6.2, Table 3 | Define neutral $L_2$, the gain functional, pre-state baseline and tie convention. Add the exact truncation identity and corresponding attribution bounds. |
| P1-4 | Abstract, §6.2, §7 | Separate the historical winner, named-action reversal and fresh full-menu estimated ranks. Remove the self-comparison as confirmatory evidence. |
| P1-5 | EC B–C, solver entry points | Normalize numerical types consistently and specify supported precision and boundary behavior. Add the mixed-precision regression fixture. |
| P1-6 | §6.4, Figure 5(b), EC D.4 | Recast the speedup as an implementation comparison. Report pruning and hull utilization. Include cases exercising hull construction. |

### P2 — Five localized corrections

| ID | Location | Required remedy |
| --- | --- | --- |
| P2-1 | Corollary 1, EC A.1 | Require positive limiting overlap and correct the dominated-convergence bounds. |
| P2-2 | Theorem 1, EC A.3, §7 | Clarify the universal archive quantifier, general report-family notation and dimension-independent continuity argument. |
| P2-3 | Theorem 2, EC A.4, C.1 | Expand the outside induction, sentinel formulas, equal-slope handling, traceback and full input/output complexity. |
| P2-4 | Equation (6.1), EC B, D.1 | Define the prequential event and distinguish formal verification from analytical and numerical evidence. |
| P2-5 | §§6.3–6.4, EC D | Correct the symmetry claim, zero-denominator case and “true coverage” wording. Separate pruning recovery from dominated-design value. |

## ANSWERED_BUT_UNDEREMPHASIZED

The following objections are already substantially addressed.

- **Classical Lovász extension.** Section 2.3 acknowledges the connection. Move the precise algorithmic distinction forward.
- **Mandatory updating.** Section 4.1 contains the necessary Blackwell qualification. Make it central to the claimed mechanism.
- **Random geometry.** Theorem 1(iii) correctly restricts the positive information-value result.
- **Purposeful state selection.** Section 6.2 discloses the selection process and prior loss concentration.
- **Unchanged Holm decisions.** Section 6.3 reports the limitation honestly.
- **Dominated-design contribution.** Equation (6.3) already prevents the most misleading interpretation of the $3.74\times$ result.
- **Offline scope.** Section 6.5 appropriately rules out closed-loop superiority claims.

## The highest-return strengthening

I would add a short corollary connecting Theorem 1 directly to the acquisition problem.

For fixed geometry and identical candidate updates, with $I_a$ indexing the competitors frozen under action $a$, Equation (5.5) implies

$$
|g_{\rm joint}^W(a)-g_{\rm local}^W(a)|
\le
\frac{1}{\beta b_a}
\sum_{i\in I_a}|R_i|\,
\mathbb E|P_i'-p_i|
=:e_a.
$$

Under the specified Gaussian update,

$$
e_a\le
\frac{\sqrt2}{\pi\beta b_a}
\sum_{i\in I_a}|R_i|
\frac{|a_i|}{\sqrt{1-a_i^2}}.
$$

Consequently, a local score gap exceeding $e_a+e_b$ certifies the ordering of actions $a,b$, and the absolute regret of the local maximizer is bounded by $2\max_a e_a$.

This creates a constructive connection between the negative impossibility result and the repaired objective. It requires no additional simulator calls.

**My editorial recommendation is to retain the present research direction.** The combination of the strengthened continuity characterization, the nonvanishing coupled-learning counterexample, and the exact all-deletions geometry is sufficient to justify serious reconsideration. The empirical studies should support those structural contributions through precisely identified conditional effects.

# Part 4 — Closing convergence block

YAML

`P0_count: 0
P1_count: 6
P2_count: 5
new_direction_proposed: false
disagreement_status: substantive
goal_achieved: true
verdict: major_revision`

OR_83ab46d_Referee_Report.mdOR_83ab46d_Referee_Checks.py

ChatGPT 可能会出错。请核查重要信息。
