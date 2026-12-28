# BLOCKED (P0 = 2)

All seven original counterexamples now pass. Independent verification exposed **two further acquisition winner reversals** and one remaining P1-2 coverage gap. The warning-strict regression suite passed completely.

## P0 blockers

### 1. Switch valuation loses positive incumbent gains

`analytic_switch_v8.py:435–438,482–495`

Reusing the original P0-3 fixture and changing only the paid incumbent’s correlation from `0` to `0.075` produces the following results.

| Action | Independent quadrature | Implementation |
|---|---:|---:|
| Paid repeat | **1.07767426e−19** | −3.46944695e−18 |
| Opening 1 | 2.86102521e−26 | 2.86102521e−26 |
| Opening 2 | 2.38788150e−23 | 2.38788150e−23 |

**Correct winner — paid repeat. Actual winner — opening 2.** Both pruning settings fail.

The subtraction of the incumbent baseline destroys the positive hinge gain. Put-call parity independently confirms the quadrature result. The scalar implementation already handles this case correctly.

### 2. Scalar valuation discards representable objective tails in large batches

`analytic_switch_v8.py:221–235,499–505,683–710`

With paid front `(.2,.2)`, probability 1, and openings having means `(.5,.5)`, admission `.9`, correlation `.1`, and objective SDs `.03` and `.03125`:

| Batch size | Opening 1 | Opening 2 | Winner |
|---|---:|---:|---|
| 2 | 1.34542085e−26 | 7.64617017e−25 | 2 |
| 512 | 0 | 0 | 1 |
| 1,600 | 0 | 0 | 1 |

Additional openings have SD `.01`. Independent integration confirms the two-row prices. Both pruning settings reproduce the reversal.

The large-array `_ei` shortcut drops tails beyond nine standard deviations. I also reproduced the defect through the live A00 `_screen` with fixed predictive fields. Site 804 scored `5.54837931e−37` individually and zero in its 256-row batch.

## Original findings

Every original counterexample was independently executed using `python -B -c`.

| Finding | Verdict | Verified evidence |
|---|---|---|
| P0-1 | **PASS** | Sparse and cubic DP agree on \(V=0.770224\), \(d_2=0.4320000000000001\), witness `[0,1]`, including the 64-site extension. |
| P0-2 | **PASS** | Row 6331 gives \(\rho_1=0.415389251110544\). Both Gaussian endpoints select opening 2 with log scores −1165.388448 and −535.965310. Zero upper-bound violations across 120,240 comparisons over \(\lvert a\rvert\le25\). |
| P0-3 | **PARTIAL** | Original switch and scalar prices match independent quadrature. Opening 2 wins all four configurations. CDF endpoint equals `1.1285884059538324e−19`. Two additional reversals remain above. |
| P0-4 | **PASS** | Both resolutions return zero held-out gain, `identified=False`, `decision="unidentified"`. Positive control returns `veto`, with denominator `1.6e−5`. |
| P1-1 | **PASS** | Selected gain `0.186804`, full-DP gain `0.193000`, omitted gain `0.006196`, logged bound `0.453196000001`. |
| P1-2 | **PARTIAL** | Both original rank-preserving `0.01` shifts fail numerical equivalence. The inclusive `1e−9` tolerance works. Inline EFI repeat scores remain unchecked. |
| P1-4 | **PASS** | Both acquisition modes select unvisited site 1, including reordered and separately priced batches. |

### Remaining P1-2 gap

`optimizer_v8.py:208–222` records `compute_kg_rep`, but misses inline feasibility-discovery repeat scores at `s_hetmoo_v2/optimizer_v2.py:810–825`.

The B=80, seed-100 replays encountered four such ED decisions and fifteen MG decisions. An in-memory, rank-preserving `1e−6` change to ED repeat site 18 at step 25 still returned `identical=True` and `numerically_equivalent=True`.

All three unmodified replays passed, with measured discrepancies below `2.01e−13`.

## Integrity and execution

| Check | Result |
|---|---|
| Protected directories | **PASS** — 20/20 present. Scoped `git diff --stat HEAD` empty before and after testing, exit 0. Five pre-existing untracked historical bundles unchanged. |
| Live optimizer fairness | **PASS** — all five arms use Python/NumPy/SciPy. Native batch DP remains confined to offline verification and testing. |
| Seed isolation | **PASS** — only 100–104 admitted. All 40 prohibited seeds rejected across all five entry points. |
| Requested pytest command | **PASS — 96/96, zero warnings, exit 0, 126.00 s.** |

The audit was read-only. No source modifications, remote submissions or performance panels were made. The current v8 implementation is untracked, so the two additional defects cannot be reliably attributed to a particular repair commit.

**Final disposition — BLOCKED (P0 = 2).** Neither winner reversal is detected by the current 96-test suite.

