# Round 23 Neon Triage Decision: Stage-2A-R3 Gate A Review & R3.1 Diagnostic Ruling

- **Date**: 2026-12-30
- **Reviewed Commit**: `f56d77c` (build `042b1ef`: `SCAP_R3.patch` Immediate `1,099` LOC + isolated `SCAP_R3_Horizon.patch` `1,100` LOC)
- **Web Review Source**: `or-hetmoo-code-gpt` (`6.3 Astra Pro` max, `21m31s`, `model_downgrade_suspected=false`), attachments verified in `attachments/SCAP_R3_1_Review.md`, `SCAP_R3_1.patch`, `SCAP_R3_1_Proof_Obligations.md`, `SCAP_R3_1_Checks.py`, and `SCAP_R3_1_Evidence_extracted/` (`95` local dev records).

## 1. Final Triage Ruling

**`CONDITIONAL_GO` → HOLD Gate B (200-run lease) and Stage-2B; Retain `Immediate SCAP-C` as Single Research Baseline; Execute Two Zero-Lease Isolated Offline Diagnostics (Round 24) Before Any Next Slurm Lease.**

### Accepted Decisions & Corrections
1. **Single Planner Selection**: Retain **`Immediate SCAP-C`** as the single research baseline (`+0.02986` 3-cell `Full - NoCross` mean, `min LOSO = +0.01927`, cleaner equal-cost prefix semantics, positive 6-cell worst-deletion vs R2-A, smaller discovery shortfalls). Keep **`Horizon SCAP-C`** (`HD-Spectral-30 B=500` `U = +0.5165, CVR = 0.006`, `Homo-Null-800` `U = +0.5328, CVR = 0.000`, `ED-300` `U = +0.1823, 5/5`) strictly as a frozen historical comparator (no per-cell switching).
2. **Correction of Defect A (Microgrid 82-Nat Attribution & Universal `q` Cap)**:
   - Local replay on exact frozen forecasts proved `0.000` nats came from the `1e-12` numerical clip (`+60.69` of `+81.96` nats on `s100` and `+20.10` of `+27.19` on `s103` came from paid calls with positive interior counts).
   - Extending the frozen terminal intervention across all 5 `Microgrid-BESS-24 B=800` seeds proved that universal `q = 2.0` or `q = 2.2` recovers `s100/s103` but breaks `s101` (`HV = 0, U = -0.0128`) and yields `s104 CVR = 0.333`, failing the 5-seed `CVR <= 0.25` hurdle (`0.267`).
   - Core mechanism: **global call-weighted transport** of predictive exceedance errors from a small set of repeatedly visited paid sites onto unrelated feasible sites.
3. **Rejection of `SCAP_R3_1_Fixed.patch` (`pi^2/2` Variance-Information Discounting)**:
   - Archived as **Negative Result #45**: although it proved `Het-RZDT2 B=300` can reach `Rep HVr = 0.9616, CVR = 0.000, 5/5 dual`, replacing Fisher information `1/2` by `2/pi^2` reversed the 3-cell `Full - NoCross` causal contrast to `-0.00278` (`min LOSO = -0.00675`), dropped `Spectral` to `0.4839`, and degraded `Microgrid` (`2/5, U = -0.0195`). Never adopt `pi^2/2` variance discounting.
4. **Hold on Unmodified `SCAP_R3_1.patch` (Adaptive Odds + Equal-Cost KG + `p*added_hv` Paid Slate)**:
   - Strong positive signal: `Het-RZDT2 B=300` jumped `0.8392 (4/5 dual) -> 0.9436 (5/5 dual, Arch 0.9711)`, `ED-300 s102` recovered `0.000 -> +0.1902`, `Homo-Null-800 s104` hit `+0.5340, CVR = 0.000`, `4/10` Gaussian HD runs had constraint splits, and 3-cell `Full - NoCross = +0.01462` (`min LOSO = +0.00530`).
   - Still fails Gate A on two exact fronts: `Microgrid-800` (`3/5` pos, `U = +0.00532`, `CVR = 0.517`, `s100/s103` still emptied by `q = 2.456 / 2.274` with `loss = +43.1 / +13.5`) and `Nonlin-500` (`Arch = 0.9733 < 0.980`, `Full - NoCross = -0.00795`, plus `Spectral Arch = 0.95499529` literally `4.71e-6` short of `0.955`).
   - Therefore, do NOT spend 200 Slurm runs on `SCAP_R3_1.patch` unmodified.
5. **Hostile-Referee Partition Bar Locked In**:
   - Because `Homo-Null-800` also exhibited large `Full - NoCross` gains (`+0.0318 / +0.0705`) and `Spectral` carried `67%–74%` of the 3-cell net het gain, Stage-2B will explicitly evaluate BOTH `NoCrossSiteVar` (sharing claim: `>= +0.010` on 11 het/ops cells) AND slope-preserving unsplit `NoSplit` (partition claim: `>= +0.003` on 5 Gaussian het HD cells with positive LOSO & fresh-block evidence).

## 2. Round 24 Zero-Lease Isolated Diagnostic Plan (No Slurm Lease Until Verified!)

Before applying any production patch or spending Slurm lease compute, dispatch **Codex `gpt-6.3-astra @ ultra`** on isolated diagnostic scripts in `workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/` (ZERO edits to `s_hetmoo_scap/` or any of the 24 protected directories; dev seeds `100..104` only; confirmation seeds `300..319` remain 100% sealed):

1. **Experiment A — Leave-One-Site-Out Tail Transport Audit & Site-Balanced vs Call-Weighted Odds on ALL 5 `Microgrid-BESS-24 B=800` Histories**:
   - Replay all 5 closed R3-Immediate (and R3.1-Adaptive) `Microgrid-BESS-24 B=800` histories (`s100..104`).
   - Compute leave-one-site-out stress odds $\kappa_{-j} = \max(1, (A - \sum_{s:x_s=j} I_s Y_s)/(B - \sum_{s:x_s=j} I_s g_s))$, log largest $\Delta q$, top contributing site IDs/visit counts/pre-block risks, and which truly feasible reports are wiped out by transport.
   - Compare **site-balanced odds / site-balanced scoring** (so a single site revisited 15 times cannot dominate 15 unrelated feasible sites!) vs call-weighted odds (`SCAP_R3_1.patch`) first on **out-of-site future paid-bit log-loss**, and only after closure on 5-seed OOS `U_cov / HV / CVR`.
   - Also inspect the exact per-site properties distinguishing `s100/s103` (over-conservative empty) from `s101/s104` (infeasible admission at `q = 2.0–2.2`).
2. **Experiment B — Elementary-Cell Ownership Weights in `Plan` (Duplication-Invariant Area Weights) + One-Factor Ablation**:
   - In `Plan.__init__`, replace duplicated per-site rectangle area `(1-f).clip(0).prod(axis=1)` with **exact elementary-cell ownership weights** (each 2D grid cell induced by slate coordinates is assigned to its highest covering density with deterministic tie division, frozen before planning to preserve Proposition 1's convex gap; total weight strictly `<= Area(union) <= 1` and invariant to duplicating an identical frontier rectangle!).
   - Compare clean ownership variants (`paid_owner_only` vs `all_owner` vs `paid_owner_plus_unpaid_delta`) on matched decision states (checking tie invariance & rectangle-duplication invariance explicitly) and factor the 4 surgical mechanisms **one at a time** on the 6 Gate A cells (`Nonlin-500`, `Spectral-500`, `RZDT2-300`, `Microgrid-800`, `ED-300`, `Homo-Null-800`, plus `NoCrossSiteVar` on the 3 het cells):
     - (F1) `p * added_hv` paid slate ranking,
     - (F2) Equal-cost pair-vs-2-singles KG comparison,
     - (F3) Frozen elementary-cell ownership risk weights in `Plan`,
     - (F4) Site-balanced / transport-safe adaptive odds `Event`.
3. **Decision Gate After Experiments A & B**:
   - Only if a clean, principled, non-cheating **R3.2** synthesis (`<= 1,100` core LOC, 0 problem-specific rules/caps, 16/16 Lean preserved) clears ALL 6 Gate A hurdles locally (including positive 3-cell `Full - NoCross` & `>= 1` constraint-channel split on Nonlin/Spectral), apply cleanly to `s_hetmoo_scap/`, pass full `pytest -W error` + `16/16` Lean 4.37.1 + independent `read-only` Codex audit (`P0 = 0, PASS`), commit & push, and run **certified Slurm-lease Gate A (`50` runs / `10` shards)** + unsplit replay check.
   - If a subtle math/allocation trade-off persists after Experiments A & B, send the clean one-factor diagnostic table to `or-hetmoo-code-gpt` (`6.3 Astra Pro` max) BEFORE launching any Slurm lease.
