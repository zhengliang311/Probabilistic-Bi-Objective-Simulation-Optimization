# Round 18 Triage & Stage-1 Closure Decision (`SCAP-HetKG`)

- **Date**: 2026-12-29
- **Batch**: `batch_018_scap_hetkg_stage1_lean_build`
- **Package**: `s_hetmoo_2026/s_hetmoo_scap/` (`1,099 / 1,100` core physical LOC across 5 files; `1,395` test LOC)
- **Verification**: `100 passed in 147.68s` (`pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`, including single-threaded `N=800` timing gate `< 200s`)
- **Final Stage-1 Status**: **`PASS — 0 P0, 0 P1 — Stage 2A Slurm-Lease Pilot AUTHORIZED`**

---

## Forensic Audit & Repair Closure Trail

| Audit Wave | Findings | Resolution & Evidence |
| :--- | :--- | :--- |
| **Initial Codex Tier-L Audit (`02_codex_audit.md`)** | 8 P0, 7 P1 | Cycle 1 (`03_astra_p0_fix_report.md`) closed 6 P0 + 4 P1 (`77/77 pytest`). |
| **Cycle-1 Re-Audit (`02_codex_audit_signoff.md`) + Neon `Microgrid-BESS-24` Diagnostic** | 3 Codex P0 (`P0-2`, `P0-6`, `NEW P0-A`) + 1 Neon P0 (`NEW P0-B`: clamped-plateau `z=550,000` / init scale freeze / zero-slope ridge shrinkage) + 3 P1 (`P1-1`, `P1-2`, `P1-7`) + `P0-3*/Raw` | Cycle 2 (`04_astra_cycle2_fix_report.md`) closed all 8 items (`94/94 pytest`, `1,097 LOC`; `Microgrid-BESS-24 B=500` recovered `HV=0.0291`, `CVR=0.000`, `U_cov=+0.0195` in `18.0s`). |
| **Cycle-2 Independent Sign-Off (`02_codex_audit_cycle2_signoff.md`)** | 1 floating-point `S/v` ranking nuance (`NEW P0-C`) + 1 edge-quantile / shifted-boundary quadrature nuance (`P1-2`: `alpha=0.50`, `alpha=0.95`, `pair=±18 alpha=0.05`) | Closed cleanly via 2-line kernel-ranking omission of constant `S/v` (keeping `compressed_nll` intact) + exact `z=0` / complementary `z<0` / boundary-slope quadrature switching. All 3 routes pass `NEW P0-C` bitwise identically; all 4 Codex quadrature fixtures pass to `< 5e-10`. Full suite `100/100 pytest -W error`, core LOC **`1,099 / 1,100`**, zero diffs on frozen/protected directories. |

---

## Next Action (Stage 2A via `scheduleurm` Slurm Lease)
1. Commit & push Stage-1 clean `HEAD` to `codex/shetmoo-stage3-20261124` and `main`.
2. Record Round 18 (`P0 = 0`, `P1 = 0`, `tier1-verdict = pass`) and verify `check-pre-experiment --experiment-tier pilot` exits `0`.
3. Open Round 19 (`batch_019_scap_hetkg_stage2a_competing_routes`), build isolated Slurm-lease cluster package `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/`, run 1-item remote canary on `slurm_node001`, then dispatch the full **Stage-2A 300-run competing-route matrix** (`SCAP-A`, `SCAP-B`, `SCAP-C` × 6 Stage-2A problems `{300, 500, 800}` + `HD-Spectral-30 {300, 500}` × dev seeds `100..104`) across `slurm_node001, slurm_node002, slurm_node004, slurm_node006` via `scheduleurm` Slurm lease.
