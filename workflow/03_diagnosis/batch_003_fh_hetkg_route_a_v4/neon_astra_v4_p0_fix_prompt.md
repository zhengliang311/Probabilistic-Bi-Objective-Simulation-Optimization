# Neon Surgical Harness — Close All Round-3 Pre-Pilot P0s (`P0-01..P0-04`) and High-Leverage P1s (`P1-01, P1-02, P1-04, P1-05`) in `s_hetmoo_v4/`

**Role**: Primary Coder (`gpt-6.3-astra`, `ultra`, `workspace-write`) under Neon Surgical Harness. Reply strictly in **English**.

Read `workflow/03_diagnosis/batch_003_fh_hetkg_route_a_v4/02_codex_audit.md` completely first. All findings below were reproduced locally and MUST be resolved cleanly while preserving **`B=800` mean wall time `< 120 s`** (strictly `< 150 s`) and **0 edits to any protected file**.

---

## Mandatory P0 Fixes (Blocking)

1. **`P0-01` — Stabilize Online Tilt-Parameter Update (`surrogate_v4.py:686-696`)**:
   - Replace expected Fisher curvature `W = mills(g)*mills(-g)` in the online rank-1 `theta` update with **strictly positive observed probit curvature** for the observed event `s = 1 if y > tau else -1`:
     `mills_s = mills(s * g)`, `W_obs = mills_s * (mills_s + s * g)` (strictly positive everywhere, even for surprising exceedances at `g = -8`!), AND include predictive location uncertainty (`c_att = sd / sqrt(sd^2 + var_mu)` attenuating `g` and `T` identically to LODO probit convolution!) AND damp the step (`step = b * (score / den)`) with backtracking/norm guard so it NEVER reduces the local penalized quadratic+probit objective `log_ndtr(s * g_new) - 0.5 * (delta_theta @ cov_inv @ delta_theta)`!
   - Add a regression test reproducing `g = -8.2` with an unexpected exceedance and asserting bounded parameter displacement, finite slope, SPD covariance, and strictly non-decreasing local penalized objective.

2. **`P0-02` — Coherent Component-Weighted Allocation Resolution (`surrogate_v4.py:711-751`, `block_allocation.py:119-247`)**:
   - Fix `predict_chance` + `whole_block_plan` so a rejected tail model (`w -> 0`) NEVER distorts `rho_b` or option values!
   - Specifically: `predict_chance` returns BOTH the Gaussian-null `(p0, q0, V0, J0, grad0)` and alternative `(p1, q1, V1, J1, grad1)` channels plus component weight `w` (or evaluates exact component-weighted option value `M(b) = (1 - w) * M_null(b) + w * M_alt(b)` directly in `block_allocation.py` using each component's own `(q_c, V_c, J_c, grad_c)`!).
   - Verify numerically in `test_fh_hetkg_v4.py` that when `w -> 0` (`1e-12`), `whole_block_plan` and `opening_scores` match `use_tail_gp=False` (`Gauss`) to `< 1e-8`, and when `w -> 1`, they match pure alternative!

3. **`P0-03` — Strict Variant Config Validation & Immutable Build-ID Receipt Binding (`runner_v4.py`, `analyze_v4_dev_on_hpc.py`, `build_v4_dev_pilot.py`)**:
   - In `runner_v4.py`, emit exact resolved config dict (`tail_mode`, `horizon_mode`, `use_heteroscedastic`, `use_tail_gp`, `allow_replication`, `allow_spectral_basis`, `max_exp_cvr`) AND an immutable `v4_source_sha256` digest of `s_hetmoo_v4/*.py` into every record and `.done.json` receipt. On resume, reject/fail if existing shard records carry a different `v4_source_sha256` or mismatched variant config!
   - In `analyze_v4_dev_on_hpc.py`, validate EVERY v4 record's emitted config dict against the exact expected config for its `method` name AND verify every v4 `.done.json` and record carries the exact current `v4_source_sha256` from `SOURCE_MANIFEST_SHA256.json`. Add a regression test confirming that tampered `tail_mode` or `horizon_mode` records are rejected (`complete = False`).

4. **`P0-04` — Fix `Ordinal.law` & `bin_logprob` `exp(logphi - lp)` Overflow / `NaN` (`surrogate_v4.py:424-475`)**:
   - Local `B=300` runs of `FH-HetKG-Ord` on `ED-Staff-24` and `Microgrid-BESS-24` hit `RuntimeWarning: overflow encountered in exp` and `divide by zero encountered in log` -> `D_v3 = nan`, `D_tl = nan`!
   - Rewrite `bin_logprob(H)` and `Ordinal.law` cleanly in log-space using exact asymptotic tail ratios (`mills(-H)` / `erfcx` for outer bins; stable log-difference `log(Phi(b) - Phi(a))` with asymptotic fallback when `a, b` are both far in the same tail `|a|, |b| > 8` where `exp(logphi - lp)` equals `|a|` asymptotically rather than `0/0`!).
   - Verify in `test_fh_hetkg_v4.py` that `Ordinal.law` and `Ordinal.moments` produce 100% finite, `NaN`-free `lp, score, J, g, grad` even at extreme `H in [-40, +40]` AND that `FH-HetKG-Ord` runs `ED-Staff-24` and `Microgrid-BESS-24` (`B=300, seed=100`) with ZERO RuntimeWarnings and finite `D_v3, D_tl`!

---

## Mandatory High-Impact P1 Fixes (Proven to Unlock Operational Performance)

5. **`P1-01` — Restore Uncentered Nyström Residual Variance in `_eta` and `_field` (`surrogate_v4.py`)**:
   - In `_eta(V, k)` (and `_design`), retain the uncentered whitened norm `b_sq = dot_rows(V + center, V + center)` and add the exact orthogonal conditional residual `tau^2 * max(0., 1. - b_sq)` to variance-field predictive variance (shared across replicates at the same site!).
   - Apply the exact same field-amplitude residual `0.35^2 * max(0., 1. - b_sq)` to `u_delta` in `ConstraintModel` (`tilt` and `ordinal`)!
   - *(Audit confirmed restoring this single term flipped `Microgrid-BESS-24` `prequential_D_var3` from `-42.75` to `+118.68` nats!)*

6. **`P1-02` — Integrate Location & Tail Posterior Uncertainty in `prequential_score_step` (`surrogate_v4.py:632-659`)**:
   - In `ConstraintModel.prequential_score_step`, integrate the conditional tilt likelihood over `(mu, eta, tail_params)` (fast vectorized Gauss–Hermite over `eta` and conditional `mu | y` + `delta` variance) rather than plugging in point estimate `self.theta` after marginalizing `mu`, and apply equivalent predictive integration for `ordinal`!
   - *(Audit confirmed this flipped `Microgrid-BESS-24` `prequential_D_tail` from `+0.14` to `+13.83` nats!)*

7. **`P1-03` & `P1-06` & `P1-07` (Clean Model Consistency)**:
   - `P1-03`: Apply consistent `before_w` weighting in `ordinal` online updates too, and at geometric rebuilds perform 1 fast alternating polish of location/scale under the fitted tilt/ordinal parameters when `weight > 0.1`.
   - `P1-06`: In `fit_kernel`, allow up to `35` iterations on subsequent ARD refits (instead of `20`, only if projected grad > `0.1`, keeping rebuilds fast!).
   - `P1-07`: In `variance_fit` / `_eta`, aggregate predictive mean and variance across all 3 half-normal Gauss–Hermite quadrature amplitude nodes using their normalized posterior weights (including between-node variance), instead of keeping only the single argmax node!

8. **`P1-04` — Remove Lossy Dominance-with-Safety Pruning in `_shortlist` (`block_allocation.py:22-40`)**:
   - Do NOT drop dominated eligible points before `_pair_dp` (only deduplicate exact `(f_1, f_2)` ties keeping highest `pi`, and apply the explicit `48`-point shortlist cap prioritizing Pareto + high-confidence backups + extremes + boundary coverage so `_pair_dp` itself enforces antichain optimality!).
   - Add the exact `(0.10, 0.10), (0.11, 0.20), (0.20, 0.11)` at `pi = 0.8` regression test asserting `select_two_cover_frontier` selects `{(0.11, 0.20), (0.20, 0.11)}` with utility `0.6432` (NOT `0.162`!).

9. **`P1-05` & `P2-02` — Full Dyadic Horizon Grid Through `H` & Clean Diagnostics (`block_allocation.py`, `optimizer_v4.py`, `runner_v4.py`)**:
   - Restore `block_grid(H)` to `{0, 1, 2, 4, 8, ..., 2^{floor(log2 H)}, H}` (removing the artificial `32` cap, matching `ROADMAP.md`!).
   - Fix `P2-02`: separate `empty_risk_cap` (True ONLY when eligible `pi >= 0.75` points existed inside `hv_ref` yet Risk01 excluded all subsets!) from `no_eligible_in_box`, and log `eligible` vs `admitted` cleanly.
   - Fix `P2-01`: keep `FixedStage` lock rebuild clean without discarding post-init variance comparison.

---

## File Whitelist & Verification Before Returning
- ONLY edit files inside `s_hetmoo_2026/s_hetmoo_v4/` and `s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/`. **ZERO edits to any protected directory or `s_hetmoo_v3/`.**
- Run `pytest s_hetmoo_2026/s_hetmoo_v4/test_fh_hetkg_v4.py -q` (must pass 100%, including ALL new regression tests for `P0-01..P0-04`, `P1-01`, `P1-02`, `P1-04`, `P1-05` AND `B=800` mean wall time `< 150 s`, target `< 120 s`!).
- Verify `FH-HetKG` and `FH-HetKG-Ord` on `ED-Staff-24` and `Microgrid-BESS-24` (`B=300, seed=100`) run with ZERO warnings and ZERO NaNs.
- Regenerate `s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/source_bundle_fh_hetkg_v4_dev.tar.gz` and `SOURCE_MANIFEST_SHA256.json` via `python s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/build_v4_dev_pilot.py`.
