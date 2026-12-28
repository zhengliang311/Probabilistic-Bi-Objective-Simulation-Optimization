paper_full_textonly(7).txt文档04_revision_log(1).md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 83ab46def81301214a965ff372ac8d255e7dd361 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361]

Thank you to all three referees and the Associate Editor for your deeply constructive Round-1 panel report and line-level editorial review. We have revised the manuscript and Electronic Companion cohesively to close EVERY item in the AE Revision Contract (`P0.1`, `P0.2`, `P1.1`–`P1.7`, `P2.1`–`P2.4`):

Summary of revisions in the attached updated `paper_full_textonly.txt` (full Main Sections 1–7 + References + EC Appendices A–D) and `04_revision_log.md`:
- **P0.1 closed**: Corrected physical chance constraints everywhere (ED-Staff-24: daily 90th-pct wait > 45 min, ref (1.55, 1.50); Microgrid-BESS-24: daily peak hourly grid feeder import > 3.65 MW, ref (1.30, 1.15), 183 train / 183 OOS 2024 CAISO days); corrected 330 mechanism reports to 110 each on ED-Staff-24, Microgrid-BESS-24, and Het-RZDT2; presented clean 4-stratum inventory (`720` primary prod, `720` prod ablations, `1,129` dev, `330` mech; `5,120` synthetic prod lacking reports; `1` missing ED ablation); explicitly defined CVR (empty report coded as 1).
- **P0.2 closed**: Explicitly defined neutral two-witness score N(S) & truncation identities (3.14)–(3.15), per-call gain g_R(a|s), non-canceling pre-state baseline contrast \Delta_R (-1,475.35 + 1,037.23 = -438.12 = 98.91% along pricing path), locked repricing V_lock = N(S^*_{L_2}), outer bounds [301.12, 578.73] (>= 79.60%), and full coupled objective-coordinate transition & deterministic tie-breaking in EC C.2.
- **P1.1–P1.7 closed**: Added fixed-menu convexity control & mandatory-requalification qualification throughout; upgraded Theorem 1(i) to the full nondecreasing iff characterization (explicitly keeping the exact first-discount jump J_k within the nonincreasing subclass); added ex-ante/ex-post operational equivalence, **Corollary 3** local-vs-joint truncation error bound, and the moving-geometry -0.06 counterexample remark; fixed §7 higher-dimension remark; refined Table 1 ("Cardinality-cap opt.") and novelty positioning; separated Study 1 provenance streams & dropped self-comparison confirmation; dropped "symmetrically", added h > 0 guard in (6.2), stated paired interaction estimand \lambda(B_{\ge 2, A} - B_{\ge 2, C}); highlighted initial ED-Staff-24 f=0.00 snapshot in Table 5 (W rises 0.181540 -> 0.187661 while |S| shrinks 4 -> 3) and explicit \text{dom}_e = 0 for MG f=0.75; honestly attributed 28.4x scaling speedup to complete implementation (disclosing 0/12 hull calls on unit-box inputs alongside 2,988/4,112 dense-chain hull verifications); expanded EC A.4 outside induction, EC B three-way separation & binary64 precision boundaries, EC C.1 sentinel/tie/complexity specs, and EC D.1 fit-vs-scored prediction distinction.
- **P2.1–P2.4 closed**: Tightened Title, Abstract, and Intro (removed ~30% repetitive framing), eliminated defensive/code-agent phrasing and terminology drift across all sections and captions, and updated the Reproducibility Statement.

Please conduct a strict **Round-2 Re-Evaluation (3-Referee Check + AE Final Decision + Residual De-AI Check)** in English:
1. Verify whether `P0.1` and `P0.2` are 100% closed and whether `P1.1`–`P1.7` and `P2.1`–`P2.4` are resolved without introducing any new logical, mathematical, empirical, or stylistic defects.
2. Flag ONLY genuinely material remaining defects (if any) rather than nitpicking already-resolved stylistic preferences.
3. Provide the closing convergence YAML block:
```yaml
P0_count: <integer>
P1_count: <integer>
P2_count: <integer>
new_direction_proposed: <true|false>
disagreement_status: <none|minor|substantive>
goal_achieved: <true|false>
verdict: <reject|major_revision|minor_revision|accept>
```

# Round 2 — Independent *Operations Research* Re-Evaluation

## Associate Editor’s decision — **Minor Revision**

**All three referees independently recommend Minor Revision.** I would advance the manuscript from the Round 1 decision of Major Revision.

Both original publication blockers have been resolved. The strengthened continuity characterization is a genuine improvement, and the empirical evidence now supports a substantially more defensible methodological contribution.

One substantive attribution issue and five localized corrections remain. None requires a new research direction, additional closed-loop simulations, access to confirmation seeds, or modification of the frozen optimization code.

### Complete review package

| Deliverable | Contents |
| --- | --- |
| OR_R2_Decision.md | Three referee assessments, complete 13-item closure matrix, remaining findings, mathematical corrections and replacement prose |
| OR_R2_Independent_Checks.py | Updated reproducible numerical checks, including the new theoretical and empirical results |

I reviewed the revised 1,667-line manuscript and revision log against the computational evidence at [commit 83ab46def813](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/83ab46def81301214a965ff372ac8d255e7dd361).

---

# 1. Round 1 AE revision contract

| Original finding | Round 2 assessment |
| --- | --- |
| P0.1 — Operational events and data provenance | **Closed** |
| P0.2 — Acquisition estimand and posterior transition | **Closed as a scientific blocker** |
| P1.1 — Mathematical characterization and proofs | Resolved, with one residual EC notation correction |
| P1.2 — Coupled learning and fixed geometry | Resolved, with a qualification to the screening guarantee |
| P1.3 — Operational motivation and novelty | Substantially resolved |
| P1.4 — Empirical acquisition attribution | One substantive residual issue |
| P1.5 — Statistical interpretation | Resolved, with one factual qualification |
| P1.6 — Terminal selector evidence | **Closed at the revised scope** |
| P1.7 — Algorithmic specifications and runtime | **Closed** |
| P2.1 — Repetition and pacing | Closed |
| P2.2 — Terminology and notation | Substantially resolved |
| P2.3 — Tables and captions | Closed for the supplied text |
| P2.4 — Formal verification scope | Closed, with one new numerical precision correction |

The remaining implementation qualifications under P0.2 concern exact replay conventions. They do not undermine the reconstructed acquisition estimand or the reported Table 3 results.

# 2. Referee 1 — Theory and combinatorial optimization

**Recommendation — Minor Revision**

### The strengthened Theorem 1(i) is sound

I specifically challenged the extension from the original nonincreasing charge class to arbitrary finite nonnegative charges.

The new characterization

$$
V_\gamma^*(p)\text{ universally continuous}
\quad\Longleftrightarrow\quad
\gamma_1\leq\gamma_2\leq\cdots
$$

survives scrutiny.

The necessity proof in EC A.3 correctly handles a downward step preceded by arbitrary charge increases. The critical detail is the order of construction. The authors first choose a sufficiently concentrated geometry and subsequently choose $p_*$ sufficiently close to one to preserve the strict optimality of the pre-entry report.

The exact first-discount jump remains appropriately confined to the nonincreasing subclass.

I also accept the following revisions.

- The ex-ante assignment and worst-case ex-post recourse equivalence.
- The restored fixed-menu convexity control.
- Corollary 3, including its Gaussian constant $\sqrt{2}/\pi$.
- The moving-geometry counterexample with expected change $-0.06$.
- The expanded outside-table induction.
- The full-interface complexity bounds and group-exclusion qualification.

### Independent verification

| Numerical check | Result |
| --- | --- |
| Exact rational charge-schedule cases | 21 passed |
| Corollary 3 Gaussian bound checks | 30 passed |
| Small enumerated archives | 1,200 passed |
| Legal reports enumerated | 21,633 |
| Individual deletion comparisons per objective | 5,400 passed |
| Pair-exclusion comparisons per objective | 14,400 passed |
| Additional dense-chain hull invocations | 864 |
| Published scaling inputs reconstructed | 12/12 passed |
| Hull invocations on those scaling inputs | **0** |

The revised interpretation of the 28.4-fold implementation speedup is correct.

### R2-P2.1 — EC A.3 still contains a false equality as written

**Location:** EC A.3, Equation (A.4), lines 1214–1225.

The main theorem now correctly introduces $W_{\mathcal F}^*$. Its proof continues to use $W^*$, previously defined as the strict-antichain optimum.

This distinction matters mathematically. Using Example 1 with $\mathcal F$ equal to the power set gives

$$
W^*=0.6400,
\qquad
W_{\mathcal F}^*=0.6468.
$$

Define the family-specific eligible optimum explicitly and carry its subscript through the positive-part reduction and Jensen argument.

This is a local proof correction. The theorem remains valid.

---

# 3. Referee 2 — Empirical rigor and attribution

**Recommendation — Minor Revision**

The operational definitions, four-stratum inventory, CVR convention, Table 3 acquisition specification and noncanceling baseline are now substantially correct.

I independently reproduced all five Table 3 rows, including the one-sided bounds and Fieller calculations.

## R2-P1.1 — The new sharp reimbursement bounds need a precise derivation and interpretation

**Locations:** §3.3 line 239, §6.2 line 682, EC B.2 line 1340, §7 line 850.

This is the only remaining substantive finding.

The truncation identities (3.14)–(3.15) are correct. However, §6.2 currently invokes

$$
0\leq d(S)\leq W^*-N(S^*_{L_2}).
$$

This inequality is valid for the locked legacy-optimal witness. It is false for an arbitrary report $S$.

For example, take $\beta=0.25$ and three designs with $(x,y,p)$ coordinates

$$
(0.1,0.1,1),\quad
(0.2,0.09,0.75),\quad
(0.3,0.08,0.75).
$$

Every legacy optimum gives $N(S^*_{L_2})=W^*=0.81$, while the full three-design report has $d(S)=0.63$.

### Required correction

Define

$$
S_L(s)=S^*_{L_2}(s),
\qquad
d_L(s)=W(S_L(s);s)-N(S_L(s);s).
$$

Then

$$
0\le d_L(s)\le W^*(s)-V_{\mathrm{lock}}(s).
$$

Let

$$
X=\overline d_{L,A}
-\frac{\overline d_{L,B}+d_{L,0}}{2}.
$$

Reconstructing the stored scramble averages gives the following results in Table 3 units of $10^{-6}$.

| Quantity | Independent reconstruction |
| --- | --- |
| Original contrast | +378.27931 |
| Locked neutral contrast | −59.83789 |
| Reoptimized coverage contrast | −64.64935 |
| Locked repricing share | **98.91372%** |
| Minimum sharp reimbursement contribution relative to original gap | **79.60146%** |

The reported percentages survive.

The deterministic outer intervals should be rounded outward.

| Quantity | Current manuscript | Correct outward enclosure |
| --- | --- | --- |
| Sharp reimbursement contribution | [301.12, 578.73] | **[301.11, 578.73]** |
| Locked all-cover contrast | [−247.32, 122.83] | **[−247.32, 122.84]** |

Most importantly, **98.91% describes the locked two-witness repricing path**. The sharp locked all-cover contrast remains sign-indeterminate, while reoptimized $W$ directly establishes the negative contrast.

Section 7 currently compresses these distinct findings excessively.

**Recommended replacement**

> Repricing the two-witness overlap on the legacy reports accounted for 98.91% of the contrast shift along the specified sequence. In the separate full-menu optimization under single-charge coverage, the previous leader ranked 97th.

This preserves the strongest experimentally supported interpretation.

### Study 2 and Study 3

The revised prevalence counts, price-sensitivity intervals, Holm-adjusted comparisons and terminal selector values reproduce.

The initial ED example is a meaningful improvement. Its coverage increase accompanies a reduction from four designs to three.

The microgrid $f=0.75$ nondominated certificate also checks out independently.

$$
W^*-W_{\mathrm{ND}}
\leq 7.0057861\times10^{-9}.
$$

I consider the revised offline evidence sufficient for the methodological scope claimed. I would not reopen the request for new simulation runs.

---

# 4. Referee 3 — Residual De-AI and scientific exposition

**Recommendation — Minor Revision**

The revised title, opening operational contract and empirical organization materially improve the manuscript. I would stop the general stylistic revision process.

The remaining language issues affect scientific meaning.

### R2-P2.2 — Scope of the screening guarantee

**Abstract, §§1, 4.2, 5.1 and 7.**

The phrase “finite-sample screening certificate” can imply statistical control of numerical integration error. Corollary 3 bounds differences between exact conditional expectations.

**Replacement**

> With objective coordinates fixed, we bound the change in expected gain per call caused by freezing competing designs’ feasibility probabilities.

Similarly, replace §4.2's assertion that every rigorous correlation screen must account jointly for loading magnitude and threshold distance with the narrower conclusion actually established.

> Under the two-witness exclusive score, a fixed positive cutoff on latent correlation alone cannot uniformly control regret.

In §3.2, present the strict-antichain display restriction explicitly as the planner's assumed institutional requirement.

### R2-P2.3 — Study 1 execution and tie-breaking

**§6.2 lines 641 and 695, EC C.2 line 1401.**

The pinned implementation supports three small factual corrections.

- Replace “191 adaptive calls” with “191 post-initialization calls.” Nine were scheduled random audits.
- Distinguish the priced two-call horizon from the single simulation actually executed before replanning.
- State that pre-state repricing uses the stored witness when available. Direct maximization resolves ties by predecessor order, while the hull implementation selects the higher slope at an exact breakpoint.

I found no evidence that tie-breaking altered the reported numerical results.

### R2-P2.4 — Study 2 negative means

**§6.3 line 767.**

The sentence stating that all sample means are negative at the two microgrid budgets needs to name the utility.

**Replacement**

> Under single-charge coverage, all six sample means are negative at both budgets. Under exclusive scoring, two exceed zero at 500 calls.

EC Table D.5 reports positive exclusive means of $0.000484$ for SHetKG and $0.001437$ for MORBO-c.

### R2-P2.5 — Binary64 precision boundary

**EC B.2 line 1345.**

The claim that $\beta\leq10^{-16}$ causes $1-\beta$ to round to one is incorrect.

Under binary64 round-to-nearest, ties-to-even, the exact cutoff is

$$
0<\beta\leq 2^{-54}
\approx 5.5511\times10^{-17}.
$$

In particular,

$$
1-10^{-16}=0.9999999999999999
$$

in binary64.

The benchmark $\beta=0.25$ remains unaffected.

---

# 5. Associate Editor — Final decision

**Minor Revision, unanimous.**

The strengthened characterization substantially improves the theoretical case for publication. The central results now form a coherent argument connecting the target-level loss convention, endogenous reporting eligibility, coupled learning, and exact optimization.

I would request a final, bounded correction round addressing the six grouped findings above. The most important remaining work concerns the precise interpretation of the locked reimbursement calculation.

I would **not** request another comprehensive rewrite, additional closed-loop experiments, a different research direction, or expansion of the theoretical program.

The independent checks passed twice. They cover the pinned numerical summaries, stored scramble averages, reconstructed scaling inputs and independent mathematical examples. I did not regenerate the complete simulation trajectories, rerun the 87.4 million coupled solves per objective, rebuild Lean, or reproduce the authors’ separate 2,988-hull-call stress fixture. The rendered figures were unavailable in the text-only attachment.

The convergence flag below refers to publication readiness of the current manuscript. The requested re-evaluation is complete.

YAML

`P0_count: 0
P1_count: 1
P2_count: 5
new_direction_proposed: false
disagreement_status: none
goal_achieved: false
verdict: minor_revision`

OR_R2_Decision.mdOR_R2_Independent_Checks.py

ChatGPT 可能会出错。请核查重要信息。
