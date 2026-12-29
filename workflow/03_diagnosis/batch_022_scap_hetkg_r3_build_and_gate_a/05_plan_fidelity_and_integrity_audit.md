# Plan-Fidelity, Mechanism-Activation & Anti-Cheating Audit — SCAP-HetKG Stage-2A-R3 Dual-Planner Gate A (`Immediate` & `Horizon`)

- **Date**: 2026-12-29
- **Round**: 22 (`batch_022_scap_hetkg_r3_build_and_gate_a`)
- **Independent Read-Only Codex Audit**: `02_codex_audit.md` (`gpt-6.3-astra @ ultra`, fresh session, **`P0_COUNT = 0`, `AUDIT_VERDICT = PASS`**)
- **Audited Core Builds**:
  - **R3-Immediate (`SCAP_R3.patch` verbatim)**: `1,099 / 1,100` physical core LOC, SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, `SCAP_R3_Checks.py` PASS (POSIX), `127/127` `pytest -W error`, `16/16` Lean 4.37.1, `N=800` combined `47.8s`.
  - **R3-Horizon (`SCAP_R3_Horizon.patch` verbatim in isolated staging bundle)**: `1,100 / 1,100` physical core LOC, SHA-256 `ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b`, `SCAP_R3_Horizon_Checks.py` PASS (POSIX).

## 1. Plan-vs-Implementation Fidelity (`SCAP_R3_Review.md` §3 & §6.1)

| Component | Status | Evidence |
| :--- | :---: | :--- |
| Proper 7-scale mixture martingale split test + Ville early crossing (`variance_event.py`) | **EXACT** | Byte-identical `SCAP_R3.patch` / `SCAP_R3_Horizon.patch`; verified exact log-sum-exp identity, scale invariance, GLR domination, early crossing, and single spending charge in `SCAP_R3_Checks.py` & `test_scap_hetkg.py`. |
| Redesigned standardized linear-tree `SCAP-C` ($\sqrt{12}$ box, $\sqrt{12d}$ DCT, within-leaf centering) | **EXACT** | Byte-identical patch; verified exact units, orthogonality $X_{\text{leaf}}^\top X_{\text{smooth}} = 0$, and positive-definite Hessian. |
| Two-component working mixture constraint variance + PSD diagonal lift (`mean_proposals.py`, `acquisition_report.py`) | **EXACT** | Verified exact identity against `model.cov` and positive-semidefinite planning covariance. |
| One-sided empirical predictive stress tail (singleton innovations, $q \ge z$, $\tilde p \le p_z$ before guard, exact $\log 2$ telescoping) | **EXACT** | Verified in `SCAP_R3_Checks.py` & `test_scap_hetkg.py`; exact `NoCrossSiteVar` bitwise clean-stream isolation across A/B/C preserved. |
| Feasibility-aware coordinate sweep + exact `added_hv` + 64-candidate full-GP rerank + enlarged paid slate (`<= 47`, total `<= 63`) | **EXACT** | Verified `added_hv` to `1e-12` against `realized_utilities` and bit-62 mask safety (`slate_size <= 63`). |
| Gate A dual-planner short falsification (`50` runs / `10` Slurm shards per planner on 6 cells × dev seeds `100..104`) + Gate B (`stage2a_r3`) schema compatibility | **EXACT** | Both `SCAP_R3_Gate.py` and `SCAP_R3_Horizon_Gate.py` synthetic schema checks PASS; `P1-02` (`jsonl_bytes` + row `shard_tag`) closed in `analyze_scap_dev_on_hpc.py`. |

## 2. Anti-Cheating, Seed Isolation & Protected-Directory Verification
- **Protected Directories**: `0` tracked diff across all 24 frozen/protected directories, `__init__.py`, `lean/*`, `ROADMAP.md`, and batches 019–021.
- **Seed Isolation**: `DEV_SEED_ALLOWLIST = (100, 101, 102, 103, 104)` enforced across solver, tests, workers, and both bundles; confirmation seeds `300..319` 100% sealed.
- **Zero Hidden Calls / OOS Integrity**: `archive_oracle_hv` runs closed-form synthetic evaluation post-trajectory ONLY when `hv_ratio is not None` (`None` on operational cases, zero extra OOS evaluations).
- **Adverse Finding Preserved**: `test_microgrid_clamped_plateau_initialization_and_recommendations` explicitly logs and preserves the adverse Microgrid `SCAP-A B=500 s=100` empty-report regression under empirical stress so Gate A evaluates operational service honestly across all 5 dev seeds for both planners.
