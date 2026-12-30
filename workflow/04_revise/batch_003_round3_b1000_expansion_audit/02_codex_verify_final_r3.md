# Round-3 Final Pre-Submission Audit

**VERDICT: HOLD (P0=1, P1=2)**

Read-only audit completed against the current sources, saved numerical results, compiled PDFs, logs and Git working tree at `37bec25`. No files were modified.

## 1. Round-3 P0 checklist

| Item | Status | Verified result |
|---|---|---|
| P0-A Negative-VoI precision | ✅ PASS | All six manuscript locations use appropriately qualified estimated rankings. No direct Corollary 1 realization or exact-optimality claim remains. |
| P0-B Horizons and ties | ✅ PASS | Both menus, zero-based indexing, coefficients \( -1/2,-3/8,-7/8 \), and terminal-edge tie rule verified against implementation. |
| P0-C Notation | ✅ PASS | Zero residual neutral-score \(N(S)\) collisions. \(W_2(S)\) consistently adopted. |
| P0-D Method definitions | ❌ OPEN | Eight ablation labels and FH-HetKG-Unrep completion counts are correct. Checkpoint policy attribution conflicts with the implementation. |
| P0-E Tables and scripts | ✅ PASS | Both scripts clean of prohibited paths. Verifier **EXIT=0**. All requested table dimensions and numerical entries verified. |

### Independent numerical reconciliation

All quantities below are in \(10^{-6}\), calculated from the saved scramble-level observations.

| Action 1308 versus 983 | Gain 1308 | Gain 983 | Difference |
|---|---:|---:|---:|
| Legacy \(L_2\) | −46.51 | 39.30 | −85.81 |
| Locked neutral repricing | 55.00 | 77.77 | −22.77 |
| Reoptimized \(W_2\) | 96.18 | 74.17 | +22.01 |
| Reoptimized \(W\) | 97.81 | 73.05 | +24.77 |

Standalone 95% CI **[−46.62, −46.39]**, standalone UCB **−46.41**, paired UCB **−85.71**. All match. Estimated rank changes from **6,926 to 1**.

Table 3 contains 13 rows, including Panel A row 3 at `248.72 / 308.56 / −59.84`. EC selectors contain 30 × 16 data cells by row and column. Both production longtables contain 47 rows, with all 94 records reconciled against the bundle.

## 2. Key P1 checklist

- ✅ Theorem 1(i) half-jump qualification and 1(iii) positive-part identity.
- ✅ §3.2 antichain trichotomy and §4.2 loading inequality.
- ✅ §2.1 narrowed literature claims and Bringmann2017 SoCG entry. **51/51 citations resolved**.
- ✅ Held-out inputs `59.69/62.13`, `73.34/96.26`, `74.20/97.88`, including corresponding action IDs.
- ✅ Disjoint ED BoTorch windows and extreme-coding bounds `[29.88%, 30.01%]`.
- ⚠️ Het-RZDT2 percentage bound correct. Absolute bound needs outward rounding.
- ✅ Both legacy Lean declaration mappings match `StructuralOR.lean`.
- ❌ Residual compilation-log language in EC B.1.

## 3. Five-item release gate

| Gate | Result |
|---|---|
| Anonymization and unpublished precursor screening | ✅ No identifying metadata or prohibited precursor matches |
| Main compilation | ✅ 45 pages, 0 overfull, 0 undefined, 0 warnings |
| EC compilation | ✅ 22 pages, 0 overfull, 0 undefined, 0 warnings |
| Numerical verification and tables | ✅ EXIT=0, requested tables reconciled |
| Protected and frozen tracked isolation | ✅ 22 directories + four additional scopes, 209 tracked files, HEAD/staged/unstaged diffs each **0 bytes** |

Git status separately reports five untracked source archives inside protected cluster directories. The new manuscript and verification bundle are also untracked. The requested tracked-diff criterion passes.

## 4. Findings requiring correction

**P0-D — Incorrect checkpoint policy attribution.**  
`sections/sec6_experiments.tex:16,45` attributes Studies 1 and 3 and actions 5266/983 to SHetKG. All six saved profiles identify `A11`. The actual constructors are `s_hetmoo_v8/stageA0_verify.py:530` and `cluster/option1_b1000_20261230/run_v8_b1000.py:55`, both invoking `RPRHetKGOptimizer`. Production SHetKG uses `SHetKGOptimizer` with a separate semiparametric tail model. Distinguish these policies in §§6.1–6.2 and EC D, including the G/T model attribution.

**P1 — Absolute upper bound rounded inward.**  
`sections/sec6_experiments.tex:140` prints \( \le 0.000410223\). The archived witness difference is \(0.0004102235382395\). Use \( \le 0.000410224\). The reported **9.855%** bound remains correct.

**P1 — Residual audit-log language.**  
`ec/ec_b_lean_and_checks.tex:12` retains “compiling with exit code 0 and zero warnings.” Move that execution detail to the reproducibility archive and retain the formal verification scope.

Compiled sources reviewed:

:codex-file-citation{path="E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_option1_structural_b1000_20261230/main.pdf" purpose="source"}

:codex-file-citation{path="E:/从Dell移动到X1/科研同行/谭真/OR投稿/s_hetmoo_2026/paper/or_option1_structural_b1000_20261230/electronic_companion.pdf" purpose="source"}

**VERDICT: HOLD (P0=1, P1=2)**