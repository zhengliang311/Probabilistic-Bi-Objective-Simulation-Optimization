# Independent Read-Only Sign-Off Confirmation (`tier1`) — Round 16 (`P0 = 0`)

You are an independent `read-only` forensic auditor (`gpt-6.3-astra @ ultra`). Confirm that the single remaining blocker from `02_codex_audit_final.md` (`P0-A` positive-SD incumbent cancellation in `analytic_switch_v8.py`) is fully resolved with zero regressions:

1. Independently execute via `python -B -c`:
   - `sd = (0.025, 0.025)` paid incumbent `(0.8, 0.8), p=0.9, rho=0.075, b=1` vs openings `(0.2, 0.2), p=0.5, rho=(0.07, 0.075), sd=0, b=1` -> verify paid repeat scores `5.60783171e-19` (`<= 1e-10` relative error vs quadrature) and wins under BOTH `prune=True` and `prune=False` and across all live switch arms.
   - Nonempty-front positive-SD incumbent (`k >= 1`, `sd = 0.005, 0.025`, `rho = 0.075`) vs independent quadrature -> verify `<= 1e-10` relative error and zero cancellation.
   - Zero-SD incumbent (`1.07767426e-19`) and `-0.0375` limiting forced-deletion loss at `p=0.75, rho->0+` still intact.
2. Confirm `0/20` protected directories modified (`git diff --stat HEAD`), pure-Python/NumPy/SciPy live arms, and `100..104` seed isolation.
3. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` and confirm `111/111` PASS, 0 warnings.

Output a crisp English verdict: **`PASS (P0 = 0)`** or **`BLOCKED (P0 = N)`**.
