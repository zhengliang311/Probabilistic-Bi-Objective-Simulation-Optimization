# Independent Read-Only Tier-L Forensic Audit — Stage 1 `s_hetmoo_scap` (`batch_018`)

You are performing a **strict `read-only` forensic code & mathematical-fidelity audit** of the newly implemented `s_hetmoo_2026/s_hetmoo_scap/` package against the approved Stage-0 mathematical contract `workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md` (Sections 1–15) BEFORE we authorize Stage-2 Slurm-lease experiments.

Permitted files to inspect (read-only):
- `s_hetmoo_2026/s_hetmoo_scap/__init__.py`
- `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py`
- `s_hetmoo_2026/s_hetmoo_scap/variance_event.py`
- `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py`
- `s_hetmoo_2026/s_hetmoo_scap/runner.py`
- `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`
- `workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md`
- `s_hetmoo_2026/s_hetmoo_cov/coverage_dp.py` (for interface check)

Audit strictly for concrete **P0 (mathematical bug / cheating / leakage / contract violation)** and **P1 (substantive numerical or modeling weakness)** defects — NO stylistic nitpicking:
1. **Fresh-Block Variance Accounting & Contrast Likelihood**: Verify that revisited singletons NEVER add fresh variance df, committed pairs/triplicates add exact `r-1` df and within-block SSE `T_b`, and `contrast()` exact value/gradient/Hessian matches `SCAP_Stage0_Review.md` §2 across Routes A, B, and C (check for any sign, factor-of-2, centering, or singular-matrix edge case).
2. **Compressed Mean GP, Orthogonality, LODO & Score Nomination**: Verify `compressed_nll`, rank-one/border precision updates in `MeanModel.fit`, `lodo()` total vs latent variance, `score_info` and `nominate` (check especially whether `MeanModel` isotropic kernel causes severe degradation in `d=20..50` sparse/nonlinear problems like `HD-Nonlin-20` where `CVR=22.2%`, and whether `MeanModel.fit` low-rank update has any numerical drift or bug when `v` or `deterministic` changes!).
3. **Tail Semantics, Prequential Log-Loss & Hoeffding Guard**: Verify strict separation of $\theta$, $\bar{\theta}_G$, and $p_G$; verify no same-response leakage in `Event.observe`/`Event.predict` (especially check when `r > 1` in a block: does `event.observe(rows[0], forecasts[0], ...)` freeze `rows[0]` and `forecasts[0]` across all `r` draws of the block? Is `mix_loss <= min(loss) + log(2)` strictly exact for multi-draw blocks?); verify Hoeffding `guard()` and `ig_nodes()` quadrature accuracy.
4. **Convex Coverage Allocation (Sec. 6A) & Integrated Two-Call Continuation KG (Sec. 7A)**: Check `Plan.value`, `Plan.gradient`, `Plan.greedy`, `Plan.kg`, `Plan.compare`, and `discovery()` for ANY mathematical bug (e.g., bitmask overflow if `m > 62`, sign of `g`, factor `1/(4*beta)` missing or rescaled in `Plan.__init__`, how `Plan.greedy` handles `D_miss` vs risk term scale, `compare()` suffix preservation, `objective_kg()` correctness for minimization!).
5. **Ablation & Anti-Cheating Integrity**: Verify `NoCrossSiteVar` truly blocks ALL cross-site variance propagation from discretionary pairs (including in `score_info`/`nominate` AND in `Plan` `L` matrix!), verify `Hom`, `Raw`, `ZeroRep`, `FixedStage`, `ObjOnlyKG` are fair and bug-free, verify ZERO oracle/internal leakage in solver modules, verify confirmation seeds `300..319` cannot be run, and verify ZERO edits to frozen directories.

Run `pytest -W error -q s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` if helpful (read-only), and output a crisp Markdown audit report with:
- Exact P0 list (file:line, mathematical proof/repro, minimal fix)
- Exact P1 list (file:line, impact, minimal fix)
- Clear verdict: `PASS` (`P0 = 0`) or `FAIL` (`P0 > 0`).
