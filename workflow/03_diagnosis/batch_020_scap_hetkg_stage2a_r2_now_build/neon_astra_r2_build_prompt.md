# Neon Surgical Harness Contract — SCAP-HetKG Stage-2A-R2 (`SCAP_R2_Now.patch`) Implementation, Tests, Proofs, Cluster Telemetry & Local Smoke Qualification

You are Codex (`gpt-6.3-astra @ ultra`, `workspace-write`) operating under Gemini Neon's Surgical Harness Contract for Round 20 (`batch_020_scap_hetkg_stage2a_r2_now_build`).

Reply strictly in **English**. Follow every constraint below with zero shortcuts, zero cheating, zero scope creep, and zero unauthorized edits.

---

## 1. Strict File Whitelist & Zero-Drift Ban

### ALLOWED files (edit/create ONLY these 10 files):
1. `s_hetmoo_2026/s_hetmoo_scap/variance_event.py` — **APPLY `SCAP_R2_Now.patch` VERBATIM ONLY. ZERO manual extras.**
2. `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py` — **APPLY `SCAP_R2_Now.patch` VERBATIM ONLY. ZERO manual extras.**
3. `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py` — **APPLY `SCAP_R2_Now.patch` VERBATIM ONLY. ZERO manual extras.**
4. `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`
5. `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md`
6. `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/build_stage2_pilot.py`
7. `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/run_scap_shard.py`
8. `s_hetmoo_2026/cluster/scap_hetkg_dev_20261229/analyze_scap_dev_on_hpc.py`
9. `workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_and_mechanism.py` (new script)
10. `workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_report.md` (new report)

### STRICTLY FORBIDDEN to modify or create:
- `s_hetmoo_2026/s_hetmoo_scap/runner.py`, `s_hetmoo_2026/s_hetmoo_scap/__init__.py`, `s_hetmoo_2026/s_hetmoo_scap/lean/*` (keep 0 diff).
- ALL 22 frozen/protected directories (`benchmarks/`, `engineering_cases/`, `baselines/`, `phase0_tan_errata/`, `data/`, `s_hetmoo_v2..v8/`, `s_hetmoo_cov/`, `cluster/fh_hetkg*`, `cluster/rpr_hetkg*`, `paper/`).
- `workflow/ROADMAP.md`, `workflow/loop_state*.json`, `workflow/loop_active.json`, or any files inside `batch_019_*`.
- **NEVER run or access confirmation seeds `300..319`**. All local smoke runs MUST use dev seeds `100..104` only.
- **NEVER run `git commit` or `git push`** (Neon handles commit/push after independent `read-only` audit).

---

## 2. Exact Task Specifications

### Task A — Apply `SCAP_R2_Now.patch` Verbatim & Run Deterministic Qualification Checks
1. Inspect and apply `workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Now.patch` using:
   ```powershell
   git apply --check workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Now.patch
   git apply workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Now.patch
   ```
2. Verify that the core physical LOC across the 5 core files (`__init__.py`, `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, `runner.py`) is **EXACTLY `1098 <= 1100`** (counting all lines including blank lines via `len(p.read_bytes().splitlines())`).
3. Run:
   ```powershell
   python -W error workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Checks.py now
   ```
   It MUST exit `0` with all checks passing.

### Task B — Update `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` & Verify Full Suite + 16 Lean Proofs
1. Read `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py` and `workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Review.md` (§2, §4).
2. Update ONLY the obsolete R1 behavioral assertions that explicitly depended on:
   - R1's removed unconditional fresh-first preemption (`fresh = [a for a in plan if not self.paid[a%m]]`),
   - R1's 2-parameter logistic tail expert (`beta.shape == (2,)`, `PRIOR_BETA`, `[1, z]` rows),
   - R1's global 16-df positive-gain split screen without node-local 16-df panel and martingale E-value threshold $2\log(3l(l+1)/0.05)$,
   - R1's old pair-vs-2-singles continuation compare (R2 compares equal-cost 1-call or 2-call immediate opposite-payment-class actions on 32 common Gaussian draws with `gains[1] > gains[0] + 1e-12`),
   - Manually constructed `Policy.choose(...)` tests that must now call `report(a, model, var, event)` first so `model.event` is bound.
3. Preserve ALL safety, interface, seed-isolation, partial-block, zero-noise/deterministic-channel, exposure-count, budget, DP, single-thread determinism, finite-lattice exhaustion, and `NoCrossSiteVar` isolation invariants.
4. Add explicit R2 unit & regression tests covering:
   - Harmonic KL-minimizing center `_center(T, K, root)` relative shrinkage bound $|\tilde v_C / u_C - 1| \le 2/(K+2)$ across extreme `R` & `u` ratios and empty-cell fallback (`K=0 -> root`),
   - Node-local 16-df martingale E-value split test (constant-variance null rejected, genuine contrast accepted, zero-contrast null rejected, `tests[o]` monotonically incremented per completed panel),
   - 1D calibrated probit quantile shift `b` (`beta.shape == (1,)`, `cov.shape == (1, 1)`, `0 < cov <= 1`, uncertain openings have small `r = sqrt(v)/d`, variance-quadrature `pt`, exact `mix_loss == log(2) - logaddexp(-L_G, -L_T)` to `1e-12`, extreme margin clipping `[-6, 6]`, and exact zero-noise deterministic threshold),
   - Unified `Plan`-`Event` marginal anchor (`|ndtr(-g/sqrt(diag(K))) - clip(p_Event, 1e-12, 1-1e-12)| < 1e-10` for both paid and candidate slate entries),
   - Equal-cost opposite-payment-class `Plan.compare` (common draws, `funded_repeat` diagnostic key logged, zero fresh-first override),
   - `NoCrossSiteVar` bitwise clean-stream isolation across Routes A, B, and C under R2,
   - `N = 800` long-budget single-thread runtime test (`< 200s`, exact `total_evals == 800`, finite metrics).
5. Run and verify **100% PASS** with zero warnings:
   ```powershell
   pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py
   ```
   (Verify all 16 Lean 4.37.1 theorems compile cleanly via `C:\Users\Liang\.elan\bin\lean.exe` inside `test_lean_scap.py`!)

### Task C — Update `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md` per `SCAP_R2_Review.md` §3
Read `THEORY_PROOFS_THEOREMS_1_TO_4.md` carefully and update it cleanly to reflect EVERY R2 mathematical change and proof obligation from `SCAP_R2_Review.md` §3:
1. **Theorem 2**:
   - Harmonic KL-minimizing center $m_C = 2 R u_C / (R + u_C)$ for $K_C > 0$ (with $u_C = \max(T_C/K_C, 10^{-12})$ and $m_C = R$ for $K_C = 0$), proving it minimizes $\mathrm{KL}(\mathcal{N}(0,m)\|\mathcal{N}(0,u_C)) + \mathrm{KL}(\mathcal{N}(0,m)\|\mathcal{N}(0,R))$ and satisfies the deterministic relative bound $|\tilde v_C / u_C - 1| \le 2/(K_C+2)$ and center error term $2|m_C - v_x|/(K_C+2)$ for Route A.
   - Frozen-center strict convexity & coercivity proof for Routes B/C (positive Hessian $\frac{1}{2}X^\top \operatorname{diag}(T_j e^{-\eta_j}) X + \operatorname{diag}(m_c e^{-a_c}, I) \succ 0$, retaining discrepancy term of Eq. (5) and local 16-df blend / deterministic-channel / clipping qualifications).
   - Martingale E-value forward split test ($2\log E = \sum_j [k_j\log(u_*/v_j) + T_j(1/u_* - 1/v_j)] > 2\log(3l(l+1)/0.05)$ on completed node-local 16-df panels with both children present and $u_* > 0$): include the complete nonnegative martingale / truncation / Fatou / conditional Markov proof bounding constant-variance Gaussian null false splits by $0.05$ per run across all 3 outputs (explicitly noting no general claim under non-Gaussian / shifted-exponential noise).
2. **Theorem 3**:
   - Replace the 2-parameter logistic tail expert with the 1D strictly convex calibrated probit quantile shift $b$: $d = \max(10^{-6}, \sqrt{v+s^2})$, $h = \operatorname{clip}((\mu-\tau)/d, -6, 6)$, $r = \sqrt{v}/d$, $y = 2\mathbf{1}\{G>\tau\}-1$, $L(b) = \frac{1}{2}b^2 - \sum_j \log\Phi(y_j(h_j+r_j b))$, strictly positive Hessian $1 + \sum_j r_j^2\lambda_j(\lambda_j+q_j) > 0$, one-call forecast $\bar\theta_T = \Phi((h+r\hat b)/\sqrt{1+r^2 C})$, and variance-quadrature design probability $p_T = \sum_l w_l \Phi((\tau - \mu - (z_{1-\alpha}+\hat b)\sqrt{V_l})/\sqrt{s^2+V_l C})$.
   - Preserve exact prequential log-mixture identity $L_{\mathrm{mix}} = \log 2 - \log(e^{-L_G}+e^{-L_T})$, forecast clipping, and empirical-Bernstein guard, with explicit qualifications that forecast regret is not an admission or tail-calibration guarantee.
3. **Proposition 2 & Section 5 (Planning)**:
   - Document unified `Plan`-`Event` marginal anchoring $K_g = M + D_t L D_t$, $z_* = \Phi^{-1}(1-\alpha) + w_T \hat b$, $t_i = \frac{1}{2} z_* \sqrt{v_i}$, $g_i = -\sqrt{K_{g,ii}}\Phi^{-1}(\operatorname{clip}(p_i, 10^{-12}, 1-10^{-12}))$, `.75` boundary interleaving, removal of fresh-first preemption, and generalize Proposition 2 to equal-cost 1-call or 2-call immediate prefixes (empty suffix allowed) with paired concentration radius $2A\sqrt{\log(2/\delta)/(2L)}$ at $L=32$ (noting positive sample mean is a sample-average decision rule, not a significance certificate).
4. **Master Symbol Table & Line-Number Traceability**:
   - Verify EVERY symbol and EVERY code-to-proof line number matches the exact post-R2 `mean_proposals.py`, `variance_event.py`, `acquisition_report.py`, and `runner.py`.

### Task D — Extend Cluster Scripts (`build_stage2_pilot.py`, `run_scap_shard.py`, `analyze_scap_dev_on_hpc.py`) for `stage2a_r2` & R2 Mechanism Telemetry
1. **`build_stage2_pilot.py`**:
   - Add `STAGE2A_R2_ROUTES = ("SCAP-A", "SCAP-C")`.
   - Extend `--phase` choices to `("stage2a", "stage2a_r2", "stage2b")`.
   - Implement `build_stage2a_r2_items(num_shards: int = 40)` covering the EXACT 20 `STAGE2A_CELLS` × `("SCAP-A", "SCAP-C")` × `DEV_SEEDS` (`100..104`) = **200 runs** packed into `40` LPT shards (5 runs per shard!).
   - In `stage2a_r2` mode, write:
     - `manifests/stage2a_r2_200_runs.json` (`phase="stage2a_r2"`, `routes=["SCAP-A", "SCAP-C"]`, `n_items=200`, `num_shards=40`)
     - `stage2a_r2_40_tasks.jsonl` (strictly `allowed_nodes=SLURM_NODES`, Slurm lease ONLY!)
     - 1-item R2 canary: `manifests/stage2a_r2_canary_1_run.json` (`Microgrid-BESS-24|B300|SCAP-A|s100`, `phase="stage2a_r2_canary"`) + `stage2a_r2_canary_1_task.jsonl`.
   - Keep `stage2a` and `stage2b` backward-compatible.
2. **`run_scap_shard.py`**:
   - Keep ALL existing JSONL fields unchanged.
   - Add compact scalar R2 mechanism telemetry in `_compact_record` computed purely from `out["actions"]`, `out["expert_losses"]`, `out["mix_loss"]`, and `out["recommended_x"]` (ZERO extra simulator calls!):
     - `n_optional_actions`: count of actions where `kind in ("open", "repeat")`
     - `n_optional_repeat_actions`: count of actions where `kind == "repeat"`
     - `n_optional_repeat_calls`: sum of `cost` for actions where `kind == "repeat"`
     - `n_optional_open_actions`: count of actions where `kind == "open"`
     - `n_optional_open_calls`: sum of `cost` for actions where `kind == "open"`
     - `n_kg_compares`: count of actions where `"kg" in b`
     - `n_funded_repeat`: count of actions where `b.get("funded_repeat") is True`
     - `mix_loss_identity_err`: `abs(float(out["mix_loss"]) - (math.log(2.0) - float(np.logaddexp(-out["expert_losses"][0], -out["expert_losses"][1]))))`
     - `recommended_visit_counts`: list of `int` total simulator call counts at each site `x` in `out["recommended_x"]`, aggregated from `out["actions"]` (`sum(b["cost"] for b in actions if b["x"] == x)`).
3. **`analyze_scap_dev_on_hpc.py`**:
   - Keep 100% compatibility with **`SCAP_R2_Gate.py`**! Specifically verify by running `SCAP_R2_Gate.py` against a synthetic/mock R2 summary generated by `analyze_scap_dev_on_hpc.py` (using a self-check test — do not leave mock files behind!) that EVERY assertion in `SCAP_R2_Gate.py` passes cleanly (`certificate` fields, `cells` keys, `methods == {'SCAP-A', 'SCAP-C'}`, `per_seed`, `splits`, `route_summary[route]['mean_wall_sec']` & `max_wall_sec`).
   - Add a `mechanism_telemetry` section to `summary` and `stage2a_r2_report.md` (gracefully handling optional new fields so R1 summaries still work!) reporting per route and per cell:
     - `null_splits_total` (across the 15 `Homo-Null-20` runs) and `non_null_splits_total` (across all non-null runs),
     - `optional_repeat_actions_mean`, `optional_repeat_calls_mean`, `funded_repeat_mean`, `kg_compares_mean`, `max_mix_loss_identity_err`,
     - Exact normalized failed-only coverage area $b = (h - U_{\mathrm{cov}})/3$ per cell/route (using `hv_ref = (1.55, 1.50)` -> area `2.325` for `ED-Staff-24`, `hv_ref` from `MicrogridBESS24Problem` for `Microgrid-BESS-24`, and `hv_raw / (hv_ref[0]*hv_ref[1])` for synthetic problems),
     - For `Microgrid-BESS-24` (and `ED-Staff-24`): counts of `empty_report_seeds` (`n_reported == 0`), `nonempty_infeasible_seeds` (`n_reported > 0 and hv == 0`), and `positive_hv_seeds` (`hv > 0`),
     - For synthetic problems (`Het-RZDT2`, HD, null): closed-form post-hoc evaluation of terminal `recommended_x` using `recommended_visit_counts` (if present) to report **`infeasible_singletons_per_run`** (count of recommended sites with visit count `== 1` and `not is_truly_feasible`) AND for `Het-RZDT2` **`dual_island_seeds`** (count of seeds out of 5 where deleting `F[:, 0] < 0.5` feasible points strictly lowers feasible HV AND deleting `F[:, 0] >= 0.5` feasible points strictly lowers feasible HV, per `SCAP_R2_Review.md` §4 Discovery gate!).

### Task E — Run Pre-Pilot Local Smoke & Mechanism Qualification (`r2_local_smoke_and_mechanism.py`)
Write and run `workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_and_mechanism.py` (dev seeds `100..104` ONLY, single-threaded, fast < 5 min total) and save its structured findings to `workflow/03_diagnosis/batch_020_scap_hetkg_stage2a_r2_now_build/r2_local_smoke_report.md`:
1. **End-to-end R2 smoke runs** (compared directly against the exact R1 per-seed numbers from `workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/stage2a_results/stage2a_summary.json`):
   - `Homo-Null-20 B=500`: `SCAP-A` (`s=100, 101`) & `SCAP-C` (`s=100`) — check null splits drop to `0` and CVR drops!
   - `HD-Nonlin-20 B=300`: `SCAP-A` (`s=100, 101`) & `SCAP-C` (`s=100`) — check non-null splits fire, CVR drops, `U_cov` improves!
   - `HD-Spectral-30 B=300`: `SCAP-A` (`s=100, 101`) & `SCAP-C` (`s=100`) — check `U_cov` / `HVr` / `CVR` / repeats!
   - `ED-Staff-24 B=300`: `SCAP-A` (`s=100`) & `SCAP-C` (`s=103` — the exact R1 `-0.782` collapse seed!) — check collapse resolved!
   - `Microgrid-BESS-24 B=500`: `SCAP-A` (`s=100, 101` — `s=101` was R1's `n_rep=0` abstention seed!) & `SCAP-C` (`s=101`) — check admission recovery!
2. **Paired Quiet-Quartile Variance Diagnostic** (on the terminal archives of the `HD-Nonlin-20 B=300` and `HD-Spectral-30 B=300` smoke trajectories):
   - Compare R1 arithmetic shrinkage (`2*root`) vs R2 harmonic shrinkage (`_center`) on the **exact same terminal archive** for the lowest physical-variance quartile of visited sites, computing median $|\log(\hat v / v_{\mathrm{true}})|$ and % reduction (target `>= 50%` reduction!).
3. **Log all diagnostics**: `U_cov`, `HV`/`HVr`, `CVR`, `n_rep`, `splits`, `n_optional_repeat_actions`, `n_optional_repeat_calls`, `n_funded_repeat`, `kg_flips`, `infeasible_singletons`, `mix_loss_identity_err`, `wall_sec`, and direct delta vs R1 `stage2a_summary.json`.

---

## 3. Verification Checklist Required in Your Final Reply
Report exact command outputs for:
1. `git status --short` and `git diff --stat` (proving ONLY whitelisted files changed, 0 diff in `runner.py`, `__init__.py`, `lean/`, and all 22 protected dirs).
2. Core physical LOC count of the 5 files in `s_hetmoo_scap/` (`== 1098 <= 1100`).
3. `python -W error workflow/03_diagnosis/batch_019_scap_hetkg_stage2a_competing_routes/attachments/SCAP_R2_Checks.py now` exit code `0`.
4. `pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py` exit code `0` (exact pass count + `N=800` timing + `16/16` Lean checks).
5. `SCAP_R2_Gate.py` schema compatibility verification on `analyze_scap_dev_on_hpc.py` output.
6. Summary table of `r2_local_smoke_report.md` (R2 vs R1 paired seed comparisons + quiet-quartile variance error reduction + split counts on null vs non-null).
