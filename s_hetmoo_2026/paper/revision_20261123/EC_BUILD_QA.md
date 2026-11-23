# Electronic companion build and visual verification

The final electronic companion contains 30 pages and 17 numbered tables. It incorporates all seven analyzed `ec_*.tex` fragments directly, including all problem--method--budget comparisons, paired tests, engineering risk, threshold sensitivity, component comparisons, allocation, and costs. The previously corrected theory and historical reconstruction are retained.

The document was compiled twice with `pdflatex -interaction=nonstopmode -halt-on-error ../S_HetMOO_Electronic_Companion.tex`, from `paper/revision_20261123`; both builds exited zero. The final log has no overfull boxes, unresolved references, missing files, or rerun requests. The existing microtype footnote-patch warning and narrow justified-cell underfull warnings do not affect the rendered content.

All 30 pages were rendered with Poppler and visually inspected. The wide synthetic, engineering, and cost tables use landscape pages; continuation pages repeat column headings. Table content, footnotes, formulas, and page numbers remain inside the page boundary. The smaller IGD denominator is visible in the P2/MORBO-inspired row. No clipped rows, overlapping columns, or lost cross-page headings were observed. Intermediate page images are kept only in the local temporary directory, outside the project archive.

The text distinguishes analytical synthetic evaluation from empirical engineering feasibility, strict 5% results from 6.5% sensitivity, whole-policy contrasts from isolated allocation effects, and fixed optimization budgets from unequal total OOS costs. Adverse R1, SAAS, permuted-profile, constant-variance, ED, and microgrid results remain explicit. Table data and statistical calculations were produced on GPU2; local work was document composition, compilation, and rendering.

Output: `S_HetMOO_Electronic_Companion.pdf` in this directory. Four separately generated figures were reviewed with the main-manuscript author; their scheduler execution and layout changes are recorded in `reviews/review_18e9e2e_20261123/revision_execution/figure_layout_receipt.json` from the project root.
