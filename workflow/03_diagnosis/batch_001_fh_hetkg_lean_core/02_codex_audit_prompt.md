# Tier-L Post-Build Forensic Audit — Round 1 (`batch_001_fh_hetkg_lean_core`)

**Role**: Independent `read-only` Forensic Auditor (`gpt-6.3-astra`, `ultra`). Reply strictly in **English**.

**Scope**: Audit ONLY the newly added Round-1 code and dev-pilot packager against `workflow/ROADMAP.md` before launching the Stage-2 Slurm-lease dev pilot (`100..104`):
- `s_hetmoo_2026/s_hetmoo_v3/__init__.py`
- `s_hetmoo_2026/s_hetmoo_v3/joint_hetgp.py`
- `s_hetmoo_2026/s_hetmoo_v3/tail_gp.py`
- `s_hetmoo_2026/s_hetmoo_v3/fh_chv_kg.py`
- `s_hetmoo_2026/s_hetmoo_v3/optimizer_v3.py`
- `s_hetmoo_2026/s_hetmoo_v3/runner_v3.py`
- `s_hetmoo_2026/s_hetmoo_v3/test_fh_hetkg.py`
- `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/build_dev_pilot.py`
- `s_hetmoo_2026/cluster/fh_hetkg_dev_20261227/analyze_dev_on_hpc.py`

## Forensic Checklist (Concrete Code/Math Facts ONLY — No High-Level Strategy Changes)

1. **Zero Cheating / Zero Leakage**:
   - Confirm `s_hetmoo_v3/` solver files (`joint_hetgp.py`, `tail_gp.py`, `fh_chv_kg.py`, `optimizer_v3.py`) NEVER read `problem.name`, benchmark metadata, analytical truth (`true_means`, `true_stds`, `is_truly_feasible`, `reference_front`), or OOS streams during optimization.
   - Confirm ZERO protected files (`benchmarks/*`, `engineering_cases/*`, `baselines/*`, `s_hetmoo_v2/*`) were modified (`git diff --stat 03cf07d..HEAD`).
   - Confirm `build_dev_pilot.py` uses ONLY dev seeds `100..104` (zero `200..219`, zero `300..319`) and restricts ALL tasks strictly to `slurm_node001..slurm_node006`.
2. **Mathematical & Numerical Correctness**:
   - Check `joint_hetgp.py`: exact compressed REML, graph-Laplacian ARD gradient, Dubrule LOO variance `v_mean`, Fisher–Laplace scoring, deterministic-response handling, and `recondition`.
   - Check `tail_gp.py`: exact LODO Probit–Gaussian convolution (`offset`, `slope`), strict concavity, BMA variance mixture formula, and H2a (`pure_binomial`) vs H2b (`residual_score`) cleanly separated.
   - Check `fh_chv_kg.py`: exact `bvnorm_cdf`, `compute_ehvi_2d`, `compute_kg_rep` opposite-tail reflection (`q >= threshold`), `compute_kg_exp`, `projected_rho`, `compute_certification_demand` scale-invariance, and `realized_utility`.
   - Check `optimizer_v3.py`: exact budget accounting (`total_evals == total_budget`), scale-invariant `hv_scale` thresholds, feasibility-underflow fallback, no duplicate evaluation accounting bugs, and clean single-flag ablations (`Hom`, `Gauss`, `Unrep`, `NoBasis`, `Myopic`, `FixedStage`).
3. **Runner & Analyzer Integrity (`runner_v3.py`, `analyze_dev_on_hpc.py`)**:
   - Confirm `runner_v3.py` evaluates `FH-HetKG`, parent `SHetKG`, ablations, and all 5 external baselines with identical `n_oos`, identical CRN OOS seed offsets, identical `realized_utility` formula, and exact `total_evals == budget` check.
   - Confirm `analyze_dev_on_hpc.py` checks completeness (`missing`, `duplicate`, `nan`, `failure`), computes pooled operational reference fronts consistently across all methods, and cannot silently hide failed shards.

## Required Output Format
- **Verdict**: `PASS` (if `P0 = 0`) or `FAIL` (if any genuine `P0` bug/leak/math error exists).
- **P0 Findings**: List each concrete `P0` with exact `file:line`, mathematical/code proof, and minimal fix (or explicitly state `P0 Count: 0`).
- **P1 / Minor Notes**: Non-blocking code/numerical observations (distinguished strictly from `P0`).
- **Evidence Summary**: Brief verification table confirming all 3 checklist sections.
