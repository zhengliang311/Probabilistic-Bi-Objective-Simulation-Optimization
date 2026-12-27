# Neon Surgical Harness — Ultra-Focused Fix for Last 4 `ED-Staff-24 | FH-HetKG-Unrep` Runs (`1,126/1,130` Done)

**Role**: Primary Coder (`gpt-6.3-astra`, `ultra`, `workspace-write`). Reply strictly in **English**.

## Exact Observation
Commit `6faeef5` reduced the last 4 HPC runs' KKT gradients from `1.42e-5..3.10e-5` down to:
- `ED-Staff-24|B800|FH-HetKG-Unrep|s101`: `1.03631e-05`
- `ED-Staff-24|B500|FH-HetKG-Unrep|s101`: `1.03631e-05`
- `ED-Staff-24|B800|FH-HetKG-Unrep|s104`: `1.21754e-05`
- `ED-Staff-24|B800|FH-HetKG-Unrep|s100`: `2.43064e-05`

Two exact bottlenecks in `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py` lines 185–290 stopped them just above `1e-5`:
1. The post-L-BFGS-B refinement loop is capped at `for _ in range(20):` — it was still descending (`3.03e-5 -> 1.22e-5`, `1.42e-5 -> 1.03e-5`) and stopped at iteration 20!
2. Line 195 checks `abs(new_obj - obj) <= ulp and abs(gain) <= ulp` where `ulp = np.spacing(...)` is **1 single ULP** (`~2e-13`), whereas a `440..800`-dimensional Cholesky `logdet + quad` on OpenBLAS has `O(m) * ulp` (`~1e-10`) rounding noise, so `precision_floor` stayed `False` even when line search exhausted all damping shifts `mu`!

## Exact Surgical Edit (ONLY `joint_hetgp.py` + `test_fh_hetkg.py` + rebuild bundle)
Keep 100% bit-for-bit preservation of all already-converged calls (`best_residual < 1e-5` after primary loop + L-BFGS-B):
1. In `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`:
   - Increase the post-L-BFGS-B refinement budget from `range(20)` to `range(80)`.
   - Scale the Cholesky precision-floor threshold realistically by matrix size `floor_tol = max(1., len(K)) * np.spacing(max(1., abs(obj), abs(value)))` (and also treat `accepted is None` after exhausting all `(observed, information)` × `mu` steps at `white < 5e-5` as stalled at numerical floor).
   - Keep strict rejection (`raise ArithmeticError`) whenever `white >= 5e-5` or `rms >= 5e-6` or `field >= 5e-4` (or `len(K) < 200` and `white >= 1e-5`).
2. Keep `test_fh_hetkg.py` passing 100% (add/update assertion for realistic `O(m) * ulp` precision floor while keeping `test_nonconvergence_rejection` strict).
3. Run `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -q` and `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py` (confirm panel JSON/JSONL byte-identical). Finish quickly without running full B800 simulations locally.
