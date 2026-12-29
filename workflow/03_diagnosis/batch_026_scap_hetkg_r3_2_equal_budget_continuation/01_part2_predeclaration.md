# Round 26 Part 2 Predeclaration: Single Equal-Budget Common-Continuation Candidate (`ContQ_HalfHorizon`)

- **Date**: 2026-12-30
- **Round**: Code Hub Round 26 (`batch_026_scap_hetkg_r3_2_equal_budget_continuation`)
- **Predeclaration Basis**: Strictly Part 1 fixed-history read-only shadow diagnostics (`exp_cont/part1_fixed_history_report.md`, `part1_fixed_history_results.json`; **ZERO** new policy trajectories executed prior to this predeclaration).

## 1. Evidence-Based Selection From Part 1 (Zero Trajectory Peeking)

Part 1 evaluated all 5 equal-budget continuation forms across the 10 frozen unmodified `c64` trajectories (`ED-Staff-24 B=300` and `Het-RZDT2 B=300`, `seeds 100..104`, `1,582` optional steps, `0.0` replay diff, `0.0` max degenerate $|\Delta|$ across `950/7,745` ties):

| Candidate | `ED` Win / `>2SE` % | `ED s102` Empty Win % | `RZDT2` Win / `>2SE` % | `RZDT2` 3-Late Zero Win % | `RZDT2` 3-Late Zero Elig Gain (`a -> b`) | `ED / RZ` Fresh Cost |
|---|---:|---:|---:|---:|---:|---:|
| `Cont1_Exact` (`k=1`) | 28.45 / 4.31 | **42.55** | 27.68 / 3.66 | 25.75 | `+0.34 pp` (`s104`: `+0.000 pp`) | 0.058 / 0.064 |
| `Cont2_TwoPair` (`k=min(2,H//2)`) | 26.35 / 4.31 | 38.30 | 29.85 / 2.58 | 29.64 | `+1.35 pp` | 0.123 / 0.096 |
| **`ContQ_HalfHorizon` (`k=max(1,H//4)`)** | **5.05 / 0.00** | **12.77** (`0% >2SE`) | **29.72 / 2.44** | **32.63** (`s100`: `70.40%`) | **`+7.87 pp`** (`23x Cont1`) | **0.860 / 0.919** |
| `ContH_FullCommit` (`k=H//2`) | 0.74 / 0.00 | 0.00 | 6.78 / 0.95 | 8.68 | `+10.10 pp` | 6.778 / 4.664 |
| `Cont1_ProbWeighted` | 29.43 / 7.76 | 31.91 | 27.68 / 10.18 | — (`0/339` zero nom.) | — | 0.036 / 0.050 |

**Decision-Theoretic Verdict**:
1. **`Cont1_Exact` (`k=1`) is falsified on fixed histories**: Because greedy's surrogate weights `w_i` are probability-weighted, greedy abandons low-probability challenger `b` after 1 forced pair (`+0.34 pp` eligibility gain, `+0.000 pp` on `s104`, 24/28 `s104` wins unrelated to `b`'s certification), while firing MORE frequently on `ED` (`28.45%`, `42.55%` on `s102 empty`) than on `RZDT2` (`27.68%`).
2. **`ContH_FullCommit` (`k=H//2`) is an over-committed strawman**: Spending 100% of remaining budget on a single site displaces `4.66–6.78` fresh openings (`Lost = 37–62%`), collapsing `RZDT2` win rate to `6.78%` (`Mean Δ = -18.5e-3`).
3. **`ContQ_HalfHorizon` (`k=max(1, H//4)` pairs = 50% of remaining horizon committed to certifying `b` + 50% completed by `Plan.greedy`)** cleanly separates the two regimes with **zero tuned magic parameters**: `5.9x` higher win rate on `RZDT2` (`29.72%`, `32.63%` on failing late states, `+7.87 pp` certification gain) than on `ED` (`5.05%`, `3.29%` on nonempty, `0.00% >2SE`, `Mean Δ = -5.08e-3` exposing the `0.86` fresh-opening opportunity cost), only `+1.41s / 300-call run` overhead, and **`1,099 / 1,100` core physical LOC**.

## 2. Exact Frozen Specification of the Single Predeclared Candidate (`ContQ_HalfHorizon`)

1. **Base Architecture**: `DP4c_K2_64Anti` (`c64`, `sources_64()`), preserving all 3 split channels (`f1, f2, G`), paid prequential odds, variance estimator, structural proposals, and terminal `.75` eligibility rule.
2. **Unselected Paid Challenger Nomination**:
   - In `revelation(f, p, paid, mask, X)` (or helper), compute `u = p[paid]`, `win = inside(f[paid], np.maximum(u, np.eye(len(u)))) if len(u) else u`, `prize = np.where(selected[paid], 0.0, win - sol.value)`.
   - If `prize.max(initial=0.0) > 1e-12`, select `label` maximizing `prize` with deterministic tie-breaking by `tuple(X[i])`; challenger pair is `b = m + label` (affordable iff `H >= 2`).
3. **Isolated Continuation Stream**:
   - In `Policy.__init__`, spawn `self.cont = rng.spawn(1)[0]` once, used ONLY for the equal-budget continuation comparison AFTER short-price leader `a` is chosen via `rng` (ensuring conditional independence of `(n_a, n_b)` draws with single-pair Hoeffding bound and zero perturbation of `c64` RNG consumption).
4. **Equal-Budget Common Continuation**:
   - Given short-price leader `a`, if `H >= 2`, `label is not None`, and `b != a`:
     - Construct `n_a = Plan.complete(H, [a])` (cost `= H`) and `n_b = Plan.complete(H, [b] * max(1, H // 4))` (cost `= H`) using the exact shared `Plan.greedy` loop.
     - If `np.bincount(n_a, minlength=2*m)` equals `np.bincount(n_b, minlength=2*m)`, retain `a` identically (`delta = 0.0`).
     - Otherwise draw `z = cont_rng.standard_normal((32, m)); nc = np.vstack([z, -z])` and compute `delta = float((self.kg(n_b, nc, 0.0) - self.kg(n_a, nc, 0.0)).mean())`.
     - Execute `[b]` iff `delta > 1e-12`, else execute `[a]`. (Always execute ONE single block; never commit multi-block open-loop execution.)
5. **Core Physical LOC Cap**: `<= 1,100` across the 5 `s_hetmoo_scap` modules (`runner.py`, `acquisition_report.py`, `variance_event.py`, `mean_proposals.py`, `__init__.py`).

## 3. Hard Stop-Screen & Conditional Gate A Rules (Zero Rounding)

- **Part 2 Stop-Screen (10 Runs: `ED-Staff-24 B=300` + `Het-RZDT2 B=300`, `seeds 100..104`)**:
  - `ED-Staff-24 B=300`: `U >= 0.15` AND `pos_hv == 5/5`.
  - `Het-RZDT2 B=300`: `Rep HVr >= 0.960` AND `dual >= 4/5`.
  - **STOP IMMEDIATELY** if either cell fails!
- **Part 3 Full Gate A + Controls (Executed ONLY if Part 2 Passes 2/2)**:
  - Remaining 4 Full cells (`Microgrid-800`, `Nonlin-500`, `Spectral-500`, `Null-800`) + `NoCrossSiteVar` (`MG, NL, SP`) + slope-preserving `NoSplit` (`NL, SP`) + fixed-action `NoCross` invariance + exact 5-file core LOC `<= 1,100`.
