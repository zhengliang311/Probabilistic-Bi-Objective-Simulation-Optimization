# Neon Surgical Harness Prompt — Stage-1 Cycle-2 Final Closure (`s_hetmoo_2026/s_hetmoo_scap/`)

You are Codex (`gpt-6.3-astra`, effort `ultra`, `workspace-write`) executing **Cycle 2 (final Stage-1 closure)** under Neon's Surgical Harness Contract.

## 1. Context & Objective
An independent read-only forensic re-audit (`workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/02_codex_audit_signoff.md`) plus Neon's live `Microgrid-BESS-24` diagnostic verified that Cycle 1 resolved 6/8 original P0s and 4/7 P1s, leaving **exactly 3 open Codex P0s + 1 Neon-discovered `Event`/init numerical P0 + 3 open Codex P1s + 1 minor `Plan.compare` sequence polish**.

Your mission: close **ALL 8 items** surgically in ONE clean pass, add targeted regression tests for every single counterexample, pass the entire `pytest -W error` suite, keep total core physical LOC (all 5 non-test `.py` files including `__init__.py`) **strictly `<= 1,100`**, and touch ZERO files outside `s_hetmoo_2026/s_hetmoo_scap/`.

## 2. Strict File Whitelist & Anti-Drift Ban
- **PERMITTED TO EDIT ONLY**:
  - `s_hetmoo_2026/s_hetmoo_scap/__init__.py`
  - `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py`
  - `s_hetmoo_2026/s_hetmoo_scap/variance_event.py`
  - `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py`
  - `s_hetmoo_2026/s_hetmoo_scap/runner.py`
  - `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`
- **STRICTLY FORBIDDEN**: Editing ANY other file in the repository (zero edits to `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_cov/`, `workflow/`, etc.). Never touch seeds `300..319`. Never add problem-name branches or oracle leakage.

## 3. Exact Defect Specifications to Close

### Defect 1 — `P0-2`: Seal `NoCrossSiteVar` deterministic-channel revocation leakage
- **Root cause**: `Archive.add` updates `archive.deterministic` using all blocks (including discretionary pairs), and `MeanModel.fit` (`mean_proposals.py:123`) & `MeanModel.predict` (`mean_proposals.py:207-208`) read `archive.deterministic`. Thus a discretionary pair at site A with spread `0` vs `±0.5` toggles `archive.deterministic`, flipping site B's feasibility score (`0.999999` vs `0.500002`) across all routes A/B/C.
- **Required fix**:
  1. In `Variance.fit()` (`variance_event.py`), compute `self.zero` strictly from the clean history (`t` after `local_only` filtering and `source.S`) BEFORE zeroing `self.T[:, self.zero] = 0.` (and `self.clean.T[:, self.zero] = 0.`).
  2. In `MeanModel.fit(archive, v, refresh=True, det=None)` (`mean_proposals.py`), accept optional `det=None` (defaulting to `archive.deterministic`), store `self.det = np.asarray(archive.deterministic if det is None else det, bool)`, and use `self.det` in BOTH `MeanModel.fit` (`v = np.where(self.det, 0., np.maximum(v, 1e-12))`) and `MeanModel.predict` (`mean[np.ix_(old, self.det)] = A.ybar[np.ix_(i, self.det)]`).
  3. In `runner.py`, pass `det=var.zero` into every `model.fit(...)` call (including `partial()` and `screen.fit(...)`).
- **Required regression test**: Replay the 30-call init + discretionary pair at site A (spread `0` vs `±0.5`) with identical block means, counts, and exceedance indicators, and site B at the event threshold; assert bitwise-identical feasibility score and DP eligibility at site B across all three routes `A`, `B`, `C`.

### Defect 2 — `P0-6`: Preserve all projected replacement nominations through `_propose()`
- **Root cause**: `Variance._nominate` merges accepted tree split axes (`splits`) with projected replacement nominations (`new`) into `self.axes[o]` truncated to length 4. On a 5D binary cube with accepted split `0`, projected `new = [1, 2, 3, 4]` gets truncated to `[0, 1, 2, 3]`, dropping axis `4` even when axis `4` is the only viable split at node 3.
- **Required fix**:
  1. Keep `self.axes[o]` (at most 4 active model/smooth axes) AND store `self.nominated[o]` (the up to 4 projected replacement nominations from `nominate(U, s, I, Z=Z)`, completely uncrowded by accepted splits).
  2. In `_screen()` / `_propose()`, screen candidate splits over `list(dict.fromkeys([*self.axes[o], *self.nominated[o]]))` (keeping accepted splits available for second-level quartile cuts while guaranteeing NONE of the top-4 projected replacement nominations are dropped).
- **Required regression test**: Add Codex's exact 5D binary-cube counterexample with accepted split `0` where only axis `4` gives a viable split at node 3, and verify `_propose()` produces the viable pending split on axis `4` at node 3 (and update `test_nuisance_span_and_incumbent_split_in_production` accordingly).

### Defect 3 — `NEW P0-A`: Seal `NoCrossSiteVar` mean-information planning leakage
- **Root cause**: `Policy.choose()` (`acquisition_report.py:248, 255-258`) passes `v = var.predict(U, ids)[:, 2]` (which includes site A's local discretionary pair contrast) as `Plan.noise`, so `Plan.state()` (`M = condition(self.M, (n + 2*b) / self.noise)`) propagates site A's discretionary pair spread into site B's planned mean variance.
- **Required fix**:
  1. In `Policy.choose()`, compute `shared_noise = var.shared.predict(U, ids)` alongside `noise = var.predict(U, ids)`.
  2. Pass `shared_noise[:, 2].clip(1e-12)` as the `noise` argument into `Plan(...)` (for mean-information updates, matching `runner.py:124`), and use `shared_noise[:, o]` in `objective_kg`. Keep site-local `v = noise[:, 2]` ONLY for each site's own local margin `g` and local `tangent` (which cannot propagate cross-site because `Plan.L` is diagonal when `local_only=True`).
  3. Notice that when `local_only=False`, `var.shared is var`, leaving standard `SCAP-A/B/C` completely unchanged.
- **Required regression test**: Capture the actual `Plan` built by `Policy.choose()` under `SCAP-A-NoCrossSiteVar` with pair spread `±0.5` vs `±9` at site A; assert `Plan.noise[A]` is identical (`1.0`) and planned mean variance at site B after another pair at A is bitwise identical.

### Defect 4 — `NEW P0-B`: Seal `Event` logistic margin blowup (`z = 550,000`), init-phase scale freeze, and zero-slope shrinkage
- **Root cause (discovered on `Microgrid-BESS-24`)**:
  1. During `init` (`t < 30`), if the first 3-rep block hits a clamped plateau (e.g., `g = [3.10, 3.10, 3.10]`, `T_2 = 0`), `Variance` sets `root[2] = 1e-12` (`sigma = 1e-6`), and `MeanModel.fit` freezes `self.scale[2] = 1e-5` on `len(U) == 1` until `t = 30`.
  2. `Event._scores` computes unclipped `(tau - mu) / sqrt(v)` omitting GP mean uncertainty `sd`, injecting `z = +550,000` at `step=3` and `z = +11` on uncertain unvisited sites (`tg = 0.20`), which collapses the ridge-logistic slope `beta[1]` to `-0.037` (nearly flat), crushing `p` to `0.001` across 95 truly feasible sites!
  3. Moreover, centering the ridge prior at `beta = [0, 0]` shrinks the slope toward a constant unconditional frequency (`beta[1] = 0`) instead of the Gaussian margin slope.
- **Required fix**:
  1. In `MeanModel.fit()` (`mean_proposals.py`), set `refresh = refresh or not hasattr(self, "P") or len(U) <= 6` so response scale is refreshed across the initial 6 triplicates (negligible <=6x6 Cholesky cost) instead of freezing on a single site.
  2. In `Event` (`variance_event.py`):
     - Center the strictly convex $L_2$ ridge prior on the Gaussian-margin baseline `PRIOR_BETA = np.array([0., -1.7])` (i.e., `self.beta = PRIOR_BETA.copy()`, penalty `0.5 * ||b - PRIOR_BETA||^2`, gradient `X.T @ (p - y) + (b - PRIOR_BETA)`, Hessian `(X.T * (p*(1-p))) @ X + I_2`).
     - In `Event._scores()`, compute the bounded pre-observation predictive standardized margin:
       `v = np.maximum(1e-12, var.predict(U, ids)[:, 2])`
       `z = np.clip((self.tau - mu) / np.maximum(np.sqrt(v + sd**2), 1e-6), -6., 6.)`
       `rows = np.column_stack([np.ones(len(U)), z])`
       (Note: `sqrt(v + sd**2)` aligns single-call predictive covariate `tt` with `gaussian()`'s exact predictive std `sqrt(V + s^2)`, and `[-6, 6]` eliminates `z = 550,000` leverage explosions cleanly!)
- **Required regression tests**:
  - Update existing `Event` unit tests (`test_prequential_expert_weights_and_frozen_rows`, `test_event_after_discretionary_pair_and_singleton`) to match the exact bounded predictive covariate `clip((tau - mu) / max(sqrt(v + sd**2), 1e-6), -6, 6)` and verify the exact prequential mixture identity `mix_loss <= min(loss) + log(2)` still holds to `1e-12`.
  - Add a new regression test reproducing the clamped-plateau init (`g = [3.10, 3.10, 3.10]`) on `Microgrid-BESS-24`-style data and verifying: (a) every `action["feature"][1]` satisfies `|z| <= 6.0`, (b) `MeanModel.scale` updates across the first 6 sites rather than staying stuck at `1e-5`, and (c) on `Microgrid-BESS-24` `B=500`, `SCAP-A` (`seed=100`, `n_oos=100`) recovers non-empty feasible recommendations (`n_rep >= 1`, `hv > 0.01`, `u_cov > 0`).

### Defect 5 — `P1-1`: Eliminate 52x cached Schur-complement precision drift on clustered deterministic channels
- **Root cause**: `mean_proposals.py:141-151` accepts incremental Schur updates with `t > 1e-8 * max(1., diag)`, allowing catastrophic cancellation on near-collinear deterministic channels (52x LODO variance error on clustered deterministic seed 104, call 33).
- **Required fix**:
  1. Tighten incremental acceptance guards in `MeanModel.fit()`:
     - For Schur border update: require `t > (1e-4 if d[-1, o] > 0 else 1e-3) * max(1., diag)` AND check `updated.diagonal().max() <= 1e6 / max(1e-12, self.scale[o]**2)` (or check directly against fresh Cholesky fallback whenever `d[-1, o] == 0` and `t <= 1e-3 * max(1., diag)`).
     - For Woodbury diagonal update: require `denom > 1e-4` and `abs(change[i]) * P[i, i] < 1e4`.
     - Verify directly on Codex's clustered deterministic fixture across ALL approved dev seeds `100..104` (including seed 104 call 33!) that cached LODO variance matches fresh Cholesky within `rtol=1e-4` (and `atol=1e-12`)!
- **Required regression test**: Extend the clustered deterministic test to cover seeds `100..104` (specifically exercising seed 104 call 33) and verify `rtol <= 1e-4` against fresh Cholesky.

### Defect 6 — `P1-2`: High-accuracy quadrature for BOTH IG (`Route A`) and shifted lognormal (`Routes B/C`)
- **Root cause**: Codex found two boundary-crossing quadrature errors:
  - `IG(2, 1)`, margin `1.68`, latent SD `0.02`: got `0.748415` vs exact `0.750832` (crosses `0.75`!).
  - `Route B` shifted lognormal, margin `6.30`, latent SD `0.60`: got `0.753962` vs exact `0.744678` (crosses `0.75`!).
- **Required fix**:
  1. Increase Gauss-Hermite order (`GH, GW`) from `21` to `64`.
  2. In `Variance.quadrature()` (`variance_event.py`), when `hasattr(c, "nodes")` (`Route A` IG channel), ALSO pass the exact IG parameters `(a, b, offset, scale)` (where `V = offset + scale * V_IG`, `offset = T/(K+16)`, `scale = 16/(K+16)`, `a = 1 + (K_leaf + 2)/2`, `b = (T_leaf + 2*root)/2`) to `gaussian()`.
  3. In `gaussian()`, for IG channels, integrate over the smooth latent mean $\mu_3 = \hat\mu_3 + s \cdot \text{GH}$ using the **exact closed-form IG CDF** `scipy.special.gammaincc(a, b / v_max)` whenever `s` is smaller than the IG scale (or unconditionally when `s > 0` and `scale > 0`: check accuracy across both tiny `s = 0.02` and large `s = 1.0`!). Specifically, given $\mu_3$, feasibility holds iff $V_{\mathrm{IG}} \le v_{\max} = ((\max(\tau - \mu_3, 0)/z)^2 - \text{offset})/\text{scale}$, which has exact probability `gammaincc(a, b / v_max)` for `v_max > 0` and `0` otherwise!
  4. For shifted lognormal (`Routes B/C`), use `64`-node `GH, GW` and tighten the switching threshold from `z*spread*v > 2*s*np.sqrt(v+offset)` to `z*spread*v > s*np.sqrt(v+offset)`.
- **Required regression tests**: Add BOTH exact Codex boundary counterexamples (`IG(2, 1)`, margin `1.68`, SD `0.02` -> exact `0.750832` within `1e-4`, strictly `> 0.75`; and `Route B` shifted lognormal, margin `6.30`, SD `0.60` -> exact `0.744678` within `1e-4`, strictly `< 0.75`) plus existing quadrature tests!

### Defect 7 — `P1-7`: Unconfound `FixedStage` repeat stage (use `Plan.greedy(..., repeats_only=True)`)
- **Root cause**: `acquisition_report.py:229-231` substituted a separate heuristic (`front[0]`) during `FixedStage` Stage 2 instead of optimizing the same `Plan` convex objective restricted to repeats.
- **Required fix**:
  1. Remove lines 229-231 in `Policy.choose()`.
  2. Extend `Plan.greedy(H, retained=(), openings_only=False, repeats_only=False)`:
     - When `repeats_only=True`, mask `gains[~opened] = -np.inf` and `pairs[~opened] = -np.inf` (and if `not self.paid.any()`, fall back to `openings_only=True`), compute the matching dual lower bound restricted to `self.paid`, and pick `first` among `plan` (no `fresh` openings exist).
  3. In `Policy.choose()`, when `self.fixed`:
     - If `not final_stage`: `plan, gap = opt.greedy(H, openings_only=True)` -> return `X[plan[0]], 1, dict(conv_gap=gap, slate_size=m)`.
     - If `final_stage`: `plan, gap = opt.greedy(H, repeats_only=True)` -> return `X[plan[0] % m], int(1 + plan[0] // m), dict(conv_gap=gap, slate_size=m)` (pure Stage-2 repeat optimization under the EXACT same convex coverage-loss objective!).
- **Required regression test**: Verify that during `FixedStage` Stage 2 (`final_stage=True`), `Policy.choose()` calls `Plan.greedy(..., repeats_only=True)`, never opens a new design, and selects the exact site maximizing the `Plan` convex reduction rather than blindly repeating `front[0]` when another visited site has strictly larger convex coverage-loss reduction.

### Defect 8 — `P0-3*` & `Raw` active-kernel explicit regression
- In `Plan.compare()` (`acquisition_report.py:190-200`), preserve the exact literal input list `plan` when `flip=False` (`suffix = list(plan[1:])`, and `return (opposite + suffix if flip else list(plan)), gains, flip`), so `[0, 4, 2]` stays `[0, 4, 2]` under `tiny_plan().greedy(4)` with RNG seed 6 when `flip=False`.
- Add explicit regression tests for: (a) `Plan.compare()` literal sequence preservation on `tiny_plan().greedy(4)` seed 6, and (b) `MeanModel(..., disable_compression=True)` (`Raw`) evaluating ONLY the 12 isotropic candidates (excluding active-subspace kernel).

## 4. Mandatory Verification Commands (Execute ALL Before Reporting!)
1. Full pytest with warnings as errors:
   `pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`
2. Verify core physical LOC (`__init__.py`, `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, `runner.py`) is **strictly `<= 1,100`**.
3. Verify `git diff --name-only HEAD` shows ZERO modifications outside `s_hetmoo_2026/s_hetmoo_scap/` (excluding the 3 pre-existing `workflow/*.json`/`ROADMAP.md` state files).
4. Run quick single-threaded sanity check on `Het-RZDT2 B=800`, `HD-Nonlin-20 B=800`, `ED-Staff-24 B=300`, and `Microgrid-BESS-24 B=500` (`SCAP-A`, `seed=100`, `n_oos=200` for ops) and report wall time + HV + CVR + `U_cov`!

Reply in **English** with a concise item-by-item table of fixes, exact LOC count, exact pytest summary, and sanity-check metrics.
