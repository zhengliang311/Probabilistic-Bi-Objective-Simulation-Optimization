# Round 28 Neon Triage Decision: Unanimous Stop-Loss on Dev Seeds `100..104` (`verdict: direction_refuted`, `strategic_fork: true`)

- **Date**: 2026-12-30
- **Loop / Round**: Code Hub (`loop_e1f64c734c`), Round 28 (`batch_028_scap_hetkg_r3_2_option1_final_short_horizon`)
- **Pre-Run Freeze Commit**: `14a364e` (preceded by `25f3083` introducing frozen `R28_Option1.py` & `run_r28_option1.py`) · **Results Commit**: `3710913`
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Evaluated Evidence**:
  - Round 28 55-run verbatim execution (`exp_option1/r28_option1_report.md`, `r28_option1_results.json`, `1,096/1,100` LOC, LF manifest `fe5193d0...`, `0` Slurm runs, `seeds 300..319` sealed).
  - Independent `6.3 Astra Pro` (max) closing AE audit (`03_web_diagnosis.md`, `attachments/SCAP_R28_PI_Brief.pdf`, `attachments/SCAP_R28_Verify.py`), verifying `55/55` action hashes, `30,000/30,000` budget calls, `19,515/19,515` decision winners, `89,267` menu prices, `40/40` coverage decompositions, `0/2,264` `NoCross` drift, `7/7` inactive `NoSplit` path equality, and Linux `18/18` + `130/130` + `7/7` + `B=46` sanity checks.
- **Unanimous Ruling**: **`direction_refuted` (`strategic_fork = true`, `P0 = 0`, `new_direction_proposed = no`)** — **TERMINATE ALL FURTHER ITERATION ON DEV SEEDS `100..104`** and escalate to the human PI for strategic sign-off among Options B / A / C.

---

## 1. Unanimous Stop-Loss & Audit Corrections Adopted (`P0 = 0`, `1 P1`, `1 P2`)

1. **Binding Release Contract Falsified on Two Dimensions**:
   - Although `R28_Option1` decisively passed Stage 1 (`ED U = +0.178390, 5/5 pos, CVR = 0.000`), Stage 2 (`Het-RZDT2 HVr = 0.977442, ALL 5/5 seeds >= 0.962, 5/5 dual, CVR = 0.000, 2 G-splits`), `Microgrid`, `Spectral`, `Null` (`0.000` CVR on 4/6 cells!), and `D_X` (`+0.021520, min LOSO +0.013957, 5/5 pooled seeds positive`), it failed Stage 3 on BOTH:
     - **`HD-Nonlin-20` Archive HVr**: `0.970696 < 0.980` (all 5 LOSO folds `[0.9657, 0.9754]` fail `0.980`);
     - **Pooled Partition Contrast `D_P`**: `-0.000229` (`min LOSO = -0.000820`, `7/10` runs zero-split).
   - Per the binding Round 28 stop-loss contract, all further algorithmic tuning on `seeds 100..104` is permanently closed.
2. **P1-1 Correction Adopted (Refuting Fresh-Pair Starvation Hypothesis on `Nonlin`)**:
   - Matched 5-run `Nonlin` counts prove `R28_Option1` actually executed **MORE** fresh pairs (`70` vs `63`), **MORE** paid pairs (`188` vs `175`), and **MORE** total discretionary pair contrasts (`258` vs `238`) than Windows `c64`! Thus the dossier's hypothesis that `k=1` starved contrast pairs on `Nonlin` is refuted; the archive deficit (`-0.0156`, persisting identically under `NoSplit` at `-0.0158`) is an allocation/discovery shift whose exact mechanism remains open.
3. **P2-1 Correction Adopted (Exact `D_X` Accounting & Qualification)**:
   - Combined Windows `NoCross` check count across `c64` (`2,302`) and `R28_Option1` (`2,264`) is **`4,566`** (not `4,582`).
   - Exact `R28_Option1` pooled `D_X = +0.021520` decomposes into `+0.000965` discovery + `+0.004078` reduced omission + **`+0.016477` reduced infeasibility charge (`76.6%`)**. All 5-seed findings are development evidence only, not population confirmation.

---

## 2. Negative Result `#60` Archived

- **`#60`**: `R28_Option1` (`1,096` LOC, LF manifest `fe5193d0...`, probability-weighted unselected paid nominee $J_i$ + access-sensitive $k_i = 1$ fresh rule): passed `ED` (`+.17839, 0 CVR`), `RZDT2` (`0.97744, 5/5>=.962, 0 CVR`), `MG`, `SP`, `Null`, and `D_X` (`+.02152, min LOSO +.01396`), but failed `Nonlin` (`Arch 0.97070 < 0.980`, all 5 LOSO folds `< 0.980`) and `D_P` (`-0.000229, min LOSO -0.000820`). Archived; binding stop-loss enforced.

---

## 3. Three User-Facing Strategic Options Presented for PI Sign-Off

1. **Option B (Primary *Operations Research* Publication Route — Astra Pro's Strongest Recommendation)**: Promote the already-completed archived Option 1 structural paper (`s_hetmoo_2026/paper/or_option1_structural_20261228/`, passed two independent Tier-S review rounds with `Minor Revision`, `P0 = 0`, 7 closed precision items, 16 Lean 4.37.1 theorems, zero dependency on winning every 5-seed benchmark cell) to final submission polish & release, archiving `SCAP-HetKG` as follow-up work.
2. **Option A (Separately Authorized Prospective Bounded-Scope `SCAP-HetKG` Study)**: Anchor strictly on **unchanged `c64` (`DP4c_K2_64Anti`, `1,099` LOC)** (cleaner architecture for discretionary cross-site variance transfer: `D_X = +.02933 Win / +.02841 Linux`, `15/15` positive cell-seed effects, `Nonlin .9863`), withdraw any tree-partition superiority claim ($D_P$ reported transparently alongside `NoSplit`), complete full `pytest -W error` + `Lean 4.37.1` + `read-only` Codex audit, and run a clean prospective evaluation on the sealed blind panel (`seeds 300..319`) / fresh split reporting all weak cells honestly.
3. **Option C (Immediate Administrative Loop Closure — `loop_controller.py stop`)**: Formally stop the current Code Hub loop with zero further dev-seed runs unless the PI mandates a genuinely new algorithm family on a fresh development split.
