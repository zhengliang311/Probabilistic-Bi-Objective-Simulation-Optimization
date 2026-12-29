# Neon Surgical Harness Prompt — Round 17 (`s_hetmoo_cov` Structural *OR* Package + Lean 4.37.1 Proofs)

You are implementing the isolated sibling package **`s_hetmoo_2026/s_hetmoo_cov/`** for the user-ratified **Option 1 Structural & Constructive *Operations Research* Charter** (documented in `workflow/ROADMAP.md` and `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/attachments/RPR_HetKG_R16_Verdict.md`). Reply in English.

## 1. Strict File Whitelist & Zero-Drift Guardrails

- **ALLOWED TO CREATE / EDIT ONLY**: files inside `s_hetmoo_2026/s_hetmoo_cov/` (brand-new isolated sibling package).
- **STRICTLY FORBIDDEN TO MODIFY (21 protected directories)**: `benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/` through `s_hetmoo_v8/`, `cluster/fh_hetkg_dev_20261227/` through `cluster/fh_hetkg_v7_2_dev_20261227/`, `cluster/rpr_hetkg_v8_dev_20261228/`, and any `results_*` or `paper/` directory.
- **ZERO new closed-loop optimization simulations, ZERO blind seed (`300..319`) runs, ZERO unpublished Tan precursor references.**
- You MAY import read-only helpers from frozen `s_hetmoo_v3/fh_chv_kg.py` (`realized_utility`), `s_hetmoo_v8/pareto_dp_v8.py`, `s_hetmoo_v8/analytic_switch_v8.py`, `s_hetmoo_v2/voi_kg.py` (`select_bayes_optimal_frontier`), and `s_hetmoo_v2/runner_v2.py` (`_build_problem`) without editing those modules.

## 2. Deliverables to Build & Verify

### File 1: `s_hetmoo_2026/s_hetmoo_cov/__init__.py`
Clean public exports.

### File 2: `s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py`
1. **`RealizedUtilityBreakdown` & `realized_utilities(f_norm, feasible, beta_risk=0.25)`**:
   - Exact 2D union-of-rectangles decomposition on normalized rectangles $R_i = [x_i, 1]\times[y_i, 1]$ (points with $x_i \ge 1$ or $y_i \ge 1$ contribute empty rectangle).
   - Computes exact: `h_all` ($H = |\bigcup_i R_i|$), `h_pos` ($H_+ = |\bigcup_{F_i=1} R_i|$), `b_excl` (singly-covered failed area), `b_ge2` (multiply-covered all-failed area $B_{\ge 2}$), `u_cov = (h_pos - (1 - beta_risk) * h_all) / beta_risk`, `redundancy_bonus = ((1 - beta_risk) / beta_risk) * b_ge2`, and `u_excl = h_pos - ((1 - beta_risk) / beta_risk) * b_excl`.
   - Must satisfy exact pathwise identity `u_excl == u_cov + redundancy_bonus` to `<= 1e-14` AND match `s_hetmoo_v3.fh_chv_kg.realized_utility(f_norm, feasible, beta_risk=beta_risk)` to `<= 1e-14` on ALL edge cases (empty set, out-of-box, duplicate points, dominated points, all-infeasible, all-feasible, arbitrary `beta_risk in (0, 1]`).
2. **`evaluate_sharp_w(f_norm, p, indices, beta_risk=0.25)`**:
   - Exact grid evaluation of $W(S) = \int_{\cup_{i\in S} R_i} \max_{i\in S: t\in R_i} q_i\, dt$ where $q_i = (p_i - (1 - \beta))/\beta$, for any index subset `indices` (including empty, non-antichain, tied coordinates, out-of-box).
3. **`CoverageSolution` & `solve_coverage_all_deletions(f_norm, p, beta_risk=0.25)`**:
   - Reference exact integer/float scalar DP `solve_coverage_cubic_ref` AND fast NumPy-vectorized exact $O(m^3)$ Inside-Outside Interval DP `solve_coverage_all_deletions` (matching `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/attachments/RPR_HetKG_R16_Checks_extracted/CoverageDP16.py` exactly on all fixtures!).
   - Keep only eligible in-box sites ($p_i \ge 1-\beta$, $x_i < 1$, $y_i < 1$), sorted deterministically by `(x asc, y desc, p desc, orig_id asc)`.
   - Enforce strict geometric antichains ($x_a < x_k < x_b$ and $y_a > y_k > y_b$) on all pivots, including tied coordinates!
   - Reconstruct a valid optimal strict antichain `indices` in original site IDs via backpointers, verifying `abs(evaluate_sharp_w(f_norm, p, indices, beta_risk) - value) <= 1e-12`.
   - Compute exact `deletion_values` for ALL $n$ original sites (ineligible or out-of-box sites have `deletion_values[r] == value`), plus exact helper `forbid_pair_value(sol, i, j) -> float(max(sol.deletion_values[i], sol.deletion_values[j]))`.
   - Optimize vectorized inner loops cleanly so `m = 200` runs fast in pure Python/NumPy (`< 0.5 s` target) with ZERO approximation.
4. **`NeutralL2Solution` & `solve_neutral_l2(f_norm, p, beta_risk=0.25)`**:
   - Exact direct triple-recurrence DP for two-cover $L_2$ with overlap density $\max(p_i, p_j)$ replaced by $(\max(p_i, p_j) - c)/\beta$, NO unproved sparsification (per `RPR_HetKG_R16_Verdict.md` §3). Reconstructs optimal strict antichain `indices` and returns `value`.

### File 3: `s_hetmoo_2026/s_hetmoo_cov/_coverage_dp_c.py`
- Strictly offline `gcc -O3` C batch accelerator (mirroring `s_hetmoo_v8/_batch_dp_c_v8.py` style, caching compiled shared library cleanly under `/tmp` or package cache with automatic pure-Python fallback if `gcc` is unavailable):
  - `solve_batch_coverage_w(f_batch, p_batch, beta_risk=0.25) -> np.ndarray`: computes exact optimal $W$ across a batch of `(B, N, 2)` and `(B, N)` realizations using the exact $O(m^3)$ inside interval DP in C (`double` with strict `x_a < x_k < x_b && y_a > y_k > y_b`).
  - `solve_batch_neutral_l2(f_batch, p_batch, beta_risk=0.25) -> np.ndarray`: computes exact optimal neutral-$L_2$ value across a batch using the exact direct triple-recurrence DP in C.
  - Must agree with pure-Python `solve_coverage_all_deletions` and `solve_neutral_l2` to `<= 1e-13` across all random, tied-coordinate, and real-snapshot fixtures!

### File 4: `s_hetmoo_2026/s_hetmoo_cov/structural_theorems.py`
Clean reproducible CLI + library verifying and outputting structured JSON summaries for:
1. **Theorem 1** (`verify_theorem1`): 729-assignment realized-utility identity vs frozen `s_hetmoo_v3`, MG `(211, 226)` exact areas/bonus, and `0.075` jump / `-0.0375` weak-signal limit vs continuous $U_{\mathrm{cov}}$.
2. **Theorem 2** (`verify_theorem2`): both fixed-correlation ($r \in \{5\mathrm{e}{-3}, 1\mathrm{e}{-3}, 1\mathrm{e}{-4}, 1\mathrm{e}{-5}, 1\mathrm{e}{-6}\}$) and vanishing-correlation ($r \in \{1\mathrm{e}{-2}, 1\mathrm{e}{-3}, 1\mathrm{e}{-4}\}$) ranking-impossibility curves verified directly against pinned `s_hetmoo_v8`.
3. **Theorem 3** (`verify_theorem3`): 1,000-trial randomized stress tests verifying clone invariance, exact Lipschitz bound $|W(p) - W(\tilde p)| \le \beta^{-1} \sum_i |R_i| |p_i - \tilde p_i|$, and nonnegative martingale VoI $\mathbb{E}[W(p')] \ge W(p)$ across arbitrary random archives and multi-outcome martingales.
4. **Theorem 4** (`verify_theorem4_and_scaling`): (a) exhaustive `2,187`-archive / `73,629`-report / `13,122`-deletion verification (matching `CoverageDP16.py`), (b) exact pair-forbidding $V_{\neg(i\land j)} = \max(d_i, d_j)$ across all $\binom{m}{2}$ pairs on 50 random archives, and (c) single-threaded (`threadpool_limits(1)`) wall-time scaling table across $m \in \{25, 50, 100, 200, 400\}$ (and `600` for $L_2$) comparing `pareto_dp_v8.solve_robust_pareto_cubic`, `pareto_dp_v8.solve_robust_pareto_all_deletions` ($O(m^2\log m)$), and `solve_coverage_all_deletions` ($O(m^3)$ vectorized) on dense strict antichains and random point clouds.

### File 5: `s_hetmoo_2026/s_hetmoo_cov/offline_studies.py`
CLI with 4 subcommands designed to run cleanly both locally and on HPC (`threadpool_limits(1)`):
1. **`attribution-mg`**:
   - Args: `--snapshot-file`, `--out-json`, `--scrambles 16`, `--power 9` (nested `512` and `1024` Sobol draws, fresh SeedSequence tag `99` independent of A0.3b's `3`).
   - Evaluates `site 226 (b=1)` vs `chosen 1755 (b=2)` on `Microgrid-BESS-24_s100_frac1.npz` using `_coverage_dp_c.py` + `s_hetmoo_v8._batch_dp_c_v8` (for exact legacy $L_2$, neutral $L_2$, and sharp all-cover $W$) AND exact pair-forbidding $V - \max(d_{226}, d_{211})$ & cross-group forbidding $V - \max(d_{226}, V(\mathcal{A}\setminus\{210, 211\}))$!
   - Also evaluates **locked reports** (legacy optimal reports rescored under neutral pricing without reoptimizing, per `RPR_HetKG_R16_Verdict.md` §3).
   - **MUST save all raw 16-scramble arrays verbatim in `--out-json`** (`leg_226`, `leg_1755`, `neu_226`, `neu_1755`, `w_226`, `w_1755`, `pair_226`, `cluster_226`, at both 512 and 1024 draws) plus 95% one-sided Student/Fieller LCBs!
2. **`full-menu-shard` & `full-menu-merge`**:
   - Evaluates ALL actions of any frozen Stage-A0 `.npz` snapshot under `--objective {sharp_w, neutral_l2}` using half-open `--scramble-start/end` and `--action-start/end` slices (exact same clean sharding & disjoint-tile merge architecture as `s_hetmoo_v8/stageA0_verify.py`!).
   - In `full-menu-merge`: computes BOTH (a) regret of `A11`'s original `chosen` action under the new objective AND (b) regret of the **re-scored single-site optimal action under the new objective** (`sharp_w` / `neutral_l2` single-site baseline vs full coupled `sharp_w` / `neutral_l2`!), **AND saves ALL raw 8-scramble held-out contrast vectors verbatim in `--out-json`**!
   - Wait — double-check: when `action` is a paid repeat (`sid < n`), ensure `pi[:, n] = 0.` identically to `stageA0_verify.py._reference_draws`!
3. **`dual-utility-audit`**:
   - Args: `--results-dir`, `--dataset {fh_dev, shetkg_prod, v72_mech}`, `--out-json`, `--out-csv`.
   - Scans all shard `.jsonl` files read-only; filters to the valid complete manifest or deduplicated `(problem, budget, method, seed)` records; for every record with `recommended_x`:
     - If `problem in ("ED-Staff-24", "Microgrid-BESS-24")`: uses `oos_f12` and `oos_viol_probs <= alpha` (`0.05`) with physical `hv_ref` from `_build_problem(problem)`.
     - Otherwise (synthetic): uses `prob.true_means(x)[:, :2]` and `prob.is_truly_feasible(x)` with `prob.hv_ref`.
     - Computes `realized_utilities(f / hv_ref, feasible, beta_risk=0.25)`.
     - Whenever stored `u_beta` is present in the JSONL record, **verifies `abs(u_excl - stored_u_beta) <= 1e-9`** (raises error on any mismatch — zero silent discrepancies!).
   - Aggregates per `(problem, budget, method)` cell: `n_runs`, `hv_mean`, `cvr_exact` (exact rational mean of per-seed fractions!), `u_excl_mean`, `u_cov_mean`, `redundancy_bonus_mean`, `redundancy_bonus_max`, `b_ge2_positive_rate` (fraction of runs with `b_ge2 > 1e-12`), `u_excl_minus_u_cov_share`, and paired Wilcoxon signed-rank + Holm-adjusted contrasts (`SHetKG` vs each of the 5 external baselines under BOTH `u_excl` and `u_cov`, flagging any sign or significance flips!).
4. **`terminal-selector-audit`**:
   - Args: `--snapshot-dir`, `--out-json`.
   - Loads all 15 frozen `B=800` `s=100` snapshots (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2` × 5 fractions), runs all 3 terminal selectors on the **identical paid `(f, p)` archive** at each snapshot:
     1. Legacy `mean-Pareto` (`select_bayes_optimal_frontier` semantics on normalized `(f, p)` with `p >= 0.75` and mean-Pareto nondominated filter),
     2. Exact two-cover `L_2` (`pareto_dp_v8.solve_robust_pareto_all_deletions`),
     3. Exact sharp all-cover `W` (`solve_coverage_all_deletions`).
   - Reports exact wall time (ms), portfolio size, count of dominated-but-safer sites selected (sites dominated in mean objectives by another eligible paid site), predicted `L_2` and `W` values of all 3 portfolios, and exact gap `W(W_opt) - W(mean_pareto)` and `L_2(L2_opt) - L_2(mean_pareto)`.

### File 6: `s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean`
- **Pure Lean 4.37.1 (ZERO external dependencies / ZERO `mathlib`, ZERO `sorry`, ZERO custom `axiom`!)**.
- Must compile cleanly with `lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` (exit code `0`, zero warnings/errors, `#print axioms` showing only standard Lean axioms `propext`/`Quot.sound` or none!).
- Machine-verify **4 core theorems in exact integer arithmetic (`Int`/`Nat`)**:
  1. `proposition1_pathwise_identity`: For arbitrary integer scale `b > 0`, `c >= 0` (`d = b + c`) and any finite list of cells with nonnegative areas `a`, cover counts `k`, and feasibility flags `s : Bool` (`s = true -> k >= 1`), prove:
     `b * H_pos - c * B_1 = (d * H_pos - c * H_all) + c * B_ge2`
     (dividing by `b` yields $U_{\mathrm{excl}} = \frac{H_+ - (c/d) H_{\mathrm{all}}}{b/d} + \frac{c}{b} B_{\ge 2}$ identically!).
  2. `corollary1_redundancy_premium_and_jump`: Prove both the exact twin-pair redundancy premium `q * E + p * I - q * (E + I) = (d - p) * c_mult * I` (specifically for `beta=1/4, c=3/4`: `q = 4*p - 3*d` gives `(4*p - 3*d)*E + d*p*I ...`, wait keep exact common scaling: scaled by `1/4`, `u_pair - u_cov_pair = 3*(d - p)*I`) AND the exact boundary jump `J = 3*(d - p2)*I` (instantiated to `I=25, p2=90, d=100` giving `J = 750` and `2 * (-375) = -J`).
  3. `proposition3_lipschitz_and_martingale_voi`: For any finite cell-weighted max-density functional `W(p) = sum_c a_c * max(0, max_{i in C_c} (4 * p_i - 3 * d))` over finite index set `Fin m` (or `List Nat`):
     - Prove exact cell-wise & total Lipschitz bound: `Int.natAbs (W p - W p') <= 4 * sum_i area_i * Int.natAbs (p i - p' i)` (or equivalently `-(4 * B) <= W p - W p' <= 4 * B`).
     - Prove exact finite-distribution Jensen / nonnegative martingale VoI: given nonnegative weights `w_k` (`k = 1..K`) and states `p_k` with `sum_k w_k * p_k(i) = (sum_k w_k) * pbar(i)` for every site `i`, prove `sum_k w_k * W(p_k) >= (sum_k w_k) * W(pbar)`!
  4. `proposition4_pair_forbidding_and_pivot_decomp`:
     - Prove exact pair-forbidding identity over any finite list of candidate reports `Rs : List (List Nat)` with arbitrary score function `score : List Nat -> Int` (default `0` if empty): `bestAvoidingBoth Rs score i j = max (bestAvoiding Rs score i) (bestAvoiding Rs score j)`.
     - Prove the fundamental pivot-decomposition domination inequality for Theorem 4: if `k` attains the maximum weight `q_k` on interval `(a, b)`, then assigning `[x_k, x_b] x [y_k, y_a]` weight `q_k` and splitting the remaining subrectangles `(a, k)` and `(k, b)` is exact (both `<=` upper bound for any pivot and `=` attained by a maximum-weight pivot!).

### File 7: `s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py`
Comprehensive warning-strict `pytest -W error` test suite covering:
- Exhaustive `729`-assignment realized-utility identity vs `s_hetmoo_v3.realized_utility` (`<= 1e-14`), including edge cases (out-of-box, duplicates, empty, dominated, arbitrary `beta`).
- Exhaustive `2,187`-archive / `73,629`-report / `13,122`-deletion exact verification of BOTH `solve_coverage_cubic_ref` and vectorized `solve_coverage_all_deletions`, PLUS witness reconstruction accuracy (`evaluate_sharp_w(indices) == value`).
- Exact `C` vs Python parity (`<= 1e-13`) for both `solve_batch_coverage_w` and `solve_batch_neutral_l2` on random, tied, empty, and degenerate batches.
- Theorem 1, Theorem 2 (fixed-corr & vanishing-corr), Theorem 3 (clone invariance, Lipschitz, martingale VoI), and Theorem 4 (pair-forbidding across all pairs, scaling sanity) regression checks.
- Subprocess test verifying `lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` exits `0` (if `lean` is on PATH) and contains ZERO `sorry` and ZERO custom `axiom`.

## 3. Exact Verification Commands Before Finishing
Run and report full results for:
1. `lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` (exit `0`, zero warnings/errors, zero `sorry`).
2. `python -B -m pytest -W error -v s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py` (100% PASS, 0 warnings).
3. `python -B -m s_hetmoo_cov.structural_theorems --quick` (from `s_hetmoo_2026/`, verifying all 4 theorems + scaling table cleanly).
4. `git diff --name-only HEAD` (confirm ZERO modifications to any existing tracked file or any of the 21 protected directories!).
