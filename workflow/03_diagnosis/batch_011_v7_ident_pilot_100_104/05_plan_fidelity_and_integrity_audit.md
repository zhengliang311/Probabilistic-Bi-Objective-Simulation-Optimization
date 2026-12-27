# Round 11 Tier-W Plan-Fidelity, Anti-Cheating & Forensic Diagnosis Dossier — `FH-HetKG` v7 Phase-1 Identification Panel (`batch_011_v7_ident_pilot_100_104`)

## 1. Repository, Build Provenance & Integrity Anchors
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Audited v7 Build Commit**: `a93ea9ccc45b6f98d9dc8e0296a30083820d5dbb` (code commit `eaf7419`, manifest commit `8578a86`, Tier-L pre-pilot commit `a93ea9c`)
- **Cryptographic Source Hash**: `V7_SOURCE_SHA256 = c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51` (`64/64` tracked files verified on HPC with `0` mismatches; `55/55` frozen dependency hashes matched)
- **Protected Directories**: `0` diff across all 14 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v6/`, and prior `cluster/` snapshots). Zero unpublished Tan precursor citations, algorithms, or results.
- **Dev/Confirmation Isolation**:
  - **Executed Split**: Dev seeds **`100..104`** ONLY (`360/360` paired runs across 9 key cells × 8 v7 variants, executed in 24 Slurm-lease shards on `slurm_node001..slurm_node006`, 9m36s wall time, **`24/24` receipts valid, `complete = true`, 0 failures**).
  - **Blind Confirmation Split (`300..319`)**: **100% SEALED (0 runs executed)**.
- **Prior Audit & Blueprint Chain**:
  - Round-9 Tier-W v7 blueprint: `workflow/03_diagnosis/batch_009_v6_dev_pilot_100_104/attachments/FH_HetKG_v7_TierW_Review.md` (`65/65` checks verified locally).
  - Round-10 independent `read-only` Codex forensic audits (`02_codex_audit.md` -> `02_codex_audit_verify.md` -> `02_codex_audit_final.md`) + Neon PI triage (`04_triage_decision.md`): **`P0 = 0`**, **`69/69` pytest PASS (89.19 s, 0 warnings)**, pooled single-threaded `B=800` timing `70.23 s` (Path A) / `63.98 s` (Path B) (`< 100 s`), 3 non-blocking P1s tracked for pre-confirmation polish (`P1-A`, `P1-D2`, `P1-E`).

---

## 2. Plan-vs-Implementation Fidelity Audit (vs. `workflow/ROADMAP.md` v7 Specification)
- **`EXACT`**:
  - Path A (`alloc_mode="stopping"`) exact backward-induction optimal stopping over recombining `K = 4` outcome count states (`S = comb(8+4, 4) = 495` states representing `87,381` ordered trees; `0.0` discrepancy vs exhaustive tree), exact MCKP integer opportunity-cost curves $F_{-j}(H-t)$ with separated horizon $h = 8$, $H = \min(2h, \text{calls to boundary})$, and exact sup-norm LP upper bound `<= max_c(F_bar - F)`.
  - Path B (`alloc_mode="two_site"`) exact 1-or-2-site contingent portfolio on identical `K = 4` finite tables (`1.1e-16` max error across 1,680 branches, exact branchwise 1-fractional-job LP certificate).
  - Unified surrogate: total-signal convex-weight kernel $K = A[(1-w)K_{5/2} + w XX^\top/(dc)]$ with explicit $w \in \{0, 1\}$ QR boundaries; black-box noiseless deterministic-objective interpolation (never applied to constraint); continuous normalized $\lambda$-tilt law with shadow proper-score regression and exact $\lambda \to 0^+$ Gaussian score/Fisher limit; smooth conditional-location adaptive admission integration (`15/15` fitted & correlated states `< 6e-10`); response-free `minimax` anchor compromise; proven v6 Sobol `ResidualMap` & extended first-visit basis lock.
  - All 8 Phase-1 identification arms run cleanly under identical paired seeds `100..104`: `FH-HetKG` (Path A, `two_job`, `minimax`), `FH-HetKG-TwoSite` (Path B), `FH-HetKG-SingleH` (`H = h = 8`), `FH-HetKG-Commit` (static), `FH-HetKG-Farthest`, `FH-HetKG-OptAnchor`, `FH-HetKG-Hom`, `FH-HetKG-Gauss`.
- **`MODIFIED_OR_COMPROMISED` (1 documented pre-pilot fix; 0 silent compromises)**:
  - Upgraded finite observation experiment from `K = 3` to `K = 4` (`{exceed, marginal_safe, deep_safe & good_obj, deep_safe & poor_obj}` when `use_obj=True`) before HPC launch after local smoke tests showed `K = 3` collapsed constraint safety to 1 bit.
- **`DROPPED_OR_DEFERRED` (0 dropped; 3 tracked P1s)**:
  - `P1-A` (online 8-draw Gaussian filter precision vs exact block Fisher), `P1-D2` (`n_unique >= max(n_init_unique, n_distinct_episode_coords)` validator lower bound), `P1-E` (synthetic 7-decimal extreme stiffness corner `sd_mu << sd_a` at `lam = 0.70`, `2.2e-6`–`8e-4` error; 0 disagreements across all 15/15 fitted/correlated states).
- **Anti-Cheating & Activation Check**:
  - Core v7 mechanisms fired actively across all 360 runs (`lp_dual_gap_mean <= 0.0001`, `support_failure_count = 0.0`, `rebuild_interrupt_count <= 0.2`, `early_abandon_count` active in every adaptive run, `det_obj_active = [True, False]` detected black-box on `ED-Staff-24` and `[False, False]` on all other 8 cells).
  - **Headline Baseline Dominance Status**: **FAILED** on Phase-1 identification (`FH-HetKG` Path A loses to frozen `SHetKG` on 6/9 cells and to v6 on 7/9 cells, while **`FH-HetKG-SingleH` beats `FH-HetKG` on 7/9 cells and crushes all baselines on `Microgrid-BESS-24`**). Per workflow discipline, we DO NOT advance to the 17-cell dev panel or confirmation; we escalate the clean forensic evidence to `6.3 Astra Pro` (Tier-W) for surgical, theorem-preserving `v7.1` redesign.

---

## 3. Complete 9-Cell Phase-1 Identification Results (`seeds 100..104`, Pooled with Frozen Baselines)

Operational pooled reference points (`v7_ident_with_frozen_ops_refs.json`, `360` v7 + `270` frozen baseline runs = `630` total):
- `ED-Staff-24`: `hv_ref = [1.55, 1.50]`, `pooled_ref_hv = 0.705527` (`n_points = 17, n_runs = 140`)
- `Microgrid-BESS-24`: `hv_ref = [1.30, 1.15]`, `pooled_ref_hv = 0.027358` (`n_points = 2, n_runs = 140`)

### 3.1 Operational Benchmarks (`ED-Staff-24` & `Microgrid-BESS-24`)

| Cell | Method | HV | CVR | $u_\beta$ | $u_{\beta,\text{cert}}$ | FB | `n_seq_rep` | $\bar{\lambda}_{\text{final}}$ | LP gap | Wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ED-Staff-24 B=300** | `FH-HetKG` (Path A, `2h`) | 0.2492 | 0.300 | 0.0048 | 0.0828 | 2/5 | **132.8** | 0.86 | 0.0001 | 35.2 |
| | `FH-HetKG-TwoSite` (Path B) | 0.1467 | 0.680 | -0.1903 | 0.0595 | 2/5 | 106.2 | 1.00 | 0.0000 | 33.5 |
| | **`FH-HetKG-SingleH` (`H=h`)** | **0.3064** | **0.300** | -0.0034 | 0.0678 | 2/5 | 103.0 | 0.95 | 0.0001 | 40.1 |
| | `FH-HetKG-Commit` | 0.2881 | 0.510 | 0.0014 | 0.0768 | 2/5 | 193.8 | 0.98 | 0.0000 | 33.8 |
| | `FH-HetKG-Farthest` | 0.2406 | 0.400 | 0.0011 | 0.0660 | 3/5 | 148.4 | 0.74 | 0.0001 | 49.8 |
| | `FH-HetKG-OptAnchor` | 0.2096 | 0.400 | 0.0246 | 0.0884 | 1/5 | 118.8 | 0.96 | 0.0001 | 37.4 |
| | `FH-HetKG-Hom` | 0.2907 | 0.367 | 0.0083 | 0.0083 | 0/5 | 126.4 | 0.85 | 0.0001 | 43.7 |
| | `FH-HetKG-Gauss` | 0.2264 | 0.320 | 0.0119 | 0.0724 | 2/5 | 126.8 | 0.00 | 0.0001 | 27.3 |
| | *Frozen `SHetKG`* | **0.5279** | 0.378 | **0.2089** | — | — | **15.8** | — | — | 156.9 |
| | *Frozen `SAASBO-cMOO`* | 0.4159 | 0.080 | 0.1646 | — | — | — | — | — | 1279.9 |
| | *Ref `[v6] FH-HetKG-OptAnchor`* | 0.4863 | 0.156 | 0.2022 | 0.1206 | 2/5 | 95.2 | — | — | 34.1 |
| **ED-Staff-24 B=800** | `FH-HetKG` (Path A, `2h`) | 0.4538 | 0.057 | 0.1914 | 0.1914 | 0/5 | **375.8** | 0.86 | 0.0000 | 154.0 |
| | `FH-HetKG-TwoSite` (Path B) | 0.3011 | 0.400 | 0.1256 | 0.1256 | 0/5 | 403.0 | 1.00 | 0.0000 | 88.2 |
| | `FH-HetKG-SingleH` (`H=h`) | 0.4712 | 0.150 | 0.1734 | 0.1734 | 0/5 | 301.4 | 0.98 | 0.0000 | 157.0 |
| | `FH-HetKG-Commit` | **0.5390** | 0.131 | **0.2269** | **0.2269** | 0/5 | 535.6 | 0.95 | 0.0000 | 94.4 |
| | `FH-HetKG-Farthest` | 0.5031 | 0.097 | 0.2063 | 0.2063 | 0/5 | 434.2 | 0.56 | 0.0001 | 190.0 |
| | `FH-HetKG-OptAnchor` | 0.5228 | **0.000** | 0.2249 | 0.2249 | 0/5 | 382.2 | 0.91 | 0.0001 | 152.0 |
| | `FH-HetKG-Hom` | 0.5147 | 0.100 | 0.2154 | 0.2154 | 0/5 | 370.8 | 0.88 | 0.0000 | 175.3 |
| | `FH-HetKG-Gauss` | 0.3541 | 0.238 | 0.1199 | 0.1199 | 0/5 | 365.0 | 0.00 | 0.0000 | 89.4 |
| | *Frozen `SHetKG` / `BoTorch`* | 0.6155 / 0.6176 | 0.151 / 0.544 | 0.2557 / 0.2583 | — | — | **34.2** / — | — | — | 801 / 1149 |
| | *Ref `[v6] FH-HetKG-OptAnchor`* | 0.5553 | 0.071 | 0.2374 | 0.2374 | 0/5 | 128.4 | — | — | 118.5 |
| **Microgrid-BESS-24 B=300** | `FH-HetKG` (Path A, `2h`) | 0.0057 | 0.600 | -0.0176 | 0.0038 | 3/5 | 114.4 | 0.76 | 0.0000 | 39.2 |
| | `FH-HetKG-TwoSite` (Path B) | 0.0067 | 0.400 | 0.0017 | 0.0002 | 3/5 | 82.8 | 0.62 | 0.0000 | 49.0 |
| | **`FH-HetKG-SingleH` (`H=h`)** | **0.0183** | **0.000** | **0.0122** | **0.0110** | **1/5** | 109.8 | 0.87 | 0.0000 | 38.1 |
| | `FH-HetKG-Commit` | 0.0060 | 0.600 | -0.0087 | 0.0040 | 2/5 | 164.4 | 0.55 | 0.0000 | 50.1 |
| | `FH-HetKG-OptAnchor` | 0.0088 | 0.200 | 0.0000 | 0.0027 | 3/5 | 127.6 | 0.76 | 0.0000 | 34.4 |
| | `FH-HetKG-Hom` / `Gauss` | 0.0056 / 0.0027 | 0.600 / 0.840 | -0.0097 / -0.0103 | 0.0021 / 0.0005 | 4/5 / 3/5 | 110 / 108 | 0.71 / 0.00 | 0.0000 | 33 / 26 |
| | *Frozen `SHetKG` / Best Ext (`MORBO`)* | 0.0057 / 0.0046 | 0.440 / 0.540 | -0.0008 / 0.0021 | — | — | 20.6 / — | — | — | 168 / 130 |
| **Microgrid-BESS-24 B=800** | `FH-HetKG` (Path A, `2h`) | 0.0085 | 0.418 | -0.0009 | 0.0057 | 2/5 | 447.4 | 0.93 | 0.0000 | 131.5 |
| | `FH-HetKG-TwoSite` (Path B) | 0.0046 | 0.600 | -0.0119 | -0.0010 | 2/5 | 368.6 | 0.92 | 0.0000 | 181.0 |
| | **`FH-HetKG-SingleH` (`H=h`)** | **0.0178** | **0.100** | **0.0108** | **0.0108** | **0/5** | 454.0 | 0.99 | 0.0000 | 130.2 |
| | `FH-HetKG-Commit` | 0.0069 | 0.300 | 0.0020 | 0.0020 | 0/5 | 537.8 | 0.86 | 0.0000 | 134.3 |
| | `FH-HetKG-OptAnchor` | 0.0118 | 0.171 | 0.0078 | 0.0057 | 1/5 | 472.2 | 0.84 | 0.0000 | 130.4 |
| | `FH-HetKG-Hom` / `Gauss` | 0.0109 / 0.0070 | 0.280 / 0.400 | -0.0020 / 0.0017 | 0.0053 / 0.0040 | 2/5 / 2/5 | 461 / 451 | 0.86 / 0.00 | 0.0000 | 104 / 70 |
| | *Frozen `SHetKG` / `BoTorch`* | 0.0171 / 0.0099 | 0.040 / 0.410 | 0.0114 / 0.0050 | — | — | 55.2 / — | — | — | 683 / 1347 |

### 3.2 Synthetic Benchmarks (`Het-RZDT2`, `HD-Spectral-30`, `HD-Skewed-20`, `Homo-Null-20`)

| Cell | Method | HV | CVR | $u_\beta$ | `n_seq_rep` | `logvar3_rmse` | $\bar{\lambda}_{\text{final}}$ | Wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **Het-RZDT2 B=300** | `FH-HetKG` (Path A, `2h`) | 0.6449 | 0.000 | 0.3491 | **239.0** | 0.486 | **0.91** | 14.5 |
| | `FH-HetKG-TwoSite` (Path B) | 0.7260 | 0.000 | 0.3930 | 232.8 | 0.492 | 0.53 | 12.7 |
| | `FH-HetKG-SingleH` (`H=h`) | 0.6210 | 0.000 | 0.3362 | 237.4 | 0.503 | 0.52 | 19.0 |
| | `FH-HetKG-Commit` | 0.6474 | 0.000 | 0.3505 | 235.8 | 0.402 | 0.60 | 8.7 |
| | `FH-HetKG-Hom` / `Gauss` | **0.8889** / 0.6476 | 0.128 / 0.000 | 0.4785 / 0.3506 | 235.6 / 237.8 | 1.383 / 0.460 | 0.54 / 0.00 | 15.4 / 9.6 |
| | *Frozen `SHetKG` / `SAASBO`* | 0.8313 / 0.9306 | 0.007 / 0.147 | 0.4481 / 0.5005 | 142.0 / — | 0.572 / 1.244 | — | 121 / 841 |
| | *Ref `[v6] FH-HetKG-OptAnchor`* | **0.9085** | **0.000** | **0.4918** | **175.8** | 0.445 | — | 10.6 |
| **Het-RZDT2 B=800** | `FH-HetKG` (Path A, `2h`) | 0.7369 | 0.015 | 0.3983 | **717.8** | 0.471 | **0.80** | 50.7 |
| | `FH-HetKG-TwoSite` (Path B) | 0.9046 | 0.024 | 0.4885 | 707.6 | 0.442 | 0.47 | 56.0 |
| | `FH-HetKG-SingleH` (`H=h`) | 0.6979 | 0.068 | 0.3769 | 712.8 | 0.426 | 0.50 | 67.2 |
| | **`FH-HetKG-Commit`** | **0.9913** | **0.000** | **0.5366** | 711.8 | **0.375** | 0.68 | 22.2 |
| | `FH-HetKG-Hom` / `Gauss` | 0.9092 / 0.8234 | 0.173 / 0.066 | 0.4893 / 0.4444 | 717.8 / 711.8 | 1.400 / 0.402 | 0.40 / 0.00 | 54.1 / 28.5 |
| | *Frozen `SHetKG` / `SAASBO`* | 0.9125 / 0.9245 | 0.008 / 0.107 | 0.4931 / 0.4980 | 354.8 / — | 0.622 / 1.268 | — | 657 / 2411 |
| **HD-Spectral-30 B=500** | `FH-HetKG` (Path A, `2h`) | 0.9372 | 0.000 | 0.5080 | **156.2** | 0.395 | **0.83** | 114.4 |
| | `FH-HetKG-TwoSite` (Path B) | 0.9511 | 0.005 | 0.5124 | 136.8 | 0.343 | 0.59 | 98.7 |
| | `FH-HetKG-SingleH` (`H=h`) | 0.9426 | 0.005 | 0.5098 | 154.4 | 0.289 | 0.60 | 133.6 |
| | `FH-HetKG-Commit` | 0.9549 | 0.019 | 0.5175 | 131.0 | 0.389 | 0.58 | 167.9 |
| | `FH-HetKG-Farthest` | 0.9457 | 0.010 | 0.5069 | 152.2 | **0.143** | 0.83 | 120.5 |
| | `FH-HetKG-Hom` / `Gauss` | 0.9167 / 0.9461 | 0.006 / 0.000 | 0.4969 / 0.5129 | 259.2 / 151.2 | 1.780 / 0.362 | 0.93 / 0.00 | 116 / 102 |
| | *Frozen `SHetKG` / `BoTorch`* | 0.9579 / 0.9196 | 0.009 / 0.029 | 0.5168 / 0.4979 | **38.4** / — | 0.333 / 1.313 | — | 636 / 570 |
| | *Ref `[v6] FH-HetKG`* | 0.9414 | 0.005 | 0.5038 | **50.6** | 0.271 | — | 86.2 |
| **HD-Skewed-20 B=500** | `FH-HetKG` (Path A, `2h`) | 0.9198 | 0.017 | 0.5178 | **266.4** | 0.967 | 0.90 | 80.3 |
| | `FH-HetKG-TwoSite` (Path B) | 0.9478 | 0.028 | 0.5451 | 219.6 | 1.397 | 0.55 | 88.5 |
| | `FH-HetKG-SingleH` (`H=h`) | 0.9510 | 0.027 | 0.5413 | 241.8 | **0.731** | 0.78 | 140.8 |
| | `FH-HetKG-Farthest` | **0.9614** | **0.000** | **0.5685** | 256.2 | 0.915 | 0.94 | 83.0 |
| | `FH-HetKG-Hom` / `Gauss` | 0.8573 / **0.9682** | 0.033 / 0.071 | 0.4924 / 0.5585 | 305.8 / 230.2 | 1.552 / 0.926 | 0.75 / 0.00 | 92 / 66 |
| | *Frozen `SHetKG` / `BoTorch`* | 0.9602 / 0.9295 | 0.060 / 0.059 | 0.5666 / 0.5496 | **33.4** / — | 1.090 / 1.527 | — | 404 / 466 |
| | *Ref `[v6] FH-HetKG`* | **0.9682** | 0.019 | 0.5609 | **80.8** | 0.807 | — | 79.4 |
| **Homo-Null-20 B=500** | `FH-HetKG` (Path A, `2h`) | 0.9345 | 0.009 | 0.5118 | **304.8** | 0.080 | **0.60** | 66.6 |
| | `FH-HetKG-TwoSite` (Path B) | **0.9609** | **0.000** | **0.5311** | 286.8 | 0.090 | 0.33 | 60.1 |
| | `FH-HetKG-SingleH` (`H=h`) | 0.9455 | 0.035 | 0.5104 | 297.4 | 0.105 | 0.41 | 63.3 |
| | `FH-HetKG-Commit` | 0.9538 | 0.013 | 0.5244 | 278.0 | 0.095 | 0.40 | 62.6 |
| | `FH-HetKG-Hom` / `Gauss` | 0.9361 / **0.9556** | 0.015 / 0.017 | 0.5040 / 0.5217 | 311.4 / 280.6 | 0.063 / 0.170 | 0.44 / 0.00 | 68 / 54 |
| | *Frozen `SHetKG` / `BoTorch`* | 0.9504 / 0.9486 | 0.030 / 0.036 | 0.5093 / 0.5241 | **63.6** / — | 0.070 / 0.066 | — | 461 / 355 |
| | *Ref `[v6] FH-HetKG`* | 0.9521 | **0.000** | 0.5262 | **70.8** | 0.064 | — | 56.5 |

---

## 4. Five Mathematically-Verified Forensic Root Causes (Zero Speculation — Exact Code Lines & Traces)

### Root Cause 1 (CRITICAL — `allocation_v7.py:720-724`): `use_obj` Collapse Disables Objective Learning on BOTH Deterministic-Objective Problems AND All `< 50%` Improvement Candidates, Driving a `4x–16x` Replication Explosion!
Direct local inspection at `t0` and step-by-step trace comparisons against `v6` expose two fatal defects in `build_tables` (`s_hetmoo_2026/s_hetmoo_v7/allocation_v7.py:720-738`):
1. **Noiseless-objective blackout (`line 720`)**:
   ```python
   uncertain = ((noise > 0.) & (v > 0.)).all(1)
   ```
   On `ED-Staff-24`, `f_1` (staffing cost) is noiseless (`det_obj_active = [True, False]`), so `noise[:, 0] == 0.` for **100% of candidate sites**! Consequently `uncertain` is `False` for every site, setting `use_obj = False` (`part_kinds = {'constraint': 22, 'entry': 1}` at `t0 = 36`) and freezing `means[~use_obj] = f[~use_obj, None]` (line 738). **Zero objective value-of-information is ever modeled for EITHER `f_1` (unknown at every unvisited site, `v[:, 0] > 0`!) OR `f_2` (stochastic, `noise[:, 1] > 0`!) on `ED-Staff-24`!** Any unvisited site with prior mean dominated by the front gets `L = 0` identically across all 495 states. Result: `ED-Staff-24 B=300` collapsed to `HV = 0.2492` (`TwoSite: 0.1467`) vs `v6 OptAnchor = 0.4863` / `SHetKG = 0.5279`.
2. **Median-zero blackout (`line 724`) & 9-atom coarse discretization**:
   ```python
   use_obj &= (split > 0.) & np.isfinite(high).any(1) & np.isfinite(low).any(1)
   ```
   `split` is the **50th percentile (median)** of `_reading_improvement`. Whenever a candidate has `P(improve > 0) <= 0.50` — true for virtually ALL frontier-expanding exploratory sites once a front exists, and for **`23/23` sites at `Het-RZDT2 t0 = 30`** — `split == 0.0`, forcing `use_obj = False` and falling into `_refine` (`kind = "entry"`).
   - **Controlled local proof on `Homo-Null-20 B=180 s=100` (Gaussian `lam=0`!)**:
     - `v6`: `uniq = 170`, **`nrep = 4`**, `deliv = {1: 136, 2: 1, 3: 1}` (every step `81..120` picks `b = 1` across 8 distinct open jobs!).
     - `v7-gauss` (`lam = 0`): `uniq = 109`, **`nrep = 65` (16x higher!)**, `deliv = {1: 64, 2: 7, 3: 4, 4: 2, 5: 1, 6: 1, 8: 4}` (e.g., `step 86 open sid=65 deliv=8`, `step 113 open sid=79 statB=5 deliv=4`).
     - `v7-commit`: `uniq = 122`, **`nrep = 52` (13x higher!)** — proving the over-replication is baked directly into `tables.G` from the `K = 4` discretization + `use_obj` blackout, NOT merely from stopping!
   - **Direct trace proof on `Het-RZDT2 B=300`**:
     - At `t0 = 30` (`pi0 = 0.895..0.927`, `nadm = 0`), **all `23/23` menu sites** had `part_kinds = 'entry'` and **`G[1..8]/b = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]`** because the 3-stratum objective atoms had `area = 0`!
     - Across `B = 300`, `FH-HetKG` spent **`219.6/258` sequential calls replicating** (`open = 19.0 ep`, `rep = 62.0 ep`, **`max_site_calls = 105.0`**; at `B = 800`, **`679.4/747` replicating, `max_site_calls = 214.0`**). In `s=101`, `site 38` (`x = [80, 0, 1, 0, 0]`) was hammered **141 times across 51 episodes** with `Q = 9.9e-7 -> 4.2e-7`, while `x_1 = 2, 3, 4` were **never sampled once (`0, 0, 0`)** because unvisited sites in the high-variance region $x_1 \in [2, 60]$ got `G = 0.0` under coarse 4-bin entry refinement! (This also explains why `FH-HetKG-Hom` jumped `+0.244` to `0.8889`: underestimating $\sigma_3(x_1)$ at small $x_1$ let `Hom` keep positive $G$ there and actually explore!)

### Root Cause 2 (CRITICAL — `allocation_v7.py` `H = 2h = 16`): Flat Outside-Option Trap (`SingleH` Beat `two_job` on 7/9 Cells & Crushed `Microgrid` 3.2x `SHetKG`!)
When `H = 2h = 16` (`two_job`) and 2 outside jobs require `b = 8` calls to turn positive (or in the rare/empty-front log-space regime via `logaddexp`), $F_{-j}(16 - t)$ is **flat** across $t = 1..8$:
- In linear space: if $G_2(8) > 0$ and $G_k(1..7) = 0$, then $F_{-j}(15) = F_{-j}(14) = \dots = F_{-j}(8) = G_2(8)$, so the marginal opportunity cost of draws $t = 2..8$ is identically **$0$**!
- In log space (`_prices(..., logs=True)`): `log_outside[15] = logaddexp(log G_2(8), log G_3(7)) ≈ log G_2(8) = log_outside[8]`, so continuing is nearly free even after explicit violations!
- **Direct trace proof (`Microgrid-BESS-24 B=300 s=101`)**:
  - `FH-HetKG` (`H = 16`, `HV = 0.000, CVR = 1.000, FB = True`): `step 38 open sid=31 deliv=7 bins=[1,1,1,1,1,1,1]`; **`step 159 open sid=110 deliv=6 bins=[1,0,1,0,1,1] Q=6.8e-53`** — kept calling an infeasible site for 6 draws despite **two `bin=0` violations**!
  - `FH-HetKG-SingleH` (`H = 8`, `HV = 0.0243, CVR = 0.000, FB = False`): `steps 37..45 deliv = 1, 1, 1, 2, 1, 1, 1, 1` — abandoned bad openings immediately!
- **Empirical scoreboard (`SingleH` vs `FH-HetKG` `two_job`)**: `SingleH` beat `FH-HetKG` on **7 out of 9 cells** (`ED B=300: 0.3064 vs 0.2492`, `ED B=800: 0.4712 vs 0.4538`, **`Microgrid B=300: 0.0183 / CVR=0.000 vs 0.0057 / CVR=0.600` [3.2x `SHetKG`!]**, **`Microgrid B=800: 0.0178 / CVR=0.100 / FB=0/5 vs 0.0085 / FB=2/5` [beats `SHetKG`!]**, `HD-Spectral: 0.9426 vs 0.9372`, `HD-Skewed: 0.9510 vs 0.9198`, `Homo-Null: 0.9455 vs 0.9345`), cutting `open_extra` wasted replications by `40%–50%` across operational cases (`263 -> 162` on `ED B=800`, `299 -> 157` on `Microgrid B=800`).

### Root Cause 3 (HIGH — `surrogate_v7.py:1621,1711-1718`): Unregularized `lambda_t = clip(num / den, 0, 1)` Explodes to `0.60–1.00` on 100% Gaussian Constraints
In `ResponseGP.prequential_score_step`:
```python
delta = forecasts[j] - normal
self.num += float((w * delta) @ ((obs <= t) - normal))
self.den += float((w * delta) @ delta)
```
and `_choose_lambda()` returns `clip(self.num / self.den, 0., 1.)` with **zero prior ridge / variance floor** (`den <= 1e-12` only).
- On truly Gaussian constraints, `delta ≈ 0` so `den` is tiny (`~1e-5`), giving `num / den` huge finite-sample variance and clipping to `1.0` even when `D_tail <= 0`:
  - **`Homo-Null-20 B=500`**: `lam_final = [1.0, 0.0, 1.0, 0.51, 0.50]` (`D_tail = [0.01, -0.09, 0.22, -0.01, -0.03]`).
  - **`Het-RZDT2 B=300`**: `lam_final = [1.0, 0.95, 0.73, 1.0, 0.84]` (`D_tail = [0.06, -0.01, -0.02, 0.01, -0.04]`).
  - **`HD-Spectral-30 B=500`**: `lam_final = [0.16, 1.0, 1.0, 1.0, 1.0]`.
- Consequence: `FH-HetKG-Gauss` (`lam = 0`) beat `FH-HetKG` on **all 4 Gaussian/moderate cells** (`Homo-Null-20: 0.9556 vs 0.9345`, `Het-RZDT2 B=800: 0.8234 vs 0.7369`, `HD-Spectral-30: 0.9461 vs 0.9372`, `HD-Skewed-20: 0.9682 vs 0.9198`), whereas the tilt is clearly indispensable on heavy-tailed operational problems (`ED-Staff-24 B=800: 0.4538/CVR 0.057` vs `Gauss 0.3541/CVR 0.238`; `Microgrid B=300/800`: `FH-HetKG` beats `Gauss` on both HV and CVR).

### Root Cause 4 (HIGH — `surrogate_v7.py:341-370`): `fit_kernel` `ard` Non-Convergence Drops Linear/ARD Objectives Back to Pure Isotropic Matérn (`35%–54%` Degraded Rebuilds)
Per-phase failure forensics on `FH-HetKG`:
- **`ED-Staff-24 B=800`**: `m[0]` (`det=True`, linear staffing cost!) failed `ard` `pg <= 1e-3` on **`57/109` rebuilds (54.1%, `max_pg = 4.72`)** + `matern` `12/109`; `m[1]` failed `ard` on **`37/109` (34.9%, `max_pg = 3.76`)**. Meanwhile the pure `linear` submodel returned objective `2.2e10` when `n > d` with tiny residuals! On `ED B=300 s=102` (`HV=0.000, FB=True`), `m[0]` ended on `matern (w=0.0, deg=True)`, whereas on `SingleH s=104` (`HV=0.4766, CVR=0.000`), `m[0]` converged cleanly to `ard (w=0.950, deg=False)`.
- **`Het-RZDT2 B=800`**: `m[0]` (pure linear $x_1/100$ + noise!) failed `ard` on **`27/95` rebuilds (28.4%, `max_pg = 0.049`)**, falling back to `matern (w=0.0)` `52/95` times!
- **`HD-Skewed-20 B=500`**: `m[1]` failed `ard` on **`23/74` rebuilds (31.1%, `max_pg = 0.083`)**.
- **Contrast**: `m[2]` (`ConstraintModel`) had **`0` failed phases** across `ED-Staff-24 B=800`, `Het-RZDT2 B=800`, and `Microgrid-BESS-24 B=800` — confirming the variance/tilt Laplace solver is healthy and the numerical bottleneck is specifically in `fit_kernel`'s coupled `(w, log_signal, ARD)` L-BFGS-B optimization (`maxiter = 55`).

### Root Cause 5 (ARCHITECTURAL SELECTION): Path B (`TwoSite`) Eliminated; Path A Stopping Needs RC-1..RC-4 Fixed (and `Commit` vs Stopping Comparison Re-Examined)
- **Path B (`FH-HetKG-TwoSite`)** failed cleanly on operational benchmarks (`ED-Staff-24 B=300: 0.1467 / CVR=0.680`; `ED B=800: 0.3011 / CVR=0.400`; `Microgrid B=800: 0.0046 / CVR=0.600`), burning `+417` extra open replications on `ED B=800` and forcing 2-site contingent blocks (`deliv = 9, 16`). We recommend pruning Path B from flagship contention.
- **Important nuance on `FH-HetKG-Commit`**: On `Het-RZDT2 B=800`, `Commit` hit **`HV = 0.9913, CVR = 0.000, u_b = 0.5366`** (and `0.5390` on `ED-Staff-24 B=800`), beating `FH-HetKG (0.7369 / 0.4538)` despite ALSO suffering RC-1/RC-3/RC-4! Why? On `Het-RZDT2 B=800`, `Commit` forced full block commitments that occasionally pushed sites at small $x_1$ across $\pi \ge 0.75$ (`sampled[:6]` covered `x_1 = 0..5` on 4/5 seeds vs 2/5 for `FH-HetKG`), whereas `FH-HetKG` repeatedly ran 1-call/3-call episodes on boundary `site 38` (`141` calls!) because RC-1 zeroed out unvisited sites at small $x_1$! Once RC-1 + RC-2 + RC-3 + RC-4 are fixed, Path A adaptive stopping (`H = h` or horizon-consistent opportunity pricing) must strictly beat BOTH `Commit` AND `SHetKG` across operational AND synthetic cells.
- **Bundled P1 Polish**: Include `P1-E` (reciprocal analytical-$a$ branch in `_tilted_admission` when `s_mu < 0.05 * s_a` and `0 < lam < 1`) and `P1-D2` (`n_unique_designs >= max(n_init_unique, n_distinct_episode_coords)` in `runner_v7.py`) cleanly in `v7.1`.

---

## 5. Specific Questions for `6.3 Astra Pro` (Constructive `v7.1` Architecture Review)
Please review the Phase-1 evidence and code on pushed `HEAD` (`a93ea9c`) and propose **≥ 2 concrete, theorem-preserving `v7.1` architectural paths** (with exact mathematical formulas, finite-horizon DP/LP certificate preservation, and runtime budget `< 100 s` at `B = 800`) addressing all four root causes jointly:

1. **Fixing RC-1 (`use_obj` & finite-experiment objective/constraint resolution) WITHOUT losing exactness or inflating runtime**:
   - First, how should `use_obj` and `_objective_atoms` / `_objective_split` handle **mixed deterministic/stochastic objectives** (`ED-Staff-24`: `noise[:, 0] == 0, v[:, 0] > 0`, `noise[:, 1] > 0, v[:, 1] > 0`) so unvisited sites resolve `f_1` on draw 1 and learn `f_2` across draws `1..h`?
   - Second, why did `K = 4` binning + `split = median > 0` + 3-stratum `_objective_atoms` cause a `16x` over-replication jump on `Homo-Null-20` (`nrep: 4 -> 65`) and `G[1..8] = 0` on `Het-RZDT2`? Compare **≥ 2 exact finite-experiment fixes**, e.g.:
     - **Option 1A (Exact Conditional-Positive / Multi-Stratum `K`-Outcome Experiment)**: Keep a small exact recombining count grid (e.g., `K = 4` or `K = 5` with finer objective atoms `>= 5×5` AND conditional-on-positive-improvement or quantile-tail objective bin when `P(improve > 0) < 0.5`, plus exact 1-draw deterministic coordinate conditioning on `t >= 1` when `noise_k == 0`) — does a `K = 4` or `K = 5` discrete experiment recover `b* = 1` on `Homo-Null-20` and positive `G` on `Het-RZDT2` without losing continuous Fisher information?
     - **Option 1B (Exact Hybrid Semi-Continuous / Sufficient-Statistic Finite Experiment — Exact Conditional Gaussian Objective Expectation Given Constraint Count State)**: Notice that conditional on the constraint count state $n_c = (n_0, n_1, \dots, n_{K_c - 1})$ (say $K_c = 3$ or $K_c = 4$ constraint-only bins: `exceed`, `marginal_safe`, `mid_safe`, `deep_safe`, which has $S \le 165$ or $495$ states!), **the objectives $(y_1, y_2)$ are independent of the constraint $y_3$ given $x$ and Gaussian!** So the exact expected hypervolume improvement after $t$ objective draws, $\mathbb{E}[\Delta\mathrm{HV}(f^{(t)})] = \mathrm{Area}(f, s_d(t))$ (ALREADY computed analytically in `_area`!), is an **EXACT closed-form function of $t = \sum n_k$ alone** — needing **ZERO objective binning, ZERO `use_obj` blackout, ZERO `split == 0` cliff, exact handling of `noise_k == 0` on draw 1, AND full `K_c = 4` constraint resolution**!!
     - **WAIT — CRITICAL CHECK ON OPTION 1B**: Does Option 1B (exact Bellman stopping over constraint count state $n_c$ with exact closed-form conditional objective expectation $\bar{A}_j(t) = \mathbb{E}[\Delta\mathrm{HV}(f_j^{(t)})]$ at each stopping time $t = |n_c|$, vs observing objective draws inside stopping) preserve BOTH Theorem 1 (exact Bellman optimality over the frozen constraint-observation stopping filtration $\mathcal{F}_t^c$, where stopping reacts to $y_3$ observations while averaging out the independent objective draws over the $t$ draws taken — wait: check convexity/Jensen & monotonicity if stopping reacts only to $y_3$ vs joint $(y_1, y_2, y_3)$! Specifically: if a site is stopped at $t$, we actually observed $t$ draws of $(y_1, y_2)$ too, so the realized terminal objective improvement depends on the $t$ draws, and by independence $\mathbb{E}[\Delta\mathrm{HV}(f_j^{(t)}) \cdot (\pi_j(n_c) - (1-\beta))_+/\beta \mid \mathcal{F}_t^c] = \bar{A}_j(t) \cdot (\pi_j(n_c) - (1-\beta))_+/\beta$ **EXACTLY WITH ZERO APPROXIMATION ERROR**!! Wait — verify whether $\bar{A}_j(t)$ is exact for paid incumbents when deleting self, and whether stopping purely on the constraint filtration $\mathcal{F}_t^c$ or on a joint $(y_3, y_{1:2})$ filtration is strictly better empirically on `ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2`, and `Homo-Null-20`!).
2. **Fixing RC-2 (`H = 2h` Flat Outside-Option Trap)**:
   - Should `v7.1` adopt **`H = h = 8` (`SingleH`)** as the clean theorem-preserving flagship (where $F_{-j}(h - t)$ is strictly steep for all $t = 1..h$, and which ALREADY beat `two_job` on 7/9 cells and crushed `Microgrid-BESS-24` 3.2x `SHetKG`), OR use a strictly increasing per-call shadow price / relaxed LP continuation curve $\tilde{F}_{-j}(H - t)$ (or both compared in Phase-1 v7.1)? Also check `log_outside` under `logs=True`: should `H = h` eliminate the `logaddexp` flat plateau completely?
3. **Fixing RC-3 (Shrinkage $\lambda_t$ False-Positive Explosion on Gaussian Problems)**:
   - Propose an exact, hyperparameter-free proper-score shrinkage rule (e.g., positive-evidence / empirical-Bayes ridge shrinkage $\lambda_t = \text{clip}((\text{num} - c)/\text{den})$ or $\text{clip}(\text{num} / (\text{den} + \hat{v}_{\text{num}}), 0, 1)$ using the exact online prequential variance of the score increments $\sum_s [(w \delta_s)^\top ((1_{y_s \le t} - F_{0,s}) - \hat{\lambda}\delta_s)]^2$, or `D_tail > 0` consistency) that keeps $\lambda_t \approx 0$ on `Homo-Null-20` & `Het-RZDT2` while activating $\lambda_t \to 0.8..1.0$ on heavy-tailed `ED-Staff-24` & `Microgrid-BESS-24`!
4. **Fixing RC-4 (`fit_kernel` `ard` Degradation on `ED-Staff-24` & `Het-RZDT2`)**:
   - Why did `ard` fail `pg <= 1e-3` on 54% of `ED-Staff-24 m[0]` rebuilds and 28% of `Het-RZDT2 m[0]` rebuilds, and why did `linear` hit `2.2e10` on `det=True`? Propose a clean parameterization (e.g., logit $w$, larger budget / analytic scaling, or profiled/projected $A$ and clean noiseless linear residual tolerance) that eliminates degraded fits without slowing down `B=800`!
5. **Stopping Over-Hammering of Boundary Incumbents on `Het-RZDT2` (`max_site_calls = 105..238`)**:
   - Once RC-1 (`Option 1B` exact continuous $\bar{A}_j(t)$!) gives unvisited sites in $x_1 \in [2, 60]$ their true positive continuous objective & feasibility improvement instead of `G = 0.0`, does `Het-RZDT2` site-hammering disappear automatically, or is there an additional exact issue in how `existing` incumbents vs `open` candidates are priced when `n_i` is already large?
