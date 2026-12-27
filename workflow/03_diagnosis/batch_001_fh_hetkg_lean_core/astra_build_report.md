# FH-HetKG — Round 1 implementation report

**All seven authorized files are implemented. All 13 tests passed. The 800-evaluation benchmark completed in 127.82 seconds, meeting the 150-second target.**

No protected benchmark, engineering simulator, baseline, v2, manuscript, or existing results file was modified.

## 1. Implementation and line counts

Package directory — [s_hetmoo_2026/s_hetmoo_v3/](s_hetmoo_2026/s_hetmoo_v3/)

| File | LOC |
|---|---:|
| [__init__.py](s_hetmoo_2026/s_hetmoo_v3/__init__.py) | 11 |
| [joint_hetgp.py](s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py) | 388 |
| [tail_gp.py](s_hetmoo_2026/s_hetmoo_v3/tail_gp.py) | 160 |
| [fh_chv_kg.py](s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py) | 165 |
| [optimizer_v3.py](s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py) | 293 |
| [runner_v3.py](s_hetmoo_2026/s_hetmoo_v3/runner_v3.py) | 265 |
| [test_fh_hetkg.py](s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py) | 257 |
| **Core solver** | **1,006** |
| **Entire package** | **1,539** |

The runner supports all nine FH-HetKG configurations, parent SHetKG, and the five existing external comparators.

## 2. Exact timing results

Single-threaded local execution, development seed `100`.

| Problem | Budget | Wall time | Unique designs | Replications¹ | Recommendations |
|---|---:|---:|---:|---:|---:|
| Het-RZDT2 | 120 | 0.836363 s | 106 | 14 | 20 |
| HD-Sparse-20 | 120 | 0.947069 s | 105 | 15 | 12 |
| ED-Staff-24 | 120 | 1.213136 s | 111 | 9 | 2 |
| HD-Sparse-20 | 500 | **29.084245 s** | 486 | 14 | 27 |
| HD-Sparse-20 | 800 | **127.823803 s** | 786 | 14 | 25 |

¹ Includes six initialization anchor replications.

The final 800-evaluation run admitted all 25 recommended designs, with minimum posterior feasibility probability `0.981016`. The constraint variance amplitude was `tau_eta3 = 2.0`.

## 3. Numerical verification

The nonlinear variance recovery experiment used 80 training designs in 20 dimensions and 500 independent prediction locations.

| Variance model | Held-out log-variance RMSE |
|---|---:|
| Homoscedastic | 1.643735 |
| Linear | 1.637551 |
| **JointHetGP** | **0.266522** |

The nonlinear GP reduced RMSE by **83.7%** relative to the linear model. The homoscedastic control selected zero variance amplitude.

Additional verified properties include compressed REML equivalence, analytic gradients, individual-draw deletion, deterministic-objective handling, Probit concavity, Gaussian null shrinkage, positive skewness corrections, exact EHVI maximization, and finite-horizon deferral.

## 4. Full pytest output

Executed `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -v` with cache writing disabled and passing-test output enabled. The workspace prefix is abbreviated below.

```text
============================= test session starts =============================
platform win32 -- Python 3.13.12, pytest-9.0.3, pluggy-1.5.0 -- D:\miniconda3\python.exe
rootdir: <workspace>
collecting ... collected 13 items

s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_compressed_reml_and_draw_deletion PASSED [  7%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_analytic_scores PASSED [ 15%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_null_and_disjoint_nonlinear_variance PASSED [ 23%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_deterministic_reconditioning PASSED [ 30%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_probit_concavity_and_tail_shifts PASSED [ 38%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_bivariate_cdf_and_kg_limits PASSED [ 46%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_ehvi_against_200k_draws PASSED [ 53%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_horizon_deferral PASSED [ 61%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_exact_exploration_maximum_and_ablations PASSED [ 69%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_development_run[Het-RZDT2-120] PASSED [ 76%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_development_run[HD-Sparse-20-120] PASSED [ 84%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_development_run[ED-Staff-24-120] PASSED [ 92%]
s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py::test_development_run[HD-Sparse-20-500] PASSED [100%]

=================================== PASSES ====================================
__________________ test_null_and_disjoint_nonlinear_variance __________________
---------------------------- Captured stdout call -----------------------------
Held-out log-variance RMSE  GP 0.266522  linear 1.637551  null 1.643735
_____________________ test_development_run[Het-RZDT2-120] _____________________
---------------------------- Captured stdout call -----------------------------
Het-RZDT2  N=120  0.836362700 s  unique=106  recommendations=20
___________________ test_development_run[HD-Sparse-20-120] ____________________
---------------------------- Captured stdout call -----------------------------
HD-Sparse-20  N=120  0.947068900 s  unique=105  recommendations=12
____________________ test_development_run[ED-Staff-24-120] ____________________
---------------------------- Captured stdout call -----------------------------
ED-Staff-24  N=120  1.213136200 s  unique=111  recommendations=2
___________________ test_development_run[HD-Sparse-20-500] ____________________
---------------------------- Captured stdout call -----------------------------
HD-Sparse-20  N=500  29.084244700 s  unique=486  recommendations=27
============================= 13 passed in 33.46s =============================
```

**Exit code `0`.**

## 5. Mathematical and numerical findings

- **REML compression.** Retaining the parameter-independent \(-\frac12\sum_i\log n_i\) term makes compressed and expanded likelihoods numerically comparable.
- **ARD identifiability.** Weak log-normal shrinkage prevented early near-zero relevance estimates from becoming effectively irreversible during warm starts.
- **Deterministic responses.** Exact agreement across replicated observations now identifies the zero-noise boundary, including when the unknown deterministic mean has nonzero LOO interpolation error.
- **Exploration speed.** The inequality \(\mathrm{KG}_{\mathrm{exp}}\leq\mathrm{EHVI}\) permits exact elimination of candidates that cannot improve the incumbent acquisition value. Independent exhaustive comparisons verified the selected maximizer.
- **Finite-correlation limit.** At \(\rho=0.999999\), \(q=0\), and unit EHVI, the exact formula differs from its limiting value by approximately \(7.17\times10^{-4}\). The requested \(10^{-5}\) absolute tolerance holds at EHVI \(=0.01\). The implementation preserves the exact finite-correlation expression.

## 6. Remaining limitations

The end-to-end speed target passed. The individual Laplace and reconditioning latency targets remain size-dependent.

| Unique designs | Laplace median | Reconditioning median |
|---:|---:|---:|
| 80 | 0.599 ms | 0.890 ms |
| 250 | 3.149 ms | 5.191 ms |
| 500 | 20.456 ms | 20.863 ms |

The variance model uses a one-pass relevance screen and discrete empirical-Bayes amplitude selection. Fisher–Laplace inference and finite-iteration optimization remain numerical approximations.

**Round 1 establishes implementation correctness on the tested fixtures and local runtime feasibility.** Comparative scientific superiority, elimination of the disconnected-frontier failure, operational OOS performance, and H2a versus H2b selection remain Stage 2 questions. No confirmation seeds were accessed, and no server experiments were dispatched.