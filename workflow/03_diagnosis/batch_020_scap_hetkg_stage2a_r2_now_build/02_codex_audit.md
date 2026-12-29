# Independent forensic audit — SCAP-HetKG Stage-2A-R2

**AUDIT_VERDICT = PASS**  
**P0_COUNT = 0**

Audited the actual uncommitted working tree against `HEAD = f89c8a9` and the supplied `SCAP_R2_Now.patch`. I found no pilot-blocking implementation defect, unauthorized core modification, seed leakage, hidden simulation, or gate-schema incompatibility.

I identified four non-blocking issues and two scientific risks.

## 1. Patch fidelity and protected files

**PASS.** I reconstructed the patched files in memory from their `HEAD` versions using all 16 supplied patch hunks and compared the resulting bytes directly against disk.

| Core file | Physical LOC | Patch fidelity |
|---|---:|---|
| `__init__.py` | 5 | Unchanged |
| `mean_proposals.py` | 284 | Exact, 1 hunk |
| `variance_event.py` | 362 | Exact, 8 hunks |
| `acquisition_report.py` | 252 | Exact, 7 hunks |
| `runner.py` | 195 | Unchanged |
| **Total** | **1,098** | **PASS ≤ 1,100** |

The raw Git diff and attachment are not byte-identical as textual documents. Git adds headers, index information, function context and different file ordering. All normalized hunks match exactly, and the reconstructed source files are **byte-identical**, with zero unauthorized additions or omissions.

Additional Git verification established:

- Zero staged or unstaged tracked changes in `runner.py`, `__init__.py`, and `lean/`.
- Zero tracked changes across all requested protected paths. Expanding the directory patterns also covered `s_hetmoo_v7_1` and `s_hetmoo_v7_2`, yielding 24 actual directories.
- Zero changes to batch 019.
- The original SCAP core and driver directories at `HEAD` match the pinned `8e285b9` versions.
- Scoped `git diff --check` passed.

The working tree also contains two modified workflow-state JSON files and five untracked historical FH bundles. The existing build report records these as pre-existing changes. They are outside the audited R2 implementation.

## 2. Seed isolation and scientific integrity

**PASS.**

| Verification | Exact evidence |
|---|---|
| Dev allowlist | `runner.py:22,38–40` |
| Guard before optimization and problem construction | `runner.py:58–60,159–167` |
| Confirmation-seed rejection | `test_scap_hetkg.py:703–711` |
| Worker seed enforcement | `run_scap_shard.py:120–122,154–157` |
| Analyzer seed enforcement | `analyze_scap_dev_on_hpc.py:116–124` |
| Smoke panel | `r2_local_smoke_and_mechanism.py:28–36,181–190` |

All 20 confirmation seed identifiers `300..319` were rejected in guard-only checks before simulation.

The optimizer's sole online simulator call remains `runner.py:101`, inside the precommitted block loop. Ground-truth evaluation and OOS evaluation occur after `optimize()` returns, at `runner.py:169–193`.

The R2 core changes introduce no benchmark-name branches, reference-front access, true-variance access, outcome-dependent seed selection, or additional simulator calls. The smoke script uses physical variance labels only after trajectory completion.

## 3. Cluster pipeline and gate compatibility

**PASS for the requested pilot configuration.**

### Manifest and dispatch

I executed the actual builder in memory with `--phase stage2a_r2`.

| Property | Verified result |
|---|---|
| Problem-budget cells | 20, matching pinned R1 |
| Routes | `SCAP-A`, `SCAP-C` |
| Seeds | 100–104 |
| Unique items | 200/200 |
| Online evaluation budget | 104,000 |
| Shards | 40 contiguous shards × 5 runs |
| OOS draws | 1,000 |
| CPU allocation | 1 per task |
| Canary | `Microgrid-BESS-24\|B300\|SCAP-A\|s100` |
| Node restrictions | 001, 002, 004, 005, 006 only |

Evidence comes from `build_stage2_pilot.py:20–32,64–106,145–179,219–265`. All 41 generated tasks, including the canary, carried the exact required Slurm node allowlist.

### Worker and resume behavior

`run_scap_shard.py:115–158` preserves the original source and item identity checks. In-memory resume tests accepted a matching cached row and declined mismatches in each of the eight identity fields.

The new accounting at lines `28–37,80–87,100–102` correctly:

- Aggregates visits by integer design coordinates and simulator-call cost.
- Includes initialization, mandatory blocks, openings and repeats.
- Preserves recommendation ordering.
- Separates optional actions from optional calls.
- Computes the mixture identity error using `logaddexp`.

The accounting fixture returned exactly `[2, 1, 7]` recommended visit counts and zero mixture identity error.

### Analyzer and gate

I exercised the builder, worker, receipt verifier, analyzer and original gate together using in-memory files and stand-in experiment outputs.

| Check | Result |
|---|---|
| Canary certificate | 1/1 items, 1/1 receipts |
| Pilot certificate | 200/200 items, 40/40 receipts |
| Certificate errors | 0 |
| Passing synthetic fixture | Both routes accepted |
| R1 negative-control replay | Correctly rejected, exit 1 |
| R1 positive-service wins | A 5/17, C 3/17 |
| Per-seed metric preservation | Exact |
| Legacy optional telemetry | Unavailable fields handled safely |
| Input-row mutation | None |

The analyzer's receipt and row verification at `analyze_scap_dev_on_hpc.py:51–152` remains unchanged. Incorrect identities, budgets, phases, ordered keys, missing payloads and stale payload digests were rejected.

The schema matches `SCAP_R2_Gate.py:28–38,61–101,109–136`.

### Mechanism calculations

The failed-only coverage calculation at analyzer lines `183–205` correctly implements

\[
b=\frac{HV_{\mathrm{raw}}/(r_1r_2)-U_{\mathrm{cov}}}{3}.
\]

The reference areas independently agree with the frozen problem definitions.

| Problem | Reference area |
|---|---:|
| ED-Staff-24 | 2.325 |
| Microgrid-BESS-24 | 1.495 |
| Het-RZDT2 | 1.800 |
| HD-Nonlin, HD-Skewed, Homo-Null | 2.080 |
| HD-Spectral-30 | 2.700 |

The reconstructed R1 ED-300 Route C failed-only area was `0.052140535655914436`, consistent with the forensic review.

Synthetic singleton classification correctly combines true infeasibility with exactly one visit. Het-RZDT2 dual-island detection requires strictly positive feasible-HV contributions from both sides of `F[:,0] = 0.5`. Two-sided, one-sided and empty-report fixtures behaved correctly.

## 4. Tests, Lean and mathematical proofs

**PASS, subject to P1-01 below.**

The complete test diff preserves the substantive R1 invariants. The replaced assertions correspond to obsolete logistic features, fresh-first execution priority, the old split criterion and the previous continuation comparison.

| R2 requirement | Test evidence |
|---|---|
| Harmonic center and shrinkage | `182–194` |
| Node-local split and spending threshold | `197–245` |
| Probit derivatives, quadrature and mixture | `295–370` |
| Equal-cost immediate KG and common draws | `570–608` |
| Paid and unpaid probability anchoring | `611–650` |
| A/B/C clean-stream isolation | `876–980` |
| Funded ordering and comparison tolerance | `1232–1285` |
| Long-budget accounting and finite metrics | `1532–1563` |
| Manifest, telemetry and gate | `1566–1665` |

### Independently executed checks

- `SCAP_R2_Checks.py now` with warnings treated as errors — **exit 0**.
- Selected deterministic regression fixtures — **25/25 passed**.
- Lean 4.37.1 and the existing dependency-validation test — **16/16 declarations accepted, exit 0**.

The existing build report records the full suite as **116 passed in 137.33 seconds**, including the 800-evaluation runtime test. I did not independently repeat the simulator-based tests or smoke trajectories.

### Proof correspondence

The requested mathematical changes are accurate.

| Proof location | Verified correspondence |
|---|---|
| Theory `171–205` | Harmonic KL minimizer, relative bound and explicit floor correction |
| `207–228` | Positive-definite Hessian, coercivity and frozen-center qualification |
| `230–245` | Node-local likelihood-ratio martingale, bounded stopping, conditional Fatou and error spending |
| `343–375` | Scalar probit curvature, variance quadrature and prequential mixture identity |
| `377–382` | Correct simultaneous **Hoeffding** guard |
| `411–417` | Event–Plan marginal anchoring |
| `514–552` | Equal-cost prefixes, 32 paired scenarios and concentration radius |
| `647–678` | Post-R2 implementation and Lean correspondence |

The harmonic relative bound is correctly restricted to the nonfloor case. The supplied counterexample at `T=0`, `K=6`, `R=10⁻¹²` correctly gives relative error `3/4`.

The proof document appropriately distinguishes the analytical probability arguments from the 16 formally checked finite algebraic statements.

## 5. Findings

### P0 — Blocking

**None.**

### P1 — Non-blocking implementation and reporting issues

**P1-01 — Empty candidate pool can crash smooth B/C models.**

`variance_event.py:137–147` returns a zero-column smooth matrix whenever `x.size == 0`. With zero query rows and active smooth features, subsequent subtraction in `design()` encounters incompatible column dimensions.

The audit reproduced a `(0,0)` versus `(0,14)` broadcasting failure on the existing test's 2×2 lattice with noisy observations. Route A succeeded.

The existing exhaustion test at `test_scap_hetkg.py:1452–1475` covers deterministic Route A. Theory line `639` therefore overstates the general paid-only fallback.

This inherited issue does not block the proposed large-lattice pilot. A subsequent correction should distinguish zero feature columns from zero query rows.

**P1-02 — Two redundant receipt metadata fields remain unchecked.**

`analyze_scap_dev_on_hpc.py:77–124` does not independently verify receipt `jsonl_bytes` or row `shard_tag`. In-memory alterations to these fields can pass when the payload digest matches.

The ordered item keys, ranges, source identity and individual run identities still establish shard membership. This is an inherited verification limitation.

**P1-03 — Five-run shards contain one distinct seed each.**

The generated LPT allocation contains exactly five runs per shard, but all 40 shards contain one distinct seed across different cells or routes.

This satisfies the requested five-run packing. It differs from the literal “five-seed shards” wording in `SCAP_R2_Review.md:165`. The complete panel remains correctly balanced.

**P1-04 — Empty synthetic reports can produce nonstandard JSON.**

`phase0_tan_errata/problems.py:169–181` returns infinity for empty-front distance metrics. The analyzer preserves these values through lines `299–300,445`.

This occurs in the actual R1 summary at lines `1760–1761,1810–1811`. Python's gate accepts these values and excludes those distance fields from its outcome checks. Strict JSON consumers may reject them.

### P2 — Scientific risks to monitor

**P2-01 — Variance partition power remains uncertain.**

The existing 14-run smoke report records zero accepted splits across three null runs and only two across eleven non-null runs.

The paired quiet-quartile constraint-variance error reductions were:

- HD-Nonlin-20 — **0.00%**
- HD-Spectral-30 — **23.68%**

Both missed the 50% smoke target. The separate five-seed diagnostic on archived R1 states remains unperformed. This matters because the harmonic center has no effect on a single-leaf fit when the floor is inactive.

**P2-02 — Admission reliability remains unresolved.**

Microgrid-500 Route A seed 101 produced positive HV but utility `−0.006200` and CVR `0.75`. Route C seed 101 still returned an empty report despite 172 optional repeat calls.

The original gate checks outcome criteria only. The additional mechanism requirements in `SCAP_R2_Review.md:185–193` require separate evidence, including historical singleton comparisons and admission diagnostics.

## 6. Final disposition

The R2 implementation passes the requested pre-commit forensic audit. The protected source boundaries, dev-seed isolation, exact patch application, pilot construction and gate interface are intact.

The appropriate next execution step after freezing the audited source is the isolated one-item Slurm canary. The 200-run pilot and subsequent scientific acceptance remain unverified.

This audit was read-only. No source files were modified, no simulation trajectories were launched, and no cluster submission, commit or push was performed.

```text
P0_COUNT = 0
P1_COUNT = 4
P2_COUNT = 2
AUDIT_VERDICT = PASS
```

