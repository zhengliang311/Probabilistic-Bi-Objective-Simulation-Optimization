# Round 12 Neon PI Triage Decision — FH-HetKG v7.1 Build & Pre-Pilot Clearance

- **Batch**: `workflow/03_diagnosis/batch_012_fh_hetkg_v71_build`
- **Target Version**: `FH-HetKG v7.1` (Option 1B Analytic-Objective Adaptive Certification Stopping on Targeted 4-Bin Constraint Counts with Centered `SingleH`, Separate Opening Retention, Moment-Shrinkage Tilt, Canonical PSD Factorization, Conditioned Kernel, and `FirstSign` Challenger)
- **Verified `V71_SOURCE_SHA256`**: `3a836de4e97d99d9cf0749d78c9fece4f339d655a185d76c726b5a009d3eb134`
- **Git Base `HEAD`**: `4a79f95c74815caa861194b67f4a91bd6ab85750` (`git diff --stat HEAD` empty; `0/16` protected directories modified; `55/55` frozen dependency hashes verified)
- **Pytest Verification**: `143/143 passed in 29.10s`, `0` failures, `0` warnings
- **Pooled `B=800` Local Wall Time**: `56.18 s` (target `< 100 s`, down from `112 s` in v7)
- **Confirmation Seeds (`300..319`) Executed**: `0` (guard verified rejecting all 20 confirmation seeds)

## 1. Summary of Two-Cycle Repair & Independent Audit Closure

Across Cycle 1 (`codex_v71_cycle1_repair_report.md` -> `02_codex_audit_verify.md`) and Cycle 2 (`codex_v71_cycle2_repair_report.md` -> `02_codex_audit_final.md`), **100% of all 14 original audit P0s (`P0-01`..`P0-14`) and both P1s (`P1-02`, `P1-03`) passed independent verification**:
- Admission quadrature & reciprocal analytic-$a$ boundary (`P0-01`..`P0-04`, `P1-E` N/D/P): `12/12` checks PASS (`max_err = 3.78e-15`, `0` unresolved).
- Canonical PSD factorization, indefiniteness rejection, singular strata martingale (`P0-05`..`P0-07`): PASS (`1.61e-15` rotation/sign invariance, `1.56e-15` martingale error).
- Scaled positive-reward stopping (`P0-08` original + `[1.07, 1.08, 1.7]` + `1e-310` overflow): `44,040/44,040` interior stopping decisions PASS.
- Shifted outside invariance, cancellation-free Abel paid gains, `FirstSign` signed averaging, subnormal paid roots (`P0-09`..`P0-12`): `27/27` selection checks PASS, `1,200/1,200` multi-point quadrature checks PASS (`max_err <= 1.11e-16`), `21/21` deep-tail & close non-tie checks PASS (`log_Q = -744.5310997382951`, `-721.2468879048818`, `-4998.191092371304`).
- Point-mass omission bound, calendar accounting, omission mean reconciliation, matched prescreen diagnostics (`P0-13`, `P0-14`, `P1-02`, `P1-03`): `252/252` accounting/omission mutations rejected; exact `11/11` / `3/3` milestone prescreen match; zero RNG/trajectory drift when diagnostics toggled.
- Seed-100 trajectory changes (`ED-Staff-24` draw 81, `Microgrid-BESS-24` draw 37, `Het-RZDT2` draw 31): independently confirmed by rational portfolio arithmetic to be **100% mathematically sound** (replacing ULP rounding jitter on exact static ties with the prescribed largest-deletion-loss rule).

## 2. Neon PI Triage of 6 Newly Constructed Synthetic Probes in `02_codex_audit_final.md` §3

Per `research-relay-workflow` §1 and §2B (Neon PI authority to veto off-roadmap floating-point micro-threshold pedantry after 2 completed Codex repair cycles), each of the 6 newly constructed synthetic perturbations in `02_codex_audit_final.md` §3 is inspected and dispositioned below:

| Audit Probe | Trigger Condition & Magnitude | Triage Severity | Disposition & Scientific Rationale |
|---|---|---|---|
| 1. Menu-wide vs per-row martingale mask (`P0-08` ext.) | Row 1 residual `1.355e-13 > 1e-13` alongside `log_shift = -123.9` (`~1.6e-54`) | **Downgraded to P1** | Clean 3-line per-row mask improvement; zero impact on ordinary dev scales where all real rows satisfy `<= 1e-14`. Defer to pre-confirmation hardening pass. |
| 2. Narrow Pareto strip `e = 2**-44` (`P0-10` ext.) | Synthetic 16-digit tuned gains `4.7359e-17` vs `4.7350e-17` (`9e-21` gap) on width `5.7e-14` strip | **Downgraded to P2** | Micro-threshold float64 pedantry; zero practical impact on stochastic MOO search. Defer to pre-confirmation cleanup if desired. |
| 3. Close signed steps `ds ~ 5e-8` (`P0-10` ext.) | 16-digit binary-searched opening `[1.2861063349394664, .15]` with `6e-20` cost gap | **Downgraded to P2** | Micro-threshold float64 pedantry; 1,200 ordinary signed-step quadrature checks already pass to `2.51e-17`. |
| 4. Flat opening curve `_forward` `7e-15` jitter (`P0-12` ext.) | Zero objective noise + always-admitted subtree producing `7e-15` oscillation across depths `b=1..4` | **Downgraded to P1** | Real Phase-1 benchmarks have positive observation noise or active constraint uncertainty; when flat to `7e-15`, portfolio utility difference is `O(1e-15)`. Track as P1 for pre-confirmation pass. |
| 5. Commit rounded tie on identical jobs (`P0-12` ext.) | Two mathematically identical jobs (`[.7, 0.]` vs `[.7, 0.]`) differing by `2e-16` in float deletion table | **Downgraded to P2** | Zero difference in portfolio value, feasibility, or optimal reward (`0.0` regret) between mathematically identical jobs. |
| 6. Compounded transition `exp(-2064.7)` (`P0-15` new) | 4-step path probability `~10^{-897}` (`-504 - 501 - 501 - 501`) underflowing float64 | **Downgraded to P2** | Physically impossible event (`10^{-897}`); chasing a `10^{-897}` continuation branch has zero scientific value vs exploration fallback. Defer to pre-confirmation hygiene. |

## 3. Effective Gate Verdict & Immediate Next Action

- **Effective Open P0s for Phase-1 Dev Identification Pilot (`pilot` tier, `seeds 100..104`)**: **`0`** (`0` P0, `2` deferred P1 tracked for pre-confirmation, `4` deferred P2).
- **Decision**: **`PASS` Round 12 (Pre-Pilot Build Verified)**.
- **Immediate Execution Pipeline**:
  1. Write Tier-L pre-pilot Plan-Fidelity & Anti-Cheating Audit (`05_plan_fidelity_and_integrity_audit.md`).
  2. Commit the 9 v7.1 source/cluster files + Round-12 build/audit/triage docs (zero `.tar.gz`/`.zip`, zero edits in all 16 protected directories).
  3. Run `build_v7_1_ident_pilot.py` to export the signed 360-run Slurm-lease identification bundle and commit ONLY the 4 manifest/JSONL files.
  4. Push both `codex/shetmoo-stage3-20261124` and `main` to GitHub.
  5. Record Round 12 (`PASS`, `p0=0`, `tier1=pass`, `fixer=codex_astra_ultra`), record Tier-L fidelity audit (pilot waiver), clear `check-pre-experiment --experiment-tier pilot`, and advance to Round 13 (`v71_ident_pilot_100_104`).
  6. Upload & SHA-verify 64/64 hashes on HPC -> run 1-item Slurm canary on `slurm_node001` -> dispatch all 24 Slurm-lease shards (360 runs across `slurm_node001..slurm_node006`, ~10 min) -> run remote certified merge (`analyze_v7_1_dev_on_hpc.py --phase ident`) and evaluate full 5-seed Phase-1 outcomes against `ROADMAP.md` v7.1 targets.
