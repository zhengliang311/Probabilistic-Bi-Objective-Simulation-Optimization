# Neon Surgical Harness Patch — Scale-Invariance Fix & Slurm-Lease Stage-2 Dev Pilot Packager

**Role**: Codex (`gpt-6.3-astra`, `ultra`, `workspace-write`). Write all code, comments, and output strictly in **English**.

## 1. Strict File Whitelist
- **ALLOWED TO EDIT / CREATE**:
  1. `s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py`
  2. `s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py`
  3. `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py`
  4. `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py`
  5. `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py`
- **STRICTLY FORBIDDEN TO MODIFY**: `benchmarks/*`, `engineering_cases/*`, `baselines/*`, `s_hetmoo_v2/*`, `phase0_tan_errata/*`, `results_*`, `paper/*`.

## 2. Two Surgical Mathematical Fixes in `s_hetmoo_v3/`

1. **Exact Scale-Invariance of Certification Demand & Active Pool (`optimizer_v3.py`, `fh_chv_kg.py`)**:
   - Audit finding: On `Microgrid-BESS-24`, `hv_ref = (1.30, 1.15)` (`rect = 1.495`) while true feasible HV is `~0.0218` (`HV_norm ≈ 0.0146`), so per-point `delta_obs` is `~0.0005–0.003`. Hardcoded absolute thresholds `delta > 1e-3` (`optimizer_v3.py:165`) and `eps_cert = 5e-4` (`fh_chv_kg.py:155`) would starve `Microgrid-BESS-24` of terminal certification (`demand = 0`)!
   - **Clean scale-invariant fix**: In `_allocation()` (`optimizer_v3.py`), compute `delta, hv_adm = compute_exclusive_and_marginal_hv(f, admitted)` and define the dimensionless frontier HV scale:
     `hv_scale = max(float(hv_adm), float(np.max(delta)) if len(delta) else 0.0, 1e-6)`.
     Then use relative thresholds:
     - `near = np.flatnonzero(plausible & (delta > 1e-3 * hv_scale))`
     - `eps_cert = 1e-3 * hv_scale` passed into `compute_certification_demand(..., eps_cert=1e-3 * hv_scale)`.
   - Verify mathematically: for synthetic benchmarks (`hv_scale ≈ 0.55`), `1e-3 * hv_scale ≈ 5.5e-4` (matching original behavior); for `Microgrid-BESS-24` (`hv_scale ≈ 0.014`), `1e-3 * hv_scale ≈ 1.4e-5` (100% scale-invariant across arbitrary objective ranges!).

2. **Underflow-Safe Feasibility Discovery Fallback (`optimizer_v3.py::_best_exploration`)**:
   - Audit finding: If all observed designs are initially far infeasible (e.g., `q < -10` so `ndtr(q)` underflows to `0.0` or `area == 0`), `_best_exploration` currently returns `order[0]` (largest `EHVI` ignoring constraint feasibility!).
   - **Clean fix**: Track the best `q` (and `log_ndtr(q)`) across evaluated candidates — or if `score <= 0.0` after the branch-and-bound loop (meaning every candidate had `KG_exp == 0` due to infeasibility underflow or zero EHVI), evaluate `_feasibility` on all `U` candidates and pick the candidate maximizing **Expected Feasibility Improvement (EFI)** (using `q`, `v_zeta`, `projected_rho(..., observed=False)`) — or if EFI also underflows, maximize `q` directly (`argmax(q)`), breaking ties by objective dominance!
   - Also check `optimizer_v3.py:276`: when `score == 0` AND `rep[best] == 0` AND `admitted` is empty, make sure `choice` uses the feasibility-seeking candidate rather than a random high-EHVI infeasible point.

3. **Add Regression Unit Tests in `test_fh_hetkg.py`**:
   - Test scale-invariance: rescaling objectives so `HV_norm = 0.01` yields the EXACT same `compute_certification_demand` as `HV_norm = 0.60` when using `eps_cert = 1e-3 * hv_scale`.
   - Test feasibility-underflow fallback: when all candidates have `q = -15.0`, `_best_exploration` selects the highest-`q` candidate (never blindly picking an infeasible high-EHVI corner).
   - Test quick `Microgrid-BESS-24` (`N=120`, seed `100`) smoke run passes cleanly with zero NaNs and fast wall time.

## 3. Build Slurm-Lease Stage-2 Dev Pilot Packager (`cluster/fh_hetkg_dev_20261227/`)

Mirror the clean structure of `s_hetmoo_2026/cluster/shetkg_prod_20261226/build_and_pack_prod.py` and `analyze_prod_on_hpc.py`, with these exact settings:
- **STRICTLY Slurm-Lease Nodes ONLY**:
  `SLURM_NODES = ["slurm_node001", "slurm_node002", "slurm_node003", "slurm_node004", "slurm_node005", "slurm_node006"]`
- **Remote paths**:
  - `REMOTE_WORK = "/home/zhengliang01/scheduleurm_work/fh_hetkg_dev_20261227/source"`
  - `REMOTE_RESULTS = "/home/zhengliang01/fh_hetkg_dev_20261227_results/dev_panel"`
  - `REMOTE_PY = "/home/zhengliang01/shetmoo_venv/bin/python"`
- **Dev Seeds ONLY**: `DEV_SEEDS = [100, 101, 102, 103, 104]` (5 seeds — NEVER touch `200..219` or `300..319`!).
- **Full Baseline + Parent + Ablation + Competing-Hypothesis Dev Panel**:
  - `(problem, budget)` cells (17 cells):
    - Operational: `("ED-Staff-24", 300/500/800)`, `("Microgrid-BESS-24", 300/500/800)`
    - Disconnected front: `("Het-RZDT2", 300/500/800)`
    - High-d synthetics: `("HD-Nonlin-20", 300/500)`, `("HD-Skewed-20", 300/500)`, `("HD-Spectral-30", 300/500)`, `("Homo-Null-20", 300/500)`
  - Core 13 methods on ALL 17 cells × 5 seeds (`1,105` runs):
    `FH-HetKG`, `FH-HetKG-ScoreTail`, `FH-HetKG-Hom`, `FH-HetKG-Gauss`, `FH-HetKG-Unrep`, `FH-HetKG-Myopic`, `FH-HetKG-FixedStage`, `SHetKG`, `BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `SK-MOO-MOCBA`.
  - Plus `FH-HetKG-NoBasis` on `("ED-Staff-24", 300/500/800)` and `("HD-Spectral-30", 300/500)` × 5 seeds (`25` runs).
  - Total = `1,130` runs (`record_trace=False` for speed on dev pilot; `n_oos=1000` for operational cases).
- **LPT Sharding & Safe RAM**:
  - Use `s_hetmoo_v3.runner_v3` for ALL shards.
  - Set `ram_mb = 16384` for any shard containing `SAASBO-cMOO`, `8192` for `BoTorch-qLogNEHVI`/`MORBO-c`, `4096` for all others; `cpu = min(4, k)`; `allowed_nodes = SLURM_NODES`.
  - Also emit a **1-item canary task JSONL** (`dev_canary_1_task.jsonl`) running `("Microgrid-BESS-24", 300, "FH-HetKG", 100)` on `allowed_nodes = ["slurm_node001"]` (`cpu=1`, `ram_mb=4096`) to verify end-to-end Slurm-lease execution before submitting the full batch!
  - Pack `source_bundle_fh_hetkg_dev.tar.gz` containing `s_hetmoo_v3`, `s_hetmoo_v2`, `s_hetmoo`, `baselines`, `benchmarks`, `engineering_cases`, `phase0_tan_errata`, `data`, and `cluster/fh_hetkg_dev_20261227` (excluding `__pycache__`, `*.pyc`, `*.tar.gz`, `*.jsonl`), and write `SOURCE_MANIFEST_SHA256.json`.
- **`analyze_dev_on_hpc.py`**:
  - Remote HPC aggregator reading all `shard_*.jsonl` in `REMOTE_RESULTS`, verifying completeness (`missing_count`, `nan_count`), computing pooled operational reference fronts across all methods on dev seeds `100..104`, and writing compact summaries (`dev_summary.csv`, `dev_vs_fh_hetkg.csv`, `MERGE_CERT_dev.json`, `DEV_GATE_REPORT.md` checking Gates G1–G4 automatically!) so we pull only `< 100 KB` locally.

## 4. Verification
1. Run `pytest s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py -v` and confirm 100% PASS.
2. Run `python s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py` and verify the manifest, canary JSONL, full tasks JSONL, and tarball build cleanly with exact item counts (`1,130` items) and every task strictly restricted to `slurm_node001..slurm_node006`.
3. Report exact pytest results, shard counts, and bundle size in English.
