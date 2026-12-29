# Independent Read-Only Forensic Audit — `SCAP-HetKG` Theorems 1–4 & Lean 4.37.1 Formalization

You are an independent **read-only** mathematical & code-alignment auditor (`gpt-6.3-astra`, effort `ultra`, `sandbox = read-only`).

## Strictly Permitted Scope
Inspect ONLY:
- `s_hetmoo_2026/s_hetmoo_scap/THEORY_PROOFS_THEOREMS_1_TO_4.md`
- `s_hetmoo_2026/s_hetmoo_scap/lean/SCAPTheorems.lean`
- `s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py`
- `s_hetmoo_2026/s_hetmoo_scap/{__init__.py, mean_proposals.py, variance_event.py, acquisition_report.py, runner.py}`
- `workflow/01_brainstorm/attachments/SCAP_Stage0_Review.md`

You may run read-only `& "C:\Users\Liang\.elan\bin\lean.exe" s_hetmoo_2026\s_hetmoo_scap\lean\SCAPTheorems.lean` and `pytest -W error s_hetmoo_2026/s_hetmoo_scap/lean/test_lean_scap.py`. Do NOT edit any files or touch cluster jobs.

## Audit Checklist
1. **Lean 4.37.1 Kernel Verification**: Execute `lean.exe` directly; confirm exit `0`, 0 errors, 0 warnings, 0 `sorry`/`admit`/custom `axiom`, and verify every theorem's `#print axioms` contains ONLY `propext` and/or `Quot.sound` (no `Classical.choice` or `sorryAx`). Also check that every Lean theorem statement is mathematically non-vacuous (no contradictory hypotheses or trivial tautologies masquerading as deep bounds!).
2. **Proof Rigor & Zero Gaps (Theorems 1–4 + Propositions 1–2)**: Check EVERY proof step in `THEORY_PROOFS_THEOREMS_1_TO_4.md` for hidden assumptions, missing quantifiers, sign errors, wrong constants (e.g., $\beta = 0.25$, $c = 0.75$, $\kappa_s = 16$, `PRIOR_BETA = [0, -1.7]`, margin clip `[-6, 6]`, tie threshold $\tau_N = 10^{-4}(\min n_i)^{-1/4}$), or overclaimed guarantees relative to `SCAP_Stage0_Review.md`.
3. **1-to-1 Code-to-Theory Traceability**: Verify EVERY cited file/line reference in `THEORY_PROOFS_THEOREMS_1_TO_4.md` matches the actual frozen `ecc4678` code in `s_hetmoo_2026/s_hetmoo_scap/*.py`. Flag any formula mismatch or unimplemented claim as P0.
4. **Symbol Hygiene**: Check the Master Symbol Table and prose for any overloaded/colliding symbols (one symbol = one meaning; one meaning = one symbol) or undefined subscripts/superscripts.
5. **Unpublished Precursor Hygiene**: Confirm ZERO citations or references to unpublished Tan drafts (`POSLS-KG`, `VEPM`, `Tan-GPR`).

## Output Format (English, concise)
1. **Verdict**: `PASS — 0 P0, <M> P1` or `FAIL — <N> P0, <M> P1`.
2. **Lean Kernel Verification Table** (exit code, axiom audit, non-vacuity check).
3. **Itemized Findings** (P0 / P1 / P2 with exact file/line references and minimal fixes if any).
