# Neon Surgical Harness Prompt — `SCAP-HetKG` Theorems 1–4 Proofs & Lean 4.37.1 Formal Verification

You are Codex (`gpt-6.3-astra`, effort `ultra`, `workspace-write`) operating under Neon's Surgical Harness Contract.

## 1. Mission & Strict Whitelist
While Stage-2A Slurm-lease experiments run on the HPC cluster, produce the complete, publication-grade *Operations Research* theoretical foundation for `SCAP-HetKG` aligned 1-to-1 with the audited frozen implementation (`ecc4678`, `s_hetmoo_2026/s_hetmoo_scap/`).

- **PERMITTED TO CREATE/EDIT ONLY**:
  1. `s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean`
  2. `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md`
  3. `s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py` (tiny pytest wrapper invoking `lean.exe` + verifying zero `sorry` and axioms strictly within `{propext, Quot.sound}`)
- **STRICTLY FORBIDDEN**: Editing ANY of the 5 core `.py` files in `s_hetmoo_2026/s_hetmoo_scap/` (`__init__.py`, `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, `runner.py`), `test_scap_hetkg.py`, OR any other file in the repository! The core source SHA-256 (`1f05cde66abfd3381e3132e85f3f85433337871e24a27c244d8c14a827ed0629`) MUST remain 100% unchanged!

## 2. Reference Sources to Read First
1. `workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md` (Sections 2–12A — exact approved replacement theorem statements, proof strategies, and honest scope boundaries).
2. `s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` (reference style for pure `import Init` Lean 4.37.1 integer/scaled proofs with ZERO Mathlib dependencies, ZERO `sorry`, and `#print axioms` verification).
3. `s_hetmoo_2026/s_hetmoo_scap/{mean_proposals.py, variance_event.py, acquisition_report.py, runner.py}` (read-only! Map every theorem/lemma/assumption 1-to-1 to exact implemented formulas and line numbers, never claiming any unimplemented feature!).

## 3. Deliverable 1 — `s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean`
Must compile cleanly with **`C:\Users\Liang\.elan\bin\lean.exe`** (Lean 4.37.1, `import Init` ONLY, zero external packages, zero `sorry`, zero `axiom`, zero `admit`, `#print axioms` strictly subset of `{propext, Quot.sound}`).

Include clean, genuine, non-trivial formal proofs covering ALL FOUR theorem pillars + Architecture I allocation:
1. **Theorem 1 Core (Compressed Sufficient Statistic & Welford Block Aggregation + Orthogonal Projection Identity)**:
   - `welford_block_sse_identity`: Exact integer-scaled proof that merging an existing site count/sum/SSE $(n_1, S_1, \mathrm{SSE}_1)$ with a new precommitted block $(n_2, S_2, \mathrm{SSE}_2)$ produces exact pooled SSE $\mathrm{SSE}_{12} = \mathrm{SSE}_1 + \mathrm{SSE}_2 + \frac{n_1 n_2}{n_1 + n_2}(\bar y_2 - \bar y_1)^2$ (cleared of denominators via integer scaling $(n_1+n_2)\mathrm{SSE}_{12} = \dots$), matching `Archive.add` (`mean_proposals.py:25-33`)!
   - `compressed_quadratic_decomposition`: Exact identity that for any finite site sample $y_1, \dots, y_n$ and mean $\mu$, $n \sum_s (y_s - \mu)^2 = n \cdot \mathrm{SSE} + (n \bar y - n \mu)^2$ (justifying `compressed_nll` exact site-level reduction!).
   - `orthogonal_projection_zero_leakage`: For any finite-dimensional integer-scaled Gram projection, prove exact orthogonality of residual vectors to basis columns (matching `MeanModel._residual`!).
2. **Theorem 2 Core (Fresh-Block Variance Shrinkage Error Decomposition & Section 10A Vanishing Site Blend)**:
   - `fresh_block_shrinkage_error_bound`: Given non-negative integer counts $k_b$, shrinkage weight $\kappa \ge 0$, target variance $v^*$, block variances $v_b$ within oscillation $|v_b - v^*| \le \mathrm{osc}$, martingale deviation $|\sum_b (T_b - k_b v_b)| \le D$, and shrinkage center deviation $|m - v^*| \le M$, prove the exact cleared-denominator inequality:
     $$|(T + \kappa m) - (k + \kappa) v^*| \le k \cdot \mathrm{osc} + D + \kappa M$$
     where $T = \sum_b T_b$ and $k = \sum_b k_b$!
   - `section10a_site_blend_error_bound`: Exact cleared-denominator error bound for the Section 10A vanishing site blend $\hat v = (k \bar D + \kappa_s v_{\mathrm{shared}}) / (k + \kappa_s)$:
     $$|(k \bar D + \kappa_s v_{\mathrm{shared}}) - (k + \kappa_s) v^*| \le k |\bar D - v^*| + \kappa_s |v_{\mathrm{shared}} - v^*|.$$
   - `section10a_mean_blend_error_bound`: Matching cleared-denominator error bound for the bounded mean site blend (`MeanModel.predict`, $\kappa_s = 16$).
3. **Theorem 3 & Architecture I Core (Margin Lipschitz Bound, Site Guard Soundness, Coverage-Loss Risk Decomposition, & Subgradient Dual Gap)**:
   - `margin_lipschitz_sqrt_and_floor`: Exact integer-scaled proof that for $\sigma_1, \sigma_2 \ge 0$: (a) $|\sigma_1 - \sigma_2|^2 \le |\sigma_1^2 - \sigma_2^2|$ (justifying $|z|\sqrt{e_v}$), and (b) if $\sigma_1, \sigma_2 \ge s_0 > 0$, then $2 s_0 |\sigma_1 - \sigma_2| \le |\sigma_1^2 - \sigma_2^2|$ (justifying $|z|e_v/(2s_0)$).
   - `section11_site_guard_soundness`: Exact proof that on the Hoeffding good event $|\hat\theta - \theta| \le b$: (i) $\hat\theta + b \le \alpha \implies \theta \le \alpha$ (zero false admission), and (ii) $\hat\theta - b > \alpha \implies \theta > \alpha$ (zero false rejection), matching `variance_event.py:guard()`.
   - `architecture1_pointwise_density_change_and_binary_identity`: Exact proof of the core step in the Architecture I finite-horizon coverage-loss proposition: (a) for any binary label $F \in \{0, 1\}$ and probability $p' \in [0, 1]$ (scaled by common denominator $D > 0$), $\max(0, F - p') = F(1 - p')$ (whose expectation under $F \sim \mathrm{Bernoulli}(p')$ is $p'(1 - p')$!), and (b) changing densities $q_i = (p'_i - c)/\beta$ to binary $F_i$ increases the pointwise cell maximum $\max_{i \in S} q_i^+$ by at most $\beta^{-1} \sum_{i \in S} (F_i - p'_i)_+$!
   - `convex_subgradient_optimality_gap`: Exact proof that for any convex function $J$ with subgradient inequality $J(y) \ge J(n) + \langle g, y - n\rangle$, the excess over any feasible $y \in \mathcal{B}$ satisfies $J(n) - J(y) \le \langle g, n\rangle - \langle g, y\rangle$ (justifying `Plan.greedy` dual certificate `gap` in `acquisition_report.py:153-155`!).
4. **Theorem 4 Core (Deterministic Strict-Antichain DP Frontier Error, Utility Shortfall Identity, Disjoint-Square IGD Conversion, & Returned-Design GD Counterexample)**:
   - `theorem4_pathwise_dp_frontier_inequality`: Exact discrete-grid / integer-scaled proof of the core algebraic chain of Theorem 4:
     - Lower bound on $W(S; p) \ge (1 - \eta/\beta) \widehat H(C) - \xi$ (from witness feasibility in $C$ with density $\ge 1 - \eta/\beta$),
     - Upper bound on $W(S; p) \le \widehat H(S \cap F) + \widehat H(B)$ (from eligibility $p_i \ge c$ and density $\le 1$),
     - Coordinate-perturbation union sandwich $|\widehat H(E) - H(E)| \le (L_1 + L_2) e$ (applied to $E = C$ and $E = S \cap F$),
     - Combining cleanly into:
       $$H^* - H(S \cap F) \le (H^* - H(D \cap F)) + (H(D \cap F) - H(C)) + 2(L_1 + L_2)e + \frac{\eta}{\beta} A + \widehat H(B) + \xi.$$
   - `theorem4_utility_shortfall_identity`: Exact scaled identity $\beta(H^* - U_{\mathrm{cov}}(S, F)) = \beta(H^* - H(S\cap F)) + c(H(S) - H(S\cap F))$ (with $\beta + c = 1$!).
   - `theorem4_disjoint_square_igd_bound`: Exact finite-sum proof that if every omitted Pareto vector $z \in M$ owns a disjoint missed region of area at least $d_z^2 \ge d_{\min}^2$ inside the uncovered feasible area $\Delta_H = H^* - H(S \cap F)$, then $|M| \cdot d_{\min}^2 \le \sum_{z \in M} d_z^2 \le \Delta_H$!
   - `theorem4_gd_counterexample`: Exact witness showing $(0,0)$ and $(0, 1/2)$ vs perturbed $(\epsilon, 0)$ and $(0, 1/2)$ achieve zero feasible HV shortfall (`HV_gap = 0`) while returned-design `GD_feas = 1/4 > 0` (proving why returned-design GD requires dominance-order preservation!).

End `SCAPTheorems.lean` with `#print axioms` on EVERY major theorem so `lean.exe` outputs the exact kernel axiom audit!

## 4. Deliverable 2 — `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md`
Write a publication-ready, gap-free *Operations Research* mathematical proofs document containing:
1. **Master Symbol Table** (every symbol defined once, zero overloading, exact code counterpart).
2. **Assumptions A1–A5** (explicit, realistic, honest — matching `SCAP_Stage0_Review.md` with ZERO hidden assumptions or gaps!).
3. **Theorem 1** (Declared-Reference Orthogonal GP Compression & Self-Normalized Martingale Uniform Mean Error Bound + exact $O(m^3)/O(m^2)$ sufficient-statistic reduction) — complete step-by-step proof.
4. **Theorem 2** (Time-Uniform Exponential Supermartingale Fresh-Block Variance Concentration across Routes A/B/C + Non-Gaussian Bounded/Second-Moment Extensions + Section 10A Vanishing Site Blend & Bias-Variance Rate) — complete step-by-step proof.
5. **Theorem 3** (Physical Exceedance vs Predictive Exceedance vs Posterior Design Feasibility Separation + Margin Error Transfer + Prequential Two-Expert Regret $L_{\mathrm{mix}} \le \min(L_G, L_T) + \log 2$ + Section 11 Hoeffding Site Guard) — complete step-by-step proof (including honest scope note on the Gaussian-centered ridge prior `PRIOR_BETA = [0, -1.7]` and bounded predictive margin `[-6, 6]`).
6. **Proposition 1 & Proposition 2 (Core OR Algorithmic Theory — Architecture I & Architecture II)**:
   - Proposition 1: Finite-Horizon Expected Coverage-Loss Upper Bound + Bivariate Normal Arccos/Chord Relaxation + Convexity of $J(n)$ + Exact Subgradient Optimality Gap Certificate (`Plan.greedy`).
   - Proposition 2: Integrated Two-Call Continuation KG Exact Gaussian Conditioning Identity $N(\mathbb{E}_t w, \Sigma - \Sigma_a)$ + Paired Scenario Error Bound (`Plan.compare`).
7. **Theorem 4** (Deterministic Strict-Antichain DP Finite-Budget Frontier Error Decomposition + Finite-Set IGD/GD Conversion + Coupled-Stream Almost-Sure Recovery on Finite Discrete Lattice with Tie-Coalescing Threshold $\tau_N = c_0 (\min n_i)^{-1/4}$) — complete step-by-step proof.
8. **1-to-1 Code & Lean Verification Traceability Matrix** mapping every mathematical object/theorem to exact file/line in `s_hetmoo_2026/s_hetmoo_scap/` (`ecc4678`) and exact theorem name in `SCAPTheorems.lean`.

## 5. Mandatory Verification Before Reporting
1. Run `& "C:\Users\Liang\.elan\bin\lean.exe" s_hetmoo_2026\s_hetmoo_scap\lean\SCAPTheorems.lean` -> MUST exit `0` with ZERO errors, ZERO warnings, ZERO `sorry`, and `#print axioms` showing ONLY `propext` and/or `Quot.sound` (or empty)!
2. Run `pytest -W error s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py` -> MUST pass!
3. Verify `scap_source_sha256()` still equals EXACTLY `1f05cde66abfd3381e3132e85f3f85433337871e24a27c244d8c14a827ed0629` and `git diff --name-only HEAD` shows ZERO changes to any existing tracked file!

Reply in **English** with the Lean theorem table, `#print axioms` audit summary, and SHA-256 verification.
