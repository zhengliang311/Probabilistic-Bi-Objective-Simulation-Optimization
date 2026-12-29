# Neon Surgical Harness Prompt — Round 24 Experiment A: Leave-One-Site-Out Tail Transport & Site-Balanced Odds Audit

## Objective
Execute the exact zero-lease **Tail Transport Leave-One-Site-Out (LOSO) Audit** prescribed by `workflow/03_diagnosis/batch_023_scap_hetkg_r3_gate_a_slurm_falsification/attachments/SCAP_R3_1_Review.md` §4 on all 5 development seeds (`100..104`) of `Microgrid-BESS-24` (`N=800`) and `ED-Staff-24` (`N=300`), and evaluate principled, zero-cheating, `NoCrossSiteVar`-clean tail calibration alternatives first on **out-of-site future paid-bit predictive log-loss** and only post-closure on OOS `U_cov / HV / CVR`.

## Strict File Whitelist & Hard Constraints
- **ONLY create/edit files inside**:
  `workflow/03_diagnosis/batch_024_scap_hetkg_r3_2_tail_transport_and_ownership_diagnostics/exp_a_tail_transport/`
  (specifically `run_exp_a.py`, `exp_a_results.json`, `exp_a_report.md`).
- **ZERO edits** to `s_hetmoo_2026/s_hetmoo_scap/` or ANY other repository directory (all 24 protected directories + `s_hetmoo_scap/` must remain `git diff = 0`!). Implement any R3.1 / candidate Event monkey-patches strictly in-memory inside `run_exp_a.py`.
- **Dev seeds `100..104` ONLY**. NEVER touch confirmation seeds `300..319`.
- **ZERO cheating**: NEVER branch on problem name, NEVER use OOS labels inside any online rule, NEVER hardcode tuned `q` caps or relax the `0.75` decision threshold.
- Set `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1` (you may parallelize across the 5 seeds with `ProcessPoolExecutor(max_workers=5)` to stay fast).
- Verify against `workflow/03_diagnosis/batch_023_scap_hetkg_r3_gate_a_slurm_falsification/gate_a_r3_imm_summary.json` that your base R3 Immediate replays match published `u_cov`, `hv_disp`, and `cvr` within `1e-8` on all 5 `Microgrid-BESS-24 B=800` seeds and all 5 `ED-Staff-24 B=300` seeds.

## Exact Diagnostics Required

### Part 1 — Forensic LOSO Tail Transport Audit on Frozen Closed Trajectories (`Microgrid-BESS-24 B=800` `s100..104`, both R3-Immediate and R3.1-Adaptive)
1. Replay all 5 `Microgrid-BESS-24 B=800` trajectories (`s100..104`, `SCAP-C` Full) under:
   - Exact pinned R3 Immediate (`042b1ef`), AND
   - Exact R3.1 Adaptive (`SCAP_R3_1.patch`, applied strictly in-memory inside `run_exp_a.py`).
   Also replay `ED-Staff-24 B=300` `s100..104` under both.
2. For each closed trajectory, extract the exact chronological sequence of paid-before-block events `(t, site_id, cost, g_forecast, exceed_bit, mu, d)` and compute:
   - **Adaptive Odds Leave-One-Site-Out (LOSO)** on the eligible stream $I_s = D_s \mathbf{1}\{g_s \le \alpha\}$:
     $$\kappa = \max\!\left(1, \frac{1+\sum I_s Y_s}{1+\sum I_s g_s}\right), \qquad \kappa_{-j} = \max\!\left(1, \frac{1+\sum_{s: x_s \ne j} I_s Y_s}{1+\sum_{s: x_s \ne j} I_s g_s}\right),$$
     and $\Delta q_j = q(\kappa) - q(\kappa_{-j})$ where $q(\kappa) = -\Phi^{-1}(\alpha/(1+(\kappa-1)(1-\alpha)))$.
   - Report for EVERY seed `100..104`:
     - Total eligible calls, total unique eligible sites, total eligible exceedances $\sum I_s Y_s$, total expected $\sum I_s g_s$, global $\kappa$, global $q$, and $\max_j \Delta q_j$.
     - Top 5 most influential sites per seed (`site_id`, total visits `n_j`, eligible calls `m_j`, eligible exceedances `e_j`, mean `g`, `Delta q_j`, and post-closure OOS true violation probability `viol_oos_j` & feasibility).
   - **Per-site autopsy of WHO was lost vs WHO was wrongly admitted (post-closure OOS)**:
     - On `s100` & `s103` (empty reports under R3 & R3.1 Adaptive): list the top 10 truly OOS-feasible paid sites (`viol_oos <= 0.05`) sorted by `p_G`, showing `(site_id, n_i, E_i, p_G, p_q_R3, p_q_R31, f1, f2, viol_oos)`.
     - On `s101`, `s102`, `s104`: list ALL sites admitted under `q = z` (Gaussian only), `q = 2.0`, and `R3.1 Adaptive`, showing `(site_id, n_i, E_i, p_G, p_q, viol_oos, feasible_oos)` — specifically explaining WHY `s101` admitted an infeasible site at `q = 2.0/2.2` while `s100/s103` emptied!

### Part 2 — Out-of-Site Predictive Log-Loss & Post-Closure OOS Comparison of Principled Tail-Calibration Candidates
Evaluate the following **strictly predictable, zero-problem-branching, `NoCrossSiteVar`-clean** stress formulations on the SAME frozen closed trajectories (computing BOTH **(i) strict out-of-site predictive paid-bit log-loss** — scoring site $j$'s eligible paid bits using ONLY statistics fitted on sites $x_s \ne j$, AND **(ii) sequential prequential paid-bit log-loss** on sites appearing for the first time as paid vs revisit calls, AND **(iii) post-closure 5-seed OOS terminal `U_cov / HV / CVR / n_rep`**):
1. **`M0_R3_Orig`**: Current R3 singleton order-statistic stress.
2. **`M1_R31_CallOdds`**: R3.1 Adaptive call-weighted odds ($w_s = 1$ per eligible paid call, $I_s = D_s \mathbf{1}\{g_s \le \alpha\}$).
3. **`M2a_SiteFirst`**: Strictly 1 eligible paid block/call per unique site contributes to `(events, expected)` and stress-expert log-loss ($w_s = \mathbf{1}\{k_j(s) = 0\}$ where $k_j(s)$ counts prior eligible paid calls at site $j$). Single-site influence strictly bounded by `1`!
4. **`M2b_SiteGeom`**: Strictly predictable geometric revisit decay per site: $w_s = 2^{-k_j(s)}$ on both `(events, expected)` and weighted log-loss (total influence of ANY single site strictly `< 2` even after 500 revisits, while preserving exact weighted exponential-weights regret `<= log 2`!).
5. **`M2c_SiteHarmonic`**: Strictly predictable harmonic revisit weight $w_s = 1 / (1 + k_j(s))$.
6. **`M3_SiteEmpiricalBayes` (Local-vs-Global Odds Shrinkage)**: Compute global site-balanced odds $\kappa_{\mathrm{glob}}$ (using `M2b` or `M2a`), AND for any paid site $i$ with its own observed exceedances $E_i$ and count $n_i$ (or eligible prior paid calls), shrink site $i$'s local odds toward $\kappa_{\mathrm{glob}}$ via conjugate prior strength $m_0$ (test $m_0 \in \{2, 4, 8\}$):
   $$\kappa_i = \max\!\left(1, \frac{m_0 \kappa_{\mathrm{glob}} \bar g_i + E_i}{m_0 \bar g_i + \sum_{s: x_s = i} g_s}\right) \quad \text{or} \quad \kappa_i = \max\!\left(1, \frac{1 + m_0 \alpha \kappa_{\mathrm{glob}} + E_i}{1 + m_0 \alpha + n_i \alpha}\right),$$
   (test clean predictable variants that NEVER relax below `1` i.e. strictly one-sided $\kappa_i \ge 1$, require zero discretionary pair spreads so `NoCrossSiteVar` stays 100% intact, and distinguish a site with `0/10` exceedances from a site with `3/10` exceedances!).
   Also check: what if `Event` uses site-balanced global stress + **direct site-level Beta-Binomial / Clopper-Pearson exact feasibility posterior** ONLY as a one-sided refinement or does `M2` / `M3` alone cleanly separate `s100/s103` from `s101/s104`?

### Part 3 — Closed-Loop 5-Seed Dev Check of Top 2 Candidates
Take the top 2 principled candidates from Part 2 (ranked strictly by **out-of-site predictive paid-bit log-loss** + clean mathematical simplicity, `<= 20` lines in `Event`, zero problem-specific rules) and run a **closed-loop** 5-seed (`100..104`) replay on:
- `Microgrid-BESS-24 B=800` (`Full` and `NoCross`),
- `ED-Staff-24 B=300` (`Full`),
- `Homo-Null-20 B=800` (`Full` — verify zero degradation on Gaussian null!).
Verify `NoCrossSiteVar` clean-stream invariance explicitly on any proposed `Event` rule!

## Deliverable Format (`exp_a_report.md` & `exp_a_results.json`)
Write a concise, razor-sharp English technical report in `exp_a_report.md` containing:
1. Exact reproduction verification table vs `gate_a_r3_imm_summary.json` (max abs error `< 1e-8`).
2. Complete 5-seed LOSO table ($\kappa, q, \max_j \Delta q_j$, top contributing sites, OOS true violation rates) for R3 and R3.1 Adaptive on `Microgrid-BESS-24 B=800`.
3. Per-site autopsy explaining the exact mechanism behind BOTH `s100/s103` empty reports AND `s101/s104` infeasible admissions.
4. Part 2 comparison table (Out-of-Site Paid-Bit Log-Loss, Prequential Paid-Bit Log-Loss, Frozen-Archive 5-seed `pos_hv`, `mean U_cov`, `mean CVR`, per-seed breakdown).
5. Part 3 closed-loop 5-seed results (`Microgrid-800 Full/NoCross`, `ED-300 Full`, `Homo-Null-800 Full`) + `NoCrossSiteVar` invariance test result + exact LOC count of the winning `Event` logic.

Reply in English with a concise summary of exact numerical results and verify `git diff --stat s_hetmoo_2026/` is completely empty!
