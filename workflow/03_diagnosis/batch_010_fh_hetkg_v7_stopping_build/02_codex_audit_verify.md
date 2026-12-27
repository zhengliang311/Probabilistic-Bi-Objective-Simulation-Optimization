# Independent Read-Only Re-Audit — FH-HetKG v7, Cycle 1

**Verdict: FAIL**

Three of the four original P0 findings are closed. **P0-B remains blocking.** The repaired integration passes every original counterexample, but new intermediate-tilt probes produce erroneous eligibility decisions in both directions. I also reproduced an erroneous exclusion on an actual paid development site.

The K=4 planning and execution checks passed.

## 1. Protected directories and source integrity

| Verification | Independent result |
|---|---|
| Repository HEAD | `5865618b7cfdc79cda472fe8cc6243f77a5500f4` |
| Protected directories | 14/14 exist |
| `git diff --name-only HEAD -- <14 dirs>` | Empty, exit 0 |
| Frozen dependency hashes | 55/55 match |
| Frozen dependencies Git-tracked | 55/55 |
| v7 source files independently recomputed | 6/6 |
| New v7 files pending Git tracking | 9 |
| Repository writes | Zero |
| Server operations | Zero |

Independently recomputed `V7_SOURCE_SHA256` matches both builders.

```text
cc7b2f60e9c660e3030521696fad346d8ff11f03015db5f41edcd950b3afe9c8
```

**PASS.**

## 2. P0-A — K=4 planning and execution exactness

**CLOSED.**

### Original singleton incumbent witness

I reconstructed the specified singleton with \(f=(0.7,0.7)\), objective and noise variances \((0.01,0.01)\), and reference \((1.2,1.5)\).

The frozen objective split was `0.07940964113240429`. The original problematic cutoff observation now enters bin 3 consistently.

| Bin | Planned probability | Replayed probability |
|---|---:|---:|
| 0 | 0.0272032010286377 | 0.0272032010286377 |
| 1 | 0.4863983994856814 | 0.4863983994856814 |
| 2 | 0.2321414353167145 | 0.2321414353167144 |
| 3 | 0.2542569641689669 | 0.2542569641689669 |

Maximum discrepancy was **\(8.33\times10^{-17}\)**. The unit-reference witness also passed.

### All partition kinds and selected jobs

I replayed raw objective readings through `PartitionSpec.bin`, independently reconstructed continuous constraint interval masses, and integrated entry-corner probabilities.

| Experiment | Cases | Maximum absolute error |
|---|---:|---:|
| Objective | 8 | \(3.33\times10^{-16}\) |
| Constraint | 32 | \(3.89\times10^{-16}\) |
| Entry, threshold below \(\tau\) | 8 | \(4.44\times10^{-16}\) |
| Entry, threshold equal to \(\tau\) | 16 | \(6.66\times10^{-16}\) |
| Het-RZDT2 Path A, B60, s100 | 11 selected jobs | \(3.33\times10^{-16}\) |
| Het-RZDT2 Path B, B60, s100 | 20 selected probes | \(7.77\times10^{-16}\) |

An additional explicit 24×9 joint-atom reconstruction covered 9,240 supported count states. Maximum transition-probability discrepancy was \(2.35\times10^{-15}\).

All results satisfy `< 1e-14`.

### Count-state and portfolio mathematics

Independent enumeration covered \(h=8\), \(H=8,12,16\), tilt weights \(0,0.35,0.7,1\), and an additional general four-bin latent mixture.

| Verification | Independent result |
|---|---:|
| Distinct recombining states | 495 |
| Represented ordered tree nodes | 87,381 |
| Child links and multiplicities | All correct |
| Forced-duration tower error | \(5.55\times10^{-17}\) |
| Conditional-curve reconstruction error | \(1.67\times10^{-16}\) |
| Path A ordered-tree comparisons | 60 |
| Path A maximum Q discrepancy | 0 |
| Path A relaxed upper-value error | \(5.55\times10^{-17}\) |
| Path B single-probe branches | 240 |
| Path B paired-probe branches | 1,440 |
| Path B exhaustive branch-value error | \(1.11\times10^{-16}\) |
| Path B returned-suffix regret | 0 |
| Path B expected-Q error | \(2.78\times10^{-17}\) |
| Path B independent LP error | \(1.67\times10^{-16}\) |

The Path A sup-norm inequality held in all 60 comparisons, including 28 nonzero gaps. One example gave

\[
2.315765\times10^{-5}\leq4.166631\times10^{-4}.
\]

All 2,460 independently solved primal LPs had at most one fractional job. All 512 nonzero Path B branch gaps satisfied their certificates.

**PASS. No new K=4 planning blocker identified.**

## 3. P0-B — Admission integration

**OPEN — BLOCKING.**

### Original adversarial witnesses

All eight original probability witnesses now pass.

| Witness | v7 | Independent reference |
|---|---:|---:|
| Full tilt, \(\mu=-1.8\) | 0.619699688627 | 0.619699688627 |
| Fitted AlwaysTilt Het-RZDT2 | 0.740728561333 | 0.740728561916 |
| Uncertain offset, \(\lambda=0.5\) | 0.695995047025 | 0.695995047025 |
| Uncertain offset, \(\lambda=1\) | 0.619604118207 | 0.619604118207 |
| Correlated offset-location | 0.702748536638 | 0.702748536638 |
| Gaussian, \(\rho=0.95\) | 0.628446845460 | 0.628446845460 |
| Gaussian, \(\rho=-0.95\) | 0.813721991605 | 0.813721991605 |
| Rank-deficient, \(\rho=-1\) | 0.836498663795 | 0.836498663795 |

Maximum absolute error was \(5.84\times10^{-10}\), with **zero original eligibility disagreements**.

The rare-tail witness also passed.

- v7 log probability was `-873.326009000659`.
- Independent scaled adaptive integration gave `-873.326009001701`.
- Absolute log error was \(1.04\times10^{-9}\).

### New adversarial counterexamples

All four cases below use \(h=a=\kappa=\tau=0\), \(\alpha=0.05\), and positive-definite diagonal covariance matrices.

\[
V_A=\operatorname{diag}(0.75,0.04,0.16,0.04),
\]

\[
V_B=\operatorname{diag}(0.50,0.09,0.16,0.04).
\]

| Covariance | \(\lambda\) | \(\mu\) | v7 | Independent | Absolute error | Decision |
|---|---:|---:|---:|---:|---:|---|
| \(V_A\) | 0.35 | −2.2920 | 0.748009323 | **0.752423426** | 0.004414104 | False exclusion |
| \(V_A\) | 0.70 | −2.3040 | 0.749530526 | **0.750530389** | 0.000999863 | False exclusion |
| \(V_B\) | 0.35 | −2.2064 | 0.750203252 | **0.749767009** | 0.000436243 | False admission |
| \(V_B\) | 0.70 | −2.2259 | 0.750054973 | **0.749980569** | 0.000074404 | False admission |

**All four exceed the requested \(10^{-5}\) tolerance. All four reverse eligibility.**

For the independent reference, I solved the monotone mixture-CDF boundary by bisection, integrated conditional Gaussian location analytically, and integrated over scale, offset and tilt slope. Quadrature orders 32, 64, 96 and 128 agreed within \(6\times10^{-16}\) on these four cases.

### Actual fitted development-state failure

I independently intercepted the active posterior of `FH-HetKG` on **Homo-Null-20, B=160, seed 104**, immediately after evaluation 49.

Paid site 0 had normalized objective means \((0.57664523,0.73086575)\), placing it strictly inside the physical reference box.

| Quantity | Value |
|---|---:|
| \(\mu\) | −0.457695802260 |
| \(h\) | −2.619540371654 |
| \(a\) | −0.102440469147 |
| \(\kappa\) | −0.003915161118 |
| \(\lambda\) | 0.087626802855 |
| Standardized threshold | 0.146337888938 |
| v7 admission probability | **0.748742384645** |
| Independent order 72 | 0.751794374342 |
| Independent order 100 | 0.751794374331 |
| Independent order 140 | **0.751794374332** |

The absolute error was **0.003051989688**.

Recomputing all 36 paid-site probabilities changed the eligible set from **11 to 12 sites**. Site 0 was the sole threshold disagreement. The selected five-site frontier remained `[22,23,27,28,35]` in this snapshot.

I also observed erroneous exclusions on fitted opening candidates in HD-Skewed-20 and HD-Spectral-30.

### Root cause and required correction

[Surrogate integration, lines 1271–1291 and 1333–1345](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1271) evaluates a clipped conditional CDF on a finite location quadrature. Intermediate-tilt refinement stops at \(12\times10\times20\) nodes. Adaptive correction applies only when both scale and slope are fixed.

The remaining uncertain-scale-and-tilt cases require more accurate integration. The conditional location-boundary formulation used for the independent reference provides a concrete correction route. The four new witnesses and the fitted paid-site case should become regression tests.

## 4. P0-C — Interrupted episodes and budget validation

**All seven required mutations are rejected by both validators.**

I generated six actual interrupted Het-RZDT2 two-site records at B=60, seed 100, independently injecting forced rebuilds and support failures on draws 1, 2 and 4.

| Interruption draw | Reserved | Committed | Delivered | Released | Suffix |
|---:|---:|---:|---:|---:|---|
| 1 | 16 | 1 | 1 | 15 | `[]` |
| 2 | 16 | 2 | 2 | 14 | `[]` |
| 4 | 16 | 4 | 4 | 12 | `[7,7]` |

Both validators accepted all six valid records. Every run reconciled to 14 initial evaluations, 44 episode draws and two audits.

| Mutation | `validate_v7_record` | `_validate_row` |
|---|---|---|
| Mid-suffix `suffix=[]` | Reject | Reject |
| Mid-suffix `suffix=[0,0]` | Reject | Reject |
| `n_replications=-1` | Reject | Reject |
| `total_physical_evals=0` | Reject | Reject |
| `n_audit_repeats=65` | Reject | Reject |
| `n_seq_rep=65` | Reject | Reject |
| Probe interruption with nonempty suffix | Reject | Reject |

All four valid bins occurred naturally. Both validators rejected bins −1 and 4, missing bins, inconsistent releases and excessive branch LP gaps.

### Additional P1-D — Aggregate replication diagnostics remain insufficiently reconciled

I found a separate validation gap in [runner_v7.py, lines 124–192](s_hetmoo_2026/s_hetmoo_v7/runner_v7.py#L124).

The actual draw-4 interrupted record contained:

- Eight distinct initial sites.
- Twenty-three distinct delivered probe coordinates.
- Seventeen delivered continuation draws.
- Two audits.
- Thirty-three reported unique designs.

Both validators accepted a change of `n_audit_repeats` from zero to one in its two mirrored fields, although the maximum possible unique-design count then becomes

\[
8+23+(2-1)=32<33.
\]

Both also accepted internally balanced aggregate fields claiming zero sequential repeats despite the 17 delivered continuation draws.

The original seven regressions are closed. This additional diagnostic gap warrants a direct consistency check against delivered probe coordinates. I observed no execution-time miscount.

## 5. P0-D — Seed isolation

**CLOSED.**

Independent sentinels intercepted RNG initialization and problem construction.

| Interface | Invalid inputs rejected | Valid inputs accepted |
|---|---:|---:|
| `FHHetKGOptimizer.run` | 31/31 | 15/15 |
| `run_single_experiment` | 31/31 | 15/15 |
| `shard_binding` | 31/31 | 15/15 |

Invalid inputs included `np.timedelta64(100,"ns")`, Python and NumPy booleans, floats, non-integer objects, 99, 105 and every integer from 300 through 319.

All accepted combinations of Python `int`, `np.int64` and `np.uint64` with seeds 100–104 passed.

Invalid seeds reached neither RNG initialization nor problem construction. No confirmation-seed simulation occurred.

## 6. P1-B, P1-C and retained findings

### P1-B — Steep-tilt Fisher information

**CLOSED.**

| Witness \((m,v,h,a,\kappa)\) | \(1-vI_{\mu\mu}\) |
|---|---:|
| `(-2,4,-13,-1,4)` | \(8.1497183\times10^{-7}\) |
| `(-1,1,-11,-1,-2)` | \(1.8222272\times10^{-5}\) |

Both remainders are strictly positive. Six actual one-site assimilation trials succeeded with zero inference exceptions and zero false rebuilds.

### P1-C — Degenerate tilted atoms

**CLOSED.**

For \(V=\operatorname{diag}(0,0,0.05,0.04)\):

| Verification | Result |
|---|---:|
| Atoms | 24 |
| Mislabeled atoms | 0 |
| Mislabeled probability mass | 0 |
| Total probability mass | 1 |
| Infeasible atom mass | 0.02244833193029009 |
| Independently checked target mass | 0.022448331930290093 |

### Original P2-01 — Singleton log preservation

**PASS at \(h=H=8\).**

All 16 positive-duration log gains remained finite despite ordinary-value underflow. `stopping_plan`, `two_site_plan` and `commit` selected rival job 1 with blocks `[0,8]` and

\[
\log Q=-793.873063289531.
\]

### Previously identified findings still reproducible

| Finding | Independent confirmation |
|---|---|
| **P1-A** | Eight-draw online scale precision gain remains 2.144100288032 versus exact Gaussian block information 3.499752149787. |
| **P2-A** | `_choose_lambda` still truncates \(10^{-7}/1\) and \(4\times10^{-13}/8\times10^{-13}\) to zero. |
| **P2-B** | At \(H=16\), a positive incumbent continuation with log gain −934.36342317 is lost beside the rival's −793.87306329. |

## 7. Mandatory pytest and pilot builders

I executed the requested test module with bytecode generation, pytest caching and external plugin autoload disabled.

```text
======================== 62 passed in 72.01s (0:01:12) ========================
```

**Exit 0. Zero failures. Zero warnings.**

Environment: Python 3.13.12, pytest 9.0.3, NumPy 2.4.3, SciPy 1.17.1, Haswell OpenBLAS.

| Builder | Runs | Cells | Shards | Frozen dependencies | Exit |
|---|---:|---:|---:|---:|---:|
| `build_v7_ident_pilot.py` | 360 | 9 | 24 | 55/55 | 0 |
| `build_v7_dev_pilot.py` | 960 | 17 | 60 | 55/55 | 0 |

Both completed in memory. No manifests or bundles were exported.

## 8. Final assessment

The K=4 upgrade, raw-unit partition repair, stopping recursion, portfolio certificates, interruption handling, seed guard and two targeted P1 repairs passed independent verification.

**Intermediate-tilt admission integration remains the decisive blocker.** It produces incorrect eligibility decisions on supported positive-definite posterior distributions and on an actual paid development site.

I recommend withholding identification and development dispatch until P0-B is corrected. The additional replication-diagnostic reconciliation can be addressed alongside that repair.

This audit establishes local numerical and implementation findings. Full-panel performance and HPC portability remain unverified. No repository files were modified.

# Verdict: FAIL

**P0 Count: 1**  
**P1 Count: 2**  
**P2 Count: 2**