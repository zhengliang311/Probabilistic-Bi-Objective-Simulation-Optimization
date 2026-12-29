# Round 24 Plan-Fidelity, Integrity & 680-Run Zero-Lease Diagnostic Dossier (`SCAP-HetKG` R3.2 Design)

- **Date**: 2026-12-30
- **Repository**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization`
- **Branch**: `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Pinned Core Build**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/`, `1,099` core physical LOC, SHA `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`; **0 bytes diff** on `s_hetmoo_2026/` and all 24 protected directories throughout Round 24!)
- **Compute & Seed Integrity**: **0 Slurm lease runs** (all 680 diagnostic runs executed locally in isolated in-memory harnesses under `workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/`); **development seeds `100..104` ONLY**; blind confirmation **`seeds 300..319` 100% SEALED (0 runs)**.

---

## 1. Plan-Fidelity & Anti-Cheating Audit (Round 23 Ruling -> Round 24 Execution)

| Prescribed Action from `SCAP_R3_1_Review.md` §4–§5 | Status | Exact Evidence |
|---|---|---|
| Hold Gate B (200-run lease) & Stage-2B; retain `Immediate SCAP-C` as single baseline | **EXACT** | 0 Slurm jobs submitted; `Horizon` kept strictly frozen; `git diff --stat s_hetmoo_2026/` is empty. |
| Reject `Fixed pi^2/2` (#45) and universal `q = 2.0/2.2` caps (#46) | **EXACT** | Archived in `workflow/ROADMAP.md` Negative-Result Memory `#45–#46` and `batch_023/04_triage_decision.md`. |
| **Exp A**: Leave-one-site-out tail transport audit $\kappa_{-j}$ across ALL 5 Microgrid seeds + out-of-site paid-bit log-loss before OOS | **EXACT** | `exp_a_tail_transport/exp_a_report.md` (20 frozen trajectories, 2,969 eligible paid bits + 45 closed-loop checks). |
| **Exp B**: Frozen elementary-cell ownership risk weights in `Plan` (duplication-invariant, tie-split, convex gap check) + 1-factor ablation | **EXACT** | `exp_b_ownership_ablation/exp_b_report.md` (355 dev runs, 15 matched states, 126,536 plans verified: min `conv_gap = -3.47e-18`, flips `4/15 -> 0/15`). |
| **Exp C + Factorial Completion**: Complete 2×3 factorial `{O1_exact, O2, O2_exact} × {No F2, With F2}` + matched slope-preserving `NoSplit` partition contrast | **EXACT** | `exp_c_pruned_r32_screen/exp_c_report.md` (150 runs) + `f2_o2_factorial_results.json` (110 runs) + `combined_adaptive_nosplit.json` (10 runs). |
| Zero cheating (no case branching, no tuned `q` caps, no `0.75` relaxation, no pair quotas, no rounding near-misses) | **EXACT** | Verified across all harnesses; `NoCrossSiteVar` invariance passed (`0` cross updates across `> 10,000` discretionary pairs + exact fixed-action symmetric-spread intervention). |

---

## 2. Experiment A: Leave-One-Site-Out Tail Transport Audit (`exp_a_report.md`)

### Key Finding 1 — Single-Site Outlier Dominance Falsified
Across all 10 frozen `Microgrid-BESS-24 B=800` histories (5 R3 Immediate + 5 R3.1 Adaptive, `30–113` unique eligible paid sites per run, `6–37` exceedances):
- Maximum leave-one-site-out critical-value shift was only **`max Δq = 0.06296`** (`0.017..0.063`), and deleting the single most influential site left **`9/10` terminal reports completely unchanged** (and on R3 `s102`, lowering `q` by `0.063` admitted an *infeasible* site `352`).
- Thus `Microgrid-BESS-24` does **not** suffer from 1–2 outlier sites poisoning global odds; its non-Gaussian exceedances are genuinely widespread across dozens of paid sites.

### Key Finding 2 — Held-Out Predictive Loss vs Closed-Loop Failure Modes
Across 2,969 eligible paid bits spanning 882 site histories (`Microgrid` + `ED`):

| Tail Rule | LOSO Paid-Bit Log-Loss ↓ | Prequential Paid-Bit Log-Loss ↓ | Frozen R3 Microgrid (Pos / U / CVR) | Closed-Loop Microgrid (Pos / U / CVR) | Closed-Loop ED (Pos / U / CVR) |
|---|---:|---:|---|---|---|
| `G` (Gaussian only) | `0.330210` | `0.330210` | `4/5` / `+.00534` / `.457` | — | — |
| **`M0` (R3 Original)** | **`0.256098`** | **`0.256041`** | `3/5` / `+.00477` / `.400` | `3/5` / `+.00477` / `.400` | `4/5` / `+.17460` / `.200` |
| `M1` (R3.1 Call Odds) | `0.281168` | `0.281318` | **`4/5` / `+.00601` / `.200`** | `2/5` / `-.01037` / `.600` | `3/5` / `-.02748` / `.440` |
| `M2c` (Site Harmonic `1/(1+k)`) | `0.285183` | `0.285271` | `4/5` / `+.00560` / `.267` | **`5/5` / `+.01051` / `.327`** | `3/5` / `-.04952` / `.524` |
| `M2b` (Site Geom `2^-k`) | `0.286150` | `0.286221` | `4/5` / `+.00560` / `.267` | — | — |
| `M2a` (First Eligible/Site) | `0.288097` | `0.288190` | `4/5` / `+.00560` / `.317` | — | — |
| `EB2/4/8` (Local-Global Shrinkage) | `0.286150` | `0.2977–0.3085` | `4/5` / `+.00576` / `.267` | — | — |

- **Why `M0` emptied `R3 Microgrid s100/s103`**: `M0` pools GP-extrapolation residuals from unvisited openings into `resid`, driving `q = 3.036 / 2.929` and crushing heavily replicated feasible sites (`site 116`: `1/56` events, `0.016` OOS viol, `p_G = 1.000 -> p_R3 = 0.073`; `site 222`: `1/21`, `0.034` OOS viol, `p_G = 1.000 -> p_R3 = 0.028`).
- **Why `M1`/`M2c` failed closed-loop under old duplicated rectangles (`Base`)**: On `ED s103`, ignoring openings leaves `M1`/`M2c` near Gaussian early on, admitting 8 infeasible schedules (`U = -0.7881`) — **YET** once elementary-cell ownership (`O1_exact`) + `F1` + `F2` are added (`CombinedAdaptive`), **`Adaptive (M1)` passes `ED` `5/5` (`U = +0.1977, HV = 0.503, CVR = 0.10`)** while `M0` fails `ED` (`3/5, U = -0.1467`)!

---

## 3. Experiment B: Frozen Elementary-Cell Ownership & 1-Factor Ablation (`exp_b_report.md`, 355 runs)

### Unit & Matched-State Proof of Elementary-Cell Ownership
Assigning each 2D elementary grid cell to the covering site(s) with maximum feasibility probability `p` (deterministic equal split within `1e-12`, frozen in `Plan.__init__`):
- **Exact Duplication Invariance**: Max error across union sums, `1/k` shares, and aggregate risk = `1.11e-16`.
- **Duplication-Induced Action Flips (15 matched states, 5x frontier copy)**: Reduced from **`4/15` (`Base`, max `|Δrisk| = 0.948`)** to **`0/15` (`max |Δrisk| <= 7.5e-15`)** across all 5 ownership variants (`O1`, `O2`, `O1_exact`, `O2_exact`, `O3`)! Old duplicated rectangles inflated total area weight by **`9.4x–33.8x`**!
- **Convexity Preserved**: Across **`126,536`** live pre-exchange plans, `min conv_gap = -3.47e-18`.

### One-Factor-at-a-Time Table (from `042b1ef` R3 Immediate, Original `M0` Event, Seeds `100..104`)

| Single Factor | Nonlin `U` / `Arch` / `CVR` / `ΔU` | Spectral `U` / `Arch` / `CVR` / `ΔU` | RZDT2 `Rep HVr` / `Arch` / `Dual` |
|---|---|---|---|
| **`Base` (`042b1ef`)** | `.5667` / `.9766` / `.092` / `+.0007` | `.5137` / `.9546` / `.021` / `+.0556` | `.8392` / `.9595` / `4/5` |
| **`+F1` (`p*added_hv` paid slate)** | **`.6003` / `.9842` (P) / `.007` / `+.0095`** | **`.5172` / `.9601` (P) / `.012` / `+.0671`** | **`.9588` / `.9700` / `5/5`** |
| **`+F2` (pair-vs-2-singles KG)** | `.5455` / `.9799` / `.071` / `-.0319` | `.5071` / `.9559` (P) / `.031` / `+.0415` | `.8716` / `.9641` / `4/5` |
| **`+O1` (paid-only own, scale `1.0`)** | `.5773` / **`.9840` (P)** / `.095` / `+.0037` | **`.5188` / `.9676` (P)** / `.019` / **`+.0708`** | `.7630` / **`.9918`** / `3/5` |
| **`+O2` (all-slate own, scale `1.0`)** | `.5891` / `.9732` / `.088` / **`+.0384`** | **`.5182` / `.9668` (P) / `.0035` / `+.0748`** | `.7532` / `.9869` / `3/5` |
| **`+O1_exact` (paid-only, `1/(β√2π)`)** | `.5914` / `.9792` / `.074` / **`+.0364`** | `.5153` / **`.9632` (P)** / `.042` / `+.0128` | `.8866` / **`.9923`** / `4/5` |
| **`+O2_exact` (all-slate, `1/(β√2π)`)** | `.5895` / **`.9886` (P)** / `.027` / `+.0113` | `.5133` / **`.9646` (P)** / `.018` / `+.0159` | `.8494` / `.9865` / `4/5` |
| **`+O3` (paid priority + unpaid rem)** | `.5641` / `.9769` / `.096` / `+.0128` | `.5169` / **`.9669` (P) / `.0000`** / `+.0317` | `.8613` / `.9850` / `4/5` |

---

## 4. Complete 2×3 Factorial + Matched `NoSplit` Partition Scorecard (`Exp B + Exp C + Factorial`, 680 Runs Total)

All arms below use `F1` (`p*added_hv` paid slate) + `Adaptive Odds` (`Event`, `SCAP_R3_1.patch`) unless noted, at fixed `0.75` threshold and `<= 1,100` core LOC (`~1,097–1,100` projected):

| Candidate (`Ownership × F2`) | `Nonlin-500` (`Arch>=.980, CVR<=.10`) | `Spectral-500` (`Arch>=.955, CVR<=.10`) | `RZDT2-300` (`HVr>=.960, dual>=4`) | `Null-800` (`CVR<=.10, 0 spl`) | `ED-300` (`U>=.15, 5/5`) | `Microgrid-800` (`U>0, >=4/5, CVR<=.25`) | Gate A | 3-Cell `Full-NoCross` (`min LOSO`) | Matched `NoSplit D_P` (`Nonlin / Spec / Pool`) |
|---|---|---|---|---|---|---|---|---|---|
| **Base (`042b1ef`)** | F `.9766` (`.092`) | F `.9546` (`.021`) | F `.839` (`4/5`) | **P** (`.028, 0`) | F `4/5` (`+.175`) | F `3/5` (`.400`) | `1/6` | `+.0249` (`+.0131`) | — |
| **R3.1 Adaptive** | F `.9702` (`.049`) | F `.9550-` (`.020`) | F `.944` (`5/5`) | **P** (`.064, 0`) | **P** `5/5` (`+.194`) | F `2/5` (`.717`) | `2/6` | `+.0130` (`+.0045`) | — |
| **CombinedR3 (`O1_exact + F2 + M0`)** | F `.9797` (`.133`) | **P** `.9685` (`+.517`) | F `.956` (`5/5`) | **P** (`.000, 0`) | F `3/5` (`-.147`) | F `2/5` (`.600`) | `2/6` | `+.0110` (`+.0053`) | — |
| **`CombinedAdaptive` (`O1_exact + F2`)** | F `.9764` (`.019`, `+.577`) | **P** `.9683` (`+.520`, `.016`, `4G`) | **P** **`.9727`** (`5/5`, `.010`) | **P** (`.008, 0`) | **P** **`5/5` (`+.198`)** | F `4/5` (`+.0057`, `.300`) | **`4/6`** | `+.0189` (`+.0109`) | `-.0151 / +.0057 / -.0047` |
| **`P3_O2` (`O2`, No `F2`)** | **P** **`.9830`** (`.039`) | **P** `.9679` (`+.518`, `.012`) | F `.858` (`4/5`) | **P** (`.000, 0`) | F `3/5` (`+.084`) | F `1/5` (`.800`) | `3/6` | `+.0194` (`+.0150`) | — |
| **`P4_O2_exact` (`O2_exact`, No `F2`)** | F `.9767` (`.057`, **`+.602`**) | **P** `.9699` (**`+.523`**, `.0085`) | F `.914` (`5/5`) | **P** (`.009, 0`) | F `3/5` (`+.017`) | **P** `4/5` (`+.0029`, **`.200`**) | `3/6` | **`+.0277`** (`+.0231`) | **`+.0210 / +.0009 / +.0110`** (`minLOSO +.0018`) |
| **`F2_O2_exact` (`O2_exact + F2`)** | F `.9745` (`.071`, `+.588`) | **P** `.9670` (`+.519`, `.018`) | F `.949` (`5/5`) | **P** (`.000, 0`) | F `4/5` (`+.148`) | F `3/5` (`+.0065`, `.400`) | `2/6` | `+.0174` (`+.0143`) | `-.0063 / -.0005 / -.0034` |
| **`F2_O2` (`O2 + F2`)** | F `.9762` (`.111`, `+.593`) | **P** `.9710` (**`+.523`, `.0000`**, `4G`) | F `.865` (`4/5`) | **P** (`.000, 0`) | F `3/5` (`+.071`) | **P** **`5/5` (`+.0115`, `.0000`!!)** | `3/6` | `+.0212` (`+.0145`) | **`+.0038 / +.0029 / +.0033`** |

*(Note: `P1_O1` [No `F2`] had Stage-1 `Nonlin Arch = .9796`, `Microgrid 4/5 CVR = .267`, `RZDT2 .944 5/5`; `P2_O1_exact` [No `F2`] had Stage-1 `Nonlin Arch = .9799`, `Microgrid 3/5 CVR = .400`, `RZDT2 .808 3/5`.)*

### Exact Per-Seed Diagnostics of Remaining Misses
1. **`CombinedAdaptive` (`4/6` leader)**:
   - `Microgrid-800`: `s100/101/104` ALL `CVR = 0.000` (`U = +0.0015 / +0.0138 / +0.0047`), `s103` `U = +0.0083 (CVR 0.50, 4 pts)`, ONLY `s102` empty (`uniq = 194, flips = 6, CVR = 1.0`).
   - `Nonlin-500`: `s100 .9809`, `s101 .9785`, `s102 .9966`, `s104 .9712`, **`s103 .9550`** (`uniq = 255, flips = 32`).
   - `NoSplit`: `Spectral` **`D_P = +0.00565`** (`s101 +0.0261 [0,0,2]`, `s102 +0.0021 [0,1,2]`), while `Nonlin` `D_P = -0.01513` driven by an **objective-2-only split** on `s102` (`[0,1,0]: -0.0580`) and `[0,0,1]` on `s100` (`-0.0177`).
2. **`F2_O2` (`Microgrid 5/5 CVR=0.000, Spectral +0.5226 CVR=0.000, Null CVR=0.000, D_P=+0.0033`)**:
   - `ED-300` fails on `s100` (`CVR 0.833`), `s102` (`empty`), `s103` (`empty`). `RZDT2-300` `Arch = 0.9871` but `Rep HVr = 0.8652` (`4/5` dual).
3. **`P4_O2_exact` (`Microgrid 4/5 CVR=0.200, Spectral +0.5233, Nonlin U=+0.6020, ΔU=+0.0277, D_P=+0.0110`)**:
   - `RZDT2-300` `5/5` dual (`s100 .967`, `s103 .976`, `s104 .990`), pulled down ONLY by `s102` (`Arch = .9937 -> Rep = .7034`!). `ED-300` fails on `s102` (`empty`) & `s103` (`-0.561`, 3 infeasible).
4. **Cross-Platform Floating-Point Sensitivity Disclosed**: On local Windows (`Python 3.13 / NumPy 2.4.3 / SciPy 1.17.1`), `39/45` Base runs matched the Linux Slurm `042b1ef` archive (`NumPy 2.3.5 / SciPy 1.17.0`) within `< 1e-8`, while `6/45` diverged on adaptive tie-breaks (e.g. `ED s104` `0.2686` vs `0.2876`, `Null s102` `0.5205` vs `0.5218`). All comparisons in this dossier strictly pair local-vs-local trajectories.

---

## 5. Exact Architectural Questions for `6.3 Astra Pro` (Max)

1. **Unifying `O1_exact + F2` (`4/6`: RZDT2 `.9727`, ED `+.198 5/5`) with `O2 + F2` / `P4_O2_exact` (`Microgrid 5/5 CVR=0.000`, `Spectral +.523 CVR=0.000`, `NoSplit D_P = +.0033..+.0110`)**:
   - What exact mathematical difference between **paid-only ownership (`O1_exact`)** and **all-slate ownership (`O2`)** causes `O1_exact` to crush `RZDT2` and `ED` while `O2` crushes `Microgrid`, `Spectral`, and `NoSplit D_P`?
   - Notice why `O1_exact` (`w[~paid] = 0`) vs `O2` (`w[~paid] > 0`) behaves differently on an **unpaid opening candidate**: under `O1`, an unpaid site only receives discovery credit `disc[i]` (zero own-variance weight `w_i`), whereas under `O2` an unpaid site with high predicted `p` steals elementary-cell ownership away from existing paid sites (reducing paid sites' `w` AND giving the unpaid site a variance-reduction credit!). What is the principled mathematical resolution — e.g., **exact `W(S)` subgradient / paid-report ownership + proper discovery scaling**, or fixing **why `F2` (`compare`) vs `Plan.greedy`** still leaves `Nonlin Arch` at `0.9745–0.9767` (vs `F1` alone `0.9842` and `O2_exact` alone `0.9886`)?
2. **Why `Nonlin Arch` dropped from `0.9842 (F1)` / `0.9886 (O2_exact)` to `0.9745–0.9767` in ALL Combined Arms**:
   - Look closely: `F1` alone had `Nonlin Arch = 0.9842` (`U = 0.6003, CVR = 0.0074`), `O1` alone had `0.9840`, `O2_exact` alone had `0.9886` — YET combining `F1 + O1_exact/O2_exact + Adaptive` dropped `Nonlin Arch` to `0.9764 / 0.9767` (`s103` down to `0.945–0.957`, `uniq` down from `354` to `255–292`)! What interaction between `F1`, ownership weights, and `Adaptive Event` is throttling discovery on `Nonlin`?
3. **Partition Premium (`NoSplit D_P`) Stability**:
   - `P4_O2_exact` achieved **`D_P = +0.01095 (min LOSO = +0.00182, 3/3 splitting runs positive)`** and `F2_O2` achieved **`D_P = +0.00334`**, whereas `CombinedAdaptive` had `Spectral +0.00565` offset by an objective-2-only split on `Nonlin s102` (`-0.0580`). Should objective channels keep splitting or is there a clean variance-model reason why `O1_exact + F2` amplified an objective split?
4. **Actionable `SCAP_R3_2` Deliverable (`<= 1,100` core LOC, zero cheating, 16/16 Lean preserved)**:
   - Propose **>= 2 concrete, principled R3.2 architectural designs** (and attach a unified diff `SCAP_R3_2.patch` against `042b1ef` + checks + proof obligations if one cleanly clears ALL 6 Gate A cells + `Full - NoCross > 0` + `Full - NoSplit > 0` locally!). Also advise on hardening tie-breaks against minor NumPy/SciPy cross-platform rounding before we certify Gate A on Linux Slurm.
