# Submission Package Build and Reproducibility Scope (`OR-v12`)

This directory (`s_hetmoo_2026/paper/or_v12_20261201/`) contains the zero-simulation finalized manuscript and Electronic Companion derived from `9be3b7c` (`OR-v11`) after integrating all Stage A–D revisions of `review_9be3b7c_20261201`, adding the tail-calibration parameters to EC Table A.1, unifying Proposition 2's proof heading in EC Appendix B, and restricting all citations (Main `70/70`, EC `13/13`) and all five external comparators strictly to published peer-reviewed literature. No optimization logic, simulator, published baseline, or experimental record was modified (`new_simulations = 0`).

## 1. Directory-Level PDF Compilation (Self-Contained)

All LaTeX, bibliography, table, and figure inputs needed to compile both PDFs are present in this directory. Using a standard TeX distribution with the packages listed in the source preambles, run:

```powershell
for ($i = 1; $i -le 3; $i++) {
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
}
python generate_sfa_audit.py
python verify_or_v12_manuscript.py
```

- **Main Manuscript**: `S_HetMOO_Operations_Research_Manuscript.pdf` (`11pt`, `1in` margins, `1.5` line spacing; Tables 1–4 placed after References; `70/70` published references).
- **Electronic Companion**: `S_HetMOO_Electronic_Companion.pdf` (Appendices A–C, Tables A.1 & C.1–C.21, `13/13` published references). The EC retains the compact supplement layout (`0.90in` margins, `1.18` spacing); before journal upload, verify applicable *Operations Research* EC formatting rules and apply official INFORMS styling if required.

## 2. Repository-Level Figure, Table, and Comparison Regeneration

Regenerating figures, LaTeX tables, and version-comparison ledgers is a repository-level workflow reading tracked compact summaries (zero simulations):

- `../generate_or_v12_assets.py` reads `../../results_or_v10_20261130/merged/` and `../../cluster/or_v11_20261201/{TRACE_COST_AUDIT.json, sensitivity_summary.csv, sensitivity_wilcoxon_holm.csv}`, filters to the five published external comparators and internal variants, recomputes exact double-precision Holm-Bonferroni adjusted $p$-values across the retained comparator families, regenerates Figs. 1, 2, 5, 6 and all data-driven tables, and writes `../../cluster/or_v12_20261201/OR_V12_METRICS_SUMMARY.json`.
- `../generate_or_v11_closure_assets.py` reproduces the collision-free Fig. 3 trajectory plot.
- `../../cluster/or_v12_20261201/compare_revisions_9be3b7c_to_or_v12.py` verifies AST invariance, protected-source diff, exact bibliography bijection, and SHA-256 fingerprints across `9be3b7c -> OR-v12`.

## 3. Server-Level Raw Run Auditing

Recomputing per-run physical call accounting or 15-seed sensitivity directly from raw `.jsonl` records requires the archived server directories (intentionally excluded from the lightweight local repository) and belongs on the compute server via `scheduleurm` (`../../cluster/or_v11_20261201/audit_trace_costs.py`).

## 4. Selected Formal, Symbolic, and Structural Checks

- `S_HetMOO_Proofs.lean`: Lean 4.36.0 machine-checked verification of nine selected scalar and integer algebraic cores over `Rat`/`Nat` (zero `sorry`, standard axioms only); probabilistic, real-analytic, and geometric proofs reside in EC Appendix B.
- `verify_symbolic_proofs.py` -> `SYMBOLIC_PROOF_AUDIT.json`: seven symbolic/special-function checks, 25 random 8×8 ARD UK numerical instances, finite $r_0\in\{2..10\}$ table, and 15 binomial KL checks.
- `verify_or_v12_manuscript.py`: selected structural, forbidden-term, bibliography bijection, protected-source diff, Lean/SymPy, and `pdflatex` log checks. A passing exit verifies these defined checks and does not substitute for mathematical or editorial review.

## 5. Pre-Submission Author Items

Bracketed author declarations in `Cover_Letter_OR_Draft.md`, the actual code/data availability link at the end of the main manuscript, and final journal-template EC formatting require completion by the authors prior to submission.
