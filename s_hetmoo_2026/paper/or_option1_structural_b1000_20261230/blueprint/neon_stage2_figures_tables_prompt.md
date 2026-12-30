# Neon Surgical Harness Prompt — Stage 2 Publication-Grade *Operations Research* Vector Figures & Auto-Generated Tables

You are building the standalone, relative-path reproducible figure and table generation script for our *Operations Research* manuscript (`s_hetmoo_2026/paper/or_option1_structural_20261228/`).
**Do NOT write any manuscript prose sections (`.tex` text body) — Neon owns all prose directly.**
Reply concisely in **English**.

## Strict File Whitelist (ZERO edits outside `s_hetmoo_2026/paper/or_option1_structural_20261228/`!)
You may create/edit ONLY files inside `s_hetmoo_2026/paper/or_option1_structural_20261228/`:
- `scripts/generate_figures_and_tables.py`
- `figures/fig1_geometry_partition.pdf`
- `figures/fig2_discontinuity_and_impossibility.pdf`
- `figures/fig3_mg_causal_intervention.pdf`
- `figures/fig4_dual_utility_audit.pdf`
- `figures/fig5_selector_and_scaling.pdf`
- `tables/tab3_mg_intervention.tex`
- `tables/tab4_dual_utility_prod.tex`
- `tables/tab5_terminal_selectors.tex`
- `tables/ec_tab_selectors_full.tex`
- `tables/ec_tab_prod_full.tex`
- `tables/ec_tab_contrasts.tex`
- `tables/ec_tab_scaling.tex`

**ZERO edits** to any of the 22 protected directories, `s_hetmoo_cov/`, or `s_hetmoo_2026/paper/review_revision_30f27f0_20261201/`.

## Strict Reproducibility & Visual Design Rules (*Operations Research* Quality Bar)
1. **100% Relative Paths & Zero Hand-Typed Result Arrays**:
   - `scripts/generate_figures_and_tables.py` MUST locate data strictly via `Path(__file__).resolve().parents[3] / "s_hetmoo_cov" / "verification"` (relative path, zero hardcoded drive letters/usernames/absolute paths!).
   - Every numerical value plotted in Figures 2–5 and printed in all 7 `.tex` tables MUST be computed directly from the JSON/CSV files in `s_hetmoo_cov/verification/`:
     - `structural_theorems.json`
     - `attribution_mg.json`
     - `full_menu_MG_frac1_sharp_w.json`
     - `full_menu_MG_frac1_neutral_l2.json`
     - `full_menu_MG_frac1_ranks.json`
     - `shetkg_prod.json`, `shetkg_prod.csv`
     - `fh_dev.json`, `fh_dev.csv`
     - `v72_mech.json`, `v72_mech.csv`
     - `terminal_selectors.json`
   - Only Figure 1 (pure analytical/conceptual geometric illustration of the pathwise cell partition and 3D lifting `.6400` vs `.6468`) uses exact analytical formulas (`s_hetmoo_cov.coverage_dp` can even verify them in-script!).
2. **Publication-Grade *Operations Research* Visual Aesthetics**:
   - Use clean serif typography (`rcParams["font.family"] = "serif"`, `mathtext.fontset = "cm"`, base font `9.5–10.5 pt`, tick labels `8.5–9 pt`, panel titles `10–10.5 pt`, clean bold `(a)` / `(b)` panel labels).
   - Muted, high-contrast colorblind-safe academic palette (e.g., deep navy `#1B365D`, muted crimson `#B22222`, teal `#00798C`, warm ochre `#D18A00`, slate `#5C6B73`), thin clean axes (`spines['top']`/`spines['right']` off where appropriate, subtle dashed light-gray gridlines `#E0E0E0`), distinct line styles & markers so every figure remains crystal-clear even in grayscale print!
   - **Zero overlapping text, zero clipped labels, zero legend covering curves**, generous whitespace, `bbox_inches="tight"`, `pad_inches=0.04`, crisp vector PDF (`pdf.fonttype = 42`).
   - **Regular roman text for ALL method names** in figures AND tables (`SHetKG`, `BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `SK-MOO-MOCBA`, `Mean-Pareto`) — **ZERO `\texttt{}` anywhere in generated `.tex` tables!**
   - **Zero internal engineering jargon** (`Stage A0`, `A0.3b`, `v8`, `R16`, `R17`, `s100`, `frac1`, `.py` filenames) in any axis label, legend, or table header! Use clean academic terms (`Microgrid-BESS-24`, `ED-Staff-24`, `Het-RZDT2`, `Legacy L_2`, `Neutral L_2`, `Sharp W`, `Budget fraction`, `Portfolio size`).

## Exact Specification of the 5 Figures
1. **`figures/fig1_geometry_partition.pdf`** (`7.0 × 3.2 in`, 2 panels):
   - **(a) Pathwise Cell Partition under Exclusive-Area vs. Single-Charge Risk**: Draw two overlapping normalized dominated rectangles $R_1 = [0.22, 1]\times[0.52, 1]$ (infeasible) and $R_2 = [0.48, 1]\times[0.24, 1]$ (infeasible) plus a third feasible rectangle $R_3 = [0.68, 1]\times[0.64, 1]$ inside $[0,1]^2$ with reference corner $r^{\mathrm{ref}}=(1,1)$. Clearly shade and label the three disjoint covered regions: feasible area $H_+$ (teal), singly covered failed area $B_1$ (light amber), and multiply covered failed area $B_{\ge 2}$ (crimson hatching, annotated *"Reimbursed $+\lambda B_{\ge 2}$ under $U_{\mathrm{excl}}$; charged $-\lambda B_{\ge 2}$ under $U_{\mathrm{cov}}$"*).
   - **(b) Exact 3D Lifted Coverage vs. 2D Objective-Space Strict Antichain**: Clean isometric 3D / projected illustration of the exact counterexample `site 1 = (0.1, 0.1), p_1 = 0.76 (q_1 = 0.04)` and `site 2 = (0.2, 0.2), p_2 = 1.00 (q_2 = 1.00)`: show the two anchored 3D boxes $[x_i,1]\times[y_i,1]\times[1-q_i,1]$ with total 3D union volume `0.6468` (unrestricted) versus the best 2D strict antichain `{site 2}` attaining `0.6400` (and risky dominating `{site 1}` attaining only `0.0324`), visually explaining Theorem 1's 3D lifting identity $W(S) = \mathrm{HV}_3(\{(x_i,y_i,1-q_i)\})$ and why the 2D strict-antichain constraint is substantive!
2. **`figures/fig2_discontinuity_and_impossibility.pdf`** (`7.0 × 3.1 in`, 2 panels):
   - **(a) Eligibility-Threshold Discontinuity vs. Lipschitz Continuity**: Plot the exact curve of Legacy $L_2^*(p_1, 0.9)$ vs. Sharp $W^*(p_1, 0.9)$ over $p_1 \in [0.70, 0.85]$ on the exact Proposition 1 / Corollary 1 fixture ($f = [(0.1, 0.5), (0.5, 0.1)]$, $p_2 = 0.90$, $I = 0.25$, reading anchor values from `structural_theorems.json` and computing the exact piecewise-linear curve with open/closed circle at $p_1 = 0.75$ showing jump $J = +0.075$ and weak-signal limit $-J/2 = -0.0375$, while Sharp $W^*$ is continuous and piecewise-linear with kink slope $0.8$).
   - **(b) Coupled-Learning Ranking Regret Impossibility (Proposition 2 & Corollary 2)**: Log-scale $x$-axis ($r \in [10^{-6}, 10^{-2}]$ inverted or left-to-right decreasing $r$, clearly labeled!) showing relative coupled-posterior regret (%) from `structural_theorems.json`: both `Fixed correlation (r_{ij}=1)` (`11.58% -> 60.20% -> 87.40% -> 96.01% -> 98.74%`) and `Vanishing correlation (r_{ij}=r, paid loading r^2)` (`0.00% -> 60.31% -> 87.40%` at $r=10^{-4}$), approaching the `100%` dashed asymptote!
3. **`figures/fig3_mg_causal_intervention.pdf`** (`7.2 × 3.2 in`, 2 panels):
   - **(a) Microgrid-BESS-24 Paired Action Contrast ($\Delta = g_{226,1} - g_{1755,2}$, units $10^{-6}$)**: Horizontal forest/bar plot from `attribution_mg.json` (1,024 draws, 16 scrambles) showing all 5 interventions in clean causal order:
     1. Legacy $L_2$: `+378.28`
     2. Legacy $L_2$, pair `(226, 211)` forbidden (unchanged utility!): `-21.84` (95% one-sided UCB `-20.90`)
     3. Locked legacy reports, neutral repricing: `-59.84`
     4. Reoptimized neutral $L_2$: `-64.59`
     5. Reoptimized sharp $W$: `-64.65`
     with crisp vertical zero line, 95% intervals, and clean annotations (`117.1% removed`, `UCB < 0`).
   - **(b) Full-Menu Rank Restoration Across All 5,337 Candidate Actions (Sharp $W$)**: From `full_menu_MG_frac1_ranks.json`, plot the top 20 ranked actions plus tracked `site 226` (`b=2` `#61`, `b=1` `#97`) showing coupled gain (units $10^{-4}$) vs. rank (with clear break or log-rank x-axis from 1 to 161), highlighting `#1: act 5266 (site 1755, b=2, original choice)`, `#14: act 5265 (site 1755, b=1, single-site choice)`, and `#97: act 678 (site 226, b=1, legacy #1)` with crisp callouts!
4. **`figures/fig4_dual_utility_audit.pdf`** (`7.2 × 3.4 in`, 2 panels):
   - **(a) Legacy $U_{\mathrm{excl}}$ vs. Coverage $U_{\mathrm{cov}}$ on ED-Staff-24 ($n=20$ Production Runs)**: Grouped paired lollipop/arrow plot from `shetkg_prod.csv` for all 6 planned methods (`SHetKG`, `SAASBO-cMOO`, `BoTorch-qLogNEHVI`, `hetGP-cParEGO`, `SK-MOO-MOCBA`, `MORBO-c`) across $N \in \{300, 500, 800\}$ (or clean 3-budget strip/subplot layout showing the exact downward shift $-\lambda B_{\ge 2}$ from open circle $U_{\mathrm{excl}}$ to filled circle $U_{\mathrm{cov}}$, with vertical/horizontal zero line highlighting `BoTorch-qLogNEHVI` crossing zero at all 3 budgets and `SAASBO-cMOO` dropping `+0.141 -> +0.001` at $N=300$).
   - **(b) Empirical Prevalence of Shared Failures ($\Pr(B_{\ge 2} > 10^{-12})$)**: Clean grouped bar chart across the 6 planned methods for `ED-Staff-24` (`141/360 = 39.2%`) and `Microgrid-BESS-24` (`148/360 = 41.1%`), pooled over $N \in \{300, 500, 800\}$ (`n=60` runs per method-problem, overall `289/720 = 40.1%` dashed reference line), visibly including `SHetKG` itself (`36.7%` ED, `20.0%` MG).
5. **`figures/fig5_selector_and_scaling.pdf`** (`7.2 × 3.1 in`, 2 panels):
   - **(a) Fixed-Archive Terminal Selection on Microgrid-BESS-24 (`B=800`)**: From `terminal_selectors.json`, plot sharp coverage $W$ across budget fractions $\{0.25, 0.50, 0.75, 0.95\}$ (note: omit or inset `0.00` since `0.033` is 6x taller and compresses the `0.25–0.95` scale — OR use a broken y-axis / log y-axis / show `0.25–0.95` with `0.00` value `0.0330` noted cleanly in caption!) comparing `Mean-Pareto`, `Legacy L_2`, and `Sharp W`, annotating portfolio sizes (`|S|`) and showing both the `frac=0.25` reversal (`L_2 < Mean-Pareto < W`) and `frac=0.75` (`3.74x`, noting `W* - W_ND <= 7.01e-9`).
   - **(b) Exact All-Deletions Solver Scaling**: Log-log plot from `structural_theorems.json` across $m \in \{25, 50, 100, 200, 400, 600\}$ showing single-threaded median wall time (ms, `repeats=1`) for `L_2 Cubic`, `L_2 Fast O(m^2 log m)`, and `Sharp W Inside-Outside O(m^3)` on both dense antichain (`chain`) and random `cloud` geometries, with clean reference slope guides ($O(m^2\log m)$ and $O(m^3)$).

## Exact Specification of Auto-Generated LaTeX Tables (`tables/*.tex`, `booktabs`, NO `\texttt{}`!)
Generate ONLY the tabular environments (clean `\begin{tabular}...\end{tabular}` fragments or full `\begin{table}...\end{table}` — wait: generate clean `\begin{tabular}...\end{tabular}` body files so Neon wraps them in `\begin{table}[tbp]` with exact captions, labels, and footnotes inside the `.tex` manuscript!):
1. **`tables/tab3_mg_intervention.tex`**: 5-row Microgrid-BESS-24 (`frac=0.25`, 1,024 draws, 16 scrambles) causal intervention table (`Legacy L_2`, `Legacy L_2 (pair 226 & 211 forbidden)`, `Locked reports neutral repricing`, `Reoptimized neutral L_2`, `Reoptimized sharp W`): columns `Intervention`, `$g(226,1)$`, `$g(1755,2)$`, `$\Delta$ ($\times 10^{-6}$)`, `95\% One-Sided Bound`, `Removed (\%) [Fieller LCB]`.
2. **`tables/tab4_dual_utility_prod.tex`**: Compact main-text 12-row or 18-row production dual-utility table (all 6 planned methods × $N \in \{300, 500, 800\}$ on `ED-Staff-24` AND `Microgrid-BESS-24` — actually split cleanly or put `ED-Staff-24` all 18 rows + `Microgrid-BESS-24` $N=800$ 6 rows? Better: make `tab4_dual_utility_prod.tex` show all 6 planned methods at $N \in \{300, 500, 800\}$ on `ED-Staff-24` (18 rows, compact!) plus a Panel B with all 6 planned methods at $N=800$ on `Microgrid-BESS-24` (6 rows) = 24 crisp rows total, AND put ALL 72 production rows including ablations in `tables/ec_tab_prod_full.tex`!). Columns: `Method`, `$N$`, `CVR`, `$U_{\mathrm{excl}}$`, `$U_{\mathrm{cov}}$`, `$\lambda B_{\ge 2}$ (Max)`, `Rate ($B_{\ge 2}>10^{-12}$)`.
3. **`tables/tab5_terminal_selectors.tex`**: Main-text identical-archive terminal selector summary across `Microgrid-BESS-24`, `ED-Staff-24`, and `Het-RZDT2` at $f \in \{0.25, 0.75, 0.95\}$ (9 rows, compact!) showing `m` (`n_eligible`), `Mean-Pareto` (`|S|`, `W`), `Legacy L_2` (`|S|`, `W`, `dom_safer`), `Sharp W` (`|S|`, `W`, `dom_safer`, `ms`). Put all 15 rows in `tables/ec_tab_selectors_full.tex`.
4. **`tables/ec_tab_contrasts.tex`**: All 30 planned production `SHetKG` vs. comparator paired contrasts (`ED` & `MG` × 3 budgets × 5 comparators) showing `U_excl diff (Holm p)`, `U_cov diff (Holm p)`, and `Mean Flip` (`Yes/No`).
5. **`tables/ec_tab_scaling.tex`**: Full 12-row scaling table (`m in {25,50,100,200,400,600}` × `{chain, cloud}`) from `structural_theorems.json`.

## Verification Before Finishing
1. Run `python -B -W error s_hetmoo_2026/paper/or_option1_structural_20261228/scripts/generate_figures_and_tables.py` and verify exit code `0`, all 5 PDFs non-empty (`> 10 KB`), and all 7 `.tex` tables non-empty.
2. Render all 5 PDFs to 150 DPI PNGs in a temporary verification folder inside `scratch/` (OR render via `pdftoppm` into `s_hetmoo_2026/paper/or_option1_structural_20261228/figures/_preview/` and clean up later — wait: keep `_preview/` out of git!) so we can inspect them visually via an isolated visual subagent!
3. Confirm `git status` shows ZERO modifications outside `s_hetmoo_2026/paper/or_option1_structural_20261228/` and ZERO hardcoded paths/arrays in `generate_figures_and_tables.py`.
