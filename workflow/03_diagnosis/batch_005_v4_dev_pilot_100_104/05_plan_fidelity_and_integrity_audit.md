# Round 5 Tier-W Milestone Dossier — `FH-HetKG` v4 Stage-2B Dev Pilot (`seeds 100..104`, 1,215/1,215 Complete Runs)

## 1. Provenance, Integrity & Complete-Receipt Verification
- **Repository & Branch**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` (`codex/shetmoo-stage3-20261124` / `main`)
- **Audited Code Build (`v4`)**: Commit `4b15295` / audit commit `fe6b258` (`v4_source_sha256 = 4952013fe14a3a3b7f147f8199fd8ff15dbfd28eced9800fcdfa59dff64a76ff`, 65/65 HPC files SHA-256 verified, **0 protected files modified** across `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `cluster/fh_hetkg_dev_20261227/`).
- **Pre-Pilot Code Audit**: Independent `read-only` Codex confirmation audit (`workflow/03_diagnosis/batch_003_fh_hetkg_route_a_v4/02_codex_audit_verify.md`): `Verdict: PASS`, `P0 Count: 0`, `51/51` pytest passed.
- **Dev Panel Completion (`MERGE_CERT_v4_dev.json`)**:
  - **`1,215 / 1,215` valid paired runs** (`complete: true`, 0 failures, 0 missing, 0 duplicates, 0 config/hash mismatches).
  - `705 / 705` new `v4` runs across `45 / 45` Slurm-lease shards (`slurm_node001..006`, wall-clock 7m24s total) + `510 / 510` frozen untouched baseline/parent comparator runs across `56 / 56` verified shards.
  - **Strict Seed Isolation**: Dev seeds `100..104` ONLY. Brand-new blind confirmation split `300..319` remains **100% untouched (0 runs)**.

---

## 2. Hard Go/No-Go Gate Scorecard (`V4_DEV_GATE_REPORT.md`)

| Gate | Requirement | v4 Result | Status |
| :--- | :--- | :--- | :---: |
| **G1 (Operational Dominance)** | Beat `SHetKG` & `FixedStage` in $U_\beta$, CVR, and $\ge$ HV on `ED-Staff-24` & `Microgrid-BESS-24` ($B=300,500,800$); beat all 5 external baselines at $B=800$ | Failed `13 / 22` comparisons (`ED` B=800 `0.421` vs `SHetKG 0.615`; `Microgrid` B=800 `0.0095 / CVR 0.517` vs `SHetKG 0.0171 / CVR 0.040`) | **FAIL** |
| **G2 (`Het-RZDT2` Multi-Island)** | $>92\%$ HV and beat `SAASBO`, `SHetKG`, `Hom` at $B=300,500,800$ | **`B=500: 99.04%`**, **`B=800: 99.01%`** (both PASS, beating all rivals!), but `B=300: 90.80%` (4/5 seeds hit `98.6%–99.3%`, 1/5 seed `s=102` got `58.3%` after 161 replications!) vs `Hom 94.77%`, `Ord 97.36%` | **FAIL** |
| **G3 (Ablations, Null & Gauss)** | `0` joint HV–$U_\beta$ ablation inversions; `Homo-Null-20` `<1%` HV gap & `CVR <= 1%`; beat `Gauss` on 8/8 skewed/ops cells | `25 / 73` joint inversions (especially `Hom` beating `FH-HetKG` on `ED` & `Microgrid`, and `Gauss` beating `FH-HetKG` on `HD-Skewed-20 B=500`: `98.3%` vs `94.4%`); `Homo-Null-20`: B=500 PASS (`0.05%` gap, `1.0%` CVR), B=300 `1.25%` gap, `0.0%` CVR | **FAIL** |
| **G4 (Speed)** | `B=800` mean `< 150 s` and `>= 4×` faster than `SHetKG` (`714.0 s`) | **`113.87 s` (`6.27×` speedup!)** across 15 matched `B=800` runs | **PASS** |
| **G5 (Integrity & Receipts)** | 100% receipts, zero cheating, zero blind-seed leakage | `1,215/1,215` certified complete; `300..319` strictly untouched | **PASS** |

---

## 3. Complete 17-Cell Headline Comparison (`HV / CVR / U_beta`, 5 Paired Dev Seeds `100..104`)

*(Full 15-method × 17-cell table with `nrep`, `pad`, `nel`, `Dv3`, `Dtl`, `logvar3_rmse`, and `wall_s` is attached in `full_17cell_table.md` and `V4_DEV_GATE_REPORT.md`.)*

| Cell | `FH-HetKG` (Route A) | `v4-Ord` (Route B1) | `v4-Risk01` | `SHetKG` (parent) | `BoTorch` | `SAASBO` | `v4-Hom` | `v4-Gauss` | `v4-FixedStage` | `v4-Unrep` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `ED-Staff-24 B=300` | 0.443 / 0.04 / 0.186 | 0.252 / 0.37 / 0.041 | 0.233 / 0.20 / -0.003 | 0.528 / 0.38 / 0.209 | 0.145 / 0.60 / 0.039 | 0.416 / 0.08 / 0.165 | **0.579 / 0.07 / 0.244** | 0.306 / 0.32 / 0.026 | 0.265 / 0.45 / -0.193 | 0.153 / 0.74 / -0.225 |
| `ED-Staff-24 B=500` | 0.422 / 0.13 / 0.171 | 0.315 / 0.34 / 0.028 | 0.316 / 0.20 / 0.042 | **0.576 / 0.17 / 0.231** | 0.427 / 0.46 / 0.160 | 0.568 / 0.17 / 0.229 | 0.514 / 0.27 / 0.197 | 0.367 / 0.30 / 0.151 | 0.494 / 0.19 / 0.190 | 0.277 / 0.20 / 0.003 |
| `ED-Staff-24 B=800` | 0.421 / 0.25 / 0.175 | 0.309 / 0.61 / 0.008 | 0.438 / 0.25 / 0.057 | **0.615 / 0.15 / 0.256** | 0.618 / 0.54 / 0.258 | 0.551 / 0.56 / 0.231 | 0.573 / 0.08 / 0.245 | 0.456 / 0.07 / 0.196 | 0.423 / 0.34 / 0.061 | 0.161 / 0.80 / -0.205 |
| `Microgrid B=300` | 0.0035 / 0.63 / 0.0023 | 0.0052 / 0.57 / 0.0019 | 0.0022 / 0.80 / -0.0016 | 0.0057 / 0.44 / -0.0008 | 0.0035 / 0.67 / -0.0024 | 0.0044 / 0.71 / -0.0003 | 0.0024 / 0.82 / -0.0070 | 0.0059 / 0.75 / -0.0070 | 0.0019 / 0.80 / 0.0006 | **0.0117 / 0.00 / 0.0078** |
| `Microgrid B=500` | 0.0041 / 0.60 / 0.0027 | 0.0099 / 0.40 / 0.0047 | 0.0026 / 0.80 / -0.0055 | **0.0131 / 0.15 / 0.0081** | 0.0066 / 0.73 / 0.0033 | 0.0050 / 0.74 / 0.0000 | **0.0134 / 0.20 / 0.0040** | 0.0000 / 1.00 / -0.0006 | 0.0055 / 0.60 / 0.0010 | 0.0066 / 0.50 / -0.0004 |
| `Microgrid B=800` | 0.0095 / 0.52 / 0.0045 | 0.0116 / 0.33 / 0.0033 | 0.0056 / 0.10 / 0.0038 | **0.0171 / 0.04 / 0.0114** | 0.0099 / 0.41 / 0.0050 | 0.0027 / 0.74 / -0.0074 | 0.0130 / 0.00 / 0.0087 | 0.0051 / 0.76 / -0.0010 | 0.0123 / 0.03 / 0.0082 | 0.0020 / 0.84 / -0.0004 |
| `Het-RZDT2 B=300` | 0.908 / 0.00 / 0.492 | **0.974 / 0.00 / 0.527** | 0.742 / 0.00 / 0.402 | 0.831 / 0.01 / 0.448 | 0.823 / 0.13 / 0.442 | 0.931 / 0.15 / 0.501 | 0.948 / 0.05 / 0.509 | 0.946 / 0.01 / 0.512 | 0.900 / 0.01 / 0.481 | 0.905 / 0.16 / 0.467 |
| `Het-RZDT2 B=500` | **0.990 / 0.05 / 0.534** | 0.991 / 0.03 / 0.536 | 0.823 / 0.00 / 0.445 | 0.912 / 0.01 / 0.493 | 0.830 / 0.12 / 0.447 | 0.925 / 0.09 / 0.493 | 0.960 / 0.06 / 0.515 | 0.995 / 0.02 / 0.538 | 0.989 / 0.00 / 0.536 | 0.991 / 0.14 / 0.519 |
| `Het-RZDT2 B=800` | **0.990 / 0.02 / 0.536** | 0.992 / 0.00 / 0.537 | 0.828 / 0.01 / 0.447 | 0.912 / 0.01 / 0.493 | 0.832 / 0.11 / 0.448 | 0.924 / 0.11 / 0.498 | 0.966 / 0.00 / 0.523 | 0.991 / 0.05 / 0.536 | 0.965 / 0.04 / 0.523 | 0.915 / 0.05 / 0.488 |
| `HD-Nonlin-20 B=300` | **0.977 / 0.03 / 0.608** | 0.966 / 0.07 / 0.601 | 0.964 / 0.01 / 0.601 | 0.977 / 0.01 / 0.609 | 0.949 / 0.02 / 0.591 | 0.925 / 0.10 / 0.571 | 0.938 / 0.02 / 0.571 | 0.970 / 0.00 / 0.604 | 0.983 / 0.00 / 0.613 | 0.977 / 0.01 / 0.598 |
| `HD-Nonlin-20 B=500` | 0.981 / 0.01 / 0.601 | 0.944 / 0.12 / 0.563 | **0.987 / 0.00 / 0.615** | 0.986 / 0.01 / 0.614 | 0.960 / 0.04 / 0.597 | 0.947 / 0.07 / 0.587 | 0.957 / 0.14 / 0.594 | 0.982 / 0.01 / 0.612 | 0.942 / 0.06 / 0.565 | 0.957 / 0.06 / 0.576 |
| `HD-Skewed-20 B=300` | **0.961 / 0.00 / 0.568** | 0.938 / 0.00 / 0.555 | 0.947 / 0.03 / 0.541 | 0.947 / 0.05 / 0.556 | 0.898 / 0.10 / 0.531 | 0.887 / 0.21 / 0.523 | 0.929 / 0.01 / 0.549 | 0.955 / 0.00 / 0.565 | 0.919 / 0.06 / 0.530 | 0.936 / 0.03 / 0.536 |
| `HD-Skewed-20 B=500` | 0.944 / 0.04 / 0.537 | 0.915 / 0.12 / 0.507 | 0.939 / 0.02 / 0.545 | 0.960 / 0.06 / 0.567 | 0.929 / 0.06 / 0.550 | 0.877 / 0.27 / 0.517 | 0.916 / 0.08 / 0.538 | **0.983 / 0.04 / 0.580** | 0.958 / 0.00 / 0.566 | 0.946 / 0.06 / 0.557 |
| `HD-Spectral-30 B=300` | **0.935 / 0.00 / 0.507** | 0.923 / 0.07 / 0.491 | 0.909 / 0.02 / 0.490 | 0.945 / 0.01 / 0.512 | 0.900 / 0.05 / 0.487 | 0.893 / 0.05 / 0.482 | 0.901 / 0.03 / 0.468 | 0.910 / 0.01 / 0.487 | 0.927 / 0.00 / 0.502 | 0.881 / 0.00 / 0.478 |
| `HD-Spectral-30 B=500` | 0.939 / 0.02 / 0.504 | 0.925 / 0.07 / 0.488 | 0.945 / 0.02 / 0.505 | **0.958 / 0.01 / 0.517** | 0.920 / 0.03 / 0.498 | 0.912 / 0.04 / 0.494 | 0.914 / 0.00 / 0.495 | 0.939 / 0.02 / 0.508 | 0.841 / 0.02 / 0.454 | 0.918 / 0.03 / 0.486 |
| `Homo-Null-20 B=300` | 0.938 / 0.00 / 0.518 | 0.937 / 0.02 / 0.516 | 0.924 / 0.01 / 0.504 | 0.943 / 0.07 / 0.501 | 0.935 / 0.08 / 0.516 | 0.932 / 0.10 / 0.511 | 0.950 / 0.00 / 0.525 | 0.957 / 0.02 / 0.526 | 0.939 / 0.00 / 0.519 | 0.938 / 0.00 / 0.519 |
| `Homo-Null-20 B=500` | 0.955 / 0.01 / 0.523 | 0.951 / 0.02 / 0.507 | 0.949 / 0.01 / 0.521 | 0.950 / 0.03 / 0.509 | 0.949 / 0.04 / 0.524 | 0.936 / 0.06 / 0.514 | 0.955 / 0.00 / 0.528 | 0.963 / 0.00 / 0.532 | 0.938 / 0.00 / 0.519 | 0.947 / 0.00 / 0.523 |

---

## 4. Forensic Root-Cause Autopsy (Exact Code Lines & Per-Seed Telemetry)

Direct inspection of the 1,215 completed JSONL records and `s_hetmoo_v4/` source exposed **5 interlocking, concrete failure mechanisms**:

### Failure #1 — Phantom-Block Opening Inflation (`block_allocation.py:186, 217-223`)
1. **Screening at $b = H$ (`block_allocation.py:186`)**: `opening_scores()` screens all 640 candidate proposals using `b = block_grid(H)[-1:]` — i.e., pretending **all $H \le 740$ remaining draws** will be spent on a single opening (`noise / 700 -> 0`!), completely erasing heteroscedastic noise distinctions when shortlisting the top-48 candidates!
2. **Unnormalized Total-Block Opening Objective (`block_allocation.py:217-223`)**: `block_decision()` picks `(i, b) = argmax (E_x(b) - (F_k(H) - F_k(H - b)))`. Whenever $H$ exceeds the saturating replication budget of existing sites (true for most of the run), $F_k(H) - F_k(H - b) \approx 0$ even for large $b$, so `net` is maximized at huge **phantom blocks** (`avg_b = 15..53` on ED/Skewed; `avg_b = 144` on Microgrid `FH-HetKG` and `344` on Microgrid `Gauss`!).
   - In receding-horizon execution, the algorithm takes **only 1 draw** at that high-variance "64-draw" candidate and abandons it on the next step for another phantom 64-draw candidate!
   - Telemetry on `ED-Staff-24 B=800`:
     - `s=100`: `open=738 (avg_b=26.3)`, **`rep=3`** -> `HV=0.4541`
     - `s=102`: `open=741`, **`rep=0`** (`nrep=6` init only!) -> `HV=0.6162, CVR=0.273`
     - `s=103`: `open=738`, **`rep=3`** -> `HV=0.4719`
     - `s=104`: `open=740`, **`rep=1`** -> `HV=0.5613`
     - Notice why `SHetKG` (which prices openings and replications by per-evaluation concave envelope $\max_{b \in \{1,2,4,8\}} M_b / b$) got `0.6155` on `ED-Staff-24 B=800` with `34.2` sequential reps!

### Failure #2 — Padded-Reference Replication Death Spiral (`optimizer_v4.py:296-325` + `block_allocation.py:217-230`)
When `no_eligible_in_box` triggers `pad = _reference(f, pi, scale, beta)`, `whole_block_plan` lets large-block replication `K_i(b)` (with `b = 64..H`) dominate openings on the single out-of-box point inside the giant padded box, burning **181–299 consecutive draws replicating an infeasible/out-of-box design**:
- `ED-Staff-24 B=800 s=101`: `open=560 (avg_b=52.5)`, **`rep=181 (avg_b=55.8)`**, `nel=4` -> **`HV=0.0000, CVR=1.000`** (whereas `SHetKG s=101` got `0.6747`, `v4-Gauss` got `0.6522`, `v4-Hom` got `0.5609`!).
- `Microgrid-BESS-24 B=800 s=101, 104`: **`rep=272` (`pad=713/800`, `nel=0`, `HV=0.0044`)** and **`rep=235` (`pad=714/800`, `nel=0`, `HV=0.0000`)**!
- `Microgrid-BESS-24 B=300`: `FH-HetKG` burned `95, 63, 113, 143` reps on `s=101..104` (`pad=223..240`, `HV=0.0035, CVR=0.633`), while **`FH-HetKG-Unrep` (`rep=0`) got `HV=0.01171, CVR=0.000` (5/5 feasible, `2.1× SHetKG`!)** on the exact same seeds!
- `Het-RZDT2 B=300 s=102`: `FH-HetKG` hit `0.986–0.993` on 4/5 seeds, but on `s=102` burned **`rep=155 (avg_b=35.1)`** (`HV=0.5831`, missed island 2; `v4-Hom` only replicated 18 times and hit `0.9399`).

### Failure #3 — Unbounded Variance Field, Hardcoded `ell = 0.4` Heuristic, and Unclipped Cumulative `D_var3` (`surrogate_v4.py:225-257, 585, 768`)
1. **Unbounded `eta` collapse & prequential shock**:
   - In `variance_fit()` (`surrogate_v4.py:225-257`), `tau` reaches `3.324` with `v in [-10, 10]` across 32 knots and **zero dynamic-range floor/cap** on `eta(x)` (unlike `SHetKG`'s `eta_bounds = (max(eta0 - 2.5, -7.5), min(eta0 + 2.5, 2.5))`).
   - On clamped `Microgrid-BESS-24` plateaus (3.10 MW inverter droop), `eta(x)` collapses toward near-zero variance -> a single non-clamped draw produces a massive negative Gaussian log-score (`Dv3 = -52,800` on `s=104`, `-2,582` on `s=103`, `-938` on `B=300 s=103`, `-507` on `s=101`), permanently shutting off the variance GP (`tau_eta3 = 0`) AND injecting extreme site precisions `p = exp(-eta)` that corrupt `Sites` (the mean GP)!
   - In `Ordinal._bin_fit()` (`surrogate_v4.py:585`), `L-BFGS-B` has **no bounds at all**, causing `prequential_D_var3` to overflow to **`-1.66e+189`** (`HD-Nonlin-20 B=500`), **`-2.1e+33`** (`Microgrid B=800`), and **`+2.1e+58`** (`HD-Spectral-30 B=500`)!
2. **Hardcoded `ell = 0.4` + 1-shot linear/quadratic `energy` weights (`surrogate_v4.py:242-247`)**:
   - `variance_fit()` never optimizes variance lengthscales or ARD relevance — it uses fixed `ell = 0.4` and a 1-shot score energy vector!
   - **Direct proof (`HD-Spectral-30 B=500`)**: `FH-HetKG` `logvar3_rmse = 0.960` (`0.797–1.354`) vs **`SHetKG` `logvar3_rmse = 0.333` (`0.237–0.413`) — 3× MORE ACCURATE in `SHetKG`!**
   - **Direct proof (`ED-Staff-24` & `Microgrid-BESS-24`)**: **`FH-HetKG-Hom` (constant variance!) CRUSHED `FH-HetKG`**: `ED B=300: 0.579 vs 0.443`; `ED B=500: 0.514 vs 0.422`; `ED B=800: 0.573 (CVR 0.08) vs 0.421 (CVR 0.25)`; `Microgrid B=500: 0.0134 vs 0.0041`; `Microgrid B=800: 0.0130 (CVR 0.00) vs 0.0095 (CVR 0.52)`!

### Failure #4 — `HD-Skewed-20 B=500` Tilt-vs-Gauss Regression (`0.944` vs `0.983`) & 24D Search Capacity
- On `HD-Skewed-20`: at `B=300`, `FH-HetKG` (`0.961, CVR=0.000, U=0.568`) beat `Gauss` (`0.955, CVR=0.000`) and `SHetKG` (`0.947, CVR=0.053`). Yet at `B=500`, `FH-HetKG` **regressed** to `0.944 (CVR=0.043, U=0.537, nel=190.2)` while `Gauss` jumped to **`0.983 (CVR=0.044, U=0.580, nel=275.4)`**!
- Local replay of `HD-Skewed-20 B=500 s=100` (`HV=0.892` vs `Gauss 0.950`): `D_var3=+44.03`, `D_tail=+2.47 (w=0.922)`, `a0_tilt=+0.525`, `kappa=-0.326 (r=0.850)`, `||u_delta||=0.932`, `eta_min_max=(-7.24, -2.85)`, `n_elig=141`. Suspects: (a) 1-shot uniterated Laplace site replacement `_location()` + `_polish_scale()` (`surrogate_v4.py:674-734`) and prior-point online `update()` (`surrogate_v4.py:855`) distorting mean GP / feasibility calibration under `tilt`, and/or (b) interaction with phantom `avg_b = 14.7–16.3` openings.
- On 24D `ED-Staff-24` and `Microgrid-BESS-24`, even `FH-HetKG-Hom` (`0.573` on ED B=800, `0.0130` on Microgrid B=800) still trails `SHetKG` (`0.615` / `0.0171`), likely due to the combination of `b = H` candidate screening AND single-axis line proposals (`n_candidates = 640`, only 1 axis moved at a time) vs `SHetKG`'s 1,600 multi-coordinate ARD sparse + oblique trust-region proposals (`optimizer_v2.py:515-565`).

### Failure #5 — Clear Resolution of `Risk01` and `Ord` Challengers
- **`FH-HetKG-Risk01` (Falsified — Prune)**: Hard 1% reporting cap excluded all designs on `2/5` (`ED B=300`) and `3/5` (`ED B=500`), collapsed `Het-RZDT2` (`82.8%` vs `99.0%`), hurt `ED B=300` (`0.233` vs `0.443`), and inflated `allocation_sec` 7× (`166.8 s` on `Het-RZDT2 B=800`). Pure Two-Cover $E[U_\beta(S)]$ is strictly cleaner and better.
- **`FH-HetKG-Ord` (Mixed + Numerical Overflow)**: Beat `tilt` on `Het-RZDT2 B=300` (`97.4%` vs `90.8%`) and `Microgrid B=500/800` (`0.0099/0.0116` vs `0.0041/0.0095`, including `s=101: HV=0.0263, CVR=0.000`), but lost badly on `ED` (`-0.11 to -0.19` HV), `HD-Nonlin`, `HD-Skewed`, `HD-Spectral`, and suffered unbounded `_bin_fit` `D_var3` explosions (`-1.66e+189`).

---

## 5. Specific Questions for ChatGPT Web `6.3 Astra Pro` (Max)

Please diagnose these 1,215-run `v4` dev results and propose **≥2 concrete, lean, theorem-preserving architectural solutions** (`v5` candidates) that clear ALL 5 gates G1–G5 while keeping `B=800 < 150 s` and preserving/sharpening our *Operations Research* Theorems 1–4:

1. **Receding-Horizon Block Allocation vs. Phantom-Block Opening Paradox (`block_allocation.py`)**:
   - Why did whole-block `argmax_{x,b} [E_x(b) - (F_k(H) - F_k(H - b))]` degenerate into phantom `b = 16..144` openings (`nrep = 0..3` on normal ED seeds) AND `181–299`-rep death spirals under `pad > 1`?
   - Mathematically, when `F_k(h)` saturates below $H$, what is the **principled shadow price / per-draw normalization / commitment rule** for evaluating openings $E_x(b)$ vs existing certification blocks $K_i(b)$ (e.g., comparing marginal per-draw rate $E_x(b)/b$ against the concave/average shadow price of certification capacity, OR requiring committed short micro-blocks, OR dual-price relaxation of the finite-horizon knapsack), AND what is the cleanest mathematically sound rule when `no_eligible_in_box == True` (instead of letting `pad > 1` trigger 250-draw replication loops)?
   - How does this unify with **Theorem 3** (Deferral-vs-Information Order Advantage $D - I$ & whole-block certification optimality) so it works on BOTH disconnected `Het-RZDT2` (`99%+` at `B=300,500,800`!) AND 24D operational `ED-Staff-24` / `Microgrid-BESS-24`?
2. **Fast, Accurate, Non-Exploding Low-Rank Variance GP (`surrogate_v4.py`)**:
   - How do we fix Pillar 1 so that it: (a) achieves `logvar3_rmse <= 0.35` on `HD-Spectral-30` (matching/beating `SHetKG`!), (b) strictly beats `FH-HetKG-Hom` on `ED-Staff-24` and `Microgrid-BESS-24`, (c) NEVER explodes on clamped `Microgrid` plateaus (`eta` dynamic-range bounds + robust/bounded-influence prequential score or Laplace/eBIC variance selection), AND (d) stays `< 150 s` at `B=800`?
   - Specifically: should we replace the fixed-`ell=0.4` score-energy kernel with **(Option 1)** sparse linear/additive-basis + low-rank Matérn residual with learned lengthscale & bounded `eta`, OR **(Option 2)** optimizing variance ARD weights/lengthscale directly in inducing-feature REML with `eta` bounded to `[eta0 - 2.5, eta0 + 2.5]` and clipped/winsorized prequential log-score?
3. **`tilt` (`Route A2`) vs `Gauss` Inversion on `HD-Skewed-20 B=500` & `ED-Staff-24`**:
   - Why did `tilt` beat `Gauss` at `HD-Skewed-20 B=300` (`96.1%` vs `95.5%`) yet lose `-3.9%` at `B=500` (`94.4%` vs `98.3%`), and why did `tilt` hurt `ED B=800`? Is the culprit the 1-shot uniterated Laplace site replacement `_location()` / `_polish_scale()` / online `update()` corrupting the Gaussian mean/scale GP, OR over-flexible spatial `u_delta(x)` (`||u_delta|| = 0.93`) shrinking `n_eligible`? Should we keep `tilt` cleanly decoupled from corrupting `Sites` (or iterate Newton/Laplace properly, or constrain `u_delta` via prequential shrinkage)?
4. **24D Operational Search & Competing Paths**:
   - Confirm whether upgrading candidate proposals to include multi-coordinate ARD sparse + oblique trust-region moves (still fast at `< 150 s` with rank-$r$ `Sites` prediction!) closes the remaining `ED` / `Microgrid` gap vs `SHetKG`, and propose **≥2 concrete competing `v5` design candidates** (and exact falsification criteria on dev `100..104`) before touching blind seeds `300..319`.
