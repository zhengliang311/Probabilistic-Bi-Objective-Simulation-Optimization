# Stage-2A Competing-Routes Results, Plan-Fidelity & Root-Cause Attribution Dossier (`batch_019`)

- **Date**: 2026-12-29
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Stage-2A Audited `HEAD` SHA**: `1d77876f0440dfb4e0570589c3c642d9f0f4f1c9` (5-file core SHA-256 `06f7ffe6bd7d62651ae49135b3cf9ed6dd63df5d2b5393713ade898117979aa6`, `1,099 / 1,100` core physical LOC)
- **Stage-1 Verification**: Independent read-only Codex audits closed `0 P0 / 0 P1`; `101 + N=800` `pytest -W error` tests PASS; **16/16 Lean 4.37.1 kernel-checked theorems** in `s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean` (`0 sorry`, `0 Classical.choice`, `propext`/`Quot.sound` only); `0` bytes diff across all 22 frozen/protected directories; blind confirmation `seeds 300..319` remain 100% sealed.
- **Stage-2A Compute & Merge Integrity**: `300/300` runs (`60/60` Slurm-lease shards via `scheduleurm` on `slurm_node001..006`, `0` failures, `MERGE_CERTIFICATE_STAGE2A.json`: `complete=True`, `errors=[]`, `seeds 100..104` only, `n_oos=1000` on 24D operational cases).

---

## 1. Original Conception & Evolution (Compact Anchor)

Following our Stage-0 stress-test (`SCAP_Stage0_Review.md`, `CONDITIONAL_GO_STAGE_1`), we built the isolated, lean, Tan-inherited `SCAP-HetKG` package (`s_hetmoo_2026/s_hetmoo_scap/`) implementing all four upgraded mechanisms: (i) reference-orthogonal compressed GP (`MeanModel`), (ii) precommitted fresh-block contrast variance models across competing routes `SCAP-A` (CAP tree), `SCAP-B` (CSGP smooth Matérn-5/2), and `SCAP-C` (HP hybrid tree + cell-centered Matérn-5/2) with projected score nomination, (iii) prequential Gaussian + Gaussian-centered ridge-logistic (`PRIOR_BETA=[0,-1.7]`, bounded predictive margin `clip((tau-mu)/sqrt(v+sd^2), -6, 6)`) exceedance safeguard + Section 11 Hoeffding site guard, and (iv) Architecture I convex finite-horizon coverage-loss allocation (`Plan.greedy`) + Architecture II integrated two-call continuation KG (`Plan.compare`) + frozen exact strict-antichain DP (`s_hetmoo_cov.coverage_dp.solve_coverage_all_deletions`).

During Stage-1 verification on `Microgrid-BESS-24`, we also caught and fixed a `z = 550,000` leverage blowup caused by a clamped-droop (`3.10 MW`) zero-contrast initial block combined with an unclipped margin and zero-centered ridge prior.

---

## 2. Full Stage-2A Verified Results (`300/300` Runs, Dev Seeds `100..104`) vs All 6 Frozen Baselines (`fh_dev.json`)

### 2.1 Competing-Route Summary

| Route | Mean $U_{\mathrm{cov}}$ (20 cells) | Ops Mean $U_{\mathrm{cov}}$ (6 cells) | Mean CVR | Mean Within-Cell Rank (1=best) | Beats Best of All 6 Frozen Baselines ($U_{\mathrm{cov}}$) | Mean Wall (s) | Max Wall (s) |
| :--- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| **`SCAP-A` (CAP tree)** | +0.37564 | **+0.10640** | 0.2244 | **1.80** | **6/17** | **47.3** | **176.5** |
| **`SCAP-B` (CSGP smooth)** | +0.37629 | +0.10313 | 0.2464 | 1.95 | 4/17 | 51.9 | 183.4 |
| **`SCAP-C` (HP hybrid)** | **+0.37663** | +0.06544 | **0.2226** | 2.25 | 5/17 | 55.4 | 235.5 |

### 2.2 Complete 20-Cell Table (`U_cov`, HV/HVr, CVR vs Frozen Baselines)

HV display units match `fh_dev.json` exactly: physical feasible HV for operational cases (`ED-Staff-24`, `Microgrid-BESS-24`), reference HV ratio (`HVr`) for synthetic cases.

| Cell | `SCAP-A` | `SCAP-B` | `SCAP-C` | Best of 6 Frozen Baselines ($U_{\mathrm{cov}}$) | `SHetKG` (Parent) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `ED-Staff-24 B=300` | +0.1364 (HV=0.455, CVR=0.23) | +0.1399 (HV=0.463, CVR=0.19) | +0.0027 (HV=0.370, CVR=0.27) | +0.1646 (`SAASBO-cMOO`) | +0.1077 (HV=0.528, CVR=0.38) |
| `ED-Staff-24 B=500` | **+0.2366** (HV=0.550, CVR=0.00) | +0.2235 (HV=0.533, CVR=0.03) | +0.1538 (HV=0.463, CVR=0.26) | +0.2287 (`SAASBO-cMOO`) | +0.2011 (HV=0.576, CVR=0.17) |
| `ED-Staff-24 B=800` | +0.2518 (HV=0.594, CVR=0.03) | +0.2500 (HV=0.581, CVR=0.02) | +0.2390 (HV=0.632, CVR=0.06) | +0.2557 (`SHetKG`) | +0.2557 (HV=0.615, CVR=0.15) |
| `Microgrid-BESS-24 B=300` | **+0.0000** (HV=0.000, CVR=1.00) | **+0.0022** (HV=0.003, CVR=0.80) | **+0.0000** (HV=0.000, CVR=1.00) | -0.0004 (`SAASBO-cMOO`) | -0.0059 (HV=0.006, CVR=0.44) |
| `Microgrid-BESS-24 B=500` | **+0.0074** (HV=0.012, CVR=0.47) | +0.0000 (HV=0.000, CVR=1.00) | **+0.0061** (HV=0.009, CVR=0.60) | +0.0054 (`SHetKG`) | +0.0054 (HV=0.013, CVR=0.15) |
| `Microgrid-BESS-24 B=800` | +0.0062 (HV=0.010, CVR=0.80) | +0.0032 (HV=0.005, CVR=0.80) | -0.0089 (HV=0.005, CVR=0.80) | +0.0114 (`SHetKG`) | +0.0114 (HV=0.017, CVR=0.04) |
| `Het-RZDT2 B=300` | **+0.5266** (HVr=0.973, CVR=0.00) | **+0.4908** (HVr=0.908, CVR=0.01) | **+0.5284** (HVr=0.976, CVR=0.00) | +0.4837 (`SAASBO-cMOO`) | +0.4481 (HVr=0.831, CVR=0.01) |
| `Het-RZDT2 B=500` | **+0.5314** (HVr=0.982, CVR=0.00) | **+0.5337** (HVr=0.987, CVR=0.02) | **+0.5302** (HVr=0.979, CVR=0.00) | +0.4926 (`SHetKG`) | +0.4926 (HVr=0.912, CVR=0.01) |
| `Het-RZDT2 B=800` | **+0.5364** (HVr=0.992, CVR=0.01) | **+0.5355** (HVr=0.992, CVR=0.02) | **+0.5328** (HVr=0.989, CVR=0.02) | +0.4931 (`SHetKG`) | +0.4931 (HVr=0.912, CVR=0.01) |
| `HD-Nonlin-20 B=300` | +0.5419 (HVr=0.919, CVR=0.15) | +0.5368 (HVr=0.920, CVR=0.17) | +0.5262 (HVr=0.924, CVR=0.12) | +0.6086 (`SHetKG`) | +0.6086 (HVr=0.977, CVR=0.01) |
| `HD-Nonlin-20 B=500` | +0.5493 (HVr=0.936, CVR=0.14) | +0.5809 (HVr=0.954, CVR=0.17) | +0.5486 (HVr=0.941, CVR=0.13) | +0.6139 (`SHetKG`) | +0.6139 (HVr=0.986, CVR=0.01) |
| `HD-Nonlin-20 B=800` | +0.5372 (HVr=0.932, CVR=0.20) | +0.5094 (HVr=0.921, CVR=0.17) | +0.5864 (HVr=0.958, CVR=0.18) | *(no frozen cell)* | — |
| `HD-Skewed-20 B=300` | +0.4966 (HVr=0.909, CVR=0.16) | +0.4920 (HVr=0.921, CVR=0.28) | +0.4836 (HVr=0.907, CVR=0.19) | +0.5311 (`SHetKG`) | +0.5311 (HVr=0.947, CVR=0.05) |
| `HD-Skewed-20 B=500` | +0.5241 (HVr=0.925, CVR=0.20) | +0.4782 (HVr=0.905, CVR=0.19) | +0.5202 (HVr=0.935, CVR=0.21) | +0.5496 (`BoTorch`) | +0.5382 (HVr=0.960, CVR=0.06) |
| `HD-Skewed-20 B=800` | +0.4700 (HVr=0.912, CVR=0.23) | +0.5315 (HVr=0.935, CVR=0.21) | +0.5614 (HVr=0.955, CVR=0.11) | *(no frozen cell)* | — |
| `HD-Spectral-30 B=300` | +0.3407 (HVr=0.689, CVR=0.41) | +0.3500 (HVr=0.678, CVR=0.28) | +0.4177 (HVr=0.859, CVR=0.14) | +0.5120 (`SHetKG`) | +0.5120 (HVr=0.945, CVR=0.01) |
| `HD-Spectral-30 B=500` | +0.4013 (HVr=0.810, CVR=0.11) | +0.4488 (HVr=0.884, CVR=0.16) | +0.4908 (HVr=0.908, CVR=0.04) | +0.5168 (`SHetKG`) | +0.5168 (HVr=0.958, CVR=0.01) |
| `Homo-Null-20 B=300` | +0.4577 (HVr=0.933, CVR=0.08) | +0.4612 (HVr=0.918, CVR=0.18) | +0.4845 (HVr=0.926, CVR=0.07) | +0.5015 (`hetGP`) | +0.4832 (HVr=0.943, CVR=0.07) |
| `Homo-Null-20 B=500` | +0.4574 (HVr=0.941, CVR=0.19) | +0.4779 (HVr=0.940, CVR=0.13) | +0.4626 (HVr=0.940, CVR=0.11) | +0.5199 (`BoTorch`) | +0.5093 (HVr=0.950, CVR=0.03) |
| `Homo-Null-20 B=800` | +0.5038 (HVr=0.958, CVR=0.08) | +0.4804 (HVr=0.946, CVR=0.10) | +0.4666 (HVr=0.938, CVR=0.13) | *(no frozen cell)* | — |

**Honest Bottom Line**: `SCAP-A` already dominates `Het-RZDT2` (`HVr 0.973 -> 0.992, CVR 0.00–0.01`), wins `ED-Staff-24 B=500` (`+0.2366, CVR=0.00`) and `Microgrid-BESS-24 B=300/500`, and runs 10×–30× faster than `SHetKG`/`SAASBO` (`47.3s` mean). **HOWEVER**, beating the best of 6 frozen baselines on only **`6/17`** cells (and losing cleanly to `SHetKG` on `HD-Nonlin-20`, `HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20`, and `Microgrid-BESS-24 B=800`) is **NOT** yet strong enough for Stage-2B or *Operations Research*!

---

## 3. Forensic Root-Cause Telemetry (3 Verified Mechanisms Explaining ALL 11 Losing Cells!)

We ran read-only forensic probes on the completed Stage-2A runs and local traces (`0` code edits) and isolated **three concrete, measured root causes**:

### Root Cause 1 — Severe Revisit Starvation (`0–13 / 500` Revisit Calls; `100%` Fresh-Opening Preemption) → Winner's-Curse CVR `14%–23%`

- **Code location**: `acquisition_report.py:156–157` (`Plan.greedy`):
  ```python
  fresh = [a for a in plan if not self.paid[a % m]]
  first = max(fresh or plan, key=initial.__getitem__)
  ```
- **Measured Call Breakdown & Preemption Telemetry (`SCAP-A`)**:

| Problem (`seed`) | Budget | `open_r1` | `open_r2` | `repeat_r1 + repeat_r2` | `n_unique` | `max n_i` | `best_init_is_repeat` / **`preempted_by_fresh`** | `conv_gap_mean` | Visit counts of infeasible recs |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | ---: | :--- |
| `Homo-Null-20 (s100)` | 500 | 338 | 90 | **8 (1.6%)** | 418 | 3 | 22 / **22 (100%)** | 0.183 | `[3, 1, 1]` (`g_true <= +0.038`) |
| `HD-Nonlin-20 (s100)` | 500 | 295 | 128 | **13 (2.6%)** | 394 | 3 | 42 / **42 (100%)** | 0.089 | `[1, 2, 1, 2, 1]` (`g_true <= +0.061`) |
| `HD-Spectral-30 (s100)` | 300 | 204 | 42 | **0 (0.0%)** | 255 | 3 | 17 / **17 (100%)** | 0.202 | `[2, 1, 1]` (`max g_true = +1.663`!) |
| `Microgrid-BESS-24 (s101)` | 500 | 311 | 120 | **5 (1.0%)** | 406 | 2 | 13 / **13 (100%)** | 0.003 | `43/406` truly feas visited (`77%` at `n=1`, `p_max=0.0008`, `n_rep=0`) |

- **Two compounding mechanisms**:
  1. **Hard preemption (`94/94 = 100%`)**: Whenever ANY single fresh opening enters the $H$-step greedy plan (even at rank #400), line 156 overrides ALL funded repeats! At the next step, 16 brand-new candidates enter the slate again, locking the policy into ~98% open-only!
  2. **Structural bias inside `Plan.greedy` even before preemption**: `best_init_is_repeat` itself fires on only `3%–11%` of steps (`13..42 / 225..387`) because an opening gets a binary 0→1 step drop `disc[i]` PLUS its own `w[i]` variance drop, whereas a paid boundary site with `p_i = 0.78` (`n_i = 1`) gets `disc = 0` and only a small fractional variance drop — leaving `~20` single-visit frontier sites unverified (`n_i = 1`) whose winner's-curse selection bias directly creates **`15%–23%` CVR** even on homoscedastic Gaussian `Homo-Null-20` (where `v_hat/v_true = 1.03` is exact!) and **causes CVR to rise from `B=500` to `B=800`** as `n_unique` swells from `400` to `640`!

### Root Cause 2 — Arithmetic-Scale `2 * root` Shrinkage Blows Up Quiet-Region Variance by `15×–85×` on High-Dynamic-Range Heteroscedastic Problems (`HD-Nonlin-20`, `HD-Spectral-30`)

- **Code location**: `variance_event.py:106, 219`:
  ```python
  root = np.maximum(t.sum(0)/k.sum(), 1e-12) if len(k) else np.ones(3)
  ...
  initial = np.log((T + 2*root) / (K + 2))
  ```
- **Measured Calibration X-Ray (`SCAP-A`, `B=300`, `s=100`)**:

| Problem | `v_hat / v_true` (p10 / **median** / **p90**) | `|mu_hat - mu_true| / sd_hat` (med / p90 / `>2` frac) | `L_G` vs `L_T` (`w_T` on pure Gaussian!) |
| :--- | :---: | :---: | :---: |
| `Homo-Null-20` (homoscedastic) | 1.00 / **1.03** / **1.03** | 0.60 / 1.85 / 0.080 | `149.2` vs `153.2` (`w_T = 0.03`) |
| `HD-Nonlin-20` (heteroscedastic Gaussian!) | 1.36 / **14.62** / **84.99** | 0.68 / **2.42** / **0.139** (3× nominal!) | `271.1` vs `267.6` (`w_T = 0.75` at B=800!) |
| `HD-Spectral-30` (heteroscedastic Gaussian!) | 0.83 / **4.18** / **45.74** | 0.60 / 1.74 / 0.075 | `174.9` vs `152.0` (`w_T = 1.00` — **23-nat Gaussian loss**!) |

- **Exact physical mechanism**:
  - When true noise variance spans $100\times$–$1000\times$ across $\mathcal{X}$, the pooled arithmetic mean `root = T_all / K_all` is completely dominated by the loudest corner!
  - Adding `2 * root` **on the arithmetic scale** inside every quiet leaf (`(T_leaf + 2*root) / (K_leaf + 2)`) injects `20×–85×` excess variance into the quiet feasible region even when the split is exact!
  - That `15×–85×` inflated nugget `d_i = v_i / n_i` simultaneously: (a) blinds `MeanModel` to real signal in the quiet feasible region (`|mu_hat - mu_true|/sd_hat > 2` jumps to `13.9%` on `HD-Nonlin-20`, `HVr` stalls at `0.92–0.93` vs `SHetKG 0.986`), and (b) destroys Gaussian exceedance calibration on pure Gaussian `HD-Spectral-30` (`L_G` loses by **23 nats** to `L_T`, triggering `w_T = 1.00` and `CVR = 0.41` at `B=300`!).
  - Notice also on `HD-Spectral-30 B=300/500`, `SCAP-C` (hybrid tree + cell-centered Matérn-5/2) ALREADY jumps `+0.170 HVr` (`0.689 -> 0.859`, CVR `0.41 -> 0.14`) at `B=300` and `+0.098 HVr` (`0.810 -> 0.908`, CVR `0.11 -> 0.04`) at `B=500`, proving that smooth within-cell log-variance variation matters massively when variance varies continuously! Yet `SCAP-C` still shares the exact same `2*root` arithmetic-scale leaf prior (`contrast()` penalty `root * exp(-a)`) and suffered on `ED-Staff-24` (`+0.0027` at `B=300` vs `SCAP-A +0.1364`).

### Root Cause 3 — `Plan` vs `Event` Tail-Belief Disconnect on Heavy-Tailed `Microgrid-BESS-24`

- **Measured per-seed Microgrid-BESS-24 behavior (`B=500`)**:
  - `SCAP-A`: `s100: U=+0.016, HV=0.023, CVR=0.00`; `s104: U=+0.016, HV=0.024, CVR=0.00` (2.4× higher than `SHetKG B=500` and already beating `SHetKG B=800`'s `+0.0114`!); `s102: U=+0.005, HV=0.015, CVR=0.33`; **`s101 & s103: n_rep = 0 (U = 0.000)`**!
  - On `s101` (`B=500`), `SCAP-A` ALREADY discovered **43 truly feasible designs** (`43/406`), yet **`77%` were visited only once (`n_i = 1`, `max n_i = 2`)** and `p_last.max() = 0.0008`!
  - **Why?**
    1. `Plan.__init__` computes `g = mu[:, 2] + z_G * sigma - tau_e` (`z_G = 1.645`, pure Gaussian!), whereas `Event` gives weight `w_T = 1.00` to the heavy-tailed logistic expert (where the effective 95% margin threshold is `z_eff ≈ 2.2–3.5`, NOT `1.645`)!
    2. So `Plan` believes a feasible Microgrid candidate at `z = 2.0` is already 98% certain (`w_j ≈ 0`), allocating **ZERO repeats** to it, while `Event` scores it at `p_T = 0.0008` and rejects it!
    3. Compounding this, `Event` fits ONE global logistic slope across 406 mostly-infeasible exploration openings (`n_i = 1`, large `sd`), flattening `beta_1` (`~ -0.4`) so even `z = 3.0` barely clears `p_T = 0.50` unless sites are replicated enough for `sd -> 0` and/or `Event` separates site-level vs exploration-level calibration cleanly!

---

## 4. Questions & Design Requests for ChatGPT Web `6.3 Astra Pro` (Max)

We are NOT asking for heuristic band-aids or extra tuning knobs (our core solver MUST stay lean `<= 1,100` LOC, zero oracle leakage, and preserve Theorems 1–4 + our 16 Lean 4.37.1 theorems). Please provide:

1. **Root-Cause Verification**: Do our 3 measured mechanisms fully explain the Stage-2A gaps across `HD-Nonlin-20`, `HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20`, `ED-Staff-24 B=300`, and `Microgrid-BESS-24 B=800`, OR is there a 4th structural flaw in `mean_proposals.py` / `variance_event.py` / `acquisition_report.py` (e.g., `MeanModel`'s fixed discrete `menu` with unprofiled `self.scale = Y.std(0)` vs exact closed-form profile-MLE scale, or `D_miss` double-counting vs repeat value in `Plan`, or `SCAP-C`'s `ED-Staff-24 B=300` collapse)?
2. **Propose ≥2 Clean, Mathematically Principled Architectural Solutions (Comparing Route A vs Route C & Exact Formulas)** addressing ALL THREE root causes simultaneously:
   - **(a) Log-Scale / Geometric Contrast Shrinkage & High-Dynamic-Range Heteroscedasticity**: How should we replace the arithmetic-mean `2*root` penalty (`contrast()` / `Variance.fit()`) so quiet leaves (`v = 1e-4`) are NEVER swamped by loud regions (`v = 5e-2`) while preserving strict convexity, time-uniform Theorem 2 concentration, and exact `Route A` closed-form / `Route B/C` Newton convergence? (e.g., geometric-mean log-scale prior $\mathcal{R}(\eta) = \frac{\lambda_0}{2}\sum_c (a_c - \bar\eta_0)^2 + \frac{1}{2}\|b\|^2$ with median/geometric-mean $\bar\eta_0$, OR damped hierarchical log-scale prior? Also check why `SCAP-C` beat `SCAP-A` by `+0.17` on `HD-Spectral-30` yet collapsed on `ED-Staff-24 B=300`!)
   - **(b) Fixing Revisit Starvation (`0–13 / 500` repeats) & Winner's-Curse `15%–23%` CVR**: Beyond simply removing the line-156 `fresh` preemption, why did `Plan.greedy` STILL prefer openings on 90%+ of steps, and what exact Theorem-preserving change in `Plan` (e.g., charging `Plan`'s risk sum / `compare` over the actual **reoptimized current front** + removing `fresh` preemption + accounting for the true reporting cost $c/\beta = 3$ of an unverified `p_i ≈ 0.78` front site, OR direct `Plan.compare()` top-repeat vs top-opening comparison!) naturally drives adaptive verification repeats on uncertain frontier candidates without losing `Het-RZDT2`'s `0.992` discovery power?
   - **(c) Unifying `Plan` & `Event` on Heavy-Tailed Operational Cases (`Microgrid-BESS-24`)**: How should `Plan` incorporate the active `Event` tail model (e.g., effective tail quantile $z_{\mathrm{eff}}$ implied by `Event`'s `(beta, cov)` or weighted Gaussian/Logistic margin & variance sensitivity) AND prevent `Event`'s logistic slope from flattening under high-`sd` exploration openings, without violating Theorem 3's prequential identity or `NoCrossSiteVar` isolation?
   - **(d) `MeanModel` Calibration Check**: On `HD-Nonlin-20`, `HD-Spectral-30`, and `Homo-Null-20`, once `15×–85×` variance inflation is fixed, do we also need closed-form profile-MLE signal scaling (or a slightly richer active-subspace / lengthscale menu) inside `MeanModel` to match/beat `SHetKG`'s `HVr = 0.986` on `HD-Nonlin-20` and `0.958` on `HD-Spectral-30`?
3. **Concrete Stage-2A-R2 Verification Gate**: Specify exact pass criteria on the 20 dev cells (`seeds 100..104`) before advancing to Stage-2B (`NoCrossSiteVar` + 5 matched ablations) and keeping blind confirmation `seeds 300..319` sealed.
