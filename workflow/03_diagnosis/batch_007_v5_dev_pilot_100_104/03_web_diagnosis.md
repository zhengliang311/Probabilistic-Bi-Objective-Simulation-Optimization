05_plan_fidelity_and_integrity_audit(20261227-114601).md文档V5_DEV_GATE_REPORT.md文档full_17cell_table(1).md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: d6aa563304d7344c92e32d86f0adbdd9a0b8422d | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/d6aa563304d7344c92e32d86f0adbdd9a0b8422d]

Delta update on FH-HetKG v5 (built and audited in commit 9303d08; Round-7 dev pilot dossier pushed at HEAD d6aa563 on branch codex/shetmoo-stage3-20261124 / main; strict dev split seeds 100..104 only; blind split 300..319 remains 100% sealed with 0 runs).

We implemented your Round-5 Route A (committed multiple-opening portfolio DP, sparse linear trend + orthogonalized rank-24 Matern variance, bounded proper CDF score, joint variational affine signed tilt) plus Route B (FH-HetKG-Stop, h=3 adaptive stopping index) and 1-switch FH-HetKG-Cut. Independent read-only Codex audit verified PASS (P0=0, 25/25 pytest passed, P0-01 and P0-02 closed to 1e-11..1e-17, logged 3 non-blocking P1s: P1-01 Cut infeasible variance moment, P1-02 online tilt covariance contracting on rejected line-search steps, P1-03 ED ARD maxiter cap). All 1,215/1,215 paired dev runs finished with 0 failures and exact planned-vs-delivered block agreement.

Headline breakthroughs vs v4:
- G4 PASS: 77.17 s mean at B=800 (9.25x faster than SHetKG 713.97 s).
- Operational vs Hom flipped from 0/6 to 6/6 (100% wins in HV and U_beta).
- Joint ablation inversions fell from 25/73 to 9/73 (0 Hom het/ops, 0 Unrep, 0 NoBasis; 5/9 are Gauss on pure Gaussian problems + ED B=300); strict Gauss wins rose to 6/8.
- Every target metric has now been beaten cleanly inside v5 components: HD-Skewed-20 B=500 Full=0.9824 / CVR 0.000 / U=0.5809; HD-Nonlin-20 B=300/500 Full=0.9822 / 0.9879 (CVR 0.000); Het-RZDT2 B=800 Full=0.990; ED-Staff-24 B=800 Stop=0.6161 / CVR 0.065 / U=0.2623 (beating SHetKG & BoTorch U, while Full's 4 non-starved seeds averaged 0.6222); HD-Spectral-30 B=500 logvar3_rmse Cut=0.3257 (beating SHetKG 0.3335!).

Three surgical bottlenecks keep G1, G2-B300, and G3 from passing simultaneously in ONE flagship algorithm (details & per-seed autopsy in attached 05_plan_fidelity_and_integrity_audit.md, V5_DEV_GATE_REPORT.md, and full_17cell_table.md):
1. Empty-physical-front fresh-only starvation (your exact Round-5 prediction confirmed): Microgrid B=800 starved on 3/5 seeds (nrep=6, blks=[1:741], nel=0) and ED s=103 starved until fe=411 / HV=0.000 at B=300.
2. Complementary split between Portfolio (h=8) and Stop (h=3): Portfolio dominates Het-RZDT2 (90.5/97.3/99.0%) and HD-Skewed-20 (98.24%) where 4-8 draw lookahead is essential, whereas Stop dominates 24D/30D smooth operational/spectral problems (ED 0.469/0.571/0.616, Spectral 0.940/0.948, Homo-Null B=500 0.955/0% CVR) via early abandonment, yet collapses on Het-RZDT2 (66.9-76.3%).
3. Always-on joint_tilt + Codex P1-02 (195/264 Microgrid & 117/264 ED rejected online tilt steps still shrank covariance) + noisy 32-step CDF basis lock (Spectral s=102 locked box -> lv3=2.166; Full lv3=0.794 vs Cut 0.326; Homo-Null B=500 gap=1.42%, CVR=1.34%).

Please respond in English with a concrete, theorem-preserving v6 unification blueprint (zero P0-01/P0-02 regressions, zero padded HV rewards, lean enough for Operations Research):
1. Empty-physical-front certification on Microgrid & ED s=103 under strict physical reference (1,1): exact formulation when in-box sites exist AND when no observed site is yet in-box.
2. Clean mathematical unification of h=8 lookahead + early abandonment (e.g., 2-stage contingent opening [1 draw -> stop or finish remaining b-1] inside the exact portfolio DP vs deeper adaptive stopping vs dual-price continuation check), stating exact Theorem 3 preservation and runtime budget (<100s at B=800).
3. Exact fix for always-on joint_tilt interference on Gaussian/Spectral problems (predictable single-law switch D_tail > 0 vs shrinkage/anchoring), exact fix for Codex P1-01/P1-02/P1-03, and clean basis selection on HD-Spectral-30 so flagship Full matches Cut's <= 0.33 logvar3_rmse without hurting HD-Skewed-20 or Microgrid.
4. Provide explicit mathematical formulas / algorithmic specifications (plus an optional verification script if helpful) and close with the standard Dual-Model Convergence block (P0/P1/P2 counts, new_direction_proposed, disagreement_status, goal_achieved, verdict).

# FH-HetKG v6 — Round 7 Tier-W architectural ruling

**Verdict: Proceed with one unified v6 flagship. Keep blind confirmation sealed.**

I recommend retaining the eight-draw portfolio DP and introducing **one adaptive observation per allocation decision**, followed by an exact integer-capacity continuation decision. Apply this mechanism symmetrically to openings and replications, including when the physical front is empty.

This gives the strongest mathematical contribution among the alternatives considered. It also addresses a previously unidentified execution-priority defect in v5.

I verified the [pinned source at d6aa563](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/d6aa563304d7344c92e32d86f0adbdd9a0b8422d), checked the three attachments against their committed counterparts, reproduced the aggregate gate calculations and conducted additional local development-only experiments.

## Complete review and reproducibility package

| File | Contents |
| --- | --- |
| FH_HetKG_v6_Blueprint.md | Complete mathematical blueprint, code-level diagnosis, theorem extensions, complexity and falsification protocol |
| FH_HetKG_v6_Checks.py | Executable mathematical counterexamples, DP and LP verification, source verification and operational replay |
| FH_HetKG_v6_Spectral_Replay.py | Matched-history variance and basis experiment |
| FH_HetKG_v6_Replay_Results.json | Numerical results from the additional local experiments |

The deterministic verification script passed. No repository files were changed, no confirmation seeds were accessed, and no operational OOS simulations were executed.

---

## 1. Three findings that materially change the diagnosis

### 1.1 Empty-front starvation has a second cause

I confirmed the fresh-only restriction in [allocation_v5.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/d6aa563304d7344c92e32d86f0adbdd9a0b8422d/s_hetmoo_2026/s_hetmoo_v5/allocation_v5.py).

However, the portfolio execution logic also gives openings priority whenever **any** opening receives funding.

My deterministic counterexample produced the following result.

| Quantity | Value |
| --- | --- |
| Seven-call incumbent verification value | 1.000000 |
| One-call opening value | 0.000001 |
| Exact portfolio value | 1.000001 |
| LP dual gap | 0 |
| First executed action | **Opening** |

Replenishing the candidate pool after this action can repeatedly defer the valuable verification. An exact static portfolio and a zero dual gap cannot detect this scheduling problem.

**Both restrictions must be removed.**

### 1.2 In-box verification alone cannot resolve Microgrid

I instrumented the original v5 Full optimizer and passively repriced its visited empty-front states without changing its actions.

| Local B=800 replay | Empty reviews | In-box site exists | No in-box site | Alternative DP funds verification |
| --- | --- | --- | --- | --- |
| ED 103 | 389 | 389 | 0 | 202 |
| Microgrid 101 | 735 | 96 | **639** | 23 |
| Microgrid 103 | 741 | **636** | 105 | 100 |
| Microgrid 104 | 261 | 261 | 0 | 58 |

These are distinct failure mechanisms. ED 103 is a strong verification-starvation case. Microgrid 101 also has a substantial physical-entry problem.

One important reproducibility qualification applies. Local Microgrid 104 diverged from the HPC trajectory, despite matching the pinned source. The official panel remains authoritative. The report specifies how to locate the first divergent action.

There is also a stronger mathematical obstruction. Holding the two nonfallback Microgrid outcomes unchanged, even eliminating every fallback violation leaves

$$
\overline{\mathrm{CVR}}_{\min}
\ge \frac{5(0.483333)-2}{5}
=0.08333.
$$

This still exceeds SHetKG's 0.040.

**Microgrid requires improved calibration on already-admitted fronts as well as recovery from starvation.**

### 1.3 The Spectral problem extends beyond basis selection and tilt

Even correcting the reported seed-102 RMSE from 2.166 to exactly zero would leave

$$
\frac{5(0.79440161)-2.166}{5}
=0.36120>0.33.
$$

I therefore conducted a matched-history experiment, fitting competing constraint models on identical local Full trajectories.

| Constraint model | Mean physical logvar3_rmse |
| --- | --- |
| Local v5 Full | 0.63204 |
| Forced DCT + joint tilt | **0.39373** |
| Forced DCT + Cut | 0.40507 |
| Forced DCT + Gaussian | 0.39456 |
| DCT + Gaussian, weaker post-selection penalty | 0.39639 |

These local results differ numerically from the HPC panel. Nevertheless, the controlled comparison is informative. Once the observations and basis are held fixed, Cut's apparent advantage largely disappears.

All five Gaussian DCT fits recovered the same three generating directions.

**My revised diagnosis is that basis identification and the information content of the adaptively sampled designs are both important.** Simply disabling tilt feedback cannot be expected to deliver 0.33.

---

## 2. Recommended unified allocator

### 2.1 Strict physical-reference certification

Define

$$
\mathcal I=\{i:\hat f_{i1}<1,\ \hat f_{i2}<1\},
$$

$$
\mathcal A=\{i\in\mathcal I:\pi_i\ge0.75\}.
$$

When $\mathcal A=\varnothing$, the appropriate isolated physical reward is

$$
G_{jb}=
\mathbb E\left[
(1-\hat f_{j1}^{+})_+
(1-\hat f_{j2}^{+})_+
\frac{(\pi_j^{+}-0.75)_+}{0.25}
\right].
$$

Here the superscript $+$ denotes the posterior after $b$ observations.

Under the independent Gaussian projection, the objective-area factor becomes

$$
A_{jb}=\prod_{k=1}^{2}
\left[(1-f_k)\Phi(t_k)+s_{kb}\phi(t_k)\right],
$$

where

$$
s_{kb}=\frac{V_k}{\sqrt{V_k+\nu_k/b}},
\qquad
t_k=\frac{1-f_k}{s_{kb}}.
$$

This produces one unified rule.

| State | Allocation rule |
| --- | --- |
| In-box incumbents exist | Allow them to compete against openings over every feasible duration |
| No in-box incumbent exists | Price prospective physical entry for openings and uncertain incumbents |
| Deterministically outside the box | Assign zero physical improvement |
| All physical gains vanish | Use normalized admissibility shortfall for fresh discovery |

An uncertain outside site can have positive expected future physical area. For example, my numerical witness at $(1.02,0.8)$ gives expected one-draw physical area 0.00152781, while its deterministic counterpart gives exactly zero.

No padded HV reward is required. Use joint physical-entry probability for proposal generation, with the existing multicoordinate search and global reserves.

The product factorization requires independence in the working projection. For correlated responses, use the common-outcome expectation above.

### 2.2 One adaptive observation followed by exact continuation

This is my flagship recommendation.

Retain $h\le8$. Let $F_{-j}(c)$ denote the exact integer portfolio value of all jobs other than $j$, given remaining capacity $c$.

Let $Z$ be the first observed innovation vector and define

$$
g_{jb}(Z)
=
\mathbb E[L_{jb}\mid Z]-L_{j0}.
$$

Then calculate

$$
\boxed{
Q_j(h)=
\mathbb E_Z
\max_{1\le b\le h}
\left\{
g_{jb}(Z)+F_{-j}(h-b)
\right\}.
}
$$

Select the best first job among both openings and replications.

After observing its first draw, choose

$$
b^*(Z)=
\arg\max_{1\le b\le h}
\left\{g_{jb}(Z)+F_{-j}(h-b)\right\}.
$$

Commit the remaining $b^*(Z)-1$ observations, release unused capacity and replan.

The exact continuation condition against stopping immediately is

$$
\boxed{
g_{jb}(Z)-g_{j1}(Z)>
F_{-j}(h-1)-F_{-j}(h-b).
}
$$

This replaces the proposed scalar dual-price check with the actual integer opportunity cost.

### 2.3 Theorem 3 preservation

Under the frozen separable portfolio experiment, with unchanged outside-job forecasts and the tower identity

$$
\mathbb E[g_{jb}(Z)]=G_{jb},
$$

the proposed one-observation recourse optimum satisfies

$$
Q^*(h)\ge F(h).
$$

The proof follows by selecting a funded job from the static optimum and ignoring its observation. This recovers the original feasible portfolio. Conditional optimization can only improve its expected value.

There is, however, an important qualification.

**The original static LP upper bound cannot certify the adaptive optimum.**

My executable counterexample gives

| Value | Result |
| --- | --- |
| Static integer optimum | 0.5000 |
| Static LP upper bound | 0.5667 |
| Adaptive one-probe optimum | **0.7000** |

The remedy is a conditional LP certificate after each probe outcome, with capacity $h-1$ and an additional continuation row. Every conditional LP retains the original one-fractional-job structure.

The full proof and dual formulas are in Section 4 of the blueprint.

This is a stronger *Operations Research* contribution than combining Portfolio and Stop through a benchmark-dependent switching rule.

### 2.4 Computational feasibility

For the first implementation, restrict adaptive first probes to the jobs funded by the static optimum. There are at most eight. This restricted class still weakly dominates the static optimum under the declared experiment.

Use analytic future-block integration and three positive quadrature nodes per first-observation coordinate. Preserve the analytic fixed-duration value with a control variate.

The maximum initial workload is approximately

$$
8\times8\times3^3=1,728
$$

branch-duration entries per full review, before numerical reuse.

| Component | v5 measured | v6 engineering budget |
| --- | --- | --- |
| Rebuild | 25.78 s | 32 s |
| Online inference | 5.94 s | 8 s |
| Prediction | 36.35 s | 39 s |
| Allocation | 8.19 s | 16 s |
| Other | 0.91 s | 3 s |
| **Total** | **77.17 s** | **98 s** |

The 98-second figure is a proposed pooled B=800 budget. It remains unverified. A per-problem 100-second requirement would require additional acceleration because v5 ED already averages approximately 113.92 seconds.

---

## 3. Tilt, variance and the three outstanding Codex P1s

### 3.1 Adopt a predictable, genuinely independent tail switch

I recommend a predictable switch over further unconditional shrinkage.

The current D_tail is unsuitable for direct deployment. It compares tilted and de-tilted forecasts derived from the same tilt-fitted magnitude state.

Its existing mean diagnostics at B=500 illustrate the problem.

| Problem | Existing $D_{\rm tail}$ |
| --- | --- |
| HD-Spectral-30 | +1.186488 |
| Homo-Null-20 | +0.040962 |
| HD-Skewed-20 | +0.042184 |

Maintain independently conditioned Gaussian and joint-tilt forecasts on the same predictable variance branch.

Use

$$
D_t^{T-N}
=
\sum_{s\le t}
\left[
S(F^N_{s-},Y_s)-S(F^T_{s-},Y_s)
\right].
$$

At scheduled rebuilds select

$$
\mathcal M_t=
\begin{cases}
T,&D_t^{T-N}>0,\\
N,&D_t^{T-N}\le0.
\end{cases}
$$

Both forecasts continue learning. Only the selected law enters acquisition, covariance resolution, probe conditioning and terminal prediction.

This preserves the single-law P0-01 contract and permits recovery after a temporary switch to Gaussian.

### 3.2 Exact disposition of the three P1s

| Finding | Required v6 repair |
| --- | --- |
| **P1-01 — Cut unattainable moments** | Use direct common-outcome utility when the posterior mean or attainable variance condition fails. Retain an explicitly labeled KL-projected scalar approximation for diagnostics. |
| **P1-02 — Rejected tilt covariance contraction** | Replace the sign-only line search with a coherent full-observation quadratic site. Commit mean, covariance, cross terms, residuals and site factors atomically. |
| **P1-03 — Incomplete convergence** | Freeze pivot IDs and jitter through final factorization. Check projected KKT residuals, selectively warm-restart unresolved fits and record qualified fallback status. |

For P1-02 the proposed predictable-power transition is

$$
P_\gamma=
(P^{-1}+\gamma A^\top JA)^{-1},
$$

$$
\Delta_\gamma=P_\gamma A^\top(\gamma u),
$$

where $u$ and $J$ come from the same normalized observation law.

The acquisition must credit exactly the same transition.

Preserve the P0-02 attenuation identity whenever integrating location uncertainty,

$$
D=1+r^2v,
$$

$$
\partial_\kappa\frac{g}{\sqrt D}
=
\frac{r(z-z_\alpha)}{2\sqrt D}
-\frac{gr^2v}{2D^{3/2}}.
$$

The supplied script verifies the original derivative witness.

### 3.3 Spectral basis and variance precision

I recommend retaining the sparse trend and rank-24 residual GP.

Make three targeted changes.

1. **Tail-neutral basis contest.** Compare Gaussian magnitude forecasts on first visits using identical histories and a common bounded distributional score.
2. **Longer evidence prefix.** Lock at
  $$
L=\min(\lfloor B/3\rfloor,t_0+2m_0).
$$
  The actual existing Spectral decision uses only 30 post-initial scores. The proposed rule allows up to 72 at B=500.
3. **Measure trend information.** Monitor the nuisance-adjusted information
  $$
I_b=J_{bb}-J_{bn}J_{nn}^{-1}J_{nb}
$$
  and integrated uncertainty $\operatorname{tr}(M_bI_b^{-1})$.

One additional structural concern deserves attention. The existing Spectral orthogonalization projects 24 residual features against 31 trend columns on 36 initial sites. At full trend rank, only five independent residual directions remain on that projection sample.

The blueprint describes a response-free lattice projection that avoids this near-degeneracy.

**My single competing variance hypothesis** is to redesign the existing six paid anchor duplicates using integrated log-variance information, without increasing the simulation budget. Test this separately after the matched-history diagnostics.

Cut should remain a diagnostic challenger. Its operational and strict Gauss results do not support promotion to flagship.

---

## 4. Theorem and release requirements

| Theorem | v6 preservation requirement |
| --- | --- |
| T1 | Keep normalized likelihood compression and a separate fixed-feature confidence predictor after locking. |
| T2 | Evaluate the robust lower certificate on the actual returned path. The separately optimized Fréchet path can have a different value. |
| T3 | Retain the original static theorem and add conditional integer-capacity recourse with branchwise dual certificates. Preserve the common-action-product assumptions behind $D-I$. |
| T4 | Preserve paid full-support audits, empirical safeguards, growing shortlist and finite-lattice consistency assumptions. Explicitly distinguish training-distribution consistency from operational OOS transport. |

### Recommended development comparison

Use one flagship and one clean allocation competitor.

- **Full v6** — symmetric physical portfolio with one-observation adaptive duration.
- **Commit v6** — identical models, candidates, empty-front treatment and eight-call horizon, with fixed commitment.

This isolates the incremental contribution of adaptive recourse. Keep Stop and Cut as archived competing hypotheses.

Require the unchanged gates alongside the additional engineering and precision targets.

| Criterion | Required outcome |
| --- | --- |
| G1 | 22/22 operational comparisons pass |
| G2 | All three budgets pass against the specified rivals |
| G3 | 0/73 joint inversions, 8/8 strict Gauss wins, both null controls pass |
| Spectral | Physical logvar3_rmse ≤0.33 at B=500 |
| Runtime | Pooled B=800 mean below 100 s |
| Integrity | Zero P0 regressions, complete per-decision accounting, independent review |

The official v5 G5 report remains **PENDING**, despite complete receipts. Five development seeds cannot establish confirmation performance.

My recommendation is therefore to proceed with this v6 architecture while retaining every existing gate. The evidence supports a focused implementation and another development pilot. It does not yet establish simultaneous passage.

## Dual-Model Convergence Declaration

YAML

`P0_count: 0
P0_scope: "Reviewed v5 contracts only. v6 implementation remains uncertified."

P1_count: 7
P1:
  - "P1-01 Cut infeasible posterior variance moments"
  - "P1-02 Incoherent rejected online tilt updates"
  - "P1-03 Optimizer convergence and final feature-map consistency"
  - "P1-04 Empty-front starvation and asymmetric execution priority"
  - "P1-05 Tail selection, basis identification and variance information"
  - "P1-06 Robust certificate for the actual returned path"
  - "P1-07 Local versus HPC trajectory divergence and unverified joint targets"

P2_count: 2
P2:
  - "P2-01 Reservation, commitment, delivery and eligibility telemetry"
  - "P2-02 Variance-link saturation and trend-information diagnostics"

new_direction_proposed: true
recommended_direction: "Single-probe adaptive integer portfolio"
competing_hypothesis: "Matched symmetric fixed-commitment portfolio"

disagreement_status: "PARTIAL_AGREEMENT"
disagreement_summary: "Starvation is confirmed. Horizon alone, a direct D_tail switch and Cut substitution do not sufficiently explain or resolve the remaining failures."

goal_achieved: false
blind_split: "KEEP_300_319_SEALED"
verdict: HOLD_CONFIRMATION_PROCEED_V6_DEV_ONLY`

FH_HetKG_v6_Blueprint.mdFH_HetKG_v6_Checks.pyFH_HetKG_v6_Spectral_Replay.pyFH_HetKG_v6_Replay_Results.json

ChatGPT 可能会出错。请核查重要信息。
