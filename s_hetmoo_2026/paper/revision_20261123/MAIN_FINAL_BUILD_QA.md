# Main manuscript final synchronization

The main manuscript now uses the completed GPU2 summaries, the two fixed main tables, and the four final figures. It reports the sparse/nonlinear gains over pooled variance, the strong R1 and homoscedastic alternatives, the RZDT2 low-budget loss, the coordinate-permutation loss, and the operational feasibility shortfalls. Physical evaluation cost is separate from the optimization budget; tables use SD and relevant figures use SE. Theory and scientific computation were not changed in this synchronization.

Build from this directory:

```powershell
pdflatex -interaction=nonstopmode -halt-on-error ../S_HetMOO_Operations_Research_Manuscript.tex
pdflatex -interaction=nonstopmode -halt-on-error ../S_HetMOO_Operations_Research_Manuscript.tex
```

Final output: `S_HetMOO_Operations_Research_Manuscript.pdf`, 20 pages. The final compiler run succeeded; no undefined references/citations, rerun requests, overfull boxes, or underfull boxes remain. The pre-existing microtype footnote-patch warning remains and does not affect this manuscript's layout.

All 20 pages were rendered and visually inspected, with enlarged inspection of both tables and all four figures. Figure 1 uses a portrait page; Figures 2–4 use landscape pages for legible labels. No clipped content, overlapping legends, or nearly empty float pages remain. Temporary raster previews were removed. The original manuscript PDF is preserved outside this revision directory.
