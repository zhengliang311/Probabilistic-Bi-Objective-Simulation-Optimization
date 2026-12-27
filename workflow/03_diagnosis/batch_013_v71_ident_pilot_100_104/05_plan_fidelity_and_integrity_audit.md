# Tier-W Deviation, Root-Cause & Empirical Dossier — FH-HetKG v7.1 Phase-1 Identification (630 Runs)

- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Active Branch**: `codex/shetmoo-stage3-20261124` (synced with `main`)
- **Code Commit (v7.1 Frozen Build)**: `438066a76da998a12b78739769304fc57969e6b6` (`V71_SOURCE_SHA256 = 3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134`)
- **Batch**: `workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104`
- **Experiment Scope**: **630 paired dev runs (`seeds 100..104`)** = 360 new v7.1 runs (24 Slurm-lease shards `t49739`–`t49762` on `slurm_node001..slurm_node006`, `24/24` receipts valid, `0` failed, `0` support failures) + 270 frozen comparator runs (`46/46` receipts valid) across the 9 Phase-1 identification cells.
- **Blind Confirmation Seeds (`300..319`) Executed**: **0** (strictly untouched).
- **Protected Directories Modified**: **0/16** (`55/55` frozen dependency hashes verified; `64/64` remote HPC SHA-256 hashes verified).
- **Pre-Pilot Code Audits**: `143/143` pytest PASS (`0` warnings); all 14 original P0s (`P0-01`..`P0-14`) + `P1-02`/`P1-03` closed across 2 Codex repair cycles + 3 independent `read-only` audits (`batch_012/02_codex_audit_final.md`); 6 newly constructed synthetic float64 edge probes triaged to pre-confirmation (`batch_012/04_triage_decision.md`).

---

## 1. Executive Reality Check (Full-Baseline Dominance & Plan Fidelity)

### Plan-vs-Implementation Fidelity Summary
- **EXACT**: Option 1B analytic-objective integration on 4-bin targeted constraint counts (`K_c=4`), centered `SingleH` (`H=h=8`) stopping, separate fast opening retention (`separate_fast`), moment-shrinkage tilt (`lambda_t`), canonical PSD factorization, conditioned kernel (`P1-A`), reciprocal analytic-$a$ admission (`P1-E`), strict calendar accounting (`P0-14`), omission bound reconciliation (`P0-13`, `P1-02`), matched prescreen diagnostic (`P1-03`), `FirstSign` 4-branch challenger, and complete 8-arm Phase-1 ablation matrix.
- **DROPPED_OR_DEFERRED**: 6 synthetic Cycle-2 float64 edge probes (`10^{-897}` compounded underflow, `2^{-44}` strip `9e-21` gap, etc.) deferred to pre-confirmation (`batch_012/04_triage_decision.md`).
- **EMPIRICAL VERDICT**: **`FH-HetKG` (v7.1 flagship) MISSED 14/18 Phase-1 targets** (actually 13/18: `Homo-Null-20` failed only by 1 ULP on `0.05/5 = 0.010000000000000002 <= 0.01`). Crucially, **NO single v7.1 arm currently beats frozen `SHetKG` on `ED-Staff-24` (`B=300` or `B=800`) or `Microgrid-BESS-24 B=800`**, while individual v7.1 ablations (`JointScreen`, `FirstSign`, `RawTilt`, `Commit`, `Gauss`) beat `FH-HetKG` by massive margins on different subsets of cells.

---

## 2. Complete 9-Cell Empirical Table (All 8 v7.1 Arms vs Round-11 `v7-SingleH` vs Frozen `SHetKG` & `SAASBO-cMOO`)

All metrics are 5-seed means on `seeds 100..104`. Operational HV/CVR use strict held-out feasibility (`n_oos = 1000`). Synthetic HV is analytic ratio. `Uniq`/`Rep` = unique designs / replications.

### 2.1 Operational Benchmarks (`ED-Staff-24` & `Microgrid-BESS-24`)

| Cell | Method | HV | CVR | `u_beta` | Fallbacks | Uniq | Rep | Elig | Adm | `lam_fin` | Wall (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **ED B=300** | `SHetKG` (parent) | **0.5279** | 0.378 | **0.2089** | — | 278.2 | 21.8 | — | — | — | 156.9 |
| ED B=300 | `SAASBO-cMOO` | 0.4159 | **0.080** | 0.1646 | — | 300.0 | 0.0 | — | — | — | 1279.9 |
| ED B=300 | `[v7] SingleH` | 0.3064 | 0.300 | -0.0034 | 1/5 | 191.0 | 109.0 | 19.4 | 3.2 | 0.952 | 40.1 |
| ED B=300 | **`FH-HetKG` (v7.1)** | 0.3135 | 0.234 | 0.1276 | 0/5 | 158.2 | 141.8 | 15.0 | 3.4 | 0.775 | 29.3 |
| ED B=300 | `FH-HetKG-JointScreen` | **0.4990** | 0.186 | **0.1879** | 0/5 | 187.4 | 112.6 | 58.6 | 6.0 | 0.376 | 48.6 |
| ED B=300 | `FH-HetKG-RawTilt` | 0.4339 | **0.120** | 0.1831 | 0/5 | 157.0 | 143.0 | 13.8 | 3.4 | 0.959 | 26.4 |
| ED B=300 | `FH-HetKG-FirstSign` | 0.3329 | 0.289 | 0.0465 | 1/5 | 190.4 | 109.6 | 41.4 | 5.8 | 0.600 | 40.1 |
| ED B=300 | `FH-HetKG-Commit` | 0.1673 | 0.400 | -0.0445 | 2/5 | 77.2 | 222.8 | 3.4 | 0.8 | 0.400 | 14.2 |
| ED B=300 | `FH-HetKG-Gauss` | 0.3897 | 0.350 | 0.1471 | 1/5 | 166.0 | 134.0 | 20.0 | 3.4 | 0.000 | 31.4 |
| ED B=300 | `FH-HetKG-Hom` | 0.3067 | 0.240 | 0.0247 | 2/5 | 186.4 | 113.6 | 22.4 | 3.0 | 0.952 | 33.6 |
| **ED B=800** | `SHetKG` (parent) | **0.6155** | 0.151 | **0.2557** | — | 759.8 | 40.2 | — | — | — | 801.2 |
| ED B=800 | `SAASBO-cMOO` | 0.5514 | 0.558 | 0.2307 | — | 800.0 | 0.0 | — | — | — | 2812.2 |
| ED B=800 | `[v7] SingleH` | 0.4712 | 0.150 | 0.1734 | 0/5 | 492.6 | 307.4 | 205.8 | 7.6 | 0.984 | 157.0 |
| ED B=800 | **`FH-HetKG` (v7.1)** | 0.4053 | 0.240 | 0.1468 | 0/5 | 456.4 | 343.6 | 222.8 | 8.6 | 0.746 | 142.8 |
| ED B=800 | `FH-HetKG-JointScreen` | **0.5894** | 0.190 | **0.2339** | 0/5 | **610.8** | 189.2 | 395.8 | 8.8 | 0.288 | 253.5 |
| ED B=800 | `FH-HetKG-FirstSign` | 0.5220 | **0.050** | 0.2209 | 0/5 | 562.0 | 238.0 | 308.8 | 8.0 | 0.614 | 191.3 |
| ED B=800 | `FH-HetKG-RawTilt` | 0.4982 | 0.178 | 0.2090 | 0/5 | 469.2 | 330.8 | 207.4 | 7.8 | 0.968 | 134.3 |
| ED B=800 | `FH-HetKG-Commit` | 0.4320 | 0.225 | 0.1819 | 1/5 | 154.6 | 645.4 | 24.2 | 3.8 | 0.766 | 40.3 |
| ED B=800 | `FH-HetKG-Gauss` | 0.5108 | 0.154 | 0.1826 | 0/5 | 446.6 | 353.4 | 240.0 | 10.0 | 0.000 | 133.6 |
| ED B=800 | `FH-HetKG-Hom` | 0.5089 | 0.269 | 0.2010 | 0/5 | 442.8 | 357.2 | 180.0 | 8.2 | 0.896 | 123.7 |
| **MG B=300** | `SHetKG` (parent) | 0.00568 | 0.440 | -0.00080 | — | 273.4 | 26.6 | — | — | — | 167.8 |
| MG B=300 | `[v7] SingleH` | **0.01829** | **0.000** | **0.01224** | 0/5 | 184.2 | 115.8 | 28.8 | 1.8 | 0.869 | 38.1 |
| MG B=300 | **`FH-HetKG` (v7.1)** | 0.01166 | 0.400 | 0.00739 | 2/5 | 208.4 | 91.6 | 40.2 | 1.4 | 0.200 | 23.9 |
| MG B=300 | `FH-HetKG-JointScreen` | 0.00519 | 0.622 | -0.00335 | 1/5 | 190.0 | 110.0 | 48.6 | 4.2 | 0.400 | 33.1 |
| MG B=300 | `FH-HetKG-FirstSign` | 0.01224 | 0.570 | 0.00776 | 1/5 | 220.8 | 79.2 | 69.4 | 2.6 | 0.200 | 29.7 |
| MG B=300 | `FH-HetKG-Commit` | 0.01295 | 0.430 | 0.00793 | 0/5 | 165.0 | 135.0 | 52.8 | 4.0 | 0.600 | 32.8 |
| MG B=300 | `FH-HetKG-RawTilt` | 0.00957 | 0.200 | 0.00306 | 2/5 | 218.8 | 81.2 | 18.0 | 2.4 | 0.711 | 41.9 |
| MG B=300 | `FH-HetKG-Gauss` | 0.00835 | 0.500 | 0.00488 | 2/5 | 215.0 | 85.0 | 46.6 | 2.0 | 0.000 | 30.5 |
| **MG B=800** | `SHetKG` (parent) | 0.01714 | 0.040 | **0.01141** | — | 738.8 | 61.2 | — | — | — | 683.4 |
| MG B=800 | `[v7] SingleH` | **0.01784** | 0.100 | 0.01076 | 0/5 | 340.0 | 460.0 | 53.6 | 2.2 | 0.995 | 130.2 |
| MG B=800 | **`FH-HetKG` (v7.1)** | 0.01004 | 0.440 | 0.00113 | 2/5 | 430.8 | 369.2 | 28.2 | 1.6 | 0.600 | 104.8 |
| MG B=800 | `FH-HetKG-JointScreen` | 0.01533 | 0.267 | 0.00966 | 0/5 | 327.0 | 473.0 | 50.2 | 1.8 | 0.579 | 118.5 |
| MG B=800 | `FH-HetKG-FirstSign` | **0.01573** | **0.000** | **0.01052** | **0/5** | 415.6 | 384.4 | 97.6 | 3.0 | 0.591 | 107.2 |
| MG B=800 | `FH-HetKG-Commit` | 0.01301 | 0.225 | 0.00358 | 1/5 | 321.8 | 478.2 | 118.2 | 4.0 | 0.768 | 104.0 |
| MG B=800 | `FH-HetKG-RawTilt` | 0.01174 | 0.200 | 0.00439 | 0/5 | 380.4 | 419.6 | 72.6 | 1.8 | 0.676 | 123.3 |
| MG B=800 | `FH-HetKG-Gauss` | 0.00470 | 0.600 | -0.00179 | 1/5 | 423.0 | 377.0 | 60.2 | 2.0 | 0.000 | 86.3 |

### 2.2 Synthetic Stress Benchmarks (`Het-RZDT2`, `HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20`)

| Cell | `SHetKG` | `SAASBO` | `FH-HetKG` (v7.1) | `JointScreen` | `FirstSign` | `Commit` | `RawTilt` | `Gauss` | `Hom` |
|---|---|---|---|---|---|---|---|---|---|
| **Het-RZDT2 B=300** (HV/CVR) | 0.831 / .007 | **0.931** / .147 | 0.739 / .000 (2/5 2-isl) | 0.737 / .000 | **0.821** / .000 (3/5) | 0.633 / .000 | 0.728 / .000 | 0.741 / .000 | 0.934 / .181 |
| **Het-RZDT2 B=800** (HV/CVR) | 0.912 / .008 | 0.924 / .107 | 0.910 / .010 (**4/5 ≥.990**, s100=.582) | 0.962 / .008 | 0.745 / .000 (2/5) | **0.992 / .000 (5/5!)** | 0.828 / .011 (**1259s!**) | **0.993 / .010 (5/5!)** | 0.937 / .181 |
| **HD-Skewed-20 B=500** (HV/CVR/U) | .960/.060/.567 | .877/.268/.517 | **.972/.009/.564** | .926/.040/.534 | .921/.058/.535 | .926/.077/.541 | **.967/.020/.572** | .941/.047/.544 | .904/.018/.534 |
| **HD-Spectral-30 B=500** (HV/CVR/U) | .958/.009/.517 | .912/.035/.494 | .951/.020/.511 (5/5 spec, RMSE .163) | .953/.019/.504 | .950/.005/.514 | .947/.015/.506 | **.958/.000/.519** | .950/.015/.511 | .923/.023/.496 |
| **Homo-Null-20 B=500** (HV/CVR/U) | .950/.030/.509 | .936/.065/.514 | .935/.010/.510 (`DoubleH` .958/.000/.529) | .924/.000/.511 | .944/.000/.522 | .946/.000/.523 | .949/.000/.525 | .941/.010/.514 | .944/.029/.522 |

---

## 3. Forensic Root-Cause Findings (From Raw Receipts, Prescreen Telemetry & OOS Fronts)

### RC-A: Mixed-Tilt (`0 < lam < 1`) 3D Tensor-Product Quadrature Explosion (`5,521 s` in `candidate_pred`!)
- `Het-RZDT2 B=800 FH-HetKG-RawTilt s=102` took **5,631.5 s (93.9 min)**, of which **`candidate_pred = 5,521.0 s` (98.0%!)** (`rebuild=17.2s`, `allocation=15.8s`, `lam=0.112`).
- Every other slow run (`HD-Spectral RawTilt s104: 460s` with `candidate_pred=412.5s, lam=0.251`; `HD-Skewed RawTilt s101: 479s` with `candidate_pred=440.3s, lam=0.852`; `Het-RZDT2 RawTilt s101: 489s` with `candidate_pred=453.0s, lam=0.244`; `ED JointScreen s103: 393s` with `candidate_pred=263.4s, lam=0.307`) shares the **exact same cause**:
  - In `surrogate_v7_1.py` `_mixed_admission()` (lines 1894–1955), unresolved `near` rows escalate through 3D tensor-product Gauss-Hermite grids `order = 32 -> 64 -> 96` (`96^3 = 884,736` points per site across **both** orientations `use_a` and `~use_a`!) and then fall back to nested 2D `scipy.integrate.quad` (`_adaptive_tilt`).
- Meanwhile, `FH-HetKG` pooled `B=800` wall time was **`100.46 s`** (`0.46 s` over the `100 s` budget), dominated by `ED rebuild = 83.3 s` + `candidate_pred = 31.1 s`.

### RC-B: Why `JointScreen` Crushed `FH-HetKG` on `ED` (`+0.186/+0.184 HV`) & `Microgrid B=800` (`+0.0053`) Despite `exact_top1_in_retained = 100%`
- Raw `prescreen_audit` (`P1-03`) reported **`exact_top1_in_retained = 125/125 (100%)`** and **`action_margin_diff = 0.0`** across all 9 cells!
- **Why did trajectories still diverge massively** (`ED B=800`: `FH-HetKG` `uniq=456, rep=344, HV=0.405` vs `JointScreen` `uniq=611, rep=189, HV=0.589`)?
  1. `_openings()` (lines 345–359) selects the **4 local polish seeds** using `_fast_proposals()` (Gaussian delta-method approximation ignoring `(a, kappa)` variance!) BEFORE `_prescreen_review` ever runs — so `separate_fast` and `joint` polish **different local neighborhoods**!
  2. `_openings()` passes ALL ~10–18 pre-screened openings as **`reserves = np.arange(len(pool))`** into `_retain()`, whereas `joint` competes all ~1,000 openings and all paid incumbents in ONE joint `argsort(-screen, axis=0)[:h+2]` pool, changing the retained menu and outside portfolio `F_minus`!
  3. Notice the paradox: `JointScreen` massively helped `ED` (`0.499`/`0.589`), `Microgrid B=800` (`0.0153`), and `Het-RZDT2 B=800` (`0.962`), **yet hurt `Microgrid B=300` (`0.0052` vs `0.0117`) and `HD-Skewed-20` (`0.926` vs `0.972`)**!

### RC-C: Over-Replication vs Exploration & Severe Operational Surrogate Over-Confidence (`ED s102` & `Microgrid s101/104`)
- Look at the monotonic relationship on **`ED-Staff-24 B=800`**:
  - `FH-HetKG-Commit`: `uniq = 155` (`rep = 645`) -> `HV = 0.432` (`B=300`: `uniq = 77` -> `HV = 0.167`)
  - `FH-HetKG`: `uniq = 456` (`rep = 344`) -> `HV = 0.405`
  - `FH-HetKG-FirstSign`: `uniq = 562` (`rep = 238`) -> `HV = 0.522, CVR = 0.050` (4/5 seeds `CVR = 0.000`!)
  - `FH-HetKG-JointScreen`: `uniq = 611` (`rep = 189`) -> `HV = 0.589`
  - `SHetKG` (frozen parent): **`uniq = 760` (`rep = 40`) -> `HV = 0.616, U = 0.256`**!
- **Raw OOS Front Autopsy on `ED-Staff-24 B=800 s=102`** (`FH-HetKG` got `HV = 0.000, CVR = 1.000, U = -0.072`):
  - `n_rec = 9`, `lam = 0.989`, `linear_out_of_support = 23` (130 total across 5 seeds!).
  - **`oos_viol_probs = [0.059, 0.096, 0.068, 0.071, 0.061, 0.061, 0.056, 0.067, 0.068]`** (ALL 9 points strictly violate 5%!),
  - **`recommended_p_feas = [0.859, 0.771, 0.862, 0.882, 0.927, 0.955, 0.988, 0.994, 0.994]`** (surrogate is 86%–99.4% confident they are feasible!!).
  - By contrast, on `ED B=800`, `FH-HetKG-FirstSign` had `CVR = [0.0, 0.0, 0.25, 0.0, 0.0]` (`mean CVR = 0.050`, 3× safer than `SHetKG`!) AND on `Microgrid B=800`, `FH-HetKG-FirstSign` had **`CVR = [0.0, 0.0, 0.0, 0.0, 0.0]` (5/5 ZERO CVR, 0/5 fallbacks, `HV = 0.0157`, `U = 0.0105`)**!
- **Raw OOS Front Autopsy on `Microgrid-BESS-24` (`v7-SingleH` vs `v7.1-Full`)**:
  - `v7-SingleH` kept tilt active on 5/5 seeds (`B=300 lam = [0.35, 1, 1, 1, 1] -> HV = 0.0183, CVR = 0.000`; `B=800 lam = [0.97, 1, 1, 1, 1] -> HV = 0.0178, 0/5 fallbacks`).
  - `v7.1-Full` moment-shrinkage crushed `lam` to `0.0` on **4/5 seeds at `B=300`** (`[0, 0, 1, 0, 0]`) and **2/5 seeds at `B=800`** (`[1, 0, 1, 0, 1]`), causing `s=101` (`viol=0.090, p_feas=0.785`), `s=103` (`no_el=True` fallback), and `s=104` (`no_el=True` fallback, `viol=0.061`) — collapsing `Microgrid` from `0.0183/0.0178` down to `0.0117/0.0100`!

### RC-D: Operational Recourse & Stopping Information Paradox (`Commit` vs `Full` vs `FirstSign`)
- **Automated Report Flags**:
  1. *"Commit wins both B=800 cells on HV and utility. Operational recourse value is rejected."* (Yet at `B=300` on `ED`, `Commit` collapses to `HV = 0.167, U = -0.045` vs `FH-HetKG 0.313, U = +0.128`, and on `HD-Skewed-20`, `FH-HetKG` beats `Commit` `0.972 / CVR 0.009` vs `0.926 / CVR 0.077`!)
  2. *"FirstSign improves HV and utility without increasing CVR in both B=800 cells. Review the stopping information restriction."*
  - Why did `FirstSign` dramatically beat `Full` on **both operational `B=800` cells** (`ED: +0.117 HV, -0.190 CVR`; `Microgrid: +0.0057 HV, -0.440 CVR, 0/5 fallbacks`) AND `Het-RZDT2 B=300` (`+0.082 HV`), yet lose on `Het-RZDT2 B=800` (`0.745`, 2/5 two-island vs `Full 4/5`, `Commit 5/5`) and `HD-Skewed-20` (`0.921` vs `0.972`)?
  - Note also that `FirstSign`'s crude `omission_bound` (`sqrt((1-f)^2 + v)`) is **10×–100× looser** (`2.06–3.55` vs `0.02–0.58` for `Full`), though `omission_bound` is only logged, not used in `FirstSign`'s choice.

### RC-E: Why `v7.1` Missed `Het-RZDT2 B=300` (`0.739`) & `B=800` (`0.910`)
- At `B=800`, `FH-HetKG` actually achieved **`0.9896–0.9973` on 4/5 seeds** (`s=101..104`), with **only `s=100` stuck on 1 island (`0.5821`)**, while `Commit` (`0.9917`) and `Gauss` (`0.9926`) achieved **5/5 two-island (`>= 0.990`)**!
- At `B=300`, `FH-HetKG` (`0.739`, 2/5 two-island) and `FirstSign` (`0.821`, 3/5) both trailed `SAASBO-cMOO` (`0.931`, CVR `0.147`) and `FH-HetKG-Hom` (`0.934`, CVR `0.181`) while maintaining **`0.000` CVR** (spending ~235/300 evals replicating the first island before exploring the second island!).

---

## 4. Open Strategic Questions for `6.3 Astra Pro` (Requesting Deep Diagnosis & ≥ 2 Concrete Breakthrough Paths)

We have now run **v3, v4, v5, v6, v7, and v7.1** cleanly under identical dev-seed isolation (`100..104`), and **v7.1 is numerically audited (`P0=0`, `143/143` pytest, `0` support failures, `630/630` certified runs)**. Before we write a single new line of code (or decide whether a deeper paradigm adjustment is required to genuinely beat `SHetKG` AND internal ablations across operational + synthetic benchmarks at *Operations Research* standard), we need your deepest analytical critique and **≥ 2 concrete, falsifiable architectural/methodological routes**:

1. **Root-Cause Attribution of the Operational Gap vs `SHetKG` (`ED B=300/800` & `Microgrid B=800`)**:
   - Why does `SHetKG` (which allocates `~92–95%` of budget to unique designs and only `~5–8%` to replications, `760/800` unique on ED, `739/800` unique on Microgrid) still beat EVERY v7.1 arm on `ED` (`0.616` vs best `0.589`) and `Microgrid B=800` (`0.0171` vs best `0.0157`), while `FH-HetKG` allocates `344/800` (43%) to replications on ED (`456` unique) AND suffers `rec_pfeas = 0.994` over-confidence on `ED s=102` (`viol = 0.068`)?
   - Is this primarily: **(i)** Option 1B ignoring within-site objective–constraint residual correlation (`ED r = 0.8075`, `Microgrid r = 0.555–0.655`) + `FirstSign` partially recovering that signal on `B=800`? **(ii)** `linear_out_of_support = 130` / GP heteroscedastic calibration bias on 24D ED (`rec_pfeas = 0.99` when true violation is `0.068`)? **(iii)** Over-valuation of replication vs opening in the `SingleH` finite portfolio (where 1-site replication blocks out-compete openings when `H=8` and paid sites sit in the menu)? Or **(iv)** Separate prescreen + moment-shrinkage over-shrinking `lambda_t` on `Microgrid`?
2. **Reconciling the Mechanism Contradictions Across Ablations**:
   - `JointScreen` beats `separate_fast` by `+0.184` on ED and `+0.0053` on MG-800 and `+0.051` on RZDT2-800, yet hurts MG-300 and HD-Skewed;
   - `FirstSign` crushes `Full` on BOTH operational `B=800` cells (`0.050` CVR on ED, `0.000` CVR on MG!) and RZDT2-300, yet loses on RZDT2-800 (`2/5` vs `4/5`) and HD-Skewed;
   - `RawTilt` beats moment-shrinkage `lambda_t` on **7/9 cells**, yet triggers `5,521 s` mixed-tilt quadrature blow-up (`0 < lam < 1`);
   - `Commit` beats `Full` on both operational `B=800` cells and RZDT2-800 (`0.9917` 5/5!), yet collapses on ED-300 (`0.167`) and HD-Skewed (`0.926`).
   - What is the **cleanest, most principled OR-grade unification** (WITHOUT bolting on ad-hoc heuristics or bloated module patchworks!) that eliminates these ablation inversions AND fixes the `5,521 s` mixed-tilt quadrature bottleneck (getting pooled `B=800` well under `100 s`, e.g., `< 60 s`)?
3. **Candid Direction Check (OR Publishability & Stopping Recourse)**:
   - Does the 630-run Phase-1 dataset show a clean path to beating `SHetKG`, `SAASBO-cMOO`, AND internal ablations (`Commit`, `Hom`, `Gauss`) cleanly across operational + synthetic benchmarks (e.g., via bin-conditional objective–constraint residual coupling / fixed mixed-tilt quadrature + clean unified screen + calibrated `lambda_t` / exploration–replication balance), **OR** is adaptive within-site stopping fundamentally mismatched to high-dimensional low-replication operational cases like `ED-Staff-24` and requiring a deeper reformulation of the finite-horizon allocation policy itself?
   - Please propose **≥ 2 distinct, concrete, mathematically principled candidate routes** with exact math, falsification criteria, and expected trade-offs on all 9 Phase-1 cells!
