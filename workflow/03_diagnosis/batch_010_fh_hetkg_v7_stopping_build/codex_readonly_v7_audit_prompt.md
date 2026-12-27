# Independent Read-Only Forensic Audit — `FH-HetKG` v7 (`s_hetmoo_v7/` & `cluster/fh_hetkg_v7_dev_20261227/`)

You are an **independent, adversarial read-only forensic auditor** (`sandbox: read-only`). Do NOT modify any repository files. Inspect the newly built `s_hetmoo_2026/s_hetmoo_v7/` and `s_hetmoo_2026/cluster/fh_hetkg_v7_dev_20261227/` line by line, run `pytest`, and execute independent adversarial Python probes in memory (`python -B -c` / stdin, writing ZERO files to the repo) to hunt for P0 mathematical, numerical, accounting, anti-cheating, or seed-isolation bugs.

## Mandatory Audit Checklist (Report Concrete Evidence for Every Item)

1. **Protected Directory Isolation (14 Dirs)**: Verify `git diff --name-only HEAD -- ...` is 100% empty across all 14 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v6/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`, `cluster/fh_hetkg_v6_dev_20261227/`).
2. **Fail-Closed Seed Isolation**: Verify `DEV_SEEDS = range(100, 105)` rejects `bool`, non-int, and `300..319` at BOTH `FHHetKGOptimizer.run(seed)` and `runner_v7.py` BEFORE RNG seeding or simulation.
3. **Anti-Cheating, Strict Physical Reference & Black-Box Purity**:
   - Confirm ZERO padded-HV rewards, ZERO benchmark-name branching, ZERO region labels inside `surrogate_v7.py` / `allocation_v7.py` / `optimizer_v7.py`, ZERO unpublished Tan precursor references.
   - Verify black-box deterministic-objective mode activates ONLY on objectives (`allow_deterministic=True`, NEVER `ConstraintModel`), strictly requires `df > 0` and exact `sse == 0`, uses zero leaked analytical formulas, and cleanly reverts to noisy GP on any later nonzero contrast.
4. **Exact Closure of Round-9 `P0-01`, `P1-01`..`P1-06`, `P2-01`**:
   - **`P0-01` (Common Finite Experiment, Path A Stopping & Path B Two-Site)**:
     - Verify `build_tables`, `stopping_plan`, and `two_site_plan` use the EXACT same frozen forward probability kernels $P_{j,k}(n)$, with forced-duration tower identity $G_j(b) \equiv \mathbb{E}[L_j(n_b)] - L_{j0}$ (`< 1e-12`).
     - Verify `PartitionSpec.bin(y)` in execution matches the exact bin probabilities $a_{\ell k}$ used in `build_tables` (check all 3 partition kinds: `"objective"`, `"constraint"`, `"entry"` — watch out for standardization/raw-unit mismatches, boundary inequality `<=` vs `<`, or corner scaling bugs!!).
     - Verify Path A 165-state stopping vs full ordered tree (`< 1e-12`) AND sup-norm LP upper bound `lp_upper_gap <= max_c(F_bar - F)`.
     - Verify Path B paired-probe vs exhaustive enumeration (`< 1e-12`) AND 1-fractional-job branchwise LP bound AND residual suffix execution (`optimizer_v7.py`).
     - Verify NO monotone $Z = \Phi^{-1}(1 - F_-(Y))$ shortcut survives anywhere!
   - **`P1-01` (Zero-Tilt Marginal Limit & Repeated Scale Info)**:
     - Verify `marginal_score` and `marginal_fisher` match exact Gaussian marginal limit as $\lambda \to 0^+$ (and test `assimilate` Schur inversion `remain = 1 - v * info[0,0]` under steep tilt / large `v`, plus atomic rollback on failure!).
     - Verify exact compressed sufficient-statistic likelihood at $\lambda \in \{0, 0.35, 1\}$.
   - **`P1-02` (Exact Admission Integration)**:
     - Verify `_admission` matches `scipy.integrate.quad` to `< 1e-6` on BOTH `v7_proj.py` and `Site_Checks` witnesses AND test adversarial tilted/correlated/narrow-scale/degenerate cases (`v=0`, `vh=0`, `lam=0.5`, `lam=1.0`, positive & negative `zcrit`, extreme rare `log_pi < -500`)!
   - **`P1-03` (Kernel Parameterization & Deterministic Mode)**:
     - Verify `fit_kernel` gradient accuracy via finite differences across `w = 0`, `w = 0.5`, `w = 1`, noisy AND deterministic (`_noiseless_reml`), plus rank-deficient `m < d` linear boundary!
   - **`P1-04` & `P1-05` (Minimax Anchors & Continuous $\lambda$-Tilt)**:
     - Verify `minimax_anchors` is strictly response-free and deterministic.
     - Verify `_choose_lambda` uses common-state shadow forecasts (`N_l`, `T_l` at identical pre-observation latent state), refits deployed state from compressed sufficient statistics, and deploys exact Gaussian at `lambda_t = 0`.
   - **`P1-06` & `P2-01` (Manifest Hygiene, Portable Tests & Singleton Zero-Baseline Log)**:
     - Run `pytest s_hetmoo_2026/s_hetmoo_v7/test_fh_hetkg_v7.py -v` (confirm 0 warnings & cross-platform portability — no brittle fitted float constants!).
     - Probe `P2-01` (singleton nonempty front at exact `pi == 0.75`, `L0 == 0.0`, with a `10^-345` subnormal rival!) on `stopping_plan`, `two_site_plan`, and `commit`!
     - Verify `build_v7_ident_pilot.py`, `build_v7_dev_pilot.py`, and `analyze_v7_dev_on_hpc.py` (check that `analyze_v7_dev_on_hpc.py` validates every accounting invariant, `v7_source_sha256`, and all 55 frozen git-tracked dependencies without touching gitignored `ed24_pilot_summary.json`).
5. **Adversarial Accounting & Mid-Episode Interrupt Audit**:
   - Inspect `optimizer_v7.py:450-620` and `runner_v7.py:114-185`: what happens if `support_failure` or `forced` (`needs_rebuild` / deterministic mode flip) fires on draw 1 of a 2-site episode (before probe 2 is even evaluated!) or mid-suffix?! Does `validate_accounting` still pass and are `committed`, `delivered`, `released`, `bins`, `suffix` 100% consistent?!

## Required Output Format (Strictly English)
Classify findings strictly into:
- **P0 (Blocking)**: True mathematical error, execution/planning partition mismatch, accounting crash/mismatch, cheating/leakage, seed-guard bypass, or broken core invariant.
- **P1 (Important Non-Blocking)**: Numerical edge case, stability improvement, or diagnostic gap.
- **P2 (Minor)**.

Conclude with a clean summary header:
- `Verdict: PASS` (if `P0 Count == 0`) or `Verdict: FAIL` (if `P0 Count > 0`)
- `P0 Count: <N>`
- `P1 Count: <M>`
- `P2 Count: <K>`
