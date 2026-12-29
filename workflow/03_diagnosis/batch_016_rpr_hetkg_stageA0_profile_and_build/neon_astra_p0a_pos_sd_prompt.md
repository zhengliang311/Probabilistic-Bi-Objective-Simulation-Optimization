# Neon Surgical Harness Prompt — Round 16 Final 1-Item Algebraic Fix (`P0-A` Positive-SD Incumbent Cancellation in `analytic_switch_v8.py`)

## 1. Exact Blocker from `02_codex_audit_final.md`
Every single check (`P0-1, P0-2, P0-4, P0-B, P1-1, P1-2, P1-4`, protected dirs, live Python fairness, seed isolation, 103/103 tests) PASSED — except ONE final edge case in `analytic_switch_v8.py:466–473`:
- Paid incumbent `(0.8, 0.8), p=0.9, rho=0.075, b=1`, **positive objective SD `sd = (0.025, 0.025)`** vs openings `(0.2, 0.2), p=0.5, rho=(0.07, 0.075), sd=0, b=1`.
- Independent quadrature: paid repeat = **`+5.60783171e-19`** (winner!), opening 1 = `2.86102521e-26`, opening 2 = `2.38788150e-23`.
- Current code: `mass = 0.9999999999999987 < 1.0` bypasses the `mass == 1.` branch, so `base - loss` suffers `V - V` cancellation (`-6.831e-18`), letting Opening 2 win!

## 2. File Whitelist
ONLY edit `s_hetmoo_2026/s_hetmoo_v8/analytic_switch_v8.py` and `s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py`. ZERO edits to all 20 protected directories or any other file!

## 3. Exact Cancellation-Free Algebraic Fix (Works for ANY `sd >= 0` AND BOTH Empty & Nonempty `path`!)
For any paid incumbent `r` with `replay[r] == True` (`means[r] == f[id]`, `admission[r] == p[id]`, `p[id] >= c`):
Let `(i_0, j_0)` be the unique order cell of `path = C \setminus \{id\}` containing `(mu_x, mu_y) = means[r]`, with x-interval `[a_x, b_x]` (`a_x < mu_x < b_x`, `b_x = x_R`) and y-interval `[a_y, b_y]` (`a_y < mu_y < b_y`, `b_y = y_L`).
1. On cell `(i_0, j_0)` at fixed probability `p = admission[r] >= c`, the insertion value `B_{00}(X, Y; p)` is **EXACTLY BILINEAR in `(b_x - X)` and `(b_y - Y)`**:
   $$B_{00}(X, Y; p) = \alpha_0 + \alpha_x (b_x - X) + \alpha_y (b_y - Y) + \alpha_{xy} (b_x - X)(b_y - Y),$$
   where at `(X, Y) = (mu_x, mu_y)` it equals **$V$ identically** (`B_{00}(mu_x, mu_y; p) - d_j == loss[r]` identically!).
   Specifically, write `B_{00}(X, Y; p) - d_j`:
   - Recall in `_cell_excess`:
     - `left = prefix[L] + height[L] * (X - x_L)` -> linear in `(b_x - X)`!
     - `right = (prefix[-1] - prefix[nxt]) + span * [(Y - y_nxt)*(p_nxt - c)/beta + (1 - Y)*p_nxt]` -> linear in `(b_y - Y)`!
     - `mid = (b_x - X) * [(b_y - Y)*(p - c)/beta + (1 - b_y)*max(p_L, p)] + span * (1 - Y) * max(p - p_nxt, 0)` -> bilinear in `(b_x - X)` and `(b_y - Y)`!
   - Therefore, on cell `(i_0, j_0)` (whenever `B_{00}(X, Y; p) >= d_j` across cell `(i_0, j_0)` — in particular ALWAYS when `loss[r] = V - d_j > 0` and `(mu_x, mu_y)` is well inside cell `(i_0, j_0)`!), we have the **EXACT 1-LINE MILLS-RATIO IDENTITIES** (ZERO `1 - 1` or `V - V` subtraction!):
     For `X ~ N(mu, sd^2)` on `[a, b]` with `a < mu < b`:
     - Exact missing mass: `1 - w = ndtr((a - mu)/sd) + ndtr((mu - b)/sd)` (with `0` when `a == -inf` or `sd == 0`).
     - Exact first-moment residual `delta_u = E[(b - X) 1_{[a,b]}] - (b - mu)`:
       $$\delta_u = \text{EI}(\mu - b, \sigma) - (b - a)\,\Phi\!\left(\frac{a - \mu}{\sigma}\right) - \text{EI}(a - \mu, \sigma),$$
       where each `EI` uses our P0-B Mills-ratio `_ei` (exact to 16 significant digits down to `1e-308`!).
     - Exact product residual `E[(b_x - X)(b_y - Y) 1_{cell_0}] - (b_x - mu_x)(b_y - mu_y)`:
       $$= (b_x - \mu_x)\,\delta_y + (b_y - \mu_y)\,\delta_x + \delta_x \delta_y!$$
   - Thus replacing the naive `w_x w_y * (B_{00}(mx, my; p) - d_j) - (V - d_j)` on cell `(i_0, j_0)` with the exact residual:
     $$\Delta_{00} = -(\alpha_0 - d_j)\,\delta_{w,00} + \alpha_x\big(\delta_x w_y - (b_x - \mu_x)\delta_{w,y}\big) + \alpha_y\big(\delta_y w_x - (b_y - \mu_y)\delta_{w,x}\big) + \alpha_{xy}\big((b_x - \mu_x)\delta_y + (b_y - \mu_y)\delta_x + \delta_x\delta_y\big),$$
     where `delta_{w,00} = delta_{w,x} + w_x * delta_{w,y}` (`= 1 - w_x w_y`, ZERO cancellation!), plus the sum of all OTHER cells `(i, j) != (i_0, j_0)` (each strictly nonnegative!), cancels `V - V` **ALGEBRAICALLY TO 16 SIGNIFICANT DIGITS FOR EVERY `sd >= 0` AND EVERY FRONT SIZE `k >= 0`**!
   - **Check**: verify on the exact audit fixture (`mean=(0.8, 0.8), sd=(0.025, 0.025), p=0.9, rho=0.075, empty path`):
     - `alpha_0 = alpha_x = alpha_y = 0, alpha_xy = 0.6`, `delta_x = delta_y = _ei(-0.2, 0.025) ≈ 1.8875e-18` -> `Delta_00 = 0.6 * (0.2*delta_y + 0.2*delta_x + delta_x*delta_y) ≈ 4.530e-19`, plus `tail ≈ 1.0777e-19` = **`+5.60783171e-19` EXACT!!**
   - **Also check a NONEMPTY `path` (`k >= 1`) with `sd = 0.025` (or `sd = 0.005`)**: verify against independent 2D quadrature (`scipy.integrate.dblquad` / high-precision Gauss-Hermite) to `< 1e-10` relative error!
   - Guard carefully: only apply the exact algebraic decomposition on cell `(i_0, j_0)` when cell `(i_0, j_0)` has positive excess `gap_00 + ... >= 0` (i.e. `B_{00}(mx, my; p) >= d_j`, which is guaranteed for `replay[r]` whenever `loss[r] > 0` and `(mx, my)` stays on the positive side of `d_j`; if `B_{00}(mx, my; p) < d_j` due to huge `sd`, `base - loss` is `O(1)` and has zero cancellation anyway!).

## 4. Mandatory Verification
1. Add regression tests in `test_rpr_hetkg_v8.py` covering:
   - Exact audit counterexample (`sd = 0.025`, empty path) -> paid repeat scores `5.60783171e-19` (`<= 1e-10` rel error) and WINS under BOTH `prune=True` and `prune=False`, and in all 3 live switch arms!
   - Nonempty-path incumbent with small positive `sd` (e.g., 2-point and 3-point fronts, `sd = 0.005, 0.025`, `rho = 0.075`) matching independent high-precision numerical quadrature to `< 1e-10` relative error!
2. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` — **100% PASS, 0 warnings**!
3. Verify `0/20` protected directories modified (`git diff --stat HEAD` empty across all 20 dirs).

Reply in English. Be exact and concise.
