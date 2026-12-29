# Neon Surgical Harness Prompt — Round 17 Cycle-1 Repair (`P0-01`, `P1-01..P1-04`, `P2-01..P2-02`)

You are implementing a targeted, surgical repair in `s_hetmoo_2026/s_hetmoo_cov/` following the independent `read-only` forensic audit (`workflow/03_diagnosis/batch_017_option1_structural_or_charter_and_audit/02_codex_audit.md`).
Reply concisely in **English**.

## Strict File Whitelist (ZERO edits outside these 4 files!)
- `s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py`
- `s_hetmoo_2026/s_hetmoo_cov/_coverage_dp_c.py`
- `s_hetmoo_2026/s_hetmoo_cov/offline_studies.py`
- `s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py`

Do NOT touch ANY of the 22 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v8/`, `cluster/*dev*`), `StructuralOR.lean`, or `workflow/ROADMAP.md`.

## Exact Required Fixes

### 1. `P0-01` — Normalize `beta_risk` to Python `float` before arithmetic (`coverage_dp.py` & `_coverage_dp_c.py`)
- In `coverage_dp.py` `_inputs(f_norm, data, beta_risk, dtype=float)`:
  Convert `beta = float(beta_risk)` (validate `np.isfinite(beta)` and `0.0 < beta <= 1.0`) and return `f, values, beta` (or normalize in every public entry point: `realized_utilities`, `evaluate_sharp_w`, `solve_coverage_cubic_ref`, `solve_coverage_all_deletions`, `evaluate_neutral_l2`, `solve_neutral_l2`). Ensure ALL subsequent arithmetic (`1. - beta`, `(p - (1. - beta)) / beta`, `(1. - beta) / beta`) uses Python `float` (`float64`), NEVER a `np.float32` scalar!
- In `_coverage_dp_c.py` `_solve(f_batch, p_batch, beta_risk, two_cover)`:
  Convert `beta = float(beta_risk)` (validate `np.isfinite(beta)` and `0.0 < beta <= 1.0`) before passing to both the native C function `batch(...)` and the Python fallback.
- Add the exact reproduced regression case (`f = [[0., 0.]]`, `p = [1.]`, `beta_risk = np.float32(.15)`) AND `np.float32(.25)`, `np.float32(.17)` to `test_s_hetmoo_cov.py`, verifying Python == Native C within `<= 1e-13` (and exact `1.0` for `f=[[0.,0.]], p=[1.], beta=np.float32(.15)`!).

### 2. `P1-01` — Out-of-reference filtering in `evaluate_neutral_l2` (`coverage_dp.py:257-268`)
- In `evaluate_neutral_l2(f_norm, p, indices, beta_risk=0.25)`:
  After `ids = np.asarray(list(indices), dtype=np.intp)`, filter `ids = ids[np.all(f[ids] < 1., axis=1)]` (matching `evaluate_sharp_w`), and return `0.0` if `not len(ids)`.
- Add unit test in `test_s_hetmoo_cov.py` confirming `evaluate_neutral_l2([[1.1, .2]], [1.], [0]) == 0.0` and mixed in-ref/out-of-ref indices drop out-of-reference sites cleanly.

### 3. `P1-02` — Explicit held-out vs all-scramble fields in `_menu_level` (`offline_studies.py:279-300`)
- In `_menu_level(s, draws, local, samples)`:
  Keep `detail(a)` clear and unambiguous:
  - For `best`, `chosen`, `single_site`: report `gain` (all-scramble mean) and `single_gain` (all-scramble mean).
  - For `heldout_challenger` and `heldout_single_site`: ALSO include `selection_gain` (`selection[a]`), `heldout_gain` (`float(draws[split:, a].mean())`), `selection_single_gain` (`float(local[:split, a].mean())`), `heldout_single_gain` (`float(local[split:, a].mean())`), AND rename or clearly label `all_scramble_gain` alongside `heldout_gain` so `heldout_challenger["gain"]` IS the true held-out mean `float(draws[split:, a].mean())` (and `all_scramble_gain` stores `float(scores[a])`)!
  - Verify existing held-out inferential vectors (`heldout["loss_*"]`, `heldout["contrast_*"]`, `heldout["positive_gain"]`) remain bit-identical.
  - Update `test_s_hetmoo_cov.py` to assert `heldout_challenger["gain"] == pytest.approx(draws[split:, a].mean())` and `heldout_challenger["all_scramble_gain"] == pytest.approx(draws[:, a].mean())`.

### 4. `P1-03` — Distinguish geometric domination from strictly-safer domination (`offline_studies.py:519-537`)
- In `_selectors(f, p)`:
  For each chosen site `i in ids`, compute `dom = eligible & (f <= f[i]).all(1) & (f < f[i]).any(1)`:
  - Record `dominated_eligible` (count where `dom.any()`) and `dominated_eligible_indices`.
  - Record `dominated_safer` (count where `dom.any() and p[i] > p[dom].max()` — strictly safer than every eligible site dominating it!) and `dominated_indices` (those strictly-safer dominated sites).
- Add the exact audit test case `f = [[.1, .1], [.2, .3], [.3, .2]]`, `p = [.80, .79, .99]` in `test_s_hetmoo_cov.py` verifying that `dominated_safer` counts ONLY sites strictly safer than their eligible dominators!

### 5. `P1-04` — Invariant direct formula for `u_cov` (`coverage_dp.py:72-92`)
- In `realized_utilities(f_norm, feasible, beta_risk=0.25)`:
  Compute `u_cov` directly from the coverage-invariant quantities `h_pos` and `h_all`:
  `u_cov = float((h_pos - (1. - beta) * h_all) / beta)` (preserving `Fraction` fallback ONLY if `abs((u_cov + bonus) - u_excl) > 1e-14` at tiny `beta`).
  Verify that adding a dominated infeasible point `(.7, .7)` to an infeasible singleton `(.2, .2)` leaves `u_cov` **bit-identical** (`diff == 0.0`, NOT `2.22e-16`), while preserving `abs(u_excl - (u_cov + redundancy_bonus)) <= 1e-14` and `abs(u_excl - realized_utility(...)) <= 1e-14` across all `beta in [1e-6, ..., 1.0]`.
- Add the exact `[[.2, .2]]` vs `[[.2, .2], [.7, .7]]` (`feasible=[False]` vs `[False, False]`) bit-identity test to `test_s_hetmoo_cov.py`!

### 6. `P2-01` & `P2-02`
- Remove unused `vn` unpacking at `offline_studies.py:109`.
- In `_coverage_dp_c.py` `_load()`, keep `shutil.which("gcc") or shutil.which("clang")`, and if neither is on `PATH` on Windows, also check Lean's bundled `Path.home() / ".elan" / "toolchains"` (or `clang.exe` next to `shutil.which("lean")`)? Actually ONLY check standard `PATH` + `os.environ.get("CC")` so there is no surprise dependency — wait: better yet, in `test_s_hetmoo_cov.py`, keep `test_native_parity_random_dense_tied_and_degenerate` checking `CC` / `gcc` / `clang` AND explicitly log/assert whether native C was exercised (if `CC` env var or `gcc`/`clang` on PATH is present, assert `native._load() is not None`; and in `_coverage_dp_c.py` support `os.environ.get("CC")` first before `shutil.which("gcc") or shutil.which("clang")` so CI/local runs can invoke bundled Clang cleanly via `CC=...` without mutating PATH!).

## Mandatory Verification Before Finishing
1. Run `pytest -p no:cacheprovider -W error -v s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py` (with `PYTHONPATH=s_hetmoo_2026`, `PYTHONDONTWRITEBYTECODE=1`) BOTH with default PATH AND with `CC` pointing to Lean's bundled `clang.exe` (if available on Windows, e.g. `C:\Users\Liang\.elan\toolchains\leanprover--lean4---v4.37.1\bin\clang.exe`) so native C parity (including `np.float32(.15)`) is genuinely executed and verified!
2. Clean any `s_hetmoo_2026/s_hetmoo_cov/__pycache__/` generated during Windows native test execution (Wait: even better, in `_coverage_dp_c.py` line 114, use `Path(tempfile.gettempdir()) / "s_hetmoo_cov"` on BOTH Windows and Linux so `_coverage_dp_c.py` NEVER pollutes `s_hetmoo_cov/__pycache__/` with `.dll` files on Windows either!).
3. Re-run `python -B -m s_hetmoo_cov.structural_theorems --quick --out-json s_hetmoo_cov/verification/structural_theorems.json` from `s_hetmoo_2026`.
4. Confirm `git diff --name-only HEAD` still shows ONLY `workflow/ROADMAP.md` (`0/22` protected directories touched).
5. Save fresh `pytest.log` (showing native C active!) into `s_hetmoo_2026/s_hetmoo_cov/verification/pytest.log`.
