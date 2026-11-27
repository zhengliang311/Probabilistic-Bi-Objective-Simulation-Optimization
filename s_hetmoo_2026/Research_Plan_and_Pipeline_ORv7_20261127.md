# S-HetMOO Bounded Final Revision Plan & Verifiable Execution Pipeline (`OR-v7`)

- **Base Commit**: `0acef13` (branch `codex/shetmoo-stage3-20261124`)
- **Review Basis**: Independent audit `reviews/review_0acef13_20261127/Review_0acef13_20261127.md` & `Improvement_Plan_0acef13_20261127.md` (2026-11-27)
- **Date Frozen**: 2026-11-27 (pre-execution, before launching any `OR-v7` cluster shard)
- **Strict Integrity Principles**: Zero hallucination, zero cherry-picking, zero seed selection, zero unsupported fidelity claims, zero internal/engineering jargon in the submission manuscripts, strict separation of formal theoretical claims from adaptive finite-budget heuristics, and 100% verifiable arithmetic/statistical/symbolic/citation traceability.

---

## Stage-by-Stage Objectives, Concrete Actions & Verification Gates

### Stage 0 — Process & Deployment Receipt Closure (Zero New Simulations)
- **Objective**: Archive verifiable receipts for all `OR-v6` operational events cited in the audit before mutating code.
- **Deliverables**:
  - `cluster/or_v7_20261127/STAGE0_RECEIPTS.json`:
    1. `t40372` HPC production `pytest` receipt (`node007`, exit 0, `50 passed, 1 warning in 299.76s`).
    2. `t40404`, `t41151`, `t41153` (`launch_ack_uncertain=true`, `remote_pids=[]`, `started_at=null`, cancelled cleanly) paired with completed recovery tasks `t41854`, `t41855`, `t41856` (`node002`, exit 0).
    3. Transfer of 50 wave-1 ablation shards from HPC (cancelled cleanly) to `gpu2` (`t41790..t41839`, 50/50 done, exit 0) and `gpu2` strict merge `t41857` (exit 0).
    4. Exact line-by-line diff and deterministic bit-equivalence verification of the `SAASBO-cMOO` memory hotfix (`3c8363eb488b` $\to$ `c25bbc3754b5`: `torch.no_grad()` on cached GP wrappers + `del`/`gc.collect()`/`pyro.clear_param_store()`, zero mathematical/RNG/hyperparameter change).
- **Gate**: `STAGE0_RECEIPTS.json` generated and verified; SAASBO bit-exact equivalence (`recommended_x` identical, $|\Delta \hat{\sigma}_3| < 10^{-14}$).

### Stage 1 — Exact Stage-3 Logic Fixes (`C1` & `C2`) + Production-Path Regression Tests
- **Scope**: Edit **ONLY** `s_hetmoo/optimizer.py` (Stage 3) and `s_hetmoo/test_s_hetmoo.py`. Do **NOT** modify Stage 2, `s_hetmoo/surrogate.py`, `s_hetmoo/acquisition.py`, `R1-ZeroRep-S-HetMOO`, `NoRep-NoOCBA`, or any of the 6 external baselines.
- **Concrete Fixes**:
  1. **`C1` (Stage-3 Return-to-Exploration GP/Count Synchronization)**: Track `s3_has_unfitted_obs` in `SHetMOOOptimizer.run()` Stage 3. Whenever all active finalists appear confirmed and `s3_has_unfitted_obs` is `True`, invoke `self.surrogate.fit(rescreen=False)` on the fixed active support, reset `s3_has_unfitted_obs = False`, recompute `_certified_feasibility()`, `_n_arr`, and exceedance counts, and **re-check** confirmation status BEFORE refreshing finalists or calling `select_next_explore_or_replicate()`. Preserve single midpoint rescreen at `s3_step + 1 == mid_rescreen_step`.
  2. **`C2` (Stage-3 Active Finalist Global Tolerance-Based Deduplication)**: In `_select_finalists()`, apply `_dedup_objective_tie_indices(..., tol=1e-8)` on the low-score fallback (`not np.any(cand_mask)`) AND exclude any candidate within `tol=1e-8` (in both objectives) of already-selected Layer-1 finalists BEFORE Layer-2 non-dominated filtering and backfill.
- **Verification Gate**: Both new production-path tests (`test_or_v7_c1_stage3_return_to_explore_syncs_before_acq`, `test_or_v7_c2_select_finalists_global_tie_dedup`) plus all 50 prior tests (**52/52 total**) pass locally AND on the HPC production Python environment before launching production shards.

### Stage 2 — Formal Verification (Lean 4 + SymPy), Reference Audit & 11-Point Manuscript Integrity Overhaul
- **Objective**: Achieve *Operations Research* submission readiness while correcting every factual, baseline-identity, theoretical-precision, and formatting issue identified in the audit:
  1. **Machine-checked Proofs**: Formalize core algebraic and conditional identities in **Lean 4** (`paper/or_v7_20261127/S_HetMOO_Proofs.lean`, compiled with `lean.exe`) and **SymPy** (`paper/or_v7_20261127/verify_symbolic_proofs.py`), verifying exact alignment between Equations, Algorithms A.1–A.4, Table A.1, and Python code.
  2. **Honest Baseline Descriptions & Attribution**:
     - `BoTorch-qLogNEHVI`: BoTorch 0.17.2 default ARD RBF `SingleTaskGP`, candidate pre-screening, baseline pruning, per-step `qLogNEHVI` attempt with explicit finite/flat/exception fallback (report exact `qlog_attempts` / `qlog_fallbacks` counts from merged archives).
     - `MORBO-c`: MORBO-inspired constrained multi-trust-region baseline (round-robin TR, fixed-direction augmented-Tchebycheff centers without cross-TR exclusion, ARD local box, global LHD restart burst).
     - `hetGP-cParEGO`: joint penalized MLE (`Binois et al. 2018`), conditional simple-kriging variance at plug-in constant mean, ParEGO-inspired approximate Gaussian EI, and boundary-weighted rank-1 replication heuristic inspired by the Woodbury identity of `Binois et al. (2019)` (explicitly distinguished from IMSPE lookahead).
     - `SK-MOO-MOCBA`: accurately note that original `Rojas-Gonzalez et al. (2020)` pairs SK with MEI and simplified MOCBA; describe our comparator honestly as SK–EHVI with gap-and-boundary-based replication (MOCBA-inspired) using ARD RBF default `SingleTaskGP`, and distinguish `Rojas-Gonzalez et al. (2025)` as bi-objective R&S over enumerated alternatives.
     - `SAASBO-cMOO`: Pyro NUTS (128 warmup / 64 draws thinned to 8), mixture moment matching, constrained 2D EHVI adaptation.
     - `POSLS-KG (Tan-VEPM)`: correct VEPM expansion to Tan's actual **"variance estimation parametric model (VEPM)"** (feature-partition heteroscedastic variance sharing + local deviations $\zeta_x$); separately attribute linear-belief KG (`Negoescu et al. 2011`), Tan's bi-objective chance-constrained VEPM/KG formulation, and related unconstrained bi-objective robust SO (`Zheng et al. 2022`).
     - Replace erroneous "identical initial design budget" phrasing with an explicit table of each method's actual Stage-1 / initial-design rule.
  3. **Algorithmic Terminology & Theoretical Tightening**:
     - Classify low-heteroscedastic-signal replication damping ($\hat{\rho}_3 \le 0.1, |\mathcal{R}| \ge 20$) and tolerance-based (`tol=1e-8`) prediction-equivalent representative selection explicitly as adaptive finite-budget heuristics.
     - Describe `HD-Spectral-30` reference (`HV_ref = 1.46359`) honestly as a common deterministic approximate reference front (not proven global optimum of $11^{30}$), and audit single-run max `hv_ratio` across all 5,400 synthetic runs.
     - Tighten the four specific theory phrasings (S$\to$R Proposition deterministic weights + positive variance condition; hybrid certification wording; zero-variation tie wording; trust-region diversity description).
  4. **11 Publication-Grade Quality Checks & OR Submission Compliance**:
     - Full 1-to-1 **Symbol Inventory** (first-use definitions, zero collisions/overloading), **Formula Inventory**, and **Acronym Inventory** across Main & EC.
     - **Introduction**: zero formal equations or dense notation; clear problem, significance, challenges, motivation, research gap, and numbered contributions; organized literature review streams aligned with Tan's manuscript and OR nearest neighbors.
     - **OR Format**: Abstract $\le 200$ words (plain text, zero math); Subject Classifications, Area of Review, Code/Data Availability; Main $\le 30$ pages (excl. references); **Electronic Companion $\le$ Main page count** with fully legible tables.
     - **Zero internal/engineering/code jargon** (`OR-v6`, `v2.3`, `fresh_or_v6`, `rescreen=False`, `noise_diag`, task IDs, commit hashes) in Main & EC.
     - **Confident, balanced OR tone**: lead with methodology and results; consolidate limitations cleanly into one Discussion/Limitations subsection.
     - **Reference-by-reference verification**: check authors, title, year, journal, volume/issue/pages, DOI, and in-text claim fidelity.

### Stage 3 — Bounded Pre-Frozen `OR-v7` Manifest (`1,920` Fresh + `5,080` Retained + `160` Derived = `7,160` Records)
- **Exact Affected Scope** (all configurations executing `n_stage3 > 0` in `s_hetmoo/optimizer.py`):
  - `wave1_eng_and_abl` fresh: `720` runs (`ED-Staff-24` $\times 3$ methods $\times 3$ budgets $\times 20 = 180$; `Microgrid-BESS-24` $\times 180$; `ED-Staff-24 gamma` $\times 80$; 8 Stage-3-active ablation/sensitivity configs $\times 280$). Retained from `OR-v6`: `880` (`6` external baselines + `R1-ZeroRep` on ED & MG = `840`; `NoRep-NoOCBA` = `40`). Re-derived from fresh `OR-v7`: `160`.
  - `wave2_synth_n300_n500` fresh: `800` runs (`10` problems $\times \{S\text{-HetMOO}, \text{Pooled-S-MOO}\} \times \{300, 500\} \times 20$). Retained: `2,800`.
  - `wave3_synth_n800` fresh: `400` runs (`10` problems $\times \{S\text{-HetMOO}, \text{Pooled-S-MOO}\} \times \{800\} \times 20$). Retained: `1,400`.
  - **Grand Totals**:
    - Fresh `OR-v7`: **`1,920` runs** (`1,012,000` optimization evaluations; exact OOS evaluations counted from actual $|\hat{\mathcal{P}}| \times 1000$ at merge, strictly bounded by $1000 N$ per engineering run).
    - Retained unaffected `OR-v6`: **`5,080` runs** (`2,708,000` optimization evaluations, bit-for-bit invariant because `n_stage3 == 0` or external comparator).
    - Deterministic derived aliases: **`160` records** (0 extra simulation evaluations).
    - **Total Canonical Matrix**: **`7,160` records** (`358` distinct 20-seed cells; `359` display table rows).
- **Shard & Resource Specification**:
  - `240` balanced shards of `8` items each (`--workers 4`, `cpu_cores=4`, `ram_mb=4096` accurately matching measured `< 2.5 GB` RSS with comfortable headroom; `OMP/MKL/OPENBLAS/NUMEXPR=1`).
  - Isolated remote directories: `/home/zhengliang01/scheduleurm_work/s_hetmoo_or_v7_20261127/`, `/home/zhengliang01/shetmoo_or_v7_20261127_results/`, and `/home/erzhu419/shetmoo_or_v7_20261127/` on `gpu2`. Zero overwriting of `OR-v4..v6`.

### Stage 4 — High-Parallel `scheduleurm` Deployment, Preflight & Execution
- Deploy fresh `OR-v7` source bundle to HPC NFS and `gpu2`, verify imports/SHA-256 on compute nodes, run HPC production `pytest` (`52/52` pass receipt), execute 4-shard Wave-0 preflight (covering synth + ED + MG + ablation) to confirm technical contract (`0` failures, exact budget, accurate RAM), then dispatch remaining `236` shards across healthy HPC nodes (`node002..node007`, avoiding overloaded `node001`) + `gpu1`/`gpu2` as needed (`max_auto_retry=0`).

### Stage 5 — `gpu2` Zero-Conflict Strict Merge, Audit & Artifact Generation
- Run `collect_analyze_or_v7.sh` on `gpu2`:
  - Verify `240/240` fresh `OR-v7` shards (`1,920` records, `0` corrupt, `0` duplicates, exact completion markers) + `5,080` retained `OR-v6` records (strict identity & schema check, explicitly tagged `record_origin="retained_or_v6"`) + `160` newly derived records = `7,160` records (`0` unresolved, `60/60` 20-seed figure coverage).
  - Run dedicated audits: (a) single-run max `hv_ratio` across all `5,400` synthetic runs; (b) `BoTorch-qLogNEHVI` `qlog_attempts` / `qlog_fallbacks` exact archive audit; (c) 3-layer cost accounting (`OR-v7` incremental, `7,160` canonical matrix, cumulative project ledger).
  - Generate updated CSV/JSON summaries, LaTeX tables, and publication figures on `gpu2`, and pull **ONLY** the compact summary tarball locally (zero raw `*.jsonl`).

### Stage 6 & 7 — Final Manuscript Compilation, Automated & Visual Audit, Reports & Local Commit
- Populate Main Manuscript (`S_HetMOO_Operations_Research_Manuscript.tex`) and Electronic Companion (`S_HetMOO_Electronic_Companion.tex`) strictly from `results_or_v7_20261127/merged/` outputs.
- Fix `verify_or_v7_manuscript.py` (strict `unresolved == 0`, exact `reused_records == 5080`, negative unit test proving it fails on broken keys/mismatches, dynamic CSV/JSON-to-table/prose checks, Abstract $\le 200$ words, zero equations in Intro, zero internal jargon, EC pages $\le$ Main pages).
- Compile both PDFs (3 passes `pdflatex`), verify Lean 4 + SymPy proofs, render key PDF pages to PNGs in `scratch/` and visually inspect margins, tables, and figures.
- Generate traceable reports (`Revision_Report_0acef13_to_ORv7_20261127.md`, `Symbol_Formula_Acronym_Audit_ORv7_20261127.md`, automated descriptive longitudinal comparison `71b49b0 -> OR-v5 -> OR-v6 -> OR-v7`), update `README.md`, and make ONE clean local `git commit` (no `git push`).

---

## Stopping Conditions
- **Success**: All 52 tests pass locally & on HPC; `240/240` `OR-v7` shards complete cleanly; `7,160` merged records pass strict audit (`0` conflicts/corrupt/unresolved); Lean 4 + SymPy checks pass; `verify_or_v7_manuscript.py` passes with 0 errors (and its negative unit test passes); Main $\le 30$ pp. (excl. refs), EC $\le$ Main pp., 0 TeX errors/overflows; visual audit passed; clean local commit created.
- **Early Stop / Escalation**: If any Stage-4 shard fails with a code exception or if a mathematical inconsistency cannot be resolved within `OR-v7`'s scope, stop immediately and report exact evidence without patching around failures.
