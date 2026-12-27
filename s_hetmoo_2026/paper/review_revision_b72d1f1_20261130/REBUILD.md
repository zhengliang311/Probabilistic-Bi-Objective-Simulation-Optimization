# Reviewed manuscript build

This is the editable manuscript revision based on `b72d1f1`. The original production manuscript remains in `../or_v10_20261130/`. No optimizer, comparator, simulator, or optimization result is replaced by this directory.

Build the two PDFs in this directory:

```text
python build_revised_manuscript.py
```

The script invokes only pdflatex, alternating the documents to resolve cross-document references. It records exits and reports unresolved references, missing citations, and overfull boxes from the final logs. This is a document build, not a scientific acceptance test.

Inherited Lean and symbolic-proof files retain their original scope. The original verify_or_v10_manuscript.py, generate_sfa_audit.py and historical comparison script encode old wording or paths and are archived inputs, not the validation interface for this reviewed draft. Do not run them to overwrite historical reports. Current independent symbol and citation reviews reside in ../../../reviews/review_b72d1f1_20261130/.

New statistical summaries and Figure 3 use existing server records through Scheduleurm, with no optimizer or simulator execution. Their task identities, actual exits, cost accounting and interpretation appear in the review completion record. Original 20-seed numerical tables remain; new sensitivity tables identify their separate 15-seed population. Raw trajectories remain on the server.

The review report and improvement plan, including factual corrections to historical pilot and task claims, are in ../../../reviews/review_b72d1f1_20261130/. No all-checks-passed claim from the original version is inherited by this copy.
