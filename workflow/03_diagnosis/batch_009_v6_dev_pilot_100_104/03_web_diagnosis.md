05_plan_fidelity_and_integrity_audit(20261227-140759).md文档V6_DEV_GATE_REPORT.md文档full_17cell_table(2).md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 5865618b7cfdc79cda472fe8cc6243f77a5500f4 | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/5865618b7cfdc79cda472fe8cc6243f77a5500f4]

Round 9 Tier-W Milestone Review — FH-HetKG v6 Stage-2D Certified Dev Pilot (1,215/1,215 runs, seeds 100..104; blind 300..319 100% sealed).

Reusing our canonical thread (`or-hetmoo-code-gpt`). We implemented your Round-7 `FH_HetKG_v6_Blueprint.md` verbatim into clean isolated `s_hetmoo_2026/s_hetmoo_v6/` (pushed commit `5865618`, audited v6 code commit `87b067a`, `V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`, 53/53 pytest PASS, independent read-only Codex audit P0=0, 0 diff across all 12 protected dirs), plus two pre-pilot forensic fixes logged transparently in Section 1 of the attached dossier:
1. Weak log-normal amplitude prior in `fit_kernel()` (`N(0, 3^2)` on `log sf`, `N(-2.5, 3.5^2)` on `log sl`, matching `SHetKG`) to prevent `exp(-12)` GP collapse on Microgrid.
2. Extending the exact `V[0,0,0]` marginal variance factor `fraction = sd^2 / (V[0,0,0] + sd^2)` to all pure Gaussian states (`not state.tail`).

Certified HPC breakthroughs (1,215/1,215 valid paired runs):
- `HD-Spectral-30`: PASS at BOTH budgets — physical `logvar3_rmse = 0.2357` (`B=300 <= 0.35`) and `0.2712` (`B=500 <= 0.33`, 19% better than `SHetKG 0.3335`), 5/5 spectral lock, 4/5 Gaussian auto-switch.
- `Homo-Null-20`: PASS at BOTH budgets — `0.98%` / `0.36%` HV gap, `0.0000%` CVR.
- `G4`: PASS + tighter `<100 s` target — `73.66 s` (`9.69x` faster than `SHetKG`).
- `Microgrid-BESS-24 B=800`: Fallbacks `3/5 -> 0/5`, CVR `0.483 -> 0.090`, HV `0.0058 -> 0.01334`, `U_beta` `0.0011 -> 0.00871` (beats ALL 5 external baselines & `FixedStage`; `s=100` hit `0.0230 / 0% CVR`). And `OptAnchor` crushed `Microgrid B=300` (`0.01067 / 0.20 CVR / U=0.00694`) and `Het-RZDT2 B=500/800` (`99.20% / 99.16%, 0% CVR, 5/5 both islands!`) and `ED` (`0.486 / 0.542 / 0.555, CVR 0.071`).

However, four sharp regressions occurred in flagship `FH-HetKG` (detailed with per-seed HPC traces and code refs in the attached dossier):
1. Severe `ED-Staff-24` regression vs v5 (`0.409/0.553/0.578` -> `0.217/0.352/0.439`, `operational_Hom = 1/6`), `m0` deterministic-cost non-convergence (`3..23` failures/run), `m2.sl` shrunk `3.12 -> 0.076`, `s=102` overconfident `0.000 / 1.00 CVR`, and 73-86% early recourse shrinking.
2. `Het-RZDT2` left-island loss (`67.0%/75.0%/74.9%`, 2/5 islands) under `recourse` even though left island was admitted at `t=31` (vs `OptAnchor 99.2%, 5/5` and `Commit 91.3%, 4/5`), plus local-vs-HPC BLAS sensitivity.
3. `Microgrid B=800` over-replication (`nrep=435`, `s=101: 66x8 = 528` calls, `s=103: 58x8 = 464` calls) starving 24D exploration vs `s=100` (`4x8`, `HV=0.0230`).
4. `36/73` ablation inversions (`FixedStage` won 12 cells, `Hom` 10, `Gauss` 9) and `switch_tilt` flipping OFF on 2/5 `HD-Skewed-20 B=500` seeds while `AlwaysTilt` hit `0.9762 / 0.0000 CVR` AND still passed `HD-Spectral-30` (`0.2673`) and `Homo-Null-20` (`0.9550 / 0% CVR`).

Please inspect the attached 3 files and the pushed commit `5865618` on GitHub (`s_hetmoo_2026/s_hetmoo_v6/`), verify root causes rigorously (with a reproducible Python check script if helpful), and propose >= 2 lean, theorem-preserving v7 architectural paths that preserve every v6 PASS while closing G1, G2, and G3 cleanly with zero heuristics or cheating. Reply strictly in English and conclude with the standard Dual-Model Convergence YAML block.

# Round 9 Tier-W Milestone Review — FH-HetKG v6

**Verdict — HOLD confirmation. Proceed with a focused v7 redesign.**

The v6 pilot establishes genuine advances in variance estimation, null-model robustness, physical-front entry and computational efficiency. However, my independent examination uncovered a more fundamental mathematical issue in the recourse formulation than the four regressions identified in the dossier.

The central opportunity for v7 is to develop **finite-horizon optimal stopping for frontier certification under an integer-valued opportunity cost**. This offers a sharper *Operations Research* contribution while addressing the conflicting allocation failures.

## Review deliverables

I prepared the full mathematical review, executable checks and supporting replay evidence.

| File | Contents |
| --- | --- |
| FH_HetKG_v7_TierW_Review.md | Complete 7,240-word review, derivations, two architectures, theorem ledger and falsification protocol |
| FH_HetKG_v7_Checks.py | Standalone source-integrity, gate-recalculation and mathematical verification script |
| FH_HetKG_v7_Verification.zip | Complete verification package containing 34 files, including numerical counterexamples, instrumented development replays, test logs and reproduction instructions |

I inspected the [pinned v6 source](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/tree/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6) and verified the three attachments against their committed counterparts. No repository changes, new operational OOS evaluations or blind-seed runs were made.

---

## 1. Independent audit findings

### 1.1 Gate reconstruction

I reproduced the six-module source digest, checked all 705 new development identities, 243 populated method cells and 226 published paired contrasts.

| Controller | G1 /22 | G2 /3 | Inversions /73 | Strict Gauss /8 | Operational Hom /6 | Spectral | Null | B800 seconds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Full | 9 | 0 | 36 | 4 | 1 | PASS | PASS | 73.66 |
| Commit | 7 | 0 | 27 | 2 | 1 | Partial | FAIL | 61.44 |
| AlwaysTilt | 6 | 0 | 34 | 3 | 1 | PASS | PASS | 63.50 |
| OptAnchor | 12 | 2 | 15 | 4 | 4 | FAIL | Partial | 80.39 |

The alternative rows are diagnostic comparisons against the existing v6 controls. A future flagship must face its own same-build ablations.

Three corrections are important.

- The precise inversion decomposition is **11 FixedStage + 10 Hom + 9 Gauss + 6 Unrep = 36**. The dossier's 12 FixedStage count is incorrect.
- G5 remains **PENDING** according to the committed gate report.
- The archived independent final audit recorded one P0, subsequently downgraded by the PI to P2. The accurate historical description is an effective post-triage pass. I reproduced the residual numerical counterexample.

I also obtained **52/53 pytest passes on two local numerical environments**, including one using the manifest's NumPy and SciPy versions. The failure concerns a fitted-state constant in the rare-continuation fixture. Independent reintegration of the actual fitted state agreed with the implemented continuation to within $2\times10^{-13}$. This supports a fixture portability issue.

GitHub contains 64 of 65 registered source-manifest files. The missing engineering_cases/ed24_pilot_summary.json is explicitly ignored by the repository. The private raw HPC shards were unavailable, so I could verify published aggregates and receipts without independently re-merging the original trajectories.

### 1.2 Even an oracle combination of existing arms fails

Taking the best mean HV among Full, Commit, AlwaysTilt and OptAnchor separately in every cell still misses six necessary conditions.

| Cell | Best available HV | Required comparator |
| --- | --- | --- |
| ED 300 | .486302 | ≥ .527865 |
| ED 500 | .541774 | ≥ .575788 |
| ED 800 | .555309 | > .617603 |
| Microgrid 500 | .011233 | ≥ .013096 |
| Microgrid 800 | .013340 | ≥ .017144 |
| Het-RZDT2 300 | .911406 | > .930591 |

**Consequently, promoting OptAnchor, AlwaysTilt or a combination of existing controllers cannot resolve the empirical problem.** A substantive architectural improvement is necessary.

---

## 2. Root-cause diagnosis

### 2.1 ED regression — the amplitude-prior explanation is incomplete

I conducted matched-prefix experiments on all five ED seeds at $t_0=36$, changing individual amplitude penalties while retaining the remaining v6 fitting machinery.

| Intervention | Mean constraint $s_l$ | Mean maximum in-box $\pi$ | Initially eligible |
| --- | --- | --- | --- |
| v6 | .06123 | .48466 | 1/5 |
| Remove linear penalty | .0002035 | .48544 | 1/5 |
| Remove Matérn penalty | .06142 | .48065 | 1/5 |
| Remove both penalties | 2.81288 | .13452 | 0/5 |
| Total-amplitude penalty | 1.04530 | .45560 | 1/5 |
| OptAnchor | .05849 | .57367 | 2/5 |

**Removing the linear-amplitude prior alone drives the linear coefficient to its lower bound on all five seeds.** Removing both penalties restores a large linear coefficient but worsens initial feasibility estimates on these histories.

The prior-only causal interpretation is therefore unsupported. The likelihood geometry, component confounding, amplitude bounds and initial noise estimates interact.

I recommend parameterizing the kernel by total variance and composition,

$$
K=A\left[(1-w)K_{5/2}
+w\frac{XX^\top}{dc}\right],
\qquad
\log A\sim N(0,9),\quad w\in[0,1],
$$

where $c=E\|x\|^2/d$ under the fixed design measure.

Protect total signal against collapse while allowing either component to dominate. Include boundary models explicitly.

#### Deterministic cost requires a separate observation model

The [v6 surrogate](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py#L986) initializes exact-zero SSE cases with a positive noise assumption.

For a genuinely deterministic response, use exact paid-site interpolation, zero replication information and no variance GP. Retain epistemic uncertainty at unobserved sites. A black-box implementation must distinguish deterministic responses from rounded or clamped noisy observations.

I also found within-site ED objective-two/constraint correlations of **.824 and .839** under the two anchor designs. This makes the independence approximation a material unresolved modeling assumption.

#### ED seed 102 cannot explain the whole regression

Replacing its zero HV with the best observed Full seed's .675 raises the mean only to **.57399**.

With the other four seeds fixed, seed 102 would need HV exceeding **.89305** to beat BoTorch.

Furthermore, substituting the delivered first-probe feasibility update for the projected update changed just **1/680** decisions in my local ED-102 replay.

The evidence points toward broader model and design deficiencies. The available results cannot support a defensible percentage attribution among amplitude, deterministic-cost fitting, variance selection and recourse.

### 2.2 RZDT2 — discovery succeeds while certification collapses

The exact chance constraint is

$$
.04-(u_0-.5)^2+
1.644853627(.015)e^{2(1-u_0)+.5u_2}\le0.
$$

The true feasible coordinate geometry is substantially narrower than the mean-based .30/.70 description.

- Left region contains **84** feasible coordinate pairs out of 10,201.
- Right region contains **2,104**.
- The possible first-coordinate indices are 0–4 and 78–100.

My local B800 seed-102 replay yielded the following diagnostic.

| Quantity | Farthest | OptAnchor |
| --- | --- | --- |
| First left admission | 31 | 31 |
| Left discretionary calls | 74 | 478 |
| Reviews retaining a left admission | 26/353 | 411/449 |
| True feasible, physically in-box left sites | 11 | 49 |
| Also model-eligible | **0** | **49** |
| Maximum feasibility among those sites | .3844 | .9986 |
| Returned true left-front sites | 0 | 1 |

This directly establishes a **belief-retention failure** on the reproduced trajectory.

The six initial duplicates also account for essentially **100% of initial pure-error degrees of freedom**. Their effect on variance identification can therefore be enormous despite their small fraction of the final budget.

OptAnchor has a principled integrated-information objective,

$$
\Delta(x)=\frac{x^\top CMCx}{2+x^\top Cx}.
$$

Nevertheless, its Spectral errors of approximately .4600/.3348 and null-500 CVR of 1.429% exclude unconditional promotion.

For Microgrid 800, even replacing one OptAnchor seed's CVR of one by zero could only reduce the mean from .40 to .20. The available aggregates cannot identify seed 102 as the exclusive cause.

I propose a response-independent minimax compromise between geometric coverage and integrated variance information, specified fully in Section 6 of the report.

### 2.3 Microgrid and RZDT2 share an integer opportunity-cost problem

The current continuation comparison is effectively

$$
g_{jb}(Z)-g_{j1}(Z)
\ge F_{-j}(7)-F_{-j}(8-b).
$$

When profitable alternatives require eight observations, the first probe eliminates those alternatives from the remaining seven-call window. The apparent opportunity cost of completing the current job can become extremely small.

When many profitable one-call alternatives exist, the same comparison produces expensive continuation and premature abandonment.

My local Microgrid decomposition confirms that much of the concentration precedes the recourse decision.

| B800 replay | Eight-call jobs | Opening / repeat | Already sole-funded at eight |
| --- | --- | --- | --- |
| Seed 101 | 66 | 41 / 25 | **64** |
| Seed 103 | 69 | 67 / 2 | **68** |

Correcting only the first-probe feasibility margin actually increased the summed counterfactual durations on both visited histories.

This rules out a simple recourse correction or replication cap as a complete solution.

FixedStage also changes initialization, triplication and final replication scheduling. Its 11 wins cannot be attributed exclusively to $b=1$.

### 2.4 Three hidden mathematical discrepancies

These are the most important independent findings of this review.

#### A. The projected feasibility innovation can have the wrong sign

The [optimizer](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/optimizer_v6.py#L485) uses a monotone favorable innovation,

$$
Z=\Phi^{-1}(1-F_-(Y)),\qquad
q_1=\frac{q+\rho Z}{\sqrt{1-\rho^2}}.
$$

However, the Gaussian scale score includes

$$
u_h=
\frac12T'(h)\frac{\sigma^2}{v+\sigma^2}
\left[\frac{(Y-m)^2}{v+\sigma^2}-1\right].
$$

An unusually favorable observation may raise inferred variance sufficiently to reduce chance feasibility.

My executable counterexample produces both decision reversals.

| Standardized residual | Projected $\pi$ | Updated $\pi$ | Duration reversal |
| --- | --- | --- | --- |
| −3 | .81148 | .01076 | 8 → 1 |
| +1 | .22959 | .39170 | 1 → 8 |

I withdraw the monotone shortcut from my Round-7 recommendation.

#### B. Five-node quadrature can cross the admission threshold

A constructed Gaussian state gives

$$
\pi_{\mathrm{GH5}}=.766667,\qquad
\pi_{\mathrm{integrated}}=.503581.
$$

The current approximation can admit a site that should fail the .75 threshold.

However, my nine deeper local replays showed zero terminal eligibility changes under a 40-node sensitivity check. This is a genuine numerical defect whose contribution to the reported operational failures remains unproven.

#### C. The recourse approximation can exceed a mathematical upper bound

For a known unit-area Gaussian example, the [three-node recourse calculation](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/blob/5865618b7cfdc79cda472fe8cc6243f77a5500f4/s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py#L521) gives

| Quantity | Value |
| --- | --- |
| Static portfolio | .658380 |
| Independently integrated recourse | .685566 |
| Valid continuous upper bound | .717243 |
| **v6 recourse estimate** | **.907190** |

Three of 382 ordinary probes in my local RZDT2-100 replay also exceeded the applicable upper check, although by much smaller amounts.

This is my **P0 scientific-claim blocker**. Exact realized branch optimization does not certify an approximate ex-ante integral or equivalence to the delivered filter.

---

## 3. Recommended v7 architecture — Path A

### Adaptive certification stopping against the integer portfolio

Retain the maximum individual job length $h=8$. Separate it from the capacity used to price alternatives.

$$
H=\min(2h,\text{remaining calls to the next hard boundary}).
$$

This permits two full verification jobs to coexist in the opportunity calculation whenever sufficient budget remains.

### 3.1 Use one common observation experiment

Represent each local latent posterior by positive weighted states $(\theta_\ell,w_\ell)$ with observation-category probabilities $a_{\ell k}$.

For observed category counts $n$,

$$
w_\ell(n)\propto w_\ell\prod_k a_{\ell k}^{n_k},
$$

$$
P_k(n)=\sum_\ell w_\ell(n)a_{\ell k},
\qquad
\pi(n)=\sum_\ell w_\ell(n)c_\ell.
$$

The observation partition is frozen before sampling. Planning and execution use the same partition. The production filter continues receiving the complete raw observations.

Define the physical local utility

$$
L_j(n)=A_{-j}(\bar f_j(n))
\frac{[\pi(n)-(1-\beta)]_+}{\beta}.
$$

Here $A_{-j}$ is the incremental physical rectangle area. It remains zero outside the physical reference.

**No padded reference, replication bonus, island-specific rule or forced minimum block is introduced.**

### 3.2 Exact finite stopping recursion

Let $F_{-j}(c)$ denote the exact integer portfolio value excluding job $j$. After $t$ observations,

$$
S_j(n)=L_j(n)-L_{j0}+F_{-j}(H-t).
$$

The optimal continuation satisfies

$$
\boxed{
V_j(n)=
\max\left\{
S_j(n),
\sum_kP_k(n)V_j(n+e_k)
\right\}.
}
$$

At $t=h$, stopping is mandatory. The initial probe value is

$$
Q_j=\sum_kP_k(0)V_j(e_k).
$$

This preserves the option to learn following unfavorable first observations and allows abandonment after any later observation.

The exactness claim applies to the specified frozen finite experiment. The full raw-data GP and continuously replanned optimization remain approximations requiring separate qualification.

### 3.3 Computational and mathematical verification

With three observation categories and eight draws, the recombining state space contains only

$$
\binom{11}{3}=165
$$

states, compared with 9,841 ordered tree nodes.

My verification script produced:

| Policy | Constructed experiment value |
| --- | --- |
| Static portfolio | .589461 |
| One-probe recourse | .605684 |
| **Adaptive stopping** | **.679247** |
| LP upper bound | .688165 |
| Difference from exhaustive enumeration | **0** |

For $J$ jobs, $L$ latent nodes and $K$ categories, the principal complexity is

$$
O\!\left(
JLK\binom{h+K}{K}+JHh+JH^2
\right).
$$

The existing pooled timing leaves 26.34 seconds of additional capacity under the 100-second target. The proposed computation requires vectorized tables and cached outside-price curves. Its actual runtime remains to be measured.

---

## 4. Competing v7 architecture — Path B

### Two-site contingent portfolio allocation

Path B tests whether premature concentration on one candidate is the dominant failure.

Purchase one observation from each site in a predetermined set $P$, where $1\le|P|\le2$. Then solve

$$
\boxed{
Q(P)=E\left[
\max_{\sum k_i\le H-|P|}
\left\{
\sum_{i\in P}g_{i,1+k_i}(Z_i)
+
F_{-P}\left(H-|P|-\sum_i k_i\right)
\right\}
\right].
}
$$

Each $k_i$ is bounded by $h-1$.

The controller can inspect a competing design before allocating a long verification block. This directly targets the Microgrid concentration problem.

My implementation checked **1,600 conditional branches** against exhaustive enumeration.

- Maximum numerical discrepancy was $8.88\times10^{-16}$.
- The maximum observed benefit from permitting a second probe was .050079 in the generated test tables.
- The one-fractional-job LP certificate remained valid for the residual incremental allocation.

| Property | Path A | Path B |
| --- | --- | --- |
| Primary mechanism | Repeated stopping | Alternative-site information |
| Noisy island retention | Stronger hypothesis | Secondary |
| Competing long jobs | Improved outside pricing | Directly observes rivals |
| Main risk | Underprices rivals' adaptive options | Pays unnecessary second probes |
| Computational burden | Moderate | Higher |
| Recommendation | **Flagship** | **Controlled challenger** |

There is no general dominance theorem between these two policy classes.

---

## 5. Replace hard tail switching with a single normalized predictive law

The two negative HD-Skewed scores do not establish that Gaussian forecasting is superior.

For forecasts $N,T$, indicator $I$ and true conditional probability $P$,

$$
(I-N)^2-(I-T)^2
=(P-N)^2-(P-T)^2+2(T-N)(I-P).
$$

The last term is a martingale difference under predictable forecasting.

I replayed the two problematic development seeds and evaluated the synthetic truth retrospectively.

| Skewed B500 | Realized score difference | Predictable drift | Realized innovation |
| --- | --- | --- | --- |
| 103 | −.04519 | **+.07155** | −.11673 |
| 104 | −.15403 | **+.08279** | −.23682 |

Both local trajectories had positive cumulative conditional drift for tilt despite ending with negative realized scores.

AlwaysTilt's operational failures are also compatible with the reported final tilt flags. The early model histories, sampled designs and cumulative variance evidence differ before the terminal rebuild.

### Proposed correction

Let

$$
p_\lambda=(1-\lambda)\Phi(z)+\lambda\Phi(g),
$$

and define one normalized density

$$
f_\lambda(y)=f_N(y)
\frac{p_\lambda^e(1-p_\lambda)^{1-e}}
{\Phi(z)^e\Phi(-z)^{1-e}},
\qquad e=\mathbf1\{y>\tau\}.
$$

At scheduled rebuilds estimate the predictive weight using accumulated proper-score regression,

$$
\lambda_t=
\Pi_{[0,1]}
\frac{\sum_{s<t,l}w_l\Delta_{sl}(I_{sl}-N_{sl})}
{\sum_{s<t,l}w_l\Delta_{sl}^2}.
$$

The endpoint forecasts must share a common latent predictive state for this interpolation identity. Continue maintaining independent Gaussian and tilt competitors for scientific comparison.

The complete report gives the marginal-location correction, compression proof, zero-tilt limit and required Fisher-information consistency tests.

**Neither AlwaysTilt nor unconditional Gaussian switching should become the flagship.**

Strict 8/8 superiority remains an empirical requirement. It cannot be guaranteed mathematically, particularly if the honest Gauss comparator attains zero CVR.

---

## 6. Theorem preservation

| Theorem | Required v7 treatment |
| --- | --- |
| **T1 — Compression and inference** | Exact Gaussian sufficient statistics plus exceedance counts under the normalized law. Freeze the separate confidence feature map and retain prequential score history. |
| **T2 — Physical reporting** | Preserve the two-cover recurrence, strict reference and eligibility rule. Evaluate the Fréchet certificate on the actual returned path. |
| **T3 — Deferral** | Preserve $V_{ER}-V_{RE}=D-I$ under matched experiments. Add the exact finite stopping or paired-probe result with its own LP bound. |
| **T4 — Consistency** | Retain independent full-support audits, empirical safeguards, growing shortlist and the original finite-budget error decomposition. |

The strongest publication strategy is to distinguish the existing analytical results from the additional exact finite-experiment optimization theorem. This prevents numerical approximations, candidate screening and replanning from inheriting unjustified global optimality claims.

---

## 7. Development authorization and falsification

I recommend one tightly controlled v7 development cycle.

1. **Repair mathematical coherence first.** Require all admission, scale-information, recourse-bound and rare-tail witnesses to pass against their intended experiments.
2. **Identify the ED mechanism.** Cross the kernel parameterization and deterministic-response treatment before enabling variance fields individually.
3. **Compare A and B under identical inference.** Cross both anchor designs and separately evaluate $H=h$ versus $H=2h$.
4. **Freeze one flagship before the complete development panel.** Preserve honest same-build ablations and every original acceptance condition.

The promotion requirements remain unchanged.

| Requirement | Acceptance |
| --- | --- |
| G1 | 22/22 |
| G2 | All budgets exceed .92 and all registered comparators |
| G3 joint inversions | 0/73 |
| Strict Gauss | 8/8 |
| Operational Hom | 6/6 |
| Homo-Null | Both gaps below 1%, CVR ≤1% |
| Spectral RMSE | ≤.35 / ≤.33 |
| G4 | Original gate plus pooled mean <100 seconds |
| G5 | Complete independent sign-offs |

**My recommendation is Path A as the flagship and Path B as the sole architectural challenger.** The preliminary mathematical checks support both recursions. No v7 empirical gate pass has yet been established.

The blind split should remain sealed.

## Dual-Model Convergence Declaration

YAML

`p0_count: 1
p0:
  - "P0-01 Continuous recourse exactness and equivalence to the delivered site update are unsupported."

p1_count: 6
p1:
  - "P1-01 Repeated scale information and the marginal zero-tilt limit require a common experiment."
  - "P1-02 Admission integration can cross the physical eligibility threshold."
  - "P1-03 ED deterministic cost, trend and uncertainty calibration remain unresolved."
  - "P1-04 Anchor sensitivity, retention and displaced opportunities need matched tests."
  - "P1-05 Tail selection and strict Gauss superiority remain unverified."
  - "P1-06 Source reconstruction, fitted fixture portability and trajectory divergence remain open."

p2_count: 2
p2:
  - "P2-01 Singleton deletion at zero baseline can underflow."
  - "P2-02 Correct the inversion split and distinguish first hits from retained certification."

new_direction_proposed: true
recommended_flagship: V7_ADAPTIVE_CERTIFICATION_STOPPING
competing_hypothesis: V7_TWO_SITE_CONTINGENT_PORTFOLIO
disagreement_status: "Partial agreement. The regressions are genuine. Prior-only, abandonment-only and unconditional OptAnchor or AlwaysTilt remedies are unsupported."
goal_achieved: false
verdict: HOLD_CONFIRMATION_PROCEED_V7_DEV_ONLY
blind_split: KEEP_300_319_SEALED`

FH_HetKG_v7_TierW_Review.mdFH_HetKG_v7_Checks.pyFH_HetKG_v7_Verification.zip
