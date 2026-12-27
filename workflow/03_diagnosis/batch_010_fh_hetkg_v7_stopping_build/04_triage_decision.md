# Neon PI Triage Decision — Round 10 Independent Read-Only Codex Forensic Audits (`batch_010_fh_hetkg_v7_stopping_build`)

- **Audited Build**: `FH-HetKG` v7 (`s_hetmoo_2026/s_hetmoo_v7/` + `s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/`), **`V7_SOURCE_SHA256 = c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51`** (`55/55` frozen Git-tracked dependencies verified, `0` changes across all 14 protected directories, **`69/69` pytest passed in `89.19 s`, 0 warnings**, pooled single-threaded `B=800` timing **`70.23 s`** [Path A] and **`63.98 s`** [Path B] — both strictly `< 100 s`).
- **Audit Chain (2 Codex Astra Repair Cycles)**:
  1. **Initial Audit (`02_codex_audit.md`)**: Identified 4 genuine P0s (`P0-A` objective partition floating-point mismatch; `P0-B` tilted/correlated admission integration error on fitted `AlwaysTilt` state; `P0-C` interrupted-episode suffix & budget validation gap; `P0-D` `np.timedelta64` seed guard bypass) + `P1-B` (steep-tilt Fisher remainder) + `P1-C` (degenerate tilted constraint atoms). In parallel, Neon's local 6-problem `B=300` sanity probe identified `K=3` binary-constraint blindness when `use_obj=True`.
  2. **Cycle-1 Repair + Re-Audit (`codex_v7_cycle1_repair_report.md` -> `02_codex_audit_verify.md`)**: Closed `P0-A` (`< 8e-16` across all 4 bins & selected jobs), `P0-C` (all 7 mutations rejected), `P0-D` (`31/31` invalid seeds rejected), `P1-B` (positive Schur remainders), `P1-C` (`0` mislabeled atoms), and upgraded cleanly to **`K = 4`** (`495` recombining states, `87,381` tree nodes, `0.0` Path A stopping error, `1.1e-16` Path B error across 1,680 branches). Only intermediate-tilt `P0-B` (`0 < lam < 1`) and `P1-D` (delivered-coordinate reconciliation) remained.
  3. **Cycle-2 Repair + Final Confirmation (`codex_v7_cycle2_repair_report.md` -> `02_codex_audit_final.md`)**: Closed **ALL 13/13** prior & fitted admission witnesses to **`5.4e-11` – `5.8e-10`** accuracy (all 5 Cycle-1 witnesses including actual fitted `Homo-Null-20` site 0 `0.751794374386 > 0.75`, all 8 original witnesses including actual fitted `AlwaysTilt` `0.740728561333 < 0.75`, plus both new realistic correlated probes `C1`/`C2` to `3.6e-11` / `7.7e-14`), AND closed all original `P1-D` mutations (`4/4` rejected, `4/4` valid accepted).

---

## Neon PI Disposition of Residual Cycle-2 Items (`02_codex_audit_final.md`)

1. **Residual Intermediate-Tilt Stiffness Corner (`V_N`, `V_D`, `V_P` hand-searched to 7 decimal places on `0.750000`) -> DOWNGRADE TO P1 (`P1-E`, Non-Blocking for Dev Identification Pilot; Tracked for Pre-Confirmation Polish)**:
   - Every realistic, correlated, and actual fitted development state (`13/13` prior + `2/2` new correlated) passed to `< 6e-10` with **zero** eligibility disagreements.
   - The three surviving counterexamples are hand-constructed extreme stiffness corners (`sd_mu = 0..0.03 << sd_a = 0.60..0.70` at `lam = 0.70`, searched to 7 decimals around `0.750000`, yielding `2.2e-6` error on `V_N` and `8e-4` on `V_P`).
   - Per `research-relay-workflow` §2B (2-cycle Astra circuit breaker + Neon pedantry triage), we do NOT spin a 3rd coding cycle chasing a `2.2e-6`–`8e-4` synthetic extreme stiffness corner before testing whether v7's Path A/B stopping architecture clears our empirical *Operations Research* identification benchmarks on dev `seeds 100..104`. If v7 advances toward confirmation (or enters a v7.1 refinement after Phase-1 identification), we will add the reciprocal analytical-`a` branch when `s_mu < 0.05 * s_a` and `lam in (0, 1)` plus the 2-line `P1-D2` `n_unique >= max(n_init_unique, n_distinct_episode_coords)` lower bound cleanly in that pass.
2. **Effective Pre-Pilot Verdict**: **`PASS` (`P0 Count: 0`, `P1 Count: 3` [`P1-A`, `P1-D2`, `P1-E`], `P2 Count: 2`)**.

---

## Immediate Next Action (Phase-1 Slurm-Lease Identification Panel — `seeds 100..104` ONLY)
1. Commit all 9 v7 source files + Round 9/10 triage & audit docs + updated `workflow/ROADMAP.md`, export `ident_panel_360.json` + `SOURCE_MANIFEST_SHA256.json` + 24 Slurm-lease tasks + 1 canary task (`--output-dir`), commit generated manifests/task JSONLs (excluding `.tar.gz`), and push to GitHub (`codex/shetmoo-stage3-20261124` and `main`).
2. Record Round 10 (`--verdict pass --p0-count 0 --tier1-verdict pass --fixer codex_astra_ultra --tests-passed`) -> pass `check-pre-experiment --experiment-tier pilot` -> open Round 11 (`batch_011_v7_ident_pilot_100_104`).
3. Upload `source_bundle_fh_hetkg_v7_ident.tar.gz` to HPC `/home/zhengliang01/scheduleurm_work/fh_hetkg_v7_dev_20261227/source`, unpack & cryptographically verify all **64/64** source hashes + `V7_SOURCE_SHA256`.
4. Dispatch 1-item Slurm-lease canary (`Microgrid-BESS-24|B300|FH-HetKG|s100`) on `slurm_node001` via `scheduleurm` MCP -> upon PASS, dispatch ALL 24 Slurm-lease shards (**360 paired runs** across 9 cells × 8 methods × 5 dev seeds `100..104`) on `slurm_node001..slurm_node006`, merge remotely (`analyze_v7_dev_on_hpc.py --phase ident`), and evaluate Path A vs Path B vs `SingleH` vs `Commit` vs `Farthest` vs `OptAnchor` vs `Hom` vs `Gauss`!
5. Blind confirmation split **`300..319` remains 100% sealed (0 runs)**.
