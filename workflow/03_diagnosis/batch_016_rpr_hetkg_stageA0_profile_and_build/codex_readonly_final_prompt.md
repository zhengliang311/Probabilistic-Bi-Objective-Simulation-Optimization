# Independent Read-Only Final Clearance Audit (`tier1`) — Round 16: Confirm `P0 = 0` on `s_hetmoo_v8/`

You are an independent `read-only` forensic auditor (`gpt-6.3-astra @ ultra`). Confirm that BOTH remaining numerical blockers (`P0-A`, `P0-B`) and the `P1-2` inline EFI repeat gap from `workflow/03_diagnosis/batch_016_rpr_hetkg_stageA0_profile_and_build/02_codex_audit_reaudit.md` are fully resolved with zero regressions.

## Exact Checks
1. Read `02_codex_audit_reaudit.md` and `codex_v8_p0_cycle2_report.md`.
2. Independently run via `python -B -c`:
   - `P0-A`: paid incumbent `(0.8, 0.8), p=0.9, rho=0.075, sd=0, b=1` vs openings `(0.2, 0.2), p=0.5, rho=(0.07, 0.075), sd=0, b=1` -> confirm paid repeat scores `1.07767426e-19` and wins under BOTH `prune=True` and `prune=False`, AND `-0.0375` limiting forced-deletion loss at `p=0.75, rho->0+` is intact!
   - `P0-B`: paid front `(0.2, 0.2), p=1` vs openings `(0.5, 0.5), p=0.9, rho=0.1`, SDs `0.03, 0.03125` at batch sizes `2, 512, 1600` (both `prune=True/False`) AND live `A00` `_screen` 256-row batch -> confirm batch-size invariance and Opening 2 winning at `7.64617017e-25`!
   - `P1-2`: confirm injected `1e-6` shift into inline feasibility-discovery repeat score fails `numerically_equivalent` and `identical`, while unmodified B=80 replays pass!
3. Confirm `git diff --stat HEAD` is empty across all 20 protected directories, all 5 live arms remain 100% pure Python/NumPy/SciPy, and `100..104` seed isolation holds.
4. Run `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` and confirm `103/103` PASS with 0 warnings.

Output a crisp English verdict: **`PASS (P0 = 0)`** or **`BLOCKED (P0 = N)`**.
