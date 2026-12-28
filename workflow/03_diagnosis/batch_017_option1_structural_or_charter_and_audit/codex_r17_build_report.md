Implemented all seven requested files in [s_hetmoo_cov](s_hetmoo_2026/s_hetmoo_cov/), including the exact DPs, native accelerator, offline study CLIs, and four Lean proofs.

## Verification results

| Required check | Result |
|---|---|
| Lean 4.37.1 | **PASS** — exit 0, zero warnings, zero `sorry` |
| `pytest -W error -v` | **28/28 PASS** in 9.66 s |
| `structural_theorems --quick` | **PASS** — all four theorems |
| `git diff --name-only HEAD` | Only the pre-existing `workflow/ROADMAP.md` modification |

The Lean proofs depend exclusively on `propext` and `Quot.sound`. No protected directory or existing tracked file was modified by this work.

[Lean output](s_hetmoo_2026/s_hetmoo_cov/verification/lean.log) · [Pytest output](s_hetmoo_2026/s_hetmoo_cov/verification/pytest.log) · [Complete structural results and scaling](s_hetmoo_2026/s_hetmoo_cov/verification/structural_theorems.json)

### Numerical verification

- All 729 utility assignments and 1,000 martingale trials passed.
- Both coverage solvers passed all 2,187 archives, 73,629 reports and 13,122 deletions.
- All 871 pair-forbidding queries passed.
- Native C and NumPy agreed exactly across all 15 real paid archives and 96 MG posterior draws.
- At \(m=200\), coverage optimization with all deletions took **29.65 ms** on dense antichains and **41.75 ms** on random clouds.

GCC was unavailable locally. Native verification used Lean’s bundled Clang with `-O3`. The GCC compilation path and Python fallback are implemented.

## Offline empirical findings

**MG attribution confirmed a ranking reversal** using 16 fresh scrambles at both requested resolutions.

| MG comparison, 1,024 draws | Gain difference, 226 minus 1755 |
|---|---:|
| Legacy \(L_2\) | +0.000378279 |
| Locked neutral | −0.000059838 |
| Reoptimized neutral \(L_2\) | −0.000064588 |
| Sharp \(W\) | −0.000064649 |

Neutral pricing removed **117.07%** of the original gap, with a one-sided 95% Fieller lower bound of **117.00%**. All raw scramble vectors are preserved.

The dual-utility audit covered 2,899 saved reports. All 1,459 available stored utilities matched within \(6.67\times10^{-15}\). Fourteen of 115 baseline contrasts changed sign, with zero Holm significance flips.

[MG attribution](s_hetmoo_2026/s_hetmoo_cov/verification/attribution_mg.json) · [Terminal selectors](s_hetmoo_2026/s_hetmoo_cov/verification/terminal_selectors.json) · [Development](s_hetmoo_2026/s_hetmoo_cov/verification/fh_dev.json) · [Production](s_hetmoo_2026/s_hetmoo_cov/verification/shetkg_prod.json) · [Mechanism](s_hetmoo_2026/s_hetmoo_cov/verification/v72_mech.json)

## Remaining boundaries

- Both full-menu objectives passed all 5,337 MG actions at 4/8 draws. Full-resolution all-menu studies remain unexecuted.
- Production lacks 5,120 synthetic recommendation records. One development ablation record is missing.
- The Lean numeric pair identity uses zero-valued abstention. A separate optional-maximum proof covers arbitrary signed scores, since the empty-only zero fallback makes the unrestricted numeric statement false.

**Zero new closed-loop simulations, zero blind-seed runs, zero protected-directory edits.**

