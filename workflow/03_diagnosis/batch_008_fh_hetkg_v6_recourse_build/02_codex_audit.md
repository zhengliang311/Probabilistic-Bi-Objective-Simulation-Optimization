# Round 8 — Independent Read-Only Forensic Audit

**Verdict: FAIL**  
**P0 Count: 3**  
**P1 Count: 3**  
**P2 Count: 2**

The implementation passes all 43 supplied tests. Independent numerical checks nevertheless uncovered two decision-changing mathematical defects and one seed-isolation gap. **Hold the development pilot until the three P0 findings are resolved.**

No repository files were modified. No remote tasks were submitted, and no blind-seed simulations were performed.

## 1. Blocking findings

### P0-A — Rare-event conditional recourse underflows and selects the wrong duration

**Evidence:** `allocation_v6.py:482–485,505–516,548–552,590–594`; `test_fh_hetkg_v6.py:419–423`; Blueprint:94,114–120,154–174.

I reproduced this failure using the implementation's own rare-entry test fixture.

The incumbent has \(f=(3,.8)\), first-objective variance \(0.004\), and admission probability \(0.6\). The static optimizer correctly funds eight draws. The competing opening has zero attainable physical area.

After a neutral probe \(Z=(0,0,0)\), independent positive-integral evaluation gives:

| Quantity | Independent calculation |
|---|---:|
| Static log shift | −16143.251802 |
| Conditional log gain, \(b=7\) | −21521.138917 |
| Conditional log gain, \(b=8\) | −18520.823240 |
| Maximum conditional log gain minus shift | −2377.571438 |
| Correct commitment | **8** |
| Implemented commitment | **1** |
| Incorrectly released capacity | **7** |

The static common shift is insufficient for the realized conditional branch. Every conditional gain underflows to zero, and `argmax()` selects the shortest duration. The same failure occurred for two additional nonzero probe vectors.

The existing test ends after checking the static block. It never exercises the continuation on this fixture.

**Required correction:** Preserve a common numerical scale across the realized conditional gains and outside alternatives. Retain log-valued diagnostics when conversion into physical floating-point units would erase positive values.

### P0-B — Admission probability clipping reverses rare-entry rankings

**Evidence:** `surrogate_v6.py:1209–1216`; `allocation_v6.py:283–296,590–594`; Blueprint:59–77,94.

`predict_chance()` clips admission probabilities to `[1e-15, 1-1e-15]` before constructing the probit margin. This destroys distinctions between representable probabilities before the underflow-safe allocator receives them.

Using the deterministic Gaussian fixture derived from `test_fh_hetkg_v6.py:157–164`, with identical physical objectives for both candidate sites:

| Quantity | Site 0 | Site 4 |
|---|---:|---:|
| Calculated admission probability | 2.21425e−28 | 3.77366e−20 |
| Actual probit margin | −10.98669 | −9.11950 |
| Implemented probit margin | −7.94135 | −7.94135 |
| Correct maximum log gain | −287.51769 | −210.85311 |
| Implemented maximum log gain | −159.20633 | −164.30653 |

The correct portfolio selects **site 4**. The implementation selects **site 0**.

**Required correction:** Preserve representable interior admission probabilities and obtain extreme probit margins through numerically stable tail calculations. Keep the separately specified clipping of the realized probe innovation.

### P0-C — Public optimizer bypasses development-seed isolation

**Evidence:** `__init__.py:3–9`; `optimizer_v6.py:321–330,477`; `runner_v6.py:31,71–76,146–152,214–220`; `test_fh_hetkg_v6.py:782,805,813–819`.

The runner correctly rejects every prohibited seed tested. However, the publicly exported `FHHetKGOptimizer.run(seed)` passes its argument directly into `SeedSequence` without validation.

An in-memory sentinel confirmed that the direct API reached RNG construction with off-panel seed `99`. The sentinel stopped execution before simulation.

The original build harness specifically assigned seed enforcement to the runner. That narrower requirement passes. The present audit explicitly requires strict fail-closed isolation, which the exported API does not provide.

**Required correction:** Enforce the same development-seed restriction at the public optimizer entry point, before constructing any RNG.

There is no evidence that the blind split has actually been used.

## 2. Non-blocking findings

| ID | Finding | Evidence |
|---|---|---|
| P1-A | **Diagnostic Cut violates the static/conditional tower identity.** Infeasible one-draw rows receive direct common-outcome utility in the static table, while recourse retains only the projected scalar. An independent fixture produced \(G_1=0.03750529\) and \(E[g_1]=0.05794764\). Cut is outside all nine pilot arms. | `surrogate_v6.py:1140–1194`; `allocation_v6.py:274–292,342–345,467–489,610–619`; Blueprint:265–275 |
| P1-B | **The extreme-tail approximation introduces a ranking discontinuity.** Switching to \(1/(t^2+2)\) below \(t=-30\) produces approximately 0.11% relative error at the transition. With identical uncertainty and feasibility, the implementation selected \(f_1=1.3000001\) over the strictly better \(1.2999999\). | `allocation_v6.py:137–153`; Blueprint:94 |
| P1-C | **Mean first-eligibility time excludes never-eligible runs.** The analyzer drops `None` observations. For a controlled \(B=300\) example with times `[100,200,None,300,None]`, it reports 200.0 instead of the blueprint-prescribed 240.4 using \(B+1\) for failures. This biases the starvation diagnostic. | `optimizer_v6.py:362,598–599`; `analyze_v6_dev_on_hpc.py:192–202`; Blueprint:403 |
| P2-A | **Geometry fallback reporting is incomplete.** Persistent ARD failure restores prior kernel parameters while retaining newly selected pivots. In an extended forced-failure fixture, 18/96 pivot IDs changed. The record correctly marks degradation but reports `fallback=False` because that field only considers state-level tilt fallback. | `surrogate_v6.py:202,245–250,1002–1016,1041–1045` |
| P2-B | **G1 classification differs from the strict roadmap wording.** A negative operational HV difference with favorable utility and CVR receives `REVIEW` instead of `FAIL`. It cannot produce a false G1 pass. | `analyze_v6_dev_on_hpc.py:230–249`; `ROADMAP.md:108` |

## 3. Mandatory verification table

Line references below use the requested v6 source filenames.

| Check | Result | Forensic evidence |
|---|---|---|
| All 12 protected directories | **PASS — tracked files** | Git diff against Round-7 HEAD `2ff08e5` exited 0 across all 12 directories and 89 tracked files. Only the three previously documented untracked archives appeared. Build report:47–59. |
| Benchmark-ID branching | **PASS** | No benchmark-name or problem-ID routing in the three mathematical modules. `optimizer_v6.py:131–163,321–353` uses generic dimensions, budgets and configuration. |
| Seed isolation | **FAIL** | Runner and manifest enforcement pass. Public optimizer bypass confirmed in P0-C. |
| Physical HV only | **PASS** | Physical normalization and squared variance scaling at `optimizer_v6.py:261–263,325`; reference-one calculations at `allocation_v6.py:59–77,246–265,283–309`. No padded acquisition rewards found. |
| Unpublished precursor exclusion | **Qualified PASS** | No precursor comparator, citation or algorithm-specific branch in v6. Frozen dependency paths remain in `SOURCE_MANIFEST_SHA256.json:32–36`. The inherited import chain reaches `runner_v3.py:27–28` and `sota_baselines.py:31–32`. Literal absence of precursor names from the dependency graph cannot be certified. |
| P0-01 — single active law | **PASS** | `surrogate_v6.py:1024–1039,1096–1126,1209–1247`; `optimizer_v6.py:485–491,510–523,538–553`. One active state drives prediction, acquisition and probe conditioning. No branchwise Jensen maximization found. |
| P0-01 — zero and vanishing information | **PASS** | `allocation_v6.py:107–127,324–346,467–489`. Independent vanishing-information checks produced static/conditional maxima of \(8.03\times10^{-9}\) and \(1.16\times10^{-8}\) at \(\epsilon=10^{-8}\), and exactly zero at zero information. |
| P0-01 — Gaussian covariance | **PASS** | `surrogate_v6.py:744–750,805–807,813–847`. Correct \(V[0,0,0]\) marginal factor. Independent maximum dense covariance error \(3.47\times10^{-18}\). |
| P0-01 — joint covariance | **PASS** | `surrogate_v6.py:714–735,758–766,793–799,813–847`. Predictable power credited consistently. Independent maximum covariance error \(1.67\times10^{-16}\). |
| P0-02 — attenuation and predictive state | **PASS** | `surrogate_v6.py:497–505,850–925`. Exact \(D=1+r^2v\) and slope derivative. Independent correlated-state calculation matched admission, event probability and threshold CDF within \(3.34\times10^{-16}\). Downstream clipping remains P0-B. |
| P1-01 — Cut correction | **PARTIAL** | Infeasible moment detection, direct static utility and KL projection pass. `surrogate_v6.py:1129–1194`; tests:261–282. Conditional inconsistency remains P1-A. |
| P1-02 — conditional Fisher and rollback | **PASS** | `surrogate_v6.py:264–277,758–786,789–847`. Correct within-side chain rule and sign term. Scratch updates precede commit. Rollback retains sufficient statistics and forces job-boundary rebuild at `optimizer_v6.py:502–507,538–549`. |
| P1-03 — kernel and convergence | **PASS with observation** | `surrogate_v6.py:137–158,161–250,593–631,1002–1016`. Shared pivots and jitter within each fit, exact amplitude-prior gradients, projected KKT and selective restart verified. Fallback qualification is described in P2-A. |
| P1-04 — physical entry and priority | **PARTIAL** | `allocation_v6.py:137–214,283–309,520–552,561–622`. Symmetric entry and removal of opening priority verified. Rare-tail failures remain P0-A, P0-B and P1-B. |
| P1-04 — portfolio and LP | **PASS in representable cases** | `allocation_v6.py:350–406,497–516`. Independent enumeration and `linprog` checks through \(h=8\) produced zero maximum integer-DP error and \(4.44\times10^{-16}\) maximum static and conditional LP errors. Correct residual capacity \(h-1\). |
| P1-05 — independent experts | **PASS** | `surrogate_v6.py:648–685,1009–1039,1096–1126`. Separate Gaussian and tilted posterior factors and covariances. All competitors assimilate observations. |
| P1-05 — basis, projection and anchors | **PASS** | `optimizer_v6.py:107–155,334–341,468–501`; `surrogate_v6.py:126–134,332–347,993–998`. First-visit diffuse Gaussian score, prescribed lock, response-free Sobol projection and sequential integrated variance reduction verified. Tests:347–379,772–792. |
| P1-06 — returned-path certificate | **PASS** | `allocation_v6.py:81–99`; `optimizer_v6.py:627–629`. Fréchet utility evaluated on the backtracked returned path. Independent enumeration error at most \(5.55\times10^{-17}\). |
| Reservation and delivery accounting | **PASS** | `optimizer_v6.py:440–455,525–534,608–611`; `runner_v6.py:94–143`; analyzer:34–43,82–164. Controlled legal releases passed. Six separate malformed accounting/probe records were rejected. |
| Merge completeness | **PASS — implementation** | Analyzer:362–376 requires complete receipts, 705 new records and 510 frozen records before issuing gate results. G5 remains pending. |

## 4. Independent pytest and manifest verification

### Exact pytest result

Executed with bytecode writing, pytest caching and external plugin autoload disabled to preserve read-only operation.

```text
pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q

...........................................                              [100%]
43 passed in 26.05s
```

**Exit code 0 · 43/43 passed · 0 warnings**

### Confirmed source identity

Independently recomputed from the six on-disk Python modules using the canonical serialization in `runner_v6.py:55–64`.

```text
V6_SOURCE_SHA256 = 16fbeed6b2c01ed80e82702a71e2a435f524eb22f22ccd27f76778afa0eafa91
```

| Artifact | Independent result |
|---|---|
| Source manifest | **65/65** file digests matched |
| Frozen dependencies | **56/56** matched |
| V6 Python modules | **6/6** matched |
| Panel | **705** distinct identities across 17 cells |
| Seeds | 100–104, exactly 141 items each |
| Methods | Eight methods × 85 runs, NoBasis × 25 |
| Registered ablation comparisons | 73 |
| Slurm shards | **45**, disjoint and exhaustive over `[0,705)` |
| Shard distribution | 30 × 16 runs and 15 × 15 runs |
| Allowed nodes | Exactly `slurm_node001` through `slurm_node006` |
| Canary | `Microgrid-BESS-24\|B300\|FH-HetKG\|s100` |
| Canary interval | `[241,242)` on `slurm_node001`, separate output directory |

**Evidence:** `build_v6_dev_pilot.py:18–46,57–99,103–123`; `SOURCE_MANIFEST_SHA256.json:61–84`; `dev_panel_705.json:3–11,2663–2673,7768`; `dev_panel_45_tasks.jsonl:1–45`; `dev_canary_1_task.jsonl:1`.

## 5. Audit limitations and release decision

The protected tracked files are unchanged. Historical byte-for-byte immutability of the three pre-existing untracked archives cannot be established from Git status alone.

The build report's patched local B=800 pooled timing of **43.916 seconds** and zero inference exceptions across five reported runs were reviewed at lines 32–44. Those timing experiments were not independently repeated. The 705-run development panel and remote merge remain unexecuted within this audit.

**Release decision — HOLD.** Resolve P0-A, P0-B and P0-C, add regression tests for the demonstrated failures, regenerate the source manifest and repeat the independent audit before pilot dispatch. Keep confirmation seeds `300..319` sealed.

