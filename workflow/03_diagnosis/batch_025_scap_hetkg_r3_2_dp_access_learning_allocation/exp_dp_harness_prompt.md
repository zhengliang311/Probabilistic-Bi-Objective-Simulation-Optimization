# Neon Surgical Harness Prompt — Round 25: Exact Coverage-DP Access/Learning Valuation (`A_j, I_j`) & Competing DP-Anchored Allocation Designs (`R3.2-DP1..DP4`)

## Context & Mathematical Mandate
Round 24's 695-run zero-lease factorial (`batch_024/05_plan_fidelity_and_integrity_audit.md`) and `6.3 Astra Pro`'s independent audit (`batch_024/attachments/SCAP_R3_2_Review.md` §6–§8) established:
1. Elementary-cell ownership eliminated duplication flips (`4/15 -> 0/15`, convex gap `-3.47e-18`) and lifted Gate A to `4/6` (`CombinedAdaptive = F1+F2+O1_exact+M1`), while `F2_O2` hit `Microgrid 5/5 CVR=0.000`, `Spectral +0.5226 CVR=0.000`, `NoSplit D_P = +0.0033`, and `P4_O2_exact` hit `NoSplit D_P = +0.0110 (min LOSO +0.0018)`.
2. Three heuristic fixes (`Design A`: paid-claim strength interpolation, `Design B`: convex opening-option potential with dead zone below `.75`, `Design C`: 3-way KG menu on `O1_exact`) all failed `ED` (`3/5`) and `RZDT2` (`0.71..0.93`). **NEVER repeat Designs A/B/C, NEVER tune global risk multipliers, NEVER disable objective-channel splitting.**
3. **Unifying Decision-Theoretic Principle (`SCAP_R3_2_Review.md` §8)**: Instead of mismatched heuristics (`discovery` binary union vs local first-order `w` with ad-hoc scope `O1/O2` and scale `1.0/1.5958`), anchor allocation directly in the **exact sharp coverage DP** $V(P) = W^*(P)$:
   - Immediate access value: $A_j = V_j(p_j) - V(P) \ge 0$ (`= 0` for paid $j \in P$),
   - Exact single-site revelation value: $I_j = p_j V_j(1) + (1 - p_j) V_j(0) - V_j(p_j) \ge 0$ (strictly positive even for $p_j < 0.75$, zero dead zone!),
   - Exact overlap-free cellwise revelation decomposition (duplication-invariant!):
     Let $S^* \subseteq P$ be the exact DP-selected optimal paid report. On each 2D elementary grid cell $C$ (area $a_C$), let $v_C^* = \max_{i \in S^*: C \subset R_i} (4 p_i - 3)_+ \in [0, 1]$ be the current covered density ($\sum_C a_C v_C^* = V(P)$ identically!), and let $v_C^{(-i)} = \max_{k \in S^* \setminus \{i\}: C \subset R_k} (4 p_k - 3)_+$ be the backup density without site $i$.
     For EVERY slate site $i$ covering cell $C$ (paid OR unpaid, in $S^*$ OR out of $S^*$, above OR below `0.75`), the exact cellwise expected one-label revelation gain is:
     $$r_{iC} = \max\!\left(0,\; p_i + (1 - p_i) v_C^{(-i)} - v_C^*\right) \ge 0.$$
     Assigning each elementary cell $C$ ONCE to the covering site(s) attaining $\max_{i \in D: C \subset R_i} r_{iC}$ (with deterministic equal tie split within `1e-12`!) yields **duplication-invariant, overlap-free revelation weights**:
     $$\tilde{I}_i^D = \sum_C a_C \, r_{iC} \, \pi^{\mathrm{rev}, D}_{iC}, \qquad \sum_{i \in D} \tilde{I}_i^D \le 1 - V(P), \qquad w_i = \frac{\tilde{I}_i^D}{s_i},$$
     with **ZERO arbitrary scale constant** (exact coverage-utility units matching $V(P)$!), **ZERO dead zone below `0.75`**, **100% duplication invariance**, and **exact Proposition 1 convexity** when frozen in `Plan.__init__`!

## Strict File Whitelist & Hard Constraints
- **ONLY create/edit files inside**:
  `workflow/03_diagnosis/batch_025_scap_hetkg_r3_2_dp_access_learning_allocation/exp_dp_allocation/`
  (specifically `run_exp_dp.py`, `exp_dp_results.json`, `exp_dp_report.md`).
- **ZERO edits** to `s_hetmoo_2026/s_hetmoo_scap/` or ANY other repository directory (`git diff --stat s_hetmoo_2026/` MUST remain empty!). Apply all overrides cleanly in memory inside `run_exp_dp.py`, reusing helpers from `batch_024/exp_b_ownership_ablation/run_exp_b.py` and `SCAP_R3_2_Forks.py`.
- **Dev seeds `100..104` ONLY**. NEVER touch confirmation seeds `300..319`.
- **ZERO cheating**: No problem branching, no tuned `q` caps, no pair quotas, no `0.75` relaxation, no rounding near-misses, keep ALL 3 split channels eligible, preserve `NoCrossSiteVar` invariance and `<= 1,100` projected core LOC.
- Set `OMP_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, and use `ProcessPoolExecutor(max_workers=5)`.

## Exact 3-Part Experimental Protocol

### Part 1 — Fixed-State Exact DP Benchmark & `F2` Second-Single Commitment Audit (Fast, `< 2 min`)
1. **Unit Verification of Overlap-Free Cellwise Revelation $\tilde{I}_i^D$**:
   - Verify on synthetic slates (including ties, exact clones 1x/5x/20x, dominated sites behind `p = 0.99`, sites at `p = 0.748` below `0.75`, empty paid report $V(P) = 0$):
     - $\sum_C a_C v_C^* == V(P)$ within `1e-12`,
     - Duplicating any site 5x splits $\tilde{I}_i$ equally `1/5` and preserves $\sum \tilde{I}_i$ and $w^\top \sqrt{v}$ within `1e-12`,
     - Zero dead zone at `p = 0.748` (`r_{iC} = 0.748 > 0`),
     - Frozen `Plan` preserves `conv_gap >= -1e-10`.
2. **12 Disagreement States Oracle Audit (`SCAP_R3_2_Forks.py` states)**:
   - On the first-disagreement states for `(RZDT2 102 SCOPE, Nonlin 103 SCOPE, Microgrid 102 SCOPE, Microgrid 102 SCALE, ED 102 SCOPE, Nonlin 103 F2)`, compute:
     - Exact $(A_j, I_j)$ via `solve`,
     - Overlap-free cellwise revelation $\tilde{I}_j^V$ and $\tilde{I}_j^P$,
     - **Exact correlated one-block DP-KG** $\mathrm{KG}_1(j, r) = (\mathbb{E}[W^*(P \cup \{j\}, p'(j, r))] - V(P))/r$ (64 common draws) AND **4-call lookahead-bridged DP-KG** $\mathrm{KG}_4(j, r) = (\mathbb{E}[W^*(P \cup \{j\}, p'(j, 4r))] - V(P))/r$ across ALL slate actions `(j, r)` — reporting which action wins the exact correlated DP-KG oracle vs `DP1_RevOwn` vs `O1_exact` vs `O2`!
3. **`F2` Second-Single Commitment Audit**:
   - Replay `CombinedAdaptive` on `Nonlin 103`, `RZDT2 102`, `ED 102`, `Microgrid 102` and log: how many times `F2` flipped a funded pair to `[a_1, b_1]`, AND on how many of those flips was `b_1` ACTUALLY executed at the very next optional step!

### Part 2 — Stage-1 Four-Cell Screen of 4 Competing DP-Anchored Designs (`seeds 100..104`, Full = `80` runs, ~8–10 min)
All 4 candidates retain `Immediate SCAP-C`, `F1` (`p*added_hv` paid slate), `Adaptive Odds (M1)`, exact `0.75` cutoff, and drop redundant `initial` reordering. Screen ALL 4 on the 4 decisive cells where previous designs split (`Microgrid-BESS-24 B=800`, `Het-RZDT2 B=300`, `HD-Nonlin-20 B=500`, `ED-Staff-24 B=300`, `seeds 100..104`, Full):
1. **`DP1_RevOwn_All`**:
   - Overlap-free cellwise revelation weights $w_i = \tilde{I}_i^V / s_i$ over ALL slate sites $V$ (`scale = 1.0`, ZERO arbitrary constant!),
   - Keep exact overlap-free union `discovery` for unpaid sites (OR test exact overlap-free DP access $\tilde{A}_j = \sum_C a_C (q_j^+ - v_C^*)_+ \pi^{\mathrm{acc}}_{jC}$ — run a quick 5-state comparison in Part 1 to verify whether `DP1` uses `discovery` or exact access $\tilde{A}_j$, and document the choice cleanly before Stage-1!),
   - Original clean same-block `Plan.compare` (NO uncommitted `F2`!).
2. **`DP2_RevOwn_Paid`**:
   - Overlap-free cellwise revelation weights $w_i = \tilde{I}_i^P / s_i$ over PAID sites $P$ (`w[~paid] = 0`, ZERO dead zone below `.75`, ZERO arbitrary scale constant!), paired with existing union `discovery` for unpaid sites + original same-block `Plan.compare` (NO `F2`).
3. **`DP3_RevOwn_Paid_F2`**:
   - Same exact `DP2_RevOwn_Paid` revelation weights (`w_i = \tilde{I}_i^P / s_i`, ZERO arbitrary scale constant!) WITH `F2` equal-cost comparison (directly testing whether replacing ad-hoc `O1_exact` first-order derivative with exact overlap-free cellwise revelation `I_i^P / s_i` fixes `Nonlin` and `Microgrid` while keeping `RZDT2 .97+` & `ED 5/5`!).
4. **`DP4_DirectKG_4Class`**:
   - Use `DP1` (or `DP2`) convex `Plan.greedy(H)` to nominate a compact 4-class shortlist of **at most 4 distinct candidate actions** (`best paid singleton`, `best paid pair`, `best unpaid singleton`, `best unpaid pair`, plus the greedy leader if distinct = `<= 5` actions total), and select the **executed action directly by exact per-call correlated DP-KG** $\arg\max_{a \in \mathcal{C}} \mathrm{KG}_{\mathrm{DP}}(a) / r(a)$ using `32` common Gaussian draws (with a deterministic tie-break on integer design tuple `(x, r)`, falling back to the `Plan.greedy` leader ONLY when ALL shortlisted actions have zero 1-block DP-KG `< 1e-12`, bridging the myopic 1-call barrier cleanly with ZERO magic constants!). Run at every 2nd optional step (or every step if `< 90s` on `N=800` — benchmark 1 Microgrid 800 run first to confirm wall time `< 90s`!).

### Part 3 — Complete 6-Cell Gate A + `NoCross` + `NoSplit` Verification on Top 2 Stage-1 Winners
For EVERY candidate passing `>= 3/4` Stage-1 cells (and at minimum the top 2 ranked by Stage-1 passes, then 4-cell mean `U_cov`), complete:
- Remaining 2 Gate A cells (`HD-Spectral-30 B=500` Full, `Homo-Null-20 B=800` Full),
- Matched `NoCrossSiteVar` controls on ALL 3 heterogeneous cells (`Nonlin-500`, `Spectral-500`, `Microgrid-800`, `seeds 100..104`),
- Matched slope-preserving `NoSplit` controls on BOTH Gaussian HD cells (`Nonlin-500`, `Spectral-500`, `seeds 100..104`),
- Exact `NoCrossSiteVar` fixed-action spread invariance check + projected 5-file core physical LOC (`<= 1,100`)!

## Deliverable Format (`exp_dp_report.md` & `exp_dp_results.json`)
Write a concise, razor-sharp English technical report in `exp_dp_report.md` containing:
1. Part 1 unit verification (duplication invariance `< 1e-12`, zero dead zone, convex gap `>= -1e-10`), 12-state DP-KG oracle table, and `F2` second-single commitment rate.
2. Complete Stage-1 4-cell scorecard (`DP1..DP4` vs `CombinedAdaptive` `4/6` & `P4_O2_exact` `3/6`).
3. Complete Part 3 6-cell Gate A + `Full - NoCross` (`min LOSO`) + `Full - NoSplit` (`min LOSO`) + `G`-splits + wall time + projected core LOC for the top 2 candidates, with EVERY per-seed value for the #1 candidate and ZERO rounding of near-misses.
4. Confirm `git diff --stat s_hetmoo_2026/` is completely empty!
