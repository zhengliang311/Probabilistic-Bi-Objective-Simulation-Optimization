# Round 7 Tier-W Milestone Dossier — `FH-HetKG` v5 Stage-2C Dev Pilot (`seeds 100..104`, 1,215/1,215 Complete Runs)

## 1. Provenance, Integrity & Verified Pre-Pilot Audit
- **Repository & Branch**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` (`codex/shetmoo-stage3-20261124` / `main`)
- **Audited Code Build (`v5`)**: Commit `9303d08` (`V5_SOURCE_SHA256 = 06ab7f632f494a7fee4709445b6c4915e2b8a55e8315359ff4ec4733f82eae2b`, **0 modified files** across all 8 protected directories `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`).
- **Independent `read-only` Codex Forensic Audit (`batch_006/02_codex_audit.md`)**: **`Verdict: PASS` (`P0 Count: 0`)**, `25/25` pytest passed in `63.70 s` (0 warnings). Verified Round-5 `P0-01` & `P0-02` closed (`0.0` zero-info gain, `5.56e-17` covariance agreement, `3.23e-11` tilt attenuation/derivative error, `1.78e-15` portfolio DP/LP dual exactness, `9.04e-14` Route B stopping-tree exactness, `2.67e-15` variational KL exactness). Logged 3 non-blocking P1s (`P1-01` Cut unattainable variance moment on 61/260,482 rows; `P1-02` online tilt covariance contracts on 117/264 ED & 195/264 Microgrid rejected tilt mean steps; `P1-03` ED ARD/pilot L-BFGS-B maxiter cap).
- **Dev Panel Completion (`MERGE_CERT_v5_dev.json`)**:
  - **`1,215 / 1,215` valid paired runs** (`complete: true`, 45/45 Slurm-lease v5 shards + 56/56 frozen comparator shards, 0 failures, 0 missing, `planned_block_hist == delivered_block_hist` verified on all 705 runs).
  - **Strict Seed Isolation**: Dev seeds `100..104` ONLY. Blind confirmation split **`300..319` remains 100% sealed (0 runs)**.

---

## 2. Major Breakthroughs from v4 -> v5 & Remaining Gate Status

| Gate / Target | v4 (`4b15295`) | v5 (`9303d08`) | Status |
| :--- | :--- | :--- | :---: |
| **G4 (Speed, `<150s` & `>=4x`)** | `113.87 s` (`6.27×`) | **`77.17 s` (`9.25×` vs `SHetKG` `713.97 s`)** | **PASS** |
| **Operational vs `Hom` (6 cells)** | `0 / 6` | **`6 / 6` (`100%` wins in HV & $U_\beta$!)** | **PASS** |
| **Joint Ablation Inversions (73 cells)** | `25 / 73` | **`9 / 73`** (0 `Hom` het/ops inversions, 0 `Unrep`, 0 `NoBasis`; 5/9 are `Gauss` on pure Gaussian problems + ED B=300!) | **Major leap, FAIL** |
| **Strict `Gauss` Wins (8 cells)** | `4 / 8` | **`6 / 8`** (wins BOTH `HD-Skewed-20` cells, ALL 3 `Microgrid` cells, and `ED B=800`; misses only `ED B=300/500`) | **Major leap, FAIL** |
| **`HD-Skewed-20 B=500`** | `0.944 / CVR 0.043` | **`0.9824 / CVR 0.000 / U=0.5809`** (beats `SHetKG 0.960`, `Gauss 0.972`, ALL 5 externals!) | **BREAKTHROUGH** |
| **`HD-Nonlin-20 B=300 / B=500`** | `0.977 / 0.981` | **`0.9822 / 0.9879 (CVR 0.000)`** (beats `SHetKG` & ALL 5 externals!) | **BREAKTHROUGH** |
| **`ED-Staff-24 B=800`** | `Full 0.421` (`SHetKG 0.615`) | `Full 0.578 / CVR 0.096` (4 non-starved seeds **`0.6222`**!); **`Stop 0.6161 / CVR 0.065 / U=0.2623`** (BEATS `SHetKG` & `BoTorch` U!) | **G1 FAIL** |
| **`Microgrid-BESS-24` (300/500/800)** | `0.0035 / 0.0041 / 0.0095` | `0.0038 / 0.0064 / 0.0058` (**3–4/5 fallbacks!** `nrep=6` on starved seeds; `FixedStage 0.0112`, `SHetKG 0.0171`) | **G1 FAIL** |
| **`Het-RZDT2` (300/500/800)** | `90.8% / 99.0% / 99.0%` | `90.55% / 97.35% / 98.96%` (4/5 seeds hit `98.6–99.2%` at `B=300`, `s=102 = 57.6%`; `Stop` collapsed to `66.9–76.3%`) | **G2 FAIL at 300** |
| **`HD-Spectral-30` `logvar3_rmse`** | `0.960` (`SHetKG 0.3335`) | **`Cut = 0.3257` (BEATS `SHetKG`!)**, `Stop = 0.493`, `Full = 0.794` (`s=102` locked `box` -> `2.166`; `s=104 = 0.172`) | **Target missed by Full, met by Cut** |
| **`Homo-Null-20` B=300 / B=500** | `1.25% / 0.05%` | `B=300` **PASS** (`0.28%` gap, `0.0%` CVR); `B=500` FAIL (`1.42%` gap, `1.34%` CVR; `Stop` got `0.02%` gap, `0.0%` CVR!) | **G3 FAIL at 500** |

---

## 3. Headline 17-Cell Comparison (`HV / CVR / U_beta`, 5 Paired Dev Seeds `100..104`)

*(Full 15-method × 17-cell telemetry is attached in `full_17cell_table.md` and `V5_DEV_GATE_REPORT.md`.)*

| Cell | `FH-HetKG` (A) | `v5-Stop` (B) | `v5-Cut` | `SHetKG` | `BoTorch` | `SAASBO` | `v5-Hom` | `v5-Gauss` | `v5-FixedStage` | `v5-Unrep` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ED-Staff-24 B=300` | 0.409 / 0.20 / 0.074 | 0.469 / 0.23 / 0.045 | 0.387 / 0.27 / 0.094 | **0.528 / 0.38 / 0.209** | 0.145 / 0.60 / 0.039 | 0.416 / 0.08 / 0.165 | 0.382 / 0.33 / 0.059 | 0.449 / 0.20 / 0.185 | 0.250 / 0.43 / -0.118 | 0.390 / 0.04 / 0.164 |
| `ED-Staff-24 B=500` | 0.553 / 0.18 / 0.229 | **0.571 / 0.08 / 0.241** | 0.488 / 0.21 / 0.206 | 0.576 / 0.17 / 0.231 | 0.427 / 0.46 / 0.160 | 0.568 / 0.17 / 0.229 | 0.418 / 0.38 / 0.065 | 0.476 / 0.09 / 0.204 | 0.457 / 0.05 / 0.191 | 0.425 / 0.11 / 0.180 |
| `ED-Staff-24 B=800` | 0.578 / 0.10 / 0.242 | **0.616 / 0.06 / 0.262** | 0.521 / 0.13 / 0.203 | 0.615 / 0.15 / 0.256 | 0.618 / 0.54 / 0.258 | 0.551 / 0.56 / 0.231 | 0.480 / 0.14 / 0.206 | 0.528 / 0.26 / 0.211 | 0.421 / 0.22 / 0.110 | 0.469 / 0.18 / 0.187 |
| `Microgrid B=300` | 0.0038 / 0.65 / 0.0015 | 0.0031 / 0.83 / -0.0021 | 0.0018 / 0.80 / -0.0021 | **0.0057 / 0.44 / -0.0008** | 0.0035 / 0.67 / -0.0024 | 0.0044 / 0.71 / -0.0003 | 0.0034 / 0.80 / -0.0071 | 0.0024 / 0.92 / -0.0012 | 0.0034 / 0.80 / -0.0013 | 0.0000 / 0.80 / -0.0086 |
| `Microgrid B=500` | 0.0064 / 0.45 / 0.0015 | 0.0056 / 0.60 / 0.0018 | 0.0022 / 0.80 / 0.0014 | **0.0131 / 0.15 / 0.0081** | 0.0066 / 0.73 / 0.0033 | 0.0050 / 0.74 / 0.0000 | 0.0059 / 0.60 / 0.0003 | 0.0000 / 1.00 / -0.0071 | 0.0036 / 0.60 / -0.0003 | 0.0026 / 0.76 / 0.0006 |
| `Microgrid B=800` | 0.0058 / 0.48 / 0.0011 | 0.0070 / 0.60 / 0.0027 | 0.0029 / 0.80 / -0.0051 | **0.0171 / 0.04 / 0.0114** | 0.0099 / 0.41 / 0.0050 | 0.0027 / 0.74 / -0.0074 | 0.0032 / 0.80 / -0.0031 | 0.0034 / 0.70 / -0.0019 | 0.0112 / 0.40 / 0.0075 | 0.0031 / 0.71 / -0.0063 |
| `Het-RZDT2 B=300` | 0.905 / 0.00 / 0.490 | 0.669 / 0.00 / 0.362 | 0.784 / 0.00 / 0.425 | 0.831 / 0.01 / 0.448 | 0.823 / 0.13 / 0.442 | **0.931 / 0.15 / 0.501** | 0.894 / 0.04 / 0.480 | 0.630 / 0.20 / 0.341 | 0.747 / 0.00 / 0.404 | 0.590 / 0.00 / 0.319 |
| `Het-RZDT2 B=500` | **0.973 / 0.00 / 0.527** | 0.755 / 0.07 / 0.406 | 0.988 / 0.00 / 0.535 | 0.912 / 0.01 / 0.493 | 0.830 / 0.12 / 0.447 | 0.925 / 0.09 / 0.493 | 0.887 / 0.05 / 0.477 | 0.913 / 0.00 / 0.494 | 0.870 / 0.03 / 0.470 | 0.594 / 0.02 / 0.321 |
| `Het-RZDT2 B=800` | **0.990 / 0.03 / 0.536** | 0.763 / 0.00 / 0.413 | 0.991 / 0.01 / 0.536 | 0.912 / 0.01 / 0.493 | 0.832 / 0.11 / 0.448 | 0.924 / 0.11 / 0.498 | 0.896 / 0.05 / 0.482 | 0.911 / 0.01 / 0.493 | 0.832 / 0.06 / 0.450 | 0.676 / 0.01 / 0.342 |
| `HD-Nonlin-20 B=300` | **0.982 / 0.02 / 0.612** | 0.956 / 0.06 / 0.595 | 0.973 / 0.00 / 0.606 | 0.977 / 0.01 / 0.609 | 0.949 / 0.02 / 0.591 | 0.925 / 0.10 / 0.571 | 0.912 / 0.17 / 0.565 | 0.981 / 0.00 / 0.611 | 0.978 / 0.00 / 0.609 | 0.901 / 0.10 / 0.542 |
| `HD-Nonlin-20 B=500` | **0.988 / 0.00 / 0.615** | 0.985 / 0.00 / 0.613 | 0.990 / 0.01 / 0.616 | 0.986 / 0.01 / 0.614 | 0.960 / 0.04 / 0.597 | 0.947 / 0.07 / 0.587 | 0.919 / 0.21 / 0.558 | 0.983 / 0.00 / 0.612 | 0.979 / 0.01 / 0.599 | 0.913 / 0.07 / 0.552 |
| `HD-Skewed-20 B=300` | **0.958 / 0.03 / 0.532** | 0.910 / 0.03 / 0.521 | 0.932 / 0.02 / 0.544 | 0.947 / 0.05 / 0.556 | 0.898 / 0.10 / 0.531 | 0.887 / 0.21 / 0.523 | 0.901 / 0.00 / 0.533 | 0.951 / 0.06 / 0.555 | 0.953 / 0.02 / 0.539 | 0.916 / 0.09 / 0.540 |
| `HD-Skewed-20 B=500` | **0.982 / 0.00 / 0.581** | 0.954 / 0.01 / 0.545 | 0.958 / 0.01 / 0.553 | 0.960 / 0.06 / 0.567 | 0.929 / 0.06 / 0.550 | 0.877 / 0.27 / 0.517 | 0.908 / 0.03 / 0.505 | 0.972 / 0.05 / 0.571 | 0.965 / 0.01 / 0.563 | 0.942 / 0.11 / 0.545 |
| `HD-Spectral-30 B=300` | 0.928 / 0.00 / 0.503 | 0.940 / 0.01 / 0.504 | 0.934 / 0.00 / 0.506 | **0.945 / 0.01 / 0.512** | 0.900 / 0.05 / 0.487 | 0.893 / 0.05 / 0.482 | 0.909 / 0.02 / 0.489 | 0.931 / 0.03 / 0.504 | 0.902 / 0.00 / 0.489 | 0.898 / 0.07 / 0.471 |
| `HD-Spectral-30 B=500` | 0.940 / 0.03 / 0.501 | 0.948 / 0.01 / 0.509 | 0.941 / 0.00 / 0.510 | **0.958 / 0.01 / 0.517** | 0.920 / 0.03 / 0.498 | 0.912 / 0.04 / 0.494 | 0.918 / 0.04 / 0.488 | 0.946 / 0.03 / 0.503 | 0.816 / 0.00 / 0.442 | 0.912 / 0.04 / 0.470 |
| `Homo-Null-20 B=300` | 0.939 / 0.00 / 0.519 | 0.937 / 0.00 / 0.518 | 0.928 / 0.00 / 0.513 | 0.943 / 0.07 / 0.501 | 0.935 / 0.08 / 0.516 | 0.932 / 0.10 / 0.511 | 0.936 / 0.00 / 0.517 | 0.951 / 0.00 / 0.526 | 0.939 / 0.00 / 0.519 | 0.943 / 0.07 / 0.475 |
| `Homo-Null-20 B=500` | 0.941 / 0.01 / 0.508 | **0.955 / 0.00 / 0.528** | 0.944 / 0.01 / 0.520 | 0.950 / 0.03 / 0.509 | 0.949 / 0.04 / 0.524 | 0.936 / 0.06 / 0.514 | 0.955 / 0.00 / 0.528 | 0.960 / 0.00 / 0.531 | 0.963 / 0.01 / 0.530 | 0.945 / 0.08 / 0.494 |

---

## 4. Per-Seed Forensic Root-Cause Autopsy (3 Surgical Bottlenecks)

### Bottleneck #1 — Route A's Empty-Physical-Front Fresh-Only Restriction Starved `Microgrid-BESS-24` & `ED s=103`
Your Round-5 prediction (`FH_HetKG_v4_TierW_Review.md` §4.2: *"This is a sharply falsifiable restriction. It can starve a genuinely promising design needing two observations to cross .75"*) was **directly confirmed on live runs**:
- **`Microgrid-BESS-24 B=800`**:
  - `FH-HetKG`: `s=101 (nrep=6, blks=[1:741], nel=0, HV=0.0000)`, `s=103 (nrep=6, blks=[1:741], nel=0, HV=0.0128 fallback)`, `s=104 (nrep=6, blks=[1:741], nel=0, HV=0.0000)`. On **3/5 seeds**, Route A took **ZERO sequential replications out of 741 draws** because `no_eligible_in_box` froze it in `b=1` fresh-only discovery!
  - By contrast, on `s=101`, `FH-HetKG-Stop` (which permitted in-box verification when `no_eligible_in_box`) executed `nrep=106` and hit **`HV=0.0199, CVR=0.000, U=0.0133`** (`s=100: HV=0.0151, CVR=0.000`)! And `FixedStage` (forced `r0=3` + 10% reps) hit `s=100: 0.0213`, `s=101: 0.0197`, `s=104: 0.0148` (`0.000` CVR on all 3!).
- **`ED-Staff-24 B=800` & `B=300`**:
  - On `ED B=800`, the 4 non-starved seeds of `FH-HetKG` (`fe <= 68`) scored **`0.6206, 0.6408, 0.6017, 0.6258` -> mean `0.6222`** (beating BOTH `SHetKG 0.6155` and `BoTorch 0.6176`!). ONLY `s=103` starved until **`fe = 411`** (`HV=0.4000`, `U=0.1468`) — and at `B=300`, `s=103` starved completely (`nrep=6, nel=0, HV=0.0000, U=-0.5078`)!
- **Root question**: When `front = empty` under the **strict physical reference `(1, 1)`** (ZERO padded HV rewards!), why not let physically in-box observed sites ($\hat{f}_1 < 1, \hat{f}_2 < 1$) compete directly inside Route A's exact $b = 1..h$ physical portfolio DP against fresh openings? An in-box Microgrid point with $\pi = 0.65$ can earn real physical $G_{ib} > 0$ over $b = 2..8$ draws to cross $0.75$, while an out-of-box point has $0$ physical area!

### Bottleneck #2 — Complementary Split Between `Portfolio (h=8)` and `Stop (h=3)` (Empirical Signature of Theorem 3!)
- **`FH-HetKG` (Committed Portfolio, `h=8`)** dominates disconnected & high-skew discovery: `Het-RZDT2` (`90.5% / 97.3% / 99.0%`, 4/5 seeds `98.6–99.2%` at `B=300`), `HD-Skewed-20` (`98.24% / 0% CVR`), `HD-Nonlin-20` (`98.8% / 0% CVR`).
- **`FH-HetKG-Stop` (Adaptive Stopping, `h=3`)** dominates 24D/30D smooth operational/spectral optimization: `ED-Staff-24` (`B=300: 0.469 vs 0.409`, `B=500: 0.571 / CVR 0.08 / U 0.241`, **`B=800: 0.6161 / CVR 0.065 / U 0.2623` — BEATING `SHetKG` AND `BoTorch` U!**), `HD-Spectral-30` (`0.940 / 0.948` vs `0.928 / 0.940`), `Homo-Null-20 B=500` (`0.955 / 0% CVR` vs `0.941 / 1.34% CVR`) — yet collapses on `Het-RZDT2` (`66.9% / 75.5% / 76.3%`) because `h=3` cannot see 4–8 draw island-2 certification blocks!
- **Crucial insight**: In `Portfolio (h=8)`, blindly committing ALL $b$ draws of an **opening** (even after draw 1 reveals bad objectives/constraint!) hurts smooth 24D `ED`, whereas `h=3` adaptive stopping cannot see 4–8 draw blocks on `Het-RZDT2`.

### Bottleneck #3 — Always-On Joint Tilt Feedback + `P1-02` Rejected Online Tilt Updates + Weak 32-Step Basis Lock
1. **Always-on `joint_tilt` without predictable CDF switch (`D_tail > 0`)**:
   - Accounts for **5 of the 9** G3 joint inversions (`FH-HetKG-Gauss` beats `FH-HetKG` on pure Gaussian `Homo-Null-20 B=300/500` and `HD-Spectral-30 B=300/500`, plus `ED B=300`).
   - On `HD-Spectral-30 B=500`, **`FH-HetKG-Cut`** (no tilt feedback into variance) achieved **`logvar3_rmse = 0.3257` across all 5 seeds** (`0.220, 0.528, 0.362, 0.451, 0.068` — **beating `SHetKG` `0.3335`**!), whereas `FH-HetKG` (`joint_tilt`) degraded to **`0.7944`** (`0.566, 0.494, 2.166 [box!], 0.575, 0.172`). Note also that `s=102` locked `box` under the noisy 32-step CDF basis delta (causing `lv3=2.166`; `SHetKG` and `v4` locked `spectral` 5/5 via marginal REML/predictive log-score!).
   - On `Homo-Null-20 B=500`, `FH-HetKG` (`joint_tilt` always on) got `1.42%` gap & `1.34%` CVR while `FH-HetKG-Hom` and `FH-HetKG-Gauss` got `0.00%` CVR (`0.955` and `0.960`)!
2. **Codex `P1-02` (`surrogate_v5.py:638-645, 662-704`)**: The online tilt filter contracted tilt covariance even when all 14 line-search backtracking steps failed (**117/264** on ED, **195/264 = 74%** on Microgrid!), directly explaining Microgrid's overconfident predicted violation rate (`1.85%` predicted vs `6.44%` observed!).
3. **Also note `ED-Staff-24` constraint `Dv3`**: `Dv3` was slightly negative (`-0.07 to -0.39`) on 4/5 `ED B=800` seeds, turning off `tau_eta3` (the `6/6` `Hom` win came mostly from objective `y[1]` heteroscedasticity!).

---

## 5. Surgical Questions for ChatGPT Web `6.3 Astra Pro` (Max)

We are remarkably close: every single target (`ED B=800 > SHetKG`, `HD-Skewed-20 B=500 = 98.24% / 0% CVR`, `HD-Nonlin-20 = 98.8%`, `Het-RZDT2 B=800 = 99.0%`, `HD-Spectral-30 logvar3_rmse = 0.3257 < 0.3335`, `6/6` operational `Hom` wins, `77.2 s` / `9.25×` speed!) has **already been achieved cleanly inside our v5 components**! Please advise in English on the **minimal, lean, mathematically airtight v6 unification** (retaining exact Theorems 1–4 and ZERO `P0-01`/`P0-02` regressions):

1. **Unifying Empty-Physical-Front Certification (Fixing `Microgrid` 3–4/5 Fallbacks & `ED s=103`)**:
   - Under strict physical reference `(1, 1)` (ZERO padded HV rewards!), is letting physically in-box observed sites ($\hat{f}_1 < 1, \hat{f}_2 < 1$) compete directly inside Route A's $b = 1..h$ physical portfolio DP when `front = empty` mathematically exact and sufficient — or what if NO observed site even has $\hat{f}_1 < 1, \hat{f}_2 < 1$ initially on `Microgrid`? (Specifically, how should `Microgrid` explore efficiently toward the tiny `[1.3, 1.15]` feasible corner without padded-HV reward leakage?)
2. **Unifying `Portfolio (h=8)` Lookahead with `Stop` Early Abandonment (Theorem 3 Exact!)**:
   - How can ONE lean flagship allocator achieve BOTH `Stop`'s `ED-Staff-24` dominance (`0.616+`, `CVR < 0.07`, `U > 0.262`) AND `Portfolio (h=8)`'s `Het-RZDT2` (`>= 95–99%` at `B=300,500,800`!) without branching or bloated heuristics?
   - Compare two concrete unifying mechanisms:
     - **(U1) Portfolio-with-Early-Abandonment / Two-Phase Commitment**: Price jobs over $b = 1..h$ ($h \le 8$) with a principled **continuation check** after opening draw 1 (e.g., execute draw 1 of an opening, update online filter, and only commit remaining $b-1$ draws if the updated site stays competitive against the locked portfolio's outside dual price $\lambda^*$ — or value openings via a 2-stage contingent tree `[1 draw -> stop or finish b-1]` inside the exact portfolio DP!!), vs
     - **(U2) Deeper / Competing Adaptive Stopping (`h = 8` via fast 2-stage stopping `[1 draw -> stop or fixed block b-1]` or hybrid tree)**: Does a 2-stage stopping-time job `(1 draw -> stop or finish remaining b-1 draws)` preserve BOTH exact Theorem 3 integer/dual structure AND `h=8` island-2 visibility at `< 100 s` `B=800` runtime?!
3. **Predictable Tilt Switch (`D_tail > 0`) + Variance/Basis Lock Precision + Closing Codex `P1-01/02/03`**:
   - Should we add a predictable bounded-CDF switch (`D_tail > 0`, ties -> Gaussian `a_t = kappa = 0`) at rebuilds (single active law -> ZERO `P0-01` Jensen mixing!) OR stronger shrinkage/anchoring so Gaussian `Homo-Null-20` (`gap < 1%`, `CVR <= 1%`) and `HD-Spectral-30` (`logvar3_rmse <= 0.333`, matching `Cut`'s `0.3257`!) stop being perturbed by always-on `joint_tilt` while preserving `HD-Skewed-20 B=500` (`98.24% / 0% CVR`) and `ED`/`Microgrid` calibration?
   - How should we fix Codex `P1-02` (195/264 rejected Microgrid online tilt updates still shrinking covariance!), `P1-01` (`Cut` unattainable moments), `P1-03` (ED ARD/pilot convergence), AND the `HD-Spectral-30 s=102` basis lock miss (`box` instead of `spectral`)?
4. **Standard Dual-Model Convergence Declaration** at the end (`P0`/`P1`/`P2`, `new_direction_proposed`, `disagreement_status`, `goal_achieved`, `verdict`).
