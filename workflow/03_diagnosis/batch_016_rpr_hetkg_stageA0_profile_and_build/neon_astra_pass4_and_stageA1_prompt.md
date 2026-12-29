# Neon Surgical Harness Prompt — Round 16 Pass 4: Final Exact Acceleration (`< 100 s` Slurm Pooled `B=800`) + Sharded `A0.3b` Regret + Stage-A1 130-Run Cluster Pipeline

## 1. Real Slurm Stage A0 Evidence (Measured on `slurm_node001/003/004/005`)
- **Stage `A0.1` (Parent Replay `B=300`, all 3 problems)**: `100% PASS` (`identical=True`, `0` rank inversions, `0` rebuilds, `max_err <= 3.3e-12`).
- **Stage `A0.4` (Real Slurm `A11` `B=800`, 1 BLAS thread)**:
  - `ED-Staff-24`: `225.57 s` (`kernel_opt 62.2`, `candidate_pred 61.1`, `acquisition 37.1`, `var_fit 20.4`, `recondition 17.8`, `dp_all_del 9.1`, `tail_fit 8.2`, `candidate_gen 5.9`)
  - `Microgrid-BESS-24`: `132.93 s` (`candidate_pred 53.1`, `acquisition 24.5`, `kernel_opt 23.0`, `recondition 10.3`, `candidate_gen 5.7`, `tail_fit 5.5`, `dp_all_del 4.5`, `var_fit 4.1`)
  - `Het-RZDT2`: `67.23 s` (`acquisition 33.3`, `candidate_pred 15.7`, `kernel_opt 4.0`, `var_fit 3.9`, `candidate_gen 2.9`, `recondition 2.8`, `dp_all_del 2.1`, `tail_fit 1.5`)
  - **Real Slurm 3-Problem Pooled Mean = `141.91 s`** — ONLY **`42 s`** above the `< 100 s` hard gate, with **0** nonconverged tail fits, **0** cache rebuilds, **0** fallbacks, and strong Theorem-1 prequential aggregation (`MG: T 225.33 vs G 242.54 -> agg 226.03`; `RZ: T 125.54 vs G 130.01 -> agg 126.22`; `ED: G 168.91 vs T 169.41 -> agg 169.13`).
- **Stage `A0.3b` (High-Res Coupled-Reference Regret)**:
  - `frac=0.0` achieved **`0.000000` EXACT ZERO LOSS** on all 3 problems (`ED`, `MG`, `RZ`) at both `512` and `1024` draws!
  - However, single-CPU `stageA0_verify.py --stage regret` takes >1h per fraction because `6,400 actions × 1,024 draws × 16 scrambles` runs sequentially on 1 core -> we need clean deterministic sharding across Slurm CPUs (`--fraction-idx` + `--scramble-range` + `--merge-regret`) so all 3 problems finish in ~5–10 min!

---

## 2. File Whitelist & Strict Anti-Drift / Zero-Cheating Rules
- **Permitted edits / new files ONLY**:
  1. `s_hetmoo_2026/s_hetmoo_v8/` (`surrogate_v8.py`, `analytic_switch_v8.py`, `optimizer_v8.py`, `pareto_dp_v8.py`, `stageA0_verify.py`, `test_rpr_hetkg_v8.py`, AND new `runner_v8.py`).
  2. New isolated cluster directory `s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/` (`build_v8_stageA1_pilot.py`, `analyze_v8_dev_on_hpc.py`).
  3. Report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass4_report.md`.
- **ZERO edits to ALL 20 protected directories** (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v7_2/`, `cluster/fh_hetkg*_dev_20261227/`).
- **STRICT MATHEMATICAL EQUIVALENCE (ZERO CHEATING)**:
  - Preserve **exact 1,600 proposals**, **exact 3 distinct polish origins**, **exact 15/25 refit cadence & basis competition**, **exact horizons `{1, 2, 4, 8}`**, **exact paid audits & empirical safeguard**, **exact `A0.1` parent replay equivalence**, and **`0` false prunes** on every menu!
  - Enforce **dev-only seed allowlist `100..104`** everywhere in `runner_v8.py` and `cluster/rpr_hetkg_v8_dev_20261228/` (HARD error on any seed outside `100..104`, especially `300..319`!).

---

## 3. Part A — Five Exact Mathematically Equivalent Optimizations (Target: Slurm Pooled Mean `< 85 s`, Local Mean `< 150 s`)

Pass-3 `cProfile` exposed **5 exact remaining hotspots** worth `~55–70 s` on Slurm pooled mean:

### Fix A (Biggest MG/ED `candidate_pred` Win — `-15 to -22 s` on MG/ED Slurm): Screen Polish Candidates in `_score_explore_candidates` BEFORE `owens_t`
- Currently `_score_explore_candidates(X_cand, *args)` calls unscreened `self.menu_for(s, X_cand, include_paid=False)`, computing full `gp[0], gp[1], gp[2]` variance, full `crossing_admission`, and full `second=True` (`10×10` `owens_t`) on ALL ~150–300 polish candidates every step, BEFORE checking `self._best_raw`!
- **Exact fix**: Inside `_score_explore_candidates`, screen `X_cand` using `floor = self._best_raw` through the EXACT SAME proved cascade (Tier 1a prefix `StripGain`, Tier 1b prefix `pi_ub`, Tier 2a exact variance + `pi`, Tier 2b Poincaré `T_ub`, Tier 2c Poincaré convex envelope, Tier 3 exact `from_fields(..., second=True)` + exact `_switch` ONLY on survivors)!
- Careful with `_polish_top_candidates` return value: `s_hetmoo_v2/optimizer_v2.py:_polish_top_candidates` only reads `np.argmax(scores)` (and `optimizer_v8.py` takes the overall winning row from `self._polished` vs raw `groups` using `self._best_raw`). When ALL polish rows are strictly pruned below `self._best_raw - tol`, no polish candidate can beat the raw winner — return `-np.inf` for pruned candidates (and set `self._polished = None` when zero polish rows survive!).
- **Verify with unit test**: Exhaustive unscreened `menu_for` vs screened `_score_explore_candidates` on real polish pools from MG, ED, RZ -> exact same overall winner, horizon, and score (0 false prunes!).

### Fix B (Biggest ED `candidate_pred` + `acquisition` Win — `-15 to -20 s` on ED Slurm): Feasible-Aware Initial Seed Selection (Fix `threshold = 0.0` on ED!)
- Currently `first = np.sort(order[:16])` picks the top-16 proposals by Tier-1a `bounds` (`StripGain` WITHOUT constraint `pi`)! On `ED-Staff-24`, under-staffed infeasible designs have the lowest cost -> ALL 16 initial seeds are infeasible (`score = 0.0`), leaving `threshold = 0.0` so Tier 1a prunes only `6.1%` and Tier 1b cannot prune until after 256 full solves!
- **Exact fix**: Before seeding `first`, either:
  - Run `gp[2]` prefix (`prefix_r=64`, fast `1600×64` matmul!) and pick the 16 initial seeds by `bound1b = admission_bound(pi_ub) * bounds` (or top-8 by `bounds` + top-8 by `bound1b` / lowest `mu_G`) — wait: if Tier-1a `bounds` runs on all `1,600` first, on `RZ` Tier-1a ALREADY prunes 69% before touching `gp[2]`, whereas on `ED` Tier-1a prunes only 6%!
  - So check: if the initial 16 seeds from `order[:16]` yield `threshold <= 1e-12` (or better: compute `gp[2]` mean `k @ Py` + `prefix_r=64` on a small probe or on `raw` sorted by `bound1b`, taking ONLY the **first 32** sites by `bound1b` as the first block instead of `pending[:256]`!!)!
  - **LOOK HOW CLEAN THAT IS**:
    1. Keep the fast Tier-1a screen first (protects `RZ`!).
    2. If `first` (top-16 by `bounds`) yields `threshold <= 1e-12`, OR on the very first `pending` block in Tier 1b (`bound1b` descending), use **`size = 32` for the first block** (not `256`!!), then `64`, then `128`, re-pruning `bound1b` after the first `32` sites! That alone saves `224` full variances + `224` full `crossing_admission` solves on EVERY step of `ED` and `MG` where `first` was infeasible!
    3. Even better: seed `first` with `8` from `order[:8]` + `8` nearest to the current front / lowest `mu_G`? Actually seeding `first` with `order[:16]` and changing the first `pending` chunk from `256` to `32` (re-tightening `threshold` after just `32` best-`bound1b` sites!) is 3 lines, 100% general, and guarantees `0` false prunes! Test both and keep whichever gives lower wall time on ALL 3 problems (`ED, MG, RZ`)!

### Fix C (Biggest RZ `acquisition` Win — `-20 to -25 s` on RZ Slurm, `-5 to -8 s` on ED!): Coarse Subfront + Single-Horizon `sd_max` Pre-Screen in `StripGain`
- On `RZ` (`k = 36` front points!), `StripGain.prefix_max` and `horizons` spent `8.66 s` at `B=300` (`~25 s` at `B=800` Slurm!) evaluating `_ei` on `3*(k+1) = 111` columns × `4` horizons = `444` `_ei` columns per proposal!
- **Exact Proved Coarse-Subfront + Single-Horizon Upper Bound**:
  1. **Single-horizon monotonicity**: `updated_sd(v, noise, b)` is nondecreasing in `b`, so `sd_max = sd[:, -1]` (`b = max(h)`) satisfies `sd[:, j] <= sd_max` elementwise for EVERY horizon `j`. Since `StripGain(means, sd, prefix=True)` is nondecreasing in `sd` (convexity + Jensen), `StripGain(means, sd_max, prefix=True) / h[0]` (with `h[0] = 1`) is a **100% valid upper bound on `max_b gain(means, sd_b) / b`**, using **1 horizon instead of 4** (`4×` speedup)!
  2. **Coarse subfront monotonicity (when `len(front) > 8`)**: Let $S \subset C$ be a 5-point evenly-spaced subset of `front` (`6` strip columns instead of `37`!). Because removing front points can ONLY expand the uncovered area pointwise:
     $$\operatorname{EHVI}(m, s; C) \le \operatorname{EHVI}(m, s; S) \quad \forall (m, s).$$
     Therefore `ehvi(S, means, sd_max) + self.cap` (and capped by `expected_area(means, sd_max)`) is a **100% PROVEN MONOTONE UPPER BOUND** on `StripGain(C, means, sd_b, prefix=True)` using ONLY **`6` `_ei` columns × `1` horizon** instead of `111 × 4` (**`74×` fewer `_ei` calls!!**)!
  3. **In `StripGain.prefix_max(f, sd1, h, floor=-np.inf)`**:
     - When `floor > 0`: first screen with `expected_area(f, sd_max) / h[0] >= floor` (2 `_ei` cols!); on survivors, if `k > 8`, screen with `(ehvi(S, f, sd_max) + self.cap) / h[0] >= floor` (6 `_ei` cols!); ONLY on remaining survivors compute full `StripGain` across horizons (and reuse `ex` when `sx` is identical across horizons, AND compute `self.ceiling` ONLY for rows where `hv + bonus >= floor`!).
     - When `floor <= 0` (e.g. before `first` is priced): note we only need `order[:16]` to seed `first`! Even faster: evaluate `prefix_max` on `sd_max` with coarse subfront first or keep exact `prefix_max` once `floor` is set after seeding paid incumbents + 16 openings!
  4. **Exact zero-interval slicing in `_insertion_cells` / `certain_insertion_bounds`**: If `len(front) > 8` and `wx`/`wy` have exact-zero leading/trailing columns, skip exact-zero (`== 0.0`) rows/cells cleanly without dropping any nonzero weight!

### Fix D (`recondition` Win — `-12 s` on ED, `-7 s` on MG Slurm): Skip `cov_beta_eta` & Dense `P` on Objectives `gp[0], gp[1]`
- In `CachedWoodburyGP.__init__` / `_refresh_gls`: add flag `need_var_cov: bool = True` (default `True` so `ParentReplayCached` and all existing unit tests behave 100% identically!).
- In `RPRHetKGOptimizer._fit`: instantiate `CachedWoodburyGP(gp, need_var_cov=(k == 2))` because `gp[0]` and `gp[1]` NEVER call `log_var_z(..., variance=True)` — ONLY `gp[2]` uses `cov_beta_eta`!
- When `not self.need_var_cov` in `_refresh_gls`:
  - Compute `self.P_diag = np.maximum(np.diag(self.W) - (self.a * self.a) / self.D, 1.e-12)` ($O(m)$!)
  - Compute `self.Py = self.W @ self.ybar_std - self.a * self.beta0` (one matvec, ZERO `m×m` `P` or `info` allocation, ZERO `np.linalg.inv`!)
  - Keep the exact residual checks (`check`, `resid`, `tri < 1e-8`) and exact `ell_reml` unchanged!
- On `gp[2]` (`need_var_cov=True`): optimize `H.T @ info @ H` without allocating `outer(lam, lam)` twice (e.g. `Q = P * lam[:, None]; ...` — verify exact equality to `1e-12`!).

### Fix E (ED `kernel_opt` + `var_fit` Clean BLAS/Memory Win — `-10 to -15 s` on ED Slurm):
- Inspect `surrogate_v8.py:_matern52_and_derivs`, `_reml_primitives`, `_fit_kernel_reml`, and `_reml_fast_diag`:
  1. In `_reml_primitives`: `C_inv = lower.T + lower` allocates a brand-new `m×m` array and `P = C_inv - np.outer(Ci1, Ci1)/denom` allocates another `m×m` array on every L-BFGS-B step; reuse preallocated buffers inside `_REMLWork` and use `scipy.linalg.blas.dsyr` / in-place ops to cut memory-bandwidth overhead!
  2. In `_fit_kernel_reml`: notice `d_tr = 2. * (W.sum(axis=1) @ Z2) - 2. * np.sum(Z * (W @ Z), axis=0)` — use `dsymm` or `W @ Z` with contiguous `Z` and avoid redundant `np.outer(Py, Py)` allocation by reusing a buffer in `_REMLWork`!
  3. In `fit_woodbury_reml_model` (`homoscedastic` -> `K`): when `cols == []` (no variance terms added), `fit_woodbury_reml_model` calls `_reml_fast_diag` AND THEN calls `_reml_primitives` on the EXACT SAME `(K, eta)` — avoid redundant `_matern52_and_derivs` recomputations wherever `(sf, sl, lp)` is unchanged!
  4. Verify in unit tests that `_reml_primitives` and `fit_woodbury_reml_model` remain within `1e-11` / `1e-7` of exact parent formulas!

---

## 4. Part B — Deterministic Sharded `A0.3b` High-Res Regret CLI in `stageA0_verify.py`
Update `s_hetmoo_2026/s_hetmoo_v8/stageA0_verify.py` (keeping all existing flags 100% backward-compatible!) to add clean deterministic sharding for `A0.3b`:
1. `--stage save-snapshots --seed 100 --problem NAME --snapshot-dir DIR`: runs `A11` ONCE at `B=800` (takes ~1–2 min on Slurm!), captures the 5 `FrozenStates` at `FRACTIONS = (0., .25, .50, .75, .95)`, and saves compact inputs (`_reference_inputs` outputs: `menu`, `chosen`, `objective_load`, `v`, `noise`, `corr`, `s.f`, `s.p`, `s.solution.lower`, `s.spent`, `s.score`, `len(s.solution.eligible)`) to `DIR/<problem>_s<seed>_frac<idx>.npz` + metadata `.json`!
   - **HUGE BENEFIT**: Every regret shard loads the pre-saved `frac<idx>.npz` directly in `< 0.1 s` WITHOUT re-running `A11` 80 times!
2. `--stage regret-shard --snapshot-file FILE --scramble-start R0 --scramble-end R1 --out-file OUT.npz [--quick]`:
   - Runs the EXACT SAME `SeedSequence([seed, 3, spent, r])` Sobol draws for `r in range(R0, R1)` and saves `estimates` (`shape (R1-R0, 2, n_actions)` for `2^power` and `2^(power+1)`!) to `OUT.npz`.
   - Also check `solve_robust_pareto_batch` in `pareto_dp_v8.py`: if we can safely accelerate `solve_robust_pareto_batch` (e.g., exact tighter branch-and-bound or faster inner loop for `m <= 30`, verified bit-for-bit `max_err <= 1e-12` against the existing cubic batch solver in unit tests!), do it — even a 3× speedup there makes each shard finish in ~2 min!
3. `--stage merge-regret --snapshot-dir DIR --shard-dir SHARD_DIR --problem NAME --seed 100 --out-json OUT.json [--quick]`:
   - Verifies ALL 5 fractions × ALL `16` scrambles (`0..15`, zero gaps, zero duplicates, matching `spent` and `n_actions`), reconstructs the EXACT SAME `estimates` array as monolithic `reference()`, computes `regret_summary(...)`, and emits the complete per-fraction + final `regret` JSON!
4. Add a unit test verifying that `save-snapshots` + 2× `regret-shard` (`0:4`, `4:8`) + `merge-regret` produces **BIT-FOR-BIT IDENTICAL** (`<= 1e-15`) `regret_summary` output as monolithic `--stage regret --quick`!

---

## 5. Part C — Stage-A1 130-Run Cluster Runner & Certified Gate Analyzer (`runner_v8.py` + `cluster/rpr_hetkg_v8_dev_20261228/`)
Read `s_hetmoo_2026/s_hetmoo_v7_2/runner_v7_2.py` and `s_hetmoo_2026/cluster/fh_hetkg_v7_2_dev_20261227/{build_v7_2_mech_pilot.py, analyze_v7_2_dev_on_hpc.py}` (READ-ONLY!) to match the exact result JSON schema, exact held-out evaluator `evaluate_recommended_set_mc` (and exact physical reference & two-island indicator on `Het-RZDT2`), and exact SHA-256 verification discipline:

1. **`s_hetmoo_2026/s_hetmoo_v8/runner_v8.py`**:
   - Enforces **strict dev-only seed allowlist `DEV_SEEDS = (100, 101, 102, 103, 104)`** (raises `ValueError` on any other seed!).
   - Runs any of the 5 Stage-A1 arms (`A00`, `A10`, `A01`, `A11`, `A11-Commit`) on any benchmark/budget (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2`, plus any problem from `s_hetmoo_v2.runner_v2._build_problem` for Stage A2 readiness!).
   - Uses the EXACT unmodified `s_hetmoo_v2.runner_v2.evaluate_recommended_set_mc` held-out evaluator (`n_eval_mc=1000` / exact same signature as `runner_v7_2.py`), logs exact `true_hv`, `u_beta` (both full and fallback-zeroed!), `cvr` (exact rational `n_viol / n_rec`!), `both_islands` (`Het-RZDT2`), `wall_time_sec`, `wall_breakdown`, `n_unique_designs`, `total_evals`, `n_init`, `n_seq_explore`, `n_seq_rep`, `n_audits`, `n_admitted`, `fallback`, `cache_rebuilds`, `fit_nonconverged_count`, `expert_logloss_G/T/agg`, `pruning_rate`, `selected_basis`, AND **`offline_rescore_parent_selector`** (optional offline rescoring of identical paid archive using both Theorem-2 two-cover DP and legacy `SHetKG` `select_bayes_optimal_frontier` to isolate direct terminal-selector effects cleanly, without altering any live trajectory or RNG!).
   - Stamps every result JSON with `v8_source_sha256` computed over all files in `s_hetmoo_v8/`.
   - Supports `--manifest`, `--shard-index`, `--num-shards`, `--out-dir`, `--verify-only` (matching `runner_v7_2.py`).
   - **Also check `A11-Commit` execution semantics in `optimizer_v8.py`**: verify `A11-Commit` executes the EXACT selected `(x, b)` batch of `b` paid simulation draws (capped at remaining budget `B - spent` and pausing for scheduled audits if an audit falls inside? Wait: check `optimizer_v8.py` how `A11-Commit` is implemented right now — make sure `b` is already clipped to `min(b, remaining_before_next_audit)` or executes the exact selected `b` calls respecting exact paid budget `total_evals == B` and exact scheduled audit call numbers, with zero over-budget draws!).

2. **`s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/build_v8_stageA1_pilot.py`**:
   - Generates the **exact 130-run Stage-A1 manifest** (`manifests/stageA1_130_runs.json`):
     - `A00, A10, A01, A11` × 6 cells (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2` × `{300, 800}`) × 5 dev seeds (`100..104`) = `120` runs
     - `A11-Commit` × 2 `B=800` operational cells (`ED-Staff-24`, `Microgrid-BESS-24`) × 5 dev seeds (`100..104`) = `10` runs
     - Total = **130 runs**!
   - Also emits a 1-item canary manifest (`ED-Staff-24 B=300 s=100 A11`) and `16`-shard Slurm JSONL spec strictly targeting `allowed_nodes: ["slurm_node001", "slurm_node003", "slurm_node004", "slurm_node005"]` (NEVER direct non-Slurm nodes!).

3. **`s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/analyze_v8_dev_on_hpc.py`**:
   - Merges the 130 new `v8` runs + verifies and loads the 180 frozen reference runs (`SHetKG` + 5 externals on the same 6 cells × seeds `100..104` from the frozen v7.2/v3 dev archives on HPC, verifying `310/310` complete valid receipts with 0 support/admission/receipt errors!).
   - Evaluates **`A11` (SOLE PRESPECIFIED FLAGSHIP — ZERO retrospective arm substitution!)** against **EVERY EXACT UNROUNDED STAGE-A1 THRESHOLD** from `FH_HetKG_R15_Verdict.md` §6:
     - `ED-300`: `HV >= 0.52786474`, `U > 0.20890349`, `CVR < 0.37777778`
     - `ED-800`: `HV > 0.61760256`, `U > 0.25832843`, `CVR < 0.15079365` (strict unrounded mean HV > parent!)
     - `MG-300`: `HV >= 0.00567853`, `U > 0.00211190`, `CVR < 0.44`
     - `MG-800`: `HV > 0.01714441`, `U > 0.011412998`, `CVR < 0.04` (strict unrounded mean HV > parent!)
     - `RZ-300`: `HV >= 0.98`, `U > 0.50052422`, `CVR == 0.0`, `5/5` both islands, mean paired HV loss `<= 0.01` on parent-success seeds (`s101..104`)
     - `RZ-800`: `HV >= 0.99`, `U > 0.49804382`, `CVR == 0.0`, `5/5` both islands, mean paired HV loss `<= 0.01` on parent-success seeds (`s101..104`)
     - Operational `B=800` vs `A11-Commit`: positive mean HV and `U`, CVR no higher, **all 5 LOO paired `U` differences positive** vs BOTH `A11-Commit` AND parent `SHetKG` at BOTH `ED-800` and `MG-800`!
     - Zero operational full-arm terminal fallbacks (`fallback == False` on all 20 ops runs of `A11`); report both full `U` and fallback-zeroed `U`.
     - Mechanism contrasts: `A11 - A10 > 0` on `RZ` `U` at BOTH `300` and `800`, and `A11 - A10 >= 0` on `ED-800` and `MG-800` `U`.
     - Runtime & integrity: `A11` pooled `B=800` mean `< 100.0 s` (also report `p95`, count `> 250 s`, and `60 s` stretch honestly), `0` support failures, `0` nonconverged fits, `0` cache fallbacks, `0` incomplete receipts, plus complete 2×2 factorial (`A00, A10, A01, A11`) & offline terminal-rescore tables!
   - Outputs both `stageA1_certified_summary.json` and readable `stageA1_certified_summary.md` with explicit `STAGE_A1_SURVIVAL_VERDICT: PASS | FAIL`.

---

## 6. Mandatory Local Verification Before Completing
1. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings** (including new tests for Fixes A–E, sharded regret exact parity, `runner_v8.py` dev-seed allowlist & 1-run smoke test, and `build_v8_stageA1_pilot.py` 130-run manifest count!).
2. Run local `B=300` AND `B=800` profiles (`stageA0_verify.py --stage profile --seed 100 --problem NAME`, 1 BLAS thread) for `Microgrid-BESS-24`, `ED-Staff-24`, and `Het-RZDT2` and compare Pass 2 -> Pass 3 -> Pass 4 side-by-side!
3. Verify **`0/20` protected directories** modified (`git diff --stat HEAD` empty across all 20 dirs).
4. Write `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_pass4_report.md` with complete timings, pruning stats, test count, and protected-tree verification.

Reply in English. Be exact, rigorous, and zero-cheating.
