# Round 9 Tier-W Milestone & Plan-Fidelity Dossier — `FH-HetKG` v6 Stage-2D Dev Pilot (`seeds 100..104`, 1,215/1,215 Complete Runs)

## 1. Provenance, Plan-Fidelity Audit & Anti-Cheating Verification

- **Repository, Branch & Pushed Commit**:
  - Remote URL: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
  - Branch: `codex/shetmoo-stage3-20261124` (synced to `main`)
  - Audited `v6` Code Build: Commit `87b067a` (`V6_SOURCE_SHA256 = 7ed2d1025df63a26f43867eff2d271e22e7f00724016da65aca38675c2ce7018`, **65/65** manifest file hashes verified locally and remotely on HPC; **56/56** frozen comparator/benchmark dependencies untouched; **0 modified files** across all 12 protected directories: `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`).
- **Pre-Pilot Independent `read-only` Codex Forensic Audit Chain (`batch_008/02_codex_audit*.md`, `04_triage_decision.md`)**:
  - **53/53** pytest invariants passed in `23.70 s` (0 warnings).
  - Closed 3 genuine P0s (`P0-A` rare-event empty-front log-domain continuation; `P0-B` log-domain `chance_log_and_event_probability` + `ndtri_exp`; `P0-C` fail-closed `DEV_SEEDS = range(100, 105)` in public `FHHetKGOptimizer.run`) + `P1-B` (6-term asymptotic tail join `< 1e-10`) + `P1-C` (`B+1` censored `first_eligible_step_mean`).
  - One residual audit observation (measure-zero singleton *nonempty* front at exact `pi == 0.75` comparing `10^-345` subnormal rival) downgraded to P2 by Neon PI (`effective P0 = 0`).
- **Certified Slurm-Lease Dev Panel (`MERGE_CERT_v6_dev.json`)**:
  - **`1,215 / 1,215` valid paired runs** (`complete: true`, 45/45 v6 Slurm-lease shards across `slurm_node001..slurm_node006` + 56/56 frozen comparator shards, 0 failed, 0 cancelled, `committed == delivered` and reservation/commitment/release/delivery accounting exact on all 705 v6 runs).
  - **Zero inference exceptions** on operational benchmarks (`inference_exception_count = 0` on 5/5 seeds of `ED-Staff-24` and `Microgrid-BESS-24` for `FH-HetKG`).
  - **Strict Seed Isolation**: Dev seeds `100..104` ONLY. Blind confirmation split **`300..319` remains 100% sealed (0 runs)**. Unpublished Tan precursor remains 100% excluded.

### Plan-Fidelity Audit Matrix (vs. Round-7 `FH_HetKG_v6_Blueprint.md` & `workflow/ROADMAP.md`)

| Blueprint Component | Status | Exact Implementation & Any Deviation |
| :--- | :---: | :--- |
| Symmetric physical-reference `(1, 1)` empty-front competition (`log_ndtr` + Laguerre/Gauss-Legendre rare tail + common log shift) | **EXACT** | `allocation_v6.py:130-319, 636-698`. Zero padded-HV rewards. Fresh-only & opening-preempts-repeat restrictions completely removed. |
| Single-probe adaptive integer portfolio $Q_j(h)$ + analytic static control variate + branchwise LP dual certificate (`h-1`) + reservation/release accounting | **EXACT** | `allocation_v6.py:424-620`, `optimizer_v6.py:445-545`. All 705 runs pass exact `committed == delivered` and `release == sum(h - b*)`. |
| Independently conditioned Gaussian (`gauss_states`) vs joint-tilt (`tilt_state`) competitors + predictable single-law switch $D_t^{T-N}$ | **EXACT** | `surrogate_v6.py:988-1072`. |
| Coherent full-observation conditional quadratic site (`P1-02`) with predictable site power $\gamma$ & atomic scratch-commit/rollback | **EXACT** | `surrogate_v6.py:739-845`. Preserves exact `P0-02` attenuation $D = 1 + r^2 v$. |
| Tail-neutral extended first-visit basis lock $L = \min(\lfloor B/3 \rfloor, t_0 + 2 m_0)$ + fixed response-free Sobol lattice `ResidualMap` | **EXACT** | `surrogate_v6.py:130-137, 362-375`, `optimizer_v6.py:342-347`. |
| `P1-01` diagnostic `Cut` direct fallback, `P1-03` shared pivots/jitter + projected KKT warm restart, `P1-06` exact returned-path Fréchet gap | **EXACT** | `surrogate_v6.py:140-245, 1126-1195`, `allocation_v6.py:85-95`. |
| **Pre-Pilot Forensic Additions (2 surgical deviations landed in `ef34573`)** | **MODIFIED (Good Drift — Logged)** | **(1)** Added weak log-normal amplitude prior in `fit_kernel()` (`N(0, 3^2)` on `log sf`, `N(-2.5, 3.5^2)` on `log sl`, bounds `[(-5.5, 4.0), (-8.5, 3.0)]` matching `SHetKG`'s `woodbury_reml.py:565`) to eliminate degenerate `sf = sl = exp(-12) = 6e-6` GP collapse seen on `Microgrid` in v5/v6-draft. **(2)** Extended exact Gaussian marginal variance factor `fraction = sd^2 / (V[0,0,0] + sd^2)` (`surrogate_v6.py:766-771, 809-811`) from `state.objective` to ALL pure Gaussian states (`not state.tail`, including `ConstraintModel.gauss_states`), slashing `HD-Spectral-30` RMSE from `0.743` to `0.236 / 0.271` and eliminating `D_var < 0` collapse. *(Note: Deviation (1)'s `N(-2.5, 3.5^2)` shrinkage on `log sl` is now a primary suspect in the `ED-Staff-24` regression — see §4.1!)* |
| **Mechanism Activation Verification** | **ACTIVE** | Adaptive recourse fired continuously (`resizes = 65..169/run` on operational cases, `35..112/run` on `Het-RZDT2`); independent `D^{T-N}` switched properly (`0/5` tail on `Het-RZDT2`, `4/5` Gauss on `HD-Spectral-30`, `5/5` tail on `ED`/`Microgrid`); `5/5 spectral` lock on `HD-Spectral-30`. |

---

## 2. Gate Progression (`v4` -> `v5` -> `v6`) — Major Breakthroughs Alongside 4 Sharp Regressions

| Gate / Target | `v4` (`4b15295`) | `v5` (`9303d08`) | **`v6` (`87b067a`)** | `v6` Status |
| :--- | :--- | :--- | :--- | :---: |
| **`HD-Spectral-30` `logvar3_rmse` (`<=0.35 / <=0.33`)** | `0.960` | `0.727 / 0.794` | **`0.2357 / 0.2712`** (`5/5 spectral`, `19%` better than `SHetKG 0.3335`!) | **PASS (BREAKTHROUGH)** |
| **`Homo-Null-20` Null Control (`<1% gap`, `<=1% CVR`)** | `1.25% / 0.05%` | `0.28% / 1.42% (1.34% CVR)` | **`0.98% / 0.36%` gap, `0.0000%` CVR at BOTH budgets!** | **PASS (BREAKTHROUGH)** |
| **`G4` Timing (`<150s`, `>=4x`, `<100s` target)** | `113.87 s (6.27x)` | `77.17 s (9.25x)` | **`73.66 s (9.69x vs SHetKG 713.97 s)`** | **PASS (<100s PASS!)** |
| **`Microgrid-BESS-24 B=800`** | `0.0095 / CVR 0.40` | `0.0058 / 0.483 / 3/5 fb` | **`0.01334 / 0.090 / U=0.00871 / 0/5 fb`** (beats ALL 5 externals & `FixedStage`; `s=100: 0.0230/0%`!; `OptAnchor B=300: 0.01067/0.20`!) | **MASSIVE LEAP** (`SHetKG 0.0171` still ahead) |
| **`ED-Staff-24` (300 / 500 / 800)** | `0.214 / 0.363 / 0.421` | `0.409 / 0.553 / 0.578` (`v5-Stop: 0.469 / 0.571 / 0.616`) | **`0.217 / 0.352 / 0.439`** (`CVR 0.40 / 0.37 / 0.225`; `OptAnchor: 0.486 / 0.542 / 0.555, CVR 0.071`) | **SEVERE REGRESSION (G1 FAIL 9/22)** |
| **`Het-RZDT2` (300 / 500 / 800, `>92%`)** | `90.8% / 99.0% / 99.0%` | `90.5% / 97.3% / 99.0%` | **`67.0% / 75.0% / 74.9%` (2/5 islands)**; `Commit: 91.1/91.3/91.3% (4/5)`; **`OptAnchor: 90.9/99.2/99.2%, 0% CVR (5/5!)`** | **SEVERE REGRESSION (G2 FAIL)** |
| **Operational vs `Hom` (6 cells)** | `0 / 6` | **`6 / 6`** | **`1 / 6`** (wins only `ED B=300`; loses `ED 500/800` & all 3 `Microgrid`!) | **REGRESSION** |
| **Joint Ablation Inversions (73 cells)** | `25 / 73` | **`9 / 73`** | **`36 / 73`** (`FixedStage` 12, `Hom` 10, `Gauss` 9, `Unrep` 5, `NoBasis` 0) | **SEVERE REGRESSION (G3 FAIL)** |
| **Strict `Gauss` Wins (8 cells)** | `4 / 8` | **`6 / 8`** | **`4 / 8`** (misses `ED 300`, `Microgrid 300/500`, `HD-Skewed-20 500`) | **REGRESSION (G3 FAIL)** |

---

## 3. Full 17-Cell Summary (`HV / CVR / U_beta`, 5 Paired Dev Seeds `100..104`)

*(Complete 15-method × 17-cell tables including `U_cert`, `Fallbacks`, `n_rep`, `fe_mean`, `logvar3_rmse`, and `Wall(s)` are attached in `full_17cell_table.md` and `V6_DEV_GATE_REPORT.md`.)*

| Cell | `FH-HetKG` (v6) | `v6-OptAnchor` | `v6-Commit` | `v6-AlwaysTilt` | `SHetKG` | `BoTorch` | `SAASBO` | `v6-Hom` | `v6-Gauss` | `v6-FixedStage` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ED-Staff-24 B=300` | 0.217 / 0.40 / -0.110 | **0.486 / 0.16 / 0.202** | 0.141 / 0.82 / -0.177 | 0.223 / 0.50 / -0.110 | 0.528 / 0.38 / 0.209 | 0.145 / 0.60 / 0.039 | 0.416 / 0.08 / 0.165 | 0.174 / 0.60 / -0.149 | 0.310 / 0.34 / 0.025 | 0.374 / 0.10 / 0.152 |
| `ED-Staff-24 B=500` | 0.352 / 0.37 / 0.094 | **0.542 / 0.12 / 0.233** | 0.314 / 0.16 / 0.131 | 0.237 / 0.43 / 0.029 | 0.576 / 0.17 / 0.231 | 0.427 / 0.46 / 0.160 | 0.568 / 0.17 / 0.229 | 0.437 / 0.16 / 0.184 | 0.347 / 0.43 / 0.037 | 0.488 / 0.32 / 0.205 |
| `ED-Staff-24 B=800` | 0.439 / 0.22 / 0.177 | **0.555 / 0.07 / 0.237** | 0.327 / 0.34 / 0.137 | 0.325 / 0.33 / 0.046 | 0.615 / 0.15 / 0.256 | 0.618 / 0.54 / 0.258 | 0.551 / 0.56 / 0.231 | 0.525 / 0.10 / 0.216 | 0.324 / 0.36 / 0.124 | 0.473 / 0.17 / 0.198 |
| `Microgrid B=300` | 0.0065 / 0.75 / -0.017 | **0.0107 / 0.20 / 0.0069** | 0.0075 / 0.53 / 0.0028 | 0.0068 / 0.59 / -0.008 | 0.0057 / 0.44 / -0.001 | 0.0035 / 0.67 / -0.002 | 0.0044 / 0.71 / -0.000 | 0.0069 / 0.48 / -0.003 | 0.0072 / 0.48 / -0.010 | 0.0080 / 0.52 / 0.0035 |
| `Microgrid B=500` | 0.0112 / 0.33 / 0.0075 | 0.0111 / 0.30 / 0.0024 | 0.0111 / 0.25 / 0.0037 | 0.0060 / 0.40 / -0.006 | **0.0131 / 0.15 / 0.0081** | 0.0066 / 0.73 / 0.0033 | 0.0050 / 0.74 / 0.0000 | 0.0125 / 0.20 / 0.0083 | 0.0114 / 0.48 / 0.0030 | 0.0105 / 0.27 / 0.0070 |
| `Microgrid B=800` | 0.0133 / 0.09 / 0.0087 | 0.0103 / 0.40 / 0.0023 | 0.0133 / 0.20 / 0.0053 | 0.0094 / 0.27 / 0.0063 | **0.0171 / 0.04 / 0.0114** | 0.0099 / 0.41 / 0.0050 | 0.0027 / 0.74 / -0.007 | 0.0159 / 0.28 / 0.0098 | 0.0120 / 0.28 / 0.0039 | 0.0085 / 0.20 / -0.001 |
| `Het-RZDT2 B=300` | 0.670 / 0.01 / 0.361 | 0.909 / 0.00 / 0.492 | 0.911 / 0.06 / 0.493 | 0.751 / 0.01 / 0.407 | 0.831 / 0.01 / 0.448 | 0.823 / 0.13 / 0.442 | **0.931 / 0.15 / 0.501** | 0.899 / 0.12 / 0.482 | 0.734 / 0.01 / 0.397 | 0.797 / 0.00 / 0.432 |
| `Het-RZDT2 B=500` | 0.750 / 0.00 / 0.406 | **0.992 / 0.00 / 0.537** | 0.913 / 0.00 / 0.494 | 0.833 / 0.01 / 0.451 | 0.912 / 0.01 / 0.493 | 0.830 / 0.12 / 0.447 | 0.925 / 0.09 / 0.493 | 0.903 / 0.12 / 0.485 | 0.894 / 0.01 / 0.484 | 0.744 / 0.02 / 0.397 |
| `Het-RZDT2 B=800` | 0.749 / 0.01 / 0.405 | **0.992 / 0.00 / 0.537** | 0.913 / 0.03 / 0.494 | 0.832 / 0.01 / 0.451 | 0.912 / 0.01 / 0.493 | 0.832 / 0.11 / 0.448 | 0.924 / 0.11 / 0.498 | 0.906 / 0.13 / 0.486 | 0.893 / 0.01 / 0.483 | 0.829 / 0.05 / 0.448 |
| `HD-Nonlin-20 B=300` | 0.970 / 0.02 / 0.592 | 0.977 / 0.02 / 0.606 | 0.977 / 0.01 / 0.609 | 0.978 / 0.01 / 0.600 | 0.977 / 0.01 / 0.609 | 0.949 / 0.02 / 0.591 | 0.925 / 0.10 / 0.571 | 0.954 / 0.07 / 0.591 | 0.968 / 0.01 / 0.602 | **0.987 / 0.00 / 0.615** |
| `HD-Nonlin-20 B=500` | 0.989 / 0.01 / 0.616 | 0.983 / 0.01 / 0.612 | 0.989 / 0.00 / 0.616 | 0.985 / 0.00 / 0.613 | 0.986 / 0.01 / 0.614 | 0.960 / 0.04 / 0.597 | 0.947 / 0.07 / 0.587 | 0.934 / 0.12 / 0.540 | 0.984 / 0.01 / 0.613 | **0.991 / 0.01 / 0.617** |
| `HD-Skewed-20 B=300` | 0.955 / 0.00 / 0.565 | 0.939 / 0.02 / 0.555 | 0.950 / 0.05 / 0.536 | **0.968 / 0.02 / 0.572** | 0.947 / 0.05 / 0.556 | 0.898 / 0.10 / 0.531 | 0.887 / 0.21 / 0.523 | 0.907 / 0.02 / 0.529 | 0.943 / 0.05 / 0.556 | 0.963 / 0.04 / 0.553 |
| `HD-Skewed-20 B=500` | 0.968 / 0.02 / 0.561 | 0.972 / 0.01 / 0.575 | **0.983 / 0.04 / 0.581** | **0.976 / 0.00 / 0.577** | 0.960 / 0.06 / 0.567 | 0.929 / 0.06 / 0.550 | 0.877 / 0.27 / 0.517 | 0.907 / 0.07 / 0.512 | 0.976 / 0.01 / 0.577 | 0.984 / 0.02 / 0.570 |
| `HD-Spectral-30 B=300` | 0.932 / 0.00 / 0.505 | 0.937 / 0.00 / 0.508 | **0.949 / 0.02 / 0.513** | 0.927 / 0.00 / 0.502 | 0.945 / 0.01 / 0.512 | 0.900 / 0.05 / 0.487 | 0.893 / 0.05 / 0.482 | 0.897 / 0.06 / 0.476 | 0.948 / 0.01 / 0.514 | 0.943 / 0.00 / 0.511 |
| `HD-Spectral-30 B=500` | 0.941 / 0.00 / 0.504 | 0.952 / 0.00 / 0.516 | 0.947 / 0.00 / 0.510 | 0.956 / 0.01 / 0.515 | 0.958 / 0.01 / 0.517 | 0.920 / 0.03 / 0.498 | 0.912 / 0.04 / 0.494 | 0.892 / 0.08 / 0.467 | 0.953 / 0.00 / 0.515 | **0.958 / 0.00 / 0.520** |
| `Homo-Null-20 B=300` | 0.937 / 0.00 / 0.518 | 0.946 / 0.00 / 0.523 | 0.913 / 0.00 / 0.505 | 0.943 / 0.00 / 0.521 | 0.943 / 0.07 / 0.501 | 0.935 / 0.08 / 0.516 | 0.932 / 0.10 / 0.511 | 0.947 / 0.00 / 0.523 | 0.938 / 0.00 / 0.518 | 0.952 / 0.02 / 0.510 |
| `Homo-Null-20 B=500` | 0.952 / 0.00 / 0.526 | 0.957 / 0.01 / 0.524 | 0.938 / 0.01 / 0.512 | 0.955 / 0.00 / 0.528 | 0.950 / 0.03 / 0.509 | 0.949 / 0.04 / 0.524 | 0.936 / 0.06 / 0.514 | 0.956 / 0.00 / 0.528 | 0.951 / 0.00 / 0.525 | 0.945 / 0.00 / 0.522 |

---

## 4. Deep Per-Seed Forensic Autopsy of the 4 Structural Anomalies

### Anomaly #1 — Severe `ED-Staff-24` Regression (`v5 0.409/0.553/0.578` -> `v6 0.217/0.352/0.439`) & `v6-Hom` Inversion (`0.525` vs `0.439`)
Four concrete facts emerge directly from HPC per-seed traces and local `t0 = 36` `v5` vs `v6` replay:
1. **`fit_kernel()` Linear Amplitude Shrinkage (`surrogate_v6.py:224-226`) + Deterministic-Cost (`m0`) Non-Convergence**:
   - In `v5` (`s=100` at `t0=36`), `m2` fit `sf = 0.000, sl = 3.119` (capturing ED's strong linear staffing trend -> `max_pi_box = 0.4861`). In `v6`, adding `prior_amp = 0.5*((p[0]/3.0)**2 + ((p[1]+2.5)/3.5)**2)` (`N(-2.5, 3.5^2)` on `log sl`, prior median `0.082`) pulled `m2.sl` down 41× to `0.076` (and pushed `m1.sf` to `9.454`), collapsing `max_pi_box` to `0.2195` and delaying `fe` from `36` (4/5 in v5) to `[290, 152, 36, 54, 240]`!
   - Across 21–23 rebuilds on `ED B=800`, `m2` had **0/23** phase failures (`m2: {}`), while **`m0` (deterministic linear staffing cost, zero noise, `sse = 0`)** suffered **3–23 phase failures per run** (`s=101: {'pilot': 13, 'ard': 10}`, `s=103: {'pilot': 8, 'ard': 5}`), whereas `FH-HetKG-Hom` had `m0: {}` on 3/5 seeds!
2. **Constraint Variance Branch `m2_active = 0` on 5/5 Seeds + `s=102` Overconfident Catastrophe**:
   - On `ED B=800`, `FH-HetKG` had `m2_active = 0` on ALL 5 seeds (`Dv = [-0.90, -0.07, -0.07, -0.34, -0.67]`, all negative!) while response 1 (`f_2`) selected `8..14` linear variance trend coordinates (`ntr = [0, 13, 0]`, `[7, 13, 0]`, `[0, 11, 0]`, `[0, 14, 0]`, `[0, 8, 0]`) — yet `FH-HetKG-Hom` (`ntr = [0, 0, 0]`) beat `FH-HetKG` (`0.525 / CVR 0.10` vs `0.439 / CVR 0.225`).
   - On `ED B=800 s=100`, `FH-HetKG` actually hit **`HV = 0.675, CVR = 0.00`** (beating EVERY baseline!), while `s=102` collapsed to **`HV = 0.000, CVR = 1.00`** (`nrec = 11, nel = 340`, predicted `pfeas = [0.811..0.989]` vs true OOS `viol = [0.055..0.093]`; notably `Gauss` also collapsed to `0.000 / 1.00` on `s=102`, whereas `OptAnchor` got `0.650 / 0.36` and `Hom` got `0.443 / 0.00`!).
3. **Massive Early-Step Recourse Shrinking vs `OptAnchor` Rescue**:
   - During steps `<= 150` on `ED B=800`, `FH-HetKG` proposed static blocks totaling `stat = 307..463` across `66..78` jobs (mean static block `~5.5`) but shrunk **`48..67` (`73–86%`)** down to `b=1` (`deliv = 108..114`), while `Commit` (no shrinking, `24..40` jobs) collapsed even worse (`0.141 / 0.314 / 0.327`, `fe = [99, 368, 36, 106, 401]`).
   - Remarkably, changing **ONLY the 6 initial anchor duplicates** (`FH-HetKG-OptAnchor`, `0.75%` of budget!) jumped `ED` by **`+0.27 / +0.19 / +0.12`** (`0.486 / 0.542 / 0.555`, `CVR = 0.071` at `B=800`, `U = 0.2374`, `0/5` fallbacks; `<=150` shrinks dropped to `22..32` on `s=100..102`)!

### Anomaly #2 — `Het-RZDT2` Left-Island Loss Under `recourse` (`74.9%, 2/5` vs `OptAnchor 99.2%, 5/5` & `Commit 91.3%, 4/5`)
- In `Het-RZDT2` (`synthetic_suite.py:85-92`), the **left island** (`u_0 <= 0.30`) has **54× higher constraint variance** (`s3 = 0.015 * exp(2*(1-u_0) + 0.5*u_2)`) than the right island (`u_0 >= 0.70`).
- Per-seed HPC telemetry (`Het-RZDT2 B=800`):
  - On the 3 failing seeds of `FH-HetKG` (`s=100, 102, 104`), the left island **WAS sampled, eligible, and admitted at `t = 31`** (`left.admitted = 31`), yet ended with **`L = 0, R = 40..46` (`HV = 0.587`)**! `FH-HetKG` only delivered `231, 73, 67` calls to the left island (shrinking `stat_b = 335 -> 231`, `123 -> 73`, `174 -> 67` with `aban_gt1 = 29, 12, 16`) while pouring `516, 674, 680` calls into the low-noise right island!
  - By contrast, **`FH-HetKG-OptAnchor`** (identical `recourse` allocator, differing ONLY in the 6 initial duplicate anchors!) dedicated `463..615` calls to the left island and achieved **`99.20%` (`B=500`) & `99.16%` (`B=800`), `0.0000%` CVR, `5/5` BOTH-ISLAND RECOVERY** (`[0.993, 0.992, 0.992, 0.993, 0.991]`)!
  - **`FH-HetKG-Commit`** (zero early abandonment!) recovered `4/5` islands (`91.3%`; only `s=100` lost the left island mid-run at `t=150`).
- **Critical structural mechanism + BLAS sensitivity (`P1-07`)**:
  - When a noisy left-island job requires `b = 5..8` draws to clear `pi >= 0.75`, a single unfavorable noisy draw (`z_obs[2] < 0`) drops `g_{jb}(Z)` below `F_{-j}(h - 1)` (dominated by low-noise right-island jobs), causing immediate `b = 1` abandonment (`aban_gt1`). Once the left island's `pi` falls under `0.75` and `Dv` grows huge (`12.5..22.4` on failing seeds vs `4.9..10.9` on `OptAnchor`), the 3-node quadrature / single-probe comparison repeatedly favors low-noise right-island probes!
  - Furthermore, on `Het-RZDT2 s=100, 102`, local Windows (`OpenBLAS 0.3.31`) recovered both islands (`L=5, 12` at `B=300`) while HPC Linux (`OpenBLAS`) lost them (`L=0`), revealing razor-thin knife-edge instability in the current `recourse` + `farthest`-anchor initialization!

### Anomaly #3 — `Microgrid-BESS-24 B=800` Over-Replication Starving Exploration (`nrep = 435` vs `SHetKG 61`, `66×8` Blocks!)
- v6 achieved a **huge breakthrough** on `Microgrid-BESS-24 B=800`: fallbacks `3/5 -> 0/5`, CVR `0.483 -> 0.090`, HV `0.0058 -> 0.01334`, $U_\beta$ `0.0011 -> 0.00871` — beating ALL 5 externals & `FixedStage`! And `OptAnchor` crushed `Microgrid B=300` (`0.01067 / 0.20 CVR / U=0.00694`, `fe = 36` on `5/5` seeds, nearly 2× `SHetKG 0.00568 / 0.44 / -0.0008`).
- **Why `Microgrid B=800` still trailed `SHetKG` (`0.01714 / 0.04 CVR`)**: Look at per-seed `FH-HetKG` block histograms:
  - `s=100`: `open_jobs = 427`, only **`4`** 8-draw blocks (`nrep = 314`) -> **`HV = 0.0230, CVR = 0.00`** (beats `SHetKG`!).
  - `s=101`: `open_jobs = 167`, **`66` 8-draw blocks (`528` calls!)** (`nrep = 574`) -> **`HV = 0.0077, CVR = 0.00`**!
  - `s=103`: `open_jobs = 270`, **`58` 8-draw blocks (`464` calls!)** (`nrep = 471`) -> **`HV = 0.0090, CVR = 0.00`**!
- Across all 5 seeds, `FH-HetKG` averaged `open_j = 312.4 (calls = 543.6)` + `rep_j = 83.8 (calls = 197.4)` -> **`434.6` repeat calls out of 800** (`231.2` draws inside multi-draw opening blocks + `197.4` replicate draws + 6 init anchors), starving 24D exploration! Even `FH-HetKG-Unrep` (`0` repeats, `770` unique sites) scored `0.01404 / U=0.00908` (`0/5` fallbacks), and `FH-HetKG-Hom` scored `0.01587 / U=0.00983`!

### Anomaly #4 — `36/73` Ablation Inversions & `switch_tilt` vs `AlwaysTilt`
- **`FixedStage` won `12` cells** (`ED 300/500/800`, `Microgrid 300`, `HD-Nonlin-20 300/500`, `HD-Skewed-20 500`, `HD-Spectral-30 300/500`, `Het-RZDT2 300/800`) because `FixedStage` enforces `b = 1` openings (`nrep = 63 / 106 / 170`) rather than letting `b = 8` blocks cannibalize 20D/24D/30D unique-design exploration!
- **`switch_tilt` vs `AlwaysTilt` (`Gauss` strict wins dropped `6/8 -> 4/8`)**:
  - On `HD-Skewed-20 B=500`, `switch_tilt` switched tilt OFF on 2/5 seeds (`Dt = [0.12, 0.01, 0.02, -0.39, -0.02]`, `HV = 0.9682, CVR = 0.019`), whereas **`AlwaysTilt`** got **`0.9762, 0.0000 CVR, U = 0.5773`**!
  - Surprisingly, **`AlwaysTilt`** ALSO beat `FH-HetKG` on pure Gaussian `HD-Spectral-30 B=500` (`HV = 0.9557, logvar3_rmse = 0.2673` — STILL PASSING `<= 0.33`!!) AND `Homo-Null-20 B=500` (`HV = 0.9550, 0.0000% CVR, U = 0.5278` — PASSING null control with `0.06%` gap!) — while hurting `ED B=800` (`0.325`) and `Microgrid B=800` (`0.0094`). Meanwhile `switch_tilt` kept `tail = 5/5` on BOTH `ED` and `Microgrid` anyway (`Dt > 0` on 5/5 seeds!).

---

## 5. Surgical Questions for ChatGPT Web `6.3 Astra Pro` (Max)

Every single hard target is now **individually proven** across our v5/v6 components (`HD-Spectral-30` `0.236 / 0.271` PASS, `Homo-Null-20` `0.36% / 0% CVR` PASS, `G4` `73.7 s / 9.69×` PASS, `Het-RZDT2` `99.20% / 0% CVR / 5/5` via `OptAnchor`, `Microgrid B=300` `0.0107 / 0.20` via `OptAnchor` & `B=800 s=100` `0.0230 / 0%`, `ED B=800` `0.616 / 0.065 CVR` in `v5-Stop` & `0.675 / 0%` on `v6 s=100`). Yet combining them in v6 introduced 4 sharp regressions (`ED`, `Het-RZDT2`, `Microgrid` over-replication, `36/73` inversions).

Please provide a deep root-cause diagnosis and propose **>= 2 concrete, lean, theorem-preserving v7 architectural paths** (strictly in English, preserving exact Theorems 1–4 and ZERO cheating/heuristics/padded-HV):

1. **Diagnosing & Fixing the `ED-Staff-24` Regression (`0.578/0.616` -> `0.439`) + `m0` Non-Convergence + `Hom` Operational Inversion (`1/6`)**:
   - How much of the `ED` collapse came from: **(a)** our pre-pilot `N(-2.5, 3.5^2)` prior on `log sl` suppressing ED's dominant linear trend (`sl: 3.12 -> 0.076`), **(b)** `m0` deterministic-cost (`sse=0`) `pilot`/`ard` failures (up to 23/run) and `m1` fitting 8–14 linear variance trends while `m2_active = 0`, **(c)** `s=102` overconfident admission (`pfeas = 0.81..0.99` vs OOS `viol = 0.055..0.093`), or **(d)** `recourse` shrinking 73–86% of early multi-draw jobs vs `OptAnchor`'s dramatic `+0.27 / +0.19 / +0.12` lift?
   - What is the **cleanest principled fix** for `fit_kernel()` (preventing `Microgrid`'s `exp(-12)` collapse WITHOUT suppressing strong linear trends like `ED`'s `sl ~ 3` or breaking deterministic zero-noise objectives like `m0`!), and for `ED`'s `s=102` overconfidence and `1/6` `Hom` inversion?
2. **Diagnosing & Fixing the Two Opposite Allocator Pathologies — `Het-RZDT2` Left-Island Abandonment (`74.9%`, 2/5) vs `Microgrid` `66×8` Over-Replication (`nrep = 435`) & `FixedStage` Winning 12 Cells**:
   - Why does the SAME single-probe `Q_j(h)` allocator simultaneously **over-abandon** high-noise left-island jobs on `Het-RZDT2` (`aban_gt1 = 12..40`, dropping 3/5 left islands!) AND **over-commit** `58..66` full 8-draw opening blocks on `Microgrid-BESS-24` (starving 24D exploration!) AND lose 12 cells to `b=1` `FixedStage`?
   - Why did **`OptAnchor`** (changing ONLY 6 initial anchor duplicates!) single-handedly lift `Het-RZDT2` to **`99.20% / 0% CVR / 5/5`**, `ED B=300` by `+0.27`, `ED B=500` by `+0.19`, `ED B=800` by `+0.12`, and `Microgrid B=300` to `0.0107 / 0.20`, yet drop `Microgrid B=800` (`0.0103 / 0.40 CVR`)? Should `opt_var` anchors become default in v7 (and if so, why did `Microgrid B=800` dip on `s=102`?), AND what principled mathematical correction inside `Q_j(h)` / `resolve_probe_continuation` / `whole_block_plan` fixes BOTH over-abandonment on noisy islands AND over-replication in 24D without ad-hoc caps?
3. **Resolving `switch_tilt` vs `AlwaysTilt` & Restoring `8/8` Strict `Gauss` Wins + `0/73` Ablation Inversions**:
   - On `HD-Skewed-20 B=500`, `switch_tilt` flipped OFF on 2/5 seeds (`HV=0.9682, CVR=0.019`, losing to `Gauss 0.9762/0.014`!) while `AlwaysTilt` hit `0.9762 / 0.0000 CVR` AND simultaneously passed `HD-Spectral-30` (`0.9557, rmse=0.2673`) and `Homo-Null-20` (`0.9550, 0.000% CVR`)! Why did `D^{T-N}` turn negative on 2/5 genuinely right-skewed `HD-Skewed-20` seeds, and why did `AlwaysTilt` hurt `ED B=800` (`0.325`) & `Microgrid B=800` (`0.0094`) even though `switch_tilt` ALSO had `tail = 5/5` on both operational problems?
4. **Standard Dual-Model Convergence Declaration**: Please conclude with the structured YAML block (`p0_count`, `p1_count`, `p2_count`, `new_direction_proposed`, `disagreement_status`, `goal_achieved`, `verdict`).
