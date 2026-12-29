05_plan_fidelity_and_integrity_audit(20261229-151713).md文档stage2a_r2_summary.json代码stage2a_r2_report.md文档

[Repository Context: Repo: [https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization) | branch: codex/shetmoo-stage3-20261124 | commit: 864bdb4c394757f5fbadde2b644191a04db2eddc | verified: https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/864bdb4c394757f5fbadde2b644191a04db2eddc]

Reusing our bound thread `or-hetmoo-code-gpt` for the **SCAP-HetKG Stage-2A-R2 (`SCAP_R2_Now.patch`) 200-run certified Slurm-lease pilot review** (dev seeds 100..104 strictly isolated; confirmation seeds 300..319 100% sealed).

**Repository & Pushed Commit**:
- Repo: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
- Pushed HEAD: `864bdb4` (build commit `c7c2621`, core source SHA-256 `36db81197412d0e56523f8d84195d1e405158bcb2c89909e933b22e8a2f70247`, `1,098 / 1,100` core physical LOC, `0` protected diffs, `116/116` `pytest -W error`, `16/16` Lean 4.37.1, independent read-only Codex audit `P0_COUNT = 0, PASS`).

**Attached**:
1. `05_plan_fidelity_and_integrity_audit.md` — Complete 20-cell Stage-2A-R2 vs R1 & frozen baselines comparison, exact `SCAP_R2_Gate.py` verdict, and 5 quantitatively verified forensic root causes (including Oracle Archive Feasible HVr vs Reported HVr autopsies, split-panel log traces, and R1-vs-R2 HPC infeasible counts).
2. `stage2a_r2_summary.json` — Certified 200/200 (40/40 shards, 0 errors) full summary.
3. `stage2a_r2_report.md` — Full report with mechanism telemetry.

**Headline Result**:
- `SCAP_R2_Now.patch` drove a strong, consistent improvement over R1 (`SCAP-A`: mean U_cov `+0.3756 -> +0.3939`, min LOSO `+0.0144`, Ops `+0.1064 -> +0.1199`, mean CVR `0.2244 -> 0.1452`, `Homo-Null-20` splits `80 -> 0/15`, positive-service baseline wins `5/17 -> 7/17`, `ED-300/500`, `Het-RZDT2` all 3 budgets with 15/15 dual-island, `Homo-Null-300`, `Microgrid-300` all winning, mean wall `32.1s`).
- **HOWEVER, BOTH `SCAP-A` (7/17 wins) and `SCAP-C` (5/17 wins, min LOSO -0.00066) FAILED `SCAP_R2_Gate.py` (`>= 12/17` hurdle)**, exposing 5 exact quantitative bottlenecks documented in `05_plan_fidelity_and_integrity_audit.md`:
  1. **Scale-fragile split E-value** (`gain = -156, -372` on `lr_mle = +38.8` when fresh 16-df panel shifts overall scale across active axes -> `0/5` splits on `Nonlin-300`, `0.2/run` on `Spectral`, `0–0.2` on `Microgrid`; we verified a Tonelli-valid proper discrete scale-mixture E-value `E_mix` satisfies `E[E_mix] <= 1` even under scale-dependent adversaries while rescuing `Spectral A101 o=2` from `-372.3` to `+11.83 > 9.57`).
  2. **Negative probit shift `b < 0` poisoning** (`beta = -0.60` on right-skewed `HD-Skewed-20`, `-0.64 / -1.09` on pure Gaussian `HD-Spectral-30`, lowering `z_*` from `1.645` to `0.56` and turning `pG = 0.489 -> p = 0.953`, generating `FP = 47–83` and `5.6` infeasible singletons/run!).
  3. **Constraint-blind proposal generation & slate screening (`ORACLE_ARCH_HV` ceiling gap)**: even an oracle knowing true feasibility of every visited site gets only `0.9449` on `HD-Nonlin-20 B=500` (vs `SHetKG 0.986`) and `0.8818` on `HD-Spectral-30 B=500` (vs `SHetKG 0.958`), because `proposals()` sweeps/perturbs the unconstrained front and `Policy.choose()` screens `by_cost` on unconstrained quadratic trend LCB while truncating `front` to 8 paid sites on the 16-slot `old` slate.
  4. **High-N GP mean posterior under-dispersion & selection bias** (`Homo-Null-20` drops `+0.5064 -> +0.4927 -> +0.4609` from B=300 to B=800; on `s104`, `id=141 n=8` has `sd_g = 0.013` vs sample-mean SE `0.0283` and `2.3 sigma` bias, `GP_g_z p90 = 1.89`).
  5. **`Microgrid-BESS-24` monotonicity inversion** (`+0.0049 -> +0.0033 -> +0.0007` from B=300 to B=800; `0` splits + flat `sv = 0.274` + `beta = +0.134` admitting `oos_v = 0.191` sites with `p = 0.975–0.995`).

Please reply in **English** with an *Operations Research* AE-level analysis:
1. Cross-examine all 5 root causes against the actual pushed code at `864bdb4` (and `s_hetmoo_cov` / `SHetKG` if helpful to diagnose the exact `0.04–0.08` HD discovery gap — strictly no cheating or benchmark-specific heuristics).
2. Propose **>= 2 concrete, principled, theoretically clean R3 architectural solutions** (keeping core `s_hetmoo_scap/` strictly `<= 1,100` physical LOC, zero cheating, zero benchmark branching, full compatibility with Theorems 1–4 + Lean 4.37.1 proofs) targeting **>= 13–15 / 17 positive-service wins**, monotonic improvement `B=300 -> 500 -> 800`, active valid heteroscedastic splitting, and decisive `NoCrossSiteVar` causal separation.
3. If you supply a recommended unified diff (`SCAP_R3.patch` <= 1,100 LOC) + deterministic checks + proof obligations for Theorems 1–4, attach them cleanly.

# SCAP-HetKG Stage-2A-R2 — Independent AE ruling

**Decision — HOLD Stage-2B. Retain SCAP-A as the incumbent, promote a redesigned SCAP-C to the leading R3 challenger, and authorize only a small development falsification first.**

I verified the pinned [commit 864bdb4](https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization/commit/864bdb4c394757f5fbadde2b644191a04db2eddc), reproduced the original gate, developed two alternative R3 patches, and executed **six original R2 replays plus 33 local R3 development and control trajectories**.

The most consequential finding is that discretionary cross-site variance learning and adaptive partitioning have substantially different empirical contributions. The current evidence makes this distinction essential to the *Operations Research* paper.

## Deliverables

| File | Contents |
| --- | --- |
| SCAP_R3_Review.md | Complete AE report, mathematical derivations, forensic findings, proof obligations and verification protocol |
| SCAP_R3.patch | Recommended immediate-policy candidate, 1,099 core LOC |
| SCAP_R3_Horizon.patch | Genuine horizon-sensitive alternative, 1,100 core LOC |
| SCAP_R3_Checks.py | Deterministic checks for the immediate candidate |
| SCAP_R3_Horizon_Checks.py | Deterministic checks for the horizon candidate |
| SCAP_R3_Evidence.zip | Complete reproduction package, both patches, checks, outcome gates, paired CSV, individual results and checksums |

The two patches are mutually exclusive alternatives against the same R2 commit.

---

## 1. Independent assessment of R2

The original gate reproduces exactly.

| Metric | SCAP-A | SCAP-C |
| --- | --- | --- |
| Mean $U_{\mathrm{cov}}$ | **0.39393** | 0.38432 |
| Operational mean | **0.11993** | 0.10832 |
| Mean CVR | **0.1452** | 0.1650 |
| Positive-service wins | **7/17** | 5/17 |
| Budget inversions | 7/13 | 5/13 |
| Original gate | FAIL | FAIL |

R2-A's improvement over R1-A is credible development evidence. It wins 13/20 cell means, with a mean improvement of 0.01829 and minimum leave-one-seed-out improvement of 0.01437. However, it wins only 52 of the 100 individual paired trajectories, with 47 losses and one tie.

### A new impossibility bound for R3

Write $h_D$ for normalized feasible coverage of all visited designs, $h$ for normalized feasible coverage of the report, and $b$ for failed-only coverage. Then

$$
H^\star-U_{\mathrm{cov}}
=
\underbrace{H^\star-h_D}_{\text{discovery}}
+
\underbrace{h_D-h}_{\text{omission}}
+
\underbrace{3b}_{\text{failed coverage}}.
$$

I computed the counterfactual in which every infeasible recommendation is perfectly eliminated while all currently reported feasible designs remain available.

| Route | Actual wins | Maximum wins from perfect pruning alone |
| --- | --- | --- |
| A | 7/17 | **11/17** |
| C | 5/17 | **8/17** |

Consequently, even a perfect correction of false-positive recommendations cannot achieve your 13–15/17 objective.

For A, the six remaining obstacles are Nonlin-300/500, Spectral-300/500, Skewed-300 and Microgrid-800.

The quantitative requirements are especially revealing.

| Cell | R2-A HV/HVr | Required at zero failed area | Required at current failed area |
| --- | --- | --- | --- |
| Nonlin-300 | .9291 | .9771 | .9936 |
| Nonlin-500 | .9466 | **.9857** | 1.0455 |
| Spectral-300 | .8673 | .9445 | .9933 |
| Spectral-500 | .8748 | **.9533** | 1.0118 |
| Microgrid-800 | .0114 | .0171 | .0275 |

**Discovery and admission must improve jointly.** Even Nonlin-500 HVr of .980 would miss the strongest frozen baseline with zero failed area.

---

## 2. Cross-examination of the five proposed root causes

### RC1 — Scale-fragile split evidence

**Confirmed. Adopt the proper scale mixture.**

I independently reproduced the rounded sufficient-statistic calculations.

| Panel | R2 statistic | Proper mixture | Unrestricted GLR |
| --- | --- | --- | --- |
| Spectral-101 | −372.30 | **11.8323** | 38.7777 |
| Nonlin-100 | −156.22 | −2.6451 | **1.4960** |

The second row establishes an important limitation. No mixture of constant child-variance alternatives can exceed the unrestricted GLR on that completed panel.

For balanced children with observed variance ratio $r$, the maximum statistic is

$$
2\log\Lambda_{\max}
=
K\log\frac{1+r}{2\sqrt r}.
$$

At $K=16$, clearing 9.575 requires $r>11.149$.

This is a serious structural power limitation for CAP. A moderate variance ratio can remain statistically invisible over the available replication budget.

The proposed patch therefore combines proper scale mixing, valid early crossing at completed-block prefixes, and a smooth C component capable of learning before the first accepted split.

### RC2 — Negative probit poisoning

**The mechanism is confirmed. Its contribution to terminal utility is overstated.**

I reran the full report DP on frozen R2 histories using

$$
p_i^{\mathrm{cap}}=\min(p_i,p_{G,i}).
$$

| R2 trajectory | Archive FP before → after | Original U | Capped U |
| --- | --- | --- | --- |
| Spectral A-100 | 47 → 28 | .45295 | .45295 |
| Spectral C-100 | 83 → 52 | .47766 | .47152 |
| Skewed A-100 | 20 → 10 | .56137 | .50613 |

**None of the six frozen-history cap interventions improved utility.**

On Skewed, the original report had CVR zero. The cap changed the selected designs and increased CVR to .10.

The negative shift is dangerous because it permits predictive improvement to relax physical admission. Nevertheless, archive classification accuracy and terminal coverage utility are distinct quantities.

### RC3 — Constraint-blind discovery

**Confirmed as a primary bottleneck.**

The pinned SCAP implementation loses useful information at three successive stages.

- Coordinate sweeps and local parents emphasize unconstrained objective improvement.
- Cheap screening drops the GP residual before candidate truncation.
- The paid planning slate can omit most reported frontier designs.

SHetKG additionally benefits from mixed feasible and exploratory parents, multidimensional moves, posterior candidate evaluation, broad paid-site consideration and standardized variance features.

There is another important discrepancy in R2-C. Its normalized DCT variance features receive the same ridge penalty as ordinary box coordinates. Under the continuous uniform-box reference, a spectral coordinate has variance $1/(12d)$. At $d=30,K=32$, its expected direct Gaussian information is approximately

$$
\frac{K}{24d}=0.0444,
$$

against a unit ridge penalty.

The redesigned C standardizes these coordinates before fitting. This gives the smooth component a meaningful opportunity to detect spectral heteroscedasticity.

### RC4 — High-budget GP under-dispersion

**The observed miscalibration is credible. The proposed kernel explanation remains unproven.**

A pooled GP can legitimately have smaller uncertainty than the raw site mean. On Homo-Null, the true constraint mean is already representable by the retained trend.

A more direct inconsistency is the use of a blended mean with an unblended GP uncertainty.

The patch retains the existing mean center and introduces the corresponding working mixture variance,

$$
s_i^2
=
w_i s_{\mathrm{GP},i}^2
+(1-w_i)\frac{\hat v_i}{n_i}
+w_i(1-w_i)(m_{\mathrm{GP},i}-\bar G_i)^2,
\qquad
w_i=\frac{16}{n_i+16}.
$$

On the frozen Homo-Null-800 seed 104 history, recomputing Gaussian admission with this spread improved utility from **.42736 to .45487**, reducing CVR from .14286 to .06667.

This spread is a working predictive model. A separate calibration diagnostic is required for frequentist claims.

### RC5 — Microgrid monotonicity inversion

**Confirmed, with stronger evidence of mean and variance misspecification.**

I reproduced the failed seed and performed independent post-trajectory training-law diagnostics.

| Site | Fitted mean | Diagnostic mean | Diagnostic SD | Training violation | OOS violation |
| --- | --- | --- | --- | --- | --- |
| 350 | 2.8882 | 3.1533 | .5167 | .1855 | .191 |
| 295 | 2.9748 | 3.2302 | .4557 | .1855 | .191 |

The working pooled noise SD was approximately .274.

Both designs were already problematic under the training distribution. A tail correction alone cannot reliably repair these simultaneous mean and variance errors.

One accounting correction also matters. Seed 102 consumed **163 discretionary revisit calls**. The reported 250 was the cell average.

---

## 3. Two concrete R3 architectures

Both implementations incorporate the following shared changes.

### Module 2 — Valid scale-mixture splitting

For frozen child forecasts $v_b$, fresh block contrasts $T_b$, degrees $k_b$, and $K=\sum k_b$, use

$$
E_{\mathrm{mix}}
=
\frac17\sum_{j=-3}^{3}
\frac{\prod_b f_{4^jv_b,k_b}(T_b)}
{\sup_{s>0}\prod_b f_{s,k_b}(T_b)}.
$$

Under a constant positive Gaussian null variance, each numerator divided by the true-null likelihood generates a nonnegative likelihood-ratio martingale. The proper mixture inherits this property. The maximized null denominator gives pointwise domination by that martingale.

Ville's inequality therefore permits early crossing with the existing error allocation.

The validity statement requires the conditional Gaussian null. Operational splitting remains exploratory under the current simulator assumptions.

### Module 2 — Redesigned HP variance model

Route A retains the harmonic-center CAP estimator.

Route C uses leaf intercepts and standardized, within-leaf-centered linear variance features,

$$
\eta_b=a_{\ell(b)}+\tilde z_b^\top\gamma,
$$

with objective

$$
\mathcal L=
\frac12\sum_b(k_b\eta_b+T_be^{-\eta_b})
+\frac12\|\gamma\|^2
+\sum_\ell(a_\ell+m_\ell e^{-a_\ell}).
$$

The Hessian is positive definite for positive centers. The resulting model has a unique minimizer and learns smooth variation even when the split test has insufficient power.

### Module 2 — One-sided predictive stress

Replace the signed global probit shift with an empirical upper-tail score using pre-block standardized singleton innovations.

$$
R_j=\frac{G_j-m_j}{\sqrt{\hat v_j+s_j^2}},
\qquad
q_t=\max\{z_{1-\alpha},\widehat Q_{1-\alpha}(R)\}.
$$

The implementation includes numerical safeguards, predictive Bernoulli expert weighting and the unchanged direct site guard.

The design score satisfies

$$
\tilde p_i
=
p_{G,i}+w_T\{\min(p_{G,i},p_{q,i})-p_{G,i}\}.
$$

This removes the negative-shift admission channel while keeping the prequential loss identity.

### Module 1 and Module 3 — Feasibility-aware search

The patches implement feasible-report parents, constraint-aware coordinate sweeps, optimistic marginal hypervolume screening, full GP reranking of 64 shortlisted candidates and an enlarged paid slate.

The final screening score is

$$
\operatorname{Score}(x)
=
p(x)\,\Delta HV\bigl(\hat\mu_f(x)-s_f(x);S_t\bigr).
$$

The terminal full-archive report remains unchanged.

### Architecture I — Immediate coverage KG

**1,099 LOC. Recommended initial candidate.**

This retains the immediate equal-cost coverage KG comparison while removing stale retained-plan substitution.

It has the lower observed CVR among the selected redesigned C trajectories.

### Architecture II — Full-allocation deletion priority

**1,100 LOC. Recommended horizon challenger.**

I found an additional structural issue in the acquisition logic. For a newly generated greedy allocation, the first selected action already maximizes the initial marginal gain. Reordering the allocation by that same initial gain generally returns the original first action.

Consequently, the immediate policy can be independent of remaining horizon for $H\ge2$, conditional on the same state and random draws.

The alternative patch selects the first funded block through

$$
a^\star=
\arg\max_{a\in\pi}
\frac{J(\pi\setminus\{a\})-J(\pi)}{r(a)}.
$$

It then compares equal-cost alternatives using the same funded continuation and common Gaussian scenarios.

A deterministic two-site witness produced a paid pair for horizons 2–8 and a fresh opening for horizons 9–15. The immediate policy selected the same paid pair throughout.

This establishes genuine horizon sensitivity.

---

## 4. Actual R3 development results

The following results come from selected local development cases. They are exploratory and cannot establish the 17-cell win count.

### Full-policy utility

| Case | R2-A | R3-A | R2-C | R3-C immediate | R3-C horizon |
| --- | --- | --- | --- | --- | --- |
| Nonlin-500/103 | .50335 | .41267 | .54134 | .51966 | **.55277** |
| Spectral-500/100 | .45295 | .48462 | .47766 | **.52105** | .52026 |
| Skewed-500/100 | **.56137** | .52920 | .48167 | .56043 | .55944 |
| Homo-Null-800/104 | .42736 | .45064 | .43760 | .52738 | **.53159** |
| Microgrid-800/102 | −.02849 | **.01542** | .01205 | .01075 | .00549 |

The Spectral result is particularly encouraging. Immediate C increased archive HVr from .89099 to .96262 and reported HVr from .88366 to **.96122**, with CVR .02564.

However, the sharpest result comes from the matched controls.

### Causal separation

| Selected-case average | Full minus same-route R2 | Full minus NoCrossSiteVar | Full minus NoSplit |
| --- | --- | --- | --- |
| Immediate A | −.00480 | −.00482 | .00000 |
| Immediate C | +.03779 | +.02106 | +.00239 |
| Horizon C | **+.04384** | **+.06899** | +.00031 |

The horizon C policy exceeded NoCrossSiteVar on all five selected cases.

Yet removing splitting while retaining the smooth variance regression produced nearly identical mean utility.

On Spectral, the horizon policy actually improved from .52026 to .52156 when splitting was disabled.

### Strongest hostile-referee objection

> The apparent contribution of adaptive partitioning may be attributable to standardized continuous variance learning, shared noise estimation and improved candidate generation.

This is now an experimentally supported objection.

**NoCrossSiteVar alone cannot establish the adaptive-partition contribution.** A matched unsplit C control is indispensable if the paper claims a partition-specific advantage.

---

## 5. Theorems 1–4 and Lean compatibility

| Result | R3 status | Required proof work |
| --- | --- | --- |
| Theorem 1 | Principal statement preserved | Retain the fixed-model discrepancy term and distinguish working mixture uncertainty from statistical confidence |
| Theorem 2 | Preserved under existing hypotheses | Replace the split proof with proper-mixture martingale domination and retain the smooth-fit discrepancy |
| Theorem 3 | Principal statement preserved | Replace signed-probit derivations with empirical stress scoring, prequential telescoping and direct guard soundness |
| Theorem 4 | Preserved | Maintain full-support mandatory sampling, bounded center blending, strict-antichain DP and coupled-stream assumptions |

Two limitations deserve explicit manuscript treatment.

First, fixed-depth partitioning and four retained variance coordinates do not guarantee uniform consistency of the shared variance surface. The site-level consistency argument remains available through diverging mandatory contrast counts and bounded sharing.

Second, almost-sure asymptotic recovery does not imply finite-budget monotonicity of realized utility. Monotonicity across 300, 500 and 800 must remain an empirical advancement requirement.

**Verification status**

- Both patches passed clean application and reverse checks.
- Core physical counts independently verified at 1,099 and 1,100.
- Both deterministic check suites passed with warnings treated as errors.
- Each suite includes 18 artificial end-to-end route/control cases and deterministic reruns.
- The existing Lean source is unchanged.

The complete production pytest and Lean 4.37.1 toolchains were unavailable locally. I have therefore not independently certified the modified build against those two release requirements. The existing R2 tests involving signed probit fields, C anchors and retained-plan behavior require appropriate migration.

---

## 6. Recommended Stage-2A-R3 decision contract

### Gate A — Short falsification before a full lease

Run both fixed C planners on six development cells using seeds 100–104.

| Cell | Minimum requirement |
| --- | --- |
| Nonlin-500 | Archive HVr ≥ .980, CVR ≤ .10 |
| Spectral-500 | Archive HVr ≥ .955, CVR ≤ .10 |
| Homo-Null-800 | CVR ≤ .10 |
| Microgrid-800 | Positive mean utility, CVR ≤ .25, service ≥ 4/5 |
| ED-300 | Utility ≥ .15, service 5/5 |
| RZDT2-300 | HVr ≥ .96, dual-island service ≥ 4/5 |

Include matched NoCrossSiteVar runs on the first four cells and unsplit replays wherever a split is accepted.

Stop a planner that fails this screen.

### Gate B — Full 200-run competing-route verification

Advance one architecture into the full A/C pilot.

| Criterion | GO requirement |
| --- | --- |
| Positive-service wins | **≥13/17**, stretch 15/17 |
| Original cell safeguards | All retained |
| Nonlin HVr | ≥.96/.98/.98 |
| Spectral HVr | ≥.96/.96 |
| Budget monotonicity | 13/13 nondecreasing adjacent mean-utility comparisons |
| Minimum LOSO gain over R2-A | Strictly positive |
| Gaussian heterogeneous constraint splitting | ≥5/25 histories across Nonlin and Spectral, both families represented |
| Null splits | ≤2 across 15 runs |
| Dual-island preservation | ≥4/5 at every budget |
| Mixture identity error | <$10^{-9}$ |
| Wall time | Mean ≤90 s, maximum ≤300 s |

The supplied outcome gates implement the summary-level requirements. The mechanism and raw-receipt checks remain separate release conditions.

### Gate C — Stage-2B causal contribution

I recommend the following proposed development thresholds.

$$
\overline{\Delta}_{\mathrm{Cross}}\ge .010,
\qquad
\min_{\mathrm{LOSO}}\overline{\Delta}_{\mathrm{Cross}}>0,
$$

across the 11 Nonlin, Spectral, Skewed and Microgrid cells, with at least seven positive cell means.

For a partition-specific scientific contribution, additionally require

$$
\overline{\Delta}_{\mathrm{Split}}\ge .003
$$

on the five Gaussian heterogeneous HD cells, positive leave-one-seed-out gains and improved forward contrast prediction.

If the first causal gate passes and the second fails, the defensible contribution becomes continuous cross-site variance learning under scarce replication.

---

## Final editorial recommendation

**Proceed with the redesigned C challenger and immediate-policy patch as the first falsification candidate. Keep the horizon patch as a matched architectural competitor.**

The redesigned C has already demonstrated a plausible route through the Spectral discovery ceiling. The horizon variant demonstrates stronger selected-case evidence for discretionary variance sharing, although its Microgrid CVR of .75 remains unacceptable.

The new results justify further development. They do not yet justify a 13–15/17 performance prediction or an adaptive-partition superiority claim.

No repository changes were pushed, no HPC lease was launched, and confirmation seeds **300–319 remained completely sealed**.

6 个文件

SCAP_R3_Review.mdSCAP_R3.patchSCAP_R3_Horizon.patchSCAP_R3_Checks.pySCAP_R3_Horizon_Checks.pySCAP_R3_Evidence.zip
