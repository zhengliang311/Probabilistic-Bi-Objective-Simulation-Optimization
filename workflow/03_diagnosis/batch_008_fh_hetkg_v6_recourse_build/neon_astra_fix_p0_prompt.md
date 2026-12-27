# Neon Surgical Harness Fix Prompt — Round 8 Audit P0 Resolution (`P0-A`, `P0-B`, `P0-C`, `P1-B`, `P1-C`)

## Objective
Fix all three blocking P0 findings (`P0-A`, `P0-B`, `P0-C`) plus two crisp numerical/reporting P1s (`P1-B`, `P1-C`) reported in the independent read-only audit (`workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/02_codex_audit.md`), add regression tests reproducing every audit counterexample, refresh `build_v6_dev_pilot.py` / `SOURCE_MANIFEST_SHA256.json`, and pass 100% of `pytest`.

Read `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/02_codex_audit.md` carefully before editing.

## Strict File Whitelist & Protected Directory Ban
- **Edit ONLY**:
  - `s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py`
  - `s_hetmoo_2026/s_hetmoo_v6/allocation_v6.py`
  - `s_hetmoo_2026/s_hetmoo_v6/optimizer_v6.py`
  - `s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py`
  - `s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/analyze_v6_dev_on_hpc.py`
  - Regenerated files from `python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py`
  - `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md` (append P0-fix verification section)
- **ZERO edits** to ANY of the 12 protected directories. Do NOT commit or push git.

---

## Exact Required Fixes

### 1. `P0-A` — Rare-Event Conditional Recourse Log-Domain Scale Preservation (`allocation_v6.py`)
- Problem: When `plan.log_shift < 0` (tiny empty-front gains, e.g. `-16143`), `resolve_probe_continuation()` and `probe_value()` subtracted `plan.log_shift`, so conditional log gains (`-18520`) gave `exp(-2377) = 0.0` across all durations `b = 1..h`, causing `argmax()` to pick `b = 1` instead of `b = 8`!
- Fix:
  - Add a clean `_conditional_log(job, objective, margin)` helper for empty physical fronts (`L0 == 0` and `len(job.front_minus_j) == 0`) returning exact `log_gains` without premature `exp(log_g - plan.log_shift)` underflow.
  - In `resolve_probe_continuation(plan, z_obs)`:
    - When `plan.log_shift != 0` (empty physical front with log-shifted portfolio):
      - Compute `log_gains = _conditional_log(plan.j_state, z[None, :2], z[2:])[0]` (length `h`).
      - Compute exact `log_outside = np.where(plan.F_minus_j[h-1::-1] > 0, np.log(plan.F_minus_j[h-1::-1]) + plan.log_shift, -np.inf)` (length `h`), and exact `log_rivals = np.where(plan.rivals_G[:, :h] > 0, np.log(plan.rivals_G[:, :h]) + plan.log_shift, -np.inf)`.
      - Choose ONE common branch shift `branch_shift = max(float(np.max(log_gains)), float(np.max(log_outside)))` (if finite; else `0.0`), so `max` of shifted `gains` and shifted `outside` is `1.0` (`exp(0)`) with ZERO underflow!
      - Evaluate `gains_s = np.exp(log_gains - branch_shift)`, `outside_s = np.exp(log_outside - branch_shift)`, `W_s = gains_s + outside_s`, `b = int(W_s.argmax()) + 1`, and shifted branchwise LP upper bound `upper_s = gains_s[0] + lp_dual_bound(np.vstack((gains_s - gains_s[0], np.exp(log_rivals - branch_shift))), h - 1)`.
      - Return `Continuation` with exact `block = b`, `released = h - b`, physical `branch_lp_gap / upper / value / gains` (0.0 if `branch_shift < -700`, finite and non-negative), PLUS explicit log-scale diagnostics `log_shift = branch_shift`, `log_value = branch_shift + np.log(max(W_s[b-1], 1e-300))`, `log_upper = branch_shift + np.log(max(upper_s, 1e-300))` so positive rare values are NEVER erased!
  - Similarly in `probe_value(state, G_j, F_minus_j, shift)`: when `shift != 0` and all conditional draws underflow relative to `shift`, preserve exact analytic control variate cleanly without `NaN`/`inf` (`W[:, b0]` and `W.max(axis=1)` computed on a safe local shift if needed, still guaranteeing `Q >= static[b0]`).
  - **Regression test**: Reproduce the exact audit witness (`f=(3, 0.8), v1=0.004, pi=0.6`, competing zero-area opening, `h=8`, `z=(0, 0, 0)` plus two nonzero probes) and assert `resolve_probe_continuation(plan, z).block == 8`, `released == 0`, and exact log values match independent integral calculations!

### 2. `P0-B` — Preserve Representable Interior Admission Probabilities & Extreme Probit Margins (`surrogate_v6.py`)
- Problem: `predict_chance()` clipped `pi` to `[1e-15, 1 - 1e-15]` before `q = ndtri(pi)`, collapsing `pi = 2.21e-28` (`q = -10.99`) and `pi = 3.77e-20` (`q = -9.12`) to identical `-7.94135` and reversing site rankings!
- Fix:
  - In `chance_and_event_probability(mu, h, V, theta, tau, za)` (or companion `chance_log_and_event_probability`), compute BOTH `log_pi = logsumexp(log_w + log_ndtr(z))` AND `log_1m_pi = logsumexp(log_w + log_ndtr(-z))` directly in log-domain over the Gauss-Hermite weights (handling deterministic `vg == 0` via `0.0` / `-np.inf`)!
  - Derive exact probit margin `q` using SciPy's built-in `scipy.special.ndtri_exp` (exact to float64 precision down to `log_pi = -1e100`!):
    - Where `log_pi <= log_1m_pi` (i.e. `pi <= 0.5`): `q = ndtri_exp(log_pi)`
    - Where `log_pi > log_1m_pi` (i.e. `pi > 0.5`): `q = -ndtri_exp(log_1m_pi)`
    - Handle exact boundary `log_pi == -inf` (`pi == 0`) -> `q = -np.inf`, `log_1m_pi == -inf` (`pi == 1`) -> `q = +np.inf`, without clamping interior representable probabilities!
  - Compute `pi = np.exp(log_pi)` (kept in `[0.0, 1.0]`, exact float64 representable probabilities down to `1e-300`, NOT clipped to `1e-15`!).
  - Check all downstream consumers of `(pi, q)` (`allocation_v6.py`, `optimizer_v6.py`, `surrogate_v6.py:correlation`, `cut_resolution`, `empirical_safeguard`): ensure finite `q` when `pi` is interior, and safe handling when `q` is `-np.inf` or `+np.inf` (`np.isfinite(q)` already checked in `_option_log`!).
  - Keep the separately specified clipping on the realized probe innovation `Z_g = ndtri(clip(1 - cdf, 1e-15, 1 - 1e-15))` in `optimizer_v6.py`!
  - **Regression test**: Reproduce the exact audit witness (`pi = 2.21425e-28` vs `3.77366e-20`, identical physical objectives) and assert `q` matches `-10.98669` vs `-9.11950` within `1e-4` and the portfolio selects the strictly better site!

### 3. `P0-C` — Fail-Closed Development-Seed Isolation at Public Optimizer Entry Point (`optimizer_v6.py`)
- Problem: `FHHetKGOptimizer.run(seed)` did not validate `seed` before calling `np.random.SeedSequence(seed)`.
- Fix:
  - Define `DEV_SEEDS = range(100, 105)` in `optimizer_v6.py` (and import it in `runner_v6.py` so there is one single source of truth).
  - At the VERY TOP of `FHHetKGOptimizer.run(self, seed)` — BEFORE constructing `SeedSequence` or touching any RNG or problem simulator — enforce:
    ```python
    if isinstance(seed, bool) or not isinstance(seed, (int, np.integer)) or int(seed) not in DEV_SEEDS:
        raise ValueError("Only development seeds 100 through 104 are allowed")
    ```
  - **Regression test**: Assert `FHHetKGOptimizer(prob, cfg).run(seed)` raises `ValueError` BEFORE `SeedSequence` is called for `seed in (99, 105, True, *range(300, 320))`!

### 4. `P1-B` — Eliminate `t = -30` Ranking Discontinuity in `_log_positive_part` (`allocation_v6.py`)
- Problem: Switching to `1 / (z^2 + 2)` below `z = -30` created a `0.11%` jump reversing `f1 = 1.3000001` vs `1.2999999`.
- Fix: For `z < -25` (where asymptotic series converges to `< 1e-11`!), replace `1 / (z^2 + 2)` with the exact 5-term asymptotic expansion for $\mathbb{E}[(z + Z)_+] / \phi(z) = \frac{1}{z^2}\bigl(1 - \frac{3}{z^2} + \frac{15}{z^4} - \frac{105}{z^6} + \frac{945}{z^8}\bigr)$ (and verify monotonicity and relative continuity `< 1e-10` across `z = -25`, plus exact audit witness `1.2999999` beating `1.3000001`!).

### 5. `P1-C` — Censored `B + 1` Convention for `first_eligible_step_mean` (`analyze_v6_dev_on_hpc.py`)
- Problem: Dropping `None` from `first_eligible_step_mean` biased starvation averages.
- Fix: In `analyze_v6_dev_on_hpc.py:_summarize()`, compute:
  - `row["first_eligible_step_mean"] = float(np.mean([r["first_eligible_step"] if r["first_eligible_step"] is not None else r["budget"] + 1 for r in runs]))` (when any run has the `"first_eligible_step"` key, else `None`), AND
  - `row["first_eligible_step_uncensored_mean"]` over non-`None` values (or `None` if all `None`)!
- **Regression test**: Verify `[100, 200, None, 300, None]` at `B=300` yields `first_eligible_step_mean == 240.4` and `first_eligible_step_uncensored_mean == 200.0`!

---

## Mandatory Post-Fix Verification
1. Run `pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` — MUST pass 100% with 0 warnings!
2. Run `python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` to refresh `SOURCE_MANIFEST_SHA256.json`, `manifests/dev_panel_705.json`, and task JSONLs with the new `V6_SOURCE_SHA256`.
3. Update `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md` with the new pytest output, new `V6_SOURCE_SHA256`, and verified zero diff in all 12 protected directories.
4. Reply concisely in English with pytest count, regression checks confirmed, and new `V6_SOURCE_SHA256`.
