# **BLOCKED (P0 = 1)**

All explicitly requested counterexamples pass. However, independent verification exposed one remaining P0-A winner reversal.

### Remaining blocker

[analytic_switch_v8.py:466–473](s_hetmoo_2026/s_hetmoo_v8/analytic_switch_v8.py#L466)

Change only the paid incumbent’s objective SDs from `0` to `0.025` in the P0-A fixture.

| Action | Independent quadrature | Implementation |
|---|---:|---:|
| Paid repeat | **+5.60783171e−19** | −6.83112648e−18 |
| Opening 1 | 2.86102521e−26 | 2.86102521e−26 |
| Opening 2 | 2.38788150e−23 | 2.38788150e−23 |

**Correct winner — paid repeat. Actual winner — Opening 2.**

Both pruning settings fail. The cell mass falls to `0.9999999999999987`, bypassing the exact baseline correction and allowing cancellation to destroy the gain. All three live switch arms reproduce the reversal with fixed predictive fields.

### Requested checks

| Check | Verdict |
|---|---|
| P0-A, specified zero-SD fixture | **PASS** — `1.0776742626553695e−19`, both pruning settings |
| Forced-deletion limit | **PASS** — `−0.03749999999999887` |
| P0-B | **PASS** — bitwise-identical scores across all six configurations. Opening 2 wins at `7.6461701719656165e−25`, including live A00 screening |
| P1-2 | **PASS** — injected `1e−6` shift at ED step 25, site 18, makes both equivalence flags false. All three unmodified B=80 replays pass |
| Protected directories | **PASS** — 20/20 present, scoped Git diff empty before and after |
| Live arms and seeds | **PASS** — five Python/NumPy/SciPy numerical paths. Only seeds 100–104 admitted |
| Requested pytest | **PASS** — 103/103, zero warnings, exit 0, 214.68 s |

The audit was read-only. No project files were modified. The v8 source remains untracked.

**Final disposition — BLOCKED (P0 = 1).** The positive-SD cancellation remains unresolved and is undetected by the current regression suite.

