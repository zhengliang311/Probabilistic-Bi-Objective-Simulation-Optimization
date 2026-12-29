# Independent Read-Only Forensic Audit (`tier1`) — Round 16: `RPR-HetKG` (`s_hetmoo_v8/` & `cluster/rpr_hetkg_v8_dev_20261228/`)

You are an **independent `read-only` forensic code & mathematical ground-truth auditor** (`gpt-6.3-astra @ ultra`). Your job is to inspect every file of `s_hetmoo_2026/s_hetmoo_v8/` and `s_hetmoo_2026/cluster/rpr_hetkg_v8_dev_20261228/` line-by-line against the ratified Option A Charter in `workflow/ROADMAP.md` and `workflow/03_diagnosis/batch_015_v72_mech_pilot_100_104/attachments/FH_HetKG_R15_Verdict.md` §§4–6, and report **concrete, verifiable code/math facts only** (P0 blockers, P1 important fixes, P2 minor notes). Do NOT suggest high-level research strategy pivots or speculative micro-nitpicks.

## Exact Audit Checklist (Inspect Source Code Directly — Never Trust Prior Reports!)

1. **Protected Tree Integrity & Seed Isolation (`P0` if violated)**:
   - Verify `git diff --stat HEAD` is completely empty across ALL 20 protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2/`..`s_hetmoo_v7_2/`, `cluster/fh_hetkg*_dev_20261227/`).
   - Verify strict dev-only seed allowlist (`100..104`) is enforced in `optimizer_v8.py`, `runner_v8.py`, `stageA0_verify.py`, `build_v8_stageA1_pilot.py`, and `analyze_v8_dev_on_hpc.py` — ZERO ability to accidentally run `seeds 300..319` or `200..219`.
   - Verify ZERO unpublished Tan precursor citations, algorithms (`POSLS-KG`, `VEPM`, `Tan-GPR`), or data are referenced in `s_hetmoo_v8/` or `cluster/rpr_hetkg_v8_dev_20261228/`.

2. **Scientific Fairness & Zero-Cheating Check (`P0` if violated)**:
   - Verify **ALL 5 live optimizer arms (`A00, A10, A01, A11, A11-Commit`) are 100% pure Python / NumPy / SciPy** — confirm `_batch_dp_c_v8.py` is imported/called **STRICTLY** in offline `stageA0_verify.py`, NEVER in `optimizer_v8.py` or `runner_v8.py`.
   - Verify exact parent backbone conservation in `optimizer_v8.py`: fixed single physical reference (`problem.hv_ref`, no dynamic/padded reference), paid initialization + 6 pure-error anchor pairs, exact 1,600 proposals (`_generate_candidates` bit-for-bit identical RNG & geometry to `s_hetmoo_v2`), exact 3 distinct polish origins, exact parent 15/25 refit calendar & basis competition, passive trace, separate RNG streams (`sim, search, audit`), charged $O(\sqrt{B})$ full-support audits + empirical safeguard, exact `total_evals == B` budget conservation.
   - Verify ZERO false-pruning bugs in the 6-tier screening cascade (`1a prefix gain`, `1b prefix pi_ub`, `2a markov/binary`, `2b Poincare T_ub`, `2c staged 2->4 chord convex envelope`, `3 exact switch`) across BOTH raw openings, repeats (incumbents & non-incumbents), polish candidates, AND scalar arms (`A00, A10`), including empty-front and near-tie handling! Check every mathematical inequality in `surrogate_v8.py`, `analytic_switch_v8.py`, and `optimizer_v8.py` for any subtle counterexample!

3. **Exact Theorem 1–4 Mathematical Fidelity (`P0` if wrong)**:
   - **Theorem 1 (`surrogate_v8.py`)**: Verify `crossing_log_ratio` & `site_log_likelihood` normalize both sides without data double-counting; verify `CrossingTailModel.fit` optimizes the exact normalized tilted posterior objective; verify prequential `observe()` scores one forecast bit BEFORE refitting and obeys $L_{\rm agg} \le \min(L_G, L_T) + \log 2$; verify Owen-$T$ moments & expert mixing precede $\lambda$ and $\rho_b$; verify `SECTPTailAdapter` (`A00, A01`) uses the exact same moment functional.
   - **Theorem 2 (`pareto_dp_v8.py`)**: Verify uncapped eligible antichain DP over ALL paid in-box sites with $p_i \ge 0.75$ (retaining safer dominated alternatives!), exact two-cover strip charge $L(i,j,k)$, and simultaneous all-deletions $d_r$ in `_sparse_solution` (check Pass-6's new branch-and-bound pruning inside `_sparse_solution` carefully for ANY possible counterexample where a valid deletion witness is wrongly pruned!).
   - **Theorem 3 (`analytic_switch_v8.py`)**: Verify exact analytic $I_{jb}$ retains $d_j - V$ (never clips forced-deletion loss to zero!), handles the `0.075` jump / `-0.0375` limiting loss, exact empty-front reduction + log-domain tail + continuous probit-margin EI tie-breaker, exact `bvnorm_cdf_exact` / `K` / `log_K` far-tail fast-paths (`|z|>8.5`), exact `A00/A10` scalar control definition (`\Delta [K(c)-(p-c)_+]/(\beta b)` for repeats and `EHVI_b K(c)/(\beta b)` for openings), and exact `A11-Commit` execution (buys selected `b` calls capped before next audit/budget end, forecasting and updating on each draw).
   - **Theorem 4 (`optimizer_v8.py`)**: Verify charged $O(\sqrt{B})$ full-support audits + shrinking empirical safeguard enforcing $\pi_i \to 1$ on truly feasible sites.

4. **Stage-A1 Runner, Manifest & Gate Analyzer Integrity (`P0` if wrong)**:
   - Inspect `s_hetmoo_v8/runner_v8.py`: verify exact unmodified held-out evaluation (`_oos_metrics`, `_synthetic_metrics`, `island_metrics`), exact rational CVR, both full `U` and fallback-zeroed `U`, `v8_source_sha256` hashing ALL files in `s_hetmoo_v8/`, and clean offline terminal-selector rescoring (verify it does NOT mutate live trajectory or RNG!).
   - Inspect `cluster/rpr_hetkg_v8_dev_20261228/build_v8_stageA1_pilot.py`: verify exact 130 runs (`4 arms × 6 cells × 5 seeds = 120` + `A11-Commit × 2 B=800 ops cells × 5 seeds = 10`), Slurm-only `allowed_nodes` (`slurm_node001/003/004/005`), and canary manifest.
   - Inspect `cluster/rpr_hetkg_v8_dev_20261228/analyze_v8_dev_on_hpc.py`: verify EVERY Stage-A1 unrounded survival gate from `FH_HetKG_R15_Verdict.md` §6 is checked faithfully, **`A11` is the SOLE prespecified flagship** (no retrospective promotion of `A01`/`A10`), strict unrounded comparisons (including strict HV > parent on both `B=800` ops cells, LOO paired `U` vs both parent and `A11-Commit`, zero operational fallbacks, 5/5 islands + `<= 0.01` loss on parent-success seeds, `A11 > A10` on RZ & non-negative on ops, pooled `B=800 < 100 s`, and fail-closed on missing receipts!). Also note clearly whether `FixedStage` is absent from the 130-run Stage A1 screen (per §6 Stage A1 table vs Stage A2 G1/G3).

5. **Run Verification Suite Independently**:
   - Execute `python -B -m pytest -W error -p no:cacheprovider s_hetmoo_2026/s_hetmoo_v8/test_rpr_hetkg_v8.py` and confirm 100% PASS with 0 warnings.

## Output Format
Produce a crisp, structured forensic audit report in English with:
- **Executive Verdict**: `PASS (P0 = 0)` or `BLOCKED (P0 = N)`.
- **P0 Findings** (if any — exact `file:line`, mathematical/code counterexample, minimal fix).
- **P1 Findings** (important non-blocking issues, if any).
- **P2 Notes** (minor observations).
- **Verified Checklist Summary** (protected trees, seed isolation, live pure-Python fairness, Theorems 1–4, pruning proofs, Stage A1 runner/analyzer, pytest count).
