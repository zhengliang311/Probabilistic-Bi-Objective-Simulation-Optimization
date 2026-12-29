# Independent Tier-L Read-Only Final Sign-Off Audit — `batch_018` (Cycle 2)

You are an independent **read-only** forensic auditor (`gpt-6.3-astra`, effort `ultra`, `sandbox = read-only`).
Your sole task: verify whether Cycle 2 (`workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/04_astra_cycle2_fix_report.md`) cleanly closed ALL remaining findings from your Cycle-1 re-audit (`02_codex_audit_signoff.md`) plus Neon's `Microgrid-BESS-24` `Event` numerical fix, with **zero new P0s**, **core physical LOC <= 1,100**, and **zero unauthorized edits** outside `s_hetmoo_2026/s_hetmoo_scap/`.

## Strictly Permitted Scope
- Inspect ONLY:
  - `s_hetmoo_2026/s_hetmoo_scap/__init__.py`
  - `s_hetmoo_2026/s_hetmoo_scap/mean_proposals.py`
  - `s_hetmoo_2026/s_hetmoo_scap/variance_event.py`
  - `s_hetmoo_2026/s_hetmoo_scap/acquisition_report.py`
  - `s_hetmoo_2026/s_hetmoo_scap/runner.py`
  - `s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`
  - `workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/02_codex_audit_signoff.md`
  - `workflow/03_diagnosis/batch_018_scap_hetkg_stage1_lean_build/04_astra_cycle2_fix_report.md`
- You may run read-only `git status --short`, `git diff --name-only HEAD`, LOC counts, and isolated/full `pytest -W error s_hetmoo_2026/s_hetmoo_scap/test_scap_hetkg.py`.
- Do NOT edit any files, do NOT run live experiments or scheduler jobs, and do NOT access seeds `300..319`.

## Verification Checklist
1. **P0-2 (`NoCrossSiteVar` deterministic revocation)**: Verify `Variance.fit` computes `self.zero` from clean history before zeroing `T`, `MeanModel` stores/uses `self.det`, and `runner.py` passes `det=var.zero` everywhere (including `partial()`). Re-test your exact spread `0` vs `±0.5` counterexample across routes A/B/C.
2. **P0-6 (Split screening vs replacement nominations)**: Verify `self.nominated[o]` is preserved separately from `self.axes[o]` through `_propose()`, and re-test your 5D binary cube counterexample (accepted split `0` + viable split on axis `4` at node `3`).
3. **NEW P0-A (`NoCrossSiteVar` planning mean-information leakage)**: Verify `Policy.choose()` passes `shared_noise` (`var.shared.predict`) into `Plan(..., noise=...)` and `objective_kg`, while keeping local `v` only for local `g`/`tangent` under diagonal `L`. Re-test your `±0.5` vs `±9` counterexample.
4. **NEW P0-B (`Event` margin blowup & init-phase scale refresh)**: Verify `MeanModel.fit` refreshes while `len(U) <= 6`, `Event` centers its strictly convex ridge prior at `[0, -1.7]`, `Event._scores` clips `(tau - mu) / max(sqrt(v + sd^2), 1e-6)` to `[-6, 6]`, prequential mixture identity `mix_loss <= min(loss) + log(2)` still holds exactly, and `NoCrossSiteVar` clean-history isolation is preserved in `Event`.
5. **P1-1 (Cached Schur/Woodbury precision)**: Re-test clustered deterministic seed `104` call `33` (and `100..104`) against fresh Cholesky.
6. **P1-2 (Quadrature accuracy)**: Re-test BOTH `IG(2, 1)` (margin `1.68`, SD `0.02`, exact `0.750832`) and `Route B` shifted lognormal (margin `6.30`, SD `0.60`, exact `0.744678`), plus confirm no edge-case regression (e.g., `s=0`, `offset>0`, `v_max<=0`, `z<=0`).
7. **P1-7 (`FixedStage` unconfounded)**: Verify `FixedStage` Stage 2 optimizes the same `Plan.greedy(..., repeats_only=True)` convex objective over paid sites with matching restricted dual bound.
8. **P0-3* (`Plan.compare` literal sequence preservation)** and **`Raw` active-kernel exclusion**.
9. **Core physical LOC** (`__init__.py` + 4 core `.py` files <= 1,100) and **zero unauthorized tracked diffs** (`git diff --name-only HEAD`).

## Output Format (English, concise)
1. **Verdict line**: `PASS — 0 P0, 0 P1 — Stage 2A Slurm pilot AUTHORIZED` OR `FAIL — <N> P0, <M> P1 — Hold Stage 2`.
2. **Item-by-item verification table** (`P0-2`, `P0-6`, `NEW P0-A`, `NEW P0-B`, `P1-1`, `P1-2`, `P1-7`, `P0-3*/Raw`, `LOC`, `Git Diff`).
3. Only if FAIL: exact reproducing counterexample(s) and minimal fix.
