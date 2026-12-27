# Independent Final Confirmation Audit — FH-HetKG v7

**Verdict: FAIL**

All five Cycle 1 admission counterexamples are repaired. However, independent adversarial quadrature exposed **three new erroneous eligibility decisions**, including two positive-definite covariance cases. P0-B remains open.

## 1. Source integrity and isolation

| Verification | Independent result |
|---|---|
| Repository HEAD | `5865618b7cfdc79cda472fe8cc6243f77a5500f4` |
| Protected directories | 14/14 present |
| `git diff --name-only HEAD` across protected directories | Empty, exit 0 |
| Frozen dependency hashes | 55/55 match |
| Frozen dependencies Git-tracked | 55/55 |
| Aggregate source identity | PASS |
| Repository writes | Zero |
| Server operations | Zero |

Independently recomputed `V7_SOURCE_SHA256` matches both builders.

```text
c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51
```

**Isolation limitation.** Only the three authorized files have modification timestamps after the Cycle 1 audit. All nine v7 files remain untracked. The previous aggregate `cc7b2f60...` excludes the cluster scripts, and no individual Cycle 1 baseline was found. Byte-for-byte continuity of the five unchanged files therefore remains unverified.

## 2. P0-B — Intermediate-tilt admission integration

### Cycle 1 counterexamples — 5/5 PASS

| Witness | v7 | Independent reference | Absolute error |
|---|---:|---:|---:|
| \(V_A,\lambda=0.35\) | 0.752423426235 | 0.752423426230 | 4.87e−12 |
| \(V_A,\lambda=0.70\) | 0.750530388913 | 0.750530388916 | 2.39e−12 |
| \(V_B,\lambda=0.35\) | 0.749767008692 | 0.749767008683 | 9.23e−12 |
| \(V_B,\lambda=0.70\) | 0.749980568859 | 0.749980568884 | 2.57e−11 |
| Homo-Null-20 fitted site 0 | 0.751794374386 | 0.751794374332 | 5.41e−11 |

I independently intercepted the actual Homo-Null-20, B=160, seed 104 posterior after evaluation 49. The 36-site state and site-0 parameters matched the archived witness. Site 0 is correctly eligible.

### Original eight witnesses — 8/8 PASS

| Witness | v7 | Independent reference |
|---|---:|---:|
| Full tilt, \(\mu=-1.8\) | 0.619699688627 | 0.619699688627 |
| Fitted AlwaysTilt | 0.740728561333 | 0.740728561916 |
| Uncertain offset, λ=0.5 | 0.695995047025 | 0.695995047025 |
| Uncertain offset, λ=1 | 0.619604118207 | 0.619604118207 |
| Correlated offset-location | 0.702748536638 | 0.702748536638 |
| Gaussian, ρ=0.95 | 0.628446845460 | 0.628446845460 |
| Gaussian, ρ=−0.95 | 0.813721991605 | 0.813721991605 |
| Rank-deficient, ρ=−1 | 0.836498663795 | 0.836498663795 |

Maximum absolute error was **5.84e−10**, with zero eligibility disagreements. The additional correlated λ=0 and λ=1 endpoint checks passed. Rare-tail absolute log error was 1.04e−9.

The original AlwaysTilt comparison used its archived full posterior because the current K=4 trajectory did not revisit that state.

### Six new adversarial probes — FAIL

| Case | λ | μ | v7 | Independent | Absolute error |
|---|---:|---:|---:|---:|---:|
| Correlated C1 | 0.43 | −2.268740 | 0.749000177 | 0.749000177 | 3.62e−11 |
| Correlated C2 | 0.81 | −1.601135 | 0.751000079 | 0.751000079 | 7.72e−14 |
| Narrow location | 0.70 | −2.025591 | 0.748997846 | 0.749000066 | **2.22e−6** |
| Degenerate location | 0.70 | −2.029557 | 0.754816612 | 0.750999820 | **3.82e−3** |
| Positive-definite P1 | 0.70 | −1.955891 | 0.749817814 | 0.749000222 | **8.18e−4** |
| Positive-definite P2 | 0.70 | −1.959045 | 0.751774218 | 0.751000165 | **7.74e−4** |

Four of six exceed the required \(10^{-6}\) tolerance.

### Decisive threshold counterexamples

I independently located the 0.75 decision boundaries for the three failing covariance families and evaluated intermediate locations.

| Covariance | μ | v7 | Independent | Decision |
|---|---:|---:|---:|---|
| Narrow | −2.0275732 | 0.749998907 | **0.750001101** | False exclusion |
| Degenerate | −2.0238895 | 0.751909404 | **0.748138298** | False admission |
| Positive-definite | −1.9568244 | 0.750398794 | **0.749593253** | False admission |

All three use \(h=a=\kappa=\tau=0,\ \alpha=0.05,\ \lambda=0.70\), with covariance coordinates ordered as \((\mu,h,a,\kappa)\).

\[
\begin{aligned}
V_N&=\operatorname{diag}(10^{-8},0.04,0.49,0.25),\\
V_D&=\operatorname{diag}(0,0.04,0.49,0.25),\\
V_P&=\operatorname{diag}(0.0009,0.0049,0.36,0.04).
\end{aligned}
\]

Independent references used analytical conditional-offset integration with high-order Gauss–Hermite and Gauss–Legendre quadrature. The degenerate and positive-definite crossings were additionally confirmed through analytical conditional-scale integration with independently solved mixture boundaries.

### Root cause

[Surrogate integration, lines 1392–1403](s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py#L1392) excludes zero-conditional-variance rows from subsequent refinement. Positive-variance rows can exhaust the maximum quadrature order before convergence.

Instrumented production calculations for the positive-definite crossing gave:

| Quadrature order | Admission probability |
|---|---:|
| 16×16×12 | 0.778933422 |
| 24×24×16 | 0.746916809 |
| 32×48×24 | 0.747480309 |
| 48×80×48 | 0.750398794 |
| Independent reference | **0.749593253** |

The final refinement changed probability by 0.002918485, yet the routine returned that unconverged estimate.

**P0-B remains OPEN — BLOCKING.** Refine degenerate rows and provide a reliable integration fallback when the final quadrature orders disagree materially.

## 3. P1-D — Delivered-coordinate reconciliation

I independently exercised actual two-site interruptions on Het-RZDT2, B=60, seed 100, using forced rebuilds and support failures.

| Verification | `validate_v7_record` | `_validate_row` |
|---|---|---|
| Valid interrupted records | 4/4 accepted | 4/4 accepted |
| Mirrored audit repeat 0→1 | 4/4 rejected | 4/4 rejected |
| Balanced zero sequential repeats | 4/4 rejected | 4/4 rejected |
| Draw-1 premature suffix | 2/2 rejected | 2/2 rejected |
| Reconstructed Cycle 1 aggregate mutations | 2/2 rejected | 2/2 rejected |

The draw-1 records correctly counted 22 distinct delivered coordinates against 23 planned coordinates.

The current draw-4 trajectory contained 27 distinct episode coordinates and 12 continuation draws. A separate in-memory reconstruction matching the archived 23 distinct coordinates, 17 continuations and 33 unique designs confirmed both original rejection requirements.

**Original P1-D mutations CLOSED.**

### Additional P1 finding — Impossible undercount accepted

Both validators accepted the following balanced mutation of the actual draw-4 record.

| Field | Valid | Mutated |
|---|---:|---:|
| `n_unique_designs` | 37 | **26** |
| `n_replications` | 23 | 34 |
| `n_seq_explore` | 29 | 18 |
| `n_seq_rep` | 17 | 28 |
| Distinct delivered episode coordinates | 27 | 27 |

Reporting 26 unique designs is impossible when 27 distinct coordinates were physically delivered.

[runner_v7.py, lines 182–186](s_hetmoo_2026/s_hetmoo_v7/runner_v7.py#L182) enforces the upper bound but omits the corresponding lower bound. Both validators also accepted 36 unique designs despite a recorded zero-based `site_id=36`.

No execution-time miscount was observed. This is a non-blocking validation defect.

## 4. Full pytest and builders

Executed with bytecode generation, pytest caching and external plugin autoload disabled.

```text
======================= 69 passed in 151.29s (0:02:31) ========================
```

**69/69 passed, zero warnings, exit 0.**

| Builder | Runs | Cells | Shards | Dependencies | Exit |
|---|---:|---:|---:|---:|---:|
| `build_v7_ident_pilot.py` | 360 | 9 | 24 | 55/55 | 0 |
| `build_v7_dev_pilot.py` | 960 | 17 | 60 | 55/55 | 0 |

Both builders completed in memory. No manifests or bundles were exported.

## 5. Final assessment

The five previous admission failures and both requested accounting mutations are repaired. The new quadrature counterexamples establish that intermediate-tilt eligibility remains numerically incorrect on supported covariance distributions.

**Withhold identification and development dispatch pending P0-B correction.**

Counts below cover this focused Cycle 2 audit. Previously retained findings outside the requested scope were not recounted.

# Verdict: FAIL
**P0 Count: 1**  
**P1 Count: 1**  
**P2 Count: 0**