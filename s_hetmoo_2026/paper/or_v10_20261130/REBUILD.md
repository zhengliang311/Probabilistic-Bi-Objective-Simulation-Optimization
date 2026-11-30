# OR-v10 Manuscript & Electronic Companion Rebuild Instructions

This directory holds the complete finalized *Operations Research* Main Manuscript, Electronic Companion (EC), LaTeX tables and figures, bibliography files, 9-theorem Lean 4 core proof suite, SymPy symbolic/ARD-matrix audit, 12-point semantic verifier, symbol/formula/acronym scanner, and longitudinal revision comparator.

## Build PDFs

Run in this directory (alternating Main and EC so bidirectional `xr-hyper` cross-references resolve cleanly in both documents):

```text
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
```

## Verification Suite

```text
lean S_HetMOO_Proofs.lean
python verify_symbolic_proofs.py
python verify_or_v10_manuscript.py --results-root ../../results_or_v10_20261130/merged
python generate_sfa_audit.py
python compare_revisions_8b40d06_to_or_v10.py
```

All 2,680 fresh OR-v10 optimization runs (`335` LPT shards) executed on the remote HPC cluster (`node001..node007`) via `scheduleurm` and were merged on HPC `node004` (`t43684`) with the 4,320 untouched external baseline runs synced read-only from `shetmoo_or_v6_20261126/merged` plus 160 deterministic exact-alias ablation records (`7,160` total canonical records, `unresolved = 0`). Only lightweight summary CSVs/JSONs, tables, and figures were pulled locally.
