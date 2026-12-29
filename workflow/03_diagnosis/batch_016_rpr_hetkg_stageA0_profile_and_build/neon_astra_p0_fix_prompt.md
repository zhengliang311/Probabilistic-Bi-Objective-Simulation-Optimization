# Neon Surgical Harness Prompt — Round 16 P0-Clearance Cycle 1: Fix All 4 P0s (`P0-1..P0-4`) & 3 P1s (`P1-1, P1-2, P1-4`) from Independent Audit `02_codex_audit.md`

## 1. Context
Our independent `read-only` Codex forensic audit (`workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit.md`) verified:
- **PASS**: 20/20 protected directories, strict `100..104` seed isolation, 100% pure-Python/NumPy/SciPy live fairness, exact v2 candidate/RNG parity, Theorem 4, Stage A1 runner/manifest/analyzer thresholds, and **zero false-pruning counterexamples in the 6-tier Poincaré + convex-chord cascade**!
- **BLOCKED by 4 real mathematical P0s (`P0-1..P0-4`) + 3 actionable P1s (`P1-1, P1-2, P1-4`)** (`P1-3` is intentionally deferred/kept to preserve exact frozen parent `s_hetmoo_v2/woodbury_reml.py:613–619` backbone parity).

Read `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit.md` first so you see EVERY exact line number and counterexample!

## 2. File Whitelist & Strict Constraints
- **Permitted edits ONLY inside `s_hetmoo_2026/s_hetmoo_v8/`** (`pareto_dp_v8.py`, `surrogate_v8.py`, `analytic_switch_v8.py`, `optimizer_v8.py`, `stageA0_verify.py`, `test_rpr_hetkg_v8.py`) plus report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_p0_fix_report.md`.
- **ZERO edits to ALL 20 protected directories** and **ZERO changes to `_batch_dp_c_v8.py` / snapshot format** (79 Slurm `A0.3b` shards are already running against the Pass-6 snapshots and will merge cleanly with the fixed `regret_summary`!).
- **Keep ALL live arms 100% pure Python/NumPy/SciPy** and preserve Pass-6's fast runtime (`<= 1–2%` delta from removing the invalid `|a|>8.5` / `|z|>8.5` shortcuts!).

---

## 3. Exact Required Fixes (Every One Must Include an Explicit Regression Test Reproducing the Audit Counterexample!)

### `P0-1`: Sparse DP Strict Edge Ordering (`pareto_dp_v8.py:68–95,144,299`)
- **Defect**: Strict edge test used `h_i < h_j` (`h = 1 - y`), which collapses `.10 > .30 - .20` into identical heights, causing a `0.270` deletion error on `f = [[.10,.10], [.50, .30-.20], [.08,.09]], p = [.80,.80,.98]`.
- **Fix**: Compare the **original `y` coordinates** (`y[i] > y[j]`) whenever testing strict objective ordering / constructing the sparse edge mask and active-site ordering in `pareto_dp_v8.py`! Retain `h = 1 - y` ONLY for area calculations.
- **Regression test**: Assert `solve_robust_pareto_all_deletions` matches `solve_robust_pareto_cubic` identically (`V = 0.770224`, `d_2 = 0.432`, deletion witness `[0, 1]`) on the exact audit counterexample AND on perturbed near-equal `y` coordinates!

### `P0-2`: Exact Far-Tail Second Moments & Normalized $\rho_b$ (`surrogate_v8.py:488–495,535–544,611–616,938–958`)
- **Defect**:
  1. Skipping `owens_t` outside `|a| <= 8.5` replaces `E[Q^2]` with `E[Q]^2`, corrupting $\rho_1 = \sqrt{\operatorname{Var}(Q)/(Q(1-Q))}$ (`0` instead of `0.41538925` at `m=-39.3540847021, v=19.9174163525`) and reversing empty-front winners at `a=(8.6, 9.2), v=(9, 16)`.
  2. Clipping `experts` (`first` moment) before variance normalization without consistent second-moment treatment produced `rho_1 = 1` on extreme right tails (`a > 8.5`).
- **Fix**:
  1. **Remove the `|a| > 8.5` zeroing shortcut in `_exact_second`!**
  2. **Exact reflected variance computation for `a > 0` (and exact tail evaluation for `a < 0`)**:
     - Notice for $Q = \Phi(Z)$ and $\bar Q = 1 - Q = \Phi(-Z)$:
       $$\operatorname{Var}(Q) = \operatorname{Var}(1 - Q), \qquad \mathbb{E}[Q](1 - \mathbb{E}[Q]) = \Phi(a)\Phi(-a) = \Phi(-|a|)(1 - \Phi(-|a|))!$$
     - Define the **smaller tail** $s = \Phi(-|a|) = \text{ndtr}(-|a|)$ (`s <= 0.5`, ZERO cancellation even at `|a| = 30`!).
     - Compute the tail's second moment $s_2 = \mathbb{E}[\Phi(-|Z|)^2] = \Phi(-|a|) - 2 T_{\rm Owen}(|a|, 1/\sqrt{1+2v})$ (using `owens_t(|a|, ...)` — and note when `|a|` is so large that `owens_t` underflows or `s == 0`, handle gracefully without creating negative variance or spurious `lam = 1`!).
     - Wait: verify for $Z \sim \mathcal{N}(m, v)$ with $a = m/\sqrt{1+v} > 0$: let $Z' = -Z \sim \mathcal{N}(-m, v)$, $a' = -a < 0$. Then $1 - Q = \Phi(Z')$ has mean $s = \Phi(-a)$ and second moment $s_2 = s - 2 T_{\rm Owen}(-a, 1/\sqrt{1+2v}) = s - 2 T_{\rm Owen}(a, 1/\sqrt{1+2v})$ (since $T_{\rm Owen}(-h, x) = T_{\rm Owen}(h, x)$!), and **EXACT within-node variance** is:
       $$\operatorname{Var}(\Phi(Z)) = s_2 - s^2 \quad \text{FOR BOTH } a \ge 0 \text{ AND } a < 0!!$$
     - **CHECK THAT IDENTITY!!**
       - For $a \le 0$: $s = \Phi(a) = q_1$, $s_2 = q_1 - 2 T_{\rm Owen}(|a|, \dots) = q_2$, so $s_2 - s^2 = q_2 - q_1^2 = \operatorname{Var}(Q)$!
       - For $a > 0$: $s = \Phi(-a) = 1 - q_1$, $s_2 = \mathbb{E}[(1-Q)^2]$, so $s_2 - s^2 = \operatorname{Var}(1-Q) = \operatorname{Var}(Q)$ — **COMPLETELY FREE OF `1 - (1 - 1e-18)` CATASTROPHIC CANCELLATION!!**
     - **AND for expert mixing (`G` and `T` with weights `w_g, w_t`) & Gauss-Hermite nodes**:
       Compute **within-node variance** $v_{\rm in, e, k} = \operatorname{clip}(s_{2,e,k} - s_{e,k}^2, 0, s_{e,k}(1 - s_{e,k}))$ AND **between-node variance** directly in the smaller-tail coordinates (or using exact difference `q_k - qbar = (1 - qbar) - (1 - q_k) = sbar - s_k` when `qbar > 0.5`!!), so **total $\operatorname{Var}(Q)$ AND denominator $\bar Q(1 - \bar Q) = \bar s(1 - \bar s)$ remain 100% cancellation-free at BOTH $a \ll 0$ AND $a \gg 0$!!**
     - Separate predictive log-score clipping (`np.clip(experts, tiny, nextafter(1., 0.))` ONLY for `TailPrediction.experts` used by `observe()`!) from the unclipped exact `(qbar, sbar, var_q)` used to compute $\lambda = \operatorname{Var}(Q) / (\bar Q (1 - \bar Q))$ and $\rho_b$!
     - Also ensure `probit_poincare` / `_upper_second` uses the exact same reflected smaller-tail variance upper bound (`var_ub <= min(v*exp(-a^2(1+v)/(1+2v))/(2*pi*sqrt(1+2v)), s*(1-s))`) so `rho_ub >= rho_exact` holds with **ZERO violation even at `|a| = 10..30`**!
- **Regression tests**:
  1. Exact row 6331 (`m=-39.3540847021, v=19.9174163525`): assert `rho_1` matches `0.41538925` within `1e-7`!
  2. Exact empty-front winner test (`a=(8.6, 9.2), v=(9, 16)`): assert BOTH `SECTPTailAdapter` AND `CrossingTailModel` (Gaussian endpoint) select **Opening 2** with log scores matching the reflected exact calculation (`-1165.3884` vs `-535.9653`)!
  3. Assert `rho_ub >= rho_exact - 1e-13` across `|a| in [0, 25]` and extreme mixtures!

### `P0-3`: Retain Representable Far-Tail Hinge Gains on Nonempty Fronts & Fix `bvnorm_cdf_exact` (`analytic_switch_v8.py:31–43,145–151,410–411,650–656,879–882`)
- **Defect**:
  1. `K()` returned `0.0` when `z < -8.5`, discarding representable `1e-26 / 1e-23` positive gains on nonempty fronts (both switch and scalar arms!).
  2. `bvnorm_cdf_exact(-9, 0, 1)` returned `0.0` instead of `ndtr(-9) = 1.1285884e-19`.
- **Fix**:
  1. In `bvnorm_cdf_exact(a, b, rho)`: handle `rho == 1` (`min(pa, pb)`) and `rho == -1` FIRST (never overwrite them with an `a < -8.5` zero shortcut!), and remove the `|a| > 8.5` / `|b| > 8.5` zeroing that loses representable `float64` probabilities (`1e-300`..`1e-18`)! (For `a > 8.5` with `b <= 8.5`, `ndtr(a) == 1.0` in float64 so `bvnorm = pb` to 0 ulps ONLY when `a > 9.0` and `pb > 1e-15`, OR simply keep the exact `owens_t` branch whenever `pa > 0` and `pb > 0` — check `owens_t` speed impact, it's tiny!).
  2. In `_interior_hinge` (`K`): **REMOVE the `z < -8.5 -> 0.0` shortcut!** Always compute `_tail_log_hinge` (which already handles `z < -3.0` accurately without cancellation and returns `np.exp(value)` cleanly down to `1e-308`!).
  3. In nonempty-front switch and scalar scoring (`score_menu_with_pruning`): when all exact linear scores in a batch underflow to `0.0` while positive log-hinge terms exist (or when comparing representable small positive scores), ensure `scores` retains exact float64 positive values (e.g. `2.3879e-23`) AND when linear `scores` truly underflow to `0.0` (`< 1e-308`), preserve logarithmic tie-ordering (`log_scores`) so opening 2 still beats opening 1 and paid repeat! Also ensure screening `tol` does NOT prune a tiny positive score `2.39e-23` against `cutoff = 0.0` (remember: `upper + 1e-12 >= 0.0 - 1e-12` ALREADY keeps all nonnegative bounds when `cutoff == 0.0` — double-check!).
- **Regression tests**:
  1. Exact audit counterexample: paid incumbent `(0.8, 0.8), p=0.9`, zero innovation; two openings `(0.2, 0.2), p=0.5`, `rho=(0.07, 0.075)`, zero objective SDs, `b=1` -> assert BOTH switch (`2.8610e-26` vs `2.3879e-23`) AND scalar (`1.9321e-24` vs `9.3897e-22`) select **Opening 2** (with BOTH `prune=True` and `prune=False`)!
  2. Assert `bvnorm_cdf_exact(-9.0, 0.0, 1.0)` equals `ndtr(-9.0) ≈ 1.1285884e-19` within `1e-15` relative error!

### `P0-4`: Signed Denominator Identification in Stage A0 Regret Summary (`stageA0_verify.py:279–281,329–350`)
- **Defect**: Applying `np.maximum(draws[:, level, 1], 0.)` per noisy held-out scramble BEFORE averaging turned zero-mean noise (`±1e-4`) into a falsely identified positive denominator (`2.5e-5, LCB=7.1e-6 -> veto`)!
- **Fix**:
  1. Keep signed held-out challenger gains `signed_gain[state, level, r]` (no per-scramble clipping!).
  2. For each state $s$ and resolution level: compute the state mean `state_mean_gain[s] = mean_r(signed_gain[s, level, r])` and identify positive-gain states cleanly from signed estimates — specifically:
     - Define the signed pooled reference gain per scramble `g_bar[r] = mean_s(signed_gain[s, level, r])` (or if applying `(.)_+` at state-mean level per audit: `pos_mask[s] = (lcb_s(signed_gain[s]) > 0)` OR `positive_ref_r = mean_s(signed_gain[s, r] * 1{mean_r(signed_gain[s, r]) > 0})`? Wait: be careful about selection bias if `pos_mask` uses the same held-out scrambles! Even cleaner and **100% unbiased**: use the **first-half scrambles** `draws[:split]` — which ALREADY selected `challenger`! — to define the state indicator `active[s] = (draws[:split, challenger_s].mean() > 0)` (ZERO selection bias on the held-out second half `draws[split:]`!!), then evaluate **SIGNED** `heldout_pos[s, r] = active[s] * draws[split:, challenger_s]` on the independent held-out half, and average across states `positive[r] = mean_s(heldout_pos[s, r])`!).
     - **CHECK THAT ON THE AUDIT COUNTEREXAMPLE**:
       - On the audit's zero-mean alternating noise (`+1e-4, -1e-4, ...`), `draws[split:, challenger_s]` has **EXACT ZERO MEAN** (`mean_r = 0.0`) regardless of `active[s]`, so `heldout_positive_gain = 0.0`, `positive_gain_lcb <= 0.0`, `identified = False`, `decision = "unidentified"`!!
       - On any genuinely positive state (like `ED/MG/RZ`), `active[s] = 1` on every positive state, and `positive[r]` is an exact, unbiased, signed held-out estimator whose Fieller LCB and one-sided paired contrast `lcb(loss - 0.10 * positive)` are 100% statistically valid!
     - Also check: if `all(not active[s])`, `identified = False` and `decision = "unidentified"`!
- **Regression test**: Reproduce the exact audit counterexample (5 states, 16 scrambles, alternating `±1e-4` coarse and `∓5e-5` fine, chosen `2e-5` lower) -> assert `identified is False` and `decision == "unidentified"`!

### `P1-1`: Valid Full-Reoptimization Restriction Bound (`optimizer_v8.py` & `analytic_switch_v8.py`)
- Compute and log BOTH:
  - `restricted_menu_width`: existing restricted-menu gap (`upper_restricted - score`)
  - `restriction_bound`: valid **full-DP post-observation reoptimization bound** from Round-15 §4 lines 273–280:
    $$\max_{j, b} \frac{d_j - V + T(p_j, \rho_{jb}, c)\, \mathbb{E}[(1-X_j)_+(1-Y_j)_+]}{b} - \text{score}$$
    computed across ALL paid sites, ALL raw openings (using exact or upper-bound `T_ub * expected_area(f, sd_prefix) / b` for pruned sites so it is guaranteed outward-safe!), and ALL polish sites!
- **Regression test**: Reproduce the exact audit counterexample (`(.25,.25,.95), (.2,.2,.90)` + three openings `(.15,.30,1), (.202,.202,1), (.9,.9,1)`) -> assert `restriction_bound >= full_dp_opt - selected_score` (`>= 0.006196`)!

### `P1-2`: Separate Discrete Identity & Numerical Equivalence (`<= 1e-9`) Including Repeats in `parent_equivalence` (`optimizer_v8.py`)
- Record `repeat_scores` (`compute_kg_rep` output) in `_Replay` alongside `opening_scores`!
- Enforce `max_opening_score_error <= 1e-9` AND `max_repeat_score_error <= 1e-9` as part of `numerically_equivalent` (distinct from `discrete_identical`), and require BOTH for `identical=True`!
- **Regression test**: Supply opening scores `[.10, .20]` vs `[.11, .21]` -> assert `identical is False` (numerical error `0.01 > 1e-9` caught!).

### `P1-4`: Degenerate Empty-Front Full-Support Exploration Fallback (`analytic_switch_v8.py` & `optimizer_v8.py`)
- When `len(front) == 0` AND all primary `scores == 0`, all `log_scores == -inf`, AND all secondary `tie_ei == 0` (every margin degenerate!), prefer the **first unvisited opening candidate** (from the registered exploration pool / full-support exploration order, i.e. `site_id >= n_paid`) instead of deterministically sticking on paid site `0`!
- **Regression test**: Reproduce the exact audit counterexample (1 paid site + 3 openings, identical `p = 0.4`, `rho = 0`) -> assert winner is an unvisited opening (`site_id >= 1`), NOT paid site `0`!

---

## 4. Mandatory Verification
1. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings** (including all 7 new audit regression tests!).
2. Run local quick `B=300` profiles (`ED`, `MG`, `RZ`, `seed=100`, 1 BLAS thread) to verify zero runtime regression (`<= 1–2%` vs Pass 6) and zero nonconverged fits / zero rebuilds / zero fallbacks!
3. Verify **`0/20` protected directories** modified (`git diff --stat HEAD` empty across all 20 dirs).
4. Write `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_p0_fix_report.md` summarizing every fix, regression test, and timing check.

Reply in English. Be exact, concise, and mathematically airtight.
