# Independent forensic audit — FH-HetKG v5

## Verdict — **PASS** (`P0 Count: 0`)

Both Round-5 P0 implementation defects are resolved under the specified acquisition and covariance-update contracts. I found **three P1 issues** that warrant attention before scientific acceptance.

The independent test suite passed **25/25**, with zero warnings. All verification was local and read-only. No repository files were modified, no cluster jobs were submitted, and no blind seeds were accessed.

## P0 Findings

**None.**

### Round-5 P0-01 — RESOLVED

- Acquisition uses one predictably selected model. There is no component-wise averaging of separately optimized acquisition values.
- Independent four-dimensional probes returned exactly `0.0` repeat gain for both \(J=0\) and \(V_{\rm upd}=0\), with known objectives.
- Location, scale, tilt and FITC site residuals receive online covariance updates. Across Gaussian and tilted probes, including an active heteroscedastic branch, the maximum discrepancy between delivered and predicted posterior covariance was \(5.56\times10^{-17}\).

The independent vanishing-information probe produced:

| Information multiplier | Maximum repeat gain over \(b=1,\ldots,8\) |
|---:|---:|
| \(10^{-4}\) | 0.010093402 |
| \(10^{-8}\) | 0.000100953 |
| \(10^{-12}\) | 0.000001010 |
| \(10^{-16}\) | 0.000000010 |
| 0 | **0.0** |

Scaling either \(J\) or \(V_{\rm upd}\) gave identical results.

Evidence — `allocation_v5.py:108–141,204–221`, `surrogate_v5.py:598–704,797–802,974–993`.

### Round-5 P0-02 — RESOLVED

The online event calculation correctly implements

\[
D=1+r^2h,\qquad
\partial_\kappa\frac{g}{\sqrt D}
=\frac{r(z-z_\alpha)}{2\sqrt D}
-\frac{gr^2h}{2D^{3/2}}.
\]

The original counterexample now gives probability `0.15502792` and derivative `0.31424515`. My independent finite-difference sweep had maximum derivative error \(3.23\times10^{-11}\).

The smooth variance link and its derivative propagate through REML, variance fitting, joint fitting, observation information and acquisition. Individual prequential score differences are bounded in \([-1,1]\).

Evidence — `surrogate_v5.py:30–38,164–177,331–395,420–428,490–505,546–556,628–673,851–866`.

## P1/P2 Findings

### P1-01 — Cut variance matching sometimes has no feasible solution

**Location:** `surrogate_v5.py:904–961,988–990`.

The common-outcome construction correctly couples magnitude and sign updates. However, the inversion requires

\[
v_{\rm move}\leq\pi(1-\pi).
\]

The implementation bisects without checking this condition.

Independent `FH-HetKG-Cut` replays at \(B=300,\ s=100\) found:

| Problem | Prediction rows | Maximum absolute martingale drift | Infeasible matches¹ |
|---|---:|---:|---:|
| ED-Staff-24 | 223,222 | 0.038113 | 0 |
| Microgrid-BESS-24 | 260,482 | 0.091293 | **61** |

¹ Excess above the attainable variance by more than \(10^{-6}\).

A deterministic Microgrid reproduction, candidate 542 in the 640-site pool after 77 allocation decisions, produced:

- \(\pi=0.90825937\)
- \(\mathbb E[\pi_Y]=0.82480980\)
- \(v_{\rm move}=0.08992429\)
- Maximum attainable variance \(=0.08332429\)
- Returned \(\rho^2=0.99999976\)

The projected unit-area option was `0.908157`, compared with `0.734214` from the same common-outcome quadrature.

**Severity:** P1. All predictions remained finite, and none of the 61 infeasible matches was selected in this replay. The defect affects the Cut diagnostic’s interpretation.

**Action:** Detect unattainable moments, use the common-outcome payoff directly in those cases, and summarize drift and unmatched counts in the analyzer.

### P1-02 — Online tilt covariance contracts even when the tilt mean step is rejected

**Location:** `surrogate_v5.py:638–645,662–704`.

The filter applies the covariance contraction before its tilt line search. When all 14 backtracking attempts fail, it sets the tilt mean increment to zero while retaining the covariance reduction.

Independent active-model measurements at \(B=300,\ s=100\):

| Problem | Rejected tilt mean updates |
|---|---:|
| ED-Staff-24 | 117/264 |
| Microgrid-BESS-24 | 195/264 |

**Deterministic reproduction:** Reuse the tilted fixture at `test_fh_hetkg_v5.py:47–51`, then execute the first update with `i=11, y=3.5`. The tilt coefficients remain bit-identical, while the tilt covariance trace decreases by `0.0015357332`.

The online location and scale scores also use the conditional tilt argument \(g\), whereas the tilt score uses the attenuated argument. Consequently, the combined update is an approximate scoring procedure. The covariance identity tested by T2 remains correct.

**Action:** Record rejection frequencies and compare predicted resolution against actual common-outcome posterior movement on fixed histories. Avoid claiming exact posterior movement equivalence.

### P1-03 — ED fitting limits leave materially unfinished optimization

**Location:** `surrogate_v5.py:188–199,343–416,537–543,798–802`.

The independent \(B=800,\ s=100\) replays reproduced both nonconvergence counts exactly.

| Cause | ED-Staff-24 | Microgrid |
|---|---:|---:|
| ARD iteration limit | 15 | 7 |
| Sparse trend pilot iteration limit | 17 | 6 |
| Final variance slab iteration limit | 5 | 0 |
| Abnormal L-BFGS-B termination | 3 | 0 |
| Joint tilt nonconvergence | 0 | 0 |
| Non-PD fallback | 0 | 0 |
| **Total** | **40** | **13** |

The three abnormal ED terminations were all on staffing cost. Additional optimization improved their objectives by at most \(10^{-9}\). They are practically benign.

Some iteration limits are consequential. Continuing ED’s final staffing-cost fit on the identical saved-in-memory history reduced the ARD objective by `7.437` and the sparse pilot objective by `1.928`. The final ARD projected gradient was `8.152`.

Independent derivative checks support the implemented gradients. All 104 joint variational fits across these two runs met the `0.01` stationarity target, with no Gaussian fallback.

**Action:** Retain optimizer phase, response and termination reason in diagnostics. Evaluate selective continuation of materially unfinished fits on fixed histories before changing the production iteration budget.

### P2-01 — `link_sat_count` is a proximity counter

**Location:** `surrogate_v5.py:828–832`, `optimizer_v5.py:509–510`.

The ED count of **9,715** decomposes exactly as follows.

| Response | Near lower bound | Near upper bound |
|---|---:|---:|
| Staffing cost \(y[0]\) | 9,710 | 0 |
| Mean wait \(y[1]\) | 0 | 5 |
| Constraint \(y[2]\) | 0 | 0 |

The staffing cost is deterministic by construction (`engineering_cases/ed_staffing_24.py:120–124`). The constraint’s raw \(h\) remained between `−1.480` and `0.855`. Microgrid had zero bound crossings across all three responses.

The counter measures repeated predictions satisfying the prescribed raw-\(h\) proximity condition. It excludes 48,192 ED cost predictions farther below `LOW−0.25`.

**Conclusion:** The reported anomaly is predominantly benign. There is no evidence of constraint variance collapse in these replays. Report proximity and beyond-bound counts separately by response.

## Additional forensic results

### Het-RZDT2 — 559 replications are correctly accounted for

The \(B=800,\ s=100\) replay reproduced **241 unique designs and 559 replications**.

| Source | Replications |
|---|---:|
| Initialization | 6 |
| Additional draws within opening blocks | 34 |
| Incumbent blocks | 519 |
| Scheduled audits | 0 |
| **Total** | **559** |

All 304 discretionary blocks matched their commitments. All 23 audits sampled fresh sites. There were no missing draws, duplicate steps, interrupted commitments or audit crossings.

The concentration is genuine. The design `(2,0,0,0,0)` received 168 calls, with median pre-decision feasibility `0.752783` across its incumbent blocks. The chance-information term dominated 512 of the 519 incumbent calls.

**Conclusion:** The policy repeatedly values resolving feasibility near the 0.75 admission boundary. I found no execution or replication-counting bug.

Evidence — `allocation_v5.py:204–221`, `optimizer_v5.py:334–439,498–515`, `runner_v5.py:127–134`.

### Allocation and joint objective

- **Portfolio DP and LP dual:** 128 independent seeded tables, horizons 1–8. Maximum discrepancy against unscreened calculations, including deletion losses, was \(1.78\times10^{-15}\).
- **Route B:** 32 depth-three trees compared with all 4,096 stopping masks per tree. Maximum discrepancy was \(9.04\times10^{-14}\).
- **Joint variational objective:** Independent dense KL reconstruction agreed within \(2.67\times10^{-15}\). All accepted steps descended. Independent coefficient and location derivative probes supported the implementation.
- **T4:** The prescribed projection and growing shortlist are implemented correctly. At \(n=800\), \(r_n=0.274255\), so the favorable feasibility projection cannot activate at \(\alpha=0.05\) within this panel. This limits its finite-budget effect.

## Checklist Table

| Requested verification | Status | Evidence |
|---|---|---|
| **1. Protected files** | PASS | Staged and unstaged Git diffs both exit 0 across all eight paths. Two historical untracked archives remain. |
| Hidden truth and evaluator leakage | PASS | Core modules access only public design, simulation and problem parameters. Island mapping and truth evaluation occur after optimization. |
| Six honest ablations | PASS | Each resolved configuration differs by exactly one flag. All nine live variants passed. `optimizer_v5.py:19–29`. |
| Development isolation | PASS | 705 unique items, 141 per seed `100..104`, 45 contiguous shards, nodes `001..006`. Canary index 161 on `001`. Zero blind seeds. |
| **2. P0-01** | PASS | Single-law acquisition, exact zero gain, continuous vanishing gain, delivered covariance agreement. |
| P0-02 | PASS | Correct attenuation, slope derivative, smooth link and bounded individual CDF score differences. |
| **3. ED/Microgrid anomalies** | P1/P2 | Exact counts reproduced and attributed. No constraint saturation or joint-fit failure. |
| Joint/Cut inference | P1 | Joint objective verified. Cut drift and online tilt rejection require follow-up. |
| Dense grid, screening, DP and dual | PASS | Independent full-table numerical agreement. |
| Route B and physical reference | PASS | Exhaustive stopping-tree agreement. Padding is confined to parent selection. |
| T4 and shortlist | PASS | Correct shrinking projection and \(K_B=\max(48,\lceil\sqrt B\rceil)\). |
| Source and config binding | PASS | Six v5 Python files, all six variant switches, record and receipt validation. All 66 archive members matched local bytes. |
| Fail-closed merge | PASS | In-memory fixture accepted 705 v5 plus 510 frozen records. Missing, duplicate, stale-source, invalid-config, invalid-receipt, nonfinite and failure cases were rejected. |
| **4. Independent pytest** | **PASS** | **25 passed in 63.70s**, exit 0, zero warnings. |

Verified `V5_SOURCE_SHA256`:

```text
06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b
```

## Verification scope and next decision

The bundle test invokes a file-writing builder. I ran pytest with bytecode and pytest caching disabled, redirected generated artifacts into memory, and verified the four text outputs and all 66 archive members against the saved copies.

The audited v5 files remain untracked relative to `HEAD` `10bb10b`. The merge verification exercised the actual analyzer with in-memory fixtures. No completed v5 HPC panel was available for scientific validation.

**Recommendation:** Accept the Round-5 code corrections. Address the three P1 findings before treating the inference and calibration claims as established. G1–G5 remain scientifically unverified for v5, and blind confirmation should remain sealed.

