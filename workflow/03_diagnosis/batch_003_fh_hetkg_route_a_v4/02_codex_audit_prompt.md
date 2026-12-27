# Tier-L Post-Build Forensic Audit — Round 3 (`FH-HetKG` v4, `s_hetmoo_2026/s_hetmoo_v4/`)

**Role**: Independent `read-only` Forensic Auditor (`gpt-6.3-astra`, `ultra`). Reply strictly in **English**.

**Scope**: Line-by-line mathematical, numerical, and anti-cheating audit of the newly built `s_hetmoo_2026/s_hetmoo_v4/` and `s_hetmoo_2026/cluster/fh_hetkg_v4_dev_20261227/` against `workflow/ROADMAP.md` and `workflow/03_diagnosis/batch_002_dev_pilot_100_104/attachments/FH_HetKG_TierW_Review.md`.

Specifically inspect and verify:
1. **Zero Cheating & Protected-File Integrity**: Verify `git diff` touches ZERO files in `benchmarks/`, `engineering_cases/`, `baselines/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `cluster/fh_hetkg_dev_20261227/`. Verify `dev_panel_705.json` uses strictly dev seeds `100..104`, strictly `slurm_node001..006`, zero blind seeds `300..319`, zero unpublished Tan precursors.
2. **Variance GP & Prequential Selection (`surrogate_v4.py`)**:
   - Check `_eta(V, k)` for missing low-rank Nyström residual variance `tau^2 * max(0, 1 - ||L^{-1} k(x, Z)||^2)` at unseen points (and same for `_field(V)` in `ConstraintModel`!). Does omitting residual variance cause catastrophic out-of-sample overconfidence (`prequential_D_var3 = -42.75` on `Microgrid-BESS-24`)?
   - Check `ResponseGP.D` accumulation across `basis` lock / early noisy prefix (`steps < 12` vs `steps >= 12`), and check `variance_fit` Gauss-Hermite quadrature vs single-mode slab selection.
   - Check `fit_kernel` FITC gradient accuracy against finite differences when `m > 96` (non-exact inducing subset!) and when `m <= 96`.
3. **Constraint Likelihoods (`tilt` Route A2 vs `ordinal` Route B1 in `surrogate_v4.py`)**:
   - Verify exact density normalization, `tilt_fisher` positive semidefiniteness and exact Gaussian limit at $I_\delta = 0$, `prequential_score_step` predictive integration (does omitting `self.cov` bias `D_tail` against the tilt?), online `update` stability (can `cov -= outer(b,b)*(W/den)` or `self.theta += b*(score/den)` drift/explode between rebuilds?), and `Ordinal` bin-likelihood & gradient exactness.
   - Check `ConstraintModel.fit` lines 428–432: does `_location` replace the Gaussian pilot sites consistently, and what happens to `sites[0]` (null variance) vs `sites[1]` (slab variance) when `self.weight` changes?
4. **Two-Cover DP & Whole-Block Knapsack DP (`block_allocation.py`)**:
   - Verify `select_two_cover_frontier` lower & upper bounds, risk-cap label rounding (conservative upward on lower, relaxed downward on upper), and dominance-with-safety pruning.
   - Verify `whole_block_plan` & `_areas`: why did `ED-Staff-24 B=800` make `n_seq_rep = 0` while `Het-RZDT2 B=800` made `n_seq_rep = 162`? Check whether `_areas` / `K = M - current` or `E[:, 1:] - (F(H) - F(H-b))` has a structural bug (e.g., comparing `M_b` computed with objective-update `area(b)` against `current` computed with `delta`!).
5. **Search, Basis Lock, Audit Draws & Analyzer (`optimizer_v4.py`, `runner_v4.py`, `analyze_v4_dev_on_hpc.py`)**:
   - Verify `analyze_v4_dev_on_hpc.py` enforces 100% `.done.json` receipts on BOTH v4 shards AND the frozen baseline/parent shards without mixing stale/incompatible records.
   - Check `optimizer_v4.py` for any RNG leakage, subtle off-by-one in `H` / `audits` / `lock`, or padded-reference leak into terminal selection.

Output strictly:
- **Verdict**: `PASS` (`P0 Count: 0`) or `FAIL` (`P0 Count: N`)
- Numbered `P0` (blocking mathematical/code/integrity bugs with exact `file:line`), `P1`, `P2` findings with concrete surgical fixes.
