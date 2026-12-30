paper_full_textonly(9).txt文档MERGE_CERTIFICATE_B1000.json代码main(2).pdfPDF

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 37bec25a3a0231e5caa2fd03f5334d33152fc7d8 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/37bec25a3a0231e5caa2fd03f5334d33152fc7d8]

You are serving as a hostile Tier-S **Operations Research** (Area of Review: *Simulation*) Senior Referee & Soundness Auditor conducting a **Round-3 Pre-Submission Kill-Argument & Empirical Soundness Gate** on the expanded four-budget ($N \in \{300, 500, 800, 1{,}000\}$) submission.

Attached are three files for independent verification:
1. `paper_full_textonly.txt` — Complete flattened LaTeX source of the Main Manuscript (`main.tex` + all `\input` sections/tables and inline bibliography) and the Electronic Companion (`electronic_companion.tex` + all `\input` appendices/tables).
2. `MERGE_CERTIFICATE_B1000.json` — Raw cluster merge & zero-drift verification ledger covering all 3,700 saved Study 2 reports across $N \in \{300, 500, 800, 1{,}000\}$ (including exact drift checks on all 364 previously published $\{300, 500, 800\}$ cells and all 1,820 stored `u_beta` records).
3. `main.pdf` — Compiled 42-page Main Manuscript PDF (for inspecting Figures 1–5 and rendered tables/layout if needed).

### Scope of This Round-3 Audit
The manuscript now adds a fourth evaluation budget $N = 1{,}000$ across **all** empirical studies (Study 1 full-menu conditional acquisition intervention & single-site coupled loss, Study 2 four-stratum dual-utility contrast audit, Study 3 fixed-archive terminal selectors, and prequential tail-calibration diagnostics) while preserving the theoretical/algorithmic core (Theorems 1–2, Corollaries/Propositions 1–2, Lean 4 mechanization).

Please execute a strict, zero-mercy soundness and adversarial audit covering:

1. **The Single Strongest 200-Word Rejection Paragraph (Hostile Kill-Argument)**:
   Write the sharpest ~200-word rejection argument that a senior *Operations Research* Referee #2 or Area Editor could construct specifically targeting this expanded four-budget manuscript (e.g., theoretical tautology/triviality, assumption loopholes, Study 1 negative-VoI `#6,926 -> #1` or coupled-regret `75.80%`/`96.08%` interpretation risks, Study 2 `4` deterministic `FH-HetKG-Unrep` boundary failures at $N=1{,}000$ on `ED-Staff-24`, zero-crossing stability, Study 3 runtime/wall-clock framing, or scope overclaiming). Then explicitly evaluate whether each attack is **fatal (`P0`)**, **addressable by surgical clarification (`P1`/`P2`)**, or **already neutralized by the manuscript's evidence**.

2. **Cross-Budget Soundness & Internal Consistency Audit ($N \in \{300, 500, 800, 1{,}000\}$)**:
   Use programmatic checks if helpful on `paper_full_textonly.txt` and `MERGE_CERTIFICATE_B1000.json` to verify:
   - Every headline claim in Abstract, Section 1, Section 6, Section 7, and EC.B/EC.D against the LaTeX tables and `MERGE_CERTIFICATE_B1000.json`;
   - Whether any previously resolved issue regressed or any new contradiction, scope leap, sign error, or rounding discrepancy entered with the $N=1{,}000$ expansion;
   - Whether the handling of the 4 `FH-HetKG-Unrep` failures at $N=1{,}000$ (`n=1` vs `n=5` cell denominator, paired contrasts, and narrative caveats) is completely honest and statistically sound;
   - Whether Study 1's $N=1{,}000$ claims (locked-neutral `280.10%` removal, reoptimized $W$ `157.49%`, `act 1308` negative legacy VoI `-46.51e-6` rank `#6,926 -> #1`, single-site `96.08%` / `75.80%` coupled loss) strictly respect the stated finite-archive, fixed-hyperparameter conditional-acquisition assumptions without overgeneralizing.

3. **Theory, Proof, Citation & Blind-Review Hygiene Check**:
   - Verify whether any theoretical statement, proof step, Lean 4 scope claim, or citation attribution has an unclosed gap or overclaim;
   - Verify zero blind-review leaks, zero unpublished precursor references, and zero internal engineering/code-diary artifacts.

### Required Closing Convergence Block
End your report with this exact structured summary:
- `P0` (blocking flaws requiring revision before submission — list each with exact section/table anchor or state `NONE`):
- `P1` (important non-blocking improvements — list each or state `NONE`):
- `P2` (minor polish — list each or state `NONE`):
- `new_direction_proposed`: `yes` or `no`
- `disagreement_status`: `aligned`, `minor`, or `ping_pong`
- `goal_achieved`: `yes` or `no`
- `verdict`: one of `ready_to_submit` | `minor_revision` | `major_revision` | `strategic_fork`

Please write your entire report in crisp English.

# Round-3 Independent Referee & Soundness Ruling

**Journal:** *Operations Research* — Simulation
**Submission:** *Risk-Penalized Pareto Recommendations in Simulation Optimization*
**Revision:** 37bec25a3a0231e5caa2fd03f5334d33152fc7d8

## Executive decision

**MINOR REVISION — HOLD SUBMISSION UNTIL TWO LOCAL P0 CORRECTIONS ARE MADE.**

The theoretical and algorithmic core survives the hostile audit. The fourth budget materially strengthens the empirical illustrations. I found no fatal mathematical defect, numerical fabrication indicator, or reason to initiate another closed-loop simulation campaign.

However, the expanded Study 1 introduces two genuine submission blockers under your definition of P0. Both are repairable with existing results.

| Classification | Count | Assessment |
| --- | --- | --- |
| P0 | **2** | Empirical interpretation and incomplete algorithmic specification |
| P1 | **7** | Important statistical, attribution and reproducibility improvements |
| P2 | Several | Local mathematical and editorial corrections |
| Fundamental theoretical failures | **0** | Core results survive |
| Additional closed-loop experiments required | **0** | Existing evidence supports the appropriately scoped contribution |

### Complete audit deliverables

- OR_37bec25_Round3_Ruling.md — Full referee report, mathematical audit, numerical reconciliation, exact remedies and convergence ruling.
- OR_37bec25_Round3_Checks.py — Independent executable checks covering the supplied tables, merge certificate, historical numerical summaries and additional exact-oracle stress tests.

**Important verification limitation.** The manuscript at the [specified GitHub revision](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/37bec25a3a0231e5caa2fd03f5334d33152fc7d8) still contains the earlier 2,899-report analysis. I treated your attached four-budget manuscript as authoritative. The supplied JSON is an aggregate merge certificate, rather than a report-level ledger. Consequently, I could independently reproduce the historical results and establish internal consistency of the expanded tables, but could not independently regenerate every new acquisition estimate, failure diagnosis or paired test.

---

# 1. The strongest hostile rejection argument

> I would reject because the paper’s strongest empirical claim changes the question its theorem answers. The discontinuity example fixes two rectangles, puts one incumbent exactly at the cutoff and weakly perturbs its feasibility. The headline microgrid action opens a new site, moves competitors’ objective estimates and probabilities, and wins a search over 7,264 noisy gain estimates. A negative estimate in that experiment cannot identify the theorem’s mechanism. Even the advertised upper confidence limit concerns a difference from a second action. With the legacy reports locked, the purportedly rescued action still loses that comparison. The 280% figure concerns a different pair entirely. Two checkpoints sharing a seed, the first chosen for extreme loss, supply little evidence about how often any of this matters. The four-budget audit shows that a penalty designed to charge more failed area lowers scores, while leaving every reported production rejection unchanged. One development ablation retains only one of five runs. Evaluating a selector on the very objective it maximizes guarantees weak improvement, and counting dominated selections cannot establish their incremental value. Without a defensible separation of accounting, decision reversal and policy performance, the extra budget adds numerical detail while leaving the operational case for changing simulation practice unresolved.

### Adjudication

| Hostile attack | Ruling |
| --- | --- |
| Exclusive-area pathology is tautological | **Partially neutralized.** The identity is elementary. The continuity characterization, coupled-learning construction and all-deletions algorithms carry the substantive contribution. |
| Exclusive-area comparator is a straw man | **P1.** Internal experimental provenance is established. External adoption remains unestablished. |
| Familiar Lovász extension or classical HSSP eliminates novelty | **Neutralized.** The restricted optimization problem and simultaneous reoptimized deletions remain distinct. |
| Study 1 directly demonstrates Corollary 1 | **P0-A.** The empirical experiment does not isolate the theorem’s mechanism. |
| Study 1 is completely reconstructible | **P0-B.** EC C.2 omits the new eight-call horizon. |
| Removal exceeding 100% is mathematically impossible | **Neutralized.** Signed overshoot is correctly defined. |
| Held-out losses establish deployed-policy regret | **P1.** Conditional numerical comparisons require sharper interpretation. |
| Four failed runs invalidate the primary comparison | **Neutralized for primary inference. P1 for disclosure.** |
| Zero Holm changes destroy the paper | **Neutralized.** The empirical contribution concerns level distortion and decision sensitivity. |
| Dominated-site counts establish incremental value | **P1.** An additional attribution bound is available immediately. |
| Runtime comparison dishonestly credits CHT | **Neutralized.** The revised implementation-level attribution is honest. |

---

# 2. Cross-budget empirical audit

## 2.1 Inventory and zero-drift reconciliation

The inventory balances exactly.

| Stratum | Historical cells | Current cells | Historical reports | Added | Current reports |
| --- | --- | --- | --- | --- | --- |
| Operational production | 72 | 94 | 1,440 | 440 | 1,880 |
| Development | 226 | 266 | 1,129 | 196 | 1,325 |
| Mechanism | 66 | 99 | 330 | 165 | 495 |
| **Total** | **364** | **459** | **2,899** | **801** | **3,700** |

Further reconciliations pass.

- $3,700+5,120+5=8,825$.
- $960+920+1,325+495=3,700$.
- $391+246+388+82=1,107$.
- $3,700-1,107=2,593$.
- $1,325+495=1,820$.

The certificate reports zero archived drift and zero maximum stored-score discrepancies. Those declarations are internally consistent.

**P1-F.** The certificate does not contain the underlying 364 cell comparisons or 1,820 individual stored-score checks. Match the final anonymous reproducibility archive to the expanded manuscript and include the actual four-budget loader, comparison summaries, failure statuses and acquisition arrays.

The existing supplementary reproducibility statement should describe exactly what readers receive.

## 2.2 Study 1 — The decisive audit

### Numerical reconciliation

All displayed gains and contrasts survive joint rounding-feasibility testing.

| Quantity | $N=800$ | $N=1,000$ |
| --- | --- | --- |
| Evaluations completed | 227 | 277 |
| Paid designs | 212 | 250 |
| Eligible designs | 25 | 66 |
| Actions | 5,337 | 7,264 |
| Draw-level solves per objective | 87,441,408 | 119,013,376 |
| Legacy contrast | +378.28 | +22.71 |
| Locked-neutral contrast | −59.84 | −40.90 |
| Reoptimized neutral contrast | −64.59 | −12.92 |
| Reoptimized $W$ contrast | −64.65 | −13.05 |

Contrasts are in normalized area per call multiplied by $10^6$.

I reproduced the complete historical Table 3A from the pinned scramble summaries, including the Student endpoints and Fieller percentages.

For the new Panels B–C, a joint linear feasibility calculation confirms that the displayed gains, contrasts, baseline shifts and percentages can all arise from a common set of unrounded values.

**There is no identified rounding contradiction.**

### The 280.10% and 157.49% figures

These pass.

At $N=1,000$,

$$
\Delta_{\mathrm{lock}}-\Delta_{L_2}
=-40.90-22.71=-63.61.
$$

The baseline decomposition also balances.

$$
628.14-691.75=-63.61.
$$

The removal statistic

$$
100\left(1-\frac{\Delta_R}{\Delta_{L_2}}\right)
$$

legitimately exceeds 100% when the contrast reverses.

However, reoptimization from locked neutral to sharp coverage offsets approximately $27.85/63.61=43.8\%$ of the locked movement.

The earlier 98.91% pricing-path result remains specific to the 800-call checkpoint.

### P0-A — The negative-VoI claim overreaches

**Anchors:** Abstract, §1 contribution 4, §6.2 final paragraph, Table 3C, Figure 3(d), §7.

The most scientifically dangerous sentence is the characterization of Panel C as a direct realization of Corollary 1.

Corollary 1(ii) requires a particular fixed-geometry threshold experiment. Action 1308 opens a new design in a 250-site paid archive, simultaneously updating incumbents, objective coordinates, feasibility probabilities and eligibility.

The experiments share a negative acquisition phenomenon. They do not establish an identical causal mechanism.

There is a second problem.

| Criterion | Gain of 1308 | Gain of 983 | Difference |
| --- | --- | --- | --- |
| Legacy $L_2$ | −46.51 | +39.30 | −85.81 |
| Locked neutral | +55.00 | +77.77 | −22.77 |
| Reoptimized neutral | +96.18 | +74.17 | +22.01 |
| Reoptimized $W$ | +97.81 | +73.05 | +24.77 |

The reported upper confidence endpoint of −85.71 concerns **the difference between actions**. It does not independently certify the standalone expected gain of −46.51.

Furthermore, locked repricing alone leaves action 1308 below action 983. Reoptimization is essential to the eventual ordering reversal.

**Required replacement in §6.2:**

> At the 277-call checkpoint, action 1308 had an estimated coupled legacy gain of −46.51 and sharp-coverage gain of +97.81 in units of $10^{-6}$ per call. Its estimated rank changed from 6,926 to 1. Locked neutral repricing raised its estimated gain to +55.00, still 22.77 below action 983. Reoptimization under the neutral and sharp criteria reversed that comparison. This finite-state calculation illustrates negative estimated legacy acquisition under joint updating. It does not isolate the fixed-geometry weak-signal mechanism of Corollary 1.

This preserves the empirical result while removing the unsupported identification claim.

### P0-B — EC C.2 is incomplete

EC C.2 still specifies

$$
b\in\{1,2,4\}.
$$

The expanded experiment requires

$$
b\in\{1,2,4,8\}.
$$

The discrepancy excludes 1,816 actions, including the new policy comparator.

The pre-state coefficients in equation (6.3) must also be specified for every panel.

| Panel | Batch pair | Pre-state coefficient |
| --- | --- | --- |
| A | $(1,2)$ | $-1/2$ |
| B | $(2,8)$ | $-3/8$ |
| C | $(1,8)$ | $-7/8$ |

This is a genuine specification regression introduced during expansion. Correcting it requires no new experiment.

### P1-A — Held-out coupled loss

The cited 96.08%, 75.80% and 76.19% are plausible conditional estimates. Their denominators and selected actions require explicit reporting.

The full-sample sharp gains imply

$$
1-\frac{23.62}{97.81}=75.8511\%.
$$

This is compatible with the separately estimated 75.80% held-out loss.

I independently reproduced the earlier sharp held-out loss of 2.4469% and its Fieller lower endpoint of 2.3801%.

Four repairs are important.

1. Restore the distinction between the priced replication horizon and executing one call before replanning.
2. Provide the selected-action IDs and held-out numerator and denominator under each objective.
3. Describe full-menu ranks as point estimates. Pointwise intervals do not certify simultaneous winner identification.
4. Remove the assertion of distinct post-initialization trajectories unless supported by the actual traces. The pinned optimizer allows a shared trajectory prefix.

The 800 and 1,000 checkpoints provide two conditional illustrations with shared initialization. They do not constitute independent trajectory replication.

---

## 2.3 Study 2 — Strong numerical consistency

I independently checked all 94 production cells, all 36 corresponding main-text rows, all 40 production contrast rows and their displayed significance classifications.

| Budget | ED positives | Microgrid positives | Combined prevalence | Positive-to-negative crossings |
| --- | --- | --- | --- | --- |
| 300 | 43/120 | 52/120 | 39.58% | 1 |
| 500 | 43/120 | 55/120 | 40.83% | 3 |
| 800 | 55/120 | 41/120 | 40.00% | 4 |
| 1,000 | 53/120 | 49/120 | 42.50% | 5 |
| **Total** | **194/480** | **197/480** | **40.73%** | **13/48** |

The headline counts pass.

- Primary positive reports — **391/960**.
- Production ablations — **246/920**.
- Production mean-direction reversals — **5/40**.
- Changed sample-mean leaders — **3/8**.
- Holm rejections under either utility — **12/40**, involving exactly the same comparisons.
- Production significance-classification changes — **0**.

At $N=1,000$, all six primary microgrid coverage means are negative. Five cross from positive exclusive means, with hetGP-cParEGO already negative.

### P1-B — Four ED ablation failures

The merge certificate establishes the following pattern.

| Budget | Development arm | Completed | Missing seeds |
| --- | --- | --- | --- |
| 800 | FH-HetKG-Unrep | 4/5 | 100 |
| 1,000 | FH-HetKG-Unrep | **1/5** | 100, 102, 103, 104 |

Only seed 101 survives in the new cell.

The incomplete arm lies outside the five planned external comparisons in the pinned scoring implementation. The complete production SHetKG-Unrep arm is distinct.

**No contamination of the primary inference was identified.**

Nevertheless, the manuscript currently names neither the affected arm nor its effective denominators. Include both explicitly. Avoid claiming a deterministic numerical failure mechanism beyond what the failure logs establish.

A useful sensitivity calculation is available without imputation. Assigning every missing shared-failure indicator its respective lower or upper extreme gives an overall hypothetical prevalence range

$$
\left[\frac{1107}{3705},\frac{1112}{3705}\right]
=[29.88\%,30.01\%].
$$

The aggregate result is insensitive to these five missing outcomes. The individual $1/5$ ablation cell remains scientifically uninterpretable as a stable performance estimate.

### P1-C — Zero-crossing stability

Equation (6.4) is correct.

The reported ED BoTorch opposite-sign intervals are mutually compatible with the displayed scores. The historical three intervals reproduce from the pinned summaries.

An important qualification follows immediately.

$$
0.2354>0.2216.
$$

Consequently, **no common fixed risk tolerance produces the ED BoTorch reversal across all four budgets.**

The 1,000-call result is valuable precisely because it demonstrates that the exclusive-versus-coverage distortion persists even when the sign crossing disappears.

Delete the causal explanation attributing increased prevalence to denser archives and larger portfolios. The observed prevalence series is nonmonotonic, and the required mediation evidence is absent.

The statistical interpretation concerning Holm adjustment is otherwise sound.

---

## 2.4 Study 3 — Valid results with one remaining attribution problem

All 13 main-text snapshots agree with EC Table D.2. The complete selector counts reproduce.

| Outcome | $N=800$ | $N=1,000$ | Combined |
| --- | --- | --- | --- |
| $W$ strictly improves on Mean-Pareto | 13/15 | 13/15 | 26/30 |
| $W$ strictly improves on $L_2$ | 12/15 | 12/15 | 24/30 |
| Larger report than Mean-Pareto | 12/15 | 12/15 | 24/30 |
| Dominated selections under $W$ | 40 | 47 | 87 |
| Strictly safer dominated selections | 36 | 36 | 72 |

The ED initial example remains persuasive because the portfolio shrinks while its coverage improves.

The historical microgrid dominated-design upper bound also reproduces.

$$
7.0057861\times10^{-9}
$$

corresponds to 0.00025657% of the total improvement.

### P1-D — A new upper bound for Het-RZDT2

At $N=1,000,f=0.75$, the legacy portfolio contains 33 nondominated designs.

It therefore provides a feasible witness for the unrestricted nondominated optimum.

$$
\begin{aligned}
0\le W^*-W_{\mathrm{ND}}
&\le 0.312103057-0.311692834\\
&=0.000410223.
\end{aligned}
$$

The total improvement relative to Mean-Pareto is

$$
0.312103057-0.307940407=0.004162650.
$$

Consequently,

$$
\boxed{
\frac{W^*-W_{\mathrm{ND}}}
{W^*-W(S_{\mathrm{MP}})}
\le 9.855\%
}
$$

At least **90.145%** of the improvement is attainable using nondominated designs alone.

The eight safer dominated selections establish actual retention. Their incremental necessity remains unresolved.

Insert this bound immediately after equation (6.5), or report the exact nondominated-restricted optimum from that archived state.

### Runtime claims

**PASS.**

I reproduced the pinned verifier’s:

- Zero hull calls on all twelve scaling inputs.
- 2,988 exercised hull evaluations.
- 4,112 dense-chain deletion checks.
- Exact agreement with the direct reference.

The reported workstation speedup is arithmetically correct.

$$
458.5100/16.1240=28.4365.
$$

The 813 ms coverage solve at $m=584$ is appropriately distinguished from complete menu integration. No remaining material runtime overclaim was identified.

---

## 2.5 Prequential diagnostics

**PASS, subject to the stated diagnostic boundaries.**

The six trajectory rows reconcile.

- 5,202 tail fits.
- 5,196 scored predictions.
- Six terminal fits without subsequent predictions.
- Zero reported nonconvergences.

All six displayed log-loss differences and mixture identities agree within rounding.

The telescoping likelihood proof is valid. The manuscript correctly distinguishes predictive exceedance log-loss from calibration of design-level posterior feasibility probabilities.

---

# 3. Theory, algorithms, citations and blind-review hygiene

## 3.1 Mathematical ruling

| Result | Verdict |
| --- | --- |
| Proposition 1 | Sound |
| Corollary 1 | Sound under its stated fixed-geometry experiment |
| Proposition 2 | Sound |
| Corollary 2 | Sound |
| Theorem 1(i) | Continuity characterization sound, half-jump qualifier needed |
| Theorem 1(ii)–(iii) | Sound |
| Corollary 3 | Sound |
| Theorem 2(i) | Sound |
| Theorem 2(ii) | Sound |
| Theorem 2(iii) | Sound |
| Main Algorithm 1 | Sound |
| EC Algorithm C.1 | Sound, minor boundary wording |
| EC C.2 | Incomplete for the expanded experiment |
| EC prequential proof | Sound |

### P1-G — The half-jump quantifier

Theorem 1(i)'s universal continuity characterization survives.

The necessity construction correctly handles schedules containing earlier increases before a later decrease. Fixing the near-coincident geometry before choosing $p_*$ sufficiently close to one is the crucial argument.

The final weak-signal sentence should explicitly import the symmetric Gaussian probit transition from EC A.3.

For example, take

$$
P'_k=
\begin{cases}
c-(1-\theta)\epsilon,&\text{with probability }\theta,\\
c+\theta\epsilon,&\text{with probability }1-\theta.
\end{cases}
$$

This preserves the mean and converges to $c$, yet the limiting expected change is

$$
-\theta J_k.
$$

The factor $1/2$ requires the corresponding limiting crossing probability.

Also qualify §4.2’s common-motion cancellation statement. Cancellation requires

$$
|\ell_j-\ell_i|<|\ell_j|.
$$

Opposite equal loadings double the switching variation.

These are local theorem-scope corrections.

## 3.2 Independent algorithmic stress tests

The outside-pass proof survives the difficult cases involving ties, zero weights and geometrically noninsertable omitted sites.

The essential distinction is that the empty leaf must straddle the omitted **sorted index**. Geometric insertability into that leaf is unnecessary.

The forward-backward CHT boundaries are also correct.

$$
M(0,b)=B(0,b),\qquad
M(a,m+1)=F(a,m+1),\qquad
M(0,m+1)=0.
$$

Independent numerical checks produced the following results.

| Verification | Result |
| --- | --- |
| Historical exhaustive archives | 2,187 passed |
| Historical legal reports | 73,629 passed |
| Historical deletion checks | 13,122 passed |
| Additional independent dyadic archives | 1,201 passed |
| Additional $W/L_2$ deletions | 10,806 passed |
| Floating-point pair queries | 871 passed within tolerance |
| Exact binary64 pair matches | 482 |
| One-ULP differences | 335 |
| Two-ULP differences | 54 |

**One useful new finding:** three additional archives exhibited tied legacy optima with different locked-neutral scores.

For example, at $\beta=1/4$, the pair

$$
(0,1/2),\quad (1/2,0),\qquad p_1=p_2=0.75
$$

ties the singleton $(0,0)$ with $p_3=0.796875$ at legacy value $3/16$.

Their neutral values are respectively $0$ and $3/16$.

Thus deterministic witness selection is necessary for locked repricing. Complete the terminal-edge tie rule in EC C.2. I found no evidence that this particular tie occurred in the empirical archives.

## 3.3 Lean 4 verification

**Scope passes.**

The pinned 634-line Lean source contains the four declared finite results. The EC generally describes their limitations accurately.

The continuous limits, general monotonicity characterization, complete all-deletions correctness and production implementation remain supported by mathematical proofs and numerical tests.

I inspected the Lean source without conducting a fresh Lean compiler build. I also did not rebuild the complete C99 test suite.

## 3.4 Novelty and citation attribution

The strongest prior-art attack does not defeat the paper.

- The random-threshold Lovász representation is classical. [theory.stanford.edu](https://theory.stanford.edu/~jvondrak/data/submod-symmetry-SICOMP.pdf?utm_source=chatgpt.com#page=1)
- Bringmann et al. already employ the convex hull trick for planar hypervolume subset selection. Kuhn et al. develop the cardinality-constrained Monge-path DP. [people.mpi-inf.mpg.de](https://people.mpi-inf.mpg.de/~kbringma/paper/2014GECCO.pdf?utm_source=chatgpt.com#page=2)
- Daulton et al. establish hypervolume knowledge-gradient lookahead. [proceedings.mlr.press](https://proceedings.mlr.press/v202/daulton23a.html?utm_source=chatgpt.com)
- The anchored-box hardness result concerns cardinality-constrained three-dimensional selection. It does not establish hardness of the manuscript's restricted antichain problem. [drops.dagstuhl.de](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SoCG.2017.22?utm_source=chatgpt.com)

The defensible novelty rests on the combination of universal first-discount necessity, compulsory-requalification discontinuity, nonuniform coupled-learning impossibility and exact simultaneous reoptimized deletions under the planar display constraint.

**P1-E.** Narrow §2.1’s claims about what existing MOSO formulations “almost universally” assume. The reviewed literature supports a comparison against specified formulations. It does not establish industry-wide or literature-wide adoption of the exclusive penalty.

## 3.5 Blind-review and editorial hygiene

| Check | Finding |
| --- | --- |
| Main manuscript authorship | Anonymous |
| EC source authorship | Anonymous |
| Main PDF author metadata | Empty |
| Embedded PDF files | None |
| Unresolved citation keys | None |
| Unresolved source cross-references | None identified |
| Unresolved PDF ?? references | None |
| Identifying repository paths | None identified |
| Unpublished internal precursor citations | None identified |
| Figures 1–5 | No material rendering conflict |
| Main Tables 1–5 | No material rendering conflict |

There is one external preprint citation for Bringmann, Cabello and Emmerich. A published SoCG 2017 version exists and should replace it. [drops.dagstuhl.de](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.SoCG.2017.22?utm_source=chatgpt.com)

I cannot certify zero engineering residue. Remove phrases such as “touching held-out confirmation seeds,” “cluster verification,” and “frozen legacy reference routine” where a precise methodological description is available.

The compiled EC PDF and the final anonymous supplementary archive were unavailable for metadata inspection.

---

# 4. Final Area Editor ruling

The four-budget expansion improves the manuscript’s empirical credibility, particularly through three findings.

1. The matched 1,000-call checkpoint reproduces a conditional acquisition reversal under a materially different archive size.
2. The final ED BoTorch result establishes substantial score distortion while qualifying the generality of sign reversal.
3. The sharp-coverage local acquisition loss highlights a coupled-learning problem that persists after repairing overlap pricing.

The fourth budget also creates a temptation to claim more than the experiment identifies. That is the principal remaining editorial danger.

**My recommendation is to retain the mathematical architecture, retain all four budgets, retain the existing figures and tables, and make the targeted corrections.** Further theoretical expansion or a new simulation campaign would be disproportionate to the remaining defects.

The manuscript is close to submission clearance. I would withhold clearance for this exact version because of the two identified P0 issues.

## Required closing convergence block

- P0 (blocking flaws requiring revision before submission):
  - **P0-A — Abstract, §1 contribution 4, §6.2, Table 3C, Figure 3(d), §7.** Remove the unsupported identification of the negative legacy acquisition with Corollary 1, qualify estimated optimality, and distinguish locked repricing from reoptimization.
  - **P0-B — §6.2 equations (6.2)–(6.3), Table 3B–C, EC C.2.** Include the eight-call horizon and all three correct pre-state coefficients.
- P1 (important non-blocking improvements):
  - **P1-A.** Restore replanning, shared-trajectory and selection-uncertainty qualifications. Report held-out comparison inputs.
  - **P1-B.** Explicitly disclose the incomplete development arm and its 4/5 and 1/5 denominators.
  - **P1-C.** Remove the unsupported budget-prevalence mechanism and qualify zero-crossing stability.
  - **P1-D.** Report the Het-RZDT2 dominated-design incremental-value bound.
  - **P1-E.** Narrow field-wide comparator adoption and novelty claims.
  - **P1-F.** Align the anonymous reproducibility archive and numerical drift evidence with the four-budget submission.
  - **P1-G.** Qualify Theorem 1(i)'s half-jump statement and §4.2’s common-motion cancellation claim.
- P2 (minor polish): Clarify null-boundary conventions, zero-price cases, floating-point discrepancy terminology, forecast terminology, higher-dimensional computational scope, published anchored-box citation and residual workflow language.
- new_direction_proposed: no
- disagreement_status: minor
- goal_achieved: no
- verdict: minor_revision

OR_37bec25_Round3_Ruling.mdOR_37bec25_Round3_Checks.py

ChatGPT 可能会出错。请核查重要信息。
