**FAIL — 1 P0, 1 P1 — Hold Stage 2**

| Item | Verdict | Independent verification |
|---|---|---|
| P0-2 | PASS | Clean deterministic masks propagate through all four fitting paths, including `partial()`. Both spreads produce identical eligibility and probability 0.761750316 across A/B/C. |
| P0-6 | PASS | The binary cube retains nominations `[1,2,3,4]` and recovers pending split `(32,3,4,0.25)`. |
| NEW P0-A | PASS | Shared planning noise is 1.0. Both spreads produce identical planned mean variance 0.049905382 at B. |
| NEW P0-B | PASS* | Six initialization refreshes, centered ridge, bounded margins, mixture identity and Microgrid regression pass. Separate upstream leakage remains below. |
| P1-1 | PASS | Seed 104, call 33 matches fresh Cholesky at \(5.8857541\times10^{-10}\). Maximum relative error across seeds 100–104 is \(7.49\times10^{-14}\). |
| P1-2 | **FAIL** | Both named references reproduce correctly. Additional shifted-lognormal eligibility reversals and a zero-quantile division remain. |
| P1-7 | PASS | Paid-only greedy allocation and restricted dual bounds independently match for horizons 2 and 5. |
| P0-3*/Raw | PASS | Unflipped `[0,4,2]` preserved literally. Raw evaluates exactly 12 isotropic candidates. |
| **NEW P0-C** | **FAIL** | Discretionary spread changes shared mean-kernel selection through floating-point cancellation across A/B/C. |
| LOC | PASS | **1,097 / 1,100** = 5 + 284 + 344 + 269 + 195. |
| Git Diff | QUALIFIED PASS | Three reported pre-existing workflow modifications, zero tracked changes under `s_hetmoo_2026/`. Historical attribution cannot be established from the permitted metadata. |

**Execution evidence:** `pytest -W error` exited 0 with **93 passed, 1 deselected** in 215.64 seconds. The reserved-seed rejection test was excluded. Combined N=800 runtime was 158.54 seconds. No files edited or scheduler jobs launched.

### 1. NEW P0-C — Shared kernel-selection leakage

`mean_proposals.py:50–51,169–171` includes the kernel-independent full-archive `S/v` term when ranking candidates.

**Exact reproduction:** Use `problem()`, seed 102, budget 47, `NoCrossSiteVar`, and the production runner. Force discretionary pairs at site 0 at steps 30, 32, 34, 38, 40 and 42, followed by singletons there at 44 and 45. Open `[60]*5` at step 46. Preserve the mandatory schedule.

Return `[.3,.5,g+d]`, where `g=(x.sum()-296)/100`, `d=0` for initialization, mandatory calls and the final opening, `d=2` for the two singletons, and `d=±spread` for each discretionary pair.

| Quantity | ±0.5 | ±9 |
|---|---:|---:|
| Kernel loss difference | 0.013671875 | 0 |
| Selected kernel | Active | Isotropic |
| Next-site Gaussian forecast | 0.828308273 | 0.828450451 |
| Next-site logistic forecast | 0.670549184 | 0.670699510 |
| Reported cross-site updates | 0 | 0 |

Means, counts, exceedances, clean variance statistics and preceding expert losses are identical. The reversal reproduces across all three routes.

**Minimal fix:** Omit the common `S/v` contribution during kernel ranking at line 169. Preserve the complete `compressed_nll` calculation. An in-memory control restored identical kernels and forecasts.

### 2. P1-2 — Remaining quadrature failures

The original IG and Route B fixtures correctly return **0.750831891** and **0.744677844**.

Reuse `test_scap_hetkg.py:1036–1049`, changing only the indicated parameters, with `tau=0`.

| Pair | α | μ | SD | Computed | Independent reference |
|---|---:|---:|---:|---:|---:|
| ±9 | .50 | −6.30 | .60 | Division by zero | ≈1 |
| ±9 | .95 | 5.14 | 0 | .784561548 | .740910530 |
| ±18 | .05 | −11.02 | .54 | .750159595 | .749772228 |

Both numerical discrepancies reverse the 0.75 eligibility decision. Positive-quantile zero-SD and nonpositive feasible-support checks pass.

**Minimal fix:** At `variance_event.py:270–282`, return the direct result for `z=0`, handle negative quantiles through complementary integration for continuous variance laws, and extend support-adjusted integration to the shifted transition near the current branch boundary. The existing conditional formula reproduces 0.749772228 for the final fixture.

**Stage 2A remains unauthorized pending both corrections.**