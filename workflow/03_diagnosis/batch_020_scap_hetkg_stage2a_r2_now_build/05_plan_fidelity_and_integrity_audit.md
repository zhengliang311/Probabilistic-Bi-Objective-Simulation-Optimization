# Plan-Fidelity, Mechanism-Activation & Anti-Cheating Audit — SCAP-HetKG Stage-2A-R2 (`SCAP_R2_Now.patch`)

- **Date**: 2026-12-29
- **Round**: 20 (`batch_020_scap_hetkg_stage2a_r2_now_build`)
- **Base R2 Build Commit**: `2cb98ef` (`SCAP_R2_Now.patch` verbatim, core SHA-256 `36db81197412...`)
- **Independent Read-Only Codex Audit**: `02_codex_audit.md` (`gpt-6.3-astra @ ultra`, fresh session, **`P0_COUNT = 0`, `AUDIT_VERDICT = PASS`**)

## 1. Plan-vs-Implementation Fidelity (`SCAP_R2_Review.md` & `SCAP_R2_Now.patch`)

| Component | Status | Concrete Evidence |
| :--- | :---: | :--- |
| Harmonic KL-minimizing variance center $m_C = 2 R u_C / (R + u_C)$ | **EXACT** | Byte-identical patch application to `variance_event.py` (`_center`, `_propose`, `_Channel`); verified deterministic relative bound in `SCAP_R2_Checks.py` & `test_scap_hetkg.py`. |
| Node-local 16-df martingale E-value forward split test | **EXACT** | Byte-identical patch application to `variance_event.py` (`_screen`, `tests`); `0/3` null splits on `Homo-Null-20` smoke trajectories. |
| 1D calibrated probit quantile shift `b` & variance-quadrature $p_T$ | **EXACT** | Byte-identical patch application to `variance_event.py` (`Event.predict`, `Event._scores`); exact `mix_loss` identity verified (`max err = 3.98e-13 <= 1e-9`). |
| Unified `Plan`–`Event` marginal anchor, `.75` boundary interleaving, zero fresh-first preemption, equal-cost opposite-payment-class `Plan.compare` | **EXACT** | Byte-identical patch application to `mean_proposals.py` and `acquisition_report.py`; paid-slate marginal match `< 1e-10`; optional repeat calls surged to `32–172` per run in local smoke. |
| Core LOC cap (`<= 1,100`) & Lean 4.37.1 proof preservation | **EXACT** | Core 5 files = **`1,098 / 1,100`** physical lines (`runner.py`, `__init__.py`, `lean/*` = `0` diff); `116/116` `pytest -W error` + `16/16` Lean 4.37.1 kernel checks PASS; `N=800` runtime `78.3s < 200s`. |
| Stage-2A-R2 Slurm-lease cluster pipeline & `SCAP_R2_Gate.py` schema | **EXACT** | `200` runs (`20` cells × `SCAP-A`/`SCAP-C` × `seeds 100..104`) packed into `40` five-run LPT shards + `1`-run canary (`Microgrid-BESS-24|B300|SCAP-A|s100`), strictly `SLURM_NODES` (`slurm_node001,002,004,005,006`); synthetic analyzer output passes unmodified `SCAP_R2_Gate.py`. |

## 2. Anti-Cheating, Seed Isolation & Protected-Directory Verification
- **Protected Directories**: `0` tracked diff across all 24 frozen/protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v8/`, `s_hetmoo_cov/`, `cluster/fh_hetkg*`, `cluster/rpr_hetkg*`, `paper/`).
- **Seed Isolation**: `DEV_SEED_ALLOWLIST = (100, 101, 102, 103, 104)` enforced in `runner.py`, `run_scap_shard.py`, and `analyze_scap_dev_on_hpc.py`; confirmation seeds `300..319` verified rejected before simulation.
- **Zero Hidden Calls / No Ground-Truth Leakage**: Single simulator entry point `runner.py:101`; OOS & synthetic truth evaluation strictly post-trajectory (`runner.py:169–193`).

## 3. Open Scientific Risks Monitored in Stage-2A-R2 Pilot (Zero Cherry-Picking)
Local 14-run smoke (`r2_local_smoke_report.md`) confirmed major gains on `Homo-Null-20` (`0` splits, CVR halved), `ED-Staff-24 C103` (`-0.782 -> +0.204`), `HD-Spectral-30 A101` (`0.000 -> +0.502`), and `HD-Nonlin-20 A100/A101`, while flagging two mechanisms to evaluate across the full unbiased 200-run panel:
1. Sparse non-null split activation under the fixed-scale E-value test (`2` splits across `11` non-null smoke runs, causing `1`-leaf fits on `Nonlin-300`).
2. `Microgrid-BESS-24` admission calibration variance across seeds (`A101` reported 6/8 infeasible sites; `C101` abstained).

Launching the audited 200-run Stage-2A-R2 Slurm-lease pilot on unmodified `SCAP_R2_Now.patch` provides the complete, unbiased 20-cell × 5-seed measurement required by `SCAP_R2_Gate.py` before any R2.1 modification or Stage-2B advancement.
