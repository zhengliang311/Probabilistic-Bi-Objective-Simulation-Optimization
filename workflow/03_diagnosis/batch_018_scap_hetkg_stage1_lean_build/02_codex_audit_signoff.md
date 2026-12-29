# Independent Tier-L Re-Audit — `batch_018`

**FAIL — 3 open P0s, 3 open P1s. Hold the Stage 2 Slurm pilot.**

Cycle 1 resolves six of the eight original blockers and four of the seven original P1s. Two original blockers remain, and I identified an additional cross-site propagation path in planning.

### 1. Original findings

Source abbreviations are `M` for `mean_proposals.py`, `V` for `variance_event.py`, `A` for `acquisition_report.py`, `R` for `runner.py`, and `T` for `test_scap_hetkg.py`.

| ID | Verdict | Code and regression evidence |
|---|---|---|
| P0-1 | **PASS** | R26–35,168–169 restrict the production interface. T657–669 checks the exposed attributes and forbidden evaluator operations. |
| P0-2 | **FAIL** | V322–325 cleans event forecasts, but M39–40,123,207–208 still propagate discretionary evidence through deterministic classification. T725–785 misses this interaction. |
| P0-3 | **PASS*** | A169–200 preserves funded allocations and refuses to break pairs. T457–499,928–938 reproduce and resolve the original allocation reversal. |
| P0-4 | **PASS** | A156–158 prioritizes funded openings. T941–945 reproduces the original counterexample. |
| P0-5 | **PASS** | M17–18,39–40 and R168 correctly handle declared ED cost and singleton revocation. T686–722 verifies both mechanisms. The ablation interaction remains under P0-2. |
| P0-6 | **FAIL** | V180–195 correctly projects the nuisance span, then reinserts incumbents before truncating the replacement shortlist. T788–812 explicitly accepts the resulting displacement. |
| P0-7 | **PASS** | V137–141 implements finite-rank Matérn-5/2 features. T825–849 independently checks the formula, centering and smooth nuisance span. |
| P0-8 | **PASS** | R185–193 computes `gd_feas` on all feasible recommendations. T672–683 checks the exact 0.25 versus 0 counterexample. |
| P1-1 | **FAIL** | M141–151 accepts inaccurate positive Schur complements. T892–925 covers the original seed but misses another approved seed. |
| P1-2 | **FAIL** | V99–101,256–285 improves integration substantially. T852–889 passes, but independent integration still exposes eligibility reversals. |
| P1-3 | **PASS** | A194–200 uses paired scenario differences and standard errors. T948–964 checks resolved and unresolved comparisons. |
| P1-4 | **PASS** | A79–87 preserves the initial joint discovery distribution. T967–980 verifies this and diagonal future variance updates. |
| P1-5 | **PASS** | M70,104–106 includes the constant profile mode. T983–998 tests actual level sensitivity. |
| P1-6 | **PASS** | A249–252 normalizes objective KG. T1020–1046 reproduces the original unit-dependent reversal and verifies invariance. |
| P1-7 | **FAIL** | The discretionary reserve is correct. A229–231 still substitutes a separate repeat selector. T1049–1067 verifies timing but leaves acquisition confounding intact. |
| **NEW P0-A** | **FAIL** | A248,255–258,91 passes locally corrected variance into shared mean-information planning. T967–980 misses this pathway. |

\* `Plan.compare()` preserves the funded allocation, cost and first action. Literal sequence preservation is incomplete. With `tiny_plan().greedy(4)` and RNG seed 6, `[0,4,2]` becomes `[0,2,4]` despite `flip=False`. The original KG allocation loss is resolved.

### 2. Blocking counterexamples

**P0-2 — Event leakage through deterministic revocation**

I replayed the 30-call initialization and forced a discretionary pair at site A. Both histories had identical block means, counts and exceedance indicators. Site B was exactly at the event threshold.

| Quantity after call 32 | Pair spread 0 | Pair spread ±0.5 |
|---|---:|---:|
| Feasibility score at B | 0.999999 | 0.500002 |
| DP eligibility | Yes | No |
| Reported cross-site variance updates | 0 | 0 |

The reversal occurs on **all three routes A/B/C**. The shared mean model must use deterministic status derived from the clean history.

**P0-6 — A useful replacement direction still disappears**

On the five-dimensional binary cube with accepted split 0, the projected nomination correctly returns `[1,2,3,4]`. Production subsequently retains `[0,1,2,3]`.

I reproduced a case where production generates no pending split, while screening the projected nominations identifies a viable split on axis 4 at node 3. Accepted tree splits and replacement nominations must remain separate through `_propose()`.

**NEW P0-A — Planning leakage through mean information**

Using the discretionary-pair spreads from T725–758, I captured the actual `Plan` constructed by `Policy.choose()`.

| Quantity | Spread ±0.5 | Spread ±9 |
|---|---:|---:|
| Shared observation variance at A | 1.000000 | 1.000000 |
| Planner observation variance at A | 0.973684 | 9.473684 |
| Initial mean variance at B | 0.056376 | 0.056376 |
| Planned mean variance at B after another pair at A | 0.049752 | 0.055613 |

The future log-variance update is correctly isolated. The mean-information update still transmits the discretionary spread. Planning should use shared observation noise for that update, consistent with R123–131.

### 3. Remaining numerical findings

| Fixture | Implementation | Independent reference |
|---|---:|---:|
| Clustered deterministic, seed 104, call 33, LODO variance | \(3.06048\times10^{-8}\) | \(5.88575\times10^{-10}\) |
| IG(2,1), margin 1.68, latent SD 0.02 | 0.748415 | 0.750832 |
| Route B shifted lognormal, margin 6.30, latent SD 0.60 | 0.753962 | 0.744678 |

The precision discrepancy is **52-fold**. Both quadrature examples cross the 0.75 Gaussian feasibility boundary.

The active-subspace kernel checks passed independently. The full model evaluated 15 candidates across three outputs, while `Raw` evaluated 12 isotropic candidates. Refresh and freezing behaved correctly in ordinary fixtures. An explicit regression asserting `Raw` exclusion remains desirable.

### 4. LOC and verification scope

| Item | Result |
|---|---|
| Core physical LOC including `__init__.py` | **1,092 / 1,100 — PASS** |
| Test LOC | 1,109 |
| Isolated regression cases executed | **36 passed** |
| Files edited during this audit | **0** |
| Experiments or scheduler jobs launched | **0** |
| Historical zero unauthorized edits | **Unverified** |

The isolated executions used in-memory benchmark substitutes and an exhaustive small-instance coverage oracle where needed. No unauthorized project source was imported. Full pytest, real engineering dependencies and N=800 runtime remain unverified.

Git HEAD is `5532159`. All six package files are untracked, and there are zero tracked modifications under `s_hetmoo_2026/`. Repository metadata reports three modified tracked paths elsewhere. The permitted scope provides no Cycle-1 baseline for establishing historical edit attribution.

## Final decision

**FAIL — Stage 2 Slurm pilot is not authorized.**

Cycle 2 should first close the two cross-site propagation paths and preserve replacement nominations through split screening. The remaining precision, quadrature and FixedStage defects also require targeted regression coverage before sign-off.