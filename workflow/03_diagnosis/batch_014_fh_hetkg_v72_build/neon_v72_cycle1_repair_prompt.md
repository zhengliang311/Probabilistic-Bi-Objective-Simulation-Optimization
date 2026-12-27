# Neon Surgical Harness — FH-HetKG v7.2 Cycle-1 Repair (Close P0-01..P0-03, P1-01..P1-02 & P2-01..P2-02)

You are executing **Cycle-1 surgical repair** for `FH-HetKG v7.2` in repository `e:\从Dell移动到X1\科研同行\谭真\OR投稿` (base commit `cbda16d`).

Independent `read-only` audit (`workflow/03_diagnosis/batch_014_fh_hetkg_v72_build/02_codex_audit.md`) verified that the core 1D chance-crossing model, prequential two-expert aggregation, incremental rank-1 precision updates, Dinkelbach fractional Snell solver, 4-symbol copula, Route S single obj-2 sign, 2x2 factorial integrity, exact rational CVR, and anti-cheating / seed isolation all **PASSED**, while uncovering **3 real blocking P0s**, **2 material P1s**, and **2 small P2s**. Fix ALL of them cleanly in this single pass!

## 1. Strict File Whitelist & Anti-Drift Contract

- **Allowed edits ONLY** (ZERO edits to ANY tracked file or any of the 18 protected directories — `git diff --stat HEAD` MUST remain completely empty!):
  1. `s_hetmoo_2026/s_hetmoo_v7_2/surrogate_v7_2.py`
  2. `s_hetmoo_2026/s_hetmoo_v7_2/allocation_v7_2.py`
  3. `s_hetmoo_2026/s_hetmoo_v7_2/optimizer_v7_2.py`
  4. `s_hetmoo_2026/s_hetmoo_v7_2/runner_v7_2.py`
  5. `s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py`
  6. `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/analyze_v7_2_dev_on_hpc.py`
  7. Report output ONLY: `workflow/03_diagnosis/batch_014_fh_hetkg_v72_build/codex_v72_cycle1_repair_report.md`
- **Hard bans**: ZERO edits to tracked files, ZERO bundle exports (`.tar.gz`), ZERO git commits, ZERO HPC/Slurm job submissions, ZERO confirmation-seed (`300..319`) runs, ZERO relaxation of scientific gates or refit calendars.

---

## 2. Exact Technical Specifications for Every Repair

### Fix 1 — `P0-01`: Canonical Bit-for-Bit Physical Utility Equivalence (`allocation_v7_2.py`)

**Root cause** (`allocation_v7_2.py:1560–1582, 1630–1673, 1704–1712`):
- Computing `HV(S)` and `HV(S \ {i})` via vertical strips over raw unreduced sets caused dominated insertions (e.g. `C = {(0.2, 0.3)}` vs `C ∪ {(0.8, 0.9)}`) to differ by `2.22e-16` (`0.5599999999999999` vs `0.56`), injecting fictitious positive gains on **107/439 Route R decisions (24.4%)** on `Het-RZDT2 B=800 s=100` and suppressing zero-rate exploration on 65 menus!

**Exact canonical repair (NO blanket tolerance threshold!)**:
1. For any report $S$ and scenario $\ell$, let points with $f_1 < 1$ and $f_2 < 1$ be the in-box subset.
2. **Feasible hypervolume**: Reduce the in-box feasible subset $F_\ell(S)$ to its **canonical strictly nondominated Pareto front** (`pareto_indices`, sorted strictly increasing $x$, strictly decreasing $y$, deduplicated) BEFORE computing `HV(F_ell)`. Any dominated or duplicate feasible insertion produces the **exact same canonical array**, hence **bit-for-bit identical `HV(F_ell)`**!
3. **Exclusive deletion penalty for every infeasible point $i \in S \setminus F_\ell(S)$**:
   Do **NOT** compute `HV(S) - HV(S \ {i})` by subtracting two separate strip sums! Instead compute the exact exclusive area directly using the canonical nondominated front of $S \setminus \{i\}$:
   $$HV(S) - HV(S \setminus \{i\}) \equiv \text{\_improvement}\bigl(f_{i,1},\; f_{i,2};\; \text{CanonicalParetoFront}(S \setminus \{i\})\bigr)$$
   - If $i$ is outside `[0, 1)^2` or dominated by (or coordinate-equal to) ANY point in $S \setminus \{i\}$, its exclusive contribution is **identically `0.0`**!
   - If a dominated feasible or dominated infeasible point $j$ is added to $C$, `CanonicalParetoFront(F_ell(C ∪ {j})) == CanonicalParetoFront(F_ell(C))` AND for every infeasible $i \in C$, `CanonicalParetoFront((C ∪ {j}) \ {i}) == CanonicalParetoFront(C \ {i})` — so **$U_\beta(C \cup \{j\}; \ell) \equiv U_\beta(C; \ell)$ BIT-FOR-BIT**!
   - Also sort/canonicalize the list of nonzero infeasible exclusive penalties before summing (e.g. by canonical `(f1, f2)` coordinate order) so summation order is invariant to site-ID insertion order!
4. Verify:
   - On `C = {(0.2, 0.3)}`, `j = (0.8, 0.9)`: `U(C) == U(C ∪ {j})`, `G(1) == G(2) == 0.0`, Route R rate `== 0.0`!
   - Replay the exact `Het-RZDT2 B=800 s=100` frozen menus (and verify on a full `s=100` run) confirming **0/439 fictitious zero-gain positive rates** while preserving genuine small positive gains!

---

### Fix 2 — `P0-02`: Bind Terminal (and Checkpoint) Recommendations to Paid-Site Calendar (`runner_v7_2.py`)

**Root cause** (`runner_v7_2.py:142–238, 277–318`):
- Calendar validator checked `len(recommended_x)` without checking that every recommended coordinate is a **distinct member** of the chronologically reconstructed paid-site dictionary.

**Required repair**:
- Keep the reconstructed paid-site dictionary (`paid_coords` mapping coordinate bytes -> first visit step) inside `validate_v72_record` / calendar validation.
- Verify that every coordinate in `recommended_x` is a **distinct** coordinate present in `paid_coords` (reject unpaid sites AND duplicate coordinates!).
- Whenever checkpoint traces record recommendation coordinates at step `s`, verify each checkpoint recommendation is a distinct coordinate visited at step `<= s`.

---

### Fix 3 — `P0-03`: Reconcile OOS Physical Evaluation Counts & Strict Feasibility (`runner_v7_2.py`, `analyze_v7_2_dev_on_hpc.py`)

**Root cause** (`runner_v7_2.py:129–139, 313–318`, `analyze_v7_2_dev_on_hpc.py:63–93`):
- Validators accepted `oos_evals = 0` / `oos_final_evals = 0` and accepted contradictions between stored `oos_viol_probs` and integer `n_feas_strict` / `n_oos_viol`.

**Required repair**:
- For operational records without checkpoint traces (`not trace`): enforce `oos_evals == oos_final_evals == n_rec * n_oos` and `total_physical_evals == budget + oos_evals`. For traced operational records: enforce `oos_final_evals == n_rec * n_oos`, `oos_evals >= oos_final_evals` matching the frozen deduplicated union-of-designs count, and `total_physical_evals == budget + oos_evals`.
- In BOTH `runner_v7_2.py` AND `analyze_v7_2_dev_on_hpc.py`: verify `n_feas_strict == sum(p <= alpha for p in oos_viol_probs)` (with exact `alpha = 0.05` / problem `alpha`), `n_oos_viol == n_rec - n_feas_strict`, and `abs(oos_cvr_strict - n_oos_viol / n_rec) <= 1e-12` (when `n_rec > 0`).

---

### Fix 4 — `P1-01`: Eliminate Sobol Model-Index Aliasing in Coupled Scenario Generator (`surrogate_v7_2.py`)

**Root cause** (`surrogate_v7_2.py:2080–2110`):
- Assigning even Sobol rows to `G` and odd rows to `T` aliased expert membership with digital Sobol coordinates (giving mean `-0.82` under `G` vs `+0.84` under `T` and shifting conditional objective means by `0.676` posterior SDs, driving major `L=32` vs `L=64` root instability!).

**Required repair**:
- **Common Antithetic Balanced Gaussian Net Across Experts**:
  - When BOTH experts carry positive weight (`w_G > 1e-12` and `w_T > 1e-12`, and `L >= 4`): draw ONE common **antithetic** scrambled Sobol Gaussian net of size `L_net = L // 2` (`Z_half` of size `L_net // 2`, paired with `-Z_half`, giving **exact zero mean** on every coordinate!), and replicate that **EXACT SAME balanced net** for expert `G` (each scenario weight `w_G / L_net`) and expert `T` (each scenario weight `w_T / L_net`)!
    - Note: Total scenarios = `2 * L_net = L` (exact same `L = 32` budget!), exact expert masses `sum_{m=G} w_l == w_G`, `sum_{m=T} w_l == w_T`, **ZERO aliasing** (`mean under G == mean under T == 0.0` to `1e-15` on ALL 1,024 coordinates!), AND common random numbers between `G` and `T`!
  - When only ONE expert is active (`w_G <= 1e-12` or `w_T <= 1e-12`): draw ONE antithetic balanced scrambled Sobol net of full size `L` (`L // 2` paired with `-Z`) with weights `1 / L`!
  - Preserve full cross-site posterior feature coupling, deterministic independence from simulator outcomes, and measure the improved `L=32` vs `L=64` root agreement on the three `B=800 s=100` runs!

---

### Fix 5 — `P1-02`: Eliminate Quadratic Full-History Copula Fitting Bottleneck (`allocation_v7_2.py`, `optimizer_v7_2.py`) + Zero-Drift Speed Check

**Root cause** (`allocation_v7_2.py:1606–1627`):
- Rebuilding full-history arrays and calling `bvnorm_cdf` inside `minimize_scalar` over all prior episodes on every eligible first draw scales as `O(E^2 * L)` (`0.22 s` per single call at `E=720`, ~80+ s cumulative on `B=800 R-Joint`!).

**Required repair**:
- Keep the **EXACT same** first-draw training likelihood and strict prequential timing, but maintain a **precomputed incremental log-likelihood grid** over `rho_grid = np.linspace(-0.95, 0.95, 39)` (`step = 0.05`):
  - On each new completed eligible first draw (episode $e$), compute ONLY that single episode's exact integrated log-likelihood vector of length `39` (`O(L)` work, `< 0.5 ms`!) and add it to the running cumulative `cum_ll` vector (`O(1)` in $E$!), AND append its cached `(za_l, zb_l, obs_sym, log_w_l)` record.
  - Find the exact cumulative maximizer `k* = argmax(cum_ll)` on the 39-point grid and refine continuously with a single 3-point quadratic/parabolic step (or 4-eval golden-section refinement ONLY on `[rho_grid[k*-1], rho_grid[k*+1]]` at GP rebuild checkpoints, or exact cached `bvnorm_cdf` vectorized refinement on the tiny bracket). Verify that cumulative `R-Joint` copula fitting across 720 episodes drops from `~80 s` to **`< 1 s`** while matching full `minimize_scalar` to `< 1e-3` in $\rho_c$ and `< 1e-4` in total log-likelihood!
- Also check `kernel_loss` / `fit_kernel` in `surrogate_v7_2.py` for any **purely equivalence-preserving** algebraic caching (e.g., precomputing `X2`, pairwise distances, or avoiding redundant solves/allocations inside the L-BFGS inner loop WITHOUT changing the refit calendar or objective!) to help push `Route R` ED `kernel_opt` (`96.6 s`) down toward `< 100 s` pooled `B=800`.

---

### Fix 6 — Close Both Small P2s Cleanly (`P2-01` & `P2-02`)

- **`P2-01` (`surrogate_v7_2.py:1254–1264, 1415–1420`)**: Align scalar admission's zero-variance tolerance (`v <= 1e-24 * max(1, scale)` or matching `allocation_v7_2.py`'s singular PSD tolerance) so exact singular deterministic-scale crossings return `1.0` consistently with the atom builder instead of `0.5` from `3.14e-16` PSD roundoff.
- **`P2-02` (`allocation_v7_2.py:1332–1393`)**: Keep centered switching increments in `RewardOnly`'s subnormal log-domain fallback so a never-switch experiment at exceedance log-probability `-790` returns exact `0.0` gain (not `4e-17`).

---

## 3. Required Regression Tests & Verification (`codex_v72_cycle1_repair_report.md`)

1. Add explicit regression tests in `test_fh_hetkg_v7_2.py` for **ALL 7 findings**:
   - `P0-01`: `C = {(0.2, 0.3)}` vs `C ∪ {(0.8, 0.9)}` dominated insertion (exact bit-for-bit equality, `G == 0`, rate `== 0`), dominated infeasible insertion, different-order equivalent fronts, AND a small genuine switching gain still detected;
   - `P0-02`: validator rejects unpaid recommendation coordinate and duplicate recommendation coordinate;
   - `P0-03`: validator rejects `oos_evals = 0`, `oos_final_evals = 0`, and `oos_viol_probs` contradicting `n_feas_strict` / `n_oos_viol` in both worker and analyzer;
   - `P1-01`: coupled scenario generator at `L = 32, 64` has `|mean(Z | m=G)| < 1e-13` and `|mean(Z | m=T)| < 1e-13` across all Gaussian coordinates AND preserves cross-site feature covariance & exact expert mass `w_G, w_T`;
   - `P1-02`: incremental copula fit matches full-history `minimize_scalar` within `< 1e-3` on `rho_c` and `< 1e-4` on log-likelihood, and runs 720 updates in `< 2 s`;
   - `P2-01` & `P2-02`: exact singular deterministic-scale crossing returns `1.0` consistent with atoms; never-switch `RewardOnly` at log-prob `-790` returns `0.0`.
2. Run `pytest -W error s_hetmoo_2026/s_hetmoo_v7_2/test_fh_hetkg_v7_2.py -v` — MUST pass 100% with **0 warnings**.
3. Re-run the local `s=100, B=800` benchmark for **`FH-HetKG-R`**, **`FH-HetKG-S`**, AND **`FH-HetKG-R-Joint`** on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2`, reporting exact `HV`, `CVR`, `U`, `unique/rep`, `L=32 vs 64` root agreement, wall-time breakdown, and **0 fictitious zero-gain decisions** on `Het-RZDT2`!
4. Recompute `V72_SOURCE_SHA256`, verify `55/55` frozen deps + `330` mechanism runs, verify `git diff --stat HEAD` is completely empty (`0/18` protected dirs), and write your full English report to `workflow/03_diagnosis/batch_014_fh_hetkg_v72_build/codex_v72_cycle1_repair_report.md`.
