# Round 28 Binding Final Falsification & Stop-Loss Dossier — `R28_Option1` (`1,096` LOC)

- **Date**: 2026-12-30
- **Repository & Branch**: `https://github.com/zhengliang311/Probabilistic-Bi-Objective-Simulation-Optimization` · branch `codex/shetmoo-stage3-20261124` (synced to `main`)
- **Output-Free Pre-Run Freeze Commit (Protocol + Frozen Runner)**: **`14a364e94831e2572aa252137fe1eba6648bff10`** (`run_r28_option1.py` SHA-256 `b15a67cea54cad4157879e5f1171d76bfee74e5baffbea34bf4cde5e76f82981` and `R28_Option1.py` SHA-256 `618f37d58e9e628533ec8241ffa61216641ce981e550bc7edbb9d591c54db789` executed **VERBATIM**, `0` bytes diff from `14a364e`!)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Compute & Isolation**: Local Windows CPU (`CPython 3.13.12, NumPy 2.4.3, SciPy 1.17.1`, `OMP_NUM_THREADS=1`, 5 workers), dev seeds `100..104` only, **0 Slurm jobs**, confirmation seeds **`300..319` 100% sealed**.
- **Headline Verdict**: **STAGE 1 (`ED`) PASS · STAGE 2 (`RZDT2`) MASSIVE PASS (`0.97744`, ALL 5/5 SEEDS `>= 0.962`, `0.000` CVR) · STAGE 3 FAIL (`5/6` GATE A: `Nonlin Arch 0.9707 < 0.980`, `D_P = -0.00023 < 0`) → BINDING STOP-LOSS TRIGGERED ON DEV SEEDS `100..104`!** Per `01_round28_binding_protocol.md` §6 and `SCAP_Round27_AE_Review.md` §6, **ALL further algorithm iteration on dev seeds `100..104` is TERMINATED**.

---

## 1. Pre-Run Freeze & Execution Integrity Verification

| Binding Contract Requirement (`01_round28_binding_protocol.md`) | Status | Verified Receipt |
| :--- | :--- | :--- |
| **Output-Free Pre-Run Freeze of Protocol + Runner** | **EXACT** | Commit **`14a364e`** pushed `01_round28_binding_protocol.md`, `R28_Option1.py`, and `run_r28_option1.py` with ZERO outputs; `git diff --stat` on both `.py` files after execution is empty. |
| **Exact Manifest, LOC & Preflight Invariants** | **EXACT** | `1,096 / 1,100` core physical LOC; LF manifest `fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b`; `18/18` menu fixtures; `130/130` full comparisons; `0.0` unselected zero error; `7/7` fixed-action `NoCross` PASS; `B=46` observer vs raw action hash & `u_cov` bit-identical (`0.28276499999999993`). |
| **Strict Sequential Stop Logic Executed Verbatim** | **EXACT** | Stage 1 `ED` PASS (`+0.178390 >= 0.170, 5/5`) -> Stage 2 `RZDT2` PASS (`0.977442 >= 0.960, 5/5 dual`) -> Stage 3 ran all `45` matched histories (`55/55` total) -> Stage 3 `FAIL` (`5/6`, `positive_DP = FAIL`) -> **BINDING STOP-LOSS ENFORCED**. |
| **Zero Cheating / Zero Protected Edits / Zero Slurm / Sealed Confirmation** | **EXACT** | `git diff --stat s_hetmoo_2026/` empty; `0` Slurm runs; `seeds 300..319` sealed; `2,264/2,264` `NoCross` pair checks had `0.0` off-site L1 drift; `7/7` zero-split runs matched `NoSplit` path & `U` identically. |

---

## 2. Complete 55-Run Results: `R28_Option1` (`1,096` LOC) vs Same-Platform Windows `c64` (`1,099` LOC)

| Cell (`s100..104`) | `R28_Option1` (`U`, `HV/HVr`, `Arch`, `CVR`, `G`) | Windows `c64` (`U`, `HV/HVr`, `Arch`, `CVR`, `G`) | `R28_Option1` Gate | `c64` Gate |
| :--- | :--- | :--- | :---: | :---: |
| **`ED-Staff-24-300`** | **`+.17839`, `.41476`, `—`, `.00000`, `5/5`, `0G`** | `+.17249`, `.40104`, `—`, `.00000`, `5/5`, `0G` | **PASS** (`>=.170`) | PASS |
| **`Het-RZDT2-300`** | **`+.52912`, `.97744`, `.98880`, `.00000`, `5/5 dual`, `2G`** | `+.46031`, `.85331`, `.98282`, `.03222`, `4/5 dual`, `0G` | **PASS** (`5/5>=.962`) | **FAIL** |
| **`Microgrid-800`** | **`+.00858`, `.01282`, `—`, `.00000`, `5/5`, `0G`** | `+.01111`, `.01661`, `—`, `.00000`, `5/5`, `0G` | **PASS** | PASS |
| **`HD-Nonlin-500`** | `+.59092`, `.95271`, **`.97070`**, `.07445`, `1G` | `+.59450`, `.97788`, **`.98628`**, `.04613`, `3G` | **FAIL** (`<.980`) | **PASS** |
| **`HD-Spectral-500`** | **`+.51863`, `.95703`, `.96465`, `.00857`, `2G`** | `+.51900`, `.95878`, `.96765`, `.00294`, `5G` | **PASS** | PASS |
| **`Homo-Null-800`** | **`+.52695`, `.95347`, `.97895`, `.00000`, `0 spl`** | `+.53196`, `.96254`, `.97639`, `.00000`, `0 spl` | **PASS** | PASS |
| **Total Gate A** | **`5/6` (`0.000` CVR on 4/6 cells!)** | **`5/6`** | **FAIL (Stop-Loss)** | **FAIL** |

### Exact Matched Causal Contrasts (`R28_Option1` vs Same-Platform Windows `c64`)

| Contrast | Cell | `R28_Option1` Mean (`min LOSO`) | `R28_Option1` Seeds `100..104` | Windows `c64` Mean (`min LOSO`) |
| :--- | :--- | ---: | :--- | ---: |
| **`D_X`** | `Microgrid` | **`+.02809` (`+.02162`)** | `[-.00312, +.05396, +.04429, +.00233, +.04299]` | `+.01459` (`+.00878`) |
| **`D_X`** | `Nonlin` | **`+.01237` (`+.00237`)** | `[+.00460, -.02911, +.00785, +.05239, +.02613]` | `+.02128` (`+.01416`) |
| **`D_X`** | `Spectral` | **`+.02410` (`+.00858`)** | `[+.01475, +.00680, +.00924, +.00351, +.08621]` | `+.05213` (`+.03564`) |
| **`D_X`** | **Pooled** | **`+.02152` (`+.01396`)** | **`[+.00541, +.01055, +.02046, +.01941, +.05177]` (5/5 pos!)** | **`+.02933` (`+.02487`)** |
| **`D_P`** | `Nonlin` | `+.00085` (`+.00000`) | `[+.00427, 0, 0, 0, 0]` (`1` G-split) | `+.00581` (`+.00027`) (`3` G-splits) |
| **`D_P`** | `Spectral` | **`-.00131` (`-.00185`)** | `[0, +.00086, -.00742, 0, 0]` (`2` G-splits) | `+.00135` (`+.00030`) (`5` G-splits) |
| **`D_P`** | **Pooled** | **`-.00023` (`-.00082`) [FAIL]** | `[+.00214, +.00043, -.00371, 0, 0]` (`3` HD G-splits) | **`+.00358` (`+.00141`)** (`8` HD G-splits) |

---

## 3. Clean Scientific Diagnosis of the Structural Boundary Discovered Across Rounds 18–28

The Round 28 decision-audit telemetry explains the exact mechanism behind BOTH `R28_Option1`'s dramatic breakthroughs AND its Stage 3 failure:
1. **Why `R28_Option1` Crushed `Het-RZDT2` (`0.97744`, ALL 5/5 seeds `>= 0.962`, `0.000` CVR, `2` G-splits) AND `ED` (`+0.17839`, `0.000` CVR)**:
   - On `Het-RZDT2`, the probability-weighted unselected paid nominee changed `37` decisions across the 5 seeds (`2..11`/seed) and cut the eligibility gap `H_D - H_E` from `0.0281` (`ContQ`) down to **`0.0101`** (overall total HVr loss `0.0226`!), while the `k=1` positive-access fresh rule won `89` menus (`10..34`/seed), keeping `ED` at `0.000` CVR and `+0.17839` utility.
2. **Why `R28_Option1` Failed `HD-Nonlin-20` (`Arch 0.9707 < 0.980`) and `D_P` (`-0.00023`)**:
   - On `HD-Nonlin-20`, `pos_access_fresh_chosen` fired **`948` times across 5 seeds** (`142..229`/run!), shifting fresh exploration overwhelmingly into **1-call singletons** (`Fresh1 = 240..320` vs **`Fresh2 = ONLY 6, 7, 10, 13, 34`!!**). Even though `R28_Option1` sampled `+8.0` more unique sites and `-9.4` fewer repeat calls than `c64` on `Nonlin`, starving 2-call fresh pairs cut contrast degrees of freedom across newly explored 20D regions, reducing HD G-splits from `8` (`c64`) to `3` (`7/10` runs had zero splits!) and dropping `Nonlin` archive HVr by `-0.0156` (persisting identically under `NoSplit`: `-0.0158`!).
3. **The Unavoidable 28-Round Empirical Synthesis**:
   - **Strongly Verified Core Contributions** (hold across BOTH `1,099`-LOC `c64` AND `1,096`-LOC `R28_Option1`, `0` protected diffs, `0` cheating):
     1. Exact strict-antichain `inside()` DP + scale-free `revelation()` + short-horizon 64-antithetic correlated DP-KG (`0.000` CVR on `MG`, `ED`, `Null` — and on `RZDT2` under `R28_Option1`).
     2. **Discretionary Cross-Site Heteroscedastic Variance Transfer ($D_X$)** is large, statistically robust, and positive on **every individual het/ops cell and every seed-deletion fold** (`c64`: `+.02841` Linux / `+.02933` Win; `R28_Option1`: `+.02152` Win, `5/5` pooled seeds positive, `Microgrid D_X = +.02809`, `0 / 4,582` off-site drift!).
   - **Empirically Unresolved / Fragile Claim (Honest Scientific Boundary)**:
     - **Adaptive tree partitioning on top of smooth 4-axis log-linear slopes ($D_P = \text{Full} - \text{NoSplit}$)** is NOT reliably positive across 5-seed panels (`c64` Linux `+.00263` has `93.36%` from one seed; `ContQ` `-.00011`; `R28_Option1` `-.00023` with `7/10` zero-split runs) because the smooth 4-axis log-linear/DCT variance model ALREADY captures most heteroscedasticity at budgets $N \le 500$.

---

## 4. Request to `6.3 Astra Pro` — Closing Verification & Unanimous Stop-Loss Sign-Off

Per our binding Round 28 stop-loss contract, we are **stopping all further dev-seed iteration on `seeds 100..104`** and preparing a concise 1-page post-mortem + strategic decision brief for the human PI/User. Before we pause for user sign-off, please provide:
1. Independent verification of the committed Round 28 ledger & pre-run freeze (`14a364e` -> results commit; zero diffs on `run_r28_option1.py`, `R28_Option1.py`, `s_hetmoo_2026/`), and optional Linux spot-check of `R28_Option1` if informative.
2. Unanimous stop-loss ruling (`verdict: direction_refuted` vs `strategic_fork`, `new_direction_proposed: no`) confirming that **no further variants should be tuned on `seeds 100..104`**.
3. Your candid *Operations Research* AE assessment of the **3 concrete user-facing options** we plan to present:
   - **Option A (Bounded-Scope `SCAP-HetKG` Empirical Study — Drop Overclaimed Tree-Partition Premium $D_P$, Keep Smooth Cross-Site Heteroscedastic Variance Transfer $D_X$ + Coverage-DP KG)**: Select **ONE** frozen short-horizon baseline (`c64` vs `R28_Option1` — state which one is scientifically cleaner!) without further tuning, explicitly frame adaptive partitioning as an optional/honestly-null extension (or prune tree splitting if smooth slopes suffice!), verify on `pytest`/`Lean 4.37.1`, and run a clean prospective evaluation on a fresh/blind panel (reporting all cells honestly, including any weak cell!).
   - **Option B (Promote Archived Option 1 Structural Paper `s_hetmoo_2026/paper/or_option1_structural_20261228/` — Already Minor Revision / `P0 = 0`)**: Submit the already-completed *Operations Research* structural/coverage-DP manuscript cleanly while archiving `SCAP-HetKG` as future work.
   - **Option C (Formal Stop / New Prospective Research Program Outside `1,100`-LOC Short-Horizon `c64`)**: Close the loop cleanly (`loop_controller.py stop`) unless the user authorizes a genuinely new algorithm family on a fresh dev split.
