# Independent Read-Only Final Confirmation Audit — `FH-HetKG` v7 (`V7_SOURCE_SHA256 = c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51`)

You are an **independent, adversarial read-only forensic auditor** (`sandbox: read-only`). Do NOT modify any repository files.
Your Cycle-1 re-audit (`02_codex_audit_verify.md`) already certified `P0-A`, `P0-C`, `P0-D`, `P1-B`, `P1-C`, and the `K=4` upgrade **CLOSED**, leaving ONLY `P0-B` (intermediate-tilt admission integration) and `P1-D` (delivered-coordinate reconciliation in `runner_v7.py`). Cycle 2 edited ONLY `surrogate_v7.py`, `runner_v7.py`, and `test_fh_hetkg_v7.py`.

## Mandatory Focused Final Verification (Execute Independently In-Memory — Zero File Writes!)
1. **File & Protected Dir Isolation**: Verify `git diff --name-only HEAD -- <14 protected dirs>` is empty (`0` changes), verify `allocation_v7.py`, `optimizer_v7.py`, and all 3 cluster scripts are unchanged from Cycle 1 (`cc7b2f...` except the 3 edited files), and confirm `V7_SOURCE_SHA256 = c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51` + `55/55` frozen Git dependencies.
2. **`P0-B` Closure (Intermediate-Tilt Admission Integration)**:
   - Independently re-verify ALL 5 counterexamples from `02_codex_audit_verify.md` §3 (`V_A` at `lam=0.35, 0.70`, `V_B` at `lam=0.35, 0.70`, and the actual fitted `Homo-Null-20 B=160 s=104` site-0 state `-> 0.751794374332 > 0.75`) PLUS probe 4–6 NEW adversarial intermediate-tilt cases (including correlated `(mu, h, a, kappa)`, narrow `s_mu`, degenerate `s_mu = 0`, and near-boundary `0.749 / 0.751`) against independent high-order quadrature! Verify `< 1e-6` accuracy and ZERO erroneous `.75` crossings!
   - Also confirm zero regression on all 8 original `02_codex_audit.md` witnesses and `lam = 0, 1` endpoints!
3. **`P1-D` Closure (Delivered-Coordinate Reconciliation)**:
   - Independently replay BOTH `P1-D` mutations from `02_codex_audit_verify.md` §4 (`n_audit_repeats` `0 -> 1` violating max unique designs; internally balanced fields claiming zero sequential repeats despite 17 continuation draws) plus draw-1 interruption checks on BOTH `validate_v7_record` and `analyze_v7_dev_on_hpc._validate_row`. Verify every mutation is REJECTED while valid records PASS!
4. **Full Test Suite & Builders**:
   - Run `pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v` (`PYTHONDONTWRITEBYTECODE=1`, `-p no:cacheprovider`) and confirm **69/69 passed, 0 warnings**, plus `build_v7_ident_pilot.py` and `build_v7_dev_pilot.py` exit `0`.

## Required Output Format (Strictly English)
Report concise, verifiable tables and conclude with:
- `Verdict: PASS` (if `P0 Count == 0`) or `Verdict: FAIL` (if `P0 Count > 0`)
- `P0 Count: <N>`
- `P1 Count: <M>`
- `P2 Count: <K>`
