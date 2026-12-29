# Round 26 Neon Triage Decision: `ContQ_HalfHorizon` Linux Replication, Eligibility-Gap Correction & Round 27 Dual-Protocol Authorization (`Path B` Profile + Parameter-Free `Path A`)

- **Date**: 2026-12-30
- **Loop / Round**: Code Hub (`loop_e1f64c734c`), Round 26 (`batch_026_scap_hetkg_r3_2_equal_budget_continuation`)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Evaluated Evidence**:
  - Local Round 26 artifacts (`51f29c1`): `01_part2_predeclaration.md`, `exp_cont/part1_fixed_history_report.md`, `exp_cont/part2_contq_report.md`, `exp_cont/part2_contq_results.json`, `05_plan_fidelity_and_integrity_audit.md`.
  - Independent Linux `6.3 Astra Pro` (max) AE audit (`03_web_diagnosis.md`, `attachments/SCAP_Round26_AE_Review.md`, `attachments/SCAP_Round26_Evidence_extracted/`, including `R26_PathA.py`, `R26_Forensics.py`, `R26_Synthesis.py`, and 10 fresh Linux `ContQ` trajectories matching Windows to `<= 1.12e-16`!).
- **Verdict**: **`PERMANENTLY RECORD ROUND 26 PART 2 AS 1/2 FAIL`** · **`HOLD SLURM GATE A`** · **`CONTINUE TO ROUND 27 (SEPARATE PRE-RUN COMMIT FOR PATH B DESCRIPTIVE PROFILE + PARAMETER-FREE PATH A FALSIFICATION)`**

---

## 1. Independent Audit Rulings Adopted (`P0 = 0`, `3 P1`, `2 P2`)

1. **Exact Linux Replication & Binding Stop-Screen (`1/2 FAIL` Permanent)**:
   - All 10 fresh Linux `ContQ_HalfHorizon` runs (`1,100/1,100` LOC, manifest `5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909`, `7/7` fixed-action `NoCross` PASS, `18/18` budget conservation, isolated `cont` stream) replicated our committed results within **`1.12e-16`**:
     - `ED-Staff-24 B=300`: `U = +0.191022`, `5/5 pos`, `CVR = 0.040` (**PASS**, beating `c64` `+0.172490`, `upside64` `+0.142874`, and all 6 external baselines `<= +0.1646`).
     - `Het-RZDT2 B=300`: `HVr = 0.9585384312230064`, `U = +0.517206`, `5/5 dual`, `Arch = 0.986785`, `CVR = 0.0318` (**FAIL** by `-0.001462` vs unrounded `0.960`).
   - Round 26 Part 2 remains permanently **`1/2 FAIL`** and original Part 3 remains permanently **CLOSED**. We NEVER round `0.958538` to `0.960` and NEVER retune `H//4` on dev seeds `100..104`.
2. **P1-1 Adopted — Exact Discovery / Eligibility / Selection Decomposition**:
   - Post-run decomposition $1 - H_S = (1 - H_D) + (H_D - H_E) + (H_E - H_S) = 0.013215 + \mathbf{0.028076} + 0.000171 = 0.041462$ proves **eligibility accounts for `99.40%` of the archive-to-report gap**.
   - Correction to our Round 26 dossier: on `RZDT2 s100`, right-axis designs `(79,0,0,0,0)` (`n=1, p=.186`), `(81,0,0,0,0)` (`n=5, p=.579`), and `(82,0,0,0,0)` (`n=1, p=.716`) WERE already in the paid archive (received `0` upside nominations while origin took `143/155`); setting only visited `(79,0,0,0,0)` to score 1 lifts `s100` from `.9400` to `.9665`.
   - Furthermore, the primary repeat inversion happened inside `c64`'s short `Plan.compare()` (`119/763` greedy paid -> **`573/763`** short-KG paid; `846/988` repeat calls retained without reversal; `ContQ` only added `+58` net same-state repeat calls), driven by (i) fresh-access dilution over 2 blocks, (ii) asymmetric continuation unable to restore discarded fresh nominees, and (iii) single-site upside challenger monopolization.
3. **P1-2 Adopted — Parameter-Free `Path A` Architecture (`R26_PathA.py`, `1,100/1,100` LOC)**:
   - Astra Pro constructed and numerically verified (`7/7` fixed-action `NoCross` PASS, `400` menus, `1,470` completions, `3,840` support-plane checks with `1.11e-16` anchor error, `6,464` endpoint-bound checks) a clean, **parameter-free** unified equal-budget architecture (`manifest 9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328`):
     - Replaces nested short-KG + `ContQ` with a **single equal-budget completion competition** across ALL fresh/paid nominees + endogenous-depth challenger `k_i^*` derived from the proved $4A_i$-Lipschitz lower envelope $[B_i - 4A_i(1-u)]_+$ (ZERO magic horizon fraction!);
     - Adds exact supporting-plane control variate $R(P', p') = V(P', p') - \lambda^\top (p' - .75) \ge 0$.
   - On fixed ContQ histories, Path A cuts `RZDT2` paid first-actions from `594/763` to **`337/763`** while preserving origin-pair choices (`69` vs `68`), with an explicit transfer risk on `ED` (`435/868` vs `402/868`) requiring an **`ED`-first stop-screen**.
4. **P1-3 & P2-1/P2-2 Adopted — Strict Pre-Run Commit Provenance & Descriptive Separation**:
   - In Round 27, we commit and push `batch_027/01_round27_predeclared_protocols.md` (containing exact frozen manifests, stopping rules, and estimands) in a **SEPARATE pre-run commit** BEFORE running a single Round 27 trajectory!
   - All future reports will report switchable denominators (`a != b`), explicit marginal eligibility definitions, complete raw telemetry, and same-platform baselines.

---

## 2. Falsified Variants Archived to Negative-Result Memory (`#56–#57`)

- **`#56`**: Literal 1-pair continuation `Cont1_Exact` (`[b] + greedy(H-2)`, `Round 26` Part 1 + Astra Pro Linux verification): on `334/334` late origin-nominated `RZDT2` comparisons, `Plan.greedy` allocated **zero** additional pairs and **zero** singles to `b` after the forced pair (`+0.34 pp` eligibility gain; `ED 28.5%` vs `RZDT2 27.7%`, zero discrimination). Formally retired by both Neon and Astra Pro.
- **`#57`**: Asymmetric half-horizon continuation `ContQ_HalfHorizon` (`k = max(1, H//4)` layered on top of 2-block short `Plan.compare`, `Round 26` Part 2): strictly failed `Het-RZDT2` Gate A (`0.958538 < 0.960` on both Windows and Linux, `1/2 FAIL`), retained only as a frozen scientific comparator (`manifest 5bfaf2059928...`) for a separate descriptive transfer/partition profile — NEVER retuned on `seeds 100..104`.

---

## 3. Round 27 Prespecified Two-Protocol Execution Plan (Zero Slurm Lease, Pre-Run Committed First!)

Following Astra Pro's exact recommended order (`SCAP_Round26_AE_Review.md` §§4–6), Round 27 (`batch_027_scap_hetkg_r3_2_pathb_profile_and_patha_unified`) registers TWO strictly separated zero-lease protocols in a **dedicated pre-run commit** BEFORE any execution:

1. **Protocol B — Separate Descriptive Profile of Frozen `ContQ_HalfHorizon` (`exp_pathb_contq_profile/`, `45` Incremental Runs)**:
   - Unchanged `ContQ` manifest `5bfaf2059928f080c339adf9065b694328624fcbe2076ed440e6e3512192e909`; original `batch_026/exp_cont/part2_contq_results.json` untouched (`part2_passed=false`, `part3_executed=false`).
   - Run the 45 incremental dev runs (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800` Full = 20 runs + `NoCross` 15 runs + `NoSplit` 10 runs, `seeds 100..104`) on Windows (with explicit same-platform Windows `c64` comparison + per-row platform/environment/action-hash telemetry) to measure `D_X`, `D_P` (and whether `D_P` stabilizes beyond single-seed `s104`), and the 4 remaining cells. Strictly descriptive (`max Gate A = 5/6`; cannot authorize release/Slurm).
2. **Protocol A — Single Predeclared Untuned Falsification of Parameter-Free `Path A` (`exp_patha_unified/`, `R26_PathA.py`, Manifest `9a64440f4b222d1024f4e733a40c8ee019dbad7d3d1494faf9b2fb1a0a98c328`)**:
   - **Stage A1 (`ED` FIRST -> `RZDT2`, `5` or `10` Runs, Hard Stop-Screen)**:
     1. Run `ED-Staff-24 B=300` (`5` seeds) FIRST. Enforce Astra Pro's strict stop rule: require `U >= 0.17` AND `pos_hv == 5/5` (also logging Gate A's `0.15` bar). **STOP IMMEDIATELY** if `ED` fails!
     2. ONLY if `ED` passes (`U >= 0.17, 5/5`), run `Het-RZDT2 B=300` (`5` seeds): require `HVr >= 0.960` AND `dual >= 4/5`. **STOP IMMEDIATELY** if `RZDT2` fails!
   - **Stage A2 (Complete Matched 55-Run Gate A + Controls, ONLY if Stage A1 Passes `2/2`)**:
     - Run remaining 4 Full cells (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`, `20` runs) + `NoCrossSiteVar` (`MG, NL, SP`, `15` runs) + slope-preserving `NoSplit` (`NL, SP`, `10` runs) + fixed-action `NoCross` invariance + exact `1,100/1,100` LOC & manifest check!
     - Log threshold-crossing decomposition (`1-H_D`, `H_D-H_E`, `H_E-H_S`), full-depth `H//2` fallback rate, exact-count tie rate, and per-seed `D_X` & `D_P` with all LOSO folds.
