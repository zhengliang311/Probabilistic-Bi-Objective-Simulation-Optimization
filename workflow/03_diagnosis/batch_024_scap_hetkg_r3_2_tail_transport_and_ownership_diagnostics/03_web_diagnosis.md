05_plan_fidelity_and_integrity_audit(20261229-190159).md文档exp_a_report.md文档exp_b_report.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: c41900a46b522efaa5ac76b61a3eada4a0ccec10 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/c41900a46b522efaa5ac76b61a3eada4a0ccec10]

Reusing our bound thread `or-hetmoo-code-gpt` for **SCAP-HetKG Round 24 Zero-Lease Diagnostic Synthesis (680 local dev runs, 0 Slurm runs, 0 bytes diff on `s_hetmoo_scap/` from `042b1ef`, confirmation seeds 300..319 100% sealed)**.

**Repository & Pushed Commit**:
- Repo: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
- Pushed HEAD: `c41900a` (pinned solver `042b1ef` untouched; full Exp A, Exp B, Exp C, 2x3 factorial, and 40 matched slope-preserving `NoSplit` scripts/reports/JSONs committed under `workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/`).

**Attached**:
1. `05_plan_fidelity_and_integrity_audit.md` — Master 680-run synthesis including the complete `{O1_exact, O2, O2_exact} x {No F2, With F2}` Gate A scorecard + all 4 `NoSplit` partition-premium tables + cross-platform float-drift disclosure.
2. `exp_a_report.md` — Complete LOSO tail transport audit across all 5 Microgrid seeds & ED-Staff-24 (`max Δq = 0.063`, single-site outlier hypothesis falsified; `R3 M0` wins held-out paid-bit log-loss `0.2561` vs `M1 0.2812`).
3. `exp_b_report.md` — Complete elementary-cell ownership verification (`flips 4/15 -> 0/15`, `min conv_gap = -3.47e-18` across 126,536 plans) + 1-factor ablation + `CombinedAdaptive` `4/6` Gate A pass.

**Headline Findings**:
- **Elementary-cell ownership works**: `CombinedAdaptive` (`F1 + F2 + O1_exact + Adaptive`) jumped Gate A from `1/6` -> **`4/6` PASS** (`Het-RZDT2 Rep HVr = 0.9727, 5/5 dual`; `HD-Spectral-30 U = +0.5199, Arch 0.9683, CVR 0.0158, 4 G-splits`; `ED-Staff-24 U = +0.1977, 5/5`; `Homo-Null-20 U = +0.5256, CVR 0.0083, 0 splits`; pooled `Full - NoCross = +0.0189, min LOSO +0.0109`), missing ONLY `Nonlin Arch` (`0.9764` vs `0.980`) and `Microgrid CVR` (`0.30` vs `0.25`, already `4/5` pos).
- **Meanwhile, `O2` (all-slate ownership) unlocks the other half + FIRST-EVER positive partition premium**:
  - `F2_O2` (`F1 + F2 + O2 + Adaptive`) achieved **`Microgrid 5/5, U = +0.0115, CVR = 0.0000`**, **`Spectral U = +0.5226, Arch 0.9710, CVR = 0.0000, 4 G-splits, ΔU = +0.0446`**, **`Null +0.5285, CVR = 0.0000, 0 splits`**, and **`NoSplit D_P = +0.00334`** — but drops `RZDT2` (`0.865`) and `ED` (`3/5`).
  - `P4_O2_exact` (`F1 + O2_exact + Adaptive`, no `F2`) achieved **`Microgrid 4/5, CVR = 0.200`**, **`Spectral +0.5233, Arch 0.9699, ΔU = +0.0553`**, **`Nonlin U = +0.6020, ΔU = +0.0202`**, and **`NoSplit D_P = +0.01095 (min LOSO = +0.00182, 3/3 splitting runs positive!)`** — but drops `RZDT2` (`0.914`) and `ED` (`3/5`).
  - Conversely, `CombinedAdaptive` (`O1_exact + F2`) had `Spectral D_P = +0.00565`, offset by a single objective-2 split `[0,1,0]` on `Nonlin s102` (`-0.0580`).

Please reply in **English** with an AE-level mathematical diagnosis and **>= 2 concrete, principled R3.2 architectural designs** (`<= 1,100` core physical LOC, zero cheating/benchmark branching/caps/quotas, preserving `0.75` threshold, `NoCrossSiteVar` invariance, and 16/16 Lean):
1. Explain the exact mathematical mechanism separating `O1_exact + F2` (`RZDT2 .9727`, `ED +.198 5/5`) from `O2 + F2` / `P4_O2_exact` (`Microgrid 5/5 CVR=0.000`, `Spectral +.523`, `NoSplit D_P = +.0033..+.0110`), AND why `Nonlin Arch` stalls at `0.9745..0.9767` in all combined arms even though `F1` (`0.9842`), `O1` (`0.9840`), and `O2_exact` (`0.9886`) individually pass `0.980`.
2. Diagnose the `NoSplit` objective-channel split drop (`Nonlin s102 [0,1,0]`) vs positive constraint-channel splits (`+0.0949, +0.0261, +0.0101`).
3. Propose **>= 2 unified, principled R3.2 solutions** (with an attached `SCAP_R3_2.patch` against `042b1ef` + deterministic checks + proof obligations if one cleanly passes all 6 Gate A cells + `Full - NoCross > 0` + `Full - NoSplit > 0` locally!) and advise on hardening deterministic tie-breaks against minor cross-platform NumPy/SciPy drift before Linux Slurm Gate A certification.

# SCAP-HetKG Round 24 — Independent AE ruling

**Decision: HOLD Slurm Gate A, Gate B and Stage-2B. Preserve CombinedAdaptive as the empirical reference and P4_O2_exact as the partition-premium comparator.**

Round 24 establishes a credible scientific advance in coverage-aware allocation. However, the numerical evidence changes my interpretation of both the ownership mechanism and the objective-channel split failure.

I inspected the [pinned solver](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/042b1ef16bca389867afbfdc20df479ea1ab57a9/s_hetmoo_2026/s_hetmoo_scap) and [committed Round 24 harnesses](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/c41900a46b522efaa5ac76b61a3eada4a0ccec10/workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics), recomputed the 625 B/C records, and conducted additional local falsification experiments.

## Deliverables

| File | Contents |
| --- | --- |
| SCAP_R3_2_Review.md | Complete mathematical review, three architectures, theorem implications and numerical hardening |
| SCAP_R3_2_Evidence.zip | Diagnostic scripts, 50 new development records, eight channel interventions, twelve first-decision comparisons, numerical drift traces and deterministic checks |
| SCAP_R3_2_Contrasts.csv | All 40 matched NoSplit contrasts decomposed into discovery, omission and failed-area effects |

**I have withheld SCAP_R3_2.patch under your explicit release condition.** None of the three experimental implementations cleared all six hurdles.

---

## 1. The exact ownership mechanism

The critical distinction is between **ownership support and information scaling**. Your headline comparison changes both.

Holding F1, F2 and Adaptive Odds fixed gives the following controlled comparison.

| Metric | O1_exact | O2_exact | O2 unit |
| --- | --- | --- | --- |
| Microgrid utility | .00566 | .00646 | **.01151** |
| Microgrid CVR | .300 | .400 | **.000** |
| RZDT2 archive HVr | .98935 | .97629 | .98708 |
| RZDT2 reported HVr | **.97268** | .94948 | .86522 |
| ED utility | **.19770** | .14837 | .07090 |
| Spectral utility | .51986 | .51930 | **.52258** |
| Nonlin unique sites | 281.0 | 301.8 | 334.0 |

Switching ownership support alone actually worsens Microgrid CVR. Its recovery occurs when the risk coefficient falls from $1.595769$ to $1$.

For a frozen slate, the operative acquisition score is

$$
G_{jr}=
\frac{D_j+\sum_i w_i
\left(s_i-\sqrt{[s_i^2-d_{ijr}]_+}\right)}{r},
$$

where

$$
d_{ijr}=
\frac{M_{ij}^2}{M_{jj}+\nu_j/r}
+\mathbf1_{\{r=2\}}
\frac{t_i^2L_{ij}^2}{2+L_{jj}}.
$$

An unpaid candidate under O1 can still earn substantial information credit through its covariance with paid sites.

### Direct experimental verification

I replayed twelve first-decision disagreements using common states and random draws.

On **RZDT2 seed 102, after 31 calls**, O1_exact purchases a paid pair while O2_exact purchases a new pair.

Both alternatives have **zero discovery credit**. Changing ownership reduces the paid-owned area from .30466 to .01297, reversing their information scores.

This establishes a concrete mechanism for the allocation divergence.

A second important qualification concerns the word *exact*. The coefficient

$$
\frac{1}{\beta\sqrt{2\pi}}
$$

is the correct local Gaussian derivative factor for a fixed active envelope. The whole-slate ownership rule generally does not differentiate the optimized, strict-antichain reporting DP.

That distinction belongs explicitly in the OR manuscript.

---

## 2. Why Nonlin discovery stalls

The universal-stall hypothesis is false. P3_O2 already achieves archive HVr **.983023**, with CVR .039.

The matched factorial reveals something more informative.

| Ownership | Without F2 | With F2 | Change in unique sites |
| --- | --- | --- | --- |
| O1_exact | .979875 | .976423 | −10.8 |
| O2 | **.983023** | .976186 | +8.6 |
| O2_exact | .976666 | .974498 | +9.2 |

Across these three comparisons, adding F2 reduces archive HVr by .004153 on average.

**Seed 103 accounts for 94.45% of that net decline.**

Excluding that ID as a sensitivity exercise reduces the average decline to .000288. All six combined configurations then exceed .9815. The actual gate must retain seed 103.

### Newly identified F2 defect

On Nonlin seed 103, after 179 paid calls, the two comparison mechanisms first disagree.

| Equal-cost alternative | Common-draw KG |
| --- | --- |
| Funded paid pair | .000273596 |
| F2 challenger comprising two singles | .000460368 |
| Opposite-payment pair omitted by F2 | **.000732346** |

Both planners choose the same new design. They purchase different block sizes.

F2 removes a valuable pair challenger when introducing its two-single comparison. This can alter contrast formation, subsequent fitting and the entire discovery trajectory.

A simple opening quota would miss this mechanism.

---

## 3. Objective-channel splitting — retain it

This is my strongest revision to the proposed diagnosis.

For the committed Nonlin seed 102 objective-only split under CombinedAdaptive, the utility decomposition is

$$
\underbrace{+.004904}_{\text{discovery}}
-\underbrace{.015592}_{\text{additional omission}}
-\underbrace{.047289}_{\text{additional failed-area charge}}
=-.057978.
$$

The archive actually improves. Most of the utility loss comes from reporting.

Moreover, the same seed and split-count vector [0,1,0] under F2_O2_exact produce **+.019208** in the committed results.

### Independent four-way channel intervention

I subsequently ran a controlled Linux experiment on P4_O2_exact, Nonlin seed 102.

| Enabled splitting | Accepted splits | Utility | CVR |
| --- | --- | --- | --- |
| None | [0,0,0] | .600930 | .0741 |
| Constraint only | [0,0,0] | .600930 | .0741 |
| Objectives only | [0,1,0] | **.613451** | **.0000** |
| All | [0,1,1] | .610701 | .0000 |

The objective split increases utility by **+.012521**. Enabling constraint splitting conditional on the objective split reduces it by .002750.

The objective split occurs at 123 calls, followed by the first changed action at 124. The constraint split occurs at 363 calls.

**Do not disable objective-channel splitting.** Its value depends on the downstream reporting geometry and allocation policy.

The broader partition-premium results remain promising.

| Architecture | Pooled $D_P$ | Minimum LOSO |
| --- | --- | --- |
| CombinedAdaptive | −.004741 | −.009193 |
| F2_O2_exact | −.003389 | −.006711 |
| F2_O2 | +.003337 | +.000337 |
| P4_O2_exact | **+.010950** | **+.001823** |

However, one seed supplies 86.69% of P4's net premium. This is encouraging development evidence with considerable selection sensitivity.

---

## 4. Three concrete R3.2 architectures

I implemented all three experimentally within **1,100 physical core lines each**.

### Design A — Paid-claim strength ownership

For elementary cell $C$, define

$$
b_C=\max\left(0,\max_{i\in P:C\subset R_i}
\frac{p_i-.75}{.25}\right).
$$

With $\pi^P,\pi^V$ denoting paid-only and all-slate ownership shares, use

$$
\omega_{iC}=b_C\pi^P_{iC}
 +(1-b_C)\pi^V_{iC}.
$$

This preserves union-area accounting and protects strong incumbent claims while allowing competition on uncertain territory.

### Design B — Convex opening-option valuation

Let $a_C$ denote the all-slate positive maximum density. Introduce the potential

$$
\Psi(a,b)=\int_0^1\max(b,a-t)\,dt
=b+\frac12(a-b)^2.
$$

Its subgradient supplies endogenous ownership shares with challenger weight $a-b$.

This formulation is particularly clean mathematically. Unfortunately, it creates an information dead zone when all covering probabilities fall below admission.

### Design C — Complete equal-cost KG comparison

Retain O1_exact and simultaneously compare

$$
\left\{
[i_{\mathrm{funded},2}],
[j_{\mathrm{opposite},2}],
[a_1,b_1]
\right\}
$$

under the same 32 Gaussian draws.

This repairs the omitted-challenger defect and weakly improves the sampled maximum at a fixed state. It cannot guarantee better closed-loop performance after replanning.

### Local falsification results

| Design | Nonlin archive | RZDT2 reported HVr | ED utility / service | Microgrid service / CVR |
| --- | --- | --- | --- | --- |
| A | .97034 | .93119 | .09355 / 3 | 4 / .295 |
| B | **.98235** | .70920 | .08172 / 3 | 0 / 1.000 |
| C | Unrun | .81795 | .13323 / 3 | Unrun |

Every design failed both RZDT2 and ED. Consequently, I stopped before completing the remaining cells and matched control panels.

These negative results are useful. They rule out three appealing, parameter-free remedies before another HPC expenditure.

---

## 5. Deterministic hardening before Linux certification

I independently replayed ED seed 104 using two OpenBLAS kernels under Linux.

The covariance and probability hashes differed at the first optional decision. Nevertheless, both kernels produced **identical actions across all 161 optional decisions**, with terminal utility .28762049.

The historical Windows discrepancy therefore remains unresolved.

I recommend five requirements before certification.

1. **Freeze the numerical environment**, including wheel hashes, BLAS target, CPU dispatch, evaluator and HV divisors.
2. **Canonicalize design identities** before ownership and scenario generation. Use integer-design lexicographic keys throughout ranking.
3. **Resolve numerical ambiguity deterministically** using fixed-order summation and a canonical higher-accuracy calculation for ambiguous candidates.
4. **Trace the first discrete divergence** across kernel selection, variance nomination, slate membership, acquisition and KG.
5. **Preserve literal scientific thresholds.** Never use numerical tolerance to convert a failed admission, split test or outcome hurdle into a pass.

The evidence archive includes the cross-platform drift diagnostic.

## 6. Verification and final recommendation

| Check | Result |
| --- | --- |
| Pinned solver unchanged | PASS |
| Three experimental cores ≤1,100 LOC | PASS |
| 150 deterministic geometry, cost and gap probes | PASS |
| Fixed-history NoCross spread interventions | PASS |
| Lean source unchanged, 16 proof targets | PASS |
| Fresh Lean kernel and full pytest execution | Pending |
| Joint Gate A eligibility | **FAIL** |

Two additional audit qualifications deserve correction before publication. The six-way factorial is complete on the three initial cells, with five architectures covering all six outcomes. The scripts also imply 695 nominal main executions before cross-experiment reuse, so the reported 680 requires ledger reconciliation. The large Exp A event JSON could not be retrieved through the connector. I assessed its committed script and matching report without independently rescoring the raw bits.

### Recommended next scientific direction

I would investigate **access value versus learning value using the exact terminal coverage DP**.

For design $j$, let $V_j(u)$ denote the optimized paid-report value after making $j$ available with feasibility marginal $u$. Define

$$
A_j=V_j(p_j)-V(P),
$$

$$
I_j=p_jV_j(1)+(1-p_j)V_j(0)-V_j(p_j).
$$

Both are nonnegative under frozen geometry. The second follows from convexity of the optimized coverage value in the marginal.

I computed these quantities on all twelve first-disagreement states. On RZDT2 seed 102, both competing designs have zero immediate access value but substantial information values of .171216 and .163735. This directly exposes the weakness of positive-density-only ownership.

**My AE recommendation is to make this decision-theoretic distinction the next research question.** It provides a stronger mathematical foundation for R3.2 than another ownership interpolation or risk multiplier.

No Slurm jobs were submitted, no repository changes were pushed, and confirmation seeds 300–319 remained sealed.

SCAP_R3_2_Review.mdSCAP_R3_2_Evidence.zipSCAP_R3_2_Contrasts.csv

ChatGPT 可能会出错。请核查重要信息。
