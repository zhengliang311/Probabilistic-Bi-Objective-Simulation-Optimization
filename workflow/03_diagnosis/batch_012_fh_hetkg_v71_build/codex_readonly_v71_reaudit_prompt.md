# Independent Read-Only Re-Audit — `FH-HetKG` v7.1 Cycle-1 P0 Repair (`batch_012_fh_hetkg_v71_build`)

Please reply in English.

You are running in a clean, independent **`read-only`** sandbox to verify whether Cycle 1 closed ALL **14 P0s (`P0-01`..`P0-14`) + `P1-02` + `P1-03`** from `workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/02_codex_audit.md` without introducing regressions, cheating, or protected-directory edits.

## Exact Scope
1. Confirm `git diff --stat HEAD` is empty (`0/16` protected dirs touched), `55/55` frozen deps match, `build_v7_1_ident_pilot.py` dry-run outputs `360 runs, 9 cells, 24 Slurm shards` and matches runtime `V71_SOURCE_SHA256` (`10b44aa6deeb00d26454abde500f4186a834764be4ea3fa35541ba350150276c`).
2. Independently run `pytest -o cache_dir=$env:TEMP\pytest_cache_v71 s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -q` (with `PYTHONDONTWRITEBYTECODE=1`) and confirm 100% pass with 0 warnings.
3. Independently execute adversarial probes reproducing EVERY SINGLE ONE of `P0-01` through `P0-14` + `P1-02` + `P1-03` from `02_codex_audit.md` (plus slight perturbations of each witness!) in memory:
   - `P0-01`..`P0-04`: verify exact classification & accuracy against high-order reference quadrature on Gaussian narrow step, full-tilt $\lambda=1$ continuity (`0.999999999` vs `1.0`), correlated `rho_{mu,a}=0.99`, and rank-1 singular `V = d d^T`, plus `P1-E` witnesses `N/D/P` and prior correlated states!
   - `P0-05`..`P0-07`: verify canonical PSD invariance (`< 1e-13`) on singular conditional-location rotations & all 8 sign flips, rejection of materially indefinite joint `V` (`min_eig = -1.27e-7`), and positive-weight both-strata preservation + martingale consistency (`<= 1e-13`) on rank-1 singular `d = [0.35, 0, 0.19, 0]`.
   - `P0-08`..`P0-12`: verify continuation-surplus centered stopping stops on positive-reward equality (`L = 0.4`, `P = (1,1,1,29)/32` AND `build_tables` witness AND log-domain witness), preserves shifted log-outside invariance (`+ 1/64`), selects the exact winning job on `H = 1` without paid-root cancellation or discarding strict improvements (`0.1496033551505363` vs `...3555`), handles `FirstSign` signed branches cleanly without negative-branch log loss, and agrees between linear `G` and `exp(log_G)` + `lp_upper >= Q_value` down to `1e-315`!
   - `P0-13`..`P0-14` & `P1-02`..`P1-03`: verify point-mass `_marginal_upper` returns `1.0` and valid omission bound `>= 0.02185`, verify `validate_accounting` / `validate_v71_record` rejects all contradictory `decision_trace` mutations (`delivered_block=9`, `committed_block=9`, non-final `draws[0]["rebuild"]=True`) and mismatched `omission_bound_mean`, and verify `prescreen_audit` records valid milestone telemetry cleanly without mutating the search trajectory.
4. Classify ONLY genuine, reproducible code/math defects as P0 (never off-roadmap micro-pedantry on synthetic non-physical cases).

End with:
- `VERDICT`: `PASS` (if `P0 = 0`) or `NEEDS_FIX`
- `P0 Count`, `P1 Count`, `P2 Count`, `V71_SOURCE_SHA256` verified.
