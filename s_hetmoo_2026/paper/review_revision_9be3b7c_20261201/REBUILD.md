# Reviewed manuscript copy: build and evidence scope

This directory contains the manuscript revision made after reviewing commit `9be3b7c` on 2026-12-01. The committed `paper/or_v11_20261201/` directory is preserved. No optimization logic, simulator, baseline, experimental record, or evaluation standard was changed. This review made zero simulation calls.

## Build the two papers

All LaTeX, bibliography, table and figure inputs needed to compile the two PDFs are in this directory. A local TeX distribution with the packages named in the source preambles is required. Run from this directory:

```powershell
for ($i = 1; $i -le 3; $i++) {
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
}
python generate_sfa_audit.py
```

The alternating passes resolve cross-document references. The notation script writes `NOTATION_AND_EQUATION_CATALOG.md` here, without overwriting the historical project record. Its 37 registered notation groups are a reading aid, not the count of all mathematical objects. The accompanying scoped symbol register records 389 object families, including seven newly explicit tail-calibration objects.

The actual build record is in the review directory `../../../reviews/review_9be3b7c_20261201/BUILD_RECORD.json`. It records the six successful compilation exits and the compiled PDF page/reference checks. The main paper has 35 pages: 27 before references, five reference pages and three pages of tables, hence 30 pages excluding references. The EC has 35 pages. The main paper uses 11-point type, 1.5 spacing and one-inch margins. The EC retains the existing compact supplement layout; the page result alone is not a finding that every journal-format requirement has been checked.

## Reproduce figures and numerical summaries

PDF compilation is self-contained at directory level. Figure/table generation is a repository-level workflow and has additional inputs:

- `../../cluster/or_v11_20261201/` holds compact trace-cost, pilot and sensitivity inputs and historical zero-simulation task receipts.
- `../generate_or_v11_closure_assets.py` also reads existing merged trajectory, synthetic-summary and operational-summary CSV files. Its defaults target the original manuscript directory; do not run it expecting an isolated output in this copy.
- The comparison script uses Git history and older compact result/manuscript assets. A paper-directory-only copy does not contain those dependencies.
- Rechecking physical-call accounting and sensitivity directly from individual runs requires server-side original records. Those raw records are intentionally excluded from the lightweight local package. Such computation belongs on the server through Scheduleurm; do not download the raw directory or restart completed optimization runs.

At review time, some historical local merged-result paths were unreadable. The review used committed compact records, not reconstructed or substituted experimental data. An authorized server-side postprocessing task or a small Git export of tracked summary inputs can restore a particular reproduction step when needed.

## Mathematical and structural checks

`S_HetMOO_Proofs.lean` covers nine selected scalar/integer cores; probability and geometric arguments are given in the EC. `verify_symbolic_proofs.py` contains symbolic, special-function and finite-matrix checks. These unchanged calculations were read during this review and were not rerun. The existing `SYMBOLIC_PROOF_AUDIT.json` is an inherited result, not a new receipt.

`verify_or_v11_manuscript.py` is retained as selected structural and recorded-evidence checks. Its protected-source comparison detects source changes; it does not establish the absence of misconduct. It reads the stored SymPy result and executes Lean when called. It does not itself measure PDF page counts. A successful exit is not a substitute for mathematical review or evidence appraisal.

## Submission information

The cover letter now states the shared problem lineage with the unpublished Tan manuscript and the new method/evidence accurately. Bracketed statements about authors, concurrent submission, competing interests and code/data availability require factual completion by the authors before submission. No letter or paper has been sent externally.
