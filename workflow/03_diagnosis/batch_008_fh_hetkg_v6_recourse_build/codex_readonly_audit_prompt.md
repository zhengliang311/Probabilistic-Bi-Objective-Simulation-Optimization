# Independent Read-Only Forensic Audit — Round 8 (`FH-HetKG` v6 Build)

## Audit Scope & Role
You are an independent **read-only** forensic auditor (`gpt-6.3-astra @ ultra`). Do NOT modify any repository files. Audit the brand-new `FH-HetKG` v6 implementation in:
- `s_hetmoo_2026/s_hetmoo_v6/` (`__init__.py`, `surrogate_v6.py`, `allocation_v6.py`, `optimizer_v6.py`, `runner_v6.py`, `test_fh_hetkg_v6.py`)
- `s_hetmoo_2026/cluster/fh_hetkg_v6_dev_20261227/` (`build_v6_dev_pilot.py`, `analyze_v6_dev_on_hpc.py`, `SOURCE_MANIFEST_SHA256.json`, `manifests/dev_panel_705.json`, `dev_panel_45_tasks.jsonl`, `dev_canary_1_task.jsonl`)

Against the Round-7 blueprint and roadmap:
- `workflow/ROADMAP.md`
- `workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/04_triage_decision.md`
- `workflow/03_diagnosis/batch_007_v5_dev_pilot_100_104/attachments/FH_HetKG_v6_Blueprint.md`
- `workflow/03_diagnosis/batch_008_fh_hetkg_v6_recourse_build/codex_v6_build_report.md`

## Mandatory Line-by-Line Forensic Checks
1. **Zero Cheating & Protected Directory Isolation**:
   - Confirm ZERO modifications to ALL 12 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`, `s_hetmoo_v3/`, `s_hetmoo_v4/`, `s_hetmoo_v5/`, `cluster/fh_hetkg_dev_20261227/`, `cluster/fh_hetkg_v4_dev_20261227/`, `cluster/fh_hetkg_v5_dev_20261227/`).
   - Confirm ZERO benchmark-ID / problem-name branching in `surrogate_v6.py`, `allocation_v6.py`, `optimizer_v6.py`.
   - Confirm strict seed isolation (`DEV_SEEDS = range(100, 105)` enforced fail-closed; `300..319` strictly rejected).
   - Confirm ZERO padded-HV rewards anywhere in `allocation_v6.py` or `optimizer_v6.py` (`(1, 1)` physical reference only).
   - Confirm ZERO unpublished Tan precursor references, names, or comparators.
2. **Mathematical & Contract Invariants (`P0-01`, `P0-02`, `P1-01`..`P1-06`)**:
   - `P0-01`: Single active law drives acquisition, covariance, probe conditioning, and terminal prediction (no branchwise Jensen mixing); zero/vanishing-info gain = `0.0` on BOTH static curves AND conditional recourse `g_jb(Z)`; delivered online covariance matches predicted `observation_info` covariance for BOTH pure Gaussian states (`not state.tail`, with exact `V[0,0,0]` marginal variance factor!) AND `joint` tilted states (with predictable site power `gamma`).
   - `P0-02`: Exact attenuated tilt $D = 1 + r^2 v$ and $\partial_\kappa t$ preserved; coherent `chance_and_event_probability` + full `predictive_cdf` using the same conditional joint $(\mu, a) \mid (h, \kappa)$ state.
   - `P1-01`: Cut infeasible moment detection, direct common-outcome 1-draw utility, and KL-projected scalar check verified.
   - `P1-02`: Coherent conditional full-observation score $u = \nabla \ell$ and conditional Fisher $J = J_{\rm within}^{(T')} + m(g)m(-g)\nabla g\nabla g^\top$ verified (no double-multiplication of $T'(h)$!); atomic scratch-then-commit with clean rollback and forced rebuild on numerical exception.
   - `P1-03`: Exact `fit_kernel` pivot IDs & jitter reused in final factorization; amplitude prior gradient exact; projected KKT check + single selective warm restart + qualified fallback logging.
   - `P1-04`: Empty physical front allows symmetric in-box AND uncertain out-of-box physical entry with underflow-safe `log_ndtr`/`expm1`/rare tail integral + common log shift; opening-preempts-repeat bug removed; one-probe recourse $Q_j(h) = \bar{W}_{b_0} + \mathbb{E}[\max_b W_b - W_{b_0}]$ matches brute-force enumeration and preserves rare analytic options; fast upper-concave-hull `lp_dual_bound` matches `linprog`; conditional branchwise LP certificate exact on capacity $h - 1$.
   - `P1-05`: Independent Gaussian (`gauss_states`) vs tilted (`tilt_state`) competitors with zero cross-contamination; first-visit tail-neutral diffuse-only `D_basis` locked at $L = \min(\lfloor B/3\rfloor, t_0 + 2 m_0)$; fixed response-free uniform Sobol lattice residual projection; `OptAnchor` integrated variance reduction formula verified.
   - `P1-06`: `select_two_cover_frontier` evaluates `robust_returned` on the ACTUAL returned path $\widehat{S}$ (`two_cover_gap_frechet = upper - robust_returned >= 0`).
3. **Accounting, Manifest & Runtime Verification**:
   - Re-run `pytest s_hetmoo_2026/s_hetmoo_v6/test_fh_hetkg_v6.py -q` independently and confirm 100% pass + 0 warnings.
   - Verify `SOURCE_MANIFEST_SHA256.json` (`V6_SOURCE_SHA256 = 16fbeed6b2c01ed80e82702a71e2a435f524eb22f22ccd27f76778afa0eafa91`), 705 items, 45 Slurm-lease shards targeting `slurm_node001..slurm_node006`, canary `Microgrid-BESS-24|B300|FH-HetKG|s100`, and `analyze_v6_dev_on_hpc.py` reservation/commitment/release/delivery accounting checks.

## Output Format (English Only)
Provide a clear, forensic verdict report:
- `Verdict: PASS` or `FAIL`
- `P0 Count: <N>` (strictly real bugs, mathematical/contract errors, leakage, or cheating — no style pedantry)
- `P1 Count: <N>` (non-blocking risks/observations)
- `P2 Count: <N>`
- Line-cited verification table covering Checks 1–3, exact pytest result, and confirmed `V6_SOURCE_SHA256`.
