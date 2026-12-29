# Round 24 Neon Triage Decision: 680-Run Factorial Review & Decision-Theoretic Pivot for R3.2

- **Date**: 2026-12-30
- **Reviewed Commit**: `c41900a` (pinned solver `042b1ef` untouched, 0 bytes diff on `s_hetmoo_2026/`, 625 unique B/C records + 70 nominal Exp A main runs = 695 nominal runs before reuse).
- **Web Review Source**: `or-hetmoo-code-gpt` (`6.3 Astra Pro` max, `20m19s`, `model_downgrade_suspected=false`), attachments verified in `attachments/SCAP_R3_2_Review.md`, `SCAP_R3_2_Contrasts.csv`, and `SCAP_R3_2_Evidence_extracted/`.

## 1. Final Triage Ruling

**`CONDITIONAL_GO` → HOLD Slurm Gate A, Gate B, and Stage-2B; Preserve `CombinedAdaptive` (`4/6`) as Empirical Reference and `P4_O2_exact` (`D_P = +0.0110`) as Partition-Premium Comparator; Pivot Round 25 Zero-Lease Design to Exact Coverage-DP Access & Learning Valuation (`A_j, I_j` + Exact Correlated One-Block DP-KG).**

### Accepted Findings & Revisions
1. **Scope vs. Scale Separation Verified**:
   - Holding `F1 + F2 + Adaptive (M1)` fixed: changing ownership scope alone (`O1_exact -> O2_exact`) worsened Microgrid CVR (`0.300 -> 0.400`), RZDT2 (`0.9727 -> 0.9495`), and ED (`+0.1977 -> +0.1484`).
   - Microgrid's `5/5, CVR = 0.000` recovery under `F2_O2` came from reducing the risk scale (`1.5958 -> 1.0`, cutting information credit by `37.33%`), which simultaneously dropped RZDT2 (`0.8652`) and ED (`+0.0709, 3/5`).
2. **Retain Objective-Channel Splitting (`[f1, f2, G]` All Eligible)**:
   - Controlled 4-way Linux channel intervention on `P4_O2_exact Nonlin s102` proved enabling objective-channel splitting alone gained **`+0.01252` (`CVR 0.074 -> 0.000`)**, while `CombinedAdaptive`'s `-0.0580` loss came from reporting geometry changes after an earlier divergence (83 vs 123 calls), NOT from objective splitting being intrinsically harmful. Keep all 3 channels eligible.
3. **Nonlin `s103` & `F2` Omitted-Challenger Defect Confirmed**:
   - Across `{O1_exact, O2, O2_exact}`, `94.45%` of `F2`'s mean Nonlin archive drop (`-0.00415`) came from `s103`. On `Nonlin s103` at call 179, `F2`'s `[a_1, b_1]` (`0.000460`) omitted the higher-scoring opposite-payment pair (`0.000732`) and only executed the uncommitted first singleton.
4. **Three Falsified Heuristic Remedies Archived (Negative Results #47–#49)**:
   - **#47 (`Design A` — Paid-claim strength interpolation `b*pi^P + (1-b)*pi^V`)**: Failed ED (`+0.0936, 3/5`), RZDT2 (`.9312`), Nonlin (`.9703`), Microgrid (`.295`).
   - **#48 (`Design B` — Convex opening-option potential `Psi(a,b) = b + 0.5*(a-b)^2`)**: Cleared Nonlin (`.9824`) but created a dead zone whenever all covering sites had `p < 0.75`, collapsing Microgrid (`0/5`) and RZDT2 (`.7092, 2/5`).
   - **#49 (`Design C` — 3-way KG menu `[j_2, k_2, (a_1,b_1)]` on `O1_exact`)**: Failed RZDT2 (`.8180`) and ED (`+0.1332, 3/5`).
   - **Stop tuning ownership interpolations and global risk multipliers.**
5. **Run Accounting & Audit Precision**:
   - Reconciled ledger count: 625 unique B/C JSON records (375 Full, 210 NoCross, 40 NoSplit) + 70 nominal main optimizer runs in Exp A = 695 nominal main runs prior to inter-experiment reuse. Preserve literal unrounded Gate A thresholds and exact `0.75` decision cutoff.

## 2. Round 25 Zero-Lease Research Plan (Decision-Theoretic DP-KG Allocation + Drift Root-Cause)

Before any next Slurm lease (zero edits to `s_hetmoo_scap/` until a candidate clears ALL 6 Gate A cells + `Full - NoCross > 0` + `Full - NoSplit > 0` locally):

1. **Part 1 — Cross-Platform Numerical Drift Root-Cause (`SCAP_R3_2_Drift.py`)**:
   - Run `SCAP_R3_2_Drift.py run 5 104 Full` locally on Windows and diff against `measurements/drift/default.json` to pinpoint the exact first step and operation causing the Windows `0.2686` vs Linux `0.2876` divergence on `ED s104`!
2. **Part 2 — Exact DP Access & Learning Valuation (`A_j, I_j`) vs Correlated One-Block Exact DP-KG Oracle (`SCAP_R3_2_Review.md` §8)**:
   - On the 12 disagreement states + key failure states (`Nonlin s103`, `Microgrid s102`, `ED s102`, `RZDT2 s102`), compute:
     - Exact DP access value $A_j = V_j(p_j) - V(P)$ and exact single-site revelation value $I_j = p_j V_j(1) + (1 - p_j) V_j(0) - V_j(p_j)$,
     - **Exact correlated one-block DP-KG** $\mathrm{KG}_{\mathrm{DP}}([j_r])/r = (\mathbb{E}[W^*(P \cup \{j\}, p'(j_r))] - V(P))/r$ for ALL candidate actions `(j, r)` using common draws (measuring exact correlation with `A_j, I_j`, `O1_exact`, `O2`, and checking how often `F2`'s second single is actually purchased after replanning!).
3. **Part 3 — Competing Principled DP-Anchored Allocation Formulations (`<= 1,100` Core LOC, Zero Cheating)**:
   - **Candidate R3.2-DP1 — Direct Correlated One-Block DP-KG Selection Over Overlap-Free Top-$K$ Shortlist (Zero Heuristic Scale Constant!)**:
     - Instead of heuristic `Plan.greedy` deciding between openings/repeats and pairs/singletons using ad-hoc `w` scale `1.0` vs `1.596` (and only calling exact DP-KG once every 4 steps on 2 actions!), use an ultra-fast overlap-free shortlist (`top K = 6–8` distinct actions: best paid singleton, best paid pair, best unpaid singleton, best unpaid pair by `A_j + I_j` and/or convex surrogate `O1`/`O2`) and select the **executed action directly by exact per-call correlated DP-KG** $\arg\max_{a \in \mathcal{C}} \mathrm{KG}_{\mathrm{DP}}(a) / r(a)$ under common Gaussian draws — completely unifying access value $A_j$, correlated mean learning $M_{ij}$, correlated log-variance learning $L_{ij}$, overlap/strict-antichain geometry, and single-vs-pair cost normalization (`r = 1` vs `r = 2`) with **ZERO scale constant and ZERO dead zone below `.75`**!
     - *(Also test fast incremental/vectorized 2D DP or reduced `S = 16..32` common quasi-Monte-Carlo / stratified normal draws so total 800-call runtime stays `< 90s`!)*
   - **Candidate R3.2-DP2 — Exact DP-Anchored Convex Surrogate (Overlap-Free Cellwise Revelation Weighting + Exact DP Access `A_j` + Consistent Equal-Cost Exchange)**:
     - Derive a clean overlap-free cellwise upper bound on $I_j$ (assigning each elementary cell's revelation upside $(1 - v_C^*)$ once so identical clones cannot multiply weights) paired with exact DP access $A_j$ in `Plan` (preserving Proposition 1 convexity and subgradient gap!), compared head-to-head against **R3.2-DP1** on all 6 Gate A cells (`seeds 100..104`, Full + NoCross + NoSplit)!
   - **Candidate R3.2-DP3 — Lookahead Multi-Step / Hybrid Convex Plan + Exact DP-KG Shortlist Reranker**:
     - Keep `Plan.greedy` (convex, Proposition 1 preserved!) to nominate the multi-step funded plan leader + best paid/unpaid single & pair challengers, then score the equal-cost shortlist (`1-call` vs `2-call` per-call OR equal-budget `2-call` prefixes) via exact correlated DP-KG at **every** optional step (not just every 4th step, fixing the `F2` omitted-challenger and uncommitted-second-single defects cleanly!).
4. **Strict Promotion Gate**: Only promote a candidate to `s_hetmoo_scap/` and Slurm Gate A certification if it clears **6/6** Gate A cells unrounded, **positive 3-cell `Full - NoCross` (`min LOSO > 0`)**, **positive 2-cell `Full - NoSplit` (`min LOSO > 0`)**, `>= 1` HD constraint split, `0` false Null splits, `NoCrossSiteVar` invariance, `<= 1,100` core physical LOC, and `< 100s` mean wall time!
