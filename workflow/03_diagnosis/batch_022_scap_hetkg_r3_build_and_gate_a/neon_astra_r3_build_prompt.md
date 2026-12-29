# Neon Surgical Harness Contract — SCAP-HetKG Stage-2A-R3 (`SCAP_R3.patch` + Isolated `SCAP_R3_Horizon.patch` Gate A Bundle)

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) operating under Gemini Neon's Surgical Harness Contract for Round 22 (`batch_022_scap_hetkg_r3_build_and_gate_a`).

Reply strictly in **English**. Follow every constraint below with zero shortcuts, zero cheating, zero scope creep, and zero unauthorized edits.

---

## 1. Strict File Whitelist & Zero-Drift Ban

### ALLOWED repository files to edit:
1. `s_hetmoo_2026/s_hetmoo_scap/variance_event.py` — **APPLY `SCAP_R3.patch` VERBATIM ONLY. ZERO manual extras.**
2. `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py` — **APPLY `SCAP_R3.patch` VERBATIM ONLY. ZERO manual extras.**
3. `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py` — **APPLY `SCAP_R3.patch` VERBATIM ONLY. ZERO manual extras.**
4. `s_hetmoo_2026/s_hetmoo_scap/runner.py` — **APPLY `SCAP_R3.patch` VERBATIM ONLY. ZERO manual extras.**
5. `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`
6. `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md`
7. `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/build_stage2_pilot.py`
8. `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/run_scap_shard.py`
9. `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/analyze_scap_dev_on_hpc.py`

### ALLOWED scratch outputs (strictly outside Git repo, inside scratch folder):
- `C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_imm.tar.gz`
- `C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_hor.tar.gz`
- Clean up any temporary staging directory in `%TEMP%` or `scratch/tmp_*` before finishing.

### STRICTLY FORBIDDEN to modify or create:
- `s_hetmoo_2026/s_hetmoo_scap/__init__.py` and `s_hetmoo_2026/s_hetmoo_scap/lean/*` (keep 0 diff).
- ALL 24 frozen/protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v8/`, `s_hetmoo_cov/`, `cluster/fh_hetkg*`, `cluster/rpr_hetkg*`, `paper/`).
- `workflow/ROADMAP.md`, `workflow/loop_state*.json`, `workflow/loop_active.json`, or any files inside `batch_019_*`, `batch_020_*`, `batch_021_*`.
- **NEVER run or access confirmation seeds `300..319`**. Dev seeds `100..104` only.
- **NEVER run `git commit`, `git push`, or any cluster/Slurm commands** (Neon handles commit/push/Slurm after independent `read-only` audit).

---

## 2. Exact Task Specifications

### Task A — Apply `SCAP_R3.patch` Verbatim & Verify Exact Source SHA-256 + Deterministic Checks
1. Apply `workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3.patch` verbatim:
   ```powershell
   git apply --check workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3.patch
   git apply workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3.patch
   git apply --reverse --check workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3.patch
   ```
2. Verify:
   - Core physical LOC across the 5 core files (`__init__.py`, `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, `runner.py`) is **EXACTLY `1099 <= 1100`**.
   - 5-file core SHA-256 (`scap_source_sha256()`) is **EXACTLY `c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`**.
   - Run `python -W error workflow/03_diagnosis/batch_021_scap_hetkg_stage2a_r2_slurm_pilot/attachments/SCAP_R3_Checks.py` — MUST exit `0` with all checks passing!

### Task B — Migrate `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` & Pass Full `pytest -W error` + 16 Lean 4.37.1 Proofs
1. Read `test_scap_hetkg.py` and `SCAP_R3_Review.md` (§3, §4).
2. Migrate ONLY obsolete R2 assertions that depended on removed R2 internals:
   - signed probit shift fields (`event.beta`, `event.cov`, `event.rows`, `[h, r]` rows) -> replaced by R3 one-sided empirical predictive stress (`event.resid`, `event.q`, `event.z`, `[mu, d]` rows, singleton-only `observe(..., single=...)`),
   - R2-C Matérn anchor basis (`ANCHORS` in route C) -> replaced by standardized within-leaf-centered linear variance features `units = sqrt(12 * where(axes < d, 1, d))`,
   - R2 retained-plan API (`policy.retained`, `opt.greedy(H, prior)`) -> removed in R3,
   - R2 exact-16-df split screen timing -> R3 allows valid Ville early crossing at completed-block prefixes with single spending charge per panel.
3. Preserve ALL safety, seed-isolation (`300..319` rejected), partial-block, zero-noise/deterministic-channel, exposure-count, budget, DP, single-thread determinism, finite-lattice exhaustion, and `NoCrossSiteVar` isolation invariants.
4. Add comprehensive R3 regression tests covering:
   - `split_gain` proper 7-scale mixture exact log-sum-exp identity, scale invariance under common rescaling of `(t, v)`, domination by unrestricted 2-child GLR, and Ville early crossing + single spending charge on duplicate refreshes,
   - Standardized linear-tree `SCAP-C` units ($\sqrt{12}$ box vs $\sqrt{12d}$ DCT) and strict orthogonality $X_{\text{leaf}}^\top X_{\text{smooth}} = 0$ + positive-definite Hessian,
   - Two-component working mixture constraint variance $s_i^2 = w_i s_{\mathrm{GP},i}^2 + (1-w_i)d_i + w_i(1-w_i)(g_i - \bar G_i)^2$ + PSD diagonal lift in `Policy.choose`,
   - One-sided empirical stress tail (`q >= z`, singleton-only updates leaving `resid` unchanged on `r=2` blocks, `p <= p_G` before guard, exact `mix_loss == log(2) - logaddexp(-L_G, -L_T)` to `1e-12`),
   - Exact `added_hv` against `realized_utilities`, bit-62 mask safety (`slate_size <= 63`, paid slate up to `min(47, max(16, len(front)+4))`),
   - `NoCrossSiteVar` bitwise clean-stream isolation across Routes A, B, C under R3,
   - `N = 800` long-budget single-thread runtime (`< 200s`, exact `total_evals == 800`, finite metrics).
5. Run and verify **100% PASS** with zero warnings:
   ```powershell
   pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py
   ```
   Confirm all 16 Lean 4.37.1 theorems compile cleanly with zero warnings/sorry.

### Task C — Update `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md` per `SCAP_R3_Review.md` §4
Update `THEORY_PROOFS_THEOREMS_1_TO_4.md` accurately and completely for R3:
1. **Theorem 1**: Add the two-component working mixture variance $s_i^2 = w_i s_0^2 + (1-w_i)d_i + w_i(1-w_i)(g_i - \bar G_i)^2$ (law of total variance under the working mixture, explicitly distinguished from a frequentist confidence radius) and PSD covariance diagonal lift $M = M_0 + \operatorname{diag}([s_i^2 - M_{0,ii}]_+ + 10^{-24})$.
2. **Theorem 2**: Replace the R2 single-scale split test with the proper 7-scale mixture martingale $E_{\mathrm{mix}}$ ($c \in \{4^{-3}, \dots, 4^3\}$) and Ville's inequality proof permitting valid early crossing at completed-block prefixes with arbitrary adaptive site selection under the constant positive Gaussian null (explicitly qualifying operational/non-Gaussian splits as exploratory). Update Route C from Matérn anchors to standardized within-leaf-centered linear variance features ($\sqrt{12}$ box, $\sqrt{12d}$ DCT) with coercive strictly convex objective and explicit finite-depth/four-axis model-discrepancy qualification.
3. **Theorem 3**: Replace the signed probit shift exposition with the one-sided empirical predictive stress score (pre-block singleton innovations $R_j = (G_j - m_j)/d_{*,j}$, $q = \max(z, \min(6, R_{(\lceil(1-\alpha)M_R\rceil)}))$, smoothed ECDF forecast $\bar\theta_T$, $\tilde p = p_z + w_T(\min(p_z, p_q) - p_z) \le p_z$ before guard, exact $\log 2$ prequential telescoping, and simultaneous Hoeffding override guard).
4. **Propositions 1–2 & Section 5**: Document constraint-aware coordinate sweeps, exact `added_hv`, 64-candidate full-GP rerank, enlarged paid slate (`<= 47`, total `<= 63`), removal of retained-plan substitution, and the `R3-Immediate` vs `R3-Horizon` (deletion-priority + common-suffix KG) comparison.
5. **Master Symbol Table & Post-R3 Line-Number Traceability**: Verify EVERY symbol and EVERY line number matches the exact post-R3 `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, and `runner.py`.

### Task D — Extend Cluster Scripts (`build_stage2_pilot.py`, `run_scap_shard.py`, `analyze_scap_dev_on_hpc.py`) for Gate A (Dual Planners) & Stage-2A-R3 (Gate B)
1. **`build_stage2_pilot.py`**:
   - Add `GATE_A_CELLS = [("HD-Nonlin-20", 500), ("HD-Spectral-30", 500), ("Homo-Null-20", 800), ("Microgrid-BESS-24", 800), ("ED-Staff-24", 300), ("Het-RZDT2", 300)]` and `GATE_A_NOCROSS_CELLS = GATE_A_CELLS[:4]`.
   - Extend `--phase` choices to `("stage2a", "stage2a_r2", "gate_a_r3", "stage2a_r3", "stage2b")`.
   - Add `--variant` choices `("immediate", "horizon")` (default `"immediate"`) and `--source-root` (optional Path, default `ROOT`, so Horizon manifests/bundles can be built cleanly from an isolated temp directory with exact Horizon SHA `ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b` without polluting the repo!).
   - In `gate_a_r3` mode:
     - Build **50 runs** (`SCAP-C` on all 6 `GATE_A_CELLS` × 5 dev seeds = 30 runs + `SCAP-C-NoCrossSiteVar` on `GATE_A_NOCROSS_CELLS` × 5 dev seeds = 20 runs) packed into `10` LPT shards (default `--shards 10`).
     - Tag suffix `tag = "imm" if variant == "immediate" else "hor"`.
     - Set remote `cwd = f"{REMOTE_BASE}/source_r3_{tag}"`, `out_dir = f"{REMOTE_RESULTS_ROOT}/gate_a_r3_{tag}"`, `phase = f"gate_a_r3_{tag}"`, manifest `manifests/gate_a_r3_{tag}_50_runs.json`, tasks `gate_a_r3_{tag}_{len(tasks)}_tasks.jsonl`, plus 1-item canary (`Microgrid-BESS-24|B300|SCAP-C|s100`, `manifests/gate_a_r3_{tag}_canary_1_run.json`, `gate_a_r3_{tag}_canary_1_task.jsonl`).
   - In `stage2a_r3` mode:
     - Build **200 runs** (`20` `STAGE2A_CELLS` × `("SCAP-A", "SCAP-C")` × `DEV_SEEDS`) packed into `40` five-run LPT shards (default `--shards 40`).
     - Set `phase = "stage2a_r3"` (EXACT match required by `SCAP_R3_Gate.py` and `SCAP_R3_Horizon_Gate.py`!), `cwd = f"{REMOTE_BASE}/source_r3_{tag}"`, `out_dir = f"{REMOTE_RESULTS_ROOT}/stage2a_r3_{tag}"`, manifest `manifests/stage2a_r3_{tag}_200_runs.json`, tasks `stage2a_r3_{tag}_{len(tasks)}_tasks.jsonl`.
   - Keep `allowed_nodes = SLURM_NODES` strictly on EVERY generated task (`slurm_node001, 002, 004, 005, 006`).
   - Preserve 100% backward compatibility for `stage2a`, `stage2a_r2`, `stage2b`.
2. **`run_scap_shard.py`**:
   - Keep ALL existing JSONL fields and resume checks intact.
   - Add two zero-monkeypatch post-trajectory telemetry fields in `_compact_record`:
     - `max_slate_size`: `max((int(b.get("slate_size", 0)) for b in out["actions"]), default=0)`
     - `archive_oracle_hv` and `archive_oracle_hv_ratio`: for synthetic problems ONLY (when `out["hv_ratio"] is not None`), extract unique visited designs `sorted({tuple(b["x"]) for b in out["actions"]})`, evaluate closed-form `prob.true_means` & `prob.is_truly_feasible`, and compute the exact feasible nondominated archive HV and HV ratio (`None` for operational problems so zero extra OOS evaluations occur!).
3. **`analyze_scap_dev_on_hpc.py`**:
   - Verify 100% schema compatibility with **BOTH** `SCAP_R3_Gate.py` and `SCAP_R3_Horizon_Gate.py` (test in-memory with a synthetic `stage2a_r3` summary against unmodified `SCAP_R3_Gate.py`, leaving zero mock files behind!).
   - Verify `analyze_scap_dev_on_hpc.py` ALSO runs cleanly on `gate_a_r3_imm` and `gate_a_r3_hor` panels (`50` runs, 6 cells, `SCAP-C` + `SCAP-C-NoCrossSiteVar`), reporting:
     - `archive_oracle_hv_ratio` mean per cell/method (when available), `max_slate_size_max`,
     - Exact Gate A evaluation table (`SCAP_R3_Review.md` §6.1): `Nonlin-500 archive HVr >= 0.980, CVR <= 0.10`, `Spectral-500 archive HVr >= 0.955, CVR <= 0.10`, `Homo-Null-800 CVR <= 0.10`, `Microgrid-800 U > 0, CVR <= 0.25, pos >= 4/5`, `ED-300 U >= 0.15, pos 5/5`, `RZDT2-300 HVr >= 0.96, dual-island >= 4/5`, plus exact `Full - NoCrossSiteVar` mean delta across the 3 heterogeneous cells (`Nonlin-500`, `Spectral-500`, `Microgrid-800`) and across all 4 controlled cells!
   - Also check `P1-02` from Round 20 audit while touching `analyze_scap_dev_on_hpc.py`: verify receipt `jsonl_bytes == len(raw)` and row `shard_tag == tag` cleanly!

### Task E — Verify Isolated `SCAP_R3_Horizon.patch` & Build Both Scratch Source Bundles
1. Verify `SCAP_R3_Immediate` bundle: pack `C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_imm.tar.gz` from the patched repo (`src_sha == c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`).
2. In an isolated temporary directory (e.g. `scratch/tmp_r3_horizon_verify`), copy `s_hetmoo_2026` at R2 `80ed5dd`, apply `SCAP_R3_Horizon.patch` verbatim, copy in the updated `cluster/scap_hetkg_dev_20261229/{build_stage2_pilot.py, run_scap_shard.py, analyze_scap_dev_on_hpc.py}`, run **`python -W error SCAP_R3_Horizon_Checks.py`** (MUST exit `0` with `1100` core LOC and exact SHA `ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b`!), pack `C:\Users\Liang\.gemini\antigravity\brain\8a90ea24-6a39-4358-af62-828ed963ee34\scratch\source_bundle_scap_r3_hor.tar.gz`, and delete `scratch/tmp_r3_horizon_verify` cleanly!
3. Do NOT leave generated manifest/jsonl files inside `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/` yet (keep the repo diff strictly to the 9 whitelisted files; Neon will generate the final manifests right after independent `read-only` audit!).

---

## 3. Verification Checklist Required in Your Final Reply
Report exact command outputs for:
1. `git status --short` and `git diff --stat` (proving ONLY the 9 whitelisted files changed; `0` diff in `__init__.py`, `lean/`, all 24 protected dirs, `ROADMAP.md`, and batches 019–021).
2. Core LOC (`== 1099`) & 5-file SHA-256 (`== c5efcf8c48ef02d11836c28f9fd753085eb8be6b4bdbc43921d202146d48d4f2`) for Immediate, plus isolated Horizon verification (`== 1100` LOC, `== ea6bdfb99f2245dce4192ca4cf6a534d14bfeb1939c564bad0a47fb90f2b5e9b`, `SCAP_R3_Horizon_Checks.py` exit `0`).
3. `python -W error .../SCAP_R3_Checks.py` exit code `0`.
4. `pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py` exit code `0` (exact pass count + `N=800` timing + `16/16` Lean 4.37.1 checks).
5. Unmodified `SCAP_R3_Gate.py` schema compatibility verification on `analyze_scap_dev_on_hpc.py` synthetic output + Gate A in-memory analyzer self-check.
6. Exact file sizes and verified internal core SHA-256 of both scratch bundles (`source_bundle_scap_r3_imm.tar.gz` and `source_bundle_scap_r3_hor.tar.gz`).
