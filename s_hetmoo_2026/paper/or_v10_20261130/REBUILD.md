# OR-v10 Manuscript & Electronic Companion Rebuild Instructions

This directory holds the complete finalized *Operations Research* Main Manuscript, Electronic Companion (EC), LaTeX tables and figures, bibliography files, 9-theorem Lean 4 core proof suite, SymPy symbolic/ARD-matrix audit, and 12-point semantic verifier.

## Build PDFs

Run in this directory (3 passes of Main first so `xr-hyper` resolves `Main Eq.` references in EC):

```text
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
```

## Verification Suite

```text
lean S_HetMOO_Proofs.lean
python verify_symbolic_proofs.py
python verify_or_v10_manuscript.py --results-root ../../results_or_v10_20261130/merged
python generate_sfa_audit.py
```

All 2,680 fresh OR-v10 optimization runs executed on the remote HPC cluster via `scheduleurm` and were merged on `gpu2` with the 4,320 untouched external baseline runs from `shetmoo_or_v6_20261126/merged` plus 160 deterministic exact-alias ablation records (`7,160` total canonical records). Only lightweight summary CSVs/JSONs, tables, and figures were pulled locally.
