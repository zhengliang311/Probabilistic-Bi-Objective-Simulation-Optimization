# Stage-2A-R3 Gate A Dual-Planner Certified Slurm-Lease Falsification Dossier (`SCAP-HetKG`)

- **Date**: 2026-12-29
- **Round**: 23 (`batch_023_scap_hetkg_r3_gate_a_slurm_falsification`)
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Audited R3 Build Commit**: `042b1ef` (`127/127` `pytest -W error`, `16/16` Lean 4.37.1, `N=800` combined `47.8s`, independent fresh `read-only` Codex `gpt-6.3-astra @ ultra` audit `batch_022/02_codex_audit.md`: **`P0_COUNT = 0`, `AUDIT_VERDICT = PASS`**)
- **Exact Verified Remote Core SHA-256s**:
  - **R3-Immediate (`SCAP_R3.patch` verbatim, `1,099` LOC)**: `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2` (POSIX `SCAP_R3_Checks.py` EXIT `0`)
  - **R3-Horizon (`SCAP_R3_Horizon.patch` verbatim, `1,100` LOC)**: `ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b` (POSIX `SCAP_R3_Horizon_Checks.py` EXIT `0`)
- **Pure Slurm-Lease Execution & Certificates (`slurm_node001/002/004/005/006`, dev seeds `100..104` strictly isolated; `300..319` 100% sealed)**:
  - Dual 1-item canaries (`t50611`, `t50612`): `2/2` done, `0` errors, both certificates `complete=True`.
  - Dual Gate A panels (`t50613..t50622` Immediate = `50` runs / `10` shards; `t50623..t50632` Horizon = `50` runs / `10` shards): **20/20 shards done, 0 failed, 0 cancelled in 20m34s**.
  - Both merge certificates (`MERGE_CERTIFICATE_GATE_A_R3_IMM.json`, `MERGE_CERTIFICATE_GATE_A_R3_HOR.json`): **`complete=True`, `50/50` valid items, `10/10` valid receipts, `0` errors**.
  - Wall time (30 full `SCAP-C` runs): **Immediate** mean `51.1s` (max `245.9s`), **Horizon** mean `39.4s` (max `166.5s`, faster because larger pair fraction reduced $n_{\text{unique}}$).

---

## 1. Gate A Full Side-by-Side Results (Immediate vs Horizon vs R2-A & Frozen Baselines)

Following `SCAP_R3_Review.md` §6.1 strictly, **we HELD Gate B (200 runs)** because neither planner passed all 6 Gate A hurdles yet — saving 200 runs while exposing massive breakthroughs AND two crystal-clear surgical defects.

### 1.1 Gate A Pass/Fail Scorecard (`SCAP-C`, Dev Seeds 100–104)

| Gate A Cell | Pre-Registered Hurdle | R2 `SCAP-A` | **R3-Immediate `SCAP-C`** | **R3-Horizon `SCAP-C`** | Status |
| :--- | :--- | ---: | ---: | ---: | :---: |
| **`HD-Spectral-30 B=500`** | `Arch >= .955, CVR <= .10` | `U +.4425, Rep .875, CVR .31` | `U +.5137, Rep .948, Arch .9546, CVR .021` (`-0.0004`!) | **`U +.5165, Rep .953, Arch .9596, CVR .006`** (`7` splits, `0` sing) | **HOR PASS** (tied `SHetKG +.5168`!) |
| **`Homo-Null-20 B=800`** | `CVR <= .10` | `U +.4609, Rep .949, CVR .09` | **`U +.5113, Rep .952, Arch .9721, CVR .013`** (`0` splits) | **`U +.5328, Rep .964, Arch .9794, CVR .000`** (`0` splits, `b=0`) | **BOTH PASS** (`+0.072` over R2-A!) |
| **`ED-Staff-24 B=300`** | `U >= .15, pos 5/5` | `U +.2124, HV .494, pos 5/5` | `U +.1784, HV .415, pos 4/5` (`s102` empty) | **`U +.1823, HV .561, pos 5/5`** (beats all 6 baselines!) | **HOR PASS** |
| **`HD-Nonlin-20 B=500`** | `Arch >= .980, CVR <= .10` | `U +.5524, Rep .947, CVR .14` | `U +.5667, Rep .957, Arch .9766, CVR .092` (`-0.0034`!) | `U +.5726, Rep .951, Arch .9627, CVR .049` (`0` sing) | **NEAR-PASS** (`Imm NoCross` hit **`Arch .9859`**!) |
| **`Het-RZDT2 B=300`** | `Rep >= .96, dual >= 4/5` | `U +.5209, Rep .964, dual 5/5` | `U +.4469, Rep .839, Arch .9595, dual 4/5` | `U +.4151, Rep .767, Arch .9650, dual 3/5, CVR .000` | **REGRESSION** (Archive `.965`!) |
| **`Microgrid-BESS-24 B=800`** | `U > 0, CVR <= .25, pos >= 4/5` | `U +.0007, HV .011, pos 3/5` | `U +.0048, HV .007, CVR .40, pos 3/5` (`2` empty!) | `U -.0064, HV .006, CVR .85, pos 2/5` (`2` empty!) | **FAIL** (stress `q=3.04`!) |
| **Causal `Full - NoCross`** | `> 0` (3 het cells, 15 pairs) | — | **`+0.02986`** (`min LOSO = +0.01927`, **5/5 folds > 0!**) | **`+0.02072`** (`min LOSO = +0.00633`, **5/5 folds > 0!**) | **BOTH PASS (2×–3× Gate C!)** |
| **6-Cell Mean vs R2-A** | `min LOSO > 0` (tie-break) | — | **`+0.00531`** (`min LOSO = +0.00253`, **5/5 folds > 0**) | `+0.00385` (`min LOSO = -0.00112`) | **IMM LEADS** |

### 1.2 Decisive Causal & Mechanism Telemetry (`SCAP-C` vs `SCAP-C-NoCrossSiteVar`)
- **Hostile-Referee `NoCrossSiteVar` Causal Gain ALREADY CRUSHES Gate C (`>= +0.010`)**:
  - **Immediate**: `HD-Nonlin-500` `+0.5667 vs +0.5581` (`+0.0086`), `HD-Spectral-500` `+0.5137 vs +0.4476` (**`+0.0661`**), `Microgrid-800` `+0.0048 vs -0.0102` (**`+0.0150`**), `Homo-Null-800` `+0.5113 vs +0.4794` (`+0.0319`). 3-het mean **`+0.0299`**, 4-cell mean **`+0.0304`**, all 5 LOSO folds `[+0.0193, +0.0307, +0.0362, +0.0394, +0.0238]`.
  - **Horizon**: `HD-Nonlin-500` `+0.5726 vs +0.5501` (`+0.0225`), `HD-Spectral-500` `+0.5165 vs +0.4746` (**`+0.0419`**), `Microgrid-800` `-0.0064 vs -0.0041` (`-0.0023`), `Homo-Null-800` `+0.5328 vs +0.4623` (`+0.0705`). 3-het mean **`+0.0207`**, 4-cell mean **`+0.0332`**, all 5 LOSO folds positive.
- **Infeasible Singletons**: Dropped to **`0.00 / run`** across all 30 Horizon runs (`0` on `Nonlin-500`, `0` on `Spectral-500`, `0` on `Homo-Null-800`, `0` on `RZDT2-300`), and **`0.25 / run`** on Immediate (`0` on `Spectral-500`, `0` on `Homo-Null-800`).
- **Null Splits & Mixture Identity**: `0 / 5` splits on `Homo-Null-20 B=800` for BOTH planners; `max_mix_loss_identity_err <= 9.09e-13`; `max_slate_size <= 63` (`59` Imm, `63` Hor — zero bit-62 overflow!).
- **Active Non-Null Splits**: Horizon triggered **`7` splits across `5/5` `HD-Spectral-30 B=500` runs** (`1, 2, 2, 1, 1`) and `5/5` `Het-RZDT2 B=300` runs; Immediate triggered `2` on `Nonlin-500`, `2` on `Spectral-500`, `4` on `ED-300`, `3` on `RZDT2-300`.

---

## 2. Exact Forensic Autopsy of the ONLY Two Remaining Failure Mechanisms

We ran exact post-trajectory autopsies (`inspect_gate_a.py`, `forensic_gate_a_details.py`) on the failing Gate A seeds (`Microgrid-800 s100 & s103`, `Het-RZDT2-300 s104`, `ED-300 s102`, `Nonlin-500 s103`). Every failure reduces cleanly to **TWO coupled mechanisms**:

### Defect 1 — Empirical Stress `q` Blow-Up (`q = 2.93–3.04`) & 82-Nat Laplace-Floor Weight Artifact Destroying `Microgrid-BESS-24 B=800`
On `Microgrid-BESS-24 B=800 SCAP-C (Imm)`:
- Seeds `s101 (+0.0063, CVR 0.00)`, `s102 (+0.0108, CVR 0.00)`, `s104 (+0.0068, CVR 0.00)` all had **0.000 CVR**, while **`s100` and `s103` returned EMPTY REPORTS (`n_rep = 0, U = 0.000, CVR = 1.000`)**.
- Exact terminal autopsy of **`s100`**:
  - `Event`: `z = 1.645`, **`q = 3.036`** computed from ONLY **`n_resid = 120`** singletons (`680/800` calls were `r = 2` pairs and discarded!): `open` singletons (`n = 76`) had **`q95 = 3.324`** (driven by GP mean extrapolation error on unvisited nonlinear cliffs!), vs `repeat` singletons (`n = 44`) `q95 = 2.816`.
  - `Losses = [323.42, 241.46]` (`82 nats` gap -> **`w_T = 1.0000`**): Why did `tt` beat `tg` by `82 nats`? Because `tg` clips at `1e-12` (`-log(1e-12) = 27.6 nats` per surprise exceedance on unvisited openings!), whereas `tt = (tg + count)/(1 + m)` has an implicit **`1/(1 + m) = 1/121 = 0.0083`** Laplace smoothing floor (`-log(0.0083) = 4.8 nats`!). That `82`-nat floor artifact forces `w_T = 1.0` and applies `q = 3.036` globally to ALL paid sites — crushing **`32` sites with `pG >= 0.75` (`max pG = 1.0000`)** down to **`0` sites (`max pQ = 0.0732`)**!
- **Exact OOS Counterfactual on the Frozen Terminal `s100` & `s103` Archives**:

| Threshold on Exact Terminal `SCAP-C (Imm)` Archive | **`s100` (`n_rep`, OOS `U_cov`, `HV`, `CVR`)** | **`s103` (`n_rep`, OOS `U_cov`, `HV`, `CVR`)** |
| :--- | :--- | :--- |
| `pG (z = 1.645)` | `n=5, U=+0.01440, HV=0.02153, CVR=0.200` | `n=2, U=+0.00429, HV=0.00749, CVR=0.500` |
| **`q = 2.00`** | **`n=4, U=+0.01450, HV=0.02168, CVR=0.000`** | **`n=1, U=+0.00549, HV=0.00821, CVR=0.000`** |
| **`q = 2.20`** | **`n=4, U=+0.01375, HV=0.02055, CVR=0.000`** | **`n=1, U=+0.00538, HV=0.00804, CVR=0.000`** |
| `q = 2.40` | `n=3, U=+0.01321, HV=0.01975, CVR=0.333` | `n=0, U=+0.00000, HV=0.00000, CVR=1.000` |
| **Actual `q = 3.036 / 2.929`** | **`n=0, U=+0.00000, HV=0.00000, CVR=1.000`** | **`n=0, U=+0.00000, HV=0.00000, CVR=1.000`** |

At `q = 2.0–2.2`, **ALL 5/5 `Microgrid-BESS-24 B=800` seeds achieve positive HV and `0.000` CVR** (5-seed mean `U = +0.0088`, even *before* recovering the `369–422` wasted repeat calls caused online by `q = 3.04` holding `p < 0.75`!).

### Defect 2 — Massive `r = 2` Pair Over-Expenditure (`pairs = 125–224`) Starving Exploration & Blocking Island 1 on `Het-RZDT2 B=300` & `HD-Nonlin-20 B=500`
Look at the exact pair & repeat call counts across Gate A:
- **`Het-RZDT2 B=300`**:
  - Immediate `SCAP-C`: **`pairs = 125–133`** (`250–266 / 300` calls are `r = 2` pairs -> `n_unique = 79` on `s104`!), `repeat calls = 165.2 / 300` (**55% of budget!**).
  - Exact autopsy on **`s104`** (`w_T = 0.0` pure Gaussian! `splits = 0`, `axes2 = [2, 3, 0, 1]`):
    - `Island 1 (f1 < 0.5, feasible)`: **`27` feasible sites visited**, `med_n = 4.0`, `med_mu_g = -0.202` (vs `true_g = -0.210`), `med_sv = 0.1268` (vs `true_sv = 0.1108` — slight upward linear overshoot with `splits = 0`!), `med_sd_g = 0.0357`, yielding **`0/27` with `p >= 0.75`, `max_p = 0.7480` (0.0020 below `0.75`!!)**!
    - `Island 2 (f1 >= 0.5, feasible)`: `10` feasible sites visited, `9/10` with `p >= 0.75`, `med_sv = 0.0173` (vs `true_sv = 0.0223`).
  - Horizon `SCAP-C`: `Archive HVr = 0.9650`, `splits = 5/5` runs, `CVR = 0.000`, yet `Report HVr = 0.7668` (`s100 = 0.459, s104 = 0.499`, `3/5` dual-island!).
- **`HD-Nonlin-20 B=500`**:
  - `SCAP-C-NoCrossSiteVar` (Immediate) spent only **`59.8` repeat calls** and **ALREADY PASSED Gate A's archive hurdle (`Archive HVr = 0.9859 >= 0.980`, matching `SHetKG 0.986`!!)**!
  - Full `SCAP-C` spent **`127.4` (Imm) / `173.4` (Hor) repeat calls (`pairs = 175` on Hor -> `350/500` calls in pairs!!)**, reducing unique exploration so `Archive HVr` dropped slightly to `0.9766` (Imm, `-0.0034` from `0.980`) / `0.9627` (Hor)!
- **`HD-Spectral-30 B=500` (Horizon)**: **`pairs = 215–224`** (`430–448 / 500` calls were `r = 2` pairs — leaving ONLY `~26–40` singletons in the ENTIRE 500-call run!). Notice why `Plan.gradient` chose `r = 2` pairs almost EVERY single step in `SCAP-C`: standardized linear features (`units = sqrt(12)` or `sqrt(12d)`) give large `var.log_cov` (`L`), so the pair-variance-reduction term `.5 * (w * t**2) @ (L*L)` in `Plan.gradient` dominates singletons on nearly every step, converting `70–88%` of all online calls into `r = 2` pairs (which ALSO starves `Event.resid` of singletons!)!

---

## 3. Targeted Questions for `6.3 Astra Pro` (Max) — Surgical R3.1 Patch (`<= 1,100` Core LOC) to Sweep Gate A -> Gate B -> Stage-2B

We are **millimeters** from sweeping Gate A and advancing straight to Gate B (200 runs) + Stage-2B:
- `HD-Spectral-30 B=500`, `Homo-Null-20 B=800`, `ED-Staff-24 B=300`, and **Hostile-Referee `Full - NoCrossSiteVar` (`+0.0299`, `min LOSO +0.0193`)** are ALREADY winning decisively!
- Please provide a surgical, theoretically clean **R3.1** design (strictly `<= 1,100` core physical LOC, zero cheating, zero benchmark branching, full Theorems 1–4 + Lean 4.37.1 preservation) addressing:

1. **Fixing `Event` Tail Calibration (`q` blow-up & 82-nat floor artifact)**:
   - How should `Event` avoid mixing unvisited GP-extrapolation outliers (`open q95 = 3.32`) and singleton starvation (`n_resid = 30–120` because `70–88%` of calls are `r = 2` pairs) into `q` — e.g.:
     - **(a)** Using the **first draw `Y[0]`** of EVERY block (still 100% predictable before the block with zero pair-spread leakage in `NoCrossSiteVar`, tripling `n_resid` from `120` to `400+`!) OR restricting/separating paid vs open innovations?
     - **(b)** Eliminating the **`1e-12` vs `1/(1+m)` Laplace-floor asymmetry** in `Event._scores` (e.g., scoring `tt` using the actual shifted-quantile Gaussian predictive probability `gaussian(..., critical=q)` or matching smoothing floors so `w_T` ONLY activates when true tail risk genuinely exceeds Gaussian — never from an `82`-nat clip artifact!)?
     - **(c)** Shrinking/bounding the empirical tail quantile (or computing `q` from the physical standardized residual $(G - m)/d$ with proper finite-sample shrinkage toward `z`, preventing `q = 3.04` from wiping out `Microgrid` while keeping `CVR <= 0.10–0.25`)?
2. **Fixing Pair Over-Expenditure (`pairs = 125–224`) & Recovering `Het-RZDT2 B=300` (`>= 0.96, 5/5`) + `HD-Nonlin-500` (`Arch >= 0.985`)**:
   - Why did standardized `SCAP-C` make `Plan.greedy` spend `70%–88%` of all calls on `r = 2` pairs (`126/156` actions on `Het-RZDT2`, `220/250` on `HD-Spectral-30`, `369–422` repeat calls on `Microgrid-800`)? Look specifically at `var.log_cov` / `Plan.gradient` (`2*mean + .5*(w*t^2)@(L*L)` vs per-call normalization — wait: in `Plan.greedy`, `pairs` divides by 2, yet `.5*(w*t^2)@(L*L)` still wins almost every time because `L` is large!). How do we calibrate `L` (or `SCAP-C`'s prior / variance uncertainty scaling) AND/OR recover Island 1 on `Het-RZDT2 B=300` (`max_p = 0.7480`) without losing the massive `+0.0299` `Full - NoCrossSiteVar` causal gain and `HD-Spectral-30` (`+0.5165, CVR 0.006`) breakthrough?
3. **Planner Selection (`Immediate` vs `Horizon`)**:
   - Notice **Horizon** passed `3/6` Gate A cells (`Spectral-500`, `Homo-Null-800 +0.5328 CVR 0.000`, `ED-300 5/5 pos`), ran faster (`39.4s` vs `51.1s`), had `0.00` infeasible singletons across all 30 runs, and triggered `7` splits on `Spectral-500`, whereas **Immediate** had better `Microgrid-800` (`+0.0048` vs `-0.0064`), better `Nonlin-500 Arch` (`0.9766` vs `0.9627`), better `RZDT2` (`0.839` vs `0.767`), and positive `min LOSO` vs R2-A (`+0.00253` vs `-0.00112`) + higher `Full - NoCross` (`+0.0299` vs `+0.0207`). Which single planner should carry R3.1 (or should we test one unified R3.1 patch on Gate A)?
4. **If ready, attach the recommended unified diff (`SCAP_R3_1.patch` against `042b1ef` or `864bdb4`, strictly `<= 1,100` core LOC) + deterministic checks + Gate A/B contract!**
