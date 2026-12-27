# Reviewed manuscript: reconstruction scope

This independent copy starts from `30f27f0`. The original manuscript directory and all simulation records are retained. No solver, baseline, benchmark, or simulator is changed. The comparator set remains five published-method adaptations; no excluded comparator or unpublished manuscript is introduced into the main text, supplement, bibliography, or figures.

## Compile the documents

This directory contains all LaTeX, bibliography, table and figure dependencies. Run three alternating passes to resolve cross-document references:

```powershell
for ($i = 1; $i -le 3; $i++) {
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Operations_Research_Manuscript.tex
    pdflatex -interaction=nonstopmode -halt-on-error S_HetMOO_Electronic_Companion.tex
}
python generate_sfa_audit.py
```

The main manuscript has 71 bibliography entries and the supplement has 14. The added source is Zitzler, Deb, and Thiele (2000). The symbol register contains 390 scoped semantic-object families; the generated catalog separately reports 83 display blocks and 54 registered acronyms. These counts do not assert a bijection between every typographic glyph and a single global meaning.

## Reconstruct stored-result graphics and tables

`../generate_review_30f27f0_assets.py` corrects the reachable `PROB_DISPLAY` name error and defaults to this reviewed directory. It reads the same compact result and audit inputs; it does not simulate. Run formal reconstruction on the server through Scheduleurm. Default summaries go to `../../../reviews/review_30f27f0_20261201/reconstructed/`, not to the original archive.

The family-change audit is specified in `../../../reviews/review_30f27f0_20261201/audit_holm_family.py`. Its machine output replaces the old hand-written significance-change list. The complete comparison and scheduler execution record are in that review directory. Regenerating tables does not recreate editorial changes in the surrounding prose.

Raw-run recomputation is a separate server-level operation requiring archived JSONL records, intentionally excluded from this lightweight directory. No raw-run reconstruction or new optimization was performed in this review.

## Verification and submission facts

The existing Lean file and symbolic audit are unchanged. Their selected scope is described in the prior archive; no new full-algorithm theorem is inferred from them. This review checks changed definitions, statistical-family records, citations and actual PDF builds. The original general verifier remains available with updated bibliography counts; its protected-result checks require repository inputs. A directory-only PDF build does not imply raw-data availability.

Author declarations, an actual code/data access location and applicable supplement formatting must be completed before upload. Historical source relationships are addressed in the separate author-facing review archive. No submission or external upload has been performed.
