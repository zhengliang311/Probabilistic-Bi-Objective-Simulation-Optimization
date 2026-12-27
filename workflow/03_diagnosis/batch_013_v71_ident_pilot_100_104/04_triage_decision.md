# Round 13 Neon PI Triage Decision — FH-HetKG v7.1 Phase-1 Evaluation & v7.2 Architectural Pivot

- **Batch**: `workflow/03_diagnosis/batch_013_v71_ident_pilot_100_104`
- **Reviewed Version & Commits**: `FH-HetKG v7.1` (`438066a` code, `c6cd8c3` certified 630-run Phase-1 dataset & Tier-W dossier)
- **Web Pro Review**: `03_web_diagnosis.md` + `attachments/FH_HetKG_v7_2_Round13.md` (57 KB) + `attachments/FH_HetKG_R13_Diagnostics.zip` (reused canonical thread `or-hetmoo-code-gpt`, `6.3 Astra Pro` max, 22m7s, `model_downgrade_suspected = false`)
- **Independent Local Verification**:
  - `MathematicalChecks.py`: PASS (`geometric_increment = 0.03509353` vs `single_action_latent_increment = 0.0`; `adaptive_rate = 0.217742` vs `static_rate = 0.180000`; `different_first_bin = [0.990826, 0.932039]`; `_safe_quantile` overflow warning reproduced & exact `-37.96927270`).
  - `RateKernel.py`: PASS on local CPU (`J=24, L=32, N=495`: median **`5.36 ms`**, `3–5` iterations, `max_residual = 1.39e-17`; `J=24, L=64`: `8.59 ms`; `J=48, L=32`: `10.44 ms`, `max_residual = 0.0`).
  - `NullCheck.py`: PASS (exact rational CVR profile `(0, 0, 0, 0, 1/20)` -> exact mean `1/100`, binary64 `0.010000000000000009`).
  - `FirstCheck.py`: PASS (negative LOO next-bin log-score gain on all 3 problems: ED `-0.00216`, MG `-0.00328`, RZ `-0.00184` nats/draw).
- **Blind Confirmation Seeds (`300..319`) Executed**: **0**.

## 1. Scientific Verdict on v7.1 Phase-1 (630 Runs)

- **HOLD Phase-2 (17-cell) expansion.** Keep all hard gates G1–G5 unchanged and keep `seeds 300..319` sealed.
- **Accept Astra Pro's 4 factual corrections to our dossier**:
  1. Official certificate remains 14 MISSED / 4 MET (`Homo-Null-20` CVR is exact `1/100` in rational arithmetic, failing `<= 0.01` only by binary64 complement rounding `0.010000000000000009`; v7.2 will preserve raw counts & exact rational mean in `analyze_v7_2_dev_on_hpc.py`).
  2. `RawTilt` wins 5/9 cells on HV, 6/9 on raw utility, 7/9 on certified utility.
  3. Extractor bug (`top1_retained` vs `exact_top1_in_retained`) acknowledged and fixed.
  4. Historical `v7-SingleH` MG300 `s=103` had `no_el = True` (valid OOS fallback); never over-claim historical zero-fallback.
- **Accept the 5 Structural P1 Diagnoses** (0 new code-cheating/integrity P0s):
  1. **Geometric Information-Value Mismatch**: $(\bar{A}_b - \bar{A}_0) r(\pi_0)$ awards `+0.03509` to posterior-mean movement of an always-retained site whose true decision-theoretic value of information is `0.0`, while ignoring cross-report switching value elsewhere on the frontier; yet removing geometric credit blindly (`LatentPilot`) crushed Microgrid on 5/5 seeds.
  2. **Asymmetric Opportunity Pricing**: Static integer deletion portfolios $F_{-j}(c)$ price one adaptive first job against static competitors and treat unused integer slots as free calls.
  3. **Mixed-Tilt Shadow Mismatch & `5,521 s` Quadrature Blow-Up**: Eliminated permanently by reparameterizing the crossing threshold $b = a / e^{\kappa/2}$ (reducing 4D admission to a **1D scalar integral over $h$**) and replacing the interior refit with **prequential two-expert aggregation** over Gaussian $G$ and Crossing-Tilted $T$ (exact $\log 2$ regret bound, single shared latent model index).
  4. **Approximate Pre-Polish Screening Divergence**: `_fast_proposals` changed 15/108 matched decisions even when `exact_top1_in_retained = 100%`; retire `separate_fast` and adopt **exact pre-polish joint retention** as the common screen.
  5. **Operational Calibration & Runtime Budget**: ED800 loses 83% of utility gap in feasible coverage (and `s=102` shows severe selection-induced overconfidence: `rec_pfeas = 0.77–0.994` vs `viol = 0.056–0.096`), while MG800 loses 54% via excess penalty and lost eligibility on `s=101, 104`. Pooled `B=800` rebuild (`47.5 s`, `83.3 s` on ED) + `candidate_pred` (`26.1 s`) requires cached feature projections, incremental precision updates $\Delta w\,b b^\top$, and vectorized 1D quadrature to reach `< 60–75 s`.

## 2. Adopted v7.2 Research Direction (Two Competing Routes + Matched 2×2 Factorial)

1. **Shared v7.2 Foundation (`s_hetmoo_2026/s_hetmoo_v7_2/`)**:
   - **1D Chance-Crossing Tail Model** ($b = a / e^{\kappa/2}$, exact Jacobian prior $s\,p_{\text{old}}(sb, \kappa)$, 1D adaptive scalar admission integral over $h$ with outward-rounded interval fallback).
   - **Prequential Two-Expert Aggregation** ($w_{m, t+1} \propto w_{m, t} p_{m, t}(I_t)$ on observed exceedance bit $I_t$ using integrated predictable Bernoulli forecast; coherent shared latent model index across $\pi$, pair failure probabilities, and count atoms).
   - **Exact Pre-Polish Joint Retention** (full-model score before 4 polish origins; joint paid+opening ranking; retire `separate_fast`, `TwoSite`, `DoubleH`, `RawTilt`).
   - **Cached Incremental GP Algebra** (fixed-feature matrix caching, incremental rank-1 precision updates with PSD guard, vectorized 1D quadrature, `_safe_quantile` log-bracket overflow guard, per-row martingale mask & exact flat-opening / Commit tie handling closing the 2 deferred Round-12 P1s, self-contained `test_fh_hetkg_v7_2.py` passing under `pytest -W error`).
2. **Recommended Flagship — `Route R` (`FH-HetKG-R`)**:
   - **Report-Switching Knowledge Gradient**: Freeze $L=32$ coupled posterior scenarios (shared latent model index + deterministic stratified factor draws across current report $C$, alternative report $D$, deletion $C\setminus\{j\}$, and insertions $C\cup\{j\}, D\cup\{j\}, \{j\}$; openings become reportable ONLY after purchase $t \ge 1$). Precompute exact physical utility $u_{\ell S} = U_\beta(S; \ell)$. Exact martingale / zero-illusion property when optimal report is unchanged.
   - **Symmetric Adaptive Opportunity Pricing ($\rho^*$)**: Fractional Snell / Dinkelbach stopping $\rho^* = \max_{j, 1 \le T \le h} (\mathbb{E}[V_j(N_T)] - V_j(0)) / \mathbb{E}[T]$, solving $Z(\rho) = 0$ in 3–5 iterations (`~5–10 ms`), with exact error certificate $|\rho - \rho^*| \le |Z(\rho)|$ and LP upper-bound verifier.
   - **Residual-Coupled Challenger (`FH-HetKG-R-Joint`)** + **Zero-Correlation Control (`FH-HetKG-R-Joint0`)**: 4-symbol $(I, M)$ Gaussian copula with prequentially fitted $\rho_c$ vs fixed $\rho_c = 0$.
3. **Competing Hypothesis — `Route S` (`FH-HetKG-S`)**:
   - Shared v7.2 crossing+aggregation law + exact pre-polish joint screen + `SingleH` integer deletion portfolio + **single** objective-2 first-draw sign ($B_\pm(u, t)$ with exact correlation $\rho_t = v/(s_t\sqrt{v+\nu})$).
4. **Matched v7.2 Mechanism Identification Panel (`330` runs = 6 cells `ED/MG/RZ × {300, 800}` × 11 arms × 5 dev seeds `100..104`)**:
   - Exact 2×2 factorial (`FH-HetKG-Control`, `FH-HetKG-PriceOnly`, `FH-HetKG-RewardOnly`, `FH-HetKG-R`) + `FH-HetKG-S` + `FH-HetKG-R-Joint` + `FH-HetKG-R-Joint0` + matched `FH-HetKG-R-Commit`, `FH-HetKG-R-OneDraw`, `FH-HetKG-R-Gauss`, `FH-HetKG-R-Hom`.
   - Followed immediately by running surviving candidate(s) on the remaining 3 synthetic cells (`HD-Skewed-20`, `HD-Spectral-30`, `Homo-Null-20` `B=500`) BEFORE any 17-cell expansion.
   - **Strict Research Program Stop Rule**:
     - If `Route S` closes operational + RZDT2 deficits -> select simpler `Route S`.
     - If report payoff or adaptive price drives the win -> promote `Route R`.
     - If `OneDraw` matches/beats adaptive stopping -> drop recourse as headline claim.
     - If neither route closes both operational deficits while protecting RZDT2 -> pause architecture expansion and escalate to user (`direction_refuted` / stop-loss framing).

## 3. Immediate Execution Plan (Round 14 — `batch_014_fh_hetkg_v72_build`)

1. Update `workflow/ROADMAP.md` to **v7.2** (18 protected dirs, falsified #25–#29, Route R & Route S specs).
2. Commit & push Round-13 triage + ROADMAP v7.2.
3. Record Round 13 (`loop_controller.py record-round`, `tier2=needs_revision`, `roadmap_updated=true`, `new_direction_proposed=true`) and advance to Round 14 (`batch_014_fh_hetkg_v72_build`).
4. Write strict **Neon Surgical Harness Prompt** and dispatch `s_hetmoo_v7_2/` + `cluster/fh_hetkg_v7_2_dev_20261227/` build + self-contained pytest (`-W error`) + local speed & accuracy benchmarks to **Codex `gpt-6.3-astra @ ultra` (`workspace-write`)**.
