# Submission Package Build and Reproducibility Scope (`OR-v13`)

This directory (`s_hetmoo_2026/paper/or_v13_20261225/`) contains the zero-simulation finalized manuscript and Electronic Companion derived from `30f27f0` (`OR-v12`) after incorporating all verified technical corrections of `review_30f27f0_20261201` (machine-computed 588→516 Holm audit with all 11 threshold crossings, 4-decimal pairwise $p$-values, fixed `DISPLAY_PROB` end-to-end asset regeneration, `Zitzler2000` citation and exact P1–P3 lattice formulas, one-inequality-per-line tail rules, and `Tail-rule constants` in Table A.1) alongside *Operations Research*-aligned editorial refinements (section lead-in paragraphs, one-equation-per-line displays with mathematical/physical intuition, zero-collision P1–P3 normalized coordinates $\check{x}_j$, numbered EC Appendix A subsections, `Herzel2021` & `MullerDay2019` *IJOC* positioning citations, and concise non-defensive prose). No optimization logic, simulator, comparator, benchmark, or experimental record was modified (`new_simulations = 0`).

## 1. Directory-Level PDF Compilation (Self-Contained)

All LaTeX, bibliography, table, and figure dependencies needed to compile both PDFs are present in this directory. Run three alternating `pdflatex` passes to resolve all cross-document references:

```powershell
for ($i = 1; $i -le 3; $i++) {
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
}
python generate_sfa_audit.py
python verify_or_v13_manuscript.py
```

- **Main Manuscript**: `S_HetMOO_Operations_Research_Manuscript.pdf` (`11pt`, `1in` margins, `1.5` line spacing; Tables 1–4 after References; `73/73` published references, 62 with verified DOIs).
- **Electronic Companion**: `S_HetMOO_Electronic_Companion.pdf` (Appendices A–C, numbered Sections A.1–A.4, B.1–B.6, C.1–C.2, Tables A.1 & C.1–C.21, `14/14` published references). Before journal upload, confirm applicable INFORMS *Operations Research* EC formatting guidelines for margins and spacing.

## 2. Repository-Level Zero-Simulation Regeneration and Automated Holm Audit

- `../generate_or_v13_assets.py` reads `../../results_or_v10_20261130/merged/` and `../../cluster/or_v11_20261201/{TRACE_COST_AUDIT.json, sensitivity_summary.csv, sensitivity_wilcoxon_holm.csv}`, verifies zero discrepancy on all 588 original Holm values, machine-computes all 516 retained comparisons and all 11 threshold crossings across 72 blocks, regenerates all 9 data-driven LaTeX tables (with 4-decimal pairwise $p$-values) and Figs. 1, 2, 5, 6 end-to-end, and writes `../../cluster/or_v13_20261225/{HOLM_RETAINED_COMPARISONS.csv, HOLM_FAMILY_SHIFTS.csv, HOLM_FAMILY_AUDIT.json, sensitivity_n800_5ext_compact.csv, OR_V13_METRICS_SUMMARY.json}`.
- `../generate_or_v11_closure_assets.py` reproduces the collision-free Fig. 3 trajectory plot.
- `../../cluster/or_v13_20261225/compare_revisions_30f27f0_to_or_v13.py` verifies AST invariance, protected-source diff, zero unpublished-precursor leakage, machine-computed 11-shift Holm agreement with GPU2 receipt `t43832`, and SHA-256 fingerprints.

## 3. Server-Level Raw-Run Auditing

Recomputing per-run physical call accounting or 15-seed sensitivity directly from archived raw `.jsonl` records requires the server directories (intentionally excluded from this lightweight local repository) and belongs on the compute server via `scheduleurm` (`../../cluster/or_v11_20261201/audit_trace_costs.py`).

## 4. Selected Formal, Symbolic, and Structural Checks

- `S_HetMOO_Proofs.lean`: Lean 4.36.0 machine-checked verification of nine selected scalar and integer algebraic cores over `Rat`/`Nat` (zero `sorry`, standard axioms only); probabilistic, real-analytic, and geometric proofs reside in EC Appendix B.
- `verify_symbolic_proofs.py` -> `SYMBOLIC_PROOF_AUDIT.json`: seven symbolic/special-function checks, 25 random 8×8 ARD UK numerical instances, finite $r_0\in\{2..10\}$ table, and 15 binomial KL checks.
- `SCOPED_SYMBOL_REGISTER.md` (390 scoped semantic-object families) & `NOTATION_AND_EQUATION_CATALOG.md` (37 reading-aid notation groups, exact displayed-block catalog, 54 registered acronyms scanned in reading order with 0 first-use failures).
- `verify_or_v13_manuscript.py`: 14-point automated verification covering forbidden terms, zero unpublished-precursor leakage, zero internal/engineering jargon, zero inline `\paragraph{}` headers, exact bibliography bijection (`73/73` Main, `14/14` EC), Table A.1 & C.1–C.21 integrity, Lean/SymPy checks, protected-source diff, and clean `pdflatex` logs. Passing verifies these defined checks and does not substitute for mathematical or editorial review.

## 5. Pre-Submission Author Items (Stage E)

Author declarations in square brackets inside `Cover_Letter_OR_Draft.md`, the actual code/data availability link at the end of the main manuscript, applicable INFORMS EC formatting confirmation, and any author-clarified editorial disclosure require completion by the authors prior to submission.
