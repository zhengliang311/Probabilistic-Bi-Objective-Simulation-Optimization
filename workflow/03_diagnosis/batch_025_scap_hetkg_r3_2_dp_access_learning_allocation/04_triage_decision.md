# Round 25 Neon Triage Decision: Exact Coverage-DP Allocation (`DP4c_K2_64Anti`) & Linux `6.3 Astra Pro` Independent Audit

- **Date**: 2026-12-30
- **Loop / Round**: Code Hub (`loop_e1f64c734c`), Round 25 (`batch_025_scap_hetkg_r3_2_dp_access_learning_allocation`)
- **Pinned Solver `HEAD`**: `042b1ef` (`s_hetmoo_2026/s_hetmoo_scap/` SHA-256 `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`, **0 bytes diff** across `s_hetmoo_2026/` and all 24 protected directories)
- **Evaluated Evidence**:
  - Local Round 25 diagnostics (`fd00c45`, 530 unique scored zero-lease trajectories, 180,831 plans, 13,496 `NoCross` pair checks, `0` Slurm runs): `exp_dp_allocation/exp_dp_report.md`, `exp_dp_r2_refinement/dp4c_64anti_results.json`, `dp4j_splitnom_results.json`.
  - Independent Linux `6.3 Astra Pro` (max) audit (`attachments/SCAP_Round25_Review.md`, `attachments/SCAP_R25_Proof_Obligations.md`, `attachments/SCAP_Round25_Evidence_extracted/`, **155 fresh Linux trajectories** on CPython 3.12.16 / NumPy 2.3.5 / SciPy 1.17.0 / OpenBLAS 0.3.30 `OMP_NUM_THREADS=1`, 8 controlled diagnostic variants, 98,816 exact action–draw `inside()` verifications, 672 exhaustive strict-antichain enumerations).
- **Verdict**: **`HOLD LINUX SLURM GATE A`** · **`CONTINUE TO ROUND 26 (ZERO-LEASE EQUAL-BUDGET COMMON-CONTINUATION FALSIFICATION)`** · **`TIER-2 VERDICT: conditional_go`**

---

## 1. Independent Verification & Key Findings Adopted

1. **Exact Coverage-DP Value Engine (`inside()`) & Scale-Free `revelation()` Verified**:
   - Vectorized value-only exact strict-antichain DP `inside(f, draws)` passed **0.0 absolute discrepancy** across all **98,816** action–draw evaluations on the 12 fork signatures (and `<= 2.78e-16` against exhaustive strict-antichain enumeration over 672 draws / 28 degenerate geometries).
   - Scale-free elementary-cell `revelation()` cut 12-state sampled $\mathrm{KG}_1$ oracle regret by $2.44\times$ (`0.005769 -> 0.002364`, vs `0.016242` for `access`), maintained `<= 2.78e-16` cell-backup agreement across 810 cases, and maintained supporting-plane convexity (`min conv_gap = -3.47e-18` across all 530 committed runs).
   - **Prose / Theory Precision Adopted (`SCAP_R25_Proof_Obligations.md`)**: Document `revelation()` strictly as a frozen-witness local proxy bounded by $|\cup_i R_i| - V(S,p)$ (NOT a universal upper bound on expected decision loss; retain the two counterexamples and Hoeffding antithetic comparison bound). Require integer-design deduplication prior to winner contests and an empty-paid-set guard for standalone helper calls.

2. **Linux Cross-Platform Replication Locks `DP4c_K2_64Anti` (`c64`, `1,099` LOC) as Single Reference Architecture**:
   - On Linux (`155` fresh runs), BOTH `DP4c_Union_K2` (`c32`, `1,099` LOC) and `DP4c_K2_64Anti` (`c64`, `1,099` LOC) replicated **5/6 Gate A** — `c32` still failed `HD-Nonlin-20` (`Arch 0.979109 < 0.980`, plus committed `NoSplit` `min LOSO = -0.000220`), while `c64` passed **`Microgrid-800` (`U=+0.010940, 5/5 pos, CVR=0.00000`)**, **`ED-300` (`U=+0.172490, 5/5 pos, CVR=0.00000`)**, **`Homo-Null-800` (`U=+0.528686, 5/5, CVR=0.00000, 0 splits`)**, **`HD-Nonlin-20` (`Arch=0.986307 > 0.985 stretch, CVR=0.06742`)**, and **`HD-Spectral-30` (`Arch=0.967680, U=+0.518248, CVR=0.00564`)**, with **8 HD G-splits**, **`Full - NoCross = +0.028406 (min LOSO = +0.023710, 2,318/2,318 zero off-site drift)`**, and **`Full - NoSplit = +0.002630 (min LOSO = +0.000218)`** — failing ONLY **`Het-RZDT2 B=300`** (`rep 0.852076, 4/5 dual, Arch 0.98282`).
   - `DP4j_SplitNom_64Anti` (`1,102` LOC > `1,100` cap) is rejected for violating the complexity cap, failing `Het-RZDT2` (`0.849735`), and showing `Spectral` `min LOSO D_P = -0.000275`.
   - **Partition Fragility Recorded Honestly**: On Linux `c64`, seed 104 contributes `93.36%` of pooled `D_P = +0.002630` and each HD cell individually has a negative worst deletion fold (`NL min LOSO = -0.001175`, `SP min LOSO = -0.000488`). Pooled `D_P` passes the Gate A criterion, but we will NOT claim broad per-problem partition stability until verified across the broader Gate B/C panels.

3. **True Root Cause of `Het-RZDT2` Failure (Corrects Prior Misconception!)**:
   - **Corrected Physics**: In `synthetic_suite.py` (`L86–L94`), $\sigma_G(u) = 0.015 \exp(2(1-u_1) + 0.5 u_3)$, so the **left island is $e^4 = 54.60\times$ noisier** than the right island (NOT quieter!).
   - **Single-Seed Fix Is Insufficient**: Even replacing `s104` with `1.000` only lifts Linux `c64` mean to `0.934622 < 0.960` (`s100 = 0.859`, `s102 = 0.896`, `s104 = 0.587`).
   - **Two Exact Algorithmic Filters Isolated Across 341 Late Slates**:
     1. **Nomination Filter**: On `s100`, `s102`, and `s104`, the exact same efficient all-zero paid left design (`site 18 / 18 / 23`) appeared on **`341 / 341` late slates** and entered **`0 / 341` direct KG menus** (a perfect-information intervention at that single design lifts the 5-seed mean from `0.852076` to `0.972444`). Probability-weighted nomination (`p_i B_i` / `revelation`) ranked it #1 on `0 / 339` pair-eligible late states, whereas unweighted upside $B_i = V(P, p^{i=1}) - V(P, p)$ ranked it #1 on **`334 / 339`** late states!
     2. **Horizon-Depth Filter**: Even when forced into the menu, short 2-block `KG_2` beat the live menu on only `22 / 339` late states (`0 / 106` on `s104`), whereas horizon-endpoint pricing at $k = \lfloor H/2 \rfloor$ beat it on **`65 / 339`** states (`19 / 106` on `s104`).
   - **Diagnostic Proof (`Upside Endpoint 64`, `1,100` LOC)**: Adding the unweighted-upside paid challenger $b = \arg\max_{i \in P \setminus S} [V(P, p^{i=1}) - V(P, p)]$ priced at $k = \lfloor H/2 \rfloor$ immediately repaired **`Het-RZDT2` (`0.973784, 5/5 dual, s104 = 0.98928`)** and passed **`HD-Nonlin-20` (`Arch 0.986813, U = +0.609966, CVR = 0.03571, 3 G-splits`)**, **but failed `ED-Staff-24`** (`U = 0.142874, 4/5 pos`, `s102` empty: 165 repeat calls vs 151 and 81 unique sites vs 90) because open-loop $k = \lfloor H/2 \rfloor$ valuation omits the **opportunity cost** of foregone fresh openings over the remaining horizon $H$.

---

## 2. Falsified Variants Archived to Negative-Result Memory (`#50–#55`)

- **`#50`**: Uncommitted `F2` 2-single prefix (`1/23 = 4.35%` follow-through; hurts `Nonlin s103`).
- **`#51`**: `DP1_access` replacing union discovery (`6.9x` higher 12-state regret `0.016242`, `0/4` Stage-1) and `DP4f/g/h` S-curve `max(KG_1, KG_2)` hull (horizon asymmetry hurts `RZDT2`).
- **`#52`**: `kg_compare_interval = 2` (`RZDT2 0.885919, 4/5 dual`; odd-step greedy leader remains myopic).
- **`#53`**: Separate discovery/comparison RNG streams alone (`RZDT2 0.858851, 4/5 dual`; good for clean statistical attribution, no anti-starvation mechanism).
- **`#54`**: Funded multiplicity $k_h = \max(1, \#_\pi(h))$ (`RZDT2 0.803495, 3/5 dual`) and Leader horizon bridge (`RZDT2 0.933526`).
- **`#55`**: Unconstrained open-loop `Upside Endpoint 64` ($k = \lfloor H/2 \rfloor$ without equal-budget opportunity-cost continuation: passes `RZDT2 0.973784 5/5` and `Nonlin 0.986813`, but over-allocates repeats on `ED` `0.142874 4/5`).

---

## 3. Round 26 Prespecified Action Plan (Zero Slurm Lease Until 6/6 Pass + Independent Audit)

Execute the exact prespecified falsification protocol from `SCAP_Round25_Review.md` §6 under `workflow/03_diagnosis/batch_026_scap_hetkg_r3_2_equal_budget_continuation/` (keeping `s_hetmoo_2026/` untouched at `042b1ef` during screening):

1. **Part 1 — Fixed-History Equal-Budget Common-Continuation Diagnostic (ZERO New Trajectories)**:
   - Freeze the 10 `c64` histories (`ED-Staff-24 B=300` & `Het-RZDT2 B=300`, `seeds 100..104`).
   - At every optional decision step (`H >= 2`, nonempty unselected paid challenger $b = \arg\max_{i \in P \setminus S} [V(P, p^{i=1}) - V(P, p)]$), let $a$ be the ordinary `c64` short-price leader and build equal-budget deterministic completions of total remaining cost $H$ using the SAME `Plan.greedy` rule + **separate comparison RNG stream** + canonical `root(K_plan - post)` + vectorized `inside()`:
     - **Base Continuation (`Cont-1`, exact §6)**: $n_a = e_a + \pi_a(H - r_a)$ vs $n_b = e_b + \pi_b(H - 2)$.
     - **Observational Sensitivity (`Cont-H`, full-horizon challenger vs full-horizon greedy leader)**: $n_a = e_a + \pi_a(H - r_a)$ vs $n_b^{\mathrm{full}} = [b]^{\lfloor H/2 \rfloor} + \pi_b(H \bmod 2)$ (exact equal budget $H$, directly exposing the fresh-opening opportunity cost $|O(n_a)| - |O(n_b^{\mathrm{full}})|$ that `upside64` hid!).
     - **Observational Sensitivity (`Cont-2`, 2-pair seed)**: $n_a = e_a + \pi_a(H - r_a)$ vs $n_b^{(2)} = [b]^{\min(2, \lfloor H/2 \rfloor)} + \pi_b(H - 2k)$ (checking whether 1-pair seeding is absorbed/ignored by greedy).
   - Measure: (i) exact degeneracy rate (`n_b == n_a`, asserting `max |\widehat{\Delta}_{b,a}| == 0.0`), (ii) fresh-opening opportunity cost $|O(n_a)| - |O(n_b)|$, (iii) challenger win rate on `ED` vs `RZDT2`, (iv) diagnostic site (`18/18/23`) nomination & win counts, (v) runtime overhead, and (vi) projected 5-file core physical LOC (`<= 1,100`).
2. **Part 2 — Predeclared Single-Candidate Stop-Screen (`ED-Staff-24 B=300` + `Het-RZDT2 B=300`, `10` Runs)**:
   - Based strictly on Part 1 diagnostics, predeclare **ONE** clean equal-budget continuation design (`<= 1,100` core LOC, zero problem-specific branches/caps, separate comparison stream, exact `n_a == n_b` zero-gap invariant) and run the 10-run `ED + RZDT2` stop-screen. Stop immediately if either cell fails.
3. **Part 3 — Full 6-Cell Gate A + Matched Controls + Invariance (Only If Part 2 Passes 2/2)**:
   - Complete the remaining 4 Gate A cells (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`) + `NoCrossSiteVar` (`MG, NL, SP`) + slope-preserving `NoSplit` (`NL, SP`) + fixed-action `NoCross` invariance + exact 5-file core LOC check (`<= 1,100`).
4. **Release / Escalation Gate**:
   - **If `6/6` + `D_X > 0 (min LOSO > 0)` + `D_P > 0 (min LOSO > 0)` + `>= 1` HD G-split + `0` Null splits + `<= 1,100` LOC**: Apply to `s_hetmoo_2026/s_hetmoo_scap/`, update `test_scap_hetkg.py` & `THEORY_PROOFS_THEOREMS_1_TO_4.md` (closing all `SCAP_R25_Proof_Obligations.md` items), verify `pytest -W error` + `Lean 4.37.1`, pass independent `read-only` Codex audit (`P0 = 0`), and launch certified Linux Slurm-lease Gate A (`50 + 10` runs via `scheduleurm` on `slurm_node001..006`).
   - **Otherwise**: Send the Round 26 diagnostic dossier to `or-hetmoo-code-gpt` (`6.3 Astra Pro` max) to determine next methodological step or formal scope/stop-loss ruling.
