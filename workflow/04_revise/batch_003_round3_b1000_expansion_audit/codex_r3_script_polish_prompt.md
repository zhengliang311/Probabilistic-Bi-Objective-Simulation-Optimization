You are updating ONLY the two Python scripts inside `s_hetmoo_2026/paper/or_option1_structural_b1000_20261230/scripts/`:
1. `scripts/generate_figures_and_tables.py`
2. `scripts/verify_first_discount_rational.py`

HARD CONSTRAINTS:
- Do NOT edit ANY `.tex` prose files in `main.tex`, `sections/`, `ec/`, `electronic_companion.tex`, or `references_main.tex` (Neon owns all prose edits). You WILL regenerate the 5 PDFs in `figures/` and the 9 table fragments in `tables/` by running `generate_figures_and_tables.py`.
- Do NOT modify ANY file outside `s_hetmoo_2026/paper/or_option1_structural_b1000_20261230/{scripts,figures,tables}/` (ZERO bytes diff in all protected directories, `s_hetmoo_cov/` core files, `verification/`, and archived `or_option1_structural_20261228/`).
- Preserve 100% relative-path data loading from `DATA = Path(__file__).resolve().parents[3] / "s_hetmoo_cov" / "verification_b1000"` — REMOVE `DIAG` (`workflow/03_diagnosis/...`) completely from BOTH scripts because `A0_4_p0zero_profile_{ED,MG,RZ}_B800.jsonl` and `A0_3b_merged_MG_B800.json` have now been placed directly inside `verification_b1000/`. No internal `workflow/` or `batch_016` paths may appear anywhere in either script!

Apply ALL of the following surgical figure/table/verifier upgrades cleanly:

### A. `scripts/generate_figures_and_tables.py`
1. **Remove `DIAG` path**: Read `A0_4_p0zero_profile_{MG,RZ,ED}_B800.jsonl` from `DATA` (`verification_b1000/`).
2. **Global notation update (`N(S)` -> `W_2(S)`)**:
   - In `checkpoint()` intervention labels: replace `r"Reoptimized neutral $L_2$"` -> `r"Reoptimized neutral $W_2$"` and `"Reoptimized\nneutral $L_2$"` -> `"Reoptimized\nneutral $W_2$"`.
   - Keep `Locked neutral repricing` unchanged.
3. **Uniform thousands separators (`1,000` in figures, `1{,}000` in LaTeX tables)**:
   - Helper `fmt_budget(n)`: returns `"1{,}000"` if `n == 1000` else `str(n)` for LaTeX tables (`tab3_mg_intervention`, `tab4_dual_utility_prod`, `tab5_terminal_selectors`, `ec_tab_prequential`, `ec_tab_selectors_full`, `ec_tab_contrasts`, `ec_tab_prod_ed`, `ec_tab_prod_mg`).
   - In Matplotlib figures (`fig3`, `fig4`, `fig5`): format budgets with `{n:,}` so `N = 1,000` (with comma) renders consistently everywhere (`fig3` panel c title, `fig4` "Top to bottom $N=300, 500, 800, 1{,}000$" and footers, `fig5` panel a2 title and ratio footer). Note: in Matplotlib mathtext, `$N=1{,}000$` avoids thin space after comma; test and verify it renders cleanly as `N=1,000`!
4. **Figure 1 (`fig1_geometry_partition.pdf`) micro-polish**:
   - Give the `$z$` axis label in Panel (b) a small translucent white halo (`bbox=dict(fc="white", alpha=.85, ec="none", pad=.4)`) so it has crisp contrast against the teal box face.
5. **Figure 3 (`fig3_mg_causal_intervention.pdf`) micro-polish**:
   - Format `N = 1,000` cleanly in Panel (c).
   - Darken the bottom annotation in Panel (a) and Panel (c) from `SLATE` to `INK` (or `#2C3E50`) so it is effortlessly legible at print scale.
   - In `rank_curve()` (Panels (b) and (d)): use crisp x-axis label `"Full-menu estimated rank (log scale)"` and place `"Top 20 and tracked actions"` cleanly as a tiny top-right in-axes note (`ax.text(0.98, 0.96, ..., transform=ax.transAxes, ha="right", va="top", fontsize=8.0, color=SLATE)`) instead of colliding on the same baseline as the x-axis title!
   - Also in Panel (d), label the teal diamond cleanly as `r"$W$ #1 (est.), $L_2$ #6,926"` or `r"Est. $W$ #1 ($L_2$ #6,926)"` so it reflects estimated ranks accurately (consistent with P0-A!).
6. **Figure 4 (`fig4_dual_utility_audit.pdf`) micro-polish**:
   - Format `1,000` with comma everywhere in Panel (a) top-to-bottom label and Panel (a)/(b) footers.
7. **Figure 5 (`fig5_selector_and_scaling.pdf`) micro-polish**:
   - Format `(N = 1,000)` cleanly in Panel (a2) and ratio summary footer.
   - Keep the outer navy square around Mean-Pareto at `N = 800, f = 0.25` (it cleanly distinguishes Mean-Pareto above Legacy L2 where all three nearly coincide — we will explicitly describe it in Fig. 5's caption!).
8. **Table 3 (`tables/tab3_mg_intervention.tex`) polish**:
   - Use `1{,}000` in Panel B and Panel C headings.
   - Ensure every cell in the rightmost column is filled cleanly (Panel C Row 2 `Locked neutral repricing` already gets `---`, double-check all 13 rows!).
   - Verify Panel A Row 3 (`Locked neutral repricing`) columns are exact: `$248.72$ & $308.56$ & $-59.84$`.
   - Use `Reoptimized neutral $W_2$` in Panels A, B, C.
9. **EC Table D.2 (`tables/ec_tab_selectors_full.tex`) — Print Legibility Upgrade (18 -> 16 cols for landscape!)**:
   - Drop the two constant-zero columns `dominated_eligible` and `dominated_safer` from the `Mean-Pareto` group ONLY when `full=True` (since Mean-Pareto selects `0` dominated designs on all 30 snapshots; we state that in EC Table D.2's top caption!).
   - That reduces `ec_tab_selectors_full.tex` from 18 columns to **16 columns**: `$N$, $f$, $m$` + Mean-Pareto (`|S|, W, ms`: 3 cols) + Legacy $L_2$ (`|S|, W, dom_e, dom_s, ms`: 5 cols) + Sharp $W$ (`|S|, W, dom_e, dom_s, ms`: 5 cols).
   - Adjust `group_breaks = (3, 6, 11)` and generous column gap `.55em` with `group_gap = "1.15em"` so it fills a landscape page cleanly at `\scriptsize` with ZERO cramming!
10. **EC Tables D.5 & D.6 (`tables/ec_tab_prod_ed.tex` and `tables/ec_tab_prod_mg.tex`) — Clean Two-Page `longtable` Upgrade**:
    - Instead of wrapping `ec_tab_prod_ed` and `ec_tab_prod_mg` in `\begin{tabular}` (which forces 47 rows onto 1 cramped page), emit clean **`longtable`** fragments for `ec_tab_prod_ed.tex` and `ec_tab_prod_mg.tex`!
    - Specifically, write a helper `longtable_production(cells, problem, caption_text, label_text)` that outputs a complete `\begin{longtable}{@{}l@{\hspace{.85em}}r@{\hspace{.85em}}r@{\hspace{.85em}}r@{\hspace{.85em}}r@{\hspace{.85em}}r@{\hspace{.85em}}r@{}}` with:
      - Top `\caption{...}\label{...} \\`
      - `\toprule` + header row + `\midrule \endfirsthead`
      - `\multicolumn{7}{@{}l}{\small\itshape Continued from previous page} \\ \toprule` + header row + `\midrule \endhead`
      - `\midrule \multicolumn{7}{r@{}}{\small\itshape Continued on next page} \\ \endfoot`
      - `\bottomrule \endlastfoot`
      - Insert a clean `\pagebreak[3]` or natural page flow between `N = 500` and `N = 800` so the 47 rows split naturally and gracefully across 2 pages (`N = 300, 500` on page 1; `N = 800, 1,000` on page 2) at comfortable `\footnotesize` font size with ZERO crowding between `\lambda B_{\ge 2} (max)` and `Rate`!
      - Use exact captions:
        - `tab:prod_ed`: `Complete $47$-cell ED-Staff-24 operational production dual-utility audit ($n = 20$ paired seeds, $N \in \{300, 500, 800, 1{,}000\}$, $\beta = 0.25$) across all six planned methods and internal ablations.`
        - `tab:prod_mg`: `Complete $47$-cell Microgrid-BESS-24 operational production dual-utility audit ($n = 20$ paired seeds, $N \in \{300, 500, 800, 1{,}000\}$, $\beta = 0.25$) across all six planned methods and internal ablations. At $N \in \{300, 500\}$, \textnormal{SHetKG} and \textnormal{SHetKG-NoBasis} coincide because spectral basis activation occurs only beyond $N = 500$ on this simulator.`
    - Keep `tab4_dual_utility_prod.tex` (main text, 36 rows) as a single-page `\begin{tabular}` fragment (with `1{,}000` formatting!).

### B. `scripts/verify_first_discount_rational.py`
1. Remove `DIAG` completely; load `A0_3b_merged_MG_B800.json` and `A0_4_p0zero_profile_*_B800.jsonl` from `VERIF` (`verification_b1000/`).
2. Add crisp assertions verifying every new precision number we cite in the Round-3 polish:
   - Standalone `act 1308` legacy gain at `N = 1,000` (`16 x 1,024` draws): mean `-46.51e-6`, two-sided 95% CI `[-46.62, -46.39]e-6`, one-sided 95% UCB `-46.41e-6`;
   - Exact held-out train-selected actions and numerators/denominators at `N = 1,000`: `L2` (`7261` vs `976`, `59.69 / 62.13 = 96.08%`), `W2` (`1308` vs `904`, `73.34 / 96.26 = 76.19%`), `W` (`1308` vs `904`, `74.20 / 97.88 = 75.80%`);
   - ED BoTorch opposite-sign $\beta$ interval disjointness: `beta_lo(N=300) > beta_hi(N=1000)` (`0.235437 > 0.221645`), certifying no single fixed $\beta$ induces opposite signs across all four budgets;
   - Extreme-coding missing-run sensitivity bounds on `3,705` total attempts: `[1107/3705, 1112/3705]` (`29.88%` to `30.01%`) and `[388/1330, 393/1330]` (`29.17%` to `29.55%`) in development;
   - `Het-RZDT2` `N = 1,000, f = 0.75` nondominated-witness upper bound: `0 <= W* - W_ND <= 0.312103057 - 0.311692834 = 0.000410223`, which is `<= 9.855%` of total improvement `0.004162650` over Mean-Pareto (so at least `90.145%` is attainable without dominated designs).

After editing both scripts, run BOTH:
- `python scripts/generate_figures_and_tables.py`
- `python scripts/verify_first_discount_rational.py`
from inside `s_hetmoo_2026/paper/or_option1_structural_b1000_20261230/`, confirm BOTH exit `0` with zero warnings/errors, and report a concise summary of all generated outputs.
