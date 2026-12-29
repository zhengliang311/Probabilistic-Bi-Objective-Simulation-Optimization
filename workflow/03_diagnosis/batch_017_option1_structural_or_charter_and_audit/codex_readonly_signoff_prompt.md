# Independent Read-Only Sign-Off Audit — Round 17 Cycle-1 (`s_hetmoo_cov` Option 1 Structural OR Package)

You are acting as an **independent read-only forensic auditor (`gpt-6.3-astra @ ultra`, `sandbox=read-only`)** performing the post-repair sign-off audit of `s_hetmoo_2026/s_hetmoo_cov/` and its refreshed verification artifacts.
Do NOT edit any files. Reply concisely in **English**.

## Audit Context
The prior audit (`workflow/03_diagnosis/batch_017_option1_structural_or_charter_and_audit/02_codex_audit.md`) reported `FAIL (P0 = 1, P1 = 5, P2 = 2)`:
- `P0-01`: Python vs Native C mismatch for `np.float32(.15)` risk parameter (`1.99e-7`).
- `P1-01`: `evaluate_neutral_l2` out-of-reference filtering.
- `P1-02`: `_menu_level` explicit held-out vs all-scramble fields.
- `P1-03`: `_selectors` distinguishing `dominated_eligible` vs strictly-safer `dominated_safer` (`p[i] > p[dom].max()`).
- `P1-04`: Direct coverage-invariant `u_cov` formula (`[[.2,.2]]` vs `[[.2,.2],[.7,.7]]`).
- `P1-05`: `workflow/ROADMAP.md` exact Lean 4 proof scope statement.
- `P2-01` & `P2-02`: Unused `vn` variable & explicit native compiler (`CC`) testing.

In addition, the **full-resolution 5,337-action × 16-scramble × 1,024-draw Microgrid-BESS-24 (`frac = 0.25`) counterfactual** has now been completed on HPC Slurm leases (128/128 shards, 0 failed) and merged into:
- `s_hetmoo_2026/s_hetmoo_cov/verification/full_menu_MG_frac1_sharp_w.json`
- `s_hetmoo_2026/s_hetmoo_cov/verification/full_menu_MG_frac1_neutral_l2.json`
- `s_hetmoo_2026/s_hetmoo_cov/verification/full_menu_MG_frac1_ranks.json`
and all offline verification JSONs (`terminal_selectors.json`, `fh_dev.json`, `shetkg_prod.json`, `v72_mech.json`) have been refreshed with the repaired code.

## Mandatory Sign-Off Checks
1. **Verify `P0-01` & `P1-01..P1-05` & `P2-01..P2-02` Closed**:
   - Inspect `coverage_dp.py`, `_coverage_dp_c.py`, `offline_studies.py`, `test_s_hetmoo_cov.py`, and `workflow/ROADMAP.md` line-by-line for every repaired item.
   - Verify no regression or new P0/P1 was introduced (including inspecting `realized_utilities` at small `beta` and verifying `b_ge2 == 0` / `beta = 0.25` behavior).
2. **Verify Native C + Python Parity & Full Test Suite**:
   - Run `pytest -p no:cacheprovider -W error -q s_hetmoo_2026/s_hetmoo_cov/test_s_hetmoo_cov.py` with `PYTHONPATH=s_hetmoo_2026`, `PYTHONDONTWRITEBYTECODE=1`, AND `CC=C:\Users\Liang\.elan\toolchains\leanprover--lean4---v4.37.1\bin\clang.exe` (confirming native C `_load() is not None` and `36/36 PASS`, including `np.float32(.15)` exact `1.0`!).
   - Verify `s_hetmoo_2026/s_hetmoo_cov/__pycache__` is NOT created.
3. **Verify Lean 4.37.1 Kernel Proof**:
   - Run `lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` with `ELAN_TOOLCHAIN=leanprover/lean4:v4.37.1` -> confirm exit 0, zero warnings, standard axioms only (`propext`, `Quot.sound`), and exact alignment with `workflow/ROADMAP.md:69`.
4. **Verify Refreshed Verification Artifacts & Full-Menu MG Counterfactual**:
   - Audit `full_menu_MG_frac1_sharp_w.json`, `full_menu_MG_frac1_neutral_l2.json`, and `full_menu_MG_frac1_ranks.json`:
     - Verify `action 5266 (site 1755, b=2)` == `s.chosen` is `#1/5,337` under BOTH `sharp_w` and `neutral_l2` (full-menu regret `0.00%`, Fieller 95% LCB `0.0%`, `stable=True`, zero cluster displacement).
     - Verify `action 678 (site 226, b=1)` drops to `#97/5,337`.
     - Verify `single_site` (`action 5265`, `site 1755, b=1`, `#14/5,337`) suffers held-out coupled loss `~2.45%` (Fieller LCB `~2.38%`, `stable=True`).
     - Verify explicit `heldout_challenger.heldout_gain` vs `all_scramble_gain` arithmetic matches the saved 8-scramble raw `heldout` vectors!
   - Audit refreshed `terminal_selectors.json` (verify `dominated_eligible` vs `dominated_safer` values across all 15 snapshots) and refreshed `fh_dev.json`, `shetkg_prod.json`, `v72_mech.json` (verify exact `1,459/1,459` stored `u_beta` agreement, `14` sign flips, `0` Holm significance flips, transparent missing-report accounting).
5. **Protected Directories & Blind Seed Integrity**:
   - Confirm `git diff --name-only HEAD` contains ONLY `workflow/ROADMAP.md` (`0` edits to all 22 protected directories, `0` blind `300..319` runs, `0` unpublished Tan precursor items).

## Output Format
- **Overall Verdict**: `PASS (P0 = 0)` or `FAIL (P0 > 0)`
- **Closed Items Checklist** (`P0-01`, `P1-01..P1-05`, `P2-01..P2-02`)
- **Any Remaining P0/P1/P2 Findings**
- **Full-Menu MG & Refreshed Artifact Verification Summary**
- **Verification Command Log** (exact commands + exit codes).
