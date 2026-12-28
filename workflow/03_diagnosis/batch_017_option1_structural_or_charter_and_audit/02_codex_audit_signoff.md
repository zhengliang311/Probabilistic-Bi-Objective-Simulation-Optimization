# Round 17 Cycle-1 — Independent Sign-Off Audit

**Overall verdict — PASS (P0 = 0)**

**P0 = 0 · P1 = 2 · P2 = 2**

Audited against Git HEAD `9595314`. No project files were edited.

## 1. Closed items checklist

| Item | Status | Verification |
|---|---|---|
| P0-01 | ✅ Closed | Both Python and native C return exactly `1.0` for `np.float32(.15)`. |
| P1-01 | ✅ Closed | Out-of-reference rectangles correctly excluded. |
| P1-02 | ✅ Closed | Selection, held-out and all-scramble gains correctly separated. |
| P1-03 | ✅ Closed | Strict comparative safety correctly implemented. |
| P1-04 | ✅ Closed | Identical coverage produces exactly identical `u_cov` across all nine tested β values. |
| P1-05 | ✅ Closed | All four Lean theorem scopes correctly identified. |
| P2-01 | ✅ Closed | Unused `vn` removed. |
| P2-02 | ✅ Closed | Explicit `CC` supported and native execution asserted. |

## 2. Remaining findings

**P1 — Small-β redundancy bonus residual.** `coverage_dp.py:89–93` assigns floating-point residuals to the redundancy bonus. An infeasible singleton `[[.2,.2]]` at β = `1e-5` returns `b_ge2 = 0` but a negative bonus of `−7.276e−12`. Preserve the mathematical bonus independently of numerical reconciliation.

At frozen β = 0.25, **all 2,024 zero-shared-failure reports returned zero bonus**. No archived consequence was found.

**P1 — Documentation overstatement.** `workflow/ROADMAP.md:69` correctly describes Lean’s scope, but its final sentence attributes exhaustive verification to the continuous Gaussian limit. The 2,187 archives verify the finite DP. The Gaussian limit has analytical and numerical support.

**P2 — Directory count.** `ROADMAP.md:3,31,82` still says 21 protected directories. The actual count is 22.

**P2 — Tolerance inconsistency.** `offline_studies.py:476` accepts `1e-9`, while `ROADMAP.md:78` specifies `<1e-10`. All observed errors satisfy both thresholds.

## 3. Full-menu MG verification

Independently inspected all **128/128 saved HPC shards**. Both objectives contain exactly 85,392 action–scramble combinations, with no gaps or overlaps.

| Metric | Sharp W | Neutral L₂ |
|---|---:|---:|
| Chosen action 5266, site 1755, b=2 | #1/5,337 | #1/5,337 |
| Action 678, site 226, b=1 | #97 | #97 |
| Single-site action 5265, b=1 | #14 | #14 |
| Chosen regret | 0.0000% | 0.0000% |
| Chosen Fieller LCB | 0.0000% | 0.0000% |
| Single-site held-out loss | 2.4469% | 2.4403% |
| Single-site Fieller LCB | 2.3801% | 2.3746% |
| Stable | True | True |
| Cluster displacement | Zero | Zero |

The frozen snapshot independently confirms `s.chosen = 5266`.

All eight held-out observations, loss vectors, contrasts, selection arithmetic, Fieller endpoints and doubling-stability decisions reproduced.

**Scientific conclusion:** Removing the redundancy premium restores the original chosen action as the full-menu winner under both objectives. The remaining single-site loss reflects the replication-size decision at site 1755.

## 4. Refreshed offline artifacts

All 15 original snapshots and 45 selector comparisons were checked against their source objectives and probabilities.

| Selector | Dominated eligible | Strictly safer |
|---|---:|---:|
| Mean Pareto | 0 | 0 |
| Legacy L₂ | 23 | 18 |
| Sharp W | 40 | 36 |

| Dataset | Scored / planned | Stored utilities checked |
|---|---:|---:|
| `fh_dev` | 1,129 / 1,130 | 1,129 |
| `shetkg_prod` | 1,440 / 6,560 | 0 |
| `v72_mech` | 330 / 330 | 330 |
| **Total** | **2,899 / 8,020** | **1,459** |

- HPC refreshed receipts report **1,459/1,459 exact matches**, maximum error `0.0`. All 292 corresponding source-ledger cell means independently matched exactly.
- Independent Windows row-level replay produced 1,019 bit-exact matches and 1,459/1,459 within `6.67e-15`. A targeted arithmetic probe confirmed sensitivity to dot-product rounding.
- All 115 contrasts reproduced, including **14 sign reversals and zero Holm significance reversals**.
- The 5,120 missing synthetic production recommendations and one missing ED-800 development ablation are transparently accounted for.

## 5. Lean and integrity

**Lean 4.37.1 — PASS.** Exit 0, zero warnings, all four theorems verified. Dependencies are exclusively `propext` and `Quot.sound`.

**Protected-directory integrity — PASS.**

- Zero tracked edits across all 22 protected directories.
- Zero blind-seed runs or unpublished Tan precursor items identified in the inspected evidence.
- Five historical untracked cluster archives predate Round 17.
- `s_hetmoo_cov/` remains untracked.
- Package `__pycache__` absent before and after verification.

## 6. Verification command log

```powershell
$env:PYTHONPATH='s_hetmoo_2026'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:CC='C:\Users\Liang\.elan\toolchains\leanprover--lean4---v4.37.1\bin\clang.exe'

pytest -p no:cacheprovider -W error -q s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py
# Exit 0 — 36 passed in 9.37s, native C active

$env:ELAN_TOOLCHAIN='leanprover/lean4:v4.37.1'
lean --version
# Exit 0 — 4.37.1

lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean
# Exit 0 — zero warnings

git diff --name-only HEAD
# Exit 0 — workflow/ROADMAP.md only

Test-Path -LiteralPath 's_hetmoo_2026/s_hetmoo_cov/__pycache__'
# Exit 0 — False
```

Scheduleurm task-log checks for `t50284`, `t50286`, and `t50287` exited 0. The earlier `t50285` was cancelled before launch. The final task ranges completed 99/99 and 29/29, including previously cached work.

Independent in-memory Python and read-only HPC archive reconciliation probes exited 0.

**Final disposition — PASS (P0 = 0).** The frozen β = 0.25 results and full-menu MG conclusions are supported. The remaining findings are nonblocking numerical and documentation corrections.

