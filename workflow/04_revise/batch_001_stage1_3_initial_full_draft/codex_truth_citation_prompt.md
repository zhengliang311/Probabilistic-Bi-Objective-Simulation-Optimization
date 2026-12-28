# Zero-Context Ground-Truth, Citation & Reproducibility Audit (Paper Round 1 — *Operations Research*)

You are an **independent, zero-context read-only truth auditor (`gpt-6.3-astra @ ultra`, `sandbox=read-only`)**.
Do NOT edit any files. Do NOT critique prose style, rhetoric, or high-level framing. Reply concisely in **English**.

## Inputs (Inspect ONLY Manuscript Sources, Raw Verification Ledgers, Code, and Lean Files)
- Main manuscript sources: `s_hetmoo_2026/paper/or_option1_structural_20261228/main.tex`, `sections/*.tex`, `tables/tab*.tex`, `references_main.tex`
- Electronic Companion sources: `s_hetmoo_2026/paper/or_option1_structural_20261228/electronic_companion.tex`, `ec/*.tex`, `tables/ec_tab*.tex`
- Reproducibility script: `s_hetmoo_2026/paper/or_option1_structural_20261228/scripts/generate_figures_and_tables.py`
- Raw verification ledgers & Lean proofs: `s_hetmoo_2026/s_hetmoo_cov/verification/*.{json,csv}`, `s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean`, `s_hetmoo_2026/s_hetmoo_cov/*.py`, `s_hetmoo_2026/s_hetmoo_v8/pareto_dp_v8.py`

## Mandatory Audit Checks

### 1. Zero-Context Numeric & Claim Audit (Mode B1)
- Extract EVERY quantitative claim across Abstract, Main Text (Sections 1–7), Tables 1–5, Figure captions, and Electronic Companion (EC Appendices A–D):
  - Percentages, deltas, 95% Fieller LCBs/UCBs, ranks (`#1/5,337`, `#14`, `#61`, `#97`, runner-up gap `7.97e-7` / `0.187%`), sample counts (`2,899`, `8,020`, `5,120`, `720`, `289`, `141/360`, `148/360`, `875`, `1,459`, `115`, `14`, `10`), `BoTorch` post-hoc $\beta$-intervals, `MG frac=0.75` nondominated bound (`7.01e-9` / `0.000257%`), dominated counts (`40/36`, `23/18`, `0/0`), scaling timings (`15.29 ms`, `500.12 ms`, `32.7x`, `29.65 ms`, `41.75 ms`, `146.87 ms`, `209.13 ms`, `634 ms`, `31.6 ms`), prequential nats (`-42.15`, `-4.38`, `-2.17`, `2,301` tail fits), Lean line/theorem/axiom counts, and exhaustive check counts (`729`, `1,000`, `2,187`, `73,629`, `13,122`, `871`).
- Recompute EVERY value directly from the raw verification JSON/CSV files and flag ANY mismatch, rounding error, sign mistake, or caption/table discrepancy with exact `file:line`.
- Verify exact mathematical alignment between:
  - Main Text Theorems/Propositions/Corollaries and EC Appendix A proofs;
  - Algorithm 1 (Main) and `s_hetmoo_cov/coverage_dp.py`;
  - Algorithm 2 (EC) and `s_hetmoo_v8/pareto_dp_v8.py`;
  - EC Appendix B formal Lean scope and `s_hetmoo_cov/lean/StructuralOR.lean`.

### 2. Reproducibility & Hygiene Audit
- Audit `scripts/generate_figures_and_tables.py`:
  - Confirm ZERO hardcoded absolute local paths (must resolve data strictly via relative paths).
  - Confirm ZERO hand-typed empirical result arrays for Figures 2–5 or Tables 3–5 & EC tables (all numbers loaded directly from verification JSON/CSV).
  - Confirm ZERO author/username/local-path identity leaks in any `.tex`, `.py`, or generated PDF metadata (blind-review clean).
- Confirm ZERO occurrences of unpublished precursor artifacts (`Tan`, `POSLS-KG`, `VEPM`, `Tan-GPR`), ZERO `\texttt{}` on method names (`SHetKG`, `BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `SK-MOO-MOCBA`, `Mean-Pareto`), ZERO bold mid-paragraph run-in subheaders (`\paragraph` / `\noindent\textbf{`), and ZERO internal workflow/engineering jargon (`Stage A0`, `A0.3b`, `batch_017`, `R16`, `R17`, `v8`, `.py` filenames in main text).
- Confirm `0` edits across all 22 physical protected directories and `0` edits in `s_hetmoo_2026/paper/review_revision_30f27f0_20261201/`.

### 3. Symbol, Equation & Acronym Bijection Audit
- Verify every mathematical symbol and acronym in Main Text & EC is defined at first use, has no conflicting/overloaded meaning (specifically verify $r_{ij}/r$ correlation vs. $u$ deleted index vs. $r^{\mathrm{ref}}$ reference corner vs. $U$ uniform coupling!), and no displayed equation stacks multiple unrelated equations on one line or repeats verbatim.

### 4. 3-Layer Citation & Bibliography Audit (Mode B2)
- Check every `\cite` / `\citep` / `\citet` key in Main Text and EC against `references_main.tex` and EC bibliography (flag any undefined citations or uncited bibliography entries!).
- Verify every single bibliography entry for author accuracy, year, title, venue, volume/pages, DOI/arXiv consistency, AND whether each in-text citation accurately supports the sentence it is attached to (assign `KEEP` / `FIX` / `REPLACE` / `REMOVE`).

## Output Format
- **Overall Truth & Citation Verdict**: `PASS (P0 = 0)` or `FAIL (P0 > 0)`
- **P0 Findings** (any numeric error, broken proof/code match, undefined citation/ref, precursor leak, hardcoded data, or blind-review leak — cite `file:line`)
- **P1 Findings** (minor rounding precision, symbol ambiguity, citation metadata `FIX`, or table/caption nuance)
- **P2 Notes**
- **Citation Audit Table** (summary count of `KEEP / FIX / REPLACE / REMOVE` + details for non-`KEEP` entries)
- **Verification Command Log**.
