# Round 17 — Independent Read-Only Forensic Audit

## Overall verdict — **FAIL (P0 > 0)**

**P0 = 1 · P1 = 5 · P2 = 2**

Audited all seven source files, all requested verification artifacts, both additional full-menu smoke reports, and the corresponding local experiment manifests at Git HEAD `9595314`.

The four Lean proofs compile successfully. All 28 tests pass. One independently reproduced C/Python parity defect prevents unconditional acceptance.

## 1. P0 findings

### P0-01 — Native and Python solvers disagree for NumPy `float32` risk parameters

**Locations:** `coverage_dp.py:104,112–116,265`, `_coverage_dp_c.py:80,96,130,153`.

The Python implementation evaluates `1. - beta_risk` using NumPy scalar arithmetic. With NumPy 2.4.3, a `float32` parameter can round the eligibility threshold before promotion to double precision. The C implementation receives a double through `ctypes` and computes the threshold in double precision.

Independently reproduced using the actual embedded C source compiled in memory with Clang 23 and LLVM.

```python
f = [[0., 0.]]
p = [1.]
beta_risk = np.float32(.15)
```

| Solver | Python | Native C |
|---|---:|---:|
| Sharp W | 0.9999998013178586 | 1.0 |
| Neutral L₂ | 0.9999998013178586 | 1.0 |

Absolute discrepancy is **1.9868 × 10⁻⁷**, exceeding the required `1e-13` parity tolerance.

The public interfaces accept this input. The existing parity tests use ordinary Python floats and miss the discrepancy.

**Required correction:** Normalize `beta_risk` to Python `float` before threshold arithmetic consistently across both implementations and fixed-report evaluators. Add the reproduced case to the parity tests.

**Scientific impact:** The frozen experiments use β = 0.25, which is exactly representable. This defect does not invalidate their reported numerical results.

## 2. P1 findings

| ID | Location | Finding |
|---|---|---|
| P1-01 | `coverage_dp.py:257–268` | `evaluate_neutral_l2` does not exclude empty out-of-reference rectangles. The singleton `[[1.1,.2]]`, with probability 1, returns `−0.08` rather than zero. Existing optimizer-generated witnesses are interior. |
| P1-02 | `offline_studies.py:279–300` | `heldout_challenger.gain` and `heldout_single_site.gain` contain all-scramble means. The sharp-W smoke report shows `0.0002954575` versus the actual held-out mean `0.0003234109` at `verification/sharp_w_mg_menu_smoke_4_8.json:40–65`. The inferential contrasts themselves are correctly separated. |
| P1-03 | `offline_studies.py:519,528–537` | `dominated_safer` tests geometric domination without comparing feasibility probabilities. For `f=[[.1,.1],[.2,.3],[.3,.2]]`, `p=[.80,.79,.99]`, both optimizers report two dominated-safer sites, although only one is safer than its dominator. Rename the field or explicitly test comparative safety. |
| P1-04 | `coverage_dp.py:72–92`, `offline_studies.py:347–348` | Computing `u_cov` by subtracting separately rounded terms can introduce artificial nonzero signed-rank differences. Adding an infeasible dominated point `(.7,.7)` to an infeasible singleton `(.2,.2)` changes `u_cov` by `2.22e-16` despite identical coverage. No archived significance change was established. |
| P1-05 | `lean/StructuralOR.lean:188–200,312–328,614–629`, `workflow/ROADMAP.md:69` | The roadmap overstates formal coverage. Lean proves the finite positive-part max-density inequalities, pair identity and pivot decomposition. The complete inside/outside deletion recurrence and outer optimization over strict antichains remain outside the formal proof. |

## 3. Lean 4 formal verification

**PASS — Lean 4.37.1, exit 0.**

Every definition and theorem was inspected. No `sorry`, `admit`, custom `axiom`, `native_decide`, circular hypothesis or vacuous proof was found.

| Theorem | Assessment | Kernel dependencies |
|---|---|---|
| `proposition1_pathwise_identity` | Correct partition and signs for arbitrary admissible integer scales. Lines 65–103. | `propext`, `Quot.sound` |
| `corollary1_redundancy_premium_and_jump` | Correct premium, jump and half-jump arithmetic. Lines 105–121. | `propext` |
| `proposition3_lipschitz_and_martingale_voi` | Correct two-sided Lipschitz and finite weighted Jensen inequalities at β = ¼. Lines 182–328. | `propext`, `Quot.sound` |
| `proposition4_pair_forbidding_and_pivot_decomp` | Correct optional maxima, abstention semantics, pivot inequality and equality under `Highest`. Lines 340–629. | `propext`, `Quot.sound` |

**Zero-abstention issue resolved correctly.** `best?` preserves arbitrary signed maxima using `Option Int`. `withAbstention` explicitly includes zero as an available value.

An empty-only zero fallback would make the unrestricted numeric identity false. For `Rs=[[i]]`, `i ≠ j`, and score −1, the two sides would be −1 and 0. The implemented formulation avoids that error and matches the optimization problem allowing empty reports.

The corollary verifies exact jump arithmetic. The Gaussian weak-signal limit remains an analytical argument supported by numerical checks.

## 4. Algorithm and native-memory audit

The inside/outside recurrence is mathematically correct for eligible strict antichains.

- `coverage_dp.py:208–221` correctly constructs the two strided child views at `(a,k)` and `(k,b)`.
- Lines 237–249 correctly propagate outside maxima and extract deletion values through the prefix/suffix accumulations and offset-two diagonal.
- Empty, singleton, two-site, tied-coordinate, negative-coordinate, zero-density and ineligible-site cases are handled correctly by the optimizers.
- The neutral triple recurrence and witness reconstruction are correct.

The embedded C implementation has sufficient workspace for three arrays of length `n+2` and an `(n+2)²` DP table. Legal dependencies are initialized before use. No reachable uninitialized read or buffer overflow was identified at project archive sizes.

Stable insertion ordering agrees with Python. Floating-point contraction is explicitly disabled. Linux concurrent compilation uses separate temporary directories and atomic same-filesystem `os.replace`, which is safe for concurrent builds of the same source revision.

### Independent numerical results

| Check | Result |
|---|---:|
| Exhaustive archives | 2,187 |
| Enumerated reports | 73,629 |
| Deletion queries | 13,122 |
| Pair-forbidding queries | 871 |
| Realized-utility assignments | 729 |
| Martingale trials | 1,000 |
| Additional native comparisons per solver using Python-float β | 270 |
| Maximum discrepancy in those native comparisons | 0.0 |

The separate `float32` counterexample remains P0-01.

## 5. Statistical and numerical fidelity

### Statistical procedures

**PASS for the archived inference.**

- **Fieller:** `offline_studies.py:102–115` correctly inverts the paired one-sided Student statistic when the denominator has a positive lower confidence bound. All 14 attribution Fieller endpoints independently reproduced.
- **Wilcoxon:** Lines 345–355 correctly remove exact zeros, use doubled average ranks for ties, and enumerate the signed-rank distribution through polynomial coefficients. Independent exhaustive comparisons matched all 3,905 tested small difference vectors.
- **Holm:** Lines 378–382 deliberately use `len(_EXTERNAL)-i`. This is valid for the five prespecified comparisons. A reduced observed family receives conservative adjustment. All 23 archived families contain exactly five comparators.
- **Held-out inference:** Lines 281–293 and 310–322 correctly separate selection from evaluation. Both smoke reports’ held-out loss and contrast vectors reproduced. P1-02 concerns reporting.

### Dual-utility audit

The operational branch at `offline_studies.py:390–419` reads saved OOS objectives and violation probabilities with α = 0.05. It performs zero operational resimulation.

| Dataset | Scored / planned | Stored `u_beta` checked | Recorded maximum error |
|---|---:|---:|---:|
| `fh_dev` | 1,129 / 1,130 | 1,129 | 6.6613 × 10⁻¹⁵ |
| `shetkg_prod` | 1,440 / 6,560 | 0 | N/A |
| `v72_mech` | 330 / 330 | 330 | 4.9960 × 10⁻¹⁶ |
| **Total** | **2,899 / 8,020** | **1,459** | **6.6613 × 10⁻¹⁵** |

All four local manifests reconcile with the saved JSON and CSV summaries.

- `verification/fh_dev.json:6–19` identifies the missing `ED-Staff-24`, budget 800, `FH-HetKG-Unrep`, seed 100 record.
- `verification/shetkg_prod.json:7–1547` explicitly accounts for **5,120 missing synthetic recommendation records** and four duplicate rows.
- Physical operational feasible HV and synthetic reference-front HV ratios are correctly distinguished.
- All **115** contrast summaries and Holm adjustments reconcile. There are **14 sign reversals and zero significance reversals**.

An independent historical ledger cross-check also confirmed 330 mechanism and 180 development observations at the aggregated utility level, with maximum mean discrepancy below `8e-16`. All 30 overlapping development signed-rank results reproduced.

### MG attribution

`verification/attribution_mg.json` contains all ten raw vectors at both resolutions, each with 16 entries, totaling **320 saved scramble estimates**.

The pair and cluster exclusion logic is correct at `offline_studies.py:167–182`. The cluster calculation explicitly removes both paid neighbors through `p[:, [210, 211]] = 0.`.

The fresh randomization uses tag `99`, distinct from the original snapshot calculation’s tag `3` at `s_hetmoo_v8/stageA0_verify.py:261`.

| 1,024-draw result | Reproduced value |
|---|---:|
| Legacy gain gap | +0.0003782793 |
| Neutral L₂ gain gap | −0.0000645875 |
| Fraction of gap removed | 117.0740% |
| One-sided 95% Fieller LCB | 116.9968% |

The ranking reversal is supported by the saved scramble evidence.

## 6. Protected directories and blind-seed integrity

**PASS for tracked protected-directory integrity.**

- Zero tracked changes were detected across the requested protected paths.
- The specified directory ranges actually expand to **22 physical directories** when both `v7_1` and `v7_2` are included. All were covered.
- Five untracked historical source-bundle archives exist under protected cluster directories. Their timestamps predate the Round 17 package.
- The entire `s_hetmoo_cov/` package remains untracked.
- Zero blind-seed `300..319` runs were identified. Relevant numeric occurrences are budgets and portfolio indices.
- Zero unpublished Tan precursor citations, algorithms or imported precursor datasets were identified. The Chinese surname appearing in `pytest.log:3` belongs to the workspace path.

## 7. P2 notes

1. `test_s_hetmoo_cov.py:140–164` permits fallback-versus-Python comparisons when no compiler is discoverable. Distinguish native execution from fallback execution in future test receipts.
2. `offline_studies.py:109` unpacks an unused `vn` variable. This has no numerical consequence.

## 8. Verification command log

Commands executed from the repository root.

```powershell
git diff --name-only HEAD
# Exit 0

git --no-optional-locks status --short --untracked-files=normal
# Exit 0

git --no-optional-locks diff --exit-code HEAD -- s_hetmoo_2026
# Exit 0

lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean
# Exit 0

$env:ELAN_TOOLCHAIN='leanprover/lean4:v4.37.1'
lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean
# Exit 0, no warnings

$env:PYTHONDONTWRITEBYTECODE='1'
$env:PYTHONPATH='s_hetmoo_2026'
pytest -p no:cacheprovider -W error -q s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py
# Exit 0 — 28 passed in 10.13s
```

Additional read-only Python probes for native parity, manifest reconciliation, saved-vector arithmetic and historical ledger comparisons completed with exit 0.

### Verification limitations

The unpinned Lean invocation emitted an Elan release-query warning. The pinned invocation was clean. The saved pytest log records 28 passes in 9.66 seconds.

Neither GCC nor Clang was on the default PATH, so the fresh pytest run exercised the fallback. Native verification was independently performed in memory using Lean’s bundled Clang and LLVM, without creating a compiled package artifact.

The original Stage-A0 NPZ snapshots and complete case-level JSONL shards were absent locally. The reported row-level utility errors therefore remain archive-derived. No remote computation or retrieval was performed.

Some Git invocations transiently listed historical v7/v10 result files. The subsequent physical-file, tracked-status and scoped diff checks found no corresponding deletions or protected changes.

**Final disposition — FAIL, P0 = 1.** Correct the reproducible risk-parameter parity defect before unconditional code-stage acceptance. The existing frozen β = 0.25 scientific findings remain supported within the evidence reviewed.

No project files were edited.

