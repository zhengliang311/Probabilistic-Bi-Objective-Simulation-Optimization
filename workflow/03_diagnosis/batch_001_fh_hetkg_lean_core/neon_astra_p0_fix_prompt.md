# Neon Surgical Harness P0 Fix Contract — Round 1 (`batch_001_fh_hetkg_lean_core`)

**Role**: Codex (`gpt-6.3-astra`, `ultra`, `workspace-write`). Write all code, comments, and output strictly in **English**.

**Context**: Independent `read-only` post-build forensic audit (`workflow/03_diagnosis/batch_001_fh_hetkg_lean_core/02_codex_audit.md`) verified zero cheating/leakage and zero edits to protected files, and identified 5 concrete P0 defects (`P0-1, P0-2, P0-4, P0-5, P0-7`) plus 1 diagnostic improvement (`P0-6`). Read `02_codex_audit.md` and `04_triage_decision.md` before editing.

## 1. Strict File Whitelist
- **ALLOWED TO EDIT ONLY**:
  1. `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`
  2. `s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py`
  3. `s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py`
  4. `s_hetmoo_2026/s_hetmoo_v3/runner_v3.py`
  5. `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py`
  6. `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py`
  7. `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py` (only re-run to refresh `source_bundle_fh_hetkg_dev.tar.gz` and `SOURCE_MANIFEST_SHA256.json`)
- **STRICTLY FORBIDDEN TO MODIFY**: `benchmarks/*`, `engineering_cases/*`, `baselines/*`, `s_hetmoo_v2/*`, `phase0_tan_errata/*`, `results_*`, `paper/*`.

## 2. Exact Required Fixes (Every Item Must Have a Regression Test!)

1. **FIX `P0-1` (`joint_hetgp.py`) — Exact Penalized Joint REML Mode & Exact Expected REML Fisher–Laplace Evidence**:
   - Replace the frozen-LOO diagonal variance update with exact **penalized joint REML Fisher scoring** at fixed mean kernel matrix `K_mean`:
     - Objective for latent log-variance vector $\boldsymbol{\eta} = \eta_0 \mathbf{1} + \mathbf{K}_\eta \boldsymbol{\alpha}$:
       $$\mathcal{J}(\boldsymbol{\alpha}) = \ell_{\mathrm{REML}}(\mathbf{K}_{\mathrm{mean}}, \boldsymbol{\eta}) - \frac{1}{2}\boldsymbol{\alpha}^\top \mathbf{K}_\eta \boldsymbol{\alpha}.$$
     - At each Newton / Fisher-scoring step, recompute exact $\mathbf{C} = \mathbf{K}_{\mathrm{mean}} + \operatorname{diag}(e^{\eta_i}/n_i) + \epsilon\mathbf{I}$, exact $\mathbf{P}$, exact REML score:
       $$g_i(\boldsymbol{\eta}) = \frac{1}{2}\bigl(\mathrm{SSE}_i e^{-\eta_i} - (n_i - 1)\bigr) + \frac{1}{2}\lambda_i\bigl((\mathbf{P}\bar{\mathbf{y}})_i^2 - P_{ii}\bigr),$$
       and exact PSD expected REML Fisher information matrix (positive semidefinite by the Schur product theorem!):
       $$\mathbf{I}_{\mathrm{REML}}(\boldsymbol{\eta}) = \frac{1}{2}\operatorname{diag}(n_i - 1) + \frac{1}{2}(\boldsymbol{\lambda}\boldsymbol{\lambda}^\top) \odot (\mathbf{P} \odot \mathbf{P}).$$
     - Perform exact damped Fisher scoring in dual coordinates solving $(\mathbf{I} + \mathbf{I}_{\mathrm{REML}}\mathbf{K}_\eta)\,\boldsymbol{\alpha}_{\mathrm{new}} = \mathbf{g} + \mathbf{I}_{\mathrm{REML}}(\mathbf{K}_\eta\boldsymbol{\alpha})$ (or symmetric factored Cholesky of $\mathbf{I}_{\mathrm{REML}}^{-1} + \mathbf{K}_\eta$ / symmetric square root, or direct `solve` on $\mathbf{I} + \mathbf{K}_\eta \mathbf{I}_{\mathrm{REML}}$ since $\mathbf{I}_{\mathrm{REML}} \succeq 0$ and $\mathbf{K}_\eta \succeq 0$ guarantees all eigenvalues of $\mathbf{I} + \mathbf{K}_\eta\mathbf{I}_{\mathrm{REML}}$ are $\ge 1$ and $\log|\mathbf{I} + \mathbf{K}_\eta\mathbf{I}_{\mathrm{REML}}| = \log|\mathbf{I} + \mathbf{L}_\eta^\top \mathbf{I}_{\mathrm{REML}} \mathbf{L}_\eta|$ via Cholesky of SPD $\mathbf{I} + \mathbf{L}_\eta^\top \mathbf{I}_{\mathrm{REML}} \mathbf{L}_\eta$!!).
     - **LOOK HOW CLEAN THAT SYMMETRIC CHOLESKY IDENTITY IS**:
       Let $\mathbf{K}_\eta = \mathbf{L}_\eta \mathbf{L}_\eta^\top$ (with tiny jitter `1e-10 * tau2` so $\mathbf{L}_\eta$ is well-conditioned) and work in whitened coordinates $\mathbf{v} = \mathbf{L}_\eta^\top \boldsymbol{\alpha}$ ($\mathbf{u} = \mathbf{L}_\eta \mathbf{v}$, penalty $= -\frac{1}{2}\|\mathbf{v}\|^2$)!
       Then the Fisher Hessian with respect to $\mathbf{v}$ is **EXACTLY SYMMETRIC POSITIVE DEFINITE**:
       $$\mathbf{M} = \mathbf{I} + \mathbf{L}_\eta^\top \mathbf{I}_{\mathrm{REML}} \mathbf{L}_\eta \succ 0!!$$
       - One Cholesky $\mathbf{L}_M \mathbf{L}_M^\top = \mathbf{M}$ gives:
         - Exact damped Fisher step: $\mathbf{v}_{\mathrm{target}} = \mathbf{M}^{-1}\bigl(\mathbf{L}_\eta^\top(\mathbf{g} + \mathbf{I}_{\mathrm{REML}}\mathbf{u})\bigr)$ (with backtracking line search guaranteeing strict increase of exact $\ell_{\mathrm{REML}} - \frac{1}{2}\|\mathbf{v}\|^2$ until $\|\mathbf{L}_\eta^\top \mathbf{g} - \mathbf{v}\|_\infty < 10^{-6}$ AND exact dual/primal gradient residual `< 1e-5`!),
         - Exact Laplace log-marginal likelihood:
           $$\log \hat{p}_{\mathrm{joint}} = \ell_{\mathrm{REML}}(\hat{\boldsymbol{\eta}}) - \frac{1}{2}\|\hat{\mathbf{v}}\|^2 - \sum_{i=1}^m \log (\mathbf{L}_M)_{ii},$$
         - Exact posterior covariance of $\eta(z_*)$ at ANY query $z_*$ (and training sites):
           $$\operatorname{Var}(\eta(z_*) \mid \mathcal{D}) = k_\eta(z_*, z_*) - \mathbf{k}_*^\top \mathbf{L}_\eta^{-\top}(\mathbf{I} - \mathbf{M}^{-1})\mathbf{L}_\eta^{-1}\mathbf{k}_* = k_\eta(z_*, z_*) - \|\mathbf{a}_*\|^2 + \|\mathbf{L}_M^{-1}\mathbf{a}_*\|^2$$
           where $\mathbf{a}_* = \mathbf{L}_\eta^{-1}\mathbf{k}_*$ (strictly nonnegative since $\mathbf{M} \succeq \mathbf{I} \Rightarrow \|\mathbf{L}_M^{-1}\mathbf{a}_*\|^2 \le \|\mathbf{a}_*\|^2 \le k_\eta(z_*,z_*)$)!
     - **CRITICAL SPEED NOTE**: In `_fit_variance`, compute $\mathbf{K}_{\mathrm{mean}}$ ONCE and reuse it; optimize `eta0` (homoscedastic null) via exact 1D REML `minimize_scalar` using `K_mean`, then evaluate exact Fisher–Laplace REML over `amplitudes = [0.25, 1.0, 4.0]` (warm-starting across amplitudes!). In `recondition()`, warm-start $\mathbf{v}$ from the previous step (typically converges in 2–3 exact steps!). Verify `HD-Sparse-20 N=800` stays fast (`< 220 s` wall time!).

2. **FIX `P0-2` (`joint_hetgp.py`, `optimizer_v3.py`) — Unified Joint REML–Laplace Marginal Evidence for Basis Competition**:
   - Store `joint_evidence: float` on `JointHetGP` equal to the exact unified Laplace marginal evidence (for homoscedastic `tau2 == 0`: exact `ell_reml`; for heteroscedastic `tau2 > 0`: exact `ell_reml - 0.5 * ||v||^2 - logdet(L_M)` plus the amplitude prior/screen complexity term used identically inside `_fit_variance`!).
   - In `optimizer_v3.py::_refit()`, select `spectral` vs `box` strictly by `delta = sum(s.joint_evidence - b.joint_evidence for s, b in zip(...))` (`spectral` iff `delta > 2.0` nats, for `d >= 8`).

3. **FIX `P0-4` (`optimizer_v3.py`) — Exact Remaining Horizon $H = B - t$ in Exploration**:
   - Replace the Boolean `capped` flag in `_best_exploration` with the actual remaining budget `remaining_horizon: int` (and `max_b: int = 8` matching `compute_certification_demand`).
   - Inside `_best_exploration`:
     - When `horizon_mode == "myopic"`: use finite `b = 1` (`rho = projected_rho(*ch, b=1, observed=False)`).
     - When `horizon_mode == "finite_horizon"` (or `"fixed_stage"` exploration phase):
       - If `remaining_horizon > max_b` (abundant horizon slack): use exact multi-step limit `rho = None` (`EHVI * P_feas`).
       - If `1 <= remaining_horizon <= max_b`: evaluate exact finite-horizon `rho = projected_rho(*ch, b=remaining_horizon, observed=False)` so at `H = 1` it collapses smoothly and strictly to 1-step `KG_exp` (passing Codex's exact counterexample!).

4. **FIX `P0-5` (`optimizer_v3.py`) — Strict Binding Certification Selection when $H \le N_{\mathrm{cert}}(\mathcal{A}_t)$**:
   - In `optimizer_v3.py::run()` and `_allocation()`:
     - When `cfg.horizon_mode == "finite_horizon"` AND `remaining <= demand` (certification binds!) AND `rep[best] > 0.0`:
       - Directly choose `choice = X[best]` (the highest marginal `KG_rep` design in the active frontier $\mathcal{A}_t$), WITHOUT allowing an uncertified exploration candidate to override binding certification!
     - Only fall back to `_best_exploration` during a binding step if `rep[best] <= 0.0` (meaning all active frontier designs are already resolved).

5. **FIX `P0-6` Diagnostic (`runner_v3.py`)**:
   - Keep symmetric non-empty safest-design fallback in `recommended_x` (matching all 5 external baselines and parent `SHetKG`), AND explicitly add `u_beta_certified` (strictly `0.0` whenever `n_admitted == 0`, otherwise equal to `u_beta`) to every `runner_v3.py` record for `FH-HetKG` variants so both operational and strict-certified utilities are transparently tracked.

6. **FIX `P0-7` (`analyze_dev_on_hpc.py`) — Enforce `.done.json` Shard Completion Receipts**:
   - In `analyze_dev_on_hpc.py`, inspect the expected shard partition (from the companion `dev_panel_93_tasks.jsonl` or `shard_*_*.done.json` covering `[0, n_items)` contiguously with zero gaps/overlaps) and REQUIRE every expected `shard_*.done.json` receipt to exist and satisfy `start == expected_start`, `end == expected_end`, `completed == total == end - start`!
   - If ANY `.done.json` receipt is missing or mismatched, set `complete = False` (`missing_done_receipts_count > 0`), exit non-zero, and block gate report generation!

7. **Add Exact Regression Tests in `test_fh_hetkg.py`**:
   - Reproduce Codex's exact **P0-1** 8-site fixture ($x_i = i/7$, $n_i = 3$, $\bar{y}_i = \sin(5x_i)$, $\mathrm{SSE}_i = 2e^{6x_i-5}$) and verify exact penalized joint REML gradient norm at the returned mode is **`< 1e-5`** (and finite-difference perturbations cannot improve the penalized REML objective!).
   - Verify **P0-2**: basis selection compares `joint_evidence` (not raw `ell_reml`).
   - Reproduce Codex's exact **P0-4** counterexample ($H=1$, demand `0`, candidates `(0.04, 0)` vs `(0.01, 0.8)` at $\rho_1 = 0.1$) and verify Candidate B strictly wins!
   - Reproduce Codex's exact **P0-5** counterexample ($H=2$, demand `8`, binding certification) and verify replication strictly wins over higher exploration score!
   - Verify **P0-7**: `analyze_dev_on_hpc.py` returns `complete=False` / exit code `1` when all 1,130 JSONL rows exist but `.done.json` receipts are absent, and returns `complete=True` / exit code `0` when all 93 receipts match!
   - Re-verify full `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -v` 100% PASS, measure exact `HD-Sparse-20 N=500` and `N=800` wall times (confirm `< 220 s` at `N=800`!), and re-run `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py` to refresh `source_bundle_fh_hetkg_dev.tar.gz` and `SOURCE_MANIFEST_SHA256.json`.
