05_plan_fidelity_and_integrity_audit(20261227-101717).md文档V4_DEV_GATE_REPORT.md文档full_17cell_table.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 5a19d11f327197bbc83c4220b6b244f400639717 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5a19d11f327197bbc83c4220b6b244f400639717]

Please review the completed Stage-2B dev pilot of FH-HetKG v4 (Route A flagship + Route B1 Ordinal challenger + Risk01 + 6 ablations) on our existing repository (branch codex/shetmoo-stage3-20261124, pushed commit 5a19d11; code build 4b15295, independent read-only Codex audit PASS with P0=0, 51/51 pytest, 0 protected files modified, 1,215/1,215 complete paired dev runs on seeds 100..104, blind split 300..319 strictly 0 runs).

Attached are:
1. 05_plan_fidelity_and_integrity_audit.md (gate scorecard, 17-cell headline table, exact per-seed failure autopsy with code line references)
2. V4_DEV_GATE_REPORT.md (exact gate evaluation across all 15 methods)
3. full_17cell_table.md (complete 17-cell x 15-method telemetry including nrep, padded_ref_steps, n_eligible, prequential D_var3/D_tail, logvar3_rmse, wall_time_sec)

Summary of factual outcome:
- G4 PASS (113.87 s mean at B=800, 6.27x faster than SHetKG's 714.0 s) and G5 PASS (1,215/1,215 certified complete receipts, zero blind-seed leakage).
- Het-RZDT2 B=500 (99.04%) and B=800 (99.01%) PASS strongly, and Homo-Null-20 B=500 PASSES (0.05% gap, 1.0% CVR).
- HOWEVER, G1, G2 (B=300 only: 90.80% due to 1/5 seed burning 161 reps), and G3 FAIL. Our forensic trace pinpointed 4 sharp failure mechanisms in s_hetmoo_2026/s_hetmoo_v4/:
  (1) Phantom-block opening distortion: opening_scores() screens all 640 candidates at b=H (~700 phantom draws!), and block_decision() compares E_x(b) - (F_k(H)-F_k(H-b)) where F_k saturates below H, causing avg_b = 15..144 openings (and starving replication to 0-3 seq reps on normal ED seeds).
  (2) Padded-reference replication death spiral: under no_eligible_in_box (pad > 1), large-block replication K_i(b) traps runs into 181-299 consecutive replications of an infeasible/out-of-box design (ED s=101 HV=0; Microgrid s=101/104 pad=713/714; contrast Microgrid B=300 where FH-HetKG-Unrep hit HV=0.01171, CVR=0.000 — 2.1x SHetKG!).
  (3) Unbounded variance field + hardcoded ell=0.4 score-energy heuristic + unclipped cumulative prequential D_var3: causes Dv3 = -52,800 on clamped Microgrid plateaus (and -1.66e+189 in unbounded Ord._bin_fit), 3x worse logvar3_rmse on HD-Spectral-30 (0.960 vs SHetKG 0.333), and FH-HetKG-Hom crushing FH-HetKG on ED (0.579/0.573 vs 0.443/0.421) and Microgrid (0.0134/0.0130 vs 0.0041/0.0095).
  (4) HD-Skewed-20 B=500 tilt-vs-Gauss regression (94.4% vs 98.3%, after winning 96.1% vs 95.5% at B=300) and 24D single-axis line search capacity vs SHetKG's 1,600 multi-coordinate ARD + oblique proposals.
  (5) FH-HetKG-Risk01 is empirically falsified (crushes Het-RZDT2 82.8% vs 99.0%, excludes all designs on 2-3/5 ED seeds, 7x slower allocation).

Please respond in English with:
1. Deep mathematical & algorithmic root-cause diagnosis of (1)-(4) (verify directly against our committed code in s_hetmoo_2026/s_hetmoo_v4/ at 5a19d11!).
2. At least TWO concrete, lean, theorem-preserving v5 architectural solution paths (avoiding bloated heuristics!) that fix the receding-horizon block-opening/shadow-price formulation, the variance GP (beating Hom on ED/Microgrid and matching/beating SHetKG's 0.333 logvar3_rmse on HD-Spectral-30 at <150 s), the tilt/location coupling on HD-Skewed-20/ED, and 24D search — explicitly stating how Theorems 1-4 remain exact and airtight under each path.
3. Clear disposition of Ord vs tilt and Risk01, plus concrete falsification criteria on dev seeds 100..104.
4. Standard Dual-Model Convergence Declaration at the end (P0/P1/P2 tagged issues, new_direction_proposed, disagreement_status, goal_achieved, verdict).

# Tier-W Stage-2B milestone review — FH-HetKG v4

**Verdict — HOLD confirmation. Proceed to a controlled v5 development experiment.**

The v4 pilot establishes a credible computational architecture for FH-HetKG. It also exposes fundamental inconsistencies between the information an acquisition function assumes it will receive, the observations the controller purchases, and the posterior updates the surrogate actually performs.

I recommend retaining the finite-horizon research direction, the two-cover terminal utility, and the low-rank computational architecture. I would replace the current allocation and variance-estimation mechanisms before another full pilot.

## Deliverables

- FH_HetKG_v4_TierW_Review.md — Full mathematical review, source-level diagnosis, two v5 architectures, theorem statements and proof arguments, complexity analysis, and development falsification protocol.
- FH_HetKG_v4_TierW_Checks.py — Reproducible, read-only numerical audit against the pinned repository, including the newly identified mathematical defects.

I verified the six v4 Python files against the source manifest at [commit 5a19d11](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5a19d11f327197bbc83c4220b6b244f400639717). The recomputed build digest matches 4952013f…a76ff. All three attachments match their committed versions byte for byte.

The companion script passed all assertions. I did not independently re-merge the original HPC JSONL shards, rerun the optimizer, modify repository files, or access confirmation seeds.

---

## 1. Independent gate assessment

| Gate | Verified result | Verdict |
| --- | --- | --- |
| G1 | 13 failures, 8 clear passes, 1 unresolved comparison out of 22 | **FAIL** |
| G2 | 90.7981%, 99.0377%, 99.0107% | **FAIL at 300** |
| G3 | 25/73 joint inversions, 4/8 strict Gauss wins, null failure at 300 | **FAIL** |
| G4 | 113.8745 s versus 713.9749 s, 6.2698× speedup | **PASS** |
| G5 | Complete certified receipts and development-only panel | **Integrity PASS** |

The independent inversion count breaks down into eight Gauss, seven Hom, five FixedStage, three Unrep and two NoBasis inversions.

**There is also a mathematical obstruction to G3.** At HD-Skewed-20 B=300, both Full and Gauss have exactly zero CVR. Strict improvement over that frozen Gauss observation is impossible because CVR is nonnegative.

Keep G3 unchanged. Evaluate an honest same-build v5 Gauss ablation. If it again achieves zero CVR in any required cell, the strict comparison fails. No architectural proposal can guarantee passage through that outcome.

## 2. Root-cause diagnosis

### 2.1 Phantom blocks — confirmed, with a second distortion

The relevant implementations are [block_allocation.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/block_allocation.py) and [optimizer_v4.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/optimizer_v4.py).

Your diagnosis is correct. The current recurrence solves

$$
\max\left\{F(H),\max_{x,b}
\big[E_x(b)+F(H-b)\big]\right\}.
$$

The corresponding displacement cost

$$
C_H(b)=F(H)-F(H-b)
$$

is exact for a frozen problem allowing one opening against existing certification jobs. It omits the value of competing future openings.

When incumbent certification demand saturates at $h_0<H$, every opening block satisfying $b\le H-h_0$ is effectively free. The controller subsequently purchases only one observation.

I reproduced two additional consequences numerically.

| Deterministic probe | Result |
| --- | --- |
| Two competing openings at $b=1$ | 0.0712 versus **0.2754** |
| Same openings at $b=700$ | **0.6390** versus 0.5142 |
| One-draw opportunity cost at $H=127$, current dyadic grid | 0.078280 |
| Same problem, dense integer grid | 0.000843 |

The second experiment changes the selected action from **replicate 127** to **open 1**.

The irregular endpoint of the dyadic grid can therefore create excessive replication pressure as well as excessive opening pressure.

I revise my earlier whole-block recommendation accordingly. The capacity recurrence remains useful, but its continuation opportunities and execution commitment must be consistent.

### 2.2 Newly identified P0 — acquisition awards information that was never observed

This is the most consequential mathematical finding.

In _block_values(), v4 computes the component-wise optimal option value before averaging over the Gaussian and tilted observation models. The current value is subsequently subtracted using their mixed feasibility probability.

For an isolated unit-area rectangle, define

$$
v(p)=4[p-0.75]_+.
$$

With no information delivered, the implementation can award

$$
(1-w)v(p_0)+wv(p_1)
-v\big((1-w)p_0+wp_1\big)>0.
$$

For example, take

$$
p_0=0.60,\qquad p_1=0.90,\qquad w=0.5.
$$

The pinned implementation returns a **replication gain of 0.30** with zero within-model information and fixed objectives. I also reproduced a gain of 0.40 in a positive-covariance construction where attainable information tends to zero.

The acquisition effectively receives free knowledge of the latent model identity.

The correct common-outcome calculation is

$$
\pi_Y=\sum_m P(m\mid Y,\mathcal D)
P(F\mid m,Y,\mathcal D),
$$

followed by

$$
K=\mathbb E_Y[v(\pi_Y)]-v(\pi).
$$

Optimize admission once after conditioning on the actual observation.

**A further mismatch compounds this problem.** resolution() credits immediate variance-field learning, while the online continuous update leaves the within-branch variance field unchanged until rebuilding.

A deterministic scale-only probe returns credited resolution 0.4472 and acquisition gain 0.2341, even though the corresponding within-branch online scale update delivers zero movement.

Both defects can sustain excessive repeat incentives independently of padding.

### 2.3 Padded-reference replication — confirmed as an amplifier

The evidence rules out padding as a complete explanation.

| Observation | Implication |
| --- | --- |
| RZDT2 300 has 24 padded decisions across all five seeds | At least 131 of seed 102's 155 post-initial repeats occurred without padding |
| ED 800 has 174 padded decisions across all five seeds | Fewer than seed 101's 181 post-initial repeats alone |
| ED 800 has 37.6 mean post-initial repeats versus SHetKG's 34.2 | The allocation distribution is pathological despite an apparently adequate mean |
| Microgrid 800 Hom has 141.8 post-initial repeats versus Full's 126.6 | More replication can coexist with better performance |

The stored allocation histogram also lacks ordered site identities. It cannot establish that all reported repeats were consecutive observations of one design.

There is a further important Microgrid result.

| Microgrid 800 | Full | Hom |
| --- | --- | --- |
| HV | 0.009527 | **0.012973** |
| CVR | 0.5167 | **0** |
| Ordinary utility | 0.004519 | **0.008678** |
| Certified-only utility | **0.005312** | 0.003761 |
| No terminal eligible design | 2/5 | 3/5 |

Hom's advantage reverses under certified-only utility because fallback recommendations contribute substantially to its ordinary performance.

My recommendation is to **remove padded HV from all acquisition rewards**. A temporary expanded reference may generate search parents. Every opening and replication valuation must retain the physical reference.

### 2.4 Variance GP — structural misspecification confirmed

The implementation in [surrogate_v4.py](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/s_hetmoo_v4/surrogate_v4.py) confirms the fixed variance lengthscale and one-shot score-energy weighting.

Three qualifications matter.

- The continuous pilot has finite coefficient bounds, but they provide an impractically wide physical variance range.
- A negative cumulative score disables the heteroscedastic branch without directly transferring its extreme site precision into the separate null location state.
- The reported ordinal value of $-1.66\times10^{189}$ is a catastrophic finite numerical result. It is not itself floating-point infinity.

The decisive structural evidence comes from [the Spectral benchmark](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5a19d11f327197bbc83c4220b6b244f400639717/s_hetmoo_2026/benchmarks/synthetic_suite.py).

Its exact constraint log variance is

$$
\eta_3^*(x)
=2\log(0.042)+6.8c_1+9.6c_3+8.8c_6.
$$

It is linear in transformed coordinates. Its attainable centered half-range is approximately **8.4063**.

Consequently, a universal $\pm2.5$ log-variance restriction excludes part of the actual benchmark function. I favor your Option 1, sparse linear trend plus a low-rank nonlinear residual, using broad numerical safety limits.

The policy must learn relevance over all coordinates without access to the true generating modes.

### 2.5 Tilt regression — a directly verified mathematical bug

For the normalized tilt,

$$
g=z_\alpha+a+r(z-z_\alpha),\qquad
r=e^{\kappa/2},
$$

the observation law remains mathematically sound.

However, _update_tilt() integrates location uncertainty with the wrong attenuation when $r\ne1$.

Writing $h=v_\mu/\sigma^2$, the correct conditional event probability is

$$
P(Y>\tau\mid\mathcal D)
=\Phi\left(\frac{g}{\sqrt{1+r^2h}}\right).
$$

The current online update uses $\sqrt{1+h}$ in the denominator.

My direct numerical probe produced

| Quantity | v4 | Correct |
| --- | --- | --- |
| Integrated event probability | 0.094107 | **0.155028** |
| Log-slope derivative of the probit argument | 0 | **0.314245** |

I also found that the location and scale updates use prior-weighted component scores, whereas the predictive mixture likelihood requires outcome-dependent responsibilities.

These inconsistencies warrant correction before interpreting the spatial discrepancy norm as evidence against tilt.

On Skewed 500, Full loses both HV and utility in all five pairs, while its mean CVR is actually slightly better than Gauss by 0.000895. This is consistent with excessive exclusion or altered search trajectories. The existing aggregates cannot distinguish those mechanisms conclusively.

---

## 3. Two competing v5 architectures

### Route A — Recommended flagship

**Committed multiple-opening allocation with a sparse variance trend and jointly fitted signed tilt.**

#### Allocation

Use a short executable window

$$
h=\min\{H,8,\text{calls before scheduled interruption}\}.
$$

Price all integer durations $b=1,\ldots,h$ for both openings and existing sites.

Represent distinct contenders as jobs, including a zero-cost alternative. Solve

$$
F_j(c)=
\max_{a,b\le c}
\left\{G_{jab}+F_{j-1}(c-b)\right\}.
$$

Multiple openings now compete against each other and against replication.

The associated dual is

$$
U(\lambda)=\lambda h+
\sum_j\max_{a,b}\{G_{jab}-\lambda b\}.
$$

The selected first job receives all of its funded observations. Reprice after delivery.

When the physical eligible set is empty, Route A initially permits fresh-site discovery only, one call at a time. This restriction is deliberately falsifiable because it can starve sites requiring early certification.

#### Variance field

Use

$$
\eta(x)=T\left(
a+z_x^\top b+\tau_v\psi_\ell(x)^\top u
\right),
$$

with a sparse prior on $b$, a rank-24 Matérn residual orthogonalized against the linear trend, and one learned lengthscale.

Use a smooth numerical safety link

$$
T(t)=l+\operatorname{softplus}(t-l)
-\operatorname{softplus}(t-u).
$$

Replace cumulative unbounded selection log scores with a bounded proper predictive score,

$$
S(F,y)=\int
[F(t)-\mathbf1\{y\le t\}]^2\,dH(t).
$$

Its expected excess loss is exactly the integrated squared CDF discrepancy, and each score difference is bounded by one.

#### Tail and search

- Retain the normalized signed tilt with one intercept and one positive slope.
- Initially remove the spatial discrepancy field.
- Jointly iterate location, scale and tilt against one declared penalized or variational objective.
- Update the uncertainty directions credited by the acquisition.
- Maintain 640 proposals, replacing half the local ray quota with two-coordinate sparse oblique moves.

The portfolio DP costs $O(Jh^2)$. Low-rank sequential updates cost $O(p^2)$, with rebuild iterations costing $O(mp^2+p^3)$.

**Principal risk:** short commitment can destroy valuable early stopping opportunities.

### Route B — Adaptive stopping challenger

**Price the right to abandon an observation sequence explicitly.**

Let $L(s)$ denote attainable local terminal utility, and let $\lambda$ be the outside opportunity rate.

Define

$$
W_0(s;\lambda)=L(s),
$$

$$
W_j(s;\lambda)=
\max\left\{
L(s),-\lambda+\mathbb E_s W_{j-1}(s';\lambda)
\right\}.
$$

The associated local index is

$$
\lambda_i^*(h)=
\sup_{1\le T\le h}
\frac{\mathbb E_i[L(s_T)-L(s_0)]}
{\mathbb E_iT}.
$$

Here $T$ is an adaptive stopping time.

This directly rationalizes one-observation execution. A completed block and a contingent block are valued under different, explicitly defined experiments.

For the first implementation use a three-call horizon, small quadrature tree, and shortlisted candidates. Permit replication during physical-front emptiness only for physically in-box designs whose attainable information rate exceeds the best fresh-site rate.

The full competing architecture uses learned inducing-feature variance ARD and a one-way signed calibration fit that cannot feed back into Gaussian magnitude estimation.

Its local stopping complexity is approximately

$$
O\left(Jq^h\log(1/\epsilon)\right).
$$

**Principal risk:** the stopping approximation and frequent repricing may exhaust the runtime margin.

### Architectural comparison

| Component | Route A | Route B |
| --- | --- | --- |
| Capacity | Multiple committed jobs | Contingent stopping |
| Variance | Sparse linear trend plus residual | Learned inducing ARD |
| Tail | Joint normalized signed fit | One-way calibration |
| Empty physical front | Fresh discovery | Competitive in-box verification |
| Exact optimization result | Frozen integer capacity DP | Local optimal stopping |
| Main advantage | Simplicity and identifiable capacity | Flexible early abandonment |
| Priority | **Flagship** | Controlled challenger |

The v4 prediction component already costs 61.48 seconds on average at B=800. Increasing the entire prediction workload by 2.5× would imply approximately 206 seconds under linear scaling. Preserve the candidate budget initially.

The proposed v5 runtime target is 148 seconds, including rebuilding, online updates, allocation, candidate evaluation and simulation. This is an engineering budget awaiting measurement.

---

## 4. Theorems 1–4

Both architectures can preserve rigorous versions of the intended theory.

| Theorem | Exact result retained | Necessary qualification |
| --- | --- | --- |
| T1 | Normalized threshold-law sufficient statistics and prefix-locked self-normalized confidence bounds | Adaptive Laplace estimates require separate approximation analysis |
| T2 | Arbitrary-dependence set-coverage identity, two-cover bounds and isolated Gaussian option formula | Use valid pair-failure probabilities or conservative Fréchet bounds |
| T3 | Exact $D-I$ decomposition and frozen capacity optimization | Route A has exact integer optimization, Route B has exact local stopping under its specified experiment |
| T4 | Almost-sure finite-lattice recovery and finite-budget loss bound | Implement empirical consistency safeguards and a growing terminal shortlist |

A particularly useful strengthening for Route A is that the one-capacity LP relaxation can have at most one fractional job at an extreme point. Consequently,

$$
0\le\min_{\lambda\ge0}U(\lambda)-F_J(h)
\le
\max_j\left(\max G_j-\min G_j\right).
$$

This supplies an explicit, computable capacity-relaxation certificate.

For the flagship OR contribution, I would center the paper on the **predictable economic value of deferral versus early information**, retaining

$$
V_{ER}-V_{RE}=D-I.
$$

If each estimated contingent-plan value has uniform error at most $\epsilon$, the resulting order comparison has error at most $2\epsilon$. Its sign can therefore be certified whenever the estimated advantage exceeds that bound.

That creates a stronger research question than retrospectively explaining the disconnected-front result.

---

## 5. Disposition and development falsification

### Ord and Risk01

**Retire Risk01 from online allocation.** Its RZDT2 800 deterioration occurs even without terminal cap exclusion, indicating that it changes the sampling trajectory itself. Its allocation cost is 6.82× Full's.

**Archive Ord as a diagnostic challenger.** Its Microgrid and RZDT2 advantages justify preserving the evidence. Its unstable scale fit and continuous-versus-categorical information mismatch prevent its promotion to flagship.

**Keep signed tilt**, subject to successful correction and matched-history validation.

### Recommended experiment

Implement Route A first. Test Route B's stopping rule as the single competing allocation hypothesis with the same surrogate, candidates, physical reference and initial observations.

Then isolate the variance and tail alternatives using matched development histories before undertaking additional closed-loop comparisons.

| Required development result | Falsification condition |
| --- | --- |
| Spectral variance | RMSE above 0.35 at either budget or failure to match parent 0.333498 at 500 |
| Operational heteroscedasticity | Failure to exceed matched Hom in mean HV and utility on all six operational cells |
| Non-Gaussian calibration | Any failure of the unchanged eight strict Gauss comparisons |
| Disconnected recovery | Failure of G2 at any budget. The stronger research target remains ≥99% and five-island-pair recoveries per budget |
| Ablations | Any registered joint HV–utility inversion |
| Null | Absolute HV gap ≥1% or CVR >1% |
| Speed | Mean B=800 runtime ≥150 seconds or speedup below 4× |
| Integrity | Missing receipts, compromised isolation, or unresolved theorem or audit requirements |

The detailed report specifies matched-history counterfactual diagnostics, chronological trace requirements, and closed-loop comparisons.

**I would not authorize confirmation after v4.** Route A is my highest-priority architectural hypothesis, but the evidence does not yet establish that either route will meet all five gates. The zero-CVR obstruction makes any unconditional prediction of success particularly indefensible.

---

## Dual-Model Convergence Declaration

YAML

`P0:
  - P0-01: Acquisition credits unavailable model information and undelivered scale learning.
  - P0-02: Online tilt attenuation and curvature are mathematically inconsistent.
  - P0-03: G1, G2 and G3 remain failed. Confirmation is blocked.

P1:
  - P1-01: Single-opening capacity, endpoint distortion and execution inconsistency.
  - P1-02: Variance identification, numerical stability and tail feedback.
  - P1-03: Theorem scope, dependence certificates and recovery safeguards.
  - P1-04: Operational search effectiveness and v5 runtime remain unverified.

P2:
  - P2-01: Preserve ordered site-level allocation and posterior-update traces.
  - P2-02: Separate fallback utility, certified utility and timing attribution.

new_direction_proposed: yes
disagreement_status: partial_agreement_with_local_diagnosis
goal_achieved: no
verdict: HOLD_CONFIRMATION_PROCEED_V5_DEV_ONLY

recommended_flagship: Route_A_committed_multiple_opening_portfolio
competing_hypothesis: Route_B_adaptive_stopping
risk01_disposition: retire_online
ordinal_disposition: archive_diagnostic
blind_seeds_300_319: KEEP_SEALED`

FH_HetKG_v4_TierW_Review.mdFH_HetKG_v4_TierW_Checks.py

ChatGPT 可能会出错。请核查重要信息。
