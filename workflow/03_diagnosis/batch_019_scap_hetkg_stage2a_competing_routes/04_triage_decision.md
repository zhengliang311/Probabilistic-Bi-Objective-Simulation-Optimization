# Round 19 Triage Decision — Stage-2A Competing Routes & Stage-2A-R2 Architectural Upgrade (`SCAP-HetKG`)

- **Date**: 2026-12-29
- **Batch**: `batch_019_scap_hetkg_stage2a_competing_routes`
- **Stage-2A Commit / Merge Certificate**: `8e285b9` / `MERGE_CERTIFICATE_STAGE2A.json` (`300/300` items, `60/60` Slurm-lease shards, `0` errors)
- **Web Pro Review**: `03_web_diagnosis.md` + `SCAP_R2_Review.md` + `SCAP_R2_Now.patch` (`1,098` LOC) + `SCAP_R2_Horizon.patch` (`1,100` LOC) + `SCAP_R2_Checks.py` + `SCAP_R2_Gate.py` + `SCAP_R2_Targets.csv` (`6.3 Astra Pro` max, `18m37s`, zero downgrade)
- **Ruling**: **`CONDITIONAL_GO_STAGE_2A_R2 · HOLD_STAGE_2B`**

---

## 1. Neon Triage of All 5 Stage-2A Web Pro Findings

| Finding / Proposal | Neon Verdict | Action for Round 20 (`batch_020_scap_hetkg_stage2a_r2`) |
| :--- | :--- | :--- |
| **1. Harmonic KL-minimizing variance center** $m_C = 2 R u_C / (R + u_C)$ (`125.75x -> 1.249x`, deterministic $|\tilde v_C/u_C - 1| \le 2/(K_C+2)$) | **ACCEPT 100%** | Apply across Routes A & C (`variance_event.py`), preserving strict convexity and Theorem 2. |
| **2. Martingale E-value forward split test** (`16` degrees inside nominated node + $2\log(3l(l+1)/0.05)$ threshold) | **ACCEPT 100%** | Closes the 4th structural defect (`80` false splits across 15 `Homo-Null-20` runs -> `<= 2`). Verify non-null split power during local smoke check before full R2 launch. |
| **3. 1D calibrated probit quantile shift `b`** ($r = \sqrt{v}/\sqrt{v+s^2}$, fixed slope 1, variance-quadrature $p_T$) | **ACCEPT 100%** | Replaces collapsing 2-param logistic (`beta_1 = -0.037/-0.4`); downweights uncertain openings automatically and preserves exact $\log 2$ prequential identity. |
| **4. Unified `Plan`–`Event` marginals + `.75` boundary interleaving + remove `fresh`-first preemption** | **ACCEPT 100%** | Anchors $g_i = -\sqrt{K_{g,ii}}\Phi^{-1}(p_i^{\mathrm{Event}})$, interleaves paid `front` with `|p - 0.75|` admission challengers, and removes line-156 fresh-first preemption (`94/94` reversals). |
| **5. Competing acquisitions (`Now` vs `Horizon`) & Routes (`A` incumbent + `C` challenger; retire `B`)** | **ACCEPT 100%** | Adopt **`SCAP_R2_Now.patch`** (`1,098` core LOC <= `1,100`) as primary R2 architecture for **SCAP-A-R2** and **SCAP-C-R2** (`200` runs = `40` Slurm-lease shards on `slurm_node001..006`), governed by the frozen `SCAP_R2_Gate.py` + `SCAP_R2_Targets.csv` gate (`>= 12/17` positive-service baseline wins, `<= 2` null splits, `CVR <= 0.10` on HD/null, `Microgrid B=800 > SHetKG`, `<= 90s` mean wall). Keep `SCAP_R2_Horizon.patch` archived as an isolated challenger if needed. |

---

## 2. Immediate Execution Plan (Round 20)
1. Dispatch **Codex `gpt-6.3-astra @ ultra` (`workspace-write`)** to apply `SCAP_R2_Now.patch`, verify `SCAP_R2_Checks.py now`, update R2 behavioral tests in `test_scap_hetkg.py`, update `THEORY_PROOFS_THEOREMS_1_TO_4.md`, pass full `pytest -W error` (including `N=800 < 200s` & `16/16` Lean 4.37.1 checks), and run a 5-cell local smoke check on R1's exact failure regimes.
2. Run independent `read-only` Codex `gpt-6.3-astra @ ultra` forensic audit on the R2 `HEAD` (`P0 = 0`, `LOC <= 1,100`, `0` protected diffs).
3. Stage R2 bundle onto HPC, run 1-item Slurm-lease canary, then dispatch the **200-run (40-shard) Stage-2A-R2 `SCAP-A` vs `SCAP-C` pilot** strictly via **`scheduleurm` Slurm lease (`slurm_node001..006`)**, and evaluate with `SCAP_R2_Gate.py` before launching Stage-2B (`NoCrossSiteVar` + 5 matched ablations)!
