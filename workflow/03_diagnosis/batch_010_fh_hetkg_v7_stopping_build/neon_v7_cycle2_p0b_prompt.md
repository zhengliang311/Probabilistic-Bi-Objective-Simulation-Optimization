# Neon Surgical Harness Repair Contract (Cycle 2 — Final Pre-Audit Closure) — Close Lone Remaining `P0-B` (Intermediate-Tilt Admission) + `P1-D`

Read `workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/02_codex_audit_verify.md` §3 and §4.
Three of four P0s (`P0-A`, `P0-C`, `P0-D`) plus `P1-B`, `P1-C`, and the `K=4` upgrade are **CLOSED & VERIFIED**. ONLY ONE P0 remains (`P0-B`: intermediate-tilt `0 < lam < 1` admission integration) plus one minor diagnostic check (`P1-D`).

## 1. Hard File Whitelist (ZERO Exceptions)
- **EDIT ONLY**:
  - `s_hetmoo_2026/s_hetmoo_v7/surrogate_v7.py`
  - `s_hetmoo_2026/s_hetmoo_v7/runner_v7.py`
  - `s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py`
- **ZERO MODIFICATIONS** to ALL 14 protected directories and ZERO edits to `allocation_v7.py`, `optimizer_v7.py`, or `cluster/`.
- Reply strictly in English.

---

## 2. Exact Surgical Fixes

### Fix 1 — Close `P0-B` Permanently (`surrogate_v7.py`: Exact Smooth Conditional-Location Integration for `0 < lam < 1`)
- **Why Cycle 1 failed on `0 < lam < 1`**: Integrating `a` analytically over `mu` encountered hard kinks where `(alpha - (1-lam)*Phi(z))/lam` hits `0` or `1`, destroying Gauss-Hermite accuracy on `(h, kappa, mu)`.
- **Exact $C^\infty$-Smooth Solution**:
  - For `0 < lam < 1`, condition on the 3D nuisance vector `(h, a, kappa)` and integrate **$\mu \mid (h, a, \kappa)$ analytically in closed form**!!
  - Specifically, for each `(a, kappa)` node, solve the unique smooth root `z_crit = conditional_boundary(a, kappa, lam, za)` ONCE for the shared global `(a, kappa)` grid (when all rows share the same global `(a, kappa)` covariance `V[:, 2:, 2:]`, solve only ONCE per batch — super fast!).
  - Conditional on `(h, a, kappa)`, the feasibility event $p_\lambda(\mu, h, a, \kappa) \le \alpha$ is **EXACTLY** $\mu \le \tau + \sigma(h)\,z_{\mathrm{crit}}(a, \kappa, \lambda)$ with **ZERO KINKS**!!
  - Thus for every row $i$ and `(h, a, kappa)` node, compute:
    $$q = \frac{\tau + \sigma(h)\,z_{\mathrm{crit}}(a, \kappa, \lambda) - m_{\mu \mid h,a,\kappa}}{s_{\mu \mid h,a,\kappa}}$$
    and evaluate `_quadrature_tails(q, w)`!
  - **Adaptive Order Guarantee (`< 1e-8` everywhere, ZERO `.75` crossings, fast in production)**:
    - Baseline pass: e.g. `(nh, na, nk) = (8, 8, 6)` (384 smooth nodes — faster than Cycle 1's 2,400!).
    - Refinement pass: for ANY row where `s_mu == 0` (degenerate location -> integrate `h` analytically over `(a, kappa)` at `16 x 12` via `_gaussian_tails` / `_admission_nodes`), OR where baseline `pi` is near the threshold (`0.55 <= pi <= 0.92`) OR where coarse-vs-medium (`(8, 8, 6)` vs `(12, 12, 8)`) differs by `> 1e-6` in probability (or `> 1e-4` in `log_pi`), escalate cleanly to `(16, 16, 12)` (and if still `> 1e-6` near `[0.70, 0.80]`, escalate to `(24, 24, 16)`) so accuracy is **`< 1e-7`** on EVERY possible positive-definite covariance!
    - Keep the exact `lam == 1` closed-form `(\mu, a) | (h, \kappa)` reduction (already `< 6e-10`!) and keep the exact `lam == 0` correlated/rank-deficient Gaussian solver (already `< 1e-9`!).
- **Mandatory Regression Tests (`test_fh_hetkg_v7.py`)**:
  - Add ALL FOUR new `02_codex_audit_verify.md` §3 adversarial witnesses (`V_A = diag(0.75,0.04,0.16,0.04)` at `lam=0.35, mu=-2.2920 -> 0.752423426` and `lam=0.70, mu=-2.3040 -> 0.750530389`; `V_B = diag(0.50,0.09,0.16,0.04)` at `lam=0.35, mu=-2.2064 -> 0.749767009` and `lam=0.70, mu=-2.2259 -> 0.749980569`) AND the actual fitted `Homo-Null-20 B=160 s=104` site-0 state (`mu=-0.457695802260, h=-2.619540371654, a=-0.102440469147, k=-0.003915161118, lam=0.087626802855, tau=0.146337888938` -> **`0.751794374332 > 0.75`**), asserting `< 1e-6` accuracy against high-order reference AND exact `.75` eligibility on ALL of them!

### Fix 2 — Close `P1-D` (`runner_v7.py`: Reconcile `n_audit_repeats`, `n_unique_designs`, and `n_seq_rep` against Delivered Episode Coordinates)
- In `validate_accounting` / `validate_v7_record` (`runner_v7.py`), reconstruct from `jobs` (`per_decision`):
  - The number of distinct delivered coordinates across all episodes (`n_distinct_episode_coords`, counting only probes actually delivered when interrupted on draw 1, i.e., `job["probes"][:min(len(job["probes"]), b)]`) and the exact minimum number of in-episode repeat draws (`min_episode_reps = sum(b - len(delivered_unique_probes_in_job) for job in jobs)` — plus repeats of previously seen episode coords!).
  - Assert:
    1. `n_unique_designs <= n_init_unique + n_distinct_episode_coords + (n_audits - n_audit_repeats)`
    2. `n_seq_rep >= sum(b for job in jobs) - n_distinct_episode_coords` (i.e., total delivered episode draws minus distinct delivered episode coordinates cannot exceed `n_seq_rep`!)
    3. `n_seq_explore <= n_distinct_episode_coords + (n_audits - n_audit_repeats)`
- Add regression tests verifying BOTH `P1-D` mutations from `02_codex_audit_verify.md` §4 are REJECTED by `validate_v7_record` and `analyze_v7_dev_on_hpc._validate_row`!

---

## 3. Mandatory Verification Before Returning
Run and report EXACT outputs:
1. `pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v` — ALL tests MUST pass with **0 warnings**.
2. Re-run the `B=800 s=100` single-threaded BLAS timing check on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2` for `FH-HetKG` (Path A) and `FH-HetKG-TwoSite` (Path B) to confirm pooled `B=800` stays **strictly `< 100 s`** (and check wall time did not regress!).
3. Confirm `git diff --name-only HEAD -- <14 protected dirs>` is empty and print new `V7_SOURCE_SHA256`.
