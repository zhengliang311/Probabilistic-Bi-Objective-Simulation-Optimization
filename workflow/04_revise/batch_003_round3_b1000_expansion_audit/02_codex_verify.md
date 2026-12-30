VERDICT: FAIL (P0=2)

Two factual discrepancies were identified in Study 1. **All nine generated tables reconcile exactly with the numerical ledgers.** The core tests, Lean verification, citation correspondence, and tracked Git isolation pass.

## 1. Verification results

| Check | Result | Verified evidence |
|---|---|---|
| 1. Numerical reconciliation | **FAIL** | 1,105 numerical tokens across 65 source lines checked. Two factual discrepancies and four precision or interpretation issues identified. |
| 2. Script hygiene and reproducibility | **PASS** | Both scripts inspected. No hardcoded absolute paths, empirical result arrays, or network operations. Rational verifier **EXIT=0**. |
| 3. Core package and formal proofs | **PASS** | Python fallback **36/36 passed**. Compiled C **36/36 passed**. Both **EXIT=0**, zero warnings. Lean **EXIT=0**. |
| 4. Protected and frozen isolation | **PASS** | 22 protected directories plus all four additional protected scopes, 209 tracked files. Unstaged, staged, and HEAD diffs each **0 bytes**. |
| 5. Anonymization and citations | **PASS** | 23 TeX files and 2 Python scripts scanned. Zero identity or unpublished-precursor leaks. **51/51** citation keys matched. |
| 6. LaTeX build integrity | **PASS** | Both logs have zero overfull boxes, undefined references, undefined citations, and LaTeX warnings. |

## 2. Complete numerical reconciliation

The independent ephemeral Python audit compared the source claims against the JSON, CSV and JSONL evidence. It also reconstructed paired contrasts, Student bounds, Fieller endpoints, prevalence counts, risk intervals and selector comparisons.

| Generated table | Rows checked | Discrepancies |
|---|---:|---:|
| `tab3_mg_intervention.tex` | 13 | 0 |
| `tab4_dual_utility_prod.tex` | 36 | 0 |
| `tab5_terminal_selectors.tex` | 13 | 0 |
| `ec_tab_contrasts.tex` | 40 | 0 |
| `ec_tab_prequential.tex` | 9 | 0 |
| `ec_tab_prod_ed.tex` | 47 | 0 |
| `ec_tab_prod_mg.tex` | 47 | 0 |
| `ec_tab_scaling.tex` | 12 | 0 |
| `ec_tab_selectors_full.tex` | 30 | 0 |
| **Total** | **247** | **0** |

All **2,019 table fields**, including identifying labels, matched. Executing the generator's table routines entirely in memory reproduced all nine fragments byte-for-byte, totaling 27,456 bytes.

### Independently confirmed results

| Quantity | Verified result |
|---|---:|
| Planned records | 8,825 |
| Saved reports | 3,700 |
| Synthetic records without coordinates | 5,120 |
| Failed development runs | 5 |
| JSON/CSV cells reconciled | 459/459 |
| Previously archived cells unchanged | 364/364 |
| Primary operational shared failures | 391/960 = 40.7% |
| Primary shared failures at N=1000 | 102/240 = 42.5% |
| Overall shared failures | 1,107/3,700 = 29.9% |
| Positive-to-negative utility crossings | 13/48 |
| Paired contrasts | 140 |
| Holm-adjusted values reconciled | 280/280 |
| Mean-direction reversals | 15/140 |
| Common significant contrasts | 12 |
| Significance changes | 0 |
| Selector snapshots | 30 |
| Improvements over Mean-Pareto / Legacy | 26/30 and 24/30 |
| Prequential fits / predictions | 5,202 / 5,196 |
| Nonconverged fits | 0 |

The abstract, introduction and conclusion reconcile numerically. The archived five-state microgrid reconciliation of 10.20%, 50.79% and 89.87% also passes.

## 3. P0 findings

### P0-01 — Reversed direction of the winning-action margin

**File:** `sections/sec6_experiments.tex:67`

The manuscript states that action 5266 ranks first while “trailing runner-up action 5284.”

The sharp-coverage ledger establishes the opposite ordering.

| Action | Rank | Coupled gain |
|---|---:|---:|
| 5266 | 1 | 0.000426302821368 |
| 5284 | 2 | 0.000425505560387 |

Action 5266 **leads** action 5284 by \(7.9726098034\times10^{-7}\), approximately 0.187% of the winning gain.

The reported magnitude is correct. The direction is reversed.

**Evidence:** `verification_b1000/full_menu_MG_frac1_ranks.json:4–22`.

### P0-02 — Wrong objective associated with the runner-up gain

**File:** `sections/sec6_experiments.tex:76`

The parenthetical describing neutral \(N\) associates runner-up action 1280 with a gain of \(+93.50\times10^{-6}\).

| Objective | Winner 1308 | Runner-up 1280 |
|---|---:|---:|
| Neutral \(N\) | +96.18 | **+92.40** |
| Sharp \(W\) | +97.81 | **+93.50** |

All values are in \(10^{-6}\) normalized area per call.

The neutral runner-up gain is \(92.3978240154\times10^{-6}\). The stated 93.50 belongs to sharp coverage. The winning action and both first-place rankings are correct.

**Evidence:** `verification_b1000/full_menu_MG_B1000_frac1_ranks.json:180–194,354–368`.

## 4. P1 findings

| ID | File and line | Verified discrepancy |
|---|---|---|
| P1-01 | `sections/sec6_experiments.tex:67` | The endpoint described as “unrounded” is printed as 301.1158. Its computed value is 301.115840173423. The outward-rounded enclosure and 79.60% share are correct. |
| P1-02 | `sections/sec6_experiments.tex:76` | The claim of independent replication needs qualification. Both checkpoint trajectories use seed 100 and share their initialization. The conditional QMC streams differ through the spent-evaluation index. |
| P1-03 | `sections/sec6_experiments.tex:107` | The exact N=1000 opposite-sign interval is \((0.02481910685,0.22164490003)\). The displayed four-decimal endpoints round correctly, but the assertion that **any** \(\beta\in(0.0248,0.2216)\) produces a crossing is false. At \(\beta=0.02481\), both means are negative. |
| P1-04 | `ec/ec_b_lean_and_checks.tex:31` | The 389/871 unequal pair-query results are correct. Of these, 335 differ by one floating-point step and 54 by two steps. Describing all 389 as differing at the last bit overstates the precision. The maximum error \(2.22\times10^{-16}\) is correct. |

Supporting evidence includes `shetkg_prod.csv:38`, `attribution_mg.json:3–8`, `attribution_mg_b1000.json:3–11`, `optimizer_v8.py:947–955`, and `structural_theorems.py:249–264`.

## 5. Script, formal-proof and isolation details

### Execution receipts

| Execution | Result | Exit |
|---|---|---:|
| `verify_first_discount_rational.py` | PASS | 0 |
| `pytest -W error`, Python fallback | 36 passed, 8.70 s | 0 |
| `pytest -W error`, native Clang C backend | 36 passed, 9.32 s | 0 |
| `StructuralOR.lean`, Lean 4.37.1 | 634 lines, zero warnings | 0 |

Lean imports only `Init`, with zero `sorry`, `admit`, or custom axiom declarations.

| Printed formal declaration | Axiom dependencies |
|---|---|
| `proposition1_pathwise_identity` | `propext, Quot.sound` |
| `corollary1_redundancy_premium_and_jump` | `propext` |
| `proposition3_lipschitz_and_martingale_voi` | `propext, Quot.sound` |
| `proposition4_pair_forbidding_and_pivot_decomp` | `propext, Quot.sound` |

### Script dependencies

Both scripts resolve their inputs relative to `__file__`. The verifier contains explicit expected scalar assertions at lines 51–88 and 148. These are regression checks against recomputed quantities.

The requested internal-token scan returned the following implementation references.

- `generate_figures_and_tables.py:23,747` — `batch_016`, `A11`.
- `verify_first_discount_rational.py:18,92–93,464` — `batch_016`, solver module filenames, `v8`, `A11`.

These identify actual source directories, modules and JSON keys. **Zero such engineering-jargon occurrences were found in manuscript prose.**

### Git isolation

HEAD was `37bec25`.

- All 22 protected directories were included.
- All six core Python files, Lean source, original verification directory and frozen manuscript directory were included.
- All three tracked diff checks returned exactly zero bytes.

Five pre-existing untracked source bundles totaling 2,926,786 bytes remain inside protected cluster directories. Their modification dates precede the expanded manuscript. They are outside Git's tracked diff.

## 6. Citation and LaTeX integrity

Citation extraction found 54 citation commands containing 79 key occurrences, comprising 51 distinct keys and 51 distinct bibliography entries. Missing, unused and duplicate bibliography keys were all zero.

| Diagnostic | `main.log` | `electronic_companion.log` |
|---|---:|---:|
| Pages | 42 | 19 |
| Overfull hboxes | 0 | 0 |
| Undefined references/citations | 0 | 0 |
| LaTeX/package warnings | 0 | 0 |
| Errors | 0 | 0 |
| Underfull hboxes | 0 | 2 |

The two underfull diagnostics occur at `electronic_companion.log:769,776`, corresponding to `ec/ec_b_lean_and_checks.tex:16–18`. Neither affects the requested overfull or reference checks.

## 7. Verification boundaries

The supplied ledgers contain aggregated utility cells and contrast statistics. They support independent reconciliation of reported means, counts, differences and Holm adjustments. Independent reconstruction of the original signed-rank statistics from individual simulation outcomes requires the per-run archives.

The supplementary archive and data inventory asserted at `sections/sec7_conclusion.tex:15` could not be confirmed as a separate assembled submission artifact in the inspected workspace. The referenced component files are available locally.

**Final disposition — FAIL (P0=2, P1=4).** Both P0 findings are localized to `sections/sec6_experiments.tex`. Neither changes the central numerical findings, generated tables or formal verification results.

No repository files were modified.