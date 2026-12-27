# Neon Surgical Harness Contract — `FH-HetKG` v7.1 Cycle-1 P0 Repair (`batch_012_fh_hetkg_v71_build`)

Please reply in English.

The independent read-only forensic audit (`workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/02_codex_audit.md`) verified our core v7.1 architecture (`93/93` pytest, `0/16` protected dirs touched, `55/55` frozen deps, `60,256` zero-reward checks with `0` false continuations, `P1-E` N/D/P witnesses PASS, `P1-A` dense Fisher `1.33e-15`, `V` null variance `3.8e-19`, kernel gradients `2.2e-9`), and uncovered **14 concrete numerical/accounting P0 bugs** (all with exact minimal reproductions in `02_codex_audit.md`) plus 2 clean P1 improvements (`P1-02`, `P1-03`).

Fix **ALL 14 P0s + `P1-02` + `P1-03`** cleanly in this single surgical Cycle-1 pass, add every audit counterexample as a regression test in `test_fh_hetkg_v7_1.py`, keep pooled single-threaded `B=800` wall time strictly `< 100 s`, and touch **ONLY** the whitelisted `s_hetmoo_v7_1/` files!

---

## 1. Strict File Whitelist & Zero-Drift Rules
- **Editable Files ONLY**:
  - `s_hetmoo_2026/s_hetmoo_v7_1/surrogate_v7_1.py`
  - `s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py`
  - `s_hetmoo_2026/s_hetmoo_v7_1/optimizer_v7_1.py`
  - `s_hetmoo_2026/s_hetmoo_v7_1/runner_v7_1.py`
  - `s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py`
- **ZERO edits** to all 16 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v7/`, `cluster/fh_hetkg_*dev_20261227/`), `workflow/`, or `cluster/fh_hetkg_v7_1_dev_20261227/` (unless an accounting/diagnostic field name update is needed in `analyze_v7_1_dev_on_hpc.py`). Do NOT run `git commit` or `--output-dir`.

---

## 2. Exact Fixes Required (Read `02_codex_audit.md` §2–§3 for Every Minimal Reproduction!)

### Group 1 — Admission Classification Precision (`P0-01`, `P0-02`, `P0-03`, `P0-04` in `surrogate_v7_1.py`)
1. **`P0-01` (Gaussian $\lambda = 0$ narrow transition)**:
   - Witness: `lam=0, mu=-3.17103, V=diag(1.2^2, 1.5^2)` gave `0.750002476` vs exact `0.7499942622026976`.
   - Fix: In `_gaussian_tails`, whenever a row's initial probability lies within `|pi - (1 - beta)| < 0.02` (or `[0.70, 0.80]`, rare boundary rows -> negligible wall-time cost!), refine that row with an adaptive/high-order exact 1D integration over $Z \sim \mathcal{N}(0, 1)$ (splitting at the exact kink / `scipy.integrate.quad` or 128/256-pt adaptive Gauss-Legendre in `z` / `u` with error `< 1e-11`, verifying agreement between two orders, and setting unresolved only if truly disagreed).
2. **`P0-02` (Full-tilt $\lambda = 1$ endpoint discontinuity)**:
   - Witness: `lam=1, mu=-1.9522976163057721, V=diag(0.05^2, 0.5^2, 0.05^2, 0.2^2)` gave `0.742167807` while `lam=0.999999999` gave `0.751000000` (exact `0.751`).
   - Fix: In the $\lambda = 1$ analytic $(\mu, a) \mid (h, \kappa)$ path, whenever a row is near `0.75` (or when coarse 2D GH orders disagree by `> 1e-6`), refine over $(h, \kappa)$ with higher-order / adaptive 2D tensor Gauss-Hermite (e.g., 32 -> 64 -> 96 or split adaptive integration) until successive orders agree to `< 1e-9`, eliminating the discontinuity at $\lambda = 1$ completely!
3. **`P0-03` (Correlated mixed-tilt `rho_{mu,a} = 0.99` persistent disagreement deployed wrong value)**:
   - Witness: `lam=0.7, mu=-2.15, s_mu=0.35, s_a=0.5, rho_{mu,a}=0.99, s_h=s_k=0` gave `0.747664060` vs exact `0.7565397383098871`.
   - Fix: When the 1D/2D/3D conditional GH rules disagree (or when `s_h == s_k == 0`, which is a pure **1D** integral over $\mu$ with exact conditional $a \mid \mu$!), solve the remaining 1D/2D integral via exact adaptive quadrature (`scipy.integrate.quad` on transformed normal quantile or high-order split Gauss-Legendre over `[-10, 10]` centered at the exact step crossing) BEFORE returning! That resolves `P0-03` to `< 1e-12` in `< 0.5 ms` with `unresolved == 0`!
4. **`P0-04` (Rank-1 singular covariance bypassed singular-support solver due to `3.7e-9` float Schur noise)**:
   - Witness: `lam=0.7, mu=-1.753, V = d d^T` with `d = (0.05, 0.05, 0.1, 0.1)` produced spurious `s_a|u = 3.725e-9`, giving `0.76397` vs exact `0.7478713459929323`.
   - Fix: Compute the **joint covariance eigen-decomposition / rank-revealing PSD support** FIRST (`tol = 1e-11 * max(1.0, trace)` or `1e-10 * max_eig`) BEFORE computing conditional variances! Whenever the effective rank of $V$ is $1$ (or whenever `s_cond^2 <= 1e-11 * diag_var`), route directly to the exact singular-support solver (which already gets `0.7478713459929323`!).

### Group 2 — `constraint_atoms` PSD Invariance, Joint Indefiniteness & Singular Martingale (`P0-05`, `P0-06`, `P0-07` in `allocation_v7_1.py`)
5. **`P0-06` (Materially indefinite joint covariance rejected)**:
   - Check `min_eig(V_joint) < -1e-7 * max(1.0, max_eig(V_joint))` on the **entire joint covariance `V`** (not just the nuisance subblock!) and raise `ValueError`.
6. **`P0-05` (Repeated-eigenspace rotation invariance when exact Schur remainder is zero)**:
   - In `constraint_atoms`, determine conditional location degeneracy from the consistent joint rank-revealing factorization (`V_joint` eigen-support / relative Schur threshold `1e-11 * max(V[0,0], trace)` rather than `4 * eps`) so rotating an exact-zero Schur remainder produces `s = 0.0` identically (`< 1e-13` invariance across all rotations and all 8 sign flips, including the exact `02_codex_audit.md` `V` with `V[0,0]=0.75, V[0,1:]=0.5, V[1:,1:]=I_3`!).
7. **`P0-07` (Singular support losing an entire stratum + martingale shortcut threshold)**:
   - Witness: `d = [0.35, 0, 0.19, 0]`, `V = d d^T`, `lam = 0.7`, `m = -2.6`: both `s_mu|W == 0` AND `V_WW` is rank-1 (zero scale variance, nonzero `a` correlated with `mu`), so the 12 unconditional nodes missed the infeasible tail (`total atom weight = 0.9733`, `martingale_error = 0.0267`).
   - Fix: Whenever `s == 0` (`mu` is deterministic given $W$) AND a stratum has zero finite-weight atoms while its calibrated prior probability (`lp` or `lq`) is finite (`missing`), solve the exact crossing along the active positive-variance nuisance eigen-direction (generalizing the existing `scale_tail` / `fixed` truncation logic to ANY rank-1/singular `(mu, W)` support!) so BOTH feasible and infeasible strata receive positive calibrated truncated-normal atoms (`sum(exp(lw)) == 1.0`, `martingale_error < 1e-13`)!
   - Also tighten the paid-site martingale static gain shortcut threshold to `max_mart_err <= 1e-13` (and verify the calibrated root matches the actual transition expectation `|E[pi_1] - pi_0| <= 1e-13` before using the shortcut; otherwise use direct expectation).

### Group 3 — Continuation-Surplus Centered Stopping, Shifted Log Outside, `FirstSign` Averaging & Extreme-Tail Consistency (`P0-08`, `P0-09`, `P0-10`, `P0-11`, `P0-12` in `allocation_v7_1.py`)
8. **Unified Root & Continuation-Surplus Architecture (Closes `P0-08`, `P0-10`, AND `P0-11` simultaneously!)**:
   - **Follow Astra Pro's §5 continuation-surplus recursion** $C_j(n) \ge 0$ (`C_j(n_h) = 0`):
     - At every state $n$ with $|n| = t < h$, compute the exact one-step local reward increment $d_j(n) = \mathbb{E}[L_j(n + e_k) - L_j(n) \mid n]$ directly using the **stable conditional martingale / difference decomposition** (so on ANY constant-reward subtree like `L = 0.4` with `P = (1,1,1,29)/32`, `L_j(n+e_k) - L_j(n) == 0.0` EXACTLY -> $d_j(n) \equiv 0.0$ -> $C_j(n) = 0.0$ -> **`stop = True` with ZERO floating cancellation (`P0-08` closed!)**)!
     - Recurse bottom-up:
       $$g_{\text{cont}}(n) = d_j(n) + \sum_{k=0}^3 P_k(n) C_j(n + e_k) - \delta_j(t), \qquad \text{stop}[n] = (\text{not } \text{has\_pos\_desc}[n]) \text{ or } (g_{\text{cont}}(n) \le 0), \qquad C_j(n) = \max(0, g_{\text{cont}}(n))$$
       (For near-ties where `|g_cont| <= 1e-13 * max(1, |d_j|, delta_j)` and `d_j != 0`, verify sign in compensated/higher-precision arithmetic so genuine strict improvements like `0.1496033551505363` vs `0.1496033551505355` are NEVER discarded by a coarse `32*eps` band!)
     - **Exact Root Value (`P0-10` closed!)**: Compute root value directly from the **stable static 1-draw gain `G_j(1)`** PLUS nonnegative expected continuation surplus:
       $$Q_j = F_{-j}(H - 1) + G_j(1) + \sum_{k=0}^3 P_k(0) C_j(e_k)$$
       Notice that at $H = h = 1$, $C_j \equiv 0$ and $F_{-j}(0) = 0$, so $Q_j = G_j(1)$ **IDENTICALLY** — zero `E[L_1] - L_0` paid-root cancellation! Remove the coarse `32*eps` tie band at root selection; compare exact `Q_j` (using `G_j(1) + E[C_j(e_k)] - (F_all(H) - F_{-j}(H-1))` relative to `F_all(H)` with compensated summation on near-ties) and break ONLY genuine exact ties (`<= 1e-15 * scale` after compensated verification) by largest deletion loss $F_{\rm all}(H) - F_{-j}(H)$, then fixed site key!
     - **`FirstSign` Averaging (`P0-11` closed!)**: Under `FirstSign`, the 4 sign-conditioned 1-draw expected rewards average identically to `L_j(0) + G_j(1)` (by law of total expectation!), so the exact root value of `FirstSign` is:
       $$Q_j^{\text{FirstSign}} = F_{-j}(H - 1) + G_j(1) + \frac{1}{4}\sum_{s=0}^{3} \sum_{k=0}^{3} P_k(0) C_j^{(s)}(e_k)$$
       Because $C_j^{(s)}(e_k) \ge 0$ for EVERY sign branch $s$, **NO negative branch values ever enter a logarithm**! In log-domain (`L0 == 0` underflowed rows), every term $G_j(1)$ and $C_j^{(s)}$ is strictly nonnegative, so `logaddexp(log_G[j, 1], log_mean_C_pos)` is 100% exact and at $H = 1$ `FirstSign` matches `Full` and `Commit` identically!
9. **`P0-09` (Shifted log-outside invariance in `stopping_values`)**:
   - Whenever `outside` (linear) is supplied alongside `log_outside`, compute linear increments `lin_delta = outside[:, k] - outside[:, k - 1]` directly; whenever `lin_delta > 0` (even if `log_outside[:, k] == log_outside[:, k - 1]` due to adding a constant shift like `1/64`!), use `log(lin_delta)` directly! Only fall back to log-domain difference when `outside` itself underflowed to `0` while `log_outside` is finite. Ensure shifting `outside` by any constant leaves both linear AND log-domain stopping masks **100% identical**!
10. **`P0-12` (Extreme objective tail consistency so `lp_upper >= Q_value` ALWAYS)**:
    - In `_strip_positive` / `_area`, when any standardized gap `z = gap / sigma < -6.0`, compute the positive part using `_positive_part` (`exp(_log_positive_part(gap, sigma))`, which uses exact asymptotic `erfcx` / series without catastrophic `gaps * ndtr(z) + sigma * phi(z)` cancellation!).
    - Ensure linear `G(1..h)` and `exp(log_G(1..h))` agree to relative tolerance `< 1e-12` even down to `1e-315`, and ensure LP upper bounds use the exact same `G` table so `lp_upper >= Q_value` ALWAYS holds without relying on clipping to hide contradictions!

### Group 4 — Prescreen Point-Mass Omission Bound, Calendar Trace Validation & Unscreened Diagnostic (`P0-13`, `P0-14`, `P1-02`, `P1-03`)
11. **`P0-13` (`_marginal_upper` on zero-variance point masses in `allocation_v7_1.py`)**:
    - For degenerate / zero-variance inputs (`V == 0` or zero conditional variance), evaluate the exact inclusive feasibility inequality consistently with `_admission` (with safety tolerance `1e-12`, returning conservative upper bound `1.0` whenever the boundary lies within `1e-12` of the threshold or is unresolved!). Verify the `02_codex_audit.md` `P0-13` fixture (`mu=-2.0497098112011014, a=0.3, kappa=-0.6, lam=1, V=0`) returns `1.0` and logs a valid bound `>= 0.02185`!
12. **`P0-14` & `P1-02` (`runner_v7_1.py` accounting validator)**:
    - In `validate_accounting`, if `decision_trace` is present in `extra`, reconcile EVERY trace item's `committed_block` and `delivered_block` against `len(item["draws"])` AND the matching `per_decision` entry, and REJECT any trace item where any non-final draw (`draws[:-1]`) has `rebuild == True`!
    - Also recompute `omission_bound_mean` independently from `per_decision` and verify both top-level and `extra["omission_bound_mean"]` match within `1e-12` (`P1-02`).
13. **`P1-03` (Lightweight matched unscreened-pool diagnostic at pilot, basis-lock, and terminal reviews in `optimizer_v7_1.py`)**:
    - Under `screen_mode == "separate_fast"`, at ONLY 3 milestone reviews (first discretionary review right after `t0`, first review right after `basis_lock`, and last discretionary review before `B` — i.e., `<= 3` times per run, adding `< 0.15 s` total!), evaluate exact `predict_menu` on the unscreened candidate pool and log compact diagnostic entries in `extra["prescreen_audit"]`: `{step, pool_size, retained_open_count, exact_top1_in_retained, top_h2_recall, action_margin_diff}`. Zero effect on the optimizer's search trajectory or RNG stream!

---

## 3. Mandatory Verification Before Returning
1. Add regression tests in `s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py` reproducing **EVERY SINGLE ONE of P0-01 through P0-14 + P1-02 + P1-03** from `02_codex_audit.md`!
2. Run `pytest -o cache_dir=$env:TEMP\pytest_cache_v71 s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -q` — MUST PASS 100% with 0 warnings!
3. Run `python -B s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_ident_pilot.py` (dry-run) and report the new `V71_SOURCE_SHA256`.
4. Re-run the single-threaded `B=800 seed=100` timing probe (`ED-Staff-24`, `Microgrid-BESS-24`, `Het-RZDT2` for `FH-HetKG` + `ED-Staff-24` `FH-HetKG-FirstSign`) confirming pooled `B=800` wall time `< 100 s`, `0` support failures, `0` accounting errors, `0` unresolved admissions, and reporting `prescreen_audit` recall.
5. Run `git diff --stat HEAD` and `git status --short` confirming **ZERO modifications across all 16 protected directories**.
