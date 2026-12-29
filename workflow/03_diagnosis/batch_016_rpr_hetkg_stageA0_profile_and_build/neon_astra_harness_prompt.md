# Neon Surgical Harness Contract — Round 16: `RPR-HetKG` (`s_hetmoo_v8`) Stage A0 Mathematical Core, Cached Parent Backbone & Exhaustive Verification Suite

You are implementing **Option A (Stage A0)** under the ratified *Operations Research* research charter (`workflow/ROADMAP.md` and `workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md`, Sections 4–6): ***"The Value of Replacing a Risky Pareto Recommendation"*** (`s_hetmoo_2026/s_hetmoo_v8/`).

Reply strictly in **English**. Write a detailed completion report to `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_stageA0_build_report.md`.

---

## 1. Hard File Whitelist & Zero-Touch Protection Rules (MANDATORY)

- **YOU MAY ONLY CREATE / EDIT FILES INSIDE**:
  - `s_hetmoo_2026/s_hetmoo_v8/` (new isolated sibling package: `__init__.py`, `pareto_dp_v8.py`, `analytic_switch_v8.py`, `surrogate_v8.py`, `optimizer_v8.py`, `stageA0_verify.py`, `test_rpr_hetkg_v8.py`)
  - `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_stageA0_build_report.md`
- **STRICTLY FORBIDDEN (ZERO MODIFICATIONS ALLOWED — ALL 20 PROTECTED DIRECTORIES)**:
  - `s_hetmoo_2026/benchmarks/`, `s_hetmoo_2026/engineering_cases/`, `s_hetmoo_2026/baselines/`, `s_hetmoo_2026/phase0_tan_errata/`, `s_hetmoo_2026/data/`, `s_hetmoo_2026/s_hetmoo_v2/`, `s_hetmoo_2026/s_hetmoo_v3/`, `s_hetmoo_2026/s_hetmoo_v4/`, `s_hetmoo_2026/s_hetmoo_v5/`, `s_hetmoo_2026/s_hetmoo_v6/`, `s_hetmoo_2026/s_hetmoo_v7/`, `s_hetmoo_2026/s_hetmoo_v7_1/`, `s_hetmoo_2026/s_hetmoo_v7_2/`, and all `s_hetmoo_2026/cluster/fh_hetkg*_dev_20261227/` directories.
- **ZERO CHEATING / ANTI-DRIFT BAN**:
  - NO problem-name branches, NO island coordinates, NO simulator-internal formulas (black-box equality detection ONLY), NO dynamic reference padding, NO reduced proposal count or altered refit calendar purely for speed, NO blind seeds `300..319` (enforce `DEV_SEEDS = [100, 101, 102, 103, 104]` guard!), NO unpublished Tan precursor citations or code.

---

## 2. Exact Mathematical & Architectural Specification (`FH_HetKG_R15_Verdict.md` §§4–6)

Read `workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md` (Sections 4, 5, and 6) and `workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Checks_extracted/` (`ParentValueProbe.py`, `ParentCacheProbe.py`, `Proof15.py`) before coding so every identity matches verbatim!

### Module 1: `s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py` (Theorem 2 — Exact All-Deletions Robust Pareto Optimization in $O(m^2 \log m)$)
1. **Input**: Normalized in-box objectives `f_norm` ($N \times 2$, physical reference normalized to $(1, 1)$ by fixed positive affine scaling; out-of-box points $x_i \ge 1$ or $y_i \ge 1$ have empty rectangle and are excluded), marginal admission probabilities `p` ($N$, after safeguard), `beta_risk = 0.25` ($c = 1 - \beta = 0.75$).
2. **Admissible Class**: Uncapped strictly ordered antichains ($x_i < x_j$ and $y_i > y_j$) among **ALL** eligible paid in-box sites with $p_i \ge c$. **NEVER** pre-filter dominated sites and **NEVER** shortlist! Deterministic canonical sort by `(x, -y, -p, orig_idx)` (breaking duplicate coordinate ties cleanly).
3. **Two-Cover Strip Charges** (with sentinels $y_{\rm start} = 1, x_{\rm end} = 1$):
   - Lower conservative strip: $L(i, j, k) = (x_k - x_j) \cdot \left[(y_i - y_j)\frac{p_j - c}{\beta} + (1 - y_i)\max(p_i, p_j)\right]$ (when $i$ is start sentinel, $y_i = 1$, so the second term is $0$).
   - Upper optimistic strip: $H_{\rm strip}(i, j, k) = (x_k - x_j) \cdot \left[(y_i - y_j)\frac{p_j - c}{\beta} + (1 - y_i)\right]$.
   - Also compute exact simultaneous worst-case all-cover value $U_{\rm worst}(C) = \int \max_{i \in C\text{ covers }(u,v)} \text{density}(u,v)\,du\,dv$ (using $\max$ over ALL covering sites in $C$, which tightens $L_2(C) \le U_{\rm worst}(C) \le \mathbb{E}[U(C)] \le \max H_2$!).
4. **All-Deletions Identity**:
   - Forward pair-state DP: $D(j, k) = \max_{i \prec j} \{D(i, j) + L(i, j, k)\}$ (including start sentinel $i = -1$).
   - Backward pair-state DP: $H(i, j) = \max_{j \prec k} \{L(i, j, k) + H(j, k)\}$ (including end sentinel $k = m$).
   - Exact optimal value excluding eligible index $r \in \{0, \dots, m-1\}$:
     $$d_r = \max_{i < r < j,\; (i,j)\text{ valid}}\{D(i, j) + H(i, j)\}$$
     (including start/end sentinels and the empty edge $(-1, m)$ with value $0$).
5. **Fast Implementation**:
   - Provide BOTH:
     - `solve_robust_pareto_cubic(f_norm, p, beta_risk=0.25)` (exact $O(m^3)$ reference oracle), AND
     - `solve_robust_pareto_all_deletions(f_norm, p, beta_risk=0.25)` using exact upper-hull line queries for fixed $j$ (forward lines with intercept $D(i, j)$ and slope $(y_i - y_j)(p_j - c)/\beta + (1 - y_i)\max(p_i, p_j)$ queried at $x_k - x_j$; backward lines with intercept $H(j, k)$ and slope $x_k - x_j$ queried at the bracket!) + segment-tree / sweep-line interval max updates on integer intervals $[i+1, j-1]$, achieving **$O(m^2 \log m)$ time and $O(m^2)$ space**!
   - Return a clean dataclass `RobustParetoSolution` containing `indices` (original site IDs of optimal front $C$), `eligible`, `lower` ($V = L_2(C)$), `upper` ($\max H_2$), `worst_returned` ($U_{\rm worst}(C)$), `deletion_values` (array of length $N$ giving $d_j$ for EVERY site $j$, with $d_j = V$ for any site not in $C$), and witness paths.

### Module 2: `s_hetmoo_2026/s_hetmoo_v8/analytic_switch_v8.py` (Theorem 3 — Exact Owen-$T$ `bvnorm`, Threshold-Correct Analytic Report-Switching Valuation $I_{jb}$, Certified Pruning Bound & Scalar Control)
1. **Exact Bivariate Normal CDF `bvnorm_cdf_exact(a, b, rho)`**:
   - Must match Owen's $T$ / adaptive high-accuracy integration to **`< 1e-11`** across ALL $(a, b) \in [-30, 30]^2$ and $\rho \in [-1, 1]$, explicitly fixing `s_hetmoo_v2/voi_kg.py`'s `3.84e-5` error at `(a=0, b=-0.0030164324864, rho=0.99999)`!
   - Implement exact $T(t) = \Phi(z_t)$ and $K(t) = \Phi_2(q, z_t; \rho) - t \Phi(z_t)$ with $z_t = (q - \sqrt{1 - \rho^2}\Phi^{-1}(t)) / \rho$, handling ALL boundary cases ($\rho = 0$, $\rho = 1$, $p = 0$, $p = 1$, $t = 0$, $t = 1$) AND rare-tail log-domain `log_K(q, rho, t)` when $K(t)$ underflows `float64` tiny so empty-front rare-event ordering stays exact!
2. **Exact Order-Cell Report-Switching Score `analytic_switch_score(...)`**:
   - Given current front $C$ (with value $V = L_2(C)$), site $j$'s deletion value $d_j$ (from Theorem 2), site $j$'s updated objective mean distribution $(m_{1j}, s_{1j}, m_{2j}, s_{2j})$ (where $s_{kj} = \sqrt{v_k^2 / (v_k + \nu_k / b)}$, point mass if $v_k = 0$, exact $\sqrt{v_k}$ if $\nu_k = 0$), current $p_j$, working correlation $\rho_{j, b}$, and horizon $b \in \{1, 2, 4, 8\}$:
   - Remove $j$ from $C$ if $j \in C$ to form $C_{-j} = C \setminus \{j\}$ (sorted strictly increasing $x$, decreasing $y$).
   - Partition $(X, Y)$ on the breakpoints of $C_{-j}$ and $(1, 1)$ (handle zero-variance point masses and exact coordinate ties cleanly; exclude any point of $C_{-j}$ tied with $j$ on either axis so inserted path stays strictly ordered; outside-box cells contribute $d_j$).
   - On each in-box order cell $R$, compute exact 1D truncated-normal weights & first moments $(w_{x}, \mathbb{E}[X \mathbf{1}_{R_x}])$ and $(w_y, \mathbb{E}[Y \mathbf{1}_{R_y}])$ -> exact cell weight $w_R = w_x w_y$ and exact expectations of $1, X, Y, XY$ -> exact conditional inserted-path robust value $B_R(p') = \mathbb{E}[L_2(\text{inserted path}) \mid R, p']$!
   - Remember: $B_R(p')$ is weakly increasing, convex, piecewise affine on $[c, 1]$ with at most 2 internal neighbor knots ($p_{\rm prev}, p_{\rm next}$ from adjacent surviving sites in $C_{-j}$)!
   - Compute exact excess envelope $g_R(p') = d_j + \mathbf{1}\{p' \ge c\}[B_R(p') - d_j]_+$, decomposing into:
     - Jump $J_R = [B_R(c) - d_j]_+$ at $c$,
     - Right slope $s_R$ at $c$ (zero if $B_R(c) < d_j$, positive if $B_R(c) \ge d_j$),
     - Sorted hinge knots $\{t_{R\ell} \in (c, 1)\}$ (including any root where $B_R(t) = d_j$ and any neighbor knots above $d_j$) with positive slope jumps $\Delta s_{R\ell} > 0$,
     - Exact expectation: $d_j + J_R T(c) + s_R K(c) + \sum_\ell \Delta s_{R\ell} K(t_{R\ell})$!
   - Sum over all cells (using prefix sums of unchanged strips of $C_{-j}$ so each $(j, b)$ is $O((|C| + 1)^2)$!) and divide by $b$:
     $$I_{jb} = \frac{d_j - V + \sum_R w_R \left[J_R T(c) + s_R K(c) + \sum_\ell \Delta s_{R\ell} K(t_{R\ell})\right]}{b}.$$
   - **CRITICAL INVARIANT**: Subtract $V$ ONCE and retain $d_j - V$; NEVER clip forced-deletion losses to 0! At zero innovation ($\rho = 0, s_1 = s_2 = 0$), a paid incumbent reproduces $C$ with exact net value $0$; at $p_A = 0.75$ with two overlapping incumbents `(.1, .5), p=.75` & `(.5, .1), p=.90`, as $\rho \downarrow 0^+$ with fixed geometry, $I_{A, 1} \to -0.0375$!
   - Empty $C$ exact formula: $I_{jb} = \mathbb{E}[(1-X)_+(1-Y)_+] K(c) / (\beta b)$ with log-domain tie ordering (`log_E_area + log_K(c) - log(beta * b)`) when $I_{jb}$ underflows, and continuous probit-margin EI (`expected positive gain in updated probit margin above best current finite probit`) ONLY as a lexicographic tie-breaker on true numerical zero ties!
3. **Certified Pruning Bound & Top-$K$ Evaluator (`score_menu_with_pruning`)**:
   - Cheap upper bound: $U_{jb} = [d_j - V + T(c) \mathbb{E}[(1-X)_+(1-Y)_+]] / b$ (with outward-safe margin `1e-12`).
   - Evaluate exact $I_{jb}$ in descending $U_{jb}$ order, pruning ONLY when $U_{jb} < \text{top-}K\text{ threshold} - \text{tol}$ (maintaining exact top-3 openings for polish AND overall winner across all openings + paid incumbents!). Track `n_exact_evals` and `n_pruned` for profiling!
4. **Matched Scalar Control Acquisition (`score_scalar_control`)** for `A00` / `A10`:
   - Uses identical $(p, \rho_b)$, empty-front tie handling, and Theorem-2 two-cover terminal reporter:
     - Paid repeat score: $\Delta_{\rm excl/marg}(j) \cdot [K(c) - (p_j - c)_+] / (\beta b)$
     - Unopened exploration score: $\operatorname{EHVI}_b(j) \cdot K(c) / (\beta b)$ (using exact `bvnorm_cdf_exact`!).

### Module 3: `s_hetmoo_2026/s_hetmoo_v8/surrogate_v8.py` (Cached Woodbury–REML Adapter + Theorem 1 Crossing Compression & Prequential Aggregation + SECTP Adapter)
1. **Cached Woodbury–REML GP (`CachedWoodburyGP`)**:
   - Wraps frozen `s_hetmoo_v2.woodbury_reml.WoodburyREMLModel` WITHOUT modifying `s_hetmoo_v2/`.
   - Maintains cached `K_train`, `L` (lower Cholesky of $C$), `W = C^{-1}` (or triangular solves), `a = W 1`, `D = 1^T a`, `beta0`, `Py`, `P_diag`.
   - Implements **exact fixed-hyperparameter rank-1 repeat update** ($\delta = e^{\eta_i}[(n_i+1)^{-1} - n_i^{-1}]$, $W' = W - \frac{\delta W_{:i} W_{i:}}{1 + \delta W_{ii}}$ + Cholesky rank-1 update/downdate) and **exact append update** ($a_{\rm new} = W k, s = d - k^\top a_{\rm new}$), with explicit denominator/residual safety guard falling back to full Cholesky rebuild on any ill-conditioning!
   - Also updates `cov_beta_eta` cleanly (exact `H_eta` recompute or fast rank-updated `H_v^T H_eta H_v`).
   - **Fast Prediction & Monotone Prefix-Norm Variance Bound**:
     - Vectorized `predict_mean(U)` using cached `Z_train`, `L_inv` (or `solve_triangular` on `L`), AND optional `predict_mean_and_var_bound(U, prefix_r=64)` computing exact mean $\mu(x)$ and provable upper-bound variance $v_{\rm ub}(x) = k_{xx} + (1 - k^\top a)^2 / D - \|L_{1:r}^{-1} k_{1:r}\|^2$ (`r = min(64, m)`) ONLY for monotone upper-bound screening (followed by exact full variance on every surviving candidate!).
   - Explicit `legacy_train_shortcut: bool = False` flag: when `True`, matches unmodified `s_hetmoo_v2`'s `train_posteriors_and_lodo()` (`lam = exp(eta)/n`) to `< 1e-11` for Stage A0.1 equivalence testing; when `False`, uses exact dense prediction (`lam + jitter`), explicitly logging the `~1e-5` difference!
2. **Theorem 1 Crossing Compression & Prequential Two-Expert Aggregation (`CrossingTailModel`)**:
   - Implements the exact 1D chance-crossing model from `FH_HetKG_R15_Verdict.md` §4 (Theorem 1):
     - Crossing parameter $b = a / s, s = e^{\kappa/2}, g = z_\alpha + s(z - z_\alpha + b)$, exact normalized site likelihood ratio $E \log(\Phi(g)/\Phi(z)) + (n-E)\log(\Phi(-g)/\Phi(-z))$ (ZERO data double-counting: starts from the fitted REML GP prior/empirical-Bayes structure and adds ONLY the exact likelihood ratio on top of the Gaussian site density, or replaces the base factor once — verify complete batch objective on small archives in pytest!).
     - Exact 1D scalar admission integral over $h$: $\pi_T = \mathbb{E}_h[\Phi((z_\alpha - u(m_\mu - \tau) - m_b) / \sqrt{u^2 C_{\mu\mu} + 2u C_{\mu b} + C_{bb}})]$.
     - Strictly prequential two-expert $G/T$ weight update $w_{m, t+1} = w_{m, t} p_{m, t}(I_t) / \sum_l w_{l, t} p_{l, t}(I_t)$ with $w_{G, 0} = w_{T, 0} = 0.5$ and exact logged $L_G, L_T, L_{\rm agg}$ verifying $L_{\rm agg} \le \min(L_G, L_T) + \log 2$.
     - Exact conditional first/second exceedance probability moments $\bar Q = \mathbb{E}[Q], \mathbb{E}[Q^2]$ via Owen's $T$ ($\Phi(a) - 2 T_{\rm Owen}(a, 1/\sqrt{1+2v})$) integrated over $(h, \kappa)$ for $T$ and $h$ for $G$, mixed across experts BEFORE computing $\lambda = \operatorname{Var}(Q) / (\bar Q (1 - \bar Q))$ and $\rho_b^2 = b \lambda / (1 + (b - 1) \lambda)$! Defer expensive second-moment quadrature until sites survive the cheap area upper bound ($T(c) \le 1$)!
3. **SECTP Tail Adapter (`SECTPTailAdapter`)** for `A00` / `A01`:
   - Wraps frozen `s_hetmoo_v2.tail_process` cleanly and exposes the exact same $(\pi, \bar Q, \operatorname{Var}(Q), \rho_b)$ interface via Owen's $T$ on SECTP's Gaussian exceedance probit `N(m_zeta, v_zeta)` so `A00/A01` vs `A10/A11` forms a clean 2×2 factorial!

### Module 4: `s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py` (`RPRHetKGOptimizer` + `CacheOnlyParentReplay`)
1. Supports the 5 prespecified Stage-A1 arms (`A00`, `A10`, `A01`, `A11`, `A11-Commit`) PLUS `ParentReplayCached` (exact unmodified-parent replay with `CachedWoodburyGP(legacy_train_shortcut=True)` for Stage A0.1 equivalence check!).
2. **Controlled Common Backbone across `A00 / A10 / A01 / A11 / A11-Commit`**:
   - Fixed single physical reference normalized to $(1, 1)$ via fixed positive affine scaling from `problem.hv_ref` (and fixed lower anchor or `[0, hv_ref]` — wait: let's match physical `hv_ref` cleanly! Specifically, normalize objectives by fixed scale `f_norm_k = (f_k - f_lo_k) / (hv_ref_k - f_lo_k)` where `f_lo_k = 0.0` if `hv_ref_k > 0`, or wait — check `synthetic_suite.py` and `ed_staffing_24.py` and `microgrid_bess_24.py` objective ranges! `ED-Staff-24`: `f1, f2 >= 0`, `hv_ref = [1.55, 1.50]`; `Microgrid-BESS-24`: `f1, f2 >= 0`, `hv_ref = [1.30, 1.15]`; `Het-RZDT2`: `f1, f2 >= 0`, `hv_ref = [1.1, 1.1]`! Wait: check ALL 12 problems in `benchmarks/synthetic_suite.py` — can `f1` or `f2` be negative on any synthetic problem? Check `synthetic_suite.py`! If any synthetic problem has `f < 0`, a fixed affine map `f_norm = f / hv_ref` STILL works with NO clipping at 0 because `(1 - x)(1 - y)` works for any `x < 1, y < 1` — just like `s_hetmoo_v7_2` did `f / ref`! Verify in code and keep ONE fixed positive affine scaling per objective with zero data-dependent rescaling or padding!).
   - Keep parent initialization (paid Sobol + smooth probes for $d \ge 16$ + 6 pure-error maximin anchors), parent 1,600-proposal generator & 3 polish origins, parent 15/25 refit cadence & REML basis competition, separate `sim_rng` / `search_rng` / `audit_rng` streams, passive trace, charged $O(\sqrt{B})$ full-support audits (`t0 + k^2`), and shrinking empirical safeguard enforcing $\pi_i \to 1$ when empirical rate $+ \text{radius} < \alpha$ (Theorem 4).
   - Receding single-draw execution for `A00/A10/A01/A11`; `A11-Commit` executes the selected $b$ draws on the winner (clipped by remaining budget before next audit/horizon) before replanning.
   - Detailed exclusive-scope timers (`kernel_opt`, `var_fit`, `tail_fit`, `recondition`, `candidate_gen`, `candidate_pred`, `dp_all_del`, `acquisition`, `polish`, `simulation`, `terminal`, `other`) + full diagnostic record matching our certified schema.

### Module 5: `s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` & `stageA0_verify.py`
1. **`test_rpr_hetkg_v8.py`** (MUST pass 100% under `pytest -W error` with ZERO warnings):
   - Exhaustive verification of `solve_robust_pareto_all_deletions` ($O(m^2 \log m)$) == `solve_robust_pareto_cubic` == brute-force enumeration over ALL **2,187 six-point archives (75,087 paths, 13,122 deletion queries)** + edge cases (empty, singleton, ties, duplicate coords, out-of-box, `A=(0.1,0.1), p=0.76` vs `B=(0.2,0.2), p=1.0` counterexample!).
   - Exact `bvnorm_cdf_exact` verification against Owen's $T$ and adaptive quadrature across grid including `(0, -0.0030164324864, 0.99999)` (`err < 1e-11`).
   - Exact `analytic_switch_score` verification against independent high-accuracy adaptive quadrature (`err < 1e-9`) across: empty front, non-empty front, paid incumbent deletion/replacement, risky dominator replacement, `p=0, 1`, `rho=0, 1`, `rho=0.99999`, `v=0`, `noise=0`, rare-event log-domain ordering, and the exact **`0.075` upward jump / `-0.0375` limiting loss** regression test as $\rho \downarrow 0^+$!
   - Certified pruning verification: `0` false prunes across 50 random & real candidate menus (both top-1 and top-3 polish origins match full unpruned evaluation identically!).
   - `CachedWoodburyGP` equivalence verification: rank-1 repeat & append updates match full `recondition_woodbury_reml_model` to `< 1e-9` across `m=30, 120, 300`; `ParentReplayCached(legacy_train_shortcut=True)` matches unmodified frozen `SHetKG` discrete actions identically on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2` (`B=80`, seed `100`)!
   - Theorem 1 verification: likelihood ratio integrates to 1 (no double-counting), 1D admission matches 2D reference to `< 1e-9`, prequential regret satisfies $L_{\rm agg} \le \min(L_G, L_T) + \log 2$, Owen-$T$ second moments match Gauss-Hermite quadrature to `< 1e-10`!
   - End-to-end smoke tests for all 5 arms (`A00, A10, A01, A11, A11-Commit`) on `ED-Staff-24`, `Microgrid-BESS-24`, and `Het-RZDT2` (`B=70`, seed `100`), verifying exact budget conservation (`total_evals == B`), zero warnings, dev-seed guard rejecting `seed=300`, and zero modifications to any of the 20 protected dirs!
2. **`stageA0_verify.py`**:
   - Clean CLI executing Stage A0.1 (parent cache equivalence replay + timing breakdown), Stage A0.3a (frozen-state generator coverage `640` vs `1,600`), Stage A0.3b (high-resolution coupled-posterior full-DP **same-state action regret** at `{0, 0.25, 0.50, 0.75, 0.95}` post-init fractions with 2× resolution doubling & relative regret LCB check against `10%` veto!), and Stage A0.4 (end-to-end `A11` `B=800` exclusive-scope timing profile!).

---

## 3. Acceptance Checklist Before Finishing
1. Run `pytest -W error s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — MUST be 100% PASS, 0 warnings!
2. Run a quick Stage A0 verification pass via `stageA0_verify.py --quick` locally and report exact numbers (DP speedup vs cubic, pruning rate, cache speedup, same-state regret on `B=300`, local `B=300` wall times of `A11` vs `SHetKG`).
3. Verify `git diff --name-only` touches **ZERO** files outside `s_hetmoo_2026/s_hetmoo_v8/` and `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/`.
4. Write a concise, quantitative build report to `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_stageA0_build_report.md`.
