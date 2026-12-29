# Round 21 Triage Decision — Stage-2A-R2 Certified Review & Stage-2A-R3 Gate A Falsification (`SCAP-HetKG`)

- **Date**: 2026-12-29
- **Batch**: `batch_021_scap_hetkg_stage2a_r2_slurm_pilot`
- **Stage-2A-R2 Commit / Merge Certificate**: `864bdb4` / `MERGE_CERTIFICATE_STAGE2A_R2.json` (`200/200` items, `40/40` Slurm-lease shards, `0` errors)
- **Web Pro Review**: `03_web_diagnosis.md` + `SCAP_R3_Review.md` (47.4 KB) + `SCAP_R3.patch` (`1,099` LOC) + `SCAP_R3_Horizon.patch` (`1,100` LOC) + `SCAP_R3_Checks.py` + `SCAP_R3_Horizon_Checks.py` + `SCAP_R3_Evidence.zip` (`6.3 Astra Pro` max, `25m33s`, zero downgrade)
- **Ruling**: **`HOLD_STAGE_2B · LAUNCH_R3_GATE_A_DUAL_PLANNER_FALSIFICATION`**

---

## 1. Neon Triage of All `6.3 Astra Pro` Stage-2A-R2 Findings & R3 Proposals

| Finding / Proposal | Neon Verdict | Action for Round 22 (`batch_022_scap_hetkg_r3_build_and_gate_a`) |
| :--- | :---: | :--- |
| **1. Pruning Impossibility Bound** (perfect false-positive pruning alone caps R2-A at `11/17` wins; discovery + admission must improve jointly) | **ACCEPT 100%** | Adopts both discovery & admission upgrades simultaneously; tracks `archive_oracle_hv_ratio` alongside reported `hv_ratio` on all synthetic runs. |
| **2. Proper 7-Scale Mixture Martingale Split Test + Ville Early Crossing** ($E_{\mathrm{mix}}$ over $c \in \{4^{-3},\dots,4^3\}$) | **ACCEPT 100%** | Replaces scale-fragile fixed-`v` E-value in `variance_event.py` (`split_gain`, `_screen`), guaranteeing exact Type-I control ($\le 0.05$) under arbitrary scale-dependent adaptive sampling. |
| **3. Redesigned Standardized Linear-Tree `SCAP-C`** ($z = \sqrt{12}(U-.5)$ box, $\sqrt{12d}(U_{\mathrm{mode}}-.5)$ DCT; removes Matérn anchor basis) | **ACCEPT 100%** | Fixes R2-C's 360× DCT over-penalization (`0.044 -> 16.0` direct spectral information); promotes redesigned `SCAP-C` as primary R3 challenger (`Spectral-500` jumped `0.884 -> 0.961` in local verification). |
| **4. Two-Component Working Mixture Variance + PSD Diagonal Lift** ($s_i^2 = w_i s_{\mathrm{GP},i}^2 + (1-w_i)d_i + w_i(1-w_i)(g_i - \bar G_i)^2$) | **ACCEPT 100%** | Fixes `Homo-Null-20 B=800` high-$N$ overconfidence (`+0.427 -> +0.527/+0.532` in local verification). |
| **5. One-Sided Empirical Predictive Stress Tail** (singleton innovations $R_j$, $q = \max(z, \min(6, \hat Q_{1-\alpha}(R)))$, $\tilde p = p_z + w_T(\min(p_z, p_q) - p_z)$) | **ACCEPT 100%** | Eliminates negative-probit poisoning (`beta = -1.09`) and pair-spread recycling while preserving exact $\log 2$ prequential telescoping and Hoeffding site guard. |
| **6. Feasibility-Aware Discovery + Exact `added_hv` + 64-Candidate Full-GP Rerank + Enlarged Paid Slate (`<= 47`, total `<= 63` for bit-62 safety)** | **ACCEPT 100%** | Replaces constraint-blind sweep & unconstrained trend screening; preserves all reported frontier sites on the planning slate. |
| **7. Competing Planners: `R3-Immediate` (`1,099` LOC) vs `R3-Horizon` (`1,100` LOC, deletion priority + common-suffix KG) & Hostile-Referee `NoCrossSiteVar` vs `NoSplit` Distinction** | **ACCEPT 100%** | Run **Gate A Short Falsification** for **BOTH** `R3-Immediate` and `R3-Horizon` concurrently via pure Slurm lease (`50` runs = `10` shards per planner across the exact 6 pre-registered Gate A cells × 5 dev seeds: `SCAP-C` on 6 cells + `SCAP-C-NoCrossSiteVar` on first 4 cells, plus unsplit diagnostic check on crossing runs). Advance only the empirically winning planner to Gate B (200-run full Stage-2A-R3 pilot governed by `SCAP_R3_Gate.py` / `SCAP_R3_Horizon_Gate.py`). |

---

## 2. Immediate Execution Pipeline (Round 22)
1. Apply **`SCAP_R3.patch`** (`1,099` core LOC, SHA `c5efcf8c48ef...`) verbatim to the main working tree via **Codex `gpt-6.3-astra @ ultra` (`workspace-write`)**, pass `SCAP_R3_Checks.py`, migrate `test_scap_hetkg.py`, update `THEORY_PROOFS_THEOREMS_1_TO_4.md`, pass full `pytest -W error` (including `N=800 < 200s` & `16/16` Lean 4.37.1), extend cluster scripts (`--phase gate_a_r3` and `--phase stage2a_r3`), and build/verify BOTH isolated scratch bundles (`R3-Immediate` + `R3-Horizon` verified via `SCAP_R3_Horizon_Checks.py` in a clean temp checkout).
2. Run independent `read-only` Codex `gpt-6.3-astra @ ultra` forensic audit (`P0 = 0`, `0` protected diffs, exact SHA match), commit & push, clear `check-pre-experiment --experiment-tier pilot`.
3. Stage both isolated R3 bundles to HPC, run 1-item R3 canary, then dispatch **BOTH Gate A Slurm-lease falsification panels (`20` shards = `100` runs total)** strictly on `slurm_node001/002/004/005/006` (~7 min wall time!).
4. Apply the pre-registered Gate A decision rule (`SCAP_R3_Review.md` §6.1) to pick the winning planner (`Immediate` vs `Horizon`) and launch the full **200-run (40-shard) Stage-2A-R3 Gate B pilot** if Gate A passes!
