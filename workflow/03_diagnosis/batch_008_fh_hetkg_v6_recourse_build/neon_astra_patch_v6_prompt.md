# Neon Surgical Harness Patch Prompt — Round 8 (`s_hetmoo_v6` Two Critical Surrogate Fixes)

## Context & Verified Root Causes
Neon's pre-cluster forensic check on `s_hetmoo_v6/` (build `98e7dcf468...`) caught and verified two clean mathematical root causes via in-memory tests:
1. **Degenerate `sf = sl = exp(-12)` GP Collapse on Noisy 24D `Microgrid-BESS-24`**:
   - In `surrogate_v6.py:fit_kernel()`, `p[0] = log(sf)` and `p[1] = log(sl)` had NO prior penalty and lower bound `-12`. On noisy 24D `Microgrid`, `stationary_fit` pushed all 3 GPs to `sf = sl = exp(-12) = 6.14e-6` on `fit#0`, where `g0 = O(sf) ~ 6e-6 <= 1e-3` permanently trapped `last_qualified_params` in a flat zero-signal predictor (`f = (1.063, 0.906)`, `pi = 1e-15` everywhere!).
   - **Verified Fix**: Add the exact standard weak log-normal amplitude prior (identical to `SHetKG`'s `s_hetmoo_v2/woodbury_reml.py:565` in standardized `unit = 1` coordinates):
     `prior_amp = 0.5 * ((p[0] / 3.0) ** 2 + ((p[1] + 2.5) / 3.5) ** 2)`
     with exact analytic gradient updates `g0 -= p[0] / 9.0`, `g1 -= (p[1] + 2.5) / 12.25`, and bounds `limits = [(-5.5, 4.0), (-8.5, 3.0), (LOW - 4.0, HIGH + 4.0)]` (clipping initial `params[0], params[1]` into bounds).
   - Verified effect on `Microgrid B=500 s=101, 103`: GP signal variance recovers from `6e-6` to `0.312 / 0.552`, `s=103` reaches `fe=36, n_eligible=123, n_admitted=1, exc=0`, `s=101` reaches `fe=460, n_eligible=3, n_admitted=1, exc=0`!
2. **Missing Location-Uncertainty Marginalization on `ConstraintModel` Gaussian States (`not state.tail`)**:
   - In `surrogate_v6.py:observation_info()` (`line 766`) and `assimilate()` (`line 800`), the exact Gaussian marginal variance factor `fraction = sd^2 / (V[0,0,0] + sd^2)` was gated by `if state.objective:`, omitting `ConstraintModel`'s pure Gaussian shadow states (`gauss_states[0], gauss_states[1]`, where `not state.tail` is True and $\mu \perp h$ holds identically!).
   - As a result, `gauss_states[1]` blew up on fresh low-noise `HD-Spectral-30` sites (`e^2 ~ 400`), flipping `D_var < 0` -> `active_var = 0` (`ntrend = 0`, `RMSE = 1.23, 1.40`) and producing spurious `D_tail = +3.88` on pure Gaussian problems!
   - **Verified Fix**: Replace `if state.objective:` with `if not state.tail:` in BOTH `observation_info()` and `assimilate()` (you may also remove the now-unused `self.objective` attribute on `State`).
   - Verified effect on `HD-Spectral-30 B=500` across ALL 5 dev seeds `100..104`: `FH-HetKG` physical `logvar3_rmse` plunged from `0.743` to **`0.16844`** (`0.3034, 0.2025, 0.1360, 0.1080, 0.0923`, 5/5 `spectral`, 5/5 `active_var=1`, 5/5 exact `ntrend=3`, 3/5 automatically switching OFF tilt on pure Gaussian)!

---

## Strict File Whitelist & Protected Directory Ban
- **Edit ONLY**:
  - `s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py`
  - `s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py`
  - Regenerated outputs of `python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` (`SOURCE_MANIFEST_SHA256.json`, `manifests/dev_panel_705.json`, `dev_panel_45_tasks.jsonl`, `dev_canary_1_task.jsonl`)
  - `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md` (append/update with patched verification outputs)
- **ZERO edits** to ANY protected directory (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`). Do NOT commit or push git.

---

## Required Tasks & Verification
1. Apply Fix 1 and Fix 2 cleanly in `s_hetmoo_2026/s_hetmoo_v6/surrogate_v6.py`.
2. Add targeted unit tests in `s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py`:
   - Verify `fit_kernel` objective & analytic gradient (including the weak amplitude prior on `log(sf)` and `log(sl)`) against finite differences to `< 1e-8`, and verify amplitude stays strictly away from `exp(-12)` collapse on pure-noise standardized data!
   - Verify `ConstraintModel` Gaussian state (`not state.tail`) uses the exact marginal variance score/Fisher `fraction = sd^2 / (V[0,0,0] + sd^2)` and matches predicted vs delivered covariance to `< 1e-12` (just like `ResponseGP`)!
3. Run `pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` (MUST pass 100%, 0 warnings!).
4. Run `python -B s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/build_v6_dev_pilot.py` and verify 705 runs, 45 shards, 56/56 frozen hashes, and new `V6_SOURCE_SHA256`.
5. Run quick single-threaded `B=800` timing verification on `seed 100` (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2`) confirming pooled mean `< 100 s`, plus `Microgrid-BESS-24 B=800 s=101, 103` starvation check (confirming `first_eligible_step`, `n_eligible`, `n_admitted`, `inference_exception_count`).
6. Update `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md` with the new verbatim outputs and `V6_SOURCE_SHA256`, and verify `git status --short` shows ZERO modifications in any protected directory.
7. Reply concisely in English with pytest result, timing, starvation check, and new `V6_SOURCE_SHA256`.
