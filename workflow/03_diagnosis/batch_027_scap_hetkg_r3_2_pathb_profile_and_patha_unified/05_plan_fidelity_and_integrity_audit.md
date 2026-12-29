# Round 27 Plan-Fidelity, Integrity & Dual-Falsification Dossier — Protocol B (`ContQ` Profile) & Protocol A (`Path A` Untuned Screen)

- **Date**: 2026-12-30
- **Repository & Branch**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` · branch `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Pre-Run Protocol Registration Commit (Zero Results)**: **`86791f4`** (`workflow/03_diagnosis/batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified/01_round27_predeclared_protocols.md`, pushed strictly BEFORE execution!)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Compute & Isolation**: Local CPU (`OMP_NUM_THREADS=1`, 5 workers), dev seeds `100..104` only, **0 Slurm jobs**, confirmation seeds **`300..319` 100% sealed**, original `batch_026/exp_cont/part2_contq_results.json` byte-identical to `86791f4`.
- **Headline Verdict**: **BOTH LONG-HORIZON CONTINUATION ARCHITECTURES DECISIVELY FALSIFIED** — Protocol B proved `ContQ_HalfHorizon` drops to **`4/6`** (fails `Nonlin Arch 0.9759, 0` G-splits), halves `D_X` (`+0.0293 -> +0.0112`), and inverts `D_P` negative (`-0.000109`, `min LOSO -0.000645`); Protocol A stopped immediately at **`Stage A1a`** (`ED-Staff-24` collapsed to **`U = +0.026165, 4/5 pos, CVR = 0.240, s104 = -0.4873`**, with `76.1%` full-depth `H//2` selections). **`c64` (`DP4c_K2_64Anti`, `1,099` LOC) remains the clear single best reference architecture (`5/6` Gate A, `D_X = +.02841`, `D_P = +.00263`).**

---

## 1. Plan-Fidelity & Integrity Matrix (Resolving All Round 26 P1/P2 Provenance Items)

| Requirement (`SCAP_Round26_AE_Review.md` §§4–6) | Status | Verified Receipt |
| :--- | :--- | :--- |
| **Separate Pre-Run Commit Before Any Execution** | **EXACT** | Commit **`86791f4`** pushed `01_round27_predeclared_protocols.md` (with frozen SHA manifests, estimands, and hard stop rules) strictly before launching Codex (`exp_pathb_*` and `exp_patha_*` did not exist at `86791f4`). |
| **Protocol B Non-Releasing Descriptive Profile (`ContQ`)** | **EXACT** | Manifest SHA `5bfaf2059928...` (`1,100` LOC) asserted; `45` incremental runs executed in isolated `exp_pathb_contq_profile/`; `batch_026/exp_cont/part2_contq_results.json` untouched (`part2_passed=false`, `part3_executed=false`); same-platform Windows `c64` comparison + per-row environment & action-sequence SHA-256 recorded. |
| **Protocol A Untuned `ED`-First Sequential Screen (`Path A`)** | **EXACT** | Verbatim `R26_PathA.py`, manifest SHA `9a64440f4b22...` (`1,100` LOC), `7/7` fixed-action `NoCross` PASS, `39/39` budget conservation, `2.78e-17` anchor error, `-5.55e-17` min centered score, RNG isolation verified. Hard stop enforced at `A1a` (`ED U = +0.0262 < 0.17` and `< 0.15`, `4/5 pos`); `A1b` (`RZDT2`) and `A2` (`45` runs) withheld (`0` runs). |
| **Zero Cheating / Zero Protected Edits / Zero Slurm** | **EXACT** | `git diff --stat s_hetmoo_2026/` empty; `0` Slurm jobs; `seeds 300..319` sealed; `2,544/2,544` `ContQ NoCross` pair checks had `0.0` off-site L1 drift; `4/4` zero-split `ContQ` histories matched `NoSplit` identically. |

---

## 2. Protocol B Results: Frozen `ContQ_HalfHorizon` Descriptive Profile vs Same-Platform Windows `c64`

| Cell (`s100..104`) | `ContQ` (`U`, `HV/HVr`, `Arch`, `CVR`, `G`) | Windows `c64` (`U`, `HV/HVr`, `Arch`, `CVR`, `G`) | `ContQ` Gate | `c64` Gate |
| :--- | :--- | :--- | :---: | :---: |
| **`Microgrid-800`** | `+.00882`, `.0132`, `—`, `.000`, `5/5`, `1G` | `+.01111`, `.0166`, `—`, `.000`, `5/5`, `0G` | PASS | PASS |
| **`Het-RZDT2-300`** | `+.51721`, `.95854`, `.9868`, `.032`, `5/5 dual`, `0G` | `+.46031`, `.85331`, `.9828`, `.032`, `4/5 dual`, `0G` | **FAIL** | **FAIL** |
| **`HD-Nonlin-500`** | `+.58958`, `.96409`, **`.97591`**, `.020`, `0G` | `+.59450`, `.97788`, **`.98628`**, `.046`, `3G` | **FAIL** | **PASS** |
| **`HD-Spectral-500`** | `+.51753`, `.95480`, `.96584`, `.019`, `5G` | `+.51900`, `.95878`, `.96765`, `.003`, `5G` | PASS | PASS |
| **`Homo-Null-800`** | `+.51030`, `.95143`, `.97793`, `.010`, `0 spl` | `+.53196`, `.96254`, `.97639`, `.000`, `0 spl` | PASS | PASS |
| **`ED-Staff-24-300`** | `+.19102`, `.46485`, `—`, `.040`, `5/5`, `0G` | `+.17249`, `.40104`, `—`, `.000`, `5/5`, `0G` | PASS | PASS |
| **Total Gate A** | **`4/6` (Non-Releasing)** | **`5/6`** | — | — |

### Exact Matched Causal Contrasts (`ContQ` vs Same-Platform Windows `c64`)

| Contrast | Cell | `ContQ` Mean (`min LOSO`) | `ContQ` Seeds `100..104` | Windows `c64` Mean (`min LOSO`) |
| :--- | :--- | ---: | :--- | ---: |
| **`D_X`** | `Microgrid` | `+.00574` (`+.00144`) | `[-.00679, +.00243, -.00217, +.01229, +.02296]` | `+.01459` (`+.00878`) |
| **`D_X`** | `Nonlin` | `+.00510` (**`-.00260`**) | `[-.00520, +.03589, +.03456, +.00355, -.04332]` | `+.02128` (`+.01416`) |
| **`D_X`** | `Spectral` | `+.02272` (`+.00978`) | `[-.00642, +.01819, +.01120, +.01614, +.07449]` | `+.05213` (`+.03564`) |
| **`D_X`** | **Pooled** | **`+.01119` (`+.00928`)** | `[-.00613, +.01883, +.01453, +.01066, +.01804]` | **`+.02933` (`+.02487`)** |
| **`D_P`** | `Nonlin` | **`-.00103` (`-.00129`)** | `[-.00336, 0, -.00178, 0, 0]` (`0` G-splits; 2 obj splits) | `+.00581` (`+.00027`) (`3` G-splits) |
| **`D_P`** | `Spectral` | `+.00081` (`-.000005`) | `[0, +.00406, +.00055, +.00060, -.00117]` (`5` G-splits) | `+.00135` (`+.00030`) (`5` G-splits) |
| **`D_P`** | **Pooled** | **`-.00011` (`-.00064`)** | `[-.00168, +.00203, -.00061, +.00030, -.00058]` | **`+.00358` (`+.00141`)** |

**Key Protocol B Finding**: `ContQ` degrades `c64` across almost every cell outside `ED` and `RZDT2` — losing `0.0104` `Nonlin` archive HVr (`0.9863 -> 0.9759`), dropping `Nonlin` G-splits from `3 -> 0`, cutting pooled `D_X` by `62%` (`+.0293 -> +.0112`), and flipping pooled `D_P` negative (`-.00011`, `min LOSO -.00064`). `ContQ_HalfHorizon` is definitively retired.

---

## 3. Protocol A Results: Untuned Parameter-Free `Path A` (`R26_PathA.py`) — STOP at `A1a`

| Seed (`ED-Staff-24 B=300`) | `U_cov` | `HV` | `CVR` | Size | Unique | Repeat Calls | Paid / Fresh Blocks | Full-Depth `H//2` / Calls (`Zero-Bound`) | Challenger Wins |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :---: | :---: | ---: |
| `100` | `+.17272` | `.41468` | `.200` | 5 | 100 | 125 | `68 / 70` | `108/137` (`87`) | `23/137` |
| `101` | `+.13171` | `.30623` | `.000` | 1 | 95 | 142 | `81 / 65` | `113/145` (`84`) | `21/145` |
| `102` | `+.09365` | `.21775` | `.000` | 1 | 105 | 130 | `78 / 75` | `113/152` (`83`) | `23/152` |
| `103` | `+.22005` | `.51162` | `.000` | 9 | 93 | 145 | `79 / 63` | `120/141` (`113`) | `34/141` |
| `104` | **`-.48732`** | **`.00000`** | **`1.000`** | 2 | 92 | 142 | `79 / 62` | `91/141` (`62`) | `28/141` |
| **Mean (`Path A`)** | **`+.02616`** | **`.29006`** | **`.240`** | **3.6** | **97.0** | **136.8** | **`385 / 335`** | **`545/716 (76.1%)` (`429`)** | **`129/716 (18.0%)`** |
| **Windows `c64`** | `+.17249` | `.40104` | `.000` | 4.0 | 107.2 | 132.4 | — | — | — |

**Key Protocol A Finding**: The transfer risk flagged in Round 26 §5.3 materialized severely. On `ED`, `Path A`'s scalar lower bound vanished on **`429/716` (`59.9%`)** nominations, triggering the `H//2` full-depth fallback (`545/716 = 76.1%` total full-depth!), driving `129/716` (`18.0%`) challenger wins (`vs 37/857 = 4.3%` in `ContQ`), shrinking unique sites to `97.0` (`92` on `s104`), and producing a catastrophic `s104` infeasible-report collapse (`U = -0.4873, CVR = 1.0`). Even dropping `s104`, `Path A`'s 4-seed `ED` mean is only `0.1545` (vs `c64` `0.1600` and `ContQ` `0.2004`). `Path A` (`R26_PathA.py`) is definitively falsified and retired.

---

## 4. Strategic Crossroads (Round 27 of 30) — Three Mutually Exclusive Options for `6.3 Astra Pro` Ruling

Every long-horizon continuation mechanism tested across Rounds 25–27 (`upside64` `H//2`, `ContQ` `H//4`, `Path A` analytical `depth()` with `H//2` fallback) has now been empirically falsified on either `ED` or `Nonlin` + `D_X`/`D_P`. Meanwhile, pure short-horizon **`c64` (`DP4c_K2_64Anti`, `1,099` LOC)** remains our cleanest, strongest architecture across `5/6` Gate A cells (`Microgrid 0 CVR`, `ED 0 CVR`, `Null 0 CVR 0 spl`, `Nonlin Arch .9863`, `Spectral +.5182`), with the strongest `D_X = +.02841 (min LOSO +.02371)` and positive `D_P = +.00263 (min LOSO +.00022)`.

Please advise decisively among the following **3 mutually exclusive paths** (avoiding dev-seed micro-tuning on `100..104`):

1. **Option 1 — One Final Pure Short-Horizon `c64` Repair (ZERO Long-Horizon Continuation!)**:
   - Address ONLY the two isolated short-KG mechanisms inside `c64` without adding ANY multi-block `H//4` or `H//2` continuation:
     - (i) Include the unselected paid nominee (`label64` already lifted `RZDT2` `0.8521 -> 0.9501, 5/5 dual, Arch 0.9874, CVR 0.0250, s104 = 0.9895` at pure `k=2` with zero long-horizon distortion!), AND
     - (ii) Remove `c64`'s 2× fresh-access dilution (price fresh openings at `k=1` single block since access is earned once, while keeping paid actions at `k=min(2, H//r)` — or test pure short-horizon `c64 + non-diluted fresh + unselected paid nominee`, pre-run committed once!).
2. **Option 2 — Freeze Clean `c64` (`DP4c_K2_64Anti`, `1,099` LOC) & Advance Directly to Broad 20-Cell Slurm Gate B (Stop Overfitting `RZDT2 B=300`)**:
   - Accept honestly that `c64` is `5/6` on the 5-seed Gate A panel (missing `Het-RZDT2 B=300` while excelling everywhere else with strongest `D_X`/`D_P`), commit `c64` cleanly into `s_hetmoo_2026/s_hetmoo_scap/` (`1,099` LOC, `pytest -W error`, `Lean 4.37.1`, independent `read-only` Codex audit), and evaluate `c64` on the full 20-cell Gate B panel (including `Het-RZDT2 B=500/800` and all 17 baseline cells) via Slurm lease — preventing further 5-seed overfitting on `100..104`!
3. **Option 3 — Structural Redesign or Formal Stop-Loss Assessment**:
   - If neither Option 1 nor Option 2 is scientifically justified for an *Operations Research* submission, specify either (a) a genuinely distinct non-continuation mechanism that preserves `c64`'s `5/6` + `D_X`/`D_P`, OR (b) an honest stop-loss / scope-framing recommendation (`direction_refuted` / bounded-claim framing).
