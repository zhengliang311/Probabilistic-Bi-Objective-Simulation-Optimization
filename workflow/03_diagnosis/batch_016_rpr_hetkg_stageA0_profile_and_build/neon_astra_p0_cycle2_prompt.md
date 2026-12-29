# Neon Surgical Harness Prompt — Round 16 P0-Clearance Cycle 2 (Final 2 Edge-Case P0s + P1-2 Inline Repeat Coverage)

Read `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit_reaudit.md`. All 7 original counterexamples passed (`P0-1, P0-2, P0-4, P1-1, P1-4` PASS), leaving **ONLY 2 subtle numerical P0s** and 1 minor `P1-2` gap to reach **`PASS (P0 = 0)`**:

## File Whitelist
ONLY edit `s_hetmoo_2026/s_hetmoo_v8/analytic_switch_v8.py`, `s_hetmoo_2026/s_hetmoo_v8/optimizer_v8.py`, and `s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` (+ report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_p0_cycle2_report.md`). ZERO edits to all 20 protected directories, ZERO edits to `_batch_dp_c_v8.py` or snapshots!

## Exact Required Fixes

### 1. `P0-A`: Eliminate Catastrophic Cancellation on Paid Incumbents in `_switch` / `_cell_excess` (`analytic_switch_v8.py:435–438,482–495`)
- **Counterexample**: Paid incumbent at `(0.8, 0.8), p=0.9, rho=0.075, sd=0, b=1` vs two openings at `(0.2, 0.2), p=0.5, rho=(0.07, 0.075), sd=0, b=1`.
  - Independent quadrature gives paid repeat **`+1.07767426e-19`** (winner!), opening 1 `2.86102521e-26`, opening 2 `2.38788150e-23`.
  - Current `_switch` computes `d_j - V + excess` where `excess ≈ V + 1.0777e-19`, canceling out to `-3.469e-18` so opening 2 wrongly beats paid repeat!
- **Exact Algebraic Fix (Put-Call Parity + Baseline Decomposition)**:
  - For every strike $t < p$ in `_cell_excess` (or whenever `d_j < V`, i.e., paid incumbents with $p_j \ge c$!):
    - Use exact put-call identities:
      $$T(p, \rho, c) = 1 - T(1 - p, \rho, 1 - c), \qquad K(p, \rho, t) = (p - t) + K(1 - p, \rho, 1 - t) \quad (t < p).$$
    - Then the affine baseline at $P' = p$ is:
      $$B_{\rm base} = d_j + \sum_R w_R \left[ J_R + s_R (p - c) + \sum_{t_{R\ell} < p} \Delta s_{R\ell}(p - t_{R\ell}) \right] = \mathbb{E}_R\big[\max(B_R(p), d_j)\big] \quad (\text{when } p \ge c).$$
    - Notice when `ids[r]` is a paid incumbent with `sds == 0`, `means == f[id]`, and `admission == p[id]`, **$B_{\rm base} - V$ IS IDENTICALLY `0.0`** (cancel it algebraically or evaluate `B_base - V` with exact cancellation check — wait: verify even when `sds > 0` or `means != f_j` that `B_base - V` is computed cleanly and added to the put-tail terms `-J_R T(1-p, rho, 1-c) + s_R K(1-p, rho, 1-c) + sum_{t<p} Delta s K(1-p, rho, 1-t) + sum_{t>=p} Delta s K(p, rho, t)`!).
    - Specifically, for `ids[r]` with `p >= c`: split every strike term at `t < p` into its linear part `(p - t)` (accumulated into `base_excess`) plus its strictly nonnegative put-tail `K(1 - p, rho, 1 - t)` (accumulated into `tail_excess`, which is **NEVER** canceled against `V`!). For deterministic incumbent replay (`ids < len(p)`, `sds == 0`, `means == f[id]`, `admission == p[id]`, `p >= c`), the single cell `R` reproduces `V` identically (`d_j + base_excess - V == 0.0` identically!), so setting that exact deterministic baseline difference to `0.0` leaves pure `tail_excess / b = +1.07767426e-19` with **ZERO cancellation error** (and for general `sds > 0` or changed `means`, `d_j + base_excess - V + tail_excess` is mathematically identical to `d_j - V + excess` while preserving put-call precision for all `t < p`!)!
    - Also verify the `-0.0375` limiting forced-deletion loss at `p = c = 0.75, rho -> 0+` is 100% preserved (at `p = c`, `J_R T(c) - J_R = -J_R T(1-c) -> -J_R / 2 = -0.0375`!).
- **Regression test**: Reproduce the exact audit counterexample (`incumbent rho = 0.075`) and assert paid repeat scores `1.07767426e-19` within `1e-10` relative error and WINS over both openings under BOTH `prune=True` and `prune=False`!

### 2. `P0-B`: Fix `_ei` Far-Left Tail (`z < -9`) Dropping Representable Positive Values in Large Batches (`analytic_switch_v8.py:221–235`)
- **Counterexample**: Paid front `(0.2, 0.2), p=1`, openings with means `(0.5, 0.5), p=0.9, rho=0.1`, SDs `0.03` and `0.03125` padded to 512 or 1,600 rows -> batch size 2 gives `1.345e-26 vs 7.646e-25` (Opening 2 wins), while batch size 512/1,600 returns `0 vs 0` (Opening 1 wins)!
- **Exact Fix**:
  - In `_ei(diff, sd)`: **NEVER set `z < -9` to `0.0`!!**
  - For `z > 9.0`: `_ei == diff` to `< 1e-19 * diff` (100% safe fast-path!).
  - For `z < -9.0` (where `diff * ndtr(z) + sd * phi(z)` would suffer cancellation in float64!): compute the **EXACT cancellation-free Mills-ratio formula** (already used in `log_E_area`!):
    $$\text{EI}(z) = \text{sd} \cdot \phi(z) \cdot \left(1 - (-z)\sqrt{\frac{\pi}{2}}\operatorname{erfcx}\!\left(\frac{-z}{\sqrt{2}}\right)\right)$$
    (and asymptotic series `x*(1 - x*(3 - x*(15 - 105*x)))` for `a = -z > 100`, where `x = 1/a^2`), returning exact float64 down to `1e-308` **INDEPENDENT OF BATCH SIZE**!!
  - Verify `_ei` is **100% batch-size invariant** (`batch=2` bit-for-bit identical to `batch=512` and `batch=1600`) AND agrees with arbitrary-precision `mpmath` integration to `< 1e-13` relative error at `z = -10, -15, -20, -30`!
- **Regression test**: Reproduce the exact audit counterexample at `batch = 2, 512, 1600` (both `prune=True` and `prune=False`) AND live `A00` `_screen` with 256-row batch -> assert Opening 2 (`7.64617017e-25`) wins identically in ALL batch sizes!

### 3. `P1-2` Remaining Gap: Check Inline Feasibility-Discovery Repeat Scores in `_profile_parent` (`optimizer_v8.py:208–222`)
- In `_profile_parent` (`optimizer_v8.py`): also verify the inline feasibility-discovery repeat scores from `s_hetmoo_v2/optimizer_v2.py:810–825` (which compute `best_rep_score` from `tr_pred["m_zeta"]` and `tr_pred["v_zeta"]` when `feas_discovery=True` without calling `compute_kg_rep`!) by recording the `tr_pred` repeat-feasibility arrays (`m_zeta`, `v_zeta` -> exact inline EFI scores) during `_predict_all` or wrapping the repeat-score check so any `> 1e-9` rank-preserving shift on inline feasibility-discovery repeat scores sets `numerically_equivalent=False` and `identical=False`!
- **Regression test**: Inject a rank-preserving `1e-6` shift into an ED step-25 inline feasibility-discovery repeat score -> assert `numerically_equivalent is False` and `identical is False`, while unmodified B=80 replays on ED, MG, RZ all pass!

## Mandatory Verification
1. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings**!
2. Verify `0/20` protected directories modified (`git diff --stat HEAD` empty across all 20 dirs).
3. Write concise report `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/codex_v8_p0_cycle2_report.md`.

Reply in English. Be exact and airtight.
