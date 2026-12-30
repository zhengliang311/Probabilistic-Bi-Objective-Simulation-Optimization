# *Operations Research* Distribution Anchor Profile (`DISTRIBUTION_PROFILE.md`)

**Target Journal**: *Operations Research* (Area of Review: *Simulation*) — `tier_s`  
**Format**: INFORMS-style LaTeX (`11pt`, `1 in` margins, `1.5` line spacing, `natbib` author-year, `xr-hyper` Electronic Companion). Target main body: **30–32 pages excluding references** (strictly within the 32-page *OR* body convention) + self-contained Electronic Companion (EC).

---

## 1. Anchor Set (2 Expert *OR* + 8 Offline Data Across 4 Sub-Categories)

### Expert Anchors (*Operations Research* Simulation Area)
1. **Ankenman, B., Nelson, B. L., & Staum, J. (2010).** *Stochastic Kriging for Simulation Metamodeling.* **Operations Research**, 58(2):371–382 (`10.1287/opre.1090.0754`).
   - *Takeaways*: Crisp equation-free Introduction where contributions emerge naturally from a structural modeling tension; clean separation of physical system model vs. estimator/decision model; short intuitive 2-point illustrative examples immediately after equations explaining every term's operational meaning; transparent numerical diagnostics that report adverse findings directly without defensive rhetoric.
2. **Salemi, P. L., Song, E., Nelson, B. L., & Staum, J. (2019).** *Gaussian Markov Random Fields for Discrete Optimization via Simulation: Framework and Algorithms.* **Operations Research**, 67(1):250–266 (`10.1287/opre.2018.1778`).
   - *Takeaways*: Every major section opens with a concise framing/roadmap paragraph; clean problem → structural analysis → exact algorithm → empirical validation arc; empirical section opens with explicit research questions and compact experimental-design table; transparent captions disclosing truncation, sample counts, and exact scoring definitions.

### Offline Data Anchors (4 Fine-Grained Sub-Categories, Including 2024–2026 Venues)
1. **Sub-Category 1 — Multi-Objective & Discrete Simulation Optimization (*OR*/*IJOC*)**:
   - **Cooper, K., Hunter, S. R., & Nagaraj, K. (2020).** *Biobjective Simulation Optimization on Integer Lattices Using the Epsilon-Constraint Method in a Retrospective Approximation Framework.* **INFORMS J. on Computing**, 32(4):1080–1100 (`10.1287/ijoc.2019.0918`).
   - **Hunter, S. R., & Pasupathy, R. (2013).** *Optimal Sampling Laws for Stochastically Constrained Simulation Optimization on Finite Sets.* **INFORMS J. on Computing**, 25(3):527–542 (`10.1287/ijoc.1120.0519`).
   - **Chang, T. H., & Wild, S. M. (2026).** *Designing a Framework for Solving Multiobjective Simulation Optimization Problems.* **INFORMS J. on Computing**, 38(1):269–294 (`10.1287/ijoc.2023.0250`).
2. **Sub-Category 2 — Value of Information, Knowledge Gradient & Lookahead BO (*OR*/*ICML*)**:
   - **Ryzhov, I. O., Powell, W. B., & Frazier, P. I. (2012).** *The Knowledge Gradient Algorithm for a General Class of Online Learning Problems.* **Operations Research**, 60(1):180–195 (`10.1287/opre.1110.0999`).
   - **Baucells, M., & Zorc, S. (2024).** *Search in the Dark: The Case with Recall and Gaussian Learning.* **Operations Research**, 72(4):1692–1712 (`10.1287/opre.2023.0150`).
   - **Daulton, S., Balandat, M., & Bakshy, E. (2023).** *Hypervolume Knowledge Gradient: A Lookahead Approach for Multi-Objective Bayesian Optimization with Partial Information.* **ICML 2023**, PMLR 202:7167–7204.
3. **Sub-Category 3 — Hypervolume Subset Selection & Geometric DP**:
   - **Kuhn, T., Fonseca, C. M., Paquete, L., Ruzika, S., Duarte, M. M., & Figueira, J. R. (2016).** *Hypervolume Subset Selection in Two Dimensions: Formulations and Algorithms.* **Evolutionary Computation**, 24(3):411–425 (`10.1162/EVCO_a_00157`).
   - **Bringmann, K., Cabello, S., & Emmerich, M. T. M. (2018).** *Maximum Volume Subset Selection for Anchored Boxes.* (`arXiv:1803.00849`; SoCG 2017) & **Guerreiro, A. P., Fonseca, C. M., & Paquete, L. (2021).** *The Hypervolume Indicator: Computational Problems and Algorithms.* **ACM Computing Surveys**, 54(6):118 (`10.1145/3453474`).
4. **Sub-Category 4 — Heteroscedastic Surrogates & Evaluation Methodology (*IJOC*)**:
   - **Jin, X., Shen, Y., & Lee, L. H. (2026).** *Contextual Optimizer through Neighborhood Estimation for Prescriptive Analytics.* **INFORMS J. on Computing** (online 2026) & **Eckman, D. J., Henderson, S. G., & Shashaani, S. (2023b).** *Diagnostic Tools for Evaluating and Comparing Simulation-Optimization Algorithms.* **INFORMS J. on Computing**, 35(2):350–367 (`10.1287/ijoc.2022.1261`).

---

## 2. Canonical Community Backbone & Common-Support Checklist
- **Section Progression**: `1. Introduction` (+ `1.1 Contributions`, equation-free!) → `2. Related Literature` (+ structured taxonomy Table 1) → `3. Decision Model and Risk-Penalized Portfolio Utilities` (+ intuitive 2-point example) → `4. Redundancy Arbitrage, Discontinuous Information Value, and Coupled-Learning Impossibility` → `5. Single-Charge Coverage Utility and Exact All-Deletions Optimization` (First-Discount Uniqueness + 3D Lifting + $O(m^2\log m)$ & $O(m^3)$ DPs) → `6. Empirical Evaluation on Frozen Simulation Archives` (5 crisp subsections: Design & Scope → Microgrid Causal Intervention → Prevalence Across Saved Reports → Fixed-Archive Selection & Scaling → Operational Scope & Limits) → `7. Conclusion`.
- **Common-Support Elements (All Covered Honestly)**:
  - Structured literature positioning table (`Table 1`): Covered.
  - Analytical complexity bounds independent of wall times + empirical scaling plot: Covered.
  - Intuitive geometric/mechanism Figure 1 readable in 10 seconds: Covered.
  - Explicit experimental design / estimand / sampling-unit table (`Table 2`): Covered.
  - Self-contained Electronic Companion with full proofs, Lean 4 formal scope, pseudocode, and complete extended tables: Covered.
  - Missing-data & price-sensitivity disclosures (5,120 synthetic prod reports lacking `recommended_x`, `BoTorch` $\beta$-interval `(.23544, .25424)`, `MG frac=0.75` nondominated bound `7.01e-9`): Covered transparently and neutrally!

---

## 3. Out-of-Distribution (OOD) Forbidden Zone (STRICTLY BANNED!)
1. **ZERO internal repo / workflow / engineering artifacts**: NO `.py`/`.sh`/`.json`/`.npz` filenames in main text, NO version tags (`v2`, `v3`, `v7.2`, `v8`, `R16`, `R17`, `Stage A0`, `A0.3b`, `A11`, `batch_017`), NO git commit SHAs or hash manifests in body prose (only a brief clean Code & Data Availability note / EC reproducibility statement!).
2. **ZERO `\texttt{}` font for method names**: ALL method names (`SHetKG`, `BoTorch-qLogNEHVI`, `SAASBO-cMOO`, `MORBO-c`, `hetGP-cParEGO`, `SK-MOO-MOCBA`) use regular roman body text font!
3. **ZERO bold mid-paragraph run-in subheaders**: Apart from numbered `\section`, `\subsection`, `\subsubsection` headings and theorem environments, NEVER insert `\paragraph{...}` or `\noindent\textbf{...}` inside body prose! Flow linearly with crisp topic sentences.
4. **ZERO stacked equations on one line**: Every displayed equation gets its own dedicated line, preceded and followed by clear mathematical and operational interpretation.
5. **ZERO defensive audit-report phrasing & ZERO lab-diary/variant narratives**: Never narrate intermediate development variants, failed pilots, or defensive meta-disclaimers ("to avoid overclaiming, we strictly do not claim..."). State conclusions first, then mechanism, then exact conditions.
6. **ZERO unpublished Tan precursor items**: Zero citations, comparators (`POSLS-KG`, `VEPM`, `Tan-GPR`), datasets, or results from unpublished drafts.
