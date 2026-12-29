# Neon Surgical Harness Contract — Stage 1 Cycle-1 P0 + P1 Repair (`batch_018`)

Independent `read-only` Tier-L audit (`workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/02_codex_audit.md`) found **8 P0 defects and 7 P1 weaknesses** in `s_hetmoo_2026/s_hetmoo_scap/`. Fix **ALL 8 P0s and ALL 7 P1s** cleanly inside `s_hetmoo_2026/s_hetmoo_scap/` ONLY, keeping total core LOC across `mean_proposals.py + variance_event.py + acquisition_report.py + runner.py` compact (`<= 1,100` total lines) and ZERO edits to any file outside `s_hetmoo_2026/s_hetmoo_scap/`.

Read `workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/02_codex_audit.md` in full first, then execute ALL 15 surgical fixes below:

---

## 1. Mandatory P0 Fixes (ALL 8 Required)

1. **P0-1 (`runner.py`) — Strict Black-Box Solver Proxy in Production**:
   - Define `BlackBoxProblem` right inside `runner.py` exposing ONLY `dim`, `x_lower`, `x_upper`, `tau_e`, `alpha`, `hv_ref`, `domain_type`, `normalize`, `denormalize_to_int`, `simulate`, and optional `deterministic_channels` (tuple of bools, default `(False, False, False)`).
   - Wrap `prob` inside `BlackBoxProblem(prob)` BEFORE calling `optimize()` in `run_single_experiment()`, keeping the raw benchmark object strictly inside the post-run evaluator!
2. **P0-2 (`runner.py`, `variance_event.py`) — Seal Event-Mediated Leakage in `NoCrossSiteVar`**:
   - When `no_cross_site_var_update=True`, compute the shared `Event` model's training features `rows` and predictive forecasts `forecasts` (updating `Event.beta`, `Event.cov`, `Event.loss`, `Event.mix_loss`) strictly using the **clean shared variance history** (zero discretionary-pair variance influence!), while allowing discretionary pairs to update ONLY the queried site's own local variance blend and mean conditioning.
   - Verify with the exact audit reproduction: changing only the pair spread at site A (`-10 +/- 0.5` vs `-10 +/- 9`) followed by a singleton revisit at A produces **0.0** change in both estimated variance AND feasibility score `p_B` at every other site `B != A`!
3. **P0-3 (`acquisition_report.py`) — Preserve Actual Funded Incumbent in `Plan.compare()`**:
   - Never destroy or alter the funded incumbent plan when constructing `original` vs `opposite`!
   - If `first >= m` (incumbent starts with a pair): `original = [first]`, `suffix = plan[1:]`, and `opposite` is the best legal two-singleton prefix matching `suffix`.
   - If `first < m` (incumbent starts with a singleton): look for a second singleton `plan[k]` (`k >= 1`, `plan[k] < m`) in `plan`. If one exists, set `original = [first, plan[k]]`, `suffix = plan[1:k] + plan[k+1:]` (so `original + suffix` is an **exact permutation** of the actual funded incumbent `plan`!), and `opposite` is the best pair `[m + j]`. If NO second singleton exists in `plan` (remaining actions are all pairs), **do NOT break a committed pair** — return the unchanged incumbent `plan` with `flip=False`!
4. **P0-4 (`acquisition_report.py`) — Funded-Opening Priority in `Plan.greedy()`**:
   - Replace `if first < m and fresh:` with strict funded-opening priority:
     ```python
     first = max(fresh or plan, key=initial.__getitem__)
     ```
     so any already-funded opening executes ahead of a paid-site repeat/pair (before the epoch KG check may override it).
5. **P0-5 (`mean_proposals.py`, `variance_event.py`, `runner.py`) — Exact Deterministic-Channel Handling**:
   - Support explicit public `deterministic_channels` metadata on `BlackBoxProblem` (e.g., passed as optional arg, default all `False`; do NOT sniff `prob.name` inside `optimize()`).
   - For inferred deterministic channels (`len(blocks) >= 4` and `max_T <= 1e-18`), **immediately revoke** deterministic classification if ANY all-site `S[:, o].max() > 1e-18` is observed (even from a singleton revisit, without adding fresh contrast df!). Ensure `Variance.zero` uses the exact same condition (`(declared_det) | ((len(k) >= 4) & (t_max <= 1e-18) & (S_max <= 1e-18))`).
6. **P0-6 (`variance_event.py`) — Pass Current Nuisance Span `Z` into Production `nominate()`**:
   - In `Variance.fit()`, when refreshing variance axes, construct the current nuisance design matrix `Z` on `source.u` from the current fitted variance channel (intercept + existing active leaf indicators / smooth design columns, dropping collinear columns via SVD/QR) and pass `Z` into `nominate(U_src, s, I, Z=Z)`.
   - Retain currently active split/incumbent axes alongside top newly nominated replacement axes (capped at `r=4` total active axes per output) so an already-fitted direction never crowds out unexplained variance axes!
7. **P0-7 (`variance_event.py`) — Contract-Approved Finite-Rank Matérn-5/2 Features in Routes B & C**:
   - Replace the squared-exponential RBF `np.exp(-2 * cdist(..., "sqeuclidean"))` in `_Channel.smooth()` with the **Matérn-5/2 kernel** `(1 + t + t*t/3) * np.exp(-t)` (`t = np.sqrt(5) * cdist(x, anchors) / ell`, e.g., `ell = 0.5 * np.sqrt(max(1, x.shape[1]))`) on the same 12 anchors.
8. **P0-8 (`runner.py`) — Returned-Design GD Without Oracle Dominance Pruning**:
   - Compute `gd_feas = compute_gd(f, ref)` on the **complete feasible returned set `f = F[i[ok]]`** (NOT on `nd`), while keeping `nd = f[pareto_nondominated_mask(f)]` for `hv` and `igd_feas` (also store `gd_nd = compute_gd(nd, ref)` separately for transparency).

---

## 2. Mandatory P1 Fixes (ALL 7 Required)

1. **P1-1 (`mean_proposals.py`) — Numerically Safe Precision Bordering / Rank-One Guard**:
   - Before accepting a border update or rank-one update in `MeanModel.fit()`, check `t > 1e-8 * max(1.0, k_diag)` (or `denom = 1 + change[i]*P[i,i] > 1e-8`) AND verify all updated diagonals are strictly positive (`> 0`). Whenever unstable, fall back immediately to fresh Cholesky `_factor` + `dpotri`!
2. **P1-2 (`variance_event.py`) — High-Accuracy Tail Quadrature**:
   - Upgrade Gauss-Hermite from 7 to **21 nodes** for Routes B/C log-scale integration and `ig_nodes` from 24 to **32 Gauss-Legendre nodes** (with safe probability tail clipping only at `1e-15`) for Route A, verifying `< 1e-3` error against `scipy.integrate.quad` on the exact B/C/A steep-boundary audit fixtures!
3. **P1-3 (`acquisition_report.py`) — Statistically Resolved Paired KG Comparison**:
   - In `Plan.compare()`, use `L = 32` paired normal draws, compute per-scenario payoff differences `diffs = dp_opp - dp_orig`, standard error `se = diffs.std(ddof=1) / np.sqrt(len(diffs))`, and flip ONLY when `diffs.mean() > 1.645 * se + 1e-12` (retaining incumbent on unresolved comparisons!).
4. **P1-4 (`acquisition_report.py`) — Preserve Joint Current Discovery Model in `NoCrossSiteVar`**:
   - In `Plan.__init__`, keep the full current `L` matrix for computing `K`, `sd`, `z`, `w`, and `labels` (`D_miss`), and apply diagonalization (`L_plan = np.diag(L.diagonal())`) ONLY to the future action-update covariance `L` used in `state()`, `value()`, `gradient()`, `greedy()`, and `kg()`!
5. **P1-5 (`mean_proposals.py`) — Include Constant Cosine Mode `c_0` + Compressed Active-Subspace Kernel Option**:
   - Fix profile modes to `dct(np.eye(d), norm="ortho")[:, :min(9, d)]` (including `c_0`, removing only duplicate constant column via SVD whitening in `basis()`!) so uniform profile level shifts on `ED-Staff-24` and `Microgrid-BESS-24` are directly represented!
   - Also add **one active-subspace weighted Matérn-5/2 kernel option** inside `MeanModel.fit(refresh=True)` (weighting coordinates by normalized orthogonal trend effect magnitudes frozen at refresh epochs, ZERO continuous L-BFGS optimization!) alongside the isotropic menu so high-dimensional sparse/nonlinear constraints (`HD-Nonlin-20`, `HD-Sparse-20/50`) don't drown active coordinates in 15–44 irrelevant coordinates!
6. **P1-6 (`acquisition_report.py`) — Unit-Invariant `ObjOnlyKG`**:
   - Normalize each objective's `objective_kg` value by `prob.hv_ref[o]` (using `max(abs(prob.hv_ref[o]), 1e-12)`) before taking `np.max(values, axis=0).argmax()`.
7. **P1-7 (`runner.py`, `acquisition_report.py`) — Unconfounded `FixedStage` Timing**:
   - In `FixedStage`, reserve the final 10% of **discretionary** calls (i.e., `H_disc <= max(2, int(round(0.10 * total_disc_budget)))`, distinct from mandatory pairs!) for frontier certification repeats while using the matched `Plan.greedy(H_disc, openings_only=True)` during the exploration phase so deferral timing is isolated cleanly!

---

## 3. Verification & Reporting Requirements

1. Add dedicated regression tests in `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` covering **ALL 8 P0s and ALL 7 P1s** (explicitly reproducing the audit's exact counterexamples and verifying every single one now passes!).
2. Run `pytest -W error -v s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` (including the single-threaded `N=800` timing gate `< 200s`!).
3. Report:
   - Exact pytest pass count & `N=800` timings/metrics (`Het-RZDT2` & `HD-Nonlin-20`);
   - Exact line counts of the 4 core modules (`<= 1,100` total);
   - Exact `git diff --name-only` confirming ZERO edits to any file outside `s_hetmoo_2026/s_hetmoo_scap/`.
