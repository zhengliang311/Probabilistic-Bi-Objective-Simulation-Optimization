# Round 27 Neon Triage Decision: Dual-Falsification Closure & Binding Round 28 `Option 1` Final Short-Horizon Experiment

- **Date**: 2026-12-30
- **Loop / Round**: Code Hub (`loop_e1f64c734c`), Round 27 (`batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified`)
- **Pre-Run Registration Commit**: `86791f4` · **Results Commit**: `cfca0dd`
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Evaluated Evidence**:
  - Round 27 Protocol B (`exp_pathb_contq_profile/`, 45 incremental runs -> `ContQ 4/6`, `Nonlin Arch 0.9759 < 0.980`, `D_X = +.01119`, `D_P = -.000109`) and Protocol A (`exp_patha_unified/`, 5 `ED` runs -> `STOP at A1a`, `ED U = +.026165, 4/5, s104 = -.48732`).
  - Independent Linux `6.3 Astra Pro` (max) AE audit (`03_web_diagnosis.md`, `attachments/SCAP_Round27_AE_Review.md`, `attachments/SCAP_Round27_Evidence_extracted/`, including Linux reproduction of `5/5` Path A `ED` action hashes, `10/10` Linux `c64/label64` `RZDT2` replays, endpoint-deletion pathwise audit, and prospective `1,096`-LOC generator `R28_Option1.py`).
- **Verdict**: **`RETIRE ContQ AND Path A`** · **`SELECT OPTION 1 (ONE FINAL BINDING SHORT-HORIZON FALSIFICATION IN ROUND 28)`** · **`KEEP SLURM GATE A/B & CONFIRMATION SEALED`**

---

## 1. Independent AE Audit Findings Adopted (`P0 = 0`, `2 P1`, `2 P2`)

1. **Exact Linux Verification & Provenance Closure**:
   - Astra Pro independently verified all `50/50` budget-conserving Round 27 histories, `40/40` Protocol B action hashes, `35/35` synthetic coverage-loss identities, `0/2,544` `NoCross` off-site drift, `4/4` inactive `Full/NoSplit` matches, and byte-identical `5/5` Linux Path A `ED` action hashes & scores (`39/39` smoke completions, `2.78e-17` anchor error, `7/7` `NoCross` PASS).
   - **P2-1 Adopted**: For Round 28, freeze and push the **complete runner, scorer, manifest, controls, environment, and stop logic** in a separate output-free pre-run commit BEFORE running a single benchmark trajectory!
2. **P1-1 Adopted — Corrected Forensic Attribution**:
   - **Path A Endpoint Fallback**: Removing the extra endpoint row changed only **1/716** decisions (`s103 H=7`) and left `s104` pathwise identical (`CVR = 1.0`, `0` feasible HV); `57%` (`5.8/10.2`) of Path A's `ED` unique-site loss came from extra 2-call fresh pairs rather than repeats (`4.4/10.2`). Path A is withdrawn as a release candidate.
   - **Protocol B Contrasts**: `84.1%` of `ContQ`'s `ΔD_X = -0.018145` came from the `NoCross` control improving (`+0.015254`), and `97.4%` of `ContQ`'s `Nonlin` archive loss (`-0.010372`) persisted under `NoSplit` (`-0.010103`) — proving allocation change, not constraint splitting, drove the deficit. Both `ContQ` and `Path A` are permanently retired.
3. **P1-2 Adopted — Option 1 Selected Over Direct Gate B (Binding Final Test)**:
   - Advancing `5/6` `c64` directly to Gate B violates our 6/6 Gate A admission contract (`NO-GO`).
   - Instead, Astra Pro authorized **strictly ONE final, precommitted, purely short-horizon falsification (`R28_Option1.py`, `1,096/1,100` core physical LOC, LF manifest `fe5193d06a5368a7c5b5a210e2398d8c69435db1b1bb7cf46da701d91783b74b`)**:
     - Retain `c64` (`DP4c_K2_64Anti`, 64 antithetic draws, all 3 split channels, `.75` threshold, zero long-horizon continuation);
     - Add the single probability-weighted unselected paid nominee $J_i = p_i [V(P, p^{i=1}) - V(P, p)]$ (`H >= 2`, `J_i > 1e-12`, canonical `tuple(X[i])` tie-break) to `c64`'s short-KG menu;
     - Apply the access-sensitive single-block rule $k_i = 1$ iff $i \notin P$ and immediate coverage access $A_i = V(P \cup \{i\}, p) - V(P, p) > 10^{-12}$, else $k_i = \min(2, \lfloor H/r_i \rfloor)$ (eliminating 2× access dilution on immediately useful fresh openings while preserving 2-block threshold-crossing learning on zero-access openings and paid sites; `71/562` paid `label64` `RZDT2` menus have such a positive-access fresh rival).

---

## 2. Falsified Variants Archived to Negative-Result Memory (`#58–#59`)

- **`#58`**: `ContQ_HalfHorizon` full 6-cell + causal profile (`Round 27` Protocol B, 45 incremental runs): drops to `4/6` (fails `RZDT2 0.9585 < 0.960` AND `Nonlin Arch 0.9759 < 0.980`, `0` Nonlin G-splits), cuts `D_X` (`+.0293 -> +.0112`), and flips `D_P` negative (`-.000109`, `min LOSO -.000645`). Permanently retired.
- **`#59`**: Parameter-free unified equal-budget continuation `Path A` (`R26_PathA.py`, `Round 27` Protocol A): stopped at `Stage A1a` (`ED-Staff-24` collapsed to `U = +0.026165, 4/5 pos, CVR = 0.240, s104 = -0.48732`); endpoint-deletion audit proved removing the zero-bound fallback alone leaves `4/5` traces (including `s104`) pathwise unchanged. Permanently retired.

---

## 3. Binding Round 28 Protocol & Stop-Loss Contract (`batch_028_scap_hetkg_r3_2_option1_final_short_horizon`)

1. **Output-Free Pre-Run Freeze Commit (Including Frozen Runner!)**:
   - Commit and push `01_round28_binding_protocol.md` AND the complete frozen runner `exp_option1/run_r28_option1.py` (verified ONLY on `R28_Option1.checks()` + fixed-action `NoCross` `7/7` + `B=46` preflight, **ZERO** benchmark trajectories!) in a dedicated pre-run commit BEFORE executing any benchmark run.
2. **Strict Sequential Execution (Zero Retuning, Zero Rounding, Zero Slurm)**:
   - **Stage 1 (`ED-Staff-24 B=300`, `5` runs, `s100..104`) — FIRST**: require unrounded `mean(u_cov) >= 0.170` AND `pos_hv == 5/5` (also report `0.150`). **HARD STOP on failure!**
   - **Stage 2 (`Het-RZDT2 B=300`, `5` runs, `s100..104`) — SECOND (only if Stage 1 passes)**: require unrounded `mean(hv_disp) >= 0.960` AND `dual >= 4/5`, logging exact 3-way coverage-loss decomposition (`1-H_D`, `H_D-H_E`, `H_E-H_S`) and counterfactual nominee-deletion counts. **HARD STOP on failure!**
   - **Stage 3 (Remaining `45` Matched Gate A + Control Histories — ONLY if Stages 1 & 2 pass `2/2`)**: `20` Full (`MG, NL, SP, Null`) + `15` `NoCross` + `10` slope-preserving `NoSplit`, requiring `6/6` Gate A + `ED >= 0.170` + `>= 1` HD G-split + `0` Null splits + `0` off-site `NoCross` drift + positive pooled `D_X` & `D_P` with positive `min LOSO` + `4/4` or all zero-split path matches + `1,096 <= 1,100` LOC!
3. **Binding Outcome Rule**:
   - **If ALL 3 stages PASS**: Integrate `R28_Option1` into `s_hetmoo_2026/s_hetmoo_scap/`, run `pytest -W error` + `Lean 4.37.1` + independent `read-only` Codex audit (`P0 = 0`), and launch certified Linux Slurm-lease Gate A (`scheduleurm`, `slurm_node001..006`).
   - **If ANY stage FAILS**: **TERMINATE** further optimization on dev seeds `100..104`! Retain `c64` as the research baseline, record the failed repair, and present the bounded-scope / stop-loss reassessment (`direction_refuted` / bounded-claim framing) to the user!
