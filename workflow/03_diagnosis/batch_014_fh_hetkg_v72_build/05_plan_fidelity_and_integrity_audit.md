# Tier-L Plan-Fidelity & Anti-Cheating Audit — FH-HetKG v7.2 (Pre-Pilot)

- **Batch**: `workflow/03_diagnosis/batch_014_fh_hetkg_v72_build`
- **Audit Tier**: `Tier-L` (Pre-Pilot Local Forensic Gate before Phase-1 330-run v7.2 Mechanism Identification Panel on `seeds 100..104`)
- **Active Branch**: `codex/shetmoo-stage3-20261124` (base `HEAD = cbda16d47c2b4a1e4cb3776eac383f3b37d9638e`)
- **Verified `V72_SOURCE_SHA256`**: `e4ee7ac312e4b6cd7b7c8e8160a0313938f973117e1b38b7af4593a8b51eb645`
- **Independent Auditors**: Two clean `read-only` Codex `gpt-6.3-astra @ ultra` audits (`02_codex_audit.md` -> `02_codex_audit_verify.md`, final verdict **`PASS`**, `P0 = 0`, `P1 = 0`, `P2 = 1`).

## 1. ROADMAP v7.2 Plan-vs-Implementation Fidelity Table

| ROADMAP v7.2 Component | Status | Verification Evidence |
|---|---|---|
| 1D Chance-Crossing Tail Model ($b = a / e^{\kappa/2}$, Jacobian prior, 1D scalar admission over $h$, outward interval fallback) | **EXACT** | `surrogate_v7_2.py`; independent nested quad `max_err = 4.89e-14`, analytical gradient `3.49e-11`, zero 3D quadrature / interior mixed refit. |
| Prequential Two-Expert Aggregation ($G$ & $T$ on exceedance bit $I_t$ via integrated predictable forecast, coherent shared latent model index) | **EXACT** | `surrogate_v7_2.py`, `optimizer_v7_2.py`; strict causality verified, telescoping bound `L_agg <= min(L_G, L_T) + log 2` verified (`<= 5.2e-15`), basis-switch history preserved. |
| Cached Incremental Rank-1 Precision Updates + `_safe_quantile` Zero-Warning Guard | **EXACT** | `surrogate_v7_2.py`; 175 rank-1 add/downdates verified (`<= 3.56e-14`), `pytest -W error` 51/51 PASS with 0 warnings. |
| Exact Pre-Polish Joint Retention + Per-Row Martingale Mask + Exact Commit Tie-Breaking | **EXACT** | `allocation_v7_2.py`, `optimizer_v7_2.py`; 640-proposal pool scored exactly before 4 polish origins; retired `separate_fast`, `TwoSite`, `DoubleH`, `RawTilt`. |
| Route R (Coupled Antithetic Scenarios + Canonical Physical Report-Switching Utility + Dinkelbach Rate Pricing $\rho^*$) | **EXACT** | `allocation_v7_2.py`, `surrogate_v7_2.py`; `0/1024` expert Sobol aliasing (`|mean| = 0`), canonical `report_utility` matches frozen `fh_chv_kg.py` on all `(-inf, 1)^2`, `0` fictitious dominated-insertion gains, Dinkelbach exhaustive mask match `<= 2.22e-16` + LP dual check. |
| 4-Symbol Copula (`R-Joint` vs `R-Joint0`) + Route S Single Obj-2 Sign + Full 11-Arm Mechanism Matrix | **EXACT** | `allocation_v7_2.py`, `optimizer_v7_2.py`, `build_v7_2_mech_pilot.py`; 330 unique runs (6 cells x 11 arms x 5 dev seeds `100..104`), incremental copula `0.234 s` for 720 updates, Route S quad match `3.55e-15`. |
| Paid-Site Calendar Binding, OOS Physical Accounting, Exact Rational CVR (`Fraction`) | **EXACT** | `runner_v7_2.py`, `analyze_v7_2_dev_on_hpc.py`; 100% mutation rejection on unpaid/duplicate recs, OOS counts, and strict feasibility; exact `1/100` rational Null CVR. |
| Pre-Pilot Waiver for Multi-Seed Full-Baseline Beat | **MODIFIED_OR_COMPROMISED** (Expected Pre-Pilot) | Multi-seed 5-seed evaluation across the 11-arm mechanism panel + frozen comparators is the exact scope of the upcoming Round-15 `pilot`-tier experiment (`330` runs). |
| `P2-03` Short-History Prefix Copula Interpolation (`0.0028` on 3/41 micro-run prefixes, `0/3` action changes) | **DROPPED_OR_DEFERRED** (Non-Blocking P2) | Zero decision/stopping-mask impact; retained in audit log. |

## 2. Anti-Cheating, Isolation & Integrity Checks

1. **Zero Protected-Directory Edits (`0/18`)**: `git diff --stat HEAD` is empty; all 18 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v7_1/`, and all prior cluster dirs) are 100% untouched; `55/55` frozen dependency SHA-256 hashes match.
2. **Zero Oracle / Seed Leakage**: No benchmark-name branching in acquisition, no hard-coded staffing formulas or island coordinates, no Tan precursors; both seed guards reject 20/20 confirmation seeds (`300..319`); `0` confirmation runs executed.
3. **Core Mechanism Activation & Runtime Sanity**: Verified across local `s=100` `B=800` runs (`RZ`, `ED`, `MG` for `R`, `R-Joint`, `S`): 7,200/7,200 search evaluations accounted, 0 support failures, 0 unresolved admissions, `R` recovered both RZDT2 islands (`0.9919`, `0/23` CVR) and beat `SHetKG s=100` on ED (`0.6754`, `0/10` CVR, `U=0.2905`); pooled search times `R=112.0s`, `R-Joint=93.7s`, `S=60.1s` (all well under `250 s`).

## 3. Verdict

- **Plan-Fidelity Status**: `PASS` (pre-pilot `pilot`-tier waiver for multi-seed baseline beat; `0` bad drift, `0` cheating, `0` P0, `0` P1).
- **Authorized Next Step**: Commit v7.2 source + Round-14 docs -> export & commit signed 330-run Slurm-lease Mechanism Panel manifest -> push -> clear `pilot` pre-experiment gate -> execute 1-item Slurm canary + 24-shard 330-run Mechanism Identification Panel on `slurm_node001..slurm_node006`.
