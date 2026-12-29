05_plan_fidelity_and_integrity_audit(20261228-124754).md文档02_codex_audit_signoff(1).md文档01_prior_art_and_or_blueprint.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 16effff32a47365f683106cb39fc30ee4dac0285 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/16effff32a47365f683106cb39fc30ee4dac0285]

Round 17 Option 1 Structural & Constructive Operations Research Package — Code-Stage Sign-Off Review (reply strictly in English).

Repository: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization
Branch: codex/shetmoo-stage3-20261124 (synced to main)
Pushed HEAD: 16effff32a47365f683106cb39fc30ee4dac0285 (audited 7-file s_hetmoo_cov package commit 0332810615c1dd4586634b850cac94d632e0a750, combined SHA-256 digest 34e68a790a004d00b410a378e4b764267b4d003ec24b18b2f53b10d61eaa3ae2).

Following your Round 16 adjudication (RPR_HetKG_R16_Verdict.md), we enforced the Stage-A0 freeze (0/130 A1 runs, 0 blind 300..319 runs, 0 edits across all 22 physical protected directories, 0 unpublished Tan precursor artifacts) and the user formally ratified Option 1.

We have built, verified, and independently audited (`PASS P0 = 0`, 36/36 `pytest -W error` on BOTH default PATH and native Lean Clang, `Lean 4.37.1` exit 0 with `[propext, Quot.sound]` only) the complete `s_hetmoo_2026/s_hetmoo_cov/` package plus three zero-simulation offline empirical studies (all raw verification JSONs/CSVs committed at `s_hetmoo_2026/s_hetmoo_cov/verification/`):
1. Lean 4.37.1 kernel-checked proofs (`StructuralOR.lean`, 634 lines, zero `sorry`) for Propositions 1, Corollary 1, Proposition 3 (finite-grid Lipschitz & martingale nonnegative VoI at beta=0.25), and Proposition 4 (abstention/optional-max pair-forbidding & `Highest` pivot decomposition), plus full numerical checks across 729 utility assignments, Proposition 2 fixed & vanishing-correlation curves (`98.74%` / `87.40%`), 1,000 martingale trials, 2,187 exhaustive archives (73,629 reports, 13,122 deletions), 871 pair queries, and solver scaling up to `m=600` (`L_2`) / `m=400` (`W`).
2. Study 1 (Microgrid-BESS-24 `frac=0.25`, 16 fresh scrambles x 1,024 draws, all raw scramble vectors saved verbatim): pairwise attribution removes `117.09%` (`95% Fieller LCB 117.01%`) under `sharp_w` and `117.07%` (`LCB 117.00%`) under `neutral_l2`, reversing `226` vs `1755`; exact pair-forbidding `V - max(d_226, d_211)` accounts for `53.61%` of `226`'s gain (`105.77%` of `Delta_old`). Crucially, answering your Round 16 §3 requirement, we remaximized over ALL 5,337 actions x 16 scrambles x 1,024 draws via 128 Slurm shards: under BOTH `sharp_w` and `neutral_l2`, legacy `#1` (`action 678`, `site 226 b=1`) drops to `#97/5,337`, while `s.chosen` (`action 5266`, `site 1755 b=2`) becomes global `#1/5,337` with `0.00%` full-menu residual (`Fieller 95% LCB 0.00%`, `stable=True`, zero cluster displacement), and the clean non-arbitrage coupled-learning effect isolates as a `2.45%` (`LCB 2.38%`) held-out loss of single-site (`b=1`, `#14/5,337`) vs coupled (`b=2`, `#1/5,337`).
3. Study 2 (Dual-Utility `U_excl` vs `U_cov` audit across all 2,899 saved reports, zero operational resimulation; `1,459/1,459` stored `u_beta` matched with `max_err = 0.0` on HPC / `<= 6.67e-15` on Windows; explicitly disclosing 5,120 missing synthetic production recommendations and 1 missing dev ablation): on `ED-Staff-24` (`n=20` production seeds `200..219`), `BoTorch-qLogNEHVI` earns `+0.1385` to `+0.1991` (max `+0.8658`) phantom arbitrage across `50%–60%` of runs and flips from positive under `U_excl` to NEGATIVE at all 3 budgets under `U_cov`; `SAASBO-cMOO` at `ED B=300` drops `+0.1409 -> +0.0010` (`99.3%` arbitrage); 14/115 baseline contrasts flip sign (`0` Holm flips); and `SHetKG` itself has arbitrage on `MG B=800` (`+0.00129 -> -0.00335`).
4. Study 3 (Identical-archive terminal selectors across all 15 frozen `B=800 s=100` snapshots): exact `W` achieves `3.74x` (`MG frac=0.75`) and `2.16x` (`MG frac=0.95`) higher sharp coverage than `mean_pareto` while retaining 36 strictly safer dominated sites across 15 snapshots (vs 0 for `mean_pareto`), and at `MG frac=0.25` legacy `L_2` scores strictly worse on `W` (`0.001484`) than `mean_pareto` (`0.001509`) while exact `W` reaches `0.001531`.

Please audit the attached dossier, sign-off report, and prior-art blueprint against commit `16effff32a47365f683106cb39fc30ee4dac0285` (and `0332810615c1dd4586634b850cac94d632e0a750`) and adjudicate:
1. Whether the Code Stage is cleanly verified and ready for `code_stage_complete` sign-off to enter the Operations Research manuscript drafting loop (`paper-writing-relay`).
2. Any remaining mathematical, statistical, Lean-scope, or prior-art qualifications we must state verbatim in the manuscript/EC (or any blocking defect before `code_stage_complete`).
3. Your recommended narrative ordering for Section 6 (empirical validation) to maximize impact with Operations Research (Simulation area) referees.

# Round 17 verdict — Approve the transition to manuscript drafting

**I recommend code_stage_complete for the bounded Option 1 structural package and immediate transition to paper-writing-relay.**

I found **no blocking mathematical or implementation defect** in the audited package. The principal remaining issues concern the scope of the empirical conclusions, the precise boundaries of the Lean verification, and the positioning of the optimization results against existing literature.

There is one qualification to an unconditional sign-off. The original roadmap requires full-menu counterfactuals on all 15 frozen states. The completed package evaluates one full menu and compares terminal selectors on all 15 states. I accept the narrower scope as scientifically sufficient for the proposed structural paper, provided the reduction is formally recorded.

I recommend **zero additional optimization simulations, zero Stage A1 runs, and continued sealing of confirmation seeds 300–319**.

The detailed adjudication and independently executable checks are available here.

- R17_Code_Stage_Ruling.md — complete audit, manuscript-ready qualifications, a new analytical strengthening of Proposition 3, and Section 6 blueprint.
- R17_Offline_Audit.py — source-digest verification, independent Fieller inversion, empirical reconciliation, additional sensitivity calculations, and exact rational theorem fixtures.

---

## 1. Independent verification and sign-off

I inspected [commit 16effff](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/16effff32a47365f683106cb39fc30ee4dac0285), the [audited code commit 0332810](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/0332810615c1dd4586634b850cac94d632e0a750), all three attachments, the seven source files, their relevant frozen dependencies, and the committed verification outputs.

| Verification item | Independent finding | Verdict |
| --- | --- | --- |
| Seven-file SHA-256 digest | Exact match to 34e68a79…61eaa3ae2 | **PASS** |
| Code commit versus HEAD | Only the final dossier was added | **PASS** |
| Three attachments versus repository | Byte-for-byte identical | **PASS** |
| Protected-directory comparison | No tracked changes from 9595314 | **PASS** |
| Warning-strict Python tests, native GCC | 35 passed, Lean test skipped | **PASS** |
| Warning-strict Python fallback | 35 passed, Lean test skipped | **PASS** |
| Lean theorem statements | Inspected against the supplied kernel sign-off | **PASS, scoped** |
| Study 1 compact numerical evidence | Paired contrasts and Fieller endpoints reproduced | **PASS** |
| Study 2 | All 115 mean contrasts and Holm adjustments reconciled | **PASS** |
| Study 3 | Selector values, sizes and dominance counts reconciled | **PASS** |
| Original 15-state full-menu requirement | One of 15 completed | **Scope exception** |

Lean 4.37.1 was unavailable in my execution environment. Accordingly, the kernel execution result and native Lean Clang result rely on your independent sign-off. I independently exercised both GCC and Python execution paths.

The committed compact outputs also omit the original 128 shard payloads, complete posterior snapshots and seed-level outcome ledgers. I could independently reconstruct the reported aggregate arithmetic and preserved scramble contrasts. Your independent HPC reconciliation remains the evidence for the complete underlying arrays.

**The code-stage finding is P0 = 0 within the bounded scope.**

---

## 2. Study 1 establishes the central mechanism more convincingly than the dossier currently emphasizes

The Round 16 hypothesis has survived a meaningful falsification test.

### 2.1 The strongest result is the unchanged-utility pair prohibition

I independently reconstructed the following table from attribution_mg.json.

All values are normalized gain differences per simulation call, multiplied by $10^6$.

| Intervention | $g_{226,1}-g_{1755,2}$ |
| --- | --- |
| Original legacy $L_2$ | **+378.279** |
| Legacy $L_2$, prohibit joint inclusion of 226 and 211 | **−21.843** |
| Locked legacy reports, neutral repricing | −59.838 |
| Reoptimized neutral $L_2$ | −64.588 |
| Sharp all-cover $W$ | −64.649 |

The second row deserves substantially more prominence.

From the exact all-deletions identity,

$$
V_{\neg(i\land j)}=\max(d_i,d_j),
$$

the value attributable to the availability of the pair is

$$
P_{ij}=V-\max(d_i,d_j).
$$

Because 226 is an opening, it is absent from the pre-state and the alternative generated by opening 1755. Consequently, the pair-prohibited contrast is exactly

$$
\Delta_{\mathrm{forbid}}
=\Delta_{\mathrm{old}}-P_{226,211}.
$$

My reconstruction gives

$$
\boxed{
\Delta_{\mathrm{forbid}}
=-2.18431\times10^{-5}
}
$$

with a nominal one-sided 95% upper confidence bound of

$$
\boxed{-2.08980\times10^{-5}<0.}
$$

This is particularly persuasive because it reverses the named ranking **while preserving the original utility**.

The neutral-pricing experiments then establish the complementary explanation.

- Neutral $L_2$ removes 117.074% of the gap.
- Sharp $W$ removes 117.090%.
- Their near agreement isolates overlap pricing as the dominant mechanism for this comparison.

The original Round 16 requirement of demonstrating removal of more than 50% of the ranking gap has been exceeded decisively.

### 2.2 Three important qualifications to the full-menu claim

#### Qualification A — Zero residual is an action-agreement result

The [menu evaluation code](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_cov/offline_studies.py#L278-L331) selects action 5266 as the challenger using the first eight scrambles. That action is identical to the frozen chosen action.

Therefore, the eight held-out differences are algebraically zero. The zero Fieller lower bound follows automatically.

The estimated sharp-$W$ runner-up, action 5284, trails by only $7.97\times10^{-7}$, or approximately 0.187% of the best estimated gain.

**Use the following manuscript wording.**

> Under both revised objectives, the previously selected action ranked first among 5,337 evaluated site–horizon pairs and coincided with the independently selected first-half challenger. The resulting held-out loss was identically zero. These results establish agreement on the evaluated menu and numerical design without certifying exact optimality against the unknown Gaussian integrals.

#### Qualification B — The remaining 2.45% gap concerns the priced horizon

The single-site counterfactual selects site 1755 at $b=1$. Coupled valuation selects the same site at $b=2$.

The [frozen A11 implementation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py#L969-L991) executes one call and replans under either horizon.

There is consequently **zero disagreement about the next simulated site**.

Describe the 2.4469% result as a conditional valuation difference associated with the replication horizon. It supplies no evidence yet of a realized sequential performance improvement.

#### Qualification C — State selection was deliberate

The Microgrid state was selected after observing its contribution to the earlier veto. The fresh scrambles improve numerical independence from the original A0 computation, while the state itself remains selected.

The appropriate claim is a controlled, within-state counterfactual attribution. Generalization across simulation trajectories remains outside its empirical scope.

---

## 3. Study 2 is strong enough for the main paper, with a better headline

I recommend foregrounding an additional aggregate result I reconstructed from your production tables.

### 3.1 The nonpartisan finding

Restrict attention to the six planned methods, excluding ablations.

| Production sample | Saved reports | Reports with shared failed coverage | Prevalence |
| --- | --- | --- | --- |
| ED-Staff-24 | 360 | 141 | 39.17% |
| Microgrid-BESS-24 | 360 | 148 | 41.11% |
| **Combined** | **720** | **289** | **40.14%** |

The implemented positive-event criterion is $B_{\ge2}>10^{-12}$.

**Eight of 36 production method-by-problem-by-budget means change from positive to negative.**

This is a stronger opening than criticizing one published comparator. It establishes that the issue occurs across methods and across two operational environments.

The corresponding totals across the three archived datasets are

| Dataset | Reports | Positive shared failures |
| --- | --- | --- |
| Development | 1,129 | 328 |
| Production, including ablations | 1,440 | 486 |
| Mechanism panel | 330 | 61 |
| **Total** | **2,899** | **875** |

Retain the adverse SHetKG Microgrid examples prominently. They substantially improve the credibility of the analysis.

### 3.2 An additional sensitivity result concerning $\beta$

The triple ED sign reversal for BoTorch-qLogNEHVI is genuine at the frozen evaluation price. Its dependence on that price deserves disclosure.

For fixed saved reports, let $h$ denote mean successful area, $e$ mean exclusively failed area, and $b$ mean multiply covered failed area.

Then

$$
\overline U_{\mathrm{excl}}
=h-\frac{1-\beta}{\beta}e,
\qquad
\overline U_{\mathrm{cov}}
=h-\frac{1-\beta}{\beta}(e+b).
$$

Opposite signs occur precisely when

$$
\frac{e}{h+e}<\beta<
\frac{e+b}{h+e+b}.
$$

Using your committed production means, I obtain

| ED budget | Interval producing opposite mean signs |
| --- | --- |
| 300 | $(0.23544,\ 0.49634)$ |
| 500 | $(0.05325,\ 0.25424)$ |
| 800 | $(0.06590,\ 0.27310)$ |

The intersection is

$$
\boxed{0.23544<\beta<0.25424.}
$$

This is a new, post hoc sensitivity calculation holding all recommendations fixed. It requires zero simulation calls.

The manuscript should emphasize the shared-failure area and the magnitude of the objective discrepancy. The three sign reversals are a memorable illustration at the frozen $\beta=0.25$.

### 3.3 Statistical interpretation

The 14/115 contrast reversals and zero Holm-adjusted significance reversals reconcile correctly.

However,

- All four production contrast reversals occur on Microgrid.
- All 14 direction reversals are nonsignificant under both rewards.
- The same ten of 30 production comparisons reject under both rewards.
- With five development seeds, the minimum attainable two-sided exact signed-rank $p$-value is $2/2^5=0.0625$.

The last fact means that the absence of development significance changes is mathematically automatic at the 5% level.

**Recommended verbatim qualification**

> Fourteen of 115 paired sample-mean contrasts changed direction under repricing. None changed its Holm-adjusted rejection decision. These comparisons test separate signed-rank hypotheses under the two rewards and do not establish statistical equivalence or directly test a change in comparative performance.

Also disclose that the Holm families contain five comparisons within each dataset, problem, budget and utility.

The 1,459 stored-utility matches apply to development and mechanism records. Production has no corresponding stored u_beta field. Operational feasibility is determined from saved OOS estimates, which retain sampling uncertainty.

---

## 4. Study 3 contains an important hidden attribution problem

This is the principal empirical correction I would insist upon before manuscript drafting.

At Microgrid fraction 0.75, the committed selector results are

| Selector | Report size | $W$ | Dominated eligible sites |
| --- | --- | --- | --- |
| Parent mean-Pareto | 1 | 0.000996050 | 0 |
| Legacy $L_2$ | 7 | 0.003726630 | **0** |
| Exact $W$ | 8 | 0.003726637 | 2 |

The reported 3.74-fold improvement is correct.

But the legacy $L_2$ solution already attains almost exactly the same coverage with seven geometrically nondominated alternatives.

Let $W_{\mathrm{ND}}$ denote the optimal sharp coverage obtainable using only unpruned eligible nondominated alternatives. The legacy solution is a feasible witness, implying

$$
0\le W^*-W_{\mathrm{ND}}
\le W^*-W(S_{L_2}).
$$

Numerically,

$$
\boxed{
W^*-W_{\mathrm{ND}}
\le 7.00579\times10^{-9}.
}
$$

This represents at most **0.000257% of the total improvement over the parent selector**.

The [parent selector](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/16effff32a47365f683106cb39fc30ee4dac0285/s_hetmoo_2026/s_hetmoo_v2/voi_kg.py#L338-L388) also iteratively removes alternatives with exclusive HV below $10^{-4}$.

**The 3.74× result demonstrates that the parent reporting rule can discard valuable coverage. It cannot establish that admitting safer dominated designs caused the improvement.**

I recommend separating two effects in the EC:

$$
\underbrace{W_{\mathrm{ND}}-W(S_{\mathrm{parent}})}
_{\text{parent filtering loss}}
+
\underbrace{W^*-W_{\mathrm{ND}}}
_{\text{value of expanding the archive}}.
$$

This requires only the stored paid archives if you want that additional decomposition. It is optional for the bounded paper.

Two further qualifications are necessary.

- The 36 strictly safer selections are site–snapshot incidences across three trajectories. They need not represent 36 distinct or independent sites.
- The committed scaling JSON records repeats=1. Present the timing results as single measurements. The 32.7× speedup compares two implementations of the legacy $L_2$ problem.

---

## 5. Mathematical and prior-art adjudication

### 5.1 The most important prior-art qualification — $W$ is a lifted 3D hypervolume

For eligible designs, $q_i=(p_i-c)/\beta\ge0$. Consequently,

$$
\boxed{
W(S)=\operatorname{HV}_3
\left(
\{(x_i,y_i,1-q_i):i\in S\},
(1,1,1)
\right).
}
$$

This follows immediately by integrating the vertical sections of the three-dimensional anchored boxes.

The implication is substantial. Without a structural reporting restriction, including every eligible site maximizes $W$ by monotonicity.

**The computational novelty depends on requiring a strict antichain in the two original performance objectives.**

Your algorithm optimizes over arbitrary input archives while enforcing that projected reporting constraint and simultaneously computing every reoptimized deletion value.

That distinction should appear in the formal problem definition and introduction.

Classical two-dimensional HSSP addresses cardinality-constrained hypervolume selection, while general anchored-box selection is already NP-hard in three dimensions. Existing all-contributions algorithms also compute quantities different from reoptimized deletion values. [doi.org](https://doi.org/10.1145/2576768.2598276?utm_source=chatgpt.com)

Your contribution should be positioned precisely against these problems.

### 5.2 Sharpness and convexity have an established mathematical foundation

The marginal-only worst expectation of a fixed coverage function is closely related to its convex closure and Lovász extension. The common-uniform coupling supplies an explicit attaining distribution. [theory.stanford.edu](https://theory.stanford.edu/~shaddin/papers/submodular_survey.pdf?utm_source=chatgpt.com#page=4)

Credit that machinery explicitly.

The stronger contributions lie in the eligibility discontinuity, its acquisition consequences, the structural characterization of the remedy, and the projected-antichain all-deletions algorithms.

### 5.3 A new theorem that would materially strengthen Proposition 3

I recommend replacing the relatively immediate axiomatic uniqueness statement with a stronger characterization.

**First-discount theorem.** Let the local payoff equal one whenever any covering design succeeds, zero when uncovered, and $-\gamma_k$ when all $k$ covering designs fail. Suppose

$$
\gamma_1=\frac{c}{1-c},
\qquad
0\le\gamma_{k+1}\le\gamma_k.
$$

Under marginal-only robust evaluation and strict-antichain reporting with mandatory eligibility, the optimized value is continuous in the marginal probabilities for every finite geometry **if and only if**

$$
\boxed{\gamma_k=\gamma_1\quad\forall k\ge1.}
$$

The necessity argument is short. Let $k$ be the first strict discount. Construct $k$ incomparable points with common overlap $I>0$, assigning the first $k-1$ designs probability $p_*>c$. At the last design's eligibility threshold, the optimal value jumps by

$$
J_k=(\gamma_1-\gamma_k)(1-p_*)I>0.
$$

Every proper subset lacks the discounted multiplicity. Equal charges recover continuity through the existing positive-part coverage argument.

This converts the remedy into a characterization motivated by a desirable information property.

I included the proof and exact rational checks for $k=2,\ldots,8$ in the supplementary files. **This is a proposed analytical extension outside your current Lean certification.** It need not delay code-stage closure.

### 5.4 Exact Lean-scope wording

I recommend inserting the following paragraph into the EC verbatim.

> The Lean development verifies the scaled finite-cell partition identity, redundancy and half-jump arithmetic, finite weighted martingale and Lipschitz inequalities for positive-part coverage at $\beta=1/4$, and the optional pair-exclusion identity and pivot decomposition with equality for a highest-weight pivot. The Gaussian weak-signal limit, acquisition counterexamples, extension to optimized report families, complete inside–outside induction, complexity bounds, and correspondence with executable implementations are established separately.

For Proposition 3, explicitly require fixed objective geometry, fixed available archive, a downward-closed report family, abstention, and martingale updates of the marginal probabilities.

For Proposition 2, describe the impossibility as a nonuniform worst-case result within the specified frozen-other-sites rank experiment. It does not establish failure of every lookahead acquisition policy.

### 5.5 Bibliographic corrections

The prior-art blueprint needs several corrections before it can support a definitive novelty statement.

- Kuhn et al. (2016) includes **Miguel M. Duarte** in its author list. [pubmed.ncbi.nlm.nih.gov](https://pubmed.ncbi.nlm.nih.gov/26135717/?utm_source=chatgpt.com)
- MORBO appeared at **UAI 2022**, PMLR 180, pages 507–517. [proceedings.mlr.press](https://proceedings.mlr.press/v180/daulton22a.html?utm_source=chatgpt.com)
- SAASBO's authors are David Eriksson and Martin Jankowiak. [proceedings.mlr.press](https://proceedings.mlr.press/v161/eriksson21a?utm_source=chatgpt.com)
- Daulton et al.'s HVKG is a genuine one-step Bayesian decision-theoretic lookahead method. Distinguish your terminal reward and information model from its formulation. [proceedings.mlr.press](https://proceedings.mlr.press/v202/daulton23a.html?utm_source=chatgpt.com)

I would retire the phrase “verified novelty separation” until the literature review also covers lifted hypervolume, submodular convex closure, correlated reliability models, and replacement-path dynamic programming.

---

## 6. Recommended Section 6 ordering

**Choose option (b). Lead with the Microgrid mechanism.**

The empirical section should establish a coherent chain from the theoretical pathology through its practical prevalence to the constructive remedy.

| Section | Recommended title | Primary evidence |
| --- | --- | --- |
| 6.1 | Experimental Design and Frozen Evidence | Three estimands, sampling units, archive availability |
| 6.2 | How Redundancy Changes a Simulation Decision | MG pair prohibition, neutral repricing, 5,337-action remaximization |
| 6.3 | Redundant Failures in Operational Recommendations | 289/720 prevalence, eight mean sign changes, ED and MG examples |
| 6.4 | Optimizing the Recommendation on Identical Archives | Three-way selector comparison, report sizes, dominated-site analysis |
| 6.5 | Computational Performance and Decision Implications | Exactness, scaling, practical reporting guidance |

### Recommended main-text exhibits

**Figure 2.** Microgrid geometry and the ranking reversal. Show the nearly overlapping rectangles and the five signed contrasts, including the pair-prohibition intervention.

**Figure 3.** Paired legacy-versus-coverage utility means for all 36 planned operational method–budget cells. Include the identity line and zero axes. Highlight both BoTorch ED and SHetKG Microgrid.

**Table 2.** The three selectors on identical archives, including portfolio size, coverage value, safer dominated selections and computational time.

The prequential crossing model belongs in the supporting experimental design or EC. Its log-loss guarantee is relevant to the conditional probabilities used in the analysis. Making it a fifth headline contribution would dilute the structural narrative.

### Recommended paper title

**The Value of Replacing a Risky Pareto Recommendation: Redundancy, Information Discontinuities, and Exact Optimization**

I would reserve “arbitrage” for the mathematical mechanism defined in the paper. Avoid implying that external algorithms intentionally exploited the reward.

---

## 7. Final assessment for *Operations Research*

Round 17 has crossed the threshold for serious manuscript development.

The most promising paper is one that establishes a general decision problem, characterizes when redundancy discounts distort information valuation, constructs a continuous alternative, and solves the resulting constrained reporting problem exactly.

The archived empirical results illustrate why these distinctions matter in simulation optimization.

The strongest remaining editorial risk is that referees interpret the paper as repairing an artificial weakness of the authors' own historical utility. The first-discount characterization, the operational justification of the reporting constraint, and the broader 289/720 prevalence finding directly address that objection.

**Proceed to drafting. Preserve the frozen evidence and record the reduced full-menu scope explicitly.**

## Dual-Model Convergence Declaration

YAML

`round: 17
direction: OPTION_1_STRUCTURAL_AND_CONSTRUCTIVE_OR
head: 16effff32a47365f683106cb39fc30ee4dac0285
audited_code: 0332810615c1dd4586634b850cac94d632e0a750

verification:
  seven_file_digest: MATCH
  attachment_provenance: PASS
  protected_tracked_changes: 0
  independent_gcc_tests: "35 passed, 1 Lean skip"
  independent_python_fallback: "35 passed, 1 Lean skip"
  supplied_lean_kernel_signoff: PASS
  study_1: PASS_SCOPED
  study_2: PASS
  study_3: PASS_WITH_ATTRIBUTION_QUALIFICATION

remaining_issues:
  P0:
    count: 0
  P1:
    count: 4
    issues:
      - "Record the 1-of-15 full-menu scope exception"
      - "Distinguish estimated winner agreement from certified optimality"
      - "Separate parent pruning losses from dominated-site benefits"
      - "Narrow novelty claims and justify projected-antichain reporting"
  P2:
    count: 3
    issues:
      - "Preserve the small-beta numerical residual disclosure"
      - "Correct bibliography and formal-proof scope wording"
      - "Complete replication packaging and timing qualifications"

new_direction_proposed: false
optional_theoretical_extension: FIRST_DISCOUNT_CHARACTERIZATION
disagreement_status: "Converged on Option 1 with explicit scope qualifications"

code_stage_complete: PASS_SCOPED
original_full_menu_scope_complete: false
paper_writing_relay: APPROVED
additional_optimization_simulations_required: 0
stage_A1_authorized: false
blind_confirmation_authorized: false
goal_achieved: true

verdict: FREEZE_CODE_AND_PROCEED_TO_OPERATIONS_RESEARCH_DRAFTING`

R17_Code_Stage_Ruling.mdR17_Offline_Audit.py

ChatGPT 可能会出错。请核查重要信息。
