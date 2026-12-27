# Independent Read-Only Re-Audit (Cycle 1 Confirmation) — `FH-HetKG` v7 (`s_hetmoo_v7/` & `cluster/fh_hetkg_v7_dev_20261227/`)

You are an **independent, adversarial read-only forensic auditor** (`sandbox: read-only`). Do NOT modify any repository files.
Your prior audit (`workflow/03_diagnosis/batch_010_fh_hetkg_v7_stopping_build/02_codex_audit.md`) found 4 blocking P0s (`P0-A`, `P0-B`, `P0-C`, `P0-D`) and 3 P1s (`P1-A`, `P1-B`, `P1-C`). Cycle 1 repaired `P0-A`, `P0-B`, `P0-C`, `P0-D`, `P1-B`, `P1-C`, and upgraded the frozen finite observation experiment from `K=3` to `K=4` (`495` recombining states at `h=8`).

## Mandatory Re-Audit Verification (Execute Independently In-Memory — Zero File Writes!)

1. **Protected Directory Isolation (14 Dirs)**: Confirm `git diff --name-only HEAD -- <14 protected dirs>` is empty (`0` changes) and inspect `V7_SOURCE_SHA256` + `55/55` frozen git-tracked dependencies.
2. **`P0-A` Closure + `K=4` Planning/Execution Exactness**:
   - Re-run the exact `P0-A` singleton incumbent witness (`f=(0.7,0.7), v=(0.01,0.01), noise=(0.01,0.01), ref=(1.2,1.5)`) AND replay quadrature objective nodes through `PartitionSpec.bin(y)` across ALL 3 `K=4` partition kinds (`objective`, `constraint`, `entry`) and actual `Het-RZDT2` selected jobs. Verify discrepancy `< 1e-14`.
   - Independently verify `K=4` `COUNT_GRIDS[8]` (`495` states representing `87,381` ordered tree nodes), forced-duration tower identities (`< 1e-12`), Path A stopping vs full ordered tree (`< 1e-12`) + sup-norm LP bound, and Path B `4^r` (`16` branches/pair) vs exhaustive enumeration (`< 1e-12`) + 1-fractional-job LP certificate!
3. **`P0-B` Closure (Tilted & Correlated Admission Integration)**:
   - Independently re-verify ALL 8 adversarial counterexamples from `02_codex_audit.md` (`(-1.8, diag(0.01,0.01,0.25,0.04)) -> 0.61969969`, the fitted `AlwaysTilt` Het-RZDT2 state `-> 0.74072856 < 0.75`, uncertain offset `lam=0.5/1`, correlated offset-location `lam=1`, Gaussian `rho=+/-0.95`, rank-deficient `rho=-1`, rare tail `mu=4`) PLUS probe NEW adversarial `lam=0.35/0.7` uncertain-scale-and-tilt states near `0.75`! Verify `< 1e-5` error and ZERO erroneous `.75` crossings!
4. **`P0-C` Closure (Strict Interrupted-Episode & Budget Validation)**:
   - Independently mutate a real interrupted two-site record with ALL 7 mutations from `02_codex_audit.md` (`suffix=[]`, `suffix=[0,0]`, `n_replications=-1`, `total_physical_evals=0`, `n_audit_repeats=65`, `n_seq_rep=65`, plus probe-phase interruption with nonempty suffix!) and verify BOTH `validate_v7_record` AND `analyze_v7_dev_on_hpc._validate_row` REJECT every single mutation while accepting valid interrupted records!
5. **`P0-D` Closure (`np.timedelta64` Seed Guard)**:
   - Verify `np.timedelta64(100, "ns")`, `bool`, `float`, `300..319` are all rejected BEFORE RNG/problem construction at `FHHetKGOptimizer.run`, `run_single_experiment`, and `shard_binding`, while standard Python `int` and `np.int64`/`np.uint64` in `100..104` are accepted.
6. **`P1-B` & `P1-C` Closure + Regression Hunt**:
   - Re-verify `P1-B` (`(-2,4,-13,-1,4)` and `(-1,1,-11,-1,-2)` give positive Schur remainder `1 - v * info[0,0] > 0` without false rollback!) and `P1-C` (`V=diag(0,0,0.05,0.04)` has zero mislabeled atoms).
   - Check `pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v` (`0 warnings`, `0 failures`) AND check `build_v7_ident_pilot.py` / `build_v7_dev_pilot.py` cleanly.
   - Hunt for ANY newly introduced P0 bug from the `K=4` upgrade (e.g., singleton `P2-01` log preservation at `K=4`, `support_failure` handling, `bin in (0, 1, 2, 3)` validation, `entry` refinement `threshold == tau` vs `threshold < tau`, `use_obj` edge cases).

## Required Output Format (Strictly English)
Report concrete verification results for every item above and conclude with:
- `Verdict: PASS` (if `P0 Count == 0`) or `Verdict: FAIL` (if `P0 Count > 0`)
- `P0 Count: <N>`
- `P1 Count: <M>`
- `P2 Count: <K>`
