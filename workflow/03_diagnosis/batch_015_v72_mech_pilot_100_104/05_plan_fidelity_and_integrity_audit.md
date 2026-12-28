# Round 15 Plan-Fidelity, Integrity & Mechanism Identification Dossier (`batch_015_v72_mech_pilot_100_104`)

- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced with `main`)
- **Evaluated Code Commit (`HEAD` at launch)**: `8251a68`
- **Runtime Source SHA-256 (`V72_SOURCE_SHA256`)**: `e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645`
- **Prior Pre-Launch Gate**: Round 14 Cycle-1 re-audit `PASS` (`P0=0, P1=0, P2=1 non-blocking`, `51/51 pytest -W error PASS`, `0/18` protected dirs touched, `55/55` frozen deps verified, `check-pre-experiment --experiment-tier pilot` = `CLEAR`)
- **Blind Confirmation Split (`seeds 300..319`)**: **0 runs executed** (strictly untouched)
- **Unpublished Tan Precursor**: **0 citations / 0 algorithms / 0 results** in code or deliverables

---

## 1. Execution & Merge Integrity Certificate (`MERGE_CERT_v7_2_mech.json`)

- **Dispatch**: Strictly via `scheduleurm` Slurm-lease nodes (`slurm_node001`..`slurm_node006`, 96 CPUs parallel).
  - 1-item Slurm canary `t49770` (`Microgrid-BESS-24|B300|FH-HetKG-R|s100`, `slurm_node001`): `PASS` in `22.65 s`, 0 warnings/errors.
  - Full 24 Slurm shards (`t49773`–`t49796`, 330 runs across 11 v7.2 arms × 6 cells × 5 dev seeds `100..104`): **`24 done, 0 failed, 0 cancelled`** in **9 min 56 s** total wall time (vs ~1.6 hr in v7.1).
- **Remote Certified Merge (`analyze_v7_2_dev_on_hpc.py --phase mech`)**:
  - `complete = true`: **`510 / 510` valid runs** (`330 / 330` v7.2 + `180 / 180` frozen comparators; `24 / 24` v7.2 shard receipts + `34 / 34` frozen receipts).
  - Global integrity counters across all 330 v7.2 runs:
    - `support_failure_count = 0`
    - `admission_unresolved_count = 0`
    - `rebuild_interrupt_count = 12` (exact match to `inference_exception_count = 12`; all cleanly handled and logged in `v7_2_mech_interrupts.csv`)
    - `fit_nonconverged_count = 586`, `linear_out_of_support_count = 2335`
    - **`selected_fit_nonconverged_count = 69`**, **`fixed_fallback_count = 69`** — **100% concentrated on `ED-Staff-24 B=800`**, including **5/5 seeds of `FH-HetKG-R`**!
- **Plan-Fidelity Alignment (`ROADMAP.md` v7.2)**:
  - All 11 planned mechanism-identification arms ran under identical seeds (`100..104`), budgets (`300, 800`), OOS protocol (`n_oos = 1000` strict feasibility on operational simulators), and pooled operational HV reference boxes (`ED: [1.55, 1.50]`, `MG: [1.30, 1.15]`): **EXACT** (`0` omissions, `0` silent compromises, `0` protected directory modifications).

---

## 2. Complete 6-Cell Mechanism Identification Results (`seeds 100..104`)

### 2.1 Primary Scoreboard: `FH-HetKG v7.2` Arms vs Frozen `SHetKG` & Best External Baselines

*(Operational HV = strict held-out HV; synthetic HV = exact analytic HV ratio; CVR = exact equal-seed-weight rational fraction; $U_\beta$ = physical penalized HV utility; $U_{\rm cert}$ sets fallback runs to 0.)*

| Cell | `SHetKG` (Parent v2) HV / CVR / $U_\beta$ | Best External Baseline HV / CVR / $U_\beta$ | `FH-HetKG-R` (Flagship) HV / CVR / $U_\beta$ | `FH-HetKG-S` (Challenger) HV / CVR / $U_\beta$ | Best v7.2 Arm (HV / CVR / $U_\beta$) |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **`ED-Staff-24 B=300`** | **0.5279 / 0.378 / +0.2089** | `SAASBO`: 0.4159 / 0.080 / +0.1646 | 0.2887 / 0.414 / +0.0069 | 0.4611 / 0.100 / +0.1982 | `S` (0.4611 / 0.100 / +0.1982); `PriceOnly` (0.4516 / 0.067 / +0.1934) |
| **`ED-Staff-24 B=800`** | **0.6155 / 0.151 / +0.2557** | `BoTorch`: 0.6176 / 0.544 / +0.2583 | **0.4822 / 0.159 / +0.2008** (`0W/5L` vs `SHetKG`!) | 0.5455 / 0.156 / +0.2207 | **`R-Gauss`** (0.5703 / 0.233 / +0.2367) — **ALL 11 v7.2 arms lose to `SHetKG`** |
| **`Microgrid-BESS-24 B=300`** | 0.0057 / 0.440 / -0.0008 | `MORBO-c`: 0.0046 / 0.540 / +0.0021 | 0.0051 / 0.514 / -0.0080 | 0.0016 / 0.900 / -0.0126 | **`R-Hom`** (**0.0123 / 0.167 / +0.0081**, #1 of 17); `Control` (0.0106); `R-Joint` (0.0093) |
| **`Microgrid-BESS-24 B=800`** | **0.0171 / 0.040 / +0.0114** | `BoTorch`: 0.0099 / 0.410 / +0.0050 | 0.0129 / 0.300 / +0.0085 | 0.0082 / 0.257 / -0.0014 | **`R-Gauss`** (0.0133 / 0.280 / +0.0062); `R` (0.0129) — **ALL 11 v7.2 arms lose to `SHetKG`** |
| **`Het-RZDT2 B=300`** | 0.8313 / 0.007 / +0.4481 (3/5 isl) | `SAASBO`: 0.9306 / 0.147 / +0.5005 | 0.9010 / 0.000 / +0.4877 (4/5 isl) | **0.5758 / 0.000 / +0.3117 (0/5 isl!)** | **`RewardOnly`** (**0.9814 / 0.000 / +0.5313, 5/5 both islands!**) |
| **`Het-RZDT2 B=800`** | 0.9125 / 0.008 / +0.4931 (4/5 isl) | `SAASBO`: 0.9245 / 0.107 / +0.4980 | 0.9112 / 0.023 / +0.4927 (4/5 isl) | **0.7465 / 0.000 / +0.4041 (2/5 isl!)** | **`RewardOnly`** (**0.9933 / 0.000 / +0.5377, 5/5**); `R-Joint` (0.9925, 5/5); `R-OneDraw` (0.9923, 5/5) |

### 2.2 2×2 Factorial Decomposition (`Control`, `PriceOnly`, `RewardOnly`, `R`)

| Cell | `report` Main Effect (dHV / dCVR / d$U_\beta$, W/L) | `rate` Main Effect (dHV / dCVR / d$U_\beta$, W/L) | `interaction` (`R - PriceOnly - RewardOnly + Control`) |
| :--- | :--- | :--- | :--- |
| **`ED-Staff-24 B=300`** | **-0.1798 / +0.4155 / -0.2435** (`1W/4L`) | +0.0693 / -0.1512 / +0.0802 (`3W/2L` HV) | +0.0337 / -0.1357 / +0.1141 |
| **`ED-Staff-24 B=800`** | **-0.0514 / +0.0367 / -0.0636** (`2W/3L`) | +0.0331 / -0.1113 / +0.0736 (`3W/2L`) | +0.0113 / -0.0932 / +0.1301 |
| **`Microgrid-BESS-24 B=300`** | -0.0026 / -0.0429 / +0.0008 (`2W/3L`) | -0.0029 / +0.0905 / -0.0068 (`2W/3L`) | +0.0055 / -0.0857 / -0.0064 |
| **`Microgrid-BESS-24 B=800`** | +0.0020 / +0.1750 / -0.0022 (`2W/3L`) | +0.0006 / -0.0750 / +0.0042 (`3W/2L` U) | +0.0061 / -0.5500 / +0.0206 (`4W/1L` HV/U) |
| **`Het-RZDT2 B=300`** | **+0.1606 / 0.000 / +0.0869 (`5W/0L`, $p=0.0625$)** | +0.0003 / 0.000 / +0.0002 | -0.1615 / 0.000 / -0.0874 (`1W/4L`) |
| **`Het-RZDT2 B=800`** | **+0.0829 / -0.0115 / +0.0450 (`5W/0L`, $p=0.0625$)** | -0.0015 / -0.0115 / -0.0007 | -0.1612 / +0.0687 / -0.0887 (`1W/4L`) |

### 2.3 Pre-Registered Mechanism Checks, Recourse, Ablations & Pooled `B=800` Runtime

1. **Operational Recourse at `B=800` (4/4 MISSED)**:
   - `ED-Staff-24`: `R` vs `R-Commit` (`0.4822 / +0.2008` vs `0.4363 / +0.1710`) **MISSED** (disqualified by `fixed_fallback_count > 0` on 5/5 seeds of `R`, CVR slightly worse `0.159` vs `0.156`). `R` vs `R-OneDraw` (`0.4819 / +0.2048`) **MISSED** (`R-OneDraw` actually had higher $U_\beta$ and 4/5 seeds with HV `0.533–0.703`!).
   - `Microgrid-BESS-24`: `R` vs `R-Commit` (`0.0129 / 0.300 / +0.0085` vs `0.0094 / 0.200 / +0.0022`) **MISSED** (higher CVR, LOO failure). `R` vs `R-OneDraw` (`0.0067 / 0.543 / -0.0040`) **MISSED** (seed 102 `HV=0`, LOO failure).
   - On `Het-RZDT2 B=800`, `R-OneDraw` (**`0.9923`**, 5/5 both islands) beat `R` (`0.9112`, 4/5)!
2. **Component Ablation Reversals Against Full `FH-HetKG-R`**:
   - **No-Tail (`FH-HetKG-R-Gauss`, `w_T = 0`) beats `FH-HetKG-R`** on `ED B=300` (`+0.1030 HV`, `+0.0963 U`), `ED B=800` (`+0.0881 HV`, `+0.0359 U`), and `MG B=800` (`0.0133` vs `0.0129`)! Only on `Het-RZDT2` (`0.6636 / 0.8282`) did `R-Gauss` lose to `R`.
   - **Homoscedastic (`FH-HetKG-R-Hom`) beats `FH-HetKG-R`** on `MG B=300` (**`0.0123 / CVR 0.167 / U +0.0081`**, #1 of all 17 algorithms!), `ED B=800` (`0.5342` vs `0.4822`), and `Het-RZDT2 B=800` (`0.9213` vs `0.9112`).
   - **Joint Copula (`FH-HetKG-R-Joint`) vs Zero-Correlation (`FH-HetKG-R-Joint0`)**: Positive out-of-sample copula log-score gain on operational simulators (`+5.9 / +14.3` on ED, `+6.7 / +17.9` on MG, `rho ~ 0.78–0.90`) and `5/5 = 0.9925` on `Het-RZDT2 B=800`, BUT negative log-score on `Het-RZDT2` (`-13.6 / -14.4`) and worse HV/CVR than `R-Joint0` on `ED B=300`, `Het-RZDT2 B=300`, and `MG B=800` (`0.0097 / 0.413` vs `0.0111 / 0.180`).
3. **Pooled `B=800` Wall Time (`< 100 s` target missed on both `R` and `S`, though zero catastrophic hangs)**:
   - `FH-HetKG-Control`: `mean = 90.8 s, p95 = 161.6 s, max = 229.2 s` (`0 > 250 s`)
   - `FH-HetKG-S`: `mean = 116.6 s, p95 = 238.4 s, max = 249.8 s` (`0 > 250 s`)
   - `FH-HetKG-R`: `mean = 160.1 s, p95 = 258.5 s, max = 258.9 s` (`2 > 250 s`; breakdown: `kernel_opt = 56.5 s`, `candidate_pred = 42.9 s`, `allocation = 25.1 s`, `scenario_build = 11.6 s`, `var_fit = 11.9 s`, `online_update = 8.9 s`)
   - `FH-HetKG-R-Joint`: `mean = 155.4 s, max = 286.9 s` (`2 > 250 s`)
   - `FH-HetKG-R-OneDraw`: `mean = 189.7 s, max = 303.6 s` (`2 > 250 s`)
   - *(vs frozen `SHetKG`: `mean = 714 s`, `BoTorch-qLogNEHVI`: `1278 s`, `SAASBO-cMOO`: `2672 s`.)*

---

## 3. Forensic Root-Cause Analysis (Code-Level & Per-Seed Verification)

We inspected all 330 v7.2 shard records, the 180 frozen comparator records, and ran a side-by-side step-level comparison on `ED-Staff-24 B=300 s=101` (`SHetKG HV = 0.6684` vs `FH-HetKG-PriceOnly HV = 0.3779` vs `FH-HetKG-R-Gauss HV = 0.3596` vs `FH-HetKG-R HV = 0.0000`). Four concrete mechanisms explain every single failure:

### Root Cause 1: `L = 32` Scenario Report-Switching Degenerates into Blind 24D Uniform Search When `C` Is Empty or Feasibility Is Rare
- On `ED-Staff-24 B=300 s=101`, `FH-HetKG-R` produced **`zero_reasons = {'no_switch': 1583}`**, **`explore_ties = 31 / 194` (16% pure 24D uniform random draws)**, **`n_eligible = 0, n_admitted = 0`**, **`max pi = 0.191`**, and visited staffing totals `sum(x) = [102, 215, 227, 233, 258]` (`min mu3 = -1.172`). `FH-HetKG-R-Gauss` had **`explore_ties = 93 / 224` (41.5% uniform random draws!)**.
- On `ED-Staff-24 B=800`, `FH-HetKG-R` and `FH-HetKG-RewardOnly` did not reach `first_eligible_step` until steps **`409` (`R`)** and **`451, 388, 430` (`RewardOnly`)**, whereas `FH-HetKG-PriceOnly` (same surrogate & pool, log-domain geometric payoff) had **`0 / 192` explore ties** and reached `sum(x) = 258–284, min mu3 = -2.017, n_eligible = 27, CVR = 0.000`!
- Even when switches DO occur, `L = 32` Sobol scenarios exhibit massive Monte Carlo decision noise: across all 6 cells and all report-payoff arms, **`scenario_root_agreement` (`L = 32` vs `L = 64`) is only `0.32–0.64`** (roughly half of root decisions flip just by doubling `L`!).
- Conversely, on `Het-RZDT2` (where feasible points exist at `t0` in 2D), the report-switching payoff eliminates the geometric paid-proxy distortion and drives `FH-HetKG-RewardOnly` to **`5/5` both islands (`0.9814 / 0.9933`, `0.000` CVR)**!

### Root Cause 2: `fixed_fallback_count = 69` (`selected_fit_nonconverged_count = 69`) Fires Exclusively on `ED-Staff-24 B=800`
- Every single one of the 69 `fixed_fallback` events occurred on `ED-Staff-24 B=800` (5/5 seeds of `FH-HetKG-R`: `fb = [1, 2, 1, 2, 2]`), where `det_obj_active = [True, False]` (Objective 1 is exact deterministic linear staffing cost) and `linear_out_of_support_count = 27–28` per run.
- Because `fit_kernel` requires `pg <= 1e-3` across all candidate phases, when `m` grows large on `ED B=800` L-BFGS fails to hit `1e-3` on the deterministic/mixed kernel, falls back to stale `fixed` hyperparameters, and disqualifies `FH-HetKG-R` under the strict certification/recourse screen.

### Root Cause 3: Structural Search & Surrogate Deficit of `FH-HetKG v3..v7.2` Relative to Our Own `SHetKG` (`s_hetmoo_v2`) in 24D
- Compare `SHetKG` vs `FH-HetKG-PriceOnly` on the exact same `ED-Staff-24 B=300 s=101`:
  - **`SHetKG`**: `uniq = 280`, `seq_rep = 14`, `visited sum(x) q = [161, 230, 239, 245, 264]`, **`246/280` zero-exceedance sites**, **`min y3_bar = -2.996`**, **`p_feas >= 0.75: 173`**, `rec_sumX = [217, 222, 234, 246, 258]` (smart peak-hour staffing -> low cost + safe -> **`HV = 0.6684`**!).
  - **`FH-HetKG-PriceOnly`** (best non-fallback v7.2 arm on `s=101`): `uniq = 195`, `seq_rep = 99`, `visited sum(x) q = [131, 215, 233, 258, 284]`, `min mu3 = -2.017`, `pi >= 0.75: 27`, `rec_sumX = [251, 253, 266, 270]` (`HV = 0.3779`, needing +30 extra staff to achieve feasibility!).
- Three concrete causes separate `SHetKG` from `FH-HetKG v7.2` in 24D:
  1. **24D Candidate Geometry**: `SHetKG` generates `1600` candidates/step including **multi-scale 1–6 coordinate ARD mutations + full-24D oblique trust-region + collective level-shift moves** + 1-step polish. `v7.2` generates `640` candidates using only **1-ray / 2-ray projected lines** (`projected_lines`), which cannot coordinate 24-hour staffing or BESS charge/discharge schedules effectively.
  2. **Feasibility Discovery & Budget Efficiency**: `SHetKG` uses analytic **Expected Feasibility Improvement (EFI)** on continuous `m_zeta` when no feasible point is certified, wastes **0** draws on uniform random audits (v7.2 spends `12–23` uniform random audits), refits every `15–25` steps + exact fast reconditioning every step (v7.2 refits every `45` steps / `1.25x m`), and allocates `95%` of operational budget to unique designs (`uniq = 760` on ED-800, `739` on MG-800 vs v7.2's heavy replication / short-episode churn).
  3. **Heteroscedastic Gate & Tail Calibration**: On `ED B=300 s=101`, v7.2's prequential gate kept **`tau_eta3 = 0.000`** (`null_var`), whereas `SHetKG`'s Woodbury-REML + SECTP tail model immediately certified 173 feasible designs and achieved `CVR = 0.040` on `Microgrid B=800` (vs v7.2's `0.180–0.580`) and `CVR = 0.151` on `ED B=800`.

### Root Cause 4: Cross-Version Historical Evidence (`v6 -> v7 -> v7.1 -> v7.2` vs `SHetKG`)

| Algorithm / Version | `ED-Staff-24 B=800` (HV / CVR / $U_\beta$) | `Microgrid-BESS-24 B=800` (HV / CVR / $U_\beta$) | `Het-RZDT2 B=800` (HV / CVR / $U_\beta$) | Operational Recourse Verified? |
| :--- | :---: | :---: | :---: | :---: |
| **`SHetKG` (`s_hetmoo_v2`, OUR OWN parent!)** | **0.6155 / 0.151 / +0.2557** | **0.0171 / 0.040 / +0.0114** | 0.9125 / 0.008 / +0.4931 (4/5) | N/A (single-step cHV-KG) |
| `v6 FH-HetKG` | 0.4390 / 0.225 / +0.1770 | 0.0133 / 0.090 / +0.0087 | 0.7489 / 0.013 / +0.4054 | No |
| `v7 FH-HetKG` | 0.4538 / 0.057 / +0.1914 | 0.0085 / 0.418 / -0.0009 | 0.7369 / 0.015 / +0.3983 | No |
| `v7.1 FH-HetKG` (Full) | 0.4053 / 0.240 / +0.1468 | 0.0100 / 0.440 / +0.0011 | 0.9105 / 0.010 / +0.4929 | No (`Commit` beat `Full` on both!) |
| `v7.2 FH-HetKG-R` | 0.4822 / 0.159 / +0.2008 | 0.0129 / 0.300 / +0.0085 | 0.9112 / 0.023 / +0.4927 (4/5) | **No (4/4 screens MISSED)** |
| `v7.2 FH-HetKG-S` | 0.5455 / 0.156 / +0.2207 | 0.0082 / 0.257 / -0.0014 | 0.7465 / 0.000 / +0.4041 (2/5) | **No** |
| `v7.2 FH-HetKG-RewardOnly` | 0.4434 / 0.317 / +0.0621 | 0.0092 / 0.650 / -0.0060 | **0.9933 / 0.000 / +0.5377 (5/5)** | **No** |

**Crucial Context on `SHetKG` (`s_hetmoo_v2`) Across the Full 17-Cell Dev Panel (`seeds 100..104`)**:
Our own `SHetKG` (`s_hetmoo_v2`) ALREADY beats **ALL 5 published external baselines** (`BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `SK-MOO-MOCBA`, `hetGP-cParEGO`) on HV in **13/17 cells** (`ED-300/500`, `HD-Nonlin-300/500`, `HD-Skewed-300/500`, `HD-Spectral-300/500`, `Homo-Null-300/500`, `Microgrid-300/500/800`) and ties `BoTorch` on `ED-800` (`0.6155` vs `0.6176`) with **3.6× lower CVR** (`0.151` vs `0.544`)! The ONLY problem where `SHetKG` lagged an external baseline was `Het-RZDT2` (`0.8313 / 0.9122 / 0.9125` vs `SAASBO 0.9306 / 0.9254 / 0.9245`, where `SAASBO` incurs `9–15%` CVR), solely because `SHetKG` missed the disconnected second island on 1–2 seeds — AND `SHetKG`'s wall time at `B=800` is `657–801 s`.

---

## 4. Pre-Registered Stop-Rule Trigger & Strategic Fork for Tier-W Review

Our Round-13 / `ROADMAP.md` §2 Stop Rule explicitly stated:
> *"If neither route (`Route R` nor `Route S`) closes both operational deficits while protecting `Het-RZDT2`, STOP architecture expansion rather than inventing a v7.3 patch, and decide between a fundamental pivot or formal `direction_refuted` stop-loss escalation to the user."*

The 330-run mechanism panel **cleanly triggers this Stop Rule**:
- `Route S` is decisively falsified (`0/5` and `2/5` islands on `Het-RZDT2`, collapse on `Microgrid`).
- `Route R` fails to beat `SHetKG` on `ED-Staff-24` (`-0.239` at `B=300`, `-0.133` `0W/5L` at `B=800`), fails to beat `SHetKG` on `Microgrid-BESS-24` (`-0.0042 HV, +0.260 CVR` at `B=800`), fails 4/4 operational recourse screens, loses to its own `R-Gauss` and `R-Hom` ablations on operational cells, has `5/5` `fixed_fallback` runs on `ED B=800`, and shows `0.32–0.64` scenario root agreement at `L=32` vs `L=64`.
- **Yet two genuine, high-value scientific breakthroughs DID emerge from v7.2**:
  1. The **1D Chance-Crossing Tail Model + Prequential Two-Expert Aggregation** (`L_agg <= min(L_G, L_T) + log 2`) eliminated the 3D quadrature blow-up (`5,631 s -> < 304 s`) with exact martingale/predictive discipline.
  2. The **Report-Switching / Physical Utility Principle** (`RewardOnly`) solved the `Het-RZDT2` disconnected-island problem completely (**`5/5` both islands, `0.000` CVR, `0.9814` at `B=300` and `0.9933` at `B=800`**).

### Three Concrete Strategic Paths for `6.3 Astra Pro` Judgment
1. **Path A — Architectural Re-Centering onto Our Own Winning `SHetKG` Backbone (`SHetKG+` / Unified Lean OR Architecture)**:
   - Formally retire the standalone count-grid / Snell-stopping-recourse / 1-ray-pool `FH-HetKG v3–v7.2` architecture (which failed across 5 consecutive versions to match `SHetKG` on operational simulators OR verify operational recourse).
   - Start from our **already-dominant `SHetKG` (`s_hetmoo_v2`) backbone** (13/17 HV wins over all 5 external baselines, `0.6155` on ED-800, `0.0171 / CVR 0.040` on MG-800!) and build a **lean, theoretically clean, mathematically unified *Operations Research* algorithm** by grafting ONLY the proven pieces:
     - (i) Clean theoretical foundation: exact **Two-Cover / Risk-Penalized Frontier Selection** + **1D Chance-Crossing Tail Model with Prequential Two-Expert Aggregation** (replacing ad-hoc SECTP heuristics with a theorem-backed regret-bounded tail estimator, PLUS checking if Woodbury-REML + fast caching brings `B=800` runtime from `714 s` down to `< 120 s` without hurting `ED`/`MG`!),
     - (ii) **Exact Multi-Island Exploration Fix** (why did `RewardOnly` hit `5/5` on `Het-RZDT2` while `SHetKG` hit `3/5` at `B=300` and `4/5` at `B=800`? Can the report-switching / exact Pareto-deletion insight — OR an analytic non-MC version without `L=32` `no_switch` collapse — fix `SHetKG`'s ONLY weakness on `Het-RZDT2` while keeping `SHetKG`'s `ED-800 = 0.6155` and `MG-800 = 0.0171` dominance AND improving `Homo-Null-20` $U_\beta$?!),
     - (iii) **Drop operational stopping recourse as a headline claim** (honestly archive it as falsified across v6/v7/v7.1/v7.2; keep unified single-step / concave-envelope explore-vs-replicate VoI with clean OR theorems!).
2. **Path B — Salvaging Standalone `FH-HetKG` (`v7.2` Repair)**:
   - Only viable if there is a mathematically sound, non-ad-hoc proof that fixing (a) empty-report fallback (`no_switch` -> continuous EFI/log-domain), (b) 24D candidate geometry + deterministic `fit_kernel` convergence, and (c) `L=32` scenario variance will simultaneously beat `SHetKG` on `ED-800` (`> 0.6155`), `MG-800` (`> 0.0171`), AND `Het-RZDT2` (`5/5`) — AND deliver genuine OR theoretical novelty beyond `SHetKG`.
3. **Path C — Formal `direction_refuted` Stop-Loss Escalation to User**:
   - Declare the finite-horizon count-grid / stopping-recourse `FH-HetKG` research direction refuted by 5 consecutive versions of controlled empirical evidence, pause code iteration (`--verdict direction_refuted --strategic-fork`), and present the user a 1-page decision brief choosing between Path A (`SHetKG+` OR paper), a new mechanism, or an honest failure-boundary framing.
