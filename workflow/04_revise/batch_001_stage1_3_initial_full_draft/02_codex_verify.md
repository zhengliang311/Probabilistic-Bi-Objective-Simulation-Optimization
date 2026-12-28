# Overall Truth & Citation Verdict

**FAIL (P0 > 0)**

The principal empirical reversal, prevalence estimates, selector comparisons, and dynamic-programming results are supported by the available ledgers. The manuscript nevertheless contains mathematical inconsistencies, incorrect verification statistics, and empirical claims that cannot be reproduced from the designated evidence.

All file references below are relative to the specified manuscript, code, or verification directories.

## P0 Findings

| ID | Location | Finding |
|---|---|---|
| P0-1 | `sections/sec3_formulation.tex:19–24`, `sections/sec4_pathology.tex:15–33`, `ec/ec_a_proofs.tex:13–22` | **Proposition 1 has inconsistent integration domains.** The manuscript restricts failed areas to the unit box while defining hypervolume over unclipped rectangles. For two failed designs \((-0.2,0.5),(-0.1,0.4)\), \(\beta=.25\), direct computation gives \(U_{\rm excl}=-.48\), whereas the printed RHS gives \(-.63\). Negative coordinates are explicitly supported by `coverage_dp.py:3,72–84` and tested at `test_s_hetmoo_cov.py:48`. Define failed areas over the full covered union. |
| P0-2 | `ec/ec_b_lean_and_checks.tex:27`, `structural_theorems.json:4` | Reported maximum error \(1.11\times10^{-16}\) is incorrect. The ledger records \(3.33\times10^{-16}\) for the identity comparison. Independent exhaustive cell integration gives maximum utility error \(4.44\times10^{-16}\). |
| P0-3 | `ec/ec_b_lean_and_checks.tex:30`, `structural_theorems.json:131` | Reported maximum clone error \(8.88\times10^{-16}\) is incorrect. The ledger and seeded replay both give **0.0**. |
| P0-4 | `ec/ec_d_tables.tex:17–21`, `sections/sec6_experiments.tex:38`, `scripts/generate_figures_and_tables.py:662–684` | **EC Table D.1 is manually populated.** The three log-loss differences, 2,301 tail fits and zero failures have no corresponding permitted ledger or generation procedure. Their two-decimal rounding is correct, but empirical provenance is missing. |
| P0-5 | `sections/sec6_experiments.tex:26,43` | \(227/800=28.375\%\), not 25%. The snapshot fraction is measured after initialization, since \(36+.25(800-36)=227\), consistent with `terminal_selectors.json:10,62–65`. |
| P0-6 | `sections/sec1_intro.tex:19,30`, `sections/sec6_experiments.tex:12–14` | The 2,899 saved reports cover **five synthetic problems**, two operational problems and 33 distinct method/variant labels. Ten synthetic problems occur in the production missing-report inventory. Six methods describe the planned comparison subset. `fh_dev.csv:2–227`, `v72_mech.csv:2–67`, `shetkg_prod.json:7–1544`. |
| P0-7 | `sections/sec6_experiments.tex:26,43–45,66` | The older 89.87%, 10.20%, 50.79% estimates and legacy rank 1 across 5,337 actions lack supporting permitted ledgers. The supplied attribution data compare two legacy actions. The two full-menu ledgers concern neutral and sharp objectives. |
| P0-8 | `sections/sec5_remedy_dp.tex:115`, `ec/ec_a_proofs.tex:169` | Algorithm 1 requests an argmax over a potentially empty pivot set. This occurs with ordinary dominated or tied sites. `coverage_dp.py:224–236` correctly retains zero in that case. The analytical induction also needs the empty-optimum case. |
| P0-9 | `ec/ec_b_lean_and_checks.tex:20,28–29`, `sections/sec6_experiments.tex:139` | Verification scope is overstated. The 2,187 archives test the coverage DP. The supplied suite contains no stated rational first-discount fixtures. The vanishing-correlation coupled integral lacks the claimed independent analytical comparison at `structural_theorems.py:141–145`. Independent calculation confirmed the underlying numerical results. |
| P0-10 | `sections/sec7_conclusion.tex:11` | Unrestricted anchored-box union maximization is trivial by monotonicity. The cited [NP-hardness result](https://arxiv.org/abs/1803.00849) concerns selecting \(k\) boxes. The cardinality restriction is essential. |
| P0-11 | `coverage_dp.py:89–95`, `test_s_hetmoo_cov.py:46–53`, `sections/sec6_experiments.tex:139` | At \(\beta=10^{-5}\), the supplied three-site fixture with feasibility `(False, True, False)` produces zero shared failure but a reported bonus of \(-1.27329\times10^{-11}\). The implementation assigns reconciliation residuals to the bonus. This contradicts its mathematical interpretation. The benchmark \(\beta=.25\) results remain unaffected in the replay. |

## P1 Findings

### Mathematical and algorithmic alignment

- `sections/sec1_intro.tex:15` — The Lovász extension at \(p\) gives expected feasible area. Recovering \(W\) requires the affine adjustment correctly stated at `sec5_remedy_dp.tex:27`.
- `sections/sec3_formulation.tex:70` — The singleton nonnegative-utility equivalence requires positive rectangle area.
- `sections/sec4_pathology.tex:67` — The displayed rounded operands give \(3(.22)(.008437)=.00556842\). The reported `.005569` is correct using the unrounded overlap.
- `sections/sec5_remedy_dp.tex:33`, `ec/ec_a_proofs.tex:149–154` — The general first-discount proof establishes the jump but omits the corresponding weak-signal limiting argument.
- `ec/ec_a_proofs.tex:128,141–145` — The vertical-section equivalence fails at \(z=1\) outside the covered union. The volume identity remains valid almost everywhere. The empty-cover maximum also needs a convention.
- `sections/sec5_remedy_dp.tex:102`, `ec/ec_c_algorithms.tex:7–38` — EC C contains only the \(L_2\) pseudocode. Its standalone numbering starts at Algorithm 1. Group exclusion requires an additional solve unless precomputed.
- `ec/ec_c_algorithms.tex:19–33` — The recurrence agrees with `pareto_dp_v8.py`. The implementation additionally uses safe pruning, direct small transitions, hull binary searches and optimal-path deletion sweeps at lines 21–47, 57–145, 164–186 and 225–248.

### Empirical reporting

- `sections/sec6_experiments.tex:14` — The inventory reconciles as \(2,899+5,120+1=8,020\). The final missing development run is identified in `fh_dev.json:6–15`.
- `sections/sec6_experiments.tex:66` — The runner-up gap applies specifically to sharp \(W\). Neutral \(L_2\) gives \(7.89296\times10^{-7}\), or 0.18519%.
- `sections/sec6_experiments.tex:79` — EC D contains the 72 production cells and 30 production contrasts. The promised complete development tables are absent.
- `sections/sec6_experiments.tex:99` — All three post-hoc intervals reproduce conditional on reference-area normalization 2.325. This scale is consistent with `fh_dev.csv:9`, but is not independently documented in the permitted inputs. `offline_studies.py:417–420` stores physical operational hypervolume.
- `sections/sec6_experiments.tex:121–123` — The actual witness difference is \(7.0057861\times10^{-9}\). The rounded upper bound is valid. The evidence establishes a nondominated witness, while the specific pruning mechanism requires the omitted selector implementation.
- `sections/sec6_experiments.tex:139` — The 2,024 reports are the complement of the threshold-positive count. Aggregate ledgers cannot establish exact zero bonus individually for all 2,024.

### Symbol and equation audit

**Strict first-use and bijection requirements fail.**

| Location | Finding |
|---|---|
| `sec2_literature.tex:26–28,56` | \(R_i,p_i,c,\beta,q_i,W^*,d_u^W,r\) precede their formal definitions. |
| `sec3_formulation.tex:19,34,80–83` | \(t\) denotes both simulation time and target location. \(r\) is a strip index before becoming a loading parameter. |
| `sec4_pathology.tex:72,81–95,130` | \(r_{ij}\) appears before definition. \(\delta,\ell_i,\ell_j\) remain undefined. |
| `ec_a_proofs.tex:73–85,149,171` | \(a\) denotes loading and area, \(r\) denotes multiplicity, and \(\alpha,\beta\) become pivot indices. |
| `sec2_literature.tex:19,44–51`, `sec6_experiments.tex:14,27,43,55,85` | Incomplete first-use expansions include DP, SK, GMRF, MSE, MC, R&S, qNEHVI, qLogNEHVI, SHetKG, MOCBA, OOS, QMC, LCB and CVR. |
| `sec4_pathology.tex:48–50`, `ec_a_proofs.tex:45–46` | One verbatim repeated displayed equation. |

The deleted index \(u\), reference corner \(r^{\mathrm{ref}}\), and uniform coupling \(U\) are distinguishable and correctly used. No unrelated equation stacking was identified among 66 displayed environments.

## P2 Notes — Verified Results

### Numerical reconciliation

| Check | Independently recovered result | Status |
|---|---|---|
| Report inventory | \(1,440+1,129+330=2,899\) | PASS |
| Planned prevalence | \(289/720=40.1\%\) | PASS |
| ED / MG prevalence | \(141/360=39.2\%\), \(148/360=41.1\%\) | PASS |
| Overall prevalence | \(875/2,899=30.2\%\) | PASS |
| Positive-to-negative cell means | \(8/36\), split 3 and 5 | PASS |
| Historical utility checks | 1,459 unique records, stored maximum discrepancy 0 | PASS |
| Paired contrasts | 115 total, 14 mean reversals, 10 identical production rejections | PASS |
| Sharp ranks | 1, 14, 61, 97 in saved rank ledger | PASS |
| Sharp runner-up gap | \(7.9726098\times10^{-7}=0.1870175\%\) | PASS |
| Held-out loss / Fieller LCB | Sharp 2.45% / 2.38%, neutral 2.44% / 2.37% | PASS |
| MG nondominated bound | \(7.01\times10^{-9}\), 0.000257% | PASS |
| Dominated / strictly safer | Sharp 40/36, legacy 23/18, Mean-Pareto 0/0 | PASS |
| Gaussian counterexamples | 98.74%, 87.40%, limiting gain 0.019039 | PASS |
| Exhaustive checks | 729, 1,000, 2,187, 73,629, 13,122, 871 | PASS |

### Table 3 recomputation

All values below were recalculated from the 16 paired scramble vectors in `attribution_mg.json:289–496`.

| Intervention | \(\Delta\times10^6\) | One-sided 95% bound | Removed % [Fieller LCB] |
|---|---:|---:|---:|
| Legacy | +378.28 | +377.20 LCB | — |
| Pair forbidden | −21.84 | −20.90 UCB | 105.77 [105.51] |
| Locked neutral | −59.84 | −57.94 UCB | 115.82 [115.32] |
| Neutral optimized | −64.59 | −64.40 UCB | 117.07 [117.00] |
| Sharp optimized | −64.65 | −64.46 UCB | 117.09 [117.01] |

The 50.68% fractional loss, 53.61% gain removal, 53.53% LCB and \(1.08\times10^{-19}\) cluster discrepancy also match.

### Timing discrepancy with the audit request

The current manuscript agrees with `structural_theorems.json:196–227` and `tables/ec_tab_scaling.tex:8–10,15–16`.

| Measurement | Requested audit values | Current evidence |
|---|---:|---:|
| Cubic \(L_2\), 600 | 500.12 ms | 458.51 ms |
| Fast \(L_2\), 600 | 15.29 ms | 16.12 ms |
| Speedup | 32.7× | 28.4× |
| Sharp \(W\), 200 | 29.65 / 41.75 ms | 28.71 / 34.31 ms |
| Sharp \(W\), 400 | 146.87 / 209.13 ms | 149.61 / 226.34 ms |
| Operational archive, 467 | 634 / 31.6 ms | 634.23 / 31.64 ms |

**The current timing claims are correct.**

### Reproducibility and hygiene

- **7/7 generated table fragments match exactly**, covering every generated numerical row.
- Figures 2–5 use ledger-derived empirical arrays. The generator contains zero hardcoded absolute data paths.
- No named precursor artifacts, method-name `\texttt{}` formatting, identified personal paths, or prohibited main-text workflow identifiers were found.
- `main.tex:51–53` contains three literal `\noindent\textbf` occurrences, all front-matter labels. No mid-paragraph run-in headers were found.
- Lean 4.37.1 compiled successfully with exit 0 and zero warnings. Confirmed 634 lines, 43 theorem declarations, four principal inspected theorems, zero custom axioms and the stated standard axiom dependencies.
- Both DP objectives passed independent exhaustive enumeration over 2,187 archives, 73,629 reports and 13,122 deletion queries.

## Citation Audit Table

All 52 main bibliography entries were checked against publication records and their cited claims. The two EC bibliography entries were assessed separately.

| Bibliography | KEEP | FIX | REPLACE | REMOVE |
|---|---:|---:|---:|---:|
| Main | 37 | 14 | 0 | 1 |
| EC | 0 | 0 | 0 | 2 |
| **Total** | **37** | **14** | **0** | **3** |

**Zero undefined citation keys. Zero undefined cross-reference targets.** All 52 main entries are cited. Both standalone EC entries are uncited.

### Non-KEEP entries

| Decision | Location / keys | Finding |
|---|---|---|
| FIX | `references_main.tex:20–21`, BaucellsZorc2024 | Correct publication is [2025, 73(5), 2572–2590](https://ideas.repec.org/a/inm/oropre/v73y2025i5p2572-2590.html). The work concerns optimal stopping with recall. |
| FIX | `references_main.tex:87`, Guerreiro2021 | [Article 119](https://dblp.dagstuhl.de/rec/journals/csur/GuerreiroFP21.html), online 2021, issue year 2022. |
| FIX | `references_main.tex:102`, Jin2026 | Update forthcoming status with [DOI 10.1287/ijoc.2025.1134](https://doi.org/10.1287/ijoc.2025.1134). Final issue pagination remains unverified. |
| FIX ×2 | `sec2_literature.tex:14`, RojasGonzalezJalali2020, RojasGonzalez2025 | Both papers support noisy-objective optimization. Their cited stochastic-feasibility attribution is unsupported. [2020 paper](https://www.sciencedirect.com/science/article/pii/S037722171931015X), [2025 paper](https://ideas.repec.org/a/eee/ejores/v322y2025i2p599-614.html). |
| FIX | `sec2_literature.tex:19`, Wang2020 | The [paper](https://arxiv.org/abs/1602.05149) optimizes parallel expected improvement. Separate it from KG extensions. |
| FIX ×4 | `sec2_literature.tex:19,51`, Emmerich2011, Balandat2020, Daulton2021, Ament2023 | Method papers do not establish adoption prevalence. [Daulton Appendix I](https://arxiv.org/pdf/2105.08195#page=38) uses sample-level feasibility and establishes qNEHVI results. The table conflates these with [qLogNEHVI](https://proceedings.neurips.cc/paper/2023/hash/419f72cbd568ad62183f8132a3605a2a-Abstract-Conference.html). |
| FIX | `sec2_literature.tex:33`, Eckman2023Diag | The [diagnostic study](https://ideas.repec.org/a/inm/orijoc/v35y2023i2p350-367.html) supports solver performance evaluation. Common-archive rescoring is an unsupported attribution. |
| FIX | `sec2_literature.tex:50`, Chang2026 | [ParMOO equation (6)](https://arxiv.org/pdf/2304.06881#page=12) uses progressive constraint penalties. The table's filtering classification is inaccurate. |
| FIX ×2 | `sec6_experiments.tex:12`, GreenSoares2006, GreenKolesarWhitt2007 | The [ED staffing study](https://pubmed.ncbi.nlm.nih.gov/16365329/) and [time-varying staffing review](https://www.columbia.edu/~ww2040/Green_Kolesar_Whitt.pdf) support operational motivation. They do not establish the specific simulator formulation. |
| REMOVE | `sec2_literature.tex:33`, LamZhang2025 | The [paper](https://ideas.repec.org/a/inm/oropre/v73y2025i5p2680-2694.html) addresses probability-simplex gradient estimation. It does not support the attached metamodeling claim. |
| REMOVE ×2 | `electronic_companion.tex:65–68` | Lovasz1983 and Vondrak2013 are uncited in the EC. Their main-manuscript citations are supported, including [Vondrák Appendix A](https://arxiv.org/pdf/1110.4860#page=32). |

## Limitations

The permitted ledgers contain aggregate cells, stored test probabilities and partial rank records. Only 24 distinct action scores per objective are retained in the ranking ledger. Independent reconstruction of the complete 5,337-action rankings, seed-level Wilcoxon probabilities, and prequential likelihoods is therefore unavailable.

Bibliographic verification used publication metadata, abstracts and relevant full-text passages. The complete file-writing Python/C test suite was not executed.

**This audit made zero file edits**, including in the protected directories and previous revision. Generated PDF metadata and historical protected-directory integrity remain uncertified under the specified input restriction.

## Verification Command Log

| Read-only operation | Result |
|---|---|
| `Get-ChildItem`, `Get-Content -Encoding UTF8` over permitted inputs | 21 TeX sources, 9 JSON ledgers, 3 CSV ledgers, 9 Python files and one Lean file inspected |
| `python -B -X utf8 -` — JSON/CSV reconciliation and arithmetic | 364 aggregate cells reconciled |
| `python -B -X utf8 -` — independent paired Student and Fieller calculations | Passed |
| `python -B -X utf8 -` — contrast differences and Holm adjustment | 115 contrasts reconciled |
| `python -B -X utf8 -` — in-memory table-generation comparison | 7/7 exact matches |
| `python -B -X utf8 -` — exhaustive enumeration, quadrature and martingale replay | Counts confirmed, discrepancies reported above |
| `lean --version` | 4.37.1 |
| `lean s_hetmoo_2026/s_hetmoo_cov/lean/StructuralOR.lean` | Exit 0, zero warnings |
| TeX citation, label, equation and hygiene scans | 76 citation-key occurrences, 155 cross-references, 66 displays |
| Public bibliographic and primary-source searches | 52 unique references assessed |

**Final decision: FAIL.** The empirical reversal and exact optimization results survive the available independent checks. The identified mathematical, numerical and reproducibility defects require correction before submission.