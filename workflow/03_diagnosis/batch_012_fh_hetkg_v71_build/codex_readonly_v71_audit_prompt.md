# Independent Read-Only Forensic Audit — `FH-HetKG` v7.1 Build (`batch_012_fh_hetkg_v71_build`)

Please reply in English.

You are running in a clean, independent **`read-only`** sandbox to perform a rigorous mathematical, numerical, anti-cheating, and specification-fidelity forensic audit of the brand-new **`FH-HetKG` v7.1** build before its 360-run Phase-1 Slurm-lease identification panel (`seeds 100..104`).

## Files Under Audit (9 New Files ONLY)
- `s_hetmoo_2026/s_hetmoo_v7_1/__init__.py`
- `s_hetmoo_2026/s_hetmoo_v7_1/surrogate_v7_1.py`
- `s_hetmoo_2026/s_hetmoo_v7_1/allocation_v7_1.py`
- `s_hetmoo_2026/s_hetmoo_v7_1/optimizer_v7_1.py`
- `s_hetmoo_2026/s_hetmoo_v7_1/runner_v7_1.py`
- `s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py`
- `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_ident_pilot.py`
- `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/build_v7_1_dev_pilot.py`
- `s_hetmoo_2026/cluster/fh_hetkg_v7_1_dev_20261227/analyze_v7_1_dev_on_hpc.py`

Authoritative specification to verify against:
- `workflow/ROADMAP.md`
- `workflow/03_diagnosis/batch_012_fh_hetkg_v71_build/neon_v71_harness_prompt.md`
- `workflow/03_diagnosis/batch_011_v7_ident_pilot_100_104/attachments/FH_HetKG_v7_1_TierW_Review.md`

---

## Mandatory Forensic Audit Checklist (Inspect Source Line-by-Line & Execute Adversarial Read-Only Probes!)

1. **Protected Directory & Anti-Cheating Integrity**:
   - Confirm `git diff --stat HEAD` is empty (`0` modifications across all 16 protected dirs including `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2..v7/`, and prior `cluster/` snapshots).
   - Confirm zero benchmark-name branching, zero oracle leakage, zero unpublished Tan precursor mentions (`POSLS-KG`, `VEPM`, `Tan-GPR`), and strict `check_seed` rejecting `bool`, `float`, `np.timedelta64`, strings, and all seeds outside `100..104` (especially `300..319`).
2. **Option 1B Analytic Objectives, Targeted 4-Bin Constraint Counts & Canonical PSD Factorization (`allocation_v7_1.py`)**:
   - Verify $s_k^2(t) = t v_k^2 / (\nu_k + t v_k)$ including $\nu_k = 0, v_k > 0 \Rightarrow s_k(t) = \sqrt{v_k}$ for $t \ge 1$ and $v_k = 0 \Rightarrow s_k(t) = 0$.
   - Verify paid-incumbent self-deletion by identity once (including singleton zero-baseline, internal/endpoint/dominated paid rows, empty front, duplicate coordinates with distinct IDs, and extreme negative standardized gaps).
   - Verify targeted 4-bin admission re-split (`_posterior_edge`) maintains constant raw cutoffs, valid normalized bin probabilities, and exact posterior martingale consistency (check whether `G` martingale shortcut ever mismatches direct expectation!).
   - Adversarial probe `constraint_atoms`: patch `np.linalg.eigh` with all 8 sign flips and arbitrary repeated-eigenvalue rotations + singular rank-deficient covariances + indefinite covariance rejection; verify `< 1e-13` invariance of `pi`, `P`, `G(1..8)`.
3. **P0 Centered Stopping, Zero-Reward Subtrees, Log Domain & LP Certificates (`allocation_v7_1.py`)**:
   - Verify centered Bellman recursion $W_j(n) = \max\{L_j(n), \sum_k P_k(n) W_j(n+e_k) - \delta_j(t)\}$ stops on equality AND stops immediately on ANY zero-reward subtree (BOTH linear AND log domain!), and is invariant to adding any positive constant to $F_{-j}(c)$.
   - Test adversarial edge cases: flat outside curve with tiny `1e-16` transition sum noise (`1.0 + 2e-16`), subnormal rewards, tiny `log_delta` between two huge log outside values, negative gains, free slack, and `H = h` vs `H = 2h` decoupling (`DoubleH` must retain the exact same `h + 2` menu width as `Full`).
   - Verify BOTH selected-job LP gap AND global LP envelope gap (`max(F_bar_all(H), max_j Q_bar_j) - Q_{j*}`) against an independent LP/enumeration solver on random finite tables!
4. **Matched Challenger `FirstSign` (`1A-sign`) & Retirement of `TwoSite`**:
   - Confirm `TwoSite` is completely removed from `v7_1`.
   - Verify `FirstSign` Owen's-$T$ conditional positive parts $B^\pm(u, t)$ against numerical quadrature across regular, $\rho = 1$, extreme negative gaps, and paid self-deletion; verify 4-branch average equals 1B $\bar{A}_{-j}(t)$ to `< 1e-11`; verify NO rare-row silent fallback to constraint-only stopping; verify execution branch mask selection in `optimizer_v7_1.py` uses exact draw-1 objective signs and cannot be corrupted by subsequent updates or rebuilds!
5. **Separate Opening Retention + Fast Prescreen + Complete Omission Bound (`optimizer_v7_1.py`, `allocation_v7_1.py`)**:
   - Verify `"separate_fast"` ONLY uses the first-order approximation for prescreening and ALWAYS recomputes exact full-model `predict_menu` on every surviving opening before `build_tables`.
   - Verify the logged `omission_bound` rigorously covers ALL candidates omitted by BOTH the fast prescreen AND `_retain` (check whether `U_j = \bar{A}_j(h) \bar{\pi}_j` uses a mathematically valid upper bound $\bar{\pi}_j$ for 1B, and RMS bound for `FirstSign`!).
6. **Surrogate Moment Shrinkage (`RC-3`), Conditioned Kernel (`RC-4`), `P1-E`, `P1-A` (`surrogate_v7_1.py`)**:
   - Verify $O(G)$ null variance $V$ matches dense quadratic form to `< 1e-13`, verify `C + 2Ax - (B+R)x^2 > 0` gate against separately fitted deployable Gaussian, verify `RawTilt` differs ONLY in `_choose_lambda`, and verify zero lookahead leakage in prequential scoring!
   - Verify conditioned kernel backward-error affine support test (exact affine vs ED-like nonlinear deterministic vs noisy linear), inward face derivative $\partial_w L$ against finite differences, `1e-3` projected KKT qualification, and honest separate failure counters.
   - Adversarial probe `P1-E` reciprocal analytic-$a$ admission: test all 3 witnesses (`N/D/P`), correlated/singular/rank 0..4 covariances, extreme `lam` near `0` and `1`, and extreme stiffness ratios (`s_mu << s_a` AND `s_a << s_mu`) against independent high-order 2D/3D reference integration!
   - Adversarial probe `P1-A` fixed-episode-start Gaussian cavity block update: verify exact match (`< 1e-12`) to dense Gaussian block score/Fisher for $b = 1..8$, verify NO double-counting across consecutive calls on the same site, verify clean reset on site change or rebuild, and verify non-Gaussian tilted block path is not corrupted!
7. **`P1-D2` Calendar-Replay Accounting Validator & Cluster Builders (`runner_v7_1.py`, `cluster/fh_hetkg_v7_1_dev_20261227/*.py`)**:
   - Adversarially mutate valid receipts (inflated/deflated balanced `n_unique_designs`, swapped coordinates/IDs, wrong `kind` open/replicate flags, missing audit repeats, interrupted episode mismatches, wrong `V71_SOURCE_SHA256`, invalid seeds) and verify `validate_accounting` rejects EVERY mutation!
   - Verify `build_v7_1_ident_pilot.py` produces exactly 360 runs (9 cells × 8 specified arms × 5 dev seeds `100..104`) across 24 Slurm-lease shards targeting ONLY `slurm_node001..slurm_node006`, with `55/55` frozen deps + 9 v7.1 files = 64 files.
   - Verify `pytest s_hetmoo_2026/s_hetmoo_v7_1/test_fh_hetkg_v7_1.py -q` passes independently.

## Output Format
Classify every verified finding strictly as:
- **P0 (Blocking — must fix before Phase-1 Slurm pilot)**: genuine mathematical bug, cheating/leakage, broken theorem invariant, wrong admission classification, accounting bypass, or crash.
- **P1 (Non-blocking / tracked for pre-confirmation polish)**: minor edge-case imprecision or non-fatal polish.
- **P2 (Nit / advisory)**.

End with an explicit structured summary:
- `VERDICT`: `PASS` (if `P0 = 0`) or `NEEDS_FIX` (with exact P0 list & minimal reproduction)
- `P0 Count`, `P1 Count`, `P2 Count`, `V71_SOURCE_SHA256` verified.
